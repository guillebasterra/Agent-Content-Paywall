"""Substack import: ownership by a code in the profile bio, then free posts become articles.

Substack is faked with httpx.MockTransport, so nothing here touches the network.
"""

import asyncio

import httpx
import pytest
from fastapi.testclient import TestClient
from starlette.requests import Request

from app import config
from app.main import create_app
from app.substack import SubstackClient, SubstackError, html_to_text, owned_publications, parse_handle
from tests.test_base import FakeFacilitator

POST_HTML = (
    "<p>Frost fans start at <strong>2.4 °C</strong>.</p>"
    '<div class="captioned-image-container"><figure><img src="x.png"><figcaption>A fan</figcaption></figure></div>'
    "<h2>Why that number</h2><ul><li>Inversion layer</li><li>Bud stage</li></ul>"
    '<div class="subscription-widget-wrap"><p>Subscribe to get posts</p></div>'
    '<p><span class="mention-wrap" data-attrs="{&quot;name&quot;:&quot;Ana Ruiz&quot;}"></span> measured it.</p>'
    "<blockquote><p>Every degree matters.</p></blockquote>"
)


class FakeSubstack:
    """substack.com and halden.substack.com, enough of them for the import flow."""

    def __init__(self):
        self.bio = "Orchard notes."
        self.roles = [{"role": "admin", "publication": {"id": 77, "subdomain": "halden", "name": "Halden Notes"}}]
        self.requests: list[str] = []
        self.posts = [
            {"id": 1, "publication_id": 77, "title": "Frost fans", "subtitle": "When to run them", "slug": "frost-fans",
             "audience": "everyone", "type": "newsletter", "post_date": "2026-11-01T00:00:00Z", "wordcount": 40,
             "postTags": [{"name": "orchards"}]},
            {"id": 2, "publication_id": 77, "title": "Members only", "slug": "members-only", "audience": "only_paid",
             "type": "newsletter", "post_date": "2026-11-02T00:00:00Z"},
            {"id": 3, "publication_id": 77, "title": "A podcast", "slug": "a-podcast", "audience": "everyone",
             "type": "podcast", "post_date": "2026-11-03T00:00:00Z"},
        ]

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(str(request.url))
        host, path = request.url.host, request.url.path
        if host == "substack.com" and path == "/api/v1/user/halden/public_profile":
            return httpx.Response(200, json={"id": 9, "handle": "halden", "bio": self.bio,
                                             "rough_num_free_subscribers_int": 2400, "publicationUsers": self.roles})
        if host == "substack.com" and path.startswith("/api/v1/user/"):
            return httpx.Response(404, json={})
        if host == "halden.substack.com" and path == "/api/v1/archive":
            # Two pages, like Substack's cursor pagination.
            assert int(request.url.params["limit"]) <= 25
            if request.url.params.get("cursor") == "page-2":
                return httpx.Response(200, json={"posts": self.posts[2:], "nextCursor": None})
            return httpx.Response(200, json={"posts": self.posts[:2], "nextCursor": "page-2"})
        if host == "halden.substack.com" and path.startswith("/api/v1/posts/"):
            slug = path.rsplit("/", 1)[1]
            post = next((p for p in self.posts if p["slug"] == slug), None)
            if not post:
                return httpx.Response(404, json={})
            body = POST_HTML if post["audience"] == "everyone" else "<p>Teaser only</p>"
            return httpx.Response(200, json={**post, "body_html": body})
        return httpx.Response(404, json={})


class HeaderAuth:
    """Any writer, picked by a header, so tests can act as two people."""

    def writer(self, request: Request) -> dict:
        who = request.headers.get("X-Test-Writer", "alice")
        return request.app.state.db.writer_for_auth_user(who, f"{who}@example.com")


@pytest.fixture
def fake():
    return FakeSubstack()


