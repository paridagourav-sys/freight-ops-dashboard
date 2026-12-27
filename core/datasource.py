from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd

from core import db
from core.schemas import TABLES, columns_for

GENERATED_DIR = Path(__file__).resolve().parent.parent / "data" / "generated"


class DataSource(ABC):
    name: str = "abstract"

    @abstractmethod
    def get_table(self, table: str) -> pd.DataFrame: ...

    def get_orders(self) -> pd.DataFrame: return self.get_table("orders")
    def get_fleet(self) -> pd.DataFrame: return self.get_table("fleet")
    def get_routes_actual(self) -> pd.DataFrame: return self.get_table("routes_actual")
    def get_routes_optimized(self) -> pd.DataFrame: return self.get_table("routes_optimized")
    def get_network(self) -> pd.DataFrame: return self.get_table("network")
    def get_cost_ledger(self) -> pd.DataFrame: return self.get_table("cost_ledger")
    def get_fuel_prices(self) -> pd.DataFrame: return self.get_table("fuel_prices")
    def get_sla_tat(self) -> pd.DataFrame: return self.get_table("sla_tat")
    def get_customers(self) -> pd.DataFrame: return self.get_table("customers")

    def health(self) -> pd.DataFrame:
        rows = []
        for table in TABLES:
            df = self.get_table(table)
            null_pct = (
                round(100 * df.isna().mean().mean(), 1) if len(df) else 0.0
            )
            rows.append({
                "table": table,
                "rows": len(df),
                "columns": len(columns_for(table)),
                "null_%": null_pct,
                "schema_ok": list(df.columns) == columns_for(table) or df.empty,
            })
        return pd.DataFrame(rows)


class DummySource(DataSource):
    name = "Dummy (seeded)"

    def get_table(self, table: str) -> pd.DataFrame:
        path = GENERATED_DIR / f"{table}.parquet"
        if not path.exists():
            return pd.DataFrame(columns=columns_for(table))
        return pd.read_parquet(path)


class UserDBSource(DataSource):
    name = "User DB (operator input)"

    def get_table(self, table: str) -> pd.DataFrame:
        if table == "routes_optimized":
            df = db.read_table(table)
            return df if len(df) else DummySource().get_table(table)
        return db.read_table(table)


class ERPSource(DataSource):
    name = "ERP (SAP/Oracle/TMS)"

    def __init__(self, config: dict | None = None):
        self.config = config or {}
        self.last_sync: str | None = None

    def get_table(self, table: str) -> pd.DataFrame:
        return DummySource().get_table(table)

    def sync_now(self) -> str:
        from datetime import datetime, timezone
        self.last_sync = datetime.now(timezone.utc).isoformat(timespec="seconds")
        return self.last_sync


SOURCES = {
    "dummy": DummySource,
    "user": UserDBSource,
    "erp": ERPSource,
}


def get_source(kind: str = "dummy", **kwargs) -> DataSource:
    cls = SOURCES.get(kind, DummySource)
    return cls(**kwargs) if kind == "erp" else cls()
