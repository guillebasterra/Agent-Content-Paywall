import os

os.environ["TOLLGATE_NO_AUTOAPP"] = "1"
os.environ.setdefault("WRITER_ADDRESS", "rBQKgMJ6CvoLZZ13JN9gZjCxdrdQ4ii7W4")
os.environ["RECEIPT_SIGNING_KEY"] = "11" * 32
os.environ["XRP_USD_RATE"] = "2"
os.environ["TREASURY_ADDRESS"] = "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh"
os.environ["STRIPE_SECRET_KEY"] = ""  # Tests that need Stripe pass a fake gateway.
os.environ["AUTH_MODE"] = "demo"  # Tests that need Supabase mode pass their own auth.
os.environ["PAYMENT_RAIL"] = "xrpl"  # The older suites test the XRPL and Stripe rails. Base tests switch it.
os.environ["TREASURY_BASE_ADDRESS"] = "0x1111111111111111111111111111111111111111"
os.environ["PLATFORM_FEE_BPS"] = "0"
# Tests never reach Discord: the ones that need it pass a fake. Blank, so .env's real values don't load.
for name in ("DISCORD_BOT_TOKEN", "DISCORD_CLIENT_ID", "DISCORD_CLIENT_SECRET", "DISCORD_TRUSTED_WEBHOOK_IDS"):
    os.environ[name] = ""

import uuid

import psycopg
import pytest


@pytest.fixture(scope="session")
def postgres_url(tmp_path_factory):
    """A real, local Postgres. No network, and never the Supabase project."""
    import pgserver

    server = pgserver.get_server(tmp_path_factory.mktemp("pg"))
    yield server.get_uri()
    server.cleanup()


@pytest.fixture(params=["sqlite", "postgres"])
def database(request, tmp_path):
    """Every API test runs on both databases, each in a database of its own."""
    if request.param == "sqlite":
        yield tmp_path / "test.db"
        return
    url = request.getfixturevalue("postgres_url")
    name = f"t{uuid.uuid4().hex}"
    with psycopg.connect(url, autocommit=True) as admin:
        admin.execute(f"CREATE DATABASE {name}")
    yield url.replace("/postgres?", f"/{name}?")
