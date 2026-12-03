@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================================
echo  CONECTAR V.I.E.R.N.E.S. (Claude) CON TU PLAN DE CLAUDE - 3.0.4
echo ============================================================
echo  Usa el programa oficial Claude Code con TU cuenta de Claude.
echo  No usa API paga ni claves. La app le pasa solo la pregunta actual,
echo  sin herramientas: Claude no puede tocar archivos ni ejecutar nada.
echo.
set "CL="
call :buscar
if defined CL goto login
echo  No encontre Claude Code en esta PC.
set /p R=Escribi INSTALAR y Enter para instalarlo desde claude.ai (oficial), o solo Enter para salir: 
if /i not "%R%"=="INSTALAR" goto fin
powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://claude.ai/install.ps1 | iex"
call :buscar
if not defined CL (
  echo  La instalacion no termino bien. Cerra esta ventana, abri una nueva y volve a ejecutar CONECTAR_CLAUDE.bat.
  goto fin
)
:login
echo.
echo  PASO 1: se abre Claude Code.
echo   - Si te pide iniciar sesion, elegi "Claude account with subscription" y entra con tu cuenta.
echo   - Si ya tenias la sesion iniciada, no hace falta nada.
echo   - Cuando veas el cuadro para escribir, escribi  /exit  y Enter.
pause
pushd "%USERPROFILE%"
"%CL%"
popd
echo.
echo  PASO 2: pruebo una consulta corta con tu plan...
where py >nul 2>&1
if not errorlevel 1 (
  py -3 claude304.py
) else (
  python claude304.py
)
:fin
echo.
pause
goto :eof

:buscar
rem Primero el instalador oficial (.exe); despues claude.exe o claude.cmd en el PATH (nunca el archivo sin extension).
if exist "%USERPROFILE%\.local\bin\claude.exe" set "CL=%USERPROFILE%\.local\bin\claude.exe"
if not defined CL for /f "delims=" %%i in ('where claude.exe 2^>nul') do if not defined CL set "CL=%%i"
if not defined CL for /f "delims=" %%i in ('where claude.cmd 2^>nul') do if not defined CL set "CL=%%i"
goto :eof
