"""Small shared widgets."""

from __future__ import annotations

import pyqtgraph as pg
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout

from . import theme as T


def card() -> QFrame:
    f = QFrame()
    f.setObjectName("card")
    return f


def label(text: str, name: str = "", wrap: bool = False) -> QLabel:
    lb = QLabel(text)
    if name:
        lb.setObjectName(name)
    lb.setWordWrap(wrap)
    return lb


class StatCard(QFrame):
    def __init__(self, title: str) -> None:
        super().__init__()
        self.setObjectName("card")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(2)
        lay.addWidget(label(title, "statTitle"))
        self.value = label("—", "statValue")
        self.unit = label("", "statUnit", wrap=True)
        lay.addWidget(self.value)
        lay.addWidget(self.unit)

    def set(self, value: str, unit: str, tone: str = "") -> None:
        self.value.setText(value)
        self.unit.setText(unit)
        self.value.setStyleSheet(f"color: {T.TONE.get(tone, T.TEXT)};" if tone else "")


class ChartCard(QFrame):
    def __init__(self, title: str, x_label: str, y_label: str) -> None:
        super().__init__()
        self.setObjectName("card")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 10, 12, 8)
        lay.setSpacing(4)
        lay.addWidget(label(title.upper(), "section"))
        self.caption = label("", "caption", wrap=True)
        lay.addWidget(self.caption)
        self.plot = pg.PlotWidget()
        self.plot.setBackground(T.CARD)
        self.plot.setFixedHeight(200)
        self.plot.showGrid(x=False, y=True, alpha=0.25)
        self.plot.setMenuEnabled(False)
        self.plot.setMouseEnabled(x=False, y=False)
        self.plot.hideButtons()
        for ax in ("left", "bottom"):
            a = self.plot.getAxis(ax)
            a.setPen(pg.mkPen(T.GRID))
            a.setTextPen(pg.mkPen(T.MUTED))
        self.plot.setLabel("bottom", x_label, color=T.MUTED)
        self.plot.setLabel("left", y_label, color=T.MUTED)
        lay.addWidget(self.plot)
