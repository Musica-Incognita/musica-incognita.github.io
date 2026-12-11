"""Navigation : vraies adresses sans rechargement, historique, anciens liens en #/…, pages introuvables."""
import re
import unittest

from commun import PageTest, expect


class Navigation(PageTest):
    def test_liens_internes_sans_rechargement_et_historique(self):
        p = self.page
        self.open("/?lang=fr")
        self.mark()
        p.click('.portal a[href="/f/rock/"]')
        expect(p).to_have_url(re.compile(r"/f/rock/\?lang=fr$"))
        expect(self.h2()).to_have_text("Rock")
        p.click('#main a[href="/g/british-invasion/"]')
        expect(p).to_have_url(re.compile(r"/g/british-invasion/\?lang=fr$"))
        p.click('#main a[href="/a/the-beatles/"]')
        expect(self.h2()).to_have_text("The Beatles")
        expect(p).to_have_title("The Beatles - Musica Incognita")
        # le focus passe au titre de la nouvelle page (clavier, lecteur d'écran)
        self.assertEqual(self.js("document.activeElement.tagName"), "H2")
        p.go_back()
        expect(p).to_have_url(re.compile(r"/g/british-invasion/\?lang=fr$"))
        expect(self.h2()).to_have_text("British Invasion")
        p.go_back()
        expect(self.h2()).to_have_text("Rock")
        p.go_forward()
        expect(self.h2()).to_have_text("British Invasion")
        self.assertTrue(self.same_page(), "la navigation interne a rechargé la page")

    def test_ctrl_clic_ouvre_un_onglet_sans_changer_de_page(self):
        p = self.page
        self.open("/a/the-beatles/?lang=fr")
        with self.ctx.expect_page() as onglet:
            p.click('#main a[href="/g/british-invasion/"]', modifiers=["Control"])
        onglet.value.wait_for_load_state()
        self.assertIn("/g/british-invasion/", onglet.value.url)
        self.assertRegex(self.path(), r"^/a/the-beatles/")
        expect(self.h2()).to_have_text("The Beatles")

    def test_liens_gris_du_pied_de_page(self):
        p = self.page
        self.open("/?lang=fr")
        nav = p.locator("#main .foot-nav")
        expect(nav.locator("a", has_text="GitHub")).to_have_attribute("href", re.compile(r"^https://github\.com/"))
        nav.get_by_text("À propos").click()
        expect(p).to_have_url(re.compile(r"/about/\?lang=fr$"))
        expect(self.h2()).to_have_text("À propos")

    def test_page_ouverte_directement(self):
        r = self.open("/g/british-invasion/?lang=en")
        self.assertEqual(r.status, 200)
        expect(self.h2()).to_have_text("British Invasion")
        expect(self.page).to_have_title("British Invasion - Musica Incognita")

    def test_ancien_lien_en_diese_converti(self):
        self.open("/?lang=fr#/a/the-beatles")
        expect(self.page).to_have_url(re.compile(r"/a/the-beatles/\?lang=fr$"))
        expect(self.h2()).to_have_text("The Beatles")

    def test_diese_saisi_apres_chargement(self):
        self.open("/?lang=fr")
        self.mark()
        self.js("location.hash = '#/a/goldie'")
        expect(self.page).to_have_url(re.compile(r"/a/goldie/\?lang=fr$"))
        expect(self.h2()).to_have_text("Goldie")
        self.assertTrue(self.same_page())

    def test_ancienne_adresse_renommee(self):
        # identifiant fusionné (ROUTE_ALIASES dans build.py) : adresse remplacée, filtres gardés
        self.open("/a/big-brother-the-holding-company/?lang=fr&sex=fx")
        expect(self.page).to_have_url(re.compile(r"/a/big-brother-and-the-holding-company/\?lang=fr&sex=fx$"))
        expect(self.h2()).to_have_text("Big Brother and the Holding Company")

    def test_anciennes_adresses_en_francais(self):
        # /classements/ et /a-propos/ devenues /ranking/ et /about/ (2026-12) : liens partagés redirigés, filtres gardés
        for old, new, titre in (("/classements/?lang=fr&dec=1970&page=2", r"/ranking/\?lang=fr&dec=1970&page=2$", "Classement des albums"),
                                ("/a-propos/?lang=en", r"/about/\?lang=en$", "About"), ("/?lang=fr#/classements", r"/ranking/\?lang=fr$", None)):
            with self.subTest(old=old):
                r = self.page.goto(self.base + old)
                self.assertEqual(r.status, 200)
                expect(self.page).to_have_url(re.compile(new))
                if titre:
                    expect(self.page).to_have_title(f"{titre} - Musica Incognita")

    def test_ancienne_recherche_filtree(self):
        self.open("/?lang=en&sty=jungle#/r")
        expect(self.page).to_have_url(re.compile(r"/\?lang=en&sty=jungle$"))
        expect(self.h2()).to_have_text("Filtered search")

    def test_identifiant_inconnu_dans_un_ancien_lien(self):
        # y compris les noms de propriétés d'Object (« constructor »…) : ni page vide ni erreur JavaScript
        for route in ("#/a/inconnu", "#/g/inconnu", "#/a/constructor", "#/g/toString", "#/f/__proto__", "#/a/%E0"):
            with self.subTest(route=route):
                self.open("/?lang=fr" + route)
                expect(self.page.locator("#main .empty")).to_contain_text("Page introuvable")
                expect(self.page).to_have_title("Page introuvable - Musica Incognita")

    def test_adresse_inexistante_404(self):
        r = self.page.goto(self.base + "/a/inconnu/")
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
