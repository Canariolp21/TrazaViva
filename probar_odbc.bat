@echo off
rem Prueba pequena de ODBC: elige una aplicacion y mira en vivo lo que hace.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (echo Falta el entorno: ejecuta antes generar_exe.bat & pause & exit /b 1)
".venv\Scripts\python.exe" prueba_odbc.py
pause
