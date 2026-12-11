"""Shared capture plumbing: parsing, device filtering, bounded hand-off and health counters.

Both the real Windows backend and the simulated backend feed raw RAWINPUT bytes through
deliver(), so the simulated mouse exercises exactly the same parser as real input.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import Optional

import numpy as np

from . import records


class CaptureError(RuntimeError):
    pass


@dataclass
class CaptureCounters:
    wakes_with_input: int = 0          # wake-ups that returned at least one record ("batches")
    records_total: int = 0             # every mouse record seen, any device
    records_selected: int = 0          # records from the selected device, handed to the session
    records_other_device: int = 0      # identified records from other mice (excluded)
    records_unidentified: int = 0      # hDevice == 0 (excluded, never guessed)
    malformed_blocks: int = 0          # non-mouse or malformed RAWINPUT blocks
    message_path_records: int = 0      # read through the WM_INPUT fallback instead of the buffer
    app_dropped_records: int = 0       # dropped by MouseScope because its hand-off buffer was full
    read_errors: int = 0
    device_removed: bool = False
    device_events: list = field(default_factory=list)      # (t_ns, "arrival"/"removal", handle)
    batch_sizes: dict = field(default_factory=dict)        # records-per-wake -> count (selected device present)
    max_batch: int = 0
    last_error: str = ""
    identify_counts: dict = field(default_factory=dict)    # handle -> movement records (Identify mode)
    other_devices: dict = field(default_factory=dict)      # handle -> [records, movement records, sum dx, sum dy]

    def copy(self) -> "CaptureCounters":
        c = CaptureCounters(**{k: getattr(self, k) for k in self.__dataclass_fields__})
        c.device_events = list(self.device_events)
        c.batch_sizes = dict(self.batch_sizes)
        c.identify_counts = dict(self.identify_counts)
        c.other_devices = {k: list(v) for k, v in self.other_devices.items()}
        return c


class CaptureBase:
    backend_name = "base"
    simulated = False
    MAX_PENDING_RECORDS = 400_000      # about 16 MB; the UI drains it every 50 ms

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._pending: list[np.ndarray] = []
        self._pending_n = 0
        self._counters = CaptureCounters()
        self._selected: Optional[int] = None
        self._batch_id = 0
        self._thread: Optional[threading.Thread] = None
        self._stop = threading.Event()

    # ---- called by the UI thread ----
    def start(self, selected_handle: Optional[int]) -> None:
        """selected_handle=None means Identify mode: count movement per device, keep no records."""
        raise NotImplementedError

    def stop(self) -> None:
        raise NotImplementedError

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def take(self) -> list[np.ndarray]:
        with self._lock:
            out, self._pending, self._pending_n = self._pending, [], 0
        return out

    def counters(self) -> CaptureCounters:
        with self._lock:
            return self._counters.copy()

    # ---- called by the capture thread ----
    def _reset(self, selected_handle: Optional[int]) -> None:
        with self._lock:
            self._pending, self._pending_n = [], 0
            self._counters = CaptureCounters()
        self._selected = selected_handle
        self._batch_id = 0
        self._stop.clear()

    def deliver(self, raw: np.ndarray, t_ns: int, path: int, malformed: int = 0) -> None:
        n = len(raw)
        c = self._counters
        if n == 0:
            if malformed:
                with self._lock:
                    c.malformed_blocks += malformed
            return
        self._batch_id += 1
        if self._selected is None:           # Identify mode
            counts = records.movement_counts_by_handle(raw)
            with self._lock:
                c.records_total += n
                c.malformed_blocks += malformed
                for h, k in counts.items():
                    c.identify_counts[h] = c.identify_counts.get(h, 0) + k
            return
        ev, n_other, n_unident = records.to_events(raw, t_ns, self._batch_id, n, path, self._selected)
        breakdown = records.other_device_breakdown(raw, self._selected) if (n_other or n_unident) else {}
        with self._lock:
            c.wakes_with_input += 1
            c.records_total += n
            c.records_other_device += n_other
            c.records_unidentified += n_unident
            for h, (k, mv, sx, sy) in breakdown.items():
                acc = c.other_devices.setdefault(h, [0, 0, 0, 0])
                acc[0] += k
                acc[1] += mv
                acc[2] += sx
                acc[3] += sy
            c.malformed_blocks += malformed
            if path == records.PATH_MESSAGE:
                c.message_path_records += n
            if len(ev):
                c.batch_sizes[n] = c.batch_sizes.get(n, 0) + 1
                c.max_batch = max(c.max_batch, n)
                if self._pending_n + len(ev) > self.MAX_PENDING_RECORDS:
                    c.app_dropped_records += len(ev)
                else:
                    self._pending.append(ev)
                    self._pending_n += len(ev)
                    c.records_selected += len(ev)

    def _note_device_event(self, t_ns: int, kind: str, handle: int) -> None:
        with self._lock:
            self._counters.device_events.append((t_ns, kind, handle))
            if kind == "removal" and self._selected is not None and handle == self._selected:
                self._counters.device_removed = True

    def _note_error(self, msg: str) -> None:
        with self._lock:
            self._counters.read_errors += 1
            self._counters.last_error = msg
