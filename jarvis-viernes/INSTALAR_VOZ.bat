@echo off
cd /d "%~dp0"
echo ============================================================
echo  VOZ LOCAL PARA JARVIS-VIERNES 3.1.2 (opcional, gratis)
echo ============================================================
echo  Instala el reconocedor de voz Vosk y sus modelos en espanol.
echo  Con esto el audio del microfono NO sale de la PC (sin Google)
echo  y se puede grabar el perfil de voz (experimental).
echo  Descarga unos 90 MB desde pypi.org y alphacephei.com.
echo.
where py >nul 2>&1
if not errorlevel 1 (set "P=py -3") else (set "P=python")
%P% --version >nul 2>&1
if errorlevel 1 (
 echo No encontre Python. Abri Jarvis una vez con EJECUTAR-JARVIS-VIERNES.bat.
 pause
 exit /b 1
)
choice /c SN /m "Instalar la voz local ahora"
if errorlevel 2 exit /b 1
echo.
echo  PASO 1 de 2: instalando Vosk...
%P% -m pip install vosk
if errorlevel 1 (
 echo  No se pudo instalar Vosk. Revisa internet y volve a ejecutar este archivo.
 pause
 exit /b 1
)
echo.
echo  PASO 2 de 2: descargando los modelos de voz...
%P% voz312.py --instalar
if errorlevel 1 (
 echo  No se pudieron descargar los modelos. Volve a ejecutar este archivo.
 pause
 exit /b 1
)
echo.
echo  LISTO. Toca "Reiniciar Jarvis" en la ventana (o abri el icono) y despues "Modo voz".
pause
