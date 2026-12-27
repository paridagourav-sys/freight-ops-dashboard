from __future__ import annotations

import pathlib

import pandas as pd
import streamlit as st
import yaml

_PATH = pathlib.Path(__file__).resolve().parents[1] / "config" / "client_map.yaml"
OTHER = "Other"


@st.cache_data(show_spinner=False)
def _load() -> dict:
    try:
        cfg = yaml.safe_load(_PATH.read_text()) or {}
        return cfg.get("clients", {}) or {}
    except Exception:
        return {}


def client_for(sector: str) -> str:
    s = str(sector or "").upper()
    for client, spec in _load().items():
        for kw in (spec or {}).get("keywords", []):
            if str(kw).upper() in s:
                return client
    return OTHER


def add_client(df: pd.DataFrame, sector_col: str = "sector") -> pd.DataFrame:
    out = df.copy()
    out["client"] = out[sector_col].map(client_for)
    return out
