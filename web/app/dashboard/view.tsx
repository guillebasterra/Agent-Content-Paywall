"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { type Dashboard, count, reads, shortAddress, timeAgo, txUrl, usd } from "@/lib/api";
import { writerFetch } from "@/lib/api-client";
import AccessLog from "./access-log";
import { ConnectCard, ConnectPicker, SourceCard, SourceDrawer } from "./sources";

const POLL_MS = 3000;
const FRESH_MS = 8000;

/** ?source=<key> opens a source's panel and ?connect=1 the picker, so both survive a reload and can be linked to. */
function setQuery(name: string, value: string | null) {
  const url = new URL(window.location.href);
  for (const key of ["source", "connect"]) url.searchParams.delete(key);
  if (value) url.searchParams.set(name, value);
  window.history.replaceState(null, "", url);
}

export default function DashboardView() {
  const router = useRouter();
  const [data, setData] = useState<Dashboard | null>(null);
  const [failed, setFailed] = useState(false);
  const [now, setNow] = useState(0);
  const [openKey, setOpenKey] = useState<string | null>(null);
  const [connecting, setConnecting] = useState(false);
  const [fresh, setFresh] = useState<Set<string>>(new Set());
  const seen = useRef<Set<string> | null>(null);
  const pollNow = useRef<() => void>(() => {});

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    setOpenKey(params.get("source"));
    setConnecting(params.get("connect") === "1");
  }, []);

  useEffect(() => {
    let stopped = false;
    let timer: ReturnType<typeof setTimeout>;
    const controller = new AbortController();

    // Each poll schedules the next, so a slow backend can never stack up requests.
    async function poll() {
      clearTimeout(timer);
      try {
        const response = await writerFetch("/me/dashboard", { cache: "no-store", signal: controller.signal });
        if (response.status === 401) {
          router.replace("/signin");
          return;
        }
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        const next: Dashboard = await response.json();
        if (stopped) return;
        // Reads that arrived since the last poll glow for a few seconds. None on the first load.
        const hashes = next.recent.map((r) => r.tx_hash);
        if (seen.current) {
          const arrived = hashes.filter((h) => !seen.current!.has(h));
          if (arrived.length) {
            setFresh((current) => new Set([...current, ...arrived]));
            setTimeout(() => setFresh((current) => new Set([...current].filter((h) => !arrived.includes(h)))), FRESH_MS);
          }
        }
        seen.current = new Set(hashes);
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

    pollNow.current = poll;
    poll();
    return () => {
      stopped = true;
      clearTimeout(timer);
      controller.abort();
    };
  }, [router]);

  const openSource = useCallback((key: string | null) => {
    setOpenKey(key);
    setQuery("source", key);
  }, []);
  const openPicker = useCallback((on: boolean) => {
    setConnecting(on);
    setQuery("connect", on ? "1" : null);
  }, []);

  if (!data) {
    return (
      <main className="page">
        {failed ? <p className="error" role="alert">The backend can&apos;t be reached. Start it with make server.</p> : <p className="muted">Loading…</p>}
      </main>
    );
  }

  const onBase = data.payment.rail === "base";
  const latestUrl = data.latest ? txUrl(data.latest) : null;
  const opened = data.sources.find((s) => s.key === openKey) ?? null;
  const live = data.sources.reduce((n, s) => n + s.live, 0);
  const connected = data.sources.filter((s) => s.platform !== "files" || s.listings.length > 0).length;

  return (
    <main className="page page-dashboard">
      {failed && <p className="error" role="alert">Connection lost. Showing the last data received.</p>}

      <div className="stats stats-row">
        <section aria-label="Balance earned" className="stat">
          <span className="muted">Balance earned</span>
          <span className="stat-value">{usd(onBase ? data.balance_usd_micros : data.totals.earned_usd_micros)}</span>
          {data.latest ? (
            <span key={data.latest.tx_hash} className="latest">
              <span className="latest-dot" aria-hidden="true" />
              <span>
                +{usd(data.latest.amount_usd_micros - data.latest.fee_usd_micros)} from {data.latest.agent}{" "}
                {now ? timeAgo(data.latest.created_at, now) : ""}
              </span>
              {latestUrl && (
                <a href={latestUrl} target="_blank" rel="noreferrer">{data.latest.rail === "base" ? "BaseScan" : "XRPL"} ↗</a>
              )}
            </span>
          ) : (
            <span className="muted small">{onBase ? "USDC, held for you by Toll Gate" : ""}</span>
          )}
        </section>
        <section aria-label="Agent reads" className="stat">
          <span className="muted">Agent reads</span>
          <span className="stat-value">{count(data.totals.reads)}</span>
          {data.by_agent.length > 0 ? (
            <span className="chips" aria-label="Reads by agent">
              {data.by_agent.map((agent) => <span key={agent.name} className="chip">{agent.name} · {reads(agent.reads)}</span>)}
            </span>
          ) : (
            <span className="muted small">Each read is one paid access, with a signed receipt.</span>
          )}
        </section>
        <section aria-label="Sources" className="stat">
          <span className="muted">Live listings</span>
          <span className="stat-value">{count(live)}</span>
          <span className="muted small">from {count(connected)} {connected === 1 ? "source" : "sources"}</span>
        </section>
      </div>

      <section aria-labelledby="sources-h" className="sources">
        <div className="section-head">
          <h2 id="sources-h" className="section-title">Your sources</h2>
          <button type="button" className="button button-small" onClick={() => openPicker(true)}>+ Connect a source</button>
        </div>
        <div className="source-grid">
          {data.sources.map((source) => (
            <SourceCard key={source.key} source={source} now={now} onOpen={() => openSource(source.key)} />
          ))}
          <ConnectCard onOpen={() => openPicker(true)} />
        </div>
      </section>

      <section aria-labelledby="log-h" className="access-section">
        <div className="section-head">
          <h2 id="log-h" className="section-title">Agent access log</h2>
          <span className="live-label small"><span className="live-dot" aria-hidden="true" />Live</span>
        </div>
        <AccessLog reads={data.recent} sources={data.sources} now={now} fresh={fresh} />
      </section>

      {onBase && (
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
            . Each read is credited to you.{" "}
            <button type="button" className="button button-outline button-small" disabled title="Withdrawals are coming soon">
              Withdraw · coming soon
            </button>
          </span>
        </p>
      )}

      {connecting && (
        <ConnectPicker
          requested={data.interest}
          onRequested={(platforms) => setData({ ...data, interest: platforms })}
          onClose={() => openPicker(false)}
        />
      )}
      {opened && (
        <SourceDrawer
          source={opened}
          reads={data.recent}
          now={now}
          fresh={fresh}
          onClose={() => openSource(null)}
          onChanged={() => pollNow.current()}
        />
      )}
    </main>
  );
}
