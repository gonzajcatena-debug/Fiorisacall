@echo off
cd /d "%~dp0"
where py >nul 2>&1
if not errorlevel 1 (
  py -3 respaldo109.py --restore
) else (
  python respaldo109.py --restore
)
pause
