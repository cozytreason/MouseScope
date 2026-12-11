"""Render README screenshots, banner and social preview from labelled demo data.

Run from the project root:  python scripts/make_screenshots.py
Writes docs/images/{overview,timing,motion,buttons,banner,social-preview}.png.
The demo session is synthetic (simulated mouse); the app's footer says SIMULATED DATA and the
README says the screenshots use demo data.
"""

from __future__ import annotations

import os
import sys

os.environ.setdefault("QT_SCALE_FACTOR", "2")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
OUT = os.path.join(ROOT, "docs", "images")

import numpy as np  # noqa: E402
from PySide6.QtCore import QRectF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QFont, QImage, QLinearGradient, QPainter, QPixmap  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from mousescope.acquisition import records  # noqa: E402
from mousescope.acquisition.base import CaptureCounters  # noqa: E402
from mousescope.acquisition.device_discovery import simulated_device  # noqa: E402
from mousescope.core import environment  # noqa: E402
from mousescope.core.session import Session, SessionConfig  # noqa: E402
from mousescope.ui.app import MainWindow, app_pixmap  # noqa: E402


def demo_session() -> tuple[Session, CaptureCounters]:
    rng = np.random.default_rng(7)
    n = 22_000
    iv = np.clip(rng.normal(1_000_000, 55_000, n), 400_000, None)
    iv[rng.choice(n, 4, replace=False)] *= 5                     # a few longer gaps
    t = np.cumsum(iv).astype(np.int64)
    ev = np.zeros(n, records.EVENT_DTYPE)
    ev["t_ns"] = t
    ev["batch_n"] = np.where(rng.random(n) < 0.015, 2, 1)
    phase = np.cumsum(np.full(n, 2 * np.pi / 900))
    r = 6 + 2 * np.sin(phase / 7)
    ev["dx"] = np.round(r * np.cos(phase) + rng.normal(0, 0.5, n))
    ev["dy"] = np.round(r * np.sin(phase) + rng.normal(0, 0.5, n))
    for k, (d, u) in enumerate(records.BUTTON_FLAGS.values()):
        ev["btn"][4000 + k * 2500] |= d
        ev["btn"][4090 + k * 2500] |= u
    for k in range(5):
        ev["btn"][17000 + k * 150] |= records.RI_MOUSE_WHEEL
        ev["wheel"][17000 + k * 150] = 120
        ev["btn"][18000 + k * 150] |= records.RI_MOUSE_WHEEL
        ev["wheel"][18000 + k * 150] = -120
    ev["path"] = records.PATH_MOCK
    cfg = SessionConfig(device=simulated_device(), configured_rate_hz=1000, duration_s=20, warmup_s=2,
                        backend="Simulated (mock)", simulated=True)
    s = Session(cfg, t_start_ns=0)
    s.add([ev])
    s.stop(int(t[-1]) + 1_000_000)
    c = CaptureCounters(records_total=n, records_selected=n, wakes_with_input=int((ev["batch_n"] == 1).sum()),
                        batch_sizes={1: int((ev["batch_n"] == 1).sum()), 2: int((ev["batch_n"] == 2).sum() // 2)},
                        max_batch=2)
    return s, c


def grab(w: MainWindow, tab: int, name: str, scroll: int = 0) -> QPixmap:
    w.tab_group.button(tab).click()
    QApplication.processEvents()
    if tab == 0:
        w.scroll.verticalScrollBar().setValue(scroll)
    QApplication.processEvents()
    pm = w.grab()
    pm.save(os.path.join(OUT, f"{name}.png"))
    return pm


def card_image(w: int, h: int, shot: QPixmap, tagline: str, big: bool) -> QImage:
    img = QImage(w, h, QImage.Format_RGB32)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    g = QLinearGradient(0, 0, w, h)
    g.setColorAt(0, QColor("#141C28"))
    g.setColorAt(1, QColor("#0B1018"))
    p.fillRect(0, 0, w, h, g)
    icon = app_pixmap(512).scaled(int(h * 0.32), int(h * 0.32), Qt.KeepAspectRatio, Qt.SmoothTransformation)
    p.drawPixmap(int(w * 0.07), int(h * 0.19), icon)
    f = QFont("Inter", int(h * (0.12 if not big else 0.10)))
    f.setBold(True)
    p.setFont(f)
    p.setPen(QColor("#E4EFFC"))
    p.drawText(QRectF(w * 0.07, h * 0.52, w * 0.55, h * 0.18), Qt.AlignLeft | Qt.AlignVCenter, "MouseScope")
    f2 = QFont("Inter", int(h * (0.042 if not big else 0.034)))
    p.setFont(f2)
    p.setPen(QColor("#94A6BD"))
    p.drawText(QRectF(w * 0.07, h * 0.72, w * 0.62, h * 0.1), Qt.AlignLeft | Qt.AlignVCenter, tagline)
    # screenshot on the right, cropped to the top of the window
    sh = int(h * 0.88)
    full = shot.toImage()
    full.setDevicePixelRatio(1.0)                     # work in real pixels
    crop = QPixmap.fromImage(full.copy(0, 0, full.width(), int(full.width() * (1.05 if not big else 1.1))))
    crop = crop.scaledToHeight(sh, Qt.SmoothTransformation)
    x = w - crop.width() - int(w * 0.05)
    p.setPen(QColor("#35445B"))
    p.drawRect(x - 1, int((h - sh) / 2) - 1, crop.width() + 1, sh + 1)
    p.drawPixmap(x, int((h - sh) / 2), crop)
    p.end()
    return img


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    app = QApplication(sys.argv)
    w = MainWindow(environment.collect())
    w.resize(560, 1000)
    w.show()
    s, c = demo_session()
    w.session, w.last_counters = s, c
    w.update_views(force=True)
    for i in w.pages:
        w.refresh_page(i)
    w.banner.hide()               # the footer still says SIMULATED DATA
    QApplication.processEvents()
    over = grab(w, 0, "overview")
    grab(w, 1, "timing")
    grab(w, 2, "motion")
    grab(w, 4, "buttons")
    grab(w, 5, "settings")
    tag = "See what Windows actually receives from your mouse."
    card_image(1280, 420, over, tag, False).save(os.path.join(OUT, "banner.png"))
    card_image(1280, 640, over, tag, True).save(os.path.join(OUT, "social-preview.png"))
    print("written to", OUT)
    app.quit()


if __name__ == "__main__":
    main()
