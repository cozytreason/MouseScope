# Contributing to MouseScope

Thanks for helping! The most valuable contribution is simple: **test MouseScope with your mouse and tell us what happened.**

## Reporting

- **Your mouse measures well, oddly, or not at all:** open a [mouse report](https://github.com/cozytreason/MouseScope/issues/new?template=device_report.yml).
- **Something's broken:** open a [bug report](https://github.com/cozytreason/MouseScope/issues/new?template=bug_report.yml).
- After a test, press **Copy results** and paste the report into the issue. It's the most useful thing you can attach.

## Working on the code

```bat
git clone https://github.com/cozytreason/MouseScope
cd MouseScope
run_app.bat               :: the app (choose "Simulated mouse" to try it without a test)
run.bat                   :: the same, with a console window that shows errors
run_tests.bat             :: automated tests
```

Start with [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/MEASUREMENT_METHODS.md](docs/MEASUREMENT_METHODS.md).

### Ground rules

1. **Never invent a measurement.** No made-up timestamps or values; records that arrived together share one timestamp and are marked as such; unknown stays unknown.
2. **Observe only.** Code must never change a mouse (DPI, polling, lighting, firmware), Windows settings, or input to other apps.
3. **Mouse input only, only when asked.** No keyboard capture, no recording outside Start and Stop, no background tracking.
4. **Say what it means.** Anything new on screen needs units, a source and its limits. Don't call a mouse faulty from software timing alone.
5. **Keep the maths UI-free.** `analysis/` and `core/` have no Qt; add tests with known answers for any calculation, and keep `python -m pytest` green.
6. **Credit sources** and don't copy code from projects with incompatible licences.

### Pull requests

- Keep each PR focused on one change, and say what you tested (mouse, connection, polling rate, Windows version).
- If it changes what a number means, update [docs/MEASUREMENT_METHODS.md](docs/MEASUREMENT_METHODS.md) and the methodology version.

By contributing you agree your work is licensed under the project's [MIT licence](LICENSE).
