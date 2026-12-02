"""Point-in-time feature panel for the forecast models.

One row per (operating day D, local hour, zone), 2021 to 2026. Every feature is something that
was public before the bid close C(D) = 05:00 ET on D-1 (desk.yaml market.da_close). The rules
are the ones `pit.build_information_set` applies one day at a time, written as vectorized SQL
and pandas so 570k rows build in under a minute; `crosscheck()` compares the shared columns
against the audited per-day information set.

What is known at C(D), and how it enters:

* DA prices, DA constraints, scheduled virtuals for D-1 and earlier (posted 11:00 on D-2):
  `*_lag1` columns, aligned on the same local hour.
* RT hourly prices, actual load, fuel mix for D-2 and earlier, plus hours 0-3 of D-1 (posted
  within 15 minutes of the hour): `*_lag2`, trailing windows ending D-2, `*_morning_lag1`.
* NYISO load forecast for D in the vintage posted about 07:00 on D-2: the latest vintage with
  publish_time <= C(D). The BTM solar forecast is posted 07:55 on D-1, after the close, so only
  the one for D-1 qualifies (`btm_lag1`).
* Open-Meteo archived forecasts at the zone's station: lead 2 (interval - 2 days + 6 h latency);
  lead 1 never qualifies with an 05:00 close.

Never a feature: anything observed on D itself. `rt` is the target, `da` and `load_act` are kept
as outcomes for the simulator and the load model.

Hour alignment is by local wall clock: the duplicated 01:00 of the autumn change is averaged
into one row and the missing 02:00 of the spring change is a row with no target.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar

from nyiso_desk.config import TZ, load_settings
from nyiso_desk.research.congestion import classify_facility
from nyiso_desk.research.dart import ZONE_ORDER
from nyiso_desk.store import Store

LAG_PAD_DAYS = 35
KEYS = ["zone", "zone_id", "day", "hour", "interval_start"]
TARGETS = ["rt", "da", "load_act"]
GROUP_SHORT = {
    "Central East": "ce",
    "External schedules": "ext",
    "Dunwoodie-Sprain Brook 345 kV": "ds",
    "New York City": "nyc",
    "Long Island": "li",
    "Lower Hudson Valley": "lhv",
    "Upstate": "up",
}
WX_VARS = {
    "temperature_2m": "temp",
    "dew_point_2m": "dewpt",
    "wind_speed_10m": "wind",
    "cloud_cover": "cloud",
    "shortwave_radiation": "solar",
}
STATION_FALLBACK = {"MILLWD": "HPN"}  # no station of its own; Westchester's
FUELS = {
    "NUCLEAR": "nuclear",
    "WIND": "wind",
    "HYDRO": "hydro",
    "NATURAL GAS": "gas",
    "DUAL FUEL": "dual",
    "OTHER RENEWABLES": "other_ren",
}


def cutoff_sql(col: str, shift_days: int = 0) -> str:
    """SQL for the bid close governing the operating day of `col`, moved by `shift_days` days.

    shift_days=0 is the close for the row's own day; shift_days=1 is the close of the next
    operating day, i.e. the moment a row of day X becomes a lag-1 feature for day X+1.
    Arithmetic is done on the naive local clock so DST days behave like the market does.
    """
    hh, mm = load_settings().market.da_close
    return (
        f"((date_trunc('day', {col} AT TIME ZONE '{TZ}') + to_days({shift_days - 1}) "
        f"+ to_minutes({hh * 60 + mm})) AT TIME ZONE '{TZ}')"
    )


def _utc(ts: str | pd.Timestamp) -> pd.Timestamp:
    return pd.Timestamp(ts, tz=TZ).tz_convert("UTC")


def local_keys(df: pd.DataFrame, col: str = "interval_start") -> pd.DataFrame:
    """Add naive local `day` (midnight) and local `hour` columns."""
    out = df.copy()
    local = pd.to_datetime(out[col], utc=True).dt.tz_convert(TZ)
    out[col] = local
    out["day"] = local.dt.tz_localize(None).dt.normalize()
    out["hour"] = local.dt.hour.astype("int16")
    return out


def _empty(cols: list[str]) -> pd.DataFrame:
    """A typed empty frame with the columns a store pull would have produced.

    The live desk builds the panel from a rolling-window store in which a feed can be missing
    for a day; an empty pull must then yield missing features, not a crash.
    """
    out = pd.DataFrame({c: pd.Series(dtype="float64") for c in cols})
    for c in ("zone", "station"):
        if c in cols:
            out[c] = out[c].astype(object)
    if "day" in cols:
        out["day"] = pd.Series(dtype="datetime64[ns]")
    if "hour" in cols:
        out["hour"] = pd.Series(dtype="int16")
    if "interval_start" in cols:
        out["interval_start"] = pd.Series(dtype=f"datetime64[ns, {TZ}]")
    return out


def _collapse(df: pd.DataFrame, keys: list[str], keep_ts: bool = False) -> pd.DataFrame:
    """One row per key: numeric columns averaged (the autumn 01:00 twins); timestamps dropped
    unless keep_ts, in which case the earliest is kept."""
    num = [c for c in df.columns if c not in keys and pd.api.types.is_numeric_dtype(df[c])]
    agg = {c: "mean" for c in num}
    if keep_ts:
        agg |= {c: "min" for c in df.columns if c not in keys and c not in num}
    return df.groupby(keys, as_index=False, sort=False).agg(agg)


def _calendar(grid: pd.DataFrame) -> pd.DataFrame:
    hol = USFederalHolidayCalendar().holidays(grid["day"].min(), grid["day"].max())
    grid["dow"] = grid["day"].dt.dayofweek.astype("int8")
    grid["month"] = grid["day"].dt.month.astype("int8")
    doy = grid["day"].dt.dayofyear / 365.25
    grid["doy_sin"] = np.sin(2 * np.pi * doy)
    grid["doy_cos"] = np.cos(2 * np.pi * doy)
    grid["holiday"] = grid["day"].isin(hol).astype("int8")
    grid["offday"] = ((grid["dow"] >= 5) | (grid["holiday"] == 1)).astype("int8")
    return grid


# -- store pulls ---------------------------------------------------------------------------------
def _prices(store: Store, lo, hi) -> pd.DataFrame:
    df = store.query(
        """
        SELECT d.interval_start, d.node_name AS zone, d.lmp AS da, d.energy AS da_energy,
               d.congestion AS da_cong, d.loss AS da_loss, r.lmp AS rt, r.congestion AS rt_cong
        FROM lmp_da_hourly d LEFT JOIN lmp_rt_hourly r USING (interval_start, node_id)
        WHERE d.interval_start >= ? AND d.interval_start < ?
        """,
        [lo, hi],
    )
    if df.empty:
        return _empty(
            ["zone", "day", "hour", "interval_start"]
            + ["da", "da_energy", "da_cong", "da_loss", "rt", "rt_cong"]
        )
    return _collapse(local_keys(df), ["zone", "day", "hour"], keep_ts=True)


def _load_actual(store: Store, lo, hi) -> pd.DataFrame:
    df = store.query(
        "SELECT interval_start, area AS zone, load_mw AS load_act FROM load_actual_hourly "
        "WHERE interval_start >= ? AND interval_start < ?",
        [lo, hi],
    )
    if df.empty:
        return _empty(["zone", "day", "hour", "load_act"])
    return _collapse(local_keys(df), ["zone", "day", "hour"])


def _load_forecast(store: Store, lo, hi, shift_days: int) -> pd.DataFrame:
    """Latest NYISO load-forecast vintage per interval and area under the shifted cutoff."""
    df = store.query(
        f"""
        SELECT interval_start, area AS zone, load_mw AS lf
        FROM load_forecast
        WHERE interval_start >= ? AND interval_start < ?
          AND publish_time <= {cutoff_sql("interval_start", shift_days)}
        QUALIFY row_number() OVER (PARTITION BY interval_start, area ORDER BY publish_time DESC) = 1
        """,
        [lo, hi],
    )
    if df.empty:
        return _empty(["zone", "day", "hour", "lf"])
    return _collapse(local_keys(df), ["zone", "day", "hour"])


def _btm_forecast(store: Store, lo, hi) -> pd.DataFrame:
    """NYISO's BTM solar forecast is posted 07:55 on D-1, after the close, so the forecast for D
    never qualifies; the one for D-1 (posted 07:55 on D-2) does, and is carried as a lag."""
    df = store.query(
        f"""
        SELECT interval_start, replace(kind, 'btm_solar_', '') AS zone, forecast_mw AS btm
        FROM renewable_forecast
        WHERE interval_start >= ? AND interval_start < ?
          AND publish_time <= {cutoff_sql("interval_start", 1)}
        QUALIFY row_number() OVER (PARTITION BY interval_start, kind ORDER BY publish_time DESC) = 1
        """,
        [lo, hi],
    )
    if df.empty:
        return _empty(["zone", "day", "hour", "btm"])
    return _collapse(local_keys(df), ["zone", "day", "hour"])


def _weather(store: Store, lo, hi) -> pd.DataFrame:
    """Latest archived forecast per interval, station, variable under the day's cutoff (lead 2)."""
    df = store.query(
        f"""
        SELECT interval_start, station, variable, value
        FROM weather_forecast
        WHERE interval_start >= ? AND interval_start < ?
          AND publish_time <= {cutoff_sql("interval_start", 0)}
        QUALIFY row_number() OVER (
            PARTITION BY interval_start, station, variable ORDER BY publish_time DESC) = 1
        """,
        [lo, hi],
    )
    wx_cols = list(WX_VARS.values())
    if df.empty:
        return _empty(["station", "day", "hour"] + wx_cols + ["temp_dmax", "temp_dmin"])
    df = local_keys(df)
    df["variable"] = df["variable"].map(WX_VARS)
    df = df.dropna(subset=["variable"])
    wide = (
        df.pivot_table(
            index=["station", "day", "hour"], columns="variable", values="value", aggfunc="mean"
        )
        .reindex(columns=wx_cols)
        .reset_index()
    )
    daily = (
        wide.groupby(["station", "day"])["temp"].agg(temp_dmax="max", temp_dmin="min").reset_index()
    )
    return wide.merge(daily, on=["station", "day"], how="left")


