@echo off
rem Abre el asistente con un doble clic: enciende el LLM local (Ollama), levanta la pantalla y abre el navegador.
title Asistente EST-01
pushd "%~dp0"
if not exist "asistente\abrir.py" (
  echo Falta el resto del proyecto. Si viene en un ZIP, hay que extraerlo completo y abrir este archivo desde esa carpeta.
  goto fin
)
set PYTHONUTF8=1
set PRUEBA="import sys; sys.exit(sys.version_info < (3, 10))"
py -3 -c %PRUEBA% >nul 2>nul && (py -3 -m asistente abrir & goto fin)
python -c %PRUEBA% >nul 2>nul && (python -m asistente abrir & goto fin)
echo Falta Python 3.10 o superior.
echo   1. Se descarga de https://www.python.org/downloads/ (al instalarlo, marque "Add python.exe to PATH").
echo   2. Abra este archivo otra vez.
:fin
echo.
pause
