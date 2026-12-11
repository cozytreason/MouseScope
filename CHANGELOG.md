# Changelog

## 0.3.0 (2026-12-12)
- **Windows installer and portable download.** GitHub builds `MouseScope-Setup.exe` (installs for your user,
  no admin rights, Start-menu shortcut, uninstaller) and `MouseScope-portable.zip` whenever a version tag is
  pushed. Same process as BatteryBar.
- App icon.
- Unexpected errors are saved to `%LOCALAPPDATA%\MouseScope\crash.log` and shown in a message, since the
  installed app has no console window.
- `--smoke-test` option: a 5-second run with the simulated mouse, used by the build to check the packaged
  app starts and works.

## 0.2.3 (2026-12-12)
- Reports and Diagnostics now break down records from other devices (records, movement, Σdx/Σdy per device).

## 0.2.2 (2026-12-12)
- **Fix:** unplugging the selected mouse now stops the session and marks it Interrupted (a device-list check
  runs once a second; Windows' own removal notifications weren't arriving).
- Live charts are off by default during a test, because redrawing can delay MouseScope's own timestamps.
  Charts always draw when the test finishes.
- Pauses in movement (longer than 100 ms, or 50× the nominal interval) are excluded from timing statistics
  and counted separately.
- The device list shows the connection (for example "Wired USB" or "HyperSpeed dongle"); Razer Naga V2
  HyperSpeed over Bluetooth is recognised.
- A warning appears if the selected device sends nothing while another mouse moves.
- Plainer message when the mouse barely moved.

## 0.2.1 (2026-12-12)
- Reports split the rate into "in front" and "in background" when MouseScope loses focus
  (Windows 11 limits background raw mouse input to about 125 records/s).
- Lighter live charts (fewer redraws, no antialiasing).

## 0.2.0 (2026-12-12)
- New tabs: Timing, Motion, CPI (guided ruler trials), Buttons and scroll wheel.
- Built-in pointing devices (for example touchpads) labelled properly; hint for mice with several interfaces.
- The simulated mouse also clicks and scrolls.

## 0.1.0 (2026-12-11)
- First version: Windows Raw Input capture, Overview with event rate, intervals, charts and per-metric
  quality, Diagnostics, Identify, copyable report, CSV export, labelled simulated mouse.

## Phase 0 (2026-12-11)
- Research and planning documents (measurement methods, Windows APIs, architecture, test protocols).
