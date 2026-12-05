@echo off
setlocal
cd /d "%~dp0"
set "JV_START=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\JARVIS.lnk"
choice /C AN /M "Activar inicio automatico (A) o quitarlo (N)"
if errorlevel 2 (del "%JV_START%" 2>nul & exit /b)
set "JV_TARGET=%~dp0INICIAR_WINDOWS.bat"
powershell -NoProfile -Command "$w=New-Object -ComObject WScript.Shell; $s=$w.CreateShortcut($env:JV_START); $s.TargetPath=$env:JV_TARGET; $s.Save()"
pause
