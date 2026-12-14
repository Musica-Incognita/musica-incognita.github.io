"""Lancement de Chromium (scripts/chrome.py) : profil jetable, supprimé après usage, et aucun lancement direct ailleurs."""
import re
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import chrome  # noqa: E402


class Profil(unittest.TestCase):
    def lancer(self, effet):
        vus = []

        def faux(cmd, **kw):
            profil = Path(next(a for a in cmd if a.startswith("--user-data-dir=")).split("=", 1)[1])
            (profil / "Default").mkdir()  # comme Chromium, qui y écrit
            vus.append(profil)
            return effet(cmd)
        with mock.patch.object(subprocess, "run", faux):
            try:
                chrome.run("--dump-dom", "about:blank")
            except subprocess.CalledProcessError:
                pass
        return vus[0]

    def test_profil_supprime_apres_usage(self):
        self.assertFalse(self.lancer(lambda cmd: subprocess.CompletedProcess(cmd, 0)).exists())

    def test_profil_supprime_apres_un_echec(self):
        def echec(cmd):
            raise subprocess.CalledProcessError(1, cmd)
        self.assertFalse(self.lancer(echec).exists())

    def test_aucun_lancement_direct(self):
        for p in [*(ROOT / "scripts").glob("*.py"), *(ROOT / "tests").rglob("*.py")]:
            if p.name not in ("chrome.py", "test_chrome.py"):
                self.assertIsNone(re.search(r"""\[\s*["']chromium["']""", p.read_text(encoding="utf-8")), f"{p.name} : passer par chrome.run()")
