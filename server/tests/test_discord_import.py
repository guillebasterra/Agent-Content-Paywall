"""Reading a Discord channel's window: what's kept, the order, tickers and rendering. No real Discord.

Started from Ruolan's importer tests (origin/ruolan). FakeDiscord is shared with test_discord_listings.
"""

from datetime import datetime, timedelta, timezone
from itertools import count

import httpx
import pytest

from app.discord_import import (
    API,
    DiscordBot,
    ImportFailure,
    build_digest,
    is_kept,
    snowflake_at,
    standing,
    window,
)
from app.tickers import tickers_in

GUILD = "100000000000000001"
CHANNEL = "100000000000000002"
OTHER_CHANNEL = "100000000000000003"
HIDDEN_CHANNEL = "100000000000000004"
BOT = "100000000000000010"
OWNER = "100000000000000011"
ANALYST = "100000000000000012"
MEMBER = "100000000000000013"
OUTSIDER = "100000000000000014"
ANALYST_ROLE = "100000000000000020"
MOD_ROLE = "100000000000000021"
BOT_ROLE = "100000000000000022"
NOW = datetime(2026, 12, 3, 18, 0, tzinfo=timezone.utc)
SECRET = "Private desk note: NVDA supply checks point to a beat.\nWe sized the position at 2%."
ids = count(1)


def message(hours_ago: float, content: str = SECRET, author: str = MEMBER, **changes) -> dict:
    """A message sent `hours_ago` before NOW, with an id Discord could have given it."""
    sent = NOW - timedelta(hours=hours_ago)
    names = {OWNER: "Ruolan", ANALYST: "Ana", MEMBER: "Max", OUTSIDER: "Olu", BOT: "Toll Gate Importer"}
    return {
        "id": str(int(snowflake_at(sent)) + next(ids)),
        "channel_id": CHANNEL,
        "type": 0,
        "author": {"id": author, "username": names.get(author, "someone").lower(), "global_name": names.get(author)},
        "content": content,
        "timestamp": sent.isoformat(),
        **changes,
    }


