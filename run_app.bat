@echo off
REM Run the MouseScope desktop app from source, without a console window.
REM (run.bat does the same but keeps a console open, which shows any error messages.)
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py -3) || (set PY=python)
if not exist .venv\Scripts\python.exe (
  echo First run: setting up a private Python environment in .venv ...
  %PY% -m venv .venv || goto :fail
)
.venv\Scripts\python -c "import PySide6, pyqtgraph, numpy" 2>nul || (
  echo Installing MouseScope's window toolkit and maths library ^(one time, 1-2 minutes^) ...
  .venv\Scripts\python -m pip install --quiet --upgrade pip
  .venv\Scripts\python -m pip install --quiet -r requirements.txt || goto :fail
)
set PYTHONPATH=%~dp0src
start "" .venv\Scripts\pythonw -m mousescope %*
goto :eof
:fail
echo.
echo Setup failed. Make sure 64-bit Python 3.10 or newer is installed from python.org ^(tick "Add to PATH"^).
pause
