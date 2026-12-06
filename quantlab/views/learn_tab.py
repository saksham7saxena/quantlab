"""Learn tab: how a backtest works, what each strategy does, and the words used in the app."""

from __future__ import annotations

import streamlit as st

from .. import ui
from ..backtest import CostModel
from ..guide import GLOSSARY, STRATEGY_GUIDE
from ..strategies import STRATEGIES, STYLES


def render(costs: CostModel) -> None:
    ui.section("How a backtest works", first=True)
    steps = [
        "Pick a stock or fund, a trading rule and a time range.",
        "QuantLab replays the daily prices in that range, starting with your money in cash. When the rule "
        "says buy, the money goes into the stock, and when it says sell, it goes back to cash. "
        "Rules that scale in and out buy and sell part of it at a time.",
        "Every buy and sell pays a fee and a little slippage, like a real trade would.",
        "The result is compared with buy and hold, which puts everything in on the first day, and with a "
        "monthly SIP, which invests an equal slice at the start of every month.",
        "The fresh-data test splits the range in two and runs each part on its own, to check the result "
        "isn't luck.",
    ]
    ui.render('<div class="ql-steps">' + "".join(f"<div>{ui.esc(s)}</div>" for s in steps) + "</div>")

    ui.section("The strategies", f"{len(STRATEGIES)} widely used rules, grouped by how they decide. "
                                 "Defaults are the standard settings.")
    groups = {style: [k for k, cls in STRATEGIES.items() if cls.style == style] for style in STYLES}
    tabs = st.tabs([f"{style} · {len(keys)}" for style, keys in groups.items()])
    for tab, keys in zip(tabs, groups.values()):
        rows = []
        for key in keys:
            g, s = STRATEGY_GUIDE[key], STRATEGIES[key]()
            rows.append(
                f'<div class="ql-guide-row"><div><div class="ql-guide-name">{ui.esc(s.label)}</div>'
                f'{ui.pill(s.style)}</div><div class="ql-guide-body">'
                f"<p>{ui.esc(g['idea'])}</p>"
                f"<p><b>The rule:</b> {ui.esc(s.rule())}</p>"
                f"<p><b>Works well in:</b> {ui.esc(g['good'])}</p>"
                f"<p><b>Struggles in:</b> {ui.esc(g['bad'])}</p></div></div>"
            )
        with tab:
            ui.render(f'<div class="ql-cq"><div class="ql-guide">{"".join(rows)}</div></div>')

    ui.section("Words you'll see")
    ui.table(["Term", "What it means"], [[(term, "ql-label"), (text, "wrap")] for term, text in GLOSSARY], left=(0, 1))

    ui.section("Keeping the test fair")
    fair = [
        "A rule only sees prices up to the day it makes a decision. The trade happens at the next "
        "day's opening price, never at a price it couldn't have known.",
        f"Fees are charged on both the buy and the sell: {costs.commission_bps / 100:.2f}% commission and "
        f"{costs.slippage_bps / 100:.2f}% slippage each way with your current settings.",
        "Prices are adjusted for stock splits and dividends, so a split never looks like a crash.",
        "A rule that wins in the first part of the fresh-data test but loses in the second was "
        "probably tuned to past noise.",
    ]
    ui.render('<div class="ql-steps">' + "".join(f"<div>{ui.esc(s)}</div>" for s in fair) + "</div>")
