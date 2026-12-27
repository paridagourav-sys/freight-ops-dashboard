"""Fuel report: pumps, mileage and fuel plan."""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from lib import format as fmt
from lib import geo, fleet_data, pumps, state, theme, tonight
from lib.widgets import kpi_card, section

st.markdown("# ⛽ Fuel Report")

st.caption("Monthly fuel procurement · EastFreight Fleet Operations (demo)")

from pathlib import Path

_GEN = fleet_data.GEN


@st.cache_data(show_spinner=False)
def _load_real_fuel() -> pd.DataFrame:
    p = _GEN / "fuel_real.parquet"
    if not p.exists():
        return pd.DataFrame()
    d = pd.read_parquet(p)
    d["date"] = pd.to_datetime(d["date"], dayfirst=True, errors="coerce")
    for col in ("litres", "amount_rs", "odometer", "km_run", "mileage_kmpl"):
        if col in d.columns:
            d[col] = pd.to_numeric(d[col], errors="coerce")
    if d["date"].notna().any():
        d["month"] = d["date"].dt.to_period("M").astype(str)
        d["month_label"] = d["date"].dt.strftime("%b %Y")
    else:
        d["month"] = d.get("month_tab", "")
        d["month_label"] = d.get("month_tab", "")

    return d


def _render_real_fuel(df: pd.DataFrame) -> None:
    st.caption("Invented fuel ledger for a made-up fleet.")

    section("Pump Map — fuel stations on the fleet's corridors")
    p_usage, p_unmapped = pumps.usage(df)
    _scope_l = pumps.new_era(df)["litres"].pipe(
        lambda s: pd.to_numeric(s, errors="coerce").sum())
    st.caption(
        f"**New-era ledger only (May 2026 onward · {_scope_l/1000:,.1f}K L).** "
        "Corridors = every mappable loaded trip from the daily tracker, drawn on "
        "real roads (precomputed, not live-routed) · width = trips · colour = "
        "loading plant. Pump pins are town-level, sized by litres; ★ gold = "
        "partner-pump targets.")
    _tab_d = tonight.tab_date()
    _tonight_on = st.toggle(
        f"🌙 Tonight's runs — where every truck is headed "
        f"(latest tab {_tab_d:%d %b})" if _tab_d is not None else "🌙 Tonight's runs",
        value=True, key="pump_map_tonight",
        help="From the master sheet's ~2pm update: in-transit trucks (column M "
             "town) drawn on the REMAINING stretch of their route; empty "
             "returns from the EMPTY MOVE block's declared sector. Sync after "
             "2pm, then read this. Positions are the ops update, not GPS.")
    try:
        import pydeck as pdk

        _flows = geo.lane_paths(geo.trip_lane_flows())
        _pins = (p_usage[p_usage["lat"].notna()].copy()
                 if not p_usage.empty else pd.DataFrame())
        if _flows.empty and _pins.empty:
            st.info("No mappable lanes or pump fills yet — sync the sheets above.")
        else:
            _layers = []
            if not _flows.empty and not _tonight_on:
                _mx = _flows["trips"].max()
                _flows["w"] = (_flows["trips"] / _mx) ** 0.5 * 8 + 1.2
                _flows["pcolor"] = _flows["color"].map(
                    lambda c: [c[0], c[1], c[2], 160])
                _flows["tt"] = [
                    f"{o} → {d}\n{t} trips" + (f" · ~{k:.0f} km" if k else "")
                    for o, d, t, k in zip(_flows["o"], _flows["d"],
                                          _flows["trips"], _flows["km"].fillna(0))]
                _layers.append(pdk.Layer(
                    "PathLayer", data=_flows, get_path="path",
                    get_color="pcolor", get_width="w * 2200",
                    width_min_pixels=1.5, width_max_pixels=11,
                    cap_rounded=True, joint_rounded=True,
                    pickable=True, auto_highlight=True))
            if not _pins.empty:
                _mxl = max(float(_pins["litres"].max()), 1.0)
                _brand_rgb = {"BPCL": [31, 95, 168, 220],
                              "IOCL": [224, 123, 0, 220]}
                _pins["fill"] = [
                    [184, 134, 11, 240] if k == "partner"
                    else _brand_rgb.get(b, [138, 127, 106, 210])
                    for k, b in zip(_pins["kind"], _pins["brand"])]
                _pins["r"] = (_pins["litres"] / _mxl) ** 0.5 * 9000 + 2500
                _pins["label"] = _pins["display"].str.replace("★", "").str.strip()
                _pins["tt"] = [
                    f"{d}\n{t} · {b}\n{l:,.0f} L · {f} fills (May 26 →)"
                    + (f"\n{n}" if n else "")
                    for d, t, b, l, f, n in zip(
                        _pins["label"], _pins["town"], _pins["brand"],
                        _pins["litres"], _pins["fills"], _pins["note"])]
                _layers.append(pdk.Layer(
                    "ScatterplotLayer", data=_pins,
                    get_position="[lon, lat]", get_fill_color="fill",
                    get_radius="r", radius_min_pixels=4, radius_max_pixels=22,
                    stroked=True, get_line_color=[247, 246, 242, 235],
                    line_width_min_pixels=1.5, pickable=True))
                _partners = _pins[_pins["kind"] == "partner"]
                if not _partners.empty:
                    _layers.append(pdk.Layer(
                        "TextLayer", data=_partners,
                        get_position="[lon, lat]", get_text="label",
                        get_size=13, get_color=[122, 88, 7, 255],
                        get_alignment_baseline="'bottom'",
                        get_pixel_offset=[0, -14]))

            _runs = _rets = _um_towns = _um_secs = pd.DataFrame()
            _reached = 0
            if _tonight_on:
                _runs, _um_towns, _reached = tonight.in_transit()
                _rets, _um_secs = tonight.returning()
                if not _runs.empty:
                    _rw = _runs["vehicles"].max()
                    _runs["w"] = (_runs["vehicles"] / _rw) ** 0.5 * 7 + 2.0
                    _runs["tt"] = [
                        f"TONIGHT · {s}\nat {t.title()} — {v} truck(s)\n{vl}"
                        + ("" if rd else "\n(off mapped route — direct line shown)")
                        for s, t, v, vl, rd in zip(
                            _runs["sector"], _runs["town"], _runs["vehicles"],
                            _runs["vlist"], _runs["road"])]
                    _layers.append(pdk.Layer(
                        "PathLayer", data=_runs, get_path="path",
                        get_color=[27, 31, 38, 230],
                        get_width="w * 2200",
                        width_min_pixels=2, width_max_pixels=12,
                        cap_rounded=True, joint_rounded=True,
                        pickable=True, auto_highlight=True))
                    _layers.append(pdk.Layer(
                        "ScatterplotLayer", data=_runs,
                        get_position="[lon, lat]",
                        get_fill_color=[27, 31, 38, 255], get_radius=6000,
                        radius_min_pixels=11, radius_max_pixels=22,
                        stroked=True, get_line_color=[247, 246, 242, 255],
                        line_width_min_pixels=2.5, pickable=True))
                    _runs["nlbl"] = _runs["vehicles"].astype(str)
                    _layers.append(pdk.Layer(
                        "TextLayer", data=_runs,
                        get_position="[lon, lat]", get_text="nlbl",
                        get_size=16, font_weight=700,
                        get_color=[247, 246, 242, 255]))
                if not _rets.empty:
                    _rw = _rets["vehicles"].max()
                    _rets["w"] = (_rets["vehicles"] / _rw) ** 0.5 * 5 + 1.5
                    _rets["tt"] = [
                        f"RETURNING EMPTY · {s}\n{v} truck(s) · ETA "
                        f"{e:%d %b}\n{vl}" if pd.notna(e) else
                        f"RETURNING EMPTY · {s}\n{v} truck(s)\n{vl}"
                        for s, v, vl, e in zip(_rets["sector"], _rets["vehicles"],
                                               _rets["vlist"], _rets["eta"])]
                    _layers.append(pdk.Layer(
                        "PathLayer", data=_rets, get_path="path",
                        get_color=[78, 126, 120, 200],
                        get_width="w * 2200",
                        width_min_pixels=1.5, width_max_pixels=9,
                        cap_rounded=True, joint_rounded=True,
                        pickable=True, auto_highlight=True))
                    _rets["mlon"] = _rets["path"].map(lambda p: p[len(p) // 2][0])
                    _rets["mlat"] = _rets["path"].map(lambda p: p[len(p) // 2][1])
                    _rets["nlbl"] = _rets["vehicles"].astype(str)
                    _layers.append(pdk.Layer(
                        "ScatterplotLayer", data=_rets,
                        get_position="[mlon, mlat]",
                        get_fill_color=[78, 126, 120, 255], get_radius=6000,
                        radius_min_pixels=11, radius_max_pixels=22,
                        stroked=True, get_line_color=[247, 246, 242, 255],
                        line_width_min_pixels=2.5, pickable=True))
                    _layers.append(pdk.Layer(
                        "TextLayer", data=_rets,
                        get_position="[mlon, mlat]", get_text="nlbl",
                        get_size=16, font_weight=700,
                        get_color=[247, 246, 242, 255]))

            st.pydeck_chart(pdk.Deck(
                map_style="https://basemaps.cartocdn.com/gl/positron-gl-style/style.json",
                initial_view_state=pdk.ViewState(
                    latitude=21.2, longitude=84.2, zoom=5.4),
                layers=_layers, tooltip={"text": "{tt}"}), height=460)
            _chips = ""
            if not _flows.empty and not _tonight_on:
                _chips += " ".join(
                    "<span style='display:inline-block;margin:2px 12px 2px 0;"
                    "white-space:nowrap'>"
                    f"<span style='display:inline-block;width:10px;height:10px;"
                    f"border-radius:2px;background:{hexc};margin-right:5px;"
                    "vertical-align:middle'></span>"
                    f"<span style='font-size:0.8rem;color:#3A3F47'>{lbl} · {tr}</span></span>"
                    for lbl, hexc, tr in geo.plant_legend(_flows))
            _pump_chips = (([("★ Partner target", "#b8860b"),
                            ("BPCL", "#1f5fa8"),
                            ("IOCL", "#e07b00"), ("Other", "#8a7f6a")]))
            if _tonight_on:
                _pump_chips = [("▬ Tonight's loaded runs", "#1b1f26"),
                               ("▬ Returning empty (declared)", "#4e7e78"),
                               ] + _pump_chips
            _chips += "".join(
                "<span style='display:inline-block;margin:2px 12px 2px 0;"
                "white-space:nowrap'>"
                f"<span style='display:inline-block;width:10px;height:10px;"
                f"border-radius:50%;background:{c};margin-right:5px;"
                "vertical-align:middle'></span>"
                f"<span style='font-size:0.8rem;color:#3A3F47'>{lbl}</span></span>"
                for lbl, c in _pump_chips)
            st.markdown(_chips, unsafe_allow_html=True)
            if _tonight_on:
                _n_run = int(_runs["vehicles"].sum()) if not _runs.empty else 0
                _n_ret = int(_rets["vehicles"].sum()) if not _rets.empty else 0
                _lp = tonight.at_loading_points()
                _n_lp = int(_lp["vehicles"].sum()) if not _lp.empty else 0
                _bits = [f"**{_n_run} in transit** (position dots = ops-tagged "
                         f"town, number = trucks)", f"**{_n_ret} returning "
                         "empty** on declared sectors",
                         f"{_n_lp} at/awaiting loading points",
                         f"{_reached} REACHED — no program tonight"]
                st.caption("🌙 " + " · ".join(_bits) + ".")
                _plan = tonight.fuel_plan(
                    _runs, _rets, _pins if not _pins.empty else pd.DataFrame())
                if not _plan.empty:
                    st.markdown("##### ⛽ Tonight's fueling plan")
                    _pt = _plan.rename(columns={
                        "type": "Movement", "trucks": "Trucks",
                        "vehicles": "Vehicle Nos.", "route": "Route",
                        "where": "Status", "fuel_at": "Fuel tonight at",
                        "en_route": "Also on this route"})
                    st.dataframe(
                        _pt, use_container_width=True, hide_index=True,
                        column_config={
                            "Fuel tonight at": st.column_config.TextColumn(
                                width="large"),
                            "Vehicle Nos.": st.column_config.TextColumn(
                                width="medium")})
                    st.caption(
                        ("Rule: **★ Mahavir (credit)** whenever the route ahead "
                        "passes Redhakhol — fills go on the credit account, no "
                        "card balance needed · otherwise **the FleetCard "
                        "account** — the named pumps are the card-accepting "
                        "outlets actually on that route."))
                _n_um = len(_um_towns) + len(_um_secs)
                if _n_um:
                    with st.expander(
                            f"{_n_um} vehicle(s) not drawn — unrecognised "
                            "town / sector (never guessed)"):
                        if not _um_towns.empty:
                            st.dataframe(_um_towns, use_container_width=True,
                                         hide_index=True)
                        if not _um_secs.empty:
                            st.dataframe(_um_secs, use_container_width=True,
                                         hide_index=True)
                        st.caption(
                            "Fix = add the place to `TRANSIT_TOWNS` / "
                            "`DEST_COORDS` in `lib/geo.py`.")
            _m, _tot = geo.trip_coverage()
            _card_key = "FLEETCARD"
            _cms = float(p_usage.loc[p_usage["key"] == _card_key,
                                     "litres"].sum()) \
                if not p_usage.empty else 0.0
            st.caption(
                f"{_m}/{_tot} trips mapped to corridors · "
                f"**{_cms/1000:,.1f}K L ({_cms/_scope_l*100:.0f}%) of "
                "new-era diesel went through the FleetCard account, which "
                "does not record the outlet** — those litres appear in "
                "the table, not as pins.")
    except Exception:
        st.caption("Pump map unavailable in this environment.")

    if not p_usage.empty:
        _tbl = p_usage.copy()
        _tbl["share"] = _tbl["litres"] / max(_scope_l, 1) * 100
        _tbl = _tbl[["display", "town", "brand", "fills", "litres", "spend", "share"]]
        _tbl.columns = ["Pump", "Where", "Brand", "Fills", "Litres", "Spend ₹", "Share %"]
        _tbl["Litres"] = _tbl["Litres"].map(lambda v: f"{v:,.0f}")
        _tbl["Spend ₹"] = _tbl["Spend ₹"].map(
            lambda v: f"₹{v:,.0f}" if v > 0 else "—")
        _tbl["Share %"] = _tbl["Share %"].map(lambda v: f"{v:.1f}%")
        st.dataframe(_tbl, use_container_width=True, hide_index=True)
    if not p_unmapped.empty:
        _um_l = pd.to_numeric(p_unmapped["litres"], errors="coerce").sum()
        with st.expander(
                f"{len(p_unmapped)} station names not on the map yet "
                f"({_um_l:,.0f} L — small tail)"):
            st.dataframe(p_unmapped, use_container_width=True, hide_index=True)
            st.caption("To pin one, add it to `PUMPS` in `lib/pumps.py`.")

    st.markdown("---")

    section("Headline KPIs")
    total_spend = float(df["amount_rs"].sum(skipna=True))
    total_litres = float(df["litres"].sum(skipna=True))

    latest_month = sorted(df["month"].dropna().unique())[-1] if df["month"].notna().any() else None
    mtd_df = df[df["month"] == latest_month] if latest_month else df.iloc[:0]
    mtd = float(mtd_df["amount_rs"].sum(skipna=True))
    n_vehicles = int(mtd_df["vehicle"].nunique())

    has_mileage = "mileage_kmpl" in df.columns and df["mileage_kmpl"].notna().any()
    avg_mileage = None
    stale = False
    if has_mileage:
        latest_mil = (mtd_df["mileage_kmpl"].dropna() if latest_month else pd.Series(dtype=float))
        if latest_mil.empty:
            latest_mil = df["mileage_kmpl"].dropna()
            stale = True
        avg_mileage = float(latest_mil.mean()) if not latest_mil.empty else None

    c = st.columns(5)
    with c[0]:
        kpi_card("Fuel Cost MTD", f"₹{mtd/1e5:.1f} L",
                 sub=(str(latest_month) if latest_month else None), status="warn")
    with c[1]:
        kpi_card("Total Spend", fmt.crore(total_spend))
    with c[2]:
        kpi_card("Total Litres", f"{total_litres/1000:,.1f} KL")
    with c[3]:
        if not has_mileage or avg_mileage is None:
            kpi_card("Avg Mileage", "New format*", status="neutral")
        else:
            kpi_card("Fleet Avg Mileage", f"{avg_mileage:.2f} km/L",
                     sub=("⚠ stale (no recent ODO)" if stale else None),
                     status="warn" if (stale or avg_mileage < 3.5) else "good")
    with c[4]:
        kpi_card("Active Vehicles", f"{n_vehicles}", status="good")

    st.markdown("---")

    st.markdown("---")

    from datetime import date, timedelta

    yesterday = pd.Timestamp(date.today() - timedelta(days=1))

    @st.cache_data(show_spinner=False)
    def _load_afleetx() -> pd.DataFrame:
        p = _GEN / "afleetx_daily.parquet"
        if not p.exists():
            return pd.DataFrame()
        d = pd.read_parquet(p)
        d["date"] = pd.to_datetime(d["date"], errors="coerce")
        for col in ("distance_km", "mileage_kmpl", "fuel_consumed_l", "total_fuel_l", "filled_l"):
            if col in d.columns:
                d[col] = pd.to_numeric(d[col], errors="coerce")
        return d

    afleetx = _load_afleetx()
    has_afleetx = not afleetx.empty

    if has_afleetx:
        ydf = afleetx[afleetx["date"].dt.date == yesterday.date()].copy()
        digest_source = "aFleetX telematics"
    else:
        ydf = pd.DataFrame()
        digest_source = "fuel ledger"

    section("Yesterday's Digest · " + yesterday.strftime("%d %b %Y"))

    if ydf.empty:
        if has_afleetx:
            st.info(f"No aFleetX data for {yesterday.strftime('%d %b %Y')}. "
                    "")
        else:
            st.info("No aFleetX telematics loaded yet. ")
    else:
        y_km = float(ydf["distance_km"].sum(skipna=True)) if "distance_km" in ydf.columns else None
        y_fuel = float(ydf["fuel_consumed_l"].sum(skipna=True)) if "fuel_consumed_l" in ydf.columns else None
        y_vehicles = int(ydf["vehicle"].nunique())
        y_mileage = (y_km / y_fuel) if (y_km and y_fuel and y_fuel > 0) else None

        d_cols = st.columns(4)
        with d_cols[0]:
            kpi_card(
                "KMs Run Yesterday",
                f"{y_km:,.0f} km" if y_km else "—",
                sub="GPS distance",
                status="good" if y_km else "neutral",
            )
        with d_cols[1]:
            kpi_card(
                "Fuel Consumed Yesterday",
                f"{y_fuel:,.0f} L" if y_fuel else "—",
                sub="Actual burn (tank sensor)",
            )
        with d_cols[2]:
            if y_mileage is not None:
                kpi_card(
                    "Fleet Mileage Yesterday",
                    f"{y_mileage:.2f} km/L",
                    sub="GPS km / actual burn",
                    status="good" if y_mileage >= 3.5 else ("warn" if y_mileage >= 3.0 else "bad"),
                )
            else:
                kpi_card("Fleet Mileage Yesterday", "—", status="neutral")
        with d_cols[3]:
            kpi_card("Active Vehicles", str(y_vehicles), status="good",
                     sub=f"via {digest_source}")

        disp = ydf[["vehicle", "distance_km", "fuel_consumed_l", "mileage_kmpl"]].copy()
        disp = disp[disp["distance_km"] > 0].sort_values("distance_km", ascending=False)
        disp["distance_km"] = disp["distance_km"].apply(lambda x: f"{x:,.1f} km" if pd.notna(x) else "—")
        disp["fuel_consumed_l"] = disp["fuel_consumed_l"].apply(lambda x: f"{x:,.1f} L" if pd.notna(x) else "—")
        disp["mileage_kmpl"] = disp["mileage_kmpl"].apply(lambda x: f"{x:.2f}" if pd.notna(x) else "—")
        disp.columns = ["Vehicle", "Distance (GPS)", "Fuel Consumed", "Mileage (km/L)"]
        with st.expander("Per-vehicle breakdown", expanded=True):
            st.dataframe(disp, use_container_width=True, hide_index=True)

    st.markdown("---")

    if has_mileage:
        section("Monthly Fuel Spend & Cost Efficiency Trend")
        monthly = (df.groupby(["month", "month_label"], dropna=False)
                   .agg(spend=("amount_rs", "sum"),
                        litres=("litres", "sum"),
                        mileage=("mileage_kmpl", "mean"))
                   .reset_index().sort_values("month"))
        monthly["cost_per_kl"] = (monthly["spend"] / monthly["litres"] * 1000).where(monthly["litres"] > 0)
        col_l, col_r = st.columns(2)
        with col_l:
            fig_s = go.Figure(go.Bar(
                x=monthly["month_label"], y=monthly["spend"] / 1e5,
                marker_color=theme.PRIMARY,
                text=[f"₹{v:.1f}L" for v in monthly["spend"] / 1e5],
                textposition="outside"))
            fig_s.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)", title="Monthly Spend (₹ Lakh)",
                yaxis_title="₹ Lakh", xaxis_title="", showlegend=False,
                height=320, margin=dict(t=40, b=20, l=20, r=20))
            st.plotly_chart(fig_s, use_container_width=True)
        with col_r:
            eff = monthly.dropna(subset=["cost_per_kl"])
            fig_e = go.Figure(go.Scatter(
                x=eff["month_label"], y=eff["cost_per_kl"],
                mode="lines+markers",
                line=dict(color=theme.PWC_TANGERINE, width=3),
                fill="tozeroy", fillcolor="rgba(193,78,32,0.08)",
                text=[f"₹{v:,.0f}" for v in eff["cost_per_kl"]],
                textposition="top center"))
            fig_e.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)", title="Fuel Cost per KL (₹/KL)",
                yaxis_title="₹ per KL", xaxis_title="", height=320,
                margin=dict(t=40, b=20, l=20, r=20))
            st.plotly_chart(fig_e, use_container_width=True)

        st.markdown("---")

        section("Vehicle-wise Mileage (km/L)")
        veh_mil = (df[df["mileage_kmpl"].notna()]
                   .groupby("vehicle")
                   .agg(avg_mileage=("mileage_kmpl", "mean"),
                        fills=("mileage_kmpl", "count"),
                        **( {"total_km": ("km_run", "sum")} if "km_run" in df.columns else {} ))
                   .reset_index()
                   .sort_values("avg_mileage", ascending=False))
        if not veh_mil.empty:
            col_l, col_r = st.columns([3, 2])
            with col_l:
                colors = [theme.GOOD if v >= 3.5 else (theme.PWC_TANGERINE if v >= 3.0 else theme.BAD)
                          for v in veh_mil["avg_mileage"]]
                fig_vm = go.Figure(go.Bar(
                    x=veh_mil["avg_mileage"], y=veh_mil["vehicle"],
                    orientation="h",
                    marker_color=colors,
                    text=[f"{v:.2f}" for v in veh_mil["avg_mileage"]],
                    textposition="outside"))
                fig_vm.add_vline(x=3.5, line_dash="dot", line_color=theme.GOOD,
                                 annotation_text="target 3.5")
                fig_vm.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)", title="Avg Mileage per Vehicle (km/L)",
                    xaxis_title="km / L", yaxis_title="",
                    height=max(320, len(veh_mil) * 28),
                    margin=dict(t=40, b=20, l=20, r=60))
                st.plotly_chart(fig_vm, use_container_width=True)
            with col_r:
                disp = veh_mil.copy()
                disp["avg_mileage"] = disp["avg_mileage"].apply(lambda x: f"{x:.2f} km/L")
                if "total_km" in disp.columns and "km_run" in df.columns and df["km_run"].notna().any():
                    disp["total_km"] = disp["total_km"].apply(
                        lambda x: f"{x:,.0f} km" if pd.notna(x) and x > 0 else "—")
                    disp = disp.rename(columns={"vehicle": "Vehicle", "avg_mileage": "Avg Mileage",
                                                "fills": "Readings", "total_km": "Total KM"})
                    disp = disp[["Vehicle", "Avg Mileage", "Total KM", "Readings"]]
                else:
                    disp = disp.rename(columns={"vehicle": "Vehicle", "avg_mileage": "Avg Mileage",
                                                "fills": "Readings"})
                    disp = disp[["Vehicle", "Avg Mileage", "Readings"]]
                st.dataframe(disp, use_container_width=True, hide_index=True, height=420)
    else:
        section("Monthly Fuel Spend & Transaction Trend")
        monthly = (df.groupby(["month", "month_label"], dropna=False)
                   .agg(spend=("amount_rs", "sum"),
                        litres=("litres", "sum"),
                        transactions=("vehicle", "count"))
                   .reset_index().sort_values("month"))
        col_l, col_r = st.columns(2)
        with col_l:
            fig_s = go.Figure(go.Bar(
                x=monthly["month_label"], y=monthly["spend"] / 1e5,
                marker_color=theme.PRIMARY,
                text=[f"₹{v:.1f}L" for v in monthly["spend"] / 1e5],
                textposition="outside"))
            fig_s.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)", title="Monthly Spend (₹ Lakh)",
                yaxis_title="₹ Lakh", xaxis_title="", showlegend=False,
                height=320, margin=dict(t=40, b=20, l=20, r=20))
            st.plotly_chart(fig_s, use_container_width=True)
        with col_r:
            fig_t = go.Figure(go.Scatter(
                x=monthly["month_label"], y=monthly["transactions"], mode="lines+markers",
                line=dict(color=theme.PWC_TANGERINE, width=3),
                fill="tozeroy", fillcolor="rgba(193,78,32,0.10)"))
            fig_t.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)", title="Monthly Transactions (#)",
                yaxis_title="# Transactions", xaxis_title="", height=320,
                margin=dict(t=40, b=20, l=20, r=20))
            st.plotly_chart(fig_t, use_container_width=True)

    st.markdown("---")

    section("Top Fuel-Cost Vehicles")
    agg_dict = {"spend": ("amount_rs", "sum"), "litres": ("litres", "sum")}
    if has_mileage:
        agg_dict["mileage"] = ("mileage_kmpl", "mean")
    veh = (df.groupby("vehicle")
           .agg(**agg_dict)
           .reset_index().sort_values("spend", ascending=False).head(15))
    fig_v = px.bar(
        veh.sort_values("spend"), x="spend", y="vehicle", orientation="h",
        text=[f"₹{v/1e3:.0f}K" for v in veh.sort_values("spend")["spend"]],
        color="spend", color_continuous_scale=[[0, theme.PWC_TANGERINE], [1, theme.PWC_ORANGE]],
        labels={"vehicle": "", "spend": "Fuel Spend (₹)"})
    fig_v.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", height=440, coloraxis_showscale=False,
        margin=dict(t=20, b=20, l=20, r=20))
    fig_v.update_traces(textposition="outside")
    st.plotly_chart(fig_v, use_container_width=True)

    st.markdown("---")

    section("Transaction Log")
    with st.expander("View / Export full fuel log", expanded=False):
        q = st.text_input("Search vehicle", key="real_fuel_search")
        log = df.copy()
        if q:
            log = log[log["vehicle"].str.contains(q, case=False, na=False)]
        st.dataframe(log, use_container_width=True, hide_index=True, height=400)
        st.download_button("⬇ Download CSV", log.to_csv(index=False).encode("utf-8"),
                           file_name="fuel_real.csv", mime="text/csv")


