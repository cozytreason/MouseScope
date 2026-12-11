<p align="center">
  <img src="docs/images/banner.png" alt="MouseScope: see what Windows actually receives from your mouse" width="100%">
</p>

<p align="center">
  <a href="https://github.com/cozytreason/MouseScope/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/cozytreason/MouseScope?label=download&color=80b5ff"></a>
  <a href="https://github.com/cozytreason/MouseScope/actions/workflows/build.yml"><img alt="Build" src="https://github.com/cozytreason/MouseScope/actions/workflows/build.yml/badge.svg"></a>
  <img alt="Windows 10 and 11" src="https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-10151e">
  <a href="LICENSE"><img alt="MIT licence" src="https://img.shields.io/github/license/cozytreason/MouseScope?color=10151e"></a>
</p>

**MouseScope** is a free Windows app that measures what your mouse actually delivers: how many updates per second arrive, how steady their timing is, how the mouse moves, and what the buttons and scroll wheel report. It also says plainly what software on its own **can't** measure.

> [!NOTE]
> MouseScope is a young project. It has been tested on Windows 11 with a Razer Viper V3 Pro SE (cable and dongle) and a Razer Naga V2 HyperSpeed (receiver and Bluetooth). Other mice use the same standard Windows input and should work, but haven't been tested yet.

## Download

