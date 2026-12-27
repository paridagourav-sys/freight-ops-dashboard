"""Loading by plant."""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from lib import geo, fleet_data, theme
from lib.widgets import kpi_card, manifest_summary, section, takeaway, vehicle_manifest

theme.page_header("🏭", "Plant Loading",
                  (("Vehicles loaded per plant → clients, per day — EastFreight "
                   "demo data")))

t = fleet_data.trips_by_loading()
if t.empty or "sector" not in t.columns:
    st.warning('No data found. Run `python -m data.demo_generator` first.')
    st.stop()

t = t.copy()
t["date"] = pd.to_datetime(t["date"], errors="coerce")
_sec = t["sector"].astype(str).str.strip().str.upper()
mask = _sec.str.contains("-", na=False) & t["date"].notna()
t, _sec = t[mask].copy(), _sec[mask]
t["origin"] = _sec.str.split("-").str[0].str.strip()
t["client"] = _sec.str.split("-").str[1].str.strip().map(geo.display_name)
t["plant_key"] = t["origin"].map(geo.origin_plant)
t["plant"] = t["plant_key"].map(
    lambda k: geo.PLANTS[k][0] if k in geo.PLANTS else "Other / unmapped")
t["load_qty"] = pd.to_numeric(t["load_qty"], errors="coerce")

paper = fleet_data.paper_only_loads()
if paper.empty:
    paper = pd.DataFrame(columns=["date", "vehicle", "source", "origin",
                                  "destination", "material", "quantity_mt", "hired"])
paper = paper.copy()
paper["date"] = pd.to_datetime(paper["date"], errors="coerce")
paper = paper[paper["date"].notna()].copy()
paper["hired"] = paper.get("hired", pd.Series(dtype=bool)).astype(bool)
paper["plant_key"] = paper["origin"].map(geo.origin_plant)
paper["plant"] = paper["plant_key"].map(
    lambda k: geo.PLANTS[k][0] if k in geo.PLANTS else "Other / unmapped")
paper["client"] = paper["destination"].astype(str).str.strip().str.title()
paper.loc[paper["hired"], "client"] = paper.loc[paper["hired"], "client"] + " · hired"
paper["load_qty"] = pd.to_numeric(paper["quantity_mt"], errors="coerce")

_PLANT_HEX = {v[0]: "#%02x%02x%02x" % tuple(v[3]) for v in geo.PLANTS.values()}
_PLANT_HEX["Other / unmapped"] = "#7C8DA6"
_PLANT_HEX["Papers pending"] = "#1F4E79"
_PLANT_HEX["Hired (papers)"] = "#7E5A6E"


def _hex(label: str) -> str:
    return _PLANT_HEX.get(label, "#7C8DA6")


def _tint(hex_color: str, f: float = 0.55) -> str:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    r, g, b = (int(c + (255 - c) * f) for c in (r, g, b))
    return f"#{r:02x}{g:02x}{b:02x}"


takeaway(
    "How many trucks loaded at each plant each day, and which clients they served — "
    "read from the daily tracker's lane (origin → destination), **each trip counted "
    "once, on its sheet Loading Date (col B)**. Because the tracker runs 1–2 days "
    "behind the loading papers, the **Load-Unload sheet now complements it**: loads "
    "whose papers are in but whose tracker entry isn't yet show as **papers pending** "
    "(blue), and market CNs on non-fleet trucks as **hired** (purple) — tagged, never "
    "blended into the tracker-confirmed count. They upgrade to full tracked trips "
    "automatically on a later sync."
    + (""),
    tone="neutral")

days = sorted(set(t["date"].dt.normalize()) | set(paper["date"].dt.normalize()),
              reverse=True)
labels = [pd.Timestamp(d).strftime("%d %b %Y") for d in days]
section("Pick a day")
pick = st.selectbox("Loading day", labels, index=0, label_visibility="collapsed")
day = days[labels.index(pick)]
d = t[t["date"].dt.normalize() == day].copy()
pday = paper[paper["date"].dt.normalize() == day].copy()
p_own = pday[~pday["hired"]]
p_hired = pday[pday["hired"]]

