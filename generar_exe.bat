@echo off
rem ============================================================
rem  Convierte TrazaViva (Python) en un .exe para distribuirlo.
rem
rem    generar_exe.bat            un unico archivo: dist\TrazaViva.exe
rem    generar_exe.bat carpeta    una carpeta:      dist\TrazaViva\TrazaViva.exe
rem    Anade "sinpausa" al final para que no espere una tecla.
rem ============================================================
setlocal
cd /d "%~dp0"

set "EXE_CARPETA="
set "SALIDA=dist\TrazaViva.exe"
set "PAUSA=1"
:args
if "%~1"=="" goto fin_args
if /i "%~1"=="carpeta" (
    set "EXE_CARPETA=1"
    set "SALIDA=dist\TrazaViva\TrazaViva.exe"
)
if /i "%~1"=="sinpausa" set "PAUSA="
shift
goto args
:fin_args

if not exist "main.py" (
    echo ERROR: no se encuentra main.py en "%CD%".
    goto error
)

set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (
    echo Creando el entorno virtual...
    rem Version exacta: asi no se elige la variante 3.14t, que no es compatible con PySide6.
    for %%V in (3.14 3.13 3.12 3.11 3.10) do if not exist "%PY%" py -V:%%V -m venv .venv 2>nul
)
if not exist "%PY%" (
    echo ERROR: hace falta Python de 64 bits, de 3.10 a 3.14.
    goto error
)

echo Comprobando dependencias...
"%PY%" -m pip install --disable-pip-version-check -q -r requirements.txt || goto error

echo Generando el ejecutable...
"%PY%" -m PyInstaller --noconfirm --clean exe.spec || goto error
if not exist "%SALIDA%" goto error

echo.
echo Listo: "%CD%\%SALIDA%"
if defined PAUSA pause
exit /b 0

:error
echo.
echo ERROR: no se ha generado el ejecutable. Revisa los mensajes de arriba.
if defined PAUSA pause
exit /b 1
