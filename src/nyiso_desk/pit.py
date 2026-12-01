"""Point-in-time information sets.

`build_information_set(store, operating_day)` returns everything the desk is allowed to know
about an operating day at the moment it must submit bids: 10:30 ET on the day before. Every
feature row carries the publish_time that justified its inclusion, and `audit()` refuses the
set if any row is later than the cutoff. Outcomes (DA LMP, RT LMP) are returned separately
and are never features.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

import pandas as pd

from nyiso_desk import clock
from nyiso_desk.config import TZ
from nyiso_desk.store import Store

FEATURE_COLUMNS = ["interval_start", "node_id", "feature", "value", "publish_time"]


class LeakageError(RuntimeError):
    """A feature row would not have been public at the decision time."""


@dataclass
class InformationSet:
    operating_day: date
    cutoff: pd.Timestamp
    hours: pd.DatetimeIndex
    features: pd.DataFrame
    outcomes: pd.DataFrame

    def audit(self) -> None:
        f = self.features
        if f.empty:
            return
        if f["publish_time"].isna().any():
            bad = f[f["publish_time"].isna()]["feature"].unique().tolist()
            raise LeakageError(f"features without publish_time: {bad}")
        late = f[f["publish_time"] > self.cutoff]
        if not late.empty:
            detail = late.groupby("feature")["publish_time"].max().to_dict()
            raise LeakageError(
                f"{len(late)} feature rows published after cutoff {self.cutoff}: {detail}"
            )
        outside = ~f["interval_start"].isin(self.hours)
        if outside.any():
            raise LeakageError("feature rows not aligned to the operating day's hour grid")

    def wide(self) -> pd.DataFrame:
        """Hour grid x features. Node-level features are suffixed with the node id."""
        f = self.features.copy()
        name = f["feature"].where(
            f["node_id"].isna(), f["feature"] + "@" + f["node_id"].astype("Int64").astype(str)
        )
        f["col"] = name
        wide = f.pivot_table(index="interval_start", columns="col", values="value", aggfunc="last")
        return wide.reindex(self.hours)


def _empty_features() -> pd.DataFrame:
    return pd.DataFrame(columns=FEATURE_COLUMNS)


def _as_features(
    df: pd.DataFrame, feature_col: str, value_col: str, node_col: str | None = None
) -> pd.DataFrame:
    if df.empty:
        return _empty_features()
    out = pd.DataFrame(
        {
            "interval_start": pd.to_datetime(df["interval_start"], utc=True).dt.tz_convert(TZ),
            "node_id": df[node_col].astype("Int64")
            if node_col
            else pd.array([pd.NA] * len(df), dtype="Int64"),
            "feature": df[feature_col].astype(str),
            "value": pd.to_numeric(df[value_col], errors="coerce"),
            "publish_time": pd.to_datetime(df["publish_time"], utc=True).dt.tz_convert(TZ),
        }
    )
    return out[FEATURE_COLUMNS]


def _broadcast(
    hours: pd.DatetimeIndex, rows: list[tuple[str, float, pd.Timestamp]]
) -> pd.DataFrame:
    """Day-level facts (outages, gas) repeated on every hour of the grid."""
    if not rows:
        return _empty_features()
    frames = []
    for feature, value, publish_time in rows:
        frames.append(
            pd.DataFrame(
                {
                    "interval_start": hours,
                    "node_id": pd.array([pd.NA] * len(hours), dtype="Int64"),
                    "feature": feature,
                    "value": float(value) if value is not None else float("nan"),
                    "publish_time": publish_time,
                }
            )
        )
    return pd.concat(frames, ignore_index=True)[FEATURE_COLUMNS]


def build_information_set(
    store: Store,
    operating_day: str | date,
    cutoff: pd.Timestamp | None = None,
    node_ids: list[int] | None = None,
) -> InformationSet:
    day = clock.parse_day(operating_day)
    cutoff = cutoff or clock.da_close(day)
    hours = clock.operating_day_hours(day)
    start, end = clock.day_bounds(day)
    p_start, p_end, p_cut = start.tz_convert("UTC"), end.tz_convert("UTC"), cutoff.tz_convert("UTC")
    node_filter = ""
    params_nodes: list = []
    if node_ids:
        node_filter = f" AND node_id IN ({', '.join('?' for _ in node_ids)})"
        params_nodes = list(node_ids)

    parts: list[pd.DataFrame] = []

    # Latest load-forecast vintage per hour and area that existed before the cutoff.
    lf = store.query(
        """
        SELECT interval_start, 'load_fcst_' || area AS feature, load_mw AS value, publish_time
        FROM load_forecast
        WHERE interval_start >= ? AND interval_start < ? AND publish_time <= ?
        QUALIFY row_number() OVER (PARTITION BY interval_start, area ORDER BY publish_time DESC) = 1
        """,
        [p_start, p_end, p_cut],
    )
    parts.append(_as_features(lf, "feature", "value"))

    # Latest wind / solar forecast vintage.
    rf = store.query(
        """
        SELECT interval_start, kind || '_fcst_mw' AS feature, forecast_mw AS value, publish_time
        FROM renewable_forecast
        WHERE interval_start >= ? AND interval_start < ? AND publish_time <= ?
        QUALIFY row_number() OVER (PARTITION BY interval_start, kind ORDER BY publish_time DESC) = 1
        """,
        [p_start, p_end, p_cut],
    )
    parts.append(_as_features(rf, "feature", "value"))

    # Latest archived weather forecast vintage per station and variable.
    wf = store.query(
        """
        SELECT interval_start, 'wx_' || station || '_' || variable AS feature, value, publish_time
        FROM weather_forecast
        WHERE interval_start >= ? AND interval_start < ? AND publish_time <= ?
        QUALIFY row_number() OVER (PARTITION BY interval_start, station, variable ORDER BY publish_time DESC) = 1
        """,
        [p_start, p_end, p_cut],
    )
    parts.append(_as_features(wf, "feature", "value"))

    # Day-level: generation outages for the operating day (latest vintage before cutoff).
    go = store.query(
        """
        SELECT region, total_mw, forced_mw, publish_time
        FROM gen_outages
        WHERE interval_start >= ? AND interval_start < ? AND publish_time <= ?
        QUALIFY row_number() OVER (PARTITION BY region ORDER BY publish_time DESC) = 1
        """,
        [p_start, p_end, p_cut],
    )
    day_rows: list[tuple[str, float, pd.Timestamp]] = []
    for r in go.itertuples(index=False):
        pt = pd.Timestamp(r.publish_time).tz_convert(TZ)
        day_rows.append((f"outage_total_mw_{r.region}", r.total_mw, pt))
        day_rows.append((f"outage_forced_mw_{r.region}", r.forced_mw, pt))

    # Day-level: latest gas print that was public before the cutoff.
    gas = store.query(
        """
        SELECT series, price, publish_time
        FROM gas_daily
        WHERE publish_time <= ?
        QUALIFY row_number() OVER (PARTITION BY series ORDER BY trade_date DESC) = 1
        """,
        [p_cut],
    )
    for r in gas.itertuples(index=False):
        day_rows.append((f"gas_{r.series}", r.price, pd.Timestamp(r.publish_time).tz_convert(TZ)))
    parts.append(_broadcast(hours, day_rows))

    # Node-level context: yesterday's DA LMP (posted 13:30 two days before D) and the RT LMP
    # from two days before D, aligned by hour index so DST days line up.
    for lag_days, table, feature in (
        (1, "lmp_da_hourly", "da_lmp_lag1"),
        (2, "lmp_rt_hourly", "rt_lmp_lag2"),
    ):
        lag_day = day - timedelta(days=lag_days)
        ls, le = clock.day_bounds(lag_day)
        lagged = store.query(
            f"""
            SELECT interval_start, node_id, lmp, publish_time FROM {table}
            WHERE interval_start >= ? AND interval_start < ? AND publish_time <= ? {node_filter}
            """,
            [ls.tz_convert("UTC"), le.tz_convert("UTC"), p_cut, *params_nodes],
        )
        if lagged.empty:
            continue
        lagged["interval_start"] = pd.to_datetime(lagged["interval_start"], utc=True).dt.tz_convert(
            TZ
        )
        idx = lagged["interval_start"].map(clock.hour_index)
        keep = idx <= len(hours)
        lagged = lagged[keep].copy()
        lagged["interval_start"] = hours[idx[keep].to_numpy() - 1]
        lagged["feature"] = feature
        parts.append(_as_features(lagged, "feature", "lmp", node_col="node_id"))

    features = (
        pd.concat([p for p in parts if not p.empty], ignore_index=True)
        if any(not p.empty for p in parts)
        else _empty_features()
    )
    outcomes = _outcomes(store, p_start, p_end, node_filter, params_nodes, hours)
    return InformationSet(
        operating_day=day, cutoff=cutoff, hours=hours, features=features, outcomes=outcomes
    )


def _outcomes(
    store: Store, p_start, p_end, node_filter: str, params_nodes: list, hours: pd.DatetimeIndex
) -> pd.DataFrame:
    da = store.query(
        f"SELECT interval_start, node_id, lmp AS da_lmp FROM lmp_da_hourly WHERE interval_start >= ? AND interval_start < ? {node_filter}",
        [p_start, p_end, *params_nodes],
    )
    rt5 = store.query(
        f"""
        SELECT time_bucket(INTERVAL '1 hour', interval_start) AS interval_start, node_id,
               avg(lmp) AS rt_lmp, count(*) AS n_rt_intervals
        FROM lmp_rt_5min WHERE interval_start >= ? AND interval_start < ? {node_filter}
        GROUP BY 1, 2
        """,
        [p_start, p_end, *params_nodes],
    )
    if rt5.empty:
        rt5 = store.query(
            f"SELECT interval_start, node_id, lmp AS rt_lmp, 1 AS n_rt_intervals FROM lmp_rt_hourly WHERE interval_start >= ? AND interval_start < ? {node_filter}",
            [p_start, p_end, *params_nodes],
        )
    for df in (da, rt5):
        if not df.empty:
            df["interval_start"] = pd.to_datetime(df["interval_start"], utc=True).dt.tz_convert(TZ)
    out = (
        da.merge(rt5, on=["interval_start", "node_id"], how="outer")
        if not (da.empty and rt5.empty)
        else pd.DataFrame(
            columns=["interval_start", "node_id", "da_lmp", "rt_lmp", "n_rt_intervals"]
        )
    )
    return out.sort_values(["interval_start", "node_id"]).reset_index(drop=True)
