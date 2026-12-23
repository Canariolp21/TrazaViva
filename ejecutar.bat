@echo off
rem Abre TrazaViva sin crear el .exe.
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (echo Falta el entorno: ejecuta antes generar_exe.bat & pause & exit /b 1)
start "" ".venv\Scripts\pythonw.exe" main.py
