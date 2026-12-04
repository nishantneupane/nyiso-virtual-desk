"""DuckDB-backed store with idempotent upserts.

One file, one schema, every write goes through `upsert`, which replaces rows on the table's
primary key. Re-running an ingestion is therefore always safe.
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from nyiso_desk import schema


class Store:
    def __init__(self, path: str | Path = ":memory:") -> None:
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.con = duckdb.connect(str(path))
        self.con.execute("SET TimeZone = 'UTC'")
        self.init_schema()

    # -- schema -------------------------------------------------------------------------
    def init_schema(self) -> None:
        for name, ddl in schema.TABLES.items():
            self.con.execute(f"CREATE TABLE IF NOT EXISTS {name} ({ddl})")

    def tables(self) -> list[str]:
        return [r[0] for r in self.con.execute("SHOW TABLES").fetchall()]

    # -- io -----------------------------------------------------------------------------
    def query(self, sql: str, params: list | tuple | None = None) -> pd.DataFrame:
        return self.con.execute(sql, params or []).df()

    def scalar(self, sql: str, params: list | tuple | None = None):
        # fetchall() drains the result; a dangling fetchone() leaves the connection busy.
        rows = self.con.execute(sql, params or []).fetchall()
        return None if not rows else rows[0][0]

    def upsert(self, table: str, df: pd.DataFrame) -> int:
        """Insert rows, replacing any that share the table's primary key. Returns rows written."""
        if table not in schema.TABLES:
            raise KeyError(f"unknown table {table}")
        if df is None or df.empty:
            return 0
        cols = schema.columns_of(table)
        missing = [c for c in cols if c not in df.columns]
        if missing:
            raise ValueError(f"{table}: incoming frame lacks columns {missing}")
        frame = df[cols].copy()
        for c in frame.columns:
            if isinstance(frame[c].dtype, pd.DatetimeTZDtype):
                frame[c] = frame[c].dt.tz_convert("UTC")
        # Drop in-batch duplicates on the key so INSERT OR REPLACE sees one row per key.
        frame = frame.drop_duplicates(subset=schema.primary_key_of(table), keep="last")
        self.con.register("_incoming", frame)
        try:
            collist = ", ".join(cols)
            self.con.execute(
                f"INSERT OR REPLACE INTO {table} ({collist}) SELECT {collist} FROM _incoming"
            )
        finally:
            self.con.unregister("_incoming")
        return len(frame)

    def count_where(self, table: str, where: str, params: list | tuple | None = None) -> int:
        return int(self.scalar(f"SELECT count(*) FROM {table} WHERE {where}", params) or 0)

    def max_where(self, table: str, column: str, where: str, params: list | tuple | None = None):
        return self.scalar(f"SELECT max({column}) FROM {table} WHERE {where}", params)

    def coverage(self) -> pd.DataFrame:
        """Row counts and time span per table, for a quick look at what has been ingested."""
        rows = []
        for t in schema.TABLES:
            cols = schema.columns_of(t)
            tcol = "interval_start" if "interval_start" in cols else "trade_date"
            r = self.con.execute(
                f"SELECT count(*), min({tcol}), max({tcol}) FROM {t}"
            ).fetchone() or (0, None, None)
            rows.append({"table": t, "rows": r[0], "first": r[1], "last": r[2]})
        return pd.DataFrame(rows)

    def close(self) -> None:
        self.con.close()