lap = fleet_data.loaded_awaiting_program()
if not lap.empty:
    lap = lap[pd.to_datetime(lap["date"], errors="coerce").dt.normalize() == day]
_counted_pv = set(pd.concat([d["vehicle"], pday["vehicle"]])
                  .astype(str).str.replace(" ", ""))
lap_vehicles = ([] if lap.empty else
                [v for v in lap["vehicle"].astype(str).str.replace(" ", "").unique()
                 if v not in _counted_pv])
lap_n = len(lap_vehicles)

if st.session_state.get("_pl_last_day") != pick:
    st.session_state.pop("pl_plant_pick", None)
    st.session_state.pop("pl_client_pick", None)
    st.session_state.pop("_pl_last_click_id", None)
    st.session_state["_pl_last_day"] = pick

section(f"Loading on {pick}",
        caption="Each loaded trip = one truck dispatched from a plant to a client, "
                "counted on its **loading day** — from the tracker (col B) plus, "
                "where the tracker hasn't caught up yet, the Load-Unload papers.")
dall = pd.concat([
    d.assign(basis="Tracker")[["plant", "client", "vehicle", "load_qty", "basis"]],
    p_own.assign(basis="Papers")[["plant", "client", "vehicle", "load_qty", "basis"]],
    p_hired.assign(basis="Hired")[["plant", "client", "vehicle", "load_qty", "basis"]],
], ignore_index=True)
_v = lambda s: int(s.astype(str).str.replace(" ", "").nunique())
veh_trk, veh_pap, veh_hired = _v(d["vehicle"]), _v(p_own["vehicle"]), _v(p_hired["vehicle"])
veh = veh_trk + veh_pap + veh_hired + lap_n
loads = int(len(d) + len(p_own))
hired_n = int(len(p_hired))
total_loads = loads + hired_n
plants_active = int(dall.loc[dall["plant"] != "Other / unmapped", "plant"].nunique())
clients = int(dall["client"].nunique())
due = t[t["eta"].dt.normalize() == day] if "eta" in t.columns else t.iloc[0:0]
due_n = int(len(due))
due_reached = int(due["transit_status"].astype(str).str.strip().str.upper()
                  .eq("REACHED").sum()) if due_n else 0
by_plant = (dall.groupby("plant")
            .agg(loads=("vehicle", "size"), vehicles=("vehicle", "nunique"),
                 mt=("load_qty", "sum"))
            .sort_values("loads", ascending=False))
top_plant = by_plant.index[0] if len(by_plant) else "—"
top_loads = int(by_plant["loads"].iloc[0]) if len(by_plant) else 0

if veh_pap or veh_hired or lap_n:
    _sub_bits = [f"{veh_trk} tracker"]
    if veh_pap:
        _sub_bits.append(f"{veh_pap} papers")
    if veh_hired:
        _sub_bits.append(f"{veh_hired} hired")
    if lap_n:
        _sub_bits.append(f"{lap_n} no program yet")
    _veh_sub = " · ".join(_sub_bits)
else:
    _veh_sub = f"{loads} loads (trips)"
c = st.columns(5)
with c[0]:
    kpi_card("Vehicles loaded", f"{veh}", sub=_veh_sub, hero=True,
             status="neutral", help="TOTAL distinct trucks that loaded this day, from "
                                     "both sheets. Breakup (when sources differ): "
                                     "'tracker' = trips on the master tracker (Loading "
                                     "Date, col B), each counted once; 'papers' = loads "
                                     "whose loading papers are in the Load-Unload sheet "
                                     "but whose tracker entry hasn't landed yet (usually "
                                     "1–2 days); 'hired' = market CNs on non-fleet "
                                     "trucks; 'no program yet' = trucks the tracker's "
                                     "Loading Point block marks LOADED — loaded at the "
                                     "plant but not yet given a destination, so they "
                                     "have no lane in the charts below. No overlap — "
                                     "each truck is counted from one source only.")