_real_fuel = _load_real_fuel()
if not _real_fuel.empty:
    _render_real_fuel(_real_fuel)
    st.stop()

@st.cache_data(show_spinner=False)
def _load(data_version: int):
    try:
        df = state.load_table("fuel_transactions")
    except Exception:
        return pd.DataFrame()
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["month"] = df["date"].dt.to_period("M").astype(str)
    df["month_label"] = df["date"].dt.strftime("%b %Y")
    return df

df = _load(st.session_state["data_version"])

if df.empty:
    st.warning("Fuel transaction data not found. Run `python -m data.generator` to generate it.")
    st.stop()

with st.sidebar:
    st.markdown("---")
    st.markdown("**Fuel Report Filters**")
    depot_opts = ["All"] + sorted(df["depot_id"].unique())
    sel_depot = st.selectbox("Depot", depot_opts, key="fuel_depot")
    omc_opts = ["All"] + sorted(df["omc"].unique())
    sel_omc = st.selectbox("OMC", omc_opts, key="fuel_omc")
    month_opts = sorted(df["month"].unique())
    sel_months = st.multiselect("Month(s)", month_opts, default=month_opts,
                                 key="fuel_months")

fdf = df.copy()
if sel_depot != "All":
    fdf = fdf[fdf["depot_id"] == sel_depot]
