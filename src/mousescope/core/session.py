"""A recording session: its configuration, its observed records, and its summary."""

from __future__ import annotations

import csv
import datetime as dt
from dataclasses import dataclass, field
from typing import Optional

import numpy as np

from .. import __version__
from ..acquisition import records
from ..acquisition.device_discovery import MouseDevice
from ..analysis import stats

METHODOLOGY = "MSM-0.1"


@dataclass
class SessionConfig:
    device: MouseDevice
    configured_rate_hz: Optional[int]        # user-specified (from Synapse); None = not stated
    duration_s: Optional[float]              # None = until stopped
    warmup_s: float
    backend: str
    simulated: bool
    purpose: str = "test"                    # "test" (Overview) or "cpi" (one CPI calibration trial)


@dataclass
class Session:
    config: SessionConfig
    started_wall: str = field(default_factory=lambda: dt.datetime.now().astimezone().isoformat(timespec="seconds"))
    t_start_ns: int = 0
    t_stop_ns: Optional[int] = None
    state: str = "Recording"                 # Recording / Complete / Interrupted / Cancelled
    focus_events: list = field(default_factory=list)   # (t_ns, active: bool)
    notes: list = field(default_factory=list)
    _chunks: list = field(default_factory=list)
    _events: np.ndarray = field(default_factory=lambda: np.empty(0, records.EVENT_DTYPE))

    # ---- recording ----
    def add(self, chunks: list) -> None:
        if chunks:
            self._chunks.extend(chunks)

    def events(self) -> np.ndarray:
        if self._chunks:
            self._events = np.concatenate([self._events] + self._chunks)
            self._chunks = []
        return self._events

    def focus(self, t_ns: int, active: bool) -> None:
        self.focus_events.append((t_ns, active))

    def stop(self, t_ns: int, state: str = "Complete") -> None:
        if self.t_stop_ns is None:
            self.t_stop_ns = t_ns
            self.state = state

    # ---- analysis ----
    @property
    def analysis_start_ns(self) -> int:
        return self.t_start_ns + int(self.config.warmup_s * 1e9)

    def end_ns(self, now_ns: int) -> int:
        return self.t_stop_ns if self.t_stop_ns is not None else now_ns

    def focus_lost_during(self, t0: int, t1: int) -> int:
        """Number of focus losses inside [t0, t1] (losing focus before t0 and not regaining counts too)."""
        lost, active = 0, True
        for t, a in self.focus_events:
            if t <= t0:
                active = a
            elif t <= t1 and not a:
                lost += 1
        return lost + (0 if active else 1)

    def focus_split(self, t_ns: np.ndarray, t0: int, t1: int) -> dict:
        """Records and time while MouseScope was in front vs in the background."""
        bounds, active = [], True
        for t, a in sorted(self.focus_events):
            if t <= t0:
                active = a
        cur, state = t0, active
        for t, a in sorted(self.focus_events):
            if t0 < t < t1 and a != state:
                bounds.append((cur, t, state))
                cur, state = t, a
        bounds.append((cur, t1, state))
        out = {True: [0, 0], False: [0, 0]}
        for a, b, st in bounds:
            out[st][0] += int(((t_ns >= a) & (t_ns < b)).sum())
            out[st][1] += b - a
        rate = lambda n, d: n / (d / 1e9) if d > 0 else None  # noqa: E731
        return {"focused_s": out[True][1] / 1e9, "focused_rate": rate(*out[True]),
                "background_s": out[False][1] / 1e9, "background_rate": rate(*out[False])}

    def summary(self, now_ns: int, counters=None) -> dict:
        ev = self.events()
        t0, t1 = self.analysis_start_ns, self.end_ns(now_ns)
        dur_ns = max(0, t1 - t0)
        sel = ev[(ev["t_ns"] >= t0) & (ev["t_ns"] <= t1)]
        warm = int((ev["t_ns"] < t0).sum())
        absolute = (sel["flags"] & records.MOUSE_MOVE_ABSOLUTE) != 0
        moving = (~absolute) & ((sel["dx"] != 0) | (sel["dy"] != 0))
        act_rate, coverage = stats.active_motion_rate(sel["t_ns"], moving, t0, t1)
        nominal_pre = stats.nominal_interval_us(self.config.configured_rate_hz)
        iv, pauses = stats.split_pauses(stats.individual_intervals(sel["t_ns"], sel["batch_n"]), nominal_pre)
        indiv = float((sel["batch_n"] == 1).mean()) if len(sel) else 0.0
        nominal = stats.nominal_interval_us(self.config.configured_rate_hz)
        gap = stats.longest_delivery_gap_ns(sel["t_ns"])
        rel = sel[~absolute]
        buttons = {}
        for name, (down, up) in records.BUTTON_FLAGS.items():
            buttons[name] = (int(((sel["btn"] & down) != 0).sum()), int(((sel["btn"] & up) != 0).sum()))
        vw = sel[(sel["btn"] & records.RI_MOUSE_WHEEL) != 0]["wheel"]
        hw = sel[(sel["btn"] & records.RI_MOUSE_HWHEEL) != 0]["wheel"]
        expected = self.config.duration_s
        s = {
            "n_total": int(len(ev)), "n_warmup": warm, "n_analysed": int(len(sel)),
            "n_movement": int(moving.sum()), "n_absolute": int(absolute.sum()),
            "duration_s": dur_ns / 1e9,
            "rate_hz": stats.whole_window_rate(len(sel), dur_ns),
            "active_rate_hz": act_rate, "active_coverage": coverage,
            "individual_share": indiv, "n_intervals": int(len(iv)), "pauses": pauses,
            "pause_threshold_ms": stats.pause_threshold_ns(nominal_pre) / 1e6,
            "intervals": stats.interval_stats(iv),
            "gaps_over_4x": int((iv > stats.GAP_FACTOR * nominal * 1000).sum()) if nominal and len(iv) else 0,
            "longest_gap_us": gap / 1000 if gap is not None else None,
            "nominal_us": nominal,
            "sum_dx": int(rel["dx"].sum()), "sum_dy": int(rel["dy"].sum()),
            "path_counts": {int(k): int(v) for k, v in zip(*np.unique(sel["path"], return_counts=True))},
            "buttons": buttons,
            "wheel_v": (int(len(vw)), int(vw.sum()), sorted({int(x) for x in vw})[:8]),
            "wheel_h": (int(len(hw)), int(hw.sum()), sorted({int(x) for x in hw})[:8]),
            "focus_lost": self.focus_lost_during(t0, t1),
            "stopped_early": bool(self.t_stop_ns is not None and expected and
                                  (self.t_stop_ns - self.t_start_ns) / 1e9 < expected + self.config.warmup_s - 0.05),
            "device_removed": bool(counters.device_removed) if counters else False,
            "app_dropped": int(counters.app_dropped_records) if counters else 0,
        }
        s["focus_split"] = self.focus_split(sel["t_ns"], t0, t1)
        s["quality"] = stats.assess_quality(s)
        s["_iv_ns"] = iv
        s["_sel"] = sel
        s["_t0"], s["_t1"] = t0, t1
        return s

    # ---- output ----
    def report_text(self, s: dict, counters, env: dict, names: Optional[dict] = None) -> str:
        names = names or {}
        c, d = self.config, self.config.device
        fmt = lambda v, f="{:,.1f}": "n/a" if v is None else f.format(v)  # noqa: E731
        q = s["quality"]
        lines = [
            "## MouseScope session report",
            "",
            f"- MouseScope {__version__}, methodology {METHODOLOGY}, backend: {c.backend}",
            f"- Started: {self.started_wall}; state: **{self.state}**",
        ]
        if c.simulated:
            lines.append("- **SIMULATED DATA: not a physical measurement**")
        lines += [
            f"- Mouse: {d.name} ({d.usb_id}{', ' + d.interface if d.interface else ''}); connection: {d.connection}",
            f"- Configured polling rate (user-specified): {fmt(c.configured_rate_hz, '{:,} Hz')}; "
            f"nominal interval {fmt(s['nominal_us'], '{:,.1f} µs')}",
            f"- Analysed window: {s['duration_s']:.2f} s after {c.warmup_s:g} s warm-up "
            f"({s['n_warmup']} warm-up records kept, not analysed)",
            f"- System: {env.get('os')}; Python {env.get('python')}; QPC {fmt(env.get('qpc_hz'), '{:,} Hz')}",
            "",
            "### Observed event rate",
            f"- Whole window: **{fmt(s['rate_hz'], '{:,.1f} Hz')}** ({s['n_analysed']:,} records) "
            f"— quality: {q['rate'][0]}{': ' + '; '.join(q['rate'][1]) if q['rate'][1] else ''}",
            f"- Active-motion: {fmt(s['active_rate_hz'], '{:,.1f} Hz')} over {s['active_coverage']:.0%} of the window",
            f"- Movement records: {s['n_movement']:,}; absolute-coordinate records: {s['n_absolute']}",
        ]
        fs = s["focus_split"]
        if fs["background_s"] > 0:
            lines.append(f"- While MouseScope was in front: {fmt(fs['focused_rate'], '{:,.1f} Hz')} over "
                         f"{fs['focused_s']:.1f} s · in the background: {fmt(fs['background_rate'], '{:,.1f} Hz')} over "
                         f"{fs['background_s']:.1f} s (Windows 11 limits background raw mouse input)")
        lines += [
            "",
            "### Observed delivery intervals (software timestamps, not USB timing)",
            f"- Records with individual timestamps: {s['individual_share']:.1%}; intervals used: {s['n_intervals']:,} "
            f"— quality: {q['intervals'][0]}{': ' + '; '.join(q['intervals'][1]) if q['intervals'][1] else ''}",
        ]
        st = s["intervals"]
        if st:
            lines.append(f"- Mean {st['mean_us']:,.1f} µs · median {st['median_us']:,.1f} · SD {st['std_us']:,.1f} · "
                         f"min {st['min_us']:,.1f} · max {st['max_us']:,.1f} · P95 {fmt(st['p95_us'])} · "
                         f"P99 {fmt(st['p99_us'])} · zero intervals {st['zero_intervals']}")
        lines += [
            f"- Longest gap between deliveries: {fmt(s['longest_gap_us'], '{:,.0f} µs')}; "
            f"intervals > 4× nominal: {s['gaps_over_4x']}; pauses over {s['pause_threshold_ms']:,.0f} ms "
            f"(mouse not moving, excluded from timing): {s['pauses']}",
            "",
            "### Capture health",
            f"- Records seen (all mice): {counters.records_total:,}; this mouse: {counters.records_selected:,}; "
            f"other mice: {counters.records_other_device:,}; unidentified: {counters.records_unidentified:,}",
        ] + [f"  - other device {h:#x}{' (' + names.get(h, '') + ')' if names.get(h) else ''}: {v[0]:,} records, "
             f"{v[1]:,} with movement, Σdx {v[2]:+,}, Σdy {v[3]:+,}" for h, v in sorted(counters.other_devices.items())] + [
            f"- Wake-ups with input: {counters.wakes_with_input:,}; largest batch: {counters.max_batch}; "
            f"batch sizes: {dict(sorted(counters.batch_sizes.items())[:8])}",
            f"- MouseScope-dropped records: {counters.app_dropped_records}; read errors: {counters.read_errors}; "
            f"fallback-path records: {counters.message_path_records}; focus losses: {s['focus_lost']}",
            f"- Device removed: {'yes' if s['device_removed'] else 'no'}"
            + (f" (detected by {self.notes[-1]})" if s['device_removed'] and self.notes else "")
            + f"; device notifications from Windows: {len(counters.device_events)} "
            f"({sum(1 for e in counters.device_events if e[1] == 'removal')} removals)",
            "",
            "### Movement, buttons, wheel (raw counts)",
            f"- Net movement: Σdx = {s['sum_dx']:+,} counts, Σdy = {s['sum_dy']:+,} counts (+x right, +y toward you)",
            "- Buttons (down/up): " + ", ".join(f"{k} {v[0]}/{v[1]}" for k, v in s["buttons"].items()),
            f"- Vertical wheel: {s['wheel_v'][0]} records, sum {s['wheel_v'][1]:+}, values {s['wheel_v'][2]}",
            f"- Horizontal wheel: {s['wheel_h'][0]} records, sum {s['wheel_h'][1]:+}, values {s['wheel_h'][2]}",
            "",
            ("_Simulated by MouseScope. Demo data only; says nothing about any real mouse._" if c.simulated else
             "_Observed by MouseScope through Windows Raw Input. These are software observations; they do not "
             "measure USB polling, wireless timing or latency._"),
        ]
        return "\n".join(lines)

    def export_csv(self, path: str) -> int:
        ev = self.events()
        t0 = self.analysis_start_ns
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["seq", "t_obs_us_from_start", "timestamp_quality", "batch_id", "records_in_batch",
                        "phase", "dx_counts", "dy_counts", "usFlags", "usButtonFlags", "wheel_delta", "source"])
            src = {records.PATH_BUFFER: "raw_input_buffer", records.PATH_MESSAGE: "raw_input_message",
                   records.PATH_MOCK: "SIMULATED"}
            for i, e in enumerate(ev):
                wheel = int(e["wheel"]) if int(e["btn"]) & (records.RI_MOUSE_WHEEL | records.RI_MOUSE_HWHEEL) else ""
                w.writerow([i, f"{(int(e['t_ns']) - self.t_start_ns) / 1000:.1f}",
                            "individual" if e["batch_n"] == 1 else "batch", int(e["batch_id"]), int(e["batch_n"]),
                            "warmup" if e["t_ns"] < t0 else "analysed", int(e["dx"]), int(e["dy"]),
                            int(e["flags"]), int(e["btn"]), wheel, src.get(int(e["path"]), "?")])
        return len(ev)
