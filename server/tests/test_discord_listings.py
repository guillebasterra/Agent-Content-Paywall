"""Selling a Discord channel end to end: connect with Discord, pick a channel, preview, publish, then
agents find it, get a 402 with no message text, and pay for the live window.

Discord is FakeDiscord and the facilitator is fake, so there's no network and no money. Every test
runs on SQLite and on Postgres.
"""

import base64
import json
from datetime import timedelta
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi.testclient import TestClient

from app import config
from app.content import content_hash
from app.discord_listings import DiscordChannels
from app.discord_oauth import DiscordOAuth
from app.main import create_app
from app.receipts import verify
from tests.test_base import FakeFacilitator, buy
from tests.test_discord_import import CHANNEL, GUILD, NOW, OTHER_CHANNEL, SECRET, FakeDiscord
from tests.test_mcp import session, text
from tests.test_substack import HeaderAuth

REDIRECT = "http://localhost:3000/upload/discord/callback"


class Clock:
    def __init__(self):
        self.now = NOW

    def __call__(self):
        return self.now


@pytest.fixture
def discord():
    fake = FakeDiscord()
    fake.post(30, SECRET, reactions=[{"count": 3, "emoji": {"name": "🔥"}}])
    fake.post(28, "AMD looks extended here.\nTrimming into strength.")
    fake.post(27, "ok")  # a one-liner: dropped
    return fake


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def facilitator():
    return FakeFacilitator()


@pytest.fixture
def app(monkeypatch, tmp_path, database, discord, clock, facilitator):
    monkeypatch.setattr(config, "PAYMENT_RAIL", "base")
    monkeypatch.setattr(config, "PUBLIC_URL", "https://tollgate.example")
    folder = tmp_path / "empty"
    folder.mkdir()
    channels = DiscordChannels(None, discord.bot(), clock=clock, spawn=lambda job: job())
    oauth = DiscordOAuth("1577075916998312037", "client-secret", REDIRECT, b"k" * 32,
                         http=discord.client(), clock=lambda: clock().timestamp())
    app = create_app(base_facilitator=facilitator, database=database, content_dir=folder, auth=HeaderAuth(),
                     discord=channels, discord_oauth=oauth)
    channels.db = app.state.db
    yield app
    app.state.db.close()


@pytest.fixture
def client(app):
    return TestClient(app)


def connect(client, discord, writer="alice") -> dict:
    url = client.post("/me/discord/authorize", headers={"X-Test-Writer": writer}).json()["url"]
    state = parse_qs(urlsplit(url).query)["state"][0]
    discord.codes.add(f"code-{state}")
    return client.post("/me/discord/connect", json={"code": f"code-{state}", "state": state}, headers={"X-Test-Writer": writer})


def publish(client, discord, **changes):
    assert connect(client, discord).status_code == 200
    body = {"guild_id": GUILD, "channel_id": CHANNEL, "title": "Tollgate Investor Community · #stock-research",
            "summary": "Analyst notes and theses from a private investing community.", "price_usd": "0.02",
            "window_days": 3, "delay_hours": 24, "confirm_rights": True, **changes}
    return client.post("/me/discord/listings", json=body, headers={"X-Test-Writer": "alice"})


# --- connecting a server ---


def test_authorize_asks_discord_for_identify_guilds_and_the_bot_with_read_only_permissions(client):
    url = urlsplit(client.post("/me/discord/authorize").json()["url"])
    query = {k: v[0] for k, v in parse_qs(url.query).items()}
    assert url.netloc == "discord.com" and url.path == "/oauth2/authorize"
    assert query["scope"] == "identify guilds bot" and query["permissions"] == "66560"
    assert query["redirect_uri"] == REDIRECT and query["response_type"] == "code"
    assert "client-secret" not in url.geturl()


def test_the_owner_connects_their_server(client, discord):
    response = connect(client, discord)
    assert response.status_code == 200
    assert response.json() == {"guild_id": GUILD, "guild_name": "Tollgate Investor Community", "access": "owner",
                               "discord_username": "Ruolan"}
    status = client.get("/me/discord").json()
    assert status["available"] and [s["guild_id"] for s in status["servers"]] == [GUILD]
    assert "user-token" not in json.dumps(status)


