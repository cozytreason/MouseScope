# Architecture (Phase 0 proposal)

Keep it small. Each box below is one Python module until measurements justify more.

```
 ┌──────────── capture thread ───────────────┐      ┌──── analysis (main thread) ────┐
 │ native window + Raw Input registration    │      │ session controller             │
 │ wait → timestamp → GetRawInputBuffer drain│─────▶│ statistics (NumPy)             │
 │ → NumPy parse → device filter → ring buf  │ ring │ console view (Phase 1-4)       │
 │ capture-health counters                   │buffer│ Qt view (Phase 5+)             │
 └───────────────────────────────────────────┘      └────────────────────────────────┘
```

## 1. Layers (mapped to the brief §14)

| Layer | Phase 1 module | Notes |
|---|---|---|
| Native acquisition | `acquisition/windows_raw_input.py` | Owns the capture thread, its window and the message loop. Nothing else touches Win32 input APIs |
| Device discovery | `acquisition/device_discovery.py` | Enumeration + ContainerId/VID/PID; reuses BatteryBar `winprops.py` |
| Capture buffer | `core/buffers.py` (Phase 2) | Preallocated NumPy ring; Phase 1 uses a simple bounded list of batches |
| Session controller | `core/sessions.py` (Phase 2) | Lifecycle and metadata |
| Statistics | `analysis/*.py` (Phase 3+) | Pure functions on arrays; no I/O, no UI |
| Presentation | `cli.py` now; `ui/` from Phase 5 | Console first (owner request) |
| Mock backend | `acquisition/mock.py` (Phase 2) | Same output format; every record tagged `source=mock` |

## 2. Threading

- **Capture thread**: creates its window *on itself* (Raw Input goes to the thread that owns
  `hwndTarget`). It never prints, logs per record, touches disk or allocates per record.
- **Main thread**: console loop now (later the Qt GUI thread). It reads from the ring buffer about 10–30
  times a second. Qt widgets are only ever touched from the GUI thread (signals/queued calls).
- Hand-off: a single-producer/single-consumer ring. The producer writes a whole batch, then publishes
  a write index. Python's GIL makes the index publish atomic; a `threading.Lock` is held only for the
  index swap, never during parsing or statistics.

## 3. Event record (in-memory, NumPy structured array, 40 bytes)

| Field | Type | Notes |
|---|---|---|
| `seq` | u8 | Monotonic per session |
| `t_ns` | i8 | Observation timestamp (the batch's timestamp for batch records) |
| `batch_id` | u4 | Increments per drain call |
| `batch_n` | u2 | Records in that batch → timestamp quality derived (1 = individual) |
| `dev` | u2 | Index into the session's device table (0 = unidentified) |
| `flags` | u2 | RAWMOUSE `usFlags` |
| `btn` | u2 | `usButtonFlags` |
| `wheel` | i2 | signed `usButtonData` (meaningful only if a wheel flag is set) |
| `dx`, `dy` | i4, i4 | `lLastX`, `lLastY` |
| `q` | u2 | quality bits (focus lost, after overflow, mock, ...) |

Session ID, backend name and timing source are stored once per session, not per record.
480,000 records (60 s at 8 kHz, if ever observed) take about 19 MB, so a preallocated per-session
array is bounded and fine. Longer sessions spill to a compact binary file in Phase 7.

## 4. Session model

States: `Idle → Preparing → Warm-up → Recording → Processing → Complete`, plus
`Interrupted`, `Invalid` and `Cancelled`. Metadata: everything in brief §17, plus the methodology
version, OS build, Python version, QPC frequency, foreground/focus log and batch-size histogram.
Warm-up records are kept and tagged, not discarded.

## 5. Bounded buffering and capture health

- The ring capacity is set from the session length (with a hard cap). On overflow the producer **drops
  the newest batch**, adds its record count to `app_dropped_records` and sets the `after_overflow` bit on
  the next record. Any window containing an overflow is Invalid for rate metrics.
- Counters, always visible: records received, records for other devices, unidentified records, batches,
  max batch size, app-dropped records, focus-loss events, device-change events, and loop wake-up latency (P99).
- "No app drops" never means "no drops": Windows may lose or coalesce records before we see them.

## 6. Shutdown sequence

Stop accepting → drain the final buffer → `RIDEV_REMOVE` → `DestroyWindow` → post quit → join
the thread (with a timeout) → finalise statistics. Also wired to Ctrl+C and console close
(`SetConsoleCtrlHandler`), so registrations never outlive the process.

## 7. Reuse from the owner's projects

| From | Reuse | Why |
|---|---|---|
| BatteryBar | `providers/winprops.py` (ContainerId, parents), Razer VID/PID catalogue, `pyproject` layout, PyInstaller one-folder spec, `HANDOFF.md`/`DECISIONS.md` conventions, console-first then PySide6 pattern | Same author, already tested on the same mice |
| AULA Screen Sync | Memory self-check (`GetProcessMemoryInfo`) and the `perf_counter` loop-timing pattern | Ready-made performance probes |
| USB Sentinel | Not found on the owner's public GitHub. Revisit if it's made available | — |
