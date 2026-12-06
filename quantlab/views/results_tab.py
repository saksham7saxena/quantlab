"""Results: the answer first (did it beat the comparison?), then the evidence, then the deeper checks.

The comparison is buy and hold or a monthly SIP, picked in the toolbar.
"""

from __future__ import annotations

import streamlit as st

from .. import charts, fmt, insights, ui
from .. import theme as t
from ..guide import TIPS
from ..metrics import Metrics
from ..pipeline import COMPARISONS, RangeResult, StrategyRun, yearly_returns
from ..strategies import is_scaled

COLORS = {"hold": t.BENCHMARK, "sip": t.SIP}


def _vs(text: str, compare: str) -> str:
    return (f'<span class="ql-dot" style="background:{COLORS[compare]}"></span>'
            f"{COMPARISONS[compare]} {ui.esc(text)}")


def _headline_cards(run: StrategyRun, strategy, compare: str) -> list[dict]:
    s, b = run.result.strategy_metrics, run.result.against(compare)[1]
    cards = [
        {"label": "Total return", "value": fmt.pct(s.total_return, 1, signed=True),
         "color": t.signed_color(s.total_return), "sub": _vs(fmt.pct(b.total_return, 1, signed=True), compare),
         "help": TIPS["total_return"]},
        {"label": "Biggest drop", "value": fmt.pct(s.max_drawdown, 1),
         "color": t.LOSS if s.max_drawdown < -0.0005 else None, "sub": _vs(fmt.pct(b.max_drawdown, 1), compare),
         "help": TIPS["max_drawdown"]},
    ]
    if is_scaled(strategy):
        orders = run.result.strategy.orders
        buys = int((orders["side"] == "Buy").sum())
        return cards + [
            {"label": "Buys and sells", "value": f"{len(orders):,}",
             "sub": f"{buys} buy{'s' if buys != 1 else ''}, {len(orders) - buys} sell{'s' if len(orders) - buys != 1 else ''}",
             "help": TIPS["orders"]},
            {"label": "Fees paid", "value": fmt.money(s.total_costs), "sub": _vs(fmt.money(b.total_costs), compare),
             "help": TIPS["fees"]},
        ]
    wins = int(round(s.win_rate * s.trades)) if s.trades else 0
    return cards + [
        {"label": "Win rate", "value": fmt.pct(s.win_rate, 0) if s.trades else fmt.DASH,
         "sub": f"{wins} of {s.trades} trades made money" if s.trades else "No trades",
         "help": TIPS["win_rate"]},
        {"label": "Trades", "value": f"{s.trades:,}", "sub": f"{fmt.money(s.total_costs)} in fees",
         "help": TIPS["trades"]},
    ]


def _more_cards(s: Metrics, b: Metrics, compare: str) -> list[dict]:
    return [
        {"label": "Average yearly return", "value": fmt.pct(s.cagr, 1, signed=True),
         "color": t.signed_color(s.cagr), "sub": _vs(fmt.pct(b.cagr, 1, signed=True), compare), "help": TIPS["cagr"]},
        {"label": "Sharpe ratio", "value": fmt.num(s.sharpe), "sub": _vs(fmt.num(b.sharpe), compare),
         "help": TIPS["sharpe"]},
        {"label": "Time invested", "value": fmt.pct(s.exposure, 0), "sub": "Days holding the stock",
         "help": TIPS["exposure"]},
        {"label": "Fees paid", "value": fmt.money(s.total_costs), "sub": _vs(fmt.money(b.total_costs), compare),
         "help": TIPS["fees"]},
    ]


def _hero(run: StrategyRun, strategy, compare: str) -> None:
    r = run.result
    s, b = r.strategy_metrics, r.against(compare)[1]
    badge, kind = insights.badge(s, b, compare)
    rows = [("Your strategy", s.final_equity, fmt.money(s.final_equity), t.STRATEGY)]
    for key in ("hold", "sip"):
        m = r.against(key)[1]
        rows.append((COMPARISONS[key], m.final_equity, fmt.money(m.final_equity), COLORS[key]))
    bars = ui.compare_bars(rows)
    orders = len(r.strategy.orders) if is_scaled(strategy) else None
    notes = [insights.ride(s, b, compare, orders)]
    if run.waited and not run.never_ready:
        notes.append(f"The rule needs some price history before its first signal, so it waited in cash "
                     f"until {fmt.date(run.ready_date)}.")
    ui.render(
        f'<div class="ql-cq"><div class="ql-hero"><div class="ql-hero-top">{ui.pill(badge, kind)}'
        f'<span class="ql-hero-meta">{ui.esc(strategy.label)}, compared with {insights.NOUN[compare]}</span></div>'
        f'<div class="ql-hero-grid"><div><div class="ql-hero-h" role="heading" aria-level="2">{ui.esc(insights.headline(s))}</div>'
        f'<p class="ql-hero-sub">{insights.versus(s, b, compare)}</p></div>{bars}</div>'
        f'<div class="ql-hero-foot">{" ".join(notes)}</div></div></div>'
    )


