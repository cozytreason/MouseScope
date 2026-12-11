# Compatibility

Nothing here has been verified by MouseScope yet. Phase 1 will update each row with the
owner's physical results.

## Owner's mice: what is known

| Mouse / mode | USB ID (VID:PID) | Source of ID | Configurable rates (manufacturer/reviews) | MouseScope status |
|---|---|---|---|---|
| **Razer Viper V3 Pro SE**, HyperSpeed dongle | 1532:00DF | BatteryBar, verified against Synapse 2026-12-11 | Up to 1,000 Hz with the included HyperSpeed dongle (Razer) | Untested |
| Razer Viper V3 Pro SE, USB-C cable | 1532:00DE | BatteryBar, verified against Synapse | Standard V3 Pro is 1,000 Hz wired (reviews, Razer support); SE wired not stated by Razer | Untested |
| Razer Viper V3 Pro SE, HyperPolling dongle | — | — | Up to 8,000 Hz, **dongle sold separately; owner doesn't appear to have one** | Not available |
| **Razer Naga V2 HyperSpeed**, HyperSpeed receiver | 1532:00B4 | BatteryBar, verified against Synapse | 125 / 500 / 1,000 Hz (TechPowerUp review) | Untested |
| Razer Naga V2 HyperSpeed, Bluetooth | (Bluetooth HID; shown by name in BatteryBar) | BatteryBar | No official figure. TechPowerUp cites about 133 Hz for its Bluetooth battery-life figure | Untested |

**Owner confirmed (2026-12-11):** the mouse is the **Viper V3 Pro SE** (the brief said "Viper V3 Pro"). The SE ships with the 1,000 Hz
HyperSpeed dongle. **With the current hardware, 2/4/8 kHz physical tests are not possible.**
High-rate behaviour can only be stress-tested with synthetic data (which is not physical evidence)
until a HyperPolling dongle is available. Buying one requires the owner's approval.

## Owner's PC: T0 self-test (2026-12-12, MouseScope 0.1.0)

- Windows build 26300 (Windows 11), Python 3.12.10 64-bit, AMD CPU.
- QueryPerformanceCounter at 10 MHz (100 ns tick); back-to-back clock reads: median 100 ns, P99 200 ns, max 15.8 µs.
- RAWINPUT record size 48 bytes, as expected. Thread switch interval 1 ms.
- Raw Input lists **two mouse interfaces per Razer device**: `MI_00` (5 buttons) and `MI_01 COL02` (6 buttons), sharing one ContainerId.
  Which one carries movement is not yet confirmed (expected: MI_00). Identify settles it.
- Also listed: the AULA HERO 68 HE keyboard's mouse collection (372E:103E MI_01 COL04) and a built-in FTCS0038 pointing device (touchpad).

## Physical results: Viper V3 Pro SE, HyperSpeed dongle (2026-12-12, MouseScope 0.2.0)

All runs: interface MI_00, 20 s analysed after 2 s warm-up, continuous circles, no MouseScope-dropped records,
no records from the second interface (MI_01 COL02), so movement arrives on MI_00.

| Run | Configured | Observed rate | Median interval | Individual timestamps | Intervals > 4× nominal | Notes |
|---|---|---|---|---|---|---|
| T1a | 1,000 Hz | 988.6 Hz | 1,000.1 µs | 92.9% | 24 | Live charts on; owner clicking left button throughout |
| T13a | 1,000 Hz | 630.4 Hz | 1,001.8 µs | 98.5% | 470 | Charts off; owner pressing all 5 buttons, movement uneven. Lower rate = less movement, not capture |
| **T13b** | 1,000 Hz | **998.2 Hz** | **999.8 µs** | **98.8%** | 3 | Charts off, no clicks: clean baseline. SD 124 µs, P99 1,203 µs |
| **T4** | 500 Hz | **499.6 Hz** | **2,000.2 µs** | 100% | 1 | Charts on, no clicks |
| **T5** | 1,000 Hz | 594.0 Hz (blended) | 1,001.8 µs | 97.6% | 1,066 | Alt+Tab away after about 10 s: P95 8,000.7 µs, so about 125 Hz while in background. Confirms Windows 11 background throttling on this PC; app flagged Limited correctly |

