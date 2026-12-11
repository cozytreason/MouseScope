"""MouseScope desktop app (Phase 1).

This window is also what keeps capture in the foreground: Windows 11 throttles raw mouse
input for background apps, so the test runs while this window has focus, and focus loss is
recorded against the session.
"""

from __future__ import annotations

import datetime as dt
import os
import sys
import time
import traceback
from typing import Optional

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import QSettings, Qt, QTimer
from PySide6.QtGui import QAction, QColor, QIcon, QPixmap
from PySide6.QtWidgets import (QApplication, QButtonGroup, QCheckBox, QComboBox, QFileDialog,
                               QGridLayout, QHBoxLayout, QLabel, QMainWindow, QMessageBox,
                               QPlainTextEdit, QPushButton, QScrollArea, QStackedWidget, QVBoxLayout,
                               QWidget)

from .. import __version__
from ..acquisition import device_discovery as dd
from ..acquisition.base import CaptureBase, CaptureCounters, CaptureError
from ..acquisition.mock import MockCapture
from ..analysis import stats
from ..core import environment
from ..core.session import METHODOLOGY, Session, SessionConfig
from . import theme as T

RATES = [None, 125, 250, 500, 1000, 2000, 4000, 8000]
DURATIONS = [5, 10, 20, 30, 60, None]
WARMUPS = [0, 1, 2, 3]
TABS = ["Overview", "Timing", "Motion", "CPI", "Buttons", "Settings", "Diagnostics"]
DIAG_TAB = 6


def perf() -> int:
    return time.perf_counter_ns()


def app_icon(size: int = 64) -> QIcon:
    """MouseScope's icon (assets/mousescope.ico, drawn by scripts/make_icons.py)."""
    ico = asset_path("mousescope.ico")
    if os.path.exists(ico):
        return QIcon(ico)
    pm = QPixmap(size, size)          # fallback if the asset is missing
    pm.fill(QColor(T.SURFACE))
    return QIcon(pm)


def app_pixmap(size: int) -> QPixmap:
    png = asset_path("mousescope.png")
    if os.path.exists(png):
        return QPixmap(png).scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    return app_icon(size).pixmap(size, size)


from .widgets import ChartCard, StatCard, label  # noqa: E402
from .pages import ButtonsPage, CpiPage, MotionPage, TimingPage  # noqa: E402
from .settings_page import SettingsPage  # noqa: E402
from .desktop import about_html, asset_path, claim_single_instance, set_taskbar_identity  # noqa: E402


