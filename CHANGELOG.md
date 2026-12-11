# Changelog

## 0.3.2 (2026-12-12)
- **Settings tab** with **colour themes**: Original (midnight blue, the default), Purple, Rose, Teal Graphite
  and Light. The theme applies straight away, recolours everything including charts, and is remembered.
  Result colours (✓ Valid, ! Limited, ✕ Invalid) keep their meaning in every theme.
- Settings also has **Open data folder** and **About MouseScope**.
- Clearer radio buttons and checkboxes in every theme.

## 0.3.1 (2026-12-12)

First installer release (0.3.0 was tagged before the build was set up, so it has no download).

## 0.3.0 (2026-12-12, not released)
- **Windows installer and portable download**, built by GitHub Actions whenever a version tag is pushed
  (same process as BatteryBar):
  - `MouseScope-Setup.exe`: installs for your user (no admin rights), with a **MouseScope Start-menu folder**
    (MouseScope, MouseScope on GitHub, Uninstall MouseScope), an optional desktop shortcut, a licence page,
    and full details in Windows **Apps & Features**.
  - `MouseScope-portable.zip`: unzip and run, nothing installed.
- New **app icon** (all Windows sizes) and installer artwork; MouseScope gets its own taskbar entry.
- **About** window (version, licence, links, data folder).
- Only one copy runs at a time; opening it again brings the existing window to the front.
- Remembers the window size and position, the last mouse, and your test settings.
- Unexpected errors are saved to `%LOCALAPPDATA%\MouseScope\crash.log` and shown in a message.
- `run_app.bat` runs from source without a console window; `run.bat` keeps one for error messages.
- Repository: README with banner and screenshots, CONTRIBUTING, SECURITY, issue and pull-request templates.
- The build checks the packaged app actually starts (`--smoke-test`) and that the tag matches the app version.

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
