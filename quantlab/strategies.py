"""Trading strategies.

Each strategy turns a price history into a ``target`` column: 1 when it wants to
own the stock after the close of that day, 0 when it wants to be in cash, and a
step in between for the rules that scale in and out. The backtest engine shifts
the target by one day and trades at the next open, so a signal can never use a
price it wouldn't have seen yet.

All strategies are long-only. Each also says how to draw itself
(``plot_spec``), how to describe its rule in plain words (``rule``) and which
settings it offers (``params``), which the app turns into inputs.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import indicators as ind

TREND = "Follows the trend"
DIP = "Buys the dip"
SCALE = "Scales in and out"
CALENDAR = "Follows the calendar"
STYLES = (TREND, DIP, SCALE, CALENDAR)


@dataclass(frozen=True)
class Param:
    """One adjustable setting, as the sidebar shows it."""

    name: str  # the strategy's field
    label: str
    lo: float
    hi: float
    step: float
    pct: bool = False  # stored as a fraction, shown as a percent
    choices: tuple = ()  # a pick-one setting instead of a number
    slider: bool = False
    pair: bool = False  # sits on one row with the next setting
    heading: str = ""  # a short caption shown above this setting


def _hold(enter: pd.Series, leave: pd.Series, ready: pd.Series) -> np.ndarray:
    """Turn buy and sell conditions into a 0/1 position: buy on `enter`, hold until `leave`."""
    enter, leave, ready = enter.to_numpy(bool), leave.to_numpy(bool), ready.to_numpy(bool)
    target = np.zeros(len(enter))
    holding = False
    for i in range(len(enter)):
        if not ready[i]:
            holding = False
        elif not holding and enter[i]:
            holding = True
        elif holding and leave[i]:
            holding = False
        target[i] = 1.0 if holding else 0.0
    return target


def _pct(x: float) -> str:
    return "0%" if x == 0 else f"{x:+.1%}".replace(".0%", "%")


# ---------------------------------------------------------------- follows the trend


@dataclass(frozen=True)
class PriceVsAverage:
    window: int = 200

    key = "trend"
    params = (Param("window", "Average length (days)", 10, 400, 10),)
    label = "Price vs. moving average"
    style = TREND
    summary = "Own the stock while its price is above its long-term average."

    def validate(self) -> None:
        if self.window < 2:
            raise ValueError("The average needs at least 2 days.")

    def compute(self, prices: pd.DataFrame) -> pd.DataFrame:
        self.validate()
        close = prices["Close"]
        avg = ind.sma(close, self.window)
        target = ((close > avg) & avg.notna()).astype(float)
        return pd.DataFrame({"target": target, "avg": avg}, index=prices.index)

    def rule(self) -> str:
        return f"Buy when the price closes above its {self.window}-day average. Sell when it closes below."

    def plot_spec(self) -> dict:
        return {"overlays": [("avg", f"{self.window}-day average")], "lower": None}


@dataclass(frozen=True)
class MACrossover:
    fast: int = 50
    slow: int = 200
    kind: str = "SMA"

    key = "ma"
    params = (Param("fast", "Short average (days)", 2, 250, 5), Param("slow", "Long average (days)", 3, 400, 10),
              Param("kind", "Average type", 0, 0, 0, choices=("SMA", "EMA")))
    label = "Moving average crossover"
    style = TREND
    summary = "Buy when a short-term average rises above a long-term one (the 'golden cross')."

    def validate(self) -> None:
        if not 2 <= self.fast < self.slow:
            raise ValueError("The short average must be shorter than the long average.")

    def compute(self, prices: pd.DataFrame) -> pd.DataFrame:
        self.validate()
        close = prices["Close"]
        fast = ind.moving_average(close, self.fast, self.kind)
        slow = ind.moving_average(close, self.slow, self.kind)
        target = ((fast > slow) & fast.notna() & slow.notna()).astype(float)
        return pd.DataFrame({"target": target, "fast": fast, "slow": slow}, index=prices.index)

    def rule(self) -> str:
        return (
            f"Buy when the {self.fast}-day average rises above the {self.slow}-day average. "
            f"Sell when it drops back below."
        )

    def plot_spec(self) -> dict:
        return {
            "overlays": [("fast", f"{self.fast}-day average"), ("slow", f"{self.slow}-day average")],
            "lower": None,
        }


@dataclass(frozen=True)
class MACDCrossover:
    fast: int = 12
    slow: int = 26
    signal: int = 9

    key = "macd"
    params = (Param("fast", "Fast average (days)", 2, 50, 1), Param("slow", "Slow average (days)", 3, 100, 1),
              Param("signal", "Signal line (days)", 2, 50, 1))
    label = "MACD crossover"
    style = TREND
    summary = "Buy when short-term momentum turns up, as measured by the MACD indicator."

    def validate(self) -> None:
        if not 2 <= self.fast < self.slow:
            raise ValueError("The fast period must be shorter than the slow period.")
        if self.signal < 2:
            raise ValueError("The signal period must be at least 2 days.")

    def compute(self, prices: pd.DataFrame) -> pd.DataFrame:
        self.validate()
        line, signal = ind.macd(prices["Close"], self.fast, self.slow, self.signal)
        target = ((line > signal) & line.notna() & signal.notna()).astype(float)
        return pd.DataFrame({"target": target, "macd": line, "signal": signal}, index=prices.index)

    def rule(self) -> str:
        return "Buy when the MACD line crosses above its signal line. Sell when it crosses back below."

    def plot_spec(self) -> dict:
        return {
            "overlays": [],
            "lower": {
                "lines": [("macd", "MACD line"), ("signal", "Signal line")],
                "levels": [(0.0, "")],
                "range": None,
                "format": ",.2f",
            },
        }


@dataclass(frozen=True)
class Breakout:
    entry: int = 55
    exit: int = 20

    key = "breakout"
    params = (Param("entry", "Buy above the high of the last (days)", 5, 250, 5),
              Param("exit", "Sell below the low of the last (days)", 5, 250, 5))
    label = "Breakout"
    style = TREND
    summary = "Buy when the price breaks above its recent high. Made famous by the 'Turtle Traders'."

    def validate(self) -> None:
        if self.entry < 2 or self.exit < 2:
            raise ValueError("Both lookbacks need at least 2 days.")

    def compute(self, prices: pd.DataFrame) -> pd.DataFrame:
        self.validate()
        high, low = ind.channel(prices, self.entry, self.exit)
        close = prices["Close"]
        target = _hold(close > high, close < low, high.notna() & low.notna())
        return pd.DataFrame({"target": target, "high": high, "low": low}, index=prices.index)

    def rule(self) -> str:
        return (
            f"Buy when the price closes above its highest point of the last {self.entry} days. "
            f"Sell when it closes below its lowest point of the last {self.exit} days."
        )

    def plot_spec(self) -> dict:
        return {
            "overlays": [("high", f"{self.entry}-day high"), ("low", f"{self.exit}-day low")],
            "lower": None,
        }


@dataclass(frozen=True)
class Momentum:
    lookback: int = 63
    entry: float = 0.05  # trailing return that triggers a buy
    exit: float = 0.0  # trailing return that triggers a sell

    key = "momentum"
    params = (Param("lookback", "Look back (days)", 5, 252, 1),
              Param("entry", "Buy when the return is above (%)", -50.0, 100.0, 0.5, pct=True),
              Param("exit", "Sell when the return is below (%)", -50.0, 100.0, 0.5, pct=True))
    label = "Momentum"
    style = TREND
    summary = "Own the stock after it has risen over the last few months."

    def validate(self) -> None:
        if self.lookback < 2:
            raise ValueError("The lookback must be at least 2 days.")
        if self.exit > self.entry:
            raise ValueError("The sell level can't be above the buy level.")

    def compute(self, prices: pd.DataFrame) -> pd.DataFrame:
        self.validate()
        mom = ind.trailing_return(prices["Close"], self.lookback)
        target = _hold(mom > self.entry, mom < self.exit, mom.notna())
        return pd.DataFrame({"target": target, "momentum": mom}, index=prices.index)

    def rule(self) -> str:
        return (
            f"Buy when the stock's {self.lookback}-day return rises above {_pct(self.entry)}. "
            f"Sell when it falls below {_pct(self.exit)}."
        )

    def plot_spec(self) -> dict:
        levels = [(self.entry, f"Buy above {_pct(self.entry)}")]
        if self.exit != self.entry:
            levels.append((self.exit, f"Sell below {_pct(self.exit)}"))
        return {
            "overlays": [],
            "lower": {"lines": [("momentum", f"{self.lookback}-day return")], "levels": levels,
                      "range": None, "format": ".0%"},
        }


# ---------------------------------------------------------------- buys the dip


@dataclass(frozen=True)
class RSIMeanReversion:
    period: int = 14
    entry: float = 30.0
    exit: float = 70.0

    key = "rsi"
    params = (Param("period", "RSI period (days)", 2, 50, 1, slider=True),
              Param("entry", "Buy when RSI drops below", 5, 50, 1, slider=True),
              Param("exit", "Sell when RSI rises above", 40, 95, 1, slider=True))
    label = "RSI oversold bounce"
    style = DIP
    summary = "Buy after a sharp fall, when the RSI says the stock is 'oversold'. Sell after it recovers."

    def validate(self) -> None:
        if self.period < 2:
            raise ValueError("The RSI period must be at least 2 days.")
        if not 0 < self.entry < self.exit < 100:
            raise ValueError("The buy level must be below the sell level, both between 0 and 100.")

    def compute(self, prices: pd.DataFrame) -> pd.DataFrame:
        self.validate()
        rsi = ind.rsi(prices["Close"], self.period)
        target = _hold(rsi < self.entry, rsi > self.exit, rsi.notna())
        return pd.DataFrame({"target": target, "rsi": rsi}, index=prices.index)

    def rule(self) -> str:
        return (
            f"Buy when the {self.period}-day RSI drops below {self.entry:g}. "
            f"Sell when it climbs above {self.exit:g}."
        )

    def plot_spec(self) -> dict:
        return {
            "overlays": [],
            "lower": {"lines": [("rsi", "RSI")],
                      "levels": [(self.entry, f"Buy below {self.entry:g}"), (self.exit, f"Sell above {self.exit:g}")],
                      "range": (0, 100), "format": ".0f"},
        }


@dataclass(frozen=True)
class BollingerBounce:
    window: int = 20
    width: float = 2.0

    key = "bollinger"
    params = (Param("window", "Average length (days)", 5, 100, 1),
              Param("width", "Band width (standard deviations)", 0.5, 4.0, 0.25))
    label = "Bollinger Band bounce"
    style = DIP
    summary = "Buy when the price drops unusually far below its recent average. Sell when it returns to the average."

    def validate(self) -> None:
        if self.window < 2:
            raise ValueError("The average needs at least 2 days.")
        if self.width <= 0:
            raise ValueError("The band width must be above zero.")

    def compute(self, prices: pd.DataFrame) -> pd.DataFrame:
        self.validate()
        close = prices["Close"]
        lower, mid, upper = ind.bollinger(close, self.window, self.width)
        target = _hold(close < lower, close > mid, mid.notna())
        return pd.DataFrame({"target": target, "lower": lower, "mid": mid, "upper": upper}, index=prices.index)

    def rule(self) -> str:
        return (
            f"Buy when the price closes below the lower band ({self.width:g} standard deviations under its "
            f"{self.window}-day average). Sell when it closes back above the average."
        )

    def plot_spec(self) -> dict:
        return {
            "overlays": [("upper", "Upper band"), ("mid", f"{self.window}-day average"), ("lower", "Lower band")],
            "lower": None,
        }


@dataclass(frozen=True)
class TripleAverage:
    fast: int = 20
    mid: int = 50
    slow: int = 200

    key = "triple"
    label = "Triple moving average"
    style = TREND
    summary = "Own the stock while its short, medium and long-term averages are stacked in rising order."
    params = (Param("fast", "Short average (days)", 2, 100, 1), Param("mid", "Medium average (days)", 3, 200, 5),
              Param("slow", "Long average (days)", 4, 400, 10))

    def validate(self) -> None:
        if not 2 <= self.fast < self.mid < self.slow:
            raise ValueError("Each average must be longer than the one before it.")

    def compute(self, prices: pd.DataFrame) -> pd.DataFrame:
        self.validate()
        close = prices["Close"]
        fast, mid, slow = (ind.sma(close, w) for w in (self.fast, self.mid, self.slow))
        target = _hold((fast > mid) & (mid > slow), fast < mid, slow.notna())
        return pd.DataFrame({"target": target, "fast": fast, "mid": mid, "slow": slow}, index=prices.index)

    def rule(self) -> str:
        return (f"Buy when the {self.fast}-day average is above the {self.mid}-day, and the {self.mid}-day is above "
                f"the {self.slow}-day. Sell when the {self.fast}-day drops below the {self.mid}-day.")

    def plot_spec(self) -> dict:
        return {"overlays": [("fast", f"{self.fast}-day average"), ("mid", f"{self.mid}-day average"),
                             ("slow", f"{self.slow}-day average")], "lower": None}


@dataclass(frozen=True)
class MonthlyTrend:
    months: int = 10

    key = "monthly"
    label = "Monthly trend check"
    style = TREND
    summary = "Once a month, own the stock if it closed above its 10-month average. Made popular by Meb Faber."
    params = (Param("months", "Average length (months)", 2, 24, 1),)

    def validate(self) -> None:
        if self.months < 2:
            raise ValueError("The average needs at least 2 months.")

    def compute(self, prices: pd.DataFrame) -> pd.DataFrame:
        self.validate()
        close = prices["Close"]
        ends = ind.month_end(prices.index).to_numpy()
        monthly = close[ends]
        avg_m = monthly.rolling(self.months, min_periods=self.months).mean()
        decision = (monthly > avg_m).astype(float).where(avg_m.notna())
        target = decision.reindex(prices.index).ffill().fillna(0.0)
        avg = avg_m.reindex(prices.index).ffill()
        return pd.DataFrame({"target": target, "avg": avg}, index=prices.index)

    def rule(self) -> str:
        return (f"On the last trading day of each month, own the stock for the next month if it closed above its "
                f"{self.months}-month average. Otherwise hold cash.")

    def plot_spec(self) -> dict:
        return {"overlays": [("avg", f"{self.months}-month average")], "lower": None}


@dataclass(frozen=True)
class YearHigh:
    lookback: int = 252
    exit: int = 50

    key = "high52"
    label = "52-week high breakout"
    style = TREND
    summary = "Buy when the stock closes at a new 52-week high. Sell if it falls below its 50-day average."
    params = (Param("lookback", "New high over the last (days)", 20, 504, 21),
              Param("exit", "Sell below the average of (days)", 5, 200, 5))

    def validate(self) -> None:
        if self.lookback < 2 or self.exit < 2:
            raise ValueError("Both windows need at least 2 days.")

    def _high_label(self) -> str:
        return "52-week high" if self.lookback == 252 else f"{self.lookback}-day high"

    def compute(self, prices: pd.DataFrame) -> pd.DataFrame:
        self.validate()
        close = prices["Close"]
        high = prices["High"].rolling(self.lookback, min_periods=self.lookback).max().shift(1)
        avg = ind.sma(close, self.exit)
        target = _hold(close > high, close < avg, high.notna() & avg.notna())
        return pd.DataFrame({"target": target, "high": high, "avg": avg}, index=prices.index)

    def rule(self) -> str:
        return (f"Buy when the price closes above its highest point of the last {self.lookback} trading days. "
                f"Sell when it closes below its {self.exit}-day average.")

    def plot_spec(self) -> dict:
        return {"overlays": [("high", self._high_label()), ("avg", f"{self.exit}-day average")], "lower": None}


@dataclass(frozen=True)
class ADXTrend:
    period: int = 14
    threshold: float = 25.0

    key = "adx"
    label = "ADX trend strength"
    style = TREND
    summary = "Buy when the ADX says a strong uptrend is under way. Sell when sellers take over."
    params = (Param("period", "ADX period (days)", 5, 50, 1),
              Param("threshold", "Strong trend above", 10, 50, 1, slider=True))

    def validate(self) -> None:
        if self.period < 2:
            raise ValueError("The ADX period must be at least 2 days.")
        if not 0 < self.threshold < 100:
            raise ValueError("The strength level must be between 0 and 100.")

    def compute(self, prices: pd.DataFrame) -> pd.DataFrame:
        self.validate()
        strength, plus, minus = ind.adx(prices, self.period)
        target = _hold((strength > self.threshold) & (plus > minus), plus < minus, strength.notna())
        return pd.DataFrame({"target": target, "adx": strength, "plus": plus, "minus": minus}, index=prices.index)

    def rule(self) -> str:
        return (f"Buy when the ADX is above {self.threshold:g}, a strong trend, and the +DI line is above the "
                f"−DI line, so buyers are in charge. Sell when +DI drops below −DI.")

    def plot_spec(self) -> dict:
        return {
            "overlays": [],
            "lower": {"lines": [("adx", "ADX"), ("plus", "+DI"), ("minus", "−DI")],
                      "levels": [(self.threshold, f"Strong above {self.threshold:g}")], "range": None, "format": ".0f"},
        }


@dataclass(frozen=True)
class Supertrend:
    period: int = 10
    multiplier: float = 3.0

    key = "supertrend"
    label = "Supertrend"
    style = TREND
    summary = "A trailing line that follows the price at a distance set by its daily swings. Own the stock above it."
    params = (Param("period", "Swing period (days)", 5, 50, 1),
              Param("multiplier", "Distance (average daily ranges)", 1.0, 6.0, 0.5))

    def validate(self) -> None:
        if self.period < 2:
            raise ValueError("The period must be at least 2 days.")
        if self.multiplier <= 0:
            raise ValueError("The distance must be above zero.")

    def compute(self, prices: pd.DataFrame) -> pd.DataFrame:
        self.validate()
        line, up = ind.supertrend(prices, self.period, self.multiplier)
        return pd.DataFrame({"target": up.fillna(0.0), "line": line}, index=prices.index)

    def rule(self) -> str:
        return (f"Buy when the price closes above the Supertrend line, which trails {self.multiplier:g} average "
                f"daily ranges ({self.period}-day ATR) away. Sell when it closes below.")

    def plot_spec(self) -> dict:
        return {"overlays": [("line", "Supertrend line")], "lower": None}


@dataclass(frozen=True)
class ShortPullback:
    entry: float = 10.0
    trend: int = 200
    exit: int = 5

    key = "rsi2"
    label = "RSI(2) pullback"
    style = DIP
    summary = "Buy a sharp two-day dip, but only in a stock that's in a long-term uptrend. Larry Connors' rule."
    params = (Param("entry", "Buy when the 2-day RSI is below", 1, 30, 1, slider=True),
              Param("trend", "Only above the average of (days)", 20, 400, 10),
              Param("exit", "Sell above the average of (days)", 2, 20, 1))

    def validate(self) -> None:
        if not 0 < self.entry < 100:
            raise ValueError("The RSI level must be between 0 and 100.")
        if self.trend < 2 or self.exit < 2:
            raise ValueError("Both averages need at least 2 days.")

    def compute(self, prices: pd.DataFrame) -> pd.DataFrame:
        self.validate()
        close = prices["Close"]
        rsi2 = ind.rsi(close, 2)
        trend, short = ind.sma(close, self.trend), ind.sma(close, self.exit)
        target = _hold((rsi2 < self.entry) & (close > trend), close > short,
                       rsi2.notna() & trend.notna() & short.notna())
        return pd.DataFrame({"target": target, "rsi": rsi2, "trend": trend, "short": short}, index=prices.index)

    def rule(self) -> str:
        return (f"Buy when the 2-day RSI drops below {self.entry:g} while the price is above its {self.trend}-day "
                f"average. Sell when the price closes above its {self.exit}-day average.")

    def plot_spec(self) -> dict:
        return {
            "overlays": [("trend", f"{self.trend}-day average"), ("short", f"{self.exit}-day average")],
            "lower": {"lines": [("rsi", "2-day RSI")], "levels": [(self.entry, f"Buy below {self.entry:g}")],
                      "range": (0, 100), "format": ".0f"},
        }


@dataclass(frozen=True)
class StochasticBounce:
    period: int = 14
    entry: float = 20.0
    exit: float = 80.0

    key = "stoch"
    label = "Stochastic oscillator"
    style = DIP
    summary = "Buy when the price turns up from the bottom of its recent range. Sell near the top."
    params = (Param("period", "Look back (days)", 5, 50, 1), Param("entry", "Buy below", 5, 50, 1, slider=True),
              Param("exit", "Sell above", 50, 95, 1, slider=True))

    def validate(self) -> None:
        if self.period < 2:
            raise ValueError("The look-back must be at least 2 days.")
        if not 0 < self.entry < self.exit < 100:
            raise ValueError("The buy level must be below the sell level, both between 0 and 100.")

    def compute(self, prices: pd.DataFrame) -> pd.DataFrame:
        self.validate()
        k, d = ind.stochastic(prices, self.period)
        turned_up = (k > d) & (k.shift(1) <= d.shift(1))
        target = _hold(turned_up & (d < self.entry), k > self.exit, d.notna())
        return pd.DataFrame({"target": target, "k": k, "d": d}, index=prices.index)

    def rule(self) -> str:
        return (f"Buy when the fast line (%K) crosses above the slow line (%D) below {self.entry:g}. "
                f"Sell when %K climbs above {self.exit:g}.")

    def plot_spec(self) -> dict:
        return {
            "overlays": [],
            "lower": {"lines": [("k", "%K"), ("d", "%D")],
                      "levels": [(self.entry, f"Buy below {self.entry:g}"), (self.exit, f"Sell above {self.exit:g}")],
                      "range": (0, 100), "format": ".0f"},
        }


# ---------------------------------------------------------------- scales in and out


@dataclass(frozen=True)
class DipLadder:
    start: float = 0.50  # share of the money invested on day one
    dip1: float = 0.15
    add1: float = 0.10
    dip2: float = 0.25
    add2: float = 0.25
    rally1: float = 0.25
    cut1: float = 0.10
    rally2: float = 0.35
    cut2: float = 0.20
    lookback: int = 252

    key = "ladder"
    label = "Buy dips, sell rallies"
    style = SCALE
    anchored = True  # starts from its base position on the first day of each range
    scaled = True
    summary = ("Starts half invested. Buys more in steps as the price falls from its high, "
               "and sells some in steps as it climbs off its low.")
    params = (
        Param("start", "Invested at the start (%)", 0, 100, 5, pct=True),
        Param("dip1", "Drop (%)", 1, 90, 1, pct=True, pair=True, heading="Buy more as it falls from its 52-week high"),
        Param("add1", "Buy (%)", 1, 100, 1, pct=True),
        Param("dip2", "Drop (%)", 1, 95, 1, pct=True, pair=True),
        Param("add2", "Buy (%)", 1, 100, 1, pct=True),
        Param("rally1", "Rise (%)", 1, 500, 1, pct=True, pair=True, heading="Sell some as it rises from its 52-week low"),
        Param("cut1", "Sell (%)", 1, 99, 1, pct=True),
        Param("rally2", "Rise (%)", 1, 500, 1, pct=True, pair=True),
        Param("cut2", "Sell (%)", 1, 99, 1, pct=True),
    )

    def validate(self) -> None:
        if not 0 <= self.start <= 1:
            raise ValueError("The starting amount must be between 0% and 100%.")
        if not 0 < self.dip1 < self.dip2 < 1:
            raise ValueError("The second dip must be deeper than the first, and both under 100%.")
        if not 0 < self.rally1 < self.rally2:
            raise ValueError("The second rally must be bigger than the first.")
        if not (0 < self.add1 <= 1 and 0 < self.add2 <= 1):
            raise ValueError("Each buy must be between 1% and 100% of your money.")
        if not (0 < self.cut1 < 1 and 0 < self.cut2 < 1):
            raise ValueError("Each sale must be between 1% and 99% of your shares.")

    def compute(self, prices: pd.DataFrame, start=None) -> pd.DataFrame:
        """Run the ladder from `start` (the first day of the range), or from the first day given."""
        self.validate()
        close = prices["Close"]
        from_high = close / close.rolling(self.lookback, min_periods=20).max() - 1
        from_low = close / close.rolling(self.lookback, min_periods=20).min() - 1
        fh, fl = from_high.to_numpy(float), from_low.to_numpy(float)

        n = len(close)
        first = 0 if start is None else max(int(prices.index.searchsorted(pd.Timestamp(start))) - 1, 0)
        target = np.zeros(n)
        level = self.start
        target[first] = level
        dips, adds = (self.dip1, self.dip2), (self.add1, self.add2)
        rallies, cuts = (self.rally1, self.rally2), (self.cut1, self.cut2)
        buy_ready, sell_ready = [True, True], [True, True]
        for i in range(first + 1, n):
            if np.isfinite(fh[i]) and np.isfinite(fh[i - 1]):
                bought = sold = False
                for j in range(2):  # a step fires when the price crosses its level
                    if buy_ready[j] and fh[i] <= -dips[j] < fh[i - 1]:
                        level, buy_ready[j], bought = min(1.0, level + adds[j]), False, True
                    if sell_ready[j] and fl[i] >= rallies[j] > fl[i - 1]:
                        level, sell_ready[j], sold = level * (1 - cuts[j]), False, True
                if bought:  # a buy re-arms the sells, and a sale re-arms the buys
                    sell_ready = [True, True]
                if sold:
                    buy_ready = [True, True]
            target[i] = level
        return pd.DataFrame({"target": target, "from_high": from_high, "from_low": from_low}, index=prices.index)

    def rule(self) -> str:
        p = lambda x: f"{x:.0%}"  # noqa: E731
        return (f"Starts {p(self.start)} invested. Buys {p(self.add1)} more of your money at {p(self.dip1)} below the "
                f"52-week high, and {p(self.add2)} more at {p(self.dip2)} below. Sells {p(self.cut1)} of the shares at "
                f"{p(self.rally1)} above the 52-week low, and {p(self.cut2)} more at {p(self.rally2)} above. Each step "
                f"fires once, then waits for a move the other way.")

    def plot_spec(self) -> dict:
        p = lambda x: f"{x:+.0%}".replace("-", "−")  # noqa: E731
        return {
            "overlays": [],
            "lower": {"lines": [("from_high", "From 52-week high"), ("from_low", "From 52-week low")],
                      # One label per side, outside the pair of lines, so they never collide.
                      "levels": [(-self.dip1, ""),
                                 (-self.dip2, f"Buys at {p(-self.dip1)} and {p(-self.dip2)}", "bottom left"),
                                 (self.rally1, ""),
                                 (self.rally2, f"Sells at {p(self.rally1)} and {p(self.rally2)}", "top left")],
                      "range": None, "format": ".0%"},
        }


@dataclass(frozen=True)
class VolatilityTarget:
    target_vol: float = 0.15
    lookback: int = 63

    key = "voltarget"
    label = "Volatility targeting"
    style = SCALE
    scaled = True
    summary = "Own more of the stock when it's calm and less when it swings wildly. Checked once a month."
    params = (Param("target_vol", "Aim for yearly swings of (%)", 5, 60, 1, pct=True),
              Param("lookback", "Measure swings over (days)", 20, 252, 1))

    def validate(self) -> None:
        if self.target_vol <= 0:
            raise ValueError("The aim must be above zero.")
        if self.lookback < 5:
            raise ValueError("Measure swings over at least 5 days.")

    def compute(self, prices: pd.DataFrame) -> pd.DataFrame:
        self.validate()
        vol = ind.realized_volatility(prices["Close"], self.lookback)
        ends = ind.month_end(prices.index).to_numpy()
        share = ((self.target_vol / vol).clip(upper=1.0) * 10).round() / 10  # nearest 10%
        target = share[ends].reindex(prices.index).ffill().fillna(0.0)
        return pd.DataFrame({"target": target, "vol": vol, "share": target}, index=prices.index)

    def rule(self) -> str:
        return (f"On the last trading day of each month, measure how much the stock swung over the last "
                f"{self.lookback} days. Hold enough of it that your money would swing about {self.target_vol:.0%} "
                f"a year, up to all of it, rounded to the nearest 10%.")

    def plot_spec(self) -> dict:
        return {
            "overlays": [],
            "lower": {"lines": [("vol", "Yearly swings"), ("share", "Share in the stock")],
                      "levels": [(self.target_vol, f"Aim {self.target_vol:.0%}")], "range": None, "format": ".0%"},
        }


# ---------------------------------------------------------------- follows the calendar


@dataclass(frozen=True)
class TurnOfMonth:
    before: int = 1
    after: int = 3

    key = "tom"
    label = "Turn of the month"
    style = CALENDAR
    summary = "Own the stock only for the few days around the start of each month, when new money tends to flow in."
    params = (Param("before", "Buy this many days before month end", 1, 10, 1),
              Param("after", "Hold this many days into the new month", 1, 10, 1))

    def validate(self) -> None:
        if self.before < 1 or self.after < 1:
            raise ValueError("Hold at least one day on each side of the month end.")

    def compute(self, prices: pd.DataFrame) -> pd.DataFrame:
        self.validate()
        idx = prices.index
        months = pd.Series(idx.to_period("M"), index=idx)
        into_month = months.groupby(months).cumcount()  # 0 on the first trading day
        month_last = (idx + pd.offsets.MonthEnd(0)).normalize()
        one = np.timedelta64(1, "D")
        days_left = np.busday_count(idx.values.astype("datetime64[D]") + one,  # weekdays still to come this month
                                    month_last.values.astype("datetime64[D]") + one)
        window = pd.Series((days_left < self.before) | (into_month.to_numpy() < self.after), index=idx)
        target = window.shift(-1, fill_value=False).astype(float)  # decided at the close, held from the next open
        return pd.DataFrame({"target": target}, index=idx)

    def rule(self) -> str:
        days = lambda n: f"{n} trading day{'s' if n != 1 else ''}"  # noqa: E731
        return (f"Own the stock for the last {days(self.before)} of each month and the first {days(self.after)} "
                f"of the next. Hold cash the rest of the time.")

    def plot_spec(self) -> dict:
        return {"overlays": [], "lower": None}


@dataclass(frozen=True)
class SellInMay:
    key = "halloween"
    label = "Sell in May"
    style = CALENDAR
    summary = "Own the stock from November through April and hold cash from May through October."
    params = ()

    def validate(self) -> None:
        return None

    def compute(self, prices: pd.DataFrame) -> pd.DataFrame:
        month = prices.index.month
        season = pd.Series(np.where((month >= 11) | (month <= 4), 1.0, 0.0), index=prices.index)
        target = season.shift(-1).fillna(season)  # decided the day before, so the trade fills on the first day
        return pd.DataFrame({"target": target}, index=prices.index)

    def rule(self) -> str:
        return ("Buy on the first trading day of November. Sell on the first trading day of May "
                "and hold cash until November.")

    def plot_spec(self) -> dict:
        return {"overlays": [], "lower": None}


STRATEGIES: dict[str, type] = {
    cls.key: cls
    for cls in (
        PriceVsAverage, MACrossover, TripleAverage, MonthlyTrend, MACDCrossover, Breakout, YearHigh, Momentum,
        ADXTrend, Supertrend,
        RSIMeanReversion, ShortPullback, BollingerBounce, StochasticBounce,
        DipLadder, VolatilityTarget,
        TurnOfMonth, SellInMay,
    )
}


def is_scaled(strategy) -> bool:
    """True for rules that buy and sell in parts instead of all in or all out."""
    return bool(getattr(strategy, "scaled", False))