if sel_omc != "All":
    fdf = fdf[fdf["omc"] == sel_omc]
if sel_months:
    fdf = fdf[fdf["month"].isin(sel_months)]

if fdf.empty:
    st.warning("No data for the selected filters.")
    st.stop()

section("Headline KPIs")

total_spend = fdf["amount_rs"].sum()
total_litres = fdf["allot_fuel_l"].sum()
avg_price = fdf["price_per_l"].mean()
n_fills = len(fdf)
n_vehicles = fdf["vehicle_id"].nunique()

c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    kpi_card("Total Fuel Spend", fmt.crore(total_spend), status="warn")
with c2:
    kpi_card("Total Litres", f"{total_litres/1000:,.1f} KL")
with c3:
    kpi_card("Avg Price / Litre", f"₹{avg_price:.2f}")
with c4:
    kpi_card("Total Fills", f"{n_fills:,}")
with c5:
    kpi_card("Active Vehicles", f"{n_vehicles}", status="good")

st.markdown("---")

section("Monthly Fuel Spend & Volume Trend")

monthly = (
    fdf.groupby(["month", "month_label"])
    .agg(spend=("amount_rs", "sum"), litres=("allot_fuel_l", "sum"), fills=("amount_rs", "count"))
    .reset_index()
    .sort_values("month")
)

