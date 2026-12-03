"use client";

import { AnimatePresence, motion } from "motion/react";
import { BRAND, PlatformIcon } from "@/components/brand-icons";
import { type Dashboard, count, timeAgo, txUrl, usd, windowRange } from "@/lib/api";
import { platformOf } from "./access-log";

/**
 * The top of the dashboard: what agents have paid, and the latest access told as a sentence.
 * The idea on screen: a specific agent, asking a specific question, paid once to read this, in this window.
 */
export default function Hero({ data, now, fresh }: { data: Dashboard; now: number; fresh: Set<string> }) {
  const latest = data.recent[0];
  const owners = platformOf(data.sources);
  const platform = latest?.article_id ? owners.get(latest.article_id)?.platform ?? "files" : "files";
  const onBase = data.payment.rail === "base";
  const earned = onBase ? data.balance_usd_micros : data.totals.earned_usd_micros;
  const asked = data.recent.filter((r) => r.purpose).length;
  const window = latest?.receipt?.payload.window;
  const url = latest ? txUrl(latest) : null;

  return (
    <section aria-label="Earnings and the latest access" className={latest && fresh.has(latest.tx_hash) ? "hero hero-fresh" : "hero"}>
      <div className="hero-earned">
        <span className="hero-label">Earned from agents</span>
        <span className="stat-value">{usd(earned)}</span>
        <span className="hero-facts">
          <span><strong>{count(data.totals.reads)}</strong> paid {data.totals.reads === 1 ? "access" : "accesses"}</span>
          {asked > 0 && <span><strong>{count(asked)}</strong> with a question</span>}
        </span>
        {data.by_agent.length > 0 && (
          <span className="chips" aria-label="Accesses by agent">
            {data.by_agent.map((a) => <span key={a.name} className="chip">{a.name} · {count(a.reads)}</span>)}
          </span>
        )}
        {onBase && <span className="muted small">USDC on Base, held for you by Toll Gate</span>}
      </div>

      <div className="hero-latest" aria-live="polite">
        <span className="hero-label">
          <span className="live-dot" aria-hidden="true" />
          Latest access{latest && now ? ` · ${timeAgo(latest.created_at, now)}` : ""}
        </span>
        <AnimatePresence mode="wait" initial={false}>
          {latest ? (
            <motion.div
              key={latest.tx_hash}
              className="hero-access"
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0, transition: { duration: 0.35, ease: [0.22, 1, 0.36, 1] } }}
              exit={{ opacity: 0, y: -6, transition: { duration: 0.15 } }}
            >
              <span className="hero-who">
                <span className="chip chip-agent">{latest.agent}</span>
                {latest.purpose ? "asked" : "paid to read"}
              </span>
              {latest.purpose ? (
                <blockquote className="hero-question">“{latest.purpose}”</blockquote>
              ) : (
                <p className="hero-question hero-question-plain">{latest.title}</p>
              )}
              <span className="hero-read">
                <span className="platform-mark platform-mark-small" style={{ background: BRAND[platform] }}>
                  <PlatformIcon platform={platform} size={14} />
                </span>
                <span>
                  {latest.purpose && <>read <strong>{latest.title}</strong> · </>}
                  {window && <>window {windowRange({ window_start: window.start, window_end: window.end })} · {window.live ? "fetched live" : "saved copy"} · </>}
                  <strong className="hero-amount">+{usd(latest.amount_usd_micros - latest.fee_usd_micros)}</strong>
                  {latest.receipt && <> · <span className="hero-signed">✓ signed receipt</span></>}
                  {url && <> · <a href={url} target="_blank" rel="noreferrer">{latest.rail === "base" ? "BaseScan" : "Explorer"} ↗</a></>}
                </span>
              </span>
            </motion.div>
          ) : (
            <motion.p key="empty" className="hero-empty">
              When an agent pays, you&apos;ll see it here: which agent, the question it was answering, exactly what it read,
              and the receipt.
            </motion.p>
          )}
        </AnimatePresence>
      </div>
    </section>
  );
}
