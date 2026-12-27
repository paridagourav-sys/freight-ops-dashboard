from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from core.schemas import PRIMARY_KEYS, TABLES, columns_for

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "user_store.sqlite"


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn


def init_db() -> None:
    with _connect() as conn:
        for table in TABLES:
            cols = columns_for(table)
            col_defs = ", ".join(f'"{c}" TEXT' for c in cols)
            pk = ", ".join(f'"{c}"' for c in PRIMARY_KEYS[table])
            conn.execute(
                f'CREATE TABLE IF NOT EXISTS "{table}" '
                f"({col_defs}, PRIMARY KEY ({pk}));"
            )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS audit_log ("
            "ts TEXT, actor TEXT, role TEXT, source TEXT, "
            "table_name TEXT, n_rows INTEGER, detail TEXT);"
        )
        conn.commit()


def upsert_rows(
    table: str,
    df: pd.DataFrame,
    *,
    actor: str = "demo_user",
    role: str = "Operator",
    source: str = "manual_form",
) -> int:
    if table not in TABLES:
        raise KeyError(f"Unknown table '{table}'")
    init_db()
    cols = columns_for(table)
    df = df[cols].astype(str)
    placeholders = ", ".join("?" for _ in cols)
    col_list = ", ".join(f'"{c}"' for c in cols)

    with _connect() as conn:
        conn.executemany(
            f'INSERT OR REPLACE INTO "{table}" ({col_list}) VALUES ({placeholders});',
            df.itertuples(index=False, name=None),
        )
        conn.execute(
            "INSERT INTO audit_log VALUES (?,?,?,?,?,?,?);",
            (
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
                actor, role, source, table, len(df),
                json.dumps({"columns": cols}),
            ),
        )
        conn.commit()
    return len(df)


def replace_table(
    table: str,
    df: pd.DataFrame,
    *,
    actor: str = "engine",
    role: str = "Admin",
    source: str = "engine_reopt",
) -> int:
    if table not in TABLES:
        raise KeyError(f"Unknown table '{table}'")
    init_db()
    with _connect() as conn:
        conn.execute(f'DELETE FROM "{table}";')
        conn.commit()
    return upsert_rows(table, df, actor=actor, role=role, source=source)


def read_table(table: str) -> pd.DataFrame:
    init_db()
    cols = columns_for(table)
    with _connect() as conn:
        try:
            df = pd.read_sql_query(f'SELECT * FROM "{table}";', conn)
        except Exception:
            df = pd.DataFrame(columns=cols)
    return df if not df.empty else pd.DataFrame(columns=cols)


def read_audit_log(limit: int = 200) -> pd.DataFrame:
    init_db()
    with _connect() as conn:
        return pd.read_sql_query(
            "SELECT * FROM audit_log ORDER BY ts DESC LIMIT ?;", conn, params=(limit,)
        )


def table_counts() -> dict[str, int]:
    init_db()
    out = {}
    with _connect() as conn:
        for table in TABLES:
            cur = conn.execute(f'SELECT COUNT(*) FROM "{table}";')
            out[table] = cur.fetchone()[0]
    return out
