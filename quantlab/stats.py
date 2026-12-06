"""Statistical pattern analysis on a price history.

Every function takes the prices for one period (research, out-of-sample or full)
and only looks forward inside that period, so a research-period result never
uses a return from the held-out period.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats as sps

from . import indicators as ind

TRADING_DAYS = 252


# ---------------------------------------------------------------- returns


def daily_returns(close: pd.Series) -> pd.Series:
    return close.pct_change().dropna()


def monthly_returns(close: pd.Series) -> pd.Series:
    """Calendar-month returns from month-end closes.

    The first month has no prior month-end, so it is dropped. The last month
    may be incomplete if the data ends mid-month.
    """
    month_end = close.resample("ME").last()
    return month_end.pct_change().dropna()


@dataclass(frozen=True)
class DistributionStats:
    n: int
    mean: float
    median: float
    std: float
    skew: float
    excess_kurtosis: float
    jb_pvalue: float
    pct_positive: float
    best: float
    worst: float
    best_date: pd.Timestamp
    worst_date: pd.Timestamp
    var_95: float  # 5th percentile return
    cvar_95: float  # mean of returns at or below the 5th percentile
    tail_count: int  # observations beyond 3 standard deviations
    tail_expected: float  # what a normal distribution would predict


def distribution_stats(returns: pd.Series) -> DistributionStats:
    r = returns.dropna()
    values = r.to_numpy()
    mu, sd = values.mean(), values.std(ddof=1)
    var_95 = float(np.quantile(values, 0.05))
    jb = sps.jarque_bera(values)
    z = (values - mu) / sd
    return DistributionStats(
        n=len(values),
        mean=float(mu),
        median=float(np.median(values)),
        std=float(sd),
        skew=float(sps.skew(values, bias=False)),
        excess_kurtosis=float(sps.kurtosis(values, fisher=True, bias=False)),
        jb_pvalue=float(jb.pvalue),
        pct_positive=float((values > 0).mean()),
        best=float(values.max()),
        worst=float(values.min()),
        best_date=r.idxmax(),
        worst_date=r.idxmin(),
        var_95=var_95,
        cvar_95=float(values[values <= var_95].mean()),
        tail_count=int((np.abs(z) > 3).sum()),
        tail_expected=float(2 * sps.norm.sf(3) * len(values)),
    )


def monthly_table(monthly: pd.Series) -> pd.DataFrame:
    """Year x month grid of monthly returns for the heatmap."""
    frame = pd.DataFrame(
        {"year": monthly.index.year, "month": monthly.index.month, "ret": monthly.to_numpy()}
    )
    grid = frame.pivot(index="year", columns="month", values="ret")
    return grid.reindex(columns=range(1, 13))


# ---------------------------------------------------------------- volatility


@dataclass(frozen=True)
class VolatilitySummary:
    annualized: float
    current_21d: float
    percentile_21d: float  # share of days in the period with lower 21-day volatility
    median_21d: float
    max_21d: float
    max_21d_date: pd.Timestamp
    min_21d: float


def rolling_volatility(returns: pd.Series, windows: tuple[int, ...] = (21, 63)) -> pd.DataFrame:
    """Annualised rolling standard deviation of daily returns."""
    return pd.DataFrame(
        {f"{w}d": returns.rolling(w, min_periods=w).std(ddof=1) * math.sqrt(TRADING_DAYS) for w in windows}
    ).dropna(how="all")


def volatility_summary(returns: pd.Series, window: int = 21) -> VolatilitySummary:
    roll = (returns.rolling(window, min_periods=window).std(ddof=1) * math.sqrt(TRADING_DAYS)).dropna()
    current = float(roll.iloc[-1])
    return VolatilitySummary(
        annualized=float(returns.std(ddof=1) * math.sqrt(TRADING_DAYS)),
        current_21d=current,
        percentile_21d=float((roll < current).mean()),
        median_21d=float(roll.median()),
        max_21d=float(roll.max()),
        max_21d_date=roll.idxmax(),
        min_21d=float(roll.min()),
    )


# ---------------------------------------------------------------- autocorrelation


@dataclass(frozen=True)
class AutocorrResult:
    lags: np.ndarray
    acf: np.ndarray
    conf: float  # 95% band under the no-autocorrelation hypothesis
    ljung_box_q: float
    ljung_box_p: float
    ljung_box_lags: int
    n: int


def autocorrelation(series: pd.Series, max_lag: int = 20, lb_lags: int = 10) -> AutocorrResult:
    """Sample autocorrelation with a Ljung-Box test over the first `lb_lags` lags."""
    x = series.dropna().to_numpy(dtype=float)
    n = len(x)
    x = x - x.mean()
    denom = float(np.dot(x, x))
    lags = np.arange(1, max_lag + 1)
    acf = np.array([np.dot(x[k:], x[:-k]) / denom for k in lags])
    m = min(lb_lags, max_lag)
    q = n * (n + 2) * float(np.sum(acf[:m] ** 2 / (n - lags[:m])))
    return AutocorrResult(
        lags=lags,
        acf=acf,
        conf=1.96 / math.sqrt(n),
        ljung_box_q=q,
        ljung_box_p=float(sps.chi2.sf(q, m)),
        ljung_box_lags=m,
        n=n,
    )


# ---------------------------------------------------------------- down streaks


def down_streak_table(returns: pd.Series, max_streak: int = 5) -> tuple[pd.DataFrame, float]:
    """Chance the next day is up after at least k down days in a row.

    Returns the table and the base rate (chance any day is followed by an up day).
    Each row is tested against the base rate with an exact binomial test.
    """
    r = returns.dropna()
    nxt = r.shift(-1)
    valid = nxt.notna()

    down = (r < 0).to_numpy()
    streak = np.zeros(len(r), dtype=int)
    run = 0
    for i, is_down in enumerate(down):
        run = run + 1 if is_down else 0
        streak[i] = run
    streak = pd.Series(streak, index=r.index)

    up_next = (nxt > 0) & valid
    base_rate = float(up_next[valid].mean())

    rows = []
    for k in range(1, max_streak + 1):
        mask = (streak >= k) & valid
        n = int(mask.sum())
        if n == 0:
            rows.append({"streak": k, "n": 0, "up": 0, "p_up": math.nan, "ci_low": math.nan,
                         "ci_high": math.nan, "mean_next": math.nan, "p_value": math.nan})
            continue
        hits = int(up_next[mask].sum())
        test = sps.binomtest(hits, n, base_rate)
        ci = test.proportion_ci(confidence_level=0.95, method="wilson")
        rows.append(
            {
                "streak": k,
                "n": n,
                "up": hits,
                "p_up": hits / n,
                "ci_low": ci.low,
                "ci_high": ci.high,
                "mean_next": float(nxt[mask].mean()),
                "p_value": float(test.pvalue),
            }
        )
    return pd.DataFrame(rows), base_rate


# ---------------------------------------------------------------- momentum / mean reversion


def variance_ratio(close: pd.Series, horizons: tuple[int, ...] = (2, 5, 10, 21, 63)) -> pd.DataFrame:
    """Lo-MacKinlay variance ratio test with heteroskedasticity-robust z-scores.

    VR(q) compares the variance of q-day log returns with q times the variance of
    one-day log returns. Above 1 means moves tend to continue (momentum); below 1
    means they tend to reverse (mean reversion); 1 is a random walk.
    """
    logp = np.log(close.dropna().to_numpy(dtype=float))
    x = np.diff(logp)
    T = len(x)
    mu = x.mean()
    dev = x - mu
    var1 = float(np.sum(dev**2) / (T - 1))
    sum_sq = float(np.sum(dev**2))

    rows = []
    for q in horizons:
        if q >= T // 4:
            continue
        rq = logp[q:] - logp[:-q]
        m = q * (T - q + 1) * (1 - q / T)
        varq = float(np.sum((rq - q * mu) ** 2) / m)
        vr = varq / var1
        theta = 0.0
        for j in range(1, q):
            delta = T * float(np.sum(dev[j:] ** 2 * dev[:-j] ** 2)) / sum_sq**2
            theta += (2 * (q - j) / q) ** 2 * delta
        se = math.sqrt(theta / T) if theta > 0 else math.nan  # Var(VR) ~ theta / T
        z = (vr - 1) / se if se == se else math.nan
        rows.append(
            {"horizon": q, "vr": vr, "se": se, "z": z, "p_value": float(2 * sps.norm.sf(abs(z)))}
        )
    return pd.DataFrame(rows)


def lead_lag(close: pd.Series, horizons: tuple[int, ...] = (5, 21, 63)) -> pd.DataFrame:
    """Does one block's return predict the next block's? Uses non-overlapping blocks."""
    rows = []
    for h in horizons:
        sampled = close.iloc[::h]
        block = sampled.pct_change().dropna()
        prev = block.shift(1)
        pair = pd.DataFrame({"prev": prev, "next": block}).dropna()
        n = len(pair)
        if n < 8:
            continue
        corr, p = sps.pearsonr(pair["prev"], pair["next"])
        after_up = pair.loc[pair["prev"] > 0, "next"]
        after_down = pair.loc[pair["prev"] <= 0, "next"]
        rows.append(
            {
                "horizon": h,
                "n": n,
                "corr": float(corr),
                "p_value": float(p),
                "up_after_up": float((after_up > 0).mean()) if len(after_up) else math.nan,
                "up_after_down": float((after_down > 0).mean()) if len(after_down) else math.nan,
            }
        )
    return pd.DataFrame(rows)


SIGNAL_CONDITIONS = [
    # (family, label, function(features) -> boolean mask)
    ("Momentum", "Close above its 200-day average", lambda f: f["close"] > f["sma200"]),
    ("Momentum", "Close below its 200-day average", lambda f: f["close"] <= f["sma200"]),
    ("Momentum", "3-month return positive", lambda f: f["mom63"] > 0),
    ("Momentum", "3-month return negative", lambda f: f["mom63"] <= 0),
    ("Mean reversion", "RSI(14) below 30", lambda f: f["rsi14"] < 30),
    ("Mean reversion", "RSI(14) above 70", lambda f: f["rsi14"] > 70),
    ("Mean reversion", "Close 2+ std devs below 20-day mean", lambda f: f["z20"] < -2),
    ("Mean reversion", "Close 2+ std devs above 20-day mean", lambda f: f["z20"] > 2),
]


def signal_features(full_close: pd.Series) -> pd.DataFrame:
    """Indicators computed on the full history (each value uses only past prices)."""
    return pd.DataFrame(
        {
            "close": full_close,
            "sma200": ind.sma(full_close, 200),
            "mom63": ind.trailing_return(full_close, 63),
            "rsi14": ind.rsi(full_close, 14),
            "z20": ind.zscore(full_close, 20),
        }
    )


def signal_study(period_close: pd.Series, features: pd.DataFrame) -> pd.DataFrame:
    """Next-day return when each signal is on, versus every other day in the period.

    Signals use the close of day t; the outcome is the return from close t to close t+1.
    A Welch t-test asks whether the two groups' average next-day returns differ.
    """
    feats = features.reindex(period_close.index)
    nxt = period_close.pct_change().shift(-1)
    usable = nxt.notna() & feats.notna().all(axis=1)
    feats, nxt = feats[usable], nxt[usable]

    rows = []
    for family, label, rule in SIGNAL_CONDITIONS:
        mask = rule(feats).astype(bool)
        on, off = nxt[mask], nxt[~mask]
        if len(on) >= 5 and len(off) >= 5:
            p = float(sps.ttest_ind(on, off, equal_var=False).pvalue)
        else:
            p = math.nan
        rows.append(
            {
                "family": family,
                "signal": label,
                "days": len(on),
                "share": len(on) / len(nxt) if len(nxt) else math.nan,
                "mean_next": float(on.mean()) if len(on) else math.nan,
                "mean_other": float(off.mean()) if len(off) else math.nan,
                "up_next": float((on > 0).mean()) if len(on) else math.nan,
                "p_value": p,
            }
        )
    return pd.DataFrame(rows)


@dataclass(frozen=True)
class CurrentReading:
    name: str
    value: str
    reading: str
    lean: str  # "bullish", "bearish" or "neutral"


def current_signals(full_close: pd.Series) -> list[CurrentReading]:
    """The latest value of each momentum and mean-reversion signal."""
    close = full_close.dropna()
    last = float(close.iloc[-1])
    out: list[CurrentReading] = []

    sma50 = ind.sma(close, 50).iloc[-1]
    sma200 = ind.sma(close, 200).iloc[-1]
    if np.isfinite(sma200):
        gap = last / sma200 - 1
        lean = "bullish" if gap > 0 else "bearish"
        out.append(CurrentReading(
            "Price vs 200-day average", f"{gap:+.1%}",
            f"The price is {'above' if gap > 0 else 'below'} its long-term trend line.", lean))
    if np.isfinite(sma50) and np.isfinite(sma200):
        golden = sma50 > sma200
        out.append(CurrentReading(
            "50-day vs 200-day average", "50 above 200" if golden else "50 below 200",
            "The medium-term trend is " + ("up." if golden else "down."),
            "bullish" if golden else "bearish"))

    for window, name in ((63, "3-month return"), (126, "6-month return"), (252, "12-month return")):
        if len(close) > window:
            r = last / float(close.iloc[-1 - window]) - 1
            out.append(CurrentReading(
                name, f"{r:+.1%}",
                "Positive momentum." if r > 0 else "Negative momentum.",
                "bullish" if r > 0 else "bearish"))

    rsi = float(ind.rsi(close, 14).iloc[-1])
    if rsi < 30:
        text, lean = "Below 30, often read as oversold.", "bullish"
    elif rsi > 70:
        text, lean = "Above 70, often read as overbought.", "bearish"
    else:
        text, lean = "Between 30 and 70, no extreme.", "neutral"
    out.append(CurrentReading("RSI (14 days)", f"{rsi:.1f}", text, lean))

    z = float(ind.zscore(close, 20).iloc[-1])
    if z < -2:
        text, lean = "Unusually far below its 20-day mean.", "bullish"
    elif z > 2:
        text, lean = "Unusually far above its 20-day mean.", "bearish"
    else:
        text, lean = "Within 2 standard deviations of its 20-day mean.", "neutral"
    out.append(CurrentReading("20-day z-score", f"{z:+.2f}", text, lean))

    high_52w = float(close.iloc[-252:].max())
    off_high = last / high_52w - 1
    out.append(CurrentReading(
        "Distance from 52-week high", f"{off_high:+.1%}",
        "At or near the 52-week high." if off_high > -0.05 else "Trading well below the 52-week high.",
        "neutral"))
    return out