def test_manage_server_is_enough(client, discord):
    discord.user_guilds = [{"id": GUILD, "name": "Tollgate Investor Community", "owner": False, "permissions": str(1 << 5)}]
    assert connect(client, discord).json()["access"] == "manage_server"


@pytest.mark.parametrize("permissions", ["0", str(1 << 13)])  # nothing, or Manage Messages only
def test_a_member_without_manage_server_is_told_why(client, discord, permissions):
    discord.user_guilds = [{"id": GUILD, "name": "Tollgate Investor Community", "owner": False, "permissions": permissions}]
    response = connect(client, discord)
    assert response.status_code == 403
    assert "not the owner of Tollgate Investor Community" in response.json()["detail"]
    assert "Manage Server" in response.json()["detail"]
    assert client.get("/me/discord").json()["servers"] == []


def test_no_server_picked_on_discord(client, discord):
    discord.token_guild = None
    response = connect(client, discord)
    assert response.status_code == 403 and "No server was picked" in response.json()["detail"]


def test_a_sign_in_started_by_another_writer_is_refused(client, discord):
    url = client.post("/me/discord/authorize", headers={"X-Test-Writer": "mallory"}).json()["url"]
    state = parse_qs(urlsplit(url).query)["state"][0]
    response = client.post("/me/discord/connect", json={"code": "good-code", "state": state}, headers={"X-Test-Writer": "alice"})
    assert response.status_code == 403 and "someone else" in response.json()["detail"]
    assert "good-code" in discord.codes, "the code is never exchanged"


def test_an_expired_sign_in_is_refused(client, discord, clock):
    url = client.post("/me/discord/authorize").json()["url"]
    state = parse_qs(urlsplit(url).query)["state"][0]
    clock.now += timedelta(minutes=11)
    response = client.post("/me/discord/connect", json={"code": "good-code", "state": state})
    assert response.status_code == 403 and "expired" in response.json()["detail"]


def test_channels_need_a_connected_server_and_list_only_readable_ones(client, discord):
    assert client.get(f"/me/discord/servers/{GUILD}/channels").status_code == 403
    connect(client, discord)
    data = client.get(f"/me/discord/servers/{GUILD}/channels").json()
    assert [c["name"] for c in data["channels"]] == ["general", "stock-research"]
    assert data["channels"][1] == {"id": CHANNEL, "name": "stock-research", "category": "INVESTOR DISCUSSIONS", "article_id": None,
                                 "relist": None}
    assert client.get(f"/me/discord/servers/{GUILD}/channels", headers={"X-Test-Writer": "bob"}).status_code == 403


def test_preview_shows_what_an_agent_would_get_with_the_counts(client, discord):
    connect(client, discord)
    data = client.post("/me/discord/preview", json={"guild_id": GUILD, "channel_id": CHANNEL}).json()
    assert data["title"] == "Tollgate Investor Community · #stock-research"
    assert (data["messages_read"], data["messages"], data["authors"]) == (3, 2, 1)
    assert data["tickers"] == ["AMD", "NVDA"] or data["tickers"] == ["NVDA", "AMD"]
    assert "Private desk note" in data["body"] and "\n> ok" not in data["body"]
    assert (data["window_days"], data["delay_hours"]) == (3, 24)


@pytest.mark.parametrize("change", [{"window_days": 0}, {"window_days": 15}, {"delay_hours": -1}, {"delay_hours": 169}])
def test_window_settings_are_bounded(client, discord, change):
    connect(client, discord)
    body = {"guild_id": GUILD, "channel_id": CHANNEL, **change}
    assert client.post("/me/discord/preview", json=body).status_code == 422


# --- publishing ---


def test_publishing_needs_the_rights_confirmation(client, discord):
    response = publish(client, discord, confirm_rights=False)
    assert response.status_code == 422 and "right to sell" in response.json()["detail"]


