"""Plain-English readings of the results, written for someone new to investing.

Every sentence is built from computed numbers. Functions return HTML where key
figures are wrapped in <b>; all other text is fixed wording, so nothing needs
escaping except the strategy name, which callers pass through html.escape.
"""

from __future__ import annotations

import pandas as pd

from . import fmt
from .metrics import Metrics
from .stats import AutocorrResult, DistributionStats, VolatilitySummary

ALPHA = 0.05


def _b(text: str) -> str:
    return f"<b>{text}</b>"


# ---------------------------------------------------------------- results


# What the comparison is called in a sentence: "buy and hold" or "the monthly SIP".
NOUN = {"hold": "buy and hold", "sip": "the monthly SIP"}
DOING = {"hold": "buying and holding", "sip": "investing monthly"}


def badge(s: Metrics, b: Metrics, compare: str = "hold") -> tuple[str, str]:
    """Badge text and kind ('gain' or 'loss') for the headline result."""
    if s.final_equity > b.final_equity:
        return f"Beat {NOUN[compare]}", "gain"
    return f"Trailed {NOUN[compare]}", "loss"


def headline(s: Metrics) -> str:
    start, end = fmt.money(s.initial_capital), fmt.money(s.final_equity)
    if s.trades == 0:
        return f"{start} stayed in cash"
    return f"{start} {'grew' if s.final_equity >= s.initial_capital else 'fell'} to {end}"


def versus(s: Metrics, b: Metrics, compare: str = "hold") -> str:
    """How far ahead or behind the comparison the strategy finished."""
    diff = s.final_equity - b.final_equity
    if abs(diff) < max(1.0, 0.001 * s.initial_capital):
        return f"About the same as {DOING[compare]}."
    return (f"That's {_b(fmt.money(abs(diff)))} {'more' if diff > 0 else 'less'} than {DOING[compare]}, "
            f"which ended at {fmt.money(b.final_equity)}.")


def ride(s: Metrics, b: Metrics, compare: str = "hold", orders: int | None = None) -> str:
    """One or two sentences on risk and trading, the things the headline leaves out.

    Pass ``orders`` for rules that buy and sell in parts, which count orders rather than round trips.
    """
    if s.trades == 0:
        return "The rule never gave a buy signal in this range, so the money sat in cash."
    other = NOUN[compare]
    if s.max_drawdown > b.max_drawdown + 0.02:
        parts = [f"A smoother ride: its biggest drop was {_b(fmt.pct(s.max_drawdown, 0))}, "
                 f"against {_b(fmt.pct(b.max_drawdown, 0))} for {other}."]
    elif s.max_drawdown < b.max_drawdown - 0.02:
        parts = [f"A rougher ride: its biggest drop was {_b(fmt.pct(s.max_drawdown, 0))}, "
                 f"against {_b(fmt.pct(b.max_drawdown, 0))} for {other}."]
    else:
        parts = [f"Its biggest drop, {_b(fmt.pct(s.max_drawdown, 0))}, was about the same as {other}'s."]
    if orders is not None:
        parts.append(f"It bought or sold {_b(str(orders))} time{'s' if orders != 1 else ''} and owned some "
                     f"of the stock {_b(fmt.pct(s.exposure, 0))} of the time.")
        return " ".join(parts)
    parts.append(f"It traded {_b(str(s.trades))} time{'s' if s.trades != 1 else ''} and held the stock "
                 f"{_b(fmt.pct(s.exposure, 0))} of the time.")
    if s.trades < 5:
        parts.append("With this few trades, luck plays a big part.")
    return " ".join(parts)


def fresh_test(first_beat: bool, last_beat: bool, compare: str = "hold") -> str:
    other = NOUN[compare]
    if first_beat and last_beat:
        return f"It beat {other} in both parts. That's a good sign the result isn't luck."
    if not first_beat and not last_beat:
        return f"It trailed {other} in both parts."
    if first_beat:
        return ("It only won in the first part. If you tuned the settings while looking at the results, "
                "treat this as a warning: the edge didn't carry over.")
    return ("It only won in the last part, so the result depends a lot on which years you pick.")


