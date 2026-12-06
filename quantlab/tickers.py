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
    "GOOGL": "Alphabet (Google)",
    "META": "Meta Platforms",
    "TSLA": "Tesla",
    "AVGO": "Broadcom",
    "BRK-B": "Berkshire Hathaway",
    "JPM": "JPMorgan Chase",
    "LLY": "Eli Lilly",
    "V": "Visa",
    "MA": "Mastercard",
    "NFLX": "Netflix",
    "COST": "Costco",
    "WMT": "Walmart",
    "ORCL": "Oracle",
    "AMD": "AMD",
    "PLTR": "Palantir",
    "UBER": "Uber",
    "TSM": "TSMC",
    "ASML": "ASML",
    "MU": "Micron",
    "QCOM": "Qualcomm",
    "INTC": "Intel",
    "CRM": "Salesforce",
    "ADBE": "Adobe",
    "IBM": "IBM",
    "SHOP": "Shopify",
    "PYPL": "PayPal",
    "COIN": "Coinbase",
    "ABNB": "Airbnb",
    "SPOT": "Spotify",
    "DIS": "Disney",
    "NKE": "Nike",
    "SBUX": "Starbucks",
    "MCD": "McDonald's",
    "KO": "Coca-Cola",
    "PEP": "PepsiCo",
    "PG": "Procter & Gamble",
    "HD": "Home Depot",
    "JNJ": "Johnson & Johnson",
    "UNH": "UnitedHealth",
    "ABBV": "AbbVie",
    "NVO": "Novo Nordisk",
    "BAC": "Bank of America",
    "GS": "Goldman Sachs",
    "XOM": "Exxon Mobil",
    "CVX": "Chevron",
    "BA": "Boeing",
}

FUNDS = {
    "VOO": "Vanguard S&P 500",
    "IVV": "iShares Core S&P 500",
    "VTI": "Vanguard Total US Stock Market",
    "QQQ": "Invesco QQQ (Nasdaq-100)",
    "QQQM": "Invesco Nasdaq-100",
    "DIA": "SPDR Dow Jones Industrial Average",
    "IWM": "iShares Russell 2000 (small companies)",
    "VUG": "Vanguard Growth",
    "VTV": "Vanguard Value",
    "SCHD": "Schwab US Dividend Equity",
    "VIG": "Vanguard Dividend Appreciation",
    "VYM": "Vanguard High Dividend Yield",
    "VGT": "Vanguard Information Technology",
    "XLK": "Technology Select Sector SPDR",
    "XLF": "Financial Select Sector SPDR",
    "XLE": "Energy Select Sector SPDR",
    "XLV": "Health Care Select Sector SPDR",
    "SMH": "VanEck Semiconductor",
    "SOXX": "iShares Semiconductor",
    "DRAM": "Roundhill Memory",
    "ARKK": "ARK Innovation",
    "VXUS": "Vanguard Total International Stock",
    "VEA": "Vanguard Developed Markets",
    "VWO": "Vanguard Emerging Markets",
    "VT": "Vanguard Total World Stock",
    "INDA": "iShares MSCI India",
    "VNQ": "Vanguard Real Estate",
    "BND": "Vanguard Total Bond Market",
    "TLT": "iShares 20+ Year Treasury Bond",
    "GLD": "SPDR Gold Shares",
    "IBIT": "iShares Bitcoin Trust",
}

NAMES = {**STOCKS, **FUNDS}
OPTIONS = list(NAMES)
DEFAULT = "NVDA"


def kind(ticker: str) -> str:
    return "ETF" if ticker in FUNDS else "Stock"


def name(ticker: str, found: dict | None = None) -> str:
    """The short name for a listed ticker, or one learned from a search; empty if unknown."""
    return NAMES.get(ticker) or (found or {}).get(ticker, "")


def label(ticker: str, found: dict | None = None) -> str:
    """How a ticker reads in plain text: "Nvidia (NVDA)"."""
    t = str(ticker).strip().upper()
    n = name(t, found)
    return f"{n} ({t})" if n else t


def groups() -> list[dict]:
    """The picker's lists before anything is typed."""
    return [
        {"title": "Popular stocks", "items": [{"symbol": s, "name": n, "kind": "Stock"} for s, n in STOCKS.items()]},
        {"title": "Popular funds", "items": [{"symbol": s, "name": n, "kind": "ETF"} for s, n in FUNDS.items()]},
    ]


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


def tidy_name(short: str | None, long: str | None) -> str:
    """Yahoo's shortname is sometimes all capitals ("SHOPIFY INC"); prefer the longname then."""
    short, long = (short or "").strip(), (long or "").strip()
    if short and not short.isupper():
        return short
    if long and not long.isupper():
        return long
    text = short or long
    return " ".join(w.capitalize() if len(w) > 4 and w.isalpha() else w for w in text.split())


def search(query: str, limit: int = 8) -> list[dict]:
    """Look a company name or symbol up on Yahoo Finance. Returns stocks, ETFs and funds, best match first."""
    import yfinance as yf

    from . import fmt

    quotes = yf.Search(query, max_results=15, news_count=0, lists_count=0, enable_fuzzy_query=True,
                       raise_errors=False).quotes
    found = []
    for q in quotes:
        kind = KINDS.get(q.get("quoteType", ""))
        symbol = q.get("symbol")
        if not kind or not symbol:
            continue
        found.append({"symbol": symbol, "name": tidy_name(q.get("shortname"), q.get("longname")) or symbol,
                      "exchange": fmt.exchange(q.get("exchDisp", "")), "kind": kind})
    return found[:limit]
