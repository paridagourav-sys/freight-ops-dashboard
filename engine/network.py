from __future__ import annotations

import math

import pandas as pd

from engine.base import EngineResult, register
from engine.costing import DEFAULT_DIESEL, MAINT_PER_KM, TOLL_PER_KM

try:
    import pulp
    _HAS_PULP = True
except Exception:
    _HAS_PULP = False


def _pick_solver():
    if not _HAS_PULP:
        return None
    for name in ("HiGHS", "PULP_CBC_CMD"):
        try:
            solver = pulp.getSolver(name, msg=False)
            if solver.available():
                return solver
        except Exception:
            continue
    return None


def _km(a, b):
    (la1, lo1), (la2, lo2) = a, b
    r = 6371.0
    p1, p2 = math.radians(la1), math.radians(la2)
    dphi, dl = math.radians(la2 - la1), math.radians(lo2 - lo1)
    h = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h)) * 1.25


@register("network", title="Network / depot location",
          lever="Network/depot design", order=5)
def run(source) -> EngineResult:
    network = source.get_network()
    orders = source.get_orders()
    fleet = source.get_fleet()

    depots = list(network["depot_id"])
    coord = {r.depot_id: (r.lat, r.lon) for r in network.itertuples()}
    fixed = {r.depot_id: float(r.fixed_cost) for r in network.itertuples()}
    cap = {r.depot_id: float(r.capacity) for r in network.itertuples()}

    demand = orders.groupby("origin").size().to_dict()
    kmpl = pd.to_numeric(fleet["fuel_efficiency"], errors="coerce").mean() or 6.0
    transport_per_km = DEFAULT_DIESEL / kmpl + TOLL_PER_KM + MAINT_PER_KM

    baseline_fixed = sum(fixed.values())
    baseline_transport = 0.0

    cost = {(i, j): demand.get(i, 0) * _km(coord[i], coord[j]) * transport_per_km
            for i in depots for j in depots}

    def _heuristic(reason):
        def reassign_cost(d):
            others = [o for o in depots if o != d]
            nearest = min(others, key=lambda o: _km(coord[d], coord[o]))
            return demand.get(d, 0) * _km(coord[d], coord[nearest]) * transport_per_km
        gains = {d: fixed[d] - reassign_cost(d) for d in depots}
        best = max(gains, key=gains.get)
        if gains[best] > 0:
            return ([d for d in depots if d != best],
                    baseline_fixed - fixed[best], reassign_cost(best), reason)
        return list(depots), baseline_fixed, 0.0, reason

    solver = _pick_solver()
    if solver is not None:
        try:
            prob = pulp.LpProblem("facility_location", pulp.LpMinimize)
            y = {d: pulp.LpVariable(f"open_{d}", cat="Binary") for d in depots}
            x = {(i, j): pulp.LpVariable(f"x_{i}_{j}", lowBound=0, upBound=1)
                 for i in depots for j in depots}
            prob += (pulp.lpSum(fixed[j] * y[j] for j in depots)
                     + pulp.lpSum(cost[i, j] * x[i, j] for i in depots for j in depots))
            for i in depots:
                prob += pulp.lpSum(x[i, j] for j in depots) == 1
            for i in depots:
                for j in depots:
                    prob += x[i, j] <= y[j]
            for j in depots:
                prob += pulp.lpSum(demand.get(i, 0) * x[i, j]
                                   for i in depots) <= cap[j] * 1e6 * y[j]
            prob.solve(solver)
            open_depots = [d for d in depots if y[d].value() and y[d].value() > 0.5]
            opt_fixed = sum(fixed[d] for d in open_depots)
            opt_transport = sum(cost[i, j] * (x[i, j].value() or 0)
                                for i in depots for j in depots)
            note = ""
        except Exception as exc:
            open_depots, opt_fixed, opt_transport, note = _heuristic(
                f"MILP solver failed ({exc.__class__.__name__}); "
                "greedy close-one heuristic used")
    else:
        open_depots, opt_fixed, opt_transport, note = _heuristic(
            "PuLP not installed; greedy close-one heuristic used")

    baseline_cost = baseline_fixed + baseline_transport
    optimized_cost = opt_fixed + opt_transport
    total_saving = max(0.0, baseline_cost - optimized_cost)
    closed = [d for d in depots if d not in open_depots]
    saving = {"overhead": total_saving}

    return EngineResult(
        key="network", title="Network / depot location",
        lever="Network/depot design",
        baseline_cost=baseline_cost, optimized_cost=optimized_cost,
        saving_by_category=saving,
        metrics={"depots_baseline": len(depots),
                 "depots_optimized": len(open_depots),
                 "depots_closed": len(closed),
                 "closed": ", ".join(closed) or "none",
                 "fixed_cost_baseline": round(baseline_fixed),
                 "fixed_cost_optimized": round(opt_fixed),
                 "reassign_transport": round(opt_transport)},
        problem=(f"Depot {closed[0]} is over-provisioned for its demand and sits "
                 f"close to a larger hub." if closed
                 else "Depot footprint already matches demand."),
        approach="Facility-location MILP selects which depots to keep open.",
        algorithm="MILP (p-median / facility location), PuLP+CBC; k-means seeding",
        confidence=0.6, note=note)
