"""Invented order, route and cost data. Run: python -m data.generator"""
from __future__ import annotations

import math
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from data.demo_world import (
    DEMO_DESTS, DEMO_LANES, DEMO_PLANTS, DEMO_STATIONS_OLD, DEMO_TOWNS,
)

SEED = 42
GENERATED_DIR = Path(__file__).resolve().parent / "generated"

CITIES = dict(DEMO_TOWNS)

_town_of = {k: v[0].split(", ")[1].upper() for k, v in DEMO_PLANTS.items()}
LANES = [(_town_of[o], DEMO_DESTS[d][1]) for o, d, *_ in DEMO_LANES]
_KNOWN_DIST = {(_town_of[o], DEMO_DESTS[d][1]): km for o, d, km, *_ in DEMO_LANES}
DEPOTS = list(dict.fromkeys(a for a, _ in LANES))

VEHICLE_SPECS = {
    "truck_14ft": (29000,   55,      50,      180_000,      4.8),
    "truck_22ft": (33000,   62,      65,      220_000,      4.2),
    "trailer":    (40000,   75,      85,      280_000,      3.6),
}

CUSTOMERS = [
    (f"CUS{i:03d}", name, "rmc" if "RMC" in name else "infra",
     ",".join(f"{a}-{b}" for a, b in LANES if b == town))
    for i, (name, town, _, _) in enumerate(DEMO_DESTS.values(), 1)
]
_MATERIALS = [["GGBS", "PSC"], ["PSC", "OPC53"], ["FLYASH", "PPC"], ["OPC43", "PPC"]]
CUSTOMER_MATERIALS = {c[0]: _MATERIALS[i % 4] for i, c in enumerate(CUSTOMERS)}

MATERIAL_PAYLOAD_KG = {
    "GGBS":   (32_000, 38_000),
    "PSC":    (28_000, 34_000),
    "FLYASH": (38_000, 46_000),
    "OPC53":  (32_000, 36_000),
    "OPC43":  (36_000, 42_000),
    "PPC":    (32_000, 38_000),
}

FLEET_POOLS = [
    (f"XX{i:02d}{'AB'[j]}", f"EASTFREIGHT-{'ABCDE'[i - 1]}", make, model, wheels, mt, depot, vtype)
    for i, depot in enumerate(DEPOTS, 1)
    for j, (make, model, wheels, mt, vtype) in enumerate([
        ("TATA", "4225", 14, 29, "truck_14ft"),
        ("ASHOK LEYLAND", "3520", 16, 33, "truck_22ft" if i % 2 else "trailer"),
    ])
]

DEPOT_FIXED_COST = {d: 2_500_000 - 200_000 * i for i, d in enumerate(DEPOTS)}
DEPOT_THROUGHPUT = {d: 1_300 - 120 * i for i, d in enumerate(DEPOTS)}


def _road_km(a: str, b: str) -> float:
    if (a, b) in _KNOWN_DIST:
        return _KNOWN_DIST[(a, b)]
    if (b, a) in _KNOWN_DIST:
        return _KNOWN_DIST[(b, a)]
    (lat1, lon1), (lat2, lon2) = CITIES[a], CITIES[b]
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    h = math.sin(dphi / 2)**2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2)**2
    return round(2 * r * math.asin(math.sqrt(h)) * 1.30, 1)


def build_network() -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    rows = []
    for depot, (lat, lon) in CITIES.items():
        if depot not in DEPOT_FIXED_COST:
            continue
        rows.append({
            "depot_id":   depot,
            "lat":        lat,
            "lon":        lon,
            "throughput": DEPOT_THROUGHPUT[depot],
            "fixed_cost": DEPOT_FIXED_COST[depot],
            "capacity":   int(rng.integers(1200, 2400)),
        })
    return pd.DataFrame(rows)


def build_customers() -> pd.DataFrame:
    rng = np.random.default_rng(SEED + 1)
    rows = []
    for cid, name, seg, lanes in CUSTOMERS:
        rows.append({
            "customer_id":       cid,
            "name":              name,
            "segment":           seg,
            "lanes":             lanes,
            "contracted_volume": int(rng.integers(5_000, 20_000)),
        })
    return pd.DataFrame(rows)


