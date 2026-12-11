# Decision Log

| # | Date | Decision | Why | Status |
|---|---|---|---|---|
| D1 | 2026-12-11 | Console-first through Phase 4; PySide6 GUI from Phase 5 | Owner request; mirrors AULA Screen Sync / BatteryBar; validates acquisition before UI | Accepted (owner) |
| D2 | 2026-12-11 | Capture requires a small native window **in focus**, even in console phases | Windows 11 throttles background raw-mouse listeners (about 125 msg/s reported); a console's text window isn't owned by our process | Proposed |
| D3 | 2026-12-11 | One backend: buffered drain with a per-wake timestamp; batch-of-1 → `individual` timing, ≥ 2 → `batch` | Gives per-record timing when possible and degrades honestly at high rates; avoids two redundant backends | Proposed, needs hardware check H1 |
| D4 | 2026-12-11 | Python + ctypes + NumPy; no native code until measured need | Owner's hardware tops out at 1 kHz; one ctypes call per drain + vectorised parse is cheap | Proposed |
| D5 | 2026-12-11 | No `RIDEV_INPUTSINK`, no `RIDEV_NOLEGACY` | Foreground-only matches privacy rules and avoids throttled data; no change to normal mouse behaviour | Proposed |
| D6 | 2026-12-11 | Whole-window rate is the headline; active-motion rate shown separately with its coverage | Prevents silently excluding inactivity | Proposed |
| D7 | 2026-12-11 | Population SD, linear-interpolated percentiles | Descriptive statistics of observed data, not inference | Proposed |
| D8 | 2026-12-11 | Reuse BatteryBar `winprops.py` for identity | Already proven on the same mice | Proposed |
| D9 | 2026-12-11 | Repo layout follows BatteryBar (`src/` package, pyproject, pytest) | Familiar to the owner | Proposed |
