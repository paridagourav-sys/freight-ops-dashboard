from __future__ import annotations

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

THEME = "ledger"

if THEME == "ledger":
    from design.ledger import tokens as _t

    PAPER = _t.PAPER
    PANEL = _t.PANEL
    HAIRLINE = _t.HAIRLINE
    SIENNA = _t.SIENNA
    NAVY = _t.NAVY
    BRASS = _t.BRASS
    PLUM = _t.PLUM
    LINK = _t.LINK

    INK = _t.INK
    MUTED = _t.MUTED
    LINE = _t.AXIS
    SIDEBAR_BG = _t.SIDEBAR
    SIDEBAR_BG2 = "#12151B"

    PWC_ORANGE = _t.SIENNA
    PWC_TANGERINE = _t.NAVY
    PWC_GOLD = _t.BRASS
    PWC_ROSE = _t.PLUM
    PWC_RED = _t.BAD
    PWC_MAROON = "#3E4247"

    PRIMARY = _t.SIENNA
    PRIMARY_2 = _t.NAVY

    GOOD = _t.GOOD
    WARN = _t.WARN
    BAD = _t.BAD
    NEUTRAL = _t.NEUTRAL
    GOOD_INK = _t.GOOD
    WARN_INK = _t.WARN
    BAD_INK = _t.BAD

    RGB_GOOD = _t.RGB_GOOD
    RGB_WARN = _t.RGB_WARN
    RGB_BAD = _t.RGB_BAD
    RGB_DEPOT = _t.RGB_DEPOT

    COLORWAY = _t.COLORWAY

else:
    PWC_ORANGE = "#D04A02"
    PWC_TANGERINE = "#EB8C00"
    PWC_GOLD = "#FFB600"
    PWC_ROSE = "#DB536A"
    PWC_RED = "#E0301E"
    PWC_MAROON = "#A32020"

    SIDEBAR_BG = "#23242C"
    SIDEBAR_BG2 = "#1B1C22"
    INK = "#E8EAED"
    MUTED = "#9AA0AC"
    LINE = "rgba(255,255,255,0.16)"

    PRIMARY = PWC_ORANGE
    PRIMARY_2 = PWC_TANGERINE

    GOOD = "#1F9D57"
    WARN = PWC_TANGERINE
    BAD = PWC_RED
    NEUTRAL = "#9AA1AD"
    GOOD_INK = "#0F7A3D"
    WARN_INK = "#9A5B00"
    BAD_INK = "#B0200F"

    RGB_GOOD = [31, 157, 87]
    RGB_WARN = [235, 140, 0]
    RGB_BAD = [224, 48, 30]
    RGB_DEPOT = [208, 74, 2]

    COLORWAY = [PWC_ORANGE, PWC_TANGERINE, PWC_GOLD, "#7D7D7D",
                PWC_MAROON, PWC_ROSE, "#4A4A4A", PWC_RED]

    PAPER = "#16171D"
    PANEL = "#1E2028"
    HAIRLINE = "rgba(255,255,255,.09)"
    SIENNA = PWC_ORANGE
    NAVY = "#234C6A"
    BRASS = PWC_GOLD
    PLUM = PWC_ROSE
    LINK = "#D4A373"


def _register_plotly_template() -> None:
    if THEME == "ledger":
        grid = "rgba(27,31,38,.07)"
        hover_bg, hover_fg = INK, PAPER
        bar_radius = 0
        seq = [[0, "#EFE9DF"], [1, SIENNA]]
    else:
        grid = "rgba(255,255,255,0.07)"
        hover_bg, hover_fg = "#23242C", "white"
        bar_radius = 6
        seq = [[0, "rgba(208,74,2,0.10)"], [1, PWC_ORANGE]]

    tmpl = go.layout.Template()
    tmpl.layout = go.Layout(
        font=dict(family="Inter, system-ui, sans-serif", size=13, color=INK),
        colorway=COLORWAY,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(t=44, b=20, l=10, r=10),
        xaxis=dict(gridcolor=grid, zeroline=False, linecolor=LINE,
                   ticks="outside", tickcolor=LINE,
                   title_font=dict(size=12, color=MUTED)),
        yaxis=dict(gridcolor=grid, zeroline=False, linecolor=LINE,
                   title_font=dict(size=12, color=MUTED), tickformat="~s"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=1,
                    xanchor="right", bgcolor="rgba(0,0,0,0)",
                    font=dict(size=11, color=MUTED)),
        title=dict(
            font=dict(size=12, color=MUTED, family="Inter, system-ui, sans-serif"),
            x=0, xanchor="left",
            pad=dict(t=0, b=6),
        ),
        hoverlabel=dict(bgcolor=hover_bg, bordercolor=hover_bg,
                        font=dict(family="Inter, sans-serif", size=12,
                                  color=hover_fg)),
        colorscale=dict(sequential=seq),
        separators=".,",
        barcornerradius=bar_radius,
    )
    tmpl.data.bar = [go.Bar(marker=dict(line=dict(width=0)))]
    tmpl.data.scatter = [go.Scatter(line=dict(width=2.5),
                                     marker=dict(line=dict(width=0)))]
    pio.templates["pwc"] = tmpl
    pio.templates.default = "plotly+pwc"


_register_plotly_template()


_CSS_LEDGER = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;1,6..72,400;1,6..72,500&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;700&display=swap');

:root {
  --paper:#F7F6F2; --panel:#FCFBF8; --ink:#1B1F26; --muted:#6C7280;
  --faint:#9AA0A9; --line:#E2DFD7; --row-rule:#ECE8DF; --hover:#F1EEE7;
  --sienna:#C14E20; --navy:#234C6A; --brass:#A8894F; --link:#1F4E79;
  --good:#1E7A46; --warn:#9A6A00; --bad:#B3261E;
  --serif:'Newsreader', Georgia, 'Times New Roman', serif;
  --sidebar:#171B22; --sidebar-2:#12151B;
}

html, body, [class*="css"], .stMarkdown, .stApp { font-family:'Inter', system-ui, sans-serif; }

