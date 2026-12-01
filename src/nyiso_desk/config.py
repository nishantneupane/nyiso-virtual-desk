"""Project settings: market clock, paths, API keys, followed zones and weather stations.

Everything a module needs to know about *where* data lives and *when* it is assumed public is
read from desk.yaml and the environment, never hard-coded elsewhere.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env", override=False)
DEFAULT_CONFIG = PROJECT_ROOT / "desk.yaml"


def _hhmm(text: str) -> tuple[int, int]:
    hh, mm = str(text).split(":")
    return int(hh), int(mm)


def _read_yaml(path: Path) -> dict:
    with open(path) as fh:
        return yaml.safe_load(fh)


def _market_timezone() -> str:
    try:
        return str(_read_yaml(DEFAULT_CONFIG)["market"]["timezone"])
    except Exception:  # noqa: BLE001 - config may be absent in odd environments
        return "America/New_York"


TZ = _market_timezone()


@dataclass(frozen=True)
class MarketConfig:
    name: str
    timezone: str
    da_close: tuple[int, int]
    da_results: tuple[int, int]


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
    rt_5min_minutes: int
    rt_hourly_minutes: int
    load_actual_minutes: int
    weather_actual_days: int
    gas_daily_days: int


@dataclass(frozen=True)
class Settings:
    root: Path
    raw_dir: Path
    db_path: Path
    eia_api_key: str | None
    market: MarketConfig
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

    def node_id_by_name(self) -> dict[str, int]:
        return {n.name.upper(): n.id for n in self.nodes}


@lru_cache(maxsize=4)
def load_settings(config_path: Path | None = None) -> Settings:
    cfg = _read_yaml(config_path or DEFAULT_CONFIG)
    m = cfg["market"]
    market = MarketConfig(
        name=str(m["name"]),
        timezone=str(m["timezone"]),
        da_close=_hhmm(m["da_close"]),
        da_results=_hhmm(m["da_results"]),
    )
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
        rt_5min_minutes=int(lag_cfg["rt_5min_minutes"]),
        rt_hourly_minutes=int(lag_cfg["rt_hourly_minutes"]),
        load_actual_minutes=int(lag_cfg["load_actual_minutes"]),
        weather_actual_days=int(lag_cfg["weather_actual_days"]),
        gas_daily_days=int(lag_cfg["gas_daily_days"]),
    )
    data_dir = Path(os.getenv("DESK_DATA_DIR", PROJECT_ROOT / "data"))
    return Settings(
        root=PROJECT_ROOT,
        raw_dir=data_dir / "raw",
        db_path=Path(os.getenv("DESK_DB_PATH", data_dir / "db" / "desk.duckdb")),
        eia_api_key=os.getenv("EIA_API_KEY") or None,
        market=market,
        nodes=nodes,
        stations=stations,
        weather_variables=tuple(cfg["weather"]["variables"]),
        weather_lead_days=tuple(int(d) for d in cfg["weather"]["lead_days"]),
        weather_latency_hours=int(cfg["weather"]["latency_hours"]),
        lags=lags,
    )
