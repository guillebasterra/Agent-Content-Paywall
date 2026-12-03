"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { type Dashboard, type Read, count, railName, reads, shortAddress, timeAgo, txUrl, usd, windowRule } from "@/lib/api";
import { writerFetch } from "@/lib/api-client";
import { DiscordIcon, SubstackIcon } from "@/components/brand-icons";
import { setPendingUpload } from "@/lib/pending-upload";

const POLL_MS = 3000;

function railLabel(read: Read) {
  const url = txUrl(read);
  if (!url) return railName(read);
  return <a href={url} target="_blank" rel="noreferrer">{read.rail === "base" ? "BaseScan" : "XRPL"} ↗</a>;
}

function UploadDrop() {
  const router = useRouter();
  const [dragging, setDragging] = useState(false);

  function upload(file: File | null | undefined) {
    if (!file) return;
    setPendingUpload(file);
    router.push("/upload");
  }

  return (
    <section aria-label="Upload a new piece" className="upload-drop">
      <input
        id="new-piece"
        className="visually-hidden"
        type="file"
        accept=".md,.txt"
        onChange={(event) => upload(event.target.files?.[0])}
      />
      <label
        htmlFor="new-piece"
        className={dragging ? "dropzone dropzone-large dropzone-active" : "dropzone dropzone-large"}
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(event) => {
          event.preventDefault();
          setDragging(false);
          upload(event.dataTransfer.files[0]);
        }}
      >
        <span className="dropzone-title">Upload a new piece</span>
        <span className="muted">Drop a file here, or</span>
        <span className="button">Choose a file</span>
        <span className="muted small">.md · .txt</span>
      </label>
      <div className="upload-sources">
        <Link href="/upload/substack" className="button button-brand button-substack">
          <SubstackIcon /> Import from Substack
        </Link>
        <Link href="/upload/discord" className="button button-brand button-discord">
          <DiscordIcon /> Sell a Discord channel
        </Link>
      </div>
    </section>
  );
}