def _not_enough_history(run: StrategyRun, strategy) -> None:
    ui.render(
        f'<div class="ql-hero"><div class="ql-hero-top">{ui.pill("Not enough history", "")}</div>'
        f'<div class="ql-hero-h" role="heading" aria-level="2">This rule never got a signal</div>'
        f'<p class="ql-hero-sub">{ui.esc(strategy.label)} needs more days of prices than this one has '
        f"({len(run.signals):,} trading days so far). Shorten the rule in the sidebar under Adjust the rule, "
        f"or pick a rule with a shorter window, like RSI oversold bounce.</p></div>"
    )


def _part(label: str, r: RangeResult, compare: str) -> str:
    s, b = r.strategy_metrics, r.against(compare)[1]
    badge, kind = insights.badge(s, b, compare)
    return (
        f'<div class="ql-part"><div class="ql-part-h"><span>{ui.esc(label)}</span>{ui.pill(badge, kind)}</div>'
        f'<div class="ql-part-dates">{fmt.date(r.start)} to {fmt.date(r.end)}</div>'
        f'<div class="ql-part-row"><span><span class="ql-dot" style="background:{t.STRATEGY}"></span>Your strategy</span>'
        f'<b style="color:{t.signed_color(s.total_return)}">{fmt.pct(s.total_return, 1, signed=True)}</b></div>'
        f'<div class="ql-part-row"><span><span class="ql-dot" style="background:{COLORS[compare]}"></span>{COMPARISONS[compare]}</span>'
        f'<b style="color:{t.signed_color(b.total_return)}">{fmt.pct(b.total_return, 1, signed=True)}</b></div></div>'
    )


def render(run: StrategyRun, strategy, compare: str = "hold", price_prefix: str = "$") -> None:
    if run.never_ready:
        _not_enough_history(run, strategy)
        return
    r = run.result
    s, b = r.strategy_metrics, r.against(compare)[1]

    _hero(run, strategy, compare)
    ui.kpis(_headline_cards(run, strategy, compare))

    ui.section("Performance")
    with ui.card("equity"):
        ui.card_title("How your money grew", "Your strategy against putting it all in on day one, "
                      "and against investing it in equal monthly slices", help=TIPS["compare"])
        ui.plot(charts.equity_chart(r.strategy, r.bench, r.sip, compare), key="equity")
    years = yearly_returns(r, compare)
    if len(years) >= 3:
        with ui.card("years"):
            partial = years["partial"].any()
            ui.card_title("Year by year", "Return in each calendar year" + (". * Part of a year" if partial else ""))
            ui.answer(insights.years_beaten(years, compare))
            ui.plot(charts.yearly_chart(years, COMPARISONS[compare], COLORS[compare]), key="years")

    ui.section("Trading activity")
    with ui.card("signals"):
        scaled = is_scaled(strategy)
        ui.card_title(
            "When it bought and sold", strategy.rule(),
            help=("Upward triangles are buys and downward triangles are sales of part of the shares. "
                  "Hover over any point for the amount." if scaled else
                  "Upward triangles are buys. Downward triangles are sells: filled green made money, "
                  "hollow red lost money. Hover over any point for details."),
        )
        ui.plot(charts.signal_chart(r.prices, run.signals, r.strategy.trades, strategy,
                                    orders=r.strategy.orders if scaled else None, prefix=price_prefix),
                key="signals")

    ui.section("Go deeper")
    with st.expander("More numbers", icon=":material/table_chart:"):
        ui.kpis(_more_cards(s, b, compare))
    if run.first_part is not None and run.last_part is not None:
        with st.expander("Fresh-data test", icon=":material/science:"):
            ui.render(
                f'<p class="ql-answer">{ui.esc(TIPS["fresh_test"])} Each part starts with '
                f"{fmt.money(s.initial_capital)}. If you change the settings, judge them on the first part "
                f"and use the last part as the test.</p>"
                f'<div class="ql-parts">{_part("First 70% of days", run.first_part, compare)}'
                f'{_part("Last 30% of days", run.last_part, compare)}</div>'
                f'<p class="ql-answer ql-after">'
                f'{ui.esc(insights.fresh_test(run.first_part.beats(compare), run.last_part.beats(compare), compare))}</p>'
            )