def build_fleet() -> pd.DataFrame:
    rng = np.random.default_rng(SEED + 2)
    rows = []
    vid_counters: dict[str, int] = {}

    for prefix, fleet_name, make, model, wheels, net_mt, depot, vtype in FLEET_POOLS:
        cap_kg, cap_cbm, cpk, fixed, kmpl = VEHICLE_SPECS[vtype]
        n = 5
        for _ in range(n):
            vid_counters[prefix] = vid_counters.get(prefix, 1000)
            seq = vid_counters[prefix]
            vid_counters[prefix] += 1
            suffix_letters = "ABCDEFGHJKLMNPQRSTUVWXYZ"
            sl = suffix_letters[rng.integers(len(suffix_letters))]
            vehicle_id = f"{prefix}{sl}{seq % 10000:04d}"
            rows.append({
                "vehicle_id":      vehicle_id,
                "type":            vtype,
                "capacity_kg":     int(net_mt * 1000),
                "capacity_cbm":    cap_cbm,
                "cost_per_km":     round(cpk * float(rng.uniform(0.94, 1.09)), 2),
                "fixed_cost":      fixed,
                "fuel_efficiency": round(kmpl * float(rng.uniform(0.91, 1.06)), 2),
                "depot_id":        depot,
                "fleet_name":      fleet_name,
                "make":            make,
                "model":           model,
                "wheels":          wheels,
            })
    df = pd.DataFrame(rows)
    return df[["vehicle_id", "type", "capacity_kg", "capacity_cbm",
               "cost_per_km", "fixed_cost", "fuel_efficiency", "depot_id"]]


def build_orders(months: int = 4) -> pd.DataFrame:
    rng = np.random.default_rng(SEED + 3)
    start = datetime(2026, 2, 1, 6, 0)
    days = months * 30
    cust_ids = [c[0] for c in CUSTOMERS]
    rows = []
    oid = 1

    for d in range(days):
        day = start + timedelta(days=d)
      
        is_sunday = day.weekday() == 6
        base = 18 + 5 * math.sin(d / 7.0)
        day_factor = 0.5 if is_sunday else 1.0
        n_orders = max(6, int(rng.poisson(base * day_factor)))

        for _ in range(n_orders):
            origin, dest = LANES[rng.integers(len(LANES))]
            cid = cust_ids[rng.integers(len(cust_ids))]
            material = str(rng.choice(CUSTOMER_MATERIALS.get(cid, ["OPC"])))
            lo, hi = MATERIAL_PAYLOAD_KG.get(material, (30_000, 40_000))
            weight = float(rng.uniform(lo, hi))
            density = float(rng.uniform(0.80, 1.10))
            volume = round(weight / 1000.0 / density, 2)
            ready = day + timedelta(hours=float(rng.uniform(5, 10)))
            dist_km = _road_km(origin, dest)
            transit_h = dist_km / 40.0
            slack = float(rng.uniform(4, 18))
            due = ready + timedelta(hours=transit_h + slack)
            rows.append({
                "order_id":    f"EF{oid:05d}",
                "customer_id": cid,
                "origin":      origin,
                "destination": dest,
                "weight_kg":   round(weight, 0),
                "volume_cbm":  volume,
                "ready_time":  ready,
                "due_time":    due,
                "priority":    str(rng.choice(
                    ["low", "standard", "high", "critical"],
                    p=[0.10, 0.55, 0.28, 0.07])),
            })
            oid += 1
    return pd.DataFrame(rows)


