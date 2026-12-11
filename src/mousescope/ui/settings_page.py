"""Settings tab: appearance (theme) and app information."""

from __future__ import annotations

from typing import Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter, QPixmap
from PySide6.QtWidgets import (QButtonGroup, QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton,
                               QRadioButton, QVBoxLayout)

from . import theme as T
from .pages import scroll_page
from .widgets import label


def swatch(colours: dict[str, str], w: int = 150, h: int = 26) -> QPixmap:
    """A strip previewing a theme: background, card, accent and the three status colours."""
    keys = ["BG", "CARD", "SURFACE", "ACCENT", "VALID", "WARN", "INVALID"]
    pm = QPixmap(w, h)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    seg = w / len(keys)
    for i, k in enumerate(keys):
        p.setBrush(QColor(colours[k]))
        p.setPen(QColor(colours["GRID"]))
        p.drawRoundedRect(int(i * seg) + 1, 1, int(seg) - 3, h - 2, 5, 5)
    p.end()
    return pm


class SettingsPage:
    def __init__(self, choose_theme: Callable[[str], None], open_data_folder: Callable[[], None],
                 show_about: Callable[[], None]) -> None:
        self._choose = choose_theme
        self.widget, lay = scroll_page()

        lay.addWidget(label("APPEARANCE", "section"))
        lay.addWidget(label("Choose a colour theme. It applies straight away and is remembered next time. "
                            "Result colours (✓ Valid, ! Limited, ✕ Invalid) keep the same meaning in every theme.",
                            "caption", wrap=True))
        grid = QGridLayout()
        grid.setSpacing(8)
        self.group = QButtonGroup(self.widget)
        self.cards: dict[str, QFrame] = {}
        self.radios: dict[str, QRadioButton] = {}
        for i, name in enumerate(T.THEMES):
            card = QFrame()
            card.setObjectName("themeCard")
            card.setProperty("selected", name == T.current)
            v = QVBoxLayout(card)
            v.setContentsMargins(12, 10, 12, 10)
            v.setSpacing(6)
            rb = QRadioButton(name + ("  (default)" if name == T.DEFAULT else ""))
            rb.setChecked(name == T.current)
            rb.toggled.connect(lambda on, n=name: on and self._choose(n))
            self.group.addButton(rb)
            v.addWidget(rb)
            sw = QLabel()
            sw.setPixmap(swatch(T.THEMES[name]))
            v.addWidget(sw)
            v.addWidget(label(T.DESCRIPTIONS.get(name, ""), "caption", wrap=True))
            card.mousePressEvent = lambda _e, r=rb: r.setChecked(True)
            grid.addWidget(card, i // 2, i % 2)
            self.cards[name] = card
            self.radios[name] = rb
        lay.addLayout(grid)
        self.locked = label("", "caption", wrap=True)
        lay.addWidget(self.locked)

        lay.addWidget(label("APP", "section"))
        row = QHBoxLayout()
        data = QPushButton("Open data folder")
        data.setToolTip("Crash logs and test outputs. Settings themselves are kept in your Windows user profile.")
        data.clicked.connect(open_data_folder)
        about = QPushButton("About MouseScope")
        about.clicked.connect(show_about)
        row.addWidget(data)
        row.addWidget(about)
        row.addStretch(1)
        lay.addLayout(row)
        lay.addWidget(label("Shortcuts: Ctrl+Shift+C copies the results report.", "caption", wrap=True))
        lay.addStretch(1)

    def set_recording(self, on: bool) -> None:
        """Changing theme rebuilds the window, so it's paused while a test is running."""
        for rb in self.radios.values():
            rb.setEnabled(not on)
        self.locked.setText("Theme changes are paused while a test is recording." if on else "")
