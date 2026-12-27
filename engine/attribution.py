from __future__ import annotations

import copy

import pandas as pd

from engine import registry
from engine.base import COST_CATEGORIES, EngineResult, run_all, run_one
from engine.costing import route_costs, total

EBITDA_NODE = "EBITDA improvement"
OVERHEAD = "overhead"
SANKEY_CATEGORIES = COST_CATEGORIES + [OVERHEAD]


def true_saving_by_category(source) -> dict[str, float]:
    fleet = source.get_fleet()
    fp = source.get_fuel_prices()
    actual = route_costs(source.get_routes_actual(), fleet, fp)
    optimized = route_costs(source.get_routes_optimized(), fleet, fp)
    return {c: max(0.0, actual[c] - optimized[c]) for c in COST_CATEGORIES}


def reconciled_results(source) -> list[EngineResult]:
    registry.ensure_loaded()
    results = [copy.deepcopy(r) for r in run_all(source)]
    true_cat = true_saving_by_category(source)

    unclaimed: dict[str, float] = {}

    for cat in COST_CATEGORIES:
        raw_total = sum(r.saving_by_category.get(cat, 0.0) for r in results)
        if raw_total > 0:
            scale = true_cat[cat] / raw_total
            for r in results:
                if cat in r.saving_by_category:
                    r.saving_by_category[cat] *= scale
        elif true_cat[cat] > 0:
            unclaimed[cat] = true_cat[cat]

    if unclaimed:
        total_unclaimed = sum(unclaimed.values())
        results.append(EngineResult(
            key="_unclaimed",
            title="Unattributed saving",
            lever="Other / unattributed",
            baseline_cost=total_unclaimed,
            optimized_cost=0.0,
            saving_by_category=unclaimed,
            confidence=1.0,
            note="Reconciled delta not yet attributed to a specific lever.",
        ))

    for r in results:
        sav = sum(r.saving_by_category.values())
        r.baseline_cost = max(r.baseline_cost, sav)
        r.optimized_cost = r.baseline_cost - sav
    return results


def summary(source) -> dict:
    registry.ensure_loaded()
    fleet = source.get_fleet()
    fp = source.get_fuel_prices()
    actual = route_costs(source.get_routes_actual(), fleet, fp)
    optimized = route_costs(source.get_routes_optimized(), fleet, fp)

    net = run_one("network", source)
    fixed_base = net.baseline_cost
    fixed_opt = net.optimized_cost
    overhead_saving = net.saving

    base_total = total(actual) + fixed_base
    opt_total = total(optimized) + fixed_opt
    saving = base_total - opt_total

    cats = {c: actual[c] - optimized[c] for c in COST_CATEGORIES}
    cats[OVERHEAD] = overhead_saving

    orders = source.get_orders()
    n_orders = len(orders)
    dates = pd.to_datetime(orders["ready_time"], errors="coerce")
    span_days = max(1, (dates.max() - dates.min()).days) if len(dates) else 120

    return {
        "baseline_cost": base_total,
        "optimized_cost": opt_total,
        "total_saving": saving,
        "saving_pct": round(100 * saving / base_total, 1) if base_total else 0,
        "saving_by_category": cats,
        "overhead_saving": overhead_saving,
        "cost_to_serve_base": round(base_total / n_orders, 1) if n_orders else 0,
        "cost_to_serve_opt": round(opt_total / n_orders, 1) if n_orders else 0,
        "n_orders": n_orders,
        "period_days": span_days,
        "annualized_saving": round(saving * 365.0 / span_days, 0),
    }


def component_table(source) -> pd.DataFrame:
    results = reconciled_results(source)
    total_uplift = sum(r.saving for r in results) or 1.0
    rows = []
    for r in results:
        rows.append({
            "lever": r.lever,
            "use_case": r.title,
            "baseline_cost": round(r.baseline_cost),
            "optimized_cost": round(r.optimized_cost),
            "saving_₹": round(r.saving),
            "% of uplift": round(100 * r.saving / total_uplift, 1),
            "confidence": r.confidence,
        })
    df = pd.DataFrame(rows).sort_values("saving_₹", ascending=False)
    return df.reset_index(drop=True)


def sankey_data(source, fuel_uplift_pct: float = 0.0) -> dict:
    results = reconciled_results(source)
    levers = [r.lever for r in results]
    present = {c for r in results for c, v in r.saving_by_category.items() if v > 0}
    cats = [c for c in SANKEY_CATEGORIES if c in present]

    nodes = levers + cats + [EBITDA_NODE]
    idx = {n: i for i, n in enumerate(nodes)}
    src, tgt, val, link_lbl = [], [], [], []

    cat_totals = {c: 0.0 for c in cats}
    for r in results:
        for cat, amt in r.saving_by_category.items():
            if amt <= 0 or cat not in idx:
                continue
            scaled = amt * (1 + fuel_uplift_pct / 100.0) if cat == "fuel" else amt
            src.append(idx[r.lever]); tgt.append(idx[cat]); val.append(scaled)
            link_lbl.append(f"{r.lever} → {cat}: ₹{scaled:,.0f}")
            cat_totals[cat] += scaled

    for cat in cats:
        if cat_totals[cat] <= 0:
            continue
        src.append(idx[cat]); tgt.append(idx[EBITDA_NODE]); val.append(cat_totals[cat])
        link_lbl.append(f"{cat} → EBITDA: ₹{cat_totals[cat]:,.0f}")

    return {"nodes": nodes, "source": src, "target": tgt,
            "value": val, "link_label": link_lbl,
            "categories": cats, "n_levers": len(levers), "n_cats": len(cats),
            "ebitda_total": sum(cat_totals.values())}