export default function DashboardView() {
  const router = useRouter();
  const [data, setData] = useState<Dashboard | null>(null);
  const [failed, setFailed] = useState(false);
  const [now, setNow] = useState(0);

  useEffect(() => {
    let stopped = false;
    let timer: ReturnType<typeof setTimeout>;
    const controller = new AbortController();

    // Each poll schedules the next, so a slow backend can never stack up requests.
    async function poll() {
      try {
        const response = await writerFetch("/me/dashboard", { cache: "no-store", signal: controller.signal });
        if (response.status === 401) {
          router.replace("/signin");
          return;
        }
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        const next: Dashboard = await response.json();
        if (stopped) return;
        setData(next);
        setFailed(false);
      } catch {
        if (!stopped) setFailed(true);
      }
      if (!stopped) {
        setNow(Date.now());
        timer = setTimeout(poll, POLL_MS);
      }
    }

    poll();
    return () => {
      stopped = true;
      clearTimeout(timer);
      controller.abort();
    };
  }, [router]);

  if (!data) {
    return (
      <main className="page">
        {failed ? <p className="error" role="alert">The backend can't be reached. Start it with make server.</p> : <p className="muted">Loading…</p>}
      </main>
    );
  }

  const onBase = data.payment.rail === "base";
  const latestUrl = data.latest ? txUrl(data.latest) : null;

  return (
    <main className="page page-dashboard">
      {failed && <p className="error" role="alert">Connection lost. Showing the last data received.</p>}

      <div className="overview">
        <div className="stats">
          <section aria-label="Balance earned" className="stat">
            <span className="muted">Balance earned</span>
            <span className="stat-value">{usd(onBase ? data.balance_usd_micros : data.totals.earned_usd_micros)}</span>
            {data.latest && (
              <span key={data.latest.tx_hash} className="latest">
                <span className="latest-dot" aria-hidden="true" />
                <span>
                  +{usd(data.latest.amount_usd_micros - data.latest.fee_usd_micros)} from {data.latest.agent}{" "}
                  {now ? timeAgo(data.latest.created_at, now) : ""}
                </span>
                {latestUrl && (
                  <a href={latestUrl} target="_blank" rel="noreferrer">
                    {data.latest.rail === "base" ? "BaseScan" : "XRPL"} ↗
                  </a>
                )}
              </span>
            )}
            {onBase ? (
              <span className="balance-actions">
                <span className="muted small">USDC, held for you by Toll Gate</span>
                <button type="button" className="button button-outline button-small" disabled title="Withdrawals are coming soon">
                  Withdraw · coming soon
                </button>
              </span>
            ) : (
              data.balance_usd_micros > 0 && <span className="muted small">{usd(data.balance_usd_micros)} Stripe balance</span>
            )}
          </section>
          <section aria-label="Reads" className="stat">
            <span className="muted">Reads</span>
            <span className="stat-value">{count(data.totals.reads)}</span>
            <span className="muted small">{count(data.pieces.length)} {data.pieces.length === 1 ? "piece" : "pieces"} on the site</span>
            {data.by_agent.length > 0 && (
              <span className="chips" aria-label="Reads by agent">
                {data.by_agent.map((agent) => (
                  <span key={agent.name} className="chip">{agent.name} · {reads(agent.reads)}</span>
                ))}
              </span>
            )}
          </section>
        </div>
        <UploadDrop />
      </div>

      <section aria-labelledby="pieces-h" className="pieces">
        <h2 id="pieces-h" className="section-title">Your pieces</h2>
        {data.pieces.length === 0 ? (
          <p className="muted">Nothing here yet. Pieces you upload will show up here.</p>
        ) : (
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th scope="col">Piece</th>
                  <th scope="col">Agents</th>
                  <th scope="col" className="number">Per read</th>
                  <th scope="col" className="number">Reads</th>
                  <th scope="col" className="number">Earned</th>
                </tr>
              </thead>
              <tbody>
                {data.pieces.map((piece) => (
                  <tr key={piece.id}>
                    <td className="piece-title">
                      <Link href={`/articles/${encodeURIComponent(piece.id)}`}>{piece.title}</Link>
                      {piece.discord && (
                        <span className="muted small piece-source">
                          Discord · live, {windowRule(piece.discord.window_days, piece.discord.delay_hours)} ·{" "}
                          {count(piece.discord.messages)} messages now
                        </span>
                      )}
                    </td>
                    <td>
                      <span className="chips">
                        {piece.agents.map((agent) => <span key={agent} className="chip">{agent}</span>)}
                      </span>
                    </td>
                    <td className="number muted">{usd(piece.price_usd_micros)}</td>
                    <td className="number">{count(piece.reads)}</td>
                    <td className="number strong">{usd(piece.earned_usd_micros)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {data.recent.length > 0 && (
        <section aria-labelledby="reads-h" className="pieces">
          <h2 id="reads-h" className="section-title">Recent reads</h2>
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th scope="col">Piece</th>
                  <th scope="col">Agent</th>
                  <th scope="col">Paid with</th>
                  <th scope="col" className="number">Amount</th>
                  <th scope="col" className="number">When</th>
                </tr>
              </thead>
              <tbody>
                {data.recent.map((read) => (
                  <tr key={read.tx_hash}>
                    <td className="piece-title">{read.title}</td>
                    <td><span className="chip">{read.agent}</span></td>
                    <td>{railLabel(read)}</td>
                    <td className="number strong">{usd(read.amount_usd_micros - read.fee_usd_micros)}</td>
                    <td className="number muted">{now ? timeAgo(read.created_at, now) : ""}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {onBase ? (
        <p className="dashboard-note muted small">
          <Link href="/onboarding/payout">Your profile</Link>
          <span>
            Agents pay in USDC on Base to Toll Gate&apos;s treasury
            {data.payment.pay_to && (
              <>
                {" "}
                <a className="mono" href={`https://basescan.org/address/${encodeURIComponent(data.payment.pay_to)}`} target="_blank" rel="noreferrer">
                  {shortAddress(data.payment.pay_to)} ↗
                </a>
              </>
            )}
            . Each read is credited to you.
          </span>
        </p>
      ) : (
      <p className="dashboard-note muted small">
        <Link href="/onboarding/payout">
          {data.payout.xrpl_address || data.payout.stripe.connected ? (
            <>
              Payout:
              {data.payout.xrpl_address && <> XRPL <span className="mono">{shortAddress(data.payout.xrpl_address)}</span></>}
              {data.payout.xrpl_address && data.payout.stripe.connected && " ·"}
              {data.payout.stripe.connected && " Stripe connected"}
            </>
          ) : (
            "Add a payout method"
          )}
        </Link>
        <span>XRP amounts use a placeholder rate: 1 XRP = ${data.xrp_usd_rate}</span>
      </p>
      )}
    </main>
  );
}
