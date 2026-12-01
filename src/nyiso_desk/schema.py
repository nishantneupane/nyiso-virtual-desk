"""DuckDB schema. Every table that can feed a forecast carries a publish_time column.

publish_time answers one question: when did this row become public? The point-in-time query
filters on it, so the honesty of every backtest rests on these columns being filled
conservatively. Feeds with a real publish timestamp use it; feeds without one use the
assumptions in desk.yaml.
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
    # Prices (zonal LBMP with energy / congestion / loss components)
    "lmp_da_hourly": LMP_COLUMNS,
    "lmp_rt_5min": LMP_COLUMNS,
    "lmp_rt_hourly": LMP_COLUMNS,
    # Load: forecast vintages (NYISO's daily file, system and zonal) and actuals
    "load_forecast": (
        "publish_time TIMESTAMPTZ, interval_start TIMESTAMPTZ, area VARCHAR, load_mw DOUBLE, "
        "PRIMARY KEY (publish_time, interval_start, area)"
    ),
    "load_actual_hourly": (
        "interval_start TIMESTAMPTZ, area VARCHAR, load_mw DOUBLE, is_verified BOOLEAN, "
        "publish_time TIMESTAMPTZ, PRIMARY KEY (interval_start, area)"
    ),
    # Renewables: NYISO behind-the-meter solar forecast vintages, by zone
    "renewable_forecast": (
        "publish_time TIMESTAMPTZ, interval_start TIMESTAMPTZ, kind VARCHAR, forecast_mw DOUBLE, "
        "PRIMARY KEY (publish_time, interval_start, kind)"
    ),
    # Outages: NYISO generation outage forecast (daily, system level, with publish time)
    "gen_outages": (
        "publish_time TIMESTAMPTZ, interval_start TIMESTAMPTZ, region VARCHAR, planned_mw DOUBLE, "
        "maintenance_mw DOUBLE, forced_mw DOUBLE, total_mw DOUBLE, "
        "PRIMARY KEY (publish_time, interval_start, region)"
    ),
    # Congestion: limiting constraints and interface flows
    "constraints_da_hourly": CONSTRAINT_COLUMNS,
    "constraints_rt_5min": CONSTRAINT_COLUMNS,
    "interface_flows_5min": (
        "interval_start TIMESTAMPTZ, interface VARCHAR, point_id BIGINT, flow_mw DOUBLE, "
        "pos_limit_mw DOUBLE, neg_limit_mw DOUBLE, publish_time TIMESTAMPTZ, "
        "PRIMARY KEY (interval_start, point_id)"
    ),
    # Ancillary services (day-ahead, by zone and product)
    "as_prices_da_hourly": (
        "interval_start TIMESTAMPTZ, zone VARCHAR, product VARCHAR, price DOUBLE, "
        "publish_time TIMESTAMPTZ, PRIMARY KEY (interval_start, zone, product)"
    ),
    # Generation by fuel, 5-minute
    "fuel_mix_5min": (
        "interval_start TIMESTAMPTZ, fuel VARCHAR, mw DOUBLE, publish_time TIMESTAMPTZ, "
        "PRIMARY KEY (interval_start, fuel)"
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
