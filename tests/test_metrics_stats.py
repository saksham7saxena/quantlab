"""Metrics, indicators and statistical tests against known answers."""

import math

import numpy as np
import pandas as pd
import pytest

from quantlab import indicators as ind
from quantlab import stats
from quantlab.backtest import BacktestResult, CostModel
from quantlab import data
from quantlab.data import DataError, clean_prices, normalize_ticker, split_chronological
from quantlab.metrics import compute_metrics, drawdown, sharpe_ratio


def result_from_equity(values, start="2020-01-01", freq="B", capital=None, trades=None):
    idx = pd.date_range(start, periods=len(values), freq=freq)
    eq = pd.Series(values, index=idx, dtype=float)
    if trades is None:
        trades = pd.DataFrame({"net_pnl": [], "return_pct": [], "costs": []})
    return BacktestResult(
        equity=eq,
        in_market=pd.Series(1.0, index=idx),
        trades=trades,
        initial_capital=capital if capital is not None else values[0],
        costs=CostModel(),
    )


# ---------------------------------------------------------------- metrics


def test_max_drawdown_from_peak():
    eq = pd.Series([100, 120, 90, 130, 65], index=pd.date_range("2020", periods=5))
    dd = drawdown(eq, 100)
    assert dd.min() == pytest.approx(65 / 130 - 1)
    assert dd.iloc[2] == pytest.approx(90 / 120 - 1)


def test_starting_capital_counts_as_a_peak():
    eq = pd.Series([90, 95, 100], index=pd.date_range("2020", periods=3))
    assert drawdown(eq, 100).min() == pytest.approx(-0.10)


def test_cagr_and_total_return():
    # Exactly two years apart, equity doubles: CAGR = sqrt(2) - 1
    idx = pd.to_datetime(["2020-01-01", "2022-01-01"])
    res = BacktestResult(
        equity=pd.Series([100.0, 200.0], index=idx),
        in_market=pd.Series([1.0, 1.0], index=idx),
        trades=pd.DataFrame({"net_pnl": [], "return_pct": [], "costs": []}),
        initial_capital=100.0,
    )
    m = compute_metrics(res)
    assert m.total_return == pytest.approx(1.0)
    years = (idx[1] - idx[0]).days / 365.25
    assert m.cagr == pytest.approx(2 ** (1 / years) - 1)


def test_sharpe_matches_formula():
    rng = np.random.default_rng(1)
    r = pd.Series(rng.normal(0.001, 0.01, 500))
    expected = r.mean() / r.std(ddof=1) * math.sqrt(252)
    assert sharpe_ratio(r) == pytest.approx(expected)
    rf = 0.03
    rf_daily = (1 + rf) ** (1 / 252) - 1
    assert sharpe_ratio(r, rf) == pytest.approx((r - rf_daily).mean() / (r - rf_daily).std(ddof=1) * math.sqrt(252))


def test_sharpe_undefined_without_variation():
    assert math.isnan(sharpe_ratio(pd.Series([0.0] * 50)))


def test_win_rate_and_trade_counts():
    trades = pd.DataFrame({"net_pnl": [50.0, -20.0, 10.0, -5.0], "return_pct": [0.05, -0.02, 0.01, -0.005],
                           "costs": [1.0, 1.0, 1.0, 1.0]})
    m = compute_metrics(result_from_equity([100, 101, 102], trades=trades))
    assert m.trades == 4
    assert m.win_rate == pytest.approx(0.5)
    assert m.profit_factor == pytest.approx(60 / 25)
    assert m.total_costs == pytest.approx(4.0)


# ---------------------------------------------------------------- indicators


def test_rsi_bounds_and_extremes():
    up = pd.Series(np.arange(1, 60, dtype=float))
    assert ind.rsi(up, 14).dropna().eq(100).all()
    down = pd.Series(np.arange(60, 1, -1, dtype=float))
    assert ind.rsi(down, 14).dropna().eq(0).all()
    rng = np.random.default_rng(0)
    noisy = pd.Series(100 + np.cumsum(rng.normal(0, 1, 400)))
    r = ind.rsi(noisy, 14).dropna()
    assert ((r >= 0) & (r <= 100)).all()
    assert ind.rsi(noisy, 14).iloc[:14].isna().all()


