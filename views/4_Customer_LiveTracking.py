"""Customer and account view."""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from lib import echarts, fleet_data, theme
from lib.format import pct
from lib.widgets import kpi_card, takeaway

theme.page_header("📍", "Customer & Accounts",
                  (("Volume, materials and loads by customer — synthetic "
                   "EastFreight demo data.")))
st.caption("Basis: the **Load-Unload ledger** (one row per load, own + market). "
           "Counts here are loads, not master-tracker trips — so they won't "
           "match the Client SLA trip counts on Fleet & Loading, by design.")

own = fleet_data.load("loads_own")
mkt = fleet_data.load("loads_market")
acc = fleet_data.accounts()

if acc.empty:
    st.warning('No data found. Run `python -m data.demo_generator` first.')
    st.stop()

recs = []
if not own.empty:
    o = own.copy()
    o["account"] = o["loader"].map(fleet_data.canon_account)
    o["channel"] = "Own fleet"
    o = o.rename(columns={"destination": "route"})
    recs.append(o[["date", "account", "vehicle", "material", "route", "quantity_mt", "channel"]])
if not mkt.empty:
    m = mkt.copy()
    m["account"] = m["billing_party"].map(fleet_data.canon_account)
    m["channel"] = "Market"
    recs.append(m[["date", "account", "vehicle", "material", "route", "quantity_mt", "channel"]])

loads = pd.concat(recs, ignore_index=True) if recs else pd.DataFrame(
    columns=["date", "account", "vehicle", "material", "route", "quantity_mt", "channel"])
loads["quantity_mt"] = pd.to_numeric(loads["quantity_mt"], errors="coerce")
loads["material"] = (loads["material"].astype(str).str.strip().str.upper()
                     .str.replace("LOOSE CEMENT ", "", regex=False)
                     .replace({"NAN": None, "": None,
                               "FLAYSH": "FLYASH", "OPC-53": "OPC53"}))
total_book = loads["quantity_mt"].sum()

names = list(acc["account"])
default = st.session_state.get("customer", names[0])
idx = names.index(default) if default in names else 0
sel = st.selectbox("Account", names, index=idx)
a = loads[loads["account"] == sel].copy()

share = 100.0 * a["quantity_mt"].sum() / total_book if total_book else 0.0
n_mkt = int((a["channel"] == "Market").sum())
n_own = int((a["channel"] == "Own fleet").sum())

r = st.columns(4)
with r[0]:
    kpi_card("Volume", f"{a['quantity_mt'].sum():,.0f} MT",
             delta=f"{pct(share)} of total book", status="neutral")
with r[1]:
    kpi_card("Loads", f"{len(a):,}", delta=f"{n_own} own · {n_mkt} market", status="neutral")
with r[2]:
    kpi_card("Materials", f"{a['material'].nunique()}", delta="distinct grades", status="neutral")
with r[3]:
    primary = "Market" if n_mkt >= n_own else "Own fleet"
    kpi_card("Primary channel", primary, delta="by load count", status="neutral")

st.divider()


def _mt_label(v: float) -> str:
    return f"{v/1000:,.1f}K MT" if v >= 1000 else f"{v:,.0f} MT"


def _ranked_bar(df: pd.DataFrame, value_col: str, label_col: str,
                colour: str, height: int = 300):
    fig = px.bar(df, x=value_col, y=label_col, orientation="h",
                 labels={value_col: "MT", label_col: ""})
    fig.update_traces(
        marker_color=colour,
        text=[_mt_label(v) for v in df[value_col]],
        textposition="outside", cliponaxis=False,
        textfont=dict(size=12, color=theme.INK))
    fig.update_layout(
        height=height, margin=dict(t=10, b=20, l=10, r=70),
        yaxis=dict(autorange="reversed"),
        xaxis=dict(range=[0, df[value_col].max() * 1.18]))
    return fig


c1, c2 = st.columns(2)
with c1:
    st.subheader("Material mix")
    if a["material"].notna().any():
        mm = (a.dropna(subset=["material"]).groupby("material")["quantity_mt"].sum()
              .sort_values(ascending=False).reset_index())
        st.plotly_chart(_ranked_bar(mm, "quantity_mt", "material", theme.PRIMARY),
                        use_container_width=True)
        top = mm.iloc[0]
        share = top["quantity_mt"] / mm["quantity_mt"].sum() * 100
        takeaway(f"**{top['material']}** drives **{share:.0f}%** of this account's "
                 f"tonnage ({_mt_label(top['quantity_mt'])}).",
                 tone="warn" if share >= 60 else "neutral")
    else:
        st.info("No material data for this account.")
