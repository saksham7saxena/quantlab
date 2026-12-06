"""The trading rules: hand-checked rules, no look-ahead, and the beginner guide covers each one."""

import numpy as np
import pandas as pd
import pytest

from quantlab import indicators as ind
from quantlab.guide import PARAM_HELP, STRATEGY_GUIDE
from quantlab.strategies import (
    STRATEGIES,
    ADXTrend,
    BollingerBounce,
    Breakout,
    DipLadder,
    MACDCrossover,
    MACrossover,
    Momentum,
    MonthlyTrend,
    PriceVsAverage,
    RSIMeanReversion,
    SellInMay,
    ShortPullback,
    StochasticBounce,
    Supertrend,
    TripleAverage,
    TurnOfMonth,
    VolatilityTarget,
    YearHigh,
    is_scaled,
)


def prices_from_closes(closes):
    closes = np.asarray(closes, dtype=float)
    idx = pd.bdate_range("2024-01-01", periods=len(closes))
    return pd.DataFrame({"Open": closes, "High": closes, "Low": closes, "Close": closes, "Volume": 1.0}, index=idx)


def random_walk(n=1000, seed=7):
    rng = np.random.default_rng(seed)
    close = 100 * np.exp(np.cumsum(rng.normal(0.0004, 0.02, n)))
    noise = np.exp(np.abs(rng.normal(0, 0.006, (2, n))))
    return pd.DataFrame(
        {"Open": close / noise[0], "High": close * noise[1], "Low": close / noise[1] / noise[0],
         "Close": close, "Volume": 1.0},
        index=pd.bdate_range("2020-01-01", periods=n),
    )


ALL = [
    PriceVsAverage(50),
    MACrossover(20, 60),
    MACrossover(10, 40, "EMA"),
    MACDCrossover(12, 26, 9),
    Breakout(20, 10),
    Momentum(40, 0.02, 0.0),
    RSIMeanReversion(14, 35, 60),
    BollingerBounce(20, 2.0),
    TripleAverage(10, 30, 90),
    MonthlyTrend(6),
    YearHigh(120, 30),
    ADXTrend(14, 20),
    Supertrend(10, 3.0),
    ShortPullback(10, 100, 5),
    StochasticBounce(14, 20, 80),
    DipLadder(dip1=0.08, dip2=0.15, rally1=0.10, rally2=0.20),
    VolatilityTarget(0.15, 63),
    TurnOfMonth(1, 3),
    SellInMay(),
]


@pytest.mark.parametrize("strategy", ALL, ids=lambda s: s.key)
def test_no_strategy_uses_future_prices(strategy):
    """A shock after day k must not change any position on or before day k."""
    prices = random_walk()
    k = 700
    altered = prices.copy()
    altered.iloc[k + 1 :, :4] *= 1.5
    a = strategy.compute(prices)["target"].iloc[: k + 1]
    b = strategy.compute(altered)["target"].iloc[: k + 1]
    pd.testing.assert_series_equal(a, b)


@pytest.mark.parametrize("strategy", ALL, ids=lambda s: s.key)
def test_targets_are_long_or_cash_and_trade(strategy):
    target = strategy.compute(random_walk())["target"]
    if is_scaled(strategy):
        assert target.between(0.0, 1.0).all()
    else:
        assert set(target.unique()) <= {0.0, 1.0}
    assert target.diff().abs().sum() > 0, "expected at least one trade on a 1,000-day random walk"


def test_price_vs_average_holds_only_above_the_average():
    prices = random_walk()
    out = PriceVsAverage(50).compute(prices)
    avg = prices["Close"].rolling(50).mean()
    expected = ((prices["Close"] > avg) & avg.notna()).astype(float)
    pd.testing.assert_series_equal(out["target"], expected, check_names=False)
    assert out["target"].iloc[:49].eq(0).all()


def test_breakout_uses_the_previous_days_only():
    # High = Low = Close, so a channel that included today could never be broken.
    closes = [10, 11, 10, 10, 12, 12, 11, 9, 9, 9]
    out = Breakout(entry=3, exit=2).compute(prices_from_closes(closes))
    assert out["high"].iloc[4] == 11  # max of days 1-3, not day 4's own 12
    assert out["low"].iloc[6] == 12  # min of days 4-5
    assert out["target"].tolist() == [0, 0, 0, 0, 1, 1, 0, 0, 0, 0]


def test_bollinger_bands_by_hand():
    lower, mid, upper = ind.bollinger(pd.Series([1.0, 2.0, 3.0]), window=3, width=2.0)
    sd = np.sqrt(2 / 3)  # population standard deviation of 1, 2, 3
    assert mid.iloc[2] == pytest.approx(2.0)
    assert upper.iloc[2] == pytest.approx(2 + 2 * sd)
    assert lower.iloc[2] == pytest.approx(2 - 2 * sd)


def test_bollinger_buys_below_lower_band_and_sells_above_middle():
    prices = random_walk(seed=3)
    out = BollingerBounce(20, 2.0).compute(prices)
    close, target = prices["Close"], out["target"]
    change = target.diff()
    buys, sells = change[change == 1].index, change[change == -1].index
    assert len(buys) and len(sells)
    assert (close[buys] < out["lower"][buys]).all()
    assert (close[sells] > out["mid"][sells]).all()
    # While holding, the price never closed above the middle band before the sell day.
    held = target.eq(1) & change.ne(1)
    assert not (close[held] > out["mid"][held]).any()