class MainWindow(QMainWindow):
    def __init__(self, env: dict) -> None:
        super().__init__()
        self.env = env
        self.devices: list[dd.MouseDevice] = []
        self.capture: Optional[CaptureBase] = None
        self.session: Optional[Session] = None
        self.identify_until = 0
        self.last_summary: Optional[dict] = None
        self.last_counters = CaptureCounters()
        self._tick = 0
        self._wrong_device_warned = False

        self.settings = QSettings("cozytreason", "MouseScope")
        T.apply(str(self.settings.value("ui/theme", T.DEFAULT)))
        self.setWindowTitle("MouseScope")
        self.setWindowIcon(app_icon())
        self.resize(540, 920)
        self._build()
        self.restore_choices()
        self.refresh_devices()
        copy = QAction(self)
        copy.setShortcut("Ctrl+Shift+C")
        copy.triggered.connect(self.copy_results)
        self.addAction(copy)
        self.timer = QTimer(self)
        self.timer.setInterval(50)
        self.timer.timeout.connect(self.on_tick)
        QApplication.instance().applicationStateChanged.connect(self.on_app_state)
        self.update_diagnostics()

    # ------------------------------------------------------------------ layout
    def _build(self) -> None:
        root = QWidget()
        outer = QVBoxLayout(root)
        outer.setContentsMargins(12, 12, 12, 8)
        outer.setSpacing(10)

        head = QHBoxLayout()
        icon = QLabel()
        icon.setPixmap(app_pixmap(40))
        head.addWidget(icon)
        tbox = QVBoxLayout()
        tbox.setSpacing(0)
        tbox.addWidget(label("MouseScope", "title"))
        tbox.addWidget(label("Mouse input instrumentation", "subtitle"))
        head.addLayout(tbox)
        head.addStretch(1)
        self.status = label("● Idle", "caption")
        head.addWidget(self.status)
        about = QPushButton("About")
        about.setToolTip("Version, licence and links")
        about.clicked.connect(self.show_about)
        head.addWidget(about)
        outer.addLayout(head)

        tabs = QHBoxLayout()
        tabs.setSpacing(5)
        self.tab_group = QButtonGroup(self)
        self.stack = QStackedWidget()
        for i, name in enumerate(TABS):
            b = QPushButton(name)
            b.setObjectName("tab")
            b.setCheckable(True)
            tabs.addWidget(b)
            self.tab_group.addButton(b, i)
        self.tab_group.button(0).setChecked(True)
        self.tab_group.idClicked.connect(self.on_tab)
        outer.addLayout(tabs)

        self.timing_page = TimingPage()
        self.motion_page = MotionPage()
        self.cpi_page = CpiPage(lambda: self.start_recording(purpose="cpi"),
                                lambda: self.stop_recording("Complete", manual=True))
        self.buttons_page = ButtonsPage()
        self.pages = {1: self.timing_page, 2: self.motion_page, 3: self.cpi_page, 4: self.buttons_page}
        self.stack.addWidget(self._overview())
        for pg_ in (self.timing_page, self.motion_page, self.cpi_page, self.buttons_page):
            self.stack.addWidget(pg_.widget)
        self.settings_page = SettingsPage(self.set_theme, self.open_data_folder, self.show_about)
        self.stack.addWidget(self.settings_page.widget)
        self.stack.addWidget(self._diagnostics())
        outer.addWidget(self.stack, 1)

        self.footer = label("", "footer")
        outer.addWidget(self.footer)
        self.setCentralWidget(root)
        self.setStyleSheet(T.STYLE)

    def _overview(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 4, 0)
        lay.setSpacing(10)

        row = QHBoxLayout()
        self.device_box = QComboBox()
        self.device_box.currentIndexChanged.connect(self.on_device_changed)
        row.addWidget(self.device_box, 1)
        self.identify_btn = QPushButton("Identify")
        self.identify_btn.setToolTip("Listen to all mice for 3 s and select the one you move")
        self.identify_btn.clicked.connect(self.start_identify)
        row.addWidget(self.identify_btn)
        refresh = QPushButton("↻")
        refresh.setToolTip("Refresh the device list")
        refresh.clicked.connect(self.refresh_devices)
        row.addWidget(refresh)
        lay.addLayout(row)
        self.device_info = label("", "caption", wrap=True)
        lay.addWidget(self.device_info)

        grid = QGridLayout()
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(3)
        grid.addWidget(label("Configured polling rate", "fieldLabel"), 0, 0)
        grid.addWidget(label("Duration", "fieldLabel"), 0, 1)
        grid.addWidget(label("Warm-up", "fieldLabel"), 0, 2)
        self.rate_box = QComboBox()
        for r in RATES:
            self.rate_box.addItem("Not stated" if r is None else f"{r:,} Hz", r)
        self.rate_box.setCurrentIndex(RATES.index(1000))
        self.rate_box.setToolTip("What you set in Razer Synapse. MouseScope cannot read or change it.")
        self.dur_box = QComboBox()
        for d in DURATIONS:
            self.dur_box.addItem("Until stopped" if d is None else f"{d} s", d)
        self.dur_box.setCurrentIndex(DURATIONS.index(20))
        self.warm_box = QComboBox()
        for w in WARMUPS:
            self.warm_box.addItem(f"{w} s", w)
        self.warm_box.setCurrentIndex(WARMUPS.index(2))
        grid.addWidget(self.rate_box, 1, 0)
        grid.addWidget(self.dur_box, 1, 1)
        grid.addWidget(self.warm_box, 1, 2)
        grid.addWidget(label("user-specified, from Synapse", "caption"), 2, 0)
        grid.setColumnStretch(0, 3)
        grid.setColumnStretch(1, 2)
        grid.setColumnStretch(2, 2)
        lay.addLayout(grid)

        self.banner = label("", "banner", wrap=True)
        self.banner.hide()
        lay.addWidget(self.banner)
        self.alert = label("", "alert", wrap=True)
        self.alert.hide()
        lay.addWidget(self.alert)

        cards = QGridLayout()
        cards.setSpacing(8)
        self.c_rate = StatCard("Observed event rate")
        self.c_nominal = StatCard("Nominal interval")
        self.c_mean = StatCard("Mean observed interval")
        self.c_count = StatCard("Sample count")
        for i, c in enumerate([self.c_rate, self.c_nominal, self.c_mean, self.c_count]):
            cards.addWidget(c, i // 2, i % 2)
        lay.addLayout(cards)
        self.quality = label("", "caption", wrap=True)
        self.quality.setTextFormat(Qt.RichText)
        lay.addWidget(self.quality)

        self.rate_chart = ChartCard("Observed input event rate", "s", "records/s")
        self.rate_curve = self.rate_chart.plot.plot([], [], pen=pg.mkPen(T.ACCENT, width=1.6))
        self.rate_ref = pg.InfiniteLine(angle=0, pen=pg.mkPen(T.MUTED, width=1, style=Qt.DashLine))
        self.rate_chart.plot.addItem(self.rate_ref)
        lay.addWidget(self.rate_chart)

        self.hist_chart = ChartCard("Observed interval distribution", "µs", "intervals")
        self.hist_bars = pg.BarGraphItem(x=[], height=[], width=1, brush=T.ACCENT, pen=pg.mkPen(None))
        self.hist_chart.plot.addItem(self.hist_bars)
        self.hist_ref = pg.InfiniteLine(angle=90, pen=pg.mkPen(T.MUTED, width=1, style=Qt.DashLine))
        self.hist_chart.plot.addItem(self.hist_ref)
        lay.addWidget(self.hist_chart)

        self.hint = label("Click Start, then move the mouse continuously in circles. "
                          "Keep this window focused until the test finishes.", "caption", wrap=True)
        lay.addWidget(self.hint)
        self.start_btn = QPushButton("Start recording")
        self.start_btn.setObjectName("primary")
        self.start_btn.clicked.connect(self.toggle_recording)
        lay.addWidget(self.start_btn)
        tools = QHBoxLayout()
        self.copy_btn = QPushButton("Copy results")
        self.copy_btn.setToolTip("Copy a text report to paste into a chat or document (Ctrl+Shift+C)")
        self.copy_btn.clicked.connect(self.copy_results)
        self.csv_btn = QPushButton("Export CSV…")
        self.csv_btn.clicked.connect(self.export_csv)
        self.live_box = QCheckBox("Live charts")
        self.live_box.setChecked(False)
        self.live_box.setToolTip("Draw the charts during the test. Off by default: redrawing can delay "
                                 "MouseScope's own timestamps. Charts always draw when the test finishes.")
        tools.addWidget(self.copy_btn)
        tools.addWidget(self.csv_btn)
        tools.addStretch(1)
        tools.addWidget(self.live_box)
        lay.addLayout(tools)
        lay.addStretch(1)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll = scroll
        scroll.setWidget(page)
        return scroll

    def _diagnostics(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(label("Self-test, device details and capture health. Paste this when reporting results.",
                            "caption", wrap=True))
        self.diag = QPlainTextEdit()
        self.diag.setReadOnly(True)
        lay.addWidget(self.diag, 1)
        row = QHBoxLayout()
        again = QPushButton("Run self-test again")
        again.clicked.connect(self.rerun_selftest)
        copy = QPushButton("Copy diagnostics")
        copy.clicked.connect(lambda: QApplication.clipboard().setText(self.diag.toPlainText()))
        row.addWidget(again)
        row.addWidget(copy)
        row.addStretch(1)
        lay.addLayout(row)
        return page

    # ------------------------------------------------------------------ devices
    def refresh_devices(self) -> None:
        if self.session and self.session.state == "Recording":
            return
        current = self.selected_device()
        self.devices = dd.list_mice()
        self.devices.append(dd.simulated_device())
        self.device_box.blockSignals(True)
        self.device_box.clear()
        for d in self.devices:
            self.device_box.addItem(d.label, d.handle)
        idx = 0
        want = current.stable_key if current else getattr(self, "_remembered_device", None)
        if want:
            for i, d in enumerate(self.devices):
                if d.stable_key == want:
                    idx = i
        self.device_box.setCurrentIndex(idx)
        self.device_box.blockSignals(False)
        self.on_device_changed()

    def device_names(self) -> dict:
        return {d.handle: d.label for d in self.devices}

    def selected_device(self) -> Optional[dd.MouseDevice]:
        i = self.device_box.currentIndex() if hasattr(self, "device_box") else -1
        return self.devices[i] if 0 <= i < len(self.devices) else None

    def on_device_changed(self, *_: object) -> None:
        d = self.selected_device()
        if not d:
            self.device_info.setText("No mouse found.")
            return
        extra = f" · {d.buttons} buttons" if d.buttons else ""
        sib = [x for x in self.devices if d.container_id and x.container_id == d.container_id]
        multi = (f"\nThis device gives Windows {len(sib)} mouse interfaces; movement usually arrives on only one. "
                 "If a test shows no records, press Identify and move the mouse.") if len(sib) > 1 else ""
        self.device_info.setText(f"Connection: {d.connection}{extra}{multi}")
        self.identify_btn.setEnabled(sys.platform == "win32")
        self.update_banner()
        self.update_footer()

    def start_identify(self) -> None:
        if self.capture and self.capture.running:
            return
        try:
            self.capture = dd_capture(simulated=False)
            self.capture.start(None)
        except CaptureError as e:
            QMessageBox.warning(self, "MouseScope", f"Could not start listening:\n{e}")
            self.capture = None
            return
        self.identify_until = perf() + 3_000_000_000
        self.identify_btn.setText("Move it…")
        self.start_btn.setEnabled(False)
        self.timer.start()

    def finish_identify(self) -> None:
        cap = self.capture
        cap.stop()
        counts = cap.counters().identify_counts
        self.capture = None
        self.identify_until = 0
        self.identify_btn.setText("Identify")
        self.start_btn.setEnabled(True)
        self.timer.stop()
        if not counts:
            QMessageBox.information(self, "MouseScope", "No movement was seen. Click Identify and move "
                                    "the mouse you want to test for 3 seconds.")
            return
        handle = max(counts, key=counts.get)
        for i, d in enumerate(self.devices):
            if d.handle == handle:
                self.device_box.setCurrentIndex(i)
                return
        QMessageBox.information(self, "MouseScope", "Movement came from a device that isn't in the list. "
                                "Press ↻ to refresh and try again.")

    # ------------------------------------------------------------------ recording
    def toggle_recording(self) -> None:
        if self.session and self.session.state == "Recording":
            self.stop_recording("Complete", manual=True)
        else:
            self.start_recording()

    def on_tab(self, i: int) -> None:
        self.stack.setCurrentIndex(i)
        if i == DIAG_TAB:
            self.update_diagnostics()
        elif self.session and i in self.pages and i != 3:
            self.refresh_page(i)

    def refresh_page(self, i: int) -> None:
        if not (self.session and self.last_summary) or i not in self.pages or i == 3:
            return
        self.pages[i].refresh(self.session, self.last_summary, self.last_counters)

    def start_recording(self, purpose: str = "test") -> None:
        d = self.selected_device()
        if not d:
            return
        if self.session and self.session.state == "Recording":
            return
        rate = self.rate_box.currentData()
        try:
            self.capture = MockCapture(rate_hz=rate or 1000) if d.simulated else dd_capture(simulated=False)
        except CaptureError as e:
            QMessageBox.warning(self, "MouseScope", str(e))
            return
        cpi = purpose == "cpi"
        cfg = SessionConfig(device=d, configured_rate_hz=rate,
                            duration_s=None if cpi else self.dur_box.currentData(),
                            warmup_s=0.0 if cpi else float(self.warm_box.currentData()),
                            backend=self.capture.backend_name, simulated=d.simulated, purpose=purpose)
        self.session = Session(cfg)
        self.save_choices()
        self._wrong_device_warned = False
        self.session.t_start_ns = perf()
        if QApplication.applicationState() != Qt.ApplicationActive:
            self.session.focus(self.session.t_start_ns, False)
        try:
            self.capture.start(d.handle)
        except CaptureError as e:
            self.session = None
            self.capture = None
            QMessageBox.warning(self, "MouseScope", f"Could not start capture:\n{e}")
            return
        for w in (self.device_box, self.rate_box, self.dur_box, self.warm_box, self.identify_btn):
            w.setEnabled(False)
        if cpi:
            self.cpi_page.set_recording(True)
            self.start_btn.setEnabled(False)
        else:
            self.start_btn.setText("Stop recording")
            self.start_btn.setProperty("recording", True)
            self.start_btn.style().polish(self.start_btn)
            self.cpi_page.go.setEnabled(False)
        self.alert.hide()
        self.settings_page.set_recording(True)
        self.timer.start()
        self.update_views(force=True)

    def stop_recording(self, state: str, manual: bool = False) -> None:
        if not self.session or self.session.state != "Recording":
            return
        t = perf()
        if self.capture:
            self.capture.stop()
            self.session.add(self.capture.take())
            self.last_counters = self.capture.counters()
            if state == "Interrupted" and self.session.notes:
                self.last_counters.device_removed = True
        self.session.stop(t, state)
        self.timer.stop()
        for w in (self.device_box, self.rate_box, self.dur_box, self.warm_box):
            w.setEnabled(True)
        self.identify_btn.setEnabled(sys.platform == "win32")
        self.start_btn.setText("Start recording")
        self.start_btn.setProperty("recording", False)
        self.start_btn.style().polish(self.start_btn)
        self.start_btn.setEnabled(True)
        self.cpi_page.go.setEnabled(True)
        self.settings_page.set_recording(False)
        self.update_views(force=True)
        if self.session.config.purpose == "cpi":
            self.cpi_page.set_recording(False)
            self.cpi_page.add_trial(self.last_summary)
        for i in self.pages:
            self.refresh_page(i)
        self.update_diagnostics()
        if state == "Interrupted":
            self.alert.setText("Recording interrupted: the selected mouse was disconnected. "
                               "This session is not valid. Reconnect, press ↻ and start a new one.")
            self.alert.show()

    def on_tick(self) -> None:
        if self.identify_until:
            if perf() >= self.identify_until:
                self.finish_identify()
            return
        if not (self.session and self.capture):
            return
        self.session.add(self.capture.take())
        self._tick += 1
        c = self.capture.counters()
        self.last_counters = c
        now = perf()
        if c.device_removed:
            self.session.notes.append("a Windows device-removal notification")
            self.stop_recording("Interrupted")
            return
        if not self.session.config.simulated and self._tick % 20 == 0:     # backup check, once a second
            present = dd.present_handles()
            if present is not None and self.session.config.device.handle not in present:
                self.session.notes.append("MouseScope's once-a-second device check")
                self.stop_recording("Interrupted")
                return
        elapsed = (now - self.session.t_start_ns) / 1e9
        if (not self._wrong_device_warned and elapsed > 3 and c.records_selected == 0
                and c.records_other_device > 300):
            self._wrong_device_warned = True
            self.alert.setText("No input from the selected device, but another mouse is moving. You may have "
                               "picked the wrong entry: stop, press Identify, move the mouse, and start again.")
            self.alert.show()
        if self.capture.running is False and not self.session.config.simulated:
            self.alert.setText(f"Capture stopped unexpectedly: {c.last_error or 'unknown error'}")
            self.alert.show()
            self.stop_recording("Interrupted")
            return
        cfg = self.session.config
        if cfg.duration_s and now - self.session.t_start_ns >= (cfg.duration_s + cfg.warmup_s) * 1e9:
            self.stop_recording("Complete")
            return
        if self._tick % 4 == 0:              # numbers 5x a second, charts 2x a second while recording
            self.update_views(charts=self._tick % 10 == 0)
        if self._tick % 20 == 0:
            self.update_diagnostics()

    def on_app_state(self, state) -> None:
        if self.session and self.session.state == "Recording":
            active = state == Qt.ApplicationActive
            self.session.focus(perf(), active)
            if not active:
                self.alert.setText("MouseScope lost focus during the test. Windows 11 slows down mouse input "
                                   "for background apps, so this session is marked Limited.")
                self.alert.show()

    # ------------------------------------------------------------------ views
    def update_views(self, force: bool = False, charts: bool = True) -> None:
        s = self.session
        if not s:
            return
        now = perf()
        recording = s.state == "Recording"
        in_warmup = recording and now < s.analysis_start_ns
        summ = s.summary(now, self.last_counters)
        self.last_summary = summ
        q = summ["quality"]

        if recording:
            col = T.WARN if (in_warmup or s.config.simulated) else T.VALID
            txt = "Warm-up" if in_warmup else ("Recording (simulated)" if s.config.simulated else "Recording")
        else:
            col = {"Complete": T.MUTED, "Interrupted": T.INVALID}.get(s.state, T.MUTED)
            txt = s.state
        self.status.setText(f'<span style="color:{col}">●</span> {txt}')

        nom = summ["nominal_us"]
        if in_warmup:
            left = (s.analysis_start_ns - now) / 1e9
            self.c_rate.set("…", f"warming up, {left:.1f} s")
        elif summ["rate_hz"] is not None:
            self.c_rate.set(f"{summ['rate_hz']:,.1f}", "records/s · whole window", q["rate"][0])
        else:
            self.c_rate.set("—", "records/s")
        self.c_nominal.set(f"{nom:,.1f}" if nom else "—",
                           "µs · from configured rate" if nom else "set the configured rate")
        st = summ["intervals"]
        if st and summ["n_intervals"] >= stats.MIN_INTERVALS_FOR_PERCENTILES:
            self.c_mean.set(f"{st['mean_us']:,.1f}",
                            f"µs · {summ['individual_share']:.0%} individually timestamped", q["intervals"][0])
        else:
            why = "waiting for data" if summ["n_analysed"] < 30 else "unavailable: records arrived in batches"
            self.c_mean.set("—", why)
        self.c_count.set(f"{summ['n_analysed']:,}", f"records · {summ['duration_s']:.1f} s analysed")

        def qtext(name, key):
            cls, reasons = q[key]
            return (f'<span style="color:{T.TONE[cls]}">{T.SYMBOL[cls]} {name}: {cls}</span>'
                    + (f' <span style="color:{T.MUTED}">({"; ".join(reasons)})</span>' if reasons else ""))
        if not in_warmup:
            fs = summ["focus_split"]
            bg = (f'<br><span style="color:{T.WARN}">In front: {fs["focused_rate"] or 0:,.0f} records/s over '
                  f'{fs["focused_s"]:.1f} s · in background: {fs["background_rate"] or 0:,.0f} records/s over '
                  f'{fs["background_s"]:.1f} s</span>') if fs["background_s"] > 0 else ""
            self.quality.setText(qtext("Event rate", "rate") + "<br>" + qtext("Intervals", "intervals") + bg)
        else:
            self.quality.setText("")

        if recording and s.config.purpose == "cpi":
            self.cpi_page.live_update(summ)
        if not force and recording and (not charts or not self.live_box.isChecked()):
            return
        cur = self.stack.currentIndex()
        if cur in self.pages and recording:
            self.refresh_page(cur)
        ev = s.events()
        t0, t1 = s.analysis_start_ns, s.end_ns(now)
        times, rate = stats.rolling_rate(ev["t_ns"], t0, t1)
        self.rate_curve.setData(times, rate)
        self.rate_chart.caption.setText("1 s rolling window, stepped every 100 ms · stationary time counts as 0")
        if nom:
            self.rate_ref.setValue(1e6 / nom)
            self.rate_ref.show()
        else:
            self.rate_ref.hide()
        if len(rate):
            lo, hi = float(rate.min()), float(rate.max())
            if nom:
                lo, hi = min(lo, 1e6 / nom), max(hi, 1e6 / nom)
            pad = max(10.0, (hi - lo) * 0.15)
            self.rate_chart.plot.setYRange(max(0, lo - pad), hi + pad, padding=0)
        us = summ["_iv_ns"].astype(np.float64) / 1000.0
        h = stats.histogram(us, nom)
        if len(h["counts"]):
            centers = (h["edges"][:-1] + h["edges"][1:]) / 2
            width = (h["edges"][1] - h["edges"][0]) * 0.85
            self.hist_bars.setOpts(x=centers, height=h["counts"], width=width)
            self.hist_chart.plot.setXRange(h["lo"], h["hi"], padding=0.02)
        else:
            self.hist_bars.setOpts(x=[], height=[], width=1)
        if nom:
            self.hist_ref.setValue(nom)
            self.hist_ref.show()
        else:
            self.hist_ref.hide()
        outside = h["below"] + h["above"]
        self.hist_chart.caption.setText(
            f"Individually timestamped records only · n = {summ['n_intervals']:,}"
            + (f" · {outside:,} outside the plotted range (longest {us.max():,.0f} µs)" if outside else "")
            + (" · dashed line = nominal" if nom else ""))

    def update_banner(self) -> None:
        d = self.selected_device()
        if d and d.simulated:
            self.banner.setText("Simulated mouse: demo data generated by MouseScope. Use it to try the app; "
                                "its numbers are not measurements of any real mouse.")
            self.banner.show()
        elif sys.platform != "win32":
            self.banner.setText("Real capture needs Windows. Only the simulated mouse is available here.")
            self.banner.show()
        else:
            self.banner.hide()

    def update_footer(self) -> None:
        d = self.selected_device()
        tail = "SIMULATED DATA" if d and d.simulated else "Windows Raw Input · software-observed timing"
        self.footer.setText(f"MouseScope {__version__} · methodology {METHODOLOGY} · {tail}")

    def update_diagnostics(self) -> None:
        e = self.env
        tf = e["timing_floor"]
        lines = ["SELF-TEST",
                 f"  OS: {e['os']}",
                 f"  Python: {e['python']} · CPU: {e['cpu']}",
                 f"  Clock: {e['clock']} · QPC frequency: {e['qpc_hz'] or 'n/a'} Hz",
                 f"  Host timing floor (back-to-back clock reads): min step {tf['min_step_ns']} ns, "
                 f"median {tf['median_step_ns']:.0f} ns, P99 {tf['p99_step_ns']:.0f} ns, max {tf['max_step_ns']:,} ns",
                 f"  RAWINPUT mouse record size: {e['record_size']} bytes (expected 48)"
                 + ("" if e["record_size"] == 48 else "  <-- MISMATCH"),
                 f"  Python thread switch interval: {e['switch_interval_ms']:.1f} ms",
                 "", "MICE (Raw Input)"]
        for d in self.devices:
            lines.append(f"  [{d.handle:#x}] {d.label}")
            lines.append(f"      connection: {d.connection}"
                         + (f"  (evidence: {'; '.join(d.evidence)})" if d.evidence else ""))
            if not d.simulated:
                lines.append(f"      buttons: {d.buttons} · horizontal wheel: {d.has_hwheel} · "
                             f"driver-reported sample rate: {d.driver_sample_rate} (not a measurement)")
                lines.append(f"      container: {d.container_id or 'n/a'} · key: {d.stable_key}")
                lines.append(f"      path: {d.path}")
        c = self.last_counters
        lines += ["", "CAPTURE HEALTH (last/current session)",
                  f"  records seen (all mice): {c.records_total:,} · selected mouse: {c.records_selected:,} · "
                  f"other mice: {c.records_other_device:,} · unidentified: {c.records_unidentified:,}",
                  f"  wake-ups with input: {c.wakes_with_input:,} · largest batch: {c.max_batch} · "
                  f"MouseScope-dropped: {c.app_dropped_records} · read errors: {c.read_errors} · "
                  f"fallback-path records: {c.message_path_records} · malformed blocks: {c.malformed_blocks}",
                  *[f"  other device {h:#x} ({self.device_names().get(h, 'not in list')}): {v[0]:,} records, "
                    f"{v[1]:,} moving, Σdx {v[2]:+,}, Σdy {v[3]:+,}" for h, v in sorted(c.other_devices.items())],
                  "  records per wake-up: " + (", ".join(f"{k}: {v:,}" for k, v in sorted(c.batch_sizes.items())[:12])
                                               or "n/a"),
                  f"  device notifications from Windows: {len(c.device_events)}"
                  + (" · recent: " + ", ".join(f"{k} {h:#x}" for _, k, h in c.device_events[-6:]) if c.device_events else "")
                  + (f" · last error: {c.last_error}" if c.last_error else "")]
        s = self.last_summary
        if s:
            lines += ["", "LAST SESSION: MOVEMENT, BUTTONS, WHEEL (raw)",
                      f"  net movement: Σdx {s['sum_dx']:+,} · Σdy {s['sum_dy']:+,} counts (+x right, +y toward you)",
                      f"  movement records: {s['n_movement']:,} · absolute-coordinate records: {s['n_absolute']}",
                      "  buttons down/up: " + ", ".join(f"{k} {v[0]}/{v[1]}" for k, v in s["buttons"].items()),
                      f"  vertical wheel: {s['wheel_v'][0]} records, sum {s['wheel_v'][1]:+}, values {s['wheel_v'][2]}",
                      f"  horizontal wheel: {s['wheel_h'][0]} records, sum {s['wheel_h'][1]:+}, values {s['wheel_h'][2]}",
                      f"  focus losses: {s['focus_lost']}"]
        self.diag.setPlainText("\n".join(lines))

    def rerun_selftest(self) -> None:
        self.env = environment.collect()
        self.update_diagnostics()

    # ------------------------------------------------------------------ output
    def copy_results(self) -> None:
        if not (self.session and self.last_summary):
            QMessageBox.information(self, "MouseScope", "Record a session first.")
            return
        s = self.session.summary(perf(), self.last_counters)
        text = self.session.report_text(s, self.last_counters, self.env, self.device_names())
        if self.cpi_page.trials:
            text += "\n\n" + "\n".join(self.cpi_page.report_lines())
        QApplication.clipboard().setText(text)
        self.copy_btn.setText("Copied ✓")
        QTimer.singleShot(1500, lambda: self.copy_btn.setText("Copy results"))

    def export_csv(self) -> None:
        if not self.session:
            QMessageBox.information(self, "MouseScope", "Record a session first.")
            return
        stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
        tag = "SIMULATED_" if self.session.config.simulated else ""
        path, _ = QFileDialog.getSaveFileName(self, "Export raw records",
                                              os.path.join(os.path.expanduser("~"), f"MouseScope_{tag}{stamp}.csv"),
                                              "CSV files (*.csv)")
        if not path:
            return
        n = self.session.export_csv(path)
        s = self.session.summary(perf(), self.last_counters)
        with open(os.path.splitext(path)[0] + "_summary.md", "w", encoding="utf-8") as f:
            f.write(self.session.report_text(s, self.last_counters, self.env, self.device_names()))
        QMessageBox.information(self, "MouseScope", f"Saved {n:,} records and a summary next to it.")

    def set_theme(self, name: str) -> None:
        """Switch theme by rebuilding the window's widgets (charts included) with the new colours."""
        if name == T.current or (self.session and self.session.state == "Recording"):
            return
        self.save_choices()
        T.apply(name)
        self.settings.setValue("ui/theme", T.current)
        trials = self.cpi_page.trials
        tab = self.tab_group.checkedId()
        self.tab_group.deleteLater()
        self._build()                          # replaces the central widget; Qt deletes the old one
        self.cpi_page.trials = trials
        self.cpi_page._render()
        self.restore_choices(geometry=False)
        self.refresh_devices()
        if self.session:
            self.update_views(force=True)
            for i in self.pages:
                self.refresh_page(i)
        self.update_diagnostics()
        self.tab_group.button(tab).click()

    def open_data_folder(self) -> None:
        path = log_dir()
        if sys.platform == "win32":
            os.startfile(path)
        else:
            QMessageBox.information(self, "MouseScope", path)

    def show_about(self) -> None:
        box = QMessageBox(self)
        box.setWindowTitle("About MouseScope")
        box.setIconPixmap(app_pixmap(64))
        box.setTextFormat(Qt.RichText)
        box.setText(about_html(log_dir(), T.MUTED))
        box.exec()

    def restore_choices(self, geometry: bool = True) -> None:
        st = self.settings
        geo = st.value("window/geometry")
        if geometry and geo is not None:
            self.restoreGeometry(geo)
        for box, key, values in ((self.rate_box, "test/rate", RATES), (self.dur_box, "test/duration", DURATIONS),
                                 (self.warm_box, "test/warmup", WARMUPS)):
            v = st.value(key)
            if v is not None:
                v = None if v in ("", "None") else int(float(v))
                if v in values:
                    box.setCurrentIndex(values.index(v))
        self.live_box.setChecked(str(st.value("test/live_charts", "false")).lower() == "true")
        self._remembered_device = st.value("test/device_key")

    def save_choices(self) -> None:
        st = self.settings
        st.setValue("window/geometry", self.saveGeometry())
        st.setValue("test/rate", str(self.rate_box.currentData()))
        st.setValue("test/duration", str(self.dur_box.currentData()))
        st.setValue("test/warmup", str(self.warm_box.currentData()))
        st.setValue("test/live_charts", "true" if self.live_box.isChecked() else "false")
        d = self.selected_device()
        if d and not d.simulated:
            st.setValue("test/device_key", d.stable_key)

    def closeEvent(self, event) -> None:
        self.save_choices()
        if self.capture:
            self.capture.stop()
        super().closeEvent(event)


def dd_capture(simulated: bool) -> CaptureBase:
    if simulated:
        return MockCapture()
    from ..acquisition.windows_raw_input import WindowsRawInputCapture
    return WindowsRawInputCapture()


def log_dir() -> str:
    d = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "MouseScope")
    os.makedirs(d, exist_ok=True)
    return d


def install_crash_handler() -> None:
    """The .exe has no console, so unexpected errors are written to a log file and shown in a dialog."""
    def hook(exc_type, exc, tb):
        text = "".join(traceback.format_exception(exc_type, exc, tb))
        path = os.path.join(log_dir(), "crash.log")
        try:
            with open(path, "a", encoding="utf-8") as f:
                f.write(f"\n--- {dt.datetime.now().isoformat(timespec='seconds')} MouseScope {__version__}\n{text}")
        except OSError:
            path = "(could not write log)"
        sys.__excepthook__(exc_type, exc, tb)
        try:
            QMessageBox.critical(None, "MouseScope", f"Something went wrong.\n\n{exc!r}\n\nDetails were saved to:\n{path}")
        except Exception:
            pass
    sys.excepthook = hook


def run_smoke_test(app: QApplication, w: "MainWindow") -> None:
    """--smoke-test: record 3 s from the simulated mouse, check the result, exit 0 (pass) or 1 (fail).
    Used by the automatic build to prove the packaged app starts and works."""
    w.device_box.setCurrentIndex(w.device_box.count() - 1)          # the simulated mouse is always last
    w.dur_box.setCurrentIndex(DURATIONS.index(5))
    w.warm_box.setCurrentIndex(WARMUPS.index(0))
    w.start_recording()

    def check():
        s = w.session
        summ = s.summary(perf(), w.last_counters) if s else None
        ok = bool(s and s.state == "Complete" and summ and summ["n_analysed"] > 1000 and summ["rate_hz"])
        msg = (f"MouseScope {__version__} smoke test: {'PASS' if ok else 'FAIL'}; "
               f"state={s.state if s else None}; records={summ['n_analysed'] if summ else 0}; "
               f"rate={summ['rate_hz'] if summ else None}\n")
        with open(os.path.join(log_dir(), "smoke-test.txt"), "w", encoding="utf-8") as f:
            f.write(msg)
        print(msg, end="")
        app.exit(0 if ok else 1)
    QTimer.singleShot(6500, check)


def main() -> int:
    # Let the capture thread get the GIL back quickly after Windows wakes it (default is 5 ms).
    # Affects only this Python process.
    sys.setswitchinterval(0.001)
    install_crash_handler()
    set_taskbar_identity()
    smoke = "--smoke-test" in sys.argv
    if not smoke and not claim_single_instance():
        return 0          # already running: the existing window was brought to the front
    app = QApplication(sys.argv)
    app.setWindowIcon(app_icon())
    app.setApplicationName("MouseScope")
    pg.setConfigOptions(antialias=False)   # cheaper redraws while capturing (owner test T13)
    env = environment.collect()
    if sys.platform == "win32" and not env["is_64bit"]:
        QMessageBox.critical(None, "MouseScope", "MouseScope needs 64-bit Python.")
        return 1
    w = MainWindow(env)
    w.show()
    if smoke:
        run_smoke_test(app, w)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