with c[1]:
    kpi_card("Plants loading", f"{plants_active}", sub="named plants active",
             help="Distinct named loading plants that dispatched at least one truck.")
with c[2]:
    kpi_card("Busiest plant", top_plant.split(",")[0] if top_plant != "—" else "—",
             sub=f"{top_loads} loads", status="good")
with c[3]:
    kpi_card("Clients served", f"{clients}", sub="distinct destinations")
with c[4]:
    kpi_card("Due to arrive", f"{due_n}",
             sub=f"{due_reached} already reached" if due_n else "per sheet ETA",
             help="Trips whose ETA (col D) falls on this day — loaded on an earlier "
                  "day and expected at their destination today.")

if len(pday):
    st.caption(f"📄 {len(pday)} load(s) on this day are so far known only from the "
               "loading papers (Load-Unload sheet) — the tracker usually catches up "
               "within 1–2 days, and these rows upgrade automatically when it does.")
if lap_n:
    st.caption(f"🚚 {lap_n} truck(s) loaded at a plant but **awaiting a program** "
               f"(no destination assigned yet): {', '.join(sorted(lap_vehicles))} — "
               "from the tracker's Loading Point block, 'LOADED' remark in the "
               "24 Hrs Running Km column. Counted in Vehicles loaded, but absent "
               "from the lane charts below until a program is given.")

col_l, col_r = st.columns([3, 2])
with col_l:
    bp = by_plant.reset_index()
    fig = go.Figure(go.Bar(
        x=bp["loads"], y=bp["plant"], orientation="h",
        marker_color=[_hex(p) for p in bp["plant"]], cliponaxis=False,
        text=[f"{v} loads · {int(vh)} trucks" for v, vh in zip(bp["loads"], bp["vehicles"])],
        textposition="outside"))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        title=f"Loads by plant · {pick} — total {total_loads} loads · {veh} trucks",
        xaxis=dict(title="loads (trucks dispatched)",
                   range=[0, float(bp["loads"].max()) * 1.25 if len(bp) else 1]),
        yaxis=dict(title="", autorange="reversed"),
        height=max(320, len(bp) * 38), margin=dict(t=40, b=20, l=20, r=110))
    st.plotly_chart(fig, use_container_width=True)
with col_r:
    disp = by_plant.reset_index()
    _tot_mt = float(pd.to_numeric(by_plant["mt"], errors="coerce").fillna(0).sum())
    disp = pd.concat([disp, pd.DataFrame([{
        "plant": "TOTAL", "vehicles": int(disp["vehicles"].sum()),
        "loads": int(disp["loads"].sum()), "mt": _tot_mt}])], ignore_index=True)
    disp["mt"] = disp["mt"].apply(lambda x: f"{x:,.0f}" if x and x > 0 else "—")
    disp = disp[["plant", "vehicles", "loads", "mt"]]
    disp.columns = ["Plant", "Trucks", "Loads", "MT*"]
    st.dataframe(disp, use_container_width=True, hide_index=True,
                 height=max(320, len(disp) * 38))
    st.caption("*MT where either sheet records a weight — the tracker for tracked "
               "trips, the loading papers for papers-pending and hired loads.")

st.markdown("---")

section("Where each plant's trucks went",
        caption="Plant → client, sized by loads dispatched on the selected day — "
                "tracker + papers-pending + hired (client tiles tagged **· hired**). "
                "**Bold tile = loading plant · lighter tile = delivery client.**")
pc = (dall.groupby(["plant", "client"]).size().reset_index(name="loads")
      .sort_values("loads", ascending=False))
