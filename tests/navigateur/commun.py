"""Outils communs des tests d'interface (Playwright).

Le site construit (_site/, scripts/build.py) est servi comme sur GitHub Pages (scripts/server.py) ; chaque classe de
tests lance un Chromium sans affichage, chaque test ouvre une page neuve dans un contexte isolé (stockage local vide,
langue et taille d'écran de la classe). Toute erreur JavaScript non interceptée fait échouer le test.

Ce dossier n'a pas de __init__.py : `python3 -m unittest discover -s tests` (tests unitaires, sans navigateur) ne le
parcourt pas. Lancement : `python3 -m unittest discover -s tests/navigateur` (check.py le fait, et GitHub Actions)."""
import re
import sys
import unittest
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from server import served  # noqa: E402

expect.set_options(timeout=5000)


class PageTest(unittest.TestCase):
    """Un Chromium par classe ; self.page : page neuve à chaque test."""
    viewport = {"width": 1400, "height": 900}
    locale = "fr-FR"
    color_scheme = "light"

    @classmethod
    def setUpClass(cls):
        if not (ROOT / "_site" / "index.html").exists():
            raise RuntimeError("site non construit : python3 scripts/build.py")
        cls._served = served(ROOT / "_site")
        cls.base = cls._served.__enter__()
        cls._pw = sync_playwright().start()
        cls.browser = cls._pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls._pw.stop()
        cls._served.__exit__(None, None, None)

    def setUp(self):
        self.ctx = self.browser.new_context(viewport=self.viewport, locale=self.locale, color_scheme=self.color_scheme)
        self.page = self.ctx.new_page()
        self.errors = []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.addCleanup(self.ctx.close)

    def tearDown(self):
        self.assertEqual(self.errors, [], "erreur JavaScript dans la page")

    # ---------- raccourcis ----------
    def open(self, path):
        """Ouvre une adresse du site (« /artist/the-beatles/?lang=fr ») ; renvoie la réponse du serveur."""
        r = self.page.goto(self.base + path)
        self.page.wait_for_selector("#main .w")
        return r

    def settings(self):
        """Ouvre le tiroir « Paramètres » (roue dentée de l'en-tête) s'il est fermé."""
        if self.page.get_attribute("#settings", "aria-expanded") != "true":
            self.page.click("#settings")
        expect(self.page.locator("#setmenu")).to_be_visible()

    def choose_lang(self, code, fermer=True):
        """Choisit une langue dans le tiroir « Paramètres », puis le ferme (ouvert, il met la page hors d'atteinte)."""
        self.settings()
        self.page.click(f'#langsw button[data-l="{code}"]')
        if fermer:
            self.page.keyboard.press("Escape")
            expect(self.page.locator("#setmenu")).to_be_hidden()

    def mark(self):
        """Pose une marque dans la page : elle disparaît si la page est rechargée (voir same_page())."""
        self.page.evaluate("window.__marque = 1")

    def same_page(self):
        """Vrai si la page n'a pas été rechargée depuis mark()."""
        return self.page.evaluate("window.__marque") == 1

    def path(self):
        """Chemin et paramètres de l'adresse affichée (« /artist/the-beatles/?lang=fr »)."""
        return re.sub(r"^https?://[^/]+", "", self.page.url)

    def h2(self):
        return self.page.locator("#main h2")

    def js(self, code):
        return self.page.evaluate(code)