col_l, col_r = st.columns(2)

with col_l:
    fig_spend = go.Figure()
    fig_spend.add_trace(go.Bar(
        x=monthly["month_label"], y=monthly["spend"] / 1e7,
        marker_color=theme.PRIMARY, name="Spend (₹ Cr)",
        text=[f"₹{v:.2f} Cr" for v in monthly["spend"] / 1e7],
        textposition="outside",
    ))
    fig_spend.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", title="Monthly Spend (₹ Cr)",
        yaxis_title="₹ Crore", xaxis_title="", showlegend=False,
        height=320, margin=dict(t=40, b=20, l=20, r=20),
    )
    st.plotly_chart(fig_spend, use_container_width=True)

with col_r:
    fig_vol = go.Figure()
    fig_vol.add_trace(go.Bar(
        x=monthly["month_label"], y=monthly["litres"] / 1000,
        marker_color=theme.PWC_TANGERINE, name="Volume (KL)",
        text=[f"{v:.0f} KL" for v in monthly["litres"] / 1000],
        textposition="outside",
    ))
    fig_vol.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", title="Monthly Volume (KL)",
        yaxis_title="Kilolitres", xaxis_title="", showlegend=False,
        height=320, margin=dict(t=40, b=20, l=20, r=20),
    )
    st.plotly_chart(fig_vol, use_container_width=True)

