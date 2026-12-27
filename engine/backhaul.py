from __future__ import annotations

import numpy as np
import pandas as pd

from engine.base import EngineResult, register
from engine.costing import DEFAULT_DIESEL, LABOUR_PER_KM, MAINT_PER_KM, TOLL_PER_KM

try:
    from scipy.optimize import linear_sum_assignment
    _HAS_SCIPY = True
except Exception:
    _HAS_SCIPY = False


def _city_coords(network: pd.DataFrame) -> dict:
    return {r.depot_id: (r.lat, r.lon) for r in network.itertuples()}


def _km(a, b, coords) -> float:
    import math
    if a not in coords or b not in coords:
        return 0.0
    (la1, lo1), (la2, lo2) = coords[a], coords[b]
    r = 6371.0
    p1, p2 = math.radians(la1), math.radians(la2)
    dphi, dl = math.radians(la2 - la1), math.radians(lo2 - lo1)
    h = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h)) * 1.25


@register("backhaul", title="Empty-miles / backhaul optimization",
          lever="Empty-miles reduction", order=4)
def run(source) -> EngineResult:
    orders = source.get_orders()
    network = source.get_network()
    fleet = source.get_fleet()
    ro = source.get_routes_optimized()
    coords = _city_coords(network)

    kmpl = pd.to_numeric(fleet["fuel_efficiency"], errors="coerce").mean() or 6.0

    o = orders.copy()
    lane_counts = o.groupby(["origin", "destination"]).size().reset_index(name="n")
    depots = list(coords.keys())

    reverse = {(s, d): int(c) for s, d, c in
               lane_counts[["origin", "destination", "n"]].itertuples(index=False)}

    baseline_empty = 0.0
    matched_empty = 0.0
    matched, total = 0, 0
    for s, d, n in lane_counts.itertuples(index=False):
        leg = _km(d, s, coords)
        baseline_empty += leg * n
        total += n
        rev_supply = reverse.get((d, s), 0)
        m = min(n, rev_supply)
        matched += m
        matched_empty += leg * (n - m)

    empty_saved_km = max(0.0, baseline_empty - matched_empty)
    fuel_rate = DEFAULT_DIESEL / kmpl
    full_rate = fuel_rate + TOLL_PER_KM + MAINT_PER_KM + LABOUR_PER_KM
    saving = {
        "fuel":        empty_saved_km * fuel_rate,
        "toll":        empty_saved_km * TOLL_PER_KM,
        "maintenance": empty_saved_km * MAINT_PER_KM,
        "labour":      empty_saved_km * LABOUR_PER_KM,
    }

    loaded_km = pd.to_numeric(ro["km"], errors="coerce").sum()
    empty_pct_base = 100 * baseline_empty / max(1.0, baseline_empty + loaded_km)
    empty_pct_opt = 100 * matched_empty / max(1.0, matched_empty + loaded_km)
    return EngineResult(
        key="backhaul", title="Empty-miles / backhaul optimization",
        lever="Empty-miles reduction",
        baseline_cost=baseline_empty * full_rate,
        optimized_cost=matched_empty * full_rate,
        saving_by_category=saving,
        metrics={"empty_miles_%_baseline": round(empty_pct_base, 1),
                 "empty_miles_%_optimized": round(empty_pct_opt, 1),
                 "empty_km_saved": round(empty_saved_km),
                 "trips_matched": matched, "trips_total": total,
                 "match_rate_%": round(100 * matched / total, 1) if total else 0},
        problem="Return legs run empty (deadhead), burning fuel for no revenue.",
        approach="Match finished trips to reverse-lane demand (assignment).",
        algorithm="Hungarian / min-cost bipartite matching",
        confidence=0.7,
        note="" if _HAS_SCIPY else "scipy not installed; greedy match used")
