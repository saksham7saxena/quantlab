"""QuantLab: backtest classic trading strategies on real stock prices.

Run with:  streamlit run app.py
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import streamlit as st

HERE = Path(__file__).parent

st.set_page_config(
    page_title="QuantLab",
    page_icon=str(HERE / "assets" / "favicon.png"),
    layout="wide",
    initial_sidebar_state="expanded",
)

from quantlab import brand, data, fmt, picker, stats, tickers, ui  # noqa: E402
from quantlab import theme as t  # noqa: E402
from quantlab.backtest import CostModel  # noqa: E402
from quantlab.guide import PARAM_HELP, TIPS  # noqa: E402
from quantlab.pipeline import COMPARISONS, run_strategy  # noqa: E402
from quantlab.strategies import STRATEGIES, Param  # noqa: E402
from quantlab.views import insights_tab, learn_tab, results_tab, trades_tab  # noqa: E402

CACHE_TTL = 6 * 60 * 60  # refresh prices every six hours
VIEWS = {"results": "Results", "trades": "Trades", "insights": "Stock insights", "learn": "Learn"}



def _widget_key(key: str, p: Param) -> str:
    return f"{key}_{p.name}"


def _whole(p: Param) -> bool:
    return all(isinstance(x, int) for x in (p.lo, p.hi, p.step))


def _to_widget(p: Param, value):
    """A rule's setting as its input shows it: percents for fractions, whole numbers where the input steps by 1."""
    if p.choices:
        return value
    shown = value * 100 if p.pct else value
    return int(round(shown)) if _whole(p) else float(shown)


# Standard settings for every rule, keyed by widget. Widgets read these from session state,
# so "Reset" only has to write them back.
PARAM_DEFAULTS = {
    key: {_widget_key(key, p): _to_widget(p, getattr(cls(), p.name)) for p in cls.params}
    for key, cls in STRATEGIES.items()
}
MONEY_DEFAULTS = {"capital": 10_000.0, "commission": 0.05, "slippage": 0.05, "fee": 0.0, "rf": 0.0}


# ------------------------------------------------------------------ cached computation


@st.cache_data(ttl=CACHE_TTL, show_spinner=False)
def load_history(ticker: str) -> data.History:
    return data.fetch_history(ticker)


@st.cache_data(ttl=24 * 60 * 60, show_spinner=False)
def search_tickers(query: str) -> list[dict]:
    try:
        return tickers.search(query)
    except Exception:  # no network or a Yahoo hiccup: fall back to reading the text as a ticker
        return []


PICKER = "ticker_picker"


def _on_ticker_query() -> None:
    st.session_state["ticker_query"] = picker.query_typed(PICKER)


def _on_ticker_pick() -> None:
    ss = st.session_state
    pick = picker.picked(PICKER)
    symbol = str(pick.get("symbol") or "").strip().upper()
    if not symbol:
        return
    if pick.get("name") and symbol not in tickers.NAMES:
        ss["found"] = {**ss.get("found", {}), symbol: str(pick["name"])}
    ss["ticker"], ss["ticker_query"], ss["ticker_picked"] = symbol, "", True


@st.fragment
def ticker_picker() -> None:
    """The search box. Typing reruns only this part of the page; picking reruns everything."""
    ss = st.session_state
    query = ss.get("ticker_query", "")
    symbol = ss["ticker"]
    picker.render(
        PICKER,
        selected={"symbol": symbol, "name": tickers.name(symbol, ss.get("found")) or symbol},
        groups=tickers.groups(), query=query, results=search_tickers(query) if query else [],
        on_query=_on_ticker_query, on_pick=_on_ticker_pick,
    )
    if ss.pop("ticker_picked", False):
        st.rerun()


