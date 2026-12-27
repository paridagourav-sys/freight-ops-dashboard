"""Vehicle document validity."""
from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from lib import format as fmt
from lib import fleet_data, state, theme
from lib.widgets import kpi_card, section

st.markdown("# 📋 Vehicle Compliance")
st.caption(("Fleet registration, permits, and validity tracking · EastFreight "
           "demo fleet"))

_GEN = fleet_data.GEN


@st.cache_data(show_spinner=False)
def _load_vehicle_compliance() -> pd.DataFrame:
    p = _GEN / "vehicle_compliance.parquet"
    if not p.exists():
        return pd.DataFrame()
    d = pd.read_parquet(p)

    date_cols = [
        "registration_date", "permit_validity", "national_permit_validity",
        "fitness_validity", "road_tax_validity", "pucc_validity", "insurance_validity"
    ]
    for col in date_cols:
        if col in d.columns:
            d[col] = pd.to_datetime(d[col], errors="coerce")

    days_cols = [col for col in d.columns if col.endswith("_days_remaining")]
    for col in days_cols:
        if col in d.columns:
            d[col] = pd.to_numeric(d[col], errors="coerce")

    return d


def _compliance_status(days_remaining: float) -> tuple[str, str]:
    if pd.isna(days_remaining):
        return "No Data", "gray"
    if days_remaining < 0:
        return "EXPIRED", "#B3261E"
    elif days_remaining <= 30:
        return "URGENT", "#C14E20"
    elif days_remaining <= 90:
        return "WARNING", "#9A6A00"
    else:
        return "OK", "#1E7A46"


