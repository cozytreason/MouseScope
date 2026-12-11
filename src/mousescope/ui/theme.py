"""Colour themes and the Qt style sheet.

Every colour in the UI comes from this module. apply(name) switches theme; the main window then
rebuilds itself so charts and widgets pick up the new colours.
Status colours (Valid / Limited / Invalid) keep the same meaning in every theme and are always
paired with a symbol, so results never rely on colour alone.
"""

from __future__ import annotations

THEMES: dict[str, dict[str, str]] = {
    "Original": dict(   # the brief's palette: midnight blue
        BG="#10151E", CARD="#1B2635", SURFACE="#2A3B51", TEXT="#E4EFFC", MUTED="#94A6BD",
        ACCENT="#80B5FF", VALID="#80D2AF", WARN="#E8B678", INVALID="#E89591", GRID="#35445B",
        HI="#4A5F7C", DIM="#5B6B80", WARN_BG="#3A2F1F", WARN_EDGE="#5A4528", BAD_BG="#3A2224",
        BAD_EDGE="#5A3236", REC_BG="#213A33"),
    "Purple": dict(
        BG="#14101E", CARD="#211A33", SURFACE="#33284D", TEXT="#EEE8FB", MUTED="#A79BC2",
        ACCENT="#B794F6", VALID="#80D2AF", WARN="#E8B678", INVALID="#E89591", GRID="#3B3155",
        HI="#5C4A86", DIM="#6B5F86", WARN_BG="#3A2D22", WARN_EDGE="#5A4530", BAD_BG="#3A2230",
        BAD_EDGE="#5A3242", REC_BG="#1F3A35"),
    "Rose": dict(
        BG="#1A1016", CARD="#281820", SURFACE="#3B2430", TEXT="#FBE9F0", MUTED="#C29AAA",
        ACCENT="#F48FB8", VALID="#80D2AF", WARN="#E8B678", INVALID="#FF8A80", GRID="#4A2E3B",
        HI="#6E4257", DIM="#7A5A68", WARN_BG="#3A2B1F", WARN_EDGE="#5A4428", BAD_BG="#3D1E22",
        BAD_EDGE="#613038", REC_BG="#203A33"),
    "Teal Graphite": dict(
        BG="#121314", CARD="#1C1E20", SURFACE="#2B2F33", TEXT="#ECEEEF", MUTED="#9BA3A8",
        ACCENT="#4FD1C5", VALID="#8BD48F", WARN="#E8B678", INVALID="#E89591", GRID="#363B40",
        HI="#4E565D", DIM="#62696F", WARN_BG="#352D20", WARN_EDGE="#54462D", BAD_BG="#382224",
        BAD_EDGE="#573237", REC_BG="#1E3533"),
    "Light": dict(
        BG="#F3F5F9", CARD="#FFFFFF", SURFACE="#E3EAF4", TEXT="#18202B", MUTED="#5B6878",
        ACCENT="#2F6FDB", VALID="#1E8A57", WARN="#A86200", INVALID="#C2403A", GRID="#D3DBE6",
        HI="#9DB2D0", DIM="#A3AFBF", WARN_BG="#FFF3E0", WARN_EDGE="#F0C98A", BAD_BG="#FDECEA",
        BAD_EDGE="#F2B8B4", REC_BG="#E3F5EC"),
}
DEFAULT = "Original"
DESCRIPTIONS = {
    "Original": "Midnight blue, MouseScope's standard look",
    "Purple": "Deep violet with lavender highlights",
    "Rose": "Dark plum with pink highlights",
    "Teal Graphite": "Neutral charcoal with teal highlights",
    "Light": "Bright background for daytime or printing screenshots",
}

SYMBOL = {"Valid": "✓", "Limited": "!", "Invalid": "✕"}   # never colour alone
FONT = '"Segoe UI Variable Text", "Segoe UI", "Inter", sans-serif'

current = DEFAULT
BG = CARD = SURFACE = TEXT = MUTED = ACCENT = VALID = WARN = INVALID = GRID = ""
HI = DIM = WARN_BG = WARN_EDGE = BAD_BG = BAD_EDGE = REC_BG = ""
TONE: dict[str, str] = {}
STYLE = ""


