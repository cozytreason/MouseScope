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
- No capture run yet (T1 onward pending).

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
