"""CPI calibration from guided ruler trials (brief §23, MEASUREMENT_METHODS §7).

Measured CPI = |net counts along the test axis| / distance in inches.
Only net displacement along the chosen axis is used, never the summed vector length.
Trials are kept even when flagged; nothing is dropped for disagreeing with expectations.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import numpy as np

CM_PER_INCH = 2.54
MIN_COUNTS = 100
OFF_AXIS_WARN = 0.05
OFF_AXIS_INVALID = 0.15


@dataclass
class Trial:
    number: int
    axis: str                     # "X" or "Y"
    distance: float
    unit: str                     # "cm" / "in" / "mm"
    net_axis: int                 # net counts along the test axis
    net_other: int                # net counts on the other axis
    configured_cpi: Optional[float]
    measured_cpi: Optional[float] = None
    deviation_pct: Optional[float] = None
    off_axis: Optional[float] = None
    status: str = "Valid"         # Valid / Check / Invalid
    reasons: list = field(default_factory=list)
    excluded: bool = False        # user choice; kept and listed with its reason


def to_inches(distance: float, unit: str) -> float:
    return {"in": distance, "cm": distance / CM_PER_INCH, "mm": distance / (10 * CM_PER_INCH)}[unit]


def evaluate(t: Trial) -> Trial:
    t.reasons = []
    inches = to_inches(t.distance, t.unit) if t.distance > 0 else 0.0
    if inches <= 0:
        t.status, t.reasons = "Invalid", ["distance must be greater than zero"]
        return t
    a = abs(t.net_axis)
    t.measured_cpi = a / inches
    t.off_axis = abs(t.net_other) / a if a else None
    if t.configured_cpi:
        t.deviation_pct = (t.measured_cpi / t.configured_cpi - 1) * 100
    if a < MIN_COUNTS:
        t.status = "Invalid"
        t.reasons.append(f"only {a} counts along the {t.axis} axis (need {MIN_COUNTS}+)")
    elif t.off_axis is not None and t.off_axis > OFF_AXIS_INVALID:
        t.status = "Invalid"
        t.reasons.append(f"moved {t.off_axis:.0%} sideways (mouse not kept on the line)")
    elif t.off_axis is not None and t.off_axis > OFF_AXIS_WARN:
        t.status = "Check"
        t.reasons.append(f"moved {t.off_axis:.0%} sideways")
    return t


def ruler_uncertainty_pct(distance: float, unit: str, ruler_error_mm: float) -> Optional[float]:
    """Lower bound from the ruler alone: δd / d. Hand alignment adds more."""
    d_mm = to_inches(distance, unit) * 25.4
    return 100.0 * ruler_error_mm / d_mm if d_mm > 0 else None


def summarize(trials: list[Trial]) -> Optional[dict]:
    used = [t for t in trials if t.status != "Invalid" and not t.excluded and t.measured_cpi]
    if not used:
        return None
    v = np.array([t.measured_cpi for t in used])
    out = {
        "n": len(v), "mean": float(v.mean()), "median": float(np.median(v)),
        "sd": float(v.std(ddof=1)) if len(v) > 1 else None,    # sample SD across repeated trials
        "min": float(v.min()), "max": float(v.max()),
        "spread_pct": float((v.max() - v.min()) / v.mean() * 100) if v.mean() else None,
        "configured": used[0].configured_cpi,
    }
    out["deviation_pct"] = (out["mean"] / out["configured"] - 1) * 100 if out["configured"] else None
    return out
