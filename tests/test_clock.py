import pandas as pd

from nyiso_desk import clock
from nyiso_desk.config import load_settings
from tests.conftest import et


def test_operating_day_hours_dst():
    assert len(clock.operating_day_hours("2026-03-08")) == 23  # spring forward
    assert len(clock.operating_day_hours("2026-11-01")) == 25  # fall back
    assert len(clock.operating_day_hours("2026-07-15")) == 24


def test_hours_are_hour_beginning_and_contiguous():
    hrs = clock.operating_day_hours("2026-11-01")
    diffs = pd.Series(hrs[1:]) - pd.Series(hrs[:-1])
    assert (diffs == pd.Timedelta(hours=1)).all()
    assert hrs[0] == et("2026-11-01 00:00")


def test_da_close_comes_from_config_and_is_wall_clock_on_dst_days():
    assert load_settings().market.da_close == (5, 0)
    # Operating day after spring-forward: close is 05:00 EDT on the DST day itself.
    c = clock.da_close("2026-03-09")
    assert c == et("2026-03-08 05:00")
    assert c.utcoffset() == pd.Timedelta(hours=-4)
    # Operating day after fall-back: close is 05:00 EST.
    c2 = clock.da_close("2026-11-02")
    assert c2 == et("2026-11-01 05:00")
    assert c2.utcoffset() == pd.Timedelta(hours=-5)
    assert clock.da_results("2026-07-15") == et("2026-07-14 11:00")


def test_hour_index_counts_25_on_fall_back():
    hrs = clock.operating_day_hours("2026-11-01")
    idx = [clock.hour_index(h) for h in hrs]
    assert idx == list(range(1, 26))


def test_shift_wall_series_dst():
    s = pd.Series([et("2026-03-09 05:00"), et("2026-03-09 23:00")])
    out = clock.shift_wall_series(s, days=-1, hh=11, mm=0)
    assert list(out) == [et("2026-03-08 11:00"), et("2026-03-08 11:00")]
