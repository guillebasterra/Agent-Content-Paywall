"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { motion } from "motion/react";
import { useEffect, useState } from "react";
import { BRAND, type Platform, PlatformIcon } from "@/components/brand-icons";
import { type Listing, type Read, type Source, count, errorMessage, reads as readsLabel, timeAgo, usd, windowRange, windowRule } from "@/lib/api";
import { writerFetch } from "@/lib/api-client";
import { setPendingUpload } from "@/lib/pending-upload";
import AccessLog from "./access-log";

const NOUN: Record<Source["platform"], [string, string]> = {
  discord: ["channel", "channels"],
  substack: ["post", "posts"],
  files: ["file", "files"],
};
const KIND: Record<Source["platform"], string> = { discord: "Discord server", substack: "Substack", files: "Uploads" };

function plural(n: number, [one, many]: [string, string]) {
  return `${count(n)} ${n === 1 ? one : many}`;
}

export function PlatformMark({ platform, size = 40 }: { platform: Platform; size?: number }) {
  return (
    <span className="platform-mark" style={{ background: BRAND[platform], width: size, height: size }}>
      <PlatformIcon platform={platform} size={Math.round(size * 0.5)} />
    </span>
  );
}

/** How cards move between the grid and the stack: a soft spring, each card a beat after the one before. */
export const CARD_SPRING = { type: "spring", stiffness: 300, damping: 32, mass: 0.9 } as const;

/**
 * One connected source. The whole card opens it; a file dropped on Files goes straight to upload.
 * It keeps one layout id in the grid and in the stack, so motion flies it from one place to the other.
 */
export function SourceCard({ source, now, onOpen, selected = false, index = 0 }: {
  source: Source;
  now: number;
  onOpen: () => void;
  selected?: boolean;
  index?: number;
}) {
  const router = useRouter();
  const [dragging, setDragging] = useState(false);
  const files = source.platform === "files";
  const status = source.listings.length === 0
    ? `No ${NOUN[source.platform][1]} listed yet`
    : `${plural(source.live, NOUN[source.platform])} live${source.listings.length > source.live ? ` · ${count(source.listings.length - source.live)} paused` : ""}`;
  return (
    <motion.button
      layout
      transition={{ ...CARD_SPRING, delay: index * 0.03 }}
      type="button"
      aria-pressed={selected}
      className={["source-card", dragging && "source-card-drop", selected && "source-card-selected"].filter(Boolean).join(" ")}
      style={selected ? ({ "--brand": BRAND[source.platform] } as React.CSSProperties) : undefined}
      onClick={onOpen}
      onDragOver={files ? (e) => { e.preventDefault(); setDragging(true); } : undefined}
      onDragLeave={files ? () => setDragging(false) : undefined}
      onDrop={files ? (e) => {
        e.preventDefault();
        setDragging(false);
        const file = e.dataTransfer.files[0];
        if (file) {
          setPendingUpload(file);
          router.push("/upload");
        }
      } : undefined}
    >
      <motion.span layout="position" className="source-head">
        <PlatformMark platform={source.platform} />
        <span className="source-names">
          <span className="source-name">{source.name}</span>
          <span className="muted small">{KIND[source.platform]} · {source.detail}</span>
        </span>
      </motion.span>
      <motion.span layout="position" className={source.live ? "source-status source-status-live" : "source-status"}>
        {source.live > 0 && <span className="live-dot" aria-hidden="true" />}
        {dragging ? "Drop to upload" : status}
      </motion.span>
      <motion.span layout="position" className="source-stats">
        <span><strong>{usd(source.earned_usd_micros)}</strong> earned</span>
        <span>{readsLabel(source.reads)}</span>
        <span className="muted">{source.last_read_at && now ? `last ${timeAgo(source.last_read_at, now)}` : "no reads yet"}</span>
      </motion.span>
    </motion.button>
  );
}