def _constraints(store: Store, lo, hi) -> tuple[pd.DataFrame, pd.DataFrame]:
    """DA limiting constraints by local hour and facility group (sum of |shadow|), as lag-1."""
    df = store.query(
        f"""
        SELECT interval_start, monitored_facility, abs(shadow_price) AS sp
        FROM constraints_da_hourly
        WHERE interval_start >= ? AND interval_start < ?
          AND publish_time <= {cutoff_sql("interval_start", 1)}
        """,
        [lo, hi],
    )
    shadow_cols = [f"shadow_{g}" for g in GROUP_SHORT.values()]
    if df.empty:
        return (
            _empty(["day", "hour"] + shadow_cols + ["n_binding"]),
            _empty(["day", "ce_hours", "shadow_day_total"]),
        )
    df = local_keys(df)
    df["grp"] = df["monitored_facility"].map(classify_facility).map(GROUP_SHORT)
    hourly = df.pivot_table(
        index=["day", "hour"], columns="grp", values="sp", aggfunc="sum", fill_value=0.0
    )
    hourly.columns = [f"shadow_{c}" for c in hourly.columns]
    hourly = hourly.reindex(columns=shadow_cols, fill_value=0.0)
    hourly["n_binding"] = df.groupby(["day", "hour"])["monitored_facility"].nunique()
    daily = pd.DataFrame(
        {
            "ce_hours": df[df["grp"] == "ce"].groupby("day")["hour"].nunique(),
            "shadow_day_total": df.groupby("day")["sp"].sum(),
        }
    )
    return hourly.reset_index(), daily.reset_index()


