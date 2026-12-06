"""Design tokens (Stripe-style light system) and the CSS that applies them to Streamlit."""

from __future__ import annotations

# Surfaces, ink and brand, from the Stripe design tokens
CANVAS = "#ffffff"
CANVAS_SOFT = "#f6f9fc"
HAIRLINE = "#e3e8ee"
HAIRLINE_INPUT = "#a8c3de"
INK = "#0d253d"
INK_SECONDARY = "#273951"
INK_MUTE = "#64748d"
PRIMARY = "#533afd"
PRIMARY_DEEP = "#4434d4"
PRIMARY_PRESS = "#2e2b8c"
PRIMARY_SOFT = "#665efd"
PRIMARY_TINT = "#eeedfe"  # quiet indigo fill for chips and active states
PRIMARY_TINT_LINE = "#d9d5fe"
TAG_BG = "#b9b9f9"
BRAND_DARK = "#1c1e54"
SHADOW_1 = "rgba(0,55,112,0.08) 0 1px 3px"
SHADOW_2 = "rgba(0,55,112,0.08) 0 8px 24px, rgba(0,55,112,0.04) 0 2px 6px"

# Data colours, checked for colour-blind separation on white.
# Green and red always come with a sign, a word or a marker shape as well.
GAIN = "#0e8a4a"
LOSS = "#df1b41"
GAIN_BG = "#e4f5eb"
LOSS_BG = "#fde8ec"
BENCHMARK = "#0b8ddf"  # buy and hold
SIP = "#c46b00"  # monthly SIP (checked for colour-blind separation from STRATEGY and BENCHMARK)
STRATEGY = PRIMARY  # your strategy
PRICE = INK
SERIES_A = "#b46f00"  # first indicator line
SERIES_B = "#7c6cf8"  # second indicator line
SERIES_C = "#0f9b8e"  # third indicator line
GRID = "#edf1f5"

FONT_STACK = "Inter, 'SF Pro Display', -apple-system, 'Segoe UI', Roboto, sans-serif"


def signed_color(x: float | None) -> str:
    if x is None or x != x:  # NaN
        return INK
    return GAIN if x > 0 else LOSS if x < 0 else INK


CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500&display=swap');

:root {{
  --canvas: {CANVAS}; --soft: {CANVAS_SOFT}; --line: {HAIRLINE}; --line-input: {HAIRLINE_INPUT};
  --ink: {INK}; --ink-2: {INK_SECONDARY}; --mute: {INK_MUTE};
  --primary: {PRIMARY}; --primary-deep: {PRIMARY_DEEP}; --tint: {PRIMARY_TINT}; --tint-line: {PRIMARY_TINT_LINE};
  --gain: {GAIN}; --loss: {LOSS}; --gain-bg: {GAIN_BG}; --loss-bg: {LOSS_BG}; --bench: {BENCHMARK};
  --shadow-1: {SHADOW_1}; --shadow-2: {SHADOW_2};
}}

/* ---------- Base ---------- */
html, body, .stApp {{ font-family: {FONT_STACK}; font-feature-settings: "ss01"; }}
.stApp {{ background: var(--soft); color: var(--ink); -webkit-font-smoothing: antialiased; }}
.block-container {{ padding-top: 2.25rem; padding-bottom: 4rem; max-width: 1180px; }}
header[data-testid="stHeader"] {{ background: transparent; }}
p, li {{ color: var(--ink-2); }}

/* ---------- Sidebar: the setup, in three steps ---------- */
section[data-testid="stSidebar"] {{ background: var(--canvas); border-right: 1px solid var(--line); }}
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {{ padding-top: 0.25rem; }}
section[data-testid="stSidebar"] label p {{ color: var(--ink-2); font-size: 13px; font-weight: 400; }}
section[data-testid="stSidebar"] [data-testid="stExpander"] details {{ border: 1px solid var(--line); border-radius: 8px;
  box-shadow: none; background: var(--canvas); }}
section[data-testid="stSidebar"] [data-testid="stExpander"] summary {{ padding-top: 9px; padding-bottom: 9px; }}
section[data-testid="stSidebar"] [data-testid="stExpander"] summary p {{ font-size: 13px; color: var(--ink-2); }}

