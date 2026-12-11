import numpy as np
import pytest

from mousescope.analysis import stats as s


def test_nominal_interval_table():
    assert s.nominal_interval_us(125) == 8000
    assert s.nominal_interval_us(1000) == 1000
    assert s.nominal_interval_us(8000) == 125
    assert s.nominal_interval_us(None) is None


def test_whole_window_rate_counts_records_not_intervals():
    assert s.whole_window_rate(1000, 2_000_000_000) == 500.0
    assert s.whole_window_rate(5, 0) is None


def test_rolling_rate_only_full_windows():
    t = np.arange(0, 3_000_000_000, 1_000_000, dtype=np.int64)          # 1 kHz for 3 s
    times, rate = s.rolling_rate(t, 0, 3_000_000_000)
    assert times[0] == pytest.approx(1.0) and times[-1] == pytest.approx(3.0)
    assert np.allclose(rate, 1000.0)
    times, rate = s.rolling_rate(t, 0, 500_000_000)                     # shorter than one window
    assert len(rate) == 0


def test_stationary_time_lowers_whole_rate_and_coverage_reports_it():
    t = np.arange(0, 1_000_000_000, 1_000_000, dtype=np.int64)          # moving for 1 s of 2 s
    moving = np.ones(len(t), bool)
    rate, cov = s.active_motion_rate(t, moving, 0, 2_000_000_000)
    assert rate == pytest.approx(1000.0)
    assert cov == pytest.approx(0.5)
    assert s.whole_window_rate(len(t), 2_000_000_000) == pytest.approx(500.0)


def test_intervals_use_only_individual_pairs_and_keep_zeros():
    t = np.array([0, 1000, 1000, 3000, 3000, 6000], np.int64)
    bn = np.array([1, 1, 1, 2, 2, 1], np.uint16)
    iv = s.individual_intervals(t, bn)
    assert list(iv) == [1000, 0]           # 3000/3000 are a batch, so 3000->6000 is excluded too


def test_interval_stats_against_hand_values():
    iv = np.array([900, 1000, 1100, 1000], np.int64) * 1000             # ns -> 0.9/1.0/1.1/1.0 ms
    st = s.interval_stats(iv)
    assert st["n"] == 4
    assert st["mean_us"] == pytest.approx(1000.0)
    assert st["median_us"] == pytest.approx(1000.0)
    assert st["std_us"] == pytest.approx(np.sqrt((100**2 + 0 + 100**2 + 0) / 4))   # population SD
    assert st["p95_us"] is None            # under 30 samples


def test_histogram_counts_outliers_instead_of_hiding_them():
    us = np.concatenate([np.full(1000, 1000.0), [50000.0]])
    h = s.histogram(us, 1000.0)
    assert h["counts"].sum() + h["below"] + h["above"] == len(us)
    assert h["above"] == 1


def test_quality_rules():
    good = dict(n_analysed=20000, duration_s=20, active_coverage=0.98, n_intervals=19000, individual_share=0.99)
    q = s.assess_quality(good)
    assert q["rate"][0] == "Valid" and q["intervals"][0] == "Valid"
    q = s.assess_quality({**good, "focus_lost": 1})
    assert q["rate"][0] == "Limited"
    q = s.assess_quality({**good, "app_dropped": 3})
    assert q["rate"][0] == "Invalid" and q["intervals"][0] == "Invalid"
    q = s.assess_quality({**good, "individual_share": 0.6})
    assert q["rate"][0] == "Valid" and q["intervals"][0] == "Limited"
    q = s.assess_quality({**good, "n_intervals": 3})
    assert q["intervals"][0] == "Invalid"


def test_pauses_excluded_from_timing_but_counted():
    iv = np.array([1_000_000] * 100 + [2_866_000_000, 150_000_000], np.int64)
    kept, pauses = s.split_pauses(iv, 1000.0)
    assert len(kept) == 100 and pauses == 2
    assert s.pause_threshold_ns(8000.0) == 400_000_000      # 50 x 8 ms at 125 Hz


def test_still_mouse_message_and_low_coverage_limits_intervals():
    q = s.assess_quality(dict(n_analysed=1, duration_s=10, active_coverage=0.01, n_intervals=0, individual_share=1))
    assert "barely moved" in q["rate"][1][0]
    q = s.assess_quality(dict(n_analysed=4000, duration_s=10, active_coverage=0.5, n_intervals=3900,
                              individual_share=0.99, pauses=4))
    assert q["intervals"][0] == "Limited" and "still" in q["intervals"][1][0]
