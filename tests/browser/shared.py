"""Shared tools of the interface tests (Playwright).

The built site (_site/, scripts/build.py) is served as on GitHub Pages (scripts/server.py); each test class launches a
headless Chromium, each test opens a new page in an isolated context (empty local storage, language and screen size of
the class). Any uncaught JavaScript error makes the test fail.

This folder has no __init__.py: `python3 -m unittest discover -s tests` (unit tests, without a browser) does not go
into it. To run it: `python3 -m unittest discover -s tests/browser` (check.py does it, and GitHub Actions)."""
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
    """One Chromium per class; self.page: a new page for each test."""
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
        self.assertEqual(self.errors, [], "JavaScript error in the page")

    # ---------- shortcuts ----------
    def open(self, path):
        """Opens an address of the site (“/artist/the-beatles/?lang=fr”); returns the server's response."""
        r = self.page.goto(self.base + path)
        self.page.wait_for_selector("#main .w")
        return r

    def settings(self):
        """Opens the “Settings” drawer (cogwheel in the header) if it is closed."""
        if self.page.get_attribute("#settings", "aria-expanded") != "true":
            self.page.click("#settings")
        expect(self.page.locator("#setmenu")).to_be_visible()

    def choose_lang(self, code, close=True):
        """Chooses a language in the “Settings” drawer, then closes it (open, it puts the page out of reach)."""
        self.settings()
        self.page.click(f'#langsw button[data-l="{code}"]')
        if close:
            self.page.keyboard.press("Escape")
            expect(self.page.locator("#setmenu")).to_be_hidden()

    def mark(self):
        """Leaves a mark in the page: it disappears if the page is reloaded (see same_page())."""
        self.page.evaluate("window.__mark = 1")

    def same_page(self):
        """True if the page has not been reloaded since mark()."""
        return self.page.evaluate("window.__mark") == 1

    def path(self):
        """Path and parameters of the address shown (“/artist/the-beatles/?lang=fr”)."""
        return re.sub(r"^https?://[^/]+", "", self.page.url)

    def h2(self):
        return self.page.locator("#main h2")

    def js(self, code):
        return self.page.evaluate(code)
