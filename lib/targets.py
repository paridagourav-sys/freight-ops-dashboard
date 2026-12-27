from __future__ import annotations

import pathlib

import streamlit as st
import yaml

_PATH = pathlib.Path(__file__).resolve().parents[1] / "config" / "ceo_targets.yaml"


@st.cache_data(show_spinner=False)
def load_targets() -> dict:
    try:
        return yaml.safe_load(_PATH.read_text()) or {}
    except Exception:
        return {}


def target_for(key: str) -> float | None:
    spec = load_targets().get(key) or {}
    return spec.get("target")


def rag(value: float | None, key: str) -> str:
    spec = load_targets().get(key)
    if not spec or value is None:
        return "neutral"
    target = spec.get("target")
    if target is None:
        return "neutral"
    higher = spec.get("higher_is_better", True)
    band = spec.get("warn_band", 0.15)
    if higher:
        if value >= target:
            return "good"
        return "warn" if value >= target * (1 - band) else "bad"
    else:
        if value <= target:
            return "good"
        return "warn" if value <= target * (1 + band) else "bad"
