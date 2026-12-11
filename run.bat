@echo off
setlocal EnableExtensions EnableDelayedExpansion
title Tienda de Pan
cd /d "%~dp0"

set "HOST=127.0.0.1"
set "PORT=8000"

if exist ".env" (
    for /f "usebackq tokens=1,* delims==" %%A in (".env") do (
        if /i "%%A"=="TIENDA_HOST" set "HOST=%%B"
        if /i "%%A"=="TIENDA_PORT" set "PORT=%%B"
    )
)

echo.
echo ==========================================
echo   Tienda de Pan - inicio local
echo ==========================================
echo.

set "PYTHON="
if exist ".venv\Scripts\python.exe" (
    set "PYTHON=.venv\Scripts\python.exe"
) else (
    where py >nul 2>nul
    if not errorlevel 1 (
        for /f "delims=" %%P in ('py -3 -c "import sys; print(sys.executable)" 2^>nul') do set "PYTHON=%%P"
    )
    if not defined PYTHON (
        where python >nul 2>nul
        if not errorlevel 1 set "PYTHON=python"
    )
)

if not defined PYTHON (
    echo [ERROR] No se encontro Python instalado.
    echo Instala Python 3.11 o superior desde https://www.python.org/downloads/
    echo Marca la opcion "Add Python to PATH" durante la instalacion.
    echo.
    pause
    exit /b 1
)

"%PYTHON%" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Se requiere Python 3.11 o superior.
    "%PYTHON%" --version
    echo.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Creando el entorno virtual...
    "%PYTHON%" -m venv .venv
    if errorlevel 1 (
        echo [ERROR] No se pudo crear el entorno virtual.
        echo Verifica que tengas permisos de escritura en esta carpeta.
        echo.
        pause
        exit /b 1
    )
)

set "VENV_PY=.venv\Scripts\python.exe"

echo [2/3] Verificando dependencias...
"%VENV_PY%" -m pip install --disable-pip-version-check --quiet -r requirements.txt
if errorlevel 1 (
    echo [ERROR] No se pudieron instalar las dependencias.
    echo Revisa tu conexion a internet e intentalo de nuevo.
    echo.
    pause
    exit /b 1
)

echo [3/3] Iniciando la tienda en http://%HOST%:%PORT%
echo.
echo     Panel administrativo: http://%HOST%:%PORT%/admin
echo     Para detener el servidor pulsa Ctrl+C.
echo.

start "" /b powershell -NoProfile -WindowStyle Hidden -Command "Start-Sleep -Seconds 2; Start-Process 'http://%HOST%:%PORT%'"
"%VENV_PY%" -m uvicorn app.main:app --host %HOST% --port %PORT%

if errorlevel 1 (
    echo.
    echo [ERROR] El servidor se detuvo con un error.
    echo Revisa el mensaje anterior o la documentacion en docs\PROBLEMAS_FRECUENTES.md
    echo.
    pause
)

endlocal
