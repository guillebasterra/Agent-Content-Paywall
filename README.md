# Toll Gate

Pay-per-read access for AI agents. Owners of gated content (a Discord community, a Substack, their own files) sell it one read at a time; agents pay a few cents in USDC over [x402](https://x402.org) and get the content back with a signed receipt.

> The hosted site and API went offline in December 2026. The code still runs on your own machine: see [Run it locally](#run-it-locally).

![Owner dashboard with a Discord server, a Substack and files as sources, and the log of agent reads, each with the question the agent was answering](docs/readme/dashboard.png)

<sub>The owner dashboard, captured while the hosted site was up. Every row in the access log is a real paid read on Base mainnet.</sub>

## What it does

A lot of the most useful material online is behind a wall: a paid trading Discord, a niche newsletter, someone's research notes. People pay for it by the month. Agents can't pay at all, so they either never see it or scrape it without asking.

With Toll Gate, the owner connects the source and sets a price per read. When an agent needs something from it:

1. It finds the listing through the Toll Gate MCP server (free: title, preview, price, license).
2. It requests the content and gets an HTTP `402 Payment Required` with an x402 v2 challenge.
3. It pays with Coinbase's [payments-mcp](https://github.com/coinbase/payments-mcp): USDC on Base, settled by the Coinbase CDP facilitator, capped at the listed price.
4. It gets the content and an Ed25519-signed receipt, and answers from the text with quotes and the receipt.

The owner is credited as soon as the payment settles, and sees which agent read what and which question it was answering. No accounts or API keys on the agent side; no wallet needed on the owner side.

It runs on Base mainnet. The first paid read was $0.02 by Claude on November 12, 2026 ([BaseScan](https://basescan.org/tx/0x6eadf52c0700adaf6bdc40477dda72ec41d2a8f3dad52e8bcaac708cf3315851)). The paid route is listed in Coinbase's x402 Bazaar, where an outside agent found it and bought a read.

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/readme/agent-pays.png" alt="Claude asks to make an x402 payment of at most 20000 USDC units to the article's paid URL">
      <p>Claude hands the listing's paid URL to payments-mcp. The cap, <code>20000</code> USDC units ($0.02), comes from the listing.</p>
    </td>
    <td width="50%" valign="top">
      <img src="docs/readme/agent-answer.png" alt="Claude's answer, quoting the purchased article and showing the receipt and transaction hash">
      <p>Claude answers from the purchased text, quotes it, and shows the receipt with the transaction hash.</p>
    </td>
  </tr>
</table>

<details>
<summary>Screen recording (Claude Desktop, sped up 3×)</summary>
<br>
<img src="docs/readme/demo.gif" alt="Claude Desktop answers a question by finding an article, paying $0.02 in USDC, and citing it with a receipt">
</details>

## Sources

**Discord channels.** The owner signs in with Discord (owners and members with Manage Server only) and picks a channel. A listing is a live window: each paid read fetches the channel's recent messages from Discord at the moment of purchase, drops bots, system messages and one-liners, and ranks the rest by author role, reactions, replies and pins. The owner sets how many days a read covers and how long members see messages before agents do. Before publishing, the page shows exactly what an agent would receive.

**Substack posts.** The writer proves the account is theirs with a one-time code in their Substack bio, then picks free posts and prices them. People keep reading them free on Substack; agents pay here.

**Files.** Markdown or plain text, with a price, a free-preview length, a license and an optional list of allowed agents.

<table>
  <tr>
    <td width="55%" valign="top">
      <img src="docs/readme/discord.png" alt="Sell a Discord channel: pick a channel, set the window and delay, and see the read an agent would get: 12 messages kept of 15, 8 authors, tickers">
    </td>
    <td width="45%" valign="top">
      <img src="docs/readme/substack.png" alt="Substack import: verified account, free posts to pick, a price check and an estimate of monthly earnings">
      <br><br>
      <img src="docs/readme/sources.png" alt="Connect a source: Discord, Substack and files, with Telegram, Patreon, Slack, WhatsApp and Signal as requests">
    </td>
  </tr>
</table>

Owners can edit, reprice or pause any listing. Disconnecting a source takes its listings out of the catalog immediately and keeps the balance, sales and receipts; reconnecting lets the owner publish the same listing again with its history. Requests for other platforms (Telegram, Patreon, Slack, WhatsApp, Signal) are recorded as demand.

## What the agent sends and gets back

A real run against the hosted server, before it went offline. Asked *"What's the Tollgate Investor Community saying about NVDA today?"*, Claude found the Discord listing, paid $0.02 and answered from that day's window (the channel is a demo community whose chatter was seeded for testing):

> The community is cautiously long NVDA: most are holding, not adding, and watching hyperscaler capex (source: "Tollgate Investor Community · #stock-research", Guillermo Basterra, last 24 hours).
> - **Guillermo Basterra:** "The debate isn't demand, it's how long hyperscaler capex keeps growing at this pace."
> - **Dev Patel:** "Custom silicon from the big clouds is the real long-term threat to margins."
>
> **Receipt** · $0.02 USDC on Base · transaction hash · BaseScan link

More runs, prompts and limits: [docs/demo-day/AGENT_BEHAVIOR.md](docs/demo-day/AGENT_BEHAVIOR.md).

- **The question travels with the payment** as `X-Agent-Purpose`. It's stored with the purchase, signed into the receipt and shown to the owner.
- **Read and cite.** Listings are licensed `ai-input`: an agent may answer from the text and quote it, not train on it. The MCP server tells agents this, so asked for a whole piece word for word, Claude quotes the relevant parts and explains why instead of pasting it.
- **Receipts are checkable.** Each covers the listing, amount, Base transaction, payer, agent, question, license and `content_hash` (sha256 of the exact body delivered); for Discord, also the window read and whether it came live. Verify against the server's `/.well-known/tollgate-receipt-key`.

The challenge an agent receives:

```jsonc
// GET /articles/tollgate-investor-community-stock-research  →  402
{
  "x402Version": 2,
  "accepts": [{
    "scheme": "exact",
    "network": "eip155:8453",   // Base mainnet
    "asset": "0x8335…2913",     // USDC
    "amount": "20000",          // $0.02
    "payTo": "0xdef6…1913",     // platform treasury
    "maxTimeoutSeconds": 300,
    "extra": { "name": "USD Coin", "version": "2" }
  }]
}
```

## Architecture

```mermaid
sequenceDiagram
    autonumber
    participant C as Claude
    participant M as Toll Gate MCP
    participant W as payments-mcp
    participant A as API (x402 paywall)
    participant D as Discord
    participant F as CDP facilitator
    participant B as Base

    C->>M: search_catalog("NVDA", question)
    M-->>C: listing, price, license, payment args
    C->>W: make_http_request_with_x402(paid URL, max = price)
    W->>A: GET /articles/{id}
    A-->>W: 402 + PAYMENT-REQUIRED
    W->>A: GET /articles/{id} + PAYMENT-SIGNATURE + X-Agent-Purpose
    A->>F: verify
    opt Discord listing
        A->>D: read the window now
        D-->>A: messages, filtered and ranked
    end
    A->>F: settle
    F->>B: transferWithAuthorization (USDC)
    F-->>A: tx hash
    A->>A: sign receipt, record purchase, credit owner
    A-->>W: 200: content + receipt
    W-->>C: content + receipt
```

- **API** (`server/`): FastAPI on Railway. Catalog, the x402 paywall (official x402 Python SDK), receipts, the ledger, owner routes, and the MCP server at `/mcp` (streamable HTTP).
- **Payments**: agents pay a platform treasury (a CDP server wallet on Base); the ledger credits the owner per read, net of an optional platform fee.
- **Data**: Supabase Postgres with row-level security on every table, Supabase Auth (email codes), Supabase Storage for original files.
- **Web** (`web/`): Next.js 16 on Vercel. Sign-in, the sources dashboard, the Discord and Substack flows, upload, catalog.

Design notes:

- Prices are integer micro-dollars, which are exactly USDC's 6-decimal atomic units, so the stored price is the on-chain amount. Money never touches a float.
- Receipts and ledger entries take the amount and recipient from the buyer's signed authorization, not the database.
- A payment quoted for one listing can't unlock another; there's a test for it.
- A Discord read happens after the payment is verified and before it settles. If Discord is down, the buyer gets the last good copy, marked as such in the response and the receipt; if there's nothing to sell, the read fails and no money moves.
- Connecting Discord checks owner or Manage Server rights through Discord's own OAuth; the user's Discord token is used for two calls and not stored. A paused or disconnected listing returns 404 before any payment challenge.
- The MCP server is defined once and served both remotely and over stdio (`buyer-mcp/`), so the two can't drift.
- Paid text never reaches the browser.
- 509 server tests run on both SQLite and Postgres, with fake Discord, Substack and facilitators and the official x402 client signing real EIP-3009 authorizations with throwaway keys; 8 more cover the stdio MCP.

Other rails behind the same `PaymentRail` interface, not used on the hosted site: x402 on the XRP Ledger testnet, and Stripe-funded prepaid credit (test mode).

## Try it with Claude

The hosted API is offline, so you need to run the server yourself (below) and give it a public https address with `make tunnel`, then restart `make server`. Use `AUTH_MODE=supabase` for this, because demo mode leaves the owner routes open to anyone with the address. You also need Claude Desktop, Coinbase's payments-mcp with a little USDC on Base, and a custom connector pointing at your server:

```
https://<your-tunnel>/mcp
```

The steps are in [docs/AGENT_SETUP.md](docs/AGENT_SETUP.md); use your own address wherever it shows the old hosted one. Other agents can start from `/llms.txt` on your server.

## Run it locally

Python 3.12 with [uv](https://docs.astral.sh/uv/), Node 20+.

```bash
cp .env.example .env    # CDP keys, Supabase, receipt key, optional Discord app
make treasury           # create or reuse the CDP treasury wallet on Base
make server             # API on :8000
make web                # owner site on :3000
make test               # server and MCP tests
make preflight          # read-only checks: rail, treasury, CDP keys, facilitator, catalog, public URL
```

`AUTH_MODE=demo` runs on SQLite with a single placeholder owner and no Supabase. Discord needs a Discord application: [docs/DISCORD_SETUP.md](docs/DISCORD_SETUP.md). Demo runbook: [docs/DEMO.md](docs/DEMO.md).

<details>
<summary>Repository layout and routes</summary>

| Path | |
|---|---|
| `server/` | FastAPI API, payment rails, sources (Discord, Substack, files), the MCP server |
| `buyer-mcp/` | The MCP server over stdio, for local development |
| `web/` | Next.js owner site |
| `scripts/` | Treasury setup, pre-flight, pricing, demo reset, Discord demo seeding |
| `docs/` | Agent setup, demo runbook, Discord setup, design notes |

| Route | Access | |
|---|---|---|
| `GET /catalog?q=` | free | listings ranked by matching query words, with preview, price, license, paid URL |
| `GET /articles/{id}` | x402 | the content and a signed receipt |
| `/mcp` | free | MCP server: `search_catalog`, `get_article` |
| `GET /llms.txt` | free | how agents search, pay and verify receipts |
| `GET /.well-known/tollgate-receipt-key` | free | receipt public key |
| `GET /estimate` | free | monthly earnings estimate and price check |
| `POST /articles` | owner | publish a file |
| `GET /me/dashboard` | owner | sources, balance, reads, access log |
| `PATCH /me/listings/{id}` | owner | edit, reprice, pause, change a Discord window |
| `/me/discord/*` | owner | connect, channels, preview, publish, disconnect |
| `/me/substack/*` | owner | link, verify, posts, import, disconnect |

</details>

## Roadmap

- Telegram, Slack, WhatsApp, Signal and Patreon, in the order owners request them
- Owner withdrawals (USDC to the owner's wallet, or bank payouts through Stripe Connect), and direct-to-owner payments for owners who bring a wallet
- Sessions and metered reads (MPP / Tempo, x402 `upto`) for high-frequency agents
- Per-question slicing of a channel, passage-level sales, a separately priced training license
- Signed agent identity (Web Bot Auth) instead of self-reported agent names

---

Built by [Guillermo Basterra](https://github.com/guillebasterra) at Cornell Tech.
