# Demo Day night run: progress (Fri 2026-12-04)

Started 01:45 ET. Live site: web `https://tollgate-omega.vercel.app` (Vercel), API `https://tollgate-production-55166a8d.up.railway.app` (Railway). Both deploy on push to `main`; I wait for both GitHub commit statuses to go green, then re-run the demo path.

## Checklist
- [x] Step 1: What Burke wants → `BURKE.md`
- [x] Step 2: Bug sweep → `BUGS.md`, demo-path fixes shipped, demo path clean twice in a row on the live site
- [x] Step 3: Disconnect and reconnect (Discord, Substack) on a test account
- [x] Step 4: What we ask Claude, and what comes back → `AGENT_BEHAVIOR.md`
- [x] Step 5: The demo plan → `DEMO_PLAN.md`
- [x] Step 6: Summary → `SUMMARY.md`

## Starting state (read-only checks, 01:45)
- `main` = `5f93d6b` (Railway and Vercel both green on it).
- Guillermo's writer `4f6ac70c…`: 4 Base purchases × $0.02 = **$0.08** (ledger: 4 `read_accrual` of 20000 micros). Purchase ids 9, 10, 11 (Best Product Studio Coach) and 12 (`#stock-research`, Dec 3 23:50 UTC). This is the baseline to restore.
- Discord: link to Tollgate Investor Community (`manage_server`); listing `tollgate-investor-community-stock-research`, window 1 day, delay 0. Substack: `@guillermobasterra` (Die Trying) verified, 1 post imported (`how-my-tinnitus-taught-me-to-live`).
- Buyer wallet (payments-mcp, `0xc0F2…8C23`): **$4.94 USDC** on Base before any test purchase.

## Spend log (cap $0.50)
| # | Time (ET) | Article | Amount | Tx | Why |
|---|---|---|---|---|---|
| 1 | 02:14 | `#stock-research` | $0.02 | `0xe25c61ff7cf29cbf80da11a965c1fad5ec6f98d92e8b5de9e9481606d9aa273f` | Step 4: confirm a buyer gets the 12 seeded messages (got 12 kept of 15, 8 authors) |
| 2 | 02:15 | `#stock-research` (agent run D1) | $0.02 | `0xa1f6bf764b374b61105fc68d49fac6ecc90e8f25d400b2bd05b91162539916b1` | Step 4: Discord demo question, run 1 |
| 3 | 02:16 | Best Product Studio Coach (agent run A1) | $0.02 | `0x16a0b6d2fd5a0eec6af59248377894099c1459f7a87294cbb9f306f1de1f3834` | Step 4: article demo question, run 1 |
| 4 | 02:16 | How my Tinnitus taught me to live (agent run S1) | $0.02 | `0xc92bec380da969b61c8b0f58c846fe7098a66fab04ebb56bbb8a8eee56d01715` | Step 4: Substack demo question, run 1 |
| 5 | 02:17 | Best Product Studio Coach (agent run L1, before) | $0.02 | `0x80f3ff0f2a6dd545e2ab3bb9720de1bfb886f73ddb5cebc44003776421e7e7aa` | Step 4: "word for word" limit, before the MCP change |
| 6 | 02:15 | `#stock-research` (D1, **duplicate**) | $0.02 | `0x88b0d895af5e5e1f5ecb28bb55bd500c00167e9d8471796bc0b65707174803be` | Not asked for: payments-mcp sent D1's paid request twice, 2 s apart, each separately signed. The second got the cached copy (`live: false`) |
| 7 | 02:20 | Best Product Studio Coach (L2, after) | $0.02 | `0xf69408fac32bb41c20992ddf8fc33e67ad88f50078bd5d7ccf4e289331bb3e10` | Step 4: "word for word" limit, after the MCP change |
| 8 | 02:19 | `#stock-research` (D2) | $0.02 | `0x8f699d186f6e8c971f3f08b01e75427285b31f0a217f8e3a14d7b803adb87d0f` | Step 4: Discord, run 2 |
| 9 | 02:20 | Best Product Studio Coach (A2) | $0.02 | `0x6ba43492eb905c83addffd98f5d7f78c7c956fb3578327150c4123e873780a5d` | Step 4: article, run 2 |
| 10 | 02:20 | How my Tinnitus taught me to live (S2) | $0.02 | `0xfc205ce814f7a2b4d3aeb9d52f7c90fe238e2a58737bef9a4fef964c090a5343` | Step 4: Substack, run 2 |
| 11 | 02:20 | `#stock-research` (D3) | $0.02 | `0x8f9d699f30e2c5fd0e184c0b82d4779ca8c9cd3a5129782afc6aa026aefc2005` | Step 4: Discord, run 3 |
| 12 | 02:20 | Best Product Studio Coach (A3) | $0.02 | `0xe0998beb05889fad5988904538422f61a8b770f6e2bcc9ca2a62f18ed361cdb4` | Step 4: article, run 3 |
| 13 | 02:21 | How my Tinnitus taught me to live (S3) | $0.02 | `0xc88564d365594de1e9cee8396264247148daf30ef33e05188293c63cd9f70752` | Step 4: Substack, run 3 |

| 14 | 02:22 | `#stock-research` (D4, short stage prompt) | $0.02 | `0x39b8fdecee07063f5a81d56dff04647bfdc09e8b62bae12036fe6a7378187808` | Step 4: a shorter Discord answer for the projector (84 words) |

