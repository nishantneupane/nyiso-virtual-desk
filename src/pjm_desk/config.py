"""Project settings: paths, time conventions, API keys, followed nodes and weather stations.

Everything a module needs to know about *where* data lives and *when* it is assumed to be
public is read from desk.yaml and the environment, never hard-coded elsewhere.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import yaml
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env", override=False)

TZ = "America/New_York"  # Eastern Prevailing Time, PJM's market clock
DA_CLOSE = (10, 30)  # PJM day-ahead bid close (hh, mm) ET on the day before the operating day


@dataclass(frozen=True)
class Node:
    id: int
    name: str
    group: str


@dataclass(frozen=True)
class Station:
    key: str
    lat: float
    lon: float
    zone: str


@dataclass(frozen=True)
class PublishLags:
    da_results_local_time: tuple[int, int]
    rt_5min_minutes: int
    rt_hourly_minutes: int
    load_metered_days: int
    weather_actual_days: int
    gas_daily_days: int
    virtuals_cleared_days: int
    inc_dec_bids_days: int
    demand_bids_days: int


@dataclass(frozen=True)
class Settings:
    root: Path
    raw_dir: Path
    db_path: Path
    pjm_api_key: str | None
    eia_api_key: str | None
    nodes: tuple[Node, ...]
    stations: tuple[Station, ...]
    weather_variables: tuple[str, ...]
    weather_lead_days: tuple[int, ...]
    weather_latency_hours: int
    lags: PublishLags

    def node_ids(self, groups: list[str] | None = None) -> list[int]:
        return [n.id for n in self.nodes if groups is None or n.group in groups]

    def node_names(self) -> dict[int, str]:
        return {n.id: n.name for n in self.nodes}


def _hhmm(text: str) -> tuple[int, int]:
    hh, mm = text.split(":")
    return int(hh), int(mm)


def load_settings(config_path: Path | None = None) -> Settings:
    path = config_path or PROJECT_ROOT / "desk.yaml"
    with open(path) as fh:
        cfg = yaml.safe_load(fh)

    nodes = tuple(
        Node(id=int(n["id"]), name=str(n["name"]), group=group)
        for group, items in cfg["nodes"].items()
        for n in items
    )
    stations = tuple(
        Station(key=s["key"], lat=float(s["lat"]), lon=float(s["lon"]), zone=s["zone"])
        for s in cfg["stations"]
    )
    lag_cfg = cfg["publish_lags"]
    lags = PublishLags(
        da_results_local_time=_hhmm(lag_cfg["da_results_local_time"]),
        rt_5min_minutes=int(lag_cfg["rt_5min_minutes"]),
        rt_hourly_minutes=int(lag_cfg["rt_hourly_minutes"]),
        load_metered_days=int(lag_cfg["load_metered_days"]),
        weather_actual_days=int(lag_cfg["weather_actual_days"]),
        gas_daily_days=int(lag_cfg["gas_daily_days"]),
        virtuals_cleared_days=int(lag_cfg["virtuals_cleared_days"]),
        inc_dec_bids_days=int(lag_cfg["inc_dec_bids_days"]),
        demand_bids_days=int(lag_cfg["demand_bids_days"]),
    )
    data_dir = Path(os.getenv("DESK_DATA_DIR", PROJECT_ROOT / "data"))
    return Settings(
        root=PROJECT_ROOT,
        raw_dir=data_dir / "raw",
        db_path=Path(os.getenv("DESK_DB_PATH", data_dir / "db" / "desk.duckdb")),
        pjm_api_key=os.getenv("PJM_API_KEY") or None,
        eia_api_key=os.getenv("EIA_API_KEY") or None,
        nodes=nodes,
        stations=stations,
        weather_variables=tuple(cfg["weather"]["variables"]),
        weather_lead_days=tuple(int(d) for d in cfg["weather"]["lead_days"]),
        weather_latency_hours=int(cfg["weather"]["latency_hours"]),
        lags=lags,
    )
