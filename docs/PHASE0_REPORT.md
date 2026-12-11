# Phase 0 Report: Investigation and Foundational Planning

Date: 2026-12-11 · Status: **Complete, awaiting owner approval for Phase 1**

## A. Executive summary

MouseScope is feasible in Python on Windows using the documented Raw Input API, with no
drivers, hooks or admin rights. Phase 0 found three things that change the plan:

1. **Windows 11 throttles background raw-mouse listeners** (a 1,000 Hz mouse may arrive as
   about 125 messages/s). A pure console program never owns the foreground window, so even the
   "command prompt" phases need a small capture window that stays focused during a test.
2. **Your hardware tops out at 1,000 Hz.** BatteryBar records your mouse as the *Viper V3 Pro SE*,
   which ships with the 1 kHz HyperSpeed dongle (8 kHz needs the separately sold HyperPolling dongle).
   The Naga V2 HyperSpeed offers 125/500/1,000 Hz. So 2–8 kHz can only be stress-tested with simulated data for now.
3. **BatteryBar already solved device identity** for these exact mice (VID/PID verified against Synapse,
   ContainerId lookup). MouseScope should reuse it.

Recommendation: approve **Phase 1, a console proof of concept** (`list`, `probe`, `selftest`)
that proves genuine capture from the Viper SE and answers two hardware questions (H1, H2 below).

## B. What was investigated

| Item from brief §50 | Where | Result |
|---|---|---|
| 1 Repo and environment | — | No MouseScope repo existed, so one was created here. Owner's PC unreachable (desktop app bridge offline); environment facts deferred to `selftest` |
| 2–5 Raw Input, Data vs Buffer, high rates | WINDOWS_APIS §1–5 | Hybrid buffered drain recommended; Win 11 throttling found |
| 6 Timing | WINDOWS_APIS §6 | `perf_counter_ns` (QPC) adequate as a software clock; host jitter must be measured separately |
| 7 Identity | WINDOWS_APIS §7 | RIDI_DEVICENAME → instance ID → ContainerId (BatteryBar) |
| 8 Field handling | WINDOWS_APIS §2–3 | Layout computed; signed wheel; absolute excluded |
| 9 Existing tools | §E below | — |
| 10–11 Stack, native code | §D below | Python sufficient for ≤ 1 kHz; native only on evidence |
| 12 Reuse | ARCHITECTURE §7 | BatteryBar: yes. AULA Screen Sync: memory probe. USB Sentinel: not found publicly |
| 13 Terminology | MEASUREMENT_METHODS | Draft MSM-0.1 |
| 14–17 Architecture, models, buffering, statistics | ARCHITECTURE, MEASUREMENT_METHODS | Done |
| 18 Shortest path to real records | §F | Phase 1 plan |
| 19–21 Test matrix, protocols, limitations | TEST_PROTOCOLS, COMPATIBILITY | Done |
| 22 Performance method | PERFORMANCE | Done |
| 23 Roadmap | ROADMAP | Console-first adjustment |
| 24 Security and privacy | §G | — |
| 25 Handoff | HANDOFF | Done |

## C. Key technical findings (plain-language)

**Raw Input** is how Windows hands an app the mouse's movement counts *before* pointer
acceleration and screen edges get involved. An app asks for it with `RegisterRawInputDevices`
(mouse only), and Windows then sends `WM_INPUT` messages to one of the app's windows.

**Two ways to read it.** *Message mode* handles one message at a time. That's simple and gives each
record its own timestamp, but costs a Python callback per record. *Buffered mode*
(`GetRawInputBuffer`) grabs everything waiting in one call. That's cheap at high rates, but
the records in a batch share one timestamp. MouseScope's plan: wait, timestamp, drain. When only one
record was waiting, its timestamp is genuinely its own. When several were, they're honestly marked
"batch" and excluded from interval statistics. No invented timestamps either way.

**The foreground rule.** Since 2023, Windows 11 deliberately slows raw mouse input for apps that
aren't in front, to stop games stuttering. MouseScope must be the focused window while testing,
and it logs any focus loss as a quality problem.