/* paper ground — flat, no gradients, no glows */
.stApp { background:var(--paper); color:var(--ink); }

/* tabular figures wherever numbers matter */
.kpi-value, .kpi-delta, div[data-testid="stMetricValue"],
div[data-testid="stMetricDelta"], .stDataFrame { font-variant-numeric:tabular-nums; }

/* quiet header strip */
header[data-testid="stHeader"] { background:rgba(247,246,242,.88);
  backdrop-filter:blur(6px); border-bottom:1px solid var(--line); }

.block-container { padding-top:4.2rem; padding-bottom:3rem; max-width:1520px; }

/* headings — serif carries the page */
h1, h2, h3 { color:var(--ink); font-family:var(--serif); font-weight:500;
  letter-spacing:0; }
h2 { font-size:1.5rem; margin-top:.5rem; }
h3 { font-size:1.18rem; }

/* links */
a, .stMarkdown a { color:var(--link); }
a:hover, .stMarkdown a:hover { color:var(--sienna); }

/* ---------------- page header — letterhead, no icon tile ---------------- */
.hero { display:block; margin-bottom:2px; }
.hero-icon { display:none; }
.hero-title { font-family:var(--serif); font-size:2.1rem; font-weight:500;
  color:var(--ink); line-height:1.1; }
.hero-sub { font-size:.9rem; color:var(--muted); margin-top:5px; max-width:80ch; }
.hero-rule { height:0; border:0; border-top:1px solid var(--line);
  margin:14px 0 20px 0; }

/* ---------------- KPI entry (unboxed) ----------------
   The .kpi element keeps its class + inline color (status accent) from
   lib/widgets.py, but sheds the card chrome: hairline above, serif numeral,
   3px left rule only when the status colour is non-transparent. */
.kpi { position:relative; border:0; border-top:1px solid var(--line);
  border-left:3px solid currentColor; border-radius:0;
  padding:12px 2px 10px 14px; background:transparent; height:100%;
  box-shadow:none; transition:none; }
.kpi::before { content:none; }
.kpi:hover { transform:none; box-shadow:none; }
.kpi-label { font-size:.68rem; color:var(--muted); text-transform:uppercase;
  letter-spacing:.12em; font-weight:600; }
.kpi-value { font-family:var(--serif); font-size:1.9rem; font-weight:500;
  color:var(--ink); margin-top:6px; line-height:1.05; letter-spacing:0; }
.kpi-delta { font-size:.8rem; margin-top:5px; font-weight:600; }
.kpi-sub { font-size:.74rem; color:var(--muted); margin-top:5px; }
.kpi.hero .kpi-value { font-size:2.7rem; }
.kpi.hero .kpi-value::after { content:""; display:block; width:26px;
  border-top:2px solid var(--sienna); margin-top:9px; }

/* ---------------- stamp tags (were pills) ---------------- */
.pill { padding:2px 10px; border-radius:3px; font-size:.66rem; font-weight:600;
  display:inline-flex; align-items:center; gap:6px; line-height:1.7;
  text-transform:uppercase; letter-spacing:.08em; border:1px solid currentColor; }
.pill::before { content:""; width:5px; height:5px; border-radius:50%;
  background:currentColor; flex:none; }

