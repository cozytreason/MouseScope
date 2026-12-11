"""Self-test: facts about this PC and Python that affect measurements."""

from __future__ import annotations

import ctypes
import platform
import struct
import sys
import time

import numpy as np

from ..acquisition import records


def host_timing_floor(samples: int = 20000) -> dict:
    """Back-to-back perf_counter_ns() steps: the practical resolution and jitter of the clock
    in this Python process. Not a mouse measurement."""
    perf = time.perf_counter_ns
    t = np.empty(samples, np.int64)
    for i in range(samples):
        t[i] = perf()
    d = np.diff(t)
    nz = d[d > 0]
    return {"min_step_ns": int(nz.min()) if len(nz) else 0, "median_step_ns": float(np.median(d)),
            "p99_step_ns": float(np.percentile(d, 99)), "max_step_ns": int(d.max())}


def qpc_frequency() -> int | None:
    if sys.platform != "win32":
        return None
    f = ctypes.c_int64(0)
    ok = ctypes.windll.kernel32.QueryPerformanceFrequency(ctypes.byref(f))
    return int(f.value) if ok else None


def windows_build() -> str:
    if sys.platform != "win32":
        return platform.platform()
    v = sys.getwindowsversion()
    return f"Windows {v.major}.{v.minor} build {v.build} ({platform.release()})"


def collect() -> dict:
    ci = time.get_clock_info("perf_counter")
    return {
        "os": windows_build(),
        "python": f"{platform.python_version()} ({struct.calcsize('P') * 8}-bit)",
        "is_64bit": struct.calcsize("P") == 8,
        "clock": f"{ci.implementation}, resolution {ci.resolution * 1e9:.0f} ns, monotonic={ci.monotonic}",
        "qpc_hz": qpc_frequency(),
        "record_size": records.RAW_DTYPE.itemsize,
        "cpu": platform.processor() or platform.machine(),
        "switch_interval_ms": sys.getswitchinterval() * 1000,
        "timing_floor": host_timing_floor(),
    }