st.markdown("---")

section("Spend by Depot")

depot_grp = (
    fdf.groupby("depot_id")
    .agg(spend=("amount_rs", "sum"), litres=("allot_fuel_l", "sum"),
         fills=("amount_rs", "count"), vehicles=("vehicle_id", "nunique"))
    .reset_index()
    .sort_values("spend", ascending=False)
)
depot_grp["avg_price"] = depot_grp["spend"] / depot_grp["litres"]

col_l, col_r = st.columns([1, 1])

with col_l:
    fig_depot = px.bar(
        depot_grp, x="depot_id", y="spend",
        text=[f"₹{v/1e7:.2f} Cr" for v in depot_grp["spend"]],
        color="spend", color_continuous_scale=[[0, theme.PWC_TANGERINE], [1, theme.PWC_ORANGE]],
        labels={"depot_id": "Depot", "spend": "Fuel Spend (₹)"},
    )
    fig_depot.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", title="Spend by Depot",
        showlegend=False, coloraxis_showscale=False,
        height=320, margin=dict(t=40, b=20, l=20, r=20),
    )
    fig_depot.update_traces(textposition="outside")
    st.plotly_chart(fig_depot, use_container_width=True)

with col_r:
    depot_display = depot_grp.copy()
    depot_display["spend"] = depot_display["spend"].apply(fmt.crore)
    depot_display["litres"] = depot_display["litres"].apply(lambda x: f"{x:,.0f} L")
    depot_display["avg_price"] = depot_display["avg_price"].apply(lambda x: f"₹{x:.2f}/L")
    depot_display.columns = ["Depot", "Total Spend", "Total Litres", "Fills", "Vehicles", "Avg Price/L"]
    st.dataframe(depot_display, use_container_width=True, hide_index=True)

