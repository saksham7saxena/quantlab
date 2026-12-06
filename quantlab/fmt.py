"""Number formatting shared by the UI and the plain-English explanations."""

from __future__ import annotations

import math

DASH = "—"
MINUS = "−"


def _ok(x) -> bool:
    return x is not None and isinstance(x, (int, float)) and math.isfinite(x)


def pct(x, digits: int = 1, signed: bool = False) -> str:
    if not _ok(x):
        return DASH
    text = f"{x:+.{digits}%}" if signed else f"{x:.{digits}%}"
    return text.replace("-", MINUS)


def num(x, digits: int = 2, signed: bool = False) -> str:
    if not _ok(x):
        return "∞" if x == math.inf else DASH
    text = f"{x:+,.{digits}f}" if signed else f"{x:,.{digits}f}"
    return text.replace("-", MINUS)


def money(x, digits: int = 0, signed: bool = False) -> str:
    if not _ok(x):
        return DASH
    sign = ""
    if x < 0:
        sign = MINUS
    elif signed and x > 0:
        sign = "+"
    return f"{sign}${abs(x):,.{digits}f}"


def pvalue(p) -> str:
    if not _ok(p):
        return DASH
    return "< 0.001" if p < 0.001 else f"{p:.3f}"


def p_text(p) -> str:
    """'p < 0.001' or 'p = 0.042', for use in sentences."""
    if not _ok(p):
        return "p unavailable"
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}"


def date(ts) -> str:
    """Dec 4, 2026: no leading zero on the day."""
    return f"{ts:%b} {ts.day}, {ts.year}" if ts is not None else DASH


def month(ts) -> str:
    return ts.strftime("%b %Y") if ts is not None else DASH


SYMBOLS = {"USD": "$", "EUR": "€", "GBP": "£", "GBp": "GBp ", "INR": "₹", "JPY": "¥", "CNY": "¥", "CAD": "C$",
           "AUD": "A$", "HKD": "HK$", "CHF": "CHF ", "KRW": "₩", "SGD": "S$", "BRL": "R$"}


def currency_symbol(code: str | None) -> str:
    """The prefix for prices in a listing's currency, such as "$", "€" or "₹"."""
    code = (code or "USD").strip()
    return SYMBOLS.get(code, f"{code} ")


def price(x, code: str | None = "USD", digits: int = 2) -> str:
    """A share price in its own currency (the money figures elsewhere stay in dollars)."""
    if not _ok(x):
        return DASH
    return f"{MINUS if x < 0 else ''}{currency_symbol(code)}{abs(x):,.{digits}f}"


# Exchange names as people say them. Yahoo uses several spellings for the same market.
EXCHANGES = {
    "NasdaqGS": "Nasdaq", "NasdaqGM": "Nasdaq", "NasdaqCM": "Nasdaq", "NASDAQ": "Nasdaq", "NMS": "Nasdaq",
    "NYSEArca": "NYSE Arca", "NYQ": "NYSE", "PCX": "NYSE Arca", "Cboe US": "Cboe", "BATS": "Cboe",
    "NSE": "NSE India", "Bombay": "BSE India", "Tokyo Stock Exchange": "Tokyo", "OTC Markets": "OTC",
}


def exchange(raw: str | None) -> str:
    raw = (raw or "").strip()
    return EXCHANGES.get(raw, raw)
