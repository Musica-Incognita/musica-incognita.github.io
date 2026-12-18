"""Langues : choix au démarrage, fichier de la langue chargé seul puis à la demande, pluriels et listes."""
import re
import unittest

from commun import PageTest, expect


class Langues(PageTest):
    def test_seule_la_langue_choisie_est_chargee(self):
        p, vus = self.page, []
        p.on("request", lambda r: vus.append(r.url) if "/assets/i18n/" in r.url else None)
        self.open("/")
        self.assertEqual([re.search(r"i18n/(\w+)\.js", u).group(1) for u in vus], ["fr"])
        # l'autre langue est chargée au premier changement, une seule fois
        self.choose_lang("en")
        expect(p.locator("html")).to_have_attribute("lang", "en")
        self.choose_lang("fr")
        self.choose_lang("en")
        expect(p.locator("#rank")).to_contain_text("Album ranking")
        self.assertEqual([re.search(r"i18n/(\w+)\.js", u).group(1) for u in vus], ["fr", "en"])

    def test_derniere_langue_demandee(self):
        # fichier espagnol lent : ES puis FR laisse la page en français
        p = self.page
        self.open("/?lang=en")
        lent = []
        p.route("**/i18n/es.js*", lambda r: lent.append(r))
        p.evaluate("for (const l of ['es', 'fr']) document.querySelector(`#langsw button[data-l=${l}]`).click()")
        expect(p.locator("html")).to_have_attribute("lang", "fr")
        p.wait_for_timeout(100)
        lent[0].continue_()
        p.wait_for_timeout(500)
        expect(p.locator("html")).to_have_attribute("lang", "fr")
        self.assertEqual(p.evaluate("localStorage.getItem('mi-lang')"), "fr")

    def test_dates_de_debut_et_de_fin(self):
        # une seule ligne : naissance (– décès) d'une personne, formation ou période d'activité d'un groupe
        for lang, mort, vivant, fini, actif in (("fr", "Vie", "Naissance", "Activité", "Formé en"),
                                                ("en", "Lived", "Born", "Active", "Formed in"),
                                                ("es", "Vida", "Nacimiento", "Actividad", "Formado en")):
            for artiste, libelle, valeur in (("david-bowie", mort, "1947 – 2016"), ("bjork", vivant, "1965"),
                                             ("the-beatles", fini, "1960 – 1970"), ("radiohead", actif, "1991")):
                self.open(f"/artist/{artiste}/?lang={lang}")
                expect(self.page.locator(".infobox tr").nth(3)).to_have_text(libelle + valeur)

    def test_un_bouton_par_langue(self):
        p = self.page
        self.open("/")
        boutons = p.locator("#langsw button")
        self.assertEqual(boutons.evaluate_all("l => l.map(b => [b.dataset.l, b.textContent, b.title])"),
                         [["en", "EN", "English"], ["es", "ES", "Español"], ["fr", "FR", "Français"]])
        expect(p.locator('#langsw button[data-l="fr"]')).to_have_attribute("aria-pressed", "true")

    def test_textes_fixes_ecrits_dans_la_langue_par_defaut(self):
        # la page servie porte déjà les textes anglais (avant le JavaScript), retraduits ensuite si besoin
        html = self.page.request.get(self.base + "/").text()
        self.assertIn('<html lang="en">', html)
        self.assertRegex(html, r'id="reset" data-i18n="filters.reset">Reset filters</button>')
        self.assertIn('placeholder="Search for an artist or subgenre…"', html)
        self.open("/")
        expect(self.page.locator("#reset")).to_have_text("Réinitialiser les filtres")

    def test_pluriels_et_listes_selon_la_langue(self):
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

    def test_lien_wikipedia_dans_la_langue_sinon_en_anglais(self):
        p = self.page
        lien = p.locator(".infobox a[hreflang]")
        self.open("/artist/the-beatles/?lang=fr")
        expect(lien).to_have_attribute("href", "https://fr.wikipedia.org/wiki/The_Beatles")
        expect(lien).to_have_text("The Beatles")
        # première ligne de l'encadré, titré « Informations générales » (le nom est déjà le titre de la page)
        expect(p.locator(".infobox caption")).to_have_text("Informations générales")
        expect(p.locator(".infobox tr").first).to_contain_text("Wikipédia")
        # pas d'article en français : l'article anglais, langue signalée
        self.open("/artist/nadja/?lang=fr")
        expect(lien).to_have_attribute("href", "https://en.wikipedia.org/wiki/Nadja_(band)")
        expect(p.locator(".infobox td:has(a[hreflang]) small")).to_have_text("(anglais)")
        self.choose_lang("en")
        expect(lien).to_have_attribute("href", "https://en.wikipedia.org/wiki/Nadja_(band)")
        expect(p.locator(".infobox td:has(a[hreflang]) small")).to_have_count(0)
        # en anglais, article en français seulement : celui-ci, langue signalée
        self.open("/artist/partyraiser/?lang=en")
        expect(lien).to_have_attribute("href", "https://fr.wikipedia.org/wiki/Wesley_van_Swol")
        expect(p.locator(".infobox td:has(a[hreflang]) small")).to_have_text("(French)")
        # en espagnol : article espagnol, sinon anglais
        self.open("/artist/the-beatles/?lang=es")
        expect(lien).to_have_attribute("href", "https://es.wikipedia.org/wiki/The_Beatles")
        expect(p.locator(".infobox caption")).to_have_text("Información general")
        self.open("/artist/the-bodysnatchers/?lang=es")
        expect(lien).to_have_attribute("href", "https://en.wikipedia.org/wiki/The_Bodysnatchers_(band)")
        expect(p.locator(".infobox td:has(a[hreflang]) small")).to_have_text("(inglés)")
        # dans aucune langue du site : l'article coréen, langue signalée
        self.open("/artist/eoddeonnal/?lang=fr")
        self.assertTrue(lien.get_attribute("href").startswith("https://ko.wikipedia.org/wiki/"))
        expect(lien).to_have_text("어떤날")
        expect(p.locator(".infobox td:has(a[hreflang]) small")).to_have_text("(coréen)")
        # duo sans article commun : celui de chacun
        self.open("/artist/miss-kittin-the-hacker/?lang=fr")
        self.assertEqual(lien.all_text_contents(), ["Miss Kittin", "The Hacker"])
        # sans article : pas de lien
        self.open("/artist/conqueror/?lang=en")
        expect(lien).to_have_count(0)

    def test_langue_du_navigateur_inconnue_langue_par_defaut(self):
        ctx = self.browser.new_context(locale="de-DE")
        self.addCleanup(ctx.close)
        p = ctx.new_page()
        p.goto(self.base + "/")
        p.wait_for_selector("#main .w")
        expect(p.locator("html")).to_have_attribute("lang", "en")
        expect(p.locator("#reset")).to_have_text("Reset filters")


if __name__ == "__main__":
    unittest.main()