.ql-brand {{ display: flex; align-items: center; gap: 12px; padding: 0 0 20px; margin-bottom: 4px; border-bottom: 1px solid var(--line); }}
.ql-mark {{ flex: none; display: block; border-radius: 9px;
  box-shadow: 0 1px 1px rgba(46,43,140,0.18), 0 6px 14px -4px rgba(83,58,253,0.45); }}
.ql-brand-name {{ color: var(--ink); font-size: 17px; font-weight: 500; letter-spacing: -0.35px; line-height: 1.15; }}
.ql-brand-tag {{ color: var(--mute); font-size: 12px; margin-top: 3px; }}

.ql-step {{ display: flex; align-items: center; gap: 10px; margin: 18px 0 2px; }}
.ql-step-n {{ width: 20px; height: 20px; border-radius: 50%; background: var(--tint); color: var(--primary-deep);
  font-size: 11px; font-weight: 500; display: inline-flex; align-items: center; justify-content: center; flex: none; }}
.ql-step-t {{ color: var(--ink); font-size: 14px; font-weight: 500; }}
.ql-hint {{ color: var(--mute); font-size: 12px; line-height: 1.4; margin-top: -6px; }}
.ql-found {{ color: var(--ink-2); }}
.ql-found b {{ font-weight: 500; color: var(--ink); }}
.ql-found-k {{ color: var(--gain); font-weight: 500; }}
section[data-testid="stSidebar"] button[data-variant="pills"] {{ min-height: 26px; padding: 2px 10px; border-radius: 999px; }}
section[data-testid="stSidebar"] button[data-variant="pills"] p {{ font-size: 12px; }}

.ql-param-h {{ color: var(--ink); font-size: 12.5px; font-weight: 500; margin: 10px 0 -4px; padding-top: 10px;
  border-top: 1px solid var(--line); }}
.ql-strat {{ background: var(--soft); border: 1px solid var(--line); border-radius: 8px; padding: 12px 14px; }}
.ql-strat p {{ color: var(--ink-2); font-size: 13px; line-height: 1.5; margin: 8px 0 0; }}
.ql-strat p.ql-rule {{ color: var(--mute); font-size: 12.5px; margin-top: 6px; }}

/* ---------- Page header: what you're looking at ---------- */
.ql-head {{ display: flex; align-items: flex-end; justify-content: space-between; gap: 24px; flex-wrap: wrap; padding: 4px 0 22px; }}
.ql-head-meta {{ display: flex; align-items: center; gap: 10px; color: var(--mute); font-size: 13px; margin-bottom: 10px; }}
.ql-chip {{ color: var(--primary-deep); background: var(--tint); border: 1px solid var(--tint-line); border-radius: 6px;
  font-size: 12px; font-weight: 500; letter-spacing: 0.3px; padding: 2px 8px; }}
.ql-head-name {{ color: var(--ink); font-size: 32px; font-weight: 300; letter-spacing: -0.64px; line-height: 1.15; }}
.ql-head-quote {{ text-align: right; }}
.ql-head-price {{ color: var(--ink); font-size: 32px; font-weight: 300; letter-spacing: -0.64px; line-height: 1.15;
  font-feature-settings: "tnum"; }}
.ql-head-move {{ display: flex; justify-content: flex-end; align-items: center; gap: 10px; margin-top: 8px;
  color: var(--mute); font-size: 13px; }}
.ql-move {{ font-weight: 500; font-feature-settings: "tnum"; padding: 2px 8px; border-radius: 6px; color: var(--ink-2); background: var(--soft); }}
.ql-move.gain {{ color: var(--gain); background: var(--gain-bg); }}
.ql-move.loss {{ color: var(--loss); background: var(--loss-bg); }}

/* ---------- Segmented controls: a quiet track with a raised selection ---------- */
[role="radiogroup"]:has(> button[data-variant="segmented_control"]) {{ background: #edf1f6; border-radius: 10px;
  padding: 3px; gap: 2px; width: fit-content; box-shadow: inset 0 0 0 1px rgba(13,37,61,0.04); }}
button[data-variant="segmented_control"] {{ background: transparent !important; border: 0 !important;
  border-radius: 7px !important; box-shadow: none !important; min-height: 30px !important; padding: 4px 12px !important;
  color: var(--mute) !important; transition: background-color .15s ease, color .15s ease, box-shadow .15s ease; }}
