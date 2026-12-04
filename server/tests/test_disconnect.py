"""Disconnecting a source and connecting it again.

Disconnecting forgets the connection and takes the source's listings out of the catalog. The account,
the balance, the sales and every receipt stay. Connecting again and publishing the same channel or
post relists the same listing, so there is no duplicate and its earlier sales stay with it.

Discord, Substack and the facilitator are fakes; every test runs on SQLite and on Postgres.
"""

from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from tests import test_substack
from tests.test_base import buy
from tests.test_discord_import import CHANNEL, GUILD
from tests.test_discord_listings import app, client, clock, connect, discord, facilitator, publish  # noqa: F401 (fixtures)

ALICE = {"X-Test-Writer": "alice"}
BOB = {"X-Test-Writer": "bob"}


def dashboard(client, headers=ALICE):
    return client.get("/me/dashboard", headers=headers).json()


def catalog_ids(client):
    return [a["id"] for a in client.get("/catalog").json()["articles"]]


# --- Discord ---


def test_disconnecting_a_server_takes_its_channel_off_sale_and_keeps_its_sales(app, client, discord, facilitator):
    article_id = publish(client, discord).json()["id"]
    assert buy(app, f"/articles/{article_id}", headers={"X-Agent-Name": "Claude"}).status_code == 200
    before = dashboard(client)

    response = client.delete(f"/me/discord/servers/{GUILD}", headers=ALICE)
    assert response.status_code == 200 and response.json()["paused"] == [article_id]

    assert client.get("/me/discord", headers=ALICE).json()["servers"] == []
    assert article_id not in catalog_ids(client)
    assert client.get(f"/articles/{article_id}").status_code == 404, "no challenge, nothing charged"
    after = dashboard(client)
    assert after["balance_usd_micros"] == before["balance_usd_micros"] == 20_000
    assert after["totals"] == before["totals"] and after["recent"] == before["recent"], "sales and receipts stay"
    server = after["sources"][0]
    assert (server["platform"], server["connected"], server["detail"]) == ("discord", False, "Disconnected")
    assert server["listings"][0]["id"] == article_id and server["listings"][0]["paused"] is True
    assert server["reads"] == 1 and server["earned_usd_micros"] == 20_000


def test_a_disconnected_channel_cannot_be_unpaused_until_the_server_is_connected_again(client, discord):
    article_id = publish(client, discord).json()["id"]
    client.delete(f"/me/discord/servers/{GUILD}", headers=ALICE)
    response = client.patch(f"/me/listings/{article_id}", json={"paused": False}, headers=ALICE)
    assert response.status_code == 409 and "Connect this Discord server again" in response.json()["detail"]
    assert client.get(f"/articles/{article_id}").status_code == 404


def test_reconnecting_and_publishing_the_same_channel_relists_it_with_its_sales(app, client, discord, facilitator):
    article_id = publish(client, discord, window_days=14, delay_hours=0).json()["id"]
    buy(app, f"/articles/{article_id}", headers={"X-Agent-Name": "Claude"})
    client.delete(f"/me/discord/servers/{GUILD}", headers=ALICE)

    assert connect(client, discord).status_code == 200
    channels = client.get(f"/me/discord/servers/{GUILD}/channels", headers=ALICE).json()["channels"]
    channel = next(c for c in channels if c["id"] == CHANNEL)
    assert channel["article_id"] == article_id
    relist = channel["relist"]
    assert (relist["article_id"], relist["window_days"], relist["delay_hours"], relist["price_usd"]) == (article_id, 14, 0, "0.02")
    assert relist["title"] == "Tollgate Investor Community · #stock-research" and relist["summary"]

    again = publish(client, discord, title="Investor chat, again", price_usd="0.03", window_days=14, delay_hours=0)
    assert again.status_code == 201 and again.json()["id"] == article_id, "the same listing, not a new one"
    assert again.json()["title"] == "Investor chat, again" and again.json()["price_usd"] == "0.03"
    assert len(app.state.db.discord_listings()) == 1
    assert catalog_ids(client).count(article_id) == 1
    assert client.get(f"/articles/{article_id}").status_code == 402
    server = dashboard(client)["sources"][0]
    assert server["connected"] is True and server["live"] == 1
    assert [listing["id"] for listing in server["listings"]] == [article_id]
    assert server["reads"] == 1 and server["earned_usd_micros"] == 20_000, "earlier sales still show"
    assert buy(app, f"/articles/{article_id}", headers={"X-Agent-Name": "Claude"}).status_code == 200
    assert dashboard(client)["balance_usd_micros"] == 50_000


