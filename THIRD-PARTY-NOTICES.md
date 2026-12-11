# Third-party notices and acknowledgements

MouseScope is an independent project. It isn't affiliated with or endorsed by Razer, AULA, Microsoft or any
other mouse or software maker. Product names are used only to describe the hardware it was tested with.

## Libraries MouseScope uses (installed separately, not included in this repository)

| Library | Used for | Licence |
|---|---|---|
| [PySide6](https://pypi.org/project/PySide6-Essentials/) (Qt for Python) | The desktop window | LGPL-3.0 (also available under commercial licences) |
| [pyqtgraph](https://github.com/pyqtgraph/pyqtgraph) | Charts | MIT |
| [NumPy](https://numpy.org) | Record parsing and statistics | BSD-3-Clause |
| [pytest](https://pytest.org) (development only) | Automated tests | MIT |

These are downloaded by `run.bat` from PyPI into a private `.venv` folder. Their licence texts come with each
package. PySide6 is used unmodified as a separate library, as its LGPL terms allow.

## Code reused from the author's own projects

- `src/mousescope/acquisition/winprops.py` is adapted from
  [BatteryBar](https://github.com/cozytreason/BatteryBar) (same author, MIT licence): read-only Windows
  Configuration Manager helpers for device ContainerId and parent-device lookups.

## References (no code copied)

- Microsoft Windows documentation: Raw Input, `RAWINPUT`/`RAWMOUSE`, `GetRawInputBuffer`,
  `RegisterRawInputDevices`, QueryPerformanceCounter.
- MouseTester and other public mouse-testing tools were looked at for the general approach only.