button[data-variant="segmented_control"] p {{ font-size: 13px; color: inherit; font-feature-settings: "tnum"; }}
button[data-variant="segmented_control"]:hover {{ color: var(--ink) !important; }}
button[data-variant="segmented_control"][aria-checked="true"] {{ background: var(--canvas) !important; color: var(--ink) !important;
  box-shadow: 0 1px 2px rgba(13,37,61,0.10), 0 0 0 1px rgba(13,37,61,0.05) !important; }}
button[data-variant="segmented_control"][aria-checked="true"] p {{ font-weight: 500; }}
button[data-variant="segmented_control"]:focus-visible {{ outline: 2px solid var(--primary) !important; outline-offset: 1px; }}

/* ---------- Navigation: underline tabs ---------- */
.st-key-nav [role="radiogroup"] {{ background: none !important; box-shadow: none !important; padding: 0 !important;
  border-radius: 0 !important; width: auto !important; }}
.st-key-nav {{ border-bottom: 1px solid var(--line); }}
.st-key-nav [data-testid="stButtonGroup"] > div {{ gap: 28px; flex-wrap: nowrap; }}
.st-key-nav button {{ background: transparent !important; border: 0 !important; border-radius: 0 !important;
  box-shadow: none !important; padding: 0 0 12px !important; min-height: 0 !important; margin-bottom: -1px;
  color: var(--mute) !important; border-bottom: 2px solid transparent !important; }}
.st-key-nav button p {{ font-size: 15px; font-weight: 400; color: inherit; }}
.st-key-nav button:hover {{ color: var(--ink) !important; }}
.st-key-nav button[aria-checked="true"] {{ color: var(--ink) !important; border-bottom-color: var(--primary) !important;
  background: transparent !important; box-shadow: none !important; }}
.st-key-nav button[aria-checked="true"] p {{ font-weight: 500; }}

/* ---------- Filter bar ---------- */
.st-key-toolbar {{ padding: 18px 0 2px; row-gap: 12px; column-gap: 32px; }}
.st-key-toolbar [data-testid="stMarkdownContainer"] {{ margin-bottom: 0; }}  /* Streamlit's -1rem would pull labels off-centre */
.ql-toolbar-label {{ display: flex; align-items: center; gap: 6px; color: var(--ink-2); font-size: 13px; white-space: nowrap; margin-right: 2px; }}
.ql-span {{ display: flex; align-items: baseline; gap: 10px; color: var(--ink-2); font-size: 13px;
  font-feature-settings: "tnum"; white-space: nowrap; margin: 2px 0 4px; }}
.ql-span-n {{ color: var(--mute); }}
.st-key-custom {{ background: var(--canvas); border: 1px solid var(--line); border-radius: 12px; padding: 26px 26px 8px; margin-top: 6px; }}

/* ---------- Sections and cards ---------- */
.ql-section {{ margin: 40px 0 14px; }}
.ql-section.first {{ margin-top: 12px; }}
.ql-title {{ color: var(--ink); font-size: 18px; font-weight: 400; letter-spacing: -0.2px; line-height: 1.3;
  display: flex; align-items: center; gap: 8px; }}
.ql-desc {{ color: var(--mute); font-size: 14px; margin-top: 4px; line-height: 1.5; }}

div[class*="st-key-card-"] {{ background: var(--canvas); border: 1px solid var(--line) !important;
  border-radius: 12px; box-shadow: var(--shadow-1); padding: 22px 24px 14px; }}
.ql-card-title {{ color: var(--ink); font-size: 15px; font-weight: 500; display: flex; align-items: center; gap: 6px; }}
.ql-card-sub {{ color: var(--mute); font-size: 13px; margin: 3px 0 6px; line-height: 1.45; }}

[data-testid="stExpander"] details {{ background: var(--canvas); border: 1px solid var(--line); border-radius: 12px; box-shadow: var(--shadow-1); }}
[data-testid="stExpander"] summary p {{ color: var(--ink); font-size: 15px; }}
[data-testid="stDataFrame"] {{ border: 1px solid var(--line); border-radius: 12px; overflow: hidden; background: var(--canvas); }}
.stDownloadButton button, .stButton button {{ border-radius: 9999px; }}

/* ---------- Results hero: the answer ---------- */
.ql-cq {{ container-type: inline-size; }}
.ql-hero {{ background: var(--canvas); border: 1px solid var(--line); border-radius: 16px; box-shadow: var(--shadow-2);
  padding: 26px 32px 22px; margin: 10px 0 16px; }}