def test_a_channel_is_listed_once(client, discord):
    assert publish(client, discord).status_code == 201
    again = publish(client, discord, title="Again")
    assert again.status_code == 409


def test_published_channel_is_in_the_catalog_with_metadata_only(client, discord):
    created = publish(client, discord)
    assert created.status_code == 201
    item = created.json()
    assert item["source"] == "discord" and item["preview"] == "" and item["preview_mode"] == "none"
    assert item["license"] == "ai-input" and item["price_usd"] == "0.02"
    assert item["discord"]["community"] == "Tollgate Investor Community" and item["discord"]["channel"] == "stock-research"
    assert item["discord"]["messages"] == 2 and item["discord"]["authors"] == 1
    assert "NVDA" in item["discord"]["tickers"] and "NVDA" in item["keywords"]
    assert item["abstract"] == "Analyst notes and theses from a private investing community."
    for public in (item, client.get("/catalog").json(), client.get(f"/catalog/{item['id']}").json()):
        dumped = json.dumps(public, ensure_ascii=False)
        assert "Private desk note" not in dumped and "Trimming into strength" not in dumped
    listed = client.get(f"/me/discord/servers/{GUILD}/channels").json()["channels"]
    assert next(c for c in listed if c["id"] == CHANNEL)["article_id"] == item["id"]
    piece = client.get("/me/dashboard").json()["pieces"][0]
    assert piece["discord"]["channel"] == "stock-research"


def test_agents_find_it_by_ticker_through_the_mcp_without_message_text(app, client, discord):
    article_id = publish(client, discord).json()["id"]

    async def discover(mcp):
        question = "What's the Tollgate Investor Community saying about $NVDA this week?"
        return (text(await mcp.call_tool("search_catalog", {"query": question})),
                text(await mcp.call_tool("search_catalog", {"query": "NVDA"})),
                text(await mcp.call_tool("get_article", {"id": article_id})))

    question, ticker, details = session(app, discover)
    assert question["articles"][0]["id"] == article_id and ticker["articles"][0]["id"] == article_id
    found = ticker["articles"][0]
    assert found["discord"]["tickers"] and found["preview"] == ""
    assert found["payment"]["maxAmountPerRequest"] == 20_000
    for public in (question, ticker, details):
        assert "Private desk note" not in json.dumps(public, ensure_ascii=False)


def test_an_unpaid_read_is_a_402_with_no_message_text(client, discord):
    article_id = publish(client, discord).json()["id"]
    requests_before = len(discord.requests)
    response = client.get(f"/articles/{article_id}")
    assert response.status_code == 402
    challenge = base64.b64decode(response.headers["PAYMENT-REQUIRED"]).decode()
    for part in (response.text, challenge):
        assert "Private desk note" not in part and "Trimming" not in part
    assert len(discord.requests) == requests_before, "no Discord read before payment"


# --- paid reads ---


def test_a_paid_read_returns_the_current_window_and_new_messages_show_up_next_time(app, client, discord, facilitator):
    article_id = publish(client, discord).json()["id"]
    first = buy(app, f"/articles/{article_id}")
    assert first.status_code == 200
    data = first.json()
    assert "Private desk note" in data["body"] and data["window"]["live"] is True
    assert data["content_hash"] == content_hash(data["body"])
    key = client.get("/.well-known/tollgate-receipt-key").json()["public_key"]
    receipt = data["receipt"]
    assert verify(receipt, key)
    assert receipt["payload"]["content_hash"] == content_hash(data["body"])
    assert receipt["payload"]["window"] == {k: data["window"][k] for k in ("start", "end", "fetched_at", "live")}

    discord.post(25, "New: $NVDA guide raised.\nAdding here.")
    second = buy(app, f"/articles/{article_id}")
    assert "guide raised" in second.json()["body"] and "guide raised" not in data["body"]
    assert second.json()["receipt"]["payload"]["content_hash"] == content_hash(second.json()["body"])
    assert len(facilitator.settled) == 2
    assert app.state.db.writer_balance(app.state.db.discord_listing(article_id)["writer_id"]) == 40_000


