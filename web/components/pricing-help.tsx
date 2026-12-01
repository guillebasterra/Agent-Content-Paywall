"use client";

import { useEffect, useState } from "react";
import { API_URL, count } from "@/lib/api";
import type { PriceCheck } from "./price-check";

type Estimate = {
  price_usd: string;
  ai_reads_per_reader: number;
  agent_reads: number;
  earned_usd_micros: number;
  suggested: { price_usd: string; earned_usd_micros: number };
  how: string[];
  price_check: PriceCheck;
};

const PRICE = /^\d+(\.\d{1,6})?$/;
const MAX_READERS = 100_000_000;

/** Whole dollars from $10 up, cents below. */
function perMonth(micros: number): string {
  const dollars = micros / 1_000_000;
  return dollars.toLocaleString("en-US", { style: "currency", currency: "USD", maximumFractionDigits: dollars >= 10 ? 0 : 2 });
}

/**
 * Under the price field: what this price earns a month, as one line of arithmetic, and a suggested
 * price the writer can apply. The reasoning sits behind "How we calculate". Numbers come from GET /estimate.
 */
export default function PricingHelp({
  price,
  onUsePrice,
  initialReaders = 10_000,
  onCheck,
}: {
  price: string;
  onUsePrice: (price: string) => void;
  initialReaders?: number;
  /** Gets the verdict on the current price, for the line under the price field. */
  onCheck?: (check: PriceCheck | null) => void;
}) {
  const [readers, setReaders] = useState(count(initialReaders));
  const [estimate, setEstimate] = useState<Estimate | null>(null);
  const [failed, setFailed] = useState(false);

  const monthly = Number(readers.replace(/[,\s]/g, ""));
  const readersOk = readers.trim() !== "" && Number.isInteger(monthly) && monthly >= 0 && monthly <= MAX_READERS;
  const priceOk = PRICE.test(price.trim()) && Number(price) > 0;

  useEffect(() => {
    if (!readersOk || !priceOk) return;
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const query = new URLSearchParams({ price_usd: price.trim(), monthly_readers: String(monthly) });
        const response = await fetch(`${API_URL}/estimate?${query}`, { signal: controller.signal });
        if (!response.ok) throw new Error(String(response.status));
        setEstimate(await response.json());
        setFailed(false);
      } catch {
        if (!controller.signal.aborted) setFailed(true);
      }
    }, 250);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [price, monthly, readersOk, priceOk]);

  // Only an estimate for the price now in the field counts, never one still catching up.
  const fresh = priceOk && estimate && Number(estimate.price_usd) === Number(price) ? estimate : null;
  const current = readersOk ? fresh : null;
  const check = fresh?.price_check ?? null;

  useEffect(() => {
    onCheck?.(check);
    // Only when the verdict changes, not on every render.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [check?.level, check?.message]);
  const onSuggested = current && Number(current.suggested.price_usd) === Number(price);

  return (
    <section className="pricing-help" aria-label="Estimated earnings at this price">
      <div className="pricing-help-head">
        <span className="pricing-help-title">Estimated earnings</span>
        <span className={check?.level === "high" ? "pricing-help-amount pricing-help-amount-doubtful" : "pricing-help-amount"}>
          {current ? (
            <>
              ≈ {perMonth(current.earned_usd_micros)}
              <span className="pricing-help-unit"> / month{check?.level === "high" && ", if agents pay this much"}</span>
            </>
          ) : (
            "—"
          )}
        </span>
      </div>

      <p className="pricing-help-sum mono">
        <input
          id="readers"
          className="pricing-help-readers mono"
          type="text"
          inputMode="numeric"
          value={readers}
          onChange={(e) => setReaders(e.target.value)}
          aria-label="People who read your work each month"
          aria-invalid={!readersOk}
        />
        <span>
          readers × {current?.ai_reads_per_reader ?? 10} AI reads each × ${priceOk ? price.trim() : "—"}
        </span>
      </p>

      {!readersOk && <p className="pricing-help-note">Enter how many people read your work each month.</p>}
      {failed && readersOk && priceOk && <p className="pricing-help-note">The estimate isn&apos;t available right now.</p>}

      {current && !onSuggested && (
        <p className="pricing-help-note">
          Suggested for this audience: <strong>${current.suggested.price_usd}</strong> (≈{" "}
          {perMonth(current.suggested.earned_usd_micros)}/month) ·{" "}
          <button type="button" className="link-button" onClick={() => onUsePrice(current.suggested.price_usd)}>
            Use it
          </button>
        </p>
      )}
      {current && onSuggested && <p className="pricing-help-note">This is the suggested price for your audience.</p>}

      {current && (
        <details className="pricing-help-how">
          <summary>How we calculate</summary>
          <ul>
            {current.how.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        </details>
      )}
    </section>
  );
}
