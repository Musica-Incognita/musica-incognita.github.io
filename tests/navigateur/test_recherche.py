"""Recherche de l'en-tête : suggestions, clavier, souris, accessibilité (combobox ARIA)."""
import re
import unicodedata
import unittest

from commun import PageTest, expect


class Recherche(PageTest):
    def test_touche_barre_oblique(self):
        self.open("/?lang=fr")
        self.page.keyboard.press("/")
        expect(self.page.locator("#q")).to_be_focused()

    def test_suggestions_au_clavier(self):
        p, q = self.page, self.page.locator("#q")
        self.open("/?lang=fr")
        self.mark()
        q.fill("jungle")
        expect(p.locator("#sugg")).to_have_class(re.compile(r"\bopen\b"))
        expect(q).to_have_attribute("aria-expanded", "true")
        expect(q).to_have_attribute("aria-activedescendant", "sugg-0")
        expect(p.locator("#sugg-0")).to_have_attribute("href", "/subgenre/jungle/")
        q.press("ArrowDown")
        expect(q).to_have_attribute("aria-activedescendant", "sugg-1")
        expect(p.locator("#sugg-1")).to_have_attribute("aria-selected", "true")
        expect(p.locator("#sugg-0")).to_have_attribute("aria-selected", "false")
        q.press("ArrowUp")
        expect(q).to_have_attribute("aria-activedescendant", "sugg-0")
        q.press("Enter")
        expect(p).to_have_url(re.compile(r"/subgenre/jungle/\?lang=fr$"))
        expect(self.h2()).to_have_text("Jungle")
        expect(q).to_have_value("")
        expect(q).to_have_attribute("aria-expanded", "false")
        self.assertTrue(self.same_page())

    def test_suggestion_choisie_a_la_souris(self):
        p = self.page
        self.open("/?lang=fr")
        p.fill("#q", "the beatles")
        p.click('#sugg a[href="/artist/the-beatles/"] >> nth=0')
        expect(self.h2()).to_have_text("The Beatles")
        expect(p.locator("#q")).to_have_value("")
        expect(p.locator("#sugg")).not_to_have_class(re.compile(r"\bopen\b"))

    def test_ponctuation_espaces_et_majuscules_facultatifs(self):
        # « dr dre » trouve « Dr. Dre » : ni la ponctuation, ni les espaces, ni les majuscules, ni les accents ne comptent
        p = self.page
        self.open("/?lang=fr")
        for saisie, href in (("dr dre", "/artist/dr-dre/"), ("DRDRE", "/artist/dr-dre/"), ("ac dc", "/artist/ac-dc/"),
                             ("coeur de pirate", "/artist/cur-de-pirate/"), ("motorhead", "/artist/motorhead/"),
                             ("simon and garfunkel", "/artist/simon-garfunkel/")):
            with self.subTest(saisie=saisie):
                p.fill("#q", saisie)
                expect(p.locator(f'#sugg a[href="{href}"]').first).to_be_visible()

    def test_familles_puis_sous_genres_puis_artistes(self):
        # trois groupes titrés, toujours dans cet ordre ; dans un groupe, les noms qui commencent par la saisie d'abord
        p = self.page
        self.open("/?lang=fr")
        groupes = lambda: self.js("""[...document.querySelectorAll('#sugg [role=group]')].map(g => [g.querySelector('.gt').textContent,
            [...g.querySelectorAll('a')].map(a => a.getAttribute('href').split('/')[1]), [...g.querySelectorAll('a')].map(a => a.firstChild.textContent.trim())])""")
        p.fill("#q", "gar")
        (t1, k1, n1), (t2, k2, n2) = groupes()
        self.assertEqual([t1, t2], ["Sous-genres", "Artistes"])
        self.assertEqual((set(k1), set(k2)), ({"subgenre"}, {"artist"}))
        commence = lambda noms: [unicodedata.normalize("NFD", n).encode("ascii", "ignore").lower().startswith(b"gar") for n in noms]  # accents ignorés
        for noms in (n1, n2):
            self.assertEqual(commence(noms), sorted(commence(noms), reverse=True), noms)
        self.assertEqual(set(commence(n1)), {True, False}, n1)  # « Garage punk » d'abord, puis « UK garage & 2-step »
        # beaucoup de familles et de sous-genres : des places restent aux artistes, 12 lignes en tout
        p.fill("#q", "rock")
        g = groupes()
        self.assertEqual([x[0] for x in g], ["Familles", "Sous-genres", "Artistes"])
        self.assertEqual(sum(len(x[1]) for x in g), 12)
        self.assertGreaterEqual(len(g[2][1]), 5)

    def test_nom_exact_choisi_d_avance(self):
        # « Can » : des sous-genres contiennent « can » et passent devant, mais Entrée ouvre l'artiste
        p, q = self.page, self.page.locator("#q")
        self.open("/?lang=fr")
        q.fill("can")
        expect(p.locator("#sugg a").first).to_have_attribute("href", re.compile("^/(family|subgenre)/"))
        expect(p.locator("#sugg a.on")).to_have_attribute("href", "/artist/can/")
        self.assertTrue(self.js("""(() => { const b = document.querySelector('#sugg').getBoundingClientRect(), a = document.querySelector('#sugg a.on').getBoundingClientRect();
            return a.top >= b.top && a.bottom <= b.bottom; })()"""))
        q.press("Enter")
        expect(self.h2()).to_have_text("Can")

    def test_pas_d_albums(self):
        # un album n'a pas de page : ni titre d'album seul, ni album à côté d'un artiste
        p = self.page
        self.open("/?lang=fr")
        p.fill("#q", "abbey road")
        expect(p.locator("#sugg")).to_contain_text("Aucun résultat")
        p.fill("#q", "portishead")
        expect(p.locator("#sugg a")).to_have_count(1)

    def test_echap_ferme_et_vide(self):
        q = self.page.locator("#q")
        self.open("/?lang=fr")
        q.fill("beatles")
        q.press("Escape")
        expect(q).to_have_value("")
        expect(q).to_have_attribute("aria-expanded", "false")
        expect(self.page.locator("#sugg a")).to_have_count(0)

    def test_clic_a_l_exterieur_ferme_sans_vider(self):
        # régression : la liste restait ouverte (et aria-expanded à true) après un clic ailleurs
        q = self.page.locator("#q")
        self.open("/?lang=fr")
        q.fill("beatles")
        expect(q).to_have_attribute("aria-expanded", "true")
        self.page.click("#main h2")
        expect(q).to_have_attribute("aria-expanded", "false")
        expect(q).not_to_have_attribute("aria-activedescendant", re.compile(".*"))
        expect(q).to_have_value("beatles")
        # liste fermée : ni flèches ni Entrée sur des suggestions périmées
        q.press("Enter")
        self.assertEqual(self.path(), "/?lang=fr")

    def test_aucun_resultat_et_saisie_trop_courte(self):
        p, q = self.page, self.page.locator("#q")
        self.open("/?lang=fr")
        q.fill("zzqxw")
        expect(p.locator("#sugg")).to_contain_text("Aucun résultat")
        expect(q).not_to_have_attribute("aria-activedescendant", re.compile(".*"))
        q.press("Enter")
        self.assertEqual(self.path(), "/?lang=fr")
        q.fill("b")
        expect(p.locator("#sugg")).not_to_have_class(re.compile(r"\bopen\b"))


if __name__ == "__main__":
    unittest.main()
