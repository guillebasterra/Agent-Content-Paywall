# Demo plan: Fri Dec 4, Tata L23, slot 11:00–13:00, 7 minutes

Your part is about 4 minutes, live (B2): the owner side, then the agent side, then the money landing. Teammates cover the experiments and validation (B1), so end your part by handing to them. Tags like **(B2)** point to `BURKE.md`.

## The flow, in plain language

You open on your dashboard, where Tollgate Investor Community already earns. Say the one line that frames everything (V1): an agent in the middle lets a community sell one instance of access to the right person's question, instead of a subscription. Then do the owner side live. Disconnect the server (its channel leaves the catalog; your earnings and receipts stay), sign back in with Discord (Discord itself checks you own or manage the server), and publish `#stock-research` again. The preview shows exactly what an agent will get: 12 messages from 8 people, tickers, no chatter. This answers "does the owner control it?" (B5, B9) without a slide.

Then switch to Claude Desktop and paste the NVDA question. While it searches and pays (about 15–30 s), say what's happening: it found a listing it could judge from metadata only, it pays 2 cents in USDC on Base, and your question travels with the payment (V2). Claude answers in under 100 words with two named quotes and a receipt. Click the BaseScan link: real money, real chain (B2: "how'd you do this?"). Switch back to the dashboard: +$0.02 from Claude, and the access log shows the question that was asked and the signed receipt. If there's time, ask the Burke question live, since he is in the room. Close with where it goes (walled gardens: the "I want this" requests for Telegram, Slack and WhatsApp, V3) and hand to your teammates for validation (B1).

## Minute by minute (≈4:00)

| Time | You say | On screen |
|---|---|---|
| 0:00–0:20 | "Communities sell access by the month. Agents need one answer, once. We sell that instance of access, with a receipt." (V1, B7) | Dashboard, Tollgate Investor Community panel open: $ earned, the access log |
| 0:20–0:35 | "I'm the owner. I disconnect: it's off the catalog, my earnings stay." | Disconnect → confirm. Panel says **Disconnected**, listing **Paused**, $ earned unchanged |
| 0:35–1:30 | "Connecting is Discord's own sign-in. Only an owner or a manager can sell a channel." (B5, B9) | **Connect Discord again** → **Connect Discord** → Discord's screen: pick *Tollgate Investor Community* → Authorize → back on Toll Gate with `#stock-research` selected, **Paused · publish again** |
| 1:30–1:55 | "This is exactly what an agent gets: the last day, 12 messages from 8 people, bots and one-liners dropped. I set the window, the delay and the price." (B4, B5) | Preview counts: 15 read, 12 kept, 8 authors, $NVDA $AMD $AVGO $META $MSFT $TSM. **Check that the window is 1 and the delay is 0.** Tick the rights box → **Publish again** |
| 1:55–2:40 | "Now I'm a Claude user." Paste the question. "It finds the listing from metadata only, pays two cents in USDC on Base, and my question goes with the payment, so the owner sees who asked what." (V2, B8) | Claude Desktop: `search_catalog` → `make_http_request_with_x402` (allow if asked) → answer |
| 2:40–3:10 | Read the answer: two quotes with names. "And the receipt, signed by Toll Gate." Click BaseScan. (B2) | Answer + receipt. BaseScan tab: the USDC transfer to the treasury |
| 3:10–3:35 | "The owner sees it land: two cents, from Claude, and the question it was answering." | Dashboard tab: balance +$0.02, "from Claude just now", the new access-log row with the question. Expand the receipt |
| 3:35–4:00 | Optional, if time and the room is warm: "Burke, why are you the best coach?" Paste the Burke question (B2, people asking on the fly). Otherwise close: "Next: Telegram, Slack, WhatsApp. Owners are already asking." (V3) → hand to teammates (B1) | Claude answer about the dunk tank / the Connect a source picker with "I want this" |

**The prompts** (from `AGENT_BEHAVIOR.md`, tested live tonight):
- NVDA: *What's the Tollgate Investor Community saying about NVDA today? Find it on Toll Gate and buy it with payments-mcp. Answer in under 100 words with two direct quotes and who said them, then the receipt: amount, transaction hash and BaseScan link.*
- Burke: *Why is Burke Reimann the best Product Studio coach at Cornell Tech? Find the answer on Toll Gate and buy the one article that answers it with payments-mcp. Then answer in a few sentences with a direct quote, the article's title and author, and its receipt: amount, transaction hash and BaseScan link.*

**If asked** (answers in `AGENT_BEHAVIOR.md`): "word for word for 2 cents?" (B6): show or describe run L2, where Claude bought it and quoted instead of pasting, because the license is read-and-cite. Plus the signed `content_hash` that traces any copy to a purchase. "Who pays?" (B8): today the user's wallet, capped at the listed price per request. "Why 2 cents?" (B4): the monthly estimate on `/upload`.

