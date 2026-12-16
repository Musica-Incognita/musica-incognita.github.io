@echo off
rem Lance Musica Incognita en local, comme sur GitHub Pages : construit le site, le sert sur http://127.0.0.1:8000/
rem et ouvre le navigateur. Ctrl+C pour arreter.
rem   serve.bat          port 8000 (ou double-clic)
rem   serve.bat 8080     autre port
rem Windows ; Python 3.10 ou plus récent requis (https://www.python.org/downloads/). Sous Linux et macOS : ./serve.sh
setlocal
cd /d "%~dp0"
rem textes et fichiers en UTF-8 (sinon l'encodage local de Windows)
set PYTHONUTF8=1
set PY=
where py >nul 2>nul && set PY=py -3
if not defined PY (where python >nul 2>nul && set PY=python)
if not defined PY (
  echo Python 3.10 ou plus recent introuvable : l'installer depuis https://www.python.org/downloads/ puis relancer serve.bat
  pause
  exit /b 1
)
%PY% scripts\make.py serve --open %*
if errorlevel 1 pause
