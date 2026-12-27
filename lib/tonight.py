"""Where each in-transit truck is, and where it could refuel."""
from __future__ import annotations

import pandas as pd

from lib import geo, fleet_data

_REACHED = "REACHED"


def _latest_tab(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty or "date" not in df.columns:
        return df.iloc[0:0]
    d = df.copy()
    d["date"] = pd.to_datetime(d["date"], errors="coerce")
    return d[d["date"] == d["date"].max()]


def _sector_endpoints(sector: str):
    s = str(sector).strip()
    if "-" not in s:
        return None
    o_tok, d_tok = s.split("-", 1)
    o, d = geo.place_coord(o_tok), geo.place_coord(d_tok)
    if o is None or d is None or o == d:
        return None
    return o, d


def tab_date() -> pd.Timestamp | None:
    t = fleet_data.load("daily_trips")
    if t.empty:
        return None
    return pd.to_datetime(t["date"], errors="coerce").max()


def in_transit() -> tuple[pd.DataFrame, pd.DataFrame, int]:
    t = _latest_tab(fleet_data.load("daily_trips"))
    if t.empty or "transit_status" not in t.columns:
        return pd.DataFrame(), pd.DataFrame(), 0
    ts = t["transit_status"].astype(str).str.strip().str.upper()
    reached = int(ts.str.startswith(_REACHED).sum())
    live = t[~ts.str.startswith(_REACHED) & ts.ne("") & ts.ne("NAN")].copy()
    live["town"] = ts[live.index]

    rows, um = [], []
    for r in live.itertuples():
        sector = str(r.sector).strip()
        town = r.town
        loc = geo.place_coord(town)
        ends = _sector_endpoints(sector)
        if loc is None:
            um.append((r.vehicle, sector, town, "town not in registry"))
            continue
        if ends is None:
            um.append((r.vehicle, sector, town, "sector endpoint unrecognised"))
            continue
        o, d = ends
        path, road = geo.path_between(o, d)
        idx = geo.snap_to_path(path, loc[0], loc[1]) if road else None
        if idx is not None and idx < len(path) - 1:
            remaining, snapped = path[idx:], True
        else:
            remaining, snapped = [[loc[1], loc[0]], [d[1], d[0]]], False
        rows.append({"sector": sector, "town": town, "vehicle": str(r.vehicle),
                     "path": remaining, "road": road and snapped,
                     "lat": loc[0], "lon": loc[1]})
    unmapped = pd.DataFrame(um, columns=["vehicle", "sector", "town", "why"])
    if not rows:
        return pd.DataFrame(), unmapped, reached
    df = pd.DataFrame(rows)
    runs = (df.groupby(["sector", "town", "lat", "lon"], as_index=False)
            .agg(vehicles=("vehicle", "size"),
                 vlist=("vehicle", lambda s: ", ".join(s)),
                 path=("path", "first"), road=("road", "first")))
    return runs.sort_values("vehicles", ascending=False), unmapped, reached


def returning() -> tuple[pd.DataFrame, pd.DataFrame]:
    idle = _latest_tab(fleet_data.load("daily_idle"))
    if idle.empty or "sector" not in idle.columns:
        return pd.DataFrame(), pd.DataFrame()
    em = idle[idle["category"].astype(str).str.contains("Empty", case=False)].copy()
    em = em[em["sector"].astype(str).str.strip().ne("")]

    rows, um = [], []
    for r in em.itertuples():
        sector = str(r.sector).strip()
        ends = _sector_endpoints(sector)
        if ends is None:
            um.append((r.vehicle, sector, "endpoint unrecognised"))
            continue
        path, road = geo.path_between(*ends)
        eta = pd.to_datetime(str(r.eta), dayfirst=True, errors="coerce")
        rows.append({"sector": sector, "vehicle": str(r.vehicle),
                     "path": path, "road": road, "eta": eta})
    unmapped = pd.DataFrame(um, columns=["vehicle", "sector", "why"])
    if not rows:
        return pd.DataFrame(), unmapped
    df = pd.DataFrame(rows)
    rets = (df.groupby("sector", as_index=False)
            .agg(vehicles=("vehicle", "size"),
                 vlist=("vehicle", lambda s: ", ".join(s)),
                 path=("path", "first"), road=("road", "first"),
                 eta=("eta", "max")))
    return rets.sort_values("vehicles", ascending=False), unmapped


def at_loading_points() -> pd.DataFrame:
    idle = _latest_tab(fleet_data.load("daily_idle"))
    if idle.empty or "sector" not in idle.columns:
        return pd.DataFrame()
    lp = idle[idle["category"].astype(str).str.contains(
        "Loading Point|Waiting", case=False, regex=True)].copy()
    if lp.empty:
        return pd.DataFrame()
    rows = []
    for r in lp.itertuples():
        tok = str(r.sector).strip()
        pk = geo.origin_plant(tok)
        if pk is not None:
            label, lat, lon, _rgb = geo.PLANTS[pk]
        else:
            label, lat, lon = (tok or "(no plant given)"), None, None
        rows.append({"plant_label": label, "lat": lat, "lon": lon})
    return (pd.DataFrame(rows)
            .groupby(["plant_label"], as_index=False, dropna=False)
            .agg(lat=("lat", "first"), lon=("lon", "first"),
                 vehicles=("plant_label", "size"))
            .sort_values("vehicles", ascending=False))


def fuel_plan(runs: pd.DataFrame, rets: pd.DataFrame,
              pins: pd.DataFrame, within_km: float = 6.0) -> pd.DataFrame:
    if pins.empty:
        return pd.DataFrame()
    pin_rows = [(p.key, p.display, p.brand, p.lat, p.lon)
                for p in pins.itertuples() if pd.notna(p.lat)]

    def _near(path):
        out = []
        for key, disp, brand, la, lo in pin_rows:
            if any(geo.haversine_km(la, lo, pla, plo) <= within_km
                   for plo, pla in path[::2]):
                out.append((key, disp, brand))
        return out

    _partner_keys = ("MAHAVIR",)

    rows = []
    def _plan(r, typ, where):
        near = _near(r.path)
        keys = {k for k, _, _ in near}
        if "MAHAVIR" in keys:
            fuel_at = ("★ Mahavir F/S — Redhakhol "
                       "(CREDIT — no card/cash needed)")
        else:
            named = [d for k, d, b in near]
            fuel_at = ("FleetCard — at " + " / ".join(named[:3]) if named
                       else "FleetCard (no mapped pump on this leg)")
        others = [d for k, d, b in near
                  if d not in fuel_at and k not in _partner_keys]
        rows.append({"type": typ, "trucks": int(r.vehicles),
                     "vehicles": r.vlist, "route": r.sector, "where": where,
                     "fuel_at": fuel_at,
                     "en_route": ", ".join(others[:4]) if others else "—"})

    if not runs.empty:
        for r in runs.itertuples():
            _plan(r, "🌙 Loaded run", f"at {str(r.town).title()}")
    if not rets.empty:
        for r in rets.itertuples():
            eta = f" · ETA {r.eta:%d %b}" if pd.notna(r.eta) else ""
            _plan(r, "↩ Empty return", f"returning{eta}")
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows)
    df["_o"] = (df["type"].str.contains("Loaded")).map({True: 0, False: 1})
    return (df.sort_values(["_o", "trucks"], ascending=[True, False])
            .drop(columns="_o").reset_index(drop=True))


def pumps_on_paths(pins: pd.DataFrame, paths: list[list[list[float]]],
                   within_km: float = 6.0) -> list[str]:
    if pins.empty or not paths:
        return []
    out = []
    for p in pins.itertuples():
        if pd.isna(p.lat):
            continue
        near = any(
            geo.haversine_km(p.lat, p.lon, pla, plo) <= within_km
            for path in paths for plo, pla in path[::2])
        if near:
            out.append(p.display)
    return out
