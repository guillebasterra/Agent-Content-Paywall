"""Discord channels for sale: preview, publish, the live read, and the cached free listing.

A listing is an article row plus a discord_listings row. The article's body is the last good copy of
the window. Every successful read of Discord saves the body and the free metadata together, so the
metadata always describes the copy on hand.

A paid read fetches the window from Discord before the payment settles. If Discord fails, the last
good copy is served with a notice; if there's none worth selling, the read fails and nothing is charged.
There are no scheduled jobs: the free metadata is refreshed in the background when the catalog is
read and it's more than a few minutes old.
"""

import logging
import threading
import time
from collections.abc import Callable
from datetime import datetime, timedelta, timezone

from .db import Database
from .discord_import import (
    NOBODY,
    DiscordBot,
    Digest,
    ImportFailure,
    Standing,
    build_digest,
    iso,
    parse_time,
    readable,
    standing,
    window,
)

log = logging.getLogger("tollgate")

META_TTL = timedelta(minutes=5)
MEMBER_TTL_SECONDS = 600
MAX_ROLE_LOOKUPS = 25  # per read; authors past this count as members with no role
MIN_DAYS, MAX_DAYS = 1, 14
MAX_DELAY_HOURS = 168
DEFAULT_DAYS, DEFAULT_DELAY_HOURS = 3, 24


class ListingUnavailable(Exception):
    """Discord can't be read and there's no copy worth selling. Nothing is charged."""


class EmptyWindow(Exception):
    """The window has no messages that pass the filter. Nothing is charged."""


class ChannelTaken(Exception):
    """The channel is already for sale."""


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def in_background(job: Callable[[], None]) -> None:
    threading.Thread(target=job, daemon=True).start()


def keywords(digest: Digest) -> list[str]:
    """What search matches besides title and summary: the tickers, and the community and channel names."""
    return ["discord", digest.channel, *digest.tickers]


def window_info(meta: dict, *, live: bool, notice: str | None = None) -> dict:
    """The `window` field of a paid response, and what the receipt signs about it."""
    info = {
        "community": meta["community"],
        "channel": meta["channel"],
        "start": meta["window_start"],
        "end": meta["window_end"],
        "messages": meta["messages"],
        "fetched_at": meta["fetched_at"],
        "live": live,
    }
    if notice:
        info["notice"] = notice
    return info