with c2:
    st.subheader("Top destinations / routes")
    if a["route"].notna().any():
        rr = (a.dropna(subset=["route"]).groupby("route")["quantity_mt"].sum()
              .sort_values(ascending=False).head(8).reset_index())
        st.plotly_chart(_ranked_bar(rr, "quantity_mt", "route", theme.PWC_TANGERINE),
                        use_container_width=True)
        top_r = rr.iloc[0]
        share_r = top_r["quantity_mt"] / rr["quantity_mt"].sum() * 100
        takeaway(f"Top lane **{top_r['route']}** carries **{share_r:.0f}%** of the "
                 f"shown tonnage ({_mt_label(top_r['quantity_mt'])}).",
                 tone="neutral")
    else:
        st.info("No route data for this account.")

st.divider()
st.subheader("Book structure — material & accounts")
st.caption("The whole book two levels deep: inner ring = material family, outer "
           "ring = the accounts driving each. Click a ring to zoom.")


def _family(mat: str) -> str:
    m = str(mat).upper()
    if "FLYASH" in m or "FLY ASH" in m:
        return "Flyash"
    if "GGBS" in m:
        return "GGBS"
    if any(k in m for k in ("CEMENT", "PSC", "PPC", "OPC")):
        return "Cement"
    return "Other"


_sb = loads.dropna(subset=["quantity_mt"]).copy()
_sb["family"] = _sb["material"].map(_family)
_nodes = []
_fam_order = (_sb.groupby("family")["quantity_mt"].sum()
              .sort_values(ascending=False))
for _fam, _ftot in _fam_order.items():
    if _fam == "Other" or _ftot <= 0:
        continue
    _accts = (_sb[_sb["family"] == _fam].groupby("account")["quantity_mt"].sum()
              .sort_values(ascending=False))
    _children, _small = [], 0.0
    for _an, _av in _accts.items():
        if _av >= 0.04 * _ftot and len(_children) < 8:
            _children.append({"name": _an, "value": round(float(_av), 1)})
        else:
            _small += float(_av)
    if _small > 0:
        _children.append({"name": "Other", "value": round(_small, 1)})
    if _children:
        _nodes.append({"name": _fam, "children": _children})

if _nodes:
    echarts.render(echarts.sunburst(_nodes), height=420)
    _lead = _fam_order.index[0]
    _lead_share = 100.0 * _fam_order.iloc[0] / _fam_order.sum() if _fam_order.sum() else 0.0
    takeaway(f"<b>{_lead}</b> is the largest material family at "
             f"<b>{_lead_share:.0f}%</b> of tonnage — the book's mix and its "
             f"account drivers in one view.",
             tone="neutral")

st.divider()
st.subheader("Account book — concentration & daily trend")
st.caption("Every account's tonnage, share of book and day-by-day sparkline "
           "(own + market loads). **▶ marks the selected account.**")

_d = loads.dropna(subset=["quantity_mt"]).copy()
if not _d.empty:
    _d["day"] = pd.to_datetime(_d["date"], errors="coerce").dt.date
    _d = _d.dropna(subset=["day"])
    _total = _d["quantity_mt"].sum()
    _days = sorted(_d["day"].unique())
    _rows = []
    for _name, _g in _d.groupby("account"):
        _by_day = _g.groupby("day")["quantity_mt"].sum()
        _rows.append({
            "Account": f"▶ {_name}" if _name == sel else _name,
            "Total MT": float(_g["quantity_mt"].sum()),
            "% of book": (100.0 * _g["quantity_mt"].sum() / _total) if _total else 0.0,
            "Daily MT trend": [float(_by_day.get(_dd, 0.0)) for _dd in _days],
        })
    _tbl = (pd.DataFrame(_rows).sort_values("Total MT", ascending=False).head(12))
    st.dataframe(
        _tbl, use_container_width=True, hide_index=True,
        column_config={
            "Total MT": st.column_config.NumberColumn(format="%.0f"),
            "% of book": st.column_config.NumberColumn(format="%.1f%%"),
            "Daily MT trend": st.column_config.LineChartColumn(
                "Daily MT trend", y_min=0),
        })
    _top = _tbl.iloc[0]
    takeaway(
        f"<b>{_top['Account'].lstrip('▶ ')}</b> carries "
        f"<b>{_top['% of book']:.0f}%</b> of the book — with client spellings "
        f"now merged, concentration reads truer than before. Diversifying the "
        f"next tier is the growth play, not chasing more from the leader.",
        tone="warn" if _top["% of book"] >= 35 else "neutral")
else:
    st.info("No loads data available for the account book.")

st.divider()
st.subheader("Load log")
disp = a.sort_values("date", ascending=False).copy()
disp["date"] = pd.to_datetime(disp["date"], errors="coerce").dt.strftime("%d %b %Y")
disp["quantity_mt"] = disp["quantity_mt"].map(lambda v: f"{v:,.1f}" if pd.notna(v) else "—")
disp = disp[["date", "channel", "vehicle", "material", "route", "quantity_mt"]]
disp.columns = ["Date", "Channel", "Vehicle", "Material", "Route", "MT"]
st.dataframe(disp, use_container_width=True, hide_index=True, height=320)
