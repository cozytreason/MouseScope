# Measurement Methods and Terminology

Methodology version: **MSM-0.1 (draft; implemented in MouseScope 0.1.0)**. Every saved session will store the
methodology version it was produced under. Any change to a definition below bumps the version.

This document is the authority on what MouseScope's numbers mean. If the UI, a report or
code disagrees with it, the document wins and the other thing is a bug.

---

## 1. Evidence categories

Every value MouseScope shows belongs to exactly one category, and the category is shown with it.

| Category | Meaning | Example |
|---|---|---|
| **Observed** | Directly recorded from a Raw Input record or MouseScope's own clock | 12,041 records; dx = −3 counts |
| **Calculated** | Derived from observed values by a documented formula | Observed event rate 1,003.4 Hz |
| **User-specified** | Typed in by the user; never verified by MouseScope | "Configured polling rate: 1,000 Hz (user-specified)" |
| **Estimated** | Physical quantity derived using a user-specified or measured assumption | "Estimated distance 4.02 in (assumes CPI 1,600)" |
| **Diagnostic hypothesis** | A pattern worth investigating, never a verdict | "Observed delivery gap of 9.8 ms" |
| **Not measurable** | Outside what software-only capture can establish | USB polling timing, wireless packet loss, absolute latency |

## 2. Terms

### 2.1 Configured polling rate
The rate selected in manufacturer software (e.g. Razer Synapse). MouseScope cannot read or set
it. It is always **user-specified** and labelled that way. It is never inferred from an observed peak.

### 2.2 Nominal polling interval
A reference value only: `nominal_interval_us = 1_000_000 / configured_rate_hz`.

| Configured rate | Nominal interval |
|---|---:|
| 125 Hz | 8,000 µs |
| 250 Hz | 4,000 µs |
| 500 Hz | 2,000 µs |
| 1,000 Hz | 1,000 µs |
| 2,000 Hz | 500 µs |
| 4,000 Hz | 250 µs |
| 8,000 Hz | 125 µs |

It says nothing about actual timing or latency.

### 2.3 Record
One `RAWINPUT` structure of type `RIM_TYPEMOUSE` delivered to MouseScope. A single record can
carry movement, button transitions and a wheel delta all at once. **A record is counted once**,
whatever it contains.

### 2.4 Observed input event rate
The number of eligible records delivered to MouseScope in a defined window, divided by
that window's duration. It is an application-level observation, shaped by the mouse, its
receiver, drivers, the Windows input stack (including Windows 11's background throttling,
see WINDOWS_APIS.md §5), scheduling, CPU load and MouseScope itself.

### 2.5 Observation timestamp
A reading of MouseScope's monotonic clock (`time.perf_counter_ns()`, backed by
QueryPerformanceCounter on Windows) taken at a **documented point in MouseScope's own code**.
It is never a hardware generation timestamp. Every record carries a **timestamp quality**:

| Quality | Meaning | Individual interval statistics allowed? |
|---|---|---|
| `individual` | The capture thread woke and found exactly one record (from any mouse), so the wake-up timestamp is this record's alone | Yes, as "observed delivery interval" |
| `batch` | Record arrived in a batch of ≥ 2; the timestamp belongs to the batch | **No.** Only batch-level statistics |
| `unavailable` | No meaningful timestamp | No |

Records in a batch are **never** given evenly spread synthetic timestamps.

### 2.6 Observed delivery interval
`interval[i] = t[i] − t[i−1]`, only between consecutive records that both have `individual`
quality and are in the same uninterrupted capture segment. It is **not** the interval between
USB transactions. Zero intervals are kept as zero and reported, never nudged to a small positive value.

### 2.7 USB polling rate, wireless report timing, absolute latency
**Not measurable** with Raw Input alone. MouseScope never claims them.

### 2.8 CPI
Counts reported per inch of physical travel. "DPI" is shown alongside as the familiar consumer term.
Raw movement counts are never treated as screen pixels.

