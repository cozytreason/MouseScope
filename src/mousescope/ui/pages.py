"""Timing, Motion, CPI and Buttons pages. Each page only draws; the maths lives in analysis/."""

from __future__ import annotations

from typing import Callable, Optional

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QDoubleSpinBox, QFrame, QGridLayout,
                               QHBoxLayout, QHeaderView, QLabel, QPushButton, QScrollArea, QSpinBox,
                               QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from ..acquisition import records
from ..analysis import buttons as btn_an
from ..analysis import cpi as cpi_an
from ..analysis import motion as mo
from . import theme as T
from .widgets import ChartCard, StatCard, label


def scroll_page() -> tuple[QScrollArea, QVBoxLayout]:
    page = QWidget()
    lay = QVBoxLayout(page)
    lay.setContentsMargins(0, 0, 4, 0)
    lay.setSpacing(10)
    sc = QScrollArea()
    sc.setWidgetResizable(True)
    sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    sc.setWidget(page)
    return sc, lay


def kv_card(title: str, keys: list[str]) -> tuple[QFrame, dict[str, QLabel]]:
    f = QFrame()
    f.setObjectName("card")
    g = QGridLayout(f)
    g.setContentsMargins(12, 10, 12, 10)
    g.setHorizontalSpacing(14)
    g.setVerticalSpacing(4)
    g.addWidget(label(title, "section"), 0, 0, 1, 4)   # pass titles in capitals; .upper() would turn µ into Greek M
    vals = {}
    for i, k in enumerate(keys):
        r, c = 1 + i // 2, (i % 2) * 2
        g.addWidget(label(k, "statTitle"), r, c)
        v = label("—")
        v.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        g.addWidget(v, r, c + 1)
        vals[k] = v
    return f, vals


