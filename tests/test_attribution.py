import math

from engine.attribution import reconciled_results, true_saving_by_category
from engine.base import COST_CATEGORIES


def test_levers_reconcile_to_true_delta_per_category(source):
    true_cat = true_saving_by_category(source)
    results = reconciled_results(source)

    for cat in COST_CATEGORIES:
        lever_sum = sum(r.saving_by_category.get(cat, 0.0) for r in results)
        assert math.isclose(lever_sum, true_cat[cat], rel_tol=1e-6, abs_tol=0.01), (
            f"{cat}: levers sum to ₹{lever_sum:,.2f} "
            f"but true ledger delta is ₹{true_cat[cat]:,.2f}"
        )


def test_total_route_saving_reconciles(source):
    true_total = sum(true_saving_by_category(source).values())
    lever_total = sum(
        r.saving_by_category.get(cat, 0.0)
        for r in reconciled_results(source)
        for cat in COST_CATEGORIES
    )
    assert math.isclose(lever_total, true_total, rel_tol=1e-6, abs_tol=0.01)


def test_every_result_internally_consistent(source):
    for r in reconciled_results(source):
        assert r.optimized_cost <= r.baseline_cost, r.key
        cat_sum = sum(r.saving_by_category.values())
        delta = r.baseline_cost - r.optimized_cost
        assert math.isclose(delta, cat_sum, rel_tol=1e-6, abs_tol=0.01), (
            f"{r.key}: cost delta ₹{delta:,.2f} != category sum ₹{cat_sum:,.2f}"
        )
        assert math.isclose(r.saving, cat_sum, abs_tol=0.5), (
            f"{r.key}: rupee-rounded saving ₹{r.saving:,.0f} "
            f"drifts from category sum ₹{cat_sum:,.2f}"
        )


def test_backhaul_saves_nothing_without_return_lanes():
    """A one-way network has no return loads, so no empty km can be removed."""
    import pandas as pd

    from engine import backhaul

    class OneWay:
        def get_orders(self):
            return pd.DataFrame({"origin": ["A"], "destination": ["B"]})

        def get_network(self):
            return pd.DataFrame({"depot_id": ["A", "B"], "lat": [20.0, 21.0], "lon": [85.0, 85.0]})

        def get_fleet(self):
            return pd.DataFrame({"fuel_efficiency": [4.0]})

        def get_routes_optimized(self):
            return pd.DataFrame({"km": [100.0]})

    result = backhaul.run(OneWay())
    assert result.metrics["trips_matched"] == 0
    assert result.baseline_cost == result.optimized_cost > 0
