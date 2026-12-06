"""The stock picker: one search box that lists popular tickers and looks up everything else as you type.

It's a Streamlit v2 component. The browser filters the popular list on every
keystroke; after a short pause it sends the text to Python, which asks Yahoo
Finance and sends the matches back. Picking a row sends its symbol.

Names from Yahoo are inserted with textContent, never as HTML.
"""

from __future__ import annotations

import streamlit as st

HTML = """
<div class="qp">
  <div class="qp-field">
    <svg class="qp-icon" viewBox="0 0 16 16" aria-hidden="true"><circle cx="7" cy="7" r="4.6"/><path d="M10.4 10.4 13.6 13.6"/></svg>
    <div class="qp-current" aria-hidden="true"></div>
    <input class="qp-input" type="text" role="combobox" aria-label="Search for a stock or fund" aria-expanded="false"
      aria-controls="qp-list" aria-autocomplete="list" autocomplete="off" spellcheck="false"
      placeholder="Search any stock or fund">
    <svg class="qp-chev" viewBox="0 0 16 16" aria-hidden="true"><path d="M4.5 6.5 8 10l3.5-3.5"/></svg>
  </div>
  <div class="qp-panel" id="qp-list" role="listbox" aria-label="Stocks and funds"></div>
</div>
"""

CSS = """
:host { display: block; }
.qp { position: relative; font-family: inherit; font-feature-settings: "ss01"; }
.qp-field { position: relative; display: flex; align-items: center; gap: 10px; height: 42px; padding: 0 12px;
  background: var(--canvas, #fff); border: 1px solid #d3dde8; border-radius: 8px; cursor: text;
  transition: border-color .15s ease, box-shadow .15s ease; }
.qp-field:hover { border-color: var(--line-input, #a8c3de); }
.qp.open .qp-field { border-color: var(--primary, #533afd); box-shadow: 0 0 0 3px rgba(83,58,253,0.14); }
.qp-icon, .qp-chev { flex: none; width: 16px; height: 16px; fill: none; stroke: var(--mute, #64748d);
  stroke-width: 1.5; stroke-linecap: round; stroke-linejoin: round; }
.qp-chev { transition: transform .15s ease; }
.qp.open .qp-chev { transform: rotate(180deg); }
.qp-current { position: absolute; left: 38px; right: 36px; top: 0; bottom: 0; display: flex; align-items: center;
  gap: 8px; pointer-events: none; min-width: 0; }
.qp.open .qp-current { visibility: hidden; }
.qp-cur-name { color: var(--ink, #0d253d); font-size: 14px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.qp-input { flex: 1; min-width: 0; height: 100%; border: 0; outline: 0; background: transparent; padding: 0;
  color: var(--ink, #0d253d); font: inherit; font-size: 14px; }
.qp-input::placeholder { color: var(--mute, #64748d); }
.qp:not(.open) .qp-input { color: transparent; }
.qp:not(.open) .qp-input::placeholder { color: transparent; }

.qp-sym { flex: none; display: inline-flex; align-items: center; justify-content: center; min-width: 46px; height: 22px;
  padding: 0 7px; box-sizing: border-box; border-radius: 6px; background: var(--tint, #eeedfe);
  color: var(--primary-deep, #4434d4); font-size: 11.5px; font-weight: 500; letter-spacing: 0.3px;
  font-feature-settings: "tnum"; white-space: nowrap; }

.qp-panel { display: none; position: absolute; z-index: 1000; top: calc(100% + 6px); left: 0; right: 0;
  max-height: min(380px, 62vh); overflow-y: auto; overscroll-behavior: contain; padding: 6px;
  background: var(--canvas, #fff); border: 1px solid var(--line, #e3e8ee); border-radius: 10px;
  box-shadow: rgba(0,55,112,0.12) 0 12px 32px, rgba(0,55,112,0.06) 0 2px 6px; }
.qp.open .qp-panel { display: block; }
.qp-head { color: var(--mute, #64748d); font-size: 11.5px; font-weight: 500; letter-spacing: 0.2px;
  padding: 10px 8px 6px; }
.qp-head:first-child { padding-top: 4px; }
.qp-opt { display: flex; align-items: center; gap: 10px; min-height: 36px; padding: 0 8px; border-radius: 6px;
  cursor: pointer; }
.qp-opt.active { background: var(--soft, #f6f9fc); }
.qp-opt .qp-sym { background: var(--soft, #f6f9fc); color: var(--ink-2, #273951); box-shadow: inset 0 0 0 1px var(--line, #e3e8ee); }
.qp-opt.active .qp-sym { background: var(--canvas, #fff); }
.qp-opt[aria-selected="true"] .qp-sym { background: var(--tint, #eeedfe); color: var(--primary-deep, #4434d4); box-shadow: none; }
.qp-name { flex: 1; min-width: 0; color: var(--ink, #0d253d); font-size: 13.5px; white-space: nowrap; overflow: hidden;
  text-overflow: ellipsis; }
.qp-name mark { background: none; color: inherit; font-weight: 500; }
.qp-opt.wide { padding-top: 7px; padding-bottom: 7px; }
.qp-text { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 3px; }
.qp-meta { display: flex; align-items: center; gap: 8px; min-width: 0; color: var(--mute, #64748d); font-size: 12px;
  white-space: nowrap; overflow: hidden; }
.qp-meta-sym { color: var(--ink-2, #273951); font-weight: 500; letter-spacing: 0.2px; }
.qp-kind { flex: none; border: 1px solid var(--line, #e3e8ee); border-radius: 4px; padding: 0 5px; color: var(--mute, #64748d);
  font-size: 11px; line-height: 16px; }
.qp-check { flex: none; width: 14px; height: 14px; fill: none; stroke: var(--primary, #533afd); stroke-width: 2;
  stroke-linecap: round; stroke-linejoin: round; }
.qp-note { display: flex; align-items: center; gap: 8px; color: var(--mute, #64748d); font-size: 12.5px; padding: 10px 8px; }
.qp-note.busy::before { content: ""; width: 12px; height: 12px; border-radius: 50%; border: 1.5px solid var(--line, #e3e8ee);
  border-top-color: var(--primary, #533afd); animation: qp-spin .7s linear infinite; }
@keyframes qp-spin { to { transform: rotate(360deg); } }
@media (prefers-reduced-motion: reduce) { .qp-note.busy::before { animation: none; } }
"""