1. Go to the **[latest release](https://github.com/cozytreason/MouseScope/releases/latest)**.
2. Download **`MouseScope-Setup.exe`** and run it. No admin rights needed. It adds MouseScope to your Start menu (with an uninstaller) and can add a desktop shortcut.
3. Windows may say *"Windows protected your PC"* because the app isn't code-signed yet. Click **More info → Run anyway**.

Prefer no installer? Download **`MouseScope-portable.zip`**, unzip it anywhere, and run `MouseScope.exe`. Keep the `_internal` folder next to it.

## What it looks like

| Overview | Timing | Motion | Buttons |
|---|---|---|---|
| <img src="docs/images/overview.png" alt="Overview tab" width="220"> | <img src="docs/images/timing.png" alt="Timing tab" width="220"> | <img src="docs/images/motion.png" alt="Motion tab" width="220"> | <img src="docs/images/buttons.png" alt="Buttons tab" width="220"> |

*Screenshots use MouseScope's built-in demo data (the simulated mouse).*

## Features

- **Updates per second:** the rate your mouse's input reaches Windows apps, next to the polling rate you set.
- **Timing consistency:** the gap between updates, as a histogram and over time, with the longest gaps listed.
- **Movement:** the path your mouse traced, in the raw counts it reports, plus movement speed over time.
- **CPI check:** a guided ruler test to see whether your mouse reports the CPI/DPI you set.
- **Buttons and wheel:** every press and release, how long each press lasted, quick re-presses flagged for a look, and scroll direction.
- **Honest quality labels:** each result is marked *Valid*, *Limited* or *Invalid*, with the reason (for example "MouseScope lost focus" or "the mouse barely moved").
- **Any mouse, any connection:** wired, 2.4 GHz dongle or Bluetooth, through standard Windows input. **Identify** picks the right device when a mouse appears more than once.
- **Reports:** **Copy results** puts a text report on the clipboard; **Export CSV…** saves every update.
- **Themes:** Original (midnight blue), Purple, Rose, Teal Graphite or Light, under **Settings**.
- **Light and local:** no account, no internet, no telemetry.

## Using MouseScope

1. Pick your mouse, or press **Identify** and move it.
2. Set **Configured polling rate** to what you chose in your mouse's software. MouseScope can't read or change it.
3. Press **Start recording** and move the mouse in steady circles until the test ends.

For good results:
- **Keep MouseScope in front.** Windows 11 limits apps in the background to about 125 mouse updates per second, so the result is flagged if MouseScope loses focus.
- **Keep the mouse moving.** A mouse only sends updates when it moves, so pauses lower the rate.
- **Don't click while testing the rate.** Clicking makes the movement uneven.

## Example results

Windows 11, 1,000 Hz unless noted, 20 s of continuous circles:

| Mouse and connection | Updates/s | Typical gap | Gaps over 4 ms |
|---|---|---|---|
| Razer Viper V3 Pro SE, USB cable | 1,000.0 | 999.8 µs | 0 |
| Razer Viper V3 Pro SE, HyperSpeed dongle | 998.2 | 999.8 µs | 3 |
| Razer Naga V2 HyperSpeed, HyperSpeed receiver | 998.6 | 999.9 µs | 3 |
| Razer Naga V2 HyperSpeed, Bluetooth (no rate setting) | 114.3 | 8,702.9 µs | — |
| Razer Viper V3 Pro SE, dongle at 500 Hz | 499.6 | 2,000.2 µs | 1 (over 8 ms) |

One run each on one PC: these show what MouseScope reports, not a ranking of mice. More in **[docs/COMPATIBILITY.md](docs/COMPATIBILITY.md)**.

## FAQ

<details>
<summary><b>Is this my mouse's real polling rate?</b></summary>

It's the rate at which your mouse's updates reach Windows apps, which is what games see too. It isn't a direct measurement of the USB or wireless link: Windows can merge updates, and a still mouse sends nothing. For a steadily moving mouse in the foreground, the two usually match closely.
</details>

<details>
<summary><b>Why is my rate lower than the setting?</b></summary>

The usual reasons are moving slowly or unevenly, clicking while moving, MouseScope not being the window in front, or the mouse's power-saving mode. The result line under the numbers says which conditions applied. A lower number on its own doesn't mean the mouse is faulty.
</details>

<details>
<summary><b>Can it measure click latency or input lag?</b></summary>

No. That needs external equipment (for example a high-speed camera or a light sensor), because software only sees when Windows delivers an update, not when you physically clicked or moved.
</details>

<details>
<summary><b>Is it safe to run next to games?</b></summary>

MouseScope only reads mouse input through the standard Windows interface while you're recording, and never changes your mouse, its settings or other apps. Still, run tests outside games: some anti-cheat systems dislike any other program reading input.
</details>

<details>
<summary><b>Why does my mouse appear twice in the list?</b></summary>

Many gaming mice give Windows more than one mouse interface. Movement usually arrives on only one, so press **Identify** and move the mouse to pick the right one.
</details>

## Privacy

Everything stays on your PC. MouseScope has no account, makes no network connections and collects no telemetry. It records **only** between **Start** and **Stop**, and only mouse input; it never reads the keyboard. Your settings are stored in your Windows user profile, and crash logs (if any) in `%LOCALAPPDATA%\MouseScope`.

## Building from source

Requirements: Windows 10/11 and 64-bit Python 3.10+.

| What | How |
|---|---|
| Run the app from source | double-click `run_app.bat` (or `run.bat` to keep a console window open for error messages) |
| Run the tests | double-click `run_tests.bat`, or `python -m pytest` |
| Build `MouseScope.exe` | double-click `build.bat` → `dist\MouseScope\MouseScope.exe` |
| Build the installer too | install [Inno Setup 6](https://jrsoftware.org/isinfo.php), then run `build.bat` |
| Redraw icons and screenshots | `python scripts/make_icons.py`, `python scripts/make_screenshots.py` |

Pushing a tag such as `v0.3.2` makes GitHub Actions build the installer and portable zip and attach them to a release. The tag must match the version in `src/mousescope/__init__.py`.

How it measures: **[docs/MEASUREMENT_METHODS.md](docs/MEASUREMENT_METHODS.md)** · Windows details: **[docs/WINDOWS_APIS.md](docs/WINDOWS_APIS.md)** · Design: **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)** · Plans: **[docs/ROADMAP.md](docs/ROADMAP.md)** · Changes: **[CHANGELOG.md](CHANGELOG.md)**

## Contributing

Bug reports, mouse reports and pull requests are welcome. See **[CONTRIBUTING.md](CONTRIBUTING.md)**. The most useful thing you can do is test MouseScope with your mouse and share the report.

## Acknowledgements

- Built with [PySide6 / Qt](https://www.qt.io/qt-for-python), [pyqtgraph](https://www.pyqtgraph.org) and [NumPy](https://numpy.org). See [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
- Device-identity helpers adapted from [BatteryBar](https://github.com/cozytreason/BatteryBar).

MouseScope isn't affiliated with Razer, Microsoft or any mouse maker. Product names are trademarks of their owners.

## Licence

[MIT](LICENSE) © cozytreason