def test_rsi_matches_wilder_reference():
    # The standard worked example for Wilder's 14-day RSI and its published values
    closes = pd.Series([44.3389, 44.0902, 44.1497, 43.6124, 44.3278, 44.8264, 45.0955, 45.4245,
                        45.8433, 46.0826, 45.8931, 46.0328, 45.6140, 46.2820, 46.2820, 46.0028,
                        46.0328, 46.4116, 46.2222, 45.6439])
    expected = [70.53, 66.32, 66.55, 69.41, 66.36, 57.97]
    assert ind.rsi(closes, 14).iloc[14:].round(2).tolist() == expected


# ---------------------------------------------------------------- stats


def test_autocorrelation_recovers_ar1_coefficient():
    rng = np.random.default_rng(5)
    n, phi = 20_000, 0.4
    x = np.zeros(n)
    eps = rng.normal(size=n)
    for i in range(1, n):
        x[i] = phi * x[i - 1] + eps[i]
    res = stats.autocorrelation(pd.Series(x), max_lag=5)
    assert res.acf[0] == pytest.approx(phi, abs=0.03)
    assert res.acf[1] == pytest.approx(phi**2, abs=0.03)
    assert res.ljung_box_p < 0.001


def test_variance_ratio_random_walk_and_trend():
    rng = np.random.default_rng(9)
    rw = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.01, 5000))))
    vr = stats.variance_ratio(rw, (2, 5, 10))
    assert np.allclose(vr["vr"], 1, atol=0.1)

    # Positively autocorrelated returns should give VR > 1 and a significant z
    n, phi = 5000, 0.3
    r = np.zeros(n)
    e = rng.normal(0, 0.01, n)
    for i in range(1, n):
        r[i] = phi * r[i - 1] + e[i]
    trend = pd.Series(100 * np.exp(np.cumsum(r)))
    vr2 = stats.variance_ratio(trend, (2, 5))
    assert (vr2["vr"] > 1.2).all()
    assert (vr2["p_value"] < 0.01).all()
    assert vr2["vr"].iloc[0] == pytest.approx(1 + phi, abs=0.05)  # VR(2) is about 1 + lag-1 autocorrelation


def test_down_streak_counts_by_hand():
    r = pd.Series([0.01, -0.01, -0.02, 0.03, -0.01, -0.01, -0.01, 0.02, 0.01],
                  index=pd.date_range("2024-01-01", periods=9))
    table, base = stats.down_streak_table(r, max_streak=3)
    # Days with a next day: indexes 0-7. Next-day ups at 2 (->3), 6 (->7), 7 (->8): 3 of 8.
    assert base == pytest.approx(3 / 8)
    row1 = table.set_index("streak").loc[1]
    # Down days with a next day: 1, 2, 4, 5, 6. Up next: 2 and 6.
    assert row1["n"] == 5 and row1["up"] == 2
    row2 = table.set_index("streak").loc[2]
    # Streak >= 2: days 2, 5, 6. Up next: 2 and 6.
    assert row2["n"] == 3 and row2["up"] == 2
    row3 = table.set_index("streak").loc[3]
    assert row3["n"] == 1 and row3["up"] == 1


def test_distribution_stats_on_known_sample():
    r = pd.Series([0.01, -0.02, 0.03, 0.0, 0.02], index=pd.date_range("2024", periods=5))
    d = stats.distribution_stats(r)
    assert d.mean == pytest.approx(0.008)
    assert d.pct_positive == pytest.approx(0.6)
    assert d.worst == pytest.approx(-0.02) and d.best == pytest.approx(0.03)


# ---------------------------------------------------------------- data


def flat_prices(n, start="2015-01-01"):
    idx = pd.bdate_range(start, periods=n)
    return pd.DataFrame({"Open": 1.0, "High": 1.0, "Low": 1.0, "Close": 1.0, "Volume": 1.0}, index=idx)


