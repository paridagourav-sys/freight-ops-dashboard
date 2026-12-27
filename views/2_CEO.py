"""Board one-pager."""
from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

from lib import fleet_data, onepager, theme
from lib.format import crore, pct, per_litre


_co = "EastFreight Logistics"
theme.page_header("📄", "Board One-Pager",
                  f"One-screen summary of the period on "
                  f"{'synthetic demo'} data "
                  "— download as HTML, then print to PDF. The live leadership "
                  "view is the Home page.")

t = fleet_data.trips_by_loading()
if t.empty:
    st.warning('No data found. Run `python -m data.demo_generator` first.')
    st.stop()

fleet = fleet_data.fleet_summary()
idle = fleet_data.idle_summary()
acc = fleet_data.accounts()
fuel = fleet_data.fuel_summary()
dsec = fleet_data.delay_by_sector(t)

op_days = int(t["date"].nunique())
tonnage = float(t["load_qty"].sum())
n_trips = len(t)
ontime = fleet_data.ontime_pct(t)

top_share, top_name = 0.0, "—"
if not acc.empty:
    total_mt = acc["mt"].sum()
    top_share = 100.0 * acc.iloc[0]["mt"] / total_mt if total_mt else 0.0
    top_name = acc.iloc[0]["account"]

_lpd = t.groupby(t["date"].dt.normalize()).size()
runrate_loads = float(_lpd.mean())
peak_loads = int(_lpd.max())
headroom = max(0.0, 100.0 * (peak_loads - runrate_loads) / peak_loads) if peak_loads else 0.0

st.caption(
    f"📅 Trips: {t['date'].min():%d %b}–{t['date'].max():%d %b %Y} "
    f"({op_days} loading days · each trip counted once, on its sheet Loading "
    f"Date) · Fuel: {', '.join(fuel.get('months', [])) or 'n/a'}."
)

_attn = []
if not dsec.empty and dsec["delays"].sum() > 0:
    _attn.append(f"{int(dsec['delays'].sum())} delayed trips — worst sector {dsec.iloc[0]['sector']}")
if idle["vehicle_days"] > 0:
    _attn.append(f"{idle['vehicle_days']} idle vehicle-days (top: {idle['top_reason']})")
if fuel:
    _attn.append(f"Fuel {crore(fuel['spend'])} · diesel {per_litre(fuel['price_latest'])} "
                 f"({fuel['price_change_pct']:+.1f}%)")
if not _attn:
    _attn = ["No red flags this period."]

_rows = [
    ("Loaded trips", f"{n_trips:,} over {op_days} loading days (each trip counted once)"),
    ("Tonnage moved", f"{tonnage / 1000:,.1f} K MT (where weight recorded)"),
    ("On-time delivery", pct(ontime)),
    ("Fleet utilization", f"{pct(fleet['utilization'])} avg active vs idle/day · "
                          f"{fleet['active']}/{fleet['fleet_size']} trucks ran this period"),
    ("Top-account concentration", f"{pct(top_share)} ({top_name})"),
    ("Active accounts", f"{len(acc)}"),
    ("Fuel spend", crore(fuel.get('spend', 0))),
    ("Headroom vs best day", f"{pct(headroom)} (run-rate {runrate_loads:.0f} vs "
                             f"peak {peak_loads} loads/day)"),
]

st.subheader("What the one-pager says")
st.markdown("**Needs attention:** " + " · ".join(_attn))
st.table(pd.DataFrame(_rows, columns=["Metric", "This period"]))

_html = onepager.build_html(
    title=f"{_co} — CEO One-Pager",
    subtitle=(f"Synthetic demo operations · {op_days} operating days"),
    attention=_attn, rows=_rows,
    footer=(('Generated from invented data (daily trips, idle, loads and fuel).')))

_fn_brand = "EastFreight"
st.download_button("⬇️ Download Board one-pager (HTML)", data=_html,
                   file_name=(f"{_fn_brand}_CEO_one_pager_"
                              f"{date.today().isoformat()}.html"),
                   mime="text/html")

with st.container(key="navbtn_onepager_home"):
    st.page_link("views/_Home.py", label="🏠 Back to the leadership Home",
                 use_container_width=True)