/* ---------------- takeaway — italic serif aside ---------------- */
.takeaway { display:flex; align-items:flex-start; gap:8px; margin:8px 0 2px 0;
  padding:2px 0 2px 14px; border-left:2px solid var(--sienna); border-radius:0;
  background:transparent; font-family:var(--serif); font-style:italic;
  font-size:.95rem; color:#3A3F47; line-height:1.5; }
.takeaway .tk-ico { display:none; }
.takeaway.good { border-left-color:var(--good); }
.takeaway.warn { border-left-color:var(--warn); }
.takeaway.bad  { border-left-color:var(--bad); background:transparent; }
.takeaway b { font-weight:600; }

/* ---------------- attention cards → file notes ---------------- */
.pov-card { border:1px solid var(--line); background:var(--panel);
  border-radius:3px; padding:0; margin:12px 0; box-shadow:none; overflow:hidden; }
.pov-card:hover { box-shadow:none; }
.pov-diagnosis { background:transparent; border-bottom:1px solid var(--row-rule);
  padding:15px 18px; }
.pov-section-label { font-size:.66rem; font-weight:600; letter-spacing:.12em;
  text-transform:uppercase; color:var(--warn); margin-bottom:6px; }
.pov-section-text { font-size:.95rem; color:var(--ink); line-height:1.5;
  font-weight:400; }
.pov-action { background:transparent; padding:15px 18px;
  border-bottom:1px solid var(--row-rule); }
.pov-action .pov-section-label { color:var(--good); }
.pov-impact { background:transparent; padding:13px 18px; border-top:0; }
.pov-impact-label { font-size:.64rem; font-weight:600; letter-spacing:.12em;
  text-transform:uppercase; color:var(--muted); margin-bottom:4px; }
.pov-impact-text { font-size:.88rem; color:var(--muted); line-height:1.45; }

/* st.metric — unboxed like the KPI entry */
div[data-testid="stMetric"] { background:transparent; border:0;
  border-top:1px solid var(--line); border-radius:0; padding:12px 4px 10px 4px;
  box-shadow:none; transition:none; }
div[data-testid="stMetric"]:hover { box-shadow:none; transform:none; }
div[data-testid="stMetricLabel"] p, div[data-testid="stMetriclabel"] p {
  color:var(--muted); font-weight:600; text-transform:uppercase;
  letter-spacing:.12em; font-size:.68rem; }
div[data-testid="stMetricValue"] { color:var(--ink); font-family:var(--serif);
  font-weight:500; letter-spacing:0; }

/* tabs — text only, sienna underline on the active tab */
.stTabs [data-baseweb="tab-list"] { gap:16px; border-bottom:1px solid var(--line); }
.stTabs [data-baseweb="tab"] { border-radius:0; padding:7px 2px;
  font-weight:600; color:var(--muted); background:transparent;
  transition:color 120ms ease-out; }
.stTabs [data-baseweb="tab"]:hover { background:transparent; color:var(--ink); }
.stTabs [aria-selected="true"] { color:var(--ink); background:transparent;
  box-shadow:inset 0 -2px 0 var(--sienna); }

/* ---------------- the ink spine (sidebar) ---------------- */
section[data-testid="stSidebar"] { background:
  linear-gradient(180deg,var(--sidebar-2) 0%, var(--sidebar) 20%);
  border-right:1px solid #10131A; }
section[data-testid="stSidebar"] .block-container { padding-top:1.1rem; }
section[data-testid="stSidebar"] .stMarkdown,
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p,
section[data-testid="stSidebar"] label, section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] .stCaption, section[data-testid="stSidebar"] span {
  color:#C9CDD5 !important; }
section[data-testid="stSidebar"] hr { border-color:#262B35; }

/* brand block — serif wordmark, no glowing tile */
.sb-brand { display:flex; align-items:center; gap:11px; padding:4px 2px 14px 2px; }
.sb-logo { width:40px; height:40px; border-radius:3px; display:flex; flex:none;
  align-items:center; justify-content:center; font-size:19px;
  background:#1D222B; border:1px solid #262B35; color:#F5F3EE;
  box-shadow:none; }
.sb-name { font-family:var(--serif); font-weight:500; font-size:1.1rem;
  color:#F5F3EE !important; line-height:1.05; letter-spacing:.02em; }
.sb-tag { font-size:.62rem; color:var(--brass) !important; margin-top:3px;
  text-transform:uppercase; letter-spacing:.18em; }
.sb-section { font-size:.66rem !important; letter-spacing:.14em;
  text-transform:uppercase; color:#9FB4D6 !important; font-weight:600;
  margin:.3rem 0 .15rem 0; }

/* sidebar inputs: light surfaces so their dark text stays readable */
section[data-testid="stSidebar"] div[data-baseweb="select"] > div,
section[data-testid="stSidebar"] .stTextInput input,
section[data-testid="stSidebar"] .stDateInput input,
section[data-testid="stSidebar"] .stNumberInput input {
  background:#FCFBF8 !important; border-radius:3px !important;
  border:1px solid #3A3F4A !important; }
section[data-testid="stSidebar"] div[data-baseweb="select"] * { color:#1B1F26 !important; }
section[data-testid="stSidebar"] [role="radiogroup"] label p { color:#E6E8EE !important; }

/* nav links */
section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a {
  border-radius:0; margin:1px 6px; transition:background 120ms ease-out; }
section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a span { color:#AEB4BF !important; }
section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a:hover { background:#1D222B; }
section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a:hover span { color:#fff !important; }
section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a[aria-current="page"] {
  background:#1D222B; box-shadow:inset 3px 0 0 var(--sienna); }
section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a[aria-current="page"] span {
  color:#fff !important; font-weight:600; }

/* buttons — solid sienna primary, hairline secondary; no glow, no pulse */
.stButton button, .stDownloadButton button { border-radius:4px; font-weight:600;
  border:1px solid var(--line); background:var(--panel); color:var(--ink);
  transition:border-color 120ms ease-out, background 120ms ease-out; }
.stButton button:hover, .stDownloadButton button:hover {
  border-color:var(--ink); box-shadow:none; }
.stButton button:active, .stDownloadButton button:active { transform:none; }
.stButton button[kind="primary"], .stDownloadButton button[kind="primary"] {
  background:var(--sienna); border:1px solid var(--sienna); color:#F9F8F4;
  box-shadow:none; }
.stButton button[kind="primary"]:hover, .stDownloadButton button[kind="primary"]:hover {
  background:#A94218; border-color:#A94218; box-shadow:none; }

/* inputs in main area */
div[data-baseweb="select"] > div, .stTextInput input, .stNumberInput input {
  border-radius:3px !important; }

/* sliders */
.stSlider [data-baseweb="slider"] [role="slider"] { background:var(--sienna) !important; }

/* ---------------- ledger dataframes ---------------- */
div[data-testid="stDataFrame"] { border:1px solid var(--line); border-radius:3px;
  overflow:hidden; box-shadow:none; background:var(--panel); transition:none; }
div[data-testid="stDataFrame"]:hover { box-shadow:none; }
div[data-testid="stDataFrame"] > div { background:transparent !important; }

/* headers: small caps over a double rule — no colour band */
div[data-testid="stDataFrame"] thead { background:transparent !important; }
div[data-testid="stDataFrame"] thead th {
  background:var(--panel) !important;
  border-bottom:3px double var(--ink) !important;
  color:var(--muted) !important; font-weight:600 !important;
  font-size:.68rem !important; letter-spacing:.12em !important;
  text-transform:uppercase !important; padding:10px 14px !important;
  text-align:left !important; }

/* rows: hairline rules, no zebra, paper-shade hover */
div[data-testid="stDataFrame"] tbody tr {
  border-bottom:1px solid var(--row-rule) !important; transition:none; }
div[data-testid="stDataFrame"] tbody tr:nth-child(odd),
div[data-testid="stDataFrame"] tbody tr:nth-child(even) {
  background:transparent !important; }
div[data-testid="stDataFrame"] tbody tr:hover {
  background:var(--hover) !important; }

div[data-testid="stDataFrame"] td {
  padding:10px 14px !important; color:var(--ink) !important;
  font-size:.9rem !important; border:none !important;
  vertical-align:middle !important; }
div[data-testid="stDataFrame"] td a { color:var(--link) !important; }
div[data-testid="stDataFrame"] td a:hover { color:var(--sienna) !important;
  text-decoration:underline; }

div[data-testid="stDataFrame"] [role="grid"]::-webkit-scrollbar { height:8px; }
div[data-testid="stDataFrame"] [role="grid"]::-webkit-scrollbar-thumb {
  background:#D3CFC5; border-radius:4px; }
div[data-testid="stDataFrame"] [role="grid"]::-webkit-scrollbar-thumb:hover {
  background:#C2BDB1; }

div[data-testid="stExpander"] { border:1px solid var(--line); border-radius:3px;
  box-shadow:none; background:var(--panel); transition:none; }
div[data-testid="stExpander"][open] { box-shadow:none; }

div[data-testid="stAlert"] { border-radius:3px; }

hr { margin:1.1rem 0; border-color:var(--line); }

/* ---------------- sidebar data-state status badge ---------------- */
.sb-status { display:flex; align-items:center; gap:8px; padding:9px 12px;
  border-radius:3px; background:#1D222B; font-size:.72rem; color:#9AA0AC;
  margin-top:6px; }
.sb-status-dot { width:7px; height:7px; border-radius:50%; flex:none;
  box-shadow:0 0 0 2px rgba(255,255,255,.12); }

/* ---------------- section card ---------------- */
.section-card { background:var(--panel); border:1px solid var(--line);
  border-radius:3px; padding:20px 22px; margin:8px 0; box-shadow:none; }

/* ---------------- home page navigation cards ---------------- */
.nav-card { background:var(--panel); border:1px solid var(--line);
  border-top:1px solid var(--line); border-radius:3px;
  padding:18px 18px 12px 18px; margin-bottom:8px; box-shadow:none;
  min-height:138px; transition:border-color 120ms ease-out; }
@media (hover: hover) and (pointer: fine) {
  .nav-card:hover { transform:none; box-shadow:none; border-color:var(--ink); }
}
.nav-card-icon { font-size:1.5rem; margin-bottom:8px; }
.nav-card-label { font-size:.62rem; text-transform:uppercase; letter-spacing:.14em;
  color:var(--muted); font-weight:600; margin-bottom:2px; }
.nav-card-title { font-family:var(--serif); font-size:1.05rem; font-weight:500;
  color:var(--ink); margin-bottom:6px; line-height:1.2; }
.nav-card-desc { font-size:.82rem; color:var(--muted); line-height:1.45; }

/* ---------------- pill-selector widgets (st.pills) ----------------
   Outline chips; the selected chip is a stamp pressed down: solid ink,
   paper text. Covers button and radio-role markup across Streamlit versions. */
div[data-testid="stPills"] { gap:8px !important; row-gap:8px !important; }
div[data-testid="stPills"] button,
div[data-testid="stPills"] [role="radio"] {
  border-radius:3px !important; border:1px solid var(--line) !important;
  background:transparent !important; color:var(--ink) !important;
  font-weight:600 !important; font-size:.78rem !important;
  padding:5px 14px !important; min-height:0 !important;
  transition:border-color 120ms ease-out, background 120ms ease-out !important; }
div[data-testid="stPills"] button:hover,
div[data-testid="stPills"] [role="radio"]:hover {
  background:var(--hover) !important; border-color:var(--ink) !important; }
div[data-testid="stPills"] button[aria-checked="true"],
div[data-testid="stPills"] button[aria-pressed="true"],
div[data-testid="stPills"] [role="radio"][aria-checked="true"] {
  background:var(--ink) !important; border-color:var(--ink) !important;
  color:var(--paper) !important; box-shadow:none !important; }

/* ---------------- vehicle dispatch manifest — the ledger board ---------------- */
.manifest-summary { display:flex; gap:8px; flex-wrap:wrap; margin:10px 0 12px 0; }
.manifest-badge { padding:3px 11px; border-radius:3px; font-size:.68rem;
  font-weight:600; display:inline-flex; align-items:center; gap:6px;
  text-transform:uppercase; letter-spacing:.08em; border:1px solid currentColor; }
.manifest { border:1px solid var(--line); border-radius:3px; overflow:hidden;
  background:var(--panel); box-shadow:none; }
.manifest-scroll { max-height:440px; overflow-y:auto; }
.manifest-row { display:grid; grid-template-columns:1.3fr 2.4fr 1fr 2.2fr;
  align-items:center; gap:12px; padding:10px 16px;
  border-bottom:1px solid var(--row-rule); transition:background 120ms ease-out; }
.manifest-row:last-child { border-bottom:none; }
.manifest-row:hover { background:var(--hover); }
.manifest-row.header { background:var(--panel);
  border-bottom:3px double var(--ink); font-size:.64rem; text-transform:uppercase;
  letter-spacing:.12em; font-weight:600; color:var(--muted); }
.manifest-row.header:hover { background:var(--panel); }
.manifest-plate { font-family:'JetBrains Mono', 'SFMono-Regular', Consolas, monospace;
  font-weight:600; font-size:.76rem; letter-spacing:.02em; color:var(--ink);
  background:transparent; border:1px solid #C9C4B8; border-radius:2px;
  padding:3px 8px; display:inline-block; }
.manifest-client { color:var(--muted); font-size:.85rem; overflow:hidden;
  text-overflow:ellipsis; white-space:nowrap; }
.manifest-km { font-variant-numeric:tabular-nums; font-weight:600; color:var(--ink);
  font-size:.87rem; text-align:right; }
.manifest-empty { padding:30px 20px; text-align:center; color:var(--muted);
  font-size:.9rem; }

.manifest.rollcall .manifest-row { grid-template-columns:1.1fr 1.5fr 2.7fr 1.5fr; }

/* ---------------- fleet split bar ---------------- */
.fleetbar { display:flex; width:100%; height:34px; border-radius:4px;
  overflow:hidden; border:1px solid var(--line); box-shadow:none; }
.fleetbar-seg { display:flex; align-items:center; justify-content:center;
  font-size:.78rem; font-weight:700; color:#fff;
  text-shadow:0 1px 1px rgba(0,0,0,.35); min-width:0; transition:none; }
.fleetbar-legend { display:flex; flex-wrap:wrap; gap:6px 16px; margin:8px 0 2px; }
.fleetbar-key { display:inline-flex; align-items:center; gap:6px;
  font-size:.76rem; color:var(--muted); font-weight:600; }
.fleetbar-dot { width:10px; height:10px; border-radius:2px; display:inline-block;
  flex:none; }

/* ---------------- use-case library badges ---------------- */
.uc-badge-live { background:rgba(30,122,70,.08); color:var(--good);
  border:1px solid var(--good); padding:2px 9px; border-radius:3px;
  font-size:.66rem; font-weight:600; display:inline-block;
  text-transform:uppercase; letter-spacing:.08em; }
.uc-badge-doc { background:transparent; color:var(--muted);
  border:1px solid var(--line); padding:2px 9px; border-radius:3px;
  font-size:.66rem; font-weight:600; display:inline-block;
  text-transform:uppercase; letter-spacing:.08em; }

/* ---------------- drill-down page links — quiet solid buttons ---------------- */
[class*="st-key-navbtn"] [data-testid="stPageLink"] a {
  background:var(--sienna); border-radius:4px; padding:0.6rem 0.9rem;
  justify-content:center; box-shadow:none;
  transition:background .12s ease; animation:none; }
[class*="st-key-navbtn"] [data-testid="stPageLink"] a:hover {
  transform:none; box-shadow:none; background:#A94218; animation:none; }
[class*="st-key-navbtn"] [data-testid="stPageLink"] a p,
[class*="st-key-navbtn"] [data-testid="stPageLink"] a span {
  color:#F9F8F4 !important; font-weight:600; }

/* scrollbars */
::-webkit-scrollbar { width:10px; height:10px; }
::-webkit-scrollbar-thumb { background:#D3CFC5; border-radius:10px;
  border:2px solid transparent; background-clip:content-box; }
::-webkit-scrollbar-thumb:hover { background:#C2BDB1; background-clip:content-box; }

@media (prefers-reduced-motion: reduce) {
  * { transition-duration:0.01ms !important; animation-duration:0.01ms !important; }
}
</style>
"""


_CSS_PWC = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;700&display=swap');

:root {
  --ink:#E8EAED; --muted:#9AA0AC; --line:rgba(255,255,255,.09); --line-soft:rgba(255,255,255,.05);
  --pwc:#D04A02; --pwc-2:#EB8C00; --pwc-gold:#FFB600;
  --surface:#1E2028; --sidebar:#23242C; --sidebar-2:#1B1C22;
  --card:linear-gradient(180deg, rgba(255,255,255,.055), rgba(255,255,255,.022));
  --good:#1F9D57; --warn:#EB8C00; --bad:#E0301E;
  --shadow-sm:0 1px 2px rgba(0,0,0,.30);
  --shadow-md:0 8px 22px rgba(0,0,0,.38);
  --shadow-lg:0 16px 40px rgba(0,0,0,.50);
  --radius:16px;
}

html, body, [class*="css"], .stMarkdown, .stApp { font-family:'Inter', system-ui, sans-serif; }

.stApp { background:
   radial-gradient(1100px 560px at 6% -12%, rgba(208,74,2,.13) 0%, transparent 54%),
   radial-gradient(960px 520px at 112% -6%, rgba(235,140,0,.08) 0%, transparent 50%),
   #16171D; }

.kpi-value, .kpi-delta, div[data-testid="stMetricValue"],
div[data-testid="stMetricDelta"], .stDataFrame { font-variant-numeric:tabular-nums; }

header[data-testid="stHeader"] { background:rgba(20,21,27,.82);
  backdrop-filter:blur(6px);
  border-bottom:3px solid transparent;
  border-image:linear-gradient(90deg,var(--pwc),var(--pwc-2) 45%,var(--pwc-gold) 75%,transparent) 1; }

.block-container { padding-top:4.5rem; padding-bottom:3rem; max-width:1520px; }

h1, h2, h3 { color:var(--ink); font-weight:700; letter-spacing:-0.015em; }
h2 { font-size:1.24rem; margin-top:.4rem; }
h3 { font-size:1.05rem; }

.hero { display:flex; align-items:center; gap:16px; margin-bottom:4px; }
.hero-icon { width:58px; height:58px; border-radius:16px; display:flex;
  align-items:center; justify-content:center; font-size:27px; flex:none;
  background:linear-gradient(135deg,var(--pwc),var(--pwc-2)); color:#fff;
  box-shadow:0 8px 20px rgba(208,74,2,.34); }
.hero-title { font-size:1.85rem; font-weight:800; color:var(--ink); line-height:1.08;
  letter-spacing:-0.028em; }
.hero-sub { font-size:.9rem; color:var(--muted); margin-top:4px; max-width:80ch; }
.hero-rule { height:3px; border:0; margin:12px 0 18px 0; border-radius:3px;
  background:linear-gradient(90deg,var(--pwc) 0%, var(--pwc-2) 26%,
            var(--pwc-gold) 46%, transparent 72%); }

.kpi { position:relative; border:1px solid var(--line); border-radius:var(--radius);
  padding:16px 18px 15px 18px; background:var(--card); height:100%; overflow:hidden;
  box-shadow:var(--shadow-sm);
  transition:transform 180ms cubic-bezier(0.23,1,0.32,1), box-shadow 180ms cubic-bezier(0.23,1,0.32,1);
  border-top:3px solid currentColor; }
.kpi::before { content:""; position:absolute; right:-30px; top:-30px;
  width:90px; height:90px; border-radius:50%;
  background:currentColor; opacity:.05; transition:opacity 180ms cubic-bezier(0.23,1,0.32,1); }
.kpi:hover { transform:translateY(-3px); box-shadow:var(--shadow-lg); }
.kpi:hover::before { opacity:.10; }
.kpi-label { font-size:.72rem; color:var(--muted); text-transform:uppercase;
  letter-spacing:.05em; font-weight:700; }
.kpi-value { font-size:1.68rem; font-weight:800; color:var(--ink); margin-top:5px;
  line-height:1.06; letter-spacing:-0.025em; }
.kpi-delta { font-size:.82rem; margin-top:5px; font-weight:600; }
.kpi-sub { font-size:.74rem; color:var(--muted); margin-top:5px; }
.kpi.hero .kpi-value { font-size:2.8rem; font-weight:800; letter-spacing:-0.035em;
  line-height:1.0; }

.pill { padding:2px 11px; border-radius:999px; font-size:.76rem; font-weight:700;
  display:inline-block; line-height:1.6; }

.takeaway { display:flex; align-items:flex-start; gap:8px; margin:6px 0 2px 0;
  padding:8px 12px; border-left:3px solid var(--pwc); border-radius:0;
  background:rgba(255,255,255,.04); font-size:.86rem; color:var(--ink); line-height:1.45; }
.takeaway .tk-ico { flex:none; }
.takeaway.good { border-left-color:var(--good); }
.takeaway.warn { border-left-color:var(--warn); }
.takeaway.bad  { border-left-color:var(--bad);  background:rgba(224,48,30,.12); }
.takeaway b { font-weight:700; }

.pov-card { border:1px solid rgba(208,74,2,.35);
  background:linear-gradient(135deg, rgba(208,74,2,.10) 0%, rgba(208,74,2,.05) 100%);
  border-radius:14px; padding:0; margin:12px 0; box-shadow:var(--shadow-sm);
  overflow:hidden; }
.pov-card:hover { box-shadow:var(--shadow-md); }
.pov-diagnosis { background:rgba(208,74,2,.08); border-bottom:1px solid rgba(208,74,2,.25);
  padding:16px 18px; }
.pov-section-label { font-size:.75rem; font-weight:700; letter-spacing:.05em;
  text-transform:uppercase; color:#F0A93C; margin-bottom:6px; }
.pov-section-text { font-size:.96rem; color:var(--ink); line-height:1.5;
  font-weight:500; }
.pov-action { background:rgba(255,255,255,.02); padding:16px 18px;
  border-bottom:1px solid rgba(208,74,2,.15); }
.pov-action .pov-section-label { color:#3FBE7E; }
.pov-impact { background:rgba(255,255,255,.05); padding:14px 18px;
  border-top:1px solid rgba(208,74,2,.15); }
.pov-impact-label { font-size:.72rem; font-weight:700; letter-spacing:.05em;
  text-transform:uppercase; color:#9CA0AC; margin-bottom:4px; }
.pov-impact-text { font-size:.90rem; color:var(--muted); line-height:1.45; }

div[data-testid="stMetric"] { background:var(--card); border:1px solid var(--line);
  border-top:3px solid var(--pwc); border-radius:var(--radius); padding:15px 17px;
  box-shadow:var(--shadow-sm);
  transition:box-shadow 180ms cubic-bezier(0.23,1,0.32,1), transform 180ms cubic-bezier(0.23,1,0.32,1); }
div[data-testid="stMetric"]:hover { box-shadow:var(--shadow-md); transform:translateY(-2px); }
div[data-testid="stMetricLabel"] p, div[data-testid="stMetriclabel"] p {
  color:var(--muted); font-weight:700; text-transform:uppercase;
  letter-spacing:.06em; font-size:.7rem; }
div[data-testid="stMetricValue"] { color:var(--ink); font-weight:800;
  letter-spacing:-0.02em; }

.stTabs [data-baseweb="tab-list"] { gap:4px; border-bottom:1px solid var(--line); }
.stTabs [data-baseweb="tab"] { border-radius:10px 10px 0 0; padding:7px 16px;
  font-weight:600; color:var(--muted); transition:background 120ms ease-out, color 120ms ease-out; }
.stTabs [data-baseweb="tab"]:hover { background:rgba(208,74,2,.14); color:var(--ink); }
.stTabs [aria-selected="true"] { color:var(--pwc-2); background:rgba(208,74,2,.20);
  box-shadow:inset 0 -2px 0 var(--pwc); }

section[data-testid="stSidebar"] { background:
  linear-gradient(180deg,var(--sidebar-2) 0%, var(--sidebar) 22%);
  border-right:1px solid #15161B; }
section[data-testid="stSidebar"] .block-container { padding-top:1.1rem; }
section[data-testid="stSidebar"] .stMarkdown,
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p,
section[data-testid="stSidebar"] label, section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] .stCaption, section[data-testid="stSidebar"] span {
  color:#D7DAE2 !important; }
section[data-testid="stSidebar"] hr { border-color:#34353F; }

.sb-brand { display:flex; align-items:center; gap:11px; padding:4px 2px 14px 2px; }
.sb-logo { width:42px; height:42px; border-radius:12px; display:flex; flex:none;
  align-items:center; justify-content:center; font-size:21px;
  background:linear-gradient(135deg,var(--pwc),var(--pwc-2)); color:#fff;
  box-shadow:0 6px 16px rgba(208,74,2,.40); }
.sb-name { font-weight:800; font-size:1.05rem; color:#fff !important; line-height:1.05;
  letter-spacing:-0.015em; }
.sb-tag { font-size:.69rem; color:#9CA0AC !important; margin-top:2px; }
.sb-section { font-size:.74rem !important; letter-spacing:.03em;
  color:#FFB37A !important; font-weight:600; margin:.3rem 0 .15rem 0; }

section[data-testid="stSidebar"] div[data-baseweb="select"] > div,
section[data-testid="stSidebar"] .stTextInput input,
section[data-testid="stSidebar"] .stDateInput input,
section[data-testid="stSidebar"] .stNumberInput input {
  background:rgba(255,255,255,.94) !important; border-radius:10px !important;
  border:1px solid #3A3B45 !important; }
section[data-testid="stSidebar"] div[data-baseweb="select"] * { color:#1F2330 !important; }
section[data-testid="stSidebar"] [role="radiogroup"] label p { color:#E6E8EE !important; }

section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a {
  border-radius:10px; margin:1px 6px; transition:background 120ms cubic-bezier(0.23,1,0.32,1); }
section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a span { color:#C9CDD7 !important; }
section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a:hover { background:#2E2F39; }
section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a:hover span { color:#fff !important; }
section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a[aria-current="page"] {
  background:linear-gradient(90deg,rgba(208,74,2,.26),rgba(208,74,2,.06));
  box-shadow:inset 3px 0 0 var(--pwc); }
section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a[aria-current="page"] span {
  color:#fff !important; font-weight:600; }

.stButton button, .stDownloadButton button { border-radius:11px; font-weight:600;
  border:1px solid rgba(255,255,255,.14);
  transition:transform 140ms cubic-bezier(0.23,1,0.32,1), box-shadow 140ms cubic-bezier(0.23,1,0.32,1); }
.stButton button:hover, .stDownloadButton button:hover { box-shadow:var(--shadow-md); }
.stButton button:active, .stDownloadButton button:active { transform:scale(0.97); box-shadow:none; }
.stButton button[kind="primary"], .stDownloadButton button[kind="primary"] {
  background:linear-gradient(135deg,var(--pwc),var(--pwc-2)); border:0; color:#fff;
  box-shadow:0 6px 16px rgba(208,74,2,.32); }
.stButton button[kind="primary"]:hover, .stDownloadButton button[kind="primary"]:hover {
  box-shadow:0 8px 22px rgba(208,74,2,.42); }
.stButton button[kind="primary"]:active, .stDownloadButton button[kind="primary"]:active {
  box-shadow:none; }

div[data-baseweb="select"] > div, .stTextInput input, .stNumberInput input {
  border-radius:11px !important; }

.stSlider [data-baseweb="slider"] [role="slider"] { background:var(--pwc) !important; }

div[data-testid="stDataFrame"] { border:1px solid var(--line); border-radius:13px;
  overflow:hidden; box-shadow:var(--shadow-sm); background:var(--card);
  transition:box-shadow 150ms ease-out; }
div[data-testid="stDataFrame"]:hover { box-shadow:var(--shadow-md); }
div[data-testid="stDataFrame"] > div { background:transparent !important; }
div[data-testid="stDataFrame"] thead { background:rgba(208,74,2,.12) !important; }
div[data-testid="stDataFrame"] thead th {
  background:linear-gradient(180deg, rgba(208,74,2,.14) 0%, rgba(208,74,2,.08) 100%) !important;
  border-bottom:2px solid rgba(208,74,2,.25) !important;
  color:var(--ink) !important; font-weight:700 !important;
  font-size:.80rem !important; letter-spacing:.04em !important;
  text-transform:uppercase !important; padding:12px 14px !important;
  text-align:left !important; }
div[data-testid="stDataFrame"] tbody tr {
  border-bottom:1px solid rgba(255,255,255,.05) !important;
  transition:background-color 120ms ease-out; }
div[data-testid="stDataFrame"] tbody tr:nth-child(odd) {
  background:rgba(255,255,255,.02) !important; }
div[data-testid="stDataFrame"] tbody tr:nth-child(even) {
  background:rgba(255,255,255,.01) !important; }
div[data-testid="stDataFrame"] tbody tr:hover {
  background:rgba(208,74,2,.10) !important; }
div[data-testid="stDataFrame"] td {
  padding:11px 14px !important; color:var(--ink) !important;
  font-size:.92rem !important; border:none !important;
  vertical-align:middle !important; }
div[data-testid="stDataFrame"] td a { color:#D4A373 !important; }
div[data-testid="stDataFrame"] td a:hover { color:#EB8C00 !important; text-decoration:underline; }
div[data-testid="stDataFrame"] [role="grid"]::-webkit-scrollbar { height:8px; }
div[data-testid="stDataFrame"] [role="grid"]::-webkit-scrollbar-thumb {
  background:rgba(255,255,255,.18); border-radius:4px; }
div[data-testid="stDataFrame"] [role="grid"]::-webkit-scrollbar-thumb:hover {
  background:rgba(255,255,255,.28); }

div[data-testid="stExpander"] { border:1px solid var(--line); border-radius:14px;
  box-shadow:var(--shadow-sm); background:rgba(255,255,255,.03);
  transition:box-shadow 150ms ease-out; }
div[data-testid="stExpander"][open] { box-shadow:var(--shadow-md); }

div[data-testid="stAlert"] { border-radius:12px; }

hr { margin:1.1rem 0; border-color:var(--line); }

.sb-status { display:flex; align-items:center; gap:8px; padding:9px 12px;
  border-radius:10px; background:rgba(255,255,255,.07);
  font-size:.72rem; color:#9CA0AC; margin-top:6px; }
.sb-status-dot { width:7px; height:7px; border-radius:50%; flex:none;
  box-shadow:0 0 0 2px rgba(255,255,255,.15); }

.section-card { background:var(--card); border:1px solid var(--line);
  border-radius:var(--radius); padding:20px 22px; margin:8px 0;
  box-shadow:var(--shadow-sm); }

.nav-card { background:var(--card); border:1px solid var(--line);
  border-top:3px solid var(--pwc); border-radius:var(--radius);
  padding:18px 18px 12px 18px; margin-bottom:8px;
  box-shadow:var(--shadow-sm); min-height:138px;
  transition:transform 160ms cubic-bezier(0.23,1,0.32,1), box-shadow 160ms cubic-bezier(0.23,1,0.32,1); }
@media (hover: hover) and (pointer: fine) {
  .nav-card:hover { transform:translateY(-3px); box-shadow:var(--shadow-md); }
}
.nav-card-icon { font-size:1.75rem; margin-bottom:8px; }
.nav-card-label { font-size:.67rem; text-transform:uppercase; letter-spacing:.09em;
  color:var(--muted); font-weight:700; margin-bottom:2px; }
.nav-card-title { font-size:1.0rem; font-weight:700; color:var(--ink);
  margin-bottom:6px; line-height:1.2; }
.nav-card-desc { font-size:.82rem; color:var(--muted); line-height:1.45; }

div[data-testid="stPills"] { gap:8px !important; row-gap:8px !important; }
div[data-testid="stPills"] button,
div[data-testid="stPills"] [role="radio"] {
  border-radius:999px !important; border:1px solid var(--line) !important;
  background:rgba(255,255,255,.045) !important; color:var(--ink) !important;
  font-weight:600 !important; font-size:.82rem !important;
  padding:6px 15px !important; min-height:0 !important;
  transition:background 140ms ease-out, border-color 140ms ease-out,
             box-shadow 140ms ease-out !important; }
div[data-testid="stPills"] button:hover,
div[data-testid="stPills"] [role="radio"]:hover {
  background:rgba(208,74,2,.16) !important; border-color:rgba(208,74,2,.40) !important; }
div[data-testid="stPills"] button[aria-checked="true"],
div[data-testid="stPills"] button[aria-pressed="true"],
div[data-testid="stPills"] [role="radio"][aria-checked="true"] {
  background:linear-gradient(135deg,var(--pwc),var(--pwc-2)) !important;
  border-color:transparent !important; color:#fff !important;
  box-shadow:0 4px 12px rgba(208,74,2,.34) !important; }

.manifest-summary { display:flex; gap:8px; flex-wrap:wrap; margin:10px 0 12px 0; }
.manifest-badge { padding:4px 12px; border-radius:999px; font-size:.76rem;
  font-weight:700; display:inline-flex; align-items:center; gap:6px;
  border:1px solid rgba(255,255,255,.08); }
.manifest { border:1px solid var(--line); border-radius:var(--radius);
  overflow:hidden; background:var(--card); box-shadow:var(--shadow-sm); }
.manifest-scroll { max-height:440px; overflow-y:auto; }
.manifest-row { display:grid; grid-template-columns:1.3fr 2.4fr 1fr 2.2fr;
  align-items:center; gap:12px; padding:10px 16px;
  border-bottom:1px solid var(--line-soft); transition:background 120ms ease-out; }
.manifest-row:last-child { border-bottom:none; }
.manifest-row:hover { background:rgba(208,74,2,.08); }
.manifest-row.header { background:linear-gradient(180deg, rgba(208,74,2,.14) 0%,
  rgba(208,74,2,.08) 100%); font-size:.71rem; text-transform:uppercase;
  letter-spacing:.05em; font-weight:700; color:var(--muted); }
.manifest-plate { font-family:'JetBrains Mono', 'SFMono-Regular', Consolas, monospace;
  font-weight:700; font-size:.80rem; letter-spacing:.01em; color:var(--ink);
  background:rgba(255,255,255,.06); border:1px solid var(--line); border-radius:6px;
  padding:3px 8px; display:inline-block; }
.manifest-client { color:var(--muted); font-size:.85rem; overflow:hidden;
  text-overflow:ellipsis; white-space:nowrap; }
.manifest-km { font-variant-numeric:tabular-nums; font-weight:700; color:var(--ink);
  font-size:.87rem; text-align:right; }
.manifest-empty { padding:30px 20px; text-align:center; color:var(--muted); font-size:.9rem; }

.manifest.rollcall .manifest-row { grid-template-columns:1.1fr 1.5fr 2.7fr 1.5fr; }

.fleetbar { display:flex; width:100%; height:36px; border-radius:9px;
  overflow:hidden; border:1px solid var(--line); box-shadow:var(--shadow-sm); }
.fleetbar-seg { display:flex; align-items:center; justify-content:center;
  font-size:.8rem; font-weight:800; color:#fff;
  text-shadow:0 1px 2px rgba(0,0,0,.5); min-width:0;
  transition:filter 120ms ease-out; }
.fleetbar-seg:hover { filter:brightness(1.15); }
.fleetbar-legend { display:flex; flex-wrap:wrap; gap:6px 16px; margin:8px 0 2px; }
.fleetbar-key { display:inline-flex; align-items:center; gap:6px;
  font-size:.78rem; color:var(--muted); font-weight:600; }
.fleetbar-dot { width:10px; height:10px; border-radius:3px; display:inline-block;
  flex:none; }

.uc-badge-live { background:rgba(31,157,87,.18); color:#7FE0A8; padding:2px 9px;
  border-radius:999px; font-size:.72rem; font-weight:700; display:inline-block; }
.uc-badge-doc { background:rgba(255,255,255,.08); color:#9AA0AC; padding:2px 9px;
  border-radius:999px; font-size:.72rem; font-weight:700; display:inline-block; }

[class*="st-key-navbtn"] [data-testid="stPageLink"] a {
  background:linear-gradient(135deg, #D04A02 0%, #EB8C00 100%);
  border-radius:10px; padding:0.6rem 0.9rem; justify-content:center;
  box-shadow:0 2px 8px rgba(208,74,2,.28);
  transition:transform .15s ease, box-shadow .15s ease;
  animation:navbtn-pulse 2.2s ease-in-out infinite; }
[class*="st-key-navbtn"] [data-testid="stPageLink"] a:hover {
  transform:translateY(-2px); box-shadow:0 6px 18px rgba(208,74,2,.45);
  animation:none; }
[class*="st-key-navbtn"] [data-testid="stPageLink"] a p,
[class*="st-key-navbtn"] [data-testid="stPageLink"] a span {
  color:#fff !important; font-weight:600; }
@keyframes navbtn-pulse {
  0%,100% { box-shadow:0 2px 8px rgba(208,74,2,.28); }
  50%     { box-shadow:0 5px 18px rgba(235,140,0,.58); } }

::-webkit-scrollbar { width:10px; height:10px; }
::-webkit-scrollbar-thumb { background:rgba(255,255,255,.16); border-radius:10px;
  border:2px solid transparent; background-clip:content-box; }
::-webkit-scrollbar-thumb:hover { background:rgba(255,255,255,.26); background-clip:content-box; }

@media (prefers-reduced-motion: reduce) {
  * { transition-duration:0.01ms !important; animation-duration:0.01ms !important; }
  .kpi, div[data-testid="stMetric"], .nav-card { transform:none !important; }
}
</style>
"""


def inject_global_css() -> None:
    st.markdown(_CSS_LEDGER if THEME == "ledger" else _CSS_PWC,
                unsafe_allow_html=True)


def page_header(icon: str, title: str, subtitle: str) -> None:
    if THEME == "ledger":
        st.markdown(
            f"""<div class="hero">
                  <div>
                    <div class="hero-title">{title}</div>
                    <div class="hero-sub">{subtitle}</div>
                  </div>
                </div>
                <hr class="hero-rule"/>""",
            unsafe_allow_html=True,
        )
        return
    st.markdown(
        f"""<div class="hero">
              <div class="hero-icon">{icon}</div>
              <div>
                <div class="hero-title">{title}</div>
                <div class="hero-sub">{subtitle}</div>
              </div>
            </div>
            <hr class="hero-rule"/>""",
        unsafe_allow_html=True,
    )
