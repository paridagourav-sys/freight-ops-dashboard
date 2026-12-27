"""One definition of each operating metric, shared by every page."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st


GEN = (Path(__file__).resolve().parents[1] / "data"
       / ("demo_generated"))


@st.cache_data(show_spinner=False)
def load(name: str) -> pd.DataFrame:
    p = GEN / f"{name}.parquet"
    if not p.exists():
        return pd.DataFrame()
    df = pd.read_parquet(p)
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
    return df


def trips() -> pd.DataFrame:
    t = load("daily_trips")
    if not t.empty:
        t = t.copy()
        t["load_qty"] = pd.to_numeric(t["load_qty"], errors="coerce")
    return t


def trips_by_loading() -> pd.DataFrame:
    t = trips()
    if t.empty:
        return t

    def _dcol(col: str) -> pd.Series:
        s = t[col].astype(str).str.strip() if col in t.columns else pd.Series("", index=t.index)
        return pd.to_datetime(s, format="%d.%m.%Y", errors="coerce")

    ld, mv, eta, rd = (_dcol(c) for c in ("loading_date", "move_from", "eta", "reached_date"))
    bad = ld.notna() & (ld > t["date"])

    def _heal(l: pd.Timestamp, d: pd.Timestamp):
        try:
            l2 = l.replace(year=d.year)
        except ValueError:
            return pd.NaT
        return l2 if l2 <= d else pd.NaT

    ld.loc[bad] = [_heal(l, d) for l, d in zip(ld[bad], t.loc[bad, "date"])]
    ld = ld.fillna(mv).fillna(t["date"])

    out = t.assign(tab_date=t["date"], date=ld, move_from=mv, eta=eta, reached_dt=rd)
    key = ["vehicle", "date", "sector"]
    out["load_qty"] = out.groupby(key, dropna=False)["load_qty"].transform("max")
    out = out.sort_values("tab_date").groupby(key, dropna=False).tail(1)
    out = out.reset_index(drop=True)

    plate = out["vehicle"].astype(str).str.replace(" ", "")
    loads_by_veh: dict = {}
    for v, d in zip(plate, out["date"]):
        loads_by_veh.setdefault(v, []).append(d)
    idle = load("daily_idle")
    idle_by_veh: dict = {}
    if not idle.empty and "vehicle" in idle.columns:
        for v, d in zip(idle["vehicle"].astype(str).str.replace(" ", ""), idle["date"]):
            if pd.notna(d):
                idle_by_veh.setdefault(v, []).append(d)

    def _next_seen(v, load_d, tab_d):
        cands = [x for x in loads_by_veh.get(v, []) if x > load_d]
        cands += [x for x in idle_by_veh.get(v, []) if x > tab_d]
        return min(cands, default=pd.NaT)

    out["next_seen"] = [_next_seen(v, ld_, td) for v, ld_, td
                        in zip(plate, out["date"], out["tab_date"])]
    return out


def ontime_pct(t: pd.DataFrame) -> float:
    if t.empty or "punctuality" not in t:
        return 0.0
    vc = t["punctuality"].value_counts()
    tot = vc.sum()
    return 100.0 * vc.get("On Time", 0) / tot if tot else 0.0


_MOVING_IDLE = ("Loading Point", "Empty Move")
_INACTIVE_IDLE = ("Waiting for Load", "Workshop Repair", "Driver on Leave", "No Driver")


def fleet_summary() -> dict:
    vm, t, idle = load("vehicle_master"), trips(), load("daily_idle")
    fleet_size = (vm["vehicle"].nunique() if not vm.empty
                  else (t["vehicle"].nunique() if not t.empty else 0))
    cap_mt = pd.to_numeric(vm["capacity_mt"], errors="coerce").sum() if not vm.empty else 0.0
    active = t["vehicle"].nunique() if not t.empty else 0
    moving_by_day: dict = {}
    off_by_day: dict = {}
    if not t.empty:
        for d, g in t.groupby("date"):
            moving_by_day.setdefault(d, set()).update(g["vehicle"])
    if not idle.empty and "category" in idle.columns:
        for d, g in idle[idle["category"].isin(_MOVING_IDLE)].groupby("date"):
            moving_by_day.setdefault(d, set()).update(g["vehicle"])
        for d, g in idle[idle["category"].isin(_INACTIVE_IDLE)].groupby("date"):
            off_by_day.setdefault(d, set()).update(g["vehicle"])
    day_pct = []
    for d in set(moving_by_day) | set(off_by_day):
        moving, off = moving_by_day.get(d, set()), off_by_day.get(d, set())
        total = len(moving | off)
        if total:
            day_pct.append(100.0 * len(moving) / total)
    util = float(sum(day_pct) / len(day_pct)) if day_pct else 0.0
    return {"fleet_size": int(fleet_size), "capacity_mt": float(cap_mt),
            "active": int(active), "utilization": util}


def idle_summary() -> dict:
    idle = load("daily_idle")
    if idle.empty:
        return {"vehicle_days": 0, "top_reason": None, "top_share": 0.0, "by_reason": {}}
    vc = idle["category"].value_counts()
    return {"vehicle_days": int(len(idle)), "top_reason": str(vc.index[0]),
            "top_share": 100.0 * vc.iloc[0] / len(idle), "by_reason": vc.to_dict()}


def canon_material(s: pd.Series) -> pd.Series:
    return (s.fillna("").astype(str).str.strip().str.upper()
            .str.replace("LOOSE CEMENT ", "", regex=False)
            .replace({"FLAYSH": "FLYASH", "OPC-53": "OPC53",
                      "": "Unspecified", "NAN": "Unspecified"}))


def _plate(s: pd.Series) -> pd.Series:
    return s.astype(str).str.replace(" ", "").str.upper().str.strip()


def unified_tonnage() -> pd.DataFrame:
    t = trips_by_loading()
    cols = ["date", "vehicle", "sector", "material", "channel",
            "mt", "mt_source", "estimated"]
    if t.empty:
        return pd.DataFrame(columns=cols)

    base = pd.DataFrame({
        "date": t["date"], "vehicle": t["vehicle"], "pv": _plate(t["vehicle"]),
        "sector": t["sector"], "material": canon_material(t["material"]),
        "mt": pd.to_numeric(t["load_qty"], errors="coerce"),
        "_ts": t["transit_status"].astype(str).str.strip().str.upper(),
        "_seen": t["next_seen"],
    })
    base["mt_source"] = ""
    base.loc[base["mt"] > 0, "mt_source"] = "Master weight"

    mkt, own = load("loads_market"), load("loads_own")
    used_mkt: set = set()

    def _fill(ledger: pd.DataFrame, qcol: str, label: str) -> set:
        used: set = set()
        if ledger.empty:
            return used
        lg = ledger.assign(pv=_plate(ledger["vehicle"]),
                           d=pd.to_datetime(ledger["date"], errors="coerce")
                           .dt.normalize(),
                           q=pd.to_numeric(ledger[qcol], errors="coerce"),
                           mat=canon_material(ledger["material"]))
        lix: dict = {}
        for j, r in lg.iterrows():
            if pd.notna(r["d"]) and r["q"] > 0:
                lix.setdefault((r["pv"], r["d"]), []).append(j)
        for i, r in base.iterrows():
            if r["mt"] > 0 or pd.isna(r["date"]):
                continue
            for off in (0, 1, -1):
                key = (r["pv"], (r["date"] + pd.Timedelta(days=off)).normalize())
                cands = [j for j in lix.get(key, []) if j not in used]
                if cands:
                    j = cands[0]
                    used.add(j)
                    base.at[i, "mt"] = lg.at[j, "q"]
                    base.at[i, "mt_source"] = label
                    if (r["material"] == "Unspecified"
                            and lg.at[j, "mat"] != "Unspecified"):
                        base.at[i, "material"] = lg.at[j, "mat"]
                    break
        return used

    used_mkt = _fill(mkt, "quantity_mt", "MKT-VN CN")
    _fill(own, "quantity_mt", "OWN-VN")

    vm = load("vehicle_master")
    cap = ({p: c for p, c in zip(_plate(vm["vehicle"]),
                                 pd.to_numeric(vm["capacity_mt"], errors="coerce"))
            if pd.notna(c) and c > 0} if not vm.empty else {})
    cap_med = (float(pd.Series(list(cap.values())).median()) if cap else 0.0)
    unweighed = ~(base["mt"] > 0)
    delivered = base["_ts"].eq("REACHED") | base["_seen"].notna()
    est_mask = unweighed & delivered
    base.loc[est_mask, "mt"] = base.loc[est_mask, "pv"].map(
        lambda p: cap.get(p, cap_med))
    base.loc[est_mask, "mt_source"] = "Estimated (capacity)"
    base.loc[unweighed & ~delivered, "mt"] = 0.0
    base.loc[unweighed & ~delivered, "mt_source"] = "Unweighed (en route)"
    base["estimated"] = base["mt_source"].eq("Estimated (capacity)")
    base["channel"] = "Own fleet"

    out = base[["date", "vehicle", "sector", "material", "channel",
                "mt", "mt_source", "estimated"]]
    if not mkt.empty:
        mg = mkt.assign(pv=_plate(mkt["vehicle"]),
                        q=pd.to_numeric(mkt["quantity_mt"], errors="coerce"))
        master_pv = set(base["pv"])
        hired = mg[~mg.index.isin(used_mkt) & ~mg["pv"].isin(master_pv)
                   & (mg["q"] > 0)]
        if not hired.empty:
            out = pd.concat([out, pd.DataFrame({
                "date": pd.to_datetime(hired["date"], errors="coerce"),
                "vehicle": hired["vehicle"], "sector": hired["route"],
                "material": canon_material(hired["material"]),
                "channel": "Hired vehicle", "mt": hired["q"],
                "mt_source": "MKT-VN CN", "estimated": False,
            })], ignore_index=True)
    return out.reset_index(drop=True)


def loaded_awaiting_program() -> pd.DataFrame:
    idle = load("daily_idle")
    if idle.empty or "km_note" not in idle.columns:
        return pd.DataFrame(columns=["date", "vehicle"])
    m = (idle["category"].eq("Loading Point")
         & idle["km_note"].astype(str).str.contains("LOADED", case=False,
                                                    na=False))
    return idle.loc[m, ["date", "vehicle"]].reset_index(drop=True)


def paper_only_loads() -> pd.DataFrame:
    cols = ["date", "vehicle", "source", "origin", "destination",
            "material", "quantity_mt", "hired"]
    own, mkt = load("loads_own"), load("loads_market")
    if own.empty and mkt.empty:
        return pd.DataFrame(columns=cols)

    t = trips_by_loading()
    have: set = set()
    master_pv: set = set()
    if not t.empty:
        pv = _plate(t["vehicle"])
        dd = pd.to_datetime(t["date"], errors="coerce").dt.normalize()
        master_pv = set(pv)
        have = {(p, d) for p, d in zip(pv, dd) if pd.notna(d)}
    vm = load("vehicle_master")
    fleet_pv = master_pv | (set(_plate(vm["vehicle"])) if not vm.empty else set())

    frames = []
    if not own.empty:
        frames.append(pd.DataFrame({
            "date": pd.to_datetime(own["date"], errors="coerce").dt.normalize(),
            "vehicle": own["vehicle"], "source": "OWN-VN",
            "origin": own["loader"].astype(str).str.strip(),
            "destination": own["destination"].astype(str).str.strip(),
            "material": canon_material(own["material"]),
            "quantity_mt": pd.to_numeric(own["quantity_mt"], errors="coerce"),
        }))
    if not mkt.empty:
        rt = mkt["route"].astype(str)
        dest = rt.str.split("-", n=1).str[1].str.strip()
        bp = mkt["billing_party"].astype(str).str.strip()
        frames.append(pd.DataFrame({
            "date": pd.to_datetime(mkt["date"], errors="coerce").dt.normalize(),
            "vehicle": mkt["vehicle"], "source": "MKT-VN",
            "origin": rt.str.split("-").str[0].str.strip(),
            "destination": bp.where(bp.str.len() > 0, dest),
            "material": canon_material(mkt["material"]),
            "quantity_mt": pd.to_numeric(mkt["quantity_mt"], errors="coerce"),
        }))
    lu = pd.concat(frames, ignore_index=True)
    lu = lu[lu["date"].notna() & lu["vehicle"].astype(str).str.strip().ne("")]
    if lu.empty:
        return pd.DataFrame(columns=cols)

    pv = _plate(lu["vehicle"])
    tracked = [any((p, d + pd.Timedelta(days=off)) in have for off in (0, 1, -1))
               for p, d in zip(pv, lu["date"])]
    lu = lu[~pd.Series(tracked, index=lu.index)].copy()
    lu["hired"] = (lu["source"].eq("MKT-VN")
                   & ~_plate(lu["vehicle"]).isin(fleet_pv))
    return lu[cols].reset_index(drop=True)


def canon_account(name) -> str:
    n = str(name).upper().strip().lstrip("-").strip()
    if not n or n == "NAN":
        return "Unknown"
    return " ".join(n.split()).title()


def accounts() -> pd.DataFrame:
    mkt, own = load("loads_market"), load("loads_own")
    rows = []
    if not mkt.empty:
        for k, v in mkt.groupby("billing_party")["quantity_mt"].sum().items():
            rows.append((canon_account(k), float(v)))
    if not own.empty:
        for k, v in own.groupby("loader")["quantity_mt"].sum().items():
            rows.append((canon_account(k), float(v)))
    if not rows:
        return pd.DataFrame(columns=["account", "mt"])
    df = pd.DataFrame(rows, columns=["account", "mt"])
    return df.groupby("account", as_index=False)["mt"].sum().sort_values("mt", ascending=False)


def delay_by_sector(t: pd.DataFrame) -> pd.DataFrame:
    if t.empty:
        return pd.DataFrame(columns=["sector", "trips", "delays", "ontime_pct"])
    g = (t.groupby("sector")
         .agg(trips=("vehicle", "count"),
              delays=("punctuality", lambda s: int((s == "Delay").sum())),
              ontime_pct=("punctuality", lambda s: 100.0 * (s == "On Time").sum() / len(s)))
         .reset_index())
    return g.sort_values(["delays", "trips"], ascending=False)


def material_mix(t: pd.DataFrame) -> pd.Series:
    if t.empty or "material" not in t:
        return pd.Series(dtype=float)
    return t.dropna(subset=["material"])["material"].value_counts()


def material_mt(t: pd.DataFrame) -> pd.Series:
    if t.empty or "material" not in t or "load_qty" not in t:
        return pd.Series(dtype=float)
    q = pd.to_numeric(t["load_qty"], errors="coerce").fillna(0.0)
    mat = (t["material"].fillna("").astype(str).str.strip()
           .replace("", "Unspecified"))
    out = q.groupby(mat).sum().sort_values(ascending=False)
    out.index.name = "material"
    return out


def fuel_summary() -> dict:
    f = load("fuel_real")
    if f.empty:
        return {}
    litres = pd.to_numeric(f["litres"], errors="coerce")
    amount = pd.to_numeric(f["amount_rs"], errors="coerce")
    month = f["date"].dt.to_period("M")
    by_m = (amount / litres).groupby(month).mean()
    chg = 100.0 * (by_m.iloc[-1] - by_m.iloc[0]) / by_m.iloc[0] if len(by_m) >= 2 else 0.0
    return {"spend": float(amount.sum()), "price_latest": float(by_m.iloc[-1]),
            "price_change_pct": float(chg), "by_month": by_m,
            "months": [str(x) for x in by_m.index]}
