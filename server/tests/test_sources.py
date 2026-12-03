"""Sources on the dashboard, editing and pausing a listing, the agent's stated question, and platform requests.

Discord and the facilitator are fakes; every test runs on SQLite and on Postgres.
"""

import base64
import json

import pytest

from app.content import content_hash
from tests.test_base import buy
from tests.test_discord_import import GUILD
from tests.test_discord_listings import app, client, clock, discord, facilitator, publish  # noqa: F401 (fixtures)

ALICE = {"X-Test-Writer": "alice"}
BOB = {"X-Test-Writer": "bob"}


def upload(client, title="Frost fans", price="0.40"):
    body = b" ".join(b"word%d" % i for i in range(200))
    response = client.post("/articles", data={"title": title, "price_usd": price},
                           files={"file": ("a.md", body, "text/markdown")}, headers=ALICE)
    assert response.status_code == 201
    return response.json()["id"]


def substack_post(app, title="Halden notes"):
    db = app.state.db
    writer = db.writer_for_auth_user("alice", "alice@example.com")
    db.start_substack_link(writer["id"], handle="halden", publication={"id": 77, "subdomain": "halden", "name": "Halden Notes"},
                           code="tollgate-abc123")
    db.verify_substack_link(writer["id"], 2400)
    article_id = title.lower().replace(" ", "-")
    db.add_imported_article({"id": article_id, "writer_id": writer["id"], "title": title, "abstract": "", "body": "x " * 50,
                             "preview_mode": "w50", "keywords": [], "price_usd_micros": 20_000, "license": "ai-input",
                             "train_price_usd_micros": None, "allowed_agents": ["*"]}, 1)
    return article_id


def price_in_challenge(response) -> int:
    return int(json.loads(base64.b64decode(response.headers["PAYMENT-REQUIRED"]))["accepts"][0]["amount"])


def test_the_dashboard_groups_listings_by_source(app, client, discord):
    channel_id = publish(client, discord).json()["id"]
    file_id = upload(client)
    post_id = substack_post(app)
    buy(app, f"/articles/{channel_id}", headers={"X-Agent-Name": "Claude"})
    sources = client.get("/me/dashboard", headers=ALICE).json()["sources"]
    assert [s["platform"] for s in sources] == ["discord", "substack", "files"]
    server, substack, files = sources
    assert server["key"] == f"discord:{GUILD}" and server["name"] == "Tollgate Investor Community"
    assert server["detail"] == "You own it" and server["connected_as"] == "Ruolan"
    assert [listing["id"] for listing in server["listings"]] == [channel_id]
    channel = server["listings"][0]
    assert (channel["kind"], channel["window_days"], channel["delay_hours"]) == ("channel", 3, 24)
    assert server["reads"] == 1 and server["earned_usd_micros"] == 20_000 and server["last_read_at"]
    assert substack["name"] == "Halden Notes" and [listing["id"] for listing in substack["listings"]] == [post_id]
    assert [listing["id"] for listing in files["listings"]] == [file_id] and files["live"] == 1


def test_a_connected_server_with_nothing_listed_still_shows(client, discord):
    from tests.test_discord_listings import connect

    connect(client, discord)
    sources = client.get("/me/dashboard", headers=ALICE).json()["sources"]
    assert sources[0]["platform"] == "discord" and sources[0]["listings"] == []
    assert sources[-1]["platform"] == "files"


def test_a_price_change_applies_to_the_next_challenge(client):
    article_id = upload(client)
    assert price_in_challenge(client.get(f"/articles/{article_id}")) == 400_000
    response = client.patch(f"/me/listings/{article_id}", json={"price_usd": "0.05", "title": "Frost fans, revised"}, headers=ALICE)
    assert response.status_code == 200 and response.json()["price_usd"] == "0.05"
    assert response.json()["title"] == "Frost fans, revised"
    assert price_in_challenge(client.get(f"/articles/{article_id}")) == 50_000