@st.cache_data(ttl=CACHE_TTL, show_spinner=False)
def compute_stats(ticker: str, start, end) -> dict:
    full_close = load_history(ticker).prices["Close"]
    close = full_close.loc[pd.Timestamp(start): pd.Timestamp(end)]
    daily = stats.daily_returns(close)
    monthly = stats.monthly_returns(close)
    streaks, streak_base = stats.down_streak_table(daily)
    window = 63 if len(daily) >= 130 else 21  # three months when there's room, else one
    return {
        "daily": daily,
        "daily_stats": stats.distribution_stats(daily),
        "monthly_stats": stats.distribution_stats(monthly),
        "monthly_grid": stats.monthly_table(monthly),
        "rolling_vol": stats.rolling_volatility(daily, (window,))[f"{window}d"],
        "vol_summary": stats.volatility_summary(daily, window=window),
        "vol_window": window,
        "acf": stats.autocorrelation(daily),
        "acf_abs": stats.autocorrelation(daily.abs()),
        "streaks": streaks,
        "streak_base": streak_base,
        "vr": stats.variance_ratio(close),
        "current": stats.current_signals(full_close),
        "last_date": full_close.index[-1],
    }


# ------------------------------------------------------------------ sidebar


@dataclass
class Setup:
    ticker: str
    strategy: object
    capital: float
    costs: CostModel
    rf: float
    error: str | None


def _step(n: int, title: str) -> None:
    ui.render(f'<div class="ql-step"><span class="ql-step-n">{n}</span>'
              f'<span class="ql-step-t">{ui.esc(title)}</span></div>')


def _reset_rule(key: str) -> None:
    for widget, value in PARAM_DEFAULTS[key].items():
        st.session_state[widget] = value


def _build_strategy(key: str):
    cls = STRATEGIES[key]
    defaults = cls()
    values = {}
    for p in cls.params:
        v = st.session_state[_widget_key(key, p)]
        if not p.choices:
            v = v / 100 if p.pct else v
            v = int(v) if isinstance(getattr(defaults, p.name), int) and not p.pct else float(v)
        values[p.name] = v
    return cls(**values)


def _param_input(key: str, p: Param) -> None:
    wkey, help_text = _widget_key(key, p), PARAM_HELP.get(_widget_key(key, p))
    if p.choices:
        st.segmented_control(p.label, list(p.choices), required=True, key=wkey, help=help_text)
    elif p.slider:
        st.slider(p.label, p.lo, p.hi, step=p.step, key=wkey, help=help_text)
    elif _whole(p):
        st.number_input(p.label, p.lo, p.hi, step=p.step, key=wkey, help=help_text)
    else:
        places = len(f"{p.step:g}".partition(".")[2])
        st.number_input(p.label, float(p.lo), float(p.hi), step=float(p.step), format=f"%.{places}f",
                        key=wkey, help=help_text)


def _rule_inputs(key: str) -> None:
    """The rule's settings, built from its ``params``. Paired settings share a row."""
    params = list(STRATEGIES[key].params)
    i = 0
    while i < len(params):
        p = params[i]
        if p.heading:
            ui.render(f'<div class="ql-param-h">{ui.esc(p.heading)}</div>')
        if p.pair and i + 1 < len(params):
            left, right = st.columns(2, gap="small", vertical_alignment="bottom")
            with left:
                _param_input(key, p)
            with right:
                _param_input(key, params[i + 1])
            i += 2
        else:
            _param_input(key, p)
            i += 1


