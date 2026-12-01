"""Two NYISO MIS daily reports that gridstatus does not wrap, both public and archived to 2001.

* P-59 "Zonal Bid Load" (`csv/zonalBidLoad/`): per zone and hour, the day-ahead scheduled
  physical bid load, bilaterals, price-capped load, and the scheduled VIRTUAL LOAD and VIRTUAL
  SUPPLY in MW. This is the cleared virtual volume by zone and hour that the market monitor
  charts; NYISO's masked bid data itself is not public.
* P-30 "DAM Daily Energy Report" (`csv/damenergy/`): NYCA totals per hour, including virtual
  load and virtual supply OFFERED and SCHEDULED, so offered-but-unscheduled virtuals are visible.

Both are posted with the day-ahead results, so they carry the same publish time as DA prices
(desk.yaml market.da_results on D-1). Monthly zip archives hold one CSV per day; the current
month's zip exists and grows daily.
"""

from __future__ import annotations

import io
import zipfile

import pandas as pd
import requests

from nyiso_desk.config import TZ
from nyiso_desk.ingest.common import normalize
from nyiso_desk.ingest.nyiso import NYISOIngestor

MIS = "http://mis.nyiso.com/public/csv"

ZONAL_COLUMNS = {
    "energy_bid_load": "bid_load_mw",
    "bilateral_load": "bilateral_mw",
    "price_cap_load": "price_cap_load_mw",
    "virtual_load": "virtual_load_mw",
    "virtual_supply": "virtual_supply_mw",
}
DAM_COLUMNS = {
    "nyiso_load_forecast": "load_forecast_mw",
    "total_load_offered": "total_load_offered_mw",
    "total_load_scheduled": "total_load_scheduled_mw",
    "load_bids_offered": "load_bids_offered_mw",
    "load_bids_scheduled": "load_bids_scheduled_mw",
    "bilateral_bids_offered": "bilateral_offered_mw",
    "bilateral_bids_scheduled": "bilateral_scheduled_mw",
    "price_capped_load_bids_offered": "price_cap_offered_mw",
    "price_capped_load_bids_scheduled": "price_cap_scheduled_mw",
    "generation_bids_offered": "gen_offered_mw",
    "generation_bids_scheduled": "gen_scheduled_mw",
    "imports_offered": "imports_offered_mw",
    "imports_scheduled": "imports_scheduled_mw",
    "exports_offered": "exports_offered_mw",
    "exports_scheduled": "exports_scheduled_mw",
    "net_imports_nyiso": "net_imports_mw",
    "virtual_loads_offered": "virtual_load_offered_mw",
    "virtual_loads_scheduled": "virtual_load_scheduled_mw",
    "virtual_supply_offered": "virtual_supply_offered_mw",
    "virtual_supply_scheduled": "virtual_supply_scheduled_mw",
}


def fetch_month(dataset: str, filename: str, month: pd.Timestamp, session=None) -> pd.DataFrame:
    """All daily CSVs of one month from the monthly zip, concatenated in file order."""
    session = session or requests.Session()
    url = f"{MIS}/{dataset}/{month:%Y%m01}{filename}_csv.zip"
    r = session.get(url, timeout=120)
    r.raise_for_status()
    z = zipfile.ZipFile(io.BytesIO(r.content))
    frames = [pd.read_csv(z.open(n)) for n in sorted(z.namelist()) if n.endswith(".csv")]
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def localize_with_zone_column(ts: pd.Series, zone: pd.Series) -> pd.Series:
    """NYISO stamps rows EST/EDT; that resolves the fall-back hour without guessing."""
    naive = pd.to_datetime(ts, format="%m/%d/%Y %H:%M:%S")
    offset = zone.str.strip().map({"EST": 5, "EDT": 4})
    if offset.isna().any():
        raise ValueError(f"unexpected time zone labels: {sorted(zone.unique())}")
    return (naive + pd.to_timedelta(offset, unit="h")).dt.tz_localize("UTC")


def localize_hour_beginning(ts: pd.Series) -> pd.Series:
    """A naive wall-clock series with no zone column: the second copy of a repeated hour is EST."""
    naive = pd.to_datetime(ts, format="%m/%d/%Y %H:%M")
    second_copy = naive.duplicated(keep="first")
    return naive.dt.tz_localize(
        TZ, ambiguous=(~second_copy).to_numpy(), nonexistent="shift_forward"
    ).dt.tz_convert("UTC")


class ReportsIngestor(NYISOIngestor):
    def __init__(self, store, settings, verbose: bool = True, session=None):
        super().__init__(store, settings, verbose)
        self.session = session or requests.Session()

    # -- P-59 ----------------------------------------------------------------------------------
    def zonal_bid_load_frame(self, raw: pd.DataFrame) -> pd.DataFrame:
        df = normalize(raw)
        out = pd.DataFrame(
            {
                "interval_start": localize_with_zone_column(df["time_stamp"], df["time_zone"]),
                "area": df["name"].astype(str).str.strip().str.upper(),
            }
        )
        for src, dst in ZONAL_COLUMNS.items():
            out[dst] = pd.to_numeric(df[src], errors="coerce")
        out["virtual_supply_mw"] = out["virtual_supply_mw"].abs()  # posted negative
        out["publish_time"] = self._da_publish(out["interval_start"])
        return out

    def zonal_bid_load(self, start, end, force: bool = False) -> int:
        return self._chunked(
            "virtual_zonal_hourly",
            start,
            end,
            fetch=lambda s, e: fetch_month("zonalBidLoad", "zonalBidLoad", s, self.session),
            transform=self.zonal_bid_load_frame,
            force=force,
        )

    # -- P-30 ----------------------------------------------------------------------------------
    def dam_energy_frame(self, raw: pd.DataFrame) -> pd.DataFrame:
        df = normalize(raw)
        # Each daily file ends with a "Total" row.
        df = df[df["date_hour"].astype(str).str.match(r"^\d{2}/\d{2}/\d{4} \d{2}:\d{2}$")]
        df = df.reset_index(drop=True)
        out = pd.DataFrame({"interval_start": localize_hour_beginning(df["date_hour"])})
        for src, dst in DAM_COLUMNS.items():
            out[dst] = pd.to_numeric(df[src], errors="coerce") if src in df else float("nan")
        out["publish_time"] = self._da_publish(out["interval_start"])
        return out

    def dam_energy(self, start, end, force: bool = False) -> int:
        return self._chunked(
            "dam_energy_hourly",
            start,
            end,
            fetch=lambda s, e: fetch_month("damenergy", "DAM_energy_rep", s, self.session),
            transform=self.dam_energy_frame,
            force=force,
        )
