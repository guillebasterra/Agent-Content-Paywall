"""Stock tickers mentioned in community messages, for the free listing and for search.

"$NVDA" always counts. A bare "NVDA" counts only if it's a well-known ticker, so ordinary
capitals (AI, API, CEO, USD) don't. A few company names map to their ticker. No LLM.
"""

import re

CASHTAG = re.compile(r"(?<![\w$])\$([A-Za-z]{1,5}(?:\.[A-Za-z])?)\b")
BARE = re.compile(r"(?<![\w$])([A-Z]{2,5})\b")

# Bare uppercase words accepted as tickers. Popular US names; anything else needs a "$".
# Left out on purpose: tickers that are also trading shorthand or shouting (MA, TGT, NOW, COST).
KNOWN = frozenset("""
AAPL ABNB ADBE AMD AMZN ANET ARM ASML AVGO BA BABA BAC BRK COIN CRM CRWD DELL DIS GOOG GOOGL
HOOD IBM INTC JPM KO LLY MCD META MRNA MSFT MSTR MU NFLX NIO NKE NVDA ORCL PDD PEP PFE PLTR
PYPL QCOM QQQ RBLX RIVN SHOP SMCI SMH SNOW SOFI SPY TSLA TSM UBER UNH WMT XOM
""".split())

# Names in prose that mean a ticker. Lowercase keys; matched as whole words (or as written, for Chinese).
NAMES = {
    "nvidia": "NVDA", "tesla": "TSLA", "microsoft": "MSFT", "alphabet": "GOOGL", "amazon": "AMZN",
    "broadcom": "AVGO", "palantir": "PLTR", "netflix": "NFLX", "tsmc": "TSM", "microstrategy": "MSTR",
}
# Not mapped, because the word usually means something else here: Google (the product), Robinhood
# (the broker), Oracle (price oracles), Coinbase (the exchange).
CHINESE_NAMES = {"英伟达": "NVDA", "辉达": "NVDA", "特斯拉": "TSLA", "微软": "MSFT", "谷歌": "GOOGL", "亚马逊": "AMZN",
                 "台积电": "TSM", "博通": "AVGO", "超微": "AMD", "奈飞": "NFLX"}
NAME_WORDS = re.compile(r"\b(" + "|".join(NAMES) + r")\b", re.IGNORECASE)


def tickers_in(text: str) -> set[str]:
    found = {m.upper() for m in CASHTAG.findall(text)}
    found |= {m for m in BARE.findall(text) if m in KNOWN}
    found |= {NAMES[m.lower()] for m in NAME_WORDS.findall(text)}
    found |= {ticker for name, ticker in CHINESE_NAMES.items() if name in text}
    return found


def ranked(counts: dict[str, int]) -> list[str]:
    """Most mentioned first, then alphabetical."""
    return [t for t, _ in sorted(counts.items(), key=lambda item: (-item[1], item[0]))]
