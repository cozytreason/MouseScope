"""Movement analysis in the count domain (docs/MEASUREMENT_METHODS.md §7).
Counts are not pixels and not physical distance unless a CPI is applied (then labelled estimated)."""

from __future__ import annotations

from typing import Optional

import numpy as np

from ..acquisition import records

MAX_PLOT_POINTS = 20_000


def relative(ev: np.ndarray) -> np.ndarray:
    """Records with relative movement data (absolute-coordinate records excluded)."""
    return ev[(ev["flags"] & records.MOUSE_MOVE_ABSOLUTE) == 0]


def trajectory(ev: np.ndarray, max_points: int = MAX_PLOT_POINTS) -> tuple[np.ndarray, np.ndarray]:
    """Cumulative X/Y in counts, starting at (0, 0). +x right, +y toward the user (screen-down).
    For drawing only: thinned by a fixed stride when long, always keeping the final point.
    Statistics never use the thinned version."""
    rel = relative(ev)
    x = np.concatenate([[0], np.cumsum(rel["dx"].astype(np.int64))])
    y = np.concatenate([[0], np.cumsum(rel["dy"].astype(np.int64))])
    if len(x) > max_points:
        step = int(np.ceil(len(x) / max_points))
        keep = np.r_[np.arange(0, len(x), step), len(x) - 1]
        x, y = x[keep], y[keep]
    return x, y


def movement_stats(ev: np.ndarray, cpi: Optional[float] = None) -> dict:
    rel = relative(ev)
    dx = rel["dx"].astype(np.int64)
    dy = rel["dy"].astype(np.int64)
    mag = np.sqrt(dx.astype(np.float64) ** 2 + dy.astype(np.float64) ** 2)
    x = np.cumsum(dx)
    y = np.cumsum(dy)
    moving = mag > 0
    out = {
        "records": int(len(rel)), "movement_records": int(moving.sum()),
        "net_dx": int(dx.sum()), "net_dy": int(dy.sum()),
        "net_distance": float(np.hypot(dx.sum(), dy.sum())),
        "path_length": float(mag.sum()),
        "extent_x": (int(min(0, x.min())), int(max(0, x.max()))) if len(x) else (0, 0),
        "extent_y": (int(min(0, y.min())), int(max(0, y.max()))) if len(y) else (0, 0),
        "mean_counts_per_movement_record": float(mag[moving].mean()) if moving.any() else None,
        "max_counts_in_one_record": float(mag.max()) if len(mag) else None,
        "cpi": cpi,
    }
    if cpi and cpi > 0:
        out["est_path_in"] = out["path_length"] / cpi
        out["est_net_in"] = out["net_distance"] / cpi
    return out


def speed_series(ev: np.ndarray, t0: int, t1: int, bin_ms: float = 20.0) -> tuple[np.ndarray, np.ndarray]:
    """Movement rate in counts/s, aggregated over fixed windows (default 20 ms), so delivery-timing
    irregularities don't create artificial per-record speed spikes. Returns (time s, counts/s)."""
    rel = relative(ev)
    bin_ns = int(bin_ms * 1e6)
    nb = int((t1 - t0) // bin_ns) if t1 > t0 else 0
    if nb == 0 or len(rel) == 0:
        return np.empty(0), np.empty(0)
    idx = (rel["t_ns"] - t0) // bin_ns
    ok = (idx >= 0) & (idx < nb)
    mag = np.sqrt(rel["dx"].astype(np.float64) ** 2 + rel["dy"].astype(np.float64) ** 2)
    sums = np.bincount(idx[ok].astype(np.int64), weights=mag[ok], minlength=nb)
    return (np.arange(nb) + 1) * bin_ns / 1e9, sums / (bin_ns / 1e9)
