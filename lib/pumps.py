"""Fuel-pump registry and usage."""
from __future__ import annotations

import re
from dataclasses import dataclass

import pandas as pd

from data.demo_world import DEMO_PUMPS

NEW_ERA_START = pd.Period("2026-05", "M")

_MONTHS = {"JAN": 1, "FEB": 2, "MAR": 3, "APR": 4, "MAY": 5, "JUN": 6,
           "JUL": 7, "AUG": 8, "SEP": 9, "OCT": 10, "NOV": 11, "DEC": 12}


@dataclass(frozen=True)
class Pump:
    match: tuple[str, ...]
    display: str
    brand: str
    town: str
    lat: float | None
    lon: float | None
    kind: str
    note: str = ""


PUMPS: dict[str, Pump] = {k: Pump(*v) for k, v in DEMO_PUMPS.items()}


def resolve(station: object) -> str | None:
    s = re.sub(r"\s+", " ", str(station)).strip().upper()
    if not s:
        return None
    for key, p in PUMPS.items():
        if all(tok in s for tok in p.match):
            return key
    return None


def _tab_period(tab: object) -> pd.Period | None:
    m = re.match(r"^([A-Z]+?)(\d{2})$", str(tab).strip().upper())
    if not m or m.group(1)[:3] not in _MONTHS:
        return None
    return pd.Period(year=2000 + int(m.group(2)), month=_MONTHS[m.group(1)[:3]],
                     freq="M")


def new_era(fuel_df: pd.DataFrame) -> pd.DataFrame:
    if fuel_df.empty or "month_tab" not in fuel_df.columns:
        return fuel_df.iloc[0:0]
    per = fuel_df["month_tab"].map(_tab_period)
    return fuel_df[per.notna() & (per >= NEW_ERA_START)]


def usage(fuel_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    df = new_era(fuel_df).copy()
    empty = pd.DataFrame(columns=["station", "litres"])
    if df.empty or "station" not in df.columns:
        return pd.DataFrame(), empty
    df["litres"] = pd.to_numeric(df.get("litres"), errors="coerce")
    df["amount_rs"] = pd.to_numeric(df.get("amount_rs"), errors="coerce")
    df["key"] = df["station"].map(resolve)

    g = (df.dropna(subset=["key"])
         .groupby("key")
         .agg(fills=("station", "size"), litres=("litres", "sum"),
              spend=("amount_rs", "sum")))
    rows = []
    for key, p in PUMPS.items():
        stats = g.loc[key] if key in g.index else None
        if stats is None and p.kind != "partner" and key != "FLEETCARD":
            continue
        rows.append({
            "key": key, "display": p.display, "brand": p.brand, "town": p.town,
            "lat": p.lat, "lon": p.lon, "kind": p.kind, "note": p.note,
            "fills": int(stats["fills"]) if stats is not None else 0,
            "litres": float(stats["litres"]) if stats is not None else 0.0,
            "spend": float(stats["spend"]) if stats is not None else 0.0,
        })
    out = (pd.DataFrame(rows)
           .sort_values("litres", ascending=False).reset_index(drop=True))

    um = df[df["key"].isna() & df["station"].astype(str).str.strip().ne("")]
    unmapped = (um.groupby("station", as_index=False)["litres"].sum()
                .sort_values("litres", ascending=False))
    return out, unmapped
