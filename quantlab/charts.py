"""Plotly figures in the light theme. Every figure is drawn from computed results."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from . import theme as t
from .backtest import BacktestResult
from .stats import AutocorrResult

PLOT_CONFIG = {"displayModeBar": False, "scrollZoom": False, "responsive": True}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Indicator lines take colours in order; Bollinger's two bands share one colour.
SERIES = (t.SERIES_A, t.SERIES_B, t.SERIES_C)
BAND_COLORS = {"upper": t.SERIES_A, "lower": t.SERIES_A, "mid": t.SERIES_B}


def _rgba(hex_color: str, alpha: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{alpha})"


def _style(fig: go.Figure, height: int, hovermode: str | bool = "x unified", legend: bool = True) -> go.Figure:
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=t.FONT_STACK, size=12, color=t.INK_MUTE),
        margin=dict(l=8, r=8, t=36 if legend else 12, b=8),
        hovermode=hovermode,
        hoverlabel=dict(bgcolor=t.CANVAS, bordercolor=t.HAIRLINE,
                        font=dict(family=t.FONT_STACK, size=13, color=t.INK)),
        showlegend=legend,
        legend=dict(orientation="h", x=0, xanchor="left", y=1.0, yanchor="bottom",
                    bgcolor="rgba(0,0,0,0)", font=dict(size=13, color=t.INK_SECONDARY)),
        bargap=0.15,
    )
    fig.update_xaxes(
        automargin=True, showgrid=False, zeroline=False, showline=True, linecolor=t.HAIRLINE,
        ticks="outside", tickcolor=t.HAIRLINE, ticklen=4, tickfont=dict(color=t.INK_MUTE),
        showspikes=True, spikemode="across", spikesnap="cursor", spikecolor=t.HAIRLINE_INPUT,
        spikethickness=1, spikedash="solid",
    )
    fig.update_yaxes(
        automargin=True, showgrid=True, gridcolor=t.GRID, gridwidth=1, zeroline=False,
        showline=False, tickfont=dict(color=t.INK_MUTE), ticks="", side="right",
    )
    return fig


def _legend_line(name: str, color: str, dash: str = "solid", width: float = 1.5) -> go.Scatter:
    """A legend-only entry for a reference line drawn with add_hline."""
    return go.Scatter(x=[None], y=[None], mode="lines", name=name, hoverinfo="skip",
                      line=dict(color=color, width=width, dash=dash))


# ---------------------------------------------------------------- results


def equity_chart(strategy: BacktestResult, bench: BacktestResult, sip: BacktestResult,
                 compare: str = "hold", log_scale: bool = False) -> go.Figure:
    """What the starting money was worth each day: the strategy, buy and hold, and a monthly SIP.

    The comparison picked in the app draws a little heavier than the other one.
    """
    fig = go.Figure()
    # Comparisons go first so the strategy line draws on top where they overlap;
    # legendrank keeps "Your strategy" first in the legend.
    for result, name, color, rank, key in ((sip, "Monthly SIP", t.SIP, 3, "sip"),
                                           (bench, "Buy and hold", t.BENCHMARK, 2, "hold")):
        picked = key == compare
        fig.add_trace(go.Scatter(
            x=result.equity.index, y=result.equity, name=name, mode="lines", legendrank=rank,
            line=dict(color=color, width=1.6 if picked else 1.25), opacity=1.0 if picked else 0.75,
            hovertemplate=f"%{{y:$,.0f}}<extra>{name}</extra>",
        ))
    fig.add_trace(go.Scatter(
        x=strategy.equity.index, y=strategy.equity, name="Your strategy", mode="lines", legendrank=1,
        line=dict(color=t.STRATEGY, width=2.25), hovertemplate="%{y:$,.0f}<extra>Your strategy</extra>",
    ))
    fig.add_hline(y=strategy.initial_capital, line=dict(color=t.HAIRLINE_INPUT, width=1, dash="dot"))
    fig.add_trace(_legend_line("Starting amount", t.HAIRLINE_INPUT, "dot", 1))
    _style(fig, 400)
    fig.update_yaxes(tickprefix="$", tickformat=",.0f", type="log" if log_scale else "linear")
    return fig


def _order_markers(fig: go.Figure, orders: pd.DataFrame, prefix: str = "$") -> None:
    """Buys and sells for rules that trade part of the money at a time."""
    # Same ink for both; the shape and fill tell a buy from a sale.
    for side, symbol, verb in (("Buy", "triangle-up", "Bought"), ("Sell", "triangle-down-open", "Sold")):
        frame = orders[orders["side"] == side]
        if frame.empty:
            continue
        outline = t.INK if side == "Sell" else t.CANVAS
        fig.add_trace(go.Scatter(
            x=frame["date"], y=frame["price"], name=side, mode="markers",
            marker=dict(symbol=symbol, size=11, color=t.INK, line=dict(color=outline, width=1.5)),
            customdata=frame["value"],
            hovertemplate=f"{verb} %{{customdata:$,.0f}} at {prefix}%{{y:,.2f}}<extra></extra>",
        ), row=1, col=1)


def signal_chart(prices: pd.DataFrame, signals: pd.DataFrame, trades: pd.DataFrame, strategy,
                 orders: pd.DataFrame | None = None, prefix: str = "$") -> go.Figure:
    """The price, the strategy's indicator, and a marker for every buy and sell.

    Rules that scale in and out pass their ``orders``, so each partial buy and sale gets a marker.
    """
    spec = strategy.plot_spec()
    lower = spec.get("lower")
    if lower:
        fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.7, 0.3], vertical_spacing=0.08)
    else:
        fig = make_subplots(rows=1, cols=1)
    sig = signals.reindex(prices.index)

    fig.add_trace(go.Scatter(
        x=prices.index, y=prices["Close"], name="Price", mode="lines",
        line=dict(color=t.PRICE, width=1.25), hovertemplate=f"{prefix}%{{y:,.2f}}<extra>Price</extra>",
    ), row=1, col=1)
    bands = strategy.key == "bollinger"
    for i, (col, label) in enumerate(spec.get("overlays", [])):
        dash = "dot" if bands and col in ("upper", "lower") else "solid"
        color = BAND_COLORS[col] if bands else SERIES[i % len(SERIES)]
        fig.add_trace(go.Scatter(
            x=sig.index, y=sig[col], name=label, mode="lines",
            line=dict(color=color, width=1.5, dash=dash),
            hovertemplate=f"{prefix}%{{y:,.2f}}<extra>{label}</extra>",
        ), row=1, col=1)

    if orders is not None:
        _order_markers(fig, orders, prefix)
    elif len(trades):
        fig.add_trace(go.Scatter(
            x=trades["entry_date"], y=trades["entry_price"], name="Buy", mode="markers",
            marker=dict(symbol="triangle-up", size=11, color=t.INK, line=dict(color=t.CANVAS, width=1.5)),
            hovertemplate=f"Bought at {prefix}%{{y:,.2f}}<extra></extra>",
        ), row=1, col=1)
        for frame, name, color, symbol in (
            (trades[trades["net_pnl"] > 0], "Sell (profit)", t.GAIN, "triangle-down"),
            (trades[trades["net_pnl"] <= 0], "Sell (loss)", t.LOSS, "triangle-down-open"),
        ):
            if frame.empty:
                continue
            fig.add_trace(go.Scatter(
                x=frame["exit_date"], y=frame["exit_price"], name=name, mode="markers",
                marker=dict(symbol=symbol, size=11, color=color,
                            line=dict(color=color if "open" in symbol else t.CANVAS, width=1.5)),
                customdata=np.stack([frame["net_pnl"], frame["return_pct"]], axis=-1),
                hovertemplate=f"Sold at {prefix}%{{y:,.2f}}<br>%{{customdata[0]:$,.0f}} (%{{customdata[1]:+.1%}})<extra></extra>",
            ), row=1, col=1)

    if lower:
        colors = [t.SERIES_B, t.SERIES_A, t.SERIES_C]
        for i, (col, label) in enumerate(lower["lines"]):
            fig.add_trace(go.Scatter(
                x=sig.index, y=sig[col], name=label, mode="lines", showlegend=False,
                line=dict(color=colors[i % 3], width=1.25),
                hovertemplate=f"%{{y:{lower['format']}}}<extra>{label}</extra>",
            ), row=2, col=1)
        for level, label, *where in lower["levels"]:  # an optional third item places the label
            note = dict(
                annotation_text=label, annotation_position=where[0] if where else "top left",
                annotation_font=dict(size=11, color=t.INK_SECONDARY), annotation_bgcolor=_rgba(t.CANVAS, 0.9),
            ) if label else {}
            fig.add_hline(y=level, line=dict(color=t.HAIRLINE_INPUT, width=1, dash="dot"), row=2, col=1, **note)
        fig.update_yaxes(tickformat=lower["format"], row=2, col=1)
        if lower.get("range"):
            fig.update_yaxes(range=list(lower["range"]), row=2, col=1)
        # A small key for the lower pane: each name next to a dash in its line colour.
        names = "&nbsp;&nbsp;&nbsp;".join(
            f'<span style="color:{colors[i % 3]}">—</span> {label}' if len(lower["lines"]) > 1 else label
            for i, (_, label) in enumerate(lower["lines"])
        )
        fig.add_annotation(text=names, xref="paper", yref="paper", x=0, y=fig.layout.yaxis2.domain[1],
                           yanchor="bottom", xanchor="left", showarrow=False,
                           font=dict(size=12, color=t.INK_MUTE))

    _style(fig, 480 if lower else 400)
    fig.update_yaxes(tickprefix=prefix, tickformat=",.0f", row=1, col=1)
    return fig


def yearly_chart(table: pd.DataFrame, compare_name: str = "Buy and hold", compare_color: str = t.BENCHMARK) -> go.Figure:
    """Each calendar year's return, strategy beside the comparison. Bars grow from zero."""
    labels = [f"{y}*" if part else str(y) for y, part in zip(table["year"], table["partial"])]
    fig = go.Figure()
    for col, name, color in (("strategy", "Your strategy", t.STRATEGY), ("bench", compare_name, compare_color)):
        fig.add_trace(go.Bar(
            x=labels, y=table[col], name=name, marker=dict(color=color, line=dict(width=0), cornerradius=3),
            hovertemplate=f"%{{y:+.1%}}<extra>{name}</extra>",
        ))
    fig.add_hline(y=0, line=dict(color=t.HAIRLINE_INPUT, width=1))
    _style(fig, 300, hovermode="x unified")
    fig.update_layout(barmode="group", bargap=0.32, bargroupgap=0.08)
    fig.update_xaxes(type="category", showspikes=False)
    fig.update_yaxes(tickformat=".0%")
    return fig