class DiscordChannels:
    def __init__(self, db: Database, bot: DiscordBot | None, *, clock: Callable[[], datetime] = utcnow,
                 spawn: Callable[[Callable[[], None]], None] = in_background,
                 trusted_webhooks: frozenset[str] = frozenset()):
        self.db = db
        self.bot = bot
        self.trusted_webhooks = trusted_webhooks
        self.clock = clock
        self.spawn = spawn
        self._members: dict[tuple[str, str], tuple[float, list[str]]] = {}
        self._lock = threading.Lock()
        self._refreshing: set[str] = set()
        self._tried: dict[str, datetime] = {}

    @property
    def available(self) -> bool:
        return self.bot is not None

    def _bot(self) -> DiscordBot:
        if self.bot is None:
            raise ImportFailure("Discord isn't set up on this server: DISCORD_BOT_TOKEN is missing.")
        return self.bot

    def channels(self, guild_id: str) -> list[dict]:
        listed = {item["channel_id"]: item["article_id"] for item in self.db.discord_listings(guild_id=guild_id)}
        return [{**c, "article_id": listed.get(c["id"])} for c in self._bot().readable_channels(guild_id)]

    def _standing_of(self, guild: dict) -> Callable[[str], Standing]:
        """Author roles, looked up once per author and cached. A failed lookup counts as no role."""
        lookups = 0

        def of(user_id: str) -> Standing:
            nonlocal lookups
            if guild.get("owner_id") == user_id:
                return standing(guild, user_id, [])
            key = (guild["id"], user_id)
            cached = self._members.get(key)
            if cached and cached[0] > time.monotonic():
                return standing(guild, user_id, cached[1])
            if lookups >= MAX_ROLE_LOOKUPS:
                return NOBODY
            lookups += 1
            try:
                roles = list(self._bot().member(guild["id"], user_id).get("roles") or [])
            except ImportFailure:
                roles = []  # they left the server, or Discord said no: score them as a plain member
            self._members[key] = (time.monotonic() + MEMBER_TTL_SECONDS, roles)
            return standing(guild, user_id, roles)

        return of

    def digest(self, guild_id: str, channel_id: str, window_days: int, delay_hours: int) -> Digest:
        """Read the window from Discord now. ImportFailure if Discord can't be read."""
        bot = self._bot()
        guild = bot.guild(guild_id)
        channel = bot.channel(guild_id, channel_id)
        now = self.clock()
        start, end = window(now, window_days, delay_hours)
        messages, truncated = bot.messages(channel_id, start, end)
        names = {}
        if any("<#" in (m.get("content") or "") for m in messages):
            try:
                names = {c["id"]: c["name"] for c in bot.get(f"guilds/{guild_id}/channels") if "name" in c}
            except (ImportFailure, TypeError):
                names = {}
        return build_digest(
            guild, channel, messages, self._standing_of(guild), start=start, end=end, window_days=window_days,
            delay_hours=delay_hours, fetched_at=now, truncated=truncated, channel_names=names,
            trusted_webhooks=self.trusted_webhooks,
        )

    def publish(self, article: dict, *, guild_id: str, channel_id: str, window_days: int, delay_hours: int) -> Digest:
        """Read the channel once and save it as a listing. ChannelTaken if it's already for sale."""
        digest = self.digest(guild_id, channel_id, window_days, delay_hours)
        row = {**article, "body": digest.body, "keywords": keywords(digest), "preview_mode": "none",
               "license": "ai-input", "train_price_usd_micros": None, "allowed_agents": ["*"]}
        listing = {"guild_id": guild_id, "channel_id": channel_id, "window_days": window_days,
                   "delay_hours": delay_hours, "meta": digest.meta()}
        if not self.db.add_discord_listing(row, listing):
            raise ChannelTaken
        return digest

    def save(self, article_id: str, digest: Digest) -> None:
        self.db.save_discord_read(article_id, meta=digest.meta(), keywords=keywords(digest), body=digest.body)

    def read(self, article: dict) -> dict:
        """What a paid read delivers: the window fetched now, else the last good copy with a notice."""
        listing = self.db.discord_listing(article["id"])
        try:
            digest = self.digest(listing["guild_id"], listing["channel_id"], listing["window_days"], listing["delay_hours"])
        except ImportFailure as exc:
            log.warning("Discord read failed for %s: %s", article["id"], exc)
            meta = listing["meta"]
            if not meta["messages"] or not article["body"]:
                raise ListingUnavailable(
                    "Discord can't be reached right now and there is no saved copy of this channel to sell. "
                    "You were not charged. Try again later."
                ) from None
            notice = (f"Discord couldn't be reached at {readable(self.clock())}, so this is the last good copy, "
                      f"fetched at {readable(parse_time(meta['fetched_at']))}. Newer messages may be missing.")
            return {"body": f"Note: {notice}\n\n{article['body']}", "window": window_info(meta, live=False, notice=notice)}
        self.save(article["id"], digest)
        if not digest.messages:
            raise EmptyWindow(
                f"No messages in #{digest.channel} passed the filter between {readable(digest.start)} and "
                f"{readable(digest.end)}, so there is nothing to sell right now. You were not charged."
            )
        return {"body": digest.body, "window": window_info(digest.meta(), live=True)}

    def refresh_stale(self) -> None:
        """Start a background refresh of any listing whose free metadata is more than a few minutes old."""
        if self.bot is None:
            return
        now = self.clock()
        for listing in self.db.discord_listings(stale_before=iso(now - META_TTL)):
            if not self.db.discord_link(listing["writer_id"], listing["guild_id"]):
                continue  # disconnected: Toll Gate stops reading the channel
            article_id = listing["article_id"]
            with self._lock:
                tried = self._tried.get(article_id)
                if article_id in self._refreshing or (tried and now - tried < META_TTL):
                    continue
                self._refreshing.add(article_id)
                self._tried[article_id] = now
            self.spawn(lambda listing=listing: self._refresh(listing))

    def _refresh(self, listing: dict) -> None:
        try:
            digest = self.digest(listing["guild_id"], listing["channel_id"], listing["window_days"], listing["delay_hours"])
            self.save(listing["article_id"], digest)
        except ImportFailure as exc:
            log.warning("Discord refresh failed for %s: %s", listing["article_id"], exc)
        except Exception:
            log.exception("Discord refresh failed for %s", listing["article_id"])
        finally:
            with self._lock:
                self._refreshing.discard(listing["article_id"])
