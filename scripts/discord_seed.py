"""Post simulated community chatter to a Discord channel, for the demo.

    cd server && uv run python ../scripts/discord_seed.py             # post to DISCORD_CHANNEL_ID
    cd server && uv run python ../scripts/discord_seed.py --dry-run   # print, post nothing

Posts through one webhook, each message under a persona's name. The first run creates the webhook
with Toll Gate's bot (it needs Manage Webhooks: run it once and it prints the link that grants it),
saves its URL to .env as DISCORD_SEED_WEBHOOK_URL and its id to DISCORD_TRUSTED_WEBHOOK_IDS. Toll Gate
drops every bot and webhook except trusted ones, so the API needs that id too (Railway included).

The messages are opinions, not facts: no prices, figures or events are claimed. They are simulated,
so don't present them as a real community's views. The URL is a secret and is never printed.
"""

import argparse
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "server"))
sys.path.insert(0, str(ROOT / "scripts"))

from dotenv import dotenv_values  # noqa: E402

from app.discord_import import API, BOT_PERMISSIONS  # noqa: E402
from create_wallets import write_env  # noqa: E402

ENV = ROOT / ".env"
MANAGE_WEBHOOKS = 1 << 29
WEBHOOK_NAME = "Toll Gate demo"

# (persona, message). One-liners are in on purpose: the filter should drop them.
MESSAGES = [
    ("Maya Chen", "NVDA thesis for the week:\nThe debate isn't demand, it's how long hyperscaler capex keeps growing at this pace.\n"
                  "I'm holding my core position and not adding until the next round of capex commentary.\n"
                  "Risk I'm watching: any sign customers are digesting what they already bought."),
    ("Dev Patel", "Counterpoint on $NVDA:\nCustom silicon from the big clouds is the real long-term threat to margins.\n"
                  "It won't show up this quarter, but $AVGO winning more custom accelerator work is the tell.\n"
                  "I trimmed into strength and moved some into AVGO."),
    ("Jonah Weiss", "lol same"),
    ("Lena Park", "Supply chain notes / 供应链笔记\n$TSM advanced packaging capacity is still the bottleneck people underrate.\n"
                  "先进封装产能仍然是被低估的瓶颈。\n"
                  "If packaging loosens up, NVDA deliveries get smoother; if not, expect lumpy quarters.\n"
                  "如果封装产能放宽，英伟达的交付会更平稳；否则季度业绩会有波动。"),
    ("Marcus Hale", "Options chatter is loud on NVDA again.\nI don't trade flow, but when sentiment gets this one-sided I size down.\n"
                    "Not selling, just not chasing."),
    ("Priya Raman", "AMD vs NVDA, my honest take:\n$AMD has a credible second-source story and some buyers want leverage on pricing.\n"
                    "But the software moat (CUDA, libraries, tooling) is why most teams still default to Nvidia.\n"
                    "I own both; NVDA is three times the weight."),
    ("Sam Okafor", "Question for the group:\nWhat would make you sell NVDA here?\n"
                   "Trying to write down my exit rules before earnings season, not after."),
    ("Maya Chen", "@Sam my rule: two straight quarters of guidance that only meets expectations, plus capex commentary turning cautious.\n"
                  "One bad print alone isn't enough for me."),
    ("Dev Patel", "🔥"),
    ("Lena Park", "$MSFT and $META both talking about efficiency on AI spend is the thing to watch.\n"
                  "Efficiency talk isn't cutting, but it's how a slowdown would start.\n效率不等于削减，但放缓通常从这里开始。"),
    ("Priya Raman", "Data center power is the sleeper constraint.\nEven if chips ship, sites need power and cooling, "
                    "so I read utility and cooling-vendor commentary as an NVDA read-through."),
    ("Sam Okafor", "ok thanks"),
    ("Jonah Weiss", "Bear case summary since nobody posted one:\n1. Capex digestion after a big build-out year\n"
                    "2. Custom chips taking the cheaper inference work\n3. Export rules tightening again\n"
                    "I still hold, but these are the three I track."),
    ("Marcus Hale", "Reminder: nothing here is financial advice.\nWe share how we think; size your own risk."),
]


