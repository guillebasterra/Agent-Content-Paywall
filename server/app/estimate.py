"""Pricing help for writers: what a price brings in a month, and a suggested price for their audience.

Toll Gate has almost no traffic yet, so this doesn't forecast from its own sales. It assumes AI agents
read a writer's work AI_READS_PER_READER times for every person who does, and that each AI read pays.
Money stays in integer micro-dollars, rounded down. Figures checked Nov 30, 2026.
"""

from decimal import ROUND_HALF_UP, Decimal, localcontext

BPS = 10_000
MAX_READERS = 100_000_000

# AI reads per human reader. Bots already make 57.5% of requests for web pages (Cloudflare, 2026),
# AI fetches made while answering users grew 15x in 2025 (Cloudflare Radar), and Cloudflare's CEO
# expects agent traffic to reach 1,000x human traffic within five years. 10x is the conservative end.
AI_READS_PER_READER = 10

# Suggested price. On the x402 Bazaar, 9 in 10 content listings with 5+ buyers in 30 days charge $0.02
# or less, and the median is $0.005 (6,118 content listings, Nov 28, 2026). So the suggestion starts at
# $0.02 for small, specialized audiences and halves for every 10x more readers, down to the median at
# 100,000. Earnings at the suggestion still grow with the audience (10x readers, 5x earnings).
TOP_PRICE, FLOOR_PRICE, NICHE_READERS, STEP = 20_000, 5_000, 1_000, 1_000

HOW = (
    f"AI reads = your readers × {AI_READS_PER_READER}. Bots already make 57.5% of requests for web pages "
    "(Cloudflare, 2026), AI fetches made while answering users grew 15× in 2025 (Cloudflare Radar), and "
    "Cloudflare's CEO expects agent traffic to reach 1,000× human traffic within five years. "
    f"{AI_READS_PER_READER}× is the conservative end.",
    "Earnings = AI reads × your price, minus Toll Gate's fee. Assumes every AI read pays through Toll Gate.",
    "Suggested price: on the x402 Bazaar, 9 in 10 content listings that sell (5+ buyers a month) charge $0.02 "
    "or less, and the median is $0.005 (Nov 2026). The suggestion is $0.02 up to 1,000 readers and halves for "
    "every 10× more readers, to $0.005 at 100,000.",
)


def suggested_price(monthly_readers: int) -> int:
    if monthly_readers <= NICHE_READERS:
        return TOP_PRICE
    # TOP_PRICE × 2^(−log10(readers / NICHE_READERS)), in Decimal so no float touches a price.
    with localcontext() as ctx:
        ctx.prec = 28
        tenfolds = (Decimal(monthly_readers) / NICHE_READERS).log10()
        raw = Decimal(TOP_PRICE) * (-(tenfolds * Decimal(2).ln())).exp()
    rounded = int((raw / STEP).to_integral_value(ROUND_HALF_UP)) * STEP
    return max(FLOOR_PRICE, min(TOP_PRICE, rounded))


def monthly_earnings(price_usd_micros: int, monthly_readers: int, fee_bps: int) -> tuple[int, int]:
    """(AI reads, writer's earnings after the fee) for one month. The fee is taken per read, like the ledger."""
    if price_usd_micros <= 0:
        raise ValueError("price must be positive")
    if not 0 <= monthly_readers <= MAX_READERS:
        raise ValueError(f"monthly readers must be between 0 and {MAX_READERS:,}")
    reads = monthly_readers * AI_READS_PER_READER
    net_per_read = price_usd_micros - price_usd_micros * fee_bps // BPS
    return reads, reads * net_per_read