def _virtuals(store: Store, lo, hi) -> pd.DataFrame:
    df = store.query(
        f"""
        SELECT interval_start, area AS zone, virtual_load_mw AS vl, virtual_supply_mw AS vs,
               bid_load_mw AS bid_load
        FROM virtual_zonal_hourly
        WHERE interval_start >= ? AND interval_start < ?
          AND publish_time <= {cutoff_sql("interval_start", 1)}
        """,
        [lo, hi],
    )
    if df.empty:
        return _empty(["zone", "day", "hour", "vl", "vs", "bid_load", "vnet", "vnet_share"])
    df = _collapse(local_keys(df), ["zone", "day", "hour"])
    df["vnet"] = df["vs"] - df["vl"]
    df["vnet_share"] = df["vnet"] / df["bid_load"].where(df["bid_load"] > 0)
    return df


def _fuel(store: Store, lo, hi) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Morning (before the close) fuel-mix means per day, and hourly wind MW."""
    df = store.query(
        f"""
        SELECT interval_start, fuel, mw,
               publish_time <= {cutoff_sql("interval_start", 1)} AS before_close
        FROM fuel_mix_5min
        WHERE interval_start >= ? AND interval_start < ?
        """,
        [lo, hi],
    )
    fuel_cols = list(FUELS.values())
    if df.empty:
        return (
            _empty(["day"] + [f"{f}_morn" for f in fuel_cols]),
            _empty(["day", "hour", "wind_mw"]),
        )
    df = local_keys(df)
    df["fuel"] = df["fuel"].map(FUELS)
    df = df.dropna(subset=["fuel"])
    morning = (
        df[df["before_close"]]
        .pivot_table(index="day", columns="fuel", values="mw", aggfunc="mean")
        .reindex(columns=fuel_cols)
        .add_suffix("_morn")
        .reset_index()
    )
    wind = (
        df[df["fuel"] == "wind"]
        .groupby(["day", "hour"], as_index=False)["mw"]
        .mean()
        .rename(columns={"mw": "wind_mw"})
    )
    return morning, wind


# -- assembly ------------------------------------------------------------------------------------
def _grid(zones: list[str], days: pd.DatetimeIndex) -> pd.DataFrame:
    idx = pd.MultiIndex.from_product([zones, days, range(24)], names=["zone", "day", "hour"])
    g = pd.DataFrame(index=idx).reset_index()
    g["hour"] = g["hour"].astype("int16")
    return g


def _by_zone_hour(grid: pd.DataFrame):
    return grid.groupby(["zone", "hour"], sort=False)


def _lag(grid: pd.DataFrame, col: str, days: int) -> pd.Series:
    return _by_zone_hour(grid)[col].shift(days)


def _trail(grid: pd.DataFrame, col: str, end_lag: int, window: int, fn: str) -> pd.Series:
    """Statistic of `col` over the same local hour on days D-end_lag-window+1 .. D-end_lag."""
    min_periods = max(2, window // 2)
    return _by_zone_hour(grid)[col].transform(
        lambda s: getattr(s.shift(end_lag).rolling(window, min_periods=min_periods), fn)()
    )


def _daily_lag(
    grid: pd.DataFrame, daily: pd.DataFrame, days: int, keys: list[str], suffix: str
) -> pd.DataFrame:
    """Merge a per-day frame onto the grid as a lag of `days` days."""
    d = daily.copy()
    d["day"] = d["day"] + pd.Timedelta(days=days)
    d = d.rename(columns={c: f"{c}{suffix}" for c in d.columns if c not in keys})
    return grid.merge(d, on=keys, how="left")


def build_panel(store: Store, start: str, end: str, log=None) -> pd.DataFrame:
    """The feature panel for operating days in [start, end)."""
    log = log or (lambda *_: None)
    settings = load_settings()
    zones = [z for z in ZONE_ORDER if z in settings.node_id_by_name()]
    day0 = pd.Timestamp(start).normalize()
    day1 = pd.Timestamp(end).normalize()
    pad0 = day0 - pd.Timedelta(days=LAG_PAD_DAYS)
    lo, hi = _utc(pad0), _utc(day1)
    lo_fc, hi_fc = _utc(day0 - pd.Timedelta(days=3)), hi

    grid = _grid(zones, pd.date_range(pad0, day1 - pd.Timedelta(days=1), freq="D"))
    grid = grid.sort_values(["zone", "hour", "day"]).reset_index(drop=True)

    log("prices")
    px = _prices(store, lo, hi)
    grid = grid.merge(px, on=["zone", "day", "hour"], how="left")
    grid = grid.sort_values(["zone", "hour", "day"]).reset_index(drop=True)
    grid["dart"] = grid["da"] - grid["rt"]
    for k in (1, 2):
        grid[f"da_lag{k}"] = _lag(grid, "da", k)
    for k in (2, 3, 7):
        grid[f"rt_lag{k}"] = _lag(grid, "rt", k)
    grid["dart_lag2"] = grid["da_lag2"] - grid["rt_lag2"]
    for c in ("da_energy", "da_cong", "da_loss"):
        grid[f"{c}_lag1"] = _lag(grid, c, 1)
    grid["rt_cong_lag2"] = _lag(grid, "rt_cong", 2)
    grid["rt_mean7"] = _trail(grid, "rt", 2, 7, "mean")
    grid["rt_std7"] = _trail(grid, "rt", 2, 7, "std")
    grid["rt_max7"] = _trail(grid, "rt", 2, 7, "max")
    grid["rt_mean28"] = _trail(grid, "rt", 2, 28, "mean")
    grid["da_mean7"] = _trail(grid, "da", 1, 7, "mean")
    grid["dart_mean7"] = _trail(grid, "dart", 2, 7, "mean")
    grid["dart_mean28"] = _trail(grid, "dart", 2, 28, "mean")
    grid["dart_std28"] = _trail(grid, "dart", 2, 28, "std")

    # Day-level price context: yesterday's DA shape, the last complete RT day, this morning.
    daily_px = grid.groupby(["zone", "day"], as_index=False).agg(
        da_daymean=("da", "mean"), da_daymax=("da", "max"), rt_daymean=("rt", "mean")
    )
    grid = _daily_lag(
        grid, daily_px[["zone", "day", "da_daymean", "da_daymax"]], 1, ["zone", "day"], "_lag1"
    )
    grid = _daily_lag(grid, daily_px[["zone", "day", "rt_daymean"]], 2, ["zone", "day"], "_lag2")
    morning = (
        grid[grid["hour"] <= 3]
        .groupby(["zone", "day"], as_index=False)
        .agg(rt_morning=("rt", "mean"), da_morning=("da", "mean"))
    )
    grid = _daily_lag(grid, morning, 1, ["zone", "day"], "_lag1")
    grid["dart_morning_lag1"] = grid["da_morning_lag1"] - grid["rt_morning_lag1"]
    west = grid.loc[grid["zone"] == "WEST", ["day", "hour", "da_lag1"]].rename(
        columns={"da_lag1": "da_lag1_west"}
    )
    grid = grid.merge(west, on=["day", "hour"], how="left")
    grid["da_lag1_spread_west"] = grid["da_lag1"] - grid["da_lag1_west"]
    grid = grid.drop(columns=["da_lag1_west"])

    log("load")
    act = _load_actual(store, lo, hi)
    sys_act = (
        act[act["zone"] == "NYISO"].drop(columns="zone").rename(columns={"load_act": "sys_act"})
    )
    grid = grid.merge(act[act["zone"] != "NYISO"], on=["zone", "day", "hour"], how="left")
    grid = grid.sort_values(["zone", "hour", "day"]).reset_index(drop=True)
    grid["load_lag2"] = _lag(grid, "load_act", 2)
    grid["load_lag7"] = _lag(grid, "load_act", 7)
    grid["load_mean7"] = _trail(grid, "load_act", 2, 7, "mean")
    load_morning = (
        grid[grid["hour"] <= 3]
        .groupby(["zone", "day"], as_index=False)
        .agg(load_morning=("load_act", "mean"))
    )
    grid = _daily_lag(grid, load_morning, 1, ["zone", "day"], "_lag1")

    lf = _load_forecast(store, lo_fc, hi_fc, 0)
    lf_sys = lf[lf["zone"] == "NYISO"].drop(columns="zone").rename(columns={"lf": "lf_sys"})
    grid = grid.merge(lf[lf["zone"] != "NYISO"], on=["zone", "day", "hour"], how="left")
    grid = grid.merge(lf_sys, on=["day", "hour"], how="left")
    # The forecast miss two days ago (both sides known by C(D)), same hour.
    grid = grid.sort_values(["zone", "hour", "day"]).reset_index(drop=True)
    grid["lf_err"] = grid["lf"] - grid["load_act"]
    grid["lf_err_lag2"] = _lag(grid, "lf_err", 2)
    grid = grid.drop(columns=["lf_err"])
    # Yesterday as seen in today's vintage: the forecast for D-1 known at C(D), and this
    # morning's miss against it.
    lf1 = _load_forecast(store, lo_fc, hi_fc, 1)
    lf1 = lf1[lf1["zone"] != "NYISO"].rename(columns={"lf": "lf_yday"})
    lf1["day"] = lf1["day"] + pd.Timedelta(days=1)
    grid = grid.merge(lf1, on=["zone", "day", "hour"], how="left")
    grid["lf_delta_yday"] = grid["lf"] - grid["lf_yday"]
    miss = (
        lf1.assign(day=lf1["day"] - pd.Timedelta(days=1))
        .merge(act, on=["zone", "day", "hour"], how="inner")
        .query("hour <= 3")
        .assign(m=lambda d: d["lf_yday"] - d["load_act"])
        .groupby(["zone", "day"], as_index=False)["m"]
        .mean()
        .rename(columns={"m": "lf_miss_morning"})
    )
    grid = _daily_lag(grid, miss, 1, ["zone", "day"], "_lag1")
    grid = grid.merge(sys_act, on=["day", "hour"], how="left")
    grid = grid.sort_values(["zone", "hour", "day"]).reset_index(drop=True)
    grid["sys_act_lag2"] = _lag(grid, "sys_act", 2)
    grid = grid.drop(columns=["sys_act"])

    log("solar and weather")
    btm = _btm_forecast(store, lo_fc, hi_fc)
    btm["day"] = btm["day"] + pd.Timedelta(days=1)
    btm_sys = (
        btm[btm["zone"] == "SYSTEM"].drop(columns="zone").rename(columns={"btm": "btm_sys_lag1"})
    )
    grid = grid.merge(
        btm[btm["zone"] != "SYSTEM"].rename(columns={"btm": "btm_lag1"}),
        on=["zone", "day", "hour"],
        how="left",
    )
    grid = grid.merge(btm_sys, on=["day", "hour"], how="left")
    wx = _weather(store, lo_fc, hi_fc)
    station_of = {s.zone: s.key for s in settings.stations} | STATION_FALLBACK
    grid["station"] = grid["zone"].map(station_of)
    grid = grid.merge(wx, on=["station", "day", "hour"], how="left").drop(columns=["station"])
    nyc = wx[wx["station"] == "NYC"][["day", "hour", "temp"]].rename(columns={"temp": "temp_nyc"})
    grid = grid.merge(nyc, on=["day", "hour"], how="left")

    log("constraints, virtuals, fuel")
    c_hourly, c_daily = _constraints(store, lo, hi)
    c_hourly["day"] = c_hourly["day"] + pd.Timedelta(days=1)
    c_hourly = c_hourly.rename(
        columns={c: f"{c}_lag1" for c in c_hourly.columns if c not in ("day", "hour")}
    )
    grid = grid.merge(c_hourly, on=["day", "hour"], how="left")
    shadow_cols = [c for c in grid.columns if c.startswith("shadow_") or c == "n_binding_lag1"]
    grid[shadow_cols] = grid[shadow_cols].fillna(0.0)
    grid = _daily_lag(grid, c_daily, 1, ["day"], "_lag1")
    grid[["ce_hours_lag1", "shadow_day_total_lag1"]] = grid[
        ["ce_hours_lag1", "shadow_day_total_lag1"]
    ].fillna(0.0)

    v = _virtuals(store, lo, hi)
    v["day"] = v["day"] + pd.Timedelta(days=1)
    v = v.rename(columns={c: f"{c}_lag1" for c in ("vl", "vs", "bid_load", "vnet", "vnet_share")})
    grid = grid.merge(v, on=["zone", "day", "hour"], how="left")

    morning_fuel, wind = _fuel(store, lo, hi)
    grid = _daily_lag(grid, morning_fuel, 1, ["day"], "_lag1")
    wind["day"] = wind["day"] + pd.Timedelta(days=2)
    grid = grid.merge(
        wind.rename(columns={"wind_mw": "wind_mw_lag2"}), on=["day", "hour"], how="left"
    )

    log("calendar")
    grid = _calendar(grid)
    grid["zone_id"] = grid["zone"].map({z: i for i, z in enumerate(zones)}).astype("int8")

    grid = grid[grid["day"] >= day0].copy()
    drop = ["dart", "da_energy", "da_cong", "da_loss", "rt_cong"]
    grid = grid.drop(columns=[c for c in drop if c in grid.columns])
    grid = grid.sort_values(["day", "hour", "zone_id"]).reset_index(drop=True)
    ordered = KEYS + TARGETS + [c for c in grid.columns if c not in KEYS + TARGETS]
    return grid[ordered]


def feature_columns(panel: pd.DataFrame, exclude: tuple[str, ...] = ()) -> list[str]:
    """Everything that is neither a key nor an outcome."""
    skip = set(KEYS) | set(TARGETS) | set(exclude)
    return [c for c in panel.columns if c not in skip and c != "zone_id"] + ["zone_id"]


LOAD_MODEL_FEATURES = [
    "hour",
    "dow",
    "month",
    "doy_sin",
    "doy_cos",
    "holiday",
    "offday",
    "zone_id",
    "temp",
    "dewpt",
    "wind",
    "cloud",
    "solar",
    "temp_dmax",
    "temp_dmin",
    "temp_nyc",
    "load_lag2",
    "load_lag7",
    "load_mean7",
    "load_morning_lag1",
    "sys_act_lag2",
    "btm_lag1",
    "btm_sys_lag1",
]


def crosscheck(store: Store, panel: pd.DataFrame, day: str) -> pd.DataFrame:
    """Compare the panel against pit.build_information_set for one day; max |diff| per feature."""
    from nyiso_desk.pit import build_information_set

    info = build_information_set(store, day)
    info.audit()
    wide = info.wide()
    wide = local_keys(wide.reset_index().rename(columns={"index": "interval_start"}))
    settings = load_settings()
    ids = settings.node_id_by_name()
    station_of = {s.zone: s.key for s in settings.stations} | STATION_FALLBACK
    rows = []
    sub = panel[panel["day"] == pd.Timestamp(day)]
    for zone, g in sub.groupby("zone"):
        m = g.merge(wide, on=["day", "hour"], how="inner", suffixes=("", "_pit"))
        pairs = {
            "lf": f"load_fcst_{zone}",
            "lf_sys": "load_fcst_NYISO",
            "temp": f"wx_{station_of[zone]}_temperature_2m",
            "da_lag1": f"da_lmp_lag1@{ids[zone.upper()]}",
            "rt_lag2": f"rt_lmp_lag2@{ids[zone.upper()]}",
        }
        for ours, theirs in pairs.items():
            if theirs not in m.columns:
                continue
            diff = (m[ours] - m[theirs]).abs()
            rows.append(
                {"zone": zone, "feature": ours, "max_abs_diff": diff.max(), "n": diff.notna().sum()}
            )
    return pd.DataFrame(rows)
