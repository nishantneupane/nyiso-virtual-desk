"""Week 11: the reproduce window and the comparison table are arithmetic, tested here."""

import pandas as pd
import pytest

from nyiso_desk import reproduce as R


def test_window_uses_complete_months_only():
    w = R.window("2026-12-04", months=12, test_months=3)
    assert str(w.start.date()) == "2025-12-01"
    assert str(w.end.date()) == "2026-12-01"
    assert str(w.first_test.date()) == "2026-09-01"
    assert str(w.last_test.date()) == "2026-11-01"
    assert [f"{m:%Y-%m}" for m in w.test_months] == ["2026-09", "2026-10", "2026-11"]
    assert w.training_months == 9
    assert w.dates() == ("2025-12-01", "2026-12-01")


def test_window_on_the_first_of_a_month_ends_at_that_day():
    w = R.window("2027-01-01", months=6, test_months=1)
    assert str(w.end.date()) == "2027-01-01"
    assert str(w.start.date()) == "2026-07-01"
    assert w.test_months == [pd.Timestamp("2026-12-01")]


def test_window_rejects_a_backtest_with_no_history():
    with pytest.raises(ValueError):
        R.window("2026-12-04", months=3, test_months=3)
    with pytest.raises(ValueError):
        R.window("2026-12-04", months=1, test_months=1)


def test_compare_aligns_months_and_adds_a_total():
    short = pd.DataFrame(
        {
            "month": pd.to_datetime(["2026-09-01", "2026-10-01"]),
            "n": [10, 12],
            "mwh": [100.0, 300.0],
            "pnl": [50.0, -30.0],
            "pnl_per_mwh": [0.5, -0.1],
            "hit_rate": [0.6, 0.4],
        }
    )
    ref = pd.DataFrame(
        {
            "month": pd.to_datetime(["2026-08-01", "2026-09-01", "2026-10-01"]),
            "mwh": [500.0, 400.0, 600.0],
            "pnl": [10.0, 200.0, 100.0],
            "pnl_per_mwh": [0.02, 0.5, 1 / 6],
            "hit_rate": [0.5, 0.7, 0.55],
        }
    )
    out = R.compare(short, ref)
    assert out["label"].tolist() == ["Sep 2026", "Oct 2026", "total"]
    sep, total = out.iloc[0], out.iloc[2]
    assert sep["mwh_full"] == 400.0 and sep["pnl_full"] == 200.0
    assert total["mwh"] == 400.0 and total["pnl"] == 20.0
    assert total["pnl_per_mwh"] == pytest.approx(0.05)
    assert total["mwh_full"] == 1000.0 and total["pnl_full"] == 300.0
    assert total["pnl_per_mwh_full"] == pytest.approx(0.3)
    assert pd.isna(total["hit_rate"])


def test_compare_without_a_reference_leaves_the_full_columns_empty():
    short = pd.DataFrame(
        {
            "month": pd.to_datetime(["2026-11-01"]),
            "mwh": [10.0],
            "pnl": [1.0],
            "pnl_per_mwh": [0.1],
            "hit_rate": [1.0],
        }
    )
    out = R.compare(short, R.read_reference(path=R.Path("does-not-exist.csv")))
    assert out["label"].tolist() == ["Nov 2026", "total"]
    assert pd.isna(out.loc[0, "pnl_full"])
    assert pd.isna(out.loc[1, "pnl_per_mwh_full"])
