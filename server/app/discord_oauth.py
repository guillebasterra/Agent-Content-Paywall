"""Connect a Discord server: one OAuth authorization identifies the writer on Discord, lists their
servers and adds Toll Gate's bot to the one they pick.

The code is exchanged here, on the API, so the client secret never reaches the browser. The user's
Discord token is used for two reads and then dropped: nothing about it is stored.

The rule for selling a server's channels: the writer owns the server or has Manage Server on it
(Administrator includes it), as reported by GET /users/@me/guilds.
"""

import hashlib
import hmac
import secrets
import time
from collections.abc import Callable
from urllib.parse import urlencode

import httpx

from .discord_import import ADMINISTRATOR, API, BOT_PERMISSIONS, MANAGE_GUILD, clean_name, snowflake

AUTHORIZE_URL = "https://discord.com/oauth2/authorize"
SCOPES = "identify guilds bot"
STATE_SECONDS = 600


class ConnectFailure(ValueError):
    """Why the server couldn't be connected, in words for the writer."""


def access(entry: dict) -> str | None:
    """'owner' or 'manage_server' from a /users/@me/guilds entry, or None."""
    if entry.get("owner"):
        return "owner"
    if int(entry.get("permissions") or 0) & (MANAGE_GUILD | ADMINISTRATOR):
        return "manage_server"
    return None


class DiscordOAuth:
    def __init__(self, client_id: str, client_secret: str, redirect_uri: str, state_key: bytes, *,
                 http: httpx.Client | None = None, clock: Callable[[], float] = time.time):
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri
        self.key = hashlib.sha256(b"tollgate discord oauth state\0" + state_key).digest()
        self.http = http or httpx.Client(base_url=API, timeout=10)
        self.clock = clock

    def _sign(self, writer_id: str, expires: int, nonce: str) -> str:
        return hmac.new(self.key, f"{writer_id}\0{expires}\0{nonce}".encode(), hashlib.sha256).hexdigest()[:32]

    def authorize_url(self, writer_id: str) -> str:
        """State is signed for this writer and expires in 10 minutes, so a callback can't be replayed on someone else."""
        expires, nonce = int(self.clock()) + STATE_SECONDS, secrets.token_urlsafe(12)
        state = f"{expires}.{nonce}.{self._sign(writer_id, expires, nonce)}"
        return AUTHORIZE_URL + "?" + urlencode({
            "client_id": self.client_id,
            "response_type": "code",
            "scope": SCOPES,
            "permissions": str(BOT_PERMISSIONS),
            "redirect_uri": self.redirect_uri,
            "state": state,
            "integration_type": "0",  # added to a server, not to a user
            "prompt": "consent",
        })

    def check_state(self, state: str, writer_id: str) -> None:
        try:
            expires_text, nonce, signature = state.split(".")
            expires = int(expires_text)
        except ValueError:
            raise ConnectFailure("That Discord sign-in link is broken. Start again from Connect Discord.") from None
        if not hmac.compare_digest(signature, self._sign(writer_id, expires, nonce)):
            raise ConnectFailure("That Discord sign-in was started by someone else. Start again from Connect Discord.")
        if expires < self.clock():
            raise ConnectFailure("That Discord sign-in expired. Start again from Connect Discord.")

    def _call(self, method: str, path: str, **kwargs):
        try:
            response = self.http.request(method, path, **kwargs)
        except httpx.HTTPError:
            raise ConnectFailure("Discord can't be reached right now. Try again in a minute.") from None
        if response.status_code != 200:
            return None
        try:
            return response.json()
        except ValueError:
            return None

    def connect(self, code: str, state: str, writer_id: str) -> dict:
        """The server the writer picked and their right to sell it, or ConnectFailure."""
        self.check_state(state, writer_id)
        token = self._call("POST", "oauth2/token", data={
            "grant_type": "authorization_code", "code": code, "redirect_uri": self.redirect_uri,
        }, auth=(self.client_id, self.client_secret))
        if not token or "access_token" not in token:
            raise ConnectFailure("Discord didn't accept the sign-in. It may have been used already. Start again from Connect Discord.")
        guild = token.get("guild") or {}
        if not guild.get("id"):
            raise ConnectFailure("No server was picked, so the bot wasn't added. Start again and choose your server on Discord's screen.")
        guild_id = snowflake(guild["id"])
        name = clean_name(guild.get("name"))
        headers = {"Authorization": f"Bearer {token['access_token']}"}
        user = self._call("GET", "users/@me", headers=headers)
        guilds = self._call("GET", "users/@me/guilds", headers=headers)
        if not user or not isinstance(guilds, list):
            raise ConnectFailure("Discord didn't share your account and servers. Start again and allow both.")
        entry = next((g for g in guilds if g.get("id") == guild_id), None)
        if entry is None:
            raise ConnectFailure(f"Your Discord account isn't a member of {name}.")
        right = access(entry)
        if right is None:
            raise ConnectFailure(
                f"You're not the owner of {name} and you don't have Manage Server there, so you can't sell its "
                "channels. Ask the owner for a role with Manage Server, then connect again."
            )
        return {
            "guild_id": guild_id,
            "guild_name": clean_name(entry.get("name") or name),
            "discord_user_id": snowflake(user["id"]),
            "discord_username": clean_name(user.get("global_name") or user.get("username")),
            "access": right,
        }
