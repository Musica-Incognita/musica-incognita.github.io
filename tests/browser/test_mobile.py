"""Mobile (400 px) : tiroir des filtres, focus, contenu hors d'atteinte (inert), pastille du nombre de filtres."""
import re
import unittest

from shared import PageTest, expect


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

    def test_tiroir_ferme_sans_ombre(self):
        # tiroir des filtres fermé : rien ne dépasse au bord gauche, même pas son ombre ; visible dès l'ouverture
        side = self.page.locator("#side")
        self.open("/?lang=fr")
        expect(side).to_be_hidden()
        self.page.click("#menu")
        expect(side).to_be_visible()
        self.page.click("#close")
        expect(side).to_be_hidden()

    def test_fil_d_ariane_masque(self):
        # famille, sous-genre, artiste : pas de fil d'Ariane sur mobile ; gardé ailleurs et sur ordinateur
        for u, masque in (("/family/rock/", True), ("/subgenre/british-invasion/", True), ("/artist/the-beatles/", True), ("/ranking/", False), ("/about/", False)):
            with self.subTest(page=u):
                self.page.set_viewport_size({"width": 390, "height": 800})
                self.open(u + "?lang=fr")
                expect(self.page.locator("#main .crumb")).to_be_visible(visible=not masque)
                self.page.set_viewport_size({"width": 1280, "height": 800})
                expect(self.page.locator("#main .crumb")).to_be_visible()

    def test_parametres_en_tiroir(self):
        # tous les écrans : tiroir venu de la droite ; le reste de la page hors d'atteinte ; fermé par Fermer, Échap, le voile ou « À propos »
        p, menu, btn, fermer = self.page, self.page.locator("#setmenu"), self.page.locator("#settings"), self.page.locator("#setclose")
        for w in (1600, 801, 800, 390, 320):
            with self.subTest(largeur=w):
                p.set_viewport_size({"width": w, "height": 700})
                self.open("/ranking/?lang=fr")
                expect(menu).to_be_hidden()
                self.assertEqual(self.js("document.documentElement.scrollWidth - innerWidth"), 0)
                btn.click()
                expect(menu).to_be_visible()
                expect(fermer).to_be_focused()
                p.wait_for_timeout(350)
                self.assertEqual(self.js("(() => { const r = document.querySelector('#setmenu').getBoundingClientRect(); return [r.top, innerWidth - r.right, innerHeight - r.bottom, r.width]; })()"), [0, 0, 0, 280])  # large comme la colonne des filtres
                self.assertEqual([self.inert("header"), self.inert(".layout")], [True] * 2)
                self.assertFalse(self.inert("#setmenu"))
                fermer.click()
                expect(menu).to_be_hidden()
                expect(btn).to_be_focused()
                self.assertEqual([self.inert("header"), self.inert(".layout"), self.inert("main")], [False] * 3)
                self.assertEqual(self.inert("#side"), w <= 800)  # tiroir des filtres fermé
        btn.click()
        self.choose_lang("en", fermer=False)  # un choix ne le ferme pas
        expect(menu).to_be_visible()
        self.assertTrue(self.inert(".layout"))
        p.keyboard.press("Escape")
        expect(menu).to_be_hidden()
        expect(btn).to_be_focused()
        btn.click()
        p.mouse.click(10, 400)  # le voile
        expect(menu).to_be_hidden()
        self.assertFalse(self.inert(".layout"))
        btn.click()
        p.click("#setmenu a[href='/about/']")
        expect(p).to_have_url(re.compile(r"/about/"))
        expect(menu).to_be_hidden()
        self.assertFalse(self.inert(".layout"))
        # le tiroir des filtres marche toujours ; un changement de mise en page ferme celui des paramètres
        p.click("#menu")
        p.click("#foldComp summary")
        self.assertTrue(self.inert("main"))
        p.keyboard.press("Escape")
        btn.click()
        p.set_viewport_size({"width": 1280, "height": 700})
        expect(menu).to_be_hidden()
        self.assertFalse(self.inert(".layout"))

    def test_page_courte_sans_defilement(self):
        # en-tête sur deux rangées : une page courte tient dans l'écran, pied de page collé en bas (404, recherche courte)
        for path in ("/inexistant/", "/?country=AD&lang=fr"):
            with self.subTest(path=path):
                self.open(path)
                self.assertEqual(self.js("document.documentElement.scrollHeight - innerHeight"), 0)
                bas = self.page.locator("main").evaluate("e => e.getBoundingClientRect().bottom")
                self.assertAlmostEqual(bas, self.js("innerHeight"), delta=1)

    def test_pastille_trop_longue_coupee(self):
        # « Traveling Wilburys », « Singer-songwriters pop & rock (80s-2020s) » : jamais de défilement latéral ; un nom ou un
        # genre plus long que l'écran est coupé par « … »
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
                    for sel in ("a", "small"):
                        self.js(f"document.querySelector('#simList li {sel}').textContent = 'Très long '.repeat(12)")
                        p.set_viewport_size({"width": largeur + 1, "height": 800})  # la liste se mesure de nouveau
                        p.wait_for_timeout(100)
                        self.assertEqual(self.js("document.documentElement.scrollWidth - innerWidth"), 0)
                        p.set_viewport_size({"width": largeur, "height": 800})
        self.assertEqual(self.js("['li', 'small'].map(s => getComputedStyle(document.querySelector('#simList ' + s)).textOverflow)"), ["ellipsis"] * 2)

    def test_repli_recalcule_a_l_arrivee_des_polices(self):
        # polices en retard : pastilles d'abord mesurées avec une autre police ; le repli doit être refait avec la bonne
        p = self.page
        p.route("**/*.woff2", lambda r: (p.wait_for_timeout(400), r.continue_()))
        visibles = "[...document.querySelectorAll('#simList li')].filter(e => !e.hidden).length"
        for largeur in (375, 390, 430):
            with self.subTest(largeur=largeur):
                p.set_viewport_size({"width": largeur, "height": 844})
                self.open("/artist/bob-dylan/?lang=fr")
                self.js("document.fonts.ready.then(() => new Promise(r => setTimeout(r, 100)))")
                avant = self.js(visibles)
                p.set_viewport_size({"width": largeur + 200, "height": 844})  # aller-retour : repli recalculé, polices chargées
                p.wait_for_timeout(100)
                p.set_viewport_size({"width": largeur, "height": 844})
                p.wait_for_timeout(100)
                self.assertEqual(avant, self.js(visibles))

    def test_nom_centre_dans_le_bandeau(self):
        # sans groupe ni membre : même marge au-dessus et au-dessous du nom (une ou deux lignes) ; même bandeau qu'avec un groupe
        mesure = """(() => { const r = e => e.getBoundingClientRect(), b = document.querySelector('#main .ph'), h = r(b.querySelector('h2')), s = getComputedStyle(b);
          const haut = r(b).top + parseFloat(s.borderTopWidth), bas = r(b).bottom - parseFloat(s.borderBottomWidth); return [h.top - haut, bas - h.bottom, bas - haut]; })()"""
        self.open("/artist/bob-dylan/?lang=fr")  # « Groupe : Traveling Wilburys »
        avec_groupe = self.js(mesure)[2]
        for a, une_ligne in (("bjork", True), ("christine-and-the-queens", False)):
            with self.subTest(artiste=a):
                self.open(f"/artist/{a}/?lang=fr")
                dessus, dessous, hauteur = self.js(mesure)
                self.assertAlmostEqual(dessus, dessous, delta=.5)
                if une_ligne:
                    self.assertAlmostEqual(hauteur, avec_groupe, delta=.5)

    def test_bandeaux_colles(self):
        # artiste, sous-genre, famille, recherche filtrée, « À propos », API : le bandeau reste sous l'en-tête, sans bouger d'un pixel ; accueil : seuls les
        # chiffres restent, déplié comme replié ; rien ne passe par-dessus ; téléphone couché : rien ne reste collé
        bords = """(s => { const r = e => document.querySelector(e).getBoundingClientRect(); return [r(s).top, r(s).bottom, r('header').bottom]; })"""
        mouvement = """(s => { const e = document.querySelector(s), y = []; for (let i = 0; i <= 60; i += 1.5) { scrollTo(0, i); y.push(e.getBoundingClientRect().top); }
          scrollTo(0, 0); return Math.max(...y) - Math.min(...y); })"""
        for w, h, colle in ((390, 660, True), (320, 560, True), (700, 390, False)):
            self.page.set_viewport_size({"width": w, "height": h})
            for u in ("/artist/the-beatles/?", "/artist/bjork/?", "/subgenre/70s-soul/?", "/family/jazz/?", "/?country=BE&", "/about/?", "/api/?"):
                with self.subTest(page=u, largeur=w):
                    self.open(f"{u}lang=fr")
                    if colle:
                        self.assertEqual(self.js(mouvement + "('#main .ph')"), 0)
                    self.js("scrollTo(0, 400)")
                    self.page.wait_for_timeout(100)
                    haut, bas, entete = self.js(bords + "('#main .ph')")
                    if colle:
                        self.assertAlmostEqual(haut, entete, delta=.1)
                        self.assertTrue(self.js(f"[0.1, .5, .9].every(x => document.elementFromPoint(innerWidth * x, {bas - 8}).closest('.ph'))"))
                    else:
                        self.assertLess(bas, entete)
            for lang in ("en", "es", "fr"):
                with self.subTest(accueil=lang, largeur=w):
                    self.open(f"/?lang={lang}")
                    for y in (600, 2500):
                        self.js(f"scrollTo(0, {y})")
                        self.page.wait_for_timeout(100)
                        (_, tb, entete), (f, fb, _) = self.js(bords + "('.hero h2')"), self.js(bords + "('.hero .figs')")
                        self.assertLess(tb, entete)  # le titre défile avec le texte
                        if not colle:
                            self.assertLess(fb, entete)
                            continue
                        self.assertAlmostEqual(f, entete, delta=.1)
                        self.assertLess(fb - f, 90)
                        self.assertTrue(self.js(f"[{f + 4}, {fb - 6}].every(y => [.05, .5, .95].every(x => document.elementFromPoint(innerWidth * x, y).closest('.figs')))"))
                    if colle:  # replié : les chiffres ne bougent pas du tout
                        self.js("scrollTo(0, 0)")
                        self.page.click("#heroTgl")
                        self.page.wait_for_function("document.querySelector('#heroT').hidden")
                        self.assertEqual(self.js(mouvement + "('.hero .figs')"), 0)
                        self.page.click("#heroTgl")
                        self.page.wait_for_function("!document.querySelector('#heroT').classList.contains('anim')")
            self.assertEqual(self.js("document.documentElement.scrollWidth - innerWidth"), 0)

    def test_titre_colle_classement_et_carte(self):
        # le titre ne bouge pas, le sous-titre disparaît dessous, le filet se colle sous le titre ; ordinateur : bandeau d'un seul bloc
        p = self.page
        for w in (390, 320):
            p.set_viewport_size({"width": w, "height": 660})
            for u in ("/ranking/?lang=fr", "/map/?lang=fr", "/map/?lang=en", "/map/?lang=es"):
                with self.subTest(page=u, largeur=w):
                    self.open(u)
                    self.assertEqual(self.js("""(() => { const e = document.querySelector('.ph-t'), y = []; for (let i = 0; i <= 60; i += 1.5) { scrollTo(0, i); y.push(e.getBoundingClientRect().top); }
                      return Math.max(...y) - Math.min(...y); })()"""), 0)
                    self.js("scrollTo(0, 300)")
                    p.wait_for_timeout(100)
                    entete, t, tb, s, f = self.js("""(() => { const r = e => document.querySelector(e).getBoundingClientRect();
                      return [r('header').bottom, r('.ph-t').top, r('.ph-t').bottom, r('.ph .sub-t').bottom, r('.ph-line').top]; })()""")
                    self.assertAlmostEqual(t, entete, delta=.1)
                    self.assertLess(s, tb)
                    self.assertAlmostEqual(f, tb - 1, delta=.6)
                    self.assertEqual(self.js("document.documentElement.scrollWidth - innerWidth"), 0)
        p.set_viewport_size({"width": 1280, "height": 800})
        expect(p.locator(".ph-line")).to_be_hidden()

    def test_sous_titre_du_classement(self):
        # une ligne de présentation, trois de classements (les plus longs d'abord), coupées après un nom complet
        for w in (430, 390, 375, 360, 320):
            self.page.set_viewport_size({"width": w, "height": 800})
            for lang in ("en", "es", "fr"):
                with self.subTest(langue=lang, largeur=w):
                    self.open(f"/ranking/?lang={lang}")
                    self.page.evaluate("document.fonts.ready.then(() => 0)")
                    intro, deborde, listes, coupe, vus, suite = self.js("""(() => { const i = document.querySelector('.ph .intro'), l = document.querySelector('.ph .lists');
                      const r = document.createRange(), lignes = e => e.clientHeight / parseFloat(getComputedStyle(e).lineHeight); r.selectNodeContents(i);
                      return [lignes(i), r.getBoundingClientRect().right > i.getBoundingClientRect().right, lignes(l), l.scrollHeight > l.clientHeight + 1,
                        [...l.children].map(e => !e.hidden), getComputedStyle(l, '::after').content]; })()""")
                    self.assertEqual([round(intro), deborde, round(listes), coupe, suite], [1, False, 3, False, '"…"'])
                    self.assertGreater(vus.count(True), 5)
                    self.assertEqual(vus, sorted(vus, reverse=True))  # seuls les derniers sont masqués
                    self.assertTrue(self.js("document.querySelector('.ph .lists').textContent").startswith("Rolling Stone 500, NME 500, Paste 300, "))
        self.page.set_viewport_size({"width": 1280, "height": 800})  # écran agrandi : la liste revient en entier
        self.page.wait_for_function("![...document.querySelectorAll('.ph .lists>span')].some(e => e.hidden)")

    def test_sous_titre_du_classement_entier_sur_ordinateur(self):
        # tous les classements cités, y compris dans Firefox, qui donne un scrollHeight aux éléments dans le fil du texte (imité ici)
        self.page.add_init_script("""(() => { const d = Object.getOwnPropertyDescriptor(Element.prototype, 'scrollHeight');
          Object.defineProperty(Element.prototype, 'scrollHeight', { configurable: true, get() {
            return getComputedStyle(this).display === 'inline' ? Math.round(this.getBoundingClientRect().height) : d.get.call(this); } }); })()""")
        masques = "[...document.querySelectorAll('.ph .lists > span')].map(e => e.hidden)"
        for w in (1400, 801):
            with self.subTest(largeur=w):
                self.page.set_viewport_size({"width": w, "height": 900})
                self.open("/ranking/?lang=fr")
                vus = self.js(masques)
                self.assertGreater(len(vus), 20)
                self.assertFalse(any(vus))
        self.page.set_viewport_size({"width": 390, "height": 800})  # fenêtre rétrécie puis élargie : coupée, puis de nouveau entière
        self.page.wait_for_function(f"{masques}.some(x => x)")
        self.page.set_viewport_size({"width": 1400, "height": 900})
        self.page.wait_for_function(f"!{masques}.some(x => x)")

    def test_pages_du_classement_sur_une_ligne(self):
        # toutes les centaines, ou deux flèches à chaque bout et les centaines qui défilent entre elles, celle en cours au milieu
        p = self.page
        mesure = """(() => { const n = document.querySelector('.pager'), s = n.querySelector('.pg-strip'), r = e => e.getBoundingClientRect(), vu = [...n.querySelectorAll('.btn')].filter(e => e.offsetWidth);
          const f = [...n.querySelectorAll('.nav')].filter(e => e.offsetWidth).map(r), c = r(s.querySelector('[aria-current]')), b = r(s);
          return { lignes: new Set(vu.map(e => Math.round(r(e).top))).size, coupe: vu.some(e => e.scrollWidth > e.clientWidth), fleches: f.length, defile: s.scrollWidth > s.clientWidth,
            bords: f.length ? [f[0].left, innerWidth - f[3].right] : [], visibles: b.width / c.width, centre: (c.left + c.right - b.left - b.right) / 2, page: document.documentElement.scrollWidth - innerWidth }; })()"""
        for lang in ("en", "es", "fr"):
            for w in (1600, 1280, 1000, 801, 800, 390, 375, 360, 320):
                with self.subTest(langue=lang, largeur=w):
                    p.set_viewport_size({"width": w, "height": 800})
                    self.open(f"/ranking/?lang={lang}&page=5")
                    m = self.js(mesure)
                    self.assertEqual((m["lignes"], m["coupe"], m["page"]), (1, False, 0))
                    self.assertEqual((m["fleches"], m["defile"]), (0, False) if w >= 1280 else (4, True))
                    if w < 1280:
                        self.assertAlmostEqual(m["centre"], 0, delta=1.5)
                    if w <= 390:
                        self.assertEqual([round(x) for x in m["bords"]], [8, 8])
                        self.assertGreater(m["visibles"], 2.3)
        p.set_viewport_size({"width": 390, "height": 700})
        self.open("/ranking/?lang=fr")
        haut, bas = p.locator(".pager").first, p.locator(".pager").last
        bouton = lambda barre, nom: barre.get_by_role("button", name=nom)
        expect(bouton(haut, "Première page")).to_be_disabled()
        expect(bouton(haut, "Page précédente")).to_be_disabled()
        # du haut : la page reste en place ; du bas : retour à la barre du haut, sous le titre collé
        bouton(haut, "Page suivante").click()
        expect(p).to_have_url(re.compile(r"page=2$"))
        expect(bouton(haut, "Page suivante")).to_be_focused()
        bouton(bas, "Page suivante").click()
        expect(haut.locator('[aria-current="page"]')).to_have_text("201-300")
        ecart = self.js("document.querySelector('.pager .solid').getBoundingClientRect().top - document.querySelector('.ph-line').getBoundingClientRect().bottom")
        self.assertTrue(0 <= ecart <= 20, ecart)
        bouton(haut, "Page précédente").click()
        expect(p).to_have_url(re.compile(r"page=2$"))
        bouton(haut, "Dernière page").click()
        expect(p).to_have_url(re.compile(r"page=10$"))
        expect(bouton(haut, "Dernière page")).to_be_disabled()
        expect(bouton(haut, "Page suivante")).to_be_disabled()
        # faire défiler les centaines ne change pas de page ; en toucher une, si
        p.wait_for_timeout(600)
        self.js("document.querySelector('.pg-strip').scrollLeft = 0")
        expect(p).to_have_url(re.compile(r"page=10$"))
        bouton(haut, "101-200").click()
        expect(p).to_have_url(re.compile(r"page=2$"))
        p.wait_for_timeout(600)
        self.assertAlmostEqual(self.js(mesure)["centre"], 0, delta=1.5)  # après le glissement

    def test_recherche_elargie_au_focus(self):
        # le nom du site se replie progressivement, le logo reste, la recherche prend la place ; l'inverse en la quittant
        mesure = """(() => { const r = s => document.querySelector(s).getBoundingClientRect(), q = r('#q');
          return [r('header .brand-t').width, q.left, q.right, r('header').height, r('#menu').top, r('#brand').left, document.documentElement.scrollWidth - innerWidth]; })()"""
        for w in (800, 430, 390, 361, 320):
            with self.subTest(largeur=w):
                self.page.set_viewport_size({"width": w, "height": 700})
                self.open("/?lang=fr")
                avant = self.js(mesure)
                # largeurs successives du champ, image par image, pendant l'ouverture
                pas = self.js("""new Promise(ok => { const q = document.querySelector('#q'), l = [], t = performance.now(); q.focus();
                  (function f() { l.push(q.getBoundingClientRect().left); performance.now() - t < 500 ? requestAnimationFrame(f) : ok(l); })(); })""")
                ouvert = self.js(mesure)
                self.assertEqual(ouvert[2:], avant[2:])  # bord droit, hauteur de l'en-tête, boutons et logo immobiles
                self.assertAlmostEqual(ouvert[1], 60, delta=.5)  # 12 de marge, logo 36, écart 12
                if w > 360:
                    self.assertEqual(ouvert[0], 0)
                    self.assertGreater(avant[1] - ouvert[1], 70)
                    self.assertGreater(len({round(x) for x in pas}), 3)  # progressif
                    self.assertEqual(pas, sorted(pas, reverse=True))
                self.js("document.querySelector('#q').blur()")
                self.page.wait_for_timeout(400)
                self.assertEqual(self.js(mesure), avant)

    def test_liens_du_pied_de_page_sur_une_ligne(self):
        for lang in ("en", "es", "fr"):
            for w in (1280, 430, 402, 393, 375, 360, 320):
                with self.subTest(langue=lang, largeur=w):
                    self.page.set_viewport_size({"width": w, "height": 700})
                    self.open(f"/about/?lang={lang}")
                    hauts, ecarts, deborde = self.js("""(() => { const n = document.querySelector('.foot-nav'), r = [...n.querySelectorAll('a')].map(a => a.getBoundingClientRect()), b = n.getBoundingClientRect();
                      return [new Set(r.map(x => Math.round(x.top))).size, r.slice(1).map((x, i) => x.left - r[i].right), r[0].left < b.left - .5 || r.at(-1).right > b.right + .5 || document.documentElement.scrollWidth > innerWidth]; })()""")
                    self.assertEqual((hauts, deborde), (1, False))
                    self.assertAlmostEqual(min(ecarts), max(ecarts), delta=.1)
                    self.assertGreater(min(ecarts), 5)
                    if w == 1280:
                        self.assertAlmostEqual(ecarts[0], 28, delta=.5)

    def test_titres_de_la_fiche_artiste_centres(self):
        self.open("/artist/bob-dylan/?lang=fr")
        centres = self.js("""[...document.querySelectorAll('.art-s > h3')].map(e => { const r = document.createRange(); r.selectNodeContents(e);
          const b = r.getBoundingClientRect(); return (b.left + b.right) / 2 - innerWidth / 2; })""")
        self.assertEqual(len(centres), 2)
        for ecart in centres:
            self.assertAlmostEqual(ecart, 0, delta=1)

    def test_titre_d_un_seul_mot_trop_long(self):
        self.page.set_viewport_size({"width": 320, "height": 800})
        self.open("/artist/seeyouspacecowboy/?lang=fr")
        self.assertEqual(self.js("document.documentElement.scrollWidth - innerWidth"), 0)

    def test_cartes_sans_libelle_en_trop(self):
        # tableaux en cartes : rang, nom et liens d'écoute sans libellé, dans toutes les langues ; les autres cases en ont un
        for lang, fin in (("en", ': "'), ("es", ' : "'), ("fr", ' : "')):
            for u in ("/ranking/", "/family/jazz/", "/?country=BE"):
                self.open(f"{u}{'&' if '?' in u else '?'}lang={lang}")
                vus = self.js("""[...document.querySelectorAll('table.wt td')].filter(e => e.offsetParent && e.matches('.n,.t,.r,.lk'))
                  .map(e => getComputedStyle(e, '::before').content).filter(c => c !== 'none')""")
                with self.subTest(lang=lang, page=u):
                    self.assertEqual(vus, [])
                    self.assertTrue(self.js("getComputedStyle(document.querySelector('table.wt td:not(.n,.t,.r,.lk)'), '::before').content").endswith(fin))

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