# ---------------------------------------------------------------- stock insights


def return_histogram(returns: pd.Series, max_bins: int = 80) -> go.Figure:
    """How often each size of daily move happened. Bars are wholly gains or wholly losses."""
    r = returns.dropna().to_numpy()
    width = np.diff(np.histogram_bin_edges(r, bins="fd"))[0]
    width = max(width, (r.max() - r.min()) / max_bins)
    lo, hi = np.floor(r.min() / width) * width, np.ceil(r.max() / width) * width
    counts, edges = np.histogram(r, bins=np.arange(lo, hi + width / 2, width))
    centers = (edges[:-1] + edges[1:]) / 2
    fig = go.Figure(go.Bar(
        x=centers, y=counts, width=width * 0.82,
        marker=dict(color=[t.GAIN if c > 0 else t.LOSS for c in centers], line=dict(width=0)),
        customdata=np.stack([edges[:-1], edges[1:]], axis=-1),
        hovertemplate="%{customdata[0]:+.1%} to %{customdata[1]:+.1%}<br>%{y} days<extra></extra>",
    ))
    _style(fig, 280, hovermode="closest", legend=False)
    fig.update_xaxes(tickformat="+.0%", showspikes=False)
    fig.update_yaxes(side="left", title=dict(text="Days", font=dict(size=12)))
    return fig


