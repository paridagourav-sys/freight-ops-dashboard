from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import pandas as pd

COST_CATEGORIES = ["fuel", "toll", "labour", "detention", "maintenance"]


@dataclass
class EngineResult:
    key: str
    title: str
    lever: str
    baseline_cost: float
    optimized_cost: float
    saving_by_category: dict[str, float] = field(default_factory=dict)
    metrics: dict[str, float] = field(default_factory=dict)
    detail: pd.DataFrame | None = None
    problem: str = ""
    approach: str = ""
    algorithm: str = ""
    confidence: float = 0.8
    note: str = ""

    @property
    def saving(self) -> float:
        return round(self.baseline_cost - self.optimized_cost, 0)

    @property
    def saving_pct(self) -> float:
        if not self.baseline_cost:
            return 0.0
        return round(100 * self.saving / self.baseline_cost, 1)


_REGISTRY: dict[str, dict] = {}


def register(key: str, *, title: str, lever: str, order: int = 100):
    def deco(fn: Callable):
        _REGISTRY[key] = {"key": key, "title": title, "lever": lever,
                          "order": order, "run": fn}
        return fn
    return deco


def registered() -> list[dict]:
    return sorted(_REGISTRY.values(), key=lambda r: r["order"])


def run_one(key: str, source) -> EngineResult:
    return _REGISTRY[key]["run"](source)


def run_all(source) -> list[EngineResult]:
    out = []
    for meta in registered():
        try:
            out.append(meta["run"](source))
        except Exception as exc:
            out.append(EngineResult(
                key=meta["key"], title=meta["title"], lever=meta["lever"],
                baseline_cost=0.0, optimized_cost=0.0,
                note=f"error: {exc}", confidence=0.0))
    return out
