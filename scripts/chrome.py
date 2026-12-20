#!/usr/bin/env python3
"""Chromium without a window, with a throwaway profile: the only place where the scripts launch it (check.py, og.py, icons.py).

Without --user-data-dir, each launch leaves a profile of about 2 MB in ~/.cache/chromium-headless and never deletes
it (51 GB in ten days, 2026-12). Here, the profile is a temporary folder deleted as soon as Chromium closes.

By hand, with the site being served (scripts/make.py serve):
    python3 scripts/chrome.py --virtual-time-budget=4000 --window-size=1400,900 --screenshot=out.png http://127.0.0.1:8000/"""
import os
import subprocess
import sys
import tempfile

FLAGS = ["--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars"]


def run(*args, **kw):
    """subprocess.run() of Chromium with these options; kw: capture_output, text, check… Its other temporary files
    (org.chromium.* in /tmp) also go into the throwaway profile (TMPDIR)."""
    with tempfile.TemporaryDirectory(prefix="mi-chromium-", ignore_cleanup_errors=True) as profile:
        return subprocess.run(["chromium", *FLAGS, f"--user-data-dir={profile}", *args],
                              env={**os.environ, "TMPDIR": profile}, **kw)


if __name__ == "__main__":
    sys.exit(run(*sys.argv[1:]).returncode)
