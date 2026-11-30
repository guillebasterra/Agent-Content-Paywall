"""Import a writer's free Substack posts, after they prove the Substack account is theirs.

Ownership: Toll Gate gives the writer a one-time code, they put it in their Substack profile bio,
and we read their public profile. It must contain the code and list them as an admin of the
publication. Only the account's owner can edit that bio. Substack has no public sign-in for
other apps, so this is the Keybase-style check.

Every request goes to substack.com or <subdomain>.substack.com, where the subdomain comes from
Substack's own profile data, never from the writer. Redirects are not followed. The endpoints
are Substack's public, undocumented JSON API (checked Nov 30, 2026), so failures become a clear
SubstackError instead of a crash.
"""

import json
import re
import secrets
from html import unescape
from html.parser import HTMLParser
from urllib.parse import urlencode

import httpx

HANDLE = re.compile(r"^[A-Za-z0-9_]{1,64}$")
SUBDOMAIN = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")
PROFILE_URL = re.compile(r"^(?:https?://)?(?:www\.)?substack\.com/(?:@|profile/\d+-)([A-Za-z0-9_]+)/?$")
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O or 1/I to misread
OWNER_ROLES = {"admin"}
ARCHIVE_PAGE = 25  # Substack refuses more per page
ARCHIVE_PAGES = 2
MAX_BODY_CHARS = 2_000_000
USER_AGENT = "TollGate/1.0 (+https://tollgate-omega.vercel.app)"


class SubstackError(Exception):
    """A message that is safe and useful to show the writer."""


def parse_handle(raw: str) -> str:
    """'@name', 'name' or a substack.com profile URL → 'name'."""
    text = raw.strip()
    if match := PROFILE_URL.match(text):
        return match[1]
    text = text.removeprefix("@")
    if not HANDLE.match(text):
        raise SubstackError("Enter your Substack handle, like @yourname, or your substack.com/@yourname profile link.")
    return text


def new_code() -> str:
    return "tollgate-" + "".join(secrets.choice(CODE_ALPHABET) for _ in range(6))


def owned_publications(profile: dict) -> list[dict]:
    """Publications this profile is an admin of, as {id, subdomain, name}."""
    found = []
    for pu in profile.get("publicationUsers") or []:
        pub = pu.get("publication") or {}
        subdomain = str(pub.get("subdomain") or "")
        if pu.get("role") in OWNER_ROLES and SUBDOMAIN.match(subdomain) and isinstance(pub.get("id"), int):
            found.append({"id": pub["id"], "subdomain": subdomain, "name": str(pub.get("name") or subdomain)})
    return found


def readers(profile: dict) -> int | None:
    """Substack's rough subscriber count, when the profile shows one."""
    count = profile.get("rough_num_free_subscribers_int") or profile.get("subscriberCountNumber")
    return count if isinstance(count, int) and count >= 0 else None


class SubstackClient:
    def __init__(self, transport: httpx.AsyncBaseTransport | None = None):
        self._transport = transport

    async def _get(self, url: str, not_found: str = "Substack has no such post.") -> object:
        try:
            async with httpx.AsyncClient(
                transport=self._transport, timeout=15, follow_redirects=False, headers={"User-Agent": USER_AGENT}
            ) as http:
                response = await http.get(url)
        except httpx.HTTPError:
            raise SubstackError("Substack didn't answer. Try again in a minute.") from None
        if response.status_code == 404:
            raise SubstackError(not_found)
        if response.status_code != 200:
            raise SubstackError(f"Substack answered with an error ({response.status_code}). Try again in a minute.")
        try:
            return response.json()
        except ValueError:
            raise SubstackError("Substack sent something we couldn't read.") from None

    async def profile(self, handle: str) -> dict:
        data = await self._get(
            f"https://substack.com/api/v1/user/{handle}/public_profile",
            not_found=f"There's no Substack account with the handle @{handle}. Check it on your Substack profile.",
        )
        if not isinstance(data, dict) or not isinstance(data.get("id"), int):
            raise SubstackError("Substack has no profile with that handle.")
        return data

    async def posts(self, subdomain: str) -> list[dict]:
        """The newest posts, without bodies: up to ARCHIVE_PAGE × ARCHIVE_PAGES."""
        found: list[dict] = []
        cursor = None
        for _ in range(ARCHIVE_PAGES):
            query = {"sort": "new", "limit": str(ARCHIVE_PAGE), **({"cursor": cursor} if cursor else {})}
            data = await self._get(f"https://{subdomain}.substack.com/api/v1/archive?{urlencode(query)}")
            posts = data.get("posts") if isinstance(data, dict) else data  # older responses were a bare list
            if not isinstance(posts, list):
                raise SubstackError("Substack sent a post list we couldn't read.")
            found += [p for p in posts if isinstance(p, dict) and isinstance(p.get("id"), int)]
            cursor = data.get("nextCursor") if isinstance(data, dict) else None
            if not cursor or not isinstance(cursor, str):
                break
        return found

    async def post(self, subdomain: str, slug: str) -> dict:
        if not re.fullmatch(r"[A-Za-z0-9-]{1,300}", slug):
            raise SubstackError("That post can't be imported.")
        data = await self._get(f"https://{subdomain}.substack.com/api/v1/posts/{slug}")
        if not isinstance(data, dict):
            raise SubstackError("Substack sent a post we couldn't read.")
        return data