st.markdown("---")

section("OMC-wise Procurement")

omc_grp = (
    fdf.groupby("omc")
    .agg(spend=("amount_rs", "sum"), litres=("allot_fuel_l", "sum"),
         fills=("amount_rs", "count"))
    .reset_index()
    .sort_values("spend", ascending=False)
)

col_l, col_r = st.columns(2)

with col_l:
    omc_colors = {"BPCL": theme.PWC_ORANGE, "IOCL": theme.PWC_TANGERINE,
                  "Jio-BP": theme.PWC_GOLD}
    colors = [omc_colors.get(o, theme.NEUTRAL) for o in omc_grp["omc"]]
    fig_omc = go.Figure(go.Pie(
        labels=omc_grp["omc"],
        values=omc_grp["spend"],
        hole=0.55,
        marker_colors=colors,
        textinfo="label+percent",
        hovertemplate="%{label}<br>₹%{value:,.0f}<extra></extra>",
    ))
    fig_omc.add_annotation(
        text="OMC<br>Share", x=0.5, y=0.5, font_size=13,
        showarrow=False, font_color="#1B1F26",
    )
    fig_omc.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        title="Spend Share by OMC", showlegend=True,
        height=320, margin=dict(t=40, b=20, l=20, r=20),
    )
    st.plotly_chart(fig_omc, use_container_width=True)

