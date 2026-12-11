"""Button and scroll-wheel observations (brief §24–25).

Hold durations are *observed* intervals between a press record and its release record.
They are not switch debounce time or click latency. Rapid repeats are flagged for a human to
look at; a fast double-click by the user looks exactly the same, so nothing is called a fault.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np

from ..acquisition import records

RAPID_REPEAT_MS = 50.0


@dataclass
class Transition:
    t_ns: int
    button: str
    kind: str              # "down" / "up"
    individual: bool       # timestamp belongs to this record alone


@dataclass
class Press:
    button: str
    t_down_ns: Optional[int]
    t_up_ns: Optional[int]
    hold_ms: Optional[float]
    approximate: bool      # at least one timestamp was a batch timestamp
    note: str = ""


def transitions(ev: np.ndarray) -> list[Transition]:
    sel = ev[(ev["btn"] & records.ANY_BUTTON_MASK) != 0]
    out: list[Transition] = []
    for e in sel:
        b = int(e["btn"])
        for name, (down, up) in records.BUTTON_FLAGS.items():
            # Windows may put a down and an up for the same button in one record: down comes first.
            if b & down:
                out.append(Transition(int(e["t_ns"]), name, "down", int(e["batch_n"]) == 1))
            if b & up:
                out.append(Transition(int(e["t_ns"]), name, "up", int(e["batch_n"]) == 1))
    return out


def pair_presses(trs: list[Transition]) -> list[Press]:
    """Pair each press with the next release of the same button, per button."""
    held: dict[str, Transition] = {}
    out: list[Press] = []
    for t in trs:
        if t.kind == "down":
            if t.button in held:      # two presses without a release in between
                d = held[t.button]
                out.append(Press(t.button, d.t_ns, None, None, False, "pressed again with no release seen"))
            held[t.button] = t
        else:
            d = held.pop(t.button, None)
            if d is None:
                out.append(Press(t.button, None, t.t_ns, None, False,
                                 "release with no press seen (held before recording started?)"))
            else:
                ms = (t.t_ns - d.t_ns) / 1e6
                note = "press and release in the same record" if t.t_ns == d.t_ns and ms == 0 else ""
                out.append(Press(t.button, d.t_ns, t.t_ns, ms, not (d.individual and t.individual), note))
    for d in held.values():
        out.append(Press(d.button, d.t_ns, None, None, False, "still held when recording ended"))
    out.sort(key=lambda p: p.t_down_ns if p.t_down_ns is not None else p.t_up_ns)
    return out


def rapid_repeats(presses: list[Press], threshold_ms: float = RAPID_REPEAT_MS) -> list[tuple[str, int, float]]:
    """(button, t_ns of the second press, gap ms) where a release is followed by another press of the
    same button within threshold. A deliberate double-click also lands here."""
    out = []
    last_up: dict[str, int] = {}
    for p in presses:
        if p.t_down_ns is not None and p.button in last_up:
            gap = (p.t_down_ns - last_up[p.button]) / 1e6
            if 0 <= gap < threshold_ms:
                out.append((p.button, p.t_down_ns, gap))
        if p.t_up_ns is not None:
            last_up[p.button] = p.t_up_ns
    return out


def summary(presses: list[Press]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for name in records.BUTTON_FLAGS:
        ps = [p for p in presses if p.button == name]
        holds = [p.hold_ms for p in ps if p.hold_ms is not None]
        out[name] = {
            "presses": sum(p.t_down_ns is not None for p in ps),
            "releases": sum(p.t_up_ns is not None for p in ps),
            "median_hold_ms": float(np.median(holds)) if holds else None,
            "min_hold_ms": float(min(holds)) if holds else None,
            "unpaired": sum(p.hold_ms is None for p in ps),
        }
    return out


def wheel(ev: np.ndarray) -> dict:
    """Signed wheel deltas per axis. 'Reverse' = records opposite to the dominant direction:
    worth a look when you scrolled one way only, but not proof of a faulty encoder."""
    out = {}
    for axis, flag in (("vertical", records.RI_MOUSE_WHEEL), ("horizontal", records.RI_MOUSE_HWHEEL)):
        sel = ev[(ev["btn"] & flag) != 0]
        d = sel["wheel"].astype(np.int64)
        pos, neg = int((d > 0).sum()), int((d < 0).sum())
        dominant = "positive" if pos >= neg else "negative"
        out[axis] = {
            "records": int(len(d)), "sum": int(d.sum()), "notches_at_120": float(d.sum()) / 120.0,
            "positive_records": pos, "negative_records": neg, "dominant": dominant if len(d) else None,
            "reverse_records": min(pos, neg),
            "values": {int(v): int(c) for v, c in zip(*np.unique(d, return_counts=True))},
            "t_ns": sel["t_ns"].astype(np.int64), "deltas": d,
        }
    return out