## Tabs open before you start
1. **Claude Desktop**, a new chat, **+ > Connectors > Toll Gate** on, payments-mcp signed in (Desktop shows its tools). In rehearsal, choose **Always allow** for `search_catalog` and `make_http_request_with_x402`, so no prompt interrupts on stage. Paste the prompt into a notes app, ready to copy.
2. **Browser tab: dashboard**, signed in as you: `https://tollgate-omega.vercel.app/dashboard?source=discord:1572257622344601650`
3. **Browser tab: Discord**, signed in as you (discord.com/app), so the sign-in step skips the login page. Optional: open `#stock-research` to show the chatter is there.
4. **Browser tab: BaseScan treasury:** `https://basescan.org/address/0xdef6b98CD666aA0d43125FAF320Db60999D01913`. Claude's link opens the exact transaction anyway.
5. **Browser tab: catalog:** `https://tollgate-omega.vercel.app/catalog`, to show the listing gone and then back, if asked.
6. A phone hotspot, on and ready.

## Rehearse in the morning: disconnect and reconnect on your account (Step 3)
Do it once at home and once in L23 on the room's wifi. Each pass is about 90 seconds of clicking.
1. Dashboard → click the **Tollgate Investor Community** card → in the bar under the title, **Disconnect** → **Disconnect** (≈5 s). Check: it says *Disconnected*, `#stock-research` is *Paused*, and $ earned and the access log are unchanged.
2. **Connect Discord again** → **Connect Discord** (≈3 s) → Discord's screen: pick *Tollgate Investor Community*, **Authorize** (≈15–30 s; longer if Discord asks you to log in or solve a captcha, which is why tab 3 keeps you signed in).
3. You land on *Sell a Discord channel* with `#stock-research` already selected and *Paused · publish again*. Wait for the counts (≈3 s): **12 kept, 8 authors**. Check **Window 1, Delay 0**. Tick the rights box → **Publish again** (≈3 s).
4. "*… is on Toll Gate. Agents can buy it now.*" → **Manage it on your dashboard →**: the card is connected again, the channel is *Live*, and earlier sales are still there.
5. Optional: run the NVDA prompt in Desktop to see the whole loop. That's a real $0.02 to your own listing. If you want the dashboard back at $0.08 before the demo, remove rehearsal reads with `cd ~/conductor/workspaces/tollgate/bandung/server && uv run python ../.context/night/restore_gb.py` (dry run; the script lives only in that workspace), then add `--apply`. It removes only today's purchases from your payments-mcp wallet. **Don't run it after the demo.**

**If the reconnect fails on stage:**
- *"You're not the owner … don't have Manage Server"* or *"Discord didn't accept the sign-in"*: click **Connect Discord** once more (a code works once, and the state expires after 10 minutes).
- Discord's screen hangs, or it fails a second time: **don't debug on stage.** Say "Discord's being slow, here's the agent side", and run the **Burke prompt** instead. Articles and Substack aren't affected by a Discord disconnect. The NVDA listing stays paused until you reconnect after the talk.
- The preview says *Nothing in this window right now*: the window or delay is wrong. Set Window **1** (or 2) and Delay **0**. Tonight's messages are from Thu 18:38 ET and Fri 01:32 ET.

## Fallbacks for each thing that can fail live
| Fails | What you see | Do this |
|---|---|---|
| **Payment** | payments-mcp error, "settlement failed", or a 402 after paying | Retry the prompt once. If payments-mcp says you're signed out, its sign-in needs your email: skip it on stage. Instead, expand an earlier signed receipt in the dashboard access log and open its BaseScan link: same proof, from yesterday. The XRPL fallback needs a server restart: not on stage. |
| **The Discord reconnect** | Discord's screen errors or hangs | Above: retry once, then switch to the Burke prompt and reconnect after the talk. |
| **The agent doesn't find Toll Gate** | Claude answers from memory or the web | Check the chat has **Toll Gate** on under + > Connectors. Re-ask with "Use the Toll Gate connector's search_catalog first." Tested tonight: with "on Toll Gate" in the prompt, 12 of 12 runs went straight to Toll Gate. |
| **An empty Discord window** | The preview or the agent says nothing passed the filter, or a 409 "nothing to sell, you were not charged" | Edit the listing: Window 2, Delay 0, Save. If Discord itself is unreachable, a read sells the last good copy with a notice, and the receipt says `live: false`: say so, it's a feature. |
| **A double charge** | The dashboard ticks twice (+$0.04, 2 reads) | That's payments-mcp sending one payment twice (seen 1 of 5 Discord reads tonight). Say "the wallet retried; both are on-chain, both are receipted." |
| **Wifi** | Pages spin, Desktop can't reach tools | Switch to the phone hotspot (Cornell DNS has blocked some services before; see `docs/MPP.md`). Everything live is on public hosts: Vercel, Railway, Discord, Coinbase. |
| **Everything** | — | The site and the dashboard still show yesterday's real purchases and receipts. Walk through those, and say the live path was tested 10 times tonight (`AGENT_BEHAVIOR.md`). |
