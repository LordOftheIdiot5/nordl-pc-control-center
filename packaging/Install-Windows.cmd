@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
  echo Python 3.10 or later with the Python launcher is required.
  pause
  exit /b 1
)
py -3 "%~dp0packaging\install_windows.py"
set "RC=%ERRORLEVEL%"
pause
exit /b %RC%
