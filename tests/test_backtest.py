"""Backtest engine: hand-computed fills and costs, next-open execution, no look-ahead."""

import numpy as np
import pandas as pd
import pytest

from quantlab.backtest import CostModel, buy_and_hold, execution_targets, monthly_sip, run_backtest
from quantlab.pipeline import first_signal_date, run_strategy, yearly_returns
from quantlab.strategies import DipLadder, MACrossover, Momentum, RSIMeanReversion


def make_prices(opens, closes):
    idx = pd.bdate_range("2024-01-01", periods=len(opens))
    return pd.DataFrame({"Open": opens, "High": closes, "Low": opens, "Close": closes, "Volume": 1.0}, index=idx)


def random_walk(n=1500, seed=0):
    rng = np.random.default_rng(seed)
    close = 100 * np.exp(np.cumsum(rng.normal(0.0004, 0.02, n)))
    open_ = close * np.exp(rng.normal(0, 0.005, n))
    return make_prices(open_, close)


def test_single_trade_matches_hand_calculation():
    prices = make_prices([10, 11, 12, 13, 14], [10.5, 11.5, 12.5, 13.5, 14.5])
    raw_target = pd.DataFrame({"target": [1.0, 1.0, 0.0, 0.0, 0.0]}, index=prices.index)
    exec_target = execution_targets(raw_target)  # [0, 1, 1, 0, 0]
    costs = CostModel(commission_bps=10, fixed_fee=1.0, slippage_bps=20)

    res = run_backtest(prices, exec_target, 1_000.0, costs)

    # Entry at the open of bar 1 (the day after the first signal), not bar 0
    buy_fill = 11 * 1.002
    notional = (1_000 - 1) / 1.001
    entry_commission = notional * 0.001 + 1
    shares = notional / buy_fill
    # Exit at the open of bar 3 (the day after the target went to 0 on bar 2)
    sell_fill = 13 * 0.998
    proceeds = shares * sell_fill
    exit_commission = proceeds * 0.001 + 1
    final_cash = proceeds - exit_commission

    assert len(res.trades) == 1
    tr = res.trades.iloc[0]
    assert tr["entry_date"] == prices.index[1]
    assert tr["exit_date"] == prices.index[3]
    assert tr["entry_price"] == pytest.approx(buy_fill)
    assert tr["exit_price"] == pytest.approx(sell_fill)
    assert tr["shares"] == pytest.approx(shares)
    assert tr["commission"] == pytest.approx(entry_commission + exit_commission)
    assert tr["slippage"] == pytest.approx(shares * 11 * 0.002 + shares * 13 * 0.002)
    assert tr["gross_pnl"] == pytest.approx(shares * (13 - 11))
    assert tr["net_pnl"] == pytest.approx(final_cash - 1_000)
    assert tr["net_pnl"] == pytest.approx(tr["gross_pnl"] - tr["costs"])
    assert tr["exit_reason"] == "Signal"

    # Mark-to-market equity: cash before entry, shares x close while held, cash after exit
    assert res.equity.iloc[0] == pytest.approx(1_000)
    assert res.equity.iloc[1] == pytest.approx(shares * 11.5)
    assert res.equity.iloc[2] == pytest.approx(shares * 12.5)
    assert res.equity.iloc[3] == pytest.approx(final_cash)
    assert res.equity.iloc[4] == pytest.approx(final_cash)


def test_open_position_is_closed_at_last_close_with_costs():
    prices = make_prices([10, 11, 12], [10.5, 11.5, 12.5])
    exec_target = pd.Series([0.0, 1.0, 1.0], index=prices.index)
    costs = CostModel(commission_bps=10, fixed_fee=0, slippage_bps=10)
    res = run_backtest(prices, exec_target, 1_000.0, costs)
    tr = res.trades.iloc[-1]
    assert tr["exit_reason"] == "End of period"
    assert tr["exit_date"] == prices.index[-1]
    assert tr["exit_price"] == pytest.approx(12.5 * 0.999)
    assert res.equity.iloc[-1] == pytest.approx(tr["shares"] * 12.5 * 0.999 * (1 - 0.001))
    assert res.in_market.iloc[-1] == 1.0


