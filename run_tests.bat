@echo off
REM Run the automated tests (needs run.bat to have been run once).
cd /d "%~dp0"
.venv\Scripts\python -m pip install --quiet pytest
.venv\Scripts\python -m pytest -q
pause
