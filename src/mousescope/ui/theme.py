"""Colours (brief §30 palette) and the Qt style sheet, matched to the owner's mockup."""

BG = "#10151E"
CARD = "#1B2635"
SURFACE = "#2A3B51"
TEXT = "#E4EFFC"
MUTED = "#94A6BD"
ACCENT = "#80B5FF"
VALID = "#80D2AF"
WARN = "#E8B678"
INVALID = "#E89591"
GRID = "#35445B"

TONE = {"Valid": VALID, "Limited": WARN, "Invalid": INVALID, "neutral": MUTED}
SYMBOL = {"Valid": "✓", "Limited": "!", "Invalid": "✕"}   # never colour alone

FONT = '"Segoe UI Variable Text", "Segoe UI", "Inter", sans-serif'

STYLE = f"""
QWidget {{ background: {BG}; color: {TEXT}; font-family: {FONT}; font-size: 13px; }}
QLabel {{ background: transparent; }}
QLabel#title {{ font-size: 19px; font-weight: 700; }}
QLabel#subtitle {{ color: {MUTED}; font-size: 11px; }}
QLabel#section {{ color: {MUTED}; font-size: 10px; font-weight: 600; letter-spacing: 0.6px; }}
QLabel#caption {{ color: {MUTED}; font-size: 11px; }}
QLabel#fieldLabel {{ color: {TEXT}; font-size: 12px; font-weight: 600; }}
QLabel#statTitle {{ color: {MUTED}; font-size: 11px; }}
QLabel#statValue {{ font-size: 22px; font-weight: 700; }}
QLabel#statUnit {{ color: {MUTED}; font-size: 11px; }}
QLabel#banner {{ background: #3a2f1f; color: {WARN}; border: 1px solid #5a4528; border-radius: 8px; padding: 7px 10px; font-size: 12px; }}
QLabel#alert {{ background: #3a2224; color: {INVALID}; border: 1px solid #5a3236; border-radius: 8px; padding: 7px 10px; font-size: 12px; }}
QLabel#footer {{ color: {MUTED}; font-size: 11px; }}
QFrame#card {{ background: {CARD}; border: 1px solid {GRID}; border-radius: 10px; }}
QFrame#iconBox {{ background: {SURFACE}; border-radius: 9px; }}
QPushButton#tab {{
    background: {CARD}; color: {MUTED}; border: 1px solid {GRID}; border-radius: 7px;
    padding: 7px 0px; font-size: 12px; }}
QPushButton#tab:hover {{ color: {TEXT}; }}
QPushButton#tab:checked {{ background: {SURFACE}; color: {TEXT}; border-color: #4a5f7c; font-weight: 600; }}
QPushButton#tab:disabled {{ color: #5b6b80; }}
QPushButton {{
    background: {CARD}; color: {TEXT}; border: 1px solid {GRID}; border-radius: 8px; padding: 7px 12px; }}
QPushButton:hover {{ border-color: #4a5f7c; }}
QPushButton:disabled {{ color: #5b6b80; }}
QPushButton#primary {{ background: {SURFACE}; border-color: #4a5f7c; font-size: 14px; font-weight: 600; padding: 11px; }}
QPushButton#primary[recording="true"] {{ background: #213a33; border-color: {VALID}; color: {VALID}; }}
QComboBox {{
    background: {BG}; border: 1px solid {GRID}; border-radius: 8px; padding: 7px 10px; font-weight: 600; }}
QComboBox:hover {{ border-color: #4a5f7c; }}
QComboBox::drop-down {{ border: none; width: 22px; }}
QComboBox QAbstractItemView {{ background: {CARD}; border: 1px solid {GRID}; selection-background-color: {SURFACE}; }}
QCheckBox {{ color: {MUTED}; font-size: 12px; }}
QPlainTextEdit {{ background: {CARD}; border: 1px solid {GRID}; border-radius: 10px; padding: 8px;
    font-family: "Cascadia Mono", "Consolas", monospace; font-size: 12px; }}
QScrollArea {{ border: none; }}
QTableWidget {{ background: {CARD}; border: 1px solid {GRID}; border-radius: 10px; font-size: 12px;
    selection-background-color: {SURFACE}; selection-color: {TEXT}; }}
QHeaderView::section {{ background: {CARD}; color: {MUTED}; border: none; border-bottom: 1px solid {GRID};
    padding: 5px 4px; font-size: 11px; font-weight: 600; }}
QSpinBox, QDoubleSpinBox {{ background: {BG}; border: 1px solid {GRID}; border-radius: 8px; padding: 6px 8px;
    font-weight: 600; }}
QSpinBox::up-button, QSpinBox::down-button, QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{ width: 16px; border: none; }}
QScrollBar:vertical {{ background: {BG}; width: 8px; }}
QScrollBar::handle:vertical {{ background: {GRID}; border-radius: 4px; min-height: 30px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QToolTip {{ background: {CARD}; color: {TEXT}; border: 1px solid {GRID}; }}
"""