def test_macd_matches_its_definition():
    close = random_walk()["Close"]
    out = MACDCrossover(12, 26, 9).compute(random_walk())
    line = close.ewm(span=12, adjust=False, min_periods=12).mean() - close.ewm(span=26, adjust=False, min_periods=26).mean()
    sig = line.ewm(span=9, adjust=False, min_periods=9).mean()
    pd.testing.assert_series_equal(out["macd"], line, check_names=False)
    ready = line.notna() & sig.notna()
    expected = ((line > sig) & ready).astype(float)
    pd.testing.assert_series_equal(out["target"], expected, check_names=False)


@pytest.mark.parametrize("bad", [
    lambda: PriceVsAverage(1),
    lambda: MACDCrossover(26, 12, 9),
    lambda: Breakout(1, 20),
    lambda: BollingerBounce(20, 0),
])
def test_rejects_bad_settings(bad):
    with pytest.raises(ValueError):
        bad().validate()


def test_every_strategy_has_beginner_text_and_a_plot():
    assert list(STRATEGIES) == [
        "trend", "ma", "triple", "monthly", "macd", "breakout", "high52", "momentum", "adx", "supertrend",
        "rsi", "rsi2", "bollinger", "stoch", "ladder", "voltarget", "tom", "halloween",
    ]
    for key, cls in STRATEGIES.items():
        s = cls()
        s.validate()
        assert set(STRATEGY_GUIDE[key]) == {"idea", "good", "bad"}
        assert s.rule() and s.summary and s.label
        cols = s.compute(random_walk()).columns
        spec = s.plot_spec()
        for col, _ in spec["overlays"] + (spec["lower"]["lines"] if spec["lower"] else []):
            assert col in cols
        for p in cls.params:  # every setting is a real field with help text
            assert hasattr(s, p.name)
            assert PARAM_HELP.get(f"{key}_{p.name}"), f"{key}_{p.name} has no help text"
    assert all(PARAM_HELP.values())


def test_dip_ladder_steps_by_hand():
    # 30 flat days at 100, then -16% (first dip), -26% (deeper dip), then +26% and +36% off the low.
    closes = [100.0] * 30 + [84.0, 84.0, 74.0, 74.0, 93.0, 93.0, 100.5, 100.5]
    out = DipLadder().compute(prices_from_closes(closes))
    levels = out["target"].iloc[29:].round(4).tolist()
    assert levels == [0.5, 0.6, 0.6, 0.85, 0.85, 0.765, 0.765, 0.612, 0.612]


def test_dip_ladder_starts_on_the_range_and_fires_each_step_once():
    closes = [100.0] * 30 + [84.0, 90.0, 84.0, 90.0, 84.0]  # the price crosses -15% three times
    prices = prices_from_closes(closes)
    out = DipLadder().compute(prices, start=prices.index[10])
    assert out["target"].iloc[:9].eq(0).all()  # nothing before the day the first trade is decided
    assert out["target"].iloc[9] == 0.5
    assert out["target"].iloc[-1] == pytest.approx(0.6)  # one buy; no sale came in between to re-arm it


def test_turn_of_month_holds_around_the_month_end():
    idx = pd.bdate_range("2024-01-01", "2024-03-29")
    prices = pd.DataFrame({c: 100.0 for c in ("Open", "High", "Low", "Close")}, index=idx)
    held = TurnOfMonth(1, 3).compute(prices)["target"].shift(1).fillna(0)  # the days actually held
    days = held[held == 1].index.strftime("%m-%d").tolist()
    assert days == ["01-02", "01-03", "01-31", "02-01", "02-02", "02-05", "02-29", "03-01", "03-04", "03-05", "03-29"]


def test_sell_in_may_holds_november_to_april():
    idx = pd.bdate_range("2023-01-02", "2024-12-31")
    prices = pd.DataFrame({c: 100.0 for c in ("Open", "High", "Low", "Close")}, index=idx)
    held = SellInMay().compute(prices)["target"].shift(1).fillna(1)
    months = pd.Series(held.to_numpy(), index=idx).groupby(idx.month).mean()
    assert months.loc[[11, 12, 1, 2, 3, 4]].eq(1).all()
    assert months.loc[[5, 6, 7, 8, 9, 10]].eq(0).all()


def test_monthly_trend_only_changes_on_month_ends():
    prices = random_walk(seed=11)
    target = MonthlyTrend(10).compute(prices)["target"]
    changes = target.index[target.diff().fillna(0) != 0]
    month_ends = ind.month_end(prices.index)
    assert len(changes) and month_ends[changes].all()


def test_supertrend_follows_a_clean_trend():
    up = prices_from_closes(np.linspace(100, 200, 120))
    down = prices_from_closes(np.linspace(200, 100, 120))
    assert Supertrend(10, 3.0).compute(up)["target"].iloc[20:].eq(1).all()
    assert Supertrend(10, 3.0).compute(down)["target"].iloc[20:].eq(0).all()


def test_adx_sees_buyers_in_a_rising_market():
    closes = np.linspace(100, 160, 120)
    prices = prices_from_closes(closes)
    prices["High"], prices["Low"] = closes * 1.01, closes * 0.99
    out = ADXTrend(14, 25).compute(prices)
    assert (out["plus"].iloc[40:] > out["minus"].iloc[40:]).all()
    assert out["adx"].iloc[-1] > 25 and out["target"].iloc[-1] == 1


def test_volatility_target_owns_less_of_a_wilder_stock():
    calm, wild = random_walk(seed=5), random_walk(seed=5)
    wild["Close"] = 100 * (calm["Close"] / 100) ** 3  # same path, three times the swings
    a = VolatilityTarget(0.15).compute(calm)["target"].iloc[100:].mean()
    b = VolatilityTarget(0.15).compute(wild)["target"].iloc[100:].mean()
    assert b < a