def _build_routes(orders: pd.DataFrame, fleet: pd.DataFrame, *, optimized: bool):
    rng = np.random.default_rng(SEED + (10 if optimized else 20))
    fleet_by_depot = {d: g for d, g in fleet.groupby("depot_id")}
    orders = orders.copy()
    orders["day"] = pd.to_datetime(orders["ready_time"]).dt.date

    fill_target = 0.84 if optimized else 0.61
    detour     = 1.00 if optimized else 1.16
    delay_mu   = 0.30 if optimized else 2.20

    rows = []
    rid = 1
    prefix = "OPT" if optimized else "ACT"

    for (day, origin), grp in orders.groupby(["day", "origin"]):
        depot_fleet = fleet_by_depot.get(origin)
        if depot_fleet is None or depot_fleet.empty:
            continue
        grp = grp.sort_values("ready_time")
        veh_cycle = depot_fleet.sample(frac=1, random_state=int(rng.integers(1_000_000)))
        veh_iter  = iter(veh_cycle.itertuples())
        veh       = next(veh_iter)
        load_kg   = 0.0
        stop_seq  = 0
        route_id  = f"{prefix}{rid:05d}"
        cap       = veh.capacity_kg * fill_target

        for o in grp.itertuples():
            if load_kg + o.weight_kg > cap:
                rid += 1
                try:
                    veh = next(veh_iter)
                except StopIteration:
                    veh_iter = iter(veh_cycle.itertuples())
                    veh = next(veh_iter)
                load_kg  = 0.0
                stop_seq = 0
                route_id = f"{prefix}{rid:05d}"
                cap = veh.capacity_kg * fill_target

            km = _road_km(origin, o.destination) * detour
            fuel_l = round(km / veh.fuel_efficiency, 1)
            transit_h  = km / 40.0
            planned_eta = pd.to_datetime(o.ready_time) + timedelta(hours=transit_h)
            delay_h = max(0.0, float(rng.normal(delay_mu, 1.6 if not optimized else 0.5)))
            actual_eta  = planned_eta + timedelta(hours=delay_h)
            rows.append({
                "route_id":   route_id,
                "vehicle_id": veh.vehicle_id,
                "stop_seq":   stop_seq,
                "location":   o.destination,
                "planned_eta": planned_eta,
                "actual_eta":  actual_eta,
                "km":          round(km, 1),
                "fuel_l":      fuel_l,
            })
            load_kg  += o.weight_kg
            stop_seq += 1
        rid += 1
    return pd.DataFrame(rows)


def build_routes(orders, fleet):
    return (_build_routes(orders, fleet, optimized=False),
            _build_routes(orders, fleet, optimized=True))


FUEL_STATIONS = [
    (name.split(",")[0], "CARD" if i % 2 else "DEPOT", name.split(", ")[1].upper(),
     DEPOTS[i % len(DEPOTS)], 0.0)
    for i, name in enumerate(DEMO_STATIONS_OLD)
]


def build_fuel_prices(months: int = 4) -> pd.DataFrame:
    rng   = np.random.default_rng(SEED + 4)
    start = datetime(2026, 2, 1)
    rows  = []
  
    bases = {"diesel": 93.60, "petrol": 103.80, "cng": 79.50}
    regions = list(DEPOT_FIXED_COST.keys())

    for region in regions:
      
        region_off = {d: -0.05 * i for i, d in enumerate(DEPOTS)}
        off = region_off.get(region, 0.0)
        level = {ft: bases[ft] + off for ft in bases}
        for d in range(months * 30):
            day = start + timedelta(days=d)
            for ft in bases:
              
                level[ft] += float(rng.normal(0, 0.06))
                level[ft]  = max(90.0, min(96.0, level[ft]))  
                rows.append({
                    "date":        day,
                    "region":      region,
                    "fuel_type":   ft,
                    "price_per_l": round(level[ft], 2),
                })
    return pd.DataFrame(rows)


def build_fuel_transactions(months: int = 4, fleet: pd.DataFrame = None) -> pd.DataFrame:
    rng   = np.random.default_rng(SEED + 9)
    start = datetime(2026, 2, 1)
    days  = months * 30

    DRIVERS = [f"DRIVER {i:02d}" for i in range(1, 31)]

    if fleet is None or fleet.empty:
        return pd.DataFrame()

    station_by_region = {}
    for s_name, omc, city, region, _ in FUEL_STATIONS:
        station_by_region.setdefault(region, []).append((f"{s_name} {omc}, {city}", omc))
    default_stations = [station_by_region[DEPOTS[0]][0]]

    depot_price = {d: 93.60 - 0.05 * i for i, d in enumerate(DEPOTS)}

    rows = []
    for _, veh in fleet.iterrows():
        depot   = veh["depot_id"]
        driver  = str(rng.choice(DRIVERS))
        stations = station_by_region.get(depot, default_stations)
        base_px  = depot_price.get(depot, 93.60)

        d = 0
        while d < days:
            interval = int(rng.integers(2, 5))
            d += interval
            if d >= days:
                break
            fill_date = start + timedelta(days=d)
            station, omc = stations[rng.integers(len(stations))]
          
            px = round(base_px + (0.34 if omc == "IOCL" else 0.0)
                       + float(rng.normal(0, 0.08)), 2)
            emergency = bool(rng.random() < 0.12)
            allot = round(float(rng.uniform(40, 80) if emergency
                                else rng.uniform(200, 390)), 2)
            avl   = round(float(rng.uniform(5, 60)), 2)
            rows.append({
                "date":         fill_date,
                "vehicle_id":   veh["vehicle_id"],
                "driver_name":  driver,
                "avl_fuel_l":   avl,
                "allot_fuel_l": allot,
                "price_per_l":  px,
                "amount_rs":    round(allot * px, 2),
                "fuel_station": station,
                "omc":          omc,
                "depot_id":     depot,
            })
    return pd.DataFrame(rows)


