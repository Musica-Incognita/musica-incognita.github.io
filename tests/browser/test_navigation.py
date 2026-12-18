"""Navigation : vraies adresses sans rechargement, historique, anciens liens en #/…, pages introuvables."""
import re
import unittest

from shared import PageTest, expect


class Navigation(PageTest):
    def test_precedent_avec_les_parametres_ouverts(self):
        # régression : la page rendue encore inerte par le tiroir ne recevait pas le focus, tombé sur <body>
        p = self.page
        self.open("/ranking/?lang=fr")
        p.click("#brand")
        expect(p.locator(".portal").first).to_be_visible()
        p.click("#settings")
        expect(p.locator("#setclose")).to_be_focused()
        p.go_back()
        expect(p.locator("#main h2").first).to_be_focused()
        expect(p.locator("#setmenu")).not_to_have_class(re.compile(r"\bopen\b"))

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

    def test_fiche_artiste_dans_la_famille_d_ou_l_on_vient(self):
        # Ulver : black metal, avant-garde metal, trip-hop. La fiche garde la couleur et le fil d'Ariane de la page d'origine
        p, main = self.page, self.page.locator("#main")
        metal, fil = "metal", p.locator("#main .crumb a")
        trip = self.js_famille("trip-hop")
        self.assertNotEqual(trip, metal)
        ulver = '#main a[href="/artist/ulver/"]'

        def fiche(fam, sub):
            expect(self.h2()).to_have_text("Ulver")
            expect(main).to_have_attribute("data-fam", fam)
            expect(fil.nth(1)).to_have_attribute("href", f"/family/{fam}/")
            expect(fil.nth(2)).to_have_attribute("href", f"/subgenre/{sub}/")

        # adresse ouverte directement : premier sous-genre
        self.open("/artist/ulver/?lang=fr")
        fiche(metal, "black-metal")
        # depuis un sous-genre, puis rechargement, filtre, Précédent et Suivant
        self.open("/subgenre/trip-hop/?lang=fr")
        self.page.click("#discMore")  # Ulver, 13e, est replié
        p.click(ulver)
        fiche(trip, "trip-hop")
        p.reload()
        fiche(trip, "trip-hop")
        p.go_back()
        expect(self.h2()).to_have_text("Trip-hop")
        p.go_forward()
        fiche(trip, "trip-hop")
        # l'autre sous-genre du metal, même famille que le premier
        self.open("/subgenre/avant-garde-metal/?lang=fr")
        p.click(ulver)
        fiche(metal, "avant-garde-metal")
        # depuis la famille (recherche : Ulver n'est pas forcément parmi les artistes clés)
        self.open(f"/family/{trip}/?lang=fr")
        self.js("go('#/artist/ulver')")
        fiche(trip, "trip-hop")
        # d'une fiche à l'autre : la famille est gardée
        self.open("/subgenre/trip-hop/?lang=fr")
        p.click('#main a[href="/artist/portishead/"]')
        expect(self.h2()).to_have_text("Portishead")
        self.js("go('#/artist/ulver')")
        fiche(trip, "trip-hop")
        # depuis une page sans famille : premier sous-genre
        self.js("go('#/ranking')")
        expect(self.h2()).not_to_have_text("Ulver")
        self.js("go('#/artist/ulver')")
        fiche(metal, "black-metal")
        # recherche filtrée : le sous-genre du bloc où l'on clique
        self.open("/?lang=fr&subgenre=black-metal,trip-hop")
        p.click('.fres[data-from="#/subgenre/trip-hop"] > .all')  # Ulver n'est pas dans les trois premiers
        p.click('.fres[data-from="#/subgenre/trip-hop"] a[href="/artist/ulver/"]')
        fiche(trip, "trip-hop")

    def test_genre_annonce_des_artistes_proches(self):
        # Massive Attack et Ulver sont proches par le trip-hop : c'est le genre annoncé, pas le premier d'Ulver (black metal),
        # et la fiche s'ouvre sous ce genre
        p = self.page
        self.page.set_viewport_size({"width": 1100, "height": 900})  # assez étroit pour que la liste soit repliée
        self.open("/artist/massive-attack/?lang=fr")
        proche = p.locator("#simList li", has=p.locator('a[href="/artist/ulver/"]'))
        expect(proche.locator("small")).to_have_text("Trip-hop")
        p.click("#simList + .all")  # Ulver est après les trois premières lignes
        proche.locator("a").click()
        expect(self.h2()).to_have_text("Ulver")
        expect(p.locator("#main .crumb a").nth(2)).to_have_attribute("href", "/subgenre/trip-hop/")
        # partout : le genre annoncé est celui du fil d'Ariane de la fiche ouverte, et un genre commun s'il y en a un
        faux = self.js("""() => { const l = []; DB.artists.forEach(a => a.subs.forEach(s => a.sim.forEach(([b, w]) => {
          const x = A[b], y = simSub(a, s, x), commun = x.subs.filter(z => a.subs.includes(z));
          if (x.subs.includes(s) ? y !== s : w.includes('s') && !commun.includes(y) && S[y].family !== S[s].family) l.push([a.id, s, b, y]);
        }))); return l; }""")
        self.assertEqual(faux, [])
        # les autres liens d'artistes n'annoncent pas de provenance : celle de la page affichée
        self.open("/family/rock/?lang=fr")
        self.assertEqual(p.locator("#main a[data-from]").count(), 0)

    def test_groupe_et_membres_en_tete_des_proches(self):
        # un groupe mène à ses membres, un membre à son groupe et aux autres membres, avant tous les autres proches
        p = self.page
        noms = lambda: p.locator("#simList li a").evaluate_all("l => l.map(x => x.getAttribute('href').split('/')[2])")
        solos = {"john-lennon", "paul-mccartney", "george-harrison", "ringo-starr"}
        self.open("/artist/the-beatles/?lang=fr")
        self.assertEqual(set(noms()[:4]), solos)
        self.open("/artist/george-harrison/?lang=fr")
        self.assertEqual(set(noms()[:2]), {"the-beatles", "traveling-wilburys"})
        self.assertLessEqual(solos - {"george-harrison"}, set(noms()[2:8]))
        # David Gilmour : Pink Floyd, les autres membres qui ont une fiche, puis d'autres artistes de rock progressif
        self.open("/artist/david-gilmour/?lang=fr")
        self.assertEqual(noms()[0], "pink-floyd")
        self.assertEqual(set(noms()[1:3]), {"roger-waters", "syd-barrett"})
        self.assertGreaterEqual(len(noms()), 8)
        self.open("/artist/george-harrison/?lang=fr")
        expect(p.locator("#simList li", has=p.locator('a[href="/artist/the-beatles/"]'))).to_have_attribute(
            "title", re.compile("Royaume-Uni · groupe et membre$"))
        # John Lennon : ses deux groupes, leurs autres membres, puis Sean Lennon, avant la scène
        self.open("/artist/john-lennon/?lang=fr")
        self.assertEqual(set(noms()[:2]), {"the-beatles", "plastic-ono-band"})
        self.assertEqual(set(noms()[2:6]), solos - {"john-lennon"} | {"yoko-ono"})
        self.assertEqual(noms()[6], "sean-lennon")

    def test_artistes_proches_de_la_scene_d_ou_l_on_vient(self):
        # Ulver : proches du trip-hop en tête depuis le trip-hop, du black metal sinon
        p, genres = self.page, lambda: self.page.locator("#simList li small").all_text_contents()
        self.open("/subgenre/trip-hop/?lang=fr")
        p.click("#discMore")  # Ulver, 13e, est replié
        p.click('#main a[href="/artist/ulver/"]')
        expect(self.h2()).to_have_text("Ulver")
        self.assertEqual([g == "Trip-hop" for g in genres()[:4]], [True, True, True, False])
        self.open("/?lang=fr")  # rouvrir la même adresse vaudrait un rechargement : la provenance serait gardée
        self.open("/artist/ulver/?lang=fr")
        self.assertEqual("Black metal", genres()[0])
        self.assertEqual("Trip-hop", genres()[-1])

    def test_couleur_des_artistes_proches(self):
        # chaque pastille a la couleur de la famille de son artiste (celle de la page où elle mène), pas de la page affichée
        self.page.set_viewport_size({"width": 1280, "height": 900})  # assez étroit pour que la liste soit repliée
        self.open("/artist/ulver/?lang=fr")  # metal : trip-hop et autres familles parmi les proches
        self.page.click("#simList + .all")
        liens = self.js("""[...document.querySelectorAll('#simList li')].map(li => { const a = li.querySelector('a'), f = S[a.dataset.from.split('/').pop()].family,
          d = document.body.appendChild(document.createElement('i')); d.dataset.fam = f; d.style.color = 'var(--fc)'; const s = getComputedStyle(a), c = getComputedStyle(d).color; d.remove();
          return [f, li.dataset.fam, s.color === c, s.fontWeight >= 500]; })""")
        self.assertGreater(len({f for f, *_ in liens}), 1)
        for fam, pose, couleur, gras in liens:
            self.assertEqual((pose, couleur, gras), (fam, True, True))

    def test_album_de_la_scene_d_ou_l_on_vient_en_tete(self):
        # Ulver : la page trip-hop recommande Perdition City, premier album de la fiche quand on en vient ; ordre habituel sinon
        p, albums = self.page, lambda: self.page.locator("ol.al li i").all_text_contents()
        self.open("/artist/ulver/?lang=fr")
        habituel = albums()
        self.assertNotEqual(habituel[0], "Perdition City")
        self.open("/subgenre/trip-hop/?lang=fr")
        p.click("#discMore")  # Ulver, 13e, est replié
        p.click('#main a[href="/artist/ulver/"]')
        expect(self.h2()).to_have_text("Ulver")
        self.assertEqual(albums(), ["Perdition City"] + [x for x in habituel if x != "Perdition City"])

    def test_nouvel_onglet_garde_la_famille(self):
        self.open("/subgenre/trip-hop/?lang=fr")
        self.page.click("#discMore")  # Ulver, 13e, est replié
        with self.ctx.expect_page() as onglet:
            self.page.click('#main a[href="/artist/ulver/"]', modifiers=["Control"])
        expect(onglet.value.locator("#main")).to_have_attribute("data-fam", self.js_famille("trip-hop"))

    def js_famille(self, sub):
        """Famille d'un sous-genre, lue dans la base (page du site ouverte si besoin)."""
        if not self.page.url.startswith("http"):
            self.open("/?lang=fr")
        return self.js(f"S['{sub}'].family")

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
        for route in ("#/artist/inconnu", "#/subgenre/inconnu", "#/artist/constructor", "#/subgenre/toString", "#/family/__proto__", "#/artist/%E0", "#/rankingfoo", "#/ranking/x", "#/aboutxyz"):
            with self.subTest(route=route):
                self.open("/?lang=fr")
                self.js(f"go('{route}')")
                expect(self.h2()).to_have_text("Page introuvable")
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
        p = self.page
        r = self.open("/artist/inconnu/?country=FR")
        self.assertEqual(r.status, 404)
        # page 404 dans la langue du navigateur (fr-FR), sans filtres (ni colonne, ni bandeau « Filtres actifs »)
        expect(p).to_have_title("Page introuvable - Musica Incognita")
        expect(self.h2()).to_have_text("Page introuvable")
        expect(p.locator("html")).to_have_attribute("lang", "fr")
        expect(p.locator("#side")).to_be_hidden()
        expect(p.locator("#main .filt")).to_have_count(0)
        # même pied de page que le site, collé au bas de l'écran (page courte)
        self.assertEqual(p.locator(".foot-nav a").evaluate_all("l => l.map(a => a.textContent)"),
                         ["À propos", "Classement des albums", "Carte", "API", "GitHub"])
        bas = p.locator(".foot").evaluate("e => e.getBoundingClientRect().bottom + parseFloat(getComputedStyle(e.parentNode).paddingBottom)")
        self.assertAlmostEqual(bas, self.viewport["height"], delta=1)
        # bouton « Retour à l'accueil » : un bouton, jamais souligné comme un lien de paragraphe
        bouton = p.locator("a.btn", has_text="accueil")
        self.assertEqual(bouton.evaluate("e => getComputedStyle(e).textDecorationLine"), "none")
        self.open("/inexistant/")
        self.mark()
        bouton.click()
        expect(p.locator("#main .hero")).to_be_visible()
        self.assertEqual(self.path(), "/")
        expect(p.locator("#side")).to_be_visible()  # la colonne des filtres revient, sans rechargement
        self.assertTrue(self.same_page())

    def test_page_404_avec_l_en_tete_complet(self):
        # recherche, artiste au hasard, classement, carte et paramètres, comme sur les autres pages
        p = self.page
        self.open("/a/the-beatles/")
        for bouton in ("#brand", "#q", "#rnd", "#rank", "#mapbtn", "#settings"):
            expect(p.locator("header " + bouton)).to_be_visible()
        self.choose_lang("en")
        expect(self.h2()).to_have_text("Page not found")
        p.fill("#q", "the beatles")
        p.click('#sugg a[href="/artist/the-beatles/"] >> nth=0')
        expect(self.h2()).to_have_text("The Beatles")
        expect(p.locator("#side")).to_be_visible()
        p.go_back()
        expect(self.h2()).to_have_text("Page not found")
        expect(p.locator("#side")).to_be_hidden()
        p.click("#rank")
        expect(p).to_have_url(re.compile(r"/ranking/$"))


if __name__ == "__main__":
    unittest.main()