def _render_compliance(df: pd.DataFrame) -> None:
    st.caption("Invented data for a made-up fleet.")

    section("Compliance Status Summary")

    validity_cols = [
        "permit_validity", "national_permit_validity", "fitness_validity",
        "road_tax_validity", "pucc_validity", "insurance_validity"
    ]
    days_remaining_cols = [col.replace("_validity", "_days_remaining") for col in validity_cols]

    total_items = len(df) * len(validity_cols)
    valid_items = 0
    expired_items = 0
    warning_items = 0

    for days_col in days_remaining_cols:
        if days_col in df.columns:
            valid_items += (df[days_col] > 90).sum()
            expired_items += (df[days_col] < 0).sum()
            warning_items += ((df[days_col] >= 0) & (df[days_col] <= 90)).sum()

    compliance_score = (valid_items / total_items * 100) if total_items > 0 else 0
    n_vehicles = len(df)
    critical_vehicles = 0

    for days_col in days_remaining_cols:
        if days_col in df.columns:
            critical_vehicles = len(df[df[days_col] < 0].drop_duplicates("vehicle"))
            break

    c = st.columns([2, 1, 1, 1])
    with c[0]:
        kpi_card(
            "Fleet Compliance", f"{compliance_score:.0f}%",
            sub=f"Critical: {critical_vehicles} vehicle(s) with expired docs",
            status="warn" if critical_vehicles > 0 else "good",
            hero=True,
        )
    with c[1]:
        kpi_card("Total Vehicles", f"{n_vehicles}", status="good")
    with c[2]:
        kpi_card("Valid Documents", f"{valid_items}", sub=f"of {total_items}", status="good")
    with c[3]:
        kpi_card("Expired Documents", f"{expired_items}", sub=f"of {total_items}",
                 status="bad" if expired_items > 0 else "good")

    st.markdown("---")

    section("Document-wise Expiry Status")

    doc_names = {
        "permit_days_remaining": "Permit",
        "national_permit_days_remaining": "National Permit",
        "fitness_days_remaining": "Fitness Certificate",
        "road_tax_days_remaining": "Road Tax",
        "pucc_days_remaining": "PUCC",
        "insurance_days_remaining": "Insurance",
    }
    validity_col_map = {
        "permit_days_remaining": "permit_validity",
        "national_permit_days_remaining": "national_permit_validity",
        "fitness_days_remaining": "fitness_validity",
        "road_tax_days_remaining": "road_tax_validity",
        "pucc_days_remaining": "pucc_validity",
        "insurance_days_remaining": "insurance_validity",
    }
    doc_icons = {
        "Permit": "🪪", "National Permit": "🗺️",
        "Fitness Certificate": "🔧", "Road Tax": "🏛️",
        "PUCC": "💨", "Insurance": "🛡️",
    }

    doc_status = []
    for days_col, display_name in doc_names.items():
        if days_col in df.columns:
            exp  = int((df[days_col] < 0).sum())
            warn = int(((df[days_col] >= 0) & (df[days_col] <= 90)).sum())
            val  = int((df[days_col] > 90).sum())
            total = exp + warn + val
            pct  = round(val / total * 100) if total else 0
            doc_status.append({
                "document": display_name, "days_col": days_col,
                "expired": exp, "warning": warn, "valid": val,
                "total": total, "pct": pct,
            })

    if "compliance_view" not in st.session_state:
        st.session_state["compliance_view"] = None

    for row_start in range(0, len(doc_status), 3):
        cols = st.columns(3)
        for i, col in enumerate(cols):
            idx = row_start + i
            if idx >= len(doc_status):
                break
            doc = doc_status[idx]
            pct = doc["pct"]
            border_color = ("#B3261E" if doc["expired"] > 0
                            else "#9A6A00" if doc["warning"] > 0
                            else "#1E7A46")
            icon = doc_icons.get(doc["document"], "📄")

            with col:
                badge_exp  = (f'<span style="background:#B3261E;color:#fff;'
                              f'border-radius:3px;padding:2px 10px;font-size:12px;font-weight:700;">'
                              f'{doc["expired"]} Expired</span>' if doc["expired"]
                              else '<span style="color:#555;font-size:12px;">0 Expired</span>')
                badge_warn = (f'<span style="background:#9A6A00;color:#fff;'
                              f'border-radius:3px;padding:2px 10px;font-size:12px;font-weight:700;">'
                              f'{doc["warning"]} Warning</span>' if doc["warning"]
                              else '<span style="color:#555;font-size:12px;">0 Warning</span>')
                badge_val  = (f'<span style="background:#1E7A46;color:#fff;'
                              f'border-radius:3px;padding:2px 10px;font-size:12px;font-weight:700;">'
                              f'{doc["valid"]} Valid</span>')

                st.markdown(
                    f"""<div style="
                        background:#FCFBF8;
                        border:1px solid {border_color}55;border-left:4px solid {border_color};
                        border-radius:10px;padding:16px 16px 10px;margin-bottom:2px;">
                      <div style="font-size:12px;color:#6C7280;text-transform:uppercase;
                                  letter-spacing:.8px;margin-bottom:4px;">{icon} {doc['document']}</div>
                      <div style="font-size:38px;font-weight:800;color:{border_color};
                                  line-height:1.1;">{pct}%</div>
                      <div style="font-size:11px;color:#6C7280;margin-bottom:12px;">COMPLIANCE</div>
                      <div style="display:flex;flex-wrap:wrap;gap:5px;">
                        {badge_exp}&nbsp;{badge_warn}&nbsp;{badge_val}
                      </div>
                    </div>""",
                    unsafe_allow_html=True,
                )

                b1, b2, b3 = st.columns(3)
                with b1:
                    if st.button(f"🔴 {doc['expired']}",
                                 key=f"exp_{doc['document']}", use_container_width=True,
                                 disabled=doc["expired"] == 0):
                        st.session_state["compliance_view"] = (doc["document"], "expired")
                with b2:
                    if st.button(f"🟡 {doc['warning']}",
                                 key=f"warn_{doc['document']}", use_container_width=True,
                                 disabled=doc["warning"] == 0):
                        st.session_state["compliance_view"] = (doc["document"], "warning")
                with b3:
                    if st.button(f"🟢 {doc['valid']}",
                                 key=f"valid_{doc['document']}", use_container_width=True,
                                 disabled=doc["valid"] == 0):
                        st.session_state["compliance_view"] = (doc["document"], "valid")

        st.write("")

    view = st.session_state.get("compliance_view")
    if view:
        doc_clicked, status_key = view
        status_meta = {
            "expired": ("Expired (<0 days)",    "#B3261E", lambda d: d < 0),
            "warning": ("Warning (0–90 days)",  "#9A6A00", lambda d: (d >= 0) & (d <= 90)),
            "valid":   ("Valid (>90 days)",     "#1E7A46", lambda d: d > 90),
        }
        status_label, status_color, mask_fn = status_meta[status_key]
        days_col    = next((k for k, v in doc_names.items() if v == doc_clicked), None)
        validity_col = validity_col_map.get(days_col, "")

        if days_col and days_col in df.columns:
            hit = df[mask_fn(df[days_col])].copy()
            show_cols = (["vehicle", "owner"]
                         + ([validity_col] if validity_col in hit.columns else [])
                         + ([days_col]     if days_col     in hit.columns else []))
            hit = hit[show_cols].sort_values("vehicle").reset_index(drop=True)
            if validity_col in hit.columns:
                hit[validity_col] = pd.to_datetime(hit[validity_col]).dt.strftime("%d %b %Y")
            if days_col in hit.columns:
                hit[days_col] = pd.to_numeric(hit[days_col], errors="coerce").astype("Int64")
            hit.columns = (["Vehicle", "Owner"]
                           + (["Validity Date"] if validity_col in show_cols else [])
                           + (["Days Remaining"] if days_col in show_cols else []))

            st.markdown(
                f"<div style='border-left:4px solid {status_color};"
                f"background:rgba(27,31,38,.03);padding:10px 16px;"
                f"border-radius:6px;margin:4px 0 10px'>"
                f"<strong>{doc_clicked} — {status_label}</strong>"
                f" &nbsp;·&nbsp; {len(hit)} vehicle(s)"
                f"<span style='float:right;cursor:pointer;color:#6C7280;font-size:12px;'>"
                f"(click another button to change view)</span></div>",
                unsafe_allow_html=True,
            )
            st.dataframe(hit, use_container_width=True, hide_index=True)

    st.markdown("---")

    section("Critical: Vehicles with Expired Documents")

    if critical_vehicles > 0:
        expired_mask = pd.Series([False] * len(df))
        for days_col in days_remaining_cols:
            if days_col in df.columns:
                expired_mask |= (df[days_col] < 0)

        critical_df = df[expired_mask].copy()
        critical_df = critical_df[
            ["vehicle", "owner", "maker"] +
            [col for col in days_remaining_cols if col in critical_df.columns]
        ].sort_values("vehicle")

        st.dataframe(critical_df, use_container_width=True, hide_index=True)
    else:
        st.success("No vehicles with expired documents. Fleet is compliant!")

    st.markdown("---")

    section("Warning: Vehicles Expiring Soon (0-90 days)")

    warning_mask = pd.Series([False] * len(df))
    for days_col in days_remaining_cols:
        if days_col in df.columns:
            warning_mask |= ((df[days_col] >= 0) & (df[days_col] <= 90))

    if warning_mask.any():
        warning_df = df[warning_mask].copy()
        warning_df = warning_df[
            ["vehicle", "owner", "maker"] +
            [col for col in days_remaining_cols if col in warning_df.columns]
        ].sort_values("vehicle")

        st.dataframe(warning_df, use_container_width=True, hide_index=True, height=300)
    else:
        st.info("No vehicles in the warning zone. All documents valid for >90 days!")

    st.markdown("---")

    section("Expiry Timeline — Next 180 Days")

    timeline_events = []
    for idx, row in df.iterrows():
        for days_col, display_name in doc_names.items():
            if days_col in df.columns and pd.notna(row[days_col]):
                days_remaining = row[days_col]
                if 0 <= days_remaining <= 180:
                    timeline_events.append({
                        "vehicle": row["vehicle"],
                        "document": display_name,
                        "days_remaining": int(days_remaining),
                        "status": "URGENT" if days_remaining <= 30 else "WARNING"
                    })

    if timeline_events:
        timeline_df = pd.DataFrame(timeline_events).sort_values("days_remaining")

        col_l, col_r = st.columns(2)

        with col_l:
            st.subheader("Urgent (0-30 days)")
            urgent = timeline_df[timeline_df["status"] == "URGENT"]
            if not urgent.empty:
                st.dataframe(
                    urgent[["vehicle", "document", "days_remaining"]],
                    use_container_width=True, hide_index=True, height=250
                )
            else:
                st.info("No urgent expiries in next 30 days")

        with col_r:
            st.subheader("Warning (31-180 days)")
            warning = timeline_df[timeline_df["status"] == "WARNING"]
            if not warning.empty:
                st.dataframe(
                    warning[["vehicle", "document", "days_remaining"]],
                    use_container_width=True, hide_index=True, height=250
                )
            else:
                st.info("No warnings in next 180 days")
    else:
        st.success("No expiries due in the next 180 days!")

    st.markdown("---")

    section("Complete Compliance Register")
    with st.expander("View / Export full vehicle compliance log", expanded=False):
        q = st.text_input("Search vehicle", key="compliance_search")
        log = df.copy()
        if q:
            log = log[log["vehicle"].str.contains(q, case=False, na=False)]

        col_order = ["vehicle", "owner", "maker", "registration_date"] + days_remaining_cols
        col_order = [c for c in col_order if c in log.columns]
        log = log[col_order]

        st.dataframe(log, use_container_width=True, hide_index=True, height=400)
        st.download_button(
            "⬇ Download CSV",
            log.to_csv(index=False).encode("utf-8"),
            file_name="vehicle_compliance.csv",
            mime="text/csv"
        )


