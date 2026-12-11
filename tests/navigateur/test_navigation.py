"""Navigation : vraies adresses sans rechargement, historique, anciens liens en #/…, pages introuvables."""
import re
import unittest

from commun import PageTest, expect


class Navigation(PageTest):
    def test_liens_internes_sans_rechargement_et_historique(self):
        p = self.page
        self.open("/?lang=fr")
        self.mark()
        p.click('.portal a[href="/family/rock/"]')
        expect(p).to_have_url(re.compile(r"/family/rock/\?lang=fr$"))
        expect(self.h2()).to_have_text("Rock")
        p.click('#main a[href="/subgenre/british-invasion/"]')
        expect(p).to_have_url(re.compile(r"/subgenre/british-invasion/\?lang=fr$"))
        p.click('#main a[href="/artist/the-beatles/"]')
        expect(self.h2()).to_have_text("The Beatles")
        expect(p).to_have_title("The Beatles - Musica Incognita")
        # le focus passe au titre de la nouvelle page (clavier, lecteur d'écran)
        self.assertEqual(self.js("document.activeElement.tagName"), "H2")
        p.go_back()
        expect(p).to_have_url(re.compile(r"/subgenre/british-invasion/\?lang=fr$"))
        expect(self.h2()).to_have_text("British Invasion")
        p.go_back()
        expect(self.h2()).to_have_text("Rock")
        p.go_forward()
        expect(self.h2()).to_have_text("British Invasion")
        self.assertTrue(self.same_page(), "la navigation interne a rechargé la page")

    def test_ctrl_clic_ouvre_un_onglet_sans_changer_de_page(self):
        p = self.page
        self.open("/artist/the-beatles/?lang=fr")
        with self.ctx.expect_page() as onglet:
            p.click('#main a[href="/subgenre/british-invasion/"]', modifiers=["Control"])
        onglet.value.wait_for_load_state()
        self.assertIn("/subgenre/british-invasion/", onglet.value.url)
        self.assertRegex(self.path(), r"^/artist/the-beatles/")
        expect(self.h2()).to_have_text("The Beatles")

    def test_pas_de_pied_de_page_sur_la_fiche_artiste(self):
        self.open("/artist/the-beatles/?lang=fr")
        expect(self.page.locator("#main .art-info")).to_be_visible()
        expect(self.page.locator("#main .foot")).to_have_count(0)
        self.open("/subgenre/british-invasion/?lang=fr")
        expect(self.page.locator("#main .foot")).to_have_count(1)

    def test_liens_gris_du_pied_de_page(self):
        p = self.page
        self.open("/?lang=fr")
        nav = p.locator("#main .foot-nav")
        expect(nav.locator("a", has_text="GitHub")).to_have_attribute("href", re.compile(r"^https://github\.com/"))
        nav.get_by_text("À propos").click()
        expect(p).to_have_url(re.compile(r"/about/\?lang=fr$"))
        expect(self.h2()).to_have_text("À propos")

    def test_page_ouverte_directement(self):
        r = self.open("/subgenre/british-invasion/?lang=en")
        self.assertEqual(r.status, 200)
        expect(self.h2()).to_have_text("British Invasion")
        expect(self.page).to_have_title("British Invasion - Musica Incognita")

    def test_identifiant_inconnu(self):
        # route vers un identifiant absent (navigation interne), y compris les noms de propriétés d'Object
        # (« constructor »…) : ni page vide ni erreur JavaScript
        for route in ("#/artist/inconnu", "#/subgenre/inconnu", "#/artist/constructor", "#/subgenre/toString", "#/family/__proto__", "#/artist/%E0"):
            with self.subTest(route=route):
                self.open("/?lang=fr")
                self.js(f"go('{route}')")
                expect(self.page.locator("#main .empty")).to_contain_text("Page introuvable")
                expect(self.page).to_have_title("Page introuvable - Musica Incognita")

    def test_anciens_liens_plus_pris_en_charge(self):
        # v3 : adresses de la v2 (/a/, /g/, /f/, identifiants français) et plus anciennes en 404 ; un « # » est ignoré
        for old in ("/a/the-beatles/", "/g/jungle/", "/f/rock/", "/subgenre/rock-psychedelique/", "/family/electronique/",
                    "/classements/", "/a-propos/", "/artist/knaan/"):
            with self.subTest(old=old):
                self.assertEqual(self.page.goto(self.base + old).status, 404)
        self.open("/?lang=fr#/a/the-beatles")
        expect(self.page).to_have_url(re.compile(r"/\?lang=fr#/a/the-beatles$"))
        expect(self.h2()).not_to_have_text("The Beatles")

    def test_dossier_sans_page_404(self):
        # /family/, /subgenre/, /artist/ (et les dossiers de l'API) : page 404 du site, comme GitHub Pages, jamais la
        # liste des fichiers que servait le serveur local
        for path in ("/family/", "/subgenre/", "/artist/", "/api/artists/"):
            with self.subTest(path=path):
                self.assertEqual(self.page.goto(self.base + path).status, 404)
                expect(self.page.locator("h2")).to_have_text("Page introuvable")

    def test_adresse_inexistante_404(self):
        r = self.page.goto(self.base + "/artist/inconnu/")
        self.assertEqual(r.status, 404)
        # page 404 dans la langue du navigateur (fr-FR), plus dans les deux langues côte à côte
        expect(self.page).to_have_title(re.compile("^Page introuvable"))
        expect(self.page.locator("h2")).to_have_text("Page introuvable")
        expect(self.page.locator("html")).to_have_attribute("lang", "fr")
        # même pied de page que le site, collé au bas de l'écran (page courte)
        liens = lambda: self.page.locator(".foot-nav a").evaluate_all("l => l.map(a => a.textContent)")
        self.assertEqual(liens(), ["À propos", "Classement des albums", "Carte", "API", "GitHub"])
        # bouton « Retour à l'accueil » : un bouton, jamais souligné comme un lien de paragraphe
        bouton = self.page.locator("a.btn", has_text="accueil")
        self.assertEqual(bouton.evaluate("e => getComputedStyle(e).textDecorationLine"), "none")
        bas = self.page.locator(".foot").evaluate("e => e.getBoundingClientRect().bottom + parseFloat(getComputedStyle(e.parentNode).paddingBottom)")
        self.assertAlmostEqual(bas, self.viewport["height"], delta=1)
        self.page.click('a.btn.solid[href="/"]')
        self.page.wait_for_selector("#main .w")
        self.assertEqual(self.path(), "/")
        expect(self.page.locator("#main .hero")).to_be_visible()
        self.assertEqual(liens(), ["À propos", "Classement des albums", "Carte", "API", "GitHub"])


if __name__ == "__main__":
    unittest.main()
