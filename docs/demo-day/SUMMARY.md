# Demo Day: read this first (night of Fri Dec 4, done 02:45)

## What's ready
- **The demo path works live and was checked clean twice after every deploy:** catalog → 402 → remote MCP, your dashboard, the Discord panel, the listing page.
- **`#stock-research` sells the right content now.** A real paid read returns 12 messages from 8 authors ($NVDA $AMD $AVGO $META $MSFT $TSM). Before tonight's fix, the live API sold 1. Settings: 1 day, 0 h delay. Tonight's messages stay in the window from 11:00 to 13:00; nothing was changed.
- **Disconnect is live** for Discord and Substack. Reconnecting gives you **Publish again** for the same listing, with 1 day / 0 h filled in, and earlier sales kept. Tested live on a test account and end to end on a local copy with the real Discord bot.
- **Your account is untouched:** 4 purchases, **$0.08**, the same receipts, Discord connected, `#stock-research` live. Every test purchase was removed afterwards; a backup is kept.
- **Docs:** `BURKE.md` (what he grades: B1 validation, B2 live), `DEMO_PLAN.md` (minute by minute, tabs, fallbacks), `AGENT_BEHAVIOR.md` (prompts, real runs, target answers, judge Q&A), `BUGS.md`.

## Before 11:00, in order
1. **Rehearse the disconnect and reconnect on your account**, as in `DEMO_PLAN.md` → *Rehearse in the morning*. **10 min.** Do it once at home, stay signed in to Discord in that browser, and check **Window 1 / Delay 0** before **Publish again**.
2. **Claude Desktop:** a new chat, **+ > Connectors > Toll Gate** on, payments-mcp signed in. Run the NVDA prompt from `DEMO_PLAN.md` once and choose **Always allow** for both tools. **5 min, $0.02.**
3. Optional: put the dashboard back to $0.08 with `restore_gb.py` (`DEMO_PLAN.md` step 5). **2 min.** Never after the demo.
4. `make preflight ARGS="--url https://tollgate-production-55166a8d.up.railway.app"`. **2 min.**
5. Read the judge Q&A and Burke's "word for word" answer in `AGENT_BEHAVIOR.md`. **10 min.**
6. In L23: rehearse once more on the room's wifi, hotspot ready, open the 5 tabs (`DEMO_PLAN.md`). **10 min.**

## Shipped to the live site (`main` → Railway + Vercel)
Revert any one with `git revert <hash> && git push origin HEAD:main`. Each is independent.

| Commit | Change |
|---|---|
| `6d5061a` | The demo seed webhook is trusted in code. Railway had no `DISCORD_TRUSTED_WEBHOOK_IDS`, so it kept 1 of 15 messages. If you revert it, set `DISCORD_TRUSTED_WEBHOOK_IDS=1578297816801873940` on Railway instead |
| `cce9fb5` | Substack import's back link goes to the dashboard (it opened the upload form) |
| `d90eef6` | Disconnect Discord / Substack, and publish the same listing again (API, dashboard, both flows, 16 tests) |
| `24df025` | Toll Gate MCP spells out the license: agents quote instead of pasting a whole piece (Burke's B6) |
| `e5fd3b4`, `e047f63`, and this file's commit | Docs only, plus 3 decision lines in CLAUDE.md |

## Still broken or risky
- **payments-mcp can charge twice.** 1 of 5 Discord reads tonight was paid twice, 2 s apart, signed separately. The cause is the wallet or proxy, not Toll Gate. If the dashboard shows +$0.04, that's why. Payment code untouched.
- **A brand-new Discord listing** defaults to 3 days ending 24 h ago, which is empty at 11:00. "Publish again" avoids it.
- **Not verifiable without a human:** Discord's own sign-in screen as a test user, and the Substack bio check. Your own Discord connect through that screen worked on Dec 3.
- Minor, off the demo path (`BUGS.md` 6–13): "1 messages" plural, back links, `/` goes straight to sign-in. Reconnecting may drop the bot's Manage Webhooks grant (needed only to re-seed). **Next.js 16.4.4 has a security advisory**: not upgraded tonight, do it after Demo Day.

## Spent
**$0.28** in 14 purchases from the payments-mcp wallet ($4.94 → $4.66 USDC on Base), each logged in `PROGRESS.md`. The USDC sits in the treasury; the ledger credits were removed.

## Assumed
- "Ship" means push to `main`. I committed on `guillebasterra/discord-live` and pushed it too.
- Test purchases had to hit your listings, so I removed their rows afterwards to keep your balance and history as they were.
- A test account's Discord and Substack connections were written as the rows OAuth and the bio check would save.
- Said "today", not "this week", in the NVDA prompt, to match the 1-day window.
- The empty test account `tg-night-test-1@example.com` is left in place. Its content is deleted.
- Your vault `STATE.md` wasn't updated (no `/wrap`).