class FakeDiscord:
    """discord.com/api/v10: the bot's reads and the OAuth endpoints, enough for the whole flow."""

    def __init__(self):
        self.down = False
        self.requests: list[httpx.Request] = []
        self.guild = {
            "id": GUILD, "name": "Tollgate Investor Community", "owner_id": OWNER,
            "roles": [
                {"id": GUILD, "name": "@everyone", "permissions": str(1 << 10 | 1 << 16), "position": 0},
                {"id": ANALYST_ROLE, "name": "Analyst", "permissions": "0", "position": 2},
                {"id": MOD_ROLE, "name": "Mod", "permissions": str(1 << 13), "position": 3},
                {"id": BOT_ROLE, "name": "Toll Gate Importer", "permissions": str(1 << 10 | 1 << 16), "position": 1},
            ],
        }
        self.members = {BOT: [BOT_ROLE], OWNER: [], ANALYST: [ANALYST_ROLE], MEMBER: []}
        self.channels = [
            {"id": "100000000000000030", "type": 4, "name": "INVESTOR DISCUSSIONS", "position": 0},
            {"id": CHANNEL, "guild_id": GUILD, "type": 0, "name": "stock-research", "position": 1,
             "parent_id": "100000000000000030", "permission_overwrites": []},
            {"id": OTHER_CHANNEL, "guild_id": GUILD, "type": 0, "name": "general", "position": 0,
             "permission_overwrites": []},
            {"id": HIDDEN_CHANNEL, "guild_id": GUILD, "type": 0, "name": "staff", "position": 2,
             "permission_overwrites": [{"id": GUILD, "type": 0, "allow": "0", "deny": str(1 << 10)}]},
            {"id": "100000000000000005", "guild_id": GUILD, "type": 2, "name": "Investor Lounge", "position": 3},
        ]
        self.messages: list[dict] = []
        # OAuth: the signed-in Discord user and their servers.
        self.user = {"id": OWNER, "username": "ruolan", "global_name": "Ruolan"}
        self.user_guilds = [{"id": GUILD, "name": "Tollgate Investor Community", "owner": True, "permissions": "2248473465835073"}]
        self.token_guild: dict | None = {"id": GUILD, "name": "Tollgate Investor Community"}
        self.codes = {"good-code"}

    def post(self, hours_ago: float, content: str = SECRET, author: str = MEMBER, **changes) -> dict:
        m = message(hours_ago, content, author, **changes)
        self.messages.append(m)
        return m

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.down:
            raise httpx.ConnectError("down", request=request)
        path = request.url.path.removeprefix("/api/v10/")
        auth = request.headers.get("Authorization", "")
        if path == "oauth2/token" and request.method == "POST":
            form = dict(httpx.QueryParams(request.content.decode()))
            if form.get("code") not in self.codes or request.headers.get("Authorization", "").split(" ")[0] != "Basic":
                return httpx.Response(400, json={"error": "invalid_grant"})
            self.codes.discard(form["code"])
            return httpx.Response(200, json={"access_token": "user-token", "token_type": "Bearer",
                                             **({"guild": self.token_guild} if self.token_guild else {})})
        if auth == "Bearer user-token":
            if path == "users/@me":
                return httpx.Response(200, json=self.user)
            if path == "users/@me/guilds":
                return httpx.Response(200, json=self.user_guilds)
            return httpx.Response(401, json={})
        assert auth == "Bot fake-token", "the bot's own calls use the bot token"
        if path == "users/@me":
            return httpx.Response(200, json={"id": BOT, "username": "Toll Gate Importer", "bot": True})
        if path == f"guilds/{GUILD}":
            return httpx.Response(200, json=self.guild)
        if path == f"guilds/{GUILD}/channels":
            return httpx.Response(200, json=self.channels)
        if path.startswith(f"guilds/{GUILD}/members/"):
            user = path.rsplit("/", 1)[1]
            if user not in self.members:
                return httpx.Response(404, json={"message": "Unknown Member"})
            return httpx.Response(200, json={"user": {"id": user}, "roles": self.members[user]})
        for channel in self.channels:
            if path == f"channels/{channel['id']}":
                return httpx.Response(200, json=channel)
        if path == f"channels/{CHANNEL}/messages":
            before = int(request.url.params.get("before", 1 << 63))
            limit = int(request.url.params["limit"])
            older = sorted((m for m in self.messages if int(m["id"]) < before), key=lambda m: -int(m["id"]))
            return httpx.Response(200, json=older[:limit])
        return httpx.Response(404, json={"message": f"Unknown {SECRET}"})

    def client(self, **headers) -> httpx.Client:
        return httpx.Client(base_url=API, headers=headers, transport=httpx.MockTransport(self.handler))

    def bot(self) -> DiscordBot:
        return DiscordBot("fake-token", http=self.client(Authorization="Bot fake-token"))


@pytest.fixture
def discord():
    return FakeDiscord()


def digest(discord: FakeDiscord, days=3, delay=24):
    bot = discord.bot()
    start, end = window(NOW, days, delay)
    messages, truncated = bot.messages(CHANNEL, start, end)
    guild = bot.guild(GUILD)
    roles = discord.members
    return build_digest(guild, bot.channel(GUILD, CHANNEL), messages, lambda u: standing(guild, u, roles.get(u, [])),
                        start=start, end=end, window_days=days, delay_hours=delay, fetched_at=NOW, truncated=truncated)


def test_only_the_window_is_read_and_kept_messages_are_in_time_order(discord):
    discord.post(30, "Older thought on AMD.\nStill holding.")
    discord.post(26, "Newer thought on NVDA.\nAdding on dips.")
    discord.post(2, "Too recent: inside the 24-hour delay.\nNot sold yet.")
    discord.post(24 * 5, "Too old: before the 3-day window.\nGone.")
    d = digest(discord)
    assert d.body.index("Older thought") < d.body.index("Newer thought")
    assert "Too recent" not in d.body and "Too old" not in d.body
    assert (d.messages_read, d.messages, d.authors) == (2, 2, 1)
    assert d.meta()["window_start"] == "2026-11-29T18:00:00Z" and d.meta()["window_end"] == "2026-12-02T18:00:00Z"


def test_delay_zero_reads_up_to_now(discord):
    discord.post(2, "Fresh take.\nRight now.")
    assert "Fresh take" in digest(discord, days=1, delay=0).body


