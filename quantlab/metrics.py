"""Performance metrics computed from a backtest's daily equity curve and trade list."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .backtest import BacktestResult

TRADING_DAYS = 252


@dataclass(frozen=True)
class Metrics:
    start: pd.Timestamp
    end: pd.Timestamp
    initial_capital: float
    final_equity: float
    total_return: float
    cagr: float
    volatility: float
    sharpe: float
    max_drawdown: float
    longest_drawdown_days: int
    win_rate: float
    trades: int
    avg_trade_return: float
    profit_factor: float
    exposure: float
    total_costs: float


def daily_returns(result: BacktestResult) -> pd.Series:
    """Close-to-close strategy returns; day one is measured against the starting capital."""
    prev = result.equity.shift(1)
    prev.iloc[0] = result.initial_capital
    return result.equity / prev - 1.0


def drawdown(equity: pd.Series, initial_capital: float) -> pd.Series:
    """Fractional distance below the running peak (the starting capital counts as a peak)."""
    peak = np.maximum(equity.cummax(), initial_capital)
    return equity / peak - 1.0


def sharpe_ratio(returns: pd.Series, risk_free_annual: float = 0.0) -> float:
    """Annualised Sharpe ratio of daily returns."""
    returns = returns.dropna()
    if len(returns) < 2:
        return math.nan
    rf_daily = (1 + risk_free_annual) ** (1 / TRADING_DAYS) - 1
    excess = returns - rf_daily
    std = excess.std(ddof=1)
    if not np.isfinite(std) or std < 1e-12:
        return math.nan
    return float(excess.mean() / std * math.sqrt(TRADING_DAYS))


def longest_drawdown(dd: pd.Series) -> int:
    """Longest run of consecutive trading days spent below a previous peak."""
    longest = current = 0
    for underwater in (dd < -1e-12).to_numpy():
        current = current + 1 if underwater else 0
        longest = max(longest, current)
    return longest


def compute_metrics(result: BacktestResult, risk_free_annual: float = 0.0) -> Metrics:
    equity = result.equity
    capital = result.initial_capital
    final = float(equity.iloc[-1])
    total = final / capital - 1.0

    years = (equity.index[-1] - equity.index[0]).days / 365.25
    if years > 0 and final > 0:
        cagr = (final / capital) ** (1 / years) - 1.0
    else:
        cagr = math.nan

    rets = daily_returns(result)
    vol = float(rets.std(ddof=1) * math.sqrt(TRADING_DAYS)) if len(rets) > 1 else math.nan
    dd = drawdown(equity, capital)

    trades = result.trades
    n_trades = len(trades)
    if n_trades:
        pnl = trades["net_pnl"]
        win_rate = float((pnl > 0).mean())
        avg_trade = float(trades["return_pct"].mean())
        gains = float(pnl[pnl > 0].sum())
        losses = float(-pnl[pnl < 0].sum())
        profit_factor = gains / losses if losses > 0 else (math.inf if gains > 0 else math.nan)
    else:
        win_rate = avg_trade = profit_factor = math.nan

    return Metrics(
        start=equity.index[0],
        end=equity.index[-1],
        initial_capital=capital,
        final_equity=final,
        total_return=total,
        cagr=cagr,
        volatility=vol,
        sharpe=sharpe_ratio(rets, risk_free_annual),
        max_drawdown=float(dd.min()),
        longest_drawdown_days=longest_drawdown(dd),
        win_rate=win_rate,
        trades=n_trades,
        avg_trade_return=avg_trade,
        profit_factor=profit_factor,
        exposure=float(result.in_market.mean()),
        total_costs=result.total_costs,
    )