**Total: 14 purchases, $0.28** (wallet $4.94 → $4.66 on Base). All went to the treasury and were credited to Guillermo's listings. The purchase rows and their ledger credits were removed right after (02:27 and 02:23; backup `.context/night/removed-test-purchases.json`). His account is back to 4 purchases, $0.08.

## Assumptions
- "Ship to the live site" = push to `main` (Railway API + Vercel web deploy from it). I commit on this workspace branch and push `HEAD:main`.
- Test purchases land on Guillermo's listings (that's what the demo buys), so they change his balance. To leave his balance, history and receipts exactly as they were, every test purchase is logged above and its `purchases` row and `ledger_entries` credit are removed at the end (backup of each removed row kept in `.context/night/`, gitignored). The USDC itself stays in the treasury.

## Log

### Step 1 (done 01:40)
- The only Burke meeting in Granola is Nov 19 (coach meeting). Read the full transcript and Vlad's Dec 3 transcript. Burke's two grading priorities: validation from IP holders and AI side (B1), and a live demo (B2). Plus the rubric in 7 minutes (B3).
- `BURKE.md` lists B1–B9 with verbatim quotes, and V1–V5 from Vlad. Burke's "word for word for 2 cents" challenge (B6) needs an answer in Step 4.

### Step 2 (done 02:35)
- Walked every flow with Playwright as a new user (`tg-night-test-1@example.com`, signed in with an admin-generated code, no email sent) and Guillermo's account read only. Demo-path check = `.context/night/demo_path.py` (API catalog + 402 + remote MCP, Guillermo's dashboard/source/catalog/listing/Discord page, test account pages).
- **Found the demo breaker:** Railway kept 1 of 15 `#stock-research` messages (tonight's chatter is posted by a webhook Railway didn't trust), so a paid read would have returned only Guillermo's own post. Fixed in `6d5061a` (seed webhook id built into config). Live metadata after deploy: 12 kept of 15, 8 authors, $NVDA $AMD $AVGO $META $MSFT $TSM. Demo path clean twice.
- Substack page's back link said "← Upload" and opened the file form. Fixed in `cce9fb5`. Demo path clean twice.
- Assumption: Discord's OAuth screen can't be passed as a test user, so a test account's Discord connection is the row `POST /me/discord/connect` would save, written directly.

### Step 3 (done 02:35)
- Neither Discord nor Substack had a way to disconnect (confirmed in code: no route, no control). Also, republishing the same channel would have been refused ("already for sale"). Built both in `d90eef6`: Disconnect bar in the source panel with an in-place confirmation; disconnect pauses the source's listings (out of catalog, 404 before any challenge), keeps balance/sales/receipts; connecting again and publishing relists the same listing ("Publish again", old title/summary/price/window filled in). 16 new tests; 509 server + 8 MCP tests pass.
- Ran the whole loop on a local copy (SQLite, real Discord bot): publish → earlier sale → disconnect → reconnect → Publish again with 1 day / 0 h prefilled, 12 kept → same single listing live, $0.02 earned still shown. Screens in `.context/night/shots/5*-local-*.png`.
- Live on the test account (`d90eef6` deployed): Discord: connect (the row OAuth saves, written directly), then **Disconnect** in the UI. The card went away (nothing was listed), and Guillermo's listing was still in the catalog at 402. Connecting again showed his `#stock-research` as *On Toll Gate*, disabled: a second writer can't take it. Substack: verified (bio check simulated), imported one real post in the UI, then **Disconnect**. Off the catalog, 404, panel *Disconnected*. Connected again with a new code (verify simulated): the post shows *Paused · publish again* and is preselected. Published once more, it's back in the catalog exactly once. Test content removed afterwards (2 articles, links, import, the storage file).
- Unverified live: Discord's own login and consent screen for a test user, and the Substack bio check. Republishing the *same* Discord channel live can only happen on Guillermo's account (the server's only channel is his), so that path was run locally against the real Discord bot, plus tests.
- Rehearsal steps for the morning are in `DEMO_PLAN.md`.

### Step 4 (done 02:30)
- A real paid read confirmed the 12 messages / 8 authors. Window: 1 day, 0 h. Tonight's messages stay inside from 11:00 to 13:00 (until 18:38 ET for Guillermo's post), so **no settings changed**. "Publish again" keeps 1 day / 0 h. A brand-new listing's default (3 days ending 24 h ago) would be empty, and that's noted in `DEMO_PLAN.md`.
- 10 paid demo runs and 2 paid limit runs with headless Claude plus both MCP servers. 6 free discovery runs. All demo runs bought the right piece first try in 12–22 s.
- MCP change shipped (`24df025`): the license is spelled out. Before, Claude pasted the whole article on request; after, it quotes and says why.
- Found: payments-mcp double-charged one Discord read (2 signed payments, 2 s apart). Logged as a known risk, payment code untouched.
- Restored Guillermo's account: removed all 14 test purchases and their ledger credits (backup kept). He's back to 4 purchases, $0.08.

### Step 5 (done 02:40)
- `DEMO_PLAN.md`: a 4-minute flow (owner side live with disconnect and reconnect, then the agent buy, then the dashboard), the prompts, tabs, morning rehearsal, and a fallback table. Each beat cites B1–B9 / V1–V3.

### Step 6 (done 02:45)
- `SUMMARY.md` written. Final state checked in the database: Guillermo has 4 purchases and a $0.08 ledger balance, Discord connected, `#stock-research` live (1 day / 0 h), Substack verified, no paused articles. Final demo path after the docs deploy: clean twice, balance $0.08, 12 kept of 15.
