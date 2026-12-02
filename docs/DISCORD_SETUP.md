# Discord: setup and demo content

Two steps, in order. Why we sell Discord channels: `DISCORD_ARGUMENT.md`.

## Step 1: connect the server (and check Manage Server)

1. Discord developer portal, app `1577075916998312037`:
   - **OAuth2 → Client Secret → Reset Secret**, copy it.
   - **OAuth2 → Redirects → Add**: `http://localhost:3000/upload/discord/callback`, then **Save Changes**.
2. Root `.env` (`~/me/cornell/dev/tollgate/.env`): `DISCORD_CLIENT_SECRET=<the secret>`. `DISCORD_CLIENT_ID=1577075916998312037` and `DISCORD_BOT_TOKEN` are already there.
3. Restart the API (`cd server && uv run uvicorn app.main:app --reload --port 8000`; `make` needs the Xcode license accepted first). The site needs no restart.
4. Dashboard → **Connect Discord** → **Connect Discord**. Discord shows its own screen.
   - **The Manage Server check:** Discord's server dropdown only lists servers where you have Manage Server. If **Tollgate Investor Community** is in it, you have it. If not, ask Ruolan for a role with Manage Server (FlyingC owns the server).
   - Pick it, authorize. You land back on `/upload/discord` with the server connected; Toll Gate checks owner or Manage Server again on its side and says why if not.
5. Pick a channel. Until step 2 is done, set the window to 14 days and the delay to 0: the newest real post is from Nov 24.

Production (Railway) only needs `DISCORD_BOT_TOKEN` to read listed channels live; connecting is done from the local site and API, which share the Supabase database with Railway.

## Step 2: demo content in #stock-research

#stock-research has 4 fictional test posts and no tickers, so "What's the Tollgate Investor Community saying about NVDA this week?" has nothing to answer from.

`scripts/discord_seed.py` posts 14 simulated messages under 7 personas through one webhook: mostly NVDA, plus $AVGO, $TSM, $AMD, $MSFT, $META, two bilingual posts, a question and an answer, and 3 one-liners the filter drops (expect 11 kept, 7 authors). Opinions only: no prices, figures or events are claimed. They are simulated, and Discord shows them with an APP badge, so present them as a demo.

1. Give the bot Manage Webhooks (needs Manage Server), by opening and authorizing:
   `https://discord.com/oauth2/authorize?client_id=1577075916998312037&scope=bot&permissions=536937472&guild_id=1572257622344601650&disable_guild_select=true`
2. `cd server && uv run python ../scripts/discord_seed.py` (`--dry-run` prints them first). It creates the webhook, saves `DISCORD_SEED_WEBHOOK_URL` (secret) and `DISCORD_TRUSTED_WEBHOOK_IDS` to `.env`, and posts.
3. Toll Gate drops every bot and webhook except trusted ones: add `DISCORD_TRUSTED_WEBHOOK_IDS` (printed at the end) on Railway, and restart the local API.
4. Optional, by hand: react to a few messages and pin one. Webhooks can't, and those signals put messages on top.

Timing: with the default window (3 days ending 24 hours before the read), posts from Tuesday to Thursday are in range for a Friday demo. Posts made today show up tomorrow, or now with the delay at 0.