def years_beaten(table: pd.DataFrame, compare: str = "hold") -> str:
    won = int((table["strategy"] > table["bench"]).sum())
    return f"Beat {NOUN[compare]} in {_b(str(won))} of {len(table)} calendar years."


# ---------------------------------------------------------------- stock insights


def daily_moves(ticker: str, d: DistributionStats) -> str:
    text = (
        f"On a typical day, {ticker} moved about {_b(fmt.pct(d.std, 1))} up or down. "
        f"It closed higher on {_b(fmt.pct(d.pct_positive, 0))} of days."
    )
    if d.tail_expected > 0 and d.tail_count > 1.5 * d.tail_expected:
        text += (
            f" Huge moves were far more common than a textbook bell curve predicts: "
            f"{_b(str(d.tail_count))} very large days against about {d.tail_expected:.0f} expected."
        )
    return text


def months(d: DistributionStats) -> str:
    return (
        f"{_b(fmt.pct(d.pct_positive, 0))} of months were up. The best month was "
        f"{_b(fmt.pct(d.best, 0, signed=True))} ({fmt.month(d.best_date)}) and the worst "
        f"{_b(fmt.pct(d.worst, 0, signed=True))} ({fmt.month(d.worst_date)})."
    )


def volatility(v: VolatilitySummary) -> str:
    level = (
        "calmer than usual" if v.percentile_21d <= 0.25
        else "more volatile than usual" if v.percentile_21d >= 0.75
        else "about as volatile as usual"
    )
    return (
        f"The price swings about {_b(fmt.pct(v.annualized, 0))} a year on average. A broad index fund "
        f"is usually 15% to 20%. At the end of the range it was {_b(level)}, at "
        f"{fmt.pct(v.current_21d, 0)}."
    )


def streaks(table: pd.DataFrame, base_rate: float) -> str:
    usable = table[table["n"] >= 10]
    text = f"On any day, the next day was up {_b(fmt.pct(base_rate, 0))} of the time."
    if usable.empty:
        return text + " Losing streaks were too rare in this period to say more."
    row3 = usable[usable["streak"] == 3]
    row = row3.iloc[0] if len(row3) else usable.iloc[-1]
    k = int(row["streak"])
    text += (f" After {k} down days in a row, it was up {_b(fmt.pct(row['p_up'], 0))} of the time "
             f"({int(row['n'])} cases).")
    sig = usable[usable["p_value"] < ALPHA]
    if sig.empty:
        text += " That difference is small enough to be chance, so a losing streak gave no real edge."
    else:
        text += (" That difference is unlikely to be chance alone, but patterns like this often "
                 "fade. Check it on a different time range before relying on it.")
    return text


def predictability(acf: AutocorrResult, abs_acf: AutocorrResult, vr: pd.DataFrame) -> tuple[str, str]:
    """Plain answers to 'does direction repeat?' and 'do big moves cluster?'."""
    lag1 = acf.acf[0]
    if abs(lag1) <= acf.conf:
        direction = "Mostly random. Yesterday's direction told you almost nothing about today's."
    elif lag1 < 0:
        direction = ("Slightly more likely to reverse than continue the next day, but the effect "
                     "is too small to trade on after fees.")
    else:
        direction = ("Slightly more likely to continue than reverse the next day, but the effect "
                     "is too small to trade on after fees.")
    sig_vr = vr[vr["p_value"] < ALPHA] if len(vr) else vr
    if len(sig_vr):
        h = int(sig_vr.iloc[0]["horizon"])
        kind = "keep going" if sig_vr.iloc[0]["vr"] > 1 else "reverse"
        direction += f" Over {h}-day stretches, moves tended to {kind}."

    clustered = (abs_acf.acf > abs_acf.conf).sum() >= len(abs_acf.lags) // 2
    size = ("Yes. Big moves tend to come in bunches, so a wild day is often followed by another."
            if clustered else "Not much. A wild day wasn't usually followed by another.")
    return direction, size


def current_reading(name: str) -> str | None:
    return {
        "Price vs 200-day average": "Above means the long-term trend is up.",
        "3-month return": "How much the stock gained or lost over the last 3 months.",
        "RSI (14 days)": "Below 30 is often called oversold, above 70 overbought.",
        "Distance from 52-week high": "How far the price is below its highest point of the past year.",
    }.get(name)