**What "1,000 Hz" on screen will mean.** It's the rate *MouseScope received records*, not the USB
polling rate. Windows can coalesce reports, the mouse sends nothing when still, and scheduling adds
jitter. The docs keep these separate on purpose.

## D. Stack assessment

| Component | Verdict |
|---|---|
| Python 3.11+ (x64) | Suitable. Same as your other projects |
| ctypes | Suitable. Use `wintypes`/fixed-width types; check struct sizes at startup |
| NumPy | Yes, from Phase 1: parses a whole batch of 48-byte records in one step, and stores events compactly |
| PySide6 (+ PyQtGraph) | Suitable for Phase 5 (BatteryBar already uses PySide6-Essentials). Not needed until then |
| SQLite, pytest, PyInstaller | As BatteryBar |
| SciPy | Not needed |
| Native helper (C/C++/Rust) | **Not now.** Reconsider only if Phase 1/11 measurements show Python can't keep batch size ≈ 1 at 1 kHz or drops data in mock 8 kHz stress |

## E. Existing tools (for orientation, nothing copied)

| Tool | Method | Takeaway |
|---|---|---|
| MouseTester (microe1, MIT; forks such as dobragab's) | Raw Input, C#, plots + CSV | The de facto reference; reported to show full rates on Win 11 in the foreground. Little explanation of limitations: MouseScope's opportunity |
| Browser polling testers | Pointer events in JS | Capped by the browser and display; can't prove hardware rates (several sites say so themselves) |
| Mouse-Functionality-Tester (BoringBoredom) | Button chatter / wheel / approx rate | Useful model for Phase 9 guided tests |
| Godot / SDL fixes | Buffered raw input at 8 kHz | Confirms buffered reads are the established answer to high-rate load |

MouseScope does not claim to be first; its value is clear semantics and honest quality reporting.

## F. Shortest path to genuine records (Phase 1)

1. `selftest`: confirm 64-bit Python, struct sizes 24/24/48, QPC frequency, host timing floor.
2. `list`: enumerate mice, show VID:PID and ContainerId.
3. `probe`: register → focused capture window → drain loop → counts and rates → clean unregister.
4. Owner runs P1–P14 from TEST_PROTOCOLS.md and pastes the output.

**Hardware questions Phase 1 must answer:**
- **H1:** At 1,000 Hz in the foreground, what share of drains return exactly one record? (Decides whether per-record interval analysis is available.)
- **H2:** How large is the drop when the capture window loses focus? (Confirms the throttling behaviour on your build.)

## G. Security and privacy requirements

Mouse usage only; never keyboard. Foreground-only capture, active only between Start and Stop, with the
recording state shown in the window title and console. No hooks, no `SendInput`, no drivers, no admin,
no writes to device settings, no network. Raw dumps are opt-in, local, and listed in `.gitignore`.
Device IDs in exported files can be redacted (Phase 7). Advise testing outside games.

## H. Unresolved uncertainties

- Owner's Windows build, Python version and QPC frequency (PC not reachable during Phase 0).
- The exact throttled rate and conditions on the owner's build (H2).
- Python's achievable batch-of-1 share at 1 kHz (H1).
- Viper V3 Pro SE wired maximum (standard V3 Pro: 1 kHz wired; SE not stated by Razer).
- Naga Bluetooth report rate; whether tilt-wheel arrives as `RI_MOUSE_HWHEEL`.
- Whether Synapse running changes delivered behaviour (record it each time).
- `hDevice == 0` cases on this system.
- Whether the owner has (or wants) a HyperPolling dongle.

## I. Glossary for this phase

- **HID**: the USB standard for input devices; a mouse describes itself as Generic Desktop / Mouse (0x01/0x02).
- **Device handle**: Windows' temporary ID for a device; it changes after reconnecting, so it's never stored as identity.
- **ContainerId**: Windows' ID tying all parts of one physical device together (more stable).
- **Message loop**: the code that keeps asking Windows "anything for my window?"; Raw Input arrives through it.
- **Monotonic clock**: a clock that only moves forward and isn't affected by changing the system time.
- **Ring buffer**: fixed-size circular storage; when full, new data must be dropped *and counted*.
- **Coalescing**: Windows merging several reports into one record.
