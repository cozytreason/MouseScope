"""Draw MouseScope's icons and installer artwork.

Run from the project root:  python scripts/make_icons.py
Writes assets/mousescope.ico (16-256 px), assets/mousescope.png (512 px),
assets/installer-side*.bmp and assets/installer-small*.bmp (Inno Setup wizard images).
Needs PySide6 and Pillow. Small icon sizes are drawn separately with thicker lines so they stay crisp.
"""

from __future__ import annotations

import io
import os
import sys

from PIL import Image
from PySide6.QtCore import QBuffer, QPointF, QRectF, Qt
from PySide6.QtGui import (QColor, QFont, QGuiApplication, QImage, QLinearGradient, QPainter,
                           QPainterPath, QPen)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ASSETS = os.path.join(ROOT, "assets")

BG_TOP, BG_BOTTOM = QColor("#22324A"), QColor("#0E141D")
BORDER = QColor("#3A4C66")
BLUE = QColor("#80B5FF")
GREEN = QColor("#80D2AF")
TEXT, MUTED = QColor("#E4EFFC"), QColor("#94A6BD")


def draw_icon(size: int) -> QImage:
    img = QImage(size, size, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    s = float(size)
    small = size <= 32

    # Rounded-square tile with a soft vertical gradient.
    tile = QRectF(s * 0.03, s * 0.03, s * 0.94, s * 0.94)
    g = QLinearGradient(0, 0, 0, s)
    g.setColorAt(0, BG_TOP)
    g.setColorAt(1, BG_BOTTOM)
    p.setBrush(g)
    p.setPen(QPen(BORDER, max(1.0, s * 0.012)) if not small else Qt.NoPen)
    p.drawRoundedRect(tile, s * 0.22, s * 0.22)

    # Faint scope grid (large sizes only).
    if size >= 64:
        p.setPen(QPen(QColor(128, 181, 255, 28), max(1.0, s * 0.006)))
        for k in (0.30, 0.50, 0.70):
            p.drawLine(QPointF(s * 0.12, s * k), QPointF(s * 0.88, s * k))
            p.drawLine(QPointF(s * k, s * 0.12), QPointF(s * k, s * 0.88))

    # Mouse body.
    lw = s * (0.085 if small else 0.055)
    body = QRectF(s * 0.32, s * 0.17, s * 0.36, s * 0.62)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(BLUE, lw, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawRoundedRect(body, s * 0.18, s * 0.18)
    # Button split and scroll wheel.
    if not small:
        p.setPen(QPen(BLUE, lw * 0.75, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(s * 0.50, s * 0.19), QPointF(s * 0.50, s * 0.30))
        p.setPen(QPen(BLUE, lw * 1.1, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(s * 0.50, s * 0.32), QPointF(s * 0.50, s * 0.39))

    # Oscilloscope trace crossing the mouse: the "scope".
    tw = s * (0.09 if small else 0.06)
    path = QPainterPath(QPointF(s * 0.10, s * 0.60))
    if small:
        pts = [(0.36, 0.60), (0.45, 0.44), (0.55, 0.76), (0.64, 0.60), (0.90, 0.60)]
    else:
        pts = [(0.30, 0.60), (0.38, 0.60), (0.44, 0.42), (0.50, 0.78), (0.56, 0.50), (0.61, 0.60), (0.90, 0.60)]
    for x, y in pts:
        path.lineTo(QPointF(s * x, s * y))
    glow = QColor(GREEN)
    glow.setAlpha(34)
    if not small:
        p.setPen(QPen(glow, tw * 1.9, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPath(path)
    p.setPen(QPen(GREEN, tw, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPath(path)
    p.end()
    return img


def to_pil(img: QImage) -> Image.Image:
    buf = QBuffer()
    buf.open(QBuffer.ReadWrite)
    img.save(buf, "PNG")
    return Image.open(io.BytesIO(bytes(buf.data()))).convert("RGBA")


def wizard_side(w: int, h: int) -> Image.Image:
    img = QImage(w, h, QImage.Format_RGB32)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    g = QLinearGradient(0, 0, 0, h)
    g.setColorAt(0, QColor("#1B2635"))
    g.setColorAt(1, QColor("#0B1018"))
    p.fillRect(0, 0, w, h, g)
    p.setPen(QPen(QColor(128, 181, 255, 22), max(1, w // 160)))
    step = max(8, w // 8)
    for x in range(0, w, step):
        p.drawLine(x, 0, x, h)
    for y in range(0, h, step):
        p.drawLine(0, y, w, y)
    ic = draw_icon(int(w * 0.62))
    p.drawImage(int(w * 0.19), int(h * 0.12), ic)
    f = QFont("Segoe UI", max(8, int(w * 0.085)))
    f.setBold(True)
    p.setFont(f)
    p.setPen(TEXT)
    p.drawText(QRectF(0, h * 0.58, w, h * 0.08), Qt.AlignCenter, "MouseScope")
    f2 = QFont("Segoe UI", max(6, int(w * 0.05)))
    p.setFont(f2)
    p.setPen(MUTED)
    p.drawText(QRectF(0, h * 0.66, w, h * 0.06), Qt.AlignCenter, "Beyond the specifications.")
    p.end()
    return to_pil(img).convert("RGB")


def main() -> None:
    QGuiApplication(sys.argv)
    os.makedirs(ASSETS, exist_ok=True)
    sizes = [16, 20, 24, 32, 40, 48, 64, 128, 256]
    frames = [to_pil(draw_icon(n)) for n in sizes]
    big = frames[-1]
    big.save(os.path.join(ASSETS, "mousescope.ico"), format="ICO", sizes=[(n, n) for n in sizes],
             append_images=frames[:-1])
    to_pil(draw_icon(512)).save(os.path.join(ASSETS, "mousescope.png"))
    for scale, name in ((1, ""), (2, "@2x")):
        wizard_side(164 * scale, 314 * scale).save(os.path.join(ASSETS, f"installer-side{name}.bmp"))
        to_pil(draw_icon(55 * scale)).convert("RGBA")
        small = Image.new("RGB", (55 * scale, 55 * scale), (255, 255, 255))
        ic = to_pil(draw_icon(55 * scale))
        small.paste(ic, (0, 0), ic)
        small.save(os.path.join(ASSETS, f"installer-small{name}.bmp"))
    print("icons written to", ASSETS)


if __name__ == "__main__":
    main()