def test_with_discord_down_a_read_serves_the_last_good_copy_and_says_so(app, client, discord, facilitator, clock):
    article_id = publish(client, discord).json()["id"]
    discord.down = True
    clock.now += timedelta(hours=1)
    response = buy(app, f"/articles/{article_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["window"]["live"] is False and "couldn't be reached" in data["window"]["notice"]
    assert data["body"].startswith("Note: Discord couldn't be reached") and "Private desk note" in data["body"]
    assert data["receipt"]["payload"]["content_hash"] == content_hash(data["body"])
    assert data["receipt"]["payload"]["window"]["live"] is False
    assert len(facilitator.settled) == 1


def test_with_discord_down_and_no_copy_worth_selling_the_read_fails_before_any_money_moves(app, client, discord, facilitator):
    discord.messages.clear()  # published while the window was empty, so the saved copy has nothing in it
    article_id = publish(client, discord).json()["id"]
    discord.down = True
    response = buy(app, f"/articles/{article_id}")
    assert response.status_code == 503 and "not charged" in response.json()["detail"]
    assert facilitator.settled == [] and app.state.db.recent() == []


def test_an_empty_window_is_not_sold(app, client, discord, facilitator, clock):
    article_id = publish(client, discord).json()["id"]
    clock.now += timedelta(days=5)  # every message has left the window
    response = buy(app, f"/articles/{article_id}")
    assert response.status_code == 409 and "nothing to sell" in response.json()["detail"]
    assert facilitator.settled == []
    assert client.get(f"/catalog/{article_id}").json()["discord"]["messages"] == 0


def test_the_free_metadata_refreshes_when_it_is_a_few_minutes_old(client, discord, clock):
    article_id = publish(client, discord).json()["id"]
    discord.post(25, "TSLA delivery math.\nLooks light.")
    assert client.get(f"/catalog/{article_id}").json()["discord"]["messages"] == 2
    clock.now += timedelta(minutes=6)
    client.get("/catalog")  # starts the refresh (inline here; a background thread in the app)
    item = client.get(f"/catalog/{article_id}").json()
    assert item["discord"]["messages"] == 3 and "TSLA" in item["discord"]["tickers"] and "TSLA" in item["keywords"]
    assert client.get("/catalog", params={"q": "TSLA"}).json()["articles"][0]["id"] == article_id


def test_other_articles_are_unchanged(app, client, discord):
    publish(client, discord)
    uploaded = client.post("/articles", data={"title": "Frost fans", "price_usd": "0.40"},
                           files={"file": ("a.md", b" ".join(b"word%d" % i for i in range(200)), "text/markdown")})
    assert uploaded.status_code == 201 and uploaded.json()["source"] == "article" and uploaded.json()["discord"] is None
    paid = buy(app, "/articles/frost-fans").json()
    assert "window" not in paid and paid["receipt"]["payload"]["content_hash"] == content_hash(paid["body"])
    assert "window" not in paid["receipt"]["payload"]


def test_discord_routes_are_writer_only_and_need_configuration(monkeypatch, tmp_path, database):
    monkeypatch.setattr(config, "PAYMENT_RAIL", "base")
    folder = tmp_path / "empty"
    folder.mkdir()
    app = create_app(base_facilitator=FakeFacilitator(), database=database, content_dir=folder)
    try:
        client = TestClient(app)
        assert client.get("/me/discord").json()["available"] is False
        response = client.post("/me/discord/authorize")
        assert response.status_code == 503 and "DISCORD_CLIENT_ID" in response.json()["detail"]
    finally:
        app.state.db.close()


def test_another_writer_cannot_preview_or_publish_a_server_they_did_not_connect(client, discord):
    connect(client, discord)
    body = {"guild_id": GUILD, "channel_id": OTHER_CHANNEL}
    assert client.post("/me/discord/preview", json=body, headers={"X-Test-Writer": "bob"}).status_code == 403