if len(pc):
    ids, labels, parents, values, colors = [], [], [], [], []
    ids.append("__all__"); labels.append(f"All plants · {pick}"); parents.append("")
    values.append(int(pc["loads"].sum())); colors.append("#E5E1D8")
    for plant, tot in pc.groupby("plant")["loads"].sum().items():
        ids.append(plant); labels.append(plant); parents.append("__all__")
        values.append(int(tot)); colors.append(_tint(_hex(plant), 0.45))
    for r in pc.itertuples():
        ids.append(f"{r.plant}/{r.client}"); labels.append(r.client)
        parents.append(r.plant); values.append(int(r.loads))
        colors.append(_tint(_hex(r.plant), 0.75))
    fig = go.Figure(go.Treemap(
        ids=ids, labels=labels, parents=parents, values=values,
        marker=dict(colors=colors, line=dict(width=2, color="#F7F6F2")),
        branchvalues="total", textinfo="label+value", tiling=dict(pad=2),
        hovertemplate="<b>%{label}</b><br>%{value} loads<extra></extra>"))
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", height=460,
                      margin=dict(t=20, b=10, l=10, r=10))
    _tm_event = st.plotly_chart(fig, use_container_width=True, on_select="rerun",
                                selection_mode="points", key=f"plant_treemap_{pick}")
    _pts = ((_tm_event or {}).get("selection") or {}).get("points") or []
    _tid = str(_pts[0].get("id") or _pts[0].get("label") or "") if _pts else ""
    lines = []
    for plant in by_plant.index[:8]:
        if plant == "Other / unmapped":
            continue
        sub = pc[pc["plant"] == plant].head(4)
        dests = ", ".join(f"{r.client} ({r.loads})" for r in sub.itertuples())
        lines.append(f"- **{plant}** → {dests}")
    if lines:
        takeaway("On **" + pick + "**:\n" + "\n".join(lines), tone="neutral")

    section("Vehicle detail",
            caption="Click a tile above, or pick a plant (and optionally a "
                    "client) below, for the trucks behind it.")

    PLANT_KEY, CLIENT_KEY = "pl_plant_pick", "pl_client_pick"
    _plant_totals = pc.groupby("plant")["loads"].sum().sort_values(ascending=False)
    _plant_options = list(_plant_totals.index)

    if _tid and _tid != st.session_state.get("_pl_last_click_id"):
        st.session_state["_pl_last_click_id"] = _tid
        _cp, _cc = (_tid.split("/", 1) if "/" in _tid else (_tid, None))
        if _cp in _plant_options:
            st.session_state[PLANT_KEY] = _cp
            st.session_state[CLIENT_KEY] = _cc if _cc else "All clients"

    with st.container(key="pl_plant_pills"):
        sel_plant = st.pills(
            "Loading plant", _plant_options, default=_plant_options[0],
            required=True, key=PLANT_KEY,
            format_func=lambda p: f"{p} · {int(_plant_totals[p])}")

    _client_totals = (pc[pc["plant"] == sel_plant]
                      .set_index("client")["loads"].sort_values(ascending=False))
    _client_options = ["All clients"] + list(_client_totals.index)
    if st.session_state.get(CLIENT_KEY) not in _client_options:
        st.session_state[CLIENT_KEY] = "All clients"

    with st.container(key="pl_client_pills"):
        sel_client_pick = st.pills(
            "Client", _client_options, default="All clients",
            required=True, key=CLIENT_KEY,
            format_func=lambda c: c if c == "All clients"
            else f"{c} · {int(_client_totals[c])}")
    sel_client = None if sel_client_pick == "All clients" else sel_client_pick

    dd = d[d["plant"] == sel_plant]
    pp = pday[pday["plant"] == sel_plant]
    if sel_client:
        dd = dd[dd["client"] == sel_client]
        pp = pp[pp["client"] == sel_client]

    _data_asof = t["tab_date"].max().normalize()

    def _status_kind_label(r) -> tuple[str, str]:
        ts = str(r.transit_status).strip() if pd.notna(r.transit_status) else ""
        eta_s = f" · ETA {r.eta:%d %b}" if pd.notna(r.eta) else ""
        if ts.upper() == "REACHED":
            label = (f"Reached ({r.reached_dt:%d %b})" if pd.notna(r.reached_dt)
                     else "Reached")
            return "reached", label
        if ts:
            if r.tab_date.normalize() < _data_asof:
                if pd.notna(r.next_seen):
                    return "inferred", f"Reached by {r.next_seen:%d %b} (inferred)"
                return "unknown", f"Last tracked {r.tab_date:%d %b} — near {ts.title()}"
            if pd.notna(r.eta) and r.eta.normalize() < _data_asof:
                return "enroute", f"Overdue{eta_s} — near {ts.title()}"
            return "enroute", f"On the way{eta_s} — near {ts.title()}"
        return "unknown", f"Status not recorded{eta_s}"

    rows = []
    kinds = {"reached": 0, "inferred": 0, "enroute": 0, "unknown": 0,
             "paper": 0, "hired": 0}
    for r in dd.sort_values("vehicle").itertuples():
        kind, label = _status_kind_label(r)
        kinds[kind] += 1
        km = f"{r.running_km:,.0f} km" if pd.notna(r.running_km) else "—"
        rows.append({"vehicle": r.vehicle, "client": r.client, "km": km,
                     "status_kind": kind, "status_label": label})
    for r in pp.sort_values("vehicle").itertuples():
        kind = "hired" if r.hired else "paper"
        kinds[kind] += 1
        mt = (f"{r.load_qty:,.1f} MT"
              if pd.notna(r.load_qty) and r.load_qty > 0 else "—")
        label = ("Hired truck — papers only" if r.hired
                 else f"Papers received ({r.source}) — tracker pending")
        rows.append({"vehicle": r.vehicle, "client": r.client, "km": mt,
                     "status_kind": kind, "status_label": label})

    manifest_summary(kinds)
    vehicle_manifest(rows)
    st.caption("Distance = Running Km from the trip's most recent tracker entry; "
               "status = Transit Status / Reached Date vs ETA from the master tracker. "
               "**Reached (inferred)** = the trip left the tracker without a REACHED "
               "mark, but the truck was later seen loading again or standing idle — "
               "so it must have delivered by that date. **Papers …** = the load is so "
               "far known only from the Load-Unload sheet (weighed MT shown in the "
               "distance slot); it upgrades to a tracked trip when the tracker "
               "catches up. **Hired** = market CN on a non-fleet truck.")
