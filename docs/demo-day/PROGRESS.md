# Demo Day night run: progress (Fri 2026-12-04)

Started 01:45 ET. Live site: web `https://tollgate-omega.vercel.app` (Vercel), API `https://tollgate-production-55166a8d.up.railway.app` (Railway). Both deploy on push to `main`; I wait for both GitHub commit statuses to go green, then re-run the demo path.

## Checklist
- [x] Step 1: What Burke wants → `BURKE.md`
- [ ] Step 2: Bug sweep → `BUGS.md`, demo-path fixes shipped, demo path clean twice in a row on the live site
- [ ] Step 3: Disconnect and reconnect (Discord, Substack) on a test account
- [ ] Step 4: What we ask Claude, and what comes back → `AGENT_BEHAVIOR.md`
- [ ] Step 5: The demo plan → `DEMO_PLAN.md`
- [ ] Step 6: Summary → `SUMMARY.md`

## Starting state (read-only checks, 01:45)
- `main` = `5f93d6b` (Railway and Vercel both green on it).
- Guillermo's writer `4f6ac70c…`: 4 Base purchases × $0.02 = **$0.08** (ledger: 4 `read_accrual` of 20000 micros). Purchase ids 9, 10, 11 (Best Product Studio Coach) and 12 (`#stock-research`, Dec 3 23:50 UTC). This is the baseline to restore.
- Discord: link to Tollgate Investor Community (`manage_server`); listing `tollgate-investor-community-stock-research`, window 1 day, delay 0. Substack: `@guillermobasterra` (Die Trying) verified, 1 post imported (`how-my-tinnitus-taught-me-to-live`).
- Buyer wallet (payments-mcp, `0xc0F2…8C23`): **$4.94 USDC** on Base before any test purchase.

## Spend log (cap $0.50)
| # | Time (ET) | Article | Amount | Tx | Why |
|---|---|---|---|---|---|

## Assumptions
- "Ship to the live site" = push to `main` (Railway API + Vercel web deploy from it). I commit on this workspace branch and push `HEAD:main`.
- Test purchases land on Guillermo's listings (that's what the demo buys), so they change his balance. To leave his balance, history and receipts exactly as they were, every test purchase is logged above and its `purchases` row and `ledger_entries` credit are removed at the end (backup of each removed row kept in `.context/night/`, gitignored). The USDC itself stays in the treasury.

## Log

### Step 1 (done 02:05)
- The only Burke meeting in Granola is Nov 19 (coach meeting). Read the full transcript and Vlad's Dec 3 transcript. Burke's two grading priorities: validation from IP holders and AI side (B1), and a live demo (B2). Plus the rubric in 7 minutes (B3).
- `BURKE.md` lists B1–B9 with verbatim quotes, and V1–V5 from Vlad. Burke's "word for word for 2 cents" challenge (B6) needs an answer in Step 4.
