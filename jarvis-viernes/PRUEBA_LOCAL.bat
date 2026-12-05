@echo off
cd /d "%~dp0"
where py >nul 2>&1
if not errorlevel 1 (
  py -3 iniciar.py --demo
) else (
  python iniciar.py --demo
)
pause