@pytest.fixture
def app(tmp_path, database, fake, monkeypatch):
    monkeypatch.setattr(config, "PAYMENT_RAIL", "base")
    (tmp_path / "c").mkdir()
    app = create_app(
        base_facilitator=FakeFacilitator(), database=database, content_dir=tmp_path / "c",
        auth=HeaderAuth(), substack=SubstackClient(httpx.MockTransport(fake.handler)),
    )
    yield app
    app.state.db.close()


@pytest.fixture
def client(app):
    return TestClient(app)


def verified(client, fake, who="alice"):
    headers = {"X-Test-Writer": who}
    code = client.post("/me/substack/link", json={"handle": "@halden"}, headers=headers).json()["code"]
    fake.bio = f"Orchard notes. {code}"
    assert client.post("/me/substack/verify", headers=headers).status_code == 200
    return headers


# --- pure helpers ---

@pytest.mark.parametrize("raw", ["halden", "@halden", " @halden ", "https://substack.com/@halden", "substack.com/@halden/"])
def test_handles_in_any_common_form(raw):
    assert parse_handle(raw) == "halden"


@pytest.mark.parametrize("raw", ["", "a b", "../admin", "halden.substack.com/p/x", "https://evil.example/@halden"])
def test_rejects_anything_but_a_handle(raw):
    with pytest.raises(SubstackError):
        parse_handle(raw)


def test_only_admin_roles_with_a_safe_subdomain_count_as_owned():
    profile = {"publicationUsers": [
        {"role": "admin", "publication": {"id": 1, "subdomain": "mine", "name": "Mine"}},
        {"role": "contributor", "publication": {"id": 2, "subdomain": "theirs", "name": "Theirs"}},
        {"role": "admin", "publication": {"id": 3, "subdomain": "evil.example.com/x", "name": "Bad"}},
    ]}
    assert [p["subdomain"] for p in owned_publications(profile)] == ["mine"]


def test_html_becomes_readable_text_without_substack_widgets():
    text = html_to_text(POST_HTML)
    assert text.startswith("Frost fans start at 2.4 °C.")
    assert "### Why that number" in text and "- Inversion layer\n- Bud stage" in text
    assert "Ana Ruiz measured it." in text and "> Every degree matters." in text
    assert "Subscribe" not in text and "A fan" not in text and "x.png" not in text


def test_redirects_are_not_followed():
    def handler(request):
        return httpx.Response(302, headers={"Location": "http://169.254.169.254/"})

    with pytest.raises(SubstackError):
        asyncio.run(SubstackClient(httpx.MockTransport(handler)).profile("halden"))


# --- linking and verifying ---

def test_link_issues_a_code_for_the_one_publication(client):
    data = client.post("/me/substack/link", json={"handle": "substack.com/@halden"}).json()
    assert data["linked"] and not data["verified"]
    assert data["publication"] == {"name": "Halden Notes", "subdomain": "halden"}
    assert data["code"].startswith("tollgate-") and len(data["code"]) == 15


def test_several_publications_ask_which_one(client, fake):
    fake.roles.append({"role": "admin", "publication": {"id": 78, "subdomain": "second", "name": "Second"}})
    assert client.post("/me/substack/link", json={"handle": "halden"}).json()["choose"] == [
        {"name": "Halden Notes", "subdomain": "halden"}, {"name": "Second", "subdomain": "second"},
    ]
    chosen = client.post("/me/substack/link", json={"handle": "halden", "subdomain": "second"}).json()
    assert chosen["publication"]["subdomain"] == "second"


def test_a_handle_that_admins_nothing_cannot_link(client, fake):
    fake.roles = [{"role": "contributor", "publication": {"id": 77, "subdomain": "halden", "name": "Halden Notes"}}]
    response = client.post("/me/substack/link", json={"handle": "halden"})
    assert response.status_code == 422 and "admin" in response.json()["detail"]


def test_unknown_handle_is_a_clear_error(client):
    response = client.post("/me/substack/link", json={"handle": "nobody"})
    assert response.status_code == 422 and "no Substack account with the handle @nobody" in response.json()["detail"]


