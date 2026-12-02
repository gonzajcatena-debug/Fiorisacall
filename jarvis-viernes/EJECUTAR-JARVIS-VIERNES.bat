@echo off
cd /d "%~dp0"
where py >nul 2>&1
if not errorlevel 1 (set "P=py -3") else (set "P=python")
%P% --version >nul 2>&1
if errorlevel 1 (
 echo Instala Python 3.10 o superior y vuelve a ejecutar.
 pause
 exit /b 1
)
%P% -c "import cryptography,jwt" >nul 2>&1
if errorlevel 1 (
 echo Faltan bibliotecas Python. Se instalaran desde PyPI solo si confirmas.
 choice /c SN /m "Instalar dependencias"
 if errorlevel 2 exit /b 1
 %P% -m pip install -r requirements.txt
 if errorlevel 1 (pause & exit /b 1)
)
%P% iniciar.py --guided
pause
