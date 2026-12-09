"""En-tête et colonne : langue, thème, au hasard, retour à l'accueil, colonne repliable, titres d'onglet."""
import re
import unittest

from commun import PageTest, expect


class Interface(PageTest):
    def test_langue_du_navigateur_puis_changement_sans_rechargement(self):
        p = self.page
        self.open("/a/the-beatles/")
        expect(p.locator("html")).to_have_attribute("lang", "fr")
        expect(p.locator("#rank")).to_contain_text("Classement des albums")
        self.mark()
        p.click('.lsw button[data-l="en"]')
        expect(p.locator("html")).to_have_attribute("lang", "en")
        expect(p.locator("#rank")).to_contain_text("Album ranking")
        expect(p.locator("#main h3").first).to_have_text("Where to start")
        expect(p.locator("#q")).to_have_attribute("placeholder", re.compile("^Search"))
        self.assertTrue(self.same_page())
        # choix mémorisé
        p.reload()
        expect(p.locator("html")).to_have_attribute("lang", "en")

    def test_langue_de_l_adresse_tenue_a_jour(self):
        p = self.page
        self.open("/classements/?lang=fr")
        p.click('.lsw button[data-l="en"]')
        expect(p).to_have_url(re.compile(r"/classements/\?lang=en$"))
        expect(p).to_have_title("Album ranking — Musica Incognita")

    def test_theme_choisi_et_barre_du_navigateur(self):
        # régression : les <meta name="theme-color"> restaient celles du système après un choix au bouton
        p, html = self.page, self.page.locator("html")
        metas = p.locator('meta[name="theme-color"]')
        self.open("/?lang=fr")
        self.assertEqual(metas.evaluate_all("l => l.map(m => m.content)"), ["#ffffff", "#121214"])
        p.click("#theme")
        expect(html).to_have_attribute("data-theme", "dark")
        self.assertEqual(metas.evaluate_all("l => l.map(m => m.content)"), ["#121214", "#121214"])
        expect(p.locator("#theme")).to_have_attribute("aria-label", "Passer en mode jour")
        p.reload()
        expect(html).to_have_attribute("data-theme", "dark")
        p.click("#theme")
        expect(html).to_have_attribute("data-theme", "light")
        self.assertEqual(metas.evaluate_all("l => l.map(m => m.content)"), ["#ffffff", "#ffffff"])

    def test_au_hasard_sans_les_filtres(self):
        p = self.page
        self.open("/?lang=fr&sex=f")
        self.mark()
        p.click("#rnd")
        expect(p).to_have_url(re.compile(r"/a/[^/?]+/\?lang=fr$"))
        expect(p.locator("#main .infobox")).to_be_visible()
        self.assertTrue(self.same_page())

    def test_titre_du_site_ramene_a_l_accueil_sans_filtres(self):
        p = self.page
        self.open("/a/the-beatles/?lang=fr&canon=1")
        p.click("#brand")
        expect(p).to_have_url(re.compile(r"/\?lang=fr$"))
        expect(p.locator("#main .hero")).to_be_visible()
        expect(p).to_have_title("Musica Incognita")

    def test_colonne_repliable_et_memorisee(self):
        p, burger = self.page, self.page.locator("#burger")
        self.open("/?lang=fr")
        expect(burger).to_have_attribute("aria-expanded", "true")
        burger.click()
        expect(p.locator("body")).to_have_class(re.compile(r"\bside-off\b"))
        expect(burger).to_have_attribute("aria-expanded", "false")
        p.reload()
        expect(p.locator("body")).to_have_class(re.compile(r"\bside-off\b"))
        # repliée : la colonne devient un rail étroit qui ne garde que le bouton
        expect(p.locator("#side .side-main")).to_be_hidden()
        self.assertLess(p.locator("#side").bounding_box()["width"], 100)
        burger.click()
        expect(p.locator("body")).not_to_have_class(re.compile(r"\bside-off\b"))
        expect(p.locator("#fCountry")).to_be_visible()

    def test_titres_d_onglet(self):
        for path, title in (("/?lang=fr", "Musica Incognita"), ("/classements/?lang=fr", "Classement des albums — Musica Incognita"),
                            ("/a-propos/?lang=fr", "À propos — Musica Incognita"), ("/api/?lang=en", "API — Musica Incognita"),
                            ("/f/rock/?lang=en", "Rock — Musica Incognita"), ("/?lang=en&sex=n", "Filtered search — Musica Incognita")):
            with self.subTest(path=path):
                self.open(path)
                expect(self.page).to_have_title(title)


class NavigateurEnAnglais(PageTest):
    locale = "en-US"

    def test_anglais_par_defaut(self):
        self.open("/")
        expect(self.page.locator("html")).to_have_attribute("lang", "en")
        expect(self.page.locator("#rank")).to_contain_text("Album ranking")


if __name__ == "__main__":
    unittest.main()