JS = r"""
const STATE = '__qlPicker';
const SVG = 'http://www.w3.org/2000/svg';

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
}

function check() {
  const s = document.createElementNS(SVG, 'svg');
  s.setAttribute('viewBox', '0 0 16 16');
  s.setAttribute('class', 'qp-check');
  s.setAttribute('aria-hidden', 'true');
  const p = document.createElementNS(SVG, 'path');
  p.setAttribute('d', 'M3.5 8.5 6.5 11.5 12.5 4.5');
  s.appendChild(p);
  return s;
}

// Lower is a better match; -1 is no match.
function score(item, q) {
  const s = item.symbol.toLowerCase(), n = item.name.toLowerCase();
  if (s === q) return 0;
  if (n === q) return 1;
  if (s.startsWith(q)) return 2;
  if (n.startsWith(q)) return 3;
  if (n.split(/[\s(&-]+/).some((w) => w.startsWith(q))) return 4;
  if (q.length >= 3 && n.includes(q)) return 5;
  return -1;
}

// The name with the typed text in bold, built as text nodes.
function nameWithMatch(name, q) {
  const span = el('span', 'qp-name');
  const i = q ? name.toLowerCase().indexOf(q) : -1;
  if (i < 0) { span.textContent = name; return span; }
  span.append(document.createTextNode(name.slice(0, i)), el('mark', null, name.slice(i, i + q.length)),
              document.createTextNode(name.slice(i + q.length)));
  return span;
}

function setup(root) {
  const field = root.querySelector('.qp-field');
  const input = root.querySelector('.qp-input');
  const current = root.querySelector('.qp-current');
  const panel = root.querySelector('.qp-panel');
  const st = { data: {}, trigger: null, items: [], active: -1, open: false, timer: null, chosen: null };

  const selected = () => st.chosen || st.data.selected || null;

  function showCurrent() {
    const s = selected();
    current.replaceChildren();
    if (s) current.append(el('span', 'qp-sym', s.symbol), el('span', 'qp-cur-name', s.name || s.symbol));
  }

  function rows() {
    const raw = input.value.trim(), q = raw.toLowerCase();
    const groups = st.data.groups || [];
    const out = [];
    if (!q) {
      for (const g of groups) {
        out.push({ head: g.title });
        g.items.forEach((item) => out.push({ item }));
      }
      return out;
    }
    const local = groups.flatMap((g) => g.items).map((item) => [score(item, q), item])
      .filter(([s]) => s >= 0).sort((a, b) => a[0] - b[0]).slice(0, 6).map(([, item]) => item);
    const seen = new Set(local.map((i) => i.symbol));
    if (local.length) {
      out.push({ head: 'Popular' });
      local.forEach((item) => out.push({ item }));
    }
    const ready = (st.data.query || '').toLowerCase() === q;
    if (!ready) {
      out.push({ note: 'Searching all markets', busy: true });
      return out;
    }
    const more = (st.data.results || []).filter((r) => !seen.has(r.symbol));
    if (more.length) {
      out.push({ head: 'All markets' });
      more.forEach((item) => out.push({ item, wide: true }));
    } else if (!local.length) {
      const sym = raw.toUpperCase();
      if (/^\^?[A-Z0-9][A-Z0-9.\-=]{0,14}$/.test(sym)) {
        out.push({ head: 'No matches found' });
        out.push({ item: { symbol: sym, name: 'Try this as a ticker symbol', raw: true } });
      } else {
        out.push({ note: 'No matches. Try a company name or a ticker.' });
      }
    }
    return out;
  }

  function setActive(i, scroll) {
    const opts = panel.querySelectorAll('.qp-opt');
    opts.forEach((o) => o.classList.toggle('active', Number(o.dataset.i) === i));
    st.active = i;
    const opt = opts[i];
    if (opt) {
      input.setAttribute('aria-activedescendant', opt.id);
      if (scroll) opt.scrollIntoView({ block: 'nearest' });
    } else {
      input.removeAttribute('aria-activedescendant');
    }
  }

  function render(keepActive) {
    const q = input.value.trim().toLowerCase();
    const cur = selected();
    const before = keepActive && st.items[st.active] ? st.items[st.active].symbol : null;
    panel.replaceChildren();
    st.items = [];
    for (const row of rows()) {
      if (row.head) { panel.append(el('div', 'qp-head', row.head)); continue; }
      if (row.note) { panel.append(el('div', 'qp-note' + (row.busy ? ' busy' : ''), row.note)); continue; }
      const item = row.item, i = st.items.length;
      const opt = el('div', 'qp-opt');
      opt.id = 'qp-opt-' + i;
      opt.dataset.i = i;
      opt.setAttribute('role', 'option');
      const isCurrent = !!cur && cur.symbol === item.symbol && !item.raw;
      opt.setAttribute('aria-selected', isCurrent ? 'true' : 'false');
      const name = nameWithMatch(item.name, item.raw ? '' : q);
      if (row.wide) {
        // Search results: the full name on top, then symbol, type and market, so long names fit the sidebar.
        opt.classList.add('wide');
        const meta = el('span', 'qp-meta');
        meta.append(el('span', 'qp-meta-sym', item.symbol));
        if (item.kind && item.kind !== 'Stock') meta.append(el('span', 'qp-kind', item.kind));
        if (item.exchange) meta.append(el('span', null, item.exchange));
        const text = el('span', 'qp-text');
        text.append(name, meta);
        opt.append(text);
      } else {
        opt.append(el('span', 'qp-sym', item.symbol), name);
        // Before anything is typed the group title already says stock or fund.
        if (q && item.kind && item.kind !== 'Stock') opt.append(el('span', 'qp-kind', item.kind));
      }
      if (isCurrent) opt.append(check());
      opt.addEventListener('mousemove', () => { if (st.active !== i) setActive(i, false); });
      opt.addEventListener('click', () => pick(item));
      panel.append(opt);
      st.items.push(item);
    }
    let next = before ? st.items.findIndex((it) => it.symbol === before) : -1;
    if (next < 0) next = !q && cur ? st.items.findIndex((it) => it.symbol === cur.symbol) : 0;
    setActive(st.items.length ? Math.max(next, 0) : -1, true);
  }

  function open() {
    if (st.open) return;
    st.open = true;
    root.classList.add('open');
    input.setAttribute('aria-expanded', 'true');
    render(false);
  }

  function close() {
    st.open = false;
    clearTimeout(st.timer);
    root.classList.remove('open');
    input.setAttribute('aria-expanded', 'false');
    input.removeAttribute('aria-activedescendant');
    input.value = '';
  }

  function pick(item) {
    st.chosen = { symbol: item.symbol, name: item.raw ? item.symbol : item.name };
    close();
    input.blur();
    showCurrent();
    if (st.trigger) st.trigger('pick', { symbol: item.symbol, name: item.raw ? '' : item.name });
  }

  panel.addEventListener('mousedown', (e) => e.preventDefault());  // keep focus in the box while clicking a row
  field.addEventListener('mousedown', (e) => {
    if (e.target !== input) { e.preventDefault(); input.focus(); }
  });
  input.addEventListener('focus', open);
  input.addEventListener('blur', () => close());
  input.addEventListener('input', () => {
    if (!st.open) open();
    render(false);
    clearTimeout(st.timer);
    const q = input.value.trim();
    if (q && q.toLowerCase() !== (st.data.query || '').toLowerCase()) {
      st.timer = setTimeout(() => { if (st.trigger) st.trigger('query', q); }, 220);
    }
  });
  input.addEventListener('keydown', (e) => {
    const n = st.items.length;
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      if (!st.open) open();
      else if (n) setActive(Math.min(st.active + 1, n - 1), true);
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      if (n) setActive(Math.max(st.active - 1, 0), true);
    } else if (e.key === 'Enter') {
      e.preventDefault();
      if (st.open && st.items[st.active]) pick(st.items[st.active]);
    } else if (e.key === 'Escape') {
      e.preventDefault();
      close();
      input.blur();
    }
  });

  st.update = () => {
    const s = st.data.selected;
    if (st.chosen && s && s.symbol === st.chosen.symbol) st.chosen = null;
    showCurrent();
    if (st.open) render(true);
  };
  st.teardown = () => clearTimeout(st.timer);
  return st;
}

export default function (component) {
  const { data, parentElement, setTriggerValue } = component;
  const root = parentElement.querySelector('.qp');
  if (!root) return;
  const st = root[STATE] || (root[STATE] = setup(root));
  st.trigger = setTriggerValue;
  st.data = data || {};
  st.update();
  return () => st.teardown();
}
"""

_component = st.components.v2.component("quantlab_ticker_picker", html=HTML, css=CSS, js=JS)


def _value(key: str, name: str):
    state = st.session_state.get(key)
    if state is None:
        return None
    return state.get(name) if isinstance(state, dict) else getattr(state, name, None)


def query_typed(key: str) -> str:
    """In a callback: the text someone is searching for."""
    return str(_value(key, "query") or "").strip()[:60]


def picked(key: str) -> dict:
    """In a callback: the row someone picked, as {"symbol", "name"}."""
    value = _value(key, "pick")
    return value if isinstance(value, dict) else {}


def render(key: str, *, selected: dict, groups: list[dict], query: str, results: list[dict], on_query, on_pick):
    return _component(
        key=key,
        data={"selected": selected, "groups": groups, "query": query, "results": results},
        on_query_change=on_query,
        on_pick_change=on_pick,
    )
