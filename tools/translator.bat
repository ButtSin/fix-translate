@echo off
chcp 65001 >nul
if defined ISAAC_RU_PYTHON goto :run
where py >nul 2>nul
if not errorlevel 1 goto :run
where python >nul 2>nul
if not errorlevel 1 goto :run
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0translator_gui.ps1" -Action python-help
exit /b 1

:run
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0translator_gui.ps1" %*
