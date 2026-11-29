"""PJM time conventions.

PJM runs on Eastern Prevailing Time. Operating days have 24 hours except the DST change days,
which have 23 (spring) or 25 (autumn). Every function here works in wall-clock terms where the
market does (bid close, results posting) and in absolute terms where physics does (hour grid).
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

import pandas as pd

from pjm_desk.config import DA_CLOSE, TZ


def parse_day(day: str | date | datetime | pd.Timestamp) -> date:
    if isinstance(day, pd.Timestamp):
        return day.date()
    if isinstance(day, datetime):
        return day.date()
    if isinstance(day, date):
        return day
    return pd.Timestamp(day).date()


def wall_time(day: date, hh: int, mm: int = 0) -> pd.Timestamp:
    """A wall-clock time on a given day, localized to Eastern Prevailing Time."""
    return pd.Timestamp(datetime.combine(day, time(hh, mm))).tz_localize(TZ)


def day_bounds(day: date) -> tuple[pd.Timestamp, pd.Timestamp]:
    """[start, end) of the operating day in absolute time."""
    start = wall_time(day, 0, 0)
    end = wall_time(day + timedelta(days=1), 0, 0)
    return start, end


def operating_day_hours(day: str | date) -> pd.DatetimeIndex:
    """Hour-beginning timestamps of an operating day: 23, 24 or 25 of them."""
    d = parse_day(day)
    start, end = day_bounds(d)
    grid = pd.date_range(start.tz_convert("UTC"), end.tz_convert("UTC"), freq="h", inclusive="left")
    return grid.tz_convert(TZ)


def hour_index(ts: pd.Timestamp) -> int:
    """1-based position of an hour inside its operating day (1..25). Robust to DST."""
    local = ts.tz_convert(TZ)
    start, _ = day_bounds(local.date())
    return int((local - start) / pd.Timedelta(hours=1)) + 1


def operating_day_of(ts: pd.Timestamp) -> date:
    return ts.tz_convert(TZ).date()


def da_close(day: str | date) -> pd.Timestamp:
    """PJM day-ahead bid close for an operating day: 10:30 ET on the day before."""
    d = parse_day(day)
    return wall_time(d - timedelta(days=1), *DA_CLOSE)


def da_results(day: str | date, local_time: tuple[int, int] = (13, 30)) -> pd.Timestamp:
    """Earliest time we assume day-ahead results for an operating day are public."""
    d = parse_day(day)
    return wall_time(d - timedelta(days=1), *local_time)


def shift_wall_series(ts: pd.Series, days: int, hh: int, mm: int) -> pd.Series:
    """Vectorized: for each timestamp, the wall time hh:mm on (its operating day + days).

    Arithmetic is done on naive wall clocks so DST days behave like the market does.
    """
    local = ts.dt.tz_convert(TZ)
    wall_days = local.dt.tz_localize(None).dt.normalize()
    shifted = wall_days + pd.Timedelta(days=days) + pd.Timedelta(hours=hh, minutes=mm)
    return shifted.dt.tz_localize(TZ)
