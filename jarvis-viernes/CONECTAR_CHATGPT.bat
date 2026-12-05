@echo off
cd /d "%~dp0"
where py >nul 2>&1
if not errorlevel 1 (
  py -3 iniciar.py --login
) else (
  python iniciar.py --login
)
pause
