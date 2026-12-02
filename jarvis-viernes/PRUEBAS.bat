@echo off
cd /d "%~dp0"
where py >nul 2>&1
if not errorlevel 1 (py -3 -m unittest discover -s tests -p test_*.py) else (python -m unittest discover -s tests -p test_*.py)
pause
