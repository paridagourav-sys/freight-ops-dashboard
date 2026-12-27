"""Place names to coordinates, and lane-flow aggregation."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from data import demo_world as _dw
from lib import fleet_data

CITY_COORDS: dict[str, tuple[float, float]] = dict(_dw.DEMO_TOWNS)

_NOT_A_TOWN = {"PLANT", "STOCKYARD", "LTD", "LIMITED", "PVT"}

_DISPLAY: dict[str, str] = {}


def display_name(town: str) -> str:
    return _DISPLAY.get(town, str(town).title())

_EMPTY_COLS = ["o", "d", "o_lat", "o_lon", "d_lat", "d_lon", "mt"]


def _town(side: str) -> str:
    s = str(side).strip().strip("-").strip()
    if "," in s:
        tok = s.split(",")[-1].strip()
    else:
        parts = s.split()
        tok = parts[-1] if parts else ""
    return tok.upper()


def market_lane_flows() -> pd.DataFrame:
    mkt = fleet_data.load("loads_market")
    if mkt.empty:
        return pd.DataFrame(columns=_EMPTY_COLS)
    mt_col = pd.to_numeric(mkt["quantity_mt"], errors="coerce").fillna(0.0)
    rows = []
    for rt, mt in zip(mkt["route"], mt_col):
        if not isinstance(rt, str) or " - " not in rt:
            continue
        o_raw, d_raw = rt.split(" - ", 1)
        o, d = _town(o_raw), _town(d_raw)
        if o in _NOT_A_TOWN or d in _NOT_A_TOWN:
            continue
        if o in CITY_COORDS and d in CITY_COORDS and o != d:
            rows.append((o, d, mt))
    if not rows:
        return pd.DataFrame(columns=_EMPTY_COLS)
    df = (pd.DataFrame(rows, columns=["o", "d", "mt"])
          .groupby(["o", "d"], as_index=False)["mt"].sum())
    df["o_lat"] = df["o"].map(lambda c: CITY_COORDS[c][0])
    df["o_lon"] = df["o"].map(lambda c: CITY_COORDS[c][1])
    df["d_lat"] = df["d"].map(lambda c: CITY_COORDS[c][0])
    df["d_lon"] = df["d"].map(lambda c: CITY_COORDS[c][1])
    return df.sort_values("mt", ascending=False).reset_index(drop=True)


def lane_nodes(flows: pd.DataFrame) -> pd.DataFrame:
    if flows.empty:
        return pd.DataFrame(columns=["city", "lat", "lon", "mt"])
    src = flows.rename(columns={"o": "city", "o_lat": "lat", "o_lon": "lon"})
    dst = flows.rename(columns={"d": "city", "d_lat": "lat", "d_lon": "lon"})
    both = pd.concat([src[["city", "lat", "lon", "mt"]],
                      dst[["city", "lat", "lon", "mt"]]], ignore_index=True)
    out = both.groupby(["city", "lat", "lon"], as_index=False)["mt"].sum()
    out["disp"] = out["city"].map(display_name)
    return out


def coverage() -> tuple[float, float]:
    mkt = fleet_data.load("loads_market")
    if mkt.empty:
        return 0.0, 0.0
    total = pd.to_numeric(mkt["quantity_mt"], errors="coerce").fillna(0.0).sum()
    mapped = market_lane_flows()["mt"].sum()
    return float(mapped), float(total)


PLANTS: dict[str, tuple[str, float, float, list[int]]] = {
    k: (v[0], v[1], v[2], v[3]) for k, v in _dw.DEMO_PLANTS.items()}

DEST_COORDS: dict[str, tuple[float, float]] = {
    k: (v[2], v[3]) for k, v in _dw.DEMO_DESTS.items()}


def origin_plant(origin: str) -> str | None:
    o = str(origin).strip().upper()
    return o if o in PLANTS else None


def _dest_coord(dest: str) -> tuple[float, float] | None:
    import re
    d = str(dest).strip().upper()
    if not d:
        return None
    if d in DEST_COORDS:
        return DEST_COORDS[d]
    if d in CITY_COORDS:
        return CITY_COORDS[d]
    m = re.search(r"\(([^)]+)\)", d)
    if m:
        inner = m.group(1).strip()
        if inner in DEST_COORDS:
            return DEST_COORDS[inner]
        if inner in CITY_COORDS:
            return CITY_COORDS[inner]
    words = d.replace("(", " ").replace(")", " ").split()
    if words and words[-1] in CITY_COORDS:
        return CITY_COORDS[words[-1]]
    return None


_TRIP_COLS = ["o", "d", "o_lat", "o_lon", "d_lat", "d_lon",
              "trips", "plant", "plant_label", "color"]


def trip_lane_flows() -> pd.DataFrame:
    t = fleet_data.trips_by_loading()
    if t.empty or "sector" not in t.columns:
        return pd.DataFrame(columns=_TRIP_COLS)
    sec = t["sector"].astype(str).str.strip().str.upper()
    sec = sec[sec.str.contains("-", na=False)]
    rows = []
    for s in sec:
        o_tok, d_tok = s.split("-", 1)
        pk = origin_plant(o_tok.strip())
        dc = _dest_coord(d_tok.strip())
        if pk is None or dc is None:
            continue
        d_disp = display_name(d_tok.strip())
        rows.append((pk, d_disp, dc[0], dc[1]))
    if not rows:
        return pd.DataFrame(columns=_TRIP_COLS)
    df = pd.DataFrame(rows, columns=["plant", "d", "d_lat", "d_lon"])
    df = (df.groupby(["plant", "d", "d_lat", "d_lon"], as_index=False)
          .size().rename(columns={"size": "trips"}))
    df["o"] = df["plant"].map(lambda k: PLANTS[k][0])
    df["plant_label"] = df["o"]
    df["o_lat"] = df["plant"].map(lambda k: PLANTS[k][1])
    df["o_lon"] = df["plant"].map(lambda k: PLANTS[k][2])
    df["color"] = df["plant"].map(lambda k: PLANTS[k][3])
    df = df[~((df["o_lat"] == df["d_lat"]) & (df["o_lon"] == df["d_lon"]))]
    return df.sort_values("trips", ascending=False).reset_index(drop=True)[_TRIP_COLS]


TRANSIT_TOWNS: dict[str, tuple[float, float]] = dict(_dw.DEMO_TOWNS)


def place_coord(token: str) -> tuple[float, float] | None:
    tok = _norm_place(token)
    if not tok:
        return None
    dc = _dest_coord(tok)
    if dc is not None:
        return dc
    if tok in TRANSIT_TOWNS:
        return TRANSIT_TOWNS[tok]
    pk = origin_plant(tok)
    if pk is not None:
        return PLANTS[pk][1], PLANTS[pk][2]
    return None


def _norm_place(token: str) -> str:
    import re as _re
    return _re.sub(r"\s+", " ", str(token)).strip().upper()


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    from math import asin, cos, radians, sin, sqrt
    la1, lo1, la2, lo2 = map(radians, (lat1, lon1, lat2, lon2))
    a = sin((la2 - la1) / 2) ** 2 + cos(la1) * cos(la2) * sin((lo2 - lo1) / 2) ** 2
    return 6371.0 * 2 * asin(sqrt(a))


def snap_to_path(path: list[list[float]], lat: float, lon: float,
                 max_km: float = 20.0) -> int | None:
    best_i, best_d = None, float("inf")
    for i, (plo, pla) in enumerate(path):
        d = haversine_km(lat, lon, pla, plo)
        if d < best_d:
            best_i, best_d = i, d
    return best_i if best_d <= max_km else None


_GEOM_PATH = (Path(__file__).resolve().parent.parent
              / "data" / "demo_generated" / "route_geometries.json")


def geom_key(o_lat: float, o_lon: float, d_lat: float, d_lon: float) -> str:
    return f"{o_lat:.3f},{o_lon:.3f},{d_lat:.3f},{d_lon:.3f}"


def _load_geom_cache() -> dict:
    if _GEOM_PATH.exists():
        try:
            return json.loads(_GEOM_PATH.read_text())
        except (OSError, json.JSONDecodeError):
            pass
    return {}


def path_between(o: tuple[float, float], d: tuple[float, float]
                 ) -> tuple[list[list[float]], bool]:
    cache = _load_geom_cache()
    e = cache.get(geom_key(o[0], o[1], d[0], d[1]))
    if e and e.get("path"):
        return e["path"], True
    e = cache.get(geom_key(d[0], d[1], o[0], o[1]))
    if e and e.get("path"):
        return list(reversed(e["path"])), True
    return [[o[1], o[0]], [d[1], d[0]]], False


def lane_paths(flows: pd.DataFrame) -> pd.DataFrame:
    cache = _load_geom_cache()
    out = flows.copy()
    paths, roads, kms = [], [], []
    for r in out.itertuples():
        e = cache.get(geom_key(r.o_lat, r.o_lon, r.d_lat, r.d_lon))
        if e and e.get("path"):
            paths.append(e["path"])
            roads.append(True)
            kms.append(e.get("km"))
        else:
            paths.append([[r.o_lon, r.o_lat], [r.d_lon, r.d_lat]])
            roads.append(False)
            kms.append(None)
    out["path"] = paths
    out["road"] = roads
    out["km"] = kms
    return out


def trip_nodes(flows: pd.DataFrame) -> pd.DataFrame:
    if flows.empty:
        return pd.DataFrame(columns=["disp", "lat", "lon", "trips", "is_plant"])
    src = (flows.groupby(["plant_label", "o_lat", "o_lon"], as_index=False)["trips"].sum()
           .rename(columns={"plant_label": "disp", "o_lat": "lat", "o_lon": "lon"}))
    src["is_plant"] = True
    dst = (flows.groupby(["d", "d_lat", "d_lon"], as_index=False)["trips"].sum()
           .rename(columns={"d": "disp", "d_lat": "lat", "d_lon": "lon"}))
    dst["is_plant"] = False
    return pd.concat([src, dst], ignore_index=True)


def trip_coverage() -> tuple[int, int]:
    t = fleet_data.trips_by_loading()
    if t.empty or "sector" not in t.columns:
        return 0, 0
    sec = t["sector"].astype(str).str.strip().str.upper()
    total = int(sec.str.contains("-", na=False).sum())
    mapped = int(trip_lane_flows()["trips"].sum())
    return mapped, total


def loadunload_mt_by_plant() -> pd.DataFrame:
    own = fleet_data.load("loads_own")
    mkt = fleet_data.load("loads_market")
    parts = []
    if not own.empty:
        o = own.copy()
        o["mt"] = pd.to_numeric(o["quantity_mt"], errors="coerce")
        o["plant"] = o["loader"].map(origin_plant)
        parts.append(o[["plant", "mt"]])
    if not mkt.empty:
        m = mkt.copy()
        m["mt"] = pd.to_numeric(m["quantity_mt"], errors="coerce")
        m["plant"] = m["route"].astype(str).str.split("-").str[0].map(origin_plant)
        parts.append(m[["plant", "mt"]])
    if not parts:
        return pd.DataFrame(columns=["plant_label", "lu_loads", "lu_mt"])
    df = pd.concat(parts, ignore_index=True).dropna(subset=["plant"])
    df = df[df["mt"] > 0]
    if df.empty:
        return pd.DataFrame(columns=["plant_label", "lu_loads", "lu_mt"])
    g = (df.groupby("plant").agg(lu_loads=("mt", "size"), lu_mt=("mt", "sum"))
         .reset_index())
    g["plant_label"] = g["plant"].map(
        lambda k: PLANTS[k][0] if k in PLANTS else "Other / unmapped")
    return g[["plant_label", "lu_loads", "lu_mt"]]


def plant_legend(flows: pd.DataFrame) -> list[tuple[str, str, int]]:
    if flows.empty:
        return []
    by = (flows.groupby("plant_label", as_index=False)["trips"].sum()
          .sort_values("trips", ascending=False))
    out = []
    for _, r in by.iterrows():
        key = next((k for k, v in PLANTS.items() if v[0] == r["plant_label"]), None)
        rgb = PLANTS[key][3] if key else [200, 200, 200]
        out.append((r["plant_label"], "#%02x%02x%02x" % tuple(rgb), int(r["trips"])))
    return out
