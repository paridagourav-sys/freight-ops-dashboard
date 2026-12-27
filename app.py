"""Entry point: global styling, sidebar filters and page routing."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import streamlit as st

from lib import state, theme
from lib.state import SOURCE_LABELS

_GEN = (Path(__file__).parent / "data"
        / ("demo_generated"))


def _last_synced_label() -> str:
    try:
        meta = json.loads((_GEN / "_live_meta.json").read_text())
        ts = datetime.fromisoformat(meta["fetched_at"])
        return ts.strftime("%d %b · %H:%M")
    except Exception:
        return ""

st.set_page_config(
    page_title=("EastFreight Logistics — Demo Dashboard"),
    page_icon="🚚", layout="wide")

theme.inject_global_css()

state.init_state()

st.info("All data on this site is invented. The operator, clients, vehicles "
        "and figures do not exist.")


def sidebar() -> None:
    sb = st.sidebar
    _name, _tag = (("EastFreight", "Logistics Ledger · Demo"))
    sb.markdown(
        "<div class='sb-brand'>"
        f"<div><div class='sb-name'>{_name}</div>"
        f"<div class='sb-tag'>{_tag}</div>"
        "</div></div>", unsafe_allow_html=True)
    sb.divider()

    with sb.expander("⚙️ Settings (admin)", expanded=False):
        st.markdown("<div class='sb-section'>Data source</div>",
                    unsafe_allow_html=True)
        st.radio(
            "Active source", options=list(SOURCE_LABELS.keys()),
            format_func=lambda k: SOURCE_LABELS[k],
            index=list(SOURCE_LABELS).index(st.session_state["data_source"]),
            key="data_source", label_visibility="collapsed",
            help="Dummy = seeded demo data · User DB = operator input · ERP = stub")

        st.markdown("<div class='sb-section'>Role</div>", unsafe_allow_html=True)
        st.selectbox("Role", ["Operator", "Admin"], key="role",
                     label_visibility="collapsed",
                     help="Operator enters operational data; Admin manages masters/ERP")

        st.markdown("<div class='sb-section'>View</div>", unsafe_allow_html=True)
        st.radio("View", ["Baseline", "Optimized"], key="view", horizontal=True,
                 label_visibility="collapsed",
                 help="Baseline = as-run · Optimized = engine plan")

    sb.markdown("<div class='sb-section'>Filters</div>", unsafe_allow_html=True)

    try:
        orders = state.load_table("orders")
        customers = state.load_table("customers")
        fleet = state.load_table("fleet")
        regions = ["All"] + sorted(set(orders["origin"]).union(
            orders["destination"])) if len(orders) else ["All"]
        cust_opts = ["All"] + (list(customers["name"]) if len(customers) else [])
        fleet_opts = ["All"] + (sorted(fleet["type"].unique())
                                if len(fleet) else [])
    except Exception:
        regions, cust_opts, fleet_opts = ["All"], ["All"], ["All"]

    sb.selectbox("Region / hub", regions, key="region")
    sb.selectbox("Customer", cust_opts, key="customer")
    sb.selectbox("Fleet type", fleet_opts, key="fleet_type")

    try:
        if len(orders):
            import pandas as pd
            d = pd.to_datetime(orders["ready_time"], errors="coerce")
            lo, hi = d.min().date(), d.max().date()
            rng = sb.date_input("Date range", value=(lo, hi),
                                min_value=lo, max_value=hi)
            if isinstance(rng, (list, tuple)) and len(rng) == 2:
                st.session_state["date_from"], st.session_state["date_to"] = rng
    except Exception:
        pass

    sb.divider()

    src_label = SOURCE_LABELS[st.session_state["data_source"]]
    dv = st.session_state["data_version"]
    dot_color = theme.GOOD if st.session_state["data_source"] == "dummy" else theme.WARN
    _synced = _last_synced_label()
    _sync_line = f"Synced {_synced}" if _synced else "engine live"
    sb.markdown(
        f"<div class='sb-status'>"
        f"<div class='sb-status-dot' style='background:{dot_color}'></div>"
        f"<div><div style='color:#D7DAE2;font-weight:600'>{src_label}</div>"
        f"<div>data v{dv} · {_sync_line}</div></div>"
        f"</div>",
        unsafe_allow_html=True)


sidebar()

pages = {
    "Leadership": [
        st.Page("views/_Home.py", title="Home", icon="🏠", default=True),
        st.Page("views/2_CEO.py", title="Board One-Pager", icon="📄"),
        st.Page("views/10_Unit_Economics.py", title="Unit Economics", icon="💹"),
    ],
    "Operations": [
        st.Page("views/8_Fleet_Loading.py", title="Fleet & Loading", icon="📋"),
        st.Page("views/11_Plant_Loading.py", title="Plant Loading", icon="🏭"),
        st.Page("views/4_Customer_LiveTracking.py", title="Customer & Accounts",
                icon="📍"),
        st.Page("views/7_Fuel_Report.py", title="Fuel Report", icon="⛽"),
        st.Page("views/9_Vehicle_Compliance.py", title="Vehicle Compliance", icon="📋"),
    ],
    "Data & Reference": [
        st.Page("views/5_UseCases.py", title="Use-Case Library", icon="📚"),
        st.Page("views/6_News_Regulatory.py", title="News & Regulatory", icon="📰"),
    ],
}
st.navigation(pages).run()
