@echo off
rem Abre una aplicacion inventada de 32 bits que usa ODBC, para probar sin riesgo.
set "PS=%SystemRoot%\SysWOW64\WindowsPowerShell\v1.0\powershell.exe"
start "Aplicacion de ejemplo" "%PS%" -NoProfile -ExecutionPolicy Bypass -File "%~dp0ejemplo\aplicacion.ps1"
