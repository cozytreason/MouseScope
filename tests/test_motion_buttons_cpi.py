import numpy as np
import pytest

from mousescope.acquisition import records as r
from mousescope.analysis import buttons as b
from mousescope.analysis import cpi as c
from mousescope.analysis import motion as m


def ev_of(rows):
    """rows: (t_ns, dx, dy, btn, wheel, batch_n[, flags])"""
    ev = np.zeros(len(rows), r.EVENT_DTYPE)
    for i, row in enumerate(rows):
        t, dx, dy, btn, wh, bn = row[:6]
        ev[i]["t_ns"], ev[i]["dx"], ev[i]["dy"], ev[i]["btn"], ev[i]["wheel"], ev[i]["batch_n"] = t, dx, dy, btn, wh, bn
        if len(row) > 6:
            ev[i]["flags"] = row[6]
    return ev


# ---------------- motion
def test_trajectory_accumulates_and_skips_absolute():
    ev = ev_of([(0, 3, 4, 0, 0, 1), (1, -1, 0, 0, 0, 1), (2, 30000, 30000, 0, 0, 1, r.MOUSE_MOVE_ABSOLUTE)])
    x, y = m.trajectory(ev)
    assert list(x) == [0, 3, 2] and list(y) == [0, 4, 4]
    s = m.movement_stats(ev, cpi=1000)
    assert s["net_dx"] == 2 and s["net_dy"] == 4
    assert s["path_length"] == pytest.approx(5 + 1)
    assert s["est_path_in"] == pytest.approx(6 / 1000)


def test_trajectory_thinning_keeps_end_point():
    ev = ev_of([(i, 1, 0, 0, 0, 1) for i in range(50_000)])
    x, _ = m.trajectory(ev, max_points=1000)
    assert len(x) <= 1002 and x[-1] == 50_000


def test_speed_series_uses_windows():
    ev = ev_of([(i * 1_000_000, 10, 0, 0, 0, 1) for i in range(100)])   # 10 counts per ms for 100 ms
    t, v = m.speed_series(ev, 0, 100_000_000, bin_ms=20)
    assert len(v) == 5 and np.allclose(v, 10_000)


# ---------------- buttons
L_DOWN, L_UP = r.BUTTON_FLAGS["Left"]
R_DOWN, R_UP = r.BUTTON_FLAGS["Right"]


def test_press_pairing_hold_and_edge_cases():
    ev = ev_of([
        (0, 0, 0, L_UP, 0, 1),                      # release with no press (held before start)
        (10_000_000, 0, 0, L_DOWN, 0, 1),
        (90_000_000, 0, 0, L_UP, 0, 1),             # 80 ms hold, individual
        (100_000_000, 0, 0, R_DOWN | L_DOWN, 0, 2),  # two buttons in ONE record, batch timestamp
        (150_000_000, 0, 0, R_UP, 0, 1),
    ])
    presses = b.pair_presses(b.transitions(ev))
    left = [p for p in presses if p.button == "Left"]
    assert left[0].t_down_ns is None and "no press" in left[0].note
    assert left[1].hold_ms == pytest.approx(80) and not left[1].approximate
    assert left[2].t_up_ns is None and "still held" in left[2].note
    right = [p for p in presses if p.button == "Right"][0]
    assert right.hold_ms == pytest.approx(50) and right.approximate
    s = b.summary(presses)
    assert s["Left"]["presses"] == 2 and s["Left"]["releases"] == 2 and s["Left"]["unpaired"] == 2


def test_rapid_repeat_flagged_not_judged():
    ev = ev_of([(0, 0, 0, L_DOWN, 0, 1), (60_000_000, 0, 0, L_UP, 0, 1),
                (75_000_000, 0, 0, L_DOWN, 0, 1), (130_000_000, 0, 0, L_UP, 0, 1),
                (900_000_000, 0, 0, L_DOWN, 0, 1), (960_000_000, 0, 0, L_UP, 0, 1)])
    reps = b.rapid_repeats(b.pair_presses(b.transitions(ev)), threshold_ms=50)
    assert len(reps) == 1 and reps[0][0] == "Left" and reps[0][2] == pytest.approx(15)


def test_wheel_signed_and_reverse_count():
    W = r.RI_MOUSE_WHEEL
    ev = ev_of([(i, 0, 0, W, -120, 1) for i in range(9)] + [(10, 0, 0, W, 120, 1)])
    w = b.wheel(ev)["vertical"]
    assert w["sum"] == -960 and w["notches_at_120"] == pytest.approx(-8)
    assert w["dominant"] == "negative" and w["reverse_records"] == 1
    assert b.wheel(ev)["horizontal"]["records"] == 0


# ---------------- CPI
def test_cpi_calculation_matches_hand_values():
    t = c.evaluate(c.Trial(1, "X", 10.0, "cm", net_axis=-6299, net_other=40, configured_cpi=1600))
    assert t.measured_cpi == pytest.approx(6299 * 2.54 / 10)
    assert t.deviation_pct == pytest.approx((6299 * 2.54 / 10 / 1600 - 1) * 100)
    assert t.status == "Valid"
    assert c.ruler_uncertainty_pct(254, "mm", 1.0) == pytest.approx(100 / 254)


def test_cpi_invalid_and_off_axis_trials_kept_with_reasons():
    zero = c.evaluate(c.Trial(1, "X", 0, "cm", 5000, 0, 1600))
    tiny = c.evaluate(c.Trial(2, "X", 10, "cm", 20, 0, 1600))
    drift = c.evaluate(c.Trial(3, "Y", 4, "in", 6400, 640, 1600))
    assert zero.status == "Invalid" and tiny.status == "Invalid"
    assert drift.status == "Check" and "sideways" in drift.reasons[0]
    good = [c.evaluate(c.Trial(i, "X", 4, "in", n, 0, 1600)) for i, n in enumerate([6300, 6400, 6500])]
    s = c.summarize([zero, tiny] + good)
    assert s["n"] == 3 and s["mean"] == pytest.approx(1600)
    assert s["sd"] == pytest.approx(25.0)          # sample SD of 1575/1600/1625
    assert s["deviation_pct"] == pytest.approx(0)
