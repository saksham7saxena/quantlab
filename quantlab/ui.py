"""Small HTML building blocks rendered with st.markdown, styled by theme.CSS."""

from __future__ import annotations

import html
from collections.abc import Iterable, Sequence

import streamlit as st

from . import charts


def esc(text) -> str:
    return html.escape(str(text))


def render(markup: str, width="stretch") -> None:
    st.markdown(markup, unsafe_allow_html=True, width=width)


def tip(text: str, right: bool = False) -> str:
    """An 'i' icon that shows `text` on hover or keyboard focus."""
    cls = "ql-tip right" if right else "ql-tip"
    return (f'<span class="{cls}" tabindex="0" role="note" aria-label="{esc(text)}">i'
            f'<span class="ql-tip-body">{esc(text)}</span></span>')


def section(title: str, desc: str | None = None, help: str | None = None, first: bool = False) -> None:
    """Section heading that groups the cards under it, with an optional description and hover tip."""
    tip_html = tip(help) if help else ""
    desc_html = f'<div class="ql-desc">{esc(desc)}</div>' if desc else ""
    cls = "ql-section first" if first else "ql-section"
    render(f'<div class="{cls}"><div class="ql-title" role="heading" aria-level="2">{esc(title)}{tip_html}</div>{desc_html}</div>')


def card_title(title: str, sub: str | None = None, help: str | None = None) -> None:
    tip_html = tip(help) if help else ""
    sub_html = f'<div class="ql-card-sub">{esc(sub)}</div>' if sub else ""
    render(f'<div class="ql-card-title">{esc(title)}{tip_html}</div>{sub_html}')


def answer(text_html: str) -> None:
    """A plain-English answer. `text_html` may contain <b> tags; everything else must be escaped."""
    render(f'<p class="ql-answer">{text_html}</p>')


def kpis(items: Sequence[dict]) -> None:
    """Stat cards. Each item: label, value, optional color, sub (pre-escaped HTML) and help."""
    cells = []
    for item in items:
        color = item.get("color") or ""
        style = f' style="color:{color}"' if color else ""
        help_html = tip(item["help"]) if item.get("help") else ""
        cells.append(
            f'<div class="ql-kpi"><div class="ql-kpi-label">{esc(item["label"])}{help_html}</div>'
            f'<div class="ql-kpi-value"{style}>{esc(item["value"])}</div>'
            f'<div class="ql-kpi-sub">{item.get("sub", "")}</div></div>'
        )
    # The wrapper is a CSS container, so the grid reflows with the space it has, not the window.
    render(f'<div class="ql-cq"><div class="ql-kpis">{"".join(cells)}</div></div>')


def facts(items: Sequence[tuple[str, str, str | None]]) -> None:
    """A row of small figures: (value, label, help)."""
    cells = "".join(
        f'<div><div class="ql-fact-v">{esc(v)}</div>'
        f'<div class="ql-fact-l">{esc(label)}{tip(h) if h else ""}</div></div>'
        for v, label, h in items
    )
    render(f'<div class="ql-facts">{cells}</div>')


def pill(text: str, kind: str = "") -> str:
    return f'<span class="ql-pill {kind}">{esc(text)}</span>'


def table(
    headers: Sequence[str],
    rows: Sequence[Sequence[tuple[str, str]]],
    left: Iterable[int] = (0,),
) -> None:
    """HTML table. Each cell is (text, css_class). Columns in `left` hold text and align left."""
    left = set(left)

    def cls_for(i: int, extra: str = "") -> str:
        return f"{extra} txt".strip() if i in left else extra

    head = "<tr>" + "".join(f'<th class="{cls_for(i)}">{esc(h)}</th>' for i, h in enumerate(headers)) + "</tr>"
    body = "".join(
        "<tr>" + "".join(f'<td class="{cls_for(i, cls)}">{esc(text)}</td>' for i, (text, cls) in enumerate(row)) + "</tr>"
        for row in rows
    )
    render(f'<div class="ql-table-wrap"><table class="ql-table"><thead>{head}</thead><tbody>{body}</tbody></table></div>')


def sign_class(x: float | None) -> str:
    if x is None or x != x:
        return ""
    return "gain" if x > 0 else "loss" if x < 0 else ""


def plot(fig, key: str | None = None) -> None:
    st.plotly_chart(fig, theme=None, config=charts.PLOT_CONFIG, key=key)


def card(name: str):
    """A white bordered card. The key gives it an `st-key-card-*` class that the theme styles."""
    return st.container(border=True, key=f"card-{name}")


def compare_bars(rows: Sequence[tuple[str, float, str, str]]) -> str:
    """Horizontal bars from zero: (label, value, value text, colour). Widths share one scale."""
    top = max((v for _, v, _, _ in rows), default=0) or 1
    out = []
    for label, value, text, color in rows:
        width = max(0.0, value) / top * 100
        out.append(
            f'<div class="ql-bar-label"><span class="ql-dot" style="background:{color}"></span>{esc(label)}</div>'
            f'<div class="ql-bar-track"><div class="ql-bar" style="width:{width:.2f}%;background:{color}"></div></div>'
            f'<div class="ql-bar-value">{esc(text)}</div>'
        )
    return f'<div class="ql-bars">{"".join(out)}</div>'


def empty(message: str) -> None:
    render(f'<div class="ql-empty">{esc(message)}</div>')
