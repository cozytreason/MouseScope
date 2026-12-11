# Roadmap

Each phase needs explicit owner approval. Adjusted from brief §43 for the owner's
"console first, GUI later" request (the same path as AULA Screen Sync and BatteryBar).

| Phase | Deliverable | Interface | Gate |
|---|---|---|---|
| **0** ✅ | Research + planning docs (this repo) | — | Owner review |
| **1** | Raw Input proof of concept: `mousescope list`, `mousescope probe`, `mousescope selftest` | Console + small native capture window | Genuine records from the Viper SE, correct signs, clean stop, H1/H2 answered |
| 2 | Package layout, NumPy event model, ring buffer, sessions, device binding, mock backend, pytest suite | Console | Overflow detected, device removal handled, mock vs real separated |
| 3 | Event-rate engine (whole, active-motion, windows), nominal intervals, quality classes | Console report | Matches deterministic fixtures |
| 4 | Interval statistics, batch-aware, gaps, text histogram | Console | No fabricated timestamps; unsupported stats disabled |
| 5 | PySide6 + PyQtGraph desktop app (Overview, Motion, Sessions, Settings) | GUI | UI never blocks capture (P19) |
| 6 | Trajectory and displacement views | GUI | Signs/axes correct |
| 7 | Session storage (SQLite metadata + binary raw), CSV + Markdown export, deletion. **= public MVP** | GUI | Exports keep semantics |
| 8 | Guided CPI calibration | GUI | Hand-checked examples |
| 9 | Button and scroll diagnostics | GUI | Double clicks not called faults |
| 10 | Comparisons (modes, surfaces) | GUI | Non-equivalent sessions warned |
| 11 | Performance optimisation; native capture helper **only if** measured need | — | Claims match evidence |
| 12 | PyInstaller build, installer, docs, release | — | Runs without dev tools, no admin |
| 13 | Optional advanced instrumentation | — | Post-release only |

## Phase 1 scope (proposed, not authorised)

Approximately 400–600 lines of Python, standard library + NumPy only:

- `mousescope list`: mice with VID:PID, ContainerId, connection evidence and handle; unidentified sources shown separately.
- `mousescope probe --device N --seconds 20 [--rate 1000]`: opens a small plain window titled
  "MouseScope – recording (keep this window focused)", captures, then prints: record counts by set,
  whole-window rate, batch-size histogram, per-direction movement sums, button/wheel flag tallies,
  focus-loss and device-change events, app-dropped count, and timestamp-quality share.
- `mousescope selftest`: struct sizes on this Windows build, clock info, host timing floor. No mouse input.
- Raw-records CSV dump flag (`--dump`), off by default and saved locally only.

Out of scope for Phase 1: GUI, storage, statistics beyond counts and rates, mock backend, CPI, packaging.