def test_buy_and_hold_without_costs_tracks_price():
    prices = random_walk(300)
    res = buy_and_hold(prices, 10_000.0, CostModel(0, 0, 0))
    expected = 10_000 * prices["Close"] / prices["Open"].iloc[0]
    assert np.allclose(res.equity.to_numpy(), expected.to_numpy())
    assert len(res.trades) == 1


def test_costs_always_reduce_results():
    prices = random_walk(800, seed=3)
    target = execution_targets(MACrossover(10, 40).compute(prices))
    free = run_backtest(prices, target, 10_000, CostModel(0, 0, 0))
    costly = run_backtest(prices, target, 10_000, CostModel(10, 1, 10))
    assert len(free.trades) == len(costly.trades) > 0
    assert costly.equity.iloc[-1] < free.equity.iloc[-1]
    assert (costly.trades["costs"] > 0).all()


def test_signal_on_day_t_fills_at_open_of_t_plus_1():
    prices = random_walk(20)
    raw = pd.DataFrame({"target": 0.0}, index=prices.index)
    raw.iloc[5:8, 0] = 1.0  # long signal at the closes of days 5, 6, 7
    res = run_backtest(prices, execution_targets(raw), 1_000, CostModel(0, 0, 0))
    tr = res.trades.iloc[0]
    assert tr["entry_date"] == prices.index[6]
    assert tr["entry_price"] == pytest.approx(prices["Open"].iloc[6])
    assert tr["exit_date"] == prices.index[9]
    assert tr["exit_price"] == pytest.approx(prices["Open"].iloc[9])


@pytest.mark.parametrize("strategy", [MACrossover(20, 60), RSIMeanReversion(14, 35, 60), Momentum(40, 0.02, 0.0)])
def test_signals_never_use_future_prices(strategy):
    """Changing prices after day k must not change any signal on or before day k."""
    prices = random_walk(1000, seed=7)
    k = 700
    altered = prices.copy()
    altered.iloc[k + 1 :, :4] *= 1.5  # a big shock that only happens after day k
    a = strategy.compute(prices)["target"].iloc[: k + 1]
    b = strategy.compute(altered)["target"].iloc[: k + 1]
    pd.testing.assert_series_equal(a, b)


def test_range_and_fresh_data_parts_start_from_cash():
    prices = random_walk(1500, seed=11)
    start, end = prices.index[400], prices.index[1300]
    run = run_strategy(prices, Momentum(30, 0.0, 0.0), start, end, 5_000, CostModel(5, 0, 5))
    window = prices.loc[start:end]
    assert run.result.strategy.equity.index.equals(window.index)
    first, last = run.first_part, run.last_part
    assert len(first.prices) == int(len(window) * 0.7) and len(first.prices) + len(last.prices) == len(window)
    assert first.end < last.start
    for part in (run.result, first, last):
        assert part.strategy.initial_capital == 5_000
        trades = part.strategy.trades
        if len(trades):
            assert trades["entry_date"].min() >= part.start
            assert trades["exit_date"].max() <= part.end


def test_signals_use_history_before_the_range():
    """A 200-day average is ready on day one of a range that starts after 200 days of data."""
    prices = random_walk(1500, seed=4)
    strategy = MACrossover(50, 200)
    run = run_strategy(prices, strategy, prices.index[600], prices.index[-1], 10_000, CostModel())
    assert run.ready_date == prices.index[199]
    assert not run.waited and not run.never_ready
    early = run_strategy(prices, strategy, prices.index[0], prices.index[-1], 10_000, CostModel())
    assert early.waited
    assert first_signal_date(strategy.compute(prices.iloc[:150])) is None


