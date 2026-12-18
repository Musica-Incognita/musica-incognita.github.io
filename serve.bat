@echo off
rem Runs Musica Incognita locally, as on GitHub Pages: builds the site, serves it at http://127.0.0.1:8000/
rem and opens the browser. Ctrl+C to stop.
rem   serve.bat          port 8000 (or double-click)
rem   serve.bat 8080     another port
rem Windows; Python 3.10 or later required (https://www.python.org/downloads/). On Linux and macOS: ./serve.sh
setlocal
cd /d "%~dp0"
rem texts and files in UTF-8 (otherwise the local encoding of Windows)
set PYTHONUTF8=1
set PY=
where py >nul 2>nul && set PY=py -3
if not defined PY (where python >nul 2>nul && set PY=python)
if not defined PY (
  echo Python 3.10 or later not found: install it from https://www.python.org/downloads/ then run serve.bat again
  pause
  exit /b 1
)
%PY% scripts\make.py serve --open %*
if errorlevel 1 pause