def test_split_is_chronological_70_30():
    first, last = split_chronological(flat_prices(1000))
    assert len(first) == 700 and len(last) == 300
    assert first.index[-1] < last.index[0]
    assert first.index.intersection(last.index).empty


def test_range_options_follow_available_history():
    eleven_years = flat_prices(2870, "2015-12-01")
    assert data.range_options(eleven_years) == ["1Y", "3Y", "5Y", "10Y", "Custom"]
    four_years = flat_prices(1040, "2022-12-01")
    assert data.range_options(four_years) == ["1Y", "3Y", "Max", "Custom"]
    half_year = flat_prices(150, "2026-05-01")
    assert data.range_options(half_year) == ["Max", "Custom"]
    assert data.default_range(data.range_options(eleven_years)) == "5Y"
    assert data.default_range(data.range_options(half_year)) == "Max"


def test_preset_bounds_and_slice():
    prices = flat_prices(2870, "2015-12-01")
    start, end = data.preset_bounds(prices, "5Y")
    assert end == prices.index[-1]
    assert start == end - pd.DateOffset(years=5)
    window = data.slice_range(prices, start, end)
    assert window.index[0] >= start and window.index[-1] == end
    with pytest.raises(DataError):
        data.slice_range(prices, prices.index[0], prices.index[30])  # too short to test


def test_listing_from_metadata():
    meta = {"longName": "Vanguard S&P 500 ETF", "instrumentType": "ETF", "fullExchangeName": "NYSEArca"}
    listing = data.listing_from_metadata("VOO", meta)
    assert (listing.name, listing.kind, listing.exchange) == ("Vanguard S&P 500 ETF", "ETF", "NYSE Arca")
    assert data.listing_from_metadata("XYZ", {}).name == "XYZ"


def test_clean_prices_strips_timezone_and_duplicates():
    idx = pd.date_range("2020-01-01", periods=600, freq="B", tz="America/New_York")
    df = pd.DataFrame({"Open": 1.0, "High": 1.0, "Low": 1.0, "Close": 1.0, "Volume": 1.0}, index=idx)
    df = pd.concat([df, df.iloc[[-1]]])
    out = clean_prices(df, "TEST")
    assert out.index.tz is None
    assert out.index.is_unique and out.index.is_monotonic_increasing
    assert out.index[0] == pd.Timestamp("2020-01-01")


def test_ticker_validation():
    assert normalize_ticker(" nvda ") == "NVDA"
    assert normalize_ticker("brk-b") == "BRK-B"
    assert normalize_ticker("^gspc") == "^GSPC"
    for bad in ("", "NV DA", "<script>", "A" * 30):
        with pytest.raises(DataError):
            normalize_ticker(bad)


def test_ticker_picker_resolves_names_and_symbols():
    from quantlab import tickers

    assert tickers.resolve("amazon") == "AMZN"
    assert tickers.resolve(" pltr ") == "PLTR"
    assert tickers.resolve(tickers.label("VOO")) == "VOO"
    assert tickers.resolve("memory") == "DRAM"
    assert tickers.resolve("berkshire") == "BRK-B"
    assert tickers.resolve("shop") == "SHOP"
    assert tickers.resolve("zzzz") == "ZZZZ"  # not listed: passed through as typed
    assert tickers.label("VOO") == "Vanguard S&P 500 (VOO)"
    assert {"VOO", "META", "AMZN", "UBER", "SCHD", "DRAM", "VXUS"} <= set(tickers.OPTIONS)
    assert len(tickers.STOCKS) >= 50 and len(tickers.FUNDS) >= 25
    assert [g["title"] for g in tickers.groups()] == ["Popular stocks", "Popular funds"]
    assert tickers.tidy_name("SHOPIFY INC", "Shopify Inc.") == "Shopify Inc."
    assert tickers.tidy_name("HDFC BANK LTD", None) == "HDFC BANK LTD"
