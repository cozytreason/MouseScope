"""Simulated mouse. Always labelled as simulated; never physical evidence.

It builds genuine 48-byte RAWINPUT records and sends them through the same parser as the
Windows backend. Records "due" since the last wake-up are delivered together, so batching
behaves the way it would for real input arriving faster than the loop wakes.
"""

from __future__ import annotations

import math
import random
import threading
import time
from typing import Optional

import numpy as np

from . import records
from .base import CaptureBase

MOCK_HANDLE = 0x4D4F434B   # "MOCK"


class MockCapture(CaptureBase):
    backend_name = "Simulated (mock)"
    simulated = True

    def __init__(self, rate_hz: float = 1000.0, seed: int = 1234, jitter: float = 0.03,
                 gap_every_s: float = 7.0) -> None:
        super().__init__()
        self.rate_hz = max(1.0, float(rate_hz))
        self.seed = seed
        self.jitter = jitter
        self.gap_every_s = gap_every_s

    def start(self, selected_handle: Optional[int]) -> None:
        if self.running:
            return
        self._reset(selected_handle)
        self._thread = threading.Thread(target=self._run, name="mousescope-mock", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2)
        self._thread = None

    def _run(self) -> None:
        rng = random.Random(self.seed)
        nominal_ns = 1e9 / self.rate_hz
        due = time.perf_counter_ns() + nominal_ns
        phase = 0.0
        next_gap = time.perf_counter_ns() + self.gap_every_s * 1e9
        count = 0
        per_s = int(self.rate_hz)
        while not self._stop.is_set():
            time.sleep(0.0005)
            now = time.perf_counter_ns()
            chunk = []
            while due <= now:
                phase += 2 * math.pi / (self.rate_hz * 0.8)          # one circle every 0.8 s
                dx = int(round(6 * math.cos(phase) + rng.gauss(0, 0.6)))
                dy = int(round(6 * math.sin(phase) + rng.gauss(0, 0.6)))
                count += 1
                k = count % (2 * per_s)                  # every 2 s: a left click (about 90 ms) and one wheel notch down
                btn, wheel = 0, 0
                if k == per_s // 2:
                    btn = 0x0001
                elif k == per_s // 2 + max(1, per_s * 9 // 100):
                    btn = 0x0002
                elif k == per_s + per_s // 3:
                    btn, wheel = records.RI_MOUSE_WHEEL, -120
                chunk.append(records.pack_mouse_record(MOCK_HANDLE, dx, dy, button_flags=btn, button_data=wheel))
                due += nominal_ns * (1 + rng.gauss(0, self.jitter))
                if due > next_gap:                                     # a deliberate 12 ms gap
                    due += 12e6
                    next_gap += self.gap_every_s * 1e9
            if chunk:
                raw = np.frombuffer(b"".join(chunk), records.RAW_DTYPE).copy()
                self.deliver(raw, now, records.PATH_MOCK)
