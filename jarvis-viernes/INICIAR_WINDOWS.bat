@echo off
cd /d "%~dp0"
where py >nul 2>&1
if not errorlevel 1 (
  py -3 iniciar.py
) else (
  where python >nul 2>&1
  if errorlevel 1 (
    echo Instala Python 3.10 o posterior desde https://www.python.org/downloads/windows/ y marca Add Python to PATH.
    pause
    exit /b 1
  )
  python iniciar.py
)
pause