else:
    st.info("No mapped loads on this day.")

st.markdown("---")

_p0, _p1 = t["date"].min(), t["date"].max()
section("Tonnage by plant — Load-Unload complement",
        caption=f"Period {_p0:%d %b}–{_p1:%d %b %Y}. Vehicle counts above come from the "
                "master sheet; tonnage here is filled from the **separately-maintained "
                "Load-Unload sheet** where the master doesn't weigh loads — at plant "
                "level, not matched per truck.")
_mq = pd.to_numeric(t["load_qty"], errors="coerce")
mtab = (t.assign(mq=_mq).groupby("plant")
        .agg(trips=("plant", "size"),
             master_mt=("mq", lambda s: float(s[s > 0].sum())),
             with_mt=("mq", lambda s: int((s > 0).sum())))
        .reset_index())
mtab["cov"] = (100 * mtab["with_mt"] / mtab["trips"]).round(0)
mtab = mtab.merge(geo.loadunload_mt_by_plant(), left_on="plant",
                  right_on="plant_label", how="left")
mtab["lu_mt"] = mtab["lu_mt"].fillna(0.0)


def _best(r):
    if r["cov"] >= 70 and r["master_mt"] > 0:
        return pd.Series([r["master_mt"], "Master"])
    if r["lu_mt"] > 0:
        return pd.Series([r["lu_mt"], "Load-Unload"])
    return pd.Series([r["master_mt"], "Master"])


