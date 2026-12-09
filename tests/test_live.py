"""Week 9: the live desk's clock, config, models, clearing, settlement, track record, dashboard."""

import json
from datetime import date

import numpy as np
import pandas as pd
import pytest

from nyiso_desk.live import dashboard as DB
from nyiso_desk.live import desk as D
from nyiso_desk.live.models import (
    available_months,
    load_model,
    missing_features,
    month_of,
    train_month,
)
from nyiso_desk.model.baselines import QUANTILES, qcol
from nyiso_desk.model.features import LOAD_MODEL_FEATURES, build_panel, feature_columns
from nyiso_desk.sim.ladder import BID_COLUMNS
from nyiso_desk.store import Store
from tests.conftest import et

Q = [qcol(a) for a in QUANTILES]


def test_live_config_reads_desk_yaml(tmp_path):
    cfg = D.load_live_config()
    assert cfg.bids_window[1] <= "05:00" and cfg.settlement_charge > 0
    p = tmp_path / "desk.yaml"
    p.write_text("live:\n  window_days: 10\n  bids_window: ['03:00', '04:00']\n")
    c = D.load_live_config(p)
    assert c.window_days == 10 and c.bids_window == ("03:00", "04:00")
    assert c.models_dir == "models"  # defaults fill the rest
    p.write_text("live:\n  nonsense: 1\n")
    with pytest.raises(KeyError):
        D.load_live_config(p)


def test_clock_windows_and_operating_day():
    w = ("03:15", "04:50")
    assert D.in_window(et("2026-12-03 03:30"), w)
    assert D.in_window(et("2026-12-03 03:15"), w)
    assert not D.in_window(et("2026-12-03 04:50"), w)
    assert not D.in_window(et("2026-12-03 02:59"), w)
    assert D.in_window(pd.Timestamp("2026-12-03 08:30", tz="UTC"), w)  # judged on the Eastern clock
    assert D.operating_day_for(et("2026-12-03 03:30")) == date(2026, 12, 4)
    assert D.operating_day_for(et("2026-12-03 23:30")) == date(2026, 12, 4)
    assert month_of("2026-12-15") == pd.Timestamp("2026-12-01")


def _synthetic_panel(n_days=45, seed=0):
    """A small panel with the real key layout, two zones, a load-driven price."""
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n_days):
        day = pd.Timestamp("2026-10-01") + pd.Timedelta(days=i)
        for z_id, z in enumerate(["WEST", "N.Y.C."]):
            for h in range(24):
                temp = 10 + 10 * np.sin(h / 24 * 2 * np.pi) + rng.normal()
                lf = 5000 + 100 * temp + rng.normal(0, 50)
                rows.append(
                    {
                        "zone": z,
                        "zone_id": z_id,
                        "day": day,
                        "hour": h,
                        "interval_start": pd.NaT,
                        "rt": 20 + 0.01 * lf + rng.normal(0, 5),
                        "da": 25 + 0.01 * lf,
                        "load_act": lf + rng.normal(0, 30),
                        "lf": lf,
                        "temp": temp,
                        "x1": rng.normal(),
                    }
                )
    p = pd.DataFrame(rows)
    for c in LOAD_MODEL_FEATURES:
        if c not in p.columns:
            p[c] = 0.0
    p["own_lf"] = p["lf"] + 10.0
    p["own_minus_lf"] = p["own_lf"] - p["lf"]
    return p


