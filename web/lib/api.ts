export const API_URL = (process.env.NEXT_PUBLIC_TOLLGATE_API_URL ?? "http://localhost:8000").replace(/\/$/, "");

/** The free metadata of a live Discord channel. Counts and names only: never message text. */
export type DiscordMeta = {
  community: string;
  channel: string;
  window_start: string;
  window_end: string;
  window_days: number;
  delay_hours: number;
  messages: number;
  messages_read: number;
  authors: number;
  tickers: string[];
  fetched_at: string;
};

export type Article = {
  id: string;
  title: string;
  author: string;
  abstract: string;
  preview: string;
  word_count: number;
  price_usd: string;
  price_usd_micros: number;
  price_xrp: string;
  license: "ai-input" | "ai-train";
  train_price_usd: string | null;
  allowed_agents: string[];
  reads: number;
  earned_usd_micros: number;
  source: "article" | "discord";
  discord: DiscordMeta | null;
};

/** The signed receipt an agent got with a paid read. */
export type Receipt = {
  payload: {
    article_id: string;
    title: string;
    content_hash: string;
    amount_usd: string;
    agent: string;
    purpose?: string;
    tx_hash?: string;
    explorer?: string;
    window?: { start: string; end: string; fetched_at: string; live: boolean };
    [key: string]: unknown;
  };
  signature: string;
};

export type Read = {
  tx_hash: string;
  rail: string;
  network: string;
  amount_usd_micros: number;
  fee_usd_micros: number;
  agent: string;
  created_at: string;
  title: string;
  article_id?: string;
  purpose?: string | null;
  receipt?: Receipt;
};

/** One thing an agent can buy: a channel, a post or a file. */
export type Listing = {
  id: string;
  title: string;
  abstract: string;
  kind: "channel" | "post" | "file";
  price_usd_micros: number;
  reads: number;
  earned_usd_micros: number;
  agents: string[];
  allowed_agents: string[];
  paused: boolean;
  created_at: string;
  last_read_at: string | null;
  discord: DiscordMeta | null;
  window_days?: number;
  delay_hours?: number;
  channel_id?: string;
};

/** Something the owner runs and has connected: a Discord server, a Substack, their files. */
export type Source = {
  key: string;
  platform: "discord" | "substack" | "files";
  name: string;
  detail: string;
  connected_as: string | null;
  /** False once the owner disconnects it: its listings are paused, its sales and receipts stay. */
  connected: boolean;
  manage_url: string;
  add_label: string;
  listings: Listing[];
  reads: number;
  earned_usd_micros: number;
  live: number;
  last_read_at: string | null;
};

/** How agents pay on this server: x402 on Base (the demo) or XRPL testnet (the fallback). */
export type Payment = { rail: "base" | "xrpl"; network: string; asset: string; pay_to?: string };

export type StripeStatus = { available: boolean; connected: boolean; payouts_enabled: boolean };

export type Dashboard = {
  sources: Source[];
  interest: string[];
  payment: Payment;
  payout: { method: string | null; xrpl_address: string | null; stripe: StripeStatus };
  xrp_usd_rate: string;
  balance_usd_micros: number;
  totals: { reads: number; earned_usd_micros: number; month_usd_micros: number };
  latest: Read | null;
  recent: Read[];
  pieces: {
    id: string;
    title: string;
    price_usd_micros: number;
    reads: number;
    earned_usd_micros: number;
    agents: string[];
    discord: DiscordMeta | null;
  }[];
  by_agent: { name: string; reads: number; earned_usd_micros: number }[];
};

export type Payout = {
  name: string;
  email: string | null;
  payout_method: string | null;
  xrpl_address: string | null;
  stripe: StripeStatus;
  payment: Payment;
  balance_usd_micros: number;
};

/** Fixed at build time from PAYMENT_RAIL, for copy on pages that don't fetch it. */
export const PAYMENT_RAIL = process.env.NEXT_PUBLIC_PAYMENT_RAIL === "xrpl" ? "xrpl" : "base";

/** Stands in for the paid text, which never reaches the browser. It is only ever shown blurred. */
export const BLURRED_FILLER =
  "The part that matters starts here, with the specifics an agent came for: names, numbers, the steps in order, " +
  "and what went wrong on the way. The rest of the piece follows from there, source by source, with each detail " +
  "in the place a reader would expect to find it.";

/** The placeholder rate behind every XRP amount shown. Prices are USD; only XRPL invoices use XRP. */
export const XRP_USD_RATE = Number(process.env.NEXT_PUBLIC_XRP_USD_RATE ?? "2");

/** Shows cents, with up to 6 decimals below $1 so a tiny price never displays as $0.00. */
export function usd(micros: number): string {
  const dollars = micros / 1_000_000;
  return dollars.toLocaleString("en-US", { style: "currency", currency: "USD", maximumFractionDigits: dollars < 1 ? 6 : 2 });
}

export const count = (n: number) => n.toLocaleString("en-US");

export const reads = (n: number) => `${count(n)} ${n === 1 ? "read" : "reads"}`;

export const shortAddress = (address: string) =>
  address.length > 12 ? `${address.slice(0, 5)}…${address.slice(-4)}` : address;

const EXPLORERS: Record<string, string> = {
  "eip155:8453": "https://basescan.org/tx/",
  "eip155:84532": "https://sepolia.basescan.org/tx/",
};

/** The link is built from the hash, so server data can never supply the URL scheme. Null for Stripe credit. */
export function txUrl(read: Pick<Read, "rail" | "network" | "tx_hash">): string | null {
  const hash = encodeURIComponent(read.tx_hash);
  if (read.rail === "base") return `${EXPLORERS[read.network] ?? EXPLORERS["eip155:8453"]}${hash}`;
  if (read.rail === "xrpl") return `https://testnet.xrpl.org/transactions/${hash}`;
  return null;
}

export function railName(read: Pick<Read, "rail">): string {
  return { base: "USDC on Base", xrpl: "XRPL", stripe: "Stripe credit" }[read.rail] ?? read.rail;
}

/** "Nov 29 18:00 – Dec 2 18:00 UTC", the window a Discord listing covers. */
export function windowRange(meta: Pick<DiscordMeta, "window_start" | "window_end">): string {
  const format = (iso: string) =>
    new Date(iso).toLocaleString("en-US", { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit", hour12: false, timeZone: "UTC" });
  return `${format(meta.window_start)} – ${format(meta.window_end)} UTC`;
}

/** "3 days, ending 24 hours ago" */
export function windowRule(days: number, delayHours: number): string {
  const span = `${days} ${days === 1 ? "day" : "days"}`;
  return delayHours ? `${span}, ending ${delayHours} ${delayHours === 1 ? "hour" : "hours"} ago` : `the last ${span}`;
}

export function timeAgo(iso: string, now: number): string {
  const seconds = Math.max(0, Math.round((now - Date.parse(iso)) / 1000));
  if (seconds < 10) return "just now";
  if (seconds < 60) return `${seconds}s ago`;
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`;
  if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ago`;
  return `${Math.floor(seconds / 86400)}d ago`;
}

/** FastAPI sends a string for our own errors and a list for validation errors. */
export async function errorMessage(response: Response): Promise<string> {
  try {
    const { detail } = await response.json();
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail) && detail[0]) return `${detail[0].loc?.at(-1) ?? "Input"}: ${detail[0].msg}`;
  } catch {
    // Not JSON. Fall through to the generic message.
  }
  return `The request failed (HTTP ${response.status}).`;
}
