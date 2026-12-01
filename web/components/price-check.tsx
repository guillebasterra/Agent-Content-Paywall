/** The server's verdict on a price: above, within or below what agents pay for content that sells. */
export type PriceCheck = { level: "low" | "ok" | "high"; message: string };

const MARK: Record<PriceCheck["level"], string> = { high: "▲", ok: "✓", low: "▼" };

/** One line under the price field. Shown live as the writer types; it never blocks publishing. */
export function PriceCheckLine({ check }: { check: PriceCheck | null }) {
  if (!check) return null;
  return (
    <p className={`price-check price-check-${check.level}`} role="status" aria-live="polite">
      <span aria-hidden="true" className="price-check-mark">{MARK[check.level]}</span>
      <span>{check.message}</span>
    </p>
  );
}

/** Extra class for the price input, so a high price reads as a warning in the field itself. */
export const priceInputClass = (check: PriceCheck | null) => (check ? ` input-price-${check.level}` : "");
