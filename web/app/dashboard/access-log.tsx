"use client";

import { Fragment, useState } from "react";
import { BRAND, PlatformIcon } from "@/components/brand-icons";
import { API_URL, type Read, type Source, railName, timeAgo, txUrl, usd, windowRange } from "@/lib/api";

/** Which source each listing belongs to, so a read shows its platform. */
export function platformOf(sources: Source[]): Map<string, Source> {
  const map = new Map<string, Source>();
  for (const source of sources) for (const listing of source.listings) map.set(listing.id, source);
  return map;
}

/** "Today", "Yesterday", or "Mon, Dec 1", in the reader's time zone. */
function dayLabel(iso: string, now: number): string {
  const day = (d: Date) => new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime();
  const diff = Math.round((day(new Date(now || Date.now())) - day(new Date(iso))) / 86_400_000);
  if (diff === 0) return "Today";
  if (diff === 1) return "Yesterday";
  return new Date(iso).toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric" });
}

function short(hash: string, keep = 10): string {
  return hash.length > keep * 2 ? `${hash.slice(0, keep)}…${hash.slice(-6)}` : hash;
}

function ReceiptDetail({ read }: { read: Read }) {
  const payload = read.receipt?.payload;
  if (!payload) return <p className="muted small">No receipt stored for this read.</p>;
  const url = txUrl(read);
  return (
    <dl className="receipt">
      <dt>What was delivered</dt>
      <dd>
        {payload.title}
        {payload.window && <span className="muted"> · window {windowRange({ window_start: payload.window.start, window_end: payload.window.end })}{payload.window.live ? "" : " · saved copy"}</span>}
      </dd>
      <dt>Content hash</dt>
      <dd className="mono">{short(payload.content_hash, 14)}</dd>
      {payload.purpose && (
        <>
          <dt>Asked</dt>
          <dd>“{payload.purpose}”</dd>
        </>
      )}
      <dt>Paid</dt>
      <dd>
        ${payload.amount_usd} by {payload.agent} · {railName(read)}
        {url && <> · <a href={url} target="_blank" rel="noreferrer">{read.rail === "base" ? "BaseScan" : "Explorer"} ↗</a></>}
      </dd>
      <dt>Signed by Toll Gate</dt>
      <dd>
        <span className="mono">{short(read.receipt!.signature, 12)}</span> ·{" "}
        <a href={`${API_URL}/.well-known/tollgate-receipt-key`} target="_blank" rel="noreferrer">public key ↗</a>
      </dd>
    </dl>
  );
}

/**
 * Every paid read, newest first: who read what, what they asked, and the signed receipt.
 * One read is one access: the agent got this copy, on these terms, once.
 */
export default function AccessLog({
  reads,
  sources,
  now,
  fresh,
  empty = "No agent has paid yet. Reads show up here the moment an agent pays.",
}: {
  reads: Read[];
  sources: Source[];
  now: number;
  fresh: Set<string>;
  empty?: string;
}) {
  const [open, setOpen] = useState<string | null>(null);
  const owners = platformOf(sources);
  if (reads.length === 0) return <p className="muted access-empty">{empty}</p>;
  let lastDay = "";
  return (
    <ul className="access-log">
      {reads.map((read) => {
        const source = read.article_id ? owners.get(read.article_id) : undefined;
        const platform = source?.platform ?? "files";
        const window = read.receipt?.payload.window;
        const expanded = open === read.tx_hash;
        const day = dayLabel(read.created_at, now);
        const newDay = day !== lastDay;
        lastDay = day;
        const where = window
          ? ` · window ${windowRange({ window_start: window.start, window_end: window.end })} · ${window.live ? "fetched live" : "saved copy"}`
          : "";
        return (
          <Fragment key={read.tx_hash}>
            {newDay && <li className="log-day" aria-hidden="true">{day}</li>}
            <li className={fresh.has(read.tx_hash) ? "log-item log-item-fresh" : "log-item"}>
              <button type="button" className="access-row" aria-expanded={expanded} onClick={() => setOpen(expanded ? null : read.tx_hash)}>
                <span className="platform-mark platform-mark-small" style={{ background: BRAND[platform] }}>
                  <PlatformIcon platform={platform} size={14} />
                </span>
                {/* Read as a sentence: who, what they asked, what they read, in which window. */}
                <span className="access-main">
                  <span className="access-line">
                    <span className="chip chip-agent">{read.agent}</span>
                    {read.purpose ? (
                      <span className="access-question">asked “{read.purpose}”</span>
                    ) : (
                      <span className="access-what">read <strong>{read.title}</strong></span>
                    )}
                  </span>
                  {(read.purpose || where) && (
                    <span className="access-sub muted small">
                      {read.purpose ? <>read <strong>{read.title}</strong></> : null}
                      {read.purpose ? where : where.replace(/^ · /, "")}
                    </span>
                  )}
                </span>
                <span className="access-amount">+{usd(read.amount_usd_micros - read.fee_usd_micros)}</span>
                <span className="access-when muted small">{now ? timeAgo(read.created_at, now) : ""}</span>
                <span className="access-toggle muted small" aria-hidden="true">{expanded ? "Hide receipt" : "Receipt"}</span>
              </button>
            </li>
            {expanded && (
              <li className="access-receipt">
                <ReceiptDetail read={read} />
              </li>
            )}
          </Fragment>
        );
      })}
    </ul>
  );
}