def is_importable(post: dict) -> bool:
    """Free, written posts only. Paid posts come back cut off, and podcasts or threads have no article text."""
    return post.get("audience") == "everyone" and post.get("type") in {"newsletter", None}


# --- HTML to plain text with light markdown ---

BLOCKS = {"p", "div", "section", "article", "figure", "table", "tr", "ul", "ol", "pre", "hr"}
SKIP = {"script", "style", "svg", "button", "picture", "img", "video", "audio", "iframe", "form", "input", "noscript", "figure"}
# Substack's own widgets: subscribe boxes, share and comment buttons, image captions.
SKIP_CLASSES = ("subscription-widget", "button-wrapper", "captioned-button", "share", "comment", "image-link", "embedded-post")


VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class _Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.skip_depth = 0
        self.stack: list[tuple[str, bool]] = []  # (tag, started a skip)
        self.lists: list[str] = []
        self.quotes = 0

    def _block(self, prefix: str = "") -> None:
        self.out.append("\n\n" + "> " * self.quotes + prefix)

    def handle_starttag(self, tag, attrs):
        if tag in VOID:
            if tag == "br" and not self.skip_depth:
                self.out.append("\n")
            return  # never closed, so never counted
        attributes = dict(attrs)
        classes = attributes.get("class") or ""
        if "mention-wrap" in classes and not self.skip_depth:
            # Substack renders @mentions in the browser: the name is only in data-attrs.
            try:
                self.out.append(str(json.loads(attributes.get("data-attrs") or "{}").get("name") or ""))
            except ValueError:
                pass
        skipping = tag in SKIP or any(c in classes for c in SKIP_CLASSES)
        self.stack.append((tag, skipping))
        if skipping:
            self.skip_depth += 1
            return
        if self.skip_depth:
            return
        if tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self._block("#" * min(int(tag[1]) + 1, 6) + " ")
        elif tag == "blockquote":
            self.quotes += 1
            self._block()
        elif tag in {"ul", "ol"}:
            self.lists.append(tag)
            self._block()
        elif tag == "li":
            self.out.append("\n" + ("1. " if self.lists and self.lists[-1] == "ol" else "- "))
        elif tag in BLOCKS:
            self._block()

    def handle_endtag(self, tag):
        # Pop to the matching tag, so stray closing tags can't unbalance the skip count.
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                for _, started_skip in self.stack[i:]:
                    if started_skip:
                        self.skip_depth -= 1
                del self.stack[i:]
                break
        if tag in {"ul", "ol"} and self.lists:
            self.lists.pop()
        if tag == "blockquote" and self.quotes and not self.skip_depth:
            self.quotes -= 1
        if not self.skip_depth and (tag in BLOCKS or tag in {"h1", "h2", "h3", "h4", "h5", "h6", "blockquote"}):
            self._block()

    def handle_data(self, data):
        if not self.skip_depth:
            self.out.append(re.sub(r"\s+", " ", data))


def html_to_text(html: str) -> str:
    parser = _Text()
    parser.feed(html)
    parser.close()
    text = unescape("".join(parser.out))
    lines = [line.strip() for line in text.split("\n")]
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Drop prefixes left on empty blocks, e.g. a heading or quote with no text.
    text = re.sub(r"^(#+|>|-|1\.)\s*$", "", text, flags=re.M)
    return re.sub(r"\n{3,}", "\n\n", text).strip()[:MAX_BODY_CHARS]
