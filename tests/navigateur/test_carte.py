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
        p.fill("#fCountry", "vatic")
        p.press("#fCountry", "Enter")
        expect(p).to_have_url(re.compile(r"country=VA$"))
        self.assertLess(self.vb_width(), monde / 10)
        expect(p.locator('.map circle[data-c="VA"]')).to_have_class(re.compile(r"\bon\b"))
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


if __name__ == "__main__":
    unittest.main()