def test_a_paused_listing_is_hidden_and_cannot_be_bought(app, client, facilitator):
    article_id = upload(client)
    assert client.patch(f"/me/listings/{article_id}", json={"paused": True}, headers=ALICE).json()["paused"] is True
    assert client.get("/catalog").json()["articles"] == []
    assert client.get(f"/catalog/{article_id}").status_code == 404
    response = client.get(f"/articles/{article_id}")
    assert response.status_code == 404 and response.json()["error"] == "not_for_sale"
    assert "PAYMENT-REQUIRED" not in response.headers
    assert buy(app, f"/articles/{article_id}").status_code == 404 and facilitator.settled == []
    pieces = client.get("/me/dashboard", headers=ALICE).json()["pieces"]
    assert pieces[0]["paused"] is True, "the owner still sees it"
    client.patch(f"/me/listings/{article_id}", json={"paused": False}, headers=ALICE)
    assert client.get(f"/articles/{article_id}").status_code == 402


def test_only_the_owner_can_edit(client):
    article_id = upload(client)
    assert client.patch(f"/me/listings/{article_id}", json={"paused": True}, headers=BOB).status_code == 404
    assert client.patch("/me/listings/nope", json={"paused": True}, headers=ALICE).status_code == 404


@pytest.mark.parametrize("body", [{"price_usd": "-1"}, {"allowed_agents": []}, {"window_days": 0}, {"delay_hours": 200}])
def test_bad_edits_are_refused(client, body):
    article_id = upload(client)
    assert client.patch(f"/me/listings/{article_id}", json=body, headers=ALICE).status_code == 422


def test_who_can_buy(client):
    article_id = upload(client)
    client.patch(f"/me/listings/{article_id}", json={"allowed_agents": ["Claude"]}, headers=ALICE)
    assert client.get(f"/articles/{article_id}", headers={"X-Agent-Name": "GPT"}).status_code == 403
    assert client.get(f"/articles/{article_id}", headers={"X-Agent-Name": "Claude"}).status_code == 402


def test_a_window_change_rereads_the_channel(client, discord):
    article_id = publish(client, discord).json()["id"]
    response = client.patch(f"/me/listings/{article_id}", json={"window_days": 1, "delay_hours": 0}, headers=ALICE)
    assert response.status_code == 200
    item = client.get(f"/catalog/{article_id}").json()  # the last 24 hours: the fixture's messages are older
    assert (item["discord"]["window_days"], item["discord"]["delay_hours"], item["discord"]["messages"]) == (1, 0, 0)
    file_id = upload(client, "Plain file")
    assert client.patch(f"/me/listings/{file_id}", json={"window_days": 2}, headers=ALICE).status_code == 422


def test_the_agents_question_is_shown_to_the_owner_and_signed(app, client):
    article_id = upload(client)
    asked = "What do  Halden orchards\ndo about frost?"
    paid = buy(app, f"/articles/{article_id}", headers={"X-Agent-Name": "Claude", "X-Agent-Purpose": asked}).json()
    assert paid["receipt"]["payload"]["purpose"] == "What do Halden orchards do about frost?"
    assert paid["receipt"]["payload"]["content_hash"] == content_hash(paid["body"])
    latest = client.get("/me/dashboard", headers=ALICE).json()["recent"][0]
    assert latest["purpose"] == "What do Halden orchards do about frost?" and latest["article_id"] == article_id
    assert latest["receipt"]["payload"]["tx_hash"] == latest["tx_hash"]
    plain = buy(app, f"/articles/{article_id}").json()
    assert "purpose" not in plain["receipt"]["payload"]


def test_owners_can_ask_for_the_next_platform(client):
    assert client.post("/me/source-interest", json={"platform": "Telegram"}, headers=ALICE).json() == {"platforms": ["telegram"]}
    client.post("/me/source-interest", json={"platform": "telegram"}, headers=ALICE)
    client.post("/me/source-interest", json={"platform": "slack"}, headers=ALICE)
    assert client.get("/me/dashboard", headers=ALICE).json()["interest"] == ["slack", "telegram"]
    assert client.post("/me/source-interest", json={"platform": "myspace"}, headers=ALICE).status_code == 422