def test_train_month_and_predict_round_trip(tmp_path):
    panel = _synthetic_panel()
    folder = train_month(panel, "2026-11", tmp_path / "models", price_rounds=5, load_rounds=5)
    assert folder.name == "2026-11"
    man = json.loads((folder / "manifest.json").read_text())
    assert man["features"] == feature_columns(panel)
    assert man["train_last_day"] == "2026-10-31" and man["price_rows"] == 31 * 48
    assert available_months(tmp_path / "models") == [pd.Timestamp("2026-11-01")]
    model = load_model(tmp_path / "models", "2026-12-15")  # the latest month at or before
    assert model.month == pd.Timestamp("2026-11-01") and model.load is not None
    day = panel[panel["day"] == pd.Timestamp("2026-11-05")].drop(columns=["own_lf", "own_minus_lf"])
    pred = model.predict(day)
    assert len(pred) == 48 and "own_lf" in pred.columns and set(Q) <= set(pred.columns)
    q = pred[Q].to_numpy()
    assert (np.diff(q, axis=1) >= 0).all()  # sorted, so the quantiles cannot cross
    assert pred["q50"].between(30, 130).all()
    with pytest.raises(FileNotFoundError):
        load_model(tmp_path / "models", "2026-10-15")
    assert missing_features(model.with_own_load(day.assign(temp=np.nan)), model.features) == [
        "temp"
    ]
    with pytest.raises(KeyError):
        model.predict(day.drop(columns=["x1"]))


def test_panel_from_an_empty_store_has_every_column():
    p = build_panel(Store(":memory:"), "2026-12-03", "2026-12-04")
    assert len(p) == 11 * 24
    for c in (
        "da_lag1",
        "rt_lag2",
        "lf",
        "temp",
        "temp_dmax",
        "btm_lag1",
        "shadow_ce_lag1",
        "shadow_ext_lag1",
        "vnet_share_lag1",
        "gas_morn_lag1",
        "wind_mw_lag2",
        "n_binding_lag1",
    ):
        assert c in p.columns, c
    assert missing_features(p, ["lf", "da_lag1", "shadow_ce_lag1"]) == ["lf", "da_lag1"]


def _sheet():
    return pd.DataFrame(
        {
            "zone": ["WEST"] * 4,
            "hour": [1, 1, 2, 2],
            "side": ["VS", "VL", "VS", "VL"],
            "level": [0.6, 0.4, 0.9, 0.1],
            "price": [50.0, 40.0, 80.0, 20.0],
            "mw": [5.0, 4.0, 3.0, 2.0],
        }
    )


def _forecasts():
    f = pd.DataFrame({"zone": ["WEST"] * 2, "hour": [1, 2]})
    base = {"q05": 30.0, "q10": 33.0, "q25": 38.0, "q40": 42.0, "q50": 45.0}
    base |= {"q60": 48.0, "q75": 55.0, "q90": 65.0, "q95": 70.0}
    for c, v in base.items():
        f[c] = [v, v + 20.0]
    f["interval_start"] = ""
    f["lf"] = 5000.0
    f["own_lf"] = 5010.0
    return f


def test_clear_sheet_clears_one_side_and_measures_the_money():
    da = pd.DataFrame({"zone": ["WEST", "WEST"], "hour": [1, 2], "da": [55.0, 15.0]})
    mkt = pd.DataFrame(
        {
            "zone": ["WEST", "WEST"],
            "hour": [1, 2],
            "market_vs_mw": [100.0, 50.0],
            "market_vl_mw": [80.0, 40.0],
        }
    )
    r = D.clear_sheet(_sheet(), da, mkt)
    assert r["cleared"].tolist() == [True, False, False, True]
    assert r["mwh"].tolist() == [5.0, 0.0, 0.0, 2.0]
    assert r.loc[0, "in_the_money"] == 5.0 and r.loc[3, "in_the_money"] == 5.0
    assert r.loc[0, "share_of_market"] == pytest.approx(0.05)
    assert r.loc[3, "share_of_market"] == pytest.approx(0.05)
    r2 = D.clear_sheet(_sheet(), da.iloc[:1], None)  # a missing DA hour clears nothing
    assert r2["cleared"].tolist() == [True, False, False, False]
    assert r2["share_of_market"].isna().all()