def test_yearly_returns_chain_to_total_return():
    prices = random_walk(1500, seed=9)
    run = run_strategy(prices, Momentum(30, 0.0, 0.0), prices.index[100], prices.index[-1], 10_000, CostModel(5, 0, 5))
    years = yearly_returns(run.result)
    assert years["year"].is_monotonic_increasing and years["partial"].iloc[0]
    for col, metrics in (("strategy", run.result.strategy_metrics), ("bench", run.result.bench_metrics)):
        assert (1 + years[col]).prod() - 1 == pytest.approx(metrics.total_return)


def test_rejects_bad_inputs():
    prices = random_walk(10)
    with pytest.raises(ValueError):
        run_backtest(prices, pd.Series(1.0, index=prices.index), 0, CostModel())
    with pytest.raises(ValueError):
        CostModel(commission_bps=-1)
    with pytest.raises(ValueError):
        MACrossover(50, 20).compute(prices)
    with pytest.raises(ValueError):
        RSIMeanReversion(14, 70, 30).compute(prices)


def test_scaled_targets_buy_and_sell_in_parts():
    prices = make_prices([100.0] * 6, [100.0] * 6)
    target = pd.Series([0.5, 0.5, 1.0, 1.0, 0.25, 0.25], index=prices.index)
    res = run_backtest(prices, target, 1000.0, CostModel(0, 0, 0))
    orders = res.orders
    assert orders["side"].tolist() == ["Buy", "Buy", "Sell", "Sell"]
    assert orders["value"].iloc[:2].tolist() == pytest.approx([500.0, 500.0])  # half, then the rest of the cash
    assert orders["shares"].iloc[2] == pytest.approx(7.5)  # 1.0 -> 0.25 sells three quarters of 10 shares
    assert len(res.trades) == 1 and res.trades["exit_reason"].iloc[0] == "End of period"
    assert res.equity.iloc[-1] == pytest.approx(1000.0)


def test_zero_one_targets_trade_as_before():
    prices = make_prices([100.0, 101.0, 102.0, 99.0, 103.0, 104.0], [100.5, 101.5, 101.0, 100.0, 103.5, 104.0])
    target = pd.Series([0, 1, 1, 0, 1, 1], index=prices.index, dtype=float)
    res = run_backtest(prices, target, 1000.0, CostModel(5, 1, 5))
    assert len(res.orders) == 4 and len(res.trades) == 2
    assert res.trades["costs"].sum() == pytest.approx(res.orders["costs"].sum())


def test_monthly_sip_buys_equal_slices_each_month():
    idx = pd.bdate_range("2024-01-15", "2024-06-28")
    closes = np.linspace(100, 150, len(idx))
    prices = pd.DataFrame({"Open": closes, "High": closes, "Low": closes, "Close": closes}, index=idx)
    res = monthly_sip(prices, 6000.0, CostModel(0, 0, 0))
    buys = res.orders[res.orders["side"] == "Buy"]
    assert len(buys) == 6 and buys["value"].tolist() == pytest.approx([1000.0] * 6)
    assert buys["date"].dt.month.tolist() == [1, 2, 3, 4, 5, 6]
    assert buys["date"].iloc[0] == idx[0]  # the first slice goes in on day one
    expected = sum(1000.0 / closes[idx.get_loc(d)] for d in buys["date"]) * closes[-1]
    assert res.equity.iloc[-1] == pytest.approx(expected)


def test_ladder_range_starts_half_invested_on_day_one():
    full = random_walk()
    start, end = full.index[400], full.index[-1]
    run = run_strategy(full, DipLadder(), start, end, 10_000.0, CostModel(0, 0, 0))
    first = run.result.strategy.orders.iloc[0]
    assert first["date"] == start and first["value"] == pytest.approx(5_000.0)
    assert run.result.sip_metrics.final_equity > 0
