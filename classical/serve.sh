#!/bin/sh
# Construit le site et le sert sur http://127.0.0.1:8001/classical/, puis ouvre le navigateur (Ctrl+C pour arrêter).
# Autre port : ./serve.sh 8090
cd "$(dirname "$0")" || exit 1
exec python3 scripts/make.py serve --open "$@"
