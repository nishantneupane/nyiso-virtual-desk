"""EIA natural gas prices (free API key: https://www.eia.gov/opendata/register.php).

Daily Henry Hub spot (series RNGWHHD) is refreshed by EIA weekly, so for point-in-time use we
stamp publish_time = trade_date + gas_daily_days. For live trading you will want a same-day
source (CME NG settlement); this table is for the backtest's fundamentals.
"""

from __future__ import annotations

import pandas as pd
import requests

from nyiso_desk.config import Settings
from nyiso_desk.ingest.common import archive_raw
from nyiso_desk.store import Store

EIA_URL = "https://api.eia.gov/v2/natural-gas/pri/fut/data/"
SERIES = {"henry_hub_spot": "RNGWHHD"}


class GasIngestor:
    def __init__(
        self, store: Store, settings: Settings, session: requests.Session | None = None
    ) -> None:
        self.store = store
        self.settings = settings
        self.session = session or requests.Session()

    def henry_hub_daily(self, start: str, end: str) -> int:
        if not self.settings.eia_api_key:
            raise RuntimeError("EIA_API_KEY is not set; register for a free key and add it to .env")
        rows = []
        offset = 0
        while True:
            params: dict[str, str | int | None] = {
                "api_key": self.settings.eia_api_key,
                "frequency": "daily",
                "data[0]": "value",
                "facets[series][]": SERIES["henry_hub_spot"],
                "start": start,
                "end": end,
                "sort[0][column]": "period",
                "sort[0][direction]": "asc",
                "offset": offset,
                "length": 5000,
            }
            r = self.session.get(EIA_URL, params=params, timeout=60)
            r.raise_for_status()
            data = r.json()["response"]["data"]
            rows.extend(data)
            if len(data) < 5000:
                break
            offset += 5000
        if not rows:
            return 0
        raw = pd.DataFrame(rows)
        archive_raw(self.settings.raw_dir, "gas_eia", raw, f"{start}_{end}")
        out = pd.DataFrame(
            {
                "trade_date": pd.to_datetime(raw["period"]).dt.date,
                "series": "henry_hub_spot",
                "price": pd.to_numeric(raw["value"], errors="coerce"),
            }
        ).dropna(subset=["price"])
        out["publish_time"] = pd.to_datetime(out["trade_date"]).dt.tz_localize(
            "UTC"
        ) + pd.Timedelta(days=self.settings.lags.gas_daily_days)
        return self.store.upsert("gas_daily", out)
