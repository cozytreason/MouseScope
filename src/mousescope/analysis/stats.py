"""Statistics on observed records. Pure NumPy, no UI, no I/O.
Every formula here is defined in docs/MEASUREMENT_METHODS.md (methodology MSM-0.1)."""

from __future__ import annotations

from typing import Optional

import numpy as np

MIN_INTERVALS_FOR_PERCENTILES = 30
MIN_INTERVALS_FOR_VALID = 1000
GAP_FACTOR = 4.0


def nominal_interval_us(configured_rate_hz: Optional[float]) -> Optional[float]:
    return 1_000_000.0 / configured_rate_hz if configured_rate_hz else None


def whole_window_rate(n_records: int, duration_ns: int) -> Optional[float]:
    """Records in the analysed window / window length (stationary time included on purpose)."""
    return n_records / (duration_ns / 1e9) if duration_ns > 0 else None


def rolling_rate(t_ns: np.ndarray, t0: int, t1: int, bin_ms: float = 100.0,
                 window_bins: int = 10) -> tuple[np.ndarray, np.ndarray]:
    """Rate over a sliding window (default 1 s) stepped every bin (default 100 ms).
    Only complete windows are returned; a bin with no records is a real 0, not a gap."""
    bin_ns = int(bin_ms * 1e6)
    nb = int((t1 - t0) // bin_ns) if t1 > t0 else 0
    if nb < window_bins:
        return np.empty(0), np.empty(0)
    idx = (t_ns - t0) // bin_ns
    idx = idx[(idx >= 0) & (idx < nb)].astype(np.int64)
    counts = np.bincount(idx, minlength=nb)
    cs = np.concatenate([[0], np.cumsum(counts)])
    win = cs[window_bins:] - cs[:-window_bins]
    rate = win / (window_bins * bin_ns / 1e9)
    times = np.arange(window_bins, nb + 1) * bin_ns / 1e9
    return times, rate


def active_motion_rate(t_ns: np.ndarray, moving: np.ndarray, t0: int, t1: int,
                       bin_ms: float = 100.0) -> tuple[Optional[float], float]:
    """(rate over bins containing movement, share of bins that contained movement)."""
    bin_ns = int(bin_ms * 1e6)
    nb = int((t1 - t0) // bin_ns) if t1 > t0 else 0
    if nb == 0:
        return None, 0.0
    idx = (t_ns - t0) // bin_ns
    ok = (idx >= 0) & (idx < nb)
    all_counts = np.bincount(idx[ok].astype(np.int64), minlength=nb)
    mov_counts = np.bincount(idx[ok & moving].astype(np.int64), minlength=nb)
    active = mov_counts > 0
    k = int(active.sum())
    if k == 0:
        return None, 0.0
    return all_counts[active].sum() / (k * bin_ns / 1e9), k / nb


def individual_intervals(t_ns: np.ndarray, batch_n: np.ndarray) -> np.ndarray:
    """Intervals (ns) between consecutive records that BOTH have individual timestamps.
    Zero intervals are kept as zero. Batch records never contribute."""
    if len(t_ns) < 2:
        return np.empty(0, np.int64)
    ok = batch_n == 1
    pair = ok[1:] & ok[:-1]
    return np.diff(t_ns.astype(np.int64))[pair]


def pause_threshold_ns(nominal_us: Optional[float]) -> int:
    """Intervals longer than this are pauses in movement, not delivery timing: max(100 ms, 50 x nominal)."""
    return int(max(100_000_000, 50 * nominal_us * 1000 if nominal_us else 0))


def split_pauses(iv_ns: np.ndarray, nominal_us: Optional[float]) -> tuple[np.ndarray, int]:
    """(intervals used for timing statistics, number of pauses excluded and reported separately)."""
    thr = pause_threshold_ns(nominal_us)
    keep = iv_ns <= thr
    return iv_ns[keep], int((~keep).sum())


def interval_stats(iv_ns: np.ndarray) -> Optional[dict]:
    n = len(iv_ns)
    if n == 0:
        return None
    us = iv_ns.astype(np.float64) / 1000.0
    mean = float(us.mean())
    med = float(np.median(us))
    out = {
        "n": n, "mean_us": mean, "median_us": med, "min_us": float(us.min()), "max_us": float(us.max()),
        "std_us": float(us.std(ddof=0)),            # population SD (descriptive)
        "mad_us": float(np.median(np.abs(us - med))),
        "cv": float(us.std(ddof=0) / mean) if mean > 0 else None,
        "zero_intervals": int((iv_ns == 0).sum()),
        "p95_us": None, "p99_us": None, "iqr_us": None,
    }
    if n >= MIN_INTERVALS_FOR_PERCENTILES:
        q1, q3, p95, p99 = np.percentile(us, [25, 75, 95, 99])   # linear interpolation
        out.update(p95_us=float(p95), p99_us=float(p99), iqr_us=float(q3 - q1))
    return out


def histogram(us: np.ndarray, nominal_us: Optional[float], bins: int = 60) -> dict:
    """Histogram of intervals (µs). Values outside the plotted range are counted, never hidden."""
    if len(us) == 0:
        return {"edges": np.empty(0), "counts": np.empty(0), "below": 0, "above": 0, "lo": 0, "hi": 0}
    p1, p99 = np.percentile(us, [1, 99])
    if nominal_us:
        lo, hi = min(0.7 * nominal_us, p1), max(1.3 * nominal_us, p99)
    else:
        lo, hi = p1, p99
    lo = max(0.0, float(lo))
    if hi <= lo:
        hi = lo + 1.0
    inside = (us >= lo) & (us < hi)
    counts, edges = np.histogram(us[inside], bins=bins, range=(lo, hi))
    return {"edges": edges, "counts": counts, "below": int((us < lo).sum()),
            "above": int((us >= hi).sum()), "lo": lo, "hi": hi}


def longest_delivery_gap_ns(t_ns: np.ndarray) -> Optional[int]:
    """Largest gap between successive observation times (batch timestamps included: the gap
    between two wake-ups that delivered records is a real observation)."""
    if len(t_ns) < 2:
        return None
    u = np.unique(t_ns)
    return int(np.diff(u).max()) if len(u) > 1 else 0


def assess_quality(s: dict) -> dict:
    """Per-metric quality: {metric: (class, [reasons])}. Capture quality is not mouse quality."""
    hard = []
    if s.get("device_removed"):
        hard.append("selected mouse was disconnected")
    if s.get("app_dropped", 0) > 0:
        hard.append(f"MouseScope dropped {s['app_dropped']} records (buffer full)")
    soft = []
    if s.get("focus_lost"):
        soft.append("MouseScope lost focus (Windows 11 may throttle background input)")
    if s.get("stopped_early"):
        soft.append("stopped before the chosen duration")

    rate_cls, rate_r = "Valid", []
    still = s.get("n_analysed", 0) < 10 and s.get("active_coverage", 0) < 0.05
    if hard or s.get("n_analysed", 0) < 10 or s.get("duration_s", 0) < 1:
        rate_cls = "Invalid"
        rate_r = hard + ([] if s.get("n_analysed", 0) >= 10 else
                         ["the mouse barely moved, so there is nothing to measure" if still else "fewer than 10 records"]) \
            + ([] if s.get("duration_s", 0) >= 1 else ["analysed window under 1 s"])
    else:
        lim = list(soft)
        if s.get("active_coverage", 0) < 0.9:
            lim.append(f"mouse moving in only {s.get('active_coverage', 0):.0%} of the window")
        if s.get("duration_s", 0) < 5:
            lim.append("analysed window under 5 s")
        if lim:
            rate_cls, rate_r = "Limited", lim

    n_iv = s.get("n_intervals", 0)
    share = s.get("individual_share", 0.0)
    iv_cls, iv_r = "Valid", []
    if hard or n_iv < MIN_INTERVALS_FOR_PERCENTILES:
        iv_cls = "Invalid"
        iv_r = hard + ([] if n_iv >= MIN_INTERVALS_FOR_PERCENTILES else
                       [f"only {n_iv} individually timestamped intervals (need {MIN_INTERVALS_FOR_PERCENTILES}+)"])
    else:
        lim = list(soft)
        if s.get("active_coverage", 1.0) < 0.9:
            lim.append(f"mouse still for {1 - s.get('active_coverage', 0):.0%} of the test "
                       f"({s.get('pauses', 0)} pauses excluded)")
        if share < 0.95:
            lim.append(f"{1 - share:.0%} of records arrived in batches and are excluded")
        if n_iv < MIN_INTERVALS_FOR_VALID:
            lim.append(f"fewer than {MIN_INTERVALS_FOR_VALID} intervals")
        if lim:
            iv_cls, iv_r = "Limited", lim
    return {"rate": (rate_cls, rate_r), "intervals": (iv_cls, iv_r)}