def test_results_and_settlement_files(tmp_path):
    paths = D.Paths(tmp_path)
    day = date(2026, 12, 4)
    D._write_csv(_sheet(), paths.bids(day))
    D._write_csv(_forecasts(), paths.forecasts(day))
    da = pd.DataFrame({"zone": ["WEST", "WEST"], "hour": [1, 2], "da": [55.0, 15.0]})
    D.write_results(paths, day, da, None)
    assert paths.results(day).exists()
    assert pd.read_csv(paths.forecasts(day))["da"].tolist() == [55.0, 15.0]
    rt = pd.DataFrame({"zone": ["WEST", "WEST"], "hour": [1, 2], "rt": [40.0, 100.0]})
    D.write_settled(paths, day, rt, charge=0.10)
    s = pd.read_csv(paths.settled(day))
    vs = s[(s["side"] == "VS") & (s["hour"] == 1)].iloc[0]  # 5 MW at DA 55, RT 40
    assert vs["pnl_gross"] == 75.0 and vs["pnl"] == pytest.approx(74.5)
    assert vs["pnl_ladder"] == pytest.approx(72.5) and not vs["tail"]
    vl = s[(s["side"] == "VL") & (s["hour"] == 2)].iloc[0]  # 2 MW at DA 15, RT 100 > q95 90
    assert vl["pnl_gross"] == 170.0 and vl["tail"]
    assert s["pnl"].sum() == pytest.approx(74.5 + 170.0 - 0.2)
    assert pd.read_csv(paths.forecasts(day))["rt"].tolist() == [40.0, 100.0]


def _two_days(tmp_path, monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "schedule")
    paths = D.Paths(tmp_path)
    d1, d2 = date(2026, 11, 20), date(2026, 11, 21)
    for d in (d1, d2):
        D._write_csv(_sheet(), paths.bids(d))
        D._write_csv(_forecasts(), paths.forecasts(d))
        D.record_run(
            paths,
            D.RunResult(
                "bids",
                d,
                "ok",
                "4 steps",
                et(f"{d - pd.Timedelta(days=1):%Y-%m-%d} 03:31"),
                et(f"{d - pd.Timedelta(days=1):%Y-%m-%d} 03:36"),
                model_month="2026-11",
                n_bids=4,
                before_close=True,
            ),
        )
    return paths, d1, d2


class FakeMarket:
    def __init__(self, da, rt):
        self.da, self.rt = da, rt

    def da_prices(self, day):
        return self.da.get(day)

    def rt_hourly(self, day):
        return self.rt.get(day)

    def scheduled_virtuals(self, day):
        return None


def test_run_results_records_settles_waits_and_builds_the_dashboard(tmp_path, monkeypatch):
    paths, d1, d2 = _two_days(tmp_path, monkeypatch)
    da = pd.DataFrame({"zone": ["WEST", "WEST"], "hour": [1, 2], "da": [55.0, 15.0]})
    rt = pd.DataFrame({"zone": ["WEST", "WEST"], "hour": [1, 2], "rt": [40.0, 100.0]})
    market = FakeMarket(da={d1: da}, rt={d1: rt})
    r = D.run_results(
        day=d2, root=tmp_path, config=D.LiveConfig(), force=True, market=market, today=d2
    )
    assert r.status == "waiting" and "not posted" in r.detail
    assert paths.results(d1).exists() and paths.settled(d1).exists()
    assert not paths.results(d2).exists()
    t = DB.track_record(paths)
    assert len(t) == 2 and bool(t.loc[0, "settled"]) and not bool(t.loc[1, "settled"])
    assert t.loc[0, "pnl"] == pytest.approx(
        74.5 + 170.0 - 0.2 * (0.1333 / 0.10) * 0 + (0.1333 - 0.10) * 0, abs=1.0
    )
    assert t.loc[0, "n_cleared"] == 2 and t.loc[0, "coverage90"] == 0.5
    assert DB.clean_streak(t) == 2
    text = paths.readme.read_text()
    assert "2 of 5" in text and "| 2026-11-21 |" in text and "Track record" in text
    assert paths.track.exists() and (paths.figures / "L1-cumulative-pnl.png").exists()
    assert (paths.figures / "L4-latest-day.png").exists()
    runs = pd.read_csv(paths.runs)
    assert runs.iloc[-1]["job"] == "results" and runs.iloc[-1]["status"] == "waiting"


