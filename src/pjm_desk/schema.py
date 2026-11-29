"""DuckDB schema. Every table that can feed a forecast carries a publish_time column.

publish_time answers one question: when did this row become public? The point-in-time
query filters on it, so the honesty of every backtest rests on these columns being filled
conservatively. Feeds with a real publish timestamp use it; feeds without one use the
assumptions in desk.yaml (publish_lags).
"""

from __future__ import annotations

LMP_COLUMNS = (
    "interval_start TIMESTAMPTZ, node_id BIGINT, node_name VARCHAR, node_type VARCHAR, "
    "lmp DOUBLE, energy DOUBLE, congestion DOUBLE, loss DOUBLE, publish_time TIMESTAMPTZ, "
    "PRIMARY KEY (interval_start, node_id)"
)

CONSTRAINT_COLUMNS = (
    "interval_start TIMESTAMPTZ, monitored_facility VARCHAR, contingency_facility VARCHAR, "
    "shadow_price DOUBLE, publish_time TIMESTAMPTZ, "
    "PRIMARY KEY (interval_start, monitored_facility, contingency_facility)"
)

TABLES: dict[str, str] = {
    # Prices
    "lmp_da_hourly": LMP_COLUMNS,
    "lmp_rt_5min": LMP_COLUMNS,
    "lmp_rt_hourly": LMP_COLUMNS,
    # Load
    "load_forecast": (
        "publish_time TIMESTAMPTZ, interval_start TIMESTAMPTZ, area VARCHAR, load_mw DOUBLE, "
        "PRIMARY KEY (publish_time, interval_start, area)"
    ),
    "load_actual_hourly": (
        "interval_start TIMESTAMPTZ, area VARCHAR, load_mw DOUBLE, is_verified BOOLEAN, "
        "publish_time TIMESTAMPTZ, PRIMARY KEY (interval_start, area)"
    ),
    # Renewables (forecast vintages; PJM only serves the last 30 days, so archive continuously)
    "renewable_forecast": (
        "publish_time TIMESTAMPTZ, interval_start TIMESTAMPTZ, kind VARCHAR, forecast_mw DOUBLE, "
        "PRIMARY KEY (publish_time, interval_start, kind)"
    ),
    # Outages (daily, published 06:00 ET)
    "gen_outages": (
        "publish_time TIMESTAMPTZ, interval_start TIMESTAMPTZ, region VARCHAR, planned_mw DOUBLE, "
        "maintenance_mw DOUBLE, forced_mw DOUBLE, total_mw DOUBLE, "
        "PRIMARY KEY (publish_time, interval_start, region)"
    ),
    # Congestion
    "constraints_da_hourly": CONSTRAINT_COLUMNS,
    "constraints_rt_5min": CONSTRAINT_COLUMNS,
    # Virtual activity (study data, lagged)
    "virtuals_cleared_daily": (
        "interval_start TIMESTAMPTZ, inc_mw DOUBLE, dec_mw DOUBLE, utc_mw DOUBLE, "
        "publish_time TIMESTAMPTZ, PRIMARY KEY (interval_start)"
    ),
    "inc_dec_bids_hourly": (
        "interval_start TIMESTAMPTZ, modified_time TIMESTAMPTZ, price_point DOUBLE, "
        "inc_mw DOUBLE, dec_mw DOUBLE, publish_time TIMESTAMPTZ, "
        "PRIMARY KEY (interval_start, modified_time, price_point)"
    ),
    "demand_bids_hourly": (
        "interval_start TIMESTAMPTZ, area VARCHAR, demand_bid_mw DOUBLE, publish_time TIMESTAMPTZ, "
        "PRIMARY KEY (interval_start, area)"
    ),
    # Weather
    "weather_forecast": (
        "publish_time TIMESTAMPTZ, interval_start TIMESTAMPTZ, station VARCHAR, variable VARCHAR, "
        "lead_days INTEGER, value DOUBLE, PRIMARY KEY (interval_start, station, variable, lead_days)"
    ),
    "weather_actual": (
        "interval_start TIMESTAMPTZ, station VARCHAR, variable VARCHAR, value DOUBLE, "
        "publish_time TIMESTAMPTZ, PRIMARY KEY (interval_start, station, variable)"
    ),
    # Fuel
    "gas_daily": (
        "trade_date DATE, series VARCHAR, price DOUBLE, publish_time TIMESTAMPTZ, "
        "PRIMARY KEY (trade_date, series)"
    ),
}


def columns_of(table: str) -> list[str]:
    """Column names of a table, in DDL order, parsed from the DDL string."""
    ddl = TABLES[table]
    pk_start = ddl.upper().find("PRIMARY KEY")
    body = ddl[:pk_start] if pk_start >= 0 else ddl
    cols: list[str] = []
    for part in body.split(","):
        part = part.strip()
        if part:
            cols.append(part.split()[0])
    return cols


def primary_key_of(table: str) -> list[str]:
    ddl = TABLES[table]
    inside = ddl[ddl.upper().index("PRIMARY KEY (") + len("PRIMARY KEY (") :]
    inside = inside[: inside.index(")")]
    return [c.strip() for c in inside.split(",")]
