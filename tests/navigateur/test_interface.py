"""En-tête et colonne : menu « Paramètres » (langue, thème), au hasard, retour à l'accueil, colonne repliable, titres d'onglet."""
import json
import re
import unittest

from commun import PageTest, expect


class Interface(PageTest):
    def test_langue_du_navigateur_puis_changement_sans_rechargement(self):
        p = self.page
        self.open("/artist/the-beatles/")
        expect(p.locator("html")).to_have_attribute("lang", "fr")
        expect(p.locator("#rank")).to_contain_text("Classement des albums")
        self.mark()
        self.choose_lang("en")
        expect(p.locator("html")).to_have_attribute("lang", "en")
        expect(p.locator("#rank")).to_contain_text("Album ranking")
        expect(p.locator("#main h3").first).to_have_text("Essential albums")
        expect(p.locator("#q")).to_have_attribute("placeholder", re.compile("^Search"))
        self.assertTrue(self.same_page())
        # choix mémorisé
        p.reload()
        expect(p.locator("html")).to_have_attribute("lang", "en")

    def test_langue_de_l_adresse_tenue_a_jour(self):
        p = self.page
        self.open("/ranking/?lang=fr")
        self.choose_lang("en")
        expect(p).to_have_url(re.compile(r"/ranking/\?lang=en$"))
        expect(p).to_have_title("Album ranking - Musica Incognita")

    def test_theme_choisi_et_barre_du_navigateur(self):
        # régression : les <meta name="theme-color"> restaient celles du système après un choix au bouton
        p, html = self.page, self.page.locator("html")
        metas = p.locator('meta[name="theme-color"]')
        theme = lambda t: p.locator(f'#themesw button[data-t="{t}"]')
        self.open("/?lang=fr")
        self.assertEqual(metas.evaluate_all("l => l.map(m => m.content)"), ["#eeeeee", "#121214"])
        self.settings()
        expect(theme("auto")).to_have_attribute("aria-pressed", "true")
        theme("dark").click()
        expect(html).to_have_attribute("data-theme", "dark")
        self.assertEqual(metas.evaluate_all("l => l.map(m => m.content)"), ["#121214", "#121214"])
        expect(theme("dark")).to_have_attribute("aria-pressed", "true")
        p.reload()
        expect(html).to_have_attribute("data-theme", "dark")
        self.settings()
        theme("light").click()
        expect(html).to_have_attribute("data-theme", "light")
        self.assertEqual(metas.evaluate_all("l => l.map(m => m.content)"), ["#eeeeee", "#eeeeee"])
        # automatique : plus de thème imposé ni mémorisé, les couleurs du système reviennent
        theme("auto").click()
        expect(html).not_to_have_attribute("data-theme", re.compile("."))
        self.assertEqual(metas.evaluate_all("l => l.map(m => m.content)"), ["#eeeeee", "#121214"])
        self.assertIsNone(p.evaluate("localStorage.getItem('mi-theme')"))

    def test_filet_multicolore_recopie(self):
        # --rainbow est calculé par main.js depuis les couleurs des familles et recopié dans le :root de style.css pour la
        # l'affichage avant app.js et le catalogue : les deux doivent rester égaux
        p = self.page
        self.open("/")
        css = p.evaluate("fetch([...document.styleSheets].find(s => s.href && s.href.includes('app.css')).href).then(r => r.text())")
        recopie = re.search(r"--rainbow:([^;]+);", css).group(1)
        calcule = re.search(r"--rainbow:([^}]+)\}", p.evaluate("document.getElementById('fam-colors').textContent")).group(1)
        self.assertEqual(recopie, calcule)

    def test_bandeau_aux_couleurs_de_l_accueil_sauf_familles(self):
        p = self.page
        for path, fam in (("/ranking/", False), ("/map/", False), ("/about/", False), ("/family/rock/", True),
                          ("/subgenre/british-invasion/", True), ("/artist/the-beatles/", True)):
            self.open(path + "?lang=fr")
            self.assertEqual(p.locator(".ph").evaluate("e => e.classList.contains('fam')"), fam, path)
        self.open("/inexistant/")
        self.assertEqual(p.locator(".ph").evaluate("e => getComputedStyle(e).borderImageSource.startsWith('linear-gradient')"), True)

    def test_bandeau_d_accueil_replie(self):
        # triangle : replie sur les chiffres ou déplie ; choix mémorisé, le même que dans les paramètres
        p = self.page
        for taille in ({"width": 1280, "height": 800}, {"width": 390, "height": 660}):
            with self.subTest(**taille):
                p.set_viewport_size(taille)
                self.open("/?lang=fr")
                tgl, texte, chiffres = p.locator("#heroTgl"), p.locator("#heroT"), p.locator(".figs b").first
                regle = lambda: self.js("document.querySelector('#herosw .on').dataset.v")
                expect(texte).to_be_visible()
                expect(tgl).to_have_attribute("aria-expanded", "true")
                expect(tgl).to_have_attribute("aria-label", "Masquer la présentation")
                self.assertEqual(regle(), "on")
                haut = self.js("document.querySelector('.cols').getBoundingClientRect().top")
                tgl.click()
                expect(texte).to_be_hidden()
                expect(chiffres).to_be_in_viewport()
                expect(tgl).to_have_attribute("aria-expanded", "false")
                expect(tgl).to_have_attribute("aria-label", "Afficher la présentation")
                self.assertLess(self.js("document.querySelector('.cols').getBoundingClientRect().top"), haut - 150)
                self.assertEqual(regle(), "off")
                # gardé au rechargement, au changement de langue et au retour sur l'accueil
                p.reload()
                expect(chiffres).to_be_visible()
                expect(texte).to_be_hidden()
                p.click("#rank")
                expect(p).to_have_url(re.compile("/ranking/"))
                p.click("#brand")
                expect(chiffres).to_be_visible()
                expect(texte).to_be_hidden()
                expect(p.locator(".figs")).to_be_focused()
                # paramètres
                self.choose_lang("en", fermer=False)
                expect(texte).to_be_hidden()
                p.click('#herosw [data-v="on"]')
                expect(texte).to_be_visible()
                expect(tgl).to_have_attribute("aria-expanded", "true")
                p.keyboard.press("Escape")
                self.assertIsNone(self.js("localStorage.getItem('mi-hero')"))
        # triangle en haut à droite du bandeau, sans toucher le titre ni les chiffres, déplié comme replié
        for lang in ("en", "es", "fr"):
            for w in (1280, 800, 390, 320):
                p.set_viewport_size({"width": w, "height": 660})
                self.open(f"/?lang={lang}")
                for replie in (False, True):
                    with self.subTest(langue=lang, largeur=w, replie=replie):
                        if replie:
                            self.js("document.querySelector('#herosw [data-v=off]').click()")
                            p.wait_for_function("document.querySelector('#heroT').hidden")
                        droite, haut, touche = self.js("""(() => { const r = e => e.getBoundingClientRect(), t = r(document.querySelector('#heroTgl svg')), g = document.createRange();
                          return [innerWidth - r(document.querySelector('#heroTgl')).right, r(document.querySelector('#heroTgl')).top - r(document.querySelector('header')).bottom,
                            [...document.querySelectorAll('.hero h2, .figs b')].some(e => { g.selectNodeContents(e); return [...g.getClientRects()].some(x => x.right > t.left && x.left < t.right && x.bottom > t.top && x.top < t.bottom); })]; })()""")
                        self.assertEqual([round(droite), round(haut), touche], [4, 4, False])
                self.js("localStorage.removeItem('mi-hero')")
        p.set_viewport_size({"width": 390, "height": 660})
        self.open("/?lang=fr")
        # mobile, en descendant : seuls les chiffres restent ; le triangle ramène en haut, déplié
        self.js("scrollTo(0, 1500)")
        expect(tgl).to_have_attribute("aria-expanded", "false")
        self.assertEqual(regle(), "on")
        tgl.click()
        p.wait_for_function("scrollY === 0")
        expect(texte).to_be_visible()
        expect(tgl).to_have_attribute("aria-expanded", "true")
        # sans animation si l'utilisateur les réduit
        p.emulate_media(reduced_motion="reduce")
        self.assertTrue(self.js("(() => { document.querySelector('#heroTgl').click(); return document.querySelector('#heroT').hidden; })()"))

    def test_menu_parametres(self):
        p, menu, btn = self.page, self.page.locator("#setmenu"), self.page.locator("#settings")
        self.open("/?lang=fr")
        expect(menu).to_be_hidden()
        expect(btn).to_have_attribute("aria-label", "Paramètres")
        btn.click()
        expect(menu).to_be_visible()
        expect(btn).to_have_attribute("aria-expanded", "true")
        expect(p.locator("#set-title")).to_have_text("Paramètres")
        expect(menu).to_have_attribute("aria-labelledby", "set-title")
        # un choix ne le ferme pas (plusieurs réglages à la suite) ; Échap le ferme et rend la main au bouton
        self.choose_lang("en", fermer=False)
        expect(menu).to_be_visible()
        expect(btn).to_have_attribute("aria-label", "Settings")
        p.keyboard.press("Escape")
        expect(menu).to_be_hidden()
        expect(btn).to_be_focused()
        expect(btn).to_have_attribute("aria-expanded", "false")
        # un clic sur le voile le ferme
        btn.click()
        p.mouse.click(300, 500)
        expect(menu).to_be_hidden()
        # numéro de version, et « À propos » qui ferme le menu en changeant de page
        btn.click()
        expect(p.locator("#setver")).to_have_text(re.compile(r"^Version \d+\.\d+\.\d+$"))
        p.click("#setmenu a[href='/about/']")
        expect(p).to_have_url(re.compile(r"/about/"))
        expect(menu).to_be_hidden()
        # au clavier : Entrée l'ouvre et met le focus sur « Fermer », puis Tab sur les réglages
        btn.focus()
        p.keyboard.press("Enter")
        expect(p.locator("#setclose")).to_be_focused()
        p.keyboard.press("Tab")
        expect(p.locator('#themesw button[data-t="auto"]')).to_be_focused()

    def test_etoile_affiche_les_classements_de_l_album(self):
        p = self.page
        self.open("/artist/the-beatles/?lang=fr")
        etoile, ligne = p.locator("ol.al button.star").first, p.locator("ol.al .al-c").first
        # classements masqués au départ ; noms des classements au survol de l'étoile
        expect(ligne).to_be_hidden()
        expect(etoile).to_have_attribute("aria-expanded", "false")
        self.assertIn("Rolling Stone", etoile.get_attribute("title"))
        etoile.click()
        expect(ligne).to_be_visible()
        expect(ligne.locator(".tag.c").first).to_be_visible()
        expect(etoile).to_have_attribute("aria-expanded", "true")
        expect(etoile).to_have_attribute("aria-label", "Masquer les classements de l’album")
        # les autres albums restent repliés ; second clic : masqués
        expect(p.locator("ol.al .al-c").nth(1)).to_be_hidden()
        etoile.click()
        expect(ligne).to_be_hidden()

    def test_albums_replies_a_partir_de_cinq(self):
        # 5 albums ou plus : 3 affichés, « Afficher plus » montre les autres ; 4 ou moins : tous, sans bouton
        p = self.page
        self.open("/artist/the-beatles/?lang=fr")
        albums, bouton = p.locator("ol.al > li:visible"), p.locator("#albMore")
        expect(albums).to_have_count(3)
        expect(bouton).to_have_text("Afficher plus (5 albums)")
        bouton.click()
        expect(albums).to_have_count(8)
        expect(bouton).to_have_attribute("aria-expanded", "true")
        expect(bouton).to_have_text("Réduire")
        bouton.click()
        expect(albums).to_have_count(3)
        # pas de trait sous la dernière ligne visible : la 3e repliée, la 8e dépliée
        traits = lambda: albums.evaluate_all("l => l.map(e => getComputedStyle(e).borderBottomWidth)")
        self.assertEqual(traits(), ["1px", "1px", "0px"])
        bouton.click()
        self.assertEqual(traits()[-2:], ["1px", "0px"])
        bouton.click()
        self.open("/artist/pixies/?lang=fr")
        expect(p.locator("ol.al > li:visible")).to_have_count(4)
        expect(p.locator("#albMore")).to_have_count(0)

    def test_discographie_de_base_repliee_et_triee(self):
        # page de sous-genre : 10 albums, « Afficher plus » montre les autres ; tri recommandé, par date croissante ou décroissante
        p = self.page
        self.open("/subgenre/shoegaze/?lang=fr")
        tous, albums, bouton = p.locator("#discList > li"), p.locator("#discList > li:visible"), p.locator("#discMore")
        tri = lambda v: p.locator(f'#discSort [data-v="{v}"]')
        noms = lambda: p.locator("#discList > li .al-s a").all_text_contents()
        annees = lambda: [int(y) for y in tous.evaluate_all("l => l.map(e => e.dataset.y)")]
        total = tous.count()
        self.assertGreater(total, 11)
        expect(albums).to_have_count(10)
        expect(bouton).to_have_text(f"Afficher plus ({total - 10} albums)")
        expect(tri("rec")).to_have_attribute("aria-pressed", "true")
        recommandes = noms()
        self.assertEqual(recommandes, self.js("S['shoegaze'].artists.map(x => A[x].name)"))
        tri("old").click()
        self.assertEqual(annees(), sorted(annees()))
        expect(tri("old")).to_have_attribute("aria-pressed", "true")
        expect(tri("rec")).to_have_attribute("aria-pressed", "false")
        expect(albums).to_have_count(10)  # toujours repliée : les 10 plus anciens
        self.assertEqual([i for i, v in enumerate(tous.evaluate_all("l => l.map(e => !e.hidden)")) if v], list(range(10)))
        tri("new").click()
        self.assertEqual(annees(), sorted(annees(), reverse=True))
        bouton.click()
        expect(albums).to_have_count(total)
        expect(bouton).to_have_text("Réduire")
        # tri et liste dépliée gardés au retour d'une fiche
        p.locator("#discList > li .al-s a").last.click()
        expect(p.locator("#albMore, .art-s").first).to_be_visible()
        p.go_back()
        expect(albums).to_have_count(total)
        expect(tri("new")).to_have_attribute("aria-pressed", "true")
        tri("rec").click()
        self.assertEqual(noms(), recommandes)
        bouton.click()
        expect(albums).to_have_count(10)

    def test_discographie_de_base_courte_sans_bouton(self):
        # jamais « Afficher plus » pour un seul album caché : 11 albums ou moins, tous affichés
        p = self.page
        for sub in self.js_sous_genres(lambda n: n in (10, 11)):
            self.open(f"/subgenre/{sub}/?lang=fr")
            expect(p.locator("#discList > li[hidden]")).to_have_count(0)
            expect(p.locator("#discMore")).to_have_count(0)

    def js_sous_genres(self, garde):
        """Un sous-genre pour chaque nombre d'artistes accepté par « garde »."""
        self.open("/?lang=fr")
        tailles = self.js("Object.values(S).map(s => [s.id, s.artists.length])")
        return {n: s for s, n in tailles if garde(n)}.values()

    def test_tuiles_de_l_accueil_triees_par_nombre_d_artistes(self):
        # du plus au moins fourni ; à égalité, par ordre alphabétique dans la langue affichée
        for lang in ("fr", "en"):
            self.open(f"/?lang={lang}")
            tuiles = self.js("""[...document.querySelectorAll('.portal:not(.other)')].map(t => [...t.querySelectorAll('.clip li')].map(l => [+l.querySelector('small').textContent, l.querySelector('a').textContent]))""")
            self.assertEqual(len(tuiles), self.js("DB.families.length"))
            # sous le nom : sous-genres et artistes (chacun compté une fois), comme dans le bandeau de la page de la famille
            textes = self.js("[...document.querySelectorAll('.portal:not(.other) h4 span')].map(e => e.textContent)")
            attendus = self.js("[...document.querySelectorAll('.portal:not(.other)')].map(t => { const f = DB.families.find(x => x.id === t.dataset.fam); return [f.subs.length, new Set(f.subs.flatMap(id => S[id].artists)).size]; })")
            self.assertEqual([[int(n) for n in re.findall(r"\d+", t)] for t in textes], attendus)
            self.assertIn({"en": "subgenres", "es": "subgéneros", "fr": "sous-genres"}[lang], textes[0])
            for t in tuiles:
                self.assertEqual(t, self.js(f"({json.dumps(t)}).sort((x, y) => y[0] - x[0] || x[1].localeCompare(y[1], '{lang}'))"))
        self.assertEqual(len({n for t in tuiles for n, _ in t}) > 5, True)

    def test_icone_de_chaque_famille(self):
        # une icône par tuile, différente d'une famille à l'autre, à gauche du nom sans le recouvrir ; ordinateur et mobile
        for largeur in (1400, 360):
            self.page.set_viewport_size({"width": largeur, "height": 900})
            self.open("/")
            icones = self.js("""[...document.querySelectorAll('.portal:not(.other) h4 a')].map(a => { const i = a.querySelector('svg'), t = a.querySelector('span').getBoundingClientRect(), r = i.getBoundingClientRect();
                return [i.innerHTML, r.width > 0 && r.right < t.left && a.scrollWidth <= a.clientWidth]; })""")
            self.assertEqual(len({d for d, _ in icones}), self.js("DB.families.length"))
            self.assertTrue(all(ok for _, ok in icones))

    def test_tuiles_de_l_accueil_sur_trois_lignes(self):
        # trois lignes entières visibles avant « Afficher tout » ; pas de bouton quand tout tient ; ordinateur et mobile
        p = self.page
        for largeur in (1400, 390):
            p.set_viewport_size({"width": largeur, "height": 900})
            self.open("/?lang=fr")
            p.evaluate("document.fonts.ready.then(() => 1)")
            for fam, lignes, entieres, coupees, bouton in self.js("""[...document.querySelectorAll('.portal:not(.other)')].map(t => {
                  const c = t.querySelector('.clip'), bas = c.getBoundingClientRect().bottom, li = [...c.querySelectorAll('li')],
                    tops = [...new Set(li.map(l => l.offsetTop))].sort((x, y) => x - y), l = tops.map(y => li.find(e => e.offsetTop === y).querySelector('a').getBoundingClientRect());
                  return [t.dataset.fam, tops.length, l.filter(r => r.bottom <= bas + 1).length, l.filter(r => r.top < bas - 1 && r.bottom > bas + 1).length, !!t.querySelector('.all')]; })"""):
                with self.subTest(famille=fam, largeur=largeur):
                    self.assertEqual((entieres, coupees, bouton), (min(lignes, 3), 0, lignes > 3))

    def test_jamais_afficher_plus_pour_un_seul_artiste(self):
        # 3 lignes et un seul artiste caché : repliée sur 2 lignes, le reste derrière « Afficher plus »
        p = self.page
        p.set_viewport_size({"width": 1150, "height": 900})  # 2 colonnes, 7 artistes : le dernier serait seul sur la 4e ligne
        self.open("/artist/the-beatles/?country=GB&comp=m&lang=fr")
        liste, bouton = p.locator("#simList"), p.locator("#simList + button.all")
        expect(bouton).to_be_visible()
        expect(bouton).not_to_have_text("Afficher plus (1 artiste)")
        self.assertEqual(liste.evaluate("u => new Set([...u.children].filter(l => !l.hidden).map(l => l.offsetTop)).size"), 2)

    def test_genres_de_la_famille_replies_sur_trois_lignes(self):
        # page de sous-genre : les autres genres de la famille en pastilles, repliés sur 3 lignes, dépliables et repliables
        p = self.page
        self.open("/subgenre/british-invasion/?lang=fr")
        expect(p.get_by_role("heading", name="Autres genres de la famille Rock")).to_be_visible()
        expect(p.get_by_text("Dans la famille")).to_have_count(0)
        liste, bouton = p.locator("#famList"), p.locator("#famList + button.all")
        total, visibles = liste.locator("li").count(), liste.locator("li:visible").count()
        self.assertLessEqual(liste.evaluate("u => new Set([...u.children].filter(l => !l.hidden).map(l => l.offsetTop)).size"), 3)
        self.assertLess(visibles, total)
        expect(bouton).to_have_text(f"Afficher plus ({total - visibles} sous-genres)")
        bouton.click()
        expect(liste.locator("li:visible")).to_have_count(total)
        bouton.click()
        expect(liste.locator("li:visible")).to_have_count(visibles)
        # alignées sur leur titre, même marge à droite jusqu'à la colonne d'informations
        g, d, titre = self.js("""(() => { const r = s => document.querySelector(s).getBoundingClientRect(), u = r('#famList');
          return [u.left - r('aside').right, r('.infobox').left - u.right, u.left - document.querySelector('#famList').previousElementSibling.getBoundingClientRect().left]; })()""")
        self.assertLessEqual(abs(g - d), 1)
        self.assertLessEqual(abs(titre), 1)

    def test_artistes_proches_replies_sur_trois_lignes(self):
        # liens éditoriaux et même scène dans une seule liste, repliée sur 3 lignes ; « Afficher plus » montre le reste
        p = self.page
        self.page.set_viewport_size({"width": 1280, "height": 900})  # assez étroit pour que la liste soit repliée
        self.open("/artist/the-beatles/?lang=fr")
        liste, bouton = p.locator("#simList"), p.locator("#simList + button.all")
        lignes = lambda: liste.evaluate("u => new Set([...u.children].filter(l => !l.hidden).map(l => l.offsetTop)).size")
        total = liste.locator("li").count()
        visibles = liste.locator("li:visible").count()
        self.assertLessEqual(lignes(), 3)
        self.assertLess(visibles, total)
        expect(bouton).to_have_text(f"Afficher plus ({total - visibles} artistes)")
        expect(liste.locator("li").first.locator(".flag")).to_have_count(1)
        bouton.click()
        expect(liste.locator("li:visible")).to_have_count(total)
        expect(bouton).to_have_text("Réduire")
        bouton.click()
        expect(liste.locator("li:visible")).to_have_count(visibles)

    def test_artistes_proches_sur_deux_lignes(self):
        # pastilles à leur largeur, genre sous le nom, rien de coupé ; espacement fixe, lignes alignées à gauche sur le titre ;
        # même marge à gauche et à droite de la liste
        p = self.page
        p.set_viewport_size({"width": 1280, "height": 900})
        self.open("/artist/bob-dylan/?lang=fr")
        p.locator("#simList + button.all").click()
        self.js("document.fonts.ready.then(() => new Promise(r => setTimeout(r, 100)))")
        l = self.js("""[...document.querySelectorAll('#simList li')].map(e => { const r = e.getBoundingClientRect(), g = e.querySelector('small').getBoundingClientRect(),
          a = e.querySelector('a').getBoundingClientRect(); return { x: r.left, d: r.right, y: r.top, dessous: g.top >= a.bottom - 4, gauche: Math.abs(g.left - a.left) < 1,
          coupe: [e, e.querySelector('small')].some(x => x.scrollWidth > x.clientWidth) }; })""")
        self.assertTrue(all(x["dessous"] and x["gauche"] and not x["coupe"] for x in l))
        self.assertEqual({round(b["x"] - a["d"]) for a, b in zip(l, l[1:]) if a["y"] == b["y"]}, {8})
        gauche, droite, titre = self.js("""(() => { const r = e => e.getBoundingClientRect(), u = document.querySelector('#simList'), z = document.querySelector('#main .ph');
          return [r(u).left - r(z).left, r(document.querySelector('.pg-main')).right - r(u).right, r(u.previousElementSibling).left - r(z).left]; })()""")
        self.assertAlmostEqual(gauche, titre, delta=1)
        self.assertAlmostEqual(gauche, droite, delta=1)
        self.assertEqual({round(x["x"]) for x in l if x["y"] != l[0]["y"]} & {round(l[0]["x"])}, {round(l[0]["x"])})

    def test_boutons_de_l_en_tete(self):
        # ordinateur : les trois boutons ont tous leur texte ou aucun ; mobile : logo et recherche, puis cinq pastilles de même largeur, à 8 px l'une de l'autre
        p = self.page
        for lang in ("en", "es", "fr"):
            for w in (1600, 1251, 1250, 1100, 1000, 801):
                with self.subTest(langue=lang, largeur=w):
                    p.set_viewport_size({"width": w, "height": 800})
                    self.open(f"/?lang={lang}")
                    textes = self.js("['#rnd', '#rank', '#mapbtn'].map(s => [...document.querySelectorAll(s + ' span:not(.star)')].some(e => e.offsetWidth > 0))")
                    self.assertEqual(textes, [w > 1250] * 3)
                    self.assertEqual(self.js("[document.documentElement.scrollWidth - innerWidth, new Set([...document.querySelectorAll('header>:is(.btn,.searchwrap)')].filter(e => e.offsetWidth).map(e => Math.round(e.getBoundingClientRect().top))).size]"), [0, 1])
            for w in (800, 390, 360, 320):
                with self.subTest(langue=lang, largeur=w):
                    p.set_viewport_size({"width": w, "height": 800})
                    self.open(f"/?lang={lang}")
                    b, r, logo, deborde = self.js("""(() => { const r = e => { const x = document.querySelector(e).getBoundingClientRect(); return [x.left, x.right, x.top, x.bottom, x.width, x.height]; };
                      return [['#menu', '#rnd', '#rank', '#mapbtn', '#settings'].map(r), r('#q'), r('#brand'), document.documentElement.scrollWidth - innerWidth]; })()""")
                    self.assertEqual(deborde, 0)
                    self.assertEqual({(round(x[2]), round(x[5])) for x in b}, {(round(b[0][2]), 44)})
                    self.assertAlmostEqual(min(x[4] for x in b), max(x[4] for x in b), delta=.1)
                    self.assertGreaterEqual(b[0][4], 44)
                    ecarts = [y[0] - x[1] for x, y in zip(b, b[1:])]
                    for e in ecarts:
                        self.assertAlmostEqual(e, 8, delta=.1)
                    self.assertEqual([round(b[0][0]), round(b[-1][1])], [12, w - 12])
                    # même espace au-dessus de la recherche, entre les deux lignes et sous les pastilles
                    bas = self.js("document.querySelector('header').getBoundingClientRect().bottom")
                    self.assertEqual([round(x, 1) for x in (r[2], b[0][2] - r[3], bas - b[0][3])], [15, 15, 15])
                    self.assertGreaterEqual(r[0], logo[1])
                    self.assertLess(logo[2], r[3])
        self.assertEqual(self.js("getComputedStyle(document.querySelector('#rank .star')).color"), self.js("getComputedStyle(document.querySelector('#mapbtn')).color"))

    def test_choix_des_parametres_de_meme_taille(self):
        # thème, langue, écoute : mêmes largeur, hauteur et alignement dans toutes les langues ; aucun texte coupé ni chevauché ;
        # tous les boutons (donc la pastille choisie) de la même taille, avec au moins 4 px autour du texte le plus long ; menu dans l'écran
        for largeur in (1280, 390, 320):
            self.page.set_viewport_size({"width": largeur, "height": 800})
            tailles, boutons = set(), set()
            for lang in ("en", "es", "fr"):
                self.open(f"/?lang={lang}")
                self.page.click("#settings")
                choix = self.js("[...document.querySelectorAll('.setrow>:is(.lsw,select)')].map(e => { const r = e.getBoundingClientRect(); return [r.width, r.height, r.x - e.closest('.setmenu').getBoundingClientRect().x].map(Math.round); })")
                self.assertEqual(len(choix), 4)
                b = self.js("""[...document.querySelectorAll('.setrow .lsw button')].map(e => { const r = document.createRange(), c = e.getBoundingClientRect();
                  r.selectNodeContents(e); return [c.width.toFixed(1), c.height.toFixed(1), (c.width - r.getBoundingClientRect().width) / 2 >= 4, e.parentElement.children.length]; })""")
                boutons |= {tuple(x) for x in b}
                self.assertGreaterEqual(self.js("document.querySelector('.setmenu').getBoundingClientRect().left"), 0)
                tailles |= {tuple(c) for c in choix}
                self.assertEqual(self.js("""[...document.querySelectorAll('.setrow .lsw, .setrow .lsw button, .setrow>span')].filter(e => e.scrollWidth > e.clientWidth + 1
                  || (e.matches('span') && (a => b => a.right > b.left && a.bottom > b.top)(e.getBoundingClientRect())(e.nextElementSibling.getBoundingClientRect()))).map(e => e.textContent)"""), [], lang)
            self.assertEqual(len(tailles), 1, tailles)
            self.assertEqual([sorted(x[3] for x in boutons), all(x[2] for x in boutons)], [[2, 3], True], boutons)  # tiers ; moitiés (accueil)

    def test_remonter_en_haut(self):
        # toutes les pages, ordinateur et mobile : caché en haut, visible après un demi-écran ; ramène en haut, focus sur le titre ;
        # à la fin de la page, il ne couvre ni le contenu ni les liens du pied de page
        p = self.page
        for taille in ({"width": 1280, "height": 600}, {"width": 390, "height": 600}):
            p.set_viewport_size(taille)
            for u in ("/", "/family/jazz/", "/subgenre/trip-hop/", "/artist/the-beatles/", "/ranking/", "/map/", "/about/", "/api/", "/?country=BE"):
                with self.subTest(page=u, largeur=taille["width"]):
                    self.open(f"{u}{'&' if '?' in u else '?'}lang=fr")
                    bouton = p.locator("#toTop")
                    expect(bouton).to_be_hidden()
                    if u.startswith("/artist") and taille["width"] > 800:  # seule la partie centrale défile, une fois les listes dépliées
                        p.click("#albMore")
                        self.js("document.querySelector('.pg-main').scrollTo(0, 9999)")
                        if self.js("document.querySelector('.pg-main').scrollTop <= innerHeight / 2"):
                            continue
                    else:
                        self.js("scrollTo(0, innerHeight / 2 - 10)")
                        expect(bouton).to_be_hidden()
                        self.js("scrollTo(0, document.documentElement.scrollHeight)")
                    expect(bouton).to_be_visible()
                    expect(bouton).to_have_attribute("aria-label", "Remonter en haut de la page")
                    self.assertEqual(self.js("""(() => { const b = document.querySelector('#toTop').getBoundingClientRect();
                      return [...document.querySelectorAll('.foot a, .foot div, .pg-main a, .pg-main button, .w>.tbl a, .w>.tbl button, .pager button')].filter(e => { const r = e.getBoundingClientRect();
                        return r.width && r.left < b.right && r.right > b.left && r.top < b.bottom && r.bottom > b.top; }).map(e => e.textContent); })()"""), [])
                    bouton.click()
                    p.wait_for_function("Math.max(scrollY, document.querySelector('.pg-main')?.scrollTop || 0) === 0")
                    expect(p.locator("#main h2").first).to_be_focused()
                    expect(bouton).to_be_hidden()

    def test_pastille_entiere_cliquable(self):
        # un clic au bord de la pastille, loin du lien, ouvre la page ; fiche artiste, sous-genre et carte
        p = self.page
        for u, pastille in (("/artist/portishead/", "#simList li"), ("/subgenre/trip-hop/", "#famList li"), ("/map/?country=BE", "#main ul.inl li")):
            self.open(u)
            li = p.locator(pastille).first
            href, b = li.locator("a").get_attribute("href"), li.bounding_box()
            li.click(position={"x": b["width"] - 6, "y": b["height"] / 2})
            p.wait_for_url(lambda x: href.split("?")[0] in x)

    def test_artistes_cles_replies(self):
        # page d'une famille : 10 artistes clés, « Afficher tout » montre les autres ; aussi en cartes sur mobile
        p = self.page
        for largeur in (1400, 390):
            p.set_viewport_size({"width": largeur, "height": 900})
            self.open("/family/jazz/?lang=fr")
            lignes, bouton = p.locator("#main .tbl").first.locator("tr:has(td):visible"), p.locator("#famMore")
            expect(lignes).to_have_count(10)
            expect(bouton).to_have_text("Afficher tout")
            bouton.click()
            expect(lignes).to_have_count(25)
            expect(bouton).to_have_text("Réduire")
            expect(bouton).to_have_attribute("aria-expanded", "true")
            bouton.click()
            expect(lignes).to_have_count(10)
            expect(bouton).to_be_in_viewport()

    def test_albums_sur_toute_la_largeur(self):
        # fiche artiste : lignes d'un bord à l'autre de la zone, contenu en retrait égal des deux côtés
        for largeur, retrait in ((1400, 20), (390, 16)):
            self.page.set_viewport_size({"width": largeur, "height": 900})
            self.open("/artist/bob-dylan/?lang=fr")
            g, d, l, r, n, e = self.js("""(() => { const b = s => document.querySelector(s).getBoundingClientRect(), x = innerWidth > 800;
              const li = b('.art-s ol.al li'), s = getComputedStyle(document.querySelector('.art-s ol.al li'), '::before');
              return [x ? b('aside').right : 0, x ? b('.infobox').left : innerWidth, li.left, li.right, parseFloat(s.left), li.right - b('.art-s ol.al li .ls').right]; })()""")
            self.assertLessEqual(max(abs(g - l), abs(d - r)), 1, largeur)
            self.assertEqual([round(n), round(e)], [retrait, retrait], largeur)
            self.assertLessEqual(self.js("document.documentElement.scrollWidth - innerWidth"), 0)
            # discographie de base d'un sous-genre : même chose ; classement : jusqu'au bord de la page (cartes sur mobile)
            self.open("/subgenre/trip-hop/?lang=fr")
            g, d, l, r, t, e = self.js("""(() => { const b = s => document.querySelector(s).getBoundingClientRect(), x = innerWidth > 800, li = b('ol.al li');
              return [x ? b('aside').right : 0, x ? b('.infobox').left : innerWidth, li.left, li.right, b('ol.al li .al-t').left - li.left, li.right - b('ol.al li .ls').right]; })()""")
            self.assertLessEqual(max(abs(g - l), abs(d - r)), 1, largeur)
            self.assertEqual([round(t), round(e)], [retrait, retrait], largeur)
            self.assertLessEqual(self.js("document.documentElement.scrollWidth - innerWidth"), 0)
            if largeur > 800:
                for u, n in (("/family/jazz/?lang=fr", 3), ("/about/?lang=fr", 3), ("/api/?lang=fr", 2), ("/?lang=fr&country=BE&decade=1990", None)):
                    self.open(u)
                    ecarts = self.js("""[...document.querySelectorAll('#main .tbl, #main ol.al')].map(x => { const r = x.getBoundingClientRect();
                  return [r.left - document.querySelector('aside').getBoundingClientRect().right, document.documentElement.clientWidth - r.right].map(Math.round); })""")
                    self.assertEqual(len(ecarts), n or len(ecarts), u)
                    self.assertLessEqual(max(abs(v) for e in ecarts for v in e), 1, u)
                    self.assertLessEqual(self.js("document.documentElement.scrollWidth - innerWidth"), 0, u)
                self.open("/ranking/?lang=fr")
                g, d, e = self.js("""(() => { const b = s => document.querySelector(s).getBoundingClientRect(), r = b('table.rk tr:nth-child(2)');
                  return [r.left - b('aside').right, document.documentElement.clientWidth - r.right, r.right - b('table.rk tr:nth-child(2) .ls').right]; })()""")
                self.assertLessEqual(max(abs(g), abs(d)), 1)
                self.assertGreaterEqual(round(e), retrait)
                self.assertLessEqual(self.js("document.documentElement.scrollWidth - innerWidth"), 0)

    def test_graisses(self):
        # petits textes à 400 ou plus, sauf le fil d'ariane ; <b> à 600, nom du site à 400 ; bandeau d'accueil plus gras (800, 400, 600, lien 500)
        self.open("/?lang=fr")
        poids = lambda s: self.js(f"getComputedStyle(document.querySelector('{s}')).fontWeight")
        self.assertEqual([poids("body"), poids(".brand-t")], ["400", "400"])
        self.assertEqual([poids(s) for s in (".hero h2", ".hero p", ".hero .note b", ".hero .note a", ".hero .figs b", ".portal h4")], ["800", "400", "600", "500", "800", "700"])
        self.page.fill("#q", "rock")
        self.page.wait_for_selector("#sugg b")
        self.assertEqual([poids(f"#sugg .sg-{s}") for s in ("family b", "subgenre b", "artist a")], ["800", "600", "400"])
        for u in ("/", "/artist/the-beatles/", "/subgenre/trip-hop/?country=GB", "/ranking/", "/map/?country=BE"):
            self.open(u)
            fins = self.js("""[...document.querySelectorAll('body *')].filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.data.trim())
                && getComputedStyle(e).fontWeight < 400 && parseFloat(getComputedStyle(e).fontSize) < 16 && !e.closest('.crumb, script, style')).map(e => e.outerHTML.slice(0, 80)).slice(0, 5)""")
            self.assertEqual(fins, [], u)
        self.assertEqual(poids(".crumb"), "300")

    def test_en_tete_une_seule_hauteur(self):
        # recherche et boutons de l'en-tête : même hauteur, sur ordinateur et mobile
        for largeur in (1400, 390):
            self.page.set_viewport_size({"width": largeur, "height": 900})
            self.open("/?lang=fr")
            h = self.js("[...document.querySelectorAll('header #q, header .btn')].filter(e => e.offsetWidth).map(e => e.offsetHeight)")
            self.assertGreater(len(h), 4)
            self.assertEqual(set(h), {44}, largeur)

    def test_ligne_courante_des_menus_visible(self):
        # clair et sombre : la ligne courante se détache du fond du menu, et son texte gris reste lisible (4,5)
        p = self.page
        mesure = """e => { const c = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
          const rgb = s => { c.fillStyle = s; c.fillRect(0, 0, 1, 1); return [...c.getImageData(0, 0, 1, 1).data].slice(0, 3); };
          const lum = v => v.map(x => (x /= 255) <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4).reduce((t, x, i) => t + x * [.2126, .7152, .0722][i], 0);
          const ratio = (a, b) => { const [m, n] = [lum(rgb(a)), lum(rgb(b))].sort((x, y) => y - x); return (m + .05) / (n + .05); };
          const menu = getComputedStyle(e.closest('#sugg, .dd')).backgroundColor, ligne = getComputedStyle(e).backgroundColor;
          const gris = Object.assign(document.createElement('i'), { className: 'meta' }); e.append(gris);
          const r = [ratio(menu, ligne), ratio(getComputedStyle(gris).color, ligne)]; gris.remove(); return r; }"""
        for theme in ("light", "dark"):
            p.emulate_media(color_scheme=theme)
            self.open("/?lang=fr")
            p.fill("#q", "rock")
            p.locator("#sugg a").nth(2).wait_for()
            p.keyboard.press("ArrowDown")
            recherche = p.locator("#sugg a.on").evaluate(mesure)
            p.keyboard.press("Escape")
            p.locator(".ms input").first.click()
            option = p.locator(".ms .dd label").nth(2)
            option.hover()
            for nom, (fond, texte) in (("recherche", recherche), ("filtres", option.evaluate(mesure))):
                with self.subTest(theme=theme, liste=nom):
                    self.assertGreaterEqual(fond, 1.19)
                    self.assertGreaterEqual(texte, 4.5)

    def test_pastille_sans_icone_si_composition_non_verifiee(self):
        # Archive (composition non vérifiée) : pas de « ? » dans la pastille, l'icône des autres artistes reste
        p = self.page
        self.open("/artist/portishead/?lang=fr")
        self.assertEqual(self.js("compOf(A['archive'])"), "u")
        pastille = lambda i: p.locator("#simList li", has=p.locator(f'a[href="/artist/{i}/"]')).locator(".inline-ico:visible")
        expect(p.locator('#simList a[href="/artist/archive/"]')).to_be_visible()
        expect(pastille("archive")).to_have_count(0)
        expect(pastille("radiohead")).to_have_count(1)

    def test_fiche_artiste_sans_defilement_de_la_page(self):
        # ordinateur : repliée, la fiche tient dans l'écran ; dépliée, seule la partie albums et artistes proches défile
        p = self.page
        self.page.set_viewport_size({"width": 1280, "height": 900})  # assez étroit pour que la liste soit repliée
        self.open("/artist/the-beatles/?lang=fr")
        page = lambda: self.js("document.documentElement.scrollHeight - innerHeight")
        zone = lambda: self.js("(m => m.scrollHeight - m.clientHeight)(document.querySelector('.pg-main'))")
        p.wait_for_function("document.getElementById('dyn').textContent !== ''")
        self.assertLessEqual(page(), 0)
        self.assertLessEqual(zone(), 0)
        titre = lambda: p.locator(".art-s h3").nth(1).bounding_box()["y"]
        avant = titre()
        p.locator("#simList + button.all").click()  # les artistes s'affichent dessous, le titre ne remonte pas
        self.assertEqual(titre(), avant)
        p.locator("#simList + button.all").click()
        p.locator("#albMore").click()
        self.assertLessEqual(page(), 0)
        self.assertGreater(zone(), 0)
        p.set_viewport_size({"width": 1280, "height": 720})  # écran bas : l'infobox se resserre, la page ne défile pas
        p.wait_for_timeout(300)
        self.assertLessEqual(page(), 0)

    def test_fiche_artiste_filtree_sans_defilement_de_la_page(self):
        # « Filtres actifs » en tête de la zone qui défile (albums et artistes proches) : pas de défilement global
        p = self.page
        self.open("/artist/the-beatles/?country=GB&comp=m&lang=fr")
        p.wait_for_function("document.getElementById('dyn').textContent !== ''")
        expect(p.locator("#main .pg-main > .art-s:first-of-type > .filt:first-child")).to_contain_text("Filtres actifs")
        self.assertLessEqual(self.js("document.documentElement.scrollHeight - innerHeight"), 0)

    def test_pays_le_plus_long_sans_coupure(self):
        # « República Democrática del Congo », le plus long nom de pays, tient sur les 2 lignes réservées à l'origine
        self.open("/artist/papa-wemba/?lang=es")
        self.page.wait_for_function("document.getElementById('dyn').textContent !== ''")
        v = self.page.locator(".pg-info .infobox tr").nth(1).locator(".v")
        expect(v).to_contain_text("República Democrática del Congo")
        self.assertLessEqual(v.evaluate("e => e.scrollHeight - e.clientHeight"), 0)

    def test_informations_generales_identiques_entre_artistes(self):
        # 6 lignes toujours présentes, de même hauteur quels que soient les champs connus ; absents : mention grise
        p = self.page
        hauteurs = lambda: p.locator(".pg-info .infobox tr").evaluate_all("l => l.map(r => Math.round(r.getBoundingClientRect().height))")
        self.open("/artist/the-beatles/?lang=fr")
        p.wait_for_function("document.getElementById('dyn').textContent !== ''")
        beatles = hauteurs()
        self.assertEqual(len(beatles), 6)
        self.open("/artist/fief/?lang=fr")  # sans article Wikipédia ni année
        p.wait_for_function("document.getElementById('dyn').textContent !== ''")
        self.assertEqual(hauteurs(), beatles)
        expect(p.locator(".pg-info .infobox .na").first).to_have_text("Pas d’article Wikipédia")
        self.open("/artist/nick-drake/?lang=fr")  # sans groupe : ligne vide
        p.wait_for_function("document.getElementById('dyn').textContent !== ''")
        self.assertEqual(hauteurs(), beatles)
        self.open("/artist/bruce-springsteen/?lang=fr")  # genres sur 2 lignes : les marges cèdent, pas la hauteur
        p.wait_for_function("document.getElementById('dyn').textContent !== ''")
        self.assertEqual(hauteurs(), beatles)

    def test_groupe_ou_membres_en_sous_titre(self):
        # artiste solo : lien vers son groupe ; groupe : tous ses membres qui ont une fiche ; sinon ligne vide
        p = self.page
        bandeau = lambda: p.locator("#main .ph").evaluate("e => e.getBoundingClientRect().height")
        sous = p.locator("#main .ph > .sub-t")
        self.open("/artist/david-gilmour/?lang=fr")
        expect(sous).to_have_text(re.compile(r"^Groupe\s: Pink Floyd$"))
        hauteur = bandeau()
        sous.locator("a").click()
        expect(self.h2()).to_have_text("Pink Floyd")
        self.assertEqual(bandeau(), hauteur)
        self.assertEqual(set(sous.locator("a").all_text_contents()),
                         {"David Gilmour", "Roger Waters", "Syd Barrett"})
        self.open("/artist/nick-drake/?lang=fr")
        expect(sous).to_have_text("")
        self.assertEqual(bandeau(), hauteur)

    def test_informations_generales_sans_defilement_sur_ecran_bas(self):
        p = self.page
        for h in (580, 640, 700, 768):
            p.set_viewport_size({"width": 1300, "height": h})
            for a in ("the-beatles", "deep-purple", "david-gilmour", "fief", "bruce-springsteen"):
                self.open(f"/artist/{a}/?lang=fr")
                p.wait_for_function("document.getElementById('dyn').textContent !== ''")
                self.assertLessEqual(self.js("() => document.documentElement.scrollHeight - innerHeight"), 0, (a, h))

    def test_liens_des_familles_en_medium(self):
        # liens dans la couleur d'une famille en graisse medium, pastilles et informations générales comprises ; pas le fil d'Ariane
        # ni le pied de page
        poids = """() => [...document.querySelectorAll('#main a:not(.btn)')].filter(a => !a.closest('.crumb, .foot'))
          .map(a => getComputedStyle(a).fontWeight)"""
        for u in ("/artist/black-sabbath/", "/subgenre/doom-metal/", "/family/metal/", "/artist/the-beatles/", "/subgenre/trip-hop/", "/family/jazz/"):
            self.open(u + "?lang=fr")
            self.assertEqual(set(self.js(poids)), {"500"}, u)
        self.assertNotIn("500", self.js("[...document.querySelectorAll('#main :is(.crumb, .foot) a')].map(a => getComputedStyle(a).fontWeight)"))

    def test_titre_sans_cadre_apres_une_recherche(self):
        # Entrée dans la recherche : le titre de la fiche reçoit le focus (lecteurs d'écran), sans cadre autour
        p = self.page
        self.open("/?lang=fr")
        p.fill("#q", "portishead")
        p.wait_for_selector("#sugg a")
        p.keyboard.press("Enter")
        expect(self.h2()).to_have_text("Portishead")
        expect(self.h2()).to_be_focused()
        self.assertEqual(self.h2().evaluate("h => getComputedStyle(h).outlineStyle"), "none")

    def test_pluriel_sans_variables(self):
        # régression : T() sur une clé au pluriel sans { n } levait une TypeError
        self.open("/?lang=fr")
        self.assertEqual(self.js("T('common.n_artists', { n: 2 })"), "2 artistes")
        self.assertEqual(self.js("T('common.n_artists')"), "{n} artistes")

    def test_albums_les_plus_cites_editeurs_au_survol(self):
        # la liste des éditeurs (18 noms) allongeait l'en-tête : nombre de classements, éditeurs au survol
        p = self.page
        self.open("/family/jazz/?lang=fr")
        small = p.locator("#main h3", has_text="Albums les plus cités").locator("small")
        expect(small).to_have_text(re.compile(r"^· \d+ classements$"))
        self.assertIn("Jazzwise", small.get_attribute("title"))

    def test_au_hasard_sans_les_filtres(self):
        p = self.page
        self.open("/?lang=fr&comp=f")
        self.mark()
        p.click("#rnd")
        expect(p).to_have_url(re.compile(r"/artist/[^/?]+/\?lang=fr$"))
        expect(p.locator("#main .infobox")).to_be_visible()
        self.assertTrue(self.same_page())

    def test_titre_du_site_ramene_a_l_accueil_sans_filtres(self):
        p = self.page
        self.open("/artist/the-beatles/?lang=fr&ranked=1")
        p.click("#brand")
        expect(p).to_have_url(re.compile(r"/\?lang=fr$"))
        expect(p.locator("#main .hero")).to_be_visible()
        expect(p).to_have_title("Musica Incognita")

    def test_colonnes_de_l_accueil(self):
        # trois colonnes de 7, 8 et 7 familles ; deux : 12 et 10, coupées après la soul ; une seule : même ordre ; toujours le même écart
        a = ["rock", "hard-rock-heavy-metal-grunge", "metal", "punk", "blues", "jazz", "country-folk"]
        b, c = ["hip-hop-rap-rnb", "pop", "asian-pop", "french-chanson-pop", "soul-funk"], ["electronic", "drum-bass", "bass-music"]
        d = ["reggae-caribbean", "latin-america", "africa", "middle-east-maghreb-asia", "western-northern-europe", "eastern-europe-balkans", "experimental-soundtracks"]
        for w, attendu in ((1920, [a, b + c, d]), (1400, [a, b + c, d]), (1300, [a + b, c + d]), (1050, [a + b, c + d]), (900, [a + b + c + d]), (390, [a + b + c + d])):
            for lang in ("en", "fr"):
                with self.subTest(largeur=w, langue=lang):
                    self.page.set_viewport_size({"width": w, "height": 900})
                    self.open(f"/?lang={lang}")
                    cols = {}
                    for x, haut, bas, f in self.js("""[...document.querySelectorAll('.portal:not(.other)')].map(e => { const r = e.getBoundingClientRect();
                        return [Math.round(r.left), r.top, r.bottom, e.dataset.fam]; })"""):
                        cols.setdefault(x, []).append((haut, bas, f))
                    self.assertEqual([[f for _, _, f in cols[x]] for x in sorted(cols)], attendu)
                    self.assertEqual({round(n[0] - p[1]) for l in cols.values() for p, n in zip(l, l[1:])}, {16})
                    self.assertEqual(len({round(l[0][0]) for l in cols.values()}), 1)  # alignées en haut

    def test_tri_des_tuiles_de_l_accueil(self):
        # par famille (colonnes fixes) ; par artistes : du plus au moins fourni, ligne par ligne ; à égalité, le nombre de sous-genres tranche, puis l'ordre alphabétique
        p = self.page
        ordre = "[...document.querySelectorAll('.cols .portal:not(.other)')].map(e => e.dataset.fam)"
        # tuiles lues ligne par ligne : celles d'une ligne ont le même haut, puis de gauche à droite
        lues = "[...document.querySelectorAll('.cols .portal:not(.other)')].map(e => [e.dataset.fam, e.getBoundingClientRect()]).sort((a, b) => a[1].top - b[1].top || a[1].left - b[1].left).map(x => x[0])"
        attendu = """DB.families.map(f => [new Set(f.subs.flatMap(id => S[id].artists)).size, f.subs.length, f.name, f.id])
            .sort((a, b) => b[0] - a[0] || b[1] - a[1] || a[2].localeCompare(b[2], LANG)).map(x => x[3])"""
        # la tuile du site classique vient toujours en dernier
        dernier = "[...document.querySelectorAll('.portal')].at(-1).matches('.other')"
        tri = lambda v: p.locator(f'#homeSort [data-v="{v}"]')
        for w, colonnes in ((1400, 3), (1050, 2), (390, 1)):
            for lang in ("fr", "en"):
                with self.subTest(largeur=w, langue=lang):
                    p.set_viewport_size({"width": w, "height": 900})
                    self.open(f"/?lang={lang}")
                    expect(tri("family")).to_have_attribute("aria-pressed", "true")
                    famille = self.js(ordre)
                    tri("artists").click()
                    expect(tri("artists")).to_have_attribute("aria-pressed", "true")
                    expect(tri("family")).to_have_attribute("aria-pressed", "false")
                    self.assertEqual(self.js(lues), self.js(attendu))
                    self.assertEqual(self.js("new Set([...document.querySelectorAll('.portal:not(.other)')].map(e => Math.round(e.getBoundingClientRect().left))).size"), colonnes)
                    self.assertLessEqual(self.js("document.documentElement.scrollWidth"), w)
                    self.assertTrue(self.js(dernier))
                    tri("family").click()
                    self.assertEqual(self.js(ordre), famille)
                    self.assertTrue(self.js(dernier))
        # tuile dépliée : elle le reste quand on change de tri ; tri gardé au retour d'une famille
        p.locator(".portal[data-fam=rock] .all").click()
        tri("artists").click()
        expect(p.locator(".portal[data-fam=rock] .clip")).to_have_class(re.compile(r"\bopen\b"))
        p.click(".portal[data-fam=rock] h4 a")
        expect(p.locator("#homeSort")).to_have_count(0)
        p.go_back()
        expect(tri("artists")).to_have_attribute("aria-pressed", "true")
        self.assertEqual(self.js(ordre), self.js(attendu))

    def test_groupe_ou_membres_en_sous_titre(self):
        # régression : le sens venait du type de MusicBrainz (King Diamond y est un groupe, The Faces non)
        for a, texte in (("king-diamond", "Groupe : Mercyful Fate"), ("the-faces", "Membres en solo : Ronnie Wood, Rod Stewart"),
                         ("the-beatles", "Membres en solo : George Harrison, John Lennon, Ringo Starr, Paul McCartney"), ("ronnie-wood", "The Faces")):
            with self.subTest(artiste=a):
                self.open(f"/artist/{a}/?lang=fr")
                expect(self.page.locator(".ph .sub-t")).to_contain_text(texte)

    def test_langues_de_wikipedia_hors_norme(self):
        # régression : un code refusé par Intl (zh-yue) empêchait d'afficher la fiche
        self.open("/?lang=fr")
        self.assertEqual(self.js("['zh-yue', 'ko', 'x!'].map(wikiLang)"), ["cantonais", "coréen", "x!"])
        self.js("PACK.wiki[DB.artists.indexOf(A['the-beatles'])] = ['zh-yue', '披頭四'], go('#/artist/the-beatles')")
        lien = self.page.locator('.infobox a[hreflang="yue"]')
        expect(lien).to_have_attribute("href", re.compile(r"^https://zh-yue\.wikipedia\.org/wiki/"))

    def test_logo_centre_sur_la_colonne_des_filtres(self):
        # logo et nom du site au milieu de la colonne ouverte ; ils ne bougent pas quand on la replie
        p = self.page
        for largeur in (1400, 820):
            p.set_viewport_size({"width": largeur, "height": 900})
            self.open("/?lang=fr")
            logo, colonne = p.locator("#brand").bounding_box(), p.locator("#side").bounding_box()
            self.assertAlmostEqual(logo["x"] + logo["width"] / 2, colonne["x"] + colonne["width"] / 2, delta=1)
            p.click("#burger")
            expect(p.locator("body")).to_have_class(re.compile(r"\bside-off\b"))
            self.assertEqual(p.locator("#brand").bounding_box(), logo)
            p.click("#burger")

    def test_colonne_repliable_et_memorisee(self):
        p, burger = self.page, self.page.locator("#burger")
        self.open("/?lang=fr")
        expect(burger).to_have_attribute("aria-expanded", "true")
        burger.click()
        expect(p.locator("body")).to_have_class(re.compile(r"\bside-off\b"))
        expect(burger).to_have_attribute("aria-expanded", "false")
        p.reload()
        expect(p.locator("body")).to_have_class(re.compile(r"\bside-off\b"))
        # repliée : la colonne devient un rail étroit qui ne garde que le bouton
        expect(p.locator("#side .side-main")).to_be_hidden()
        self.assertLess(p.locator("#side").bounding_box()["width"], 100)
        burger.click()
        expect(p.locator("body")).not_to_have_class(re.compile(r"\bside-off\b"))
        expect(p.locator("#fCountry")).to_be_visible()

    def test_titres_d_onglet(self):
        for path, title in (("/?lang=fr", "Musica Incognita"), ("/ranking/?lang=fr", "Classement des albums - Musica Incognita"),
                            ("/about/?lang=fr", "À propos - Musica Incognita"), ("/api/?lang=en", "API - Musica Incognita"),
                            ("/family/rock/?lang=en", "Rock - Musica Incognita"), ("/?lang=en&comp=nb", "Filtered search - Musica Incognita")):
            with self.subTest(path=path):
                self.open(path)
                expect(self.page).to_have_title(title)


class NavigateurEnAnglais(PageTest):
    locale = "en-US"

    def test_anglais_par_defaut(self):
        self.open("/")
        expect(self.page.locator("html")).to_have_attribute("lang", "en")
        expect(self.page.locator("#rank")).to_contain_text("Album ranking")


if __name__ == "__main__":
    unittest.main()
