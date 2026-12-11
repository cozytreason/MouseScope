# Performance Methodology

No measurements exist yet. This file defines **how** they will be taken. Figures are added only
after real runs, with the environment recorded.

## What is recorded with every performance run

CPU model, RAM, Windows build, Python version, MouseScope version and backend, mouse, connection,
configured rate, observed rate, view state (console live/quiet; later GUI charts on/off),
duration, raw-retention mode.

## Metrics and how they're measured

| Metric | Method |
|---|---|
| CPU % | `GetProcessTimes` deltas ÷ wall time ÷ logical CPUs, sampled every 1 s by MouseScope itself; cross-checked once with Task Manager's "CPU" column |
| Working set / private bytes | `GetProcessMemoryInfo` (as in AULA Screen Sync), every 1 s, reported as start, peak and end |
| Capture-loop wake latency | `t_after_wake − t_previous_drain_end`, P50/P99, while recording with no movement |
| Host timing floor | 5 s of `perf_counter_ns()` back-to-back calls in the capture thread: min, median and P99 step. Records the clock's practical resolution on that PC |
| Batch-size distribution | From the capture counters |
| App-known drops | From the ring-buffer overflow counter |

## Run conditions

1. Idle, not recording (target < 0.5% CPU, < 100 MB).
2. Recording at 125, 500 and 1,000 Hz (owner hardware).
3. Live console view on vs quiet mode.
4. 10 repeated sessions (leak check).
5. Synthetic mock stress at 1k, 4k, 8k and 16k records/s. **This tests MouseScope's pipeline only**; it says
   nothing about whether Windows delivers 8 kHz.

Do not assume CPU scales linearly with event rate.
