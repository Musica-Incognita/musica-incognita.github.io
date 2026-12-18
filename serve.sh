#!/bin/sh
# Runs Musica Incognita locally, as on GitHub Pages: builds the site, serves it at http://127.0.0.1:8000/ and
# opens the browser. Ctrl+C to stop.
#   ./serve.sh          port 8000
#   ./serve.sh 8080     another port
# Linux and macOS; Python 3.10 or later required. On Windows: serve.bat.
cd "$(dirname "$0")" || exit 1
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3.10 or later not found: install it (python3 package), then run ./serve.sh again" >&2
  exit 1
fi
exec python3 scripts/make.py serve --open "$@"