with col_r:
    fig_omc_bar = go.Figure()
    for omc in omc_grp["omc"]:
        row = omc_grp[omc_grp["omc"] == omc].iloc[0]
        fig_omc_bar.add_trace(go.Bar(
            name=omc, x=[omc],
            y=[row["litres"] / 1000],
            marker_color=omc_colors.get(omc, theme.NEUTRAL),
            text=[f"{row['litres']/1000:.0f} KL"],
            textposition="outside",
        ))
    fig_omc_bar.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", title="Volume by OMC (KL)",
        showlegend=False, height=320,
        margin=dict(t=40, b=20, l=20, r=20),
    )
    st.plotly_chart(fig_omc_bar, use_container_width=True)

st.markdown("---")

section("Top Fuel Stations")

station_grp = (
    fdf.groupby(["fuel_station", "omc", "depot_id"])
    .agg(spend=("amount_rs", "sum"), litres=("allot_fuel_l", "sum"),
         fills=("amount_rs", "count"),
         avg_price=("price_per_l", "mean"))
    .reset_index()
    .sort_values("spend", ascending=False)
    .head(10)
)

col_l, col_r = st.columns([3, 2])

with col_l:
    fig_st = px.bar(
        station_grp, x="spend", y="fuel_station",
        orientation="h", color="omc",
        color_discrete_map=omc_colors,
        text=[f"₹{v/1e5:.1f}L" for v in station_grp["spend"]],
        labels={"fuel_station": "", "spend": "Spend (₹)", "omc": "OMC"},
    )
    fig_st.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", title="Top 10 Stations by Spend",
        height=380, margin=dict(t=40, b=20, l=20, r=20),
        yaxis={"autorange": "reversed"},
    )
    fig_st.update_traces(textposition="outside")
    st.plotly_chart(fig_st, use_container_width=True)

