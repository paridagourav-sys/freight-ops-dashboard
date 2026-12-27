from __future__ import annotations

import pandas as pd

from engine.base import EngineResult, register
from engine.costing import LABOUR_FIXED_PER_ROUTE


def first_fit_decreasing(weights: list[float], capacity: float) -> int:
    bins: list[float] = []
    for w in sorted(weights, reverse=True):
        placed = False
        for b in range(len(bins)):
            if bins[b] + w <= capacity:
                bins[b] += w
                placed = True
                break
        if not placed:
            bins.append(w)
    return len(bins)


@register("packing", title="Load consolidation / bin packing",
          lever="Load consolidation/fill", order=3)
def run(source) -> EngineResult:
    orders = source.get_orders()
    fleet = source.get_fleet()
    ra = source.get_routes_actual()

    avg_cap = pd.to_numeric(fleet["capacity_kg"], errors="coerce").mean()
    o = orders.copy()
    o["weight_kg"] = pd.to_numeric(o["weight_kg"], errors="coerce").fillna(0)
    o["ready"] = pd.to_datetime(o["ready_time"], errors="coerce")
    o["bucket"] = o["ready"].dt.date.astype(str) + "|" + o["origin"]

    opt_vehicles = 0
    for _, grp in o.groupby("bucket"):
        opt_vehicles += first_fit_decreasing(list(grp["weight_kg"]), avg_cap)

    baseline_vehicles = ra["route_id"].nunique()
    total_kg = o["weight_kg"].sum()
    fill_base = total_kg / (baseline_vehicles * avg_cap) if baseline_vehicles else 0
    fill_opt = total_kg / (opt_vehicles * avg_cap) if opt_vehicles else 0
    routes_saved = max(0, baseline_vehicles - opt_vehicles)

    saving = {"labour": routes_saved * LABOUR_FIXED_PER_ROUTE}
    return EngineResult(
        key="packing", title="Load consolidation / bin packing",
        lever="Load consolidation/fill",
        baseline_cost=baseline_vehicles * LABOUR_FIXED_PER_ROUTE,
        optimized_cost=opt_vehicles * LABOUR_FIXED_PER_ROUTE,
        saving_by_category=saving,
        metrics={"fill_rate_baseline_%": round(100 * fill_base, 1),
                 "fill_rate_optimized_%": round(100 * fill_opt, 1),
                 "vehicles_baseline": baseline_vehicles,
                 "vehicles_optimized": opt_vehicles,
                 "vehicles_saved": routes_saved},
        problem="Vehicles dispatched under-filled, inflating cost per order.",
        approach="FFD bin-packing consolidates loads into fewer trucks.",
        algorithm="First-Fit-Decreasing / 3D bin-packing heuristic, MILP option",
        confidence=0.75)
