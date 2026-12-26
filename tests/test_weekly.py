"""Week 10: weekly desk notes written from the live files."""

from datetime import date

import pandas as pd

from nyiso_desk.live import desk as D
from nyiso_desk.live import weekly as W
from tests.test_live import FakeMarket, _two_days


def test_week_arithmetic():
    assert W.week_ending(date(2026, 12, 7)) == date(2026, 12, 13)  # a Monday
    assert W.week_ending(date(2026, 12, 13)) == date(2026, 12, 13)  # the Sunday itself
    days = W.week_days(date(2026, 12, 13))
    assert days[0] == date(2026, 12, 7) and days[-1] == date(2026, 12, 13)


def test_weekly_note_from_two_live_days(tmp_path, monkeypatch):
    paths, d1, d2 = _two_days(tmp_path, monkeypatch)  # Fri 20 and Sat 21 Nov 2026
    da = pd.DataFrame({"zone": ["WEST", "WEST"], "hour": [1, 2], "da": [55.0, 15.0]})
    rt = pd.DataFrame({"zone": ["WEST", "WEST"], "hour": [1, 2], "rt": [40.0, 100.0]})
    D.run_results(
        day=d2,
        root=tmp_path,
        config=D.LiveConfig(),
        force=True,
        market=FakeMarket(da={d1: da}, rt={d1: rt}),
        today=d2,
    )
    cfg = D.LiveConfig(settlement_charge=0.10)
    # The week is not complete on its own Sunday; it is the day after.
    assert W.complete_weeks(paths, date(2026, 11, 22)) == []
    assert W.complete_weeks(paths, date(2026, 11, 23)) == [date(2026, 11, 22)]
    written = W.write_all(paths, today=date(2026, 11, 30), cfg=cfg)
    assert [p.name for p in written] == ["2026-11-22.md", "2026-11-29.md"]
    text = written[0].read_text()
    assert text.startswith("# Desk note, week ending Sunday 22 November 2026")
    assert "placed a sheet on 2 of 7 operating days (4 fell before the desk's first day)" in text
    assert "2 from scheduled runs that finished before the close" in text
    assert "$244 net of charges on 7 MWh over 1 settled day," in text  # 75 + 170 - 7 x 0.1333
    assert "| Fri 2026-11-20 | ok | 4 | 2 |" in text
    assert "| Sat 2026-11-21 | ok | 4 |" in text
    assert "| Mon 2026-11-16 | before start |" in text
    assert "## By zone and side" in text and "| WEST | VS | 1 |" in text
    assert "Consecutive clean days at the end of the week: 2" in text
    # The second week has no sheet at all after the desk started.
    second = written[1].read_text()
    assert "No sheet was placed on any of the 7 operating days" in second
    assert "## Runs" in second and "## The record so far" in second
    # Rewriting unchanged files leaves the note byte-identical.
    before = written[0].stat().st_mtime_ns
    W.write_all(paths, today=date(2026, 11, 30), cfg=cfg)
    assert written[0].stat().st_mtime_ns == before


def test_weekly_note_counts_the_outside_schedulers_runs_as_scheduled(tmp_path, monkeypatch):
    # Since 6 December 2026 the sheets come from an outside scheduler (DESK_TRIGGER=outside-cron),
    # which the dashboard already counts as unattended. The note must agree with it.
    monkeypatch.setenv("DESK_TRIGGER", "outside-cron")
    paths, _, _ = _two_days(tmp_path, monkeypatch)
    written = W.write_all(paths, today=date(2026, 11, 23), cfg=D.LiveConfig())
    text = written[0].read_text()
    assert "2 from scheduled runs that finished before the close" in text
    assert "Consecutive clean days at the end of the week: 2" in text
    assert "outside-cron" not in text  # an unattended trigger is the normal case, not a flag
    assert "| Fri 2026-11-20 | ok | 4 |" in text


def test_record_line_waits_for_day_ten_before_quoting_a_sharpe():
    rec = {
        "days_settled": 8,
        "pnl": 18_992.0,
        "mwh": 14_500.0,
        "pnl_per_mwh": 1.31,
        "hit_rate_days": 0.75,
        "worst_pnl": -20_235.0,
        "max_drawdown": 23_379.0,
        "sharpe": 3.9,
    }
    L: list[str] = []
    W._runs_and_record(L, {"record": rec}, None)
    early = "\n".join(L)
    assert "8 settled days since the desk started" in early and "Sharpe" not in early
    L = []
    W._runs_and_record(L, {"record": {**rec, "days_settled": 10}}, None)
    assert "annualised Sharpe 3.9" in "\n".join(L)