def _style(c: dict[str, str]) -> str:
    return f"""
QWidget {{ background: {c['BG']}; color: {c['TEXT']}; font-family: {FONT}; font-size: 13px; }}
QLabel {{ background: transparent; }}
QLabel#title {{ font-size: 19px; font-weight: 700; }}
QLabel#subtitle {{ color: {c['MUTED']}; font-size: 11px; }}
QLabel#section {{ color: {c['MUTED']}; font-size: 10px; font-weight: 600; letter-spacing: 0.6px; }}
QLabel#caption {{ color: {c['MUTED']}; font-size: 11px; }}
QLabel#fieldLabel {{ color: {c['TEXT']}; font-size: 12px; font-weight: 600; }}
QLabel#statTitle {{ color: {c['MUTED']}; font-size: 11px; }}
QLabel#statValue {{ font-size: 22px; font-weight: 700; }}
QLabel#statUnit {{ color: {c['MUTED']}; font-size: 11px; }}
QLabel#banner {{ background: {c['WARN_BG']}; color: {c['WARN']}; border: 1px solid {c['WARN_EDGE']}; border-radius: 8px; padding: 7px 10px; font-size: 12px; }}
QLabel#alert {{ background: {c['BAD_BG']}; color: {c['INVALID']}; border: 1px solid {c['BAD_EDGE']}; border-radius: 8px; padding: 7px 10px; font-size: 12px; }}
QLabel#footer {{ color: {c['MUTED']}; font-size: 11px; }}
QFrame#card {{ background: {c['CARD']}; border: 1px solid {c['GRID']}; border-radius: 10px; }}
QFrame#themeCard {{ background: {c['CARD']}; border: 1px solid {c['GRID']}; border-radius: 10px; }}
QFrame#themeCard[selected="true"] {{ border: 2px solid {c['ACCENT']}; }}
QPushButton#tab {{
    background: {c['CARD']}; color: {c['MUTED']}; border: 1px solid {c['GRID']}; border-radius: 7px;
    padding: 7px 0px; font-size: 12px; }}
QPushButton#tab:hover {{ color: {c['TEXT']}; }}
QPushButton#tab:checked {{ background: {c['SURFACE']}; color: {c['TEXT']}; border-color: {c['HI']}; font-weight: 600; }}
QPushButton#tab:disabled {{ color: {c['DIM']}; }}
QPushButton {{
    background: {c['CARD']}; color: {c['TEXT']}; border: 1px solid {c['GRID']}; border-radius: 8px; padding: 7px 12px; }}
QPushButton:hover {{ border-color: {c['HI']}; }}
QPushButton:disabled {{ color: {c['DIM']}; }}
QPushButton#primary {{ background: {c['SURFACE']}; border-color: {c['HI']}; font-size: 14px; font-weight: 600; padding: 11px; }}
QPushButton#primary[recording="true"] {{ background: {c['REC_BG']}; border-color: {c['VALID']}; color: {c['VALID']}; }}
QComboBox {{
    background: {c['BG']}; border: 1px solid {c['GRID']}; border-radius: 8px; padding: 7px 10px; font-weight: 600; }}
QComboBox:hover {{ border-color: {c['HI']}; }}
QComboBox::drop-down {{ border: none; width: 22px; }}
QComboBox QAbstractItemView {{ background: {c['CARD']}; border: 1px solid {c['GRID']}; selection-background-color: {c['SURFACE']}; }}
QCheckBox, QRadioButton {{ color: {c['TEXT']}; font-size: 12px; background: transparent; spacing: 7px; }}
QRadioButton::indicator {{ width: 12px; height: 12px; border-radius: 8px; border: 2px solid {c['MUTED']}; background: {c['BG']}; }}
QRadioButton::indicator:checked {{ border: 2px solid {c['ACCENT']};
    background: qradialgradient(cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 {c['ACCENT']}, stop:0.5 {c['ACCENT']}, stop:0.62 {c['BG']}, stop:1 {c['BG']}); }}
QRadioButton::indicator:disabled {{ border-color: {c['DIM']}; }}
QCheckBox::indicator {{ width: 12px; height: 12px; border-radius: 4px; border: 2px solid {c['MUTED']}; background: {c['BG']}; }}
QCheckBox::indicator:checked {{ border-color: {c['ACCENT']}; background: {c['ACCENT']}; }}
QPlainTextEdit {{ background: {c['CARD']}; border: 1px solid {c['GRID']}; border-radius: 10px; padding: 8px;
    font-family: "Cascadia Mono", "Consolas", monospace; font-size: 12px; }}
QScrollArea {{ border: none; }}
QScrollBar:vertical {{ background: {c['BG']}; width: 8px; }}
QScrollBar::handle:vertical {{ background: {c['GRID']}; border-radius: 4px; min-height: 30px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QTableWidget {{ background: {c['CARD']}; border: 1px solid {c['GRID']}; border-radius: 10px; font-size: 12px;
    selection-background-color: {c['SURFACE']}; selection-color: {c['TEXT']}; }}
QHeaderView::section {{ background: {c['CARD']}; color: {c['MUTED']}; border: none; border-bottom: 1px solid {c['GRID']};
    padding: 5px 4px; font-size: 11px; font-weight: 600; }}
QSpinBox, QDoubleSpinBox {{ background: {c['BG']}; border: 1px solid {c['GRID']}; border-radius: 8px; padding: 6px 8px;
    font-weight: 600; }}
QSpinBox::up-button, QSpinBox::down-button, QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{ width: 16px; border: none; }}
QToolTip {{ background: {c['CARD']}; color: {c['TEXT']}; border: 1px solid {c['GRID']}; }}
QMessageBox {{ background: {c['BG']}; }}
"""


def apply(name: str) -> str:
    """Switch every module-level colour to theme `name` (falls back to Original). Returns the theme used."""
    global current, TONE, STYLE
    if name not in THEMES:
        name = DEFAULT
    c = THEMES[name]
    g = globals()
    for k, v in c.items():
        g[k] = v
    current = name
    TONE = {"Valid": c["VALID"], "Limited": c["WARN"], "Invalid": c["INVALID"], "neutral": c["MUTED"]}
    STYLE = _style(c)
    return name


apply(DEFAULT)