def test_a_live_channel_is_still_listed_once(client, discord):
    publish(client, discord)
    assert publish(client, discord, title="Again").status_code == 409


def test_another_writer_cannot_relist_or_disconnect_someone_elses_channel(client, discord):
    article_id = publish(client, discord).json()["id"]
    client.delete(f"/me/discord/servers/{GUILD}", headers=ALICE)
    assert client.delete(f"/me/discord/servers/{GUILD}", headers=BOB).status_code == 403
    assert connect(client, discord, writer="bob").status_code == 200
    channels = client.get(f"/me/discord/servers/{GUILD}/channels", headers=BOB).json()["channels"]
    assert next(c for c in channels if c["id"] == CHANNEL)["relist"] is None
    body = {"guild_id": GUILD, "channel_id": CHANNEL, "title": "Mine now", "summary": "x", "price_usd": "0.02",
            "window_days": 3, "delay_hours": 24, "confirm_rights": True}
    assert client.post("/me/discord/listings", json=body, headers=BOB).status_code == 409
    assert client.get(f"/articles/{article_id}").status_code == 404


def test_toll_gate_stops_reading_a_disconnected_channel(app, client, discord, clock):
    article_id = publish(client, discord).json()["id"]
    client.delete(f"/me/discord/servers/{GUILD}", headers=ALICE)
    discord.post(25, "TSLA delivery math.\nLooks light.")
    clock.now += timedelta(minutes=6)
    client.get("/catalog")  # would start a refresh of stale metadata, but not for a disconnected server
    assert "TSLA" not in app.state.db.discord_listing(article_id)["meta"]["tickers"]


# --- Substack ---


@pytest.fixture
def sub(tmp_path, database, monkeypatch):
    """A client on an app with fake Substack, and the fake."""
    import httpx

    from app import config
    from app.main import create_app
    from app.substack import SubstackClient
    from tests.test_base import FakeFacilitator

    monkeypatch.setattr(config, "PAYMENT_RAIL", "base")
    (tmp_path / "c").mkdir()
    fake = test_substack.FakeSubstack()
    app = create_app(base_facilitator=FakeFacilitator(), database=database, content_dir=tmp_path / "c",
                     auth=test_substack.HeaderAuth(), substack=SubstackClient(httpx.MockTransport(fake.handler)))
    yield TestClient(app), fake
    app.state.db.close()


def test_disconnecting_substack_takes_its_posts_off_sale_and_verifying_again_relists_them(sub):
    client, fake = sub
    headers = test_substack.verified(client, fake)
    [article] = client.post("/me/substack/import", json={"post_ids": [1], "price_usd": "0.03"}, headers=headers).json()["created"]

    assert client.delete("/me/substack", headers=headers).json()["paused"] == [article["id"]]
    assert client.get("/me/substack", headers=headers).json() == {"linked": False}
    assert article["id"] not in catalog_ids(client)
    assert client.get(f"/articles/{article['id']}").status_code == 404
    source = next(s for s in dashboard(client, headers)["sources"] if s["platform"] == "substack")
    assert (source["connected"], source["detail"]) == (False, "Disconnected")
    blocked = client.patch(f"/me/listings/{article['id']}", json={"paused": False}, headers=headers)
    assert blocked.status_code == 409 and "Connect your Substack again" in blocked.json()["detail"]

    test_substack.verified(client, fake)  # a new code in the bio, verified again
    posts = {p["id"]: p for p in client.get("/me/substack/posts", headers=headers).json()["posts"]}
    assert posts[1]["article_id"] == article["id"] and posts[1]["paused"] is True
    again = client.post("/me/substack/import", json={"post_ids": [1], "price_usd": "0.02"}, headers=headers).json()
    assert [a["id"] for a in again["created"]] == [article["id"]] and again["created"][0]["price_usd"] == "0.02"
    assert catalog_ids(client).count(article["id"]) == 1
    assert client.get(f"/articles/{article['id']}").status_code == 402
    source = next(s for s in dashboard(client, headers)["sources"] if s["platform"] == "substack")
    assert source["connected"] is True and source["live"] == 1


def test_disconnecting_substack_when_nothing_is_connected_is_a_404(sub):
    client, _ = sub
    assert client.delete("/me/substack", headers=ALICE).status_code == 404
