from __future__ import annotations

import pandas as pd

from engine.base import COST_CATEGORIES

TOLL_PER_KM = 2.2
LABOUR_PER_KM = 4.0
LABOUR_FIXED_PER_ROUTE = 250.0
DETENTION_PER_HR = 180.0
MAINT_PER_KM = 1.5
DEFAULT_DIESEL = 92.0


def _diesel_by_date(fuel_prices: pd.DataFrame) -> pd.Series:
    if fuel_prices is None or fuel_prices.empty:
        return pd.Series(dtype=float)
    fp = fuel_prices.copy()
    fp["date"] = pd.to_datetime(fp["date"]).dt.date
    diesel = fp[fp["fuel_type"] == "diesel"]
    return diesel.groupby("date")["price_per_l"].mean()


def route_costs(routes: pd.DataFrame, fleet: pd.DataFrame,
                fuel_prices: pd.DataFrame) -> dict[str, float]:
    if routes is None or routes.empty:
        return {c: 0.0 for c in COST_CATEGORIES}

    r = routes.copy()
    for col in ("km", "fuel_l"):
        r[col] = pd.to_numeric(r[col], errors="coerce").fillna(0.0)
    r["planned_eta"] = pd.to_datetime(r["planned_eta"], errors="coerce")
    r["actual_eta"] = pd.to_datetime(r["actual_eta"], errors="coerce")
    r["date"] = r["planned_eta"].dt.date

    diesel = _diesel_by_date(fuel_prices)
    r["px"] = r["date"].map(diesel).fillna(DEFAULT_DIESEL)
    r["dwell_h"] = ((r["actual_eta"] - r["planned_eta"]).dt.total_seconds() / 3600
                    ).clip(lower=0).fillna(0)

    n_routes = r["route_id"].nunique() if "route_id" in r else len(r)
    fuel = float((r["fuel_l"] * r["px"]).sum())
    toll = float((r["km"] * TOLL_PER_KM).sum())
    labour = float((r["km"] * LABOUR_PER_KM).sum() + LABOUR_FIXED_PER_ROUTE * n_routes)
    detention = float((r["dwell_h"] * DETENTION_PER_HR).sum())
    maintenance = float((r["km"] * MAINT_PER_KM).sum())
    return {"fuel": fuel, "toll": toll, "labour": labour,
            "detention": detention, "maintenance": maintenance}


def total(costs: dict[str, float]) -> float:
    return float(sum(costs.values()))
