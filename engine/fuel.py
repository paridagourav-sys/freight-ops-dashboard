from __future__ import annotations

import pandas as pd

from engine.base import EngineResult, register


@register("fuel", title="Fuel optimization", lever="Fuel optimization", order=12)
def run(source) -> EngineResult:
    ra = source.get_routes_actual()
    ro = source.get_routes_optimized()
    fuel_prices = source.get_fuel_prices()

    fp = fuel_prices.copy()
    fp["date"] = pd.to_datetime(fp["date"], errors="coerce").dt.date
    diesel = fp[fp["fuel_type"] == "diesel"]
    px = pd.to_numeric(diesel["price_per_l"], errors="coerce").dropna()

    avg_px = float(px.mean()) if len(px) else 92.0
    p25_px = float(px.quantile(0.25)) if len(px) else avg_px
    p75_px = float(px.quantile(0.75)) if len(px) else avg_px
    price_spread = avg_px - p25_px

    fuel_a = pd.to_numeric(ra["fuel_l"], errors="coerce").sum()
    fuel_o = pd.to_numeric(ro["fuel_l"], errors="coerce").sum()
    litres_saved = max(0.0, fuel_a - fuel_o)

    baseline_cost = fuel_a * avg_px

    routing_saving = litres_saved * avg_px
    price_benefit_per_l = 0.50 * price_spread
    pricing_saving = fuel_o * price_benefit_per_l
    optimized_cost = max(0.0, baseline_cost - routing_saving - pricing_saving)
    total_saving = max(0.0, baseline_cost - optimized_cost)

    return EngineResult(
        key="fuel", title="Fuel optimization", lever="Fuel optimization",
        baseline_cost=baseline_cost, optimized_cost=optimized_cost,
        saving_by_category={"fuel": total_saving},
        metrics={
            "fuel_l_baseline": round(fuel_a),
            "fuel_l_optimized": round(fuel_o),
            "litres_saved": round(litres_saved),
            "avg_price_per_l": round(avg_px, 2),
            "p25_price_per_l": round(p25_px, 2),
            "price_spread_per_l": round(price_spread, 2),
            "routing_saving_₹": round(routing_saving),
            "pricing_saving_₹": round(pricing_saving),
        },
        problem=(
            "Two fuel-cost drivers: excess litres from suboptimal routes, and "
            f"buying at the avg price (₹{avg_px:.2f}/l) when cheaper windows "
            f"(₹{p25_px:.2f}/l) are available on the same corridors."
        ),
        approach=(
            "Route shortening cuts litres; schedule-aware refuelling times "
            "purchase ~50% of the p25–avg spread (₹{:.2f}/l benefit).".format(
                price_benefit_per_l)
        ),
        algorithm="Routing optimisation + price-aware refuel scheduling",
        confidence=0.80,
    )
