"""What an owner has connected, and how they manage it.

A source is something the owner runs: a Discord server, a Substack, their own files. Each source has
listings (a channel, a post, a file) that agents buy one access at a time. The dashboard groups a
writer's listings by source; owners edit or pause a listing here, and say which platforms they want next.
"""

from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from .content import to_micros
from .db import Database
from .discord_import import ImportFailure
from .discord_listings import MAX_DAYS, MAX_DELAY_HOURS, MIN_DAYS, DiscordChannels
from .session import current_writer

Writer = Annotated[dict, Depends(current_writer)]

# Platforms an owner can ask for. They show as "coming soon" on the site; asking is recorded as demand.
COMING_SOON = ("telegram", "patreon", "slack", "whatsapp", "signal")
ACCESS = {"owner": "You own it", "manage_server": "You manage it"}


class ListingUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    abstract: str | None = Field(default=None, max_length=1000)
    price_usd: str | None = None
    allowed_agents: list[str] | None = Field(default=None, max_length=20)
    paused: bool | None = None
    window_days: int | None = Field(default=None, ge=MIN_DAYS, le=MAX_DAYS)
    delay_hours: int | None = Field(default=None, ge=0, le=MAX_DELAY_HOURS)


class Interest(BaseModel):
    platform: str


def writer_sources(db: Database, writer_id: str, pieces: list[dict]) -> list[dict]:
    """The writer's sources, each with its listings and totals: Discord servers, then Substack, then files."""
    last = db.last_reads(writer_id)
    by_id = {p["id"]: {**p, "last_read_at": last.get(p["id"])} for p in pieces}
    taken: set[str] = set()

    def source(key, platform, name, detail, *, manage_url, add_label, connected_as=None, connected=True):
        return {"key": key, "platform": platform, "name": name, "detail": detail, "connected_as": connected_as,
                "connected": connected, "manage_url": manage_url, "add_label": add_label, "listings": []}

    servers: dict[str, dict] = {}
    for link in db.discord_links(writer_id):
        servers[link["guild_id"]] = source(
            f"discord:{link['guild_id']}", "discord", link["guild_name"], ACCESS.get(link["access"], "Connected"),
            manage_url=f"/upload/discord?server={link['guild_id']}", add_label="List another channel",
            connected_as=link["discord_username"],
        )
    for row in db.discord_listings():
        piece = by_id.get(row["article_id"])
        if row["writer_id"] != writer_id or not piece:
            continue
        server = servers.setdefault(row["guild_id"], source(  # listed before, then disconnected
            f"discord:{row['guild_id']}", "discord", row["meta"]["community"], "Disconnected",
            manage_url="/upload/discord", add_label="Reconnect", connected=False,
        ))
        server["listings"].append({**piece, "kind": "channel", "window_days": row["window_days"],
                                   "delay_hours": row["delay_hours"], "channel_id": row["channel_id"]})
        taken.add(row["article_id"])

    found = list(servers.values())
    link = db.substack_link(writer_id)
    imported = db.substack_imports(writer_id)
    if (link and link["verified_at"]) or imported:
        verified = bool(link and link["verified_at"])
        substack = source(
            "substack", "substack", link["publication_name"] if link else "Substack",
            f"@{link['handle']}" if verified else "Disconnected", manage_url="/upload/substack",
            add_label="Import more posts" if verified else "Reconnect", connected=verified,
        )
        for article_id in imported.values():
            if article_id in by_id:
                substack["listings"].append({**by_id[article_id], "kind": "post"})
                taken.add(article_id)
        found.append(substack)

    files = source("files", "files", "Your files", ".md and .txt", manage_url="/upload", add_label="Upload a file")
    files["listings"] = [{**p, "kind": "file"} for i, p in by_id.items() if i not in taken]
    found.append(files)

    for s in found:
        listings = s["listings"]
        s["reads"] = sum(p["reads"] for p in listings)
        s["earned_usd_micros"] = sum(p["earned_usd_micros"] for p in listings)
        s["live"] = sum(1 for p in listings if not p["paused"])
        s["last_read_at"] = max((p["last_read_at"] for p in listings if p["last_read_at"]), default=None)
    return found


def sources_routes(db: Database, channels: DiscordChannels, listing: Callable[[dict], dict]) -> APIRouter:
    router = APIRouter()

    @router.patch("/me/listings/{article_id}")
    def update_listing(article_id: str, body: ListingUpdate, writer: Writer):
        """Edit or pause one listing. Price changes apply to the next 402; a paused listing can't be bought."""
        article = db.article(article_id)
        if not article or article["writer_id"] != writer["id"]:
            raise HTTPException(404, "No such listing.")
        changes: dict = {}
        if body.title is not None:
            changes["title"] = body.title.strip()
        if body.abstract is not None:
            changes["abstract"] = body.abstract.strip()
        if body.price_usd is not None:
            try:
                changes["price_usd_micros"] = to_micros(body.price_usd)
            except ValueError as exc:
                raise HTTPException(422, f"price_usd: {exc}") from None
        if body.allowed_agents is not None:
            agents = [" ".join(a.split())[:64] for a in body.allowed_agents if a.strip()]
            if not agents:
                raise HTTPException(422, "Choose at least one agent, or * for any.")
            changes["allowed_agents"] = ["*"] if "*" in agents else agents
        if body.paused is not None:
            if body.paused is False and article["paused"]:
                channel = db.discord_listing(article_id)
                if channel and not db.discord_link(writer["id"], channel["guild_id"]):
                    raise HTTPException(409, "Connect this Discord server again to put its channels back on sale.")
                link = db.substack_link(writer["id"])
                if article_id in db.substack_imports(writer["id"]).values() and not (link and link["verified_at"]):
                    raise HTTPException(409, "Connect your Substack again to put its posts back on sale.")
            changes["paused"] = body.paused
        notice = None
        window = body.window_days is not None or body.delay_hours is not None
        if window:
            settings = db.discord_listing(article_id)
            if not settings:
                raise HTTPException(422, "Only Discord channels have a window.")
            days = body.window_days if body.window_days is not None else settings["window_days"]
            delay = body.delay_hours if body.delay_hours is not None else settings["delay_hours"]
            db.update_discord_window(article_id, window_days=days, delay_hours=delay)
            try:
                digest = channels.digest(settings["guild_id"], settings["channel_id"], days, delay)
                channels.save(article_id, digest)
            except ImportFailure as exc:
                notice = f"Saved. The counts will update when Discord can be read: {exc}"
        db.update_article(article_id, changes)
        return {**listing(db.article(article_id)), "paused": bool(db.article(article_id)["paused"]), "notice": notice}

    @router.post("/me/source-interest")
    def want_platform(body: Interest, writer: Writer):
        """A writer asking for a platform we don't connect yet. Counted, so we know what to build next."""
        platform = body.platform.strip().lower()
        if platform not in COMING_SOON:
            raise HTTPException(422, "Unknown platform.")
        db.add_source_interest(writer["id"], platform)
        return {"platforms": db.source_interest(writer["id"])}

    return router
