from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd
from pydantic import ValidationError

from core.schemas import columns_for, model_for


@dataclass
class ValidationReport:
    table: str
    valid_rows: pd.DataFrame
    errors: list[dict] = field(default_factory=list)

    @property
    def n_valid(self) -> int:
        return len(self.valid_rows)

    @property
    def n_errors(self) -> int:
        return len({e["row"] for e in self.errors})

    @property
    def ok(self) -> bool:
        return len(self.errors) == 0


def validate_frame(table: str, df: pd.DataFrame) -> ValidationReport:
    model = model_for(table)
    expected = columns_for(table)

    missing = [c for c in expected if c not in df.columns]
    if missing:
        return ValidationReport(
            table=table,
            valid_rows=pd.DataFrame(columns=expected),
            errors=[{"row": -1, "column": ",".join(missing),
                     "message": f"missing columns: {missing}"}],
        )

    clean, errors = [], []
    for idx, raw in df[expected].iterrows():
        try:
            obj = model(**raw.to_dict())
            clean.append(obj.model_dump())
        except ValidationError as exc:
            for err in exc.errors():
                errors.append({
                    "row": int(idx) if isinstance(idx, (int, float)) else idx,
                    "column": ".".join(str(p) for p in err["loc"]),
                    "message": err["msg"],
                })

    valid_df = pd.DataFrame(clean, columns=expected) if clean else \
        pd.DataFrame(columns=expected)
    return ValidationReport(table=table, valid_rows=valid_df, errors=errors)