def test_run_bids_stands_down_without_feeds_and_skips_an_existing_sheet(tmp_path, monkeypatch):
    from nyiso_desk.live import feeds as F

    monkeypatch.setattr(
        F.LiveStore, "pull", lambda self, day, log=None: pd.DataFrame(columns=F.FEED_COLUMNS)
    )
    train_month(_synthetic_panel(), "2026-12", tmp_path / "models", price_rounds=3, load_rounds=3)
    root = tmp_path / "root"
    kw = {
        "root": root,
        "config": D.LiveConfig(),
        "store_path": tmp_path / "live.duckdb",
        "models_dir": tmp_path / "models",
    }
    r = D.run_bids(day="2026-12-04", force=True, **kw)
    assert r.status == "stand_down" and r.alert.startswith("Live desk")
    assert "required features missing" in r.detail and r.model_month == "2026-12"
    paths = D.Paths(root)
    sheet = pd.read_csv(paths.bids("2026-12-04"))
    assert sheet.empty and list(sheet.columns) == BID_COLUMNS
    assert paths.feeds("2026-12-04").exists()
    assert pd.read_csv(paths.runs).iloc[-1]["status"] == "stand_down"
    assert D.run_bids(day="2026-12-04", force=False, **kw).status == "skip"


def test_github_output_and_forecast_sheet(tmp_path, monkeypatch):
    out = tmp_path / "out.txt"
    monkeypatch.setenv("GITHUB_OUTPUT", str(out))
    r = D.RunResult("bids", date(2026, 12, 4), "late", "a\nb", et("2026-12-03 05:10"), alert="x")
    r.github_output()
    text = out.read_text()
    assert "status=late\n" in text and "day=2026-12-04\n" in text and "detail=a b\n" in text
    pred = pd.DataFrame({"zone": ["WEST"] * 2, "hour": [0, 23], "lf": [1.0, 2.0]})
    for c in Q:
        pred[c] = 1.0
    f = D.forecast_sheet(pred, date(2026, 11, 1))  # the 25-hour day: hour 1 maps to its first copy
    assert list(f.columns) == D.FORECAST_COLUMNS and f["interval_start"].notna().all()
    assert f.loc[f["hour"] == 23, "interval_start"].iloc[0] == et("2026-11-01 23:00")


def test_clean_streak_counts_unattended_runs_only():
    t = pd.DataFrame(
        {
            "day": [date(2026, 12, 1), date(2026, 12, 2), date(2026, 12, 3), date(2026, 12, 4)],
            "status": ["ok", "ok", "ok", "ok"],
            "before_close": [True, True, True, True],
            "trigger": ["workflow_dispatch", "schedule", "outside-cron", "schedule"],
        }
    )
    assert DB.clean_streak(t) == 3
    t.loc[3, "trigger"] = "workflow_dispatch"
    assert DB.clean_streak(t) == 0


def test_trigger_names_the_outside_scheduler(monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "workflow_dispatch")
    monkeypatch.delenv("DESK_TRIGGER", raising=False)
    assert D.trigger() == "workflow_dispatch"
    monkeypatch.setenv("DESK_TRIGGER", "outside-cron")
    assert D.trigger() == "outside-cron"
    monkeypatch.setenv("DESK_TRIGGER", "")
    assert D.trigger() == "workflow_dispatch"


def test_money_formatters_never_print_a_negative_zero():
    from nyiso_desk.live.weekly import _pm

    assert DB._money(-0.0) == "$0" and DB._money(-0.4) == "$0" and DB._money(-0.6) == "$-1"
    assert DB._money(5764.5) == "$5,764" and DB._money(None) == "" and DB._money(float("nan")) == ""
    assert _pm(-0.0) == "$0" and _pm(-0.4) == "$0" and _pm(-0.6) == "-$1"
    assert _pm(1234.4) == "$1,234"
    assert _pm(-0.004, "{:,.2f}") == "$0.00" and _pm(-0.4, "{:,.2f}") == "-$0.40"
