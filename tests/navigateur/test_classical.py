"""Interface du site classique, servi sous /classical/ comme en ligne."""
import re
import unittest

from commun import PageTest, expect

REQ = "/work/wolfgang-amadeus-mozart-requiem-in-d-minor/"


class Base(PageTest):
    """Pages ouvertes par open(), une fenêtre neuve à chaque fois (taille, langue… au choix)."""
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.base += "/classical"

    def setUp(self):
        pass

    def tearDown(self):
        pass

    def open(self, path="/", width=1300, **kw):
        ctx = self.browser.new_context(viewport={"width": width, "height": 900}, **{"locale": "fr-FR", **kw})
        self.addCleanup(ctx.close)
        p = ctx.new_page()
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        self.addCleanup(lambda: self.assertEqual(errors, []))
        self.status = p.goto(self.base + path).status
        p.wait_for_selector(".foot")
        return p


class App(Base):
    def test_navigation_et_historique(self):
        p = self.open()
        p.click(".portal[data-fam=choral-sacred] h4 a")
        p.click("main a:text('Messes & requiems classiques')")
        p.click(".wl a:text('Requiem en ré mineur')")
        expect(p).to_have_url(self.base + REQ)
        expect(p).to_have_title("Requiem en ré mineur, Wolfgang Amadeus Mozart - Musica Incognita Classique")
        p.click("ol.al a:text('John Eliot Gardiner')")
        expect(p.locator(".ph h2")).to_have_text("John Eliot Gardiner")
        p.go_back()
        expect(p.locator(".ph h2")).to_have_text("Requiem en ré mineur")
        p.reload()
        expect(p.locator("ol.al li")).to_have_count(3)

    def test_chaque_page_de_la_base_s_affiche(self):
        p = self.open()
        n = p.evaluate("""() => { let n = 0; for (const [k, l] of [['family', DB.families], ['repertoire', DB.repertoires], ['work', DB.works], ['composer', DB.composers], ['performer', DB.performers]])
            for (const x of l) { history.replaceState(null, '', toPath(`#/${k}/${x.id}`)); render(); if (/undefined|NaN|\\[object/.test(document.querySelector('#main').innerHTML) || !document.querySelector('.ph h2').textContent) throw Error(k + ' ' + x.id); n++; } return n; }""")
        self.assertGreater(n, 250)

    def test_liens_internes_servis(self):
        for path in ("/", REQ, "/composers/", "/api/"):
            p = self.open(path)
            for u in set(p.eval_on_selector_all("main a[href^='/classical/']", "l => l.map(a => a.href)")):
                self.assertEqual(p.request.get(u).status, 200, u)

    def test_compositrice_vivante_au_feminin(self):
        for lang, elle, il in (("fr", "née en 1942", "né en 1936"), ("es", "nacida en 1942", "nacido en 1936"), ("en", "born in 1942", "born in 1936")):
            p = self.open(f"/composers/?lang={lang}")
            for nom, texte in (("Meredith Monk", elle), ("Steve Reich", il)):
                self.assertIn(texte, p.evaluate("n => [...document.querySelectorAll('.cl li')].find(l => l.textContent.includes(n.split(' ')[1])).textContent", nom))

    def test_precedent_oublie_les_bandeaux_d_un_autre_filtre(self):
        p = self.open("/?era=baroque")
        ouverts = "[...document.querySelectorAll('details[data-band]')].map(d => [d.dataset.band, d.open])"
        avant = p.evaluate(ouverts)
        p.click(".wl .t a >> nth=0")
        p.click("#brand")
        p.fill("#fCountry", "allem")
        p.press("#fCountry", "Enter")
        expect(p).to_have_url(re.compile("country=DE"))
        for _ in range(3):  # accueil, œuvre, recherche « baroque »
            p.go_back()
        expect(p).to_have_url(re.compile(r"/classical/\?era=baroque$"))
        p.wait_for_function("document.querySelector('details[data-band]')")
        self.assertEqual(p.evaluate(ouverts), avant)

    def test_derniere_tuile_vers_l_autre_site(self):
        p = self.open("/?lang=fr")
        racine = self.base.removesuffix("/classical")
        for nom, mots, adresse in (("Musica Incognita", ["sous-genres", "artistes", "albums", "pays"], "/"),
                                   ("Musica Incognita Classique", ["répertoires", "compositeurs", "œuvres", "enregistrements"], "/classical/")):
            t = p.locator(".portal").last
            expect(t.locator("h4 b")).to_have_text(nom)
            chiffres = t.locator(".o-figs > span").evaluate_all("l => l.map(e => [e.querySelector('strong').textContent, e.lastChild.textContent.trim()])")
            self.assertEqual([m for _, m in chiffres], mots)
            # sur une ligne, dans quatre colonnes égales, sans recouvrement ni débordement de la tuile, du téléphone à l'écran large
            for largeur in (320, 360, 390, 1024, 1300, 1400):
                p.set_viewport_size({"width": largeur, "height": 900})
                expect(t.locator(".o-figs")).to_be_visible()
                p.wait_for_timeout(200)
                m = t.evaluate("""e => { const b = e.getBoundingClientRect(), r = [...e.querySelectorAll('.o-figs > span')].map(x => x.getBoundingClientRect()), c = r.map(x => (x.left + x.right) / 2);
                  return { hauts: new Set(r.map(x => Math.round(x.top))).size, pas: c.slice(1).map((x, i) => Math.round(x - c[i])), ecart: Math.min(...r.slice(1).map((x, i) => x.left - r[i].right)), bord: Math.min(r[0].left - b.left, b.right - r[3].right) }; }""")
                with self.subTest(vers=nom, largeur=largeur):
                    self.assertEqual(m["hauts"], 1)
                    self.assertLessEqual(max(m["pas"]) - min(m["pas"]), 1)
                    self.assertGreaterEqual(m["ecart"], 1)
                    self.assertGreaterEqual(m["bord"], 1)
            # bouton rond à droite du titre, dans le bandeau ; il change de couleur au survol de la tuile
            p.mouse.move(0, 0)
            rond, titre = t.locator("i").bounding_box(), t.locator("h4 b").bounding_box()
            self.assertEqual(rond["width"], rond["height"])
            self.assertGreaterEqual(rond["x"], titre["x"] + titre["width"])
            self.assertAlmostEqual(t.bounding_box()["x"] + t.bounding_box()["width"] - rond["x"] - rond["width"], 16, delta=1)
            # au survol : le bouton et tous les textes changent de couleur, et la tuile a un contour fin, sans ombre
            couleurs = lambda: t.evaluate("""e => [getComputedStyle(e.querySelector('i')).backgroundColor,
              ...['h4 b', '.o-figs strong', '.o-figs span'].map(s => getComputedStyle(e.querySelector(s)).color)]""")
            repos = couleurs()
            t.hover(position={"x": 20, "y": 90})
            p.wait_for_timeout(500)
            for avant, apres in zip(repos, couleurs()):
                self.assertNotEqual(avant, apres)
            expect(t).to_have_css("box-shadow", "none")
            expect(t).to_have_css("outline-style", "solid")
            # un gros bouton : un seul lien, vers l'accueil de l'autre site, sur toute la tuile
            self.assertEqual(t.locator("a").evaluate_all("l => l.map(a => a.getAttribute('href'))"), [adresse])
            self.assertEqual(t.evaluate("e => e.offsetHeight - e.querySelector('a').offsetHeight"), 0)
            t.click(position={"x": 5, "y": t.bounding_box()["height"] - 8})
            p.wait_for_url(re.compile(re.escape(racine + adresse) + r"(\?.*)?$"))
            # les mêmes chiffres que sur l'accueil de l'autre site
            self.assertEqual(sorted(p.locator(".figs div b").all_text_contents()), sorted(n for n, _ in chiffres))
            expect(p.locator(".portal").first).to_be_visible()

    def test_contour_de_la_tuile_au_survol_de_son_titre(self):
        # famille (site principal), formation, époque (sans lien) : contour autour de la tuile, et rien quand on survole le reste
        p = self.open("/?lang=fr")
        racine = self.base.removesuffix("/classical")
        for adresse, rangement in (("/", None), ("/classical/", "family"), ("/classical/", "era")):
            with self.subTest(adresse=adresse, rangement=rangement):
                p.goto(racine + adresse + "?lang=fr")
                if rangement:
                    p.click(f"#homeby [data-v={rangement}]")
                t = p.locator(".portal").nth(1)
                t.locator("li").first.hover()
                expect(t).to_have_css("outline-style", "none")
                t.locator("h4 a").hover()
                expect(t).to_have_css("outline-style", "solid")
                self.assertEqual(p.locator(".portal").evaluate_all("l => l.filter(e => getComputedStyle(e).outlineStyle !== 'none').length"), 1)

    def test_lien_vers_l_autre_site_dans_les_parametres(self):
        # de n'importe quelle page, par le même écran de passage
        p = self.open("/composers/?lang=fr")
        racine = self.base.removesuffix("/classical")
        for texte, adresse in (("Musica Incognita", "/"), ("Musica Incognita Classique", "/classical/")):
            p.click("#settings")
            lien = p.locator("#othersite")
            expect(lien).to_have_text(texte)
            # pilule en bas du tiroir, juste au-dessus du filet de la version
            p.wait_for_timeout(400)
            b, pied, tiroir = lien.bounding_box(), p.locator(".setfoot").bounding_box(), p.locator("#setmenu").bounding_box()
            # au survol : couleur du site où il mène
            repos = lien.evaluate("e => getComputedStyle(e).backgroundColor")
            lien.hover()
            expect(lien).not_to_have_css("background-color", repos)
            # nom à gauche, flèche dans un rond à droite, rien ne dépasse
            nom, rond = lien.locator("span").bounding_box(), lien.locator("i").bounding_box()
            self.assertLess(nom["x"] - b["x"], 24)
            self.assertEqual(rond["width"], rond["height"])
            self.assertTrue(nom["x"] + nom["width"] < rond["x"] < b["x"] + b["width"] - rond["width"], (nom, rond, b))
            self.assertTrue(0 < pied["y"] - b["y"] - b["height"] < 30, (b, pied))
            self.assertLess(tiroir["y"] + tiroir["height"] - pied["y"] - pied["height"], 40)
            expect(lien).to_have_attribute("href", adresse)
            lien.click()
            p.wait_for_url(re.compile(re.escape(racine + adresse) + r"(\?.*)?$"))
            expect(p.locator("#pass")).to_be_visible()
            expect(p.locator("#pass")).to_be_hidden()
            expect(p.locator("#setmenu")).to_be_hidden()

    def test_logo_retourne_avant_de_changer_de_site(self):
        # page de l'autre site retenue (204 : on reste sur place) : le logo du site quitté s'est retourné, celui de l'autre est au dos
        racine = self.base.removesuffix("/classical")
        for mouvement, theme in (("no-preference", "light"), ("reduce", "light"), ("no-preference", "dark")):
            for page, adresse, logos in (("/?lang=fr", "/", ["/classical/assets/logo.svg", "/assets/logo.svg"]),
                                         ("/classical/?lang=fr", "/classical/", ["/assets/logo.svg", "/classical/assets/logo.svg"])):
                with self.subTest(mouvement=mouvement, theme=theme, vers=adresse):
                    p = self.open(page, reduced_motion=mouvement) if adresse == "/" else p
                    if adresse != "/":
                        p.unroute_all()
                        p.goto(racine + "/?lang=fr")
                    p.emulate_media(color_scheme=theme, reduced_motion=mouvement)
                    vus = []
                    p.route(lambda u: u == racine + adresse, lambda r: (vus.append(1), r.fulfill(status=204)))
                    # fond de l'écran relevé à chaque image : il part de celui de ce site et finit sur celui de l'autre
                    p.evaluate("""() => { window.fonds = []; const t0 = performance.now(), f = () => { const e = document.querySelector('#pass.to');
                      if (e) { const c = getComputedStyle(e).backgroundColor; if (fonds.at(-1) !== c) fonds.push(c); } if (performance.now() - t0 < 4000) requestAnimationFrame(f); }; f(); }""")
                    p.locator(".portal.other").click(no_wait_after=True)
                    expect(p.locator("#pass .disc.flip img")).to_have_count(2)
                    p.wait_for_timeout(1500)
                    self.assertEqual(vus, [1])
                    self.assertEqual(p.evaluate("[...document.querySelectorAll('#pass img')].map(i => new URL(i.src).pathname)"), logos)
                    self.assertTrue(p.evaluate("[...document.querySelectorAll('#pass img')].every(i => i.naturalWidth > 0)"))
                    fonds = p.evaluate("fonds")  # gris clair et crème, noir et bordeaux foncé
                    couleurs = {"light": {"/": "rgb(238, 238, 238)", "/classical/": "rgb(255, 253, 248)"}, "dark": {"/": "rgb(18, 18, 20)", "/classical/": "rgb(42, 12, 19)"}}[theme]
                    self.assertEqual(fonds[-1], couleurs[adresse])
                    if mouvement == "no-preference":
                        self.assertEqual(fonds[0], couleurs["/classical/" if adresse == "/" else "/"])
                        self.assertGreater(len(fonds), 3, "fond changé d'un coup")
                    # demi-tour complet : l'axe horizontal est inversé
                    self.assertLess(p.evaluate("new DOMMatrix(getComputedStyle(document.querySelector('#pass .disc')).transform).m11"), -.99)

    def test_ecran_de_passage_entre_les_deux_sites(self):
        p = self.open("/?lang=fr")
        expect(p.locator("#pass")).to_be_hidden()  # arrivée directe : pas d'écran
        fin = "new MutationObserver((l, o) => { const e = document.getElementById('pass'); if (e && !e.hidden) { window.vu = e.innerText; o.disconnect(); } }).observe(document, {childList: true, subtree: true, attributes: true})"
        p.add_init_script(fin)
        racine = self.base.removesuffix("/classical")
        for adresse in ("/", "/classical/"):
            p.locator(".portal.other").click()
            p.wait_for_url(re.compile(re.escape(racine + adresse) + r"(\?.*)?$"))
            # la page d'arrivée commence couverte, puis se découvre ; sous le nom, l'étiquette « Classique », qui s'y écrit, ou rien sur le site principal
            p.wait_for_function("window.vu")
            self.assertEqual(p.evaluate("vu.trim().split(/\\n+/)[0]"), "Musica Incognita")
            if adresse == "/classical/":
                expect(p.locator("#pass .pass-lab.on")).to_have_text("Classique")
                expect(p.locator("#pass .pass-lab")).to_have_css("font-family", re.compile("Pinyon"))
            else:
                self.assertEqual(p.evaluate("vu.trim()"), "Musica Incognita")
            expect(p.locator("#pass")).to_be_hidden()
            self.assertIsNone(p.evaluate("sessionStorage.getItem('mi-pass')"))
        p.reload()
        p.wait_for_selector(".portal")
        self.assertFalse(p.evaluate("!!window.vu"))
        p.go_back()  # page quittée retrouvée sans son écran
        expect(p.locator(".portal.other")).to_be_visible()
        expect(p.locator("#pass")).to_be_hidden()

    def test_adresse_inconnue(self):
        for path in ("/work/constructor/", "/constructor/foo/", "/rien/"):
            p = self.open(path)
            self.assertEqual(self.status, 404)
            expect(p.locator(".ph h2")).to_have_text("Page introuvable")
            expect(p.locator("#side")).to_be_hidden()
            p.click(".w .btn")
            expect(p.locator(".portal")).to_have_count(10)
            expect(p.locator("#side")).to_be_visible()

    def test_recherche(self):
        p = self.open()
        for saisie, attendu in (("k626", "Requiem en ré mineur"), ("mozart requiem", "Requiem en ré mineur"), ("dvorak", "Antonín Dvořák"), ("haendel", "George Frideric Handel"), ("kronos", "Kronos Quartet"), ("fazil say", "Fazıl Say"), ("saintsaens", "Camille Saint-Saëns"), ("k 626", "Requiem en ré mineur")):
            p.fill("#q", saisie)
            expect(p.locator("#sugg a.on")).to_contain_text(attendu)
        p.fill("#q", "d. 960")
        p.press("#q", "Enter")
        expect(p.locator(".ph h2")).to_have_text("Sonate pour piano n° 21")
        # groupes toujours dans le même ordre, séparés ; le nom exact est choisi d'avance
        p.fill("#q", "concerto")
        self.assertEqual(p.locator("#sugg .gt").all_text_contents()[:2], ["Formations", "Répertoires"])
        self.assertEqual(p.evaluate("['family', 'repertoire'].map(g => getComputedStyle(document.querySelector(`#sugg .sg-${g} b`)).fontWeight)"), ["800", "600"])
        expect(p.locator("#sugg a.on")).to_have_text("Concerto")
        p.fill("#q", "johann sebastian bach")
        expect(p.locator("#sugg a.on")).to_contain_text("1685-1750")
        p.press("#q", "Escape")
        expect(p.locator("#q")).not_to_be_focused()
        p.fill("#q", "zzzz")
        expect(p.locator("#sugg")).to_have_text("Aucun résultat")

    def test_filtres(self):
        p = self.open()
        p.check("#fWomen")
        noms = p.locator(".wl .d b").all_text_contents()
        self.assertEqual(set(noms), set(p.evaluate("DB.composers.filter(c => c.comp === 'f').map(c => c.name)")))
        p.click("#fEra")
        p.click("#msEra .dd [data-v=romantic]")
        expect(p).to_have_url(re.compile(r"\?era=romantic&women=1$"))
        n = p.locator(".wl li").count()
        self.assertLess(n, len(noms))
        p.locator(".wl a").first.click()  # les filtres suivent d'une page à l'autre
        expect(p.locator(".badge")).to_have_text("2")
        p.go_back()
        expect(p.locator(".wl li")).to_have_count(n)
        expect(p.locator("#fWomen")).to_be_checked()
        p.click("#reset")
        expect(p.locator(".portal")).to_have_count(10)

    def test_filtre_pays(self):
        p = self.open()
        p.click("#fCountry")
        expect(p.locator("#msCountry .dd label")).to_have_count(p.evaluate("new Set(DB.composers.map(c => c.country)).size"))
        p.click("#msCountry .dd label:has-text('France')")
        n = p.locator(".wl li").count()
        p.fill("#fCountry", "tche")  # liste restée ouverte : la saisie réduit, Entrée coche
        p.press("#fCountry", "Enter")
        expect(p).to_have_url(re.compile(r"\?country=FR,CZ$"))
        self.assertGreater(p.locator(".wl li").count(), n)
        expect(p.locator("#msCountry .sel > span")).to_have_count(2)
        p.press("#fCountry", "Escape")
        expect(p.locator("#msCountry .dd")).to_be_hidden()
        p.click("#msCountry .sel button[data-v=CZ]")
        expect(p.locator(".wl li")).to_have_count(n)
        self.assertEqual(p.evaluate("DB.works.filter(w => C[w.composer].country === 'FR').length"), n)
        p.go_back()  # affiner n'a créé qu'une étape
        expect(p.locator(".portal")).to_have_count(10)
        expect(p.locator("#msCountry .sel > span")).to_have_count(0)

    def test_filtre_epoque(self):
        p = self.open()
        p.click("#fEra")
        self.assertEqual(p.locator("#msEra .dd label > span:first-of-type").all_text_contents(), ["Moyen Âge (500-1400)", "Renaissance (1400-1600)", "Baroque (1600-1750)", "Classique (1750-1820)", "Romantique (1800-1910)", "Moderne (1900-1945)", "Contemporain (depuis 1945)"])
        p.click("#msEra .dd [data-v=baroque]")
        p.click("#msEra .dd [data-v=modern]")
        expect(p).to_have_url(re.compile(r"\?era=baroque,modern$"))
        self.assertEqual(p.locator("#msEra .sel > span").all_inner_texts(), ["Baroque\n×", "Moderne\n×"])
        self.assertEqual(p.locator(".wl li").count(), p.evaluate("DB.works.filter(w => ['baroque', 'modern'].includes(S[w.sub].era)).length"))
        p.click("#fCountry")  # une seule liste ouverte à la fois
        expect(p.locator("#msEra .dd")).to_be_hidden()
        p.reload()
        expect(p.locator("#msEra .sel > span")).to_have_count(2)

    def test_bandeau_repliable(self):
        p = self.open()
        b = p.get_by_role("button", name="Masquer la présentation")
        b.click()
        expect(p.locator(".hero h2")).to_be_hidden()
        expect(p.locator(".figs")).to_be_visible()
        expect(p.locator("#herosw [data-v=off]")).to_have_attribute("aria-pressed", "true")
        p.reload()
        p.get_by_role("button", name="Afficher la présentation").click()
        expect(p.locator(".hero h2")).to_be_visible()
        self.assertIsNone(p.evaluate("localStorage.getItem('mi-hero')"))

    def test_colonne_des_parametres(self):
        for width in (1300, 360):
            p = self.open(width=width)
            p.click("#settings")
            expect(p.locator("#setclose")).to_be_focused()
            p.click("#herosw [data-v=off]")
            p.keyboard.press("Escape")
            expect(p.locator("#setmenu")).to_be_hidden()
            expect(p.locator("#settings")).to_be_focused()
            expect(p.locator(".hero h2")).to_be_hidden()
            p.reload()
            expect(p.locator(".hero h2")).to_be_hidden()
            p.click("#settings")
            expect(p.locator("#setver")).to_have_text(re.compile(r"^Version \d+\.\d+\.\d+$"))
            p.click(".setfoot a[href$='/about/']")
            expect(p.locator(".ph h2")).to_have_text("À propos")
            expect(p.locator("#setmenu")).to_be_hidden()
            self.assertFalse(p.evaluate("document.querySelector('header').inert"))

    def test_langues_et_theme(self):
        p = self.open(REQ, locale="en-GB")
        expect(p.locator(".ph h2")).to_have_text("Requiem in D minor")
        expect(p.locator(".lab")).to_have_text("Classical")
        p.click("#settings")
        p.click("#langsw [data-l=es]")
        expect(p.locator(".ph h2")).to_have_text("Réquiem en re menor")
        p.click("#themesw [data-t=dark]")
        p.reload()
        self.assertEqual(p.evaluate("[document.documentElement.lang, document.documentElement.dataset.theme]"), ["es", "dark"])

    def test_ecoute(self):
        p = self.open(REQ)
        p.click("ol.al li:first-child .lsm")
        a = p.locator("#lsmenu a", has_text="Deezer")
        self.assertTrue(a.get_attribute("href").startswith("https://www.deezer.com/search/Mozart%20Requiem"))
        p.evaluate("document.querySelector('#lsmenu a[data-s=deezer]').removeAttribute('href')")
        a.click()
        expect(p.locator("ol.al .ls a").first).to_have_text("Deezer")

    def test_ordre_des_tuiles(self):
        p = self.open()
        noms = "[...document.querySelectorAll('.portal:not(.other) h4 b')].map(h => h.firstChild.textContent.trim())"
        # effectif par défaut : toutes les formations y sont classées
        self.assertEqual(p.evaluate("DB.families.filter(f => !BY_SIZE.includes(f.id)).length"), 0)
        n = p.evaluate(noms)
        self.assertEqual((n[0], n[-1]), ("Opéra", "Instruments seuls"))
        p.click("#homesort")
        expect(p.locator("#homesort")).to_have_text("Par œuvres")
        expect(p.locator("#homesort")).to_have_attribute("title", "Changer l’ordre : Par effectif")
        expect(p.locator("#homesort")).to_be_focused()
        c = p.evaluate("[...document.querySelectorAll('.portal:not(.other) h4 span')].map(e => +e.textContent.match(/(\\d+) œuvres?$/)[1])")
        self.assertEqual(c, sorted(c, reverse=True))
        p.click("#homeby [data-v=era]")
        self.assertEqual(p.evaluate(noms)[0], "Moyen Âge")
        p.click("#homesort")
        self.assertEqual(p.evaluate(noms)[::6], ["Contemporain", "Moyen Âge"])
        h = p.evaluate("[...document.querySelectorAll('.tiles > .col')].map(c => c.offsetHeight)")
        self.assertLess(max(h) / min(h), 1.6, h)  # meilleure découpe possible dans cet ordre, l'autre site en plus
        p.locator(".portal li a").first.click()
        p.go_back()  # rangement et ordre gardés au retour
        self.assertEqual(p.evaluate(noms)[0], "Contemporain")
        p.click("#homeby [data-v=family]")
        expect(p.locator("#homesort")).to_have_text("Par œuvres")

    def test_onglets_de_l_accueil(self):
        for lang in ("fr-FR", "en-GB", "es-ES"):
            for width in (1400, 390, 360):
                p = self.open(locale=lang, width=width)
                boite = "(() => { const r = document.querySelector('.tabs').getBoundingClientRect(); return [r.left, r.width, r.height]; })()"
                avant = p.evaluate(boite)
                for clic in ("#homesort", "#homeby [data-v=era]", "#homesort"):
                    p.click(clic)
                    self.assertEqual(p.evaluate(boite), avant, (lang, width))
                    self.assertTrue(p.evaluate("document.querySelector('#homeby').getBoundingClientRect().right + 6 <= document.querySelector('#homesort').getBoundingClientRect().left"), (lang, width))
                    self.assertEqual(p.evaluate("document.documentElement.scrollWidth - innerWidth"), 0, (lang, width))

    def test_lien_wikipedia(self):
        for lang, url, titre in (("fr-FR", "https://fr.wikipedia.org/wiki/John_Adams_(compositeur)", "John Adams (compositeur)"), ("en-GB", "https://en.wikipedia.org/wiki/John_Adams_(composer)", "John Adams (composer)")):
            p = self.open("/composer/john-adams/", locale=lang)
            a = p.locator(".infobox a[href*='wikipedia.org']")
            expect(a).to_have_attribute("href", url)
            expect(a).to_have_text(titre)
            expect(a).to_have_attribute("target", "_blank")
        p = self.open("/composer/johann-paul-von-westhoff/", locale="es-ES")  # pas d'article en espagnol
        expect(p.locator(".infobox td").first).to_contain_text("(inglés)")
        self.assertEqual(p.evaluate("DB.composers.filter(c => !c.wiki.en).map(c => c.name)"), [])

    def test_tri_des_compositeurs(self):
        p = self.open("/composers/")
        noms = "[...document.querySelectorAll('.cl li:not([hidden]) a')].map(a => a.textContent.trim())"
        epoques = "[...document.querySelectorAll('.w h3')].map(h => h.textContent)"
        self.assertEqual(p.evaluate(noms)[0], "Kassia")
        # le bloc insécable (dernier mot et icône) garde l'aspect du nom
        self.assertTrue(p.evaluate("[...document.querySelectorAll('.cl .nb')].every(n => ['color', 'fontSize', 'fontWeight'].every(k => getComputedStyle(n)[k] === getComputedStyle(n.parentElement)[k]))"))
        e = p.evaluate(epoques)
        p.click("#peoplesort")
        expect(p.locator("#peoplesort")).to_have_text("Plus récents d’abord")
        expect(p.locator("#peoplesort")).to_be_focused()
        self.assertEqual(p.evaluate(epoques), e[::-1])
        n = p.evaluate("[...document.querySelector('.cl').querySelectorAll('li a')].map(a => DB.composers.find(c => c.name === a.textContent.trim()).born)")
        self.assertEqual(n, sorted(n, reverse=True))
        p.locator(".cl a").first.click()
        p.go_back()
        self.assertEqual(p.evaluate(epoques), e[::-1])

    def test_rangement_par_epoque(self):
        p = self.open()
        p.click("#homeby [data-v=era]")
        self.assertEqual(p.locator(".portal .yrs").all_text_contents()[2:4], ["(1600-1750)", "(1750-1820)"])
        expect(p.locator(".portal .yrs").last).to_have_text("(depuis 1945)")
        cols = "[...document.querySelectorAll('.tiles > .col')].map(c => [...c.querySelectorAll('h4 b')].map(h => h.firstChild.textContent.trim()))"
        # 7 époques et la tuile de l'autre site : des colonnes de 3, 3 et 2, jamais une tuile seule, dans l'ordre et de hauteurs proches
        got = p.evaluate(cols)
        self.assertEqual(sum(got, []), ["Moyen Âge", "Renaissance", "Baroque", "Classique", "Romantique", "Moderne", "Contemporain", "Musica Incognita"])
        self.assertEqual(sorted(len(c) for c in got), [2, 3, 3])
        h = p.evaluate("[...document.querySelectorAll('.tiles > .col')].map(c => c.offsetHeight)")
        self.assertLess(max(h) / min(h), 1.4, h)
        expect(p.locator(".portal h4 a > svg")).to_have_count(8)
        p.set_viewport_size({"width": 1000, "height": 900})
        expect(p.locator(".tiles > .col")).to_have_count(2)
        self.assertEqual(sorted(len(c) for c in p.evaluate(cols)), [4, 4])
        p.click("#homeby [data-v=family]")
        expect(p.locator(".portal h4 a > svg")).to_have_count(10)

    def test_filtre_sur_la_page_en_cours(self):
        p = self.open("/repertoire/romantic-piano-trio/")
        total = p.locator(".wl li").count()
        p.check("#fWomen")  # la page reste, sa liste se réduit
        expect(p).to_have_url(re.compile(r"/repertoire/romantic-piano-trio/\?women=1$"))
        self.assertEqual(p.locator(".wl .d b").all_text_contents(), ["Clara Schumann", "Fanny Mendelssohn"])
        expect(p.locator("h3.sec small").first).to_have_text(f"· 2/{total} avec les filtres")
        p.click(".crumb a:text('Musique de chambre')")
        expect(p).to_have_url(re.compile(r"/family/chamber-music/\?women=1$"))
        self.assertLessEqual(set(p.locator(".wl .d b").all_text_contents()), set(p.evaluate("DB.composers.filter(c => c.comp === 'f').map(c => c.name)")))
        p.click("#brand")  # le nom du site réinitialise
        expect(p.locator(".portal")).to_have_count(10)

    def test_afficher_plus(self):
        p = self.open()
        b = p.locator(".portal .all").first
        expect(p.locator(".portal").first.locator("li:visible")).to_have_count(6)
        self.assertRegex(b.text_content(), r"^Afficher plus \(\d+ répertoires\)$")
        b.click()
        expect(b).to_have_text("Réduire")
        n = p.locator(".portal").first.locator("li:visible").count()
        self.assertEqual(n, p.evaluate("F.opera.subs.length"))
        p.locator(".portal").first.locator("li a").last.click()
        p.go_back()  # la liste dépliée le reste au retour
        expect(p.locator(".portal").first.locator("li:visible")).to_have_count(n)
        # jamais « Afficher plus » pour un seul élément
        self.assertFalse(p.evaluate("[...document.querySelectorAll('.all[aria-expanded=false]')].some(b => b.previousElementSibling.querySelectorAll(':scope > [hidden]').length < 2)"))

    def test_colonnes_alignees(self):
        for lang in ("fr-FR", "en-GB", "es-ES"):
            p = self.open("/family/opera/", locale=lang)
            x = p.evaluate("[...document.querySelectorAll('.wl .tag.start')].filter(e => e.offsetParent).map(e => Math.round(e.getBoundingClientRect().left))")
            self.assertEqual(len(set(x)), 1)
            self.assertTrue(p.evaluate("[...document.querySelectorAll('.wl .st')].every(e => e.scrollWidth <= e.clientWidth)"), lang)
            # dernière ligne visible sans trait
            self.assertEqual(p.evaluate("[...new Set([...document.querySelectorAll('.wl')].map(u => getComputedStyle([...u.children].filter(l => !l.hidden).at(-1)).borderBottomWidth))]"), ["0px"])

    def test_date_approximative(self):
        p = self.open("/composer/josquin-des-prez/")
        expect(p.locator(".infobox")).to_contain_text("v. 1450 - 1521")

    def test_entete_comme_le_site_principal(self):
        p = self.open()
        box = p.evaluate("(() => { const r = s => document.querySelector(s).getBoundingClientRect(); const b = r('#brand'); return [r('header').height, r('#q').height, r('#rnd').height, (b.left + b.right) / 2, r('#q').left]; })()")
        self.assertEqual(box[:3], [85, 44, 44])
        self.assertAlmostEqual(box[3], 140, delta=1.5)  # logo et nom centrés sur la colonne des filtres
        self.assertEqual(box[4], 292)
        p.set_viewport_size({"width": 1240, "height": 900})  # écran moyen : tous les boutons perdent leur texte
        self.assertEqual(p.evaluate("[...document.querySelectorAll('header > .btn')].filter(b => b.offsetWidth).map(b => b.offsetWidth)"), [44] * 4)
        p.keyboard.press("/")
        expect(p.locator("#q")).to_be_focused()
        expect(p.locator(".searchwrap kbd")).to_be_hidden()

    def test_colonne_des_filtres_repliable(self):
        p = self.open()
        p.click("#burger")
        expect(p.locator(".side-main")).to_be_hidden()
        p.wait_for_function("document.querySelector('#side').offsetWidth === 64")
        p.reload()
        expect(p.locator("#burger")).to_have_attribute("aria-expanded", "false")
        p.get_by_role("button", name="Afficher les filtres").click()
        expect(p.locator("#reset")).to_be_visible()

    def test_pied_de_page(self):
        for width in (1300, 360):
            p = self.open("/rien/", width=width)  # page courte
            expect(p.locator(".foot > div")).to_have_text("Made with ♥ and Claude Code")
            self.assertEqual(p.locator(".foot-nav a").all_text_contents(), ["À propos", "Compositeurs", "Carte", "API", "GitHub"])
            self.assertEqual(p.locator(".foot-nav a").nth(4).get_attribute("href"), "https://github.com/Musica-Incognita/musica-incognita.github.io")
            self.assertEqual(p.evaluate("new Set([...document.querySelectorAll('.foot-nav a')].map(a => a.offsetTop)).size"), 1)
            self.assertEqual(p.evaluate("Math.round(document.querySelector('.foot').getBoundingClientRect().bottom + parseFloat(getComputedStyle(document.querySelector('main')).paddingBottom))"), 900)  # en bas d'une page courte, à la marge près
            self.assertEqual(p.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)

    def test_filtres_actifs_et_recherche_groupee(self):
        p = self.open(REQ + "?era=classical")
        expect(p.locator(".pg > .filt")).to_contain_text("Filtres actifs - Classique")
        p.click("#clearf")
        expect(p.locator(".filt")).to_have_count(0)
        expect(p).to_have_url(self.base + REQ)
        p = self.open("/?country=FR")
        expect(p.locator(".filt")).to_have_count(0)
        expect(p.locator(".ph .sub-t")).to_contain_text("France - ")
        n = [int(t.split()[0]) for t in p.locator(".ffam > summary > span").all_text_contents()]
        self.assertEqual(n, sorted(n, reverse=True))
        self.assertEqual(sum(n), p.evaluate("DB.works.filter(w => C[w.composer].country === 'FR').length"))
        second = p.locator(".ffam").first.locator(".fres").nth(1)
        expect(second.locator(".wl")).to_be_hidden()
        second.locator("summary > span").click()
        second.locator(".wl a").first.click()
        p.go_back()
        expect(p.locator(".ffam").first.locator(".fres").nth(1).locator(".wl")).to_be_visible()

    def test_remonter_en_haut(self):
        for width in (1300, 390):
            p = self.open(width=width)
            expect(p.locator("#toTop")).to_be_hidden()
            p.evaluate("scrollTo(0, 1500)")
            p.click("#toTop")
            p.wait_for_function("scrollY === 0")
            expect(p.locator("#toTop")).to_be_hidden()

    def test_copier(self):
        p = self.open(REQ)
        p.context.grant_permissions(["clipboard-read", "clipboard-write"])
        expect(p.locator("ol.al [data-copy]").first).to_have_attribute("title", re.compile("compositeur œuvre interprète"))
        p.locator("ol.al [data-copy]").first.click()
        expect(p.locator("ol.al [data-copy]").first).to_have_attribute("title", "Copié")
        self.assertEqual(p.evaluate("navigator.clipboard.readText()"), "Mozart Requiem in d minor John Eliot Gardiner")

    def test_menu_ecouter_comme_le_site_principal(self):
        p = self.open(REQ)
        b, menu = p.locator("ol.al .lsm").first, p.locator("#lsmenu")
        b.click()
        expect(b).to_have_attribute("aria-expanded", "true")
        b.click()  # second clic : fermé, pas rouvert
        expect(menu).to_be_hidden()
        expect(b).to_have_attribute("aria-expanded", "false")
        b.focus()
        p.keyboard.press("Enter")
        expect(p.locator("#lsmenu a").first).to_be_focused()
        p.keyboard.press("Escape")
        expect(menu).to_be_hidden()
        expect(b).to_be_focused()

    def test_ecouter_dans_les_listes(self):
        for width in (1400, 390):
            p = self.open("/family/opera/", width=width)
            self.assertEqual(p.locator(".wl .lsm").count(), p.locator(".wl li").count())
            expect(p.locator(".wl .lsm").first).to_have_accessible_name("Écouter")
            p.locator(".wl .lsm").first.click()  # ouvre le menu, pas la page de l'œuvre
            expect(p.locator("#lsmenu")).to_be_visible()
            p.locator("#lsmenu a").first.focus()
            p.keyboard.press("Escape")
            p.locator(".wl li").first.click(position={"x": 60, "y": 40})  # le reste de la ligne mène à l'œuvre
            expect(p).to_have_url(re.compile("/work/"))

    def test_arbre_des_repertoires(self):
        p = self.open("/repertoire/romantic-piano-trio/")
        expect(p.locator("#foldRepertoire")).not_to_have_attribute("open", "")  # sections repliées au départ
        p.click("#foldRepertoire > summary")
        expect(p.locator("#tree details[open]")).to_have_count(1)
        expect(p.locator("#tree .cur")).to_contain_text("Trio avec piano romantique")
        p = self.open()
        p.click("#foldRepertoire > summary")
        p.click("#tree [data-fam=opera]")
        expect(p).to_have_url(re.compile(r"\?repertoire=[a-z0-9,-]+$"))
        expect(p.locator(".ph .sub-t")).to_contain_text("Opéra - ")
        expect(p.locator(".ffam")).to_have_count(1)
        expect(p.locator("#tree [data-fam=opera]")).to_be_focused()
        n = p.evaluate("F.opera.subs.length")
        expect(p.locator("#foldRepertoire .fold-n")).to_have_text(str(n))
        p.locator("#tree details[data-f=opera] > summary > span").click()
        p.locator("#tree details[data-f=opera] [data-sub]").first.click()
        self.assertTrue(p.evaluate("document.querySelector('#tree [data-fam=opera]').indeterminate"))
        p.reload()
        expect(p.locator("#foldRepertoire .fold-n")).to_have_text(str(n - 1))
        expect(p.locator("#reset")).to_be_enabled()

    def test_pastilles_sur_trois_lignes(self):
        for width in (1400, 390):
            p = self.open("/composer/clara-schumann/", width=width)
            rows = "new Set([...document.querySelectorAll('ul.inl li')].filter(l => !l.hidden).map(l => l.offsetTop)).size"
            self.assertLessEqual(p.evaluate(rows), 3)
            if p.locator("ul.inl + .all").count():
                self.assertGreater(p.evaluate("document.querySelectorAll('ul.inl [hidden]').length"), 1)
                p.click("ul.inl + .all")
                self.assertEqual(p.evaluate("document.querySelectorAll('ul.inl [hidden]').length"), 0)

    def test_carte_du_monde(self):
        p = self.open()
        p.click("#mapbtn")
        expect(p).to_have_url(self.base + "/map/")
        expect(p.locator("#mapbtn")).to_have_attribute("aria-current", "page")
        p.wait_for_selector(".map [data-c=FR]")
        self.assertEqual(p.evaluate("[...document.querySelectorAll('.map .l6')].map(e => e.dataset.c).sort()"), ["DE", "FR", "IT", "US"])  # dernier niveau : 20 et plus
        p.locator(".map [data-c=FR]").focus()
        expect(p.locator(".map .tip")).to_contain_text("France · 57 compositeurs")
        p.keyboard.press("Enter")
        expect(p).to_have_url(re.compile(r"/map/\?country=FR$"))
        expect(p.locator("#msCountry .sel > span")).to_have_count(1)
        expect(p.locator(".w h3").first).to_contain_text("France")
        p.keyboard.press("Enter")
        expect(p.locator("#msCountry .sel > span")).to_have_count(0)
        p.click("[data-pick=IT]")
        expect(p.locator(".map .on")).to_have_count(1)
        p.click("[data-rnd-country]")
        self.assertNotIn("country=IT", p.url)

    def test_precedent_rend_le_focus_au_titre(self):
        p = self.open()
        p.click(".portal h4 a")
        expect(p.locator(".ph h2")).to_be_focused()
        p.click("p.lead a")
        p.go_back()
        expect(p.locator(".ph h2")).to_be_focused()

    def test_theme_et_barre_du_navigateur(self):
        p = self.open()
        c = "[...document.querySelectorAll('meta[name=theme-color]')].map(m => m.content)"
        clair, sombre = p.evaluate(c)
        p.click("#settings")
        p.click("#themesw [data-t=dark]")
        self.assertEqual(p.evaluate(c), [sombre, sombre])
        p.click("#themesw [data-t=auto]")
        self.assertEqual(p.evaluate(c), [clair, sombre])

    def test_page_api(self):
        p = self.open("/api/")
        self.assertEqual(self.status, 200)
        for u in p.eval_on_selector_all(".wt a", "l => l.map(a => a.href)"):
            self.assertIn("id" if "index" not in u else "version", p.request.get(u).json(), u)
        p.click(".wt a")  # un fichier JSON s'ouvre, sans passer par l'application
        expect(p).to_have_url(self.base + "/api/index.json")

    def test_mobile_bandeaux_colles(self):
        p = self.open("/repertoire/romantic-piano-trio/", width=390)
        self.assertLess(*p.evaluate("['.pg-info', '.wl'].map(s => document.querySelector(s).getBoundingClientRect().top)"))  # informations au-dessus des œuvres
        p.evaluate("scrollTo(0, 600)")
        self.assertEqual(*p.evaluate("[document.querySelector('header').getBoundingClientRect().bottom, document.querySelector('.ph').getBoundingClientRect().top]"))
        p = self.open("/", width=390)
        p.evaluate("scrollTo(0, 900)")
        expect(p.locator("#heroTgl")).to_have_attribute("aria-expanded", "false")
        self.assertEqual(*p.evaluate("[document.querySelector('header').getBoundingClientRect().bottom, document.querySelector('.figs').getBoundingClientRect().top]"))
        p.click("#heroTgl")
        p.wait_for_function("scrollY === 0")
        expect(p.locator("#heroTgl")).to_have_attribute("aria-expanded", "true")
        self.assertIsNone(p.evaluate("localStorage.getItem('mi-hero')"))
        p.focus("#q")  # recherche : elle prend la place du nom
        p.wait_for_function("document.querySelector('.searchwrap').offsetWidth > 300")

    def test_tiroirs_mobiles_toute_la_hauteur(self):
        p = self.open("/", width=400)
        haut = lambda s: p.evaluate("s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.top, r.bottom - innerHeight]; }", s)
        for bouton, tiroir, fermer in (("#menu", "#side", "#close"), ("#settings", "#setmenu", "#setclose")):
            p.click(bouton)
            expect(p.locator(tiroir)).to_be_visible()
            self.assertEqual(haut(tiroir), [0, 0], tiroir)
            p.click(fermer)
            expect(p.locator(tiroir)).to_be_hidden()
        p.click("#menu")  # « Réinitialiser » : en bas de l'écran, même si les filtres n'occupent pas toute la hauteur
        self.assertEqual(haut(".side-foot")[1], 0)

    def test_mobile(self):
        p = self.open("/", width=360)
        self.assertEqual(p.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)
        p.click("#menu")
        p.check("#fStart")
        p.click("#close")
        expect(p.locator("#side")).to_be_hidden()
        expect(p.locator(".badge")).to_have_text("1")
        self.assertGreater(p.locator(".wl li").count(), 6)


if __name__ == "__main__":
    unittest.main()
