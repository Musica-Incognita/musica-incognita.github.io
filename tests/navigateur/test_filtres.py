"""Filtres : adresse tenue à jour, rechargement, Précédent / Suivant, listes à choix multiples, limites d'affichage."""
import itertools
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

    def test_artistes_replies_par_sous_genre(self):
        # recherche filtrée : pas de numéros ; 5 artistes ou plus dans un sous-genre : 3 affichés, « Afficher plus » montre les
        # autres ; 4 ou moins : tous, sans bouton ; aussi en cartes sur mobile
        p = self.page
        bloc = lambda s: p.locator(f'.fres[data-from="#/subgenre/{s}"]')
        lignes = lambda s: bloc(s).locator("tr:has(td):visible")
        for largeur in (1400, 390):
            p.set_viewport_size({"width": largeur, "height": 900})
            self.open("/?lang=fr&country=FR")
            # au départ, seul le premier sous-genre de chaque famille est déplié, les deux s'il n'y en a que deux
            for fam in p.locator(".ffam").all():
                ouverts = fam.locator(".fres").evaluate_all("l => l.map(e => e.open)")
                self.assertEqual(ouverts, [i == 0 or len(ouverts) < 3 for i in range(len(ouverts))])
            expect(lignes("synthwave")).to_have_count(0)
            expect(bloc("synthwave").locator("summary span")).to_have_text("4 artistes")
            bloc("synthwave").locator("summary span").click()
            expect(bloc("synthwave").locator("tr").nth(1).locator("td").first).to_have_text("Kavinsky")
            expect(lignes("synthwave")).to_have_count(4)
            expect(bloc("synthwave").locator(".all")).to_have_count(0)
            bouton = bloc("gypsy-jazz").locator(".all")
            expect(lignes("gypsy-jazz")).to_have_count(3)
            expect(bouton).to_have_text("Afficher plus (2 artistes)")
            bouton.click()
            expect(lignes("gypsy-jazz")).to_have_count(5)
            expect(bouton).to_have_text("Réduire")
            expect(bouton).to_have_attribute("aria-expanded", "true")
            # les autres sous-genres restent repliés ; au retour d'une fiche, celui-ci est toujours déplié
            expect(lignes("zeuhl-french-prog")).to_have_count(3)
            bloc("gypsy-jazz").locator('a[href^="/artist/hot-club-de-france/"]').click()
            expect(p).to_have_url(re.compile(r"/artist/hot-club-de-france/"))
            p.go_back()
            expect(lignes("gypsy-jazz")).to_have_count(5)
            bouton.click()
            expect(lignes("gypsy-jazz")).to_have_count(3)
            expect(bouton).to_have_text("Afficher plus (2 artistes)")
            expect(bouton).to_be_in_viewport()
            # un changement de filtre remet tout comme au départ
            bouton.click()
            self.js("document.querySelector('#fRanked').click()")
            self.js("document.querySelector('#fRanked').click()")
            expect(lignes("gypsy-jazz")).to_have_count(3)
            expect(lignes("synthwave")).to_have_count(0)
        # le nom d'un sous-genre ouvre sa page
        self.open("/?lang=fr&subgenre=trip-hop")
        bloc("trip-hop").locator("h4 a").click()
        expect(self.h2()).to_have_text("Trip-hop")

    def test_sous_genres_les_plus_representes_d_abord(self):
        # Jamaïque : le reggae d'abord, ses sous-genres du plus au moins représenté, le disco (un seul artiste) à la fin
        p = self.page
        self.open("/?lang=fr&country=JM")
        blocs = p.locator("#main .fres").evaluate_all(
            "l => l.map(e => [e.dataset.fam, e.dataset.from.replace('#/subgenre/', ''), e.querySelectorAll('td.t').length])")
        self.assertEqual([b[1] for b in blocs[:2]] + [blocs[-1][1]], ["roots-reggae", "dancehall", "disco"])
        # familles d'un seul tenant, par nombre d'artistes ; dans chacune, nombres décroissants
        for pays in ("JM", "FR"):
            self.open("/?lang=fr&country=" + pays)
            blocs = p.locator("#main .fres").evaluate_all("l => l.map(e => [e.dataset.fam, e.querySelectorAll('td.t').length])")
            fams = [(f, [n for _, n in g]) for f, g in itertools.groupby(blocs, key=lambda b: b[0])]
            self.assertEqual(len(fams), len({f for f, _ in fams}))
            totaux = [sum(n) for _, n in fams]
            self.assertEqual(totaux, sorted(totaux, reverse=True))
            for f, n in fams:
                self.assertEqual(n, sorted(n, reverse=True), f)

    def test_familles_repliables(self):
        # bandeau de la famille : toute la largeur de la page, nombre d'artistes du filtre ; un clic replie la famille, gardée
        # repliée au retour d'une fiche, dépliée quand un filtre change
        p = self.page
        for largeur in (1400, 390):
            p.set_viewport_size({"width": largeur, "height": 900})
            self.open("/?lang=fr&country=JM")
            reggae = p.locator('.ffam[data-fam="reggae-caribbean"]')
            bandeau, blocs = reggae.locator("> summary"), reggae.locator(".fres")
            expect(bandeau.locator("h3")).to_have_text("Reggae & Caraïbes")
            n = len(set(reggae.locator("td.t a").evaluate_all("l => l.map(a => a.getAttribute('href'))")))
            expect(bandeau.locator("span")).to_have_text(f"{n} artistes")
            bords = self.js("['.ffam summary', '#main'].map(s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.right, r.width]; })")
            self.assertAlmostEqual(bords[0][0], bords[1][0], delta=1)
            self.assertAlmostEqual(bords[0][1], bords[1][1], delta=1)
            bandeau.click()
            expect(blocs.first).to_be_hidden()
            p.click('.fres[data-from="#/subgenre/disco"] td.t a')
            expect(self.h2()).not_to_have_text("Recherche filtrée")
            p.go_back()
            expect(self.h2()).to_have_text("Recherche filtrée")
            expect(blocs.first).to_be_hidden()
            bandeau.press("Enter")
            expect(blocs.first).to_be_visible()
            bandeau.click()
            self.js("document.querySelector('#fRanked').click()")
            expect(blocs.first).to_be_visible()

    def test_memes_colonnes_dans_tous_les_tableaux(self):
        # largeurs de colonnes identiques d'un sous-genre et d'une famille à l'autre, sans rien qui dépasse
        # (YouTube Music : le plus long des noms de service sur le bouton d'écoute)
        for langue, largeur, service in (("fr", 1400, ""), ("es", 1400, "youtube"), ("es", 820, "youtube")):
            self.page.set_viewport_size({"width": largeur, "height": 900})
            self.open(f"/?lang={langue}&comp=f,nb")
            self.js(f"localStorage.setItem('mi-listen', '{service}')")
            self.page.reload()
            largeurs, depasse = self.js("""(() => { document.querySelectorAll('.fres').forEach(d => d.open = true);
              document.querySelectorAll('.fres tr[hidden]').forEach(r => r.hidden = false);
              return [[...new Set([...document.querySelectorAll('.fres table')].map(t => [...t.rows[0].cells].map(c => Math.round(c.getBoundingClientRect().width)).join()))],
                [...document.querySelectorAll('.fres td')].filter(c => c.scrollWidth > c.clientWidth + 1).map(c => c.textContent)]; })()""")
            self.assertEqual(len(largeurs), 1, largeurs[:3])
            self.assertEqual(depasse, [])
        # mobile, en cartes : bouton de copie à côté du bouton d'écoute, pas dessous
        self.page.set_viewport_size({"width": 390, "height": 900})
        hauts = self.js("[...document.querySelector('.fres td.lk .ls').children].map(e => Math.round(e.getBoundingClientRect().top))")
        self.assertAlmostEqual(hauts[0], hauts[1], delta=2)

    def test_afficher_la_suite_ajoute_des_familles(self):
        # bouton centré ; chaque clic ajoute au moins une famille entière, même après une très grande famille
        p = self.page
        self.open("/?lang=fr&comp=m")
        fams, suite = p.locator(".ffam"), p.locator("#resMore")
        b, m = suite.bounding_box(), p.locator("#main").bounding_box()
        self.assertAlmostEqual(b["x"] + b["width"] / 2, m["x"] + m["width"] / 2, delta=2)
        for _ in range(2):
            n = fams.count()
            suite.click()
            self.assertGreater(fams.count(), n)

    def test_artiste_une_seule_fois_par_famille(self):
        # dans une même famille, l'artiste n'est que dans le premier de ses sous-genres affichés ; avec un filtre de styles,
        # seuls les sous-genres cochés comptent
        p = self.page
        blocs = lambda a: p.locator(".fres", has=p.locator(f'td.t a[href^="/artist/{a}/"]')).evaluate_all(
            "l => l.map(e => e.dataset.from.replace('#/subgenre/', ''))")
        for adresse, artiste, attendu in (
                ("country=FR", "mass-hysteria", ["nu-metal-rap-metal"]),
                ("subgenre=nu-metal-rap-metal,industrial-metal", "mass-hysteria", ["nu-metal-rap-metal"]),
                ("subgenre=industrial-metal", "mass-hysteria", ["industrial-metal"]),
                ("country=NO", "ulver", ["black-metal", "trip-hop"]),
                ("country=NO&subgenre=avant-garde-metal,trip-hop", "ulver", ["avant-garde-metal", "trip-hop"])):
            with self.subTest(adresse=adresse, artiste=artiste):
                self.open("/?lang=fr&" + adresse)
                self.assertEqual(blocs(artiste), attendu)
        expect(p.locator("#main .fres")).to_have_count(2)  # aucun bloc pour les sous-genres non cochés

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

    def test_arbre_situe_la_page(self):
        # régression : l'arbre cherchait les adresses d'avant la version 3 ; sous-genre en cours en gras, sa famille dépliée
        p = self.page
        for url, famille, sub in (("/subgenre/jungle/", "drum-bass", "jungle"), ("/family/rock/", "rock", None), ("/ranking/", None, None)):
            with self.subTest(url=url):
                self.open(url + "?lang=fr")
                self.assertEqual(self.js("[...document.querySelectorAll('#tree details[open]')].map(d => d.dataset.f)"), [famille] if famille else [])
                self.assertEqual(self.js("[...document.querySelectorAll('#tree label.cur input')].map(i => i.dataset.sub)"), [sub] if sub else [])

    def test_lien_du_classement_au_debut(self):
        # régression : le lien de l'en-tête rouvrait la dernière page consultée ; Précédent, lui, la rend
        p, page = self.page, self.page.locator('.pager >> nth=0').locator('[aria-current="page"]')
        self.open("/ranking/?lang=fr&page=7")
        expect(page).to_have_text("601-700")
        p.locator("#main table.rk td a").first.click()
        expect(p).to_have_url(re.compile(r"/artist/[^?]+/\?lang=fr$"))
        p.click("#rank")
        expect(p).to_have_url(re.compile(r"/ranking/\?lang=fr$"))
        expect(page).to_have_text("1-100")
        p.go_back()
        p.go_back()
        expect(p).to_have_url(re.compile(r"/ranking/\?lang=fr&page=7$"))
        expect(page).to_have_text("601-700")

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
        p.click('#msCountry .sel button[data-v="FR"]')
        expect(p).to_have_url(re.compile(r"/\?lang=fr$"))
        expect(p.locator("#msCountry .sel")).to_have_text("")

    def test_nom_de_pays_trop_long_coupe(self):
        # pastille jamais plus large que la colonne : « … » à la fin du nom, complet au survol, croix visible et utilisable
        p = self.page
        nom = "Saint-Vincent-et-les-Grenadines"
        self.open("/?lang=fr&country=VC,FR")
        long, court = p.locator("#msCountry .sel > span").first, p.locator("#msCountry .sel > span").last
        expect(long).to_have_attribute("title", nom)
        coupe = "e => e.firstElementChild.scrollWidth > e.firstElementChild.clientWidth"
        self.assertTrue(long.evaluate(coupe))
        self.assertFalse(court.evaluate(coupe))
        bord = lambda e: e.bounding_box()["x"] + e.bounding_box()["width"]
        colonne = bord(p.locator("#fCountry"))
        self.assertLessEqual(bord(long), colonne + 1)
        self.assertLess(bord(long.locator("button")), bord(long))
        long.locator("button").click()
        expect(p).to_have_url(re.compile(r"[?&]country=FR$"))

    def test_filtres_au_clavier_gardent_le_focus(self):
        # la page est redessinée à chaque choix : la case cochée dans l'arbre, puis la pastille suivante, gardent le focus
        p = self.page
        self.open("/?lang=fr&country=FR,JP")
        croix = p.locator("#msCountry .sel button")
        expect(croix.first).to_have_accessible_name("Retirer : France")
        croix.first.focus()
        p.keyboard.press("Enter")
        expect(p).to_have_url(re.compile(r"[?&]country=JP$"))
        expect(croix).to_have_count(1)
        expect(croix).to_be_focused()
        p.click("#foldSubgenre > summary")
        case = p.locator('#tree input[data-fam="rock"]')
        case.focus()
        p.keyboard.press("Space")
        expect(case).to_be_checked()
        expect(case).to_be_focused()

    def test_liste_fermee_quand_le_focus_part(self):
        p = self.page
        self.open("/?lang=fr")
        p.click("#fCountry")
        expect(p.locator("#msCountry")).to_have_class(re.compile(r"\bopen\b"))
        p.focus("#reset")
        expect(p.locator("#msCountry")).not_to_have_class(re.compile(r"\bopen\b"))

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
        expect(p.locator(".pager").first.locator("button:not(.nav)")).to_have_count(10)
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
        p.locator(".pager").first.locator("button:not(.nav)").nth(1).click()
        expect(p).to_have_url(re.compile(r"&page=2$"))
        p.locator("#main table.rk td a").first.click()
        expect(p).to_have_url(re.compile(r"/artist/[^?]+/\?lang=fr&comp=m$"))


if __name__ == "__main__":
    unittest.main()
