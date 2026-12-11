# Decision Log

| # | Date | Decision | Why | Status |
|---|---|---|---|---|
| D1 | 2026-12-11 | ~~Console-first through Phase 4~~ **Superseded by D10** | Owner originally asked for console first | Superseded |
| D2 | 2026-12-11 | Capture runs while **MouseScope's own window is in focus**; focus loss is logged and makes the session Limited | Windows 11 throttles background raw-mouse listeners (about 125 msg/s reported) | Accepted (implemented) |
| D3 | 2026-12-11 | One backend: buffered drain with a per-wake timestamp; batch-of-1 → `individual` timing, ≥ 2 → `batch` | Gives per-record timing when possible and degrades honestly at high rates; avoids two redundant backends | Proposed, needs hardware check H1 |
| D4 | 2026-12-11 | Python + ctypes + NumPy; no native code until measured need | Owner's hardware tops out at 1 kHz; one ctypes call per drain + vectorised parse is cheap | Proposed |
| D5 | 2026-12-11 | **Revised:** use `RIDEV_INPUTSINK` on a hidden window owned by the capture thread; still no `RIDEV_NOLEGACY` | Raw Input goes to the thread that owns the target window. Without INPUTSINK, a hidden window may get nothing even while the app is in front. Capture only exists between Start and Stop, and focus loss is flagged, so privacy and data quality are kept | Implemented, verify in T1/T5 |
| D6 | 2026-12-11 | Whole-window rate is the headline; active-motion rate shown separately with its coverage | Prevents silently excluding inactivity | Proposed |
| D7 | 2026-12-11 | Population SD, linear-interpolated percentiles | Descriptive statistics of observed data, not inference | Proposed |
| D8 | 2026-12-11 | Reuse BatteryBar `winprops.py` for identity | Already proven on the same mice | Proposed |
| D9 | 2026-12-11 | Repo layout follows BatteryBar (`src/` package, pyproject, pytest) | Familiar to the owner | Proposed |
| D10 | 2026-12-11 | Desktop UI (PySide6 + pyqtgraph) from Phase 1, styled after the owner's mockup; unbuilt tabs shown disabled as "Planned" | Owner request; the app window doubles as the focused capture window | Accepted (owner) |
| D11 | 2026-12-11 | Simulated mouse available from Phase 1, labelled in the device name, a banner, the status, the footer, reports and CSV | Lets the UI be tried and tested without hardware; never mixed with real data | Implemented |
| D12 | 2026-12-11 | `sys.setswitchinterval(0.001)` in MouseScope's own process | The capture thread waits on Windows outside the GIL; a shorter switch interval lets it resume within about 1 ms instead of 5 ms. No system setting is changed | Implemented |
| D13 | 2026-12-11 | USB Sentinel dropped from scope | Owner: it was just an idea | Accepted (owner) |
