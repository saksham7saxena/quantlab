"""Event-driven, long-only backtest engine.

Timing rules (no look-ahead):
  * A strategy decides its target position from the close of day t.
  * The order fills at the open of day t+1.
  * Any position still open on the last day is sold at that day's close,
    so every trade in a period has both an entry and an exit cost.

Costs, charged on entry and on exit:
  * Slippage moves the fill against you: buys fill at open x (1 + s),
    sells at open x (1 - s).
  * Commission is a percentage of the trade value plus an optional fixed fee per order.

Positions are sized with all available cash and may hold fractional shares,
so results don't depend on the share price.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

BPS = 1e-4

TRADE_COLUMNS = [
    "entry_date",
    "entry_open",
    "entry_price",
    "exit_date",
    "exit_ref",
    "exit_price",
    "shares",
    "commission",
    "slippage",
    "costs",
    "gross_pnl",
    "net_pnl",
    "return_pct",
    "days_held",
    "exit_reason",
]


@dataclass(frozen=True)
class CostModel:
    commission_bps: float = 5.0  # per side, as basis points of trade value
    fixed_fee: float = 0.0  # dollars per order
    slippage_bps: float = 5.0  # per side, as basis points of the reference price

    def __post_init__(self) -> None:
        if self.commission_bps < 0 or self.fixed_fee < 0 or self.slippage_bps < 0:
            raise ValueError("Costs can't be negative.")


ORDER_COLUMNS = ["date", "side", "shares", "ref_price", "price", "value", "costs", "reason"]


@dataclass
class BacktestResult:
    equity: pd.Series  # mark-to-market value at each close
    in_market: pd.Series  # 1.0 on days a position is held at the close
    trades: pd.DataFrame  # round trips: first buy to full exit
    initial_capital: float
    costs: CostModel = field(default_factory=CostModel)
    orders: pd.DataFrame = field(default_factory=lambda: pd.DataFrame(columns=ORDER_COLUMNS))  # every fill

    @property
    def total_costs(self) -> float:
        return float(self.trades["costs"].sum()) if len(self.trades) else 0.0


def execution_targets(signals: pd.DataFrame) -> pd.Series:
    """Shift strategy targets one bar forward: today's close decides tomorrow's open."""
    return signals["target"].shift(1).fillna(0.0)


def run_backtest(
    prices: pd.DataFrame,
    exec_target: pd.Series,
    initial_capital: float,
    costs: CostModel,
) -> BacktestResult:
    """Simulate a long-only strategy.

    ``exec_target[t]`` is how much of the money the rule wants in the stock from
    the open of bar t, from 0 (all cash) to 1 (all in). It must already be lagged;
    build it with :func:`execution_targets` on the full history, then pass the
    slice for the period being tested.

    Most rules only use 0 and 1. A rule that scales in or out uses steps between:
    when the target rises from a to b, the engine spends (b - a) / (1 - a) of the
    cash left; when it falls from a to b, it sells (a - b) / a of the shares held.
    So 0 -> 1 spends all the cash and 1 -> 0 sells everything, and twelve equal
    steps from 0 to 1 buy twelve equal slices. A trade in the trade list runs from
    the first buy to the sale that empties the position; ``orders`` lists every fill.
    """
    if initial_capital <= 0:
        raise ValueError("Initial capital must be positive.")
    if len(prices) < 2:
        raise ValueError("Need at least two bars to backtest.")

    dates = prices.index
    opens = prices["Open"].to_numpy(dtype=float)
    closes = prices["Close"].to_numpy(dtype=float)
    target = np.clip(exec_target.reindex(dates).fillna(0.0).to_numpy(dtype=float), 0.0, 1.0)

    commission_rate = costs.commission_bps * BPS
    slip = costs.slippage_bps * BPS
    fee = costs.fixed_fee

    n = len(dates)
    equity = np.empty(n)
    in_market = np.zeros(n)
    cash = float(initial_capital)
    shares = 0.0
    level = 0.0  # the target the position was last sized to
    trades: list[dict] = []
    orders: list[dict] = []
    trip: dict | None = None  # the round trip in progress

    def buy(i: int, spend: float, reason: str) -> None:
        nonlocal cash, shares, trip
        fill = opens[i] * (1 + slip)
        notional = (spend - fee) / (1 + commission_rate)
        commission = notional * commission_rate + fee
        bought = notional / fill
        outlay = notional + commission
        cash = max(cash - outlay, 0.0)
        shares += bought
        if trip is None:
            trip = {"index": i, "bought": 0.0, "cost_ref": 0.0, "cost_fill": 0.0, "outlay": 0.0,
                    "sold": 0.0, "proceeds_ref": 0.0, "proceeds_fill": 0.0, "commission": 0.0, "slippage": 0.0}
        slippage_cost = bought * opens[i] * slip
        trip["bought"] += bought
        trip["cost_ref"] += bought * opens[i]
        trip["cost_fill"] += bought * fill
        trip["outlay"] += outlay
        trip["commission"] += commission
        trip["slippage"] += slippage_cost
        orders.append({"date": dates[i], "side": "Buy", "shares": bought, "ref_price": opens[i], "price": fill,
                       "value": notional, "costs": commission + slippage_cost, "reason": reason})

    def sell(i: int, qty: float, ref_price: float, reason: str) -> None:
        nonlocal cash, shares, trip
        fill = ref_price * (1 - slip)
        proceeds = qty * fill
        commission = proceeds * commission_rate + fee
        slippage_cost = qty * ref_price * slip
        cash += proceeds - commission
        shares -= qty
        trip["sold"] += qty
        trip["proceeds_ref"] += qty * ref_price
        trip["proceeds_fill"] += proceeds
        trip["commission"] += commission
        trip["slippage"] += slippage_cost
        orders.append({"date": dates[i], "side": "Sell", "shares": qty, "ref_price": ref_price, "price": fill,
                       "value": proceeds, "costs": commission + slippage_cost, "reason": reason})
        if shares <= 1e-12:
            shares = 0.0
            close_trip(i, reason)

    def close_trip(i: int, reason: str) -> None:
        nonlocal trip
        gross = trip["proceeds_ref"] - trip["cost_ref"]
        net = gross - trip["commission"] - trip["slippage"]
        trades.append(
            {
                "entry_date": dates[trip["index"]],
                "entry_open": trip["cost_ref"] / trip["bought"],
                "entry_price": trip["cost_fill"] / trip["bought"],
                "exit_date": dates[i],
                "exit_ref": trip["proceeds_ref"] / trip["sold"],
                "exit_price": trip["proceeds_fill"] / trip["sold"],
                "shares": trip["bought"],
                "commission": trip["commission"],
                "slippage": trip["slippage"],
                "costs": trip["commission"] + trip["slippage"],
                "gross_pnl": gross,
                "net_pnl": net,
                "return_pct": net / trip["outlay"],
                "days_held": i - trip["index"],
                "exit_reason": reason,
            }
        )
        trip = None

    for i in range(n):
        want = target[i]
        if want <= 1e-9 and shares > 0.0:
            sell(i, shares, opens[i], "Signal")
            level = 0.0
        elif want > level + 1e-9:
            spend = cash if want >= 1.0 - 1e-9 else cash * (want - level) / (1.0 - level)
            if spend > fee and cash > fee:
                buy(i, spend, "Signal")
            level = want
        elif want < level - 1e-9:
            if shares > 0.0:
                sell(i, shares * (level - want) / level, opens[i], "Signal")
            level = want

        if i == n - 1 and shares > 0.0:
            sell(i, shares, closes[i], "End of period")

        in_market[i] = 1.0 if shares > 0.0 else 0.0
        equity[i] = cash + shares * closes[i]

    # A position sold at the final close still counts as held that day.
    if trades and trades[-1]["exit_reason"] == "End of period":
        in_market[-1] = 1.0

    return BacktestResult(
        equity=pd.Series(equity, index=dates, name="equity"),
        in_market=pd.Series(in_market, index=dates, name="in_market"),
        trades=pd.DataFrame(trades, columns=TRADE_COLUMNS),
        initial_capital=float(initial_capital),
        costs=costs,
        orders=pd.DataFrame(orders, columns=ORDER_COLUMNS),
    )


def buy_and_hold(prices: pd.DataFrame, initial_capital: float, costs: CostModel) -> BacktestResult:
    """Benchmark: buy at the first open, sell at the last close, same cost model."""
    always_long = pd.Series(1.0, index=prices.index)
    return run_backtest(prices, always_long, initial_capital, costs)


def sip_targets(index: pd.DatetimeIndex) -> pd.Series:
    """A monthly SIP schedule: the share of the money invested after each month's buy.

    The money is split evenly over the calendar months in the range and one slice
    is bought at the open of each month's first trading day, starting on day one.
    """
    months = index.to_period("M")
    count = len(months.unique())
    month_no = pd.Series(pd.factorize(months)[0], index=index)
    return (month_no + 1) / count


def monthly_sip(prices: pd.DataFrame, initial_capital: float, costs: CostModel) -> BacktestResult:
    """Benchmark: invest the same amount at the start of every month, then hold to the last close."""
    return run_backtest(prices, sip_targets(prices.index), initial_capital, costs)
