@echo off
REM Run MouseScope from source with a console window (shows error messages). For no console, use run_app.bat.
REM First run creates a private Python environment in .venv and installs what it needs (about 1-2 minutes).
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py -3) || (set PY=python)
if not exist .venv\Scripts\python.exe (
  echo First run: setting up a private Python environment in .venv ...
  %PY% -m venv .venv || goto :fail
)
.venv\Scripts\python -c "import PySide6, pyqtgraph, numpy" 2>nul || (
  echo Installing MouseScope's window toolkit and maths library ^(one time^) ...
  .venv\Scripts\python -m pip install --quiet --upgrade pip
  .venv\Scripts\python -m pip install --quiet -r requirements.txt || goto :fail
)
set PYTHONPATH=%~dp0src
REM Runs with a console window on purpose (Phase 1): any error message stays visible.
.venv\Scripts\python -m mousescope %*
if errorlevel 1 pause
goto :eof
:fail
echo.
echo Setup failed. Make sure 64-bit Python 3.10 or newer is installed from python.org (tick "Add to PATH").
pause
