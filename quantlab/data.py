"""Market data: download, cleaning, time ranges, and the chronological split for the fresh-data test."""

from __future__ import annotations

import re
from dataclasses import dataclass

import pandas as pd

LOOKBACK_YEARS = 11  # ten years to test, plus a year so long averages are ready on the first day
MIN_BARS = 100  # about five months of trading days
MIN_RANGE_BARS = 60  # shortest time range worth testing, about three months
HOLDOUT_FRACTION = 0.30  # the last 30% of a range is the fresh-data test

PRESETS = {"1Y": 1, "3Y": 3, "5Y": 5, "10Y": 10}
RANGE_LABELS = {"1Y": "1 year", "3Y": "3 years", "5Y": "5 years", "10Y": "10 years", "Max": "All available",
                "Custom": "Custom"}

_TICKER_RE = re.compile(r"^\^?[A-Z0-9][A-Z0-9.\-=]{0,14}$")
_PRICE_COLUMNS = ["Open", "High", "Low", "Close", "Volume"]
_KINDS = {"EQUITY": "Stock", "ETF": "ETF", "MUTUALFUND": "Fund", "INDEX": "Index", "CRYPTOCURRENCY": "Crypto",
          "CURRENCY": "Currency", "FUTURE": "Future"}
_EXCHANGES = {"NasdaqGS": "Nasdaq", "NasdaqGM": "Nasdaq", "NasdaqCM": "Nasdaq", "NYSEArca": "NYSE Arca",
              "Cboe US": "Cboe", "NYSE American": "NYSE American"}


class DataError(Exception):
    """Raised when price data can't be loaded or isn't usable."""


@dataclass(frozen=True)
class Listing:
    """What the ticker is, as Yahoo Finance describes it."""

    ticker: str
    name: str
    kind: str  # Stock, ETF, Fund, Index...
    exchange: str
    currency: str = "USD"


@dataclass(frozen=True)
class History:
    listing: Listing
    prices: pd.DataFrame


def normalize_ticker(raw: str) -> str:
    """Upper-case and validate a ticker symbol such as NVDA, BRK-B or ^GSPC."""
    ticker = (raw or "").strip().upper()
    if not _TICKER_RE.match(ticker):
        raise DataError(f"“{raw}” doesn't look like a ticker symbol.")
    return ticker


def fetch_history(ticker: str, years: int = LOOKBACK_YEARS) -> History:
    """Download daily OHLCV for the last `years` years, adjusted for splits and dividends.

    yfinance's ``auto_adjust=True`` rescales Open, High, Low and Close by the
    cumulative split and dividend factor, so returns computed from these prices
    are total returns. The name, type and exchange come from the same request.
    """
    import yfinance as yf  # imported here so the rest of the package works offline

    end = pd.Timestamp.today().normalize() + pd.Timedelta(days=1)  # yfinance's end is exclusive
    start = end - pd.DateOffset(years=years)
    try:
        tk = yf.Ticker(ticker)
        raw = tk.history(start=start, end=end, interval="1d", auto_adjust=True, actions=False)
        meta = tk.history_metadata or {}
    except Exception as exc:  # network errors, rate limits, unknown symbols
        raise DataError(f"Couldn't download prices for {ticker}. Check your connection and try again.") from exc
    return History(listing=listing_from_metadata(ticker, meta), prices=clean_prices(raw, ticker))


def fetch_prices(ticker: str, years: int = LOOKBACK_YEARS) -> pd.DataFrame:
    return fetch_history(ticker, years).prices


def listing_from_metadata(ticker: str, meta: dict) -> Listing:
    name = meta.get("longName") or meta.get("shortName") or ticker
    exchange = meta.get("fullExchangeName") or meta.get("exchangeName") or ""
    return Listing(
        ticker=ticker,
        name=str(name),
        kind=_KINDS.get(str(meta.get("instrumentType", "")).upper(), "Stock"),
        exchange=_EXCHANGES.get(exchange, exchange),
        currency=str(meta.get("currency") or "USD"),
    )


def clean_prices(raw: pd.DataFrame | None, ticker: str = "") -> pd.DataFrame:
    """Normalise a raw price frame: tz-naive daily index, sorted, positive prices only."""
    if raw is None or raw.empty:
        raise DataError(f"Yahoo Finance has no prices for {ticker}. Check the symbol.")

    df = raw.copy()
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    missing = [c for c in _PRICE_COLUMNS if c not in df.columns]
    if missing:
        raise DataError(f"Price data for {ticker} is missing columns: {', '.join(missing)}.")
    df = df[_PRICE_COLUMNS]

    index = pd.DatetimeIndex(df.index)
    if index.tz is not None:
        index = index.tz_localize(None)  # keep the exchange's calendar date
    df.index = index.normalize()
    df.index.name = "Date"

    df = df[~df.index.duplicated(keep="last")].sort_index()
    df = df.dropna(subset=["Open", "Close"])
    df = df[(df["Open"] > 0) & (df["Close"] > 0)].astype(float)

    if len(df) < MIN_BARS:
        raise DataError(
            f"{ticker} has only {len(df)} trading days of history. QuantLab needs at least {MIN_BARS} "
            "(about five months) to run a fair test."
        )
    return df


# ---------------------------------------------------------------- time ranges


def range_options(prices: pd.DataFrame) -> list[str]:
    """Presets this history can fill, then Max (when 10 years isn't available) and Custom."""
    first, last = prices.index[0], prices.index[-1]
    options = [k for k, y in PRESETS.items() if first <= last - pd.DateOffset(years=y) + pd.Timedelta(days=7)]
    if "10Y" not in options:
        options.append("Max")
    return options + ["Custom"]


def default_range(options: list[str]) -> str:
    for key in ("5Y", "3Y", "1Y", "Max"):
        if key in options:
            return key
    return options[0]


def preset_bounds(prices: pd.DataFrame, key: str) -> tuple[pd.Timestamp, pd.Timestamp]:
    last = prices.index[-1]
    if key == "Max" or key not in PRESETS:
        return prices.index[0], last
    start = last - pd.DateOffset(years=PRESETS[key])
    return max(start, prices.index[0]), last


def slice_range(prices: pd.DataFrame, start, end) -> pd.DataFrame:
    """Trading days from `start` to `end`, both included."""
    out = prices.loc[pd.Timestamp(start): pd.Timestamp(end)]
    if len(out) < MIN_RANGE_BARS:
        raise DataError(
            f"That range has only {len(out)} trading days. Pick at least {MIN_RANGE_BARS} (about three months)."
        )
    return out


def split_chronological(df: pd.DataFrame, holdout: float = HOLDOUT_FRACTION) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Cut once in time order: the first (1 - holdout) of bars, then the rest."""
    if not 0 < holdout < 1:
        raise ValueError("holdout must be between 0 and 1")
    cut = int(len(df) * (1 - holdout))
    return df.iloc[:cut], df.iloc[cut:]