### 2.9 Precision shown
Display precision follows the evidence: event rates to 0.1 Hz over windows ≥ 1 s (integer Hz
for shorter windows); intervals in µs to 1 decimal place at most (QPC tick is typically 100 ns);
CPI to the nearest whole count, with uncertainty shown.

## 3. Eligibility rules

| Set | Contents | Used for |
|---|---|---|
| **All records** | Every mouse record from the bound device during the analysed period, including zero-motion records | Whole-session record rate |
| **Movement records** | Records with relative movement (`MOUSE_MOVE_ABSOLUTE` clear) and `dx ≠ 0 or dy ≠ 0` | Movement record rate, trajectory, CPI |
| **Button records** | Records with any `RI_MOUSE_BUTTON_*` flag | Button diagnostics |
| **Wheel records** | Records with `RI_MOUSE_WHEEL` or `RI_MOUSE_HWHEEL` | Scroll diagnostics |

Records with `MOUSE_MOVE_ABSOLUTE` are excluded from movement and CPI analysis (with a visible
reason), but still counted in "all records".

The sets overlap. The "all records" count is never the sum of the others.

## 4. Event-rate calculations

**Whole-window rate** (the headline number):

```
rate_hz = N_records_in_window / window_duration_s
```

`window_duration_s` is the length of the analysed window on the monotonic clock (start of
recording to stop, minus excluded warm-up), **not** last-minus-first record time. This means
stationary periods lower the rate. That is intentional, and it is reported rather than hidden.

**Active-motion rate** (reported separately, never instead of the above):
computed over sub-windows (default 100 ms) that contain ≥ 1 movement record. The share of
sub-windows counted is always shown next to it, e.g. "measured over 87% of the session".

**Interval-derived rate** (only with `individual` timestamps):
`(N − 1) / (t_last − t_first)` using N records and N − 1 intervals.

**Live windows:** 100 ms, 250 ms, 500 ms, 1 s (default 1 s). At 1,000 Hz a 100 ms window holds
about 100 records, so its readings are quantised in 10 Hz steps. The UI says so.

## 5. Interval statistics (individual quality only)

Reported: n, mean, median, min, max, **population** standard deviation (σ, divisor n),
IQR, P95, P99, median absolute deviation, coefficient of variation (σ/mean).
Percentiles use linear interpolation (NumPy default, `method="linear"`), stated in reports.
Minimum sample warning: fewer than 1,000 intervals is "Limited"; fewer than 30 disables the
percentile statistics. Long gaps are flagged when `interval > 4 × nominal_interval`
(configurable) and called **observed delivery gaps**, never "dropped packets".

## 6. Batch-mode statistics

When records arrive in batches: batch count, records per batch (min, median, max), batch
retrieval interval statistics, and aggregate throughput (`records / window`). No per-record
interval histogram is produced.

## 7. Movement and CPI

- Cumulative trajectory: `X[i] = X[i−1] + dx[i]` (counts). Windows Raw Input: +x is right, +y is **down**.
- Magnitude: `sqrt(dx² + dy²)` counts.
- Measured CPI (axis test): `|Σ dx| / distance_in` (X axis) or `|Σ dy|` (Y axis);
  for centimetres, `× 2.54 / distance_cm`. Net displacement along the test axis only,
  never the sum of vector magnitudes.
- Deviation: `(measured / configured − 1) × 100 %`.
- Uncertainty from the ruler alone: `CPI × (δd / d)`. For example, ±1 mm over 254 mm is ±0.4%.
  This is a lower bound, since hand alignment adds more.
- Excluded trials are kept, with their reason.

## 8. Measurement quality (per metric)

| Class | Meaning |
|---|---|
| **Valid** | The metric's required conditions were all met |
| **Limited** | Useful but restricted (e.g. batches present, few samples, focus lost briefly) |
| **Invalid** | Required conditions not met (e.g. device removed, application buffer overflow during the window) |

Quality conditions tracked: insufficient samples, insufficient movement, focus lost (Windows 11
background throttling risk), device removed or changed, application buffer overflow (count
known), batches present, invalid timestamps, stopped early, absolute-coordinate input.

**Capture quality is not mouse quality.** A Limited session says something about the
measurement, not about the mouse.
