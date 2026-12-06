"""Technical indicators. Every value at date t uses only data up to and including t."""

from __future__ import annotations

import numpy as np
import pandas as pd


def sma(series: pd.Series, window: int) -> pd.Series:
    return series.rolling(window, min_periods=window).mean()


def ema(series: pd.Series, window: int) -> pd.Series:
    return series.ewm(span=window, adjust=False, min_periods=window).mean()


def moving_average(series: pd.Series, window: int, kind: str = "SMA") -> pd.Series:
    return ema(series, window) if kind.upper() == "EMA" else sma(series, window)


def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    """Wilder's RSI: seeded with a simple average of the first `period` changes, then smoothed."""
    values = close.to_numpy(dtype=float)
    out = np.full(len(values), np.nan)
    if len(values) <= period:
        return pd.Series(out, index=close.index, name="RSI")

    delta = np.diff(values)
    gains = np.where(delta > 0, delta, 0.0)
    losses = np.where(delta < 0, -delta, 0.0)

    avg_gain = gains[:period].mean()
    avg_loss = losses[:period].mean()
    out[period] = _rsi_value(avg_gain, avg_loss)
    for i in range(period + 1, len(values)):
        avg_gain = (avg_gain * (period - 1) + gains[i - 1]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i - 1]) / period
        out[i] = _rsi_value(avg_gain, avg_loss)
    return pd.Series(out, index=close.index, name="RSI")


def _rsi_value(avg_gain: float, avg_loss: float) -> float:
    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    return 100.0 - 100.0 / (1.0 + avg_gain / avg_loss)


def trailing_return(close: pd.Series, window: int) -> pd.Series:
    """Return over the last `window` trading days."""
    return close / close.shift(window) - 1.0


def zscore(close: pd.Series, window: int = 20) -> pd.Series:
    """How many standard deviations the close sits from its rolling mean."""
    mean = close.rolling(window, min_periods=window).mean()
    std = close.rolling(window, min_periods=window).std(ddof=1)
    return (close - mean) / std


def macd(close: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> tuple[pd.Series, pd.Series]:
    """MACD line (fast EMA minus slow EMA) and its signal line (EMA of the MACD line)."""
    line = ema(close, fast) - ema(close, slow)
    return line, line.ewm(span=signal, adjust=False, min_periods=signal).mean()


def bollinger(close: pd.Series, window: int = 20, width: float = 2.0) -> tuple[pd.Series, pd.Series, pd.Series]:
    """Lower band, middle band (simple average) and upper band, `width` standard deviations apart."""
    mid = sma(close, window)
    std = close.rolling(window, min_periods=window).std(ddof=0)
    return mid - width * std, mid, mid + width * std


def channel(prices: pd.DataFrame, entry: int, exit: int) -> tuple[pd.Series, pd.Series]:
    """Highest high of the previous `entry` days and lowest low of the previous `exit` days.

    Both exclude today, so today's close can be compared against them.
    """
    high = prices["High"].rolling(entry, min_periods=entry).max().shift(1)
    low = prices["Low"].rolling(exit, min_periods=exit).min().shift(1)
    return high, low


def wilder(series: pd.Series, period: int) -> pd.Series:
    """Wilder's smoothing (an exponential average with alpha = 1 / period), used by ATR and ADX."""
    return series.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()


def true_range(prices: pd.DataFrame) -> pd.Series:
    """The day's full range, including any gap from yesterday's close."""
    prev = prices["Close"].shift(1)
    return pd.concat(
        [prices["High"] - prices["Low"], (prices["High"] - prev).abs(), (prices["Low"] - prev).abs()], axis=1
    ).max(axis=1, skipna=False)


def atr(prices: pd.DataFrame, period: int = 14) -> pd.Series:
    """Average true range: how far the price typically moves in a day, in dollars."""
    return wilder(true_range(prices), period)


def adx(prices: pd.DataFrame, period: int = 14) -> tuple[pd.Series, pd.Series, pd.Series]:
    """Wilder's ADX with the +DI and -DI lines it's built from (all on a 0-100 scale)."""
    up = prices["High"].diff()
    down = -prices["Low"].diff()
    plus_dm = up.where((up > down) & (up > 0), 0.0).where(up.notna())
    minus_dm = down.where((down > up) & (down > 0), 0.0).where(down.notna())
    tr = wilder(true_range(prices), period)
    plus_di = 100 * wilder(plus_dm, period) / tr
    minus_di = 100 * wilder(minus_dm, period) / tr
    total = (plus_di + minus_di).replace(0.0, np.nan)
    dx = 100 * (plus_di - minus_di).abs() / total
    return wilder(dx, period), plus_di, minus_di


def stochastic(prices: pd.DataFrame, period: int = 14, smooth: int = 3) -> tuple[pd.Series, pd.Series]:
    """Slow stochastic: where the close sits in the recent high-low range (%K), and its average (%D)."""
    low = prices["Low"].rolling(period, min_periods=period).min()
    high = prices["High"].rolling(period, min_periods=period).max()
    raw = 100 * (prices["Close"] - low) / (high - low).replace(0.0, np.nan)
    k = raw.rolling(smooth, min_periods=smooth).mean()
    return k, k.rolling(smooth, min_periods=smooth).mean()


def supertrend(prices: pd.DataFrame, period: int = 10, multiplier: float = 3.0) -> tuple[pd.Series, pd.Series]:
    """Supertrend line and direction (1 up, 0 down).

    Bands sit `multiplier` ATRs above and below the day's midpoint. In an uptrend
    the line is the lower band, which can only rise; a close below it flips the
    trend down, and the line becomes the upper band, which can only fall.
    """
    mid = (prices["High"] + prices["Low"]).to_numpy(float) / 2
    close = prices["Close"].to_numpy(float)
    band = (multiplier * atr(prices, period)).to_numpy(float)
    n = len(close)
    line = np.full(n, np.nan)
    up = np.full(n, np.nan)
    upper = lower = np.nan
    trend = 1.0
    for i in range(n):
        if np.isnan(band[i]):
            continue
        basic_upper, basic_lower = mid[i] + band[i], mid[i] - band[i]
        if np.isnan(upper):
            upper, lower = basic_upper, basic_lower
            trend = 1.0 if close[i] > mid[i] else 0.0
        else:
            upper = basic_upper if (basic_upper < upper or close[i - 1] > upper) else upper
            lower = basic_lower if (basic_lower > lower or close[i - 1] < lower) else lower
            if trend == 1.0 and close[i] < lower:
                trend = 0.0
            elif trend == 0.0 and close[i] > upper:
                trend = 1.0
        line[i] = lower if trend == 1.0 else upper
        up[i] = trend
    return pd.Series(line, index=prices.index), pd.Series(up, index=prices.index)


def realized_volatility(close: pd.Series, window: int = 63) -> pd.Series:
    """Yearly volatility from the last `window` daily returns."""
    return close.pct_change().rolling(window, min_periods=window).std(ddof=1) * np.sqrt(252)


def month_end(index: pd.DatetimeIndex) -> pd.Series:
    """True on the last trading day of each calendar month (the trading calendar is known ahead)."""
    months = pd.Series(index.to_period("M"), index=index)
    return months.ne(months.shift(-1))