def test_verify_needs_the_code_in_the_bio(client, fake):
    code = client.post("/me/substack/link", json={"handle": "halden"}).json()["code"]
    missing = client.post("/me/substack/verify")
    assert missing.status_code == 422 and code in missing.json()["detail"]
    fake.bio = f"Orchard notes. {code.upper()}"  # case doesn't matter
    data = client.post("/me/substack/verify").json()
    assert data["verified"] and data["readers"] == 2400


def test_verify_fails_if_admin_rights_are_gone(client, fake):
    code = client.post("/me/substack/link", json={"handle": "halden"}).json()["code"]
    fake.bio, fake.roles = code, []
    assert client.post("/me/substack/verify").status_code == 422


def test_a_new_code_unverifies_until_checked_again(client, fake):
    verified(client, fake)
    data = client.post("/me/substack/link", json={"handle": "halden"}).json()
    assert not data["verified"]


# --- posts and import ---

def test_posts_need_a_verified_account(client):
    client.post("/me/substack/link", json={"handle": "halden"})
    assert client.get("/me/substack/posts").status_code == 403


def test_posts_list_marks_what_can_be_imported(client, fake):
    headers = verified(client, fake)
    posts = {p["id"]: p for p in client.get("/me/substack/posts", headers=headers).json()["posts"]}
    assert posts[1]["importable"] and not posts[2]["importable"] and not posts[3]["importable"]
    assert posts[1]["title"] == "Frost fans" and posts[1]["article_id"] is None


def test_import_publishes_free_posts_fetched_from_substack(app, client, fake):
    headers = verified(client, fake)
    result = client.post("/me/substack/import", json={"post_ids": [1, 2, 3, 99], "price_usd": "0.03"}, headers=headers).json()
    [article] = result["created"]
    assert article["title"] == "Frost fans" and article["abstract"] == "When to run them"
    assert article["price_usd"] == "0.03" and article["license"] == "ai-input" and article["post_id"] == 1
    assert {s["id"] for s in result["skipped"]} == {2, 3, 99}
    stored = app.state.db.article(article["id"])
    assert stored["body"].startswith("Frost fans start at 2.4 °C.") and stored["keywords"] == ["orchards"]
    assert "body" not in article  # the free listing never carries the text
    # For sale at once, like an upload: an unpaid read is a 402.
    assert client.get(f"/articles/{article['id']}").status_code == 402
    posts = {p["id"]: p for p in client.get("/me/substack/posts", headers=headers).json()["posts"]}
    assert posts[1]["article_id"] == article["id"]


def test_a_post_is_imported_once(client, fake):
    headers = verified(client, fake)
    client.post("/me/substack/import", json={"post_ids": [1], "price_usd": "0.03"}, headers=headers)
    again = client.post("/me/substack/import", json={"post_ids": [1], "price_usd": "0.03"}, headers=headers).json()
    assert again["created"] == [] and again["skipped"] == [{"id": 1, "reason": "Already imported."}]


def test_another_writer_cannot_import_without_verifying(client, fake):
    verified(client, fake, "alice")
    response = client.post("/me/substack/import", json={"post_ids": [1], "price_usd": "0.03"}, headers={"X-Test-Writer": "bob"})
    assert response.status_code == 403


@pytest.mark.parametrize("body", [{"post_ids": [], "price_usd": "0.03"}, {"post_ids": [1], "price_usd": "free"},
                                  {"post_ids": list(range(51)), "price_usd": "0.03"}])
def test_import_rejects_bad_requests(client, fake, body):
    headers = verified(client, fake)
    assert client.post("/me/substack/import", json=body, headers=headers).status_code == 422


def test_requests_only_go_to_substack(client, fake):
    headers = verified(client, fake)
    client.post("/me/substack/import", json={"post_ids": [1], "price_usd": "0.03"}, headers=headers)
    hosts = {httpx.URL(u).host for u in fake.requests}
    assert hosts <= {"substack.com", "halden.substack.com"}
