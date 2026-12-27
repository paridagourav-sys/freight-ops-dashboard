"""Invented daily fleet records. Run: python -m data.demo_generator"""
from __future__ import annotations

import random
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from data.demo_world import (
    BAD_LANE, CARD_STATION, CREDIT_STATION, DEMO_DESTS, DEMO_LANES,
    DEMO_PLANTS, DEMO_STATIONS_OLD, DEMO_SUPERVISORS, DEMUR_CLIENT, OPERATOR,
)

OUT = Path(__file__).resolve().parent / "demo_generated"
SEED = 20260720
TODAY = date(2026, 7, 20)
START = date(2026, 4, 21)
END = date(2026, 7, 19)

FUEL_GUZZLER = None


def _build_fleet(rng: random.Random) -> pd.DataFrame:
    makes = [("TATA", ["2825.TK", "3525.TK", "4225"], .45),
             ("ASHOK LEYLAND", ["2820", "3520", "4220"], .3),
             ("BHARATBENZ", ["2828C", "3528C"], .15),
             ("EICHER", ["PRO 6028", "PRO 8035"], .1)]
    rows, plates = [], set()
    while len(rows) < 34:
        plate = (f"XX{rng.choice(['05', '09', '15', '21'])}"
                 f"{rng.choice('ABCDEFGH')}{rng.choice('ABCDKMNPRSTZ')}"
                 f"{rng.randint(1000, 9999)}")
        if plate in plates:
            continue
        plates.add(plate)
        mk = rng.choices([m[0] for m in makes], weights=[m[2] for m in makes])[0]
        model = rng.choice(next(m[1] for m in makes if m[0] == mk))
        cap = rng.choice([30, 35, 40, 40, 42])
        wheels = {30: 10, 35: 12, 40: 14, 42: 16}[cap]
        rows.append({
            "vehicle": plate, "year": rng.randint(2018, 2025), "make": mk,
            "model": model, "fleet_name": f"EASTFREIGHT-{len(rows)+1:02d}",
            "wheels": wheels, "capacity_mt": cap,
            "device_type": "GPS TELEMATICS" if len(rows) < 8 else "",
        })
    return pd.DataFrame(rows)


def _d(dt: date) -> str:
    return dt.strftime("%d.%m.%Y")


