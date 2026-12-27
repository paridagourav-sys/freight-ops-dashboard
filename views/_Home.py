"""Home: fleet network map, headline figures and next steps."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from lib import charts, echarts, geo, fleet_data, targets, theme
from lib.format import crore, pct, per_litre
from lib.widgets import kpi_card, pov_callout, takeaway, term_glossary

st.markdown(
    """<style>
    .result-label { font-size:.95rem; font-weight:700; color:var(--ink);
      margin:.2rem 0 .1rem 0; }
    /* command band — the ink masthead: one deliberate dark panel on the paper
       page, echoing the sidebar spine. Serif numerals, brass accents. */
    .cmd-band { position:relative; overflow:hidden; border-radius:3px;
      padding:26px 30px 24px 30px; margin:.2rem 0 1.05rem 0;
      background:linear-gradient(135deg,#12151B 0%, #171B22 60%, #1B212C 100%); }
    .cmd-band::after { content:""; position:absolute; inset:0; border-radius:3px;
      border:1px solid rgba(255,255,255,.06); pointer-events:none; }
    .cmd-eyebrow { font-size:.68rem; letter-spacing:.22em; text-transform:uppercase;
      color:#C4A76B; font-weight:600; }
    .cmd-title { font-family:var(--serif); font-size:2.2rem; font-weight:500;
      color:#F5F3EE; line-height:1.08; margin:7px 0 6px 0; text-wrap:balance; }
    .cmd-sub { font-size:.96rem; color:#AEB4BF; max-width:64ch; line-height:1.5; }
    .cmd-stats { display:flex; flex-wrap:wrap; gap:14px 38px; margin-top:22px; }
    .cmd-stat { min-width:92px; }
    .cmd-stat-v { font-family:var(--serif); font-size:2rem; font-weight:500;
      color:#EDE7DA; line-height:1; font-variant-numeric:tabular-nums; }
    /* one hero stat so the eye has a single anchor, not five equal numbers */
    .cmd-stat.lead { min-width:128px; }
    .cmd-stat.lead .cmd-stat-v { font-size:3rem; }
    .cmd-stat.lead .cmd-stat-l { color:#C4A76B; }
    .cmd-stat-l { font-size:.68rem; color:#8C93A0; margin-top:7px;
      text-transform:uppercase; letter-spacing:.12em; font-weight:600; }
    .cmd-total { margin-top:16px; padding-top:12px; font-size:.88rem;
      color:#AEB4BF; border-top:1px solid rgba(255,255,255,.09); }
    .cmd-total b { color:#C4A76B; font-variant-numeric:tabular-nums; }
    /* next-moves list — numbered, roomy, so it reads as a plan not a footnote */
    .next-moves li { margin:.45rem 0; line-height:1.5; }
    </style>""",
    unsafe_allow_html=True,
)

_t = fleet_data.trips_by_loading()
if _t.empty:
    st.info(
        'No data found. Run `python -m data.demo_generator` first.',
        icon="📋")
    st.stop()

_fs = fleet_data.fleet_summary()
_idle = fleet_data.idle_summary()
_acc = fleet_data.accounts()
_dsec = fleet_data.delay_by_sector(_t)
_ontime = fleet_data.ontime_pct(_t)
_trips = len(_t)
_dmin, _dmax = _t["date"].min(), _t["date"].max()
_days = max(1, _t["date"].nunique())

_u = fleet_data.unified_tonnage()
_rec_own = float(_u.loc[(_u["channel"] == "Own fleet") & ~_u["estimated"], "mt"].sum())
_rec_hired = float(_u.loc[_u["channel"] == "Hired vehicle", "mt"].sum())
_rec = _rec_own + _rec_hired
_est = float(_u.loc[_u["estimated"], "mt"].sum())
_est_n = int(_u["estimated"].sum())

_fr = fleet_data.load("fuel_real")
for _c in ("litres", "amount_rs", "mileage_kmpl"):
    if _c in _fr.columns:
        _fr[_c] = pd.to_numeric(_fr[_c], errors="coerce")
if not _fr.empty:
    _frw = _fr[(_fr["date"] >= _dmin) & (_fr["date"] <= _dmax)]
    _fuel_spend = float(_frw["amount_rs"].sum())
else:
    _fuel_spend = (fleet_data.fuel_summary() or {}).get("spend", 0.0)

_own_moved = _rec_own + _est
_fuel_per_mt = (_fuel_spend / _own_moved) if _own_moved else 0.0

_est_line = (
    f" · plus <b>~{_est/1000:,.1f}K MT estimated</b> for {_est_n} delivered "
    f"trips with no weight in any sheet (at rated truck capacity) → "
    f"<b>~{(_rec + _est)/1000:,.1f}K MT</b> total, est."
    if _est > 0 else "")

_brand = "EastFreight logistics (demo)"
_datasrc = ("the operator's daily ops data — synthetic in this demo")
st.markdown(
    f"""<div class="cmd-band">
        <div class="cmd-eyebrow">{_brand} · leadership view ·
          {_dmin:%d %b} – {_dmax:%d %b %Y}</div>
        <div class="cmd-title">How the company is doing — in one view.</div>
        <div class="cmd-sub">The headline, what needs attention, the efficiency
        levers to work, and the next moves — all from {_datasrc}.
        Every number reconciles with the Operations pages.</div>
        <div class="cmd-stats">
          <div class="cmd-stat lead"><div class="cmd-stat-v">{_rec/1000:,.1f}K</div>
            <div class="cmd-stat-l">MT moved · recorded</div></div>
          <div class="cmd-stat"><div class="cmd-stat-v">{_ontime:.0f}%</div>
            <div class="cmd-stat-l">on-time</div></div>
          <div class="cmd-stat"><div class="cmd-stat-v">{_fs['active']}/{_fs['fleet_size']}</div>
            <div class="cmd-stat-l">active fleet</div></div>
          <div class="cmd-stat"><div class="cmd-stat-v">{_fs['utilization']:.0f}%</div>
            <div class="cmd-stat-l">utilization</div></div>
          <div class="cmd-stat"><div class="cmd-stat-v">₹{_fuel_per_mt:,.0f}</div>
            <div class="cmd-stat-l">fuel / MT · own fleet</div></div>
        </div>
        <div class="cmd-total">{_trips:,} loaded trips over {_days} loading days ·
          Recorded = {_rec_own/1000:,.1f}K MT own fleet
          ＋ {_rec_hired/1000:,.1f}K MT hired vehicles (every weight counted
          once across the master &amp; Load-Unload sheets){_est_line}
        </div>
       </div>""",
    unsafe_allow_html=True,
)

try:
    import pydeck as pdk

    _flows = geo.trip_lane_flows()
    if not _flows.empty:
        _mx = _flows["trips"].max()
        _flows = _flows.assign(
            w=_flows["trips"] / _mx * 16 + 1.5,
            trips_lbl=_flows["trips"].map(lambda v: f"{v:,.0f}"),
            scolor=_flows["color"].map(lambda c: [c[0], c[1], c[2], 180]),
            tcolor=_flows["color"].map(lambda c: [c[0], c[1], c[2], 70]))
        _nodes = geo.trip_nodes(_flows)
        _plant_nodes = _nodes[_nodes["is_plant"]]
        _dest_nodes = _nodes[~_nodes["is_plant"]]
        _arc = pdk.Layer(
            "ArcLayer", data=_flows,
            get_source_position="[o_lon, o_lat]",
            get_target_position="[d_lon, d_lat]",
            get_source_color="scolor", get_target_color="tcolor",
            get_width="w", get_tilt=12, pickable=True, auto_highlight=True)
        _scat_d = pdk.Layer(
            "ScatterplotLayer", data=_dest_nodes,
            get_position="[lon, lat]", get_fill_color=[124, 141, 166, 190],
            get_radius="1500 + trips * 120", radius_min_pixels=2,
            radius_max_pixels=14, pickable=True)
        _scat_p = pdk.Layer(
            "ScatterplotLayer", data=_plant_nodes,
            get_position="[lon, lat]", get_fill_color=[193, 78, 32, 235],
            get_radius="4000 + trips * 120", radius_min_pixels=6,
            radius_max_pixels=28, stroked=True,
            get_line_color=[247, 246, 242, 230], line_width_min_pixels=1.5,
            pickable=True)
        _txt = pdk.Layer(
            "TextLayer", data=_plant_nodes,
            get_position="[lon, lat]", get_text="disp", get_size=12,
            get_color=[27, 31, 38, 235],
            get_alignment_baseline="'bottom'", get_pixel_offset=[0, -13])
        st.pydeck_chart(pdk.Deck(
            map_style="https://basemaps.cartocdn.com/gl/positron-gl-style/style.json",
            initial_view_state=pdk.ViewState(
                latitude=21.2, longitude=84.2, zoom=5.2, pitch=45),
            layers=[_arc, _scat_d, _scat_p, _txt],
            tooltip={"text": "{o} → {d}\n{trips_lbl} trips"}), height=420)
        _leg = geo.plant_legend(_flows)
        _chips = " ".join(
            "<span style='display:inline-block;margin:2px 12px 2px 0;white-space:nowrap'>"
            f"<span style='display:inline-block;width:10px;height:10px;border-radius:2px;"
            f"background:{hexc};margin-right:5px;vertical-align:middle'></span>"
            f"<span style='font-size:0.8rem;color:#3A3F47'>{lbl} · {tr}</span></span>"
            for lbl, hexc, tr in _leg)
        st.markdown(_chips, unsafe_allow_html=True)
        _m, _tot_f = geo.trip_coverage()
        _cov = (_m / _tot_f * 100) if _tot_f else 0
        st.caption(
            f"Live fleet lane flows from the daily tracker · arc width = **trips** · "
            f"colour = **loading plant** · **{len(_flows)} lanes** "
            f"({_cov:.0f}% of trips mapped; lanes without a recognised place are omitted).")
except Exception:
    st.caption("Network map unavailable in this environment.")

term_glossary()

st.divider()
st.subheader("🎯 What needs your attention")
st.caption("The decisions this period's data is pointing at — each card names the action.")

_issued = 0
if not _dsec.empty and _dsec["delays"].sum() > 0:
    _w = _dsec.iloc[0]
    pov_callout(
        f"{int(_dsec['delays'].sum())} delayed trip(s) this period — worst sector "
        f"<b>{_w['sector']}</b> ({int(_w['delays'])} late of {int(_w['trips'])}).",
        "Review scheduling/loading on the breaching sectors with the supervisor "
        "before it reaches key accounts.",
        impact=f"network on-time at {pct(_ontime)}")
    _issued += 1
if _idle["vehicle_days"] > 0:
    pov_callout(
        f"{_idle['vehicle_days']} idle vehicle-days — top reason "
        f"<b>{_idle['top_reason']}</b> ({pct(_idle['top_share'])} of idle).",
        "Attack the top idle reason (waiting-for-load / empty moves) — redeploy "
        "or chase backhaul.",
        impact="idle vehicles are fixed-cost burn with zero revenue")
    _issued += 1

if not _fr.empty and "mileage_kmpl" in _fr.columns:
    _spend_all = float(_fr["amount_rs"].sum())
    _mil = _fr["mileage_kmpl"]
    _mil = _mil[_mil.between(1.5, 6.5)]
    if len(_mil) >= 20:
        _avg, _lo, _hi = _mil.mean(), _mil.quantile(.1), _mil.quantile(.9)
        pov_callout(
            f"Fuel is the single biggest controllable cost (<b>{crore(_spend_all)}</b> logged). "
            f"The fleet averages <b>{_avg:.2f} km/L</b>, but the worst 10% of trucks run at "
            f"<b>{_lo:.2f}</b> vs <b>{_hi:.2f} km/L</b> for the best — the laggards burn "
            f"~{_hi/_lo:.1f}× the diesel per km.",
            "Work the bottom-decile trucks on the Fuel Report (servicing, driver habits, "
            "route) before chasing OMC rate deals — the mileage spread is the cheaper, "
            "faster win.",
            impact="closing the gap on the worst trucks is the highest-ROI cost lever")
        _issued += 1

_vc = fleet_data.load("vehicle_compliance")
if not _vc.empty:
    _dcols = [c for c in _vc.columns if c.endswith("days_remaining")]
    if _dcols:
        _dr = _vc[_dcols].apply(pd.to_numeric, errors="coerce")
        _expired = int((_dr.min(axis=1) < 0).sum())
        _ins_col = next((c for c in _dcols if "insurance" in c), None)
        _uninsured = int((pd.to_numeric(_vc[_ins_col], errors="coerce") < 0).sum()) if _ins_col else 0
        if _expired > 0:
            _ins_txt = f", incl. <b>{_uninsured} with lapsed insurance</b>" if _uninsured else ""
            pov_callout(
                f"<b>{_expired} of {len(_vc)} trucks</b> are running on at least one "
                f"EXPIRED document{_ins_txt}.",
                "Renew before the next dispatch — prioritise national permits on the "
                "interstate lanes (your busiest) and clear any lapsed insurance today.",
                impact="detention/fines on interstate lanes + uninsured-accident tail risk")
            _issued += 1

_ta = fleet_data.trips()
if not _ta.empty:
    _latest = _ta["date"].max()
    _tod = _ta[_ta["date"] == _latest]
    _rt = _tod[_tod["transit_status"].fillna("").astype(str)
               .str.upper().str.contains("REACHED", regex=False)]
    if not _rt.empty and "reached_date" in _rt.columns:
        _rdt = pd.to_datetime(_rt["reached_date"].astype(str).str.strip(),
                              format="%d.%m.%Y", errors="coerce")
        _wait = (_latest - _rdt).dt.days.clip(lower=0)
        _stuck = int((_wait >= 2).sum())
        if _stuck:
            pov_callout(
                f"<b>{_stuck} trucks</b> have waited <b>2+ days</b> to unload at "
                f"client sites (of {len(_rt)} in the queue on {_latest:%d %b}).",
                "Chase the receiving plants with the deepest queues (list on "
                "Fleet & Loading → Live Unloading Queue) — every extra day is a "
                "truck not earning.",
                impact="demurrage exposure + lost trips from stuck trucks")
            _issued += 1

if _issued == 0:
    st.success("No red flags this period — movement, idle, fuel, compliance and "
               "unloading queues all within tolerance.")

st.divider()
st.subheader("Performance vs target")
st.caption("Coloured bar = actual, black line = target (targets in "
           "config/ceo_targets.yaml). Bar past the line = at or above target.")

_ot_t = targets.target_for("on_time") or 90
_ut_t = targets.target_for("fleet_utilization") or 80
_b = st.columns(2)
with _b[0]:
    st.caption(f"On-time delivery vs {_ot_t:.0f}% target")
    st.plotly_chart(
        charts.bullet(_ontime, _ot_t, status=targets.rag(_ontime, "on_time"),
                      vmax=100), use_container_width=True,
        config={"displayModeBar": False})
with _b[1]:
    st.caption(f"Fleet utilization vs {_ut_t:.0f}% target")
    st.plotly_chart(
        charts.bullet(_fs["utilization"], _ut_t,
                      status=targets.rag(_fs["utilization"], "fleet_utilization"),
                      vmax=100), use_container_width=True,
        config={"displayModeBar": False})

_ut_gap = _ut_t - _fs["utilization"]
if _ut_gap > 1:
    takeaway(
        f"On-time {'clears' if _ontime >= _ot_t else 'is short of'} its target, but "
        f"fleet utilization is <b>{_ut_gap:.0f} pts</b> below the {_ut_t:.0f}% goal — "
        f"the lever is idle capacity (redeploy / backhaul), not more trucks.",
        tone="bad" if _ut_gap >= 20 else "warn")
elif _ontime >= _ot_t:
    takeaway("Both on-time and utilization are at or above target — hold the line.",
             tone="good")

st.divider()
st.subheader("Efficiency levers")
st.caption("How well the assets are being worked — improving any of these adds "
           "capacity or cuts cost **without buying a single truck**. Detail on "
           "**Unit Economics** and **Fleet & Loading**.")

_lk_df = _ta.copy()
if not _lk_df.empty and "running_km" in _lk_df.columns:
    _lk_df["running_km"] = pd.to_numeric(_lk_df["running_km"], errors="coerce")
    _lk_df = _lk_df[_lk_df["running_km"] > 0]
else:
    _lk_df = pd.DataFrame(columns=["date", "running_km"])
_ia = fleet_data.load("daily_idle")
_em = _ia[_ia.get("category") == "Empty Move"].copy() if not _ia.empty else pd.DataFrame()
if not _em.empty and "running_km" in _em.columns:
    _em["running_km"] = pd.to_numeric(_em["running_km"], errors="coerce")
    _em = _em[_em["running_km"] > 0]
else:
    _em = pd.DataFrame(columns=["date", "running_km"])
_lk_sum = float(_lk_df["running_km"].sum()) if not _lk_df.empty else 0.0
_ek_sum = float(_em["running_km"].sum()) if not _em.empty else 0.0
_km_tot = _lk_sum + _ek_sum
_dead = (100.0 * _ek_sum / _km_tot) if _km_tot else 0.0

_rs_km = 0.0
if not _fr.empty and {"litres", "amount_rs"}.issubset(_fr.columns):
    _per = _fr[_fr["date"].notna()]
    _pm = _per["date"].dt.to_period("M").max() if not _per.empty else None
    _fp = _per[_per["date"].dt.to_period("M") == _pm] if _pm is not None else _per
    _litres = float(_fp["litres"].sum())
    _effp = float(_fp["amount_rs"].sum()) / _litres if _litres else 0.0
    if "mileage_kmpl" in _fr.columns:
        _mil2 = _fr["mileage_kmpl"]
        _mil2 = _mil2[_mil2.between(1.5, 6.5)]
        _flm = float(_mil2.mean()) if len(_mil2) else 0.0
        _rs_km = _effp / _flm if _flm else 0.0

_vm = fleet_data.load("vehicle_master")
_capmap = (dict(zip(_vm["vehicle"], pd.to_numeric(_vm["capacity_mt"], errors="coerce")))
           if not _vm.empty else {})
_fills = []
for _name in ("loads_own", "loads_market"):
    _ld = fleet_data.load(_name)
    if _ld.empty or "quantity_mt" not in _ld.columns or "vehicle" not in _ld.columns:
        continue
    _q = pd.to_numeric(_ld["quantity_mt"], errors="coerce")
    _cap = _ld["vehicle"].map(_capmap)
    _ok = (_q > 0) & (_cap > 0)
    if _ok.any():
        _fills.append(_q[_ok] / _cap[_ok] * 100.0)
_fill = pd.concat(_fills) if _fills else pd.Series(dtype=float)
_fill_med = float(_fill.median()) if len(_fill) else 0.0

_tat_days = pd.Series(dtype=float)
if {"date", "reached_dt"}.issubset(_t.columns):
    _tc = _t.dropna(subset=["date", "reached_dt"])
    _tat_days = (_tc["reached_dt"] - _tc["date"]).dt.total_seconds() / 86400
    _tat_days = _tat_days[(_tat_days >= 0) & (_tat_days <= 30)]

_e = st.columns(5)
with _e[0]:
    kpi_card("Empty running", f"{_dead:.0f}%",
             sub=f"{_ek_sum:,.0f} of {_km_tot:,.0f} km empty",
             status="bad" if _dead >= 25 else ("warn" if _dead >= 15 else "good"),
             help="Share of fleet kilometres run with NO cargo (returning empty "
                  "after unloading). Every empty km burns diesel and earns "
                  "nothing — pairing return loads (backhaul) turns it into revenue.")
with _e[1]:
    kpi_card("Fuel ₹ / km", f"₹{_rs_km:.1f}" if _rs_km else "—",
             sub="diesel price ÷ fleet km/L", status="warn",
             help="What one kilometre costs in diesel. Falls when trucks are "
                  "serviced, driven well, and diesel is bought smart.")
with _e[2]:
    kpi_card("Payload fill", f"{_fill_med:.0f}%" if len(_fill) else "—",
             sub="median load vs rated capacity",
             status="good" if _fill_med >= 90 else ("warn" if _fill_med >= 75 else "bad"),
             help="How full the trucks run — recorded load ÷ what the truck is "
                  "rated to carry. A trip at 80% fill pays the same diesel as a "
                  "full one; the missing tonnes are free capacity.")
with _e[3]:
    kpi_card("Avg turnaround", f"{_tat_days.mean():.1f} days" if len(_tat_days) else "—",
             sub=f"median {_tat_days.median():.0f}d · {len(_tat_days)} completed trips"
             if len(_tat_days) else None,
             status="neutral",
             help="Days from loading to delivery, per completed trip. Faster "
                  "turnaround = more trips from the same fleet. Lane detail on "
                  "Fleet & Loading → TAT by Route.")
with _e[4]:
    kpi_card("Idle vehicle-days", f"{_idle['vehicle_days']:,}",
             sub=(f"top: {_idle['top_reason']} ({_idle['top_share']:.0f}%)"
                  if _idle.get("top_reason") else None),
             status="warn",
             help="Truck-days spent not moving (one truck idle for one day = 1). "
                  "Idle trucks are fixed cost earning zero revenue.")

_levers = []
if _dead >= 10:
    _levers.append(f"<b>pair up return loads</b> — {_dead:.0f}% of km runs empty")
if len(_fill) and _fill_med < 90:
    _levers.append(f"<b>fill weak payloads</b> — median fill {_fill_med:.0f}%")
if _idle["vehicle_days"] > 0 and _idle.get("top_reason"):
    _levers.append(f"<b>cut {_idle['top_reason'].lower()} days</b> — "
                   f"{_idle['top_share']:.0f}% of all idle time")
if _levers:
    takeaway("Worth the most today: " + "; ".join(_levers[:2]) +
             ". These add revenue with the trucks and diesel already paid for.",
             tone="warn")
else:
    takeaway("All efficiency dials look healthy — the growth lever is pace "
             "(see Room to grow below).", tone="good")

st.divider()
st.subheader("Customer book & concentration risk")
st.caption("Who the volume rides on. Concentration is the standing strategic "
           "risk — losing one dominant account shouldn't halve the company.")

_top_share, _top_name = 0.0, "—"
if not _acc.empty:
    _total_mt = _acc["mt"].sum()
    _top_share = 100.0 * _acc.iloc[0]["mt"] / _total_mt if _total_mt else 0.0
    _top_name = _acc.iloc[0]["account"]

_ac = st.columns(2)
with _ac[0]:
    kpi_card("Top-account concentration", pct(_top_share),
             delta=f"{_top_name} — largest account",
             status=targets.rag(_top_share, "top_account_concentration"),
             help="Share of total volume riding on your single biggest customer. "
                  "High = risky — losing one account would hurt badly.")
with _ac[1]:
    kpi_card("Active accounts", f"{len(_acc)}", delta="own + market loads",
             status="neutral",
             help="Distinct customers that shipped with you this period. "
                  "More = a more diversified, less fragile book.")

st.write("")
if not _acc.empty:
    _N = 9
    _head = _acc.head(_N)
    _tail = _acc.iloc[_N:]
    _total_mt = _head["mt"].sum() + _tail["mt"].sum()

    _labels = list(_head["account"])
    _values = [float(v) for v in _head["mt"]]
    if not _tail.empty:
        _labels.append(f"Other ({len(_tail)})")
        _values.append(float(_tail["mt"].sum()))

    _pcts = [100.0 * v / _total_mt for v in _values]
    _tile_colors = []
    _text_labels = []
    for _i, _pv in enumerate(_pcts):
        if _pv >= 35:
            _tile_colors.append("#B3261E")
        elif _pv >= 20:
            _tile_colors.append("#9A6A00")
        else:
            _tile_colors.append("#6B7686")
        _text_labels.append(f"{_labels[_i]}\n{_values[_i]:,.0f} MT\n{_pv:.0f}%")

    _fig_tm = go.Figure(go.Treemap(
        labels=_text_labels,
        parents=[""] * len(_labels),
        values=_values,
        marker=dict(colors=_tile_colors, line=dict(width=2, color="#F7F6F2")),
        textfont=dict(size=11, color="white"),
        hovertemplate="<b>%{label}</b><br>%{value:,.0f} MT<extra></extra>",
    ))
    _fig_tm.update_layout(
        height=440,
        margin=dict(t=10, b=10, l=0, r=0),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    st.caption("How to read: each tile is a customer — bigger tile = more tonnage. "
               "Red = over-concentrated (>35% of the book), orange = watch (20–35%), "
               "gold = healthy spread.")
    st.plotly_chart(_fig_tm, use_container_width=True, config={"displayModeBar": False})
    if _top_share >= 35:
        st.markdown(
            f"<div class='pov'>👉 <b>{_top_name}</b> alone is "
            f"<b>{_top_share:.0f}%</b> of the book — losing this one account "
            f"would halve volume. Diversifying the next tier is the growth play.</div>",
            unsafe_allow_html=True)
    else:
        st.caption(f"👉 Top account {_top_name} is {_top_share:.0f}% of the book — "
                   f"healthy spread across {len(_acc)} accounts.")

st.divider()
st.subheader("Cost & risk — actuals")
st.caption("Booked diesel numbers for this trips window — usually the biggest "
           "controllable cost. Full breakdown on **Fuel Report**.")

_fsum = fleet_data.fuel_summary() or {}
_diesel = _fsum.get("price_latest", 0.0)
_diesel_chg = _fsum.get("price_change_pct", 0.0)
_k = st.columns(3)
with _k[0]:
    kpi_card("Fuel spend", crore(_fuel_spend),
             sub=f"over {_days} operating days", status="warn",
             help="Total diesel cost booked in the period.")
with _k[1]:
    kpi_card("Avg diesel price", per_litre(_diesel),
             delta=(f"{_diesel_chg:+.1f}% over period" if _diesel_chg else None),
             status="bad" if _diesel_chg > 0 else "good",
             help="Average price paid per litre (latest month) and how it moved. "
                  "Rising = a cost headwind on every trip.")
with _k[2]:
    kpi_card("If diesel +10%", crore(_fuel_spend * 0.10),
             delta="extra fuel cost", sub="sensitivity", status="warn",
             help="Extra fuel cost if diesel rose 10% — how exposed the period's "
                  "cost base is to a fuel-price shock.")
st.caption(
    "The hero's **fuel ₹/MT** divides this window's diesel by what the own "
    "fleet actually hauled (recorded + capacity-estimated MT) — hired-vehicle "
    "tonnage moves on someone else's diesel, so it's excluded.")

if not _u.empty:
    import plotly.express as px

    _md = _u[_u["mt"] > 0].copy()
    _md["band"] = "Own fleet (recorded)"
    _md.loc[_md["channel"] == "Hired vehicle", "band"] = "Hired CN (recorded)"
    _md.loc[_md["estimated"], "band"] = "Estimated (capacity)"
    _md = _md.groupby(["material", "band"], as_index=False)["mt"].sum()
    _totals = _md.groupby("material")["mt"].sum().sort_values(ascending=False)
    _order = list(_totals.index)
    _tot = float(_totals.sum())

    st.divider()
    st.markdown("<div class='result-label'>What's in the MT moved "
                "<span style='font-weight:500;color:var(--muted)'>· by "
                "material · recorded + estimated</span></div>",
                unsafe_allow_html=True)

    def _mtl(v: float) -> str:
        return f"{v / 1000:,.1f}K MT" if v >= 1000 else f"{v:,.0f} MT"

    _BAND_HEX = {"Own fleet (recorded)": theme.PRIMARY,
                 "Hired CN (recorded)": theme.PWC_GOLD,
                 "Estimated (capacity)": "#6B7280"}
    fig_mat = px.bar(_md, x="mt", y="material", color="band",
                     orientation="h", color_discrete_map=_BAND_HEX,
                     category_orders={"material": _order,
                                      "band": list(_BAND_HEX)},
                     labels={"mt": "MT", "material": "", "band": ""})
    fig_mat.add_scatter(
        x=[_totals[m] for m in _order], y=_order, mode="text",
        text=[f"  {_mtl(_totals[m])} · {100 * _totals[m] / _tot:.0f}%"
              for m in _order],
        textposition="middle right",
        textfont=dict(size=12, color=theme.INK),
        showlegend=False, hoverinfo="skip")
    fig_mat.update_layout(
        height=max(240, 46 * len(_order)),
        margin=dict(t=40, b=20, l=10, r=110),
        legend=dict(orientation="h", y=1.08, x=0),
        xaxis=dict(range=[0, float(_totals.max()) * 1.28]))
    st.plotly_chart(fig_mat, use_container_width=True,
                    config={"displayModeBar": False})

    _top_m = _order[0]
    _unspec = (" Trips with no grade recorded show as *Unspecified*."
               if "Unspecified" in _order else "")
    st.caption(
        f"Breakup of the **~{_tot / 1000:,.1f}K MT total book (est.)** — every "
        f"weight counted once; **grey = estimated** at rated truck capacity for "
        f"delivered trips no sheet weighed. **{_top_m}** leads at "
        f"**{100 * _totals.iloc[0] / _tot:.0f}%** ({_mtl(_totals.iloc[0])})."
        f"{_unspec}")

st.divider()
st.subheader("Room to grow & next moves")
st.caption("Run-rate vs the fleet's **demonstrated best day** — how much more "
           "the same fleet has already shown it can do. Not a commitment.")

_lpd = _t.groupby(_t["date"].dt.normalize()).size()
_runrate = float(_lpd.mean())
_peak = int(_lpd.max())
_peak_day = _lpd.idxmax()
_headroom = max(0.0, 100.0 * (_peak - _runrate) / _peak) if _peak else 0.0

_fw = st.columns([1.25, 1, 1])
with _fw[0]:
    echarts.render(echarts.gauge(_headroom, label="headroom vs best day"), height=210)
    st.caption(f"Run-rate {_runrate:.0f} loads/day vs demonstrated peak "
               f"**{_peak}** ({_peak_day:%d %b}) — ≈ {max(0.0, _peak - _runrate):.0f} "
               "more loads/day the same fleet has already delivered once.")
with _fw[1]:
    kpi_card("Daily run-rate", f"{_runrate:.0f} loads/day",
             delta=f"{(float(_t['load_qty'].sum()) / _days):,.0f} MT/day where weight recorded",
             status="neutral",
             help="Average loaded trips per loading day — the current pace.")
with _fw[2]:
    kpi_card("Fuel wind direction", f"{_diesel_chg:+.1f}%",
             delta="headwind — rising" if _diesel_chg >= 2
             else ("tailwind — easing" if _diesel_chg <= -2 else "broadly stable"),
             status="bad" if _diesel_chg >= 2 else ("good" if _diesel_chg <= -2 else "neutral"),
             help="Whether diesel prices are a headwind (rising, raising cost) "
                  "or a tailwind (easing) right now.")

st.markdown("<div class='result-label'>Next moves the data already justifies</div>",
            unsafe_allow_html=True)
_moves = f"""
<ol class='next-moves'>
<li><b>Pair up return loads (backhaul).</b> {_dead:.0f}% of fleet km currently
runs empty. Every paired return leg turns diesel already being burned into
revenue — the corridors are on <i>Fleet &amp; Loading → Empty-Return
Opportunity</i>.</li>
<li><b>Record weight on every trip.</b> {_est_n} delivered trips
(~{_est/1000:,.1f}K MT) had no weight in any sheet, so the book carries a grey
estimate. Weigh every trip and the estimate retires — the tonnage headline
becomes fully bankable.</li>
<li><b>Build the freight rate card.</b> The single biggest unlock: today this
page can steer <i>cost</i> efficiency, but without rates it can never show
<i>margin</i> per lane or per account — which is where pricing and mix
decisions live.</li>
</ol>"""
st.markdown(_moves, unsafe_allow_html=True)

st.divider()
st.subheader("Go deeper")
st.caption("The Operations pages carry the full detail behind every number above. "
           "Need a board-ready summary? The **Board One-Pager** exports this page's "
           "headlines as a single printable sheet.")

nc1, nc2, nc3 = st.columns(3)
with nc1:
    st.markdown(
        "<div class='nav-card' style='border-top-color:#234C6A'>"
        "<div class='nav-card-icon'>📋</div>"
        "<div class='nav-card-label'>Fleet & Loading</div>"
        "<div class='nav-card-title'>The operational control tower</div>"
        "<div class='nav-card-desc'>Daily roll call, movement, utilization, "
        "on-time, TAT, client SLA, unloading queues and exceptions.</div>"
        "</div>",
        unsafe_allow_html=True)
    with st.container(key="navbtn_home_fleet"):
        st.page_link("views/8_Fleet_Loading.py", label="Open Fleet & Loading →",
                     use_container_width=True)

with nc2:
    st.markdown(
        "<div class='nav-card' style='border-top-color:var(--pwc)'>"
        "<div class='nav-card-icon'>💹</div>"
        "<div class='nav-card-label'>Unit Economics</div>"
        "<div class='nav-card-title'>Cost per km, tonne-km & lane</div>"
        "<div class='nav-card-desc'>Fuel ₹/km, payload utilisation, lane "
        "fuel-cost floors, monthly tonnage and daily distance run.</div>"
        "</div>",
        unsafe_allow_html=True)
    with st.container(key="navbtn_home_unit"):
        st.page_link("views/10_Unit_Economics.py", label="Open Unit Economics →",
                     use_container_width=True)

with nc3:
    st.markdown(
        "<div class='nav-card' style='border-top-color:var(--good)'>"
        "<div class='nav-card-icon'>🏭</div>"
        "<div class='nav-card-label'>Plant Loading</div>"
        "<div class='nav-card-title'>Where we load & who we serve</div>"
        "<div class='nav-card-desc'>Daily vehicles loaded from each plant "
        + ("(cement, flyash and steel-slag sources) ")
        + "and the clients they served.</div>"
        "</div>",
        unsafe_allow_html=True)
    with st.container(key="navbtn_home_plant"):
        st.page_link("views/11_Plant_Loading.py", label="Open Plant Loading →",
                     use_container_width=True)

with st.container(key="navbtn_home_onepager"):
    st.page_link("views/2_CEO.py", label="📄 Board One-Pager — download the "
                 "printable summary", use_container_width=True)
