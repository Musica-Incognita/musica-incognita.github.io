"""Filtres : adresse tenue à jour, rechargement, Précédent / Suivant, listes à choix multiples, limites d'affichage."""
import re
import unittest

from commun import PageTest, expect


class Filtres(PageTest):
    def test_composition_dans_l_adresse_et_au_rechargement(self):
        p = self.page
        self.open("/?lang=fr")
        p.click("#foldComp summary")
        p.check('#fComp input[value="f"]')
        expect(self.h2()).to_have_text("Recherche filtrée")
        p.check('#fComp input[value="fx"]')
        # virgules lisibles dans l'adresse (comp=f,fx, pas comp=f%2Cfx)
        expect(p).to_have_url(re.compile(r"/\?lang=fr&comp=f,fx$"))
        # recherche filtrée : pas de bandeau « Filtres actifs », le sous-titre dit déjà les filtres
        expect(p.locator("#main .filt")).to_have_count(0)
        expect(p.locator("#main .ph .sub-t")).to_be_visible()
        p.reload()
        expect(p.locator('#fComp input[value="f"]')).to_be_checked()
        expect(p.locator('#fComp input[value="fx"]')).to_be_checked()
        expect(self.h2()).to_have_text("Recherche filtrée")
        p.click("#reset")
        expect(p).to_have_url(re.compile(r"/\?lang=fr$"))
        expect(p.locator("#main .hero")).to_be_visible()

    def test_lien_effacer_du_bandeau(self):
        self.open("/artist/the-beatles/?lang=fr&comp=m&ranked=1")
        expect(self.page.locator("#fRanked")).to_be_checked()
        self.page.click("#clearf")
        expect(self.page).to_have_url(re.compile(r"/artist/the-beatles/\?lang=fr$"))
        expect(self.page.locator("#main .filt")).to_have_count(0)

    def test_valeurs_inconnues_ignorees(self):
        self.open("/?subgenre=constructor&country=toString&comp=q&decade=abc")
        expect(self.page).to_have_url(re.compile(r"/$"))
        expect(self.page.locator("#main .hero")).to_be_visible()

    def test_filtres_relus_a_chaque_precedent(self):
        p = self.page
        self.open("/?lang=fr&comp=f")
        p.click('#main a[href^="/artist/"]')
        expect(p).to_have_url(re.compile(r"/artist/[^/]+/\?lang=fr&comp=f$"))
        p.click("#foldComp summary")
        p.uncheck('#fComp input[value="f"]')
        expect(p).to_have_url(re.compile(r"/artist/[^/]+/\?lang=fr$"))
        p.go_back()
        expect(p).to_have_url(re.compile(r"/\?lang=fr&comp=f$"))
        expect(p.locator('#fComp input[value="f"]')).to_be_checked()
        expect(self.h2()).to_have_text("Recherche filtrée")

    def test_sections_repliees_par_defaut_avec_le_nombre_de_choix(self):
        p = self.page
        self.open("/?lang=fr&comp=f,fx&subgenre=surf-rock")
        for sec in ("#foldComp", "#foldSubgenre"):
            expect(p.locator(sec)).not_to_have_attribute("open", "")
        expect(p.locator("#fComp")).to_be_hidden()
        expect(p.locator("#reset")).to_be_in_viewport()
        expect(p.locator("#foldComp .fold-n")).to_have_text("2")
        expect(p.locator("#foldSubgenre .fold-n")).to_have_text("1")
        p.click("#foldComp summary")
        expect(p.locator('#fComp input[value="f"]')).to_be_visible()
        p.uncheck('#fComp input[value="f"]')
        expect(p.locator("#foldComp .fold-n")).to_have_text("1")

    def test_reinitialiser_toujours_actif(self):
        p = self.page
        self.open("/?lang=fr")
        expect(p.locator("#reset")).to_be_enabled()
        p.check("#fRanked")
        expect(p.locator("#reset")).to_have_text("Réinitialiser les filtres")
        p.click("#reset")
        expect(p).to_have_url(re.compile(r"/\?lang=fr$"))
        expect(p.locator("#reset")).to_be_enabled()

    def test_famille_cochee_dans_l_arbre(self):
        p = self.page
        self.open("/?lang=fr")
        p.click("#foldSubgenre summary")
        p.check('#tree input[data-fam="rock"]')
        expect(p).to_have_url(re.compile(r"[?&]subgenre=rock-n-roll,surf-rock,british-invasion,"))
        expect(p.locator("#main .ph .sub-t")).to_contain_text("Rock")
        p.uncheck('#tree input[data-fam="rock"]')
        expect(p).to_have_url(re.compile(r"/\?lang=fr$"))

    def test_pays_choisi_au_clavier_puis_retire(self):
        p = self.page
        self.open("/?lang=fr")
        p.fill("#fCountry", "fran")
        expect(p.locator("#msCountry")).to_have_class(re.compile(r"\bopen\b"))
        p.press("#fCountry", "Enter")
        expect(p).to_have_url(re.compile(r"[?&]country=FR$"))
        expect(p.locator("#fCountry")).to_have_value("")
        expect(p.locator("#msCountry .sel")).to_contain_text("France")
        # la liste reste ouverte pour en cocher d'autres (elle recouvre alors les pays choisis) : Échap la ferme
        p.press("#fCountry", "Escape")
        p.click('#msCountry .sel b[data-v="FR"]')
        expect(p).to_have_url(re.compile(r"/\?lang=fr$"))
        expect(p.locator("#msCountry .sel")).to_have_text("")

    def test_entree_sur_la_liste_fermee_ne_coche_rien(self):
        # régression : Entrée sur la liste fermée (Échap) cochait le premier pays trouvé par l'ancienne saisie
        p = self.page
        self.open("/?lang=fr")
        p.fill("#fCountry", "fran")
        p.press("#fCountry", "Escape")
        expect(p.locator("#msCountry")).not_to_have_class(re.compile(r"\bopen\b"))
        p.press("#fCountry", "Enter")
        expect(p.locator("#msCountry")).to_have_class(re.compile(r"\bopen\b"))
        self.assertNotIn("country=", self.path())

    def test_clic_a_l_exterieur_ferme_la_liste(self):
        p = self.page
        self.open("/?lang=fr")
        p.fill("#fDecade", "19")
        expect(p.locator("#msDecade")).to_have_class(re.compile(r"\bopen\b"))
        p.click("#main h2")
        expect(p.locator("#msDecade")).not_to_have_class(re.compile(r"\bopen\b"))
        expect(p.locator("#fDecade")).to_have_value("")
        expect(p.locator("#fDecade")).to_have_attribute("aria-expanded", "false")

    def test_decennie_cochee_a_la_souris(self):
        p = self.page
        self.open("/ranking/?lang=fr")
        p.click("#fDecade")
        p.click('#msDecade .dd label:has(input[data-v="1970"])')
        expect(p).to_have_url(re.compile(r"/ranking/\?lang=fr&decade=1970$"))
        # la liste reste ouverte pour en cocher d'autres
        expect(p.locator("#msDecade")).to_have_class(re.compile(r"\bopen\b"))

    def test_pagination_du_classement(self):
        # une page par centaine, gardée dans l'adresse ; un changement de filtre ramène à la première ;
        # la page n'est pas reportée sur les autres pages du site
        p = self.page
        rows, first = p.locator("#main table.rk tr"), p.locator("#main table.rk tr:nth-child(2) td.r")
        self.open("/ranking/?lang=fr")
        expect(rows).to_have_count(101)
        expect(p.locator(".pager").first.locator("button")).to_have_count(10)
        p.locator(".pager").last.get_by_role("button", name="601-700").click()
        expect(p).to_have_url(re.compile(r"/ranking/\?lang=fr&page=7$"))
        expect(p.locator(".pager").first.locator('[aria-current="page"]')).to_have_text("601-700")
        expect(first).to_contain_text("60")
        p.reload()
        expect(p.locator(".pager").first.locator('[aria-current="page"]')).to_have_text("601-700")
        p.click("#foldComp summary")
        p.check('#fComp input[value="m"]')
        expect(p).to_have_url(re.compile(r"/ranking/\?lang=fr&comp=m$"))
        expect(first).to_contain_text("1")
        p.locator(".pager").first.locator("button").nth(1).click()
        expect(p).to_have_url(re.compile(r"&page=2$"))
        p.locator("#main table.rk td a").first.click()
        expect(p).to_have_url(re.compile(r"/artist/[^?]+/\?lang=fr&comp=m$"))

    def test_remonter_en_haut_du_classement(self):
        # caché en haut de page, visible une fois descendu d'un écran ; ramène en haut, focus sur le titre
        p = self.page
        self.open("/ranking/?lang=fr")
        bouton = p.locator("#toTop")
        expect(bouton).to_be_hidden()
        p.mouse.wheel(0, 3000)
        expect(bouton).to_be_visible()
        expect(bouton).to_have_attribute("aria-label", "Remonter en haut de la page")
        bouton.click()
        p.wait_for_function("scrollY === 0")
        expect(p.locator("#main h2")).to_be_focused()
        expect(bouton).to_be_hidden()

if __name__ == "__main__":
    unittest.main()
