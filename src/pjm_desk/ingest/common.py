"""Shared ingestion helpers: column normalization, month chunking, raw archiving."""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

import pandas as pd


def snake(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(name).strip().lower()).strip("_")


def normalize(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out.columns = [snake(c) for c in out.columns]
    return out


def pick(df: pd.DataFrame, *candidates: str, required: bool = True) -> str | None:
    for c in candidates:
        if c in df.columns:
            return c
    if required:
        raise KeyError(f"none of {candidates} in columns {list(df.columns)}")
    return None


def month_chunks(start: str | date, end: str | date) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """[start, end) split at month boundaries; both ends are dates (midnight, tz-naive)."""
    s = pd.Timestamp(start).normalize()
    e = pd.Timestamp(end).normalize()
    chunks = []
    cur = s
    while cur < e:
        nxt = min((cur + pd.offsets.MonthBegin(1)).normalize(), e)
        chunks.append((cur, nxt))
        cur = nxt
    return chunks


def archive_raw(raw_dir: Path, feed: str, df: pd.DataFrame, label: str) -> Path | None:
    """Write the untouched pull to Parquet so nothing is ever re-fetched to re-derive a table."""
    if df is None or df.empty:
        return None
    folder = raw_dir / feed
    folder.mkdir(parents=True, exist_ok=True)
    stamp = pd.Timestamp.utcnow().strftime("%Y%m%dT%H%M%SZ")
    path = folder / f"{label}_pulled_{stamp}.parquet"
    df.to_parquet(path, index=False)
    return path


def to_utc(series: pd.Series) -> pd.Series:
    s = (
        pd.to_datetime(series, utc=True, format="ISO8601")
        if series.dtype == object
        else pd.to_datetime(series, utc=True)
    )
    return s