def table(headers: list[str]) -> QTableWidget:
    t = QTableWidget(0, len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.verticalHeader().setVisible(False)
    t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    t.horizontalHeader().setMinimumSectionSize(24)
    t.setMinimumWidth(0)
    t.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    t.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
    t.verticalHeader().setDefaultSectionSize(26)
    t.setWordWrap(False)
    t.setShowGrid(False)
    return t


def set_rows(t: QTableWidget, rows: list[list[str]], tones: Optional[list[str]] = None,
             tips: Optional[list[str]] = None, max_rows: int = 10) -> None:
    t.setRowCount(len(rows))
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            it = QTableWidgetItem(v)
            if tones and tones[i]:
                it.setForeground(pg.mkColor(T.TONE.get(tones[i], T.TEXT)))
            if tips and tips[i]:
                it.setToolTip(tips[i])
            t.setItem(i, j, it)
    shown = min(max_rows, max(1, len(rows)))
    t.setFixedHeight(t.horizontalHeader().sizeHint().height() + 26 * shown + 4)


def f1(v, unit="", fmt="{:,.1f}") -> str:
    return "—" if v is None else fmt.format(v) + (f" {unit}" if unit else "")


# ============================================================================ Timing
class TimingPage:
    def __init__(self) -> None:
        self.widget, lay = scroll_page()
        lay.addWidget(label("Observed delivery intervals: the time between records reaching MouseScope, "
                            "using only records that got their own timestamp. This is software timing, "
                            "not USB polling.", "caption", wrap=True))
        self.quality = label("", "caption", wrap=True)
        self.quality.setTextFormat(Qt.RichText)
        lay.addWidget(self.quality)
        card, self.v = kv_card("INTERVAL STATISTICS (µs)", [
            "Intervals (n)", "Individually timestamped", "Mean", "Median", "SD (population)", "MAD",
            "Min", "Max", "IQR", "CV", "P95", "P99", "Zero intervals", "Gaps > 4× nominal"])
        lay.addWidget(card)

        self.series = ChartCard("Observed interval over time", "s", "µs")
        self.curve = self.series.plot.plot([], [], pen=None, symbol="o", symbolSize=3,
                                           symbolBrush=T.ACCENT, symbolPen=None)
        self.ref = pg.InfiniteLine(angle=0, pen=pg.mkPen(T.MUTED, style=Qt.DashLine))
        self.series.plot.addItem(self.ref)
        lay.addWidget(self.series)

        self.batches = ChartCard("Records per wake-up", "records read in one wake-up", "wake-ups")
        self.bars = pg.BarGraphItem(x=[], height=[], width=0.7, brush=T.ACCENT, pen=pg.mkPen(None))
        self.batches.plot.addItem(self.bars)
        lay.addWidget(self.batches)

        lay.addWidget(label("LONGEST OBSERVED DELIVERY GAPS", "section"))
        self.gaps = table(["At (s)", "Interval (µs)", "× nominal"])
        lay.addWidget(self.gaps)
        lay.addWidget(label("A long gap is an observed delivery gap. It is not proof of a dropped USB report: "
                            "Windows scheduling, a still mouse or a sensor rest mode can all cause one.",
                            "caption", wrap=True))
        lay.addStretch(1)

    def refresh(self, sess, s: dict, counters) -> None:
        cls, reasons = s["quality"]["intervals"]
        self.quality.setText(f'<span style="color:{T.TONE[cls]}">{T.SYMBOL[cls]} Intervals: {cls}</span>'
                             + (f' <span style="color:{T.MUTED}">({"; ".join(reasons)})</span>' if reasons else ""))
        st = s["intervals"] or {}
        nom = s["nominal_us"]
        v = self.v
        v["Intervals (n)"].setText(f"{s['n_intervals']:,}")
        v["Individually timestamped"].setText(f"{s['individual_share']:.1%}")
        for k, key in [("Mean", "mean_us"), ("Median", "median_us"), ("SD (population)", "std_us"),
                       ("MAD", "mad_us"), ("Min", "min_us"), ("Max", "max_us"), ("IQR", "iqr_us"),
                       ("P95", "p95_us"), ("P99", "p99_us")]:
            v[k].setText(f1(st.get(key)))
        v["CV"].setText(f1(st.get("cv"), fmt="{:.3f}"))
        v["Zero intervals"].setText(str(st.get("zero_intervals", "—")))
        v["Gaps > 4× nominal"].setText(str(s["gaps_over_4x"]) if nom else "set configured rate")

        sel = s["_sel"]
        ok = sel["batch_n"] == 1
        pair = ok[1:] & ok[:-1] if len(sel) > 1 else np.zeros(0, bool)
        t_full = (sel["t_ns"][1:][pair] - s["_t0"]) / 1e9 if len(pair) else np.empty(0)
        iv = s["_iv_ns"] / 1000.0
        t, iv_plot = t_full, iv
        if len(iv) > 40_000:   # thinning for drawing only; the 2,000 largest values are always drawn
            step = int(np.ceil(len(iv) / 30_000))
            keep = np.unique(np.r_[np.arange(0, len(iv), step), np.argsort(iv)[-2000:]])
            t, iv_plot = t_full[keep], iv[keep]
        self.curve.setData(t, iv_plot)
        if nom:
            self.ref.setValue(nom)
            self.ref.show()
        else:
            self.ref.hide()
        self.series.caption.setText("Every dot is one individually timestamped interval; outliers are always drawn"
                                    + (" · dashed = nominal" if nom else ""))

        bs = sorted(counters.batch_sizes.items())
        if bs:
            xs = np.array([k for k, _ in bs[:20]], float)
            hs = np.array([c for _, c in bs[:20]], float)
            self.bars.setOpts(x=xs, height=hs, width=0.7)
            self.batches.plot.setLogMode(False, False)
        self.batches.caption.setText("1 = the record got its own timestamp. Larger = several records shared one "
                                     "(excluded from interval statistics).")

        rows = []
        for i in np.argsort(iv)[-10:][::-1]:
            rows.append([f"{t_full[i]:.3f}", f"{iv[i]:,.1f}", f"{iv[i] / nom:.1f}×" if nom else "—"])
        set_rows(self.gaps, rows)


# ============================================================================ Motion
class MotionPage:
    def __init__(self) -> None:
        self.widget, lay = scroll_page()
        lay.addWidget(label("Raw movement in counts, the units the mouse reports. Counts are not pixels; "
                            "+x is right, +y is toward you.", "caption", wrap=True))
        row = QHBoxLayout()
        row.addWidget(label("CPI for distance estimates (optional)", "fieldLabel"))
        self.cpi = QSpinBox()
        self.cpi.setRange(0, 50_000)
        self.cpi.setSingleStep(50)
        self.cpi.setSpecialValueText("not used")
        row.addWidget(self.cpi)
        row.addStretch(1)
        lay.addLayout(row)
        g = QGridLayout()
        g.setSpacing(8)
        self.c_x, self.c_y = StatCard("Net X"), StatCard("Net Y")
        self.c_path, self.c_est = StatCard("Path length"), StatCard("Estimated distance")
        for i, c in enumerate([self.c_x, self.c_y, self.c_path, self.c_est]):
            g.addWidget(c, i // 2, i % 2)
        lay.addLayout(g)

        self.traj = ChartCard("Movement trajectory", "X (counts)", "Y (counts)")
        self.traj.plot.setFixedHeight(340)
        self.traj.plot.setAspectLocked(True)
        self.traj.plot.invertY(True)
        self.traj.plot.setMouseEnabled(x=True, y=True)
        self.traj.plot.showGrid(x=True, y=True, alpha=0.2)
        self.traj_curve = self.traj.plot.plot([], [], pen=pg.mkPen(T.ACCENT, width=1.2))
        self.start_dot = pg.ScatterPlotItem([0], [0], size=8, brush=T.VALID, pen=None)
        self.end_dot = pg.ScatterPlotItem([], [], size=8, brush=T.WARN, pen=None)
        self.traj.plot.addItem(self.start_dot)
        self.traj.plot.addItem(self.end_dot)
        fit = QPushButton("Fit view")
        fit.clicked.connect(lambda: self.traj.plot.autoRange())
        self.traj.layout().addWidget(fit, 0, Qt.AlignRight)
        lay.addWidget(self.traj)

        self.speed = ChartCard("Movement rate", "s", "counts/s")
        self.speed_curve = self.speed.plot.plot([], [], pen=pg.mkPen(T.ACCENT, width=1.2))
        lay.addWidget(self.speed)
        lay.addWidget(label("A freehand line that looks wobbly is not evidence of sensor jitter or angle snapping; "
                            "your hand moves too. Use the same procedure each time if you compare mice or pads.",
                            "caption", wrap=True))
        lay.addStretch(1)

    def refresh(self, sess, s: dict, counters) -> None:
        sel = s["_sel"]
        cpi = self.cpi.value() or None
        st = mo.movement_stats(sel, cpi)
        self.c_x.set(f"{st['net_dx']:+,}", "counts (+ = right)")
        self.c_y.set(f"{st['net_dy']:+,}", "counts (+ = toward you)")
        self.c_path.set(f"{st['path_length']:,.0f}", f"counts · {st['movement_records']:,} movement records")
        if cpi:
            self.c_est.set(f"{st['est_path_in'] * 2.54:,.1f}",
                           f"cm path, estimated at {cpi:,} CPI ({st['est_path_in']:,.2f} in)", "Limited")
        else:
            self.c_est.set("—", "enter a CPI above to estimate")
        x, y = mo.trajectory(sel)
        self.traj_curve.setData(x, y)
        self.end_dot.setData([x[-1]], [y[-1]])
        self.traj.caption.setText("Green = start, amber = end · scroll to zoom, drag to pan"
                                  + (f" · {s['n_absolute']} absolute-coordinate records excluded" if s["n_absolute"] else ""))
        t, v = mo.speed_series(sel, s["_t0"], s["_t1"])
        self.speed_curve.setData(t, v)
        self.speed.caption.setText("Counts moved per second, in 20 ms windows (not true sensor speed)")


# ============================================================================ Buttons
class ButtonsPage:
    def __init__(self) -> None:
        self.widget, lay = scroll_page()
        lay.addWidget(label("Windows' standard mouse input carries 5 buttons and the wheels. Extra buttons "
                            "(for example the Naga's side grid) are usually sent as keyboard keys, and "
                            "MouseScope never reads the keyboard, so they won't appear here.", "caption", wrap=True))
        chips = QHBoxLayout()
        chips.setSpacing(6)
        self.chips: dict[str, QLabel] = {}
        for name in records.BUTTON_FLAGS:
            lb = QLabel(name)
            lb.setAlignment(Qt.AlignCenter)
            lb.setMinimumHeight(44)
            self.chips[name] = lb
            chips.addWidget(lb)
        lay.addLayout(chips)
        self.btn_table = table(["Button", "Presses", "Releases", "Median hold", "Shortest", "Unpaired"])
        lay.addWidget(self.btn_table)

        row = QHBoxLayout()
        row.addWidget(label("Flag a re-press within", "fieldLabel"))
        self.threshold = QSpinBox()
        self.threshold.setRange(5, 500)
        self.threshold.setValue(int(btn_an.RAPID_REPEAT_MS))
        self.threshold.setSuffix(" ms")
        row.addWidget(self.threshold)
        row.addStretch(1)
        lay.addLayout(row)
        self.rep_label = label("", "caption", wrap=True)
        lay.addWidget(self.rep_label)
        self.rep_table = table(["Button", "At (s)", "Gap after release"])
        lay.addWidget(self.rep_table)

        lay.addWidget(label("SCROLL WHEEL", "section"))
        self.wheel_table = table(["Wheel", "Records", "Sum", "Notches", "Main dir.", "Opposite", "Values"])
        lay.addWidget(self.wheel_table)
        lay.addWidget(label("Notches assume 120 per notch (the Windows standard); high-resolution or free-spin "
                            "wheels can send smaller steps. \"Opposite\" counts records against the main direction: "
                            "worth a look if you only scrolled one way, but not proof of a faulty wheel.",
                            "caption", wrap=True))
        self.wheel_chart = ChartCard("Wheel deltas over time", "s", "delta")
        self.wheel_v = pg.ScatterPlotItem([], [], size=6, brush=T.ACCENT, pen=None)
        self.wheel_h = pg.ScatterPlotItem([], [], size=6, brush=T.WARN, pen=None)
        self.wheel_chart.plot.addItem(self.wheel_v)
        self.wheel_chart.plot.addItem(self.wheel_h)
        self.wheel_chart.caption.setText("Blue = vertical (+ = away from you), amber = horizontal (+ = right)")
        lay.addWidget(self.wheel_chart)

        lay.addWidget(label("RECENT TRANSITIONS", "section"))
        self.log = table(["At (s)", "Button", "Event", "Timestamp"])
        lay.addWidget(self.log)
        lay.addWidget(label("Hold times are observed delivery intervals between the press and release records, not "
                            "switch debounce or click latency. ≈ means a batch timestamp was involved.",
                            "caption", wrap=True))
        lay.addStretch(1)

    def refresh(self, sess, s: dict, counters) -> None:
        sel, t0 = s["_sel"], s["_t0"]
        ev = sess.events()          # include warm-up so a press held into the window is paired correctly
        trs = btn_an.transitions(ev)
        presses = btn_an.pair_presses(trs)
        state = {n: None for n in records.BUTTON_FLAGS}
        for t in trs:
            state[t.button] = t.kind
        for n, lb in self.chips.items():
            st = state[n]
            col, txt = ((T.VALID, "Pressed") if st == "down" else (T.MUTED, "Released") if st == "up"
                        else (T.GRID, "No data"))
            lb.setText(f"{n}\n{txt}")
            lb.setStyleSheet(f"background:{T.CARD}; border:1px solid {col}; border-radius:8px; color:{col};"
                             "font-size:11px;")
        sm = btn_an.summary(presses)
        rows = []
        for n, d in sm.items():
            approx = any(p.approximate for p in presses if p.button == n and p.hold_ms is not None)
            pre = "≈ " if approx else ""
            rows.append([n, str(d["presses"]), str(d["releases"]),
                         f"{pre}{d['median_hold_ms']:.1f} ms" if d["median_hold_ms"] is not None else "—",
                         f"{pre}{d['min_hold_ms']:.1f} ms" if d["min_hold_ms"] is not None else "—",
                         str(d["unpaired"])])
        set_rows(self.btn_table, rows)
        reps = btn_an.rapid_repeats(presses, self.threshold.value())
        self.rep_label.setText(f"{len(reps)} re-press(es) within {self.threshold.value()} ms of a release. "
                               "A deliberate double-click also shows up here; to test for switch chatter, "
                               "click slowly, one click at a time, and look for entries you didn't make.")
        set_rows(self.rep_table, [[b, f"{(t - sess.t_start_ns) / 1e9:.3f}", f"{g:.1f} ms"] for b, t, g in reps[-20:]])
        w = btn_an.wheel(sel)
        wrows = []
        for axis, d in w.items():
            vals = ", ".join(f"{k:+}" for k in list(d["values"])[:4]) or "—"
            wrows.append([axis.capitalize(), str(d["records"]), f"{d['sum']:+,}", f"{d['notches_at_120']:+.1f}",
                          d["dominant"] or "—", str(d["reverse_records"]), vals])
        set_rows(self.wheel_table, wrows,
                 tones=["Limited" if d["reverse_records"] and d["records"] else "" for d in w.values()])
        self.wheel_v.setData((w["vertical"]["t_ns"] - t0) / 1e9, w["vertical"]["deltas"])
        self.wheel_h.setData((w["horizontal"]["t_ns"] - t0) / 1e9, w["horizontal"]["deltas"])
        set_rows(self.log, [[f"{(t.t_ns - sess.t_start_ns) / 1e9:.3f}", t.button, t.kind,
                             "own" if t.individual else "batch"] for t in trs[-15:][::-1]])


# ============================================================================ CPI
class CpiPage:
    def __init__(self, start_trial: Callable[[], None], stop_trial: Callable[[], None]) -> None:
        self.trials: list[cpi_an.Trial] = []
        self._start, self._stop = start_trial, stop_trial
        self.widget, lay = scroll_page()
        lay.addWidget(label("Checks whether the counts your mouse reports match the CPI (DPI) you set, using a "
                            "ruler. It uses the mouse selected on the Overview tab.", "caption", wrap=True))
        g = QGridLayout()
        g.setHorizontalSpacing(8)
        g.setVerticalSpacing(3)
        self.cfg = QSpinBox()
        self.cfg.setRange(50, 50_000)
        self.cfg.setSingleStep(50)
        self.cfg.setValue(1600)
        self.axis = QComboBox()
        self.axis.addItems(["X (left–right)", "Y (toward–away)"])
        dist_row = QHBoxLayout()
        self.dist = QDoubleSpinBox()
        self.dist.setRange(0, 1000)
        self.dist.setDecimals(1)
        self.dist.setValue(20.0)
        self.unit = QComboBox()
        self.unit.addItems(["cm", "in", "mm"])
        dist_row.addWidget(self.dist, 2)
        dist_row.addWidget(self.unit, 1)
        self.ruler = QDoubleSpinBox()
        self.ruler.setRange(0, 20)
        self.ruler.setDecimals(1)
        self.ruler.setValue(1.0)
        self.ruler.setSuffix(" mm")
        g.addWidget(label("Configured CPI (from Synapse)", "fieldLabel"), 0, 0)
        g.addWidget(label("Axis", "fieldLabel"), 0, 1)
        g.addWidget(self.cfg, 1, 0)
        g.addWidget(self.axis, 1, 1)
        g.addWidget(label("Distance to move", "fieldLabel"), 2, 0)
        g.addWidget(label("Ruler reading error (±)", "fieldLabel"), 2, 1)
        g.addLayout(dist_row, 3, 0)
        g.addWidget(self.ruler, 3, 1)
        g.setColumnStretch(0, 1)
        g.setColumnStretch(1, 1)
        lay.addLayout(g)

        lay.addWidget(label(
            "1. Put the ruler flat on the pad and line the mouse's side up with the 0 mark.\n"
            "2. Click Start trial (keep this window in front).\n"
            "3. Slide the mouse along the ruler to the distance above, without lifting or turning it.\n"
            "4. Click Finish trial. Repeat 5 times; then try the other axis.", "caption", wrap=True))
        self.go = QPushButton("Start trial")
        self.go.setObjectName("primary")
        self.go.clicked.connect(self._toggle)
        lay.addWidget(self.go)
        self.live = label("", "caption")
        lay.addWidget(self.live)

        g2 = QGridLayout()
        g2.setSpacing(8)
        self.c_mean, self.c_dev = StatCard("Measured CPI (mean)"), StatCard("Deviation from configured")
        self.c_spread, self.c_n = StatCard("Trial spread"), StatCard("Trials used")
        for i, c in enumerate([self.c_mean, self.c_dev, self.c_spread, self.c_n]):
            g2.addWidget(c, i // 2, i % 2)
        lay.addLayout(g2)
        self.unc = label("", "caption", wrap=True)
        lay.addWidget(self.unc)
        lay.addWidget(label("TRIALS", "section"))
        self.tab = table(["#", "Axis", "Distance", "Counts", "Sideways", "CPI", "Deviation", "Status"])
        lay.addWidget(self.tab)
        self.notes = label("", "caption", wrap=True)
        lay.addWidget(self.notes)
        row = QHBoxLayout()
        self.excl = QPushButton("Exclude / include selected")
        self.excl.clicked.connect(self._toggle_exclude)
        clear = QPushButton("Clear trials")
        clear.clicked.connect(self._clear)
        row.addWidget(self.excl)
        row.addWidget(clear)
        row.addStretch(1)
        lay.addLayout(row)
        lay.addWidget(label("Excluded and invalid trials stay listed with their reason. Hand trials usually vary "
                            "by a few percent, so a small deviation is not proof the sensor is off.",
                            "caption", wrap=True))
        lay.addStretch(1)
        self._render()

    # controller hooks
    def _toggle(self) -> None:
        (self._stop if self.go.property("recording") else self._start)()

    def set_recording(self, on: bool) -> None:
        self.go.setText("Finish trial" if on else "Start trial")
        self.go.setProperty("recording", on)
        self.go.style().polish(self.go)
        for w in (self.cfg, self.axis, self.dist, self.unit):
            w.setEnabled(not on)
        if not on:
            self.live.setText("")

    def axis_key(self) -> str:
        return "X" if self.axis.currentIndex() == 0 else "Y"

    def live_update(self, s: dict) -> None:
        ax = self.axis_key()
        on, off = (s["sum_dx"], s["sum_dy"]) if ax == "X" else (s["sum_dy"], s["sum_dx"])
        self.live.setText(f"Trial running · {ax}: {on:+,} counts · sideways {off:+,}")

    def add_trial(self, s: dict) -> None:
        ax = self.axis_key()
        on, off = (s["sum_dx"], s["sum_dy"]) if ax == "X" else (s["sum_dy"], s["sum_dx"])
        t = cpi_an.evaluate(cpi_an.Trial(len(self.trials) + 1, ax, self.dist.value(), self.unit.currentText(),
                                         on, off, float(self.cfg.value())))
        if s.get("focus_lost"):
            t.reasons.append("MouseScope lost focus during the trial")
            t.status = "Check" if t.status == "Valid" else t.status
        if s.get("device_removed") or s.get("app_dropped"):
            t.status = "Invalid"
            t.reasons.append("capture problem (device removed or records dropped)")
        self.trials.append(t)
        self._render()

    def _toggle_exclude(self) -> None:
        for idx in {i.row() for i in self.tab.selectedIndexes()}:
            if 0 <= idx < len(self.trials):
                self.trials[idx].excluded = not self.trials[idx].excluded
        self._render()

    def _clear(self) -> None:
        self.trials.clear()
        self._render()

    def _render(self) -> None:
        rows, tones, tips, notes = [], [], [], []
        for t in self.trials:
            status = "Excluded" if t.excluded else t.status
            rows.append([str(t.number), t.axis, f"{t.distance:g} {t.unit}", f"{t.net_axis:+,}", f"{t.net_other:+,}",
                         f1(t.measured_cpi, fmt="{:,.0f}"), f1(t.deviation_pct, fmt="{:+.1f}%"), status])
            tones.append({"Valid": "Valid", "Check": "Limited", "Invalid": "Invalid"}.get(status, "neutral"))
            tips.append("; ".join(t.reasons))
            if t.reasons:
                notes.append(f"#{t.number}: {'; '.join(t.reasons)}")
        set_rows(self.tab, rows, tones, tips, max_rows=8)
        self.notes.setText("\n".join(notes[-5:]))
        s = cpi_an.summarize(self.trials)
        if not s:
            for c in (self.c_mean, self.c_dev, self.c_spread):
                c.set("—", "")
            self.c_n.set("0", "valid, included trials")
            self.unc.setText("")
            return
        self.c_mean.set(f"{s['mean']:,.0f}", f"median {s['median']:,.0f}"
                        + (f" · SD {s['sd']:,.0f} (sample)" if s["sd"] is not None else ""))
        self.c_dev.set(f"{s['deviation_pct']:+.1f}%", f"vs {s['configured']:,.0f} configured (user-specified)")
        self.c_spread.set(f"{s['spread_pct']:.1f}%" if s["spread_pct"] is not None else "—",
                          f"{s['min']:,.0f} – {s['max']:,.0f} CPI")
        self.c_n.set(str(s["n"]), "valid, included trials" + (" · try 5+" if s["n"] < 5 else ""))
        u = cpi_an.ruler_uncertainty_pct(self.dist.value(), self.unit.currentText(), self.ruler.value())
        self.unc.setText(f"Ruler alone: ±{u:.1f}% on each trial (±{self.ruler.value():g} mm over "
                         f"{self.dist.value():g} {self.unit.currentText()}). Hand alignment adds more."
                         if u else "")

    def report_lines(self) -> list[str]:
        s = cpi_an.summarize(self.trials)
        out = ["### CPI trials"]
        for t in self.trials:
            out.append(f"- #{t.number} {t.axis} {t.distance:g} {t.unit}: {t.net_axis:+} counts (sideways {t.net_other:+}) "
                       f"→ {f1(t.measured_cpi, fmt='{:,.0f}')} CPI, {f1(t.deviation_pct, fmt='{:+.1f}%')} "
                       f"[{'Excluded' if t.excluded else t.status}{': ' + '; '.join(t.reasons) if t.reasons else ''}]")
        if s:
            out.append(f"- Mean {s['mean']:,.0f} CPI, median {s['median']:,.0f}, "
                       f"SD {f1(s['sd'], fmt='{:,.0f}')}, deviation {f1(s['deviation_pct'], fmt='{:+.1f}%')} "
                       f"from {s['configured']:,.0f} (n = {s['n']})")
        return out