def sidebar() -> Setup:
    ss = st.session_state
    ss.setdefault("ticker", tickers.DEFAULT)
    for values in (*PARAM_DEFAULTS.values(), MONEY_DEFAULTS):
        for widget, value in values.items():
            ss.setdefault(widget, value)

    with st.sidebar:
        ui.render(brand.lockup_html())

        _step(1, "Stock or fund")
        with st.container(key="picker"):
            ticker_picker()

        _step(2, "Trading rule")
        key = st.selectbox("Trading rule", options=list(STRATEGIES), format_func=lambda k: STRATEGIES[k].label,
                           key="strategy", label_visibility="collapsed")
        strategy = _build_strategy(key)
        error = None
        try:
            strategy.validate()
            rule = strategy.rule()
        except ValueError as exc:
            error, rule = str(exc), ""
        ui.render(f'<div class="ql-strat">{ui.pill(strategy.style)}<p>{ui.esc(strategy.summary)}</p>'
                  + (f'<p class="ql-rule">{ui.esc(rule)}</p>' if rule else "") + "</div>")
        edited = any(ss[w] != v for w, v in PARAM_DEFAULTS[key].items())
        if PARAM_DEFAULTS[key]:
            with st.expander("Adjust the rule" + (" (edited)" if edited else ""), key="exp_rule",
                             icon=":material/tune:"):
                _rule_inputs(key)
                if edited:
                    st.button("Back to standard settings", on_click=_reset_rule, args=(key,), type="tertiary",
                              icon=":material/restart_alt:", key="reset_rule")
        if error:
            st.error(error, icon=":material/error:")

        _step(3, "Your money")
        st.number_input("Starting amount ($)", 100.0, 1e9, step=1_000.0, format="%.0f", key="capital",
                        help="What the strategy starts with. The monthly SIP and buy and hold get the same.")
        costs_label = f"Trading costs ({ss.commission:.2f}% + {ss.slippage:.2f}%)"
        with st.expander(costs_label, key="exp_costs", icon=":material/receipt_long:"):
            st.number_input("Fee per trade (%)", 0.0, 2.0, step=0.01, format="%.2f", key="commission",
                            help=TIPS["commission"])
            st.number_input("Slippage (%)", 0.0, 2.0, step=0.01, format="%.2f", key="slippage", help=TIPS["slippage"])
            st.number_input("Flat fee per trade ($)", 0.0, 1_000.0, step=0.5, key="fee", help=TIPS["fixed_fee"])
            st.number_input("Cash interest rate (% a year)", 0.0, 20.0, step=0.25, key="rf", help=TIPS["risk_free"])

    costs = CostModel(commission_bps=ss.commission * 100, fixed_fee=ss.fee, slippage_bps=ss.slippage * 100)
    return Setup(ss["ticker"], strategy, float(ss.capital), costs, ss.rf / 100, error)


# ------------------------------------------------------------------ header, navigation, filters


def header(h: data.History) -> None:
    close = h.prices["Close"]
    last, prev = close.iloc[-1], close.iloc[-2]
    change, pct = last - prev, last / prev - 1
    kind = "gain" if change > 0 else "loss" if change < 0 else ""
    arrow = "▲" if change > 0 else "▼" if change < 0 else ""
    cur = h.listing.currency
    # "Stock on Nasdaq", and the currency when it isn't dollars.
    meta = ui.esc(h.listing.kind) + (f" on <b>{ui.esc(h.listing.exchange)}</b>" if h.listing.exchange else "")
    if cur and cur != "USD":
        meta += f", prices in {ui.esc(cur)}"
    ui.render(
        f'<div class="ql-head"><div class="ql-head-id">'
        f'<div class="ql-head-meta"><span class="ql-chip">{ui.esc(h.listing.ticker)}</span><span>{meta}</span></div>'
        f'<div class="ql-head-name" role="heading" aria-level="1">{ui.esc(h.listing.name)}</div></div>'
        f'<div class="ql-head-quote"><div class="ql-head-price">{fmt.price(last, cur)}</div>'
        f'<div class="ql-head-move"><span class="ql-move {kind}">{arrow} {fmt.price(abs(change), cur)} '
        f'({fmt.pct(abs(pct), 2)})</span><span>{fmt.date(close.index[-1])} close</span></div></div></div>'
    )


def nav() -> str:
    with st.container(key="nav"):
        return st.segmented_control("View", list(VIEWS), format_func=VIEWS.get, default="results",
                                    required=True, key="view", label_visibility="collapsed")


def _range_label(key: str) -> str:
    return {"Max": "Max", "Custom": "Custom"}.get(key, key)


