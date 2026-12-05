@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================================
echo CONECTAR V.I.E.R.N.E.S. (Claude) CON TU PLAN DE CLAUDE - 3.0.5
echo ============================================================
echo Usa el programa oficial Claude Code con TU cuenta de Claude.
echo No usa API paga ni claves. La app le pasa solo la pregunta actual,
echo sin herramientas: Claude no puede tocar archivos ni ejecutar nada.
echo.
set "CL="
call :buscar
if defined CL goto login
echo No encontre Claude Code en esta PC.
choice /c SN /n /m "Instalar Claude Code desde claude.ai (oficial)? [S/N]:"
if errorlevel 3 goto error_choice
if errorlevel 2 goto fin
if not errorlevel 1 goto error_choice
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference = 'Stop'; irm https://claude.ai/install.ps1 | iex; if (-not $?) { exit 1 }"
if errorlevel 1 (
 echo El instalador de Claude Code devolvio un error. Revisa el mensaje anterior.
 goto fin
)
call :buscar
if not defined CL (
 echo La instalacion no termino bien. Cerra esta ventana, abri una nueva y volve a ejecutar CONECTAR_CLAUDE.bat.
 goto fin
)
:login
echo.
echo PASO 1: se abre Claude Code.
echo - Si te pide iniciar sesion, elegi "Claude account with subscription" y entra con tu cuenta.
echo - Si ya tenias la sesion iniciada, no hace falta nada.
echo - Cuando veas el cuadro para escribir, escribi /exit y Enter.
pause
pushd "%USERPROFILE%"
call "%CL%"
popd
echo.
echo PASO 2: pruebo una consulta corta con tu plan...
py -3 --version >nul 2>&1
if not errorlevel 1 (
 py -3 claude304.py
 goto fin
)
python --version >nul 2>&1
if errorlevel 1 (
 echo No encontre Python 3. Verifica su instalacion y volve a ejecutar este archivo.
 goto fin
)
python claude304.py
goto fin

:error_choice
echo No se pudo leer la confirmacion. Ejecuta este archivo desde una ventana interactiva.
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