def generate() -> dict[str, pd.DataFrame]:
    rng = random.Random(SEED)
    np.random.seed(SEED)

    vm = _build_fleet(rng)
    plates = vm["vehicle"].tolist()
    cap = dict(zip(vm["vehicle"], vm["capacity_mt"]))
    global FUEL_GUZZLER
    FUEL_GUZZLER = plates[5]
    sup_of = {p: DEMO_SUPERVISORS[i % len(DEMO_SUPERVISORS)]
              for i, p in enumerate(plates)}
    lane_w = [l[4] for l in DEMO_LANES]

    days = [START + timedelta(days=i) for i in range((END - START).days + 1)]

    st = {p: {"state": "WAIT", "left": 0, "trip": None} for p in plates}
    st[plates[-1]]["state"], st[plates[-1]]["left"] = "NODRIVER", 999
    st[plates[-2]]["state"], st[plates[-2]]["left"] = "NODRIVER", 25

    trips_rows, idle_rows, own_rows, mkt_rows = [], [], [], []
    all_trips = []
    cn_seq = 1000

    def _start_trip(p: str, day: date) -> dict:
        o, d, km, towns, _ = rng.choices(DEMO_LANES, weights=lane_w)[0]
        mats = DEMO_PLANTS[o][4]
        mat = rng.choices(list(mats), weights=list(mats.values()))[0]
        dur = max(1, round(km / 260) + (1 if rng.random() < .25 else 0))
        delay_p = .40 if (o, d) == BAD_LANE else .06
        verdict = ("Delay" if rng.random() < delay_p
                   else "Early" if rng.random() < .01
                   else "On Time" if rng.random() < .95 else "Unknown")
        if verdict == "Delay":
            dur += rng.randint(1, 2)
        unload = (rng.randint(3, 4) if d == DEMUR_CLIENT and rng.random() < .12
                  else rng.choice([1, 1, 1, 2]))
        qty = round(cap[p] * rng.uniform(.94, 1.02), 2)
        return {"vehicle": p, "o": o, "d": d, "km": km, "towns": towns,
                "material": mat if rng.random() > .10 else "",
                "qty": qty, "rec_master": rng.random() < .55,
                "load_day": day, "depart_day": day + timedelta(days=1 if rng.random() < .3 else 0),
                "arrive_day": day + timedelta(days=dur),
                "unload_days": unload, "verdict": verdict,
                "sector": f"{o}-{d}", "sl_done": False}

    for day in days:
        sl = 1
        for p in plates:
            s = st[p]
            if s["state"] == "WAIT" and s["left"] <= 0:
                r = rng.random()
                if r < .74:
                    s["state"], s["trip"] = "LOADING", _start_trip(p, day)
                    all_trips.append(s["trip"])
                elif r < .77:
                    s["state"], s["left"] = "WORKSHOP", rng.randint(2, 5)
                elif r < .79:
                    s["state"], s["left"] = "LEAVE", rng.randint(1, 3)
                else:
                    s["left"] = 1
            t = s["trip"]

            if s["state"] in ("LOADING", "TRANSIT", "UNLOAD") and t:
                on_road = day >= t["depart_day"]
                arrived = day >= t["arrive_day"]
                if arrived:
                    ts, run_st = "REACHED", "WAIT FOR UNLOADING"
                    rkm, done_wait = 0.0, (day - t["arrive_day"]).days >= t["unload_days"]
                elif on_road:
                    frac = ((day - t["depart_day"]).days + 1) / max(
                        1, (t["arrive_day"] - t["depart_day"]).days)
                    towns = t["towns"]
                    ts = (towns[min(len(towns) - 1,
                                    int(frac * len(towns)))] if towns
                          else DEMO_DESTS[t["d"]][1])
                    run_st = f"{int(t['km'] / max(1, (t['arrive_day'] - t['depart_day']).days))} KMS"
                    rkm = float(run_st.split()[0])
                    done_wait = False
                else:
                    ts, run_st, rkm, done_wait = "", "NOT MOVED YET", 0.0, False
                trips_rows.append({
                    "sl": str(sl), "loading_date": _d(t["load_day"]),
                    "move_from": _d(t["depart_day"]), "eta": _d(t["arrive_day"]),
                    "sector": t["sector"], "vehicle": p,
                    "supervisor": sup_of[p], "material": t["material"],
                    "load_qty": t["qty"] if t["rec_master"] else np.nan,
                    "transit_status": ts,
                    "reached_date": _d(t["arrive_day"]) if arrived else "",
                    "running_status": run_st,
                    "remark": ("BREAKDOWN AT ANGUL"
                               if t["verdict"] == "Delay" and t["towns"][:1] == ["REDHAKHOL"]
                               and rng.random() < .1 else ""),
                    "date": pd.Timestamp(day), "punctuality": t["verdict"],
                    "standing_hours": "", "running_km": rkm,
                })
                sl += 1
                s["state"] = "UNLOAD" if arrived else ("TRANSIT" if on_road else "LOADING")
                if arrived and done_wait:
                    if rng.random() < .45:
                        own_rows.append({
                            "date": pd.Timestamp(t["load_day"]), "vehicle": p,
                            "loader": DEMO_DESTS[t["d"]][0].upper(),
                            "destination": DEMO_DESTS[t["d"]][1],
                            "material": t["material"] or rng.choice(list(DEMO_PLANTS[t["o"]][4])),
                            "quantity_mt": t["qty"],
                        })
                    if rng.random() < .55:
                        nonlocal_cn = f"EF/26/{cn_seq}"
                        cn_seq += 1
                        o_town = DEMO_PLANTS[t["o"]][0].split(", ")[1].upper()
                        mkt_rows.append({
                            "cn_number": nonlocal_cn,
                            "date": pd.Timestamp(t["load_day"] + timedelta(
                                days=rng.choice([0, 0, 0, 1]))),
                            "vehicle": p,
                            "billing_party": DEMO_DESTS[t["d"]][0].upper(),
                            "route": f"{o_town} - {DEMO_DESTS[t['d']][1]}",
                            "quantity_mt": t["qty"],
                            "material": t["material"] or rng.choice(list(DEMO_PLANTS[t["o"]][4])),
                        })
                    s["state"], s["left"], s["trip"] = "EMPTY", rng.randint(1, 2), None
                    s["ret"] = f"{DEMO_DESTS[t['d']][1]}-{t['o']}"
            elif s["state"] == "EMPTY":
                idle_rows.append({
                    "date": pd.Timestamp(day), "category": "Empty Move",
                    "vehicle": p, "running_km": float(rng.randrange(80, 260, 10)),
                    "km_note": "", "sector": s.get("ret", ""),
                    "since": "", "eta": "",
                })
                s["left"] -= 1
                if s["left"] <= 0:
                    s["state"], s["left"] = "WAIT", rng.randint(0, 1)
            elif s["state"] in ("WORKSHOP", "LEAVE", "NODRIVER", "WAIT"):
                cat = {"WORKSHOP": "Workshop Repair", "LEAVE": "Driver on Leave",
                       "NODRIVER": "No Driver", "WAIT": "Waiting for Load"}[s["state"]]
                loaded_note = (s["state"] == "WAIT" and rng.random() < .04)
                idle_rows.append({
                    "date": pd.Timestamp(day),
                    "category": "Loading Point" if loaded_note else cat,
                    "vehicle": p, "running_km": np.nan if loaded_note else 0.0,
                    "km_note": "LOADED" if loaded_note else "",
                    "sector": "", "since": "", "eta": "",
                })
                s["left"] -= 1
                if s["state"] != "WAIT" and s["left"] <= 0:
                    s["state"], s["left"] = "WAIT", 0

    daily_trips = pd.DataFrame(trips_rows)
    daily_idle = pd.DataFrame(idle_rows)

    for k in range(6):
        o, d, km, towns, _ = rng.choices(DEMO_LANES, weights=lane_w)[0]
        p = rng.choice(plates)
        day = END + timedelta(days=-rng.choice([0, 1]))
        o_town = DEMO_PLANTS[o][0].split(", ")[1].upper()
        mkt_rows.append({
            "cn_number": f"EF/26/{cn_seq}", "date": pd.Timestamp(day),
            "vehicle": p if k < 3 else f"XX34J{rng.choice('ABC')}{rng.randint(1000, 9999)}",
            "billing_party": DEMO_DESTS[d][0].upper(),
            "route": f"{o_town} - {DEMO_DESTS[d][1]}",
            "quantity_mt": round(rng.uniform(30, 42), 2),
            "material": rng.choice(list(DEMO_PLANTS[o][4]))})
        cn_seq += 1
    for k in range(22):
        o, d, km, towns, _ = rng.choices(DEMO_LANES, weights=lane_w)[0]
        o_town = DEMO_PLANTS[o][0].split(", ")[1].upper()
        mkt_rows.append({
            "cn_number": f"EF/26/{cn_seq}",
            "date": pd.Timestamp(START + timedelta(days=rng.randint(0, 88))),
            "vehicle": f"{rng.choice(['XX30', 'XX31', 'XX32', 'XX33'])}"
                       f"{rng.choice('JKL')}{rng.choice('ABDN')}{rng.randint(1000, 9999)}",
            "billing_party": DEMO_DESTS[d][0].upper(),
            "route": f"{o_town} - {DEMO_DESTS[d][1]}",
            "quantity_mt": round(rng.uniform(28, 42), 2),
            "material": rng.choice(list(DEMO_PLANTS[o][4]))})
        cn_seq += 1
    loads_own = pd.DataFrame(own_rows)
    loads_market = pd.DataFrame(mkt_rows)

    fuel_rows = []
    month_tabs = [("NOV25", date(2025, 11, 1)), ("DEC25", date(2025, 12, 1)),
                  ("JAN26", date(2026, 1, 1)), ("FEB26", date(2026, 2, 1)),
                  ("MAR26", date(2026, 3, 1)), ("APR26", date(2026, 4, 1)),
                  ("MAY26", date(2026, 5, 1)), ("JUNE26", date(2026, 6, 1)),
                  ("JULY26", date(2026, 7, 1))]
    for tab, m0 in month_tabs:
        new_fmt = m0 >= date(2026, 5, 1)
        n_days = 28 if m0.month == 2 else 30
        for p in plates:
            fills = rng.randint(4, 8)
            mileage = 3.2 if p == FUEL_GUZZLER else rng.uniform(4.2, 5.1)
            for _ in range(fills):
                dt_ = m0 + timedelta(days=rng.randint(0, n_days - 1))
                if dt_ > TODAY:
                    continue
                km_since = rng.uniform(280, 650)
                litres = round(km_since / mileage, 1)
                price = rng.uniform(87.0, 92.5)
                if new_fmt:
                    r = rng.random()
                    station = (CREDIT_STATION if r < .18
                               else DEMO_STATIONS_OLD[2] if r < .28
                               else CARD_STATION)
                else:
                    station = rng.choice(DEMO_STATIONS_OLD)
                fuel_rows.append({
                    "vehicle": p, "date": pd.Timestamp(dt_), "litres": litres,
                    "amount_rs": str(round(litres * price, 1)),
                    "station": station, "odometer": "",
                    "km_run": "" if new_fmt else str(int(km_since)),
                    "mileage_kmpl": "" if new_fmt else f"{mileage:.1f}",
                    "month_tab": tab, "format": "new" if new_fmt else "old",
                })
    fuel_real = pd.DataFrame(fuel_rows)

    af_rows = []
    for p in plates[:8]:
        mileage = 3.2 if p == FUEL_GUZZLER else rng.uniform(4.2, 5.0)
        for i in range(8):
            dt_ = END - timedelta(days=rng.randint(0, 20))
            km = rng.uniform(120, 520)
            af_rows.append({
                "vehicle": p, "date": pd.Timestamp(dt_),
                "distance_km": round(km, 1),
                "mileage_kmpl": round(mileage + rng.uniform(-.2, .2), 2),
                "fuel_consumed_l": round(km / mileage, 1),
                "total_fuel_l": round(rng.uniform(150, 400), 1),
                "filled_l": round(rng.choice([0, 0, 150, 200, 250]), 1),
                "running_hrs": round(km / rng.uniform(28, 38), 1),
            })
    afleetx = pd.DataFrame(af_rows).astype(
        {c: "Float64" for c in ["distance_km", "mileage_kmpl", "fuel_consumed_l",
                                "total_fuel_l", "filled_l", "running_hrs"]})

    comp_rows = []
    for i, p in enumerate(plates):
        reg = date(int(vm.loc[vm.vehicle == p, "year"].iloc[0]), rng.randint(1, 12), rng.randint(1, 28))

        def _v(days_lo, days_hi):
            return pd.Timestamp(TODAY + timedelta(days=rng.randint(days_lo, days_hi)))
        pucc = _v(-20, -3) if i in (4, 11) else _v(40, 300)
        ins = _v(5, 28) if i in (7, 15, 22) else _v(45, 330)
        fit = _v(8, 25) if i in (9, 18) else _v(60, 700)
        row = {
            "vehicle": p,
            "engine_no": f"EF{rng.randint(10**9, 10**10 - 1)}",
            "chassis_no": f"MB{rng.randint(10**12, 10**13 - 1)}",
            "maker": vm.loc[vm.vehicle == p, "make"].iloc[0],
            "owner": OPERATOR,
            "registration_date": pd.Timestamp(reg),
            "permit_validity": _v(100, 1500), "national_permit_validity": _v(100, 1500),
            "fitness_validity": fit, "road_tax_validity": _v(35, 400),
            "pucc_validity": pucc, "insurance_validity": ins,
        }
        for col in ("permit", "national_permit", "fitness", "road_tax", "pucc", "insurance"):
            row[f"{col}_days_remaining"] = (row[f"{col}_validity"].date() - TODAY).days
        comp_rows.append(row)
    compliance = pd.DataFrame(comp_rows)
    compliance = compliance.astype({
        "permit_days_remaining": "float64",
        "national_permit_days_remaining": "float64",
        "fitness_days_remaining": "int64", "road_tax_days_remaining": "int64",
        "pucc_days_remaining": "int64", "insurance_days_remaining": "int64"})

    route_master = pd.DataFrame([
        {"route_name": f"{DEMO_PLANTS[o][0].split(', ')[1].upper()} - {DEMO_DESTS[d][1]}",
         "source": DEMO_PLANTS[o][0].split(", ")[1].upper(),
         "destination": DEMO_DESTS[d][1], "distance_km": float(km)}
        for o, d, km, _, _ in DEMO_LANES])
    supervisor_map = pd.DataFrame(
        {"vehicle": plates, "supervisor": [sup_of[p] for p in plates]})

    return {
        "vehicle_master": vm, "route_master": route_master,
        "supervisor_map": supervisor_map, "daily_trips": daily_trips,
        "daily_idle": daily_idle, "loads_own": loads_own,
        "loads_market": loads_market, "fuel_real": fuel_real,
        "afleetx_daily": afleetx, "vehicle_compliance": compliance,
    }


def write(tables: dict[str, pd.DataFrame] | None = None) -> dict[str, int]:
    tables = tables or generate()
    OUT.mkdir(parents=True, exist_ok=True)
    counts = {}
    for name, df in tables.items():
        for c in df.columns:
            if str(df[c].dtype).startswith("datetime64"):
                df[c] = df[c].astype("datetime64[us]")
        df.to_parquet(OUT / f"{name}.parquet", index=False)
        counts[name] = len(df)
    return counts


if __name__ == "__main__":
    for name, n in write().items():
        print(f"{name}: {n} rows")
