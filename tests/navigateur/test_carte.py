"""Carte du monde (#/map) : pays choisis au clic, cadrage, pays au hasard, liste des pays les plus représentés."""
import re
import unittest

from commun import PageTest, expect


class Carte(PageTest):
    def open_map(self, query="?lang=fr"):
        self.open("/map/" + query)
        self.page.wait_for_selector('.map path[data-c="FR"]')

    def vb_width(self):
        return float(self.page.get_attribute(".map", "viewBox").split()[2])

    def test_clic_ajoute_puis_retire_le_pays(self):
        p, br = self.page, self.page.locator('.map path[data-c="BR"]')
        self.open_map()
        expect(self.h2()).to_have_text("Carte du monde")
        br.click()
        expect(p).to_have_url(re.compile(r"/map/\?lang=fr&country=BR$"))
        expect(br).to_have_class(re.compile(r"\bon\b"))
        expect(p.locator("#main h3").first).to_contain_text("Brésil")
        expect(p.locator("#main [data-rows] li").first).to_be_visible()
        br.click()
        expect(p).to_have_url(re.compile(r"/map/\?lang=fr$"))
        expect(br).not_to_have_class(re.compile(r"\bon\b"))

    def test_pays_du_champ_des_filtres_cadre_la_carte(self):
        p = self.page
        self.open_map()
        monde = self.vb_width()
        p.fill("#fCountry", "andor")
        p.press("#fCountry", "Enter")
        expect(p).to_have_url(re.compile(r"country=AD$"))
        self.assertLess(self.vb_width(), monde / 10)
        expect(p.locator('.map circle[data-c="AD"]')).to_have_class(re.compile(r"\bon\b"))
        p.click('[data-z="0"]')
        self.assertAlmostEqual(self.vb_width(), monde, delta=1)

    def test_pays_les_plus_representes_sur_deux_rangees(self):
        p = self.page
        self.open_map()
        tops = p.evaluate("[...document.querySelectorAll('[data-fit] li')].filter(l => l.offsetParent).map(l => l.offsetTop)")
        self.assertEqual(len(set(tops)), 2)
        expect(p.locator("[data-fit] li").first).to_contain_text("États-Unis")
        p.locator("[data-pick]").first.click()
        expect(p).to_have_url(re.compile(r"country=US$"))

    def test_pays_au_hasard(self):
        p = self.page
        self.open_map("?lang=fr&country=FR,DE")
        p.click("[data-rnd-country]")
        expect(p).to_have_url(re.compile(r"/map/\?lang=fr&country=[A-Z]{2}$"))
        self.assertNotIn(p.url[-2:], ("FR", "DE"))

    def test_bulle_au_survol(self):
        p = self.page
        self.open_map()
        p.locator('.map path[data-c="BR"]').hover()
        expect(p.locator(".map .tip")).to_have_class(re.compile(r"\bshow\b"))
        expect(p.locator(".map .tip")).to_contain_text(re.compile(r"Brésil · \d+ artistes"))

    def test_molette_seule_fait_defiler_la_page(self):
        # régression : la molette zoomait toujours, la page ne défilait plus au-dessus de la carte
        p = self.page
        self.open_map()
        monde, box = self.vb_width(), p.locator(".map").bounding_box()
        p.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        y0 = p.evaluate("scrollY")
        p.mouse.wheel(0, 300)
        p.wait_for_function(f"scrollY > {y0}")
        self.assertAlmostEqual(self.vb_width(), monde, delta=1)
        expect(p.locator(".map-hint")).to_have_class(re.compile(r"\bshow\b"))
        # la page a défilé : souris replacée au centre de la carte (sa position dépend de la longueur de la page)
        box = p.locator(".map").bounding_box()
        p.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        p.keyboard.down("Control")
        p.mouse.wheel(0, -300)
        p.keyboard.up("Control")
        self.assertLess(self.vb_width(), monde)

    def test_zoom_plafonne_a_quatre_clics(self):
        # chaque clic sur + double le zoom, jusqu'à × 16 : le cinquième ne change plus rien
        p = self.page
        self.open_map()
        plus, largeurs = p.locator('.map-z [data-z="2"]'), [self.vb_width()]
        for _ in range(5):
            plus.click()
            largeurs.append(self.vb_width())
        self.assertAlmostEqual(largeurs[0] / largeurs[4], 16, delta=0.25)
        self.assertAlmostEqual(largeurs[5], largeurs[4], delta=0.01)

    def test_bouton_carte_remet_le_monde_entier(self):
        p, plus = self.page, self.page.locator('.map-z [data-z="2"]')
        self.open_map()
        monde = p.get_attribute(".map", "viewBox")
        # depuis la carte même, puis en revenant d'une autre page ; un pays choisi reste choisi, sans être cadré
        for ailleurs in (False, True):
            with self.subTest(ailleurs=ailleurs):
                p.locator('.map path[data-c="BR"]').click()
                plus.click()
                self.assertNotEqual(p.get_attribute(".map", "viewBox"), monde)
                if ailleurs:
                    p.click("#rank")
                    expect(p.locator(".map")).to_have_count(0)
                p.click("#mapbtn")
                expect(p.locator(".map")).to_have_attribute("viewBox", monde)
                expect(p.locator('.map path[data-c="BR"]')).to_have_class(re.compile(r"\bon\b"))
                p.locator('.map path[data-c="BR"]').click()
        # le bouton « précédent » du navigateur, lui, garde la vue
        plus.click()
        vue = p.get_attribute(".map", "viewBox")
        p.click("#rank")
        expect(p.locator(".map")).to_have_count(0)
        p.go_back()
        expect(p.locator(".map")).to_have_attribute("viewBox", vue)

    def test_clic_droit_ne_choisit_pas(self):
        # régression : un clic droit (ou du milieu) sur un pays l'ajoutait au filtre
        p = self.page
        self.open_map()
        for button in ("right", "middle"):
            p.locator('.map path[data-c="BR"]').click(button=button)
            p.wait_for_timeout(200)
            self.assertNotIn("country=", p.url, button)

    def test_pays_au_clavier(self):
        p, br = self.page, self.page.locator('.map path[data-c="BR"]')
        self.open_map()
        expect(br).to_have_attribute("tabindex", "0")
        br.focus()
        expect(p.locator(".map .tip")).to_contain_text("Brésil")
        p.keyboard.press("Enter")
        expect(p).to_have_url(re.compile(r"country=BR$"))
        expect(br).to_be_focused()
        expect(br).to_have_attribute("aria-pressed", "true")
        p.keyboard.press(" ")
        expect(p).to_have_url(re.compile(r"/map/\?lang=fr$"))

    def test_bulle_a_jour_apres_le_clic(self):
        # régression : la bulle gardait son ancien texte jusqu'au mouvement suivant de la souris
        p, br = self.page, self.page.locator('.map path[data-c="BR"]')
        self.open_map()
        br.hover()
        expect(p.locator(".map .tip")).not_to_contain_text("dans le filtre")
        br.click()
        expect(p.locator(".map .tip")).to_contain_text("dans le filtre")


if __name__ == "__main__":
    unittest.main()
