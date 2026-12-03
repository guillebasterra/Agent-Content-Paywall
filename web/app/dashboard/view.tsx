"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { AnimatePresence, LayoutGroup, MotionConfig } from "motion/react";
import { useCallback, useEffect, useRef, useState } from "react";
import { type Dashboard, count, shortAddress } from "@/lib/api";
import { writerFetch } from "@/lib/api-client";
import AccessLog from "./access-log";
import Hero from "./hero";
import { ConnectCard, ConnectPicker, SourceCard, SourceDetail } from "./sources";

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
  const sourcesRef = useRef<HTMLElement>(null);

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
    // Sources sit at the bottom: bring the opened one into view once the cards have started moving.
    if (key) setTimeout(() => sourcesRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 60);
  }, []);
  const openPicker = useCallback((on: boolean) => {
    setConnecting(on);
    setQuery("connect", on ? "1" : null);
  }, []);

  // Escape goes back to the grid, unless the picker is open (it closes itself first).
  useEffect(() => {
    if (!openKey || connecting) return;
    const back = (e: KeyboardEvent) => e.key === "Escape" && openSource(null);
    window.addEventListener("keydown", back);
    return () => window.removeEventListener("keydown", back);
  }, [openKey, connecting, openSource]);

  if (!data) {
    return (
      <main className="page">
        {failed ? <p className="error" role="alert">The backend can&apos;t be reached. Start it with make server.</p> : <p className="muted">Loading…</p>}
      </main>
    );
  }

  const onBase = data.payment.rail === "base";
  const opened = data.sources.find((s) => s.key === openKey) ?? null;
  const live = data.sources.reduce((n, s) => n + s.live, 0);
  const connected = data.sources.filter((s) => s.platform !== "files" || s.listings.length > 0).length;

  return (
    <main className="page page-dashboard">
      {failed && <p className="error" role="alert">Connection lost. Showing the last data received.</p>}

      <MotionConfig reducedMotion="user">
        <Hero data={data} now={now} fresh={fresh} />

        <section aria-labelledby="log-h" className="access-section">
          <div className="section-head">
            <div className="section-intro">
              <h2 id="log-h" className="section-title">Every access</h2>
              <p className="muted small">
                Who read what, the question behind it, and the signed receipt. Each access is paid for once: one read, in one
                context, never a copy to keep.
              </p>
            </div>
            <span className="live-label small"><span className="live-dot" aria-hidden="true" />Live</span>
          </div>
          <AccessLog reads={data.recent} sources={data.sources} now={now} fresh={fresh} />
        </section>

        <LayoutGroup>
          <section aria-labelledby="sources-h" className="sources" ref={sourcesRef}>
            <div className="section-head">
              {opened ? (
                <button type="button" className="link-button back-link" onClick={() => openSource(null)}>← All sources</button>
              ) : (
                <div className="section-intro">
                  <h2 id="sources-h" className="section-title">Your sources</h2>
                  <p className="muted small">
                    {count(live)} live {live === 1 ? "listing" : "listings"} from {count(connected)} {connected === 1 ? "source" : "sources"}.
                    Agents can only read what you list, in the window you set.
                  </p>
                </div>
              )}
              <button type="button" className="button button-small" onClick={() => openPicker(true)}>+ Connect a source</button>
            </div>
            {/* One container whose layout changes, so the same cards stay mounted and fly from the grid to the stack. */}
            <div className={opened ? "sources-browse" : "sources-all"}>
              <div className={opened ? "source-stack" : "source-grid"}>
                {data.sources.map((source, index) => (
                  <SourceCard key={source.key} source={source} now={now} index={index} selected={source.key === opened?.key}
                    onOpen={() => openSource(source.key === opened?.key ? null : source.key)} />
                ))}
                <ConnectCard compact={Boolean(opened)} index={data.sources.length} onOpen={() => openPicker(true)} />
              </div>
              <AnimatePresence mode="wait">
                {opened && (
                  <SourceDetail
                    key={opened.key}
                    source={opened}
                    reads={data.recent}
                    now={now}
                    fresh={fresh}
                    onClose={() => openSource(null)}
                    onChanged={() => pollNow.current()}
                  />
                )}
              </AnimatePresence>
            </div>
          </section>
        </LayoutGroup>
      </MotionConfig>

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
    </main>
  );
}