.ql-hero-top {{ display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }}
.ql-hero-meta {{ color: var(--mute); font-size: 13px; }}
.ql-hero-grid {{ display: grid; grid-template-columns: minmax(0, 1.05fr) minmax(0, 1fr); gap: 48px; align-items: center; margin: 18px 0 22px; }}
.ql-hero-h {{ color: var(--ink); font-size: 30px; font-weight: 300; letter-spacing: -0.6px; line-height: 1.2; margin-bottom: 8px; font-feature-settings: "tnum"; }}
.ql-hero-sub {{ color: var(--ink-2); font-size: 15px; line-height: 1.55; margin: 0; }}
.ql-hero-sub b, .ql-hero-foot b {{ color: var(--ink); font-weight: 500; }}
.ql-hero-foot {{ border-top: 1px solid var(--line); padding-top: 16px; color: var(--ink-2); font-size: 14px; line-height: 1.6; }}
.ql-bars {{ display: grid; grid-template-columns: auto minmax(0, 1fr) auto; column-gap: 14px; row-gap: 14px; align-items: center; }}
.ql-bar-label {{ color: var(--ink-2); font-size: 13px; white-space: nowrap; }}
.ql-bar-track {{ height: 12px; }}
.ql-bar {{ height: 12px; border-radius: 0 4px 4px 0; min-width: 2px; }}
.ql-bar-value {{ color: var(--ink); font-size: 15px; text-align: right; font-feature-settings: "tnum"; }}
@container (max-width: 720px) {{ .ql-hero-grid {{ grid-template-columns: 1fr; gap: 20px; }} }}

/* ---------- Stat cards ---------- */
.ql-kpis {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 16px; margin: 0 0 8px; }}
.ql-kpi {{ background: var(--canvas); border: 1px solid var(--line); border-radius: 12px; box-shadow: var(--shadow-1); padding: 18px 20px; }}
.ql-kpi-label {{ color: var(--mute); font-size: 13px; display: flex; align-items: center; gap: 6px; }}
.ql-kpi-value {{ font-size: 28px; font-weight: 300; letter-spacing: -0.5px; margin: 8px 0 6px; color: var(--ink);
  font-feature-settings: "tnum"; white-space: nowrap; }}
.ql-kpi-sub {{ color: var(--mute); font-size: 13px; line-height: 1.4; font-feature-settings: "tnum"; }}
.ql-kpi:nth-child(n+3) .ql-tip-body {{ left: auto; right: -10px; }}
@container (max-width: 760px) {{
  .ql-kpis {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
  .ql-kpi:nth-child(n) .ql-tip-body {{ left: -10px; right: auto; }}
  .ql-kpi:nth-child(even) .ql-tip-body {{ left: auto; right: -10px; }}
}}

/* ---------- Fresh-data test ---------- */
.ql-parts {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; margin: 6px 0 14px; }}
.ql-part {{ background: var(--soft); border: 1px solid var(--line); border-radius: 12px; padding: 16px 18px 8px; }}
.ql-part-h {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; color: var(--ink); font-size: 14px; font-weight: 500; }}
.ql-part-dates {{ color: var(--mute); font-size: 13px; margin: 2px 0 10px; }}
.ql-part-row {{ display: flex; justify-content: space-between; align-items: center; padding: 8px 0; border-top: 1px solid var(--line);
  color: var(--ink-2); font-size: 14px; }}
.ql-part-row b {{ font-weight: 500; font-feature-settings: "tnum"; }}
p.ql-after {{ margin: 0 0 6px; }}
@container (max-width: 560px) {{ .ql-parts {{ grid-template-columns: 1fr; }} }}

/* ---------- Small pieces ---------- */
.ql-pill {{ display: inline-block; background: var(--tint); color: var(--primary-deep); font-size: 12px; font-weight: 500;
  padding: 3px 10px; border-radius: 9999px; white-space: nowrap; }}
.ql-pill.gain {{ background: var(--gain-bg); color: var(--gain); }}
.ql-pill.loss {{ background: var(--loss-bg); color: var(--loss); }}
.ql-dot {{ display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 6px; vertical-align: 0; }}

