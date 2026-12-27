from __future__ import annotations

from datetime import datetime
from typing import Literal, Type

from pydantic import BaseModel, Field, field_validator


REGIONS = ["BLR", "HYD", "MUM", "DEL", "PUN"]
FUEL_TYPES = ["diesel", "petrol", "cng"]
COST_TYPES = ["fuel", "labour", "toll", "detention", "maintenance"]
VEHICLE_TYPES = ["mini_truck", "lcv", "truck_14ft", "truck_22ft", "trailer"]
PRIORITIES = ["low", "standard", "high", "critical"]
SEGMENTS = ["retail", "ecommerce", "industrial", "fmcg", "pharma"]


class Order(BaseModel):
    order_id: str
    customer_id: str
    origin: str
    destination: str
    weight_kg: float = Field(gt=0)
    volume_cbm: float = Field(gt=0)
    ready_time: datetime
    due_time: datetime
    priority: Literal["low", "standard", "high", "critical"] = "standard"

    @field_validator("due_time")
    @classmethod
    def due_after_ready(cls, v, info):
        ready = info.data.get("ready_time")
        if ready and v < ready:
            raise ValueError("due_time must be on/after ready_time")
        return v


class Fleet(BaseModel):
    vehicle_id: str
    type: Literal["mini_truck", "lcv", "truck_14ft", "truck_22ft", "trailer"]
    capacity_kg: float = Field(gt=0)
    capacity_cbm: float = Field(gt=0)
    cost_per_km: float = Field(ge=0)
    fixed_cost: float = Field(ge=0)
    fuel_efficiency: float = Field(gt=0, description="km per litre")
    depot_id: str


class RouteActual(BaseModel):
    route_id: str
    vehicle_id: str
    stop_seq: int = Field(ge=0)
    location: str
    planned_eta: datetime
    actual_eta: datetime
    km: float = Field(ge=0)
    fuel_l: float = Field(ge=0)


class RouteOptimized(RouteActual):
    pass


class Network(BaseModel):
    depot_id: str
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    throughput: float = Field(ge=0)
    fixed_cost: float = Field(ge=0)
    capacity: float = Field(ge=0)


class CostLedger(BaseModel):
    date: datetime
    cost_type: Literal["fuel", "labour", "toll", "detention", "maintenance"]
    amount: float = Field(ge=0)


class FuelPrice(BaseModel):
    date: datetime
    region: str
    fuel_type: Literal["diesel", "petrol", "cng"]
    price_per_l: float = Field(gt=0)


class SlaTat(BaseModel):
    lane: str
    committed_tat_hrs: float = Field(gt=0)
    actual_tat_hrs: float = Field(ge=0)


class Customer(BaseModel):
    customer_id: str
    name: str
    segment: Literal["retail", "ecommerce", "industrial", "fmcg", "pharma"]
    lanes: str = Field(description="comma-separated lanes, e.g. 'BLR-HYD,MUM-PUN'")
    contracted_volume: float = Field(ge=0)


TABLES: dict[str, Type[BaseModel]] = {
    "orders": Order,
    "fleet": Fleet,
    "routes_actual": RouteActual,
    "routes_optimized": RouteOptimized,
    "network": Network,
    "cost_ledger": CostLedger,
    "fuel_prices": FuelPrice,
    "sla_tat": SlaTat,
    "customers": Customer,
}

PRIMARY_KEYS: dict[str, list[str]] = {
    "orders": ["order_id"],
    "fleet": ["vehicle_id"],
    "routes_actual": ["route_id", "stop_seq"],
    "routes_optimized": ["route_id", "stop_seq"],
    "network": ["depot_id"],
    "cost_ledger": ["date", "cost_type"],
    "fuel_prices": ["date", "region", "fuel_type"],
    "sla_tat": ["lane"],
    "customers": ["customer_id"],
}

USER_EDITABLE_TABLES = [
    "orders", "fleet", "routes_actual", "network",
    "cost_ledger", "fuel_prices", "sla_tat", "customers",
]


def model_for(table: str) -> Type[BaseModel]:
    if table not in TABLES:
        raise KeyError(f"Unknown table '{table}'. Known: {list(TABLES)}")
    return TABLES[table]


def columns_for(table: str) -> list[str]:
    return list(model_for(table).model_fields.keys())