export function ConnectCard({ onOpen, compact = false, index = 0 }: { onOpen: () => void; compact?: boolean; index?: number }) {
  return (
    <motion.button layout transition={{ ...CARD_SPRING, delay: index * 0.03 }} type="button"
      className={compact ? "source-card source-card-add source-card-add-compact" : "source-card source-card-add"} onClick={onOpen}>
      <motion.span layout="position" className="source-add-plus" aria-hidden="true">+</motion.span>
      <motion.span layout="position" className="source-name">Connect a source</motion.span>
      {!compact && <span className="muted small">Discord, Substack, files. Telegram, Patreon and Slack next.</span>}
    </motion.button>
  );
}

type Option = { platform: Platform; name: string; what: string; href?: string; cta?: string };

const LIVE: Option[] = [
  { platform: "discord", name: "Discord", what: "Sell a channel's latest messages as a live window. Members keep the live chat.", href: "/upload/discord", cta: "Connect Discord" },
  { platform: "substack", name: "Substack", what: "Keep posts free for people. Agents pay per read.", href: "/upload/substack", cta: "Connect Substack" },
  { platform: "files", name: "Your files", what: "Upload research, notes or a report as .md or .txt.", href: "/upload", cta: "Upload a file" },
];
const SOON: Option[] = [
  { platform: "telegram", name: "Telegram", what: "Groups and channels, read by a bot you add." },
  { platform: "patreon", name: "Patreon", what: "Member-only posts, sold per agent read." },
  { platform: "slack", name: "Slack", what: "An expert workspace's Q&A, for agents your members trust." },
  { platform: "whatsapp", name: "WhatsApp", what: "Group discussions, with members' consent." },
  { platform: "signal", name: "Signal", what: "Private groups, read only when an agent pays." },
];