def monthly_heatmap(grid: pd.DataFrame) -> go.Figure:
    z = grid.to_numpy(dtype=float)
    finite = np.abs(z[np.isfinite(z)])
    zmax = float(np.nanpercentile(finite, 95)) if finite.size else 0.1
    text = [["" if not np.isfinite(v) else f"{v * 100:+.0f}%".replace("-", "−") for v in row] for row in z]
    fig = go.Figure(go.Heatmap(
        z=z, x=MONTHS, y=[str(y) for y in grid.index], text=text, texttemplate="%{text}",
        textfont=dict(size=12, color=t.INK), colorscale=[[0, "#f4a7b6"], [0.5, "#ffffff"], [1, "#94d5ad"]],
        zmid=0, zmin=-zmax, zmax=zmax, xgap=3, ygap=3, showscale=False,
        hovertemplate="%{x} %{y}: %{z:+.1%}<extra></extra>",
    ))
    _style(fig, 36 * len(grid) + 50, hovermode="closest", legend=False)
    fig.update_xaxes(side="top", showline=False, ticks="", showspikes=False)
    fig.update_yaxes(autorange="reversed", showgrid=False, side="left", type="category")
    return fig


def volatility_chart(rolling: pd.Series, average: float) -> go.Figure:
    fig = go.Figure(go.Scatter(
        x=rolling.index, y=rolling, name="3-month volatility", mode="lines",
        line=dict(color=t.INK, width=1.75), fill="tozeroy", fillcolor=_rgba(t.INK, 0.05),
        hovertemplate="%{y:.0%}<extra>Volatility</extra>",
    ))
    fig.add_hline(y=average, line=dict(color=t.BENCHMARK, width=1.5, dash="dot"))
    fig.add_trace(_legend_line(f"Average {average:.0%}", t.BENCHMARK, "dot"))
    _style(fig, 300)
    fig.update_yaxes(tickformat=".0%", rangemode="tozero")
    return fig


