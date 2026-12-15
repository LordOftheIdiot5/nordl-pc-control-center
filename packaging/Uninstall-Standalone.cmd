@echo off
cd /d "%TEMP%"
powershell.exe -NoProfile -File "%LOCALAPPDATA%\Nordl-PC-Control-Center-Standalone\1.0.0\Uninstall-Standalone.ps1"
pause
