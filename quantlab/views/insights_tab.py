"""Stock insights: how the stock behaved in the chosen time range, as plain questions and answers."""

from __future__ import annotations

import streamlit as st

from .. import charts, fmt, insights, ui
from ..guide import TIPS


def render(results: dict, ticker: str) -> None:
    d = results["daily_stats"]
    name = ui.esc(ticker)

    ui.section("How it moves", first=True)
    with ui.card("daily"):
        ui.card_title(f"How much does {ticker} move in a day?", help=TIPS["volatility"])
        ui.answer(insights.daily_moves(name, d))
        ui.facts([
            (fmt.pct(d.std, 1), "Typical daily move", "One standard deviation: about two days in three "
                                                      "move less than this."),
            (fmt.pct(d.pct_positive, 0), "Days that closed up", None),
            (fmt.pct(d.best, 1, signed=True), f"Best day, {fmt.date(d.best_date)}", None),
            (fmt.pct(d.worst, 1, signed=True), f"Worst day, {fmt.date(d.worst_date)}", None),
        ])
        ui.plot(charts.return_histogram(results["daily"]), key="hist_daily")

    with ui.card("months"):
        ui.card_title("Good and bad months", "Return in each calendar month. The latest month may be partial.")
        ui.answer(insights.months(results["monthly_stats"]))
        ui.plot(charts.monthly_heatmap(results["monthly_grid"]), key="heatmap")

    with ui.card("volatility"):
        months_txt = "3 months" if results["vol_window"] == 63 else "month"
        ui.card_title("How bumpy is the ride?", f"Volatility over the previous {months_txt}, at a yearly rate",
                      help=TIPS["volatility"])
        ui.answer(insights.volatility(results["vol_summary"]))
        ui.plot(charts.volatility_chart(results["rolling_vol"], results["vol_summary"].annualized), key="vol")

    ui.section("Patterns", "Things traders look for. Most of them turn out weaker than they seem.")
    with ui.card("streaks"):
        ui.card_title("Does it bounce back after a losing streak?",
                      help="Each dot is the share of times the next day closed higher. The thin lines show the "
                           "range the true figure probably sits in; long streaks are rare, so their range is wide.")
        ui.answer(insights.streaks(results["streaks"], results["streak_base"]))
        ui.plot(charts.streak_chart(results["streaks"], results["streak_base"]), key="streaks")

    with ui.card("predict"):
        ui.card_title("Can you predict the next move?",
                      help="Measured with autocorrelation: how closely each day's return lines up with the "
                           "return a few days earlier.")
        direction, size = insights.predictability(results["acf"], results["acf_abs"], results["vr"])
        ui.answer(f"<b>Does the direction repeat?</b> {ui.esc(direction)}")
        ui.answer(f"<b>Do big moves come in bunches?</b> {ui.esc(size)}")
        with st.expander("Show the statistics"):
            left, right = st.columns(2, gap="medium")
            with left:
                ui.card_title("Daily returns vs. returns N days earlier",
                              "Bars inside the blue band are what pure chance would give.")
                ui.plot(charts.acf_chart(results["acf"]), key="acf")
            with right:
                ui.card_title("Size of moves vs. size N days earlier",
                              "Bars above the band mean big days follow big days.")
                ui.plot(charts.acf_chart(results["acf_abs"]), key="acf_abs")
            ui.card_title("Do moves keep going or reverse?",
                          "Variance ratio: above 1 means moves tend to continue, below 1 that they reverse.")
            ui.plot(charts.variance_ratio_chart(results["vr"]), key="vr")

    ui.section("Today")
    with ui.card("today"):
        ui.card_title("Where the stock stands today", f"Based on the close on {fmt.date(results['last_date'])}. "
                      "These describe the present; they don't predict what comes next.")
        readings = {r.name: r for r in results["current"]}
        items = []
        for key, label in (("Price vs 200-day average", "Price vs. 200-day average"),
                           ("3-month return", "Last 3 months"),
                           ("RSI (14 days)", "RSI"),
                           ("Distance from 52-week high", "From its 1-year high")):
            if key in readings:
                items.append((readings[key].value, label, insights.current_reading(key)))
        ui.facts(items)
