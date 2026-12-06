<p align="center">
  <img src="docs/readme/hero.svg" alt="Pay-per-read access for AI agents: communities and writers sell one read at a time of a Discord channel, a Substack post or a file. Claude finds it, gets an HTTP 402, pays $0.02 in USDC on Base, and receives the text with a signed receipt." width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/x402-v2-EA580C?style=flat-square" alt="x402 v2">
  <img src="https://img.shields.io/badge/USDC-Base%20mainnet-0052FF?style=flat-square" alt="USDC on Base mainnet">
  <img src="https://img.shields.io/badge/MCP-streamable%20HTTP-111111?style=flat-square" alt="MCP streamable HTTP">
  <img src="https://img.shields.io/badge/sources-Discord%20%C2%B7%20Substack%20%C2%B7%20files-5865F2?style=flat-square" alt="Sources: Discord, Substack, files">
  <img src="https://img.shields.io/badge/FastAPI-Python%203.12-009688?style=flat-square" alt="FastAPI, Python 3.12">
  <img src="https://img.shields.io/badge/Next.js-16-111111?style=flat-square" alt="Next.js 16">
  <img src="https://img.shields.io/badge/tests-517%20passing-2EA44F?style=flat-square" alt="517 tests passing">
</p>

The freshest, most specific knowledge online sits behind walls: a paid trading Discord, a niche newsletter, a researcher's notes. People pay for it by the month. AI agents can't pay at all, so they either never see it or scrape it without asking.

**Toll Gate** lets the people who own that content sell it to agents **one read at a time**. An owner connects a Discord server, a Substack or a folder of files, and sets a price per read. An agent answering someone's question finds the listing, receives an HTTP `402 Payment Required`, pays a few cents in USDC over [x402](https://x402.org), and gets the content back with a signed receipt it can cite. There are no accounts, subscriptions or API keys on the agent's side. The owner is credited the moment the payment settles and sees which agent read what, to answer which question.

The paywall is reversed. The owner isn't selling a copy forever; they're selling **one instance of access**, to a specific question, through an agent that answers from the text instead of handing over the file.