def streak_chart(table: pd.DataFrame, base_rate: float) -> go.Figure:
    data = table[table["n"] > 0]
    labels = [f"After {int(k)} down day{'s' if k > 1 else ''}" for k in data["streak"]]
    # Dots, not bars: the axis is zoomed in, and bars would need to start at zero to be honest.
    fig = go.Figure(go.Scatter(
        x=labels, y=data["p_up"], mode="markers", name="Chance the next day is up",
        marker=dict(color=t.STRATEGY, size=11, line=dict(color=t.CANVAS, width=2)),
        error_y=dict(type="data", symmetric=False, array=data["ci_high"] - data["p_up"],
                     arrayminus=data["p_up"] - data["ci_low"], color=t.INK_MUTE, thickness=1.25, width=6),
        customdata=np.stack([data["n"], data["ci_low"], data["ci_high"]], axis=-1),
        hovertemplate="%{x}: up %{y:.0%} of the time<br>Likely range %{customdata[1]:.0%} to "
                      "%{customdata[2]:.0%} (%{customdata[0]} cases)<extra></extra>",
    ))
    fig.add_hline(y=base_rate, line=dict(color=t.BENCHMARK, width=1.5))
    fig.add_trace(_legend_line(f"Any day: {base_rate:.0%}", t.BENCHMARK))
    _style(fig, 320, hovermode="closest")
    hi = float(np.nanmax(data["ci_high"])) if len(data) else 1
    lo = float(np.nanmin(data["ci_low"])) if len(data) else 0
    fig.update_yaxes(tickformat=".0%", range=[max(0, lo - 0.08), min(1, hi + 0.08)], side="left")
    fig.update_xaxes(showspikes=False, type="category")
    return fig


def acf_chart(res: AutocorrResult) -> go.Figure:
    sig = np.abs(res.acf) > res.conf
    fig = go.Figure()
    fig.add_hrect(y0=-res.conf, y1=res.conf, fillcolor=_rgba(t.BENCHMARK, 0.08), line_width=0)
    fig.add_trace(go.Bar(
        x=res.lags, y=res.acf, width=0.45, marker=dict(color=[t.PRIMARY if s else "#c8d2de" for s in sig]),
        hovertemplate="%{x} days apart: %{y:+.3f}<extra></extra>",
    ))
    fig.add_hline(y=0, line=dict(color=t.HAIRLINE_INPUT, width=1))
    _style(fig, 240, hovermode="closest", legend=False)
    fig.update_xaxes(dtick=2, showspikes=False, title=dict(text="Days apart", font=dict(size=12)))
    span = max(float(np.abs(res.acf).max()), res.conf) * 1.25
    fig.update_yaxes(range=[-span, span], side="left", tickformat=".2f")
    return fig


def variance_ratio_chart(vr: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_hline(y=1, line=dict(color=t.BENCHMARK, width=1.5))
    fig.add_trace(go.Scatter(
        x=[f"{int(h)} days" for h in vr["horizon"]], y=vr["vr"], mode="markers", name="Variance ratio",
        marker=dict(size=10, color=t.PRIMARY, line=dict(color=t.CANVAS, width=2)),
        error_y=dict(type="data", array=1.96 * vr["se"], color=t.INK_MUTE, thickness=1, width=4),
        customdata=np.stack([vr["p_value"]], axis=-1),
        hovertemplate="%{x}: %{y:.2f} (p = %{customdata[0]:.3f})<extra></extra>",
    ))
    fig.add_trace(_legend_line("Random walk (1.0)", t.BENCHMARK))
    _style(fig, 260, hovermode="closest")
    fig.update_yaxes(side="left", tickformat=".2f")
    fig.update_xaxes(showspikes=False, type="category")
    return fig
