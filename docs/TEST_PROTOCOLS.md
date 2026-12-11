# Test Protocols

All protocols are **provisional (MSM-0.1)**. Hand movement is not a laboratory fixture, so
results are exploratory observations, never certifications.

## Protocol EP-1: standard event-rate test

| | |
|---|---|
| **Purpose** | Observe the Raw Input record rate MouseScope receives from one mouse at one configured setting |
| **Equipment** | One mouse, one mousepad, MouseScope |
| **Configuration to record** | Mouse, connection mode, configured polling rate and CPI (from Synapse), mousepad, USB port or receiver placement, Windows build, Synapse running yes/no |
| **Environment** | Close games, browsers with video, and other heavy apps. Laptop on mains power. No other raw-input-heavy tools running |
| **Steps** | 1. Set the rate in Synapse, then close Synapse's window. 2. Start MouseScope and select the mouse. 3. Click into the capture window (it must stay in focus). 4. Start; 3 s warm-up. 5. Move the mouse in continuous circles of about 10 cm, at a steady medium speed, for the whole recording. 6. Record 20 s. 7. Repeat for 3 trials in total |
| **Observations** | Whole-window rate, active-motion rate and its coverage, batch-size distribution, app-dropped records, focus-loss events |
| **Validity** | Valid only if: focus never lost, no app overflow, active-motion coverage ≥ 90%, bound device unchanged |
| **Uncertainty** | Movement speed (a slow mouse sends fewer reports), sensor rest/sleep, CPU load, background throttling, receiver distance |
| **Interpretation** | A rate below the configured value is **not** a hardware fault by itself |

## Physical test matrix (Phase 1 and later)

Owner performs the tests and pastes the console output. Nothing is filled in until then.

| ID | Brief test | Mouse / mode | Configured | What it checks | Phase |
|---|---|---|---|---|---|
| P1 | A basic acquisition | Viper SE, dongle 00DF | 1,000 Hz | Genuine records arrive, are attributed to 1532:00DF, dx/dy plausible | 1 |
| P2 | F direction | Viper SE, dongle | 1,000 Hz | Right → +dx, left → −dx, toward you → +dy, away → −dy | 1 |
| P3 | B stationary | Viper SE, dongle | 1,000 Hz | Few or no records; reported as "no input", never as "drops" | 1 |
| P4 | D rate comparison | Viper SE, dongle | 125 / 500 / 1,000 Hz | Observed rate changes with setting (EP-1 × 3 each) | 1 |
| P5 | Focus/throttle | Viper SE, dongle | 1,000 Hz | Rate while focused vs after clicking another window. Expect a large drop on Win 11 → confirms the foreground rule | 1 |
| P6 | Timing H1 | Viper SE, dongle | 1,000 Hz | Share of batches of size 1 (is per-record timing available?) | 1 |
| P7 | C discrimination | Viper SE bound, Naga moved | — | Naga records counted as "other device", not in the session | 1 |
| P8 | Cable mode | Viper SE, cable 00DE | 1,000 Hz | Separate source; correct label | 1 |
| P9 | Naga 2.4 GHz | Naga, receiver 00B4 | 125 / 500 / 1,000 Hz | As P4 | 1 |
| P10 | Naga Bluetooth | Naga, Bluetooth | (no setting) | Observed rate; Bluetooth label evidence | 1 |
| P11 | J removal | Viper SE, dongle | 1,000 Hz | Unplug the dongle mid-test → session Interrupted, clean exit | 1 |
| P12 | N repeated | Any | — | 10 start/stop cycles: no leftover registrations, stable memory | 1 |
| P13 | G buttons | Viper SE | — | L/R/M/X1/X2 down/up pairs match physical presses | 1 (raw flags) / 9 |
| P14 | H wheel | Both | — | Up = +120 multiples, down = −; Naga free-spin values | 1 (raw) / 9 |
| P15 | I mode change | Viper SE cable ↔ dongle | — | Stale handle not reused | 2 |
| P16 | E high-frequency | Needs HyperPolling dongle | 2k–8k | **Blocked by hardware** | 11 |
| P17 | K CPI | Both, cloth pad | 800 / 1,600 CPI | Ruler trials, 5 per axis | 8 |
| P18 | L surfaces | Viper SE, cloth vs glass | 1,000 Hz, 1,600 CPI | EP-1 + CPI per surface | 10 |
| P19 | M UI overhead | Viper SE | 1,000 Hz | Live view on vs off | 5 |

## Known limitations of CPI, button and motion tests

- **CPI**: ruler resolution, start/end placement, the mouse rotating during travel, and sensor position vs
  the shell edge you align to. Expect roughly 1–3% spread from hand trials. Small deviations are not proof of
  sensor inaccuracy. Uncertainty is shown with every result.
- **Buttons**: only buttons 1–5 are visible. Hold duration is an *observed delivery interval* between down and
  up, not debounce or click latency. Fast double clicks by the user look the same as switch chatter.
- **Motion**: trajectories reflect hand movement as much as the sensor. Angle snapping or jitter can't be
  diagnosed from freehand lines. Velocity from delivery intervals spikes artificially when records batch,
  so window-aggregated rates are used instead.