/** Every way to add a source. Platforms we don't connect yet take a request, which counts as demand. */
export function ConnectPicker({ requested, onRequested, onClose }: {
  requested: string[];
  onRequested: (platforms: string[]) => void;
  onClose: () => void;
}) {
  const [busy, setBusy] = useState<string | null>(null);

  useEffect(() => {
    const close = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, [onClose]);

  async function request(platform: string) {
    setBusy(platform);
    const response = await writerFetch("/me/source-interest", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ platform }),
    }).catch(() => null);
    if (response?.ok) onRequested((await response.json()).platforms);
    setBusy(null);
  }

  return (
    <div className="overlay" onClick={onClose}>
      <div className="dialog" role="dialog" aria-modal="true" aria-labelledby="connect-h" onClick={(e) => e.stopPropagation()}>
        <div className="dialog-head">
          <div>
            <h2 id="connect-h" className="dialog-title">Connect a source</h2>
            <p className="muted small">
              Anything you run that agents would pay to read. You choose what they see, for how long, and at what price.
            </p>
          </div>
          <button type="button" className="icon-button" aria-label="Close" onClick={onClose}>×</button>
        </div>
        <div className="picker">
          {LIVE.map((o) => (
            <Link key={o.platform} href={o.href!} className="picker-tile">
              <PlatformMark platform={o.platform} size={36} />
              <span className="picker-text">
                <span className="strong">{o.name}</span>
                <span className="muted small">{o.what}</span>
              </span>
              <span className="button button-small button-brand" style={{ background: BRAND[o.platform], borderColor: BRAND[o.platform] }}>{o.cta}</span>
            </Link>
          ))}
        </div>
        <h3 className="picker-soon-title">Coming next</h3>
        <div className="picker picker-soon">
          {SOON.map((o) => {
            const asked = requested.includes(o.platform);
            return (
              <div key={o.platform} className="picker-tile picker-tile-soon">
                <PlatformMark platform={o.platform} size={36} />
                <span className="picker-text">
                  <span className="strong">{o.name}</span>
                  <span className="muted small">{o.what}</span>
                </span>
                <button type="button" className="button button-small button-outline" disabled={asked || busy === o.platform}
                  onClick={() => request(o.platform)}>
                  {asked ? "Requested ✓" : busy === o.platform ? "…" : "I want this"}
                </button>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

type Preview = { messages: number; messages_read: number; authors: number; tickers: string[]; body: string; window_start: string; window_end: string };

/** One listing in the panel: a summary line, and an editor that opens in place. */
function ListingRow({ listing, guildId, onSaved, locked = false }: {
  listing: Listing;
  guildId: string | null;
  onSaved: () => void;
  locked?: boolean;
}) {
  const [editing, setEditing] = useState(false);
  const [title, setTitle] = useState(listing.title);
  const [abstract, setAbstract] = useState(listing.abstract);
  const [price, setPrice] = useState((listing.price_usd_micros / 1_000_000).toString());
  const anyAgent = listing.allowed_agents.includes("*");
  const [who, setWho] = useState<"any" | "some">(anyAgent ? "any" : "some");
  const [agents, setAgents] = useState(anyAgent ? "Claude" : listing.allowed_agents.join(", "));
  const [days, setDays] = useState(String(listing.window_days ?? 3));
  const [delay, setDelay] = useState(String(listing.delay_hours ?? 24));
  const [preview, setPreview] = useState<Preview | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const channel = listing.kind === "channel";

  async function save(changes: Record<string, unknown>) {
    setBusy(true);
    setMessage("");
    const response = await writerFetch(`/me/listings/${encodeURIComponent(listing.id)}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(changes),
    }).catch(() => null);
    setBusy(false);
    if (!response) return setMessage("The backend can't be reached right now.");
    if (!response.ok) return setMessage(await errorMessage(response));
    const data = await response.json();
    setMessage(data.notice ?? "Saved.");
    onSaved();
  }

  function saveAll() {
    const changes: Record<string, unknown> = { title, abstract, price_usd: price.trim() };
    changes.allowed_agents = who === "any" ? ["*"] : agents.split(",").map((a) => a.trim()).filter(Boolean);
    if (channel) {
      changes.window_days = Number(days);
      changes.delay_hours = Number(delay);
    }
    save(changes);
  }

  /** Read the channel now, with the settings in the form, exactly as a paid read would. */
  async function loadPreview() {
    if (!guildId || !listing.channel_id) return;
    setBusy(true);
    setMessage("");
    const response = await writerFetch("/me/discord/preview", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ guild_id: guildId, channel_id: listing.channel_id, window_days: Number(days), delay_hours: Number(delay) }),
    }).catch(() => null);
    setBusy(false);
    if (!response) setMessage("The backend can't be reached right now.");
    else if (response.ok) setPreview(await response.json());
    else setMessage(await errorMessage(response));
  }

  const meta = listing.discord;
  return (
    <li className={listing.paused ? "listing listing-paused" : "listing"}>
      <div className="listing-summary">
        <div className="listing-text">
          <Link href={`/articles/${encodeURIComponent(listing.id)}`} className="listing-title">{listing.title}</Link>
          <span className="muted small">
            {channel && meta
              ? `${windowRule(meta.window_days, meta.delay_hours)} · ${count(meta.messages)} messages now${meta.tickers.length ? ` · ${meta.tickers.slice(0, 4).map((t) => `$${t}`).join(" ")}` : ""}`
              : listing.abstract || (listing.kind === "post" ? "Substack post" : "Uploaded file")}
            {!anyAgent && ` · only ${listing.allowed_agents.join(", ")}`}
          </span>
        </div>
        <span className="listing-numbers">
          <span><span className="strong">{usd(listing.earned_usd_micros)}</span> <span className="muted small">earned</span></span>
          <span className="muted small">{readsLabel(listing.reads)} · {usd(listing.price_usd_micros)} a read</span>
        </span>
        <label className="switch" title={locked ? "Connect the source again to put it back on sale" : listing.paused ? "Paused: agents can't find or buy it" : "Live: agents can buy it"}>
          <input type="checkbox" checked={!listing.paused} disabled={busy || locked} onChange={(e) => save({ paused: !e.target.checked })} />
          <span className="switch-track" aria-hidden="true" />
          <span className="switch-label small">{listing.paused ? "Paused" : "Live"}</span>
        </label>
        <button type="button" className="link-button small" onClick={() => setEditing(!editing)}>{editing ? "Close" : "Edit"}</button>
      </div>

      {editing && (
        <div className="listing-edit">
          <div className="field">
            <label className="label" htmlFor={`t-${listing.id}`}>Title</label>
            <input id={`t-${listing.id}`} className="input" value={title} onChange={(e) => setTitle(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor={`a-${listing.id}`}>{channel ? "Public summary" : "Abstract"}</label>
            <textarea id={`a-${listing.id}`} className="input textarea" rows={2} value={abstract} onChange={(e) => setAbstract(e.target.value)} />
          </div>
          <div className="field-row">
            <div className="field listing-price">
              <label className="label" htmlFor={`p-${listing.id}`}>Price per read</label>
              <div className="input input-affix"><span className="muted">$</span>
                <input id={`p-${listing.id}`} inputMode="decimal" value={price} onChange={(e) => setPrice(e.target.value)} />
              </div>
            </div>
            {channel && (
              <>
                <div className="field listing-number">
                  <label className="label" htmlFor={`d-${listing.id}`}>Window, days</label>
                  <input id={`d-${listing.id}`} className="input" type="number" min={1} max={14} value={days} onChange={(e) => setDays(e.target.value)} />
                </div>
                <div className="field listing-number">
                  <label className="label" htmlFor={`h-${listing.id}`}>Delay, hours</label>
                  <input id={`h-${listing.id}`} className="input" type="number" min={0} max={168} value={delay} onChange={(e) => setDelay(e.target.value)} />
                </div>
              </>
            )}
          </div>
          <fieldset className="field">
            <legend className="label legend">Who can buy</legend>
            <div className="pills">
              <label className={who === "any" ? "pill pill-on" : "pill"}>
                <input className="visually-hidden" type="radio" checked={who === "any"} onChange={() => setWho("any")} />Any agent
              </label>
              <label className={who === "some" ? "pill pill-on" : "pill"}>
                <input className="visually-hidden" type="radio" checked={who === "some"} onChange={() => setWho("some")} />Only these agents
              </label>
            </div>
            {who === "some" && (
              <input className="input" value={agents} onChange={(e) => setAgents(e.target.value)} placeholder="Claude, ChatGPT" aria-label="Agents, comma separated" />
            )}
          </fieldset>
          <div className="listing-actions">
            <button type="button" className="button button-small" disabled={busy} onClick={saveAll}>{busy ? "Saving…" : "Save"}</button>
            {channel && (
              <button type="button" className="button button-small button-outline" disabled={busy} onClick={loadPreview}>
                What an agent gets now
              </button>
            )}
            {message && <span className="muted small" role="status">{message}</span>}
          </div>
          {preview && (
            <div className="listing-preview">
              <p className="small">
                <strong>{count(preview.messages)}</strong> kept of {count(preview.messages_read)} read · {count(preview.authors)} {preview.authors === 1 ? "author" : "authors"}
                {preview.tickers.length > 0 && <> · <span className="mono">{preview.tickers.map((t) => `$${t}`).join(" ")}</span></>}
                <span className="muted"> · {windowRange(preview)}</span>
              </p>
              <pre className="discord-body">{preview.body}</pre>
            </div>
          )}
        </div>
      )}
    </li>
  );
}

const OFF_SALE: Record<"discord" | "substack", string> = {
  discord: "Its channels leave the catalog right away, so agents can't find or buy them. Your balance, sales and receipts stay. Toll Gate's bot stays in the server until you remove it in Discord.",
  substack: "Its posts leave the catalog right away, so agents can't find or buy them. Your balance, sales and receipts stay. To connect again, you verify with a new code in your Substack bio.",
};

/** Disconnect a Discord server or Substack, after a confirmation. Connected again, the same listings come back. */
function Disconnect({ source, onDone }: { source: Source; onDone: () => void }) {
  const [asking, setAsking] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  if (source.platform === "files") return null;
  const platform = source.platform;

  async function disconnect() {
    setBusy(true);
    setError("");
    const path = platform === "discord" ? `/me/discord/servers/${encodeURIComponent(source.key.split(":")[1])}` : "/me/substack";
    const response = await writerFetch(path, { method: "DELETE" }).catch(() => null);
    setBusy(false);
    if (!response) return setError("The backend can't be reached right now.");
    if (!response.ok) return setError(await errorMessage(response));
    setAsking(false);
    onDone();
  }

  if (!source.connected) {
    return (
      <div className="disconnect disconnect-off" role="status">
        <p>
          <strong>Disconnected.</strong> Nothing here is for sale. Your sales and receipts are kept.
        </p>
        <Link href={source.manage_url} className="button button-small button-outline">
          Connect {platform === "discord" ? "Discord" : "Substack"} again
        </Link>
      </div>
    );
  }
  return asking ? (
    <div className="disconnect disconnect-ask" role="alertdialog" aria-labelledby="disconnect-q">
      <p id="disconnect-q"><strong>Disconnect {source.name}?</strong> {OFF_SALE[platform]}</p>
      <div className="listing-actions">
        <button type="button" className="button button-small button-danger" disabled={busy} onClick={disconnect}>
          {busy ? "Disconnecting…" : "Disconnect"}
        </button>
        <button type="button" className="button button-small button-outline" disabled={busy} onClick={() => setAsking(false)}>Cancel</button>
        {error && <span className="muted small" role="status">{error}</span>}
      </div>
    </div>
  ) : (
    <div className="disconnect">
      <p className="muted small">
        {source.connected_as ? `Connected as ${source.connected_as}` : `Connected · ${source.detail}`}
      </p>
      <button type="button" className="button button-small button-outline" onClick={() => setAsking(true)}>Disconnect</button>
    </div>
  );
}

/** A source opened up, beside the stack: what it is, every listing with its controls, and its own reads. */
export function SourceDetail({ source, reads, now, fresh, onClose, onChanged }: {
  source: Source;
  reads: Read[];
  now: number;
  fresh: Set<string>;
  onClose: () => void;
  onChanged: () => void;
}) {
  const ids = new Set(source.listings.map((l) => l.id));
  const mine = reads.filter((r) => r.article_id && ids.has(r.article_id));
  return (
    <motion.section
      className="detail"
      aria-labelledby="detail-h"
      style={{ "--brand": BRAND[source.platform] } as React.CSSProperties}
      initial={{ opacity: 0, x: 28 }}
      animate={{ opacity: 1, x: 0, transition: { delay: 0.22, duration: 0.4, ease: [0.22, 1, 0.36, 1] } }}
      exit={{ opacity: 0, x: 12, transition: { duration: 0.14 } }}
    >
        <div className="drawer-head">
          <PlatformMark platform={source.platform} size={48} />
          <div className="drawer-names">
            <h2 id="detail-h" className="dialog-title">{source.name}</h2>
            <span className="muted small">
              {KIND[source.platform]} · {source.detail}
            </span>
          </div>
          <button type="button" className="icon-button" aria-label="Back to all sources" onClick={onClose}>×</button>
        </div>
        <Disconnect source={source} onDone={onChanged} />

        <div className="drawer-stats">
          <span><span className="drawer-stat">{usd(source.earned_usd_micros)}</span><span className="muted small">earned</span></span>
          <span><span className="drawer-stat">{count(source.reads)}</span><span className="muted small">agent reads</span></span>
          <span><span className="drawer-stat">{count(source.live)}</span><span className="muted small">live {NOUN[source.platform][source.live === 1 ? 0 : 1]}</span></span>
        </div>

        <section className="drawer-section" aria-labelledby="listings-h">
          <div className="drawer-section-head">
            <h3 id="listings-h" className="section-title">What agents can buy</h3>
            {source.connected && <Link href={source.manage_url} className="link-button small">+ {source.add_label}</Link>}
          </div>
          {source.listings.length === 0 ? (
            <p className="muted">
              Nothing listed yet. <Link href={source.manage_url}>{source.add_label} →</Link>
            </p>
          ) : (
            <ul className="listings">
              {source.listings.map((listing) => (
                <ListingRow key={listing.id} listing={listing} onSaved={onChanged} locked={!source.connected}
                  guildId={source.platform === "discord" ? source.key.split(":")[1] : null} />
              ))}
            </ul>
          )}
        </section>

        <section className="drawer-section" aria-labelledby="source-log-h">
          <h3 id="source-log-h" className="section-title">Agent reads from {source.name}</h3>
          <AccessLog reads={mine} sources={[source]} now={now} fresh={fresh} empty="No agent has paid for this yet." />
        </section>
    </motion.section>
  );
}
