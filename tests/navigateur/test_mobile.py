"""Mobile (400 px) : tiroir des filtres, focus, contenu hors d'atteinte (inert), pastille du nombre de filtres."""
import re
import unittest

from commun import PageTest, expect


class Mobile(PageTest):
    viewport = {"width": 400, "height": 850}

    def inert(self, sel):
        return self.js(f"document.querySelector({sel!r}).inert")

    def test_tiroir_ouvert_puis_ferme_au_clavier(self):
        p, menu = self.page, self.page.locator("#menu")
        self.open("/?lang=fr")
        self.assertTrue(self.inert("#side"), "tiroir fermé : ses champs doivent être hors d'atteinte")
        menu.click()
        expect(p.locator("body")).to_have_class(re.compile(r"\bnav\b"))
        expect(menu).to_have_attribute("aria-expanded", "true")
        expect(p.locator("#close")).to_be_focused()
        self.assertFalse(self.inert("#side"))
        self.assertTrue(self.inert("main"), "tiroir ouvert : le reste de la page doit être hors d'atteinte")
        p.keyboard.press("Escape")
        expect(p.locator("body")).not_to_have_class(re.compile(r"\bnav\b"))
        expect(menu).to_be_focused()
        self.assertTrue(self.inert("#side"))
        self.assertFalse(self.inert("main"))

    def test_page_courte_sans_defilement(self):
        # en-tête sur deux rangées : une page courte tient dans l'écran, pied de page collé en bas (404, recherche courte)
        for path in ("/inexistant/", "/?country=AD&lang=fr"):
            with self.subTest(path=path):
                self.open(path)
                self.assertEqual(self.js("document.documentElement.scrollHeight - innerHeight"), 0)
                bas = self.page.locator("main").evaluate("e => e.getBoundingClientRect().bottom")
                self.assertAlmostEqual(bas, self.js("innerHeight"), delta=1)

    def test_pastille_trop_longue_coupee(self):
        # « Traveling Wilburys (Singer-songwriters pop & rock (80s-2020s)) » : coupée par « … », sans défilement latéral
        p = self.page
        for largeur in (320, 390):
            p.set_viewport_size({"width": largeur, "height": 800})
            for path in ("/artist/bob-dylan/", "/artist/george-harrison/", "/artist/christine-and-the-queens/"):
                with self.subTest(path=path, largeur=largeur):
                    self.open(path + "?lang=fr")
                    plus = p.locator("#simList + button.all")
                    if plus.is_visible():
                        plus.click()
                    self.assertEqual(self.js("document.documentElement.scrollWidth - innerWidth"), 0)
                    self.assertGreater(self.js("[...document.querySelectorAll('#simList li')].filter(e => e.scrollWidth > e.clientWidth).length"), 0)
        self.assertEqual(self.js("getComputedStyle(document.querySelector('#simList li')).textOverflow"), "ellipsis")

    def test_titre_d_un_seul_mot_trop_long(self):
        self.page.set_viewport_size({"width": 320, "height": 800})
        self.open("/artist/seeyouspacecowboy/?lang=fr")
        self.assertEqual(self.js("document.documentElement.scrollWidth - innerWidth"), 0)

    def test_bouton_fermer(self):
        p = self.page
        self.open("/?lang=fr")
        p.click("#menu")
        p.click("#close")
        expect(p.locator("body")).not_to_have_class(re.compile(r"\bnav\b"))
        expect(p.locator("#menu")).to_be_focused()

    def test_pastille_du_nombre_de_filtres(self):
        p = self.page
        self.open("/?lang=fr")
        p.click("#menu")
        p.click("#foldComp summary")
        p.check('#fComp input[value="f"]')
        p.check("#fRanked")
        expect(p.locator("#menu .badge")).to_have_text("2")
        expect(p.locator("#menu")).to_have_attribute("aria-label", "Filtres (2)")

    def test_lien_du_tiroir_ferme_le_tiroir(self):
        p = self.page
        self.open("/?lang=fr")
        p.click("#menu")
        p.click("#foldSubgenre summary")
        p.click('#tree a[href="/family/rock/"]')
        expect(p).to_have_url(re.compile(r"/family/rock/\?lang=fr$"))
        expect(p.locator("body")).not_to_have_class(re.compile(r"\bnav\b"))
        self.assertTrue(self.inert("#side"))


if __name__ == "__main__":
    unittest.main()
