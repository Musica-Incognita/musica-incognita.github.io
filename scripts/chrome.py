#!/usr/bin/env python3
"""Chromium sans fenêtre, avec un profil jetable : seul point de lancement des scripts (check.py, og.py, icons.py).

Sans --user-data-dir, chaque lancement laisse un profil d'environ 2 Mo dans ~/.cache/chromium-headless et ne l'efface
jamais (51 Go en dix jours, 2026-12). Ici, le profil est un dossier temporaire supprimé dès que Chromium se ferme.

À la main, le site étant servi (scripts/make.py serve) :
    python3 scripts/chrome.py --virtual-time-budget=4000 --window-size=1400,900 --screenshot=out.png http://127.0.0.1:8000/"""
import os
import subprocess
import sys
import tempfile

FLAGS = ["--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars"]


def run(*args, **kw):
    """subprocess.run() de Chromium avec ces options ; kw : capture_output, text, check… Ses autres fichiers temporaires
    (org.chromium.* dans /tmp) vont aussi dans le profil jetable (TMPDIR)."""
    with tempfile.TemporaryDirectory(prefix="mi-chromium-", ignore_cleanup_errors=True) as profile:
        return subprocess.run(["chromium", *FLAGS, f"--user-data-dir={profile}", *args],
                              env={**os.environ, "TMPDIR": profile}, **kw)


if __name__ == "__main__":
    sys.exit(run(*sys.argv[1:]).returncode)