def test_bots_system_messages_and_one_liners_are_dropped(discord):
    discord.post(30, "BOT_TEXT\nsecond line", author=BOT)["author"]["bot"] = True
    discord.post(31, "SYSTEM_TEXT\nsecond line", type=7)
    discord.post(32, "ONE_LINER")
    discord.post(33, "WEBHOOK_TEXT\nsecond line", webhook_id="1")
    long = "A long single-paragraph thesis about margins " * 4  # over 100 characters counts as two lines
    discord.post(34, long)
    discord.post(35)
    d = digest(discord)
    for dropped in ("BOT_TEXT", "SYSTEM_TEXT", "ONE_LINER", "WEBHOOK_TEXT"):
        assert dropped not in d.body
    assert "A long single-paragraph thesis" in d.body and "Private desk note" in d.body
    assert (d.messages_read, d.messages) == (6, 2)
    assert "4 dropped" in d.body


def test_top_messages_come_first_by_role_reactions_replies_and_pins_then_the_rest_in_time_order(discord):
    plain = [discord.post(70 - i, f"Plain note {i}.\nNothing special.") for i in range(4)]
    pinned = discord.post(60, "Pinned thesis.\nRead this first.", pinned=True)
    liked = discord.post(50, "Liked chart read.\nBreakout on volume.", reactions=[{"count": 6, "emoji": {"name": "🔥"}}])
    owner = discord.post(40, "Owner update on $NVDA.\nEarnings preview.", author=OWNER)
    asked = discord.post(45, "Question worth answering.\nWhat about margins?")
    for i in range(2):
        discord.post(44 - i, "reply", type=19, message_reference={"message_id": asked["id"]})
    d = digest(discord)
    top, rest = d.body.split("## All other messages, oldest first")
    order = [top.index(m["content"].splitlines()[0]) for m in (liked, pinned, asked, owner)]
    assert order == sorted(order), "6 reactions > pinned (5) > 2 replies (4) > owner (3); plain notes (0) aren't top"
    assert "Ruolan (owner)" in top
    assert [rest.index(m["content"].splitlines()[0]) for m in plain] == sorted(rest.index(m["content"].splitlines()[0]) for m in plain)
    assert "2 replies" in top and "6 reactions" in top and "pinned" in top
    assert not any(m["content"].splitlines()[0] in top for m in plain)


def test_each_message_has_author_timestamp_and_link_and_markup_is_readable(discord):
    m = discord.post(
        30, "**NVDA thesis** | 英伟达观点 <@100000000000000012>\n供应链检查显示超预期 <#100000000000000003> <:rocket:123>",
        author=ANALYST, mentions=[{"id": ANALYST, "username": "ana", "global_name": "Ana"}],
        embeds=[{"type": "article", "url": "https://example.com/nvda", "title": "NVDA supply chain"},
                {"type": "article", "url": "https://example.com/nvda"}],
        attachments=[{"filename": "chart.png", "url": "https://cdn.discordapp.com/secret"}],
    )
    d = digest(discord)
    assert "### Ana (Analyst) · 2026-12-02 12:00 UTC" in d.body
    assert f"Source: https://discord.com/channels/{GUILD}/{CHANNEL}/{m['id']}" in d.body
    assert "> **NVDA thesis** | 英伟达观点 @Ana" in d.body and "> 供应链检查显示超预期 #channel :rocket:" in d.body
    assert d.body.count("Link: NVDA supply chain — https://example.com/nvda") == 1
    assert "Attachment (not included): chart.png" in d.body and "cdn.discordapp.com" not in d.body


def test_a_link_already_in_the_text_is_not_listed_again(discord):
    discord.post(30, "Read this.\nhttps://example.com/a", embeds=[{"url": "https://example.com/a", "title": "A"},
                                                                  {"url": "https://example.com/b", "title": "B"}])
    body = digest(discord).body
    assert "Link: A" not in body and "Link: B — https://example.com/b" in body


def test_tickers_come_from_cashtags_known_symbols_and_company_names():
    assert tickers_in("Long $nvda and AMD, short Tesla; 英伟达 too") == {"NVDA", "AMD", "TSLA"}
    assert tickers_in("The AI API CEO said USD MCP JSON is the MA") == set()
    assert tickers_in("Watching $XYZ.") == {"XYZ"}