def time_filter(prices: pd.DataFrame, with_compare: bool = False) -> tuple[pd.Timestamp, pd.Timestamp]:
    """The toolbar: time range, and on Results the comparison. Returns the first and last day to test."""
    ss = st.session_state
    options = data.range_options(prices)
    if ss.get("range") not in options:
        ss["range"] = data.default_range(options)
    first, last = prices.index[0].date(), prices.index[-1].date()

    if ss["range"] == "Custom":
        current = ss.get("custom_range")
        if not current or current[0] < first or current[1] > last or current[0] >= current[1]:
            s, e = data.preset_bounds(prices, data.default_range(options))
            ss["custom_range"] = (s.date(), e.date())
        start, end = (pd.Timestamp(d) for d in ss["custom_range"])
    else:
        start, end = data.preset_bounds(prices, ss["range"])
    in_range = prices.loc[start:end].index
    if len(in_range):  # show and test the trading days, not the calendar bounds
        start, end = in_range[0], in_range[-1]
    days = len(in_range)

    # Each label stays with its control when the bar wraps on a narrow screen.
    with st.container(key="toolbar", horizontal=True, vertical_alignment="center"):
        with st.container(key="tb_range", horizontal=True, vertical_alignment="center", gap="small", width="content"):
            ui.render(f'<div class="ql-toolbar-label">Time range{ui.tip(TIPS["time_range"])}</div>', width="content")
            st.segmented_control("Time range", options, format_func=_range_label, required=True, key="range",
                                 label_visibility="collapsed", width="content")
        if with_compare:
            with st.container(key="tb_compare", horizontal=True, vertical_alignment="center", gap="small",
                              width="content"):
                ui.render(f'<div class="ql-toolbar-label">Compare with{ui.tip(TIPS["sip"])}</div>', width="content")
                st.segmented_control("Compare with", list(COMPARISONS), format_func=COMPARISONS.get, required=True,
                                     key="compare", label_visibility="collapsed", width="content")
    ui.render(f'<div class="ql-span"><span>{fmt.date(start)} – {fmt.date(end)}</span>'
              f'<span class="ql-span-n">{days:,} trading days</span></div>')
    if ss["range"] == "Custom":
        with st.container(key="custom"):
            st.slider("Custom range", min_value=first, max_value=last, key="custom_range", format="MMM D, YYYY",
                      label_visibility="collapsed")
    return start, end


def footer() -> None:
    ui.render('<div class="ql-footer">Prices from Yahoo Finance, adjusted for splits and dividends. Results show '
              "the past. They can't predict the future and aren't investment advice.</div>")


# ------------------------------------------------------------------ page


def main() -> None:
    ui.render(t.CSS)
    setup = sidebar()

    try:
        ticker = data.normalize_ticker(setup.ticker)
        with st.spinner(f"Loading {ticker} prices"):
            history = load_history(ticker)
    except data.DataError as exc:
        ui.empty(f"{exc} Pick another stock or fund in the sidebar.")
        st.stop()

    header(history)
    view = nav()

    if view == "learn":
        learn_tab.render(setup.costs)
        footer()
        return

    st.session_state.setdefault("compare", "sip")
    start, end = time_filter(history.prices, with_compare=view == "results")
    try:
        data.slice_range(history.prices, start, end)
    except data.DataError as exc:
        ui.empty(str(exc))
        st.stop()

    if view == "insights":
        insights_tab.render(compute_stats(ticker, start.date(), end.date()), ticker)
    elif setup.error:
        ui.empty(f"Fix the rule settings in the sidebar to see results. {setup.error}")
    else:
        run = run_strategy(history.prices, setup.strategy, start, end, setup.capital, setup.costs, setup.rf)
        if view == "results":
            results_tab.render(run, setup.strategy, st.session_state["compare"],
                               fmt.currency_symbol(history.listing.currency))
        else:
            trades_tab.render(run, ticker, setup.strategy, fmt.currency_symbol(history.listing.currency))
    footer()


main()
