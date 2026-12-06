"""Glue: run one strategy and the buy-and-hold benchmark over a chosen time range."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .backtest import BacktestResult, CostModel, buy_and_hold, execution_targets, monthly_sip, run_backtest
from .data import HOLDOUT_FRACTION, slice_range, split_chronological
from .metrics import Metrics, compute_metrics

MIN_PART_BARS = 20  # each half of the fresh-data test needs about a month

COMPARISONS = {"sip": "Monthly SIP", "hold": "Buy and hold"}  # the SIP is the main yardstick, so it comes first


@dataclass
class RangeResult:
    prices: pd.DataFrame
    strategy: BacktestResult
    bench: BacktestResult
    strategy_metrics: Metrics
    bench_metrics: Metrics
    sip: BacktestResult
    sip_metrics: Metrics

    def against(self, compare: str = "hold") -> tuple[BacktestResult, Metrics]:
        """The comparison picked in the app: buy and hold, or a monthly SIP."""
        return (self.sip, self.sip_metrics) if compare == "sip" else (self.bench, self.bench_metrics)

    def beats(self, compare: str = "hold") -> bool:
        return self.strategy_metrics.final_equity > self.against(compare)[1].final_equity

    @property
    def start(self) -> pd.Timestamp:
        return self.prices.index[0]

    @property
    def end(self) -> pd.Timestamp:
        return self.prices.index[-1]

    @property
    def beat(self) -> bool:
        return self.beats("hold")


@dataclass
class StrategyRun:
    signals: pd.DataFrame  # indicator values and raw targets on the full history
    result: RangeResult  # the whole chosen range
    first_part: RangeResult | None  # fresh-data test: first 70% of the range
    last_part: RangeResult | None  # and the last 30%, each starting in cash
    ready_date: pd.Timestamp | None  # first day every indicator had a value

    def trades(self) -> pd.DataFrame:
        return self.result.strategy.trades.reset_index(drop=True)

    @property
    def waited(self) -> bool:
        """True when the rule couldn't signal yet on the first day of the range."""
        return self.ready_date is None or self.ready_date > self.result.start

    @property
    def never_ready(self) -> bool:
        return self.ready_date is None or self.ready_date > self.result.end


def first_signal_date(signals: pd.DataFrame) -> pd.Timestamp | None:
    """The first day every indicator the rule uses had enough history to have a value."""
    cols = [c for c in signals.columns if c != "target"]
    if not cols:
        return signals.index[0]
    ready = signals[cols].notna().all(axis=1)
    return ready.idxmax() if ready.any() else None


def backtest_range(prices: pd.DataFrame, targets: pd.Series, capital: float, costs: CostModel,
                   risk_free: float = 0.0) -> RangeResult:
    strat = run_backtest(prices, targets.loc[prices.index], capital, costs)
    bench = buy_and_hold(prices, capital, costs)
    sip = monthly_sip(prices, capital, costs)
    return RangeResult(prices, strat, bench, compute_metrics(strat, risk_free), compute_metrics(bench, risk_free),
                       sip, compute_metrics(sip, risk_free))


def _targets(full: pd.DataFrame, strategy, prices: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Signals and next-open targets for one range.

    Most rules depend only on past prices, so one pass over the full history
    serves every range. A rule that sizes its position from where it started
    (``anchored``) is run again for each range, starting on that range's first day.
    """
    if getattr(strategy, "anchored", False):
        signals = strategy.compute(full.loc[: prices.index[-1]], start=prices.index[0])
    else:
        signals = strategy.compute(full)
    return signals, execution_targets(signals)


def run_strategy(
    full: pd.DataFrame,
    strategy,
    start,
    end,
    initial_capital: float,
    costs: CostModel,
    risk_free: float = 0.0,
    holdout: float = HOLDOUT_FRACTION,
) -> StrategyRun:
    """Compute signals once on the full history, then backtest the chosen range from a flat start.

    Indicators at day t only use prices up to t, so computing them on the full
    history adds warm-up data without leaking anything from the future: a 200-day
    average is ready on the first day of a 5-year range. The fresh-data test cuts
    the range once in time order and backtests each part separately from cash.
    """
    prices = slice_range(full, start, end)
    signals, targets = _targets(full, strategy, prices)  # decided at close t, executed at open t+1

    result = backtest_range(prices, targets, initial_capital, costs, risk_free)
    first, last = split_chronological(prices, holdout)
    parts = (None, None)
    if len(first) >= MIN_PART_BARS and len(last) >= MIN_PART_BARS:
        parts = tuple(backtest_range(p, _targets(full, strategy, p)[1], initial_capital, costs, risk_free)
                      for p in (first, last))
    return StrategyRun(signals, result, parts[0], parts[1], first_signal_date(signals))


def yearly_returns(result: RangeResult, compare: str = "hold") -> pd.DataFrame:
    """Return of the strategy and of the comparison in each calendar year of the range.

    Each year runs from the previous year's last close (or the starting amount)
    to this year's last close. `partial` marks a first or last year the range
    only partly covers.
    """
    other = result.against(compare)[0]
    s_eq, b_eq = result.strategy.equity, other.equity
    s_prev, b_prev = result.strategy.initial_capital, other.initial_capital
    rows = []
    for year, s_year in s_eq.groupby(s_eq.index.year):
        b_year = b_eq.loc[s_year.index]
        start, end = s_year.index[0], s_year.index[-1]
        partial = (start > pd.Timestamp(year=year, month=1, day=8)) or (end < pd.Timestamp(year=year, month=12, day=24))
        rows.append({"year": int(year), "strategy": s_year.iloc[-1] / s_prev - 1, "bench": b_year.iloc[-1] / b_prev - 1,
                     "start": start, "end": end, "partial": bool(partial)})
        s_prev, b_prev = s_year.iloc[-1], b_year.iloc[-1]
    return pd.DataFrame(rows)
