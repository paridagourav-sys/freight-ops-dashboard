"""Fleet and loading operations."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from lib import charts, clients, fleet_data, theme
from lib.fleet_data import _INACTIVE_IDLE, _MOVING_IDLE
from lib.widgets import fleet_split_bar, kpi_card, roll_call, section, takeaway

from engine.costing import (
    DEFAULT_DIESEL, LABOUR_PER_KM, MAINT_PER_KM, TOLL_PER_KM,
)

RECOVERABLE_PER_KM = round(
    TOLL_PER_KM + LABOUR_PER_KM + MAINT_PER_KM + DEFAULT_DIESEL / 3.0, 1)

GEN = fleet_data.GEN

OMC = theme.PWC_ORANGE
TANG = theme.PWC_TANGERINE
GOLD = theme.PWC_GOLD
GOOD, WARN, BAD, NEUT = theme.GOOD, theme.WARN, theme.BAD, theme.NEUTRAL

MATERIAL_COLORS = {
    "GGBS": OMC, "PSC": TANG, "FLYASH": GOLD, "OPC": theme.PWC_ROSE,
    "PPC": "#4E7E78", "OPC53": theme.PWC_ROSE, "OPC43": theme.PWC_MAROON,
}
IDLE_COLORS = {
    "Loading Point": GOLD, "Empty Move": BAD, "Waiting for Load": TANG,
    "Workshop Repair": "#8C6D4F", "Driver on Leave": NEUT, "No Driver": "#5C6370",
}

theme.page_header("📋", "Fleet & Loading",
                  (("Daily movement & loading operations · synthetic EastFreight "
                   "demo data")))

st.caption("Invented data for a made-up fleet operator.")


@st.cache_data(show_spinner=False)
def _read(name: str) -> pd.DataFrame:
    p = GEN / f"{name}.parquet"
    if not p.exists():
        return pd.DataFrame()
    df = pd.read_parquet(p)
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
    return df


veh = _read("vehicle_master")
trips = _read("daily_trips")
idle = _read("daily_idle")
own = _read("loads_own")
mkt = _read("loads_market")

if trips.empty:
    st.warning('No data found. Run `python -m data.demo_generator` first.')
    st.stop()

trips["load_qty"] = pd.to_numeric(trips["load_qty"], errors="coerce")

with st.sidebar:
    st.markdown("---")
    st.markdown("**Fleet & Loading Filters**")
    mats = ["All"] + sorted(trips["material"].dropna().unique())
    sel_mat = st.selectbox("Material", mats, key="fl_mat")
    sups = ["All"] + sorted([s for s in trips["supervisor"].dropna().unique() if s])
    sel_sup = st.selectbox("Supervisor", sups, key="fl_sup")
    dmin, dmax = trips["date"].min().date(), trips["date"].max().date()
    sel_range = st.date_input("Date range", value=(dmin, dmax),
                              min_value=dmin, max_value=dmax, key="fl_dates")

ftrips = trips.copy()
if sel_mat != "All":
    ftrips = ftrips[ftrips["material"] == sel_mat]
if sel_sup != "All":
    ftrips = ftrips[ftrips["supervisor"] == sel_sup]
if isinstance(sel_range, (list, tuple)) and len(sel_range) == 2:
    lo, hi = pd.Timestamp(sel_range[0]), pd.Timestamp(sel_range[1])
    ftrips = ftrips[(ftrips["date"] >= lo) & (ftrips["date"] <= hi)]
    fidle = idle[(idle["date"] >= lo) & (idle["date"] <= hi)] if not idle.empty else idle
else:
    fidle = idle

if ftrips.empty:
    st.warning("No trips for the selected filters.")
    st.stop()

utrips = fleet_data.trips_by_loading()
if sel_mat != "All":
    utrips = utrips[utrips["material"] == sel_mat]
if sel_sup != "All":
    utrips = utrips[utrips["supervisor"] == sel_sup]
if isinstance(sel_range, (list, tuple)) and len(sel_range) == 2:
    utrips = utrips[(utrips["date"] >= lo) & (utrips["date"] <= hi)]


def _has(series, *needles) -> pd.Series:
    up = series.fillna("").astype(str).str.upper()
    m = pd.Series(False, index=series.index)
    for n in needles:
        m = m | up.str.contains(n, regex=False)
    return m


latest = trips["date"].max()
today = trips[trips["date"] == latest]
tidle = idle[idle["date"] == latest] if not idle.empty else idle
fleet_n = len(veh) if not veh.empty else trips["vehicle"].nunique()
section("Latest Operating Day",
        f"{latest:%A, %d %b %Y} · what each of the {fleet_n} trucks is doing today")


def _plate(v: str) -> str:
    return str(v).replace(" ", "").strip().upper()


_sup_map = _read("supervisor_map")
_sup_by_plate = ({_plate(r.vehicle): str(r.supervisor) for r in _sup_map.itertuples()}
                 if not _sup_map.empty else {})

_roll: dict[str, dict] = {}
for r in tidle.itertuples():
    km = f" · {r.running_km:,.0f} km last 24h" if pd.notna(r.running_km) else ""
    _roll[_plate(r.vehicle)] = {"doing": r.category, "detail": km.lstrip(" ·")}
for r in today.itertuples():
    ts = str(r.transit_status).strip() if pd.notna(r.transit_status) else ""
    if ts.upper() == "REACHED":
        doing, detail = "At Destination", str(r.sector)
    else:
        doing = "On the Road"
        detail = str(r.sector) + (f" · near {ts.title()}" if ts else "")
    _roll[_plate(r.vehicle)] = {"doing": doing, "detail": detail}

_rows = []
_reg = list(veh["vehicle"].astype(str)) if not veh.empty else []
for v in _reg:
    e = _roll.pop(_plate(v), None) or {"doing": "Not on Today's Tracker", "detail": ""}
    _rows.append({"vehicle": v, **e})
for p, e in _roll.items():
    _rows.append({"vehicle": p, **e})
board = pd.DataFrame(_rows)
board["supervisor"] = board["vehicle"].map(lambda v: _sup_by_plate.get(_plate(v), ""))

_on_road = int((board["doing"] == "On the Road").sum())
_at_dest = int((board["doing"] == "At Destination").sum())
_loading = int(board["doing"].isin(_MOVING_IDLE).sum())
_offroad = int(board["doing"].isin(_INACTIVE_IDLE).sum())
_untracked = int((board["doing"] == "Not on Today's Tracker").sum())
_working = _on_road + _at_dest + _loading

takeaway(
    f"**{_working} of {len(board)} trucks ({100 * _working / max(1, len(board)):.0f}%) "
    f"are working today** — {_on_road} hauling loads, {_at_dest} unloading at "
    f"destination, {_loading} at a loading point or repositioning. "
    f"{_offroad} are off-road"
    + (f" and {_untracked} unaccounted." if _untracked else "."),
    tone="good" if _working / max(1, len(board)) >= 0.8 else "neutral")

s = st.columns(5)
with s[0]:
    kpi_card("On the Road", f"{_on_road}", sub="loaded, in transit", hero=True)
with s[1]:
    kpi_card("At Destination", f"{_at_dest}", sub="reached / unloading", status="good")
with s[2]:
    kpi_card("Loading / Empty Move", f"{_loading}", sub="working, not loaded")
with s[3]:
    kpi_card("Off-Road", f"{_offroad}", sub="waiting · workshop · driver",
             status="warn" if _offroad else "good")
with s[4]:
    kpi_card("Not on Tracker", f"{_untracked}", sub="unaccounted today",
             status="warn" if _untracked else "good")

_DOING_ORDER = ["On the Road", "At Destination", "Loading Point", "Empty Move",
                "Waiting for Load", "Workshop Repair", "Driver on Leave",
                "No Driver", "Not on Today's Tracker"]
_DOING_HEX = {"On the Road": OMC, "At Destination": GOOD,
              "Not on Today's Tracker": "#464C58", **IDLE_COLORS}
_ROLL_PILL = {
    "On the Road": ("rgba(193,78,32,.08)", "#C14E20"),
    "At Destination": ("rgba(30,122,70,.07)", "#1E7A46"),
    "Loading Point": ("rgba(168,137,79,.12)", "#7A6234"),
    "Empty Move": ("rgba(179,38,30,.07)", "#B3261E"),
    "Waiting for Load": ("rgba(154,106,0,.07)", "#9A6A00"),
    "Workshop Repair": ("rgba(140,109,79,.12)", "#6E4F33"),
    "Driver on Leave": ("rgba(27,31,38,.04)", "#6C7280"),
    "No Driver": ("rgba(27,31,38,.04)", "#6C7280"),
    "Not on Today's Tracker": ("rgba(27,31,38,.03)", "#8A8F98"),
}

_counts = board["doing"].value_counts()
fleet_split_bar([{"label": d, "count": int(_counts.get(d, 0)),
                  "hex": _DOING_HEX.get(d, NEUT)}
                 for d in _DOING_ORDER if _counts.get(d, 0)])

st.write("")

fcol, scol = st.columns([3, 2])
with fcol:
    _opts = ["All"] + [d for d in _DOING_ORDER if _counts.get(d, 0)]
    sel_act = st.pills(
        "Filter by activity", _opts, default="All", required=True,
        key="fl_roll_filter",
        format_func=lambda d: (f"All · {len(board)}" if d == "All"
                               else f"{d} · {int(_counts.get(d, 0))}"))
with scol:
    _q = st.text_input(
        "Find a vehicle", key="fl_roll_search",
        placeholder=("plate, lane or supervisor — e.g. OD05, APEX, Prakash"))

_bd = board.copy()
if sel_act != "All":
    _bd = _bd[_bd["doing"] == sel_act]
if _q:
    _m = (_bd["vehicle"].str.contains(_q, case=False, na=False)
          | _bd["supervisor"].str.contains(_q, case=False, na=False)
          | _bd["detail"].str.contains(_q, case=False, na=False))
    _bd = _bd[_m]
_bd["_o"] = _bd["doing"].map({d: i for i, d in enumerate(_DOING_ORDER)})
_bd = _bd.sort_values(["_o", "vehicle"])
roll_call([{"vehicle": r.vehicle, "doing": r.doing,
            "bg": _ROLL_PILL.get(r.doing, _ROLL_PILL["No Driver"])[0],
            "fg": _ROLL_PILL.get(r.doing, _ROLL_PILL["No Driver"])[1],
            "detail": r.detail, "supervisor": r.supervisor}
           for r in _bd.itertuples()])
st.caption(f"Showing **{len(_bd)} of {len(board)}** trucks · status from the "
           "day's tab: trip block = on the road / at destination; idle grid = "
           "the loading-point → no-driver reasons.")

st.markdown("---")

section("Operations Snapshot",
        f"{dmin:%d %b} – {dmax:%d %b %Y} · {utrips['date'].nunique()} loading days "
        "· each trip counted once, on its sheet Loading Date")

n_trips = len(utrips)
total_mt = utrips["load_qty"].sum()
active_veh = utrips["vehicle"].nunique()
fleet_size = len(veh) if not veh.empty else trips["vehicle"].nunique()
avg_load = utrips["load_qty"].mean() if n_trips else 0.0
punct = utrips["punctuality"].value_counts()
ontime_pct = 100 * punct.get("On Time", 0) / max(1, punct.sum())

c = st.columns(6)
with c[0]:
    kpi_card("Loaded Trips", f"{n_trips:,}")
with c[1]:
    kpi_card("Tonnage Moved", f"{total_mt/1000:,.1f} K MT")
with c[2]:
    kpi_card("Active Vehicles", f"{active_veh}")
with c[3]:
    kpi_card("Fleet Size", f"{fleet_size}")
with c[4]:
    kpi_card("Avg Load / Trip", f"{avg_load:.1f} MT")
with c[5]:
    kpi_card("On-Time Rate", f"{ontime_pct:.0f}%",
             status="good" if ontime_pct >= 90 else "warn")

st.markdown("---")

section("Daily Vehicle Movement Trend",
        "Trucks on the move each day (bars — already-reached trips excluded) and "
        "the recorded tonnage riding on them (line, right axis). For *loads per "
        "day*, see the Plant Loading page.")

on_move = ftrips[~_has(ftrips["transit_status"], "REACHED")].copy()

daily = (
    on_move.groupby("date")
    .agg(vehicles=("vehicle", "nunique"),
         mt=("load_qty", "sum"),
         mt_n=("load_qty", "count"))
    .reset_index().sort_values("date")
)
daily["mt_plot"] = daily["mt"].where(daily["mt_n"] > 0)

_avg_v = daily["vehicles"].mean()
fig_mv = go.Figure()
fig_mv.add_trace(go.Bar(
    x=daily["date"], y=daily["vehicles"], name="Trucks on the move",
    marker_color=TANG, marker_line_width=0,
    hovertemplate="%{y} trucks<extra></extra>"))
fig_mv.add_trace(go.Scatter(
    x=daily["date"], y=daily["mt_plot"], name="Tonnage (MT, where recorded)",
    mode="lines+markers", yaxis="y2", connectgaps=False,
    line=dict(color=GOLD, width=2.2), marker=dict(size=6, color=GOLD),
    hovertemplate="%{y:,.0f} MT<extra></extra>"))
fig_mv.add_hline(y=_avg_v, line_dash="dot", line_color="rgba(27,31,38,.45)",
                 annotation_text=f"avg {_avg_v:.0f} trucks/day",
                 annotation_position="top left",
                 annotation_font=dict(size=11, color="#6C7280"))
fig_mv.update_layout(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)", height=400, hovermode="x unified",
    bargap=0.3, margin=dict(t=30, b=20, l=20, r=20),
    yaxis=dict(title="Trucks on the move", rangemode="tozero"),
    yaxis2=dict(title="Tonnage (MT)", overlaying="y", side="right",
                showgrid=False, rangemode="tozero"),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
)
st.plotly_chart(fig_mv, use_container_width=True)

_peak = daily.loc[daily["vehicles"].idxmax()]
_low = daily.loc[daily["vehicles"].idxmin()]
_rep, _tot = int(daily["mt_n"].sum()), int(on_move.shape[0])
takeaway(
    f"The fleet averages **{_avg_v:.0f} trucks on the move per day** — peak "
    f"**{int(_peak['vehicles'])}** on {_peak['date']:%d %b}, low "
    f"**{int(_low['vehicles'])}** on {_low['date']:%d %b}. Weight is recorded on "
    f"only ~{100 * _rep / max(1, _tot):.0f}% of movements, so the tonnage line "
    "understates real volume — days with no recorded weight are left blank, and "
    "the latest day is still in progress.", tone="neutral")

st.markdown("---")

section("Fleet Utilization — Moving vs Off-Road",
        "A truck is 'moving' if it's on a loaded trip, at a loading point, or on an empty repositioning move. "
        "'Off-road' counts only the genuinely idle reasons: waiting for load, workshop, driver on leave, no driver.")

if not fidle.empty:
    moving_by_day: dict = {}
    off_by_day: dict = {}
    for d, g in ftrips.groupby("date"):
        moving_by_day.setdefault(d, set()).update(g["vehicle"])
    for d, g in fidle[fidle["category"].isin(_MOVING_IDLE)].groupby("date"):
        moving_by_day.setdefault(d, set()).update(g["vehicle"])
    for d, g in fidle[fidle["category"].isin(_INACTIVE_IDLE)].groupby("date"):
        off_by_day.setdefault(d, set()).update(g["vehicle"])
    util = pd.DataFrame([
        {"date": d,
         "active": len(moving_by_day.get(d, set())),
         "idle": len(off_by_day.get(d, set()) - moving_by_day.get(d, set()))}
        for d in sorted(set(moving_by_day) | set(off_by_day))
    ])
    util["util_pct"] = 100 * util["active"] / (util["active"] + util["idle"]).clip(lower=1)
    avg_util = util["util_pct"].mean()
    _TARGET = 80
    _best = util.loc[util["util_pct"].idxmax()]
    _worst = util.loc[util["util_pct"].idxmin()]
    _days_on_target = int((util["util_pct"] >= _TARGET).sum())

    k = st.columns([2, 1, 1, 1])
    with k[0]:
        kpi_card("Avg Utilization", f"{avg_util:.0f}%",
                 sub=f"target {_TARGET}% · on target {_days_on_target} of "
                     f"{len(util)} days",
                 status="good" if avg_util >= _TARGET - 5 else "warn", hero=True)
    with k[1]:
        kpi_card("Best Day", f"{_best['util_pct']:.0f}%",
                 sub=f"{_best['date']:%d %b}", status="good")
    with k[2]:
        kpi_card("Toughest Day", f"{_worst['util_pct']:.0f}%",
                 sub=f"{_worst['date']:%d %b}",
                 status="bad" if _worst["util_pct"] < 70 else "warn")
    with k[3]:
        kpi_card("Fleet Working Now", f"{util['active'].iloc[-1]}",
                 sub=f"of {util['active'].iloc[-1] + util['idle'].iloc[-1]} "
                     f"on {util['date'].iloc[-1]:%d %b}")

    _lbl = util["date"].dt.strftime("%d %b")
    _bar_hex = [GOOD if p >= _TARGET else (TANG if p >= _TARGET - 10 else BAD)
                for p in util["util_pct"]]
    fig_u = go.Figure(go.Bar(
        x=_lbl, y=util["util_pct"], marker_color=_bar_hex, marker_line_width=0,
        customdata=util[["active", "idle"]],
        hovertemplate="<b>%{x}</b> · %{y:.0f}% utilized<br>"
                      "%{customdata[0]} moving · %{customdata[1]} off-road"
                      "<extra></extra>"))
    fig_u.add_hline(y=_TARGET, line_dash="dot", line_color="rgba(27,31,38,.45)",
                    annotation_text=f"target {_TARGET}%",
                    annotation_position="top left",
                    annotation_font=dict(size=11, color="#6C7280"))
    fig_u.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", height=340, bargap=0.32,
        margin=dict(t=30, b=20, l=20, r=20),
        title="Daily fleet utilization — share of trucks working",
        yaxis=dict(title="% of fleet working", range=[0, 108],
                   ticksuffix="%"),
        xaxis=dict(title=""), showlegend=False,
    )
    st.plotly_chart(fig_u, use_container_width=True)

    _wd = (fidle[(fidle["date"] == _worst["date"])
                 & fidle["category"].isin(_INACTIVE_IDLE)]["category"]
           .value_counts())
    _drag = (f" — mainly **{_wd.index[0].lower()}** ({int(_wd.iloc[0])} trucks)"
             if len(_wd) else "")
    takeaway(
        f"The fleet held **{avg_util:.0f}% average utilization** over the window, "
        f"hitting the {_TARGET}% target on {_days_on_target} of {len(util)} days. "
        f"Best day **{_best['util_pct']:.0f}%** ({_best['date']:%d %b}); toughest "
        f"**{_worst['util_pct']:.0f}%** ({_worst['date']:%d %b}){_drag}. Days "
        "without a tracker tab (Sundays) are skipped.",
        tone="good" if avg_util >= _TARGET - 5 else "warn")
else:
    st.info("No idle-fleet data in range.")

st.markdown("---")

section("Empty-Return Opportunity",
        "Empty (deadhead) legs are unmonetised km. Backhauling them recovers "
        f"~₹{RECOVERABLE_PER_KM:.0f}/km (toll + labour + maintenance + fuel).")

if not fidle.empty:
    empty_days = int((fidle["category"] == "Empty Move").sum())
    n_days = max(1, fidle["date"].nunique())
    empty_per_day = empty_days / n_days
    AVG_EMPTY_KM = 200
    rec_per_day = empty_per_day * AVG_EMPTY_KM * RECOVERABLE_PER_KM
    rec_total = empty_days * AVG_EMPTY_KM * RECOVERABLE_PER_KM

    e = st.columns(4)
    with e[0]:
        kpi_card("Empty Vehicle-Days", f"{empty_days:,}", status="warn")
    with e[1]:
        kpi_card("Empty / Day", f"{empty_per_day:.1f}", status="warn")
    with e[2]:
        kpi_card("Recoverable / Day", f"₹{rec_per_day/1e5:.1f} L",
                 sub=f"@ {AVG_EMPTY_KM} km avg leg", status="bad")
    with e[3]:
        kpi_card("Recoverable (range)", f"₹{rec_total/1e5:.1f} L", status="bad")

    busy = (utrips.groupby("sector").size().reset_index(name="trips")
            .sort_values("trips", ascending=False).head(5))
    st.caption("**High empty-return-risk corridors** (busiest lanes — return legs "
               "concentrate here): "
               + ", ".join(f"{r['sector']} ({r['trips']})" for _, r in busy.iterrows()))
else:
    st.info("No idle/empty-move data in range.")

st.markdown("---")

col_l, col_r = st.columns(2)

with col_l:
    section("On-Time Performance",
            "One verdict per trip (deduped — the trip's final punctuality, not "
            "one vote per day it stayed on the tracker).")
    pmix = utrips["punctuality"].value_counts().reset_index()
    pmix.columns = ["status", "count"]
    pcol = {"On Time": GOOD, "Delay": BAD, "Early": TANG, "Unknown": NEUT}
    fig_p = go.Figure(go.Pie(
        labels=pmix["status"], values=pmix["count"], hole=0.55,
        marker_colors=[pcol.get(s, NEUT) for s in pmix["status"]],
        textinfo="label+percent",
    ))
    fig_p.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        height=340, margin=dict(t=30, b=20, l=10, r=10), showlegend=False,
    )
    st.plotly_chart(fig_p, use_container_width=True)

with col_r:
    section("Material Mix — every weight counted once",
            "Unified tonnage: master weights, filled "
            "from the trip's own CN where the master didn't weigh, hired CNs "
            "added, and **grey = estimated at rated capacity** for delivered "
            "trips no sheet weighed.")
    _uf = fleet_data.unified_tonnage()
    if isinstance(sel_range, (list, tuple)) and len(sel_range) == 2:
        _uf = _uf[(_uf["date"] >= lo) & (_uf["date"] <= hi)]
    mmix = _uf[_uf["mt"] > 0].copy()
    mmix["band"] = "Own fleet (recorded)"
    mmix.loc[mmix["channel"] == "Hired vehicle", "band"] = "Hired CN (recorded)"
    mmix.loc[mmix["estimated"], "band"] = "Estimated (capacity)"
    mmix = mmix.groupby(["material", "band"], as_index=False)["mt"].sum()
    _order = (mmix.groupby("material")["mt"].sum()
              .sort_values(ascending=False).index.tolist())
    _BAND_HEX = {"Own fleet (recorded)": OMC, "Hired CN (recorded)": GOLD,
                 "Estimated (capacity)": "#6B7280"}
    fig_m = px.bar(
        mmix, x="material", y="mt", color="band", barmode="stack",
        color_discrete_map=_BAND_HEX,
        category_orders={"material": _order, "band": list(_BAND_HEX)},
        labels={"material": "", "mt": "Tonnage (MT)", "band": ""},
    )
    fig_m.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", height=340,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
        margin=dict(t=30, b=20, l=20, r=20),
    )
    st.plotly_chart(fig_m, use_container_width=True)

st.markdown("---")

section("Average TAT by Route",
        "Days from loading to reached — one row per completed trip (same "
        "loading-date basis as Plant Loading). Lanes with fewer than 3 completed "
        "trips are excluded: a single trip's TAT is noise, not a lane average.")

_MIN_TRIPS = 3
if {"date", "reached_dt"}.issubset(utrips.columns):
    tat = utrips.dropna(subset=["date", "reached_dt"]).copy()
    tat["tat_days"] = (tat["reached_dt"] - tat["date"]).dt.total_seconds() / 86400
    tat = tat[(tat["tat_days"] >= 0) & (tat["tat_days"] <= 30)]
    if not tat.empty:
        fleet_avg = tat["tat_days"].mean()
        fleet_med = tat["tat_days"].median()
        lane = (tat.groupby("sector")
                .agg(avg_tat=("tat_days", "mean"), med=("tat_days", "median"),
                     mn=("tat_days", "min"), mx=("tat_days", "max"),
                     trips=("tat_days", "size"))
                .reset_index())
        thin = lane[lane["trips"] < _MIN_TRIPS]
        lane = lane[lane["trips"] >= _MIN_TRIPS]
        route_tat = lane.sort_values("avg_tat", ascending=False).head(15)
        _fast = lane.loc[lane["avg_tat"].idxmin()] if len(lane) else None
        _slow = lane.loc[lane["avg_tat"].idxmax()] if len(lane) else None

        k = st.columns([2, 1, 1, 1])
        with k[0]:
            kpi_card("Fleet Avg TAT", f"{fleet_avg:.1f} days",
                     sub=f"median {fleet_med:.0f} · {len(tat)} completed trips",
                     hero=True, status="neutral")
        with k[1]:
            kpi_card("Fastest Lane", f"{_fast['avg_tat']:.1f}d" if _fast is not None else "—",
                     sub=(_fast["sector"][:26] if _fast is not None else ""),
                     status="good")
        with k[2]:
            kpi_card("Slowest Lane", f"{_slow['avg_tat']:.1f}d" if _slow is not None else "—",
                     sub=(_slow["sector"][:26] if _slow is not None else ""),
                     status="warn")
        with k[3]:
            kpi_card("Lanes Measured", f"{len(lane)}",
                     sub=f"{len(thin)} thin lanes (<{_MIN_TRIPS} trips) excluded")

        _rt = route_tat.sort_values("avg_tat")
        _hex = [GOOD if v <= fleet_avg else (TANG if v <= fleet_avg + 1.5 else BAD)
                for v in _rt["avg_tat"]]
        fig_t = go.Figure(go.Bar(
            x=_rt["avg_tat"], y=_rt["sector"], orientation="h",
            marker_color=_hex, marker_line_width=0, cliponaxis=False,
            text=[f"{v:.1f}d · {int(n)} trips"
                  for v, n in zip(_rt["avg_tat"], _rt["trips"])],
            textposition="outside",
            customdata=_rt[["med", "mn", "mx", "trips"]],
            hovertemplate="<b>%{y}</b><br>avg %{x:.1f}d · median "
                          "%{customdata[0]:.0f}d · range %{customdata[1]:.0f}–"
                          "%{customdata[2]:.0f}d · %{customdata[3]} trips"
                          "<extra></extra>"))
        fig_t.add_vline(x=fleet_avg, line_dash="dot",
                        line_color="rgba(27,31,38,.45)",
                        annotation_text=f"fleet avg {fleet_avg:.1f}d",
                        annotation_position="bottom right",
                        annotation_font=dict(size=11, color="#6C7280"))
        fig_t.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            height=max(340, len(_rt) * 34), showlegend=False,
            title=f"Slowest lanes vs fleet average (min {_MIN_TRIPS} completed trips)",
            xaxis=dict(title="Avg TAT (days)",
                       range=[0, float(_rt["avg_tat"].max()) * 1.35]),
            yaxis=dict(title=""),
            margin=dict(t=40, b=20, l=20, r=90))
        st.plotly_chart(fig_t, use_container_width=True)

        takeaway(
            f"Across **{len(tat)} completed trips** the fleet turns a load around "
            f"in **{fleet_avg:.1f} days on average** (median {fleet_med:.0f}). "
            + (f"The slowest measured lane is **{_slow['sector']}** at "
               f"**{_slow['avg_tat']:.1f}d** over {int(_slow['trips'])} trips — "
               f"long-haul MP/interstate lanes naturally run longer. "
               if _slow is not None else "")
            + f"{len(thin)} lanes with under {_MIN_TRIPS} completed trips are "
              "excluded as statistical noise. Dates carry day precision, so a "
              "same-day delivery reads as 0.",
            tone="neutral")
    else:
        st.info("No completed trips with both loading and reached dates in range.")
else:
    st.info("Loading/reached dates unavailable for TAT.")

st.markdown("---")

section("Client SLA Adherence",
        "On-time % by client over the selected window — one verdict per trip "
        "(deduped). Clients are derived from the lane via config/client_map.yaml.")

cl = clients.add_client(utrips)
csla = (
    cl.groupby("client")
    .agg(trips=("vehicle", "count"),
         ontime=("punctuality", lambda x: (x == "On Time").sum()),
         delayed=("punctuality", lambda x: (x == "Delay").sum()))
    .reset_index()
)
csla = csla[csla["client"] != clients.OTHER] if (csla["client"] != clients.OTHER).any() else csla
csla["ontime_pct"] = 100 * csla["ontime"] / csla["trips"].clip(lower=1)
csla = csla.sort_values("trips", ascending=False)


def _sla_status(p):
    return "good" if p >= 90 else ("warn" if p >= 80 else "bad")


cols = st.columns(min(5, max(1, len(csla))))
for i, (_, r) in enumerate(csla.head(5).iterrows()):
    with cols[i % len(cols)]:
        kpi_card(r["client"], f"{r['ontime_pct']:.0f}%",
                 sub=f"{int(r['ontime'])}/{int(r['trips'])} on-time · {int(r['delayed'])} late",
                 status=_sla_status(r["ontime_pct"]))

sla_disp = csla.copy()
sla_disp["ontime_pct"] = sla_disp["ontime_pct"].apply(lambda x: f"{x:.0f}%")
sla_disp = sla_disp[["client", "trips", "ontime", "delayed", "ontime_pct"]]
sla_disp.columns = ["Client", "Trips", "On-Time", "Delayed", "On-Time %"]
st.dataframe(sla_disp, use_container_width=True, hide_index=True)

st.markdown("---")

section("Supervisor Performance",
        "Trips, tonnage and on-time per supervisor — one row per trip (deduped).")

sup = (
    utrips[utrips["supervisor"].astype(bool)]
    .groupby("supervisor")
    .agg(trips=("vehicle", "count"), mt=("load_qty", "sum"),
         vehicles=("vehicle", "nunique"),
         ontime=("punctuality", lambda s: 100 * (s == "On Time").sum() / len(s)))
    .reset_index().sort_values("trips", ascending=False).head(12)
)
sup_disp = sup.copy()
sup_disp["mt"] = sup_disp["mt"].apply(lambda x: f"{x:,.0f} MT")
sup_disp["ontime"] = sup_disp["ontime"].apply(lambda x: f"{x:.0f}%")
sup_disp.columns = ["Supervisor", "Trips", "Tonnage", "Vehicles", "On-Time %"]
st.dataframe(sup_disp, use_container_width=True, hide_index=True)

st.markdown("---")

section("Loading Details — Own Fleet vs Market", "From the Load–Unload workbook")

tab1, tab2 = st.tabs(["🚚 Own-fleet loads", "📄 Market CN loads"])

with tab1:
    if not own.empty:
        k = st.columns(3)
        with k[0]:
            kpi_card("Own Loads", f"{len(own)}")
        with k[1]:
            kpi_card("Tonnage", f"{own['quantity_mt'].sum():,.0f} MT")
        with k[2]:
            kpi_card("Loaders", f"{own['loader'].nunique()}")
        ld = own.groupby("loader")["quantity_mt"].sum().reset_index().sort_values("quantity_mt", ascending=False)
        fig_ld = px.bar(ld, x="loader", y="quantity_mt", text=[f"{v:,.0f}" for v in ld["quantity_mt"]],
                        color="loader", color_discrete_sequence=[OMC, TANG, GOLD, NEUT],
                        labels={"loader": "", "quantity_mt": "Tonnage (MT)"})
        fig_ld.update_layout(paper_bgcolor="rgba(0,0,0,0)",
                             plot_bgcolor="rgba(0,0,0,0)", height=280, showlegend=False,
                             margin=dict(t=20, b=20, l=20, r=20))
        fig_ld.update_traces(textposition="outside")
        st.plotly_chart(fig_ld, use_container_width=True)
        own_disp = own.copy()
        own_disp["date"] = own_disp["date"].dt.strftime("%d %b")
        st.dataframe(own_disp, use_container_width=True, hide_index=True, height=280)
    else:
        st.info("No own-fleet load data.")

with tab2:
    if not mkt.empty:
        k = st.columns(3)
        with k[0]:
            kpi_card("Market CNs", f"{len(mkt)}")
        with k[1]:
            kpi_card("Tonnage", f"{mkt['quantity_mt'].sum():,.0f} MT")
        with k[2]:
            kpi_card("Billing Parties", f"{mkt['billing_party'].nunique()}")
        bp = (mkt.groupby("billing_party")["quantity_mt"].sum().reset_index()
              .sort_values("quantity_mt", ascending=False).head(10))
        fig_bp = px.bar(bp.sort_values("quantity_mt"), x="quantity_mt", y="billing_party",
                        orientation="h", text=[f"{v:,.0f}" for v in bp.sort_values('quantity_mt')["quantity_mt"]],
                        color="quantity_mt", color_continuous_scale=[[0, TANG], [1, OMC]],
                        labels={"billing_party": "", "quantity_mt": "Tonnage (MT)"})
        fig_bp.update_layout(paper_bgcolor="rgba(0,0,0,0)",
                             plot_bgcolor="rgba(0,0,0,0)", height=340, coloraxis_showscale=False,
                             margin=dict(t=20, b=20, l=20, r=20), title="Top Billing Parties")
        fig_bp.update_traces(textposition="outside")
        st.plotly_chart(fig_bp, use_container_width=True)
        mkt_disp = mkt.copy()
        mkt_disp["date"] = pd.to_datetime(mkt_disp["date"], errors="coerce").dt.strftime("%d %b")
        st.dataframe(mkt_disp, use_container_width=True, hide_index=True, height=300)
    else:
        st.info("No market CN data.")

st.markdown("---")

section("Live Unloading Queue",
        f"Trucks at client destinations on {latest:%d %b %Y} — reached but not "
        "yet released. Wait = days since the sheet's Reached Date.")

reached_today = today[_has(today["transit_status"], "REACHED")].copy()
if not reached_today.empty:
    reached_today["destination"] = (reached_today["sector"].astype(str)
                                    .str.split("-").str[-1].str.strip())
    reached_today["reached_dt_q"] = pd.to_datetime(
        reached_today["reached_date"].astype(str).str.strip(),
        format="%d.%m.%Y", errors="coerce")
    reached_today["wait_days"] = ((latest - reached_today["reached_dt_q"])
                                  .dt.days.clip(lower=0))

    n_q = len(reached_today)
    n_loc = reached_today.loc[reached_today["destination"].astype(bool),
                              "destination"].nunique()
    stuck = reached_today[reached_today["wait_days"] >= 2]
    _lw = (reached_today.loc[reached_today["wait_days"].idxmax()]
           if reached_today["wait_days"].notna().any() else None)

    k = st.columns([2, 1, 1])
    with k[0]:
        kpi_card("Trucks Unloading", f"{n_q}",
                 sub=f"across {n_loc} client locations", hero=True)
    with k[1]:
        kpi_card("Waiting 2+ Days", f"{len(stuck)}", sub="demurrage risk",
                 status="bad" if len(stuck) else "good")
    with k[2]:
        kpi_card("Longest Wait",
                 f"{int(_lw['wait_days'])}d" if _lw is not None else "—",
                 sub=(f"{_lw['vehicle']} · {_lw['destination']}"
                      if _lw is not None else ""),
                 status="warn" if _lw is not None and _lw["wait_days"] >= 2
                 else "neutral")

    def _wait_pill(w) -> tuple[str, str, str]:
        if pd.isna(w):
            return "Reached · date n/a", "rgba(27,31,38,.04)", "#6C7280"
        w = int(w)
        if w <= 0:
            return "Arrived today", "rgba(30,122,70,.07)", "#1E7A46"
        if w == 1:
            return "Waiting 1 day", "rgba(154,106,0,.07)", "#9A6A00"
        return f"Waiting {w} days", "rgba(179,38,30,.07)", "#B3261E"

    col_l, col_r = st.columns([2, 3])
    with col_l:
        by_dest = (reached_today[reached_today["destination"].astype(bool)]
                   .groupby("destination")
                   .agg(n=("vehicle", "size"), worst=("wait_days", "max"))
                   .sort_values("n").reset_index())
        _qhex = [GOOD if (pd.isna(w) or w < 1) else (TANG if w < 2 else BAD)
                 for w in by_dest["worst"]]
        fig_q = go.Figure(go.Bar(
            x=by_dest["n"], y=by_dest["destination"], orientation="h",
            marker_color=_qhex, marker_line_width=0, cliponaxis=False,
            text=by_dest["n"], textposition="outside",
            customdata=by_dest[["worst"]].fillna(0),
            hovertemplate="<b>%{y}</b> · %{x} trucks<br>longest wait "
                          "%{customdata[0]:.0f}d<extra></extra>"))
        fig_q.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            height=max(320, len(by_dest) * 28), showlegend=False,
            title="Queue by client location · colour = longest wait",
            xaxis=dict(title="trucks waiting"), yaxis=dict(title=""),
            margin=dict(t=40, b=20, l=20, r=40))
        st.plotly_chart(fig_q, use_container_width=True)
    with col_r:
        _qb = reached_today.sort_values(["wait_days", "vehicle"],
                                        ascending=[False, True])
        _qrows = []
        for r in _qb.itertuples():
            lbl, bg, fg = _wait_pill(r.wait_days)
            det = str(r.sector)
            if pd.notna(r.reached_dt_q):
                det += f" · reached {r.reached_dt_q:%d %b}"
            _qrows.append({"vehicle": r.vehicle, "doing": lbl, "bg": bg,
                           "fg": fg, "detail": det,
                           "supervisor": str(r.supervisor or "")})
        roll_call(_qrows, headers=("Vehicle", "Wait", "Lane · Reached",
                                   "Supervisor"))

    _top = by_dest.sort_values("n", ascending=False).iloc[0]
    takeaway(
        f"**{n_q} trucks** are at client destinations awaiting unload — "
        f"**{len(stuck)} for 2+ days** (demurrage risk). Deepest queue: "
        f"**{_top['destination']}** with {int(_top['n'])} trucks"
        + (f"; longest wait **{int(_lw['wait_days'])} days** "
           f"({_lw['vehicle']} at {_lw['destination']})."
           if _lw is not None else "."),
        tone="warn" if len(stuck) else "good")
else:
    st.info("No vehicles marked reached/at-destination on the latest day.")

st.markdown("---")

section("Exceptions & Delays",
        "Trips marked Delay, and the sectors driving them — one verdict per trip "
        "(deduped), placed on its Loading Date.")

_hm = charts.ontime_heatmap(utrips, top_n=12)
if _hm is not None:
    _hm.update_layout(paper_bgcolor="rgba(0,0,0,0)")
    st.caption("On-time % — busiest sectors × day (grey = no trip that day)")
    st.plotly_chart(_hm, use_container_width=True, config={"displayModeBar": False})
    _busy = utrips["sector"].value_counts().head(12).index
    _sub = utrips[utrips["sector"].isin(_busy)].copy()
    _sub["_o"] = (_sub["punctuality"] == "On Time").astype(float)
    _g = _sub.groupby("sector")["_o"].mean() * 100
    if len(_g) and _g.min() < 90:
        _w = _g.idxmin()
        takeaway(f"<b>{_w}</b> is the worst-performing lane at "
                 f"<b>{_g.min():.0f}%</b> on-time — start the scheduling/loading "
                 f"review there before it reaches a key account.",
                 tone="bad" if _g.min() < 70 else "warn")

delayed = utrips[utrips["punctuality"] == "Delay"].copy()
e = st.columns(3)
with e[0]:
    kpi_card("Delayed trips", f"{len(delayed):,}", status="bad" if len(delayed) else "good")
with e[1]:
    drate = 100.0 * len(delayed) / max(1, len(utrips))
    kpi_card("Delay rate", f"{drate:.1f}%", status="warn" if drate >= 5 else "good")
with e[2]:
    kpi_card("Sectors affected", f"{delayed['sector'].nunique()}", status="neutral")

if not delayed.empty:
    by_sec = (delayed.groupby("sector").size().reset_index(name="delays")
              .sort_values("delays", ascending=False).head(10))
    fig_e = px.bar(by_sec.sort_values("delays"), x="delays", y="sector", orientation="h",
                   text="delays", color="delays",
                   color_continuous_scale=[[0, TANG], [1, BAD]],
                   labels={"sector": "", "delays": "Delayed trips"})
    fig_e.update_layout(paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="rgba(0,0,0,0)", height=320, coloraxis_showscale=False,
                        margin=dict(t=20, b=20, l=20, r=20), title="Delays by Sector")
    fig_e.update_traces(textposition="outside")
    st.plotly_chart(fig_e, use_container_width=True)

    exc = delayed[["date", "vehicle", "sector", "supervisor",
                   "transit_status", "running_status"]].copy()
    exc["date"] = exc["date"].dt.strftime("%d %b %Y")
    exc.columns = ["Date", "Vehicle", "Sector", "Supervisor", "Transit", "Running status"]
    st.dataframe(exc, use_container_width=True, hide_index=True, height=280)
else:
    st.success("No delayed trips in the selected range.")

st.markdown("---")

section("Trip Log", "One row per trip, on its sheet Loading Date (deduped).")
with st.expander("View / Export full trip log", expanded=False):
    q = st.text_input("Search vehicle / sector / supervisor", key="fl_search")
    log = utrips.copy()
    if q:
        m = (log["vehicle"].str.contains(q, case=False, na=False)
             | log["sector"].str.contains(q, case=False, na=False)
             | log["supervisor"].str.contains(q, case=False, na=False))
        log = log[m]
    show = log[["date", "vehicle", "sector", "material", "load_qty",
                "supervisor", "punctuality", "eta", "reached_dt",
                "transit_status"]].copy()
    show["date"] = show["date"].dt.strftime("%d %b %Y")
    for _dc in ("eta", "reached_dt"):
        show[_dc] = show[_dc].dt.strftime("%d %b").fillna("—")
    show.columns = ["Loaded", "Vehicle", "Sector", "Material", "Load (MT)",
                    "Supervisor", "Punctuality", "ETA", "Reached", "Transit Status"]
    st.dataframe(show, use_container_width=True, hide_index=True, height=420)
    st.download_button("⬇ Download CSV", log.to_csv(index=False).encode("utf-8"),
                       file_name="trips_by_loading_date.csv", mime="text/csv")
