import pandas as pd
import pytest

from nyiso_desk import schema
from tests.conftest import et


def test_upsert_replaces_on_primary_key(store):
    df = pd.DataFrame(
        {
            "interval_start": [et("2026-07-15 00:00"), et("2026-07-15 01:00")],
            "node_id": [51217, 51217],
            "node_name": ["WESTERN HUB"] * 2,
            "node_type": ["HUB"] * 2,
            "lmp": [30.0, 31.0],
            "energy": [28.0, 29.0],
            "congestion": [1.0, 1.0],
            "loss": [1.0, 1.0],
            "publish_time": [et("2026-07-14 13:30")] * 2,
        }
    )
    assert store.upsert("lmp_da_hourly", df) == 2
    df2 = df.copy()
    df2.loc[0, "lmp"] = 99.0
    store.upsert("lmp_da_hourly", df2)
    out = store.query("SELECT lmp FROM lmp_da_hourly ORDER BY interval_start")
    assert out["lmp"].tolist() == [99.0, 31.0]
    assert store.count_where("lmp_da_hourly", "1=1") == 2


def test_upsert_requires_schema_columns(store):
    with pytest.raises(ValueError):
        store.upsert("gas_daily", pd.DataFrame({"trade_date": ["2026-01-01"]}))


def test_schema_parsers():
    assert schema.primary_key_of("lmp_da_hourly") == ["interval_start", "node_id"]
    assert schema.columns_of("gas_daily") == ["trade_date", "series", "price", "publish_time"]
    assert set(store_tables := schema.TABLES) and "weather_forecast" in store_tables
