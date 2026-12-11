@echo off
REM Builds dist\MouseScope\MouseScope.exe, and an installer if Inno Setup 6 is installed.
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py -3) || (set PY=python)
if not exist .venv-build\Scripts\python.exe (
  echo Setting up a separate build environment in .venv-build ...
  %PY% -m venv .venv-build || goto :fail
)
.venv-build\Scripts\python -m pip install --quiet --upgrade pip
.venv-build\Scripts\python -m pip install --quiet -r requirements.txt pyinstaller || goto :fail
echo Building MouseScope.exe ...
.venv-build\Scripts\python -m PyInstaller --noconfirm --clean --distpath dist --workpath build packaging\MouseScope.spec || goto :fail
echo.
echo Done: dist\MouseScope\MouseScope.exe
set ISCC="%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist %ISCC% (
  echo Building installer ...
  %ISCC% /Q installer\MouseScope.iss && echo Installer: dist\MouseScope-Setup.exe
) else (
  echo ^(Optional^) Install Inno Setup 6 from jrsoftware.org to also build an installer.
)
pause
goto :eof
:fail
echo.
echo Build failed - see the messages above.
pause
