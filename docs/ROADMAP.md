# Roadmap

Each phase needs explicit owner approval. Adjusted from brief §43: the owner chose a desktop UI
from Phase 1 (D10), so the old Phase 5 "initial desktop interface" is mostly pulled forward.

| Phase | Deliverable | Interface | Gate |
|---|---|---|---|
| **0** ✅ | Research + planning docs (this repo) | — | Owner review |
| **1** (built, awaiting hardware tests) | Raw Input capture + desktop app: device list/Identify, Overview (rate, intervals, charts, quality), Diagnostics (self-test, capture health), copy report, CSV | PySide6 | Owner tests T0–T13 in PHASE1_HARDWARE_TESTS.md |
| 2 | Ring buffer hardening, device reconnect handling, more mock scenarios (overflow, removal, multi-device) | GUI | Overflow detected, device removal handled, mock vs real separated |
| 3 | Event-rate engine refinements, selectable windows, repeated-trial summaries | GUI | Matches deterministic fixtures |
| 4 | Timing page: full interval statistics, percentiles, gaps list | GUI | No fabricated timestamps; unsupported stats disabled |
| 5 | Sessions and Settings pages; UI polish; measured UI overhead | GUI | UI never blocks capture (P19) |
| 6 | Trajectory and displacement views | GUI | Signs/axes correct |
| 7 | Session storage (SQLite metadata + binary raw), CSV + Markdown export, deletion. **= public MVP** | GUI | Exports keep semantics |
| 8 | Guided CPI calibration | GUI | Hand-checked examples |
| 9 | Button and scroll diagnostics | GUI | Double clicks not called faults |
| 10 | Comparisons (modes, surfaces) | GUI | Non-equivalent sessions warned |
| 11 | Performance optimisation; native capture helper **only if** measured need | — | Claims match evidence |
| 12 | PyInstaller build, installer, docs, release | — | Runs without dev tools, no admin |
| 13 | Optional advanced instrumentation | — | Post-release only |

## Built ahead of schedule (0.2.0, at the owner's request to keep building)

First versions of the Timing (Phase 4), Motion (Phase 6), CPI (Phase 8) and Buttons/scroll (Phase 9) pages. They use the same records and will be revisited once hardware results come in.

## Phase 1 scope (as built)

See HANDOFF.md. Out of scope for Phase 1: saved session history, Motion/CPI/Buttons pages, packaging.
