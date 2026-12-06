"""The tickers offered in the stock picker, and a search for everything else.

The picker lists popular stocks and funds. Anything else someone types is looked
up on Yahoo Finance, which covers stocks, ETFs and funds on most exchanges.
"""

from __future__ import annotations

STOCKS = {
    "NVDA": "Nvidia",
    "AAPL": "Apple",
    "MSFT": "Microsoft",
    "AMZN": "Amazon",
    "META": "Meta",
    "GOOGL": "Alphabet (Google)",
    "TSLA": "Tesla",
    "AVGO": "Broadcom",
    "NFLX": "Netflix",
    "AMD": "AMD",
    "PLTR": "Palantir",
    "UBER": "Uber",
    "JPM": "JPMorgan Chase",
    "COST": "Costco",
}

FUNDS = {
    "VOO": "Vanguard S&P 500 ETF",
    "QQQ": "Invesco QQQ (Nasdaq-100)",
    "VTI": "Vanguard Total US Stock Market ETF",
    "VXUS": "Vanguard Total International Stock ETF",
    "VT": "Vanguard Total World Stock ETF",
    "SCHD": "Schwab US Dividend Equity ETF",
    "SMH": "VanEck Semiconductor ETF",
    "DRAM": "Roundhill Memory ETF",
}

NAMES = {**STOCKS, **FUNDS}
OPTIONS = list(NAMES)
DEFAULT = "NVDA"


def label(ticker: str, found: dict | None = None) -> str:
    """How a ticker reads in the picker: symbol first so it never gets cut off; search matches either.

    ``found`` holds names learned from searches, for tickers outside the list.
    """
    t = str(ticker).strip().upper()
    name = NAMES.get(t) or (found or {}).get(str(ticker).strip())
    return f"{t} · {name}" if name else t


def curated(text) -> str | None:
    """The listed ticker that what someone typed points to, or None."""
    raw = str(text or "").strip()
    up, low = raw.upper(), raw.lower()
    if not raw:
        return None
    if up in NAMES:
        return up
    for t, name in NAMES.items():
        if low in (name.lower(), label(t).lower()):
            return t
    if len(low) >= 3:
        for t, name in NAMES.items():
            if name.lower().startswith(low):
                return t
    if len(low) >= 4:  # a word from inside a name, such as "memory" or "dividend"
        for t, name in NAMES.items():
            if low in name.lower():
                return t
    return None


def resolve(text) -> str:
    """Turn what someone typed into a ticker: a symbol, a listed name, or the start of one."""
    return curated(text) or str(text or "").strip().upper()


KINDS = {"EQUITY": "Stock", "ETF": "ETF", "MUTUALFUND": "Fund"}


def search(query: str, limit: int = 6) -> list[dict]:
    """Look a company name or symbol up on Yahoo Finance. Returns stocks, ETFs and funds, best match first."""
    import yfinance as yf

    quotes = yf.Search(query, max_results=12, news_count=0, lists_count=0, enable_fuzzy_query=True,
                       raise_errors=False).quotes
    found = []
    for q in quotes:
        kind = KINDS.get(q.get("quoteType", ""))
        symbol = q.get("symbol")
        if not kind or not symbol:
            continue
        found.append({"symbol": symbol, "name": q.get("shortname") or q.get("longname") or symbol,
                      "exchange": q.get("exchDisp", ""), "kind": kind})
    return found[:limit]
