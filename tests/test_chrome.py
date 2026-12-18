"""Launching Chromium (scripts/chrome.py): throwaway profile, deleted after use, and no direct launch anywhere else."""
import re
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import chrome  # noqa: E402


class Profile(unittest.TestCase):
    def launch(self, effect):
        seen = []

        def fake(cmd, **kw):
            profile = Path(next(a for a in cmd if a.startswith("--user-data-dir=")).split("=", 1)[1])
            (profile / "Default").mkdir()  # like Chromium, which writes to it
            seen.append(profile)
            return effect(cmd)
        with mock.patch.object(subprocess, "run", fake):
            try:
                chrome.run("--dump-dom", "about:blank")
            except subprocess.CalledProcessError:
                pass
        return seen[0]

    def test_profile_deleted_after_use(self):
        self.assertFalse(self.launch(lambda cmd: subprocess.CompletedProcess(cmd, 0)).exists())

    def test_profile_deleted_after_a_failure(self):
        def failure(cmd):
            raise subprocess.CalledProcessError(1, cmd)
        self.assertFalse(self.launch(failure).exists())

    def test_no_direct_launch(self):
        for p in [*(ROOT / "scripts").glob("*.py"), *(ROOT / "tests").rglob("*.py")]:
            if p.name not in ("chrome.py", "test_chrome.py"):
                self.assertIsNone(re.search(r"""\[\s*["']chromium["']""", p.read_text(encoding="utf-8")), f"{p.name} : passer par chrome.run()")