def grant_link(client_id: str, guild_id: str) -> str:
    return (f"https://discord.com/oauth2/authorize?client_id={client_id}&scope=bot"
            f"&permissions={BOT_PERMISSIONS | MANAGE_WEBHOOKS}&guild_id={guild_id}&disable_guild_select=true")


def webhook_url(env: dict, channel_id: str, guild_id: str) -> str:
    """The saved webhook, or a new one made by Toll Gate's bot."""
    if url := (env.get("DISCORD_SEED_WEBHOOK_URL") or "").strip():
        return url
    token = (env.get("DISCORD_BOT_TOKEN") or "").strip()
    if not token:
        sys.exit("DISCORD_BOT_TOKEN missing in .env")
    with httpx.Client(base_url=API, headers={"Authorization": f"Bot {token}"}, timeout=15) as bot:
        me = bot.get("users/@me").json()
        response = bot.post(f"channels/{channel_id}/webhooks", json={"name": WEBHOOK_NAME})
    if response.status_code == 403:
        sys.exit("The bot can't create a webhook yet: it needs Manage Webhooks. As someone with Manage Server, open\n"
                 f"  {grant_link(me['id'], guild_id)}\nauthorize it, then run this again.")
    if response.status_code != 200:
        sys.exit(f"Discord HTTP {response.status_code} creating the webhook")
    hook = response.json()
    url = f"https://discord.com/api/webhooks/{hook['id']}/{hook['token']}"
    trusted = {p.strip() for p in (env.get("DISCORD_TRUSTED_WEBHOOK_IDS") or "").split(",") if p.strip()} | {hook["id"]}
    write_env(ENV, {"DISCORD_SEED_WEBHOOK_URL": url, "DISCORD_TRUSTED_WEBHOOK_IDS": ",".join(sorted(trusted))})
    print(f"created webhook {hook['id']} in the channel; saved to .env (URL not shown)")
    return url


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--channel", help="channel id (default: DISCORD_CHANNEL_ID)")
    parser.add_argument("--guild", help="server id (default: DISCORD_GUILD_ID)")
    parser.add_argument("--pause", type=float, default=1.5, help="seconds between messages")
    parser.add_argument("--dry-run", action="store_true", help="print the messages, post nothing")
    args = parser.parse_args()

    if args.dry_run:
        for name, text in MESSAGES:
            print(f"--- {name}\n{text}")
        return
    env = dotenv_values(ENV)
    channel = args.channel or env.get("DISCORD_CHANNEL_ID") or sys.exit("no channel: pass --channel or set DISCORD_CHANNEL_ID")
    guild = args.guild or env.get("DISCORD_GUILD_ID") or sys.exit("no server: pass --guild or set DISCORD_GUILD_ID")
    url = webhook_url(env, channel, guild)
    hook_id = url.split("/webhooks/", 1)[1].split("/", 1)[0]

    with httpx.Client(timeout=15) as http:
        for i, (name, text) in enumerate(MESSAGES, 1):
            for _ in range(5):
                response = http.post(url, params={"wait": "true"},
                                     json={"username": name, "content": text, "allowed_mentions": {"parse": []}})
                if response.status_code != 429:
                    break
                time.sleep(float(response.json().get("retry_after", 2)) + 0.2)
            if response.status_code != 200:
                sys.exit(f"Discord HTTP {response.status_code} on message {i}; {i - 1} posted")
            print(f"{i:2}/{len(MESSAGES)}  {name}: {text.splitlines()[0][:70]}")
            time.sleep(args.pause)

    print(f"\nposted {len(MESSAGES)} messages through webhook {hook_id}.")
    print(f"Toll Gate keeps them only where DISCORD_TRUSTED_WEBHOOK_IDS includes {hook_id}:")
    print("  .env has it now; restart the local API. On Railway, add the same variable.")


if __name__ == "__main__":
    main()
