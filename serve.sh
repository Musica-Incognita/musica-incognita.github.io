#!/bin/sh
# Lance Musica Incognita en local, comme sur GitHub Pages : construit le site, le sert sur http://127.0.0.1:8000/ et
# ouvre le navigateur. Ctrl+C pour arrêter.
#   ./serve.sh          port 8000
#   ./serve.sh 8080     autre port
# Linux et macOS ; Python 3.10 ou plus récent requis. Sous Windows : serve.bat.
cd "$(dirname "$0")" || exit 1
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3.10 ou plus récent introuvable : l'installer (paquet python3), puis relancer ./serve.sh" >&2
  exit 1
fi
exec python3 scripts/make.py serve --open "$@"