@st.cache_data(show_spinner=False)
def _load_vehicle_master() -> pd.DataFrame:
    p = _GEN / "vehicle_master.parquet"
    return pd.read_parquet(p) if p.exists() else pd.DataFrame()


def _render_fleet_roster(veh: pd.DataFrame) -> None:
    OMC, TANG, GOLD = theme.PWC_ORANGE, theme.PWC_TANGERINE, theme.PWC_GOLD
    NEUT = theme.NEUTRAL

    st.markdown("---")
    section("Fleet Roster", f"{len(veh)} vehicles in the master register")
    col_l, col_r = st.columns(2)
    with col_l:
        fmix = veh["fleet_name"].value_counts().reset_index()
        fmix.columns = ["fleet", "count"]
        fig_f = px.bar(
            fmix, x="fleet", y="count", color="fleet",
            text="count", labels={"fleet": "", "count": "Vehicles"},
            color_discrete_sequence=[OMC, TANG, GOLD, theme.PWC_ROSE, NEUT],
        )
        fig_f.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)", height=300, showlegend=False,
            margin=dict(t=30, b=20, l=20, r=20), title="Vehicles by Fleet",
        )
        fig_f.update_traces(textposition="outside")
        st.plotly_chart(fig_f, use_container_width=True)
    with col_r:
        wmix = veh.groupby("wheels").agg(
            count=("vehicle", "count"), cap=("capacity_mt", "mean")).reset_index()
        wmix["wheels"] = wmix["wheels"].astype("Int64").astype(str) + "-wheel"
        fig_w = px.bar(
            wmix, x="wheels", y="count", color="cap",
            color_continuous_scale="Oranges", text="count",
            labels={"wheels": "", "count": "Vehicles", "cap": "Avg cap (MT)"},
        )
        fig_w.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)", height=300,
            margin=dict(t=30, b=20, l=20, r=20),
            title="Vehicles by Axle Config", coloraxis_showscale=False,
        )
        fig_w.update_traces(textposition="outside")
        st.plotly_chart(fig_w, use_container_width=True)

    col_l, col_r = st.columns(2)
    with col_l:
        ages = veh[veh["year"].notna()].copy()
        ages["age"] = (datetime.now().year - ages["year"]).clip(lower=0).astype(int)
        amix = ages.groupby("year").size().reset_index(name="count").sort_values("year")
        fig_a = px.bar(
            amix, x="year", y="count", text="count",
            color="count", color_continuous_scale="Oranges",
            labels={"year": "Model Year", "count": "Vehicles"})
        fig_a.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)", height=300, coloraxis_showscale=False,
            margin=dict(t=30, b=20, l=20, r=20),
            title=f"Fleet by Model Year (avg age {ages['age'].mean():.1f} yrs)")
        fig_a.update_traces(textposition="outside")
        st.plotly_chart(fig_a, use_container_width=True)
    with col_r:
        mkmix = veh["make"].value_counts().reset_index()
        mkmix.columns = ["make", "count"]
        fig_mk = go.Figure(go.Pie(
            labels=mkmix["make"], values=mkmix["count"], hole=0.55,
            marker_colors=[OMC, TANG, GOLD, theme.PWC_ROSE, NEUT],
            textinfo="label+percent"))
        fig_mk.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            height=300, margin=dict(t=30, b=20, l=10, r=10),
            title="Fleet by Make", showlegend=False)
        st.plotly_chart(fig_mk, use_container_width=True)


_compliance = _load_vehicle_compliance()
if not _compliance.empty:
    _render_compliance(_compliance)
else:
    st.info("Vehicle compliance data not yet available. Share the compliance "
            "sheet via the button above to enable this feature.")

_veh = _load_vehicle_master()
if not _veh.empty:
    _render_fleet_roster(_veh)