def build_cost_ledger(routes_actual: pd.DataFrame, fleet: pd.DataFrame,
                      fuel_prices: pd.DataFrame) -> pd.DataFrame:
    fleet_idx = fleet.set_index("vehicle_id")
    diesel = (fuel_prices[fuel_prices.fuel_type == "diesel"]
              .groupby(fuel_prices["date"].dt.date)["price_per_l"].mean())
    r = routes_actual.copy()
    r["date"]        = pd.to_datetime(r["planned_eta"]).dt.date
    r["cost_per_km"] = r["vehicle_id"].map(fleet_idx["cost_per_km"]).fillna(70)
    r["px"]          = r["date"].map(diesel).fillna(95.5)
    r["dwell_h"]     = ((pd.to_datetime(r["actual_eta"]) -
                         pd.to_datetime(r["planned_eta"])).dt.total_seconds() / 3600)

    r["fuel"]        = r["fuel_l"] * r["px"]
    r["toll"]        = r["km"] * 2.8
    r["labour"]      = r["km"] * 5.0 + 400
    r["detention"]   = (r["dwell_h"] - 4).clip(lower=0) * 250
    r["maintenance"] = r["km"] * 1.8

    agg = (r.groupby("date")[["fuel", "toll", "labour", "detention", "maintenance"]]
             .sum().reset_index())
    long = agg.melt(id_vars="date", var_name="cost_type", value_name="amount")
    long["date"]   = pd.to_datetime(long["date"])
    long["amount"] = long["amount"].round(0)
    return long[["date", "cost_type", "amount"]]


def build_sla_tat(routes_actual: pd.DataFrame, orders: pd.DataFrame) -> pd.DataFrame:
    rng = np.random.default_rng(SEED + 7)
    rows = []
    for origin, dest in LANES:
        lane  = f"{origin}-{dest}"
        km    = _road_km(origin, dest)
        committed = round(km / 38.0 * 1.45, 1)
        base_transit = km / 38.0
        lane_delay   = float(rng.lognormal(mean=-0.2, sigma=0.7))
        shock        = float(rng.choice([0.0, 0.0, 0.0, 1.5, 3.0],
                                        p=[0.55, 0.20, 0.10, 0.10, 0.05]))
        actual = round(base_transit + lane_delay + shock, 1)
        rows.append({
            "lane":               lane,
            "committed_tat_hrs":  committed,
            "actual_tat_hrs":     actual,
        })
    return pd.DataFrame(rows)


def generate_all(months: int = 4) -> dict[str, pd.DataFrame]:
    network          = build_network()
    customers        = build_customers()
    fleet            = build_fleet()
    orders           = build_orders(months)
    routes_actual, routes_optimized = build_routes(orders, fleet)
    fuel_prices      = build_fuel_prices(months)
    fuel_transactions = build_fuel_transactions(months, fleet)
    cost_ledger      = build_cost_ledger(routes_actual, fleet, fuel_prices)
    sla_tat          = build_sla_tat(routes_actual, orders)
    orders = orders.drop(columns=[c for c in ["day"] if c in orders.columns])
    return {
        "network":            network,
        "customers":          customers,
        "fleet":              fleet,
        "orders":             orders,
        "routes_actual":      routes_actual,
        "routes_optimized":   routes_optimized,
        "fuel_prices":        fuel_prices,
        "fuel_transactions":  fuel_transactions,
        "cost_ledger":        cost_ledger,
        "sla_tat":            sla_tat,
    }


def write_all(months: int = 4, out: Path = GENERATED_DIR) -> None:
    out.mkdir(parents=True, exist_ok=True)
    tables = generate_all(months)
    for name, df in tables.items():
        df.to_parquet(out / f"{name}.parquet", index=False)
        df.to_csv(out / f"{name}.csv", index=False)
    summary = {n: len(df) for n, df in tables.items()}
    print("Generated tables (rows):")
    for n, c in summary.items():
        print(f"  {n:20s} {c:>7,}")
    print(f"\nWritten to {out}")


if __name__ == "__main__":
    write_all()