.ql-answer {{ color: var(--ink-2); font-size: 15px; line-height: 1.6; margin: 0 0 10px; }}
.ql-answer b {{ color: var(--ink); font-weight: 500; }}
.ql-facts {{ display: flex; gap: 40px; flex-wrap: wrap; margin: 10px 0 6px; }}
.ql-fact-v {{ font-size: 24px; font-weight: 300; letter-spacing: -0.3px; color: var(--ink); font-feature-settings: "tnum"; }}
.ql-fact-l {{ color: var(--mute); font-size: 13px; display: flex; align-items: center; gap: 6px; }}

.ql-table {{ width: 100%; border-collapse: collapse; font-size: 14px; font-feature-settings: "tnum"; }}
.ql-table th {{ color: var(--mute); font-weight: 400; font-size: 13px; text-align: right; padding: 10px 16px; border-bottom: 1px solid var(--line); white-space: nowrap; }}
.ql-table td {{ color: var(--ink-2); text-align: right; padding: 12px 16px; border-bottom: 1px solid var(--line); white-space: nowrap; }}
.ql-table th.txt, .ql-table td.txt {{ text-align: left; }}
.ql-table td.wrap {{ white-space: normal; line-height: 1.5; }}
.ql-table tr:last-child td {{ border-bottom: 0; }}
.ql-table td.ql-label {{ color: var(--ink); font-weight: 500; }}
.ql-table-wrap {{ background: var(--canvas); border: 1px solid var(--line); border-radius: 12px; box-shadow: var(--shadow-1); overflow-x: auto; }}

.ql-guide {{ background: var(--canvas); border: 1px solid var(--line); border-radius: 12px; box-shadow: var(--shadow-1); }}
.ql-guide-row {{ display: grid; grid-template-columns: 220px 1fr; gap: 24px; padding: 20px 24px; border-bottom: 1px solid var(--line); }}
.ql-guide-row:last-child {{ border-bottom: 0; }}
.ql-guide-name {{ color: var(--ink); font-size: 15px; font-weight: 500; margin-bottom: 8px; }}
.ql-guide-body p {{ font-size: 14px; line-height: 1.55; margin: 0 0 6px; color: var(--ink-2); }}
.ql-guide-body b {{ color: var(--ink); font-weight: 500; }}
@container (max-width: 640px) {{ .ql-guide-row {{ grid-template-columns: 1fr; gap: 8px; }} }}

.ql-steps {{ counter-reset: s; background: var(--canvas); border: 1px solid var(--line); border-radius: 12px; box-shadow: var(--shadow-1); }}
.ql-steps div {{ display: flex; gap: 14px; padding: 16px 24px; border-bottom: 1px solid var(--line); color: var(--ink-2); font-size: 15px; line-height: 1.5; }}
.ql-steps div:last-child {{ border-bottom: 0; }}
.ql-steps div::before {{ counter-increment: s; content: counter(s); color: var(--primary); font-weight: 500; min-width: 16px; }}

.ql-empty {{ color: var(--ink-2); font-size: 15px; line-height: 1.55; padding: 32px; text-align: center; background: var(--canvas);
  border: 1px dashed var(--line-input); border-radius: 12px; margin-top: 16px; }}
.ql-footer {{ color: var(--mute); font-size: 13px; line-height: 1.5; margin-top: 56px; padding-top: 18px; border-top: 1px solid var(--line); }}

/* Info tooltips: hover or keyboard focus */
.ql-tip {{ position: relative; display: inline-flex; align-items: center; justify-content: center; width: 15px; height: 15px;
  border-radius: 50%; border: 1px solid var(--line-input); color: var(--mute); font-size: 10px; font-style: normal;
  font-weight: 500; cursor: help; flex: none; line-height: 1; }}
.ql-tip:hover, .ql-tip:focus {{ border-color: var(--primary); color: var(--primary); outline: none; }}
.ql-tip-body {{ visibility: hidden; opacity: 0; position: absolute; top: 22px; left: -10px; z-index: 1000; width: 270px;
  background: var(--canvas); color: var(--ink-2); border: 1px solid var(--line); border-radius: 8px; box-shadow: var(--shadow-2);
  padding: 10px 12px; font-size: 13px; font-weight: 400; line-height: 1.5; letter-spacing: 0; text-align: left;
  white-space: normal; transition: opacity 0.12s ease; pointer-events: none; text-transform: none; }}
.ql-tip.right .ql-tip-body {{ left: auto; right: -10px; }}
.ql-tip:hover .ql-tip-body, .ql-tip:focus .ql-tip-body {{ visibility: visible; opacity: 1; }}
</style>
"""
