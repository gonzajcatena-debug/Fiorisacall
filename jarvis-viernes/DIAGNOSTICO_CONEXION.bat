@echo off
cd /d "%~dp0"
echo Diagnostico local sin consultas ni gastos de API.
echo.
python --version
where codex >nul 2>&1
if errorlevel 1 (
 echo Codex CLI no encontrado. Instalar desde la documentacion oficial de OpenAI.
) else (
 call codex --version
 call codex login status
)
echo.
echo Claude Free: no hay un puente autonomo autorizado para usar sus credenciales desde esta app.
echo MCP conecta herramientas, no inicia por si solo un turno de Claude.
echo No se enviaron consultas a los modelos.
pause