def test_tickers_are_ranked_and_in_the_free_metadata(discord):
    discord.post(30, "NVDA and $AMD.\nNVDA again: $NVDA.")
    discord.post(31, "Nvidia supply.\nAlso $TSM.")
    meta = digest(discord).meta()
    assert meta["tickers"] == ["NVDA", "AMD", "TSM"]
    assert SECRET not in str(meta) and "supply" not in str(meta)


def test_pages_until_the_window_starts(discord):
    for i in range(150):
        discord.post(25 + i * 0.3, f"Note {i}.\nSecond line.")
    d = digest(discord)
    assert d.messages == 150 and not d.truncated
    pages = [r for r in discord.requests if r.url.path.endswith("/messages")]
    assert len(pages) == 2 and all(r.url.params["limit"] == "100" for r in pages)


def test_readable_channels_follow_discord_permissions(discord):
    found = discord.bot().readable_channels(GUILD)
    assert [c["name"] for c in found] == ["general", "stock-research"]
    assert found[1]["category"] == "INVESTOR DISCUSSIONS"
    discord.channels[1]["permission_overwrites"] = [{"id": BOT_ROLE, "type": 0, "allow": "0", "deny": str(1 << 16)}]
    assert [c["name"] for c in discord.bot().readable_channels(GUILD)] == ["general"]


@pytest.mark.parametrize("change", [{"guild_id": "100000000000000099"}, {"type": 2}, {"type": 11}])
def test_wrong_server_and_unsupported_channels_are_rejected(discord, change):
    discord.channels[1].update(change)
    with pytest.raises(ImportFailure):
        discord.bot().channel(GUILD, CHANNEL)


@pytest.mark.parametrize("status", [401, 403, 404, 429, 500])
def test_upstream_errors_do_not_expose_response_text(status):
    def handle(request):
        return httpx.Response(status, json={"message": SECRET})

    bot = DiscordBot("fake-token", http=httpx.Client(base_url=API, transport=httpx.MockTransport(handle)))
    with pytest.raises(ImportFailure) as error:
        bot.guild(GUILD)
    assert SECRET not in str(error.value) and "fake-token" not in str(error.value)


def test_foreign_message_is_rejected(discord):
    discord.post(30, channel_id=OTHER_CHANNEL)
    with pytest.raises(ImportFailure, match="different channel"):
        digest(discord)


@pytest.mark.parametrize("guild", ["../other", "1", "abc"])
def test_invalid_ids_rejected_before_network(guild):
    def handle(request):
        raise AssertionError("no request should be made")

    bot = DiscordBot("fake-token", http=httpx.Client(base_url=API, transport=httpx.MockTransport(handle)))
    with pytest.raises(ImportFailure):
        bot.guild(guild)


def test_is_kept_needs_two_lines():
    assert not is_kept(message(1, "one line"))
    assert is_kept(message(1, "line one\nline two"))
    assert not is_kept(message(1, "line one\n\n   \n"))


def test_only_a_trusted_webhook_counts_and_each_name_it_posts_under_is_an_author(discord):
    hook = {"webhook_id": "100000000000000040"}
    discord.post(30, "Maya on $NVDA.\nAdding slowly.", author="100000000000000040", **hook)["author"].update(bot=True, username="Maya")
    discord.post(29, "Dev on $AMD.\nWaiting.", author="100000000000000040", **hook)["author"].update(bot=True, username="Dev")
    discord.post(28, "Stranger webhook.\nIgnore me.", author="100000000000000041", webhook_id="100000000000000041")["author"]["bot"] = True
    bot = discord.bot()
    start, end = window(NOW, 3, 24)
    messages, _ = bot.messages(CHANNEL, start, end)
    guild = bot.guild(GUILD)

    def no_lookups(user_id):
        raise AssertionError("webhook posters have no roles to look up")

    d = build_digest(guild, bot.channel(GUILD, CHANNEL), messages, no_lookups, start=start, end=end, window_days=3,
                     delay_hours=24, fetched_at=NOW, trusted_webhooks=frozenset({"100000000000000040"}))
    assert (d.messages, d.authors) == (2, 2) and "Stranger webhook" not in d.body
    assert "### Maya · " in d.body and "### Dev · " in d.body
    untrusted = build_digest(guild, bot.channel(GUILD, CHANNEL), messages, no_lookups, start=start, end=end,
                             window_days=3, delay_hours=24, fetched_at=NOW)
    assert untrusted.messages == 0