| T13c | 1,000 Hz | 984.2 Hz | 999.9 µs | 97.8% | 33 | 0.2.1 lighter charts ON: batching fixed, but about 33 redraw-related timestamp delays (charts now off by default in 0.2.2) |
| T3 | 1,000 Hz | 1 record in 10 s | — | — | — | Stationary: correctly no records, rated Invalid, no false drop claims |
| T2 | — | — | — | — | — | "L" test: +10,075 X then +6,080 Y = right then toward you. Signs and axes correct |
| T6 | — | 0 (selected Viper) | — | — | — | Only the Naga moved: 10,316 records counted as other mice, none in the session |
| **T7** | 1,000 Hz | **1,000.0 Hz** | 999.8 µs | 98.0% | 0 | **Viper on cable (1532:00DE)**: SD 82 µs, longest 1.9 ms (dongle run: SD 124 µs, longest 11 ms). One run each, so not yet conclusive |
| **T8** | 1,000 Hz | **998.6 Hz** | 999.9 µs | 97.9% | 3 | **Naga on HyperSpeed receiver (1532:00B4)**: SD 103 µs |
| **T9** | not stated | **114.3 Hz** | 8,702.9 µs | 98.9% | — | **Naga on Bluetooth LE (068E:00B5)**: SD 5,059 µs, P95 17.5 ms: slot-like delivery |
| T10 | 1,000 Hz | 181.0 Hz (60 s) | 999.8 µs | 97.8% | 3 | **FAILED**: dongle unplugged at about 11 s, rate fell to 0, but session was not marked Interrupted. Fixed in 0.2.2 with a once-a-second device-list check; Windows' removal notification needs investigating |

| T10 (0.2.2) | 1,000 Hz | — | — | — | — | **Passed**: interrupted about 1 s after unplug by the device-list check. Windows device notifications received: 0 (root cause open) |
| T11 | — | — | — | — | — | **Passed**: L/R/M/X1/X2 one press and one release each; vertical wheel 10 records of ±120, sum 0 |
| CPI pre-trial | 8,000 CPI | 932.1 Hz | 1,000.4 µs | 73.8% | 46 | One A4 long-edge slide (29.7 cm): +89,528 counts → about 7,657 CPI (−4.3%), sideways 3%. **4,882 records from other devices** arrived alongside (source unknown; breakdown added in 0.2.3). Single trial, not conclusive |

Findings: (1) capture is accurate in the foreground at 500 and 1,000 Hz; (2) live chart redraws caused about 6% of records
to share timestamps (fixed in 0.2.1: charts redraw at 2 Hz, no antialiasing); (3) background throttle is about 125 Hz,
as Microsoft described; (4) clicking while moving lowers the observed rate, so event-rate tests should be done without clicking.

## Button observability (expected, to verify)

- Standard Raw Input exposes at most 5 buttons + vertical/horizontal wheel.
- Viper V3 Pro SE: left, right, middle, 2 side buttons (likely all observable as buttons 1–5, unless remapped in Synapse).
- Naga V2 HyperSpeed: 12-button thumb grid and extra top buttons are normally sent as keyboard keys or
  on vendor collections. **Not observable** by MouseScope by design (no keyboard capture). Tilt-wheel
  left/right may appear as horizontal wheel *or* as keys depending on Synapse. To verify.

## Operating systems

| OS | Expectation |
|---|---|
| Windows 11 (22H2+ with the July 2023 update or later) | Primary target. Background raw-mouse throttling applies, so tests must run with the capture window in focus |
| Windows 10 | Secondary. No background throttling reported; otherwise same APIs |
| Windows on ARM / 32-bit | Not planned. The record layout differs on 32-bit |
