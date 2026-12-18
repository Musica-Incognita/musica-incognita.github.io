"""Bouton « Écouter » : menu des services au premier clic, service mémorisé, réglage du menu « Paramètres »."""
import unittest

from shared import PageTest, expect


class Ecoute(PageTest):
    def setUp(self):
        super().setUp()
        # aucune requête vers les services : leurs pages de recherche sont simulées
        self.ctx.route("https://**/*", lambda r: r.fulfill(body="ok") if "127.0.0.1" not in r.request.url else r.continue_())

    def test_premier_clic_menu_puis_service_memorise(self):
        p = self.page
        self.open("/artist/the-beatles/?lang=fr")
        ls = p.locator(".ls").first
        # pas encore de service : un seul bouton « Écouter », qui ouvre le menu (Tidal en tête)
        expect(ls.locator("a.lsgo")).to_have_count(0)
        expect(ls.locator(".lsm")).to_have_text("Écouter")
        ls.locator(".lsm").click()
        menu = p.locator("#lsmenu")
        expect(menu).to_be_visible()
        expect(ls.locator(".lsm")).to_have_attribute("aria-expanded", "true")
        self.assertEqual(menu.locator("a").all_inner_texts(),
                         ["Tidal", "Spotify", "YouTube Music", "Apple Music", "Amazon Music", "Deezer"])
        expect(menu.locator("a").first).to_have_attribute("href", "https://listen.tidal.com/search?q=The%20Beatles%20Abbey%20Road")
        # choix de Deezer : la recherche s'ouvre, le service est retenu pour tous les albums
        with self.ctx.expect_page() as onglet:
            menu.locator('a[data-s="deezer"]').click()
        onglet.value.close()
        expect(menu).to_be_hidden()
        expect(ls.locator("a.lsgo")).to_have_text("Deezer")
        expect(ls.locator("a.lsgo")).to_have_attribute("href", "https://www.deezer.com/search/The%20Beatles%20Abbey%20Road")
        # aux couleurs du service au survol seulement : violet Deezer, texte blanc
        p.mouse.move(5, 5)
        expect(ls.locator("a.lsgo")).not_to_have_css("background-color", "rgb(162, 56, 255)")
        ls.locator("a.lsgo").hover()
        expect(ls.locator("a.lsgo")).to_have_css("background-color", "rgb(162, 56, 255)")
        expect(ls.locator("a.lsgo")).to_have_css("color", "rgb(238, 238, 238)")
        self.assertEqual(p.locator(".ls a.lsgo").count(), p.locator(".ls").count())
        # pas de menu à côté du lien : on change de service dans le menu « Paramètres »
        expect(p.locator(".ls .lsm")).to_have_count(0)
        self.assertEqual(p.evaluate("localStorage.getItem('mi-listen')"), "deezer")
        # gardé d'une page à l'autre ; le réglage du menu « Paramètres » le montre
        self.open("/subgenre/shoegaze/?lang=fr")
        expect(p.locator(".ls a.lsgo").first).to_have_text("Deezer")
        self.settings()
        expect(p.locator("#listensel")).to_have_value("deezer")
        # « Au choix » : retour au bouton « Écouter »
        p.select_option("#listensel", "")
        expect(p.locator(".ls .lsm").first).to_have_text("Écouter")
        self.assertIsNone(p.evaluate("localStorage.getItem('mi-listen')"))
        p.select_option("#listensel", "tidal")
        expect(p.locator(".ls a.lsgo").first).to_have_text("Tidal")

    def test_menu_suit_l_album_clique(self):
        # menu ouvert sur un album, clic sur « Écouter » d'un autre : une seule ancre, le second bouton
        p = self.page
        self.open("/subgenre/british-invasion/?lang=fr")
        b = p.locator(".ls .lsm")
        b.nth(2).click()
        b.nth(0).click()
        expect(p.locator("#lsmenu")).to_be_visible()
        expect(p.locator(".lsm.anch")).to_have_count(1)
        expect(b.nth(0)).to_have_attribute("aria-expanded", "true")
        expect(b.nth(2)).to_have_attribute("aria-expanded", "false")

    def test_menu_au_clavier_et_fermeture(self):
        p = self.page
        self.open("/artist/the-beatles/?lang=fr")
        b = p.locator(".ls .lsm").first
        b.focus()
        p.keyboard.press("Enter")
        expect(p.locator("#lsmenu a").first).to_be_focused()
        p.keyboard.press("Escape")
        expect(p.locator("#lsmenu")).to_be_hidden()
        expect(b).to_be_focused()
        expect(b).to_have_attribute("aria-expanded", "false")
        # second clic sur le bouton : le menu se ferme
        b.click()
        expect(p.locator("#lsmenu")).to_be_visible()
        b.click()
        expect(p.locator("#lsmenu")).to_be_hidden()
        # clic ailleurs : fermé
        b.click()
        p.mouse.click(5, 600)
        expect(p.locator("#lsmenu")).to_be_hidden()


if __name__ == "__main__":
    unittest.main()
