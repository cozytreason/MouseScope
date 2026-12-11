# MouseScope

**See what Windows actually receives from your mouse.**
*Beyond the specifications.*

MouseScope is a free, open-source Windows app that records your mouse's input and shows how often it
arrives, how steady the timing is, how it moves, and what the buttons and wheel report. It also tells you
plainly what software on its own **can't** measure.

> **Version 0.3.0: early but working.** Tested on Windows 11 with a Razer Viper V3 Pro SE (cable and
> HyperSpeed dongle) and a Razer Naga V2 HyperSpeed (receiver and Bluetooth). Other mice should work through
> the same standard Windows input, but haven't been tested yet.

## What it shows

| Tab | What you get |
|---|---|
| **Overview** | Records per second, the expected interval for your polling rate, average interval, sample count, a rate chart, an interval histogram, and a quality rating for each result |
| **Timing** | Full interval statistics (median, spread, percentiles), every interval over time, and the longest gaps |
| **Motion** | The path your mouse traced, net movement on each axis, and movement rate over time |
| **CPI** | A guided ruler test that checks whether your mouse reports the CPI/DPI you set |
| **Buttons** | Button presses and releases, how long each press lasted, quick re-presses flagged for a look, and scroll-wheel direction |
| **Diagnostics** | Your PC's clock and setup, every mouse Windows reports, and the health of the recording |

**Copy results** puts a text report on the clipboard; **Export CSV…** saves every record.

## What it can and can't tell you

MouseScope measures what **Windows delivers to MouseScope**: records per second, the time between them, and
the movement counts inside them. That's useful and repeatable, but it isn't the same as:

- the mouse's USB polling at the hardware level,
- wireless radio timing, packet loss or interference,
- click latency or motion latency (these need external equipment, such as a high-speed camera).

It never labels a mouse "faulty". Long gaps, odd intervals or quick re-presses are shown as observations,
because Windows scheduling, a still mouse or a deliberate double-click can cause the same thing.

## Download

Go to the **[latest release](https://github.com/cozytreason/MouseScope/releases/latest)** and download either:
- **`MouseScope-Setup.exe`**: installs MouseScope for your Windows user (no admin rights) with a Start-menu
  shortcut and an uninstaller.
- **`MouseScope-portable.zip`**: unzip anywhere and run `MouseScope.exe`. Nothing is installed.

MouseScope isn't code-signed yet, so Windows SmartScreen may warn you: click **More info → Run anyway**.

## Running from source

1. Install **64-bit Python 3.10 or newer** from [python.org](https://www.python.org/downloads/) and tick
   **Add Python to PATH**.
2. Download or clone this repository and double-click **`run.bat`**. The first run sets up a private `.venv`
   folder and installs PySide6, pyqtgraph and NumPy (1–2 minutes). After that it opens straight away.
3. Pick your mouse, or press **Identify** and move it.
4. Set **Configured polling rate** to what you chose in your mouse's software (MouseScope can't read or
   change it).
5. Press **Start recording** and move the mouse in steady circles. **Keep the MouseScope window in front and
   don't click** during rate tests.

Want to try it without a mouse test? Choose **Simulated mouse**: demo data, clearly labelled, never mixed
with real results.

### Tips for good results
- **Keep MouseScope focused.** Windows 11 limits apps in the background to about 125 mouse records per second,
  so the report flags any focus loss.
- **Keep the mouse moving.** A mouse only sends records when it moves, so pauses lower the rate.
- **Don't click while testing the rate.** Clicking makes the movement uneven.
- Many mice appear more than once in the list (several interfaces). Use **Identify** to pick the right one.

## Example results (Windows 11, 1,000 Hz, 20 s of continuous circles)

| Mouse and connection | Records/s | Median interval | Pauses over 4 ms |
|---|---|---|---|
| Viper V3 Pro SE, USB cable | 1,000.0 | 999.8 µs | 0 |
| Viper V3 Pro SE, HyperSpeed dongle | 998.2 | 999.8 µs | 3 |
| Naga V2 HyperSpeed, HyperSpeed receiver | 998.6 | 999.9 µs | 3 |
| Naga V2 HyperSpeed, Bluetooth | 114.3 | 8,702.9 µs | — |
| Viper, dongle at 500 Hz | 499.6 | 2,000.2 µs | 1 (> 8 ms) |

One run each on one PC; these show what the app reports, not a ranking of mice. Full results are in
[docs/COMPATIBILITY.md](docs/COMPATIBILITY.md).

## Privacy and safety

- Runs locally. No account, no internet, no telemetry.
- Records **only** between Start and Stop, and only mouse input. It never reads the keyboard.
- Never changes your mouse, its settings or Windows settings, and doesn't touch games.
  Run tests outside games.
- No administrator rights or drivers needed.

## For developers

- Code: `src/mousescope/` (capture in `acquisition/`, maths in `analysis/`, sessions in `core/`, the
  window in `ui/`).
- Tests: `run_tests.bat` or `pytest -q` (34 tests).
- Build the installer yourself: `build.bat` (needs [Inno Setup 6](https://jrsoftware.org/isinfo.php) for the
  Setup.exe). Releases: pushing a tag such as `v0.3.0` makes GitHub Actions build the installer and portable zip
  and attach them to a release.
- How it measures: [docs/MEASUREMENT_METHODS.md](docs/MEASUREMENT_METHODS.md) ·
  Windows details: [docs/WINDOWS_APIS.md](docs/WINDOWS_APIS.md) ·
  Design: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) ·
  Plans: [docs/ROADMAP.md](docs/ROADMAP.md) ·
  Changes: [CHANGELOG.md](CHANGELOG.md)

## Licence

MIT, see [LICENSE](LICENSE). Libraries and acknowledgements: [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
MouseScope isn't affiliated with Razer, Microsoft or any mouse maker.