mtab[["best_mt", "source"]] = mtab.apply(_best, axis=1)
mtab = mtab[mtab["plant"] != "Other / unmapped"].sort_values("best_mt", ascending=False)
col_l, col_r = st.columns([3, 2])
with col_l:
    bb = mtab[mtab["best_mt"] > 0]
    fig = go.Figure(go.Bar(
        x=bb["best_mt"], y=bb["plant"], orientation="h",
        marker_color=[_hex(p) for p in bb["plant"]], cliponaxis=False,
        text=[f"{v:,.0f} MT · {s}" for v, s in zip(bb["best_mt"], bb["source"])],
        textposition="outside"))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", title="Best tonnage estimate per plant (period)",
        xaxis=dict(title="MT", range=[0, float(bb["best_mt"].max()) * 1.3 if len(bb) else 1]),
        yaxis=dict(title="", autorange="reversed"),
        height=max(320, len(bb) * 40), margin=dict(t=40, b=20, l=20, r=130))
    st.plotly_chart(fig, use_container_width=True)
with col_r:
    show = mtab.copy()
    show["master_mt"] = show.apply(
        lambda r: f"{r['master_mt']:,.0f} ({r['cov']:.0f}%)", axis=1)
    show["lu_mt"] = show["lu_mt"].apply(lambda x: f"{x:,.0f}" if x > 0 else "—")
    show["best_mt"] = show["best_mt"].apply(lambda x: f"{x:,.0f}")
    show = show[["plant", "master_mt", "lu_mt", "best_mt", "source"]]
    show.columns = ["Plant", "Master MT (cov)", "L-U MT", "Best MT", "Source"]
    st.dataframe(show, use_container_width=True, hide_index=True,
                 height=max(320, len(show) * 40))
takeaway(
    ("Where the master weighs loads well (the own-fleet cement plants)")
    + " the **Master** MT stands; for flyash / market plants it rarely records "
      "weight, so the **Load-Unload** sheet fills the tonnage. The two sheets stay "
      "independently owned — shown side by side, never matched per vehicle.",
    tone="neutral")

st.markdown("---")

section("Daily loads per plant — recent trend",
        caption="Stacked loads by plant over the last 14 loading days — each trip "
                "counted once, on its loading day. The blue **Papers pending** band "
                "(and purple **Hired**) = loads the Load-Unload papers already report "
                "but the tracker hasn't booked yet — that's why the newest days used "
                "to look like a cliff. The band drains into the plant colours as the "
                "tracker catches up.")
recent_days = sorted(set(t["date"].dt.normalize())
                     | set(paper["date"].dt.normalize()))[-14:]
tr = t[t["date"].dt.normalize().isin(recent_days)]
piv = (tr.groupby([tr["date"].dt.normalize(), "plant"]).size()
       .reset_index(name="loads").rename(columns={"date": "day"}))
pr = paper[paper["date"].dt.normalize().isin(recent_days)]
if len(pr):
    extra = (pr.assign(cat=pr["hired"].map(
                {True: "Hired (papers)", False: "Papers pending"}))
             .groupby([pr["date"].dt.normalize(), "cat"]).size()
             .reset_index(name="loads")
             .rename(columns={"date": "day", "cat": "plant"}))
    piv = pd.concat([piv, extra], ignore_index=True)
if len(piv):
    order = ([p for p in by_plant.index if p in set(piv["plant"])]
             + ["Papers pending", "Hired (papers)"])
    fig = px.bar(piv, x="day", y="loads", color="plant",
                 color_discrete_map=_PLANT_HEX,
                 category_orders={"plant": order})
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", barmode="stack",
        title="Loads per plant per day", xaxis_title="", yaxis_title="loads / day",
        height=380, legend=dict(orientation="h", y=-0.18, x=0, font=dict(size=10)),
        margin=dict(t=40, b=20, l=20, r=20))
    st.plotly_chart(fig, use_container_width=True)
