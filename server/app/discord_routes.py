"""Writer routes for selling a Discord channel: connect a server, pick a channel, preview, publish.

The web app calls these; it never calls Discord. The bot token and the OAuth client secret stay here.
"""

from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from .content import to_micros
from .db import Database
from .discord_import import ImportFailure
from .discord_listings import (
    DEFAULT_DAYS,
    DEFAULT_DELAY_HOURS,
    MAX_DAYS,
    MAX_DELAY_HOURS,
    MIN_DAYS,
    ChannelTaken,
    DiscordChannels,
)
from .discord_oauth import ConnectFailure, DiscordOAuth
from .session import current_writer

Snowflake = Annotated[str, Field(pattern=r"^[0-9]{17,20}$")]
Days = Annotated[int, Field(ge=MIN_DAYS, le=MAX_DAYS)]
Delay = Annotated[int, Field(ge=0, le=MAX_DELAY_HOURS)]
Writer = Annotated[dict, Depends(current_writer)]
NOT_CONFIGURED = ("Discord isn't set up on this server. It needs DISCORD_CLIENT_ID, DISCORD_CLIENT_SECRET "
                  "and DISCORD_BOT_TOKEN in .env.")


class Connect(BaseModel):
    code: str = Field(min_length=1, max_length=200)
    state: str = Field(min_length=1, max_length=200)


class ChannelWindow(BaseModel):
    guild_id: Snowflake
    channel_id: Snowflake
    window_days: Days = DEFAULT_DAYS
    delay_hours: Delay = DEFAULT_DELAY_HOURS


class Publish(ChannelWindow):
    title: str = Field(min_length=1, max_length=200)
    summary: str = Field(max_length=1000)
    price_usd: str
    confirm_rights: bool


def discord_routes(
    db: Database,
    channels: DiscordChannels,
    oauth: DiscordOAuth | None,
    listing: Callable[[dict], dict],
    unique_id: Callable[[str], str],
) -> APIRouter:
    router = APIRouter()

    def linked(writer: dict, guild_id: str) -> dict:
        link = db.discord_link(writer["id"], guild_id)
        if not link:
            raise HTTPException(403, "Connect this server with Discord first.")
        return link

    def discord_failed(exc: ImportFailure) -> HTTPException:
        return HTTPException(502, str(exc))

    @router.get("/me/discord")
    def status(writer: Writer):
        mine = [item for item in db.discord_listings() if item["writer_id"] == writer["id"]]
        return {
            "available": oauth is not None and channels.available,
            "servers": [
                {k: link[k] for k in ("guild_id", "guild_name", "access", "discord_username")}
                for link in db.discord_links(writer["id"])
            ],
            "listings": [
                {"article_id": item["article_id"], "guild_id": item["guild_id"], "channel_id": item["channel_id"], **item["meta"]}
                for item in mine
            ],
            "defaults": {"window_days": DEFAULT_DAYS, "delay_hours": DEFAULT_DELAY_HOURS,
                         "max_days": MAX_DAYS, "max_delay_hours": MAX_DELAY_HOURS},
        }

    @router.post("/me/discord/authorize")
    def authorize(writer: Writer):
        """Where to send the writer: Discord's own screen, to sign in, pick a server and add the bot."""
        if oauth is None or not channels.available:
            raise HTTPException(503, NOT_CONFIGURED)
        return {"url": oauth.authorize_url(writer["id"])}

    @router.post("/me/discord/connect")
    async def connect(body: Connect, writer: Writer):
        """Back from Discord: check the writer owns or manages the server they picked, then remember it."""
        if oauth is None:
            raise HTTPException(503, NOT_CONFIGURED)
        try:
            link = await run_in_threadpool(oauth.connect, body.code, body.state, writer["id"])
        except ConnectFailure as exc:
            raise HTTPException(403, str(exc)) from None
        db.save_discord_link(writer["id"], link)
        return {k: link[k] for k in ("guild_id", "guild_name", "access", "discord_username")}

    @router.delete("/me/discord/servers/{guild_id}")
    def disconnect(guild_id: Snowflake, writer: Writer):
        """Forget this server and take its channels off sale. Listings, sales and receipts stay, so
        connecting again and publishing the same channel relists it. Toll Gate's bot stays in the server
        until the owner removes it in Discord."""
        linked(writer, guild_id)
        return {"guild_id": guild_id, "paused": db.remove_discord_link(writer["id"], guild_id)}

    def relist_of(writer: dict, article_id: str | None) -> dict | None:
        """This writer's paused listing of a channel, as the form needs it to publish it again."""
        if not article_id:
            return None
        item, article = db.discord_listing(article_id), db.article(article_id)
        if not item or not article or item["writer_id"] != writer["id"] or not article["paused"]:
            return None
        return {"article_id": article_id, "title": article["title"], "summary": article["abstract"],
                "price_usd": listing(article)["price_usd"], "window_days": item["window_days"],
                "delay_hours": item["delay_hours"]}

    @router.get("/me/discord/servers/{guild_id}/channels")
    def server_channels(guild_id: Snowflake, writer: Writer):
        link = linked(writer, guild_id)
        try:
            found = channels.channels(guild_id)
        except ImportFailure as exc:
            raise discord_failed(exc) from None
        found = [{**c, "relist": relist_of(writer, c.get("article_id"))} for c in found]
        return {"server": {"guild_id": guild_id, "guild_name": link["guild_name"]}, "channels": found}

    @router.post("/me/discord/preview")
    def preview(body: ChannelWindow, writer: Writer):
        """Exactly what an agent would receive if it paid right now, with the counts."""
        linked(writer, body.guild_id)
        try:
            digest = channels.digest(body.guild_id, body.channel_id, body.window_days, body.delay_hours)
        except ImportFailure as exc:
            raise discord_failed(exc) from None
        return {"title": f"{digest.community} · #{digest.channel}", **digest.meta(),
                "truncated": digest.truncated, "body": digest.body}

    @router.post("/me/discord/listings", status_code=201)
    def publish(body: Publish, writer: Writer):
        linked(writer, body.guild_id)
        if not body.confirm_rights:
            raise HTTPException(422, "Confirm that you have the right to sell this channel's messages.")
        try:
            price = to_micros(body.price_usd)
        except ValueError as exc:
            raise HTTPException(422, f"price_usd: {exc}") from None
        title = body.title.strip()
        if not title:
            raise HTTPException(422, "A title is required.")
        relist = relist_of(writer, (db.discord_listing_for_channel(body.channel_id) or {}).get("article_id"))
        if relist:
            # Listed before and paused (disconnected): publish the same listing again, so its sales stay with it.
            article_id = relist["article_id"]
            try:
                digest = channels.digest(body.guild_id, body.channel_id, body.window_days, body.delay_hours)
            except ImportFailure as exc:
                raise discord_failed(exc) from None
            db.update_discord_window(article_id, window_days=body.window_days, delay_hours=body.delay_hours)
            channels.save(article_id, digest)
            db.update_article(article_id, {"title": title, "abstract": body.summary.strip(),
                                           "price_usd_micros": price, "paused": False})
            return listing(db.article(article_id))
        article = {"id": unique_id(title), "writer_id": writer["id"], "title": title,
                   "abstract": body.summary.strip(), "price_usd_micros": price}
        try:
            channels.publish(article, guild_id=body.guild_id, channel_id=body.channel_id,
                             window_days=body.window_days, delay_hours=body.delay_hours)
        except ImportFailure as exc:
            raise discord_failed(exc) from None
        except ChannelTaken:
            raise HTTPException(409, "This channel is already for sale on Toll Gate.") from None
        return listing(db.article(article["id"]))

    return router