with col_r:
    station_display = station_grp[["fuel_station", "omc", "depot_id", "fills", "litres", "avg_price"]].copy()
    station_display["litres"] = station_display["litres"].apply(lambda x: f"{x:,.0f} L")
    station_display["avg_price"] = station_display["avg_price"].apply(lambda x: f"₹{x:.2f}")
    station_display.columns = ["Station", "OMC", "Depot", "Fills", "Volume", "Avg ₹/L"]
    st.dataframe(station_display, use_container_width=True, hide_index=True)

st.markdown("---")

section("Fuel Price Trend")

price_daily = (
    fdf.groupby("date")["price_per_l"].mean().reset_index()
    .rename(columns={"price_per_l": "avg_price"})
)
price_by_omc = (
    fdf.groupby(["date", "omc"])["price_per_l"].mean().reset_index()
)

fig_price = go.Figure()
for omc in fdf["omc"].unique():
    sub = price_by_omc[price_by_omc["omc"] == omc]
    fig_price.add_trace(go.Scatter(
        x=sub["date"], y=sub["price_per_l"],
        name=omc, mode="lines",
        line_color=omc_colors.get(omc, theme.NEUTRAL),
        line_width=2,
    ))
fig_price.update_layout(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)", title="Daily Avg Diesel Price by OMC (₹/L)",
    yaxis_title="₹ per Litre", xaxis_title="",
    height=300, margin=dict(t=40, b=20, l=20, r=20),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
)
st.plotly_chart(fig_price, use_container_width=True)

st.markdown("---")

section("Fill Efficiency")

col_l, col_r = st.columns(2)

with col_l:
    fig_fill = px.histogram(
        fdf, x="allot_fuel_l", nbins=30,
        color="depot_id",
        labels={"allot_fuel_l": "Litres per Fill", "count": "Fills"},
        title="Fill Volume Distribution by Depot",
    )
    fig_fill.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", barmode="overlay",
        height=320, margin=dict(t=40, b=20, l=20, r=20),
    )
    fig_fill.update_traces(opacity=0.75)
    st.plotly_chart(fig_fill, use_container_width=True)

with col_r:
    veh_grp = (
        fdf.groupby("vehicle_id")
        .agg(fills=("amount_rs", "count"),
             total_litres=("allot_fuel_l", "sum"),
             total_spend=("amount_rs", "sum"),
             avg_fill=("allot_fuel_l", "mean"))
        .reset_index()
        .sort_values("total_spend", ascending=False)
        .head(15)
    )
    fig_veh = px.bar(
        veh_grp, x="vehicle_id", y="total_spend",
        color="total_litres", color_continuous_scale="Oranges",
        labels={"vehicle_id": "Vehicle", "total_spend": "Total Spend (₹)", "total_litres": "Litres"},
        title="Top 15 Vehicles by Fuel Spend",
    )
    fig_veh.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=320, margin=dict(t=40, b=20, l=20, r=20),
        coloraxis_showscale=False,
        xaxis_tickangle=-45,
    )
    st.plotly_chart(fig_veh, use_container_width=True)

st.markdown("---")

section("Transaction Log")

with st.expander("View / Export Full Transaction Log", expanded=False):
    search = st.text_input("Search vehicle / driver / station", key="fuel_log_search")
    log = fdf.copy()
    if search:
        mask = (
            log["vehicle_id"].str.contains(search, case=False, na=False)
            | log["driver_name"].str.contains(search, case=False, na=False)
            | log["fuel_station"].str.contains(search, case=False, na=False)
        )
        log = log[mask]

    log_display = log[[
        "date", "vehicle_id", "driver_name", "depot_id",
        "fuel_station", "omc", "allot_fuel_l", "price_per_l", "amount_rs",
    ]].copy()
    log_display["date"] = log_display["date"].dt.strftime("%d %b %Y")
    log_display["amount_rs"] = log_display["amount_rs"].apply(lambda x: f"₹{fmt.inr_group(x)}")
    log_display["price_per_l"] = log_display["price_per_l"].apply(lambda x: f"₹{x:.2f}")
    log_display.columns = [
        "Date", "Vehicle", "Driver", "Depot",
        "Fuel Station", "OMC", "Litres", "Price/L", "Amount",
    ]

    st.dataframe(log_display, use_container_width=True, hide_index=True,
                 height=400)

    csv = log.to_csv(index=False).encode("utf-8")
    st.download_button("⬇ Download CSV", csv, file_name="fuel_transactions.csv",
                       mime="text/csv")
