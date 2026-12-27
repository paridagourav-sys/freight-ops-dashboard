from __future__ import annotations

import pandas as pd
import streamlit as st

from core.datasource import ERPSource, get_source
from engine import attribution

DEFAULTS = {
    "data_source": "dummy",
    "role": "Operator",
    "view": "Optimized",
    "region": "All",
    "customer": "All",
    "fleet_type": "All",
    "date_from": None,
    "date_to": None,
    "data_version": 0,
    "erp_last_sync": None,
}

SOURCE_LABELS = {
    "dummy": "Dummy (seeded)",
    "user": "User DB (operator input)",
    "erp": "ERP (SAP/Oracle/TMS)",
}


def init_state() -> None:
    for k, v in DEFAULTS.items():
        st.session_state.setdefault(k, v)


def bump_data_version() -> None:
    st.session_state["data_version"] = st.session_state.get("data_version", 0) + 1


@st.cache_data(show_spinner=False)
def _load(kind: str, table: str, version: int) -> pd.DataFrame:
    return get_source(kind).get_table(table)


def load_table(table: str) -> pd.DataFrame:
    kind = st.session_state.get("data_source", "dummy")
    return _load(kind, table, st.session_state.get("data_version", 0))


@st.cache_data(show_spinner=False)
def _summary(kind: str, version: int) -> dict:
    return attribution.summary(get_source(kind))


def engine_summary() -> dict:
    kind = st.session_state.get("data_source", "dummy")
    return _summary(kind, st.session_state.get("data_version", 0))


@st.cache_data(show_spinner=False)
def _component_table(kind: str, version: int) -> pd.DataFrame:
    return attribution.component_table(get_source(kind))


def engine_component_table() -> pd.DataFrame:
    kind = st.session_state.get("data_source", "dummy")
    return _component_table(kind, st.session_state.get("data_version", 0))


@st.cache_data(show_spinner=False)
def _reconciled(kind: str, version: int):
    return attribution.reconciled_results(get_source(kind))


def engine_results():
    kind = st.session_state.get("data_source", "dummy")
    return _reconciled(kind, st.session_state.get("data_version", 0))


def sankey(fuel_uplift_pct: float = 0.0) -> dict:
    kind = st.session_state.get("data_source", "dummy")
    return attribution.sankey_data(get_source(kind), fuel_uplift_pct)


def active_source():
    return get_source(st.session_state.get("data_source", "dummy"))


def is_optimized() -> bool:
    return st.session_state.get("view", "Optimized") == "Optimized"


def reoptimize_active(*, quick: bool = True, time_limit_s: int = 1,
                      max_clusters: int | None = None, progress=None) -> dict:
    from core import db
    from core.datasource import DummySource, GENERATED_DIR
    from engine import vrp

    kind = st.session_state.get("data_source", "dummy")
    src = get_source(kind)
    orders = src.get_orders()
    if orders is None or orders.empty:
        raise ValueError("No orders in the active source — add orders first.")

    dummy = DummySource()
    fleet = src.get_fleet()
    fleet = fleet if len(fleet) else dummy.get_fleet()
    network = src.get_network()
    network = network if len(network) else dummy.get_network()

    before = src.get_routes_optimized()
    km_before = pd.to_numeric(before["km"], errors="coerce").sum() if len(before) else 0

    ro = vrp.reoptimize_orders(orders, fleet, network, quick=quick,
                               time_limit_s=time_limit_s,
                               max_clusters=max_clusters, progress=progress)

    if kind == "user":
        db.replace_table("routes_optimized", ro, actor="demo_user",
                         role=st.session_state.get("role", "Admin"),
                         source="engine_reopt")
    else:
        GENERATED_DIR.mkdir(parents=True, exist_ok=True)
        ro.to_parquet(GENERATED_DIR / "routes_optimized.parquet", index=False)
        ro.to_csv(GENERATED_DIR / "routes_optimized.csv", index=False)

    bump_data_version()
    km_after = pd.to_numeric(ro["km"], errors="coerce").sum()
    return {
        "stops": len(ro),
        "routes": ro["route_id"].nunique() if len(ro) else 0,
        "km_before": round(float(km_before)),
        "km_after": round(float(km_after)),
        "used_ortools": vrp._HAS_ORTOOLS,
        "target": "User DB (SQLite)" if kind == "user" else "generated parquet",
    }
