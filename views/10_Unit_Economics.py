"""Unit economics per trip and per tonne."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from lib import format as fmt
from lib import fleet_data, theme
from lib.widgets import kpi_card, section, takeaway

theme.page_header("💹", "Unit Economics",
                  (("Cost per km · per tonne-km · per trip · per lane — "
                   "EastFreight demo data")))
st.caption('Fuel cost per km comes from the fuel ledger, payload and lane figures from the load ledger, and distance from the daily tracker.')

_GEN = fleet_data.GEN


@st.cache_data(show_spinner=False)
def _load(name: str) -> pd.DataFrame:
    p = _GEN / f"{name}.parquet"
    if not p.exists():
        return pd.DataFrame()
    d = pd.read_parquet(p)
    if "date" in d.columns:
        d["date"] = pd.to_datetime(d["date"], errors="coerce")
    return d


def _norm(s) -> str:
    return "".join(ch for ch in str(s).upper() if ch.isalnum())


fuel = _load("fuel_real")
for col in ("litres", "amount_rs", "mileage_kmpl"):
    if col in fuel.columns:
        fuel[col] = pd.to_numeric(fuel[col], errors="coerce")
own = _load("loads_own")
mkt = _load("loads_market")
vm = _load("vehicle_master")
rm = _load("route_master")
trips = fleet_data.trips()

if fuel.empty and own.empty and mkt.empty:
    st.warning('No data found. Run `python -m data.demo_generator` first.')
    st.stop()

fuel = fuel[fuel["date"].notna()].copy()
period = fuel["date"].dt.to_period("M").max() if not fuel.empty else None
fuel_p = fuel[fuel["date"].dt.to_period("M") == period] if period is not None else fuel
period_label = period.strftime("%b %Y") if period is not None else "latest"
fuel_spend = float(fuel_p["amount_rs"].sum(skipna=True))
fuel_litres = float(fuel_p["litres"].sum(skipna=True))
eff_price = fuel_spend / fuel_litres if fuel_litres else 0.0
mil_all = fuel["mileage_kmpl"]
mil_all = mil_all[mil_all.between(1.5, 6.5)] if "mileage_kmpl" in fuel.columns else pd.Series(dtype=float)
fleet_mileage = float(mil_all.mean()) if len(mil_all) else 0.0
rs_km = eff_price / fleet_mileage if fleet_mileage else 0.0

capmap = (dict(zip(vm["vehicle"], pd.to_numeric(vm["capacity_mt"], errors="coerce")))
          if not vm.empty else {})


def _payload(df: pd.DataFrame):
    if df.empty:
        return pd.Series(dtype=float), pd.Series(dtype=float)
    d = df.copy()
    d["q"] = pd.to_numeric(d["quantity_mt"], errors="coerce")
    d["cap"] = d["vehicle"].map(capmap)
    d = d[(d["q"] > 0) & (d["cap"] > 0)]
    return (d["q"] / d["cap"] * 100.0), d["q"]


u_parts, q_parts = [], []
for _df in (own, mkt):
    u, q = _payload(_df)
    if len(u):
        u_parts.append(u); q_parts.append(q)
util = pd.concat(u_parts) if u_parts else pd.Series(dtype=float)
avg_payload = float(pd.concat(q_parts).mean()) if q_parts else 0.0
rs_mtkm = rs_km / avg_payload if avg_payload else 0.0

dist = {}
if not rm.empty:
    rm["distance_km"] = pd.to_numeric(rm["distance_km"], errors="coerce")
    dist = {_norm(r): d for r, d in zip(rm["route_name"], rm["distance_km"]) if pd.notna(d)}
lane = pd.DataFrame()
if not mkt.empty and dist:
    m = mkt.copy()
    m["q"] = pd.to_numeric(m["quantity_mt"], errors="coerce")
    m["dist"] = m["route"].map(lambda r: dist.get(_norm(r)))
    m = m.dropna(subset=["dist", "q"])
    if not m.empty:
        lane = (m.groupby("route")
                .agg(trips=("q", "size"), avg_mt=("q", "mean"), dist=("dist", "first"))
                .reset_index())
        lane["fuel_cost_trip"] = lane["dist"] * rs_km
        lane["fuel_floor"] = lane["fuel_cost_trip"] / lane["avg_mt"]
        lane = lane.sort_values("trips", ascending=False)
avg_cost_trip = (float((lane["fuel_cost_trip"] * lane["trips"]).sum() / lane["trips"].sum())
                 if not lane.empty else 0.0)

takeaway(
    "Per-unit cost economics — the part you can't see on the other pages. There's still "
    "**no freight rate card**, so instead of margin we show the **fuel-cost floor (₹/MT) per lane**: "
    "the minimum freight you must charge just to cover diesel. Anything below it loses money before "
    "driver, toll and R&M.", tone="neutral")

section("Headline — cost per unit", caption=f"Fuel anchored to {period_label}; diesel {fmt.per_litre(eff_price)} · fleet {fleet_mileage:.2f} km/L")
c = st.columns(4)
with c[0]:
    kpi_card("Fuel ₹ / km", f"₹{rs_km:.1f}", sub="diesel ÷ mileage", status="warn", hero=True)
with c[1]:
    kpi_card("Fuel ₹ / tonne-km", f"₹{rs_mtkm:.2f}", sub=f"at {avg_payload:.0f} MT/load")
with c[2]:
    over = (util > 100).mean() * 100 if len(util) else 0
    kpi_card("Payload Utilisation", f"{util.median():.0f}%" if len(util) else "—",
             sub=f"{over:.0f}% over rated", status="good" if len(util) and util.median() >= 90 else "neutral")
with c[3]:
    kpi_card("Fuel Cost / Trip", f"₹{avg_cost_trip/1e3:.1f}K" if avg_cost_trip else "—",
             sub="trip-weighted avg")

st.markdown("---")

section("Monthly Tonnage Moved (MT)",
        caption="Unified tonnage — every weight counted "
                "once: master weights, filled from the trip's own CN where the "
                "master didn't weigh, hired CNs added, and **grey = estimated at "
                "rated truck capacity** for delivered trips no sheet weighed. "
                "History builds month by month as the sheets grow.")
_uni = fleet_data.unified_tonnage()
if not _uni.empty:
    _um = _uni[_uni["mt"] > 0].copy()
    _um["band"] = "Own fleet (recorded)"
    _um.loc[_um["channel"] == "Hired vehicle", "band"] = "Hired CN (recorded)"
    _um.loc[_um["estimated"], "band"] = "Estimated (capacity)"
    _um["m"] = pd.to_datetime(_um["date"], errors="coerce").dt.to_period("M")
    mon = (_um.dropna(subset=["m"]).pivot_table(
        index="m", columns="band", values="mt", aggfunc="sum")
        .fillna(0.0).sort_index())
    mon.index = [p.strftime("%b %Y") for p in mon.index]
    mon["total"] = mon.sum(axis=1)
    mon = mon[mon["total"] > 0]
    _lm = mon.iloc[-1]
    _rec_lm = _lm["total"] - _lm.get("Estimated (capacity)", 0.0)

    _is_mtd = mon.index[-1] == pd.Timestamp.now().strftime("%b %Y")
    mk = st.columns([2, 1, 1])
    with mk[0]:
        kpi_card(f"Tonnage · {mon.index[-1]}", f"~{_lm['total']/1000:,.1f}K MT",
                 sub="recorded + estimated · month to date" if _is_mtd
                 else "recorded + estimated",
                 hero=True, status="neutral")
    with mk[1]:
        kpi_card("Recorded", f"{_rec_lm/1000:,.1f}K MT",
                 sub="own fleet + hired CN, counted once")
    with mk[2]:
        kpi_card("Estimated", f"{_lm.get('Estimated (capacity)', 0.0)/1000:,.1f}K MT",
                 sub="delivered, no weight · at rated capacity")

    _BANDS = {"Own fleet (recorded)": theme.PWC_TANGERINE,
              "Hired CN (recorded)": theme.PWC_GOLD,
              "Estimated (capacity)": "#6B7280"}
    fig_mon = go.Figure()
    for _b, _hex in _BANDS.items():
        if _b in mon.columns:
            fig_mon.add_bar(x=mon.index, y=mon[_b], name=_b, marker_color=_hex)
    fig_mon.add_trace(go.Scatter(
        x=mon.index, y=mon["total"], mode="text",
        text=[f"~{v/1000:,.1f}K" for v in mon["total"]],
        textposition="top center", textfont=dict(size=12, color=theme.INK),
        showlegend=False, hoverinfo="skip"))
    fig_mon.update_layout(
        barmode="stack", paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", title="Tonnage moved per month (MT)",
        xaxis_title="", yaxis=dict(title="MT / month",
                                   range=[0, float(mon["total"].max()) * 1.18]),
        height=360,
        legend=dict(orientation="h", yanchor="top", y=-0.22, x=0),
        margin=dict(t=44, b=80, l=20, r=20))
    st.plotly_chart(fig_mon, use_container_width=True)
    st.caption("The estimate is stated, never blended: grey = delivered trips "
               "with no weight in any sheet, valued at the truck's rated "
               "capacity. Trips still en route stay uncounted.")

st.markdown("---")

section("Distance Run — kilometres the fleet moved per day",
        caption="**Loaded** Running Km (carrying material) **+ Empty Move** km "
                "(running back empty) from the daily tracker. Headline = the most "
                "recent day the team has filled in.")
loaded = trips.copy() if not trips.empty else pd.DataFrame()
if not loaded.empty and "running_km" in loaded.columns:
    loaded["running_km"] = pd.to_numeric(loaded["running_km"], errors="coerce")
    loaded = loaded[loaded["running_km"] > 0]
idle_all = fleet_data.load("daily_idle")
empty = idle_all[idle_all.get("category") == "Empty Move"].copy() if not idle_all.empty else pd.DataFrame()
if not empty.empty and "running_km" in empty.columns:
    empty["date"] = pd.to_datetime(empty["date"], errors="coerce")
    empty["running_km"] = pd.to_numeric(empty["running_km"], errors="coerce")
    empty = empty[empty["running_km"] > 0]
else:
    empty = pd.DataFrame(columns=["date", "vehicle", "running_km"])

if not loaded.empty or not empty.empty:
    days = [s["date"].max() for s in (loaded, empty) if not s.empty]
    last_day = max(days)
    lk = float(loaded.loc[loaded["date"] == last_day, "running_km"].sum()) if not loaded.empty else 0.0
    ek = float(empty.loc[empty["date"] == last_day, "running_km"].sum()) if not empty.empty else 0.0
    total_km = lk + ek
    l_trucks = int(loaded.loc[loaded["date"] == last_day, "vehicle"].nunique()) if not loaded.empty else 0
    e_trucks = int(empty.loc[empty["date"] == last_day, "vehicle"].nunique()) if not empty.empty else 0
    empty_share = (100.0 * ek / total_km) if total_km else 0.0
    diesel_cost = total_km * rs_km

    cc = st.columns(4)
    with cc[0]:
        kpi_card("Kms moved", f"{total_km:,.0f} km", sub=last_day.strftime("%d %b %Y"),
                 status="neutral", hero=True,
                 help="Total distance the fleet moved that day — loaded Running Km "
                      "plus Empty Move repositioning km, from the daily tracker.")
    with cc[1]:
        kpi_card("Loaded (with material)", f"{lk:,.0f} km",
                 sub=f"{l_trucks} trucks · {100-empty_share:.0f}% of km", status="good",
                 help="Distance run carrying material — the top tracking block's "
                      "Running Km. This is the productive, billable movement.")
    with cc[2]:
        kpi_card("Empty repositioning", f"{ek:,.0f} km",
                 sub=f"{e_trucks} trucks · {empty_share:.0f}% deadhead",
                 status="warn" if empty_share >= 20 else "neutral",
                 help="Empty Move km — trucks running empty back to a loading point "
                      "after unloading. Deadhead: distance with no revenue. Lower is "
                      "better; high deadhead is a backhaul opportunity.")
    with cc[3]:
        kpi_card("Est. diesel for the day",
                 fmt.lakh(diesel_cost) if diesel_cost else "—",
                 sub=f"@ ₹{rs_km:.1f}/km", status="warn",
                 help="Total km × the fleet fuel ₹/km above — the diesel cost of "
                      "that day's running. Indicative, not the billed cost.")

    ld = (loaded.groupby(loaded["date"].dt.normalize())["running_km"].sum()
          if not loaded.empty else pd.Series(dtype=float))
    ed = (empty.groupby(empty["date"].dt.normalize())["running_km"].sum()
          if not empty.empty else pd.Series(dtype=float))
    trend = (pd.concat([ld.rename("loaded"), ed.rename("empty")], axis=1)
             .fillna(0.0).sort_index().tail(14))
    if len(trend) >= 2:
        fig = go.Figure()
        fig.add_bar(x=trend.index, y=trend["loaded"], name="Loaded",
                    marker_color=theme.PWC_TANGERINE)
        fig.add_bar(x=trend.index, y=trend["empty"], name="Empty (deadhead)",
                    marker_color=theme.NEUTRAL)
        fig.update_layout(
            barmode="stack", paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)", title="Km moved per day — loaded + empty",
            xaxis_title="", yaxis=dict(title="km / day"), height=360,
            legend=dict(orientation="h", yanchor="top", y=-0.22, x=0),
            margin=dict(t=44, b=80, l=20, r=20))
        st.plotly_chart(fig, use_container_width=True)

    takeaway(
        f"On **{last_day:%d %b}** the fleet moved **{total_km:,.0f} km** — "
        f"**{lk:,.0f} km loaded** ({l_trucks} trucks) **+ {ek:,.0f} km empty** "
        f"repositioning ({e_trucks} trucks) — about **{fmt.lakh(diesel_cost)} of "
        f"diesel** at the fleet's ₹{rs_km:.1f}/km. Empty running is "
        f"**{empty_share:.0f}% deadhead**" +
        ("** — worth a backhaul look.**" if empty_share >= 20 else ", which is healthy."),
        tone="warn" if empty_share >= 20 else "neutral")
else:
    st.info("No **Running Km** captured yet. Once the team fills the Running Km / "
            "Empty Move km columns in the daily tracker and you sync from Google "
            "Sheets, the day's distance shows here.")

st.markdown("---")

section(f"Daily Fuel Cost — what the fleet burns per day · {period_label}",
        caption="Real diesel spend per day, straight from the fuel report. The "
                "all-in daily cash-out (toll, driver, R&M) lives in the BANK sheet "
                "— not yet ingested — so this is the fuel slice, the biggest piece.")
day = (fuel_p.groupby(fuel_p["date"].dt.normalize())["amount_rs"].sum()
       .reset_index().sort_values("date"))
day.columns = ["date", "spend"]
if len(day):
    avg_day = float(day["spend"].mean())
    peak = day.loc[day["spend"].idxmax()]
    show_text = len(day) <= 14
    col_l, col_r = st.columns([3, 2])
    with col_l:
        fig = go.Figure(go.Bar(
            x=day["date"], y=day["spend"], marker_color=theme.PWC_TANGERINE,
            cliponaxis=False,
            text=[fmt.rupees(v) for v in day["spend"]] if show_text else None,
            textposition="outside"))
        fig.add_hline(y=avg_day, line_dash="dot", line_color=theme.GOOD,
                      annotation_text=f"avg {fmt.rupees(avg_day)}/day")
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)", title="Diesel spend per day (₹)",
            xaxis_title="", yaxis=dict(title="₹ / day",
                                       range=[0, float(day["spend"].max()) * 1.2]),
            height=360, showlegend=False, margin=dict(t=40, b=20, l=20, r=20))
        st.plotly_chart(fig, use_container_width=True)
    with col_r:
        kpi_card("Avg fuel cost / day", fmt.rupees(avg_day), status="warn",
                 help=f"Average real diesel spend per day with fuel data in "
                      f"{period_label}, summed from the fuel report.")
        st.write("")
        kpi_card("Peak day", fmt.rupees(float(peak["spend"])),
                 sub=peak["date"].strftime("%d %b"), status="warn",
                 help="Single highest diesel-spend day in the window.")
        st.write("")
        kpi_card(f"{period_label} fuel total", fmt.rupees(float(day["spend"].sum())),
                 sub=f"{len(day)} days with fuel data", status="neutral",
                 help="Total diesel spend across the days that have fuel readings "
                      "this month — not every calendar day.")
    takeaway(
        f"The fleet burns about **{fmt.rupees(avg_day)} of diesel a day** across the "
        f"{len(day)} fuelled days in {period_label}, peaking at "
        f"**{fmt.rupees(float(peak['spend']))}** on {peak['date']:%d %b}. Fuel is the "
        "largest controllable cost — the per-truck ₹/km list below is where to attack it.",
        tone="warn")
else:
    st.info(f"No daily fuel spend recorded in {period_label}.")

st.markdown("---")

section("Lane Economics — fuel cost to serve & break-even fuel floor",
        caption="Hired-vehicle lanes (carry a route); distance from the route master. "
                "Floor ₹/MT = diesel cost to run the lane ÷ tonnes carried.")
if not lane.empty:
    top = lane.head(10).copy()
    col_l, col_r = st.columns([3, 2])
    with col_l:
        bar = top.sort_values("fuel_floor")
        colors = [theme.BAD if v >= 250 else (theme.PWC_TANGERINE if v >= 150 else theme.GOOD)
                  for v in bar["fuel_floor"]]
        fig = go.Figure(go.Bar(
            x=bar["fuel_floor"], y=[r[:34] for r in bar["route"]], orientation="h",
            marker_color=colors, cliponaxis=False,
            text=[f"₹{v:,.0f}/MT" for v in bar["fuel_floor"]], textposition="outside"))
        _xmax = float(bar["fuel_floor"].max()) * 1.22 if len(bar) else 1.0
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)", title="Break-even fuel floor by lane (₹/MT)",
            xaxis=dict(title="₹/MT to cover diesel", range=[0, _xmax]),
            yaxis_title="",
            height=max(340, len(bar) * 34), margin=dict(t=40, b=20, l=20, r=80))
        st.plotly_chart(fig, use_container_width=True)
    with col_r:
        disp = top.copy()
        disp["route"] = disp["route"].str.slice(0, 30)
        disp["dist"] = disp["dist"].apply(lambda x: f"{x:,.0f} km")
        disp["avg_mt"] = disp["avg_mt"].apply(lambda x: f"{x:.0f}")
        disp["fuel_cost_trip"] = disp["fuel_cost_trip"].apply(lambda x: f"₹{x/1e3:.1f}K")
        disp["fuel_floor"] = disp["fuel_floor"].apply(lambda x: f"₹{x:,.0f}")
        disp = disp[["route", "trips", "dist", "avg_mt", "fuel_cost_trip", "fuel_floor"]]
        disp.columns = ["Lane", "Trips", "Distance", "MT/load", "Fuel/trip", "Floor ₹/MT"]
        st.dataframe(disp, use_container_width=True, hide_index=True, height=max(340, len(disp) * 34))
    busiest = lane.iloc[0]
    takeaway(
        f"Your busiest lane (**{busiest['route'][:42]}**, {int(busiest['trips'])} trips, "
        f"{busiest['dist']:.0f} km) burns **₹{busiest['fuel_cost_trip']/1e3:.1f}K of diesel per trip** — "
        f"so the freight rate must clear **₹{busiest['fuel_floor']:,.0f}/MT** just to break even on fuel. "
        "Capture the actual rate per lane and this becomes true margin.", tone="warn")
else:
    st.info("Lane economics needs the route master + hired-load routes — not available in this dataset.")

st.markdown("---")

section("Payload Utilisation — are trucks running full?",
        caption="Load carried ÷ rated capacity, per consignment (own + hired).")
if len(util):
    col_l, col_r = st.columns([3, 2])
    with col_l:
        fig = px.histogram(util.clip(50, 140), nbins=24,
                           labels={"value": "Payload utilisation (%)", "count": "Loads"})
        fig.add_vline(x=100, line_dash="dot", line_color=theme.BAD,
                      annotation_text="rated cap")
        fig.update_traces(marker_color=theme.PWC_TANGERINE)
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)",
                          plot_bgcolor="rgba(0,0,0,0)", title="Distribution of payload fill",
                          height=340, showlegend=False, margin=dict(t=40, b=20, l=20, r=20))
        st.plotly_chart(fig, use_container_width=True)
    with col_r:
        over = (util > 100).mean() * 100
        under = (util < 85).mean() * 100
        kpi_card("Median fill", f"{util.median():.0f}%", status="good")
        st.write("")
        kpi_card("Loads over rated cap", f"{over:.0f}%", status="warn")
        st.write("")
        kpi_card("Loads under 85%", f"{under:.0f}%",
                 status="bad" if under > 15 else "good")
    takeaway(
        f"Fill is strong — median **{util.median():.0f}%** of rated capacity — but **{(util>100).mean()*100:.0f}% "
        "of loads run over rating.** Overloading lifts MT-per-trip but it's exactly what drives the "
        "RTO overloading fines, faster tyre wear and R&M seen in the daily cash sheets. Worth pricing "
        "that risk in, or capping it.", tone="warn")

st.markdown("---")

section("Cost Spread — which trucks cost most per km",
        caption="Lower mileage = higher ₹/km. The bottom of this list is where fuel money leaks.")
if "mileage_kmpl" in fuel.columns and fuel["mileage_kmpl"].notna().any():
    vm_mil = (fuel[fuel["mileage_kmpl"].between(1.5, 6.5)]
              .groupby("vehicle")["mileage_kmpl"].mean().reset_index())
    vm_mil["rs_km"] = eff_price / vm_mil["mileage_kmpl"]
    vm_mil = vm_mil.sort_values("rs_km", ascending=False).head(15)
    fig = go.Figure(go.Bar(
        x=vm_mil["rs_km"], y=vm_mil["vehicle"], orientation="h",
        marker_color=[theme.BAD if v >= rs_km * 1.15 else theme.NEUTRAL for v in vm_mil["rs_km"]],
        text=[f"₹{v:.0f}/km ({m:.1f} km/L)" for v, m in zip(vm_mil["rs_km"], vm_mil["mileage_kmpl"])],
        textposition="outside"))
    fig.add_vline(x=rs_km, line_dash="dot", line_color=theme.GOOD,
                  annotation_text=f"fleet ₹{rs_km:.0f}/km")
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", title="Costliest 15 trucks (₹/km)",
                      xaxis_title="₹ / km", yaxis_title="", height=480,
                      margin=dict(t=40, b=20, l=20, r=120))
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Red = running ≥15% above the fleet ₹/km. These are the trucks to service / "
               "retrain drivers on first — the single highest-ROI fuel action.")
else:
    st.info("Per-truck mileage needs the older fuel-format readings (odometer/km).")

st.markdown("---")

section("What Unlocks a True Margin View")
takeaway(
    "**1 · Freight rate card** (₹/MT by lane) — the lane floors above are the cost side; add the rate "
    "you actually charge and every lane becomes margin per trip & per customer.", tone="warn")
takeaway(
    "**2 · Complete the trip log** — one row per loaded trip (vehicle · date · lane · MT · rate). "
    "It would also let ₹/km and ₹/MT-km be computed exactly, not estimated from fleet averages.",
    tone="neutral")
