"""Languages: choice at start-up, file of the language loaded alone then on demand, plurals and lists."""
import re
import unittest

from shared import PageTest, expect


class Languages(PageTest):
    def test_only_the_chosen_language_is_loaded(self):
        p, seen = self.page, []
        p.on("request", lambda r: seen.append(r.url) if "/assets/i18n/" in r.url else None)
        self.open("/")
        self.assertEqual([re.search(r"i18n/(\w+)\.js", u).group(1) for u in seen], ["fr"])
        # the other language is loaded at the first change, only once
        self.choose_lang("en")
        expect(p.locator("html")).to_have_attribute("lang", "en")
        self.choose_lang("fr")
        self.choose_lang("en")
        expect(p.locator("#rank")).to_contain_text("Album ranking")
        self.assertEqual([re.search(r"i18n/(\w+)\.js", u).group(1) for u in seen], ["fr", "en"])

    def test_home_pages_do_not_load_the_complete_fonts(self):
        # regression: 85 KB for the “ō” of kankyō. If this fails because of a new letter: scripts/fonts.py
        p, seen = self.page, []
        p.on("request", lambda r: seen.append(r.url.split("/")[-1]) if ".woff2" in r.url else None)
        for path in ("/", "/classical/"):
            for lang in ("en", "es", "fr"):
                with self.subTest(path=path, lang=lang):
                    self.open(f"{path}?lang={lang}")
                    p.evaluate("document.fonts.ready.then(() => 1)")
                    self.assertEqual([f for f in seen if "latin-ext" in f], [])
        self.assertIn("inter-letters.woff2", seen)
        # a letter that the small font does not have still comes from the complete one
        with p.expect_request("**/*-latin-ext.woff2"):
            p.evaluate("document.querySelector('#main h2, #main p').append('ŵ')")

    def test_last_language_requested(self):
        # slow Spanish file: ES then FR leaves the page in French
        p = self.page
        self.open("/?lang=en")
        slow = []
        p.route("**/i18n/es.js*", lambda r: slow.append(r))
        p.evaluate("for (const l of ['es', 'fr']) document.querySelector(`#langsw button[data-l=${l}]`).click()")
        expect(p.locator("html")).to_have_attribute("lang", "fr")
        p.wait_for_timeout(100)
        slow[0].continue_()
        p.wait_for_timeout(500)
        expect(p.locator("html")).to_have_attribute("lang", "fr")
        self.assertEqual(p.evaluate("localStorage.getItem('mi-lang')"), "fr")

    def test_start_and_end_dates(self):
        # a single row: birth (– death) of a person, formation or period of activity of a band
        for lang, dead, alive, done, active in (("fr", "Vie", "Naissance", "Activité", "Formé en"),
                                                ("en", "Lived", "Born", "Active", "Formed in"),
                                                ("es", "Vida", "Nacimiento", "Actividad", "Formado en")):
            for artist, label, value in (("david-bowie", dead, "1947 – 2016"), ("bjork", alive, "1965"),
                                             ("the-beatles", done, "1960 – 1970"), ("radiohead", active, "1991")):
                self.open(f"/artist/{artist}/?lang={lang}")
                expect(self.page.locator(".infobox tr").nth(3)).to_have_text(label + value)

    def test_colon_written_as_in_each_language(self):
        # regression: “Remove : France”, “License CC BY 4.0 : …” in English and in Spanish
        for lang, colon in (("en", ": "), ("es", ": "), ("fr", "\u00a0: ")):
            self.open(f"/ranking/?country=FR&lang={lang}")
            label = self.page.locator("#msCountry .sel button").get_attribute("aria-label")
            self.assertRegex(label, rf"^\w+{colon}\w+$")
            self.page.set_viewport_size({"width": 400, "height": 850})
            self.assertEqual(self.js("getComputedStyle(document.querySelector('table.wt td[data-l]:not(.t,.r,.lk)'), '::before').content")[-1 - len(colon):-1], colon)
            self.page.set_viewport_size({"width": 1400, "height": 900})
            for site in ("", "/classical"):
                self.open(f"{site}/api/?lang={lang}")
                text = self.js("[...document.querySelectorAll('#main li')].slice(-2).map(x => x.textContent).join(' ')")
                self.assertIn("CC BY 4.0" + colon, text)
                self.assertRegex(text, rf"\w{colon}docs/")

    def test_one_button_per_language(self):
        p = self.page
        self.open("/")
        buttons = p.locator("#langsw button")
        self.assertEqual(buttons.evaluate_all("l => l.map(b => [b.dataset.l, b.textContent, b.title])"),
                         [["en", "EN", "English"], ["es", "ES", "Español"], ["fr", "FR", "Français"]])
        expect(p.locator('#langsw button[data-l="fr"]')).to_have_attribute("aria-pressed", "true")

    def test_fixed_texts_written_in_the_default_language(self):
        # the page served already has the English texts (before the JavaScript), translated afterwards if needed
        html = self.page.request.get(self.base + "/").text()
        self.assertIn('<html lang="en">', html)
        self.assertRegex(html, r'id="reset" data-i18n="filters.reset">Reset filters</button>')
        self.assertIn('placeholder="Search for an artist or subgenre…"', html)
        self.open("/")
        expect(self.page.locator("#reset")).to_have_text("Réinitialiser les filtres")

    def test_plural_forms_exist_in_the_language(self):
        # a form that the language does not have (“few” in French) would never be shown
        for path in ("/", "/classical/"):
            for lang in ("en", "es", "fr"):
                with self.subTest(path=path, lang=lang):
                    self.open(f"{path}?lang={lang}")
                    self.assertEqual(self.page.evaluate("""() => { const known = new Intl.PluralRules(LOCALE).resolvedOptions().pluralCategories;
                      return Object.entries(PACK.ui).filter(([, v]) => typeof v === 'object' && Object.keys(v).some(f => !known.includes(f))).map(([k]) => k); }"""), [])

    def test_plurals_and_lists_by_language(self):
        p = self.page
        self.open("/?lang=fr")
        t = lambda js: p.evaluate(js)
        self.assertEqual(t("[T('common.n_artists', { n: 1 }), T('common.n_artists', { n: 1234 })]"), ["1 artiste", "1\u202f234 artistes"])
        self.assertEqual(t("orList(['a', 'b', 'c'])"), "a, b ou c")
        self.choose_lang("en")
        expect(p.locator("html")).to_have_attribute("lang", "en")
        self.assertEqual(t("[T('common.n_artists', { n: 1 }), T('common.n_artists', { n: 1234 })]"), ["1 artist", "1,234 artists"])
        self.assertEqual(t("andList(['a', 'b', 'c'])"), "a, b, and c")
        self.choose_lang("es")
        expect(p.locator("html")).to_have_attribute("lang", "es")
        self.assertEqual(t("[T('common.n_albums', { n: 1 }), T('common.n_albums', { n: 12345 })]"), ["1 álbum", "12.345 álbumes"])
        self.assertEqual(t("andList(['a', 'b', 'c'])"), "a, b y c")

    def test_wikipedia_link_in_the_language_else_english(self):
        p = self.page
        link = p.locator(".infobox a[hreflang]")
        self.open("/artist/the-beatles/?lang=fr")
        expect(link).to_have_attribute("href", "https://fr.wikipedia.org/wiki/The_Beatles")
        expect(link).to_have_text("The Beatles")
        # first row of the box, titled “General information” (the name is already the title of the page)
        expect(p.locator(".infobox caption")).to_have_text("Informations générales")
        expect(p.locator(".infobox tr").first).to_contain_text("Wikipédia")
        # no article in French: the English article, language indicated
        self.open("/artist/nadja/?lang=fr")
        expect(link).to_have_attribute("href", "https://en.wikipedia.org/wiki/Nadja_(band)")
        expect(p.locator(".infobox td:has(a[hreflang]) small")).to_have_text("(anglais)")
        self.choose_lang("en")
        expect(link).to_have_attribute("href", "https://en.wikipedia.org/wiki/Nadja_(band)")
        expect(p.locator(".infobox td:has(a[hreflang]) small")).to_have_count(0)
        # in English, article in French only: that one, language indicated
        self.open("/artist/partyraiser/?lang=en")
        expect(link).to_have_attribute("href", "https://fr.wikipedia.org/wiki/Wesley_van_Swol")
        expect(p.locator(".infobox td:has(a[hreflang]) small")).to_have_text("(French)")
        # in Spanish: Spanish article, otherwise English
        self.open("/artist/the-beatles/?lang=es")
        expect(link).to_have_attribute("href", "https://es.wikipedia.org/wiki/The_Beatles")
        expect(p.locator(".infobox caption")).to_have_text("Información general")
        self.open("/artist/the-bodysnatchers/?lang=es")
        expect(link).to_have_attribute("href", "https://en.wikipedia.org/wiki/The_Bodysnatchers_(band)")
        expect(p.locator(".infobox td:has(a[hreflang]) small")).to_have_text("(inglés)")
        # in none of the site's languages: the Korean article, language indicated
        self.open("/artist/eoddeonnal/?lang=fr")
        self.assertTrue(link.get_attribute("href").startswith("https://ko.wikipedia.org/wiki/"))
        expect(link).to_have_text("어떤날")
        expect(p.locator(".infobox td:has(a[hreflang]) small")).to_have_text("(coréen)")
        # duo without a shared article: each one's own
        self.open("/artist/miss-kittin-the-hacker/?lang=fr")
        self.assertEqual(link.all_text_contents(), ["Miss Kittin", "The Hacker"])
        # without an article: no link
        self.open("/artist/conqueror/?lang=en")
        expect(link).to_have_count(0)

    def test_unknown_browser_language_gives_the_default_one(self):
        ctx = self.browser.new_context(locale="de-DE")
        self.addCleanup(ctx.close)
        p = ctx.new_page()
        p.goto(self.base + "/")
        p.wait_for_selector("#main .w")
        expect(p.locator("html")).to_have_attribute("lang", "en")
        expect(p.locator("#reset")).to_have_text("Reset filters")


if __name__ == "__main__":
    unittest.main()
