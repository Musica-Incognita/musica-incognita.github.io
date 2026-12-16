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
        p.fill("#q", "rock")
        self.assertEqual([x[0] for x in groupes()], ["Familles", "Sous-genres", "Artistes"])

    def test_tous_les_resultats(self):
        # régression (3.5.0) : la liste s'arrêtait à 12 lignes, « tri » ne montrait pas « Tri Yann » ; elle défile, et rien n'est tronqué
        p, q = self.page, self.page.locator("#q")
        for largeur in (1400, 390):
            p.set_viewport_size({"width": largeur, "height": 800})
            self.open("/?lang=fr")
            for saisie in ("tri", "rock", "an"):
                with self.subTest(largeur=largeur, saisie=saisie):
                    q.fill(saisie)
                    attendu = self.js(f"[DB.families, DB.subgenres, DB.artists].map(l => l.filter(x => searchKey(x.name).includes('{saisie}')).length).filter(n => n)")
                    expect(p.locator("#sugg a")).to_have_count(sum(attendu))  # au-delà de 100, la suite arrive quand la frappe s'arrête
                    self.assertEqual(self.js("[...document.querySelectorAll('#sugg [role=group]')].map(g => g.querySelectorAll('a').length)"), attendu)
                    self.assertTrue(self.js("(s => s.scrollHeight > s.clientHeight && s.getBoundingClientRect().bottom <= innerHeight)(document.querySelector('#sugg'))"))
            # au clavier : flèche haut depuis le premier résultat, le dernier est choisi et visible
            q.press("ArrowUp")
            self.assertTrue(self.js("""(() => { const b = document.querySelector('#sugg').getBoundingClientRect(), l = [...document.querySelectorAll('#sugg a')].pop(), a = l.getBoundingClientRect();
                return l.classList.contains('on') && a.top >= b.top && a.bottom <= b.bottom; })()"""))
            q.fill("tri")
            p.click('#sugg a[href="/artist/tri-yann/"]')
            expect(self.h2()).to_have_text("Tri Yann")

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