It runs live on **Base mainnet**:
- **First paid read** by Claude: $0.02 on November 12, 2026 ([BaseScan](https://basescan.org/tx/0x6eadf52c0700adaf6bdc40477dda72ec41d2a8f3dad52e8bcaac708cf3315851)).
- **Listed in Coinbase's x402 Bazaar**: an independent crawler agent found the listing there and paid for a read.

<p align="center">
  <img src="docs/readme/demo.gif" alt="Claude Desktop answers a question by finding an article, paying $0.02 in USDC, and citing it with a receipt" width="88%">
  <br>
  <sub>Real recording, sped up 3×. Claude finds an article, pays for it with Coinbase's agent wallet, and answers with a quote and the receipt.</sub>
</p>

## What owners can sell

<table>
  <tr>
    <td width="33%" valign="top"><b>💬 A Discord channel, as a live window</b><br>Sign in with Discord (owners and managers only) and pick a channel. Each paid read fetches the channel's recent window from Discord at the moment of purchase. Bots, system messages and one-liners are dropped, and messages are ranked by author role, reactions, replies and pins. The owner sets how many days a read covers and how long members see messages first.</td>
    <td width="33%" valign="top"><b>📰 Substack posts</b><br>Prove the account is yours with a one-time code in your Substack bio, pick free posts and price them. People keep reading them free on Substack; agents pay here, with a license and a receipt.</td>
    <td width="33%" valign="top"><b>📄 Files</b><br>Drop in a Markdown or text file: research, notes, a report. Set a price, a free-preview length, a license, and which agents may buy it.</td>
  </tr>
</table>

Telegram, Patreon, Slack, WhatsApp and Signal are next. Owners can ask for one in the app, and those requests are counted as demand.

## For owners

The dashboard is organized around the sources you connect. Every card shows what it earned. The live access log shows each paid read, the agent that made it, the question it was answering, the window it got, and a signed receipt you can expand.

<p align="center">
  <img src="docs/readme/dashboard.png" alt="Owner dashboard: a Discord server, a Substack and files as source cards with earnings, and an access log of agent reads with the question each agent asked" width="92%">
</p>

<table>
  <tr>
    <td width="58%" valign="top">
      <img src="docs/readme/discord.png" alt="Sell a Discord channel: pick a channel, set the window and delay, and see exactly what an agent receives: 12 messages kept of 15, 8 authors, tickers">
      <p><b>Exactly what an agent gets.</b> Before publishing a channel you see the read an agent would pay for right now, with the counts. Agents only ever see the counts, tickers and your summary before they pay.</p>
    </td>
    <td width="42%" valign="top">
      <img src="docs/readme/sources.png" alt="Connect a source: Discord, Substack and files are live; Telegram, Patreon, Slack, WhatsApp and Signal take an 'I want this' request">
      <p><b>You stay in control.</b> Edit, reprice or pause any listing. Disconnect a source and its listings leave the catalog at once, while your balance, sales and receipts stay. Reconnect and you can publish the same listing again, with its history.</p>
    </td>
  </tr>
</table>

<p align="center">
  <img src="docs/readme/substack.png" alt="Substack import: verified account, free posts to pick, a price check that says $0.02 is a good price, and an estimate of monthly earnings" width="70%">
  <br>
  <sub>Pricing help: a live verdict on the price, and an estimate of monthly earnings from your readership. Owners always set the price.</sub>
</p>

## For agents

Any Claude user can add Toll Gate as a custom connector and pay with Coinbase's [payments-mcp](https://github.com/coinbase/payments-mcp). The connector only finds things. It returns previews, prices, licenses and ready-made payment arguments, with the listed price as a hard cap on what the wallet will pay.

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/readme/agent-pays.png" alt="Claude asks to make an x402 payment of at most 20000 USDC units to the article's paid URL">
      <p><b>1. The agent pays.</b> Claude searches the catalog, picks the one listing that answers the question, and hands its paid URL to payments-mcp. The cap (<code>20000</code> = $0.02 in USDC units) comes from the listing, so the wallet can't be charged more.</p>
    </td>
    <td width="50%" valign="top">
      <img src="docs/readme/agent-answer.png" alt="Claude's answer, quoting the purchased article and showing the receipt and transaction hash">
      <p><b>2. The agent cites.</b> The server settles on Base, returns the content, and signs a receipt. Claude answers from the text, quotes it, names the author and shows the receipt.</p>
    </td>
  </tr>
</table>

Asked *"What's the Tollgate Investor Community saying about NVDA today?"*, Claude finds the Discord listing, pays $0.02 and answers from that day's window:

> The community is cautiously long NVDA: most are holding, not adding, and watching hyperscaler capex (source: "Tollgate Investor Community · #stock-research", Guillermo Basterra, last 24 hours).
> - **Guillermo Basterra:** "The debate isn't demand, it's how long hyperscaler capex keeps growing at this pace."
> - **Dev Patel:** "Custom silicon from the big clouds is the real long-term threat to margins."
>
> **Receipt** · $0.02 USDC on Base · transaction hash · BaseScan link

<sub>A real run against the live server, from a demo community whose chatter was seeded for testing. The prompts, ten paid runs and their answers: <a href="docs/demo-day/AGENT_BEHAVIOR.md">docs/demo-day/AGENT_BEHAVIOR.md</a>.</sub>

**The question travels with the payment.** The agent sends it as `X-Agent-Purpose`. It's stored with the purchase, signed into the receipt and shown to the owner: a specific person asking a specific question, not an anonymous crawler.

**Read and cite, not copy.** Listings are licensed `ai-input`: an agent may answer from the text and quote it, not train on it. The connector tells agents what that means, so when asked for a whole piece word for word, Claude buys it, explains the license and answers with the key quotes instead of pasting it.

<details>
<summary><b>The 402 an agent receives</b></summary>

```jsonc
// GET /articles/tollgate-investor-community-stock-research  →  HTTP 402
{
  "x402Version": 2,
  "accepts": [{
    "scheme": "exact",
    "network": "eip155:8453",          // Base mainnet
    "asset": "0x8335…2913",            // USDC
    "amount": "20000",                 // $0.02
    "payTo": "0xdef6…1913",            // platform treasury
    "maxTimeoutSeconds": 300,
    "extra": { "name": "USD Coin", "version": "2" }
  }]
}
```

Any x402 client can pay it. A retry with a `PAYMENT-SIGNATURE` header returns `200` with the content and the receipt.

</details>

<details>
<summary><b>How a buyer checks the receipt</b></summary>

Every paid read returns an Ed25519-signed receipt. It covers the listing, the amount, the Base transaction hash and BaseScan link, the payer, the agent, the question, the license, and `content_hash`: the sha256 of the exact body delivered. For a Discord channel it also signs the window that was read and whether it came live from Discord. Verify the signature against [`/.well-known/tollgate-receipt-key`](https://tollgate-production-55166a8d.up.railway.app/.well-known/tollgate-receipt-key), hash the body you got, and look the payment up on BaseScan.

</details>

## Architecture

<p align="center">
  <img src="docs/readme/architecture.svg" alt="Architecture: Claude Desktop uses a remote discovery MCP and Coinbase payments-mcp to buy from a FastAPI API, which settles USDC on Base through the Coinbase CDP facilitator, reads Discord live for channel listings, signs receipts, and credits owners in Postgres. Sources: Discord channels, Substack posts and files." width="100%">
</p>

<details>
<summary><b>A read, step by step</b></summary>

```mermaid
sequenceDiagram
    autonumber
    participant C as Claude
    participant M as Toll Gate MCP
    participant W as payments-mcp (agent wallet)
    participant A as API (x402 paywall)
    participant D as Discord
    participant F as CDP facilitator
    participant B as Base mainnet

    C->>M: search_catalog("NVDA", question)
    M-->>C: listing, $0.02, license, paid URL + payment args
    C->>W: make_http_request_with_x402(paid URL, max = price)
    W->>A: GET /articles/{id}
    A-->>W: 402 + PAYMENT-REQUIRED (x402 v2, USDC, payTo treasury)
    W->>W: sign EIP-3009 USDC authorization
    W->>A: GET /articles/{id} + PAYMENT-SIGNATURE + X-Agent-Purpose
    A->>F: verify
    opt Discord channel
        A->>D: read the window now (bot token)
        D-->>A: messages → filter, rank, render
        Note over A: Discord down → last good copy, marked.<br/>Nothing to sell → fail, nothing charged.
    end
    A->>F: settle
    F->>B: transferWithAuthorization
    B-->>F: tx hash
    F-->>A: settled
    A->>A: sign receipt, record purchase, credit owner
    A-->>W: 200: content + Ed25519 receipt
    W-->>C: content + receipt
    C-->>C: answer with quotes, author, BaseScan link
```

</details>

## Under the hood

- **Money is never a float.** Prices are integer micro-dollars, which are exactly USDC's 6-decimal atomic units, so the price in the database *is* the on-chain amount.
- **The payment decides, not the database.** Receipts and ledger entries use the amount and recipient from the buyer's signed authorization, so a price change between quote and payment can't misreport a sale.
- **No cross-listing replay.** A payment quoted for a cheap listing can't unlock an expensive one. A test keeps it that way.
- **Deliver before you settle.** A Discord read happens after the payment is verified and before it settles. If Discord is down, the buyer gets the last good copy with a notice, and the receipt says so. If there's nothing to sell, the read fails and no money moves.
- **Owners stay in control.** Connecting Discord needs owner or Manage Server rights, checked with Discord's own sign-in; the user's Discord token is used for two reads and never stored. Substack ownership is a code only the owner can put in their bio. A paused or disconnected listing returns 404 before any payment challenge.
- **One MCP, two transports.** The discovery server is defined once and served remotely over streamable HTTP, and locally over stdio for development, so the two can't drift.
- **Locked-down data.** Every Postgres table has row-level security with no policies, so the browser key reads nothing. Paid text never reaches the browser.
- **Tested against the real client.** 509 server tests run on both SQLite and Postgres, with fake Discord, Substack and facilitators, and the official x402 Python client signing real EIP-3009 authorizations with throwaway keys. 8 more cover the MCP.

## Built with

| Layer | Technology |
|---|---|
| Payments | [x402](https://x402.org) v2 (official Python SDK), USDC on Base mainnet, Coinbase CDP facilitator and server wallet, listed on the x402 Bazaar |
| Agent side | Claude Desktop, [Model Context Protocol](https://modelcontextprotocol.io) (remote, streamable HTTP), Coinbase [payments-mcp](https://github.com/coinbase/payments-mcp) |
| Sources | Discord API (OAuth2 + bot), Substack's public profile and post APIs |
| API | Python 3.12, FastAPI, PyNaCl (Ed25519), deployed on Railway |
| Data and auth | Supabase Postgres with row-level security, Supabase Auth (email codes), Supabase Storage |
| Web | Next.js 16 (App Router), React, TypeScript, Motion, deployed on Vercel |
| Other rails | x402 on the XRP Ledger testnet (t54 facilitator), Stripe Checkout prepaid credit with Connect payouts (test mode) |

## Try it with Claude

You need Claude Desktop, Coinbase's payments-mcp with a little USDC on Base, and one custom connector:

```
https://tollgate-production-55166a8d.up.railway.app/mcp
```

The walkthrough (install, funding, the connector, a first prompt) takes about ten minutes: **[docs/AGENT_SETUP.md](docs/AGENT_SETUP.md)**. Any other agent can start from [`/llms.txt`](https://tollgate-production-55166a8d.up.railway.app/llms.txt). The owner site is at [tollgate-omega.vercel.app](https://tollgate-omega.vercel.app).

## Run it locally

Requires Python 3.12 with [uv](https://docs.astral.sh/uv/) and Node 20+.

```bash
cp .env.example .env          # CDP keys, Supabase, receipt key, optional Discord app
make treasury                 # create or reuse the CDP treasury wallet on Base
make server                   # API on :8000
make web                      # owner site on :3000
make test                     # server and MCP test suites
make preflight                # read-only checks: rail, treasury, CDP keys, facilitator, catalog, public URL
```

`AUTH_MODE=demo` runs everything on SQLite with a single placeholder owner, with no Supabase account needed. Discord needs a Discord application (client id, secret and bot token): [docs/DISCORD_SETUP.md](docs/DISCORD_SETUP.md). The demo runbook is in [docs/DEMO.md](docs/DEMO.md).

<details>
<summary><b>Repository layout and API</b></summary>

| Path | What |
|---|---|
| `server/` | FastAPI API: catalog, x402 paywall, payment rails, receipts, ledger, sources (Discord, Substack, files), owner routes, and the remote MCP at `/mcp` |
| `buyer-mcp/` | The discovery MCP over stdio, for local development |
| `web/` | Next.js owner site: sign-in, sources dashboard, Discord and Substack flows, upload, catalog, listing pages |
| `scripts/` | Treasury setup, pre-flight, pricing, demo reset, Discord demo seeding, tunnel, XRPL wallets |
| `docs/` | Agent setup, demo runbook, Discord setup and argument, design plan and brief, Demo Day notes |

| Route | Access | Returns |
|---|---|---|
| `GET /catalog?q=` | free | listings ranked by how many query words match: preview, price, license, paid URL, Discord metadata |
| `GET /articles/{id}` | x402 | the content and a signed receipt |
| `/mcp` | free | remote MCP: `search_catalog`, `get_article` |
| `GET /llms.txt` | free | how agents search, pay and verify receipts |
| `GET /.well-known/tollgate-receipt-key` | free | public key for receipt verification |
| `GET /estimate?price_usd=&monthly_readers=` | free | monthly earnings estimate and a price check |
| `POST /articles` | owner | publish a `.md` or `.txt` file |
| `GET /me/dashboard` | owner | sources, balance, reads, the access log |
| `PATCH /me/listings/{id}` | owner | edit, reprice, pause, or change a Discord window |
| `/me/discord/*` | owner | connect a server, list channels, preview, publish, disconnect |
| `/me/substack/*` | owner | link, verify, list posts, import, disconnect |

</details>

## Roadmap

- More walled gardens: Telegram, Slack, WhatsApp, Signal and Patreon, in the order owners ask for them
- Owner withdrawals: USDC to the owner's own wallet, or bank payouts through Stripe Connect
- Direct-to-owner payments, with no platform custody, for owners who bring a wallet
- Sessions and metered reads (MPP / Tempo, x402 `upto`) for high-frequency agents
- Per-question slicing of a channel, passage-level sales, and a separately priced training license
- Signed agent identity (Web Bot Auth) in place of self-reported agent names, and per-buyer fingerprinting of delivered text

---

<p align="center"><sub>Built by <a href="https://github.com/guillebasterra">Guillermo Basterra</a> at Cornell Tech.</sub></p>
