"""Trades: every buy and sell in the chosen time range, with prices, fees and profit."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from .. import fmt, ui
from .. import theme as t
from ..guide import TIPS
from ..pipeline import StrategyRun
from ..strategies import is_scaled

COLUMN_CONFIG = {
    "Bought": st.column_config.DateColumn(format="MMM D, YYYY"),
    "Buy price": st.column_config.NumberColumn(format="dollar", help="Price paid per share, including slippage"),
    "Sold": st.column_config.DateColumn(format="MMM D, YYYY"),
    "Sell price": st.column_config.NumberColumn(format="dollar", help="Price received per share, after slippage"),
    "Days held": st.column_config.NumberColumn(format="%d", help="Trading days between the buy and the sell"),
    "Fees": st.column_config.NumberColumn(format="dollar", help=TIPS["fees"]),
    "Profit": st.column_config.NumberColumn(format="dollar", help="What the trade made or lost, after all fees"),
    "Return": st.column_config.NumberColumn(format="%+.1f%%", help="Profit as a share of the money put in"),
}


ORDER_CONFIG = {
    "Date": st.column_config.DateColumn(format="MMM D, YYYY"),
    "Action": st.column_config.TextColumn(),
    "Shares": st.column_config.NumberColumn(format="%.3f"),
    "Price": st.column_config.NumberColumn(format="dollar", help="Price per share, including slippage"),
    "Amount": st.column_config.NumberColumn(format="dollar", help="Money spent on a buy, or received from a sale"),
    "Fees": st.column_config.NumberColumn(format="dollar", help=TIPS["fees"]),
    "Why": st.column_config.TextColumn(),
}


def _price_config(prefix: str, help_text: str):
    if prefix == "$":
        return st.column_config.NumberColumn(format="dollar", help=help_text)
    return st.column_config.NumberColumn(format=f"{prefix.strip()} %.2f", help=help_text)


def _orders(run: StrategyRun, ticker: str, strategy, prefix: str = "$") -> None:
    """Every buy and sale, for rules that trade part of the money at a time."""
    orders = run.result.strategy.orders
    if orders.empty:
        ui.empty("No buys or sales in this time range. Try a longer range or a different rule.")
        return
    buys, sells = orders[orders["side"] == "Buy"], orders[orders["side"] == "Sell"]
    m = run.result.strategy_metrics
    profit = m.final_equity - m.initial_capital
    ui.kpis([
        {"label": "Buys", "value": f"{len(buys):,}", "sub": f"{fmt.money(buys['value'].sum())} put in",
         "help": TIPS["orders"]},
        {"label": "Sales", "value": f"{len(sells):,}", "sub": f"{fmt.money(sells['value'].sum())} taken out",
         "help": "Includes selling what's left at the close on the last day, so the result counts every dollar."},
        {"label": "Profit", "value": fmt.money(profit, signed=True), "color": t.signed_color(profit),
         "sub": "After all fees"},
        {"label": "Fees paid", "value": fmt.money(orders["costs"].sum()), "sub": "Commission plus slippage",
         "help": TIPS["fees"]},
    ])
    ui.section("Every buy and sale", "Each order fills at the open the day after the signal. Whatever is "
                                     "still held on the last day is sold at that day's close.")
    frame = pd.DataFrame({
        "Date": orders["date"], "Action": orders["side"].map({"Buy": "Buy", "Sell": "Sell"}),
        "Shares": orders["shares"], "Price": orders["price"], "Amount": orders["value"], "Fees": orders["costs"],
        "Why": orders["reason"].map({"Signal": "Rule", "End of period": "Last day of the range"}),
    })
    config = {**ORDER_CONFIG, "Price": _price_config(prefix, "Price per share, including slippage")}
    st.dataframe(frame, hide_index=True, height=min(35 * (len(frame) + 1) + 3, 560), column_config=config)
    st.download_button(
        "Download as CSV", orders.to_csv(index=False).encode("utf-8"), icon=":material/download:",
        file_name=f"quantlab_{ticker}_{strategy.key}_orders.csv", mime="text/csv",
    )


def _display_frame(trades: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Bought": trades["entry_date"],
            "Buy price": trades["entry_price"],
            "Sold": trades["exit_date"],
            "Sell price": trades["exit_price"],
            "Days held": trades["days_held"],
            "Fees": trades["costs"],
            "Profit": trades["net_pnl"],
            "Return": trades["return_pct"] * 100,
        }
    )


def _color(value) -> str:
    if pd.isna(value) or value == 0:
        return ""
    return f"color: {t.GAIN}" if value > 0 else f"color: {t.LOSS}"


def render(run: StrategyRun, ticker: str, strategy, prefix: str = "$") -> None:
    if is_scaled(strategy):
        _orders(run, ticker, strategy, prefix)
        return
    trades = run.trades()

    if trades.empty:
        ui.empty("No trades in this time range. Try a longer range or a different rule.")
        return

    wins = int((trades["net_pnl"] > 0).sum())
    total = float(trades["net_pnl"].sum())
    best, worst = trades.loc[trades["return_pct"].idxmax()], trades.loc[trades["return_pct"].idxmin()]

    def when(trade) -> str:
        days = int(trade["days_held"])
        return f"Bought {fmt.date(trade['entry_date'])}, held {days} day{'s' if days != 1 else ''}"

    ui.kpis([
        {"label": "Trades", "value": f"{len(trades):,}", "sub": f"{wins} made money, {len(trades) - wins} lost",
         "help": TIPS["trades"]},
        {"label": "Total profit", "value": fmt.money(total, signed=True), "color": t.signed_color(total),
         "sub": "All trades added up, after fees", "help": "What every trade made or lost, added up after fees."},
        {"label": "Best trade", "value": fmt.pct(best["return_pct"], 1, signed=True),
         "color": t.signed_color(best["return_pct"]), "sub": when(best)},
        {"label": "Worst trade", "value": fmt.pct(worst["return_pct"], 1, signed=True),
         "color": t.signed_color(worst["return_pct"]), "sub": when(worst)},
    ])

    ui.section("Every trade", "Each buy fills at the open the day after the signal, and so does each sell. "
                              "A trade still open on the last day is sold at that day's close.")
    frame = _display_frame(trades)
    st.dataframe(
        frame.style.map(_color, subset=["Profit", "Return"]),
        hide_index=True,
        height=min(35 * (len(frame) + 1) + 3, 560),
        column_config={**COLUMN_CONFIG,
                       "Buy price": _price_config(prefix, "Price paid per share, including slippage"),
                       "Sell price": _price_config(prefix, "Price received per share, after slippage")},
    )
    st.download_button(
        "Download as CSV", trades.to_csv(index=False).encode("utf-8"), icon=":material/download:",
        file_name=f"quantlab_{ticker}_{strategy.key}_trades.csv", mime="text/csv",
    )
