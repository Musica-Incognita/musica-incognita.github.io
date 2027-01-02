"""Header and column: “Settings” menu (language, theme), random, back to the home page, collapsible column, tab titles."""
import json
import re
import unittest

from shared import PageTest, expect


class Interface(PageTest):
    def test_browser_language_then_change_without_reload(self):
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
        # choice remembered
        p.reload()
        expect(p.locator("html")).to_have_attribute("lang", "en")

    def test_language_in_the_address_kept_up_to_date(self):
        p = self.page
        self.open("/ranking/?lang=fr")
        self.choose_lang("en")
        expect(p).to_have_url(re.compile(r"/ranking/\?lang=en$"))
        expect(p).to_have_title("Album ranking - Musica Incognita")

    def test_chosen_theme_and_browser_bar(self):
        # regression: the <meta name="theme-color"> tags stayed those of the system after a choice with the button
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
        # automatic: no theme imposed or remembered any more, the system's colours come back
        theme("auto").click()
        expect(html).not_to_have_attribute("data-theme", re.compile("."))
        self.assertEqual(metas.evaluate_all("l => l.map(m => m.content)"), ["#eeeeee", "#121214"])
        self.assertIsNone(p.evaluate("localStorage.getItem('mi-theme')"))

    def test_rainbow_rule_copied(self):
        # --rainbow is computed by families.js from the families' colours and copied into the :root of style.css for what is
        # shown before app.js and for the catalogue: the two must stay equal
        p = self.page
        self.open("/")
        css = p.evaluate("fetch([...document.styleSheets].find(s => s.href && s.href.includes('app.css')).href).then(r => r.text())")
        copied = re.search(r"--rainbow:([^;]+);", css).group(1)
        computed = re.search(r"--rainbow:([^}]+)\}", p.evaluate("document.getElementById('fam-colors').textContent")).group(1)
        self.assertEqual(copied, computed)

    def test_band_in_the_home_page_colours_except_families(self):
        p = self.page
        for path, fam in (("/ranking/", False), ("/map/", False), ("/about/", False), ("/family/rock/", True),
                          ("/subgenre/british-invasion/", True), ("/artist/the-beatles/", True)):
            self.open(path + "?lang=fr")
            self.assertEqual(p.locator(".ph").evaluate("e => e.classList.contains('fam')"), fam, path)
        self.open("/inexistant/")
        self.assertEqual(p.locator(".ph").evaluate("e => getComputedStyle(e).borderImageSource.startsWith('linear-gradient')"), True)

    def test_home_band_collapsed(self):
        # triangle: collapses to the figures or expands; choice remembered, the same as in the settings
        p = self.page
        for size in ({"width": 1280, "height": 800}, {"width": 390, "height": 660}):
            with self.subTest(**size):
                p.set_viewport_size(size)
                self.open("/?lang=fr")
                tgl, text, figures = p.locator("#heroTgl"), p.locator("#heroT"), p.locator(".figs b").first
                rule = lambda: self.js("document.querySelector('#herosw .on').dataset.v")
                expect(text).to_be_visible()
                expect(tgl).to_have_attribute("aria-expanded", "true")
                expect(tgl).to_have_attribute("aria-label", "Masquer la présentation")
                self.assertEqual(rule(), "on")
                top = self.js("document.querySelector('.cols').getBoundingClientRect().top")
                tgl.click()
                expect(text).to_be_hidden()
                expect(figures).to_be_in_viewport()
                expect(tgl).to_have_attribute("aria-expanded", "false")
                expect(tgl).to_have_attribute("aria-label", "Afficher la présentation")
                self.assertLess(self.js("document.querySelector('.cols').getBoundingClientRect().top"), top - 150)
                self.assertEqual(rule(), "off")
                # kept on reload, on a change of language and on return to the home page
                p.reload()
                expect(figures).to_be_visible()
                expect(text).to_be_hidden()
                p.click("#rank")
                expect(p).to_have_url(re.compile("/ranking/"))
                p.click("#brand")
                expect(figures).to_be_visible()
                expect(text).to_be_hidden()
                expect(p.locator(".figs")).to_be_focused()
                # settings
                self.choose_lang("en", close=False)
                expect(text).to_be_hidden()
                p.click('#herosw [data-v="on"]')
                expect(text).to_be_visible()
                expect(tgl).to_have_attribute("aria-expanded", "true")
                p.keyboard.press("Escape")
                self.assertIsNone(self.js("localStorage.getItem('mi-hero')"))
        # triangle at the top right of the band, touching neither the title nor the figures, expanded or collapsed
        for lang in ("en", "es", "fr"):
            for w in (1280, 800, 390, 320):
                p.set_viewport_size({"width": w, "height": 660})
                self.open(f"/?lang={lang}")
                for collapsed in (False, True):
                    with self.subTest(lang=lang, width=w, collapsed=collapsed):
                        if collapsed:
                            self.js("document.querySelector('#herosw [data-v=off]').click()")
                            p.wait_for_function("document.querySelector('#heroT').hidden")
                        right, top, key = self.js("""(() => { const r = e => e.getBoundingClientRect(), t = r(document.querySelector('#heroTgl svg')), g = document.createRange();
                          return [innerWidth - r(document.querySelector('#heroTgl')).right, r(document.querySelector('#heroTgl')).top - r(document.querySelector('header')).bottom,
                            [...document.querySelectorAll('.hero h2, .figs b')].some(e => { g.selectNodeContents(e); return [...g.getClientRects()].some(x => x.right > t.left && x.left < t.right && x.bottom > t.top && x.top < t.bottom); })]; })()""")
                        self.assertEqual([round(right), round(top), key], [4, 4, False])
                self.js("localStorage.removeItem('mi-hero')")
        p.set_viewport_size({"width": 390, "height": 660})
        self.open("/?lang=fr")
        # mobile, scrolling down: only the figures stay; the triangle goes back to the top, expanded
        self.js("scrollTo(0, 1500)")
        expect(tgl).to_have_attribute("aria-expanded", "false")
        self.assertEqual(rule(), "on")
        tgl.click()
        p.wait_for_function("scrollY === 0")
        expect(text).to_be_visible()
        expect(tgl).to_have_attribute("aria-expanded", "true")
        # without animation if the user reduces them
        p.emulate_media(reduced_motion="reduce")
        self.assertTrue(self.js("(() => { document.querySelector('#heroTgl').click(); return document.querySelector('#heroT').hidden; })()"))

    def test_settings_menu(self):
        p, menu, btn = self.page, self.page.locator("#setmenu"), self.page.locator("#settings")
        self.open("/?lang=fr")
        expect(menu).to_be_hidden()
        expect(btn).to_have_attribute("aria-label", "Paramètres")
        btn.click()
        expect(menu).to_be_visible()
        expect(btn).to_have_attribute("aria-expanded", "true")
        expect(p.locator("#set-title")).to_have_text("Paramètres")
        expect(menu).to_have_attribute("aria-labelledby", "set-title")
        # a choice does not close it (several settings in a row); Esc closes it and gives the focus back to the button
        self.choose_lang("en", close=False)
        expect(menu).to_be_visible()
        expect(btn).to_have_attribute("aria-label", "Settings")
        p.keyboard.press("Escape")
        expect(menu).to_be_hidden()
        expect(btn).to_be_focused()
        expect(btn).to_have_attribute("aria-expanded", "false")
        # a click on the veil closes it
        btn.click()
        p.mouse.click(300, 500)
        expect(menu).to_be_hidden()
        # version number, and “About”, which closes the menu when changing page
        btn.click()
        expect(p.locator("#setver")).to_have_text(re.compile(r"^Version \d+\.\d+\.\d+$"))
        p.click("#setmenu a[href='/about/']")
        expect(p).to_have_url(re.compile(r"/about/"))
        expect(menu).to_be_hidden()
        # with the keyboard: Enter opens it and puts the focus on “Close”, then Tab to the settings
        btn.focus()
        p.keyboard.press("Enter")
        expect(p.locator("#setclose")).to_be_focused()
        p.keyboard.press("Tab")
        expect(p.locator('#themesw button[data-t="auto"]')).to_be_focused()

    def test_star_shows_the_rankings_of_the_album(self):
        p = self.page
        self.open("/artist/the-beatles/?lang=fr")
        star, row = p.locator("ol.al button.star").first, p.locator("ol.al .al-c").first
        # rankings hidden at first; names of the rankings when the star is hovered
        expect(row).to_be_hidden()
        expect(star).to_have_attribute("aria-expanded", "false")
        self.assertIn("Rolling Stone", star.get_attribute("title"))
        star.click()
        expect(row).to_be_visible()
        expect(row.locator(".tag.c").first).to_be_visible()
        expect(star).to_have_attribute("aria-expanded", "true")
        expect(star).to_have_attribute("aria-label", "Masquer les classements de l’album")
        # the other albums stay collapsed; second click: hidden
        expect(p.locator("ol.al .al-c").nth(1)).to_be_hidden()
        star.click()
        expect(row).to_be_hidden()

    def test_star_shows_the_rankings_in_the_core_discography(self):
        # subgenre page: same star, rankings between the title of the album and its artist, still right once sorted
        p = self.page
        self.open("/subgenre/bossa-nova/?lang=fr")
        album = p.locator("#discList > li", has_text="Getz/Gilberto")
        star, row = album.locator("button.star"), album.locator(".al-c")
        for order in ("rec", "old"):
            with self.subTest(order=order):
                p.click(f'#discSort [data-v="{order}"]')
                expect(row).to_be_hidden()
                star.click()
                expect(row.locator(".tag.c").first).to_be_visible()
                expect(p.locator("#discList .al-c:visible")).to_have_count(1)
                expect(star).to_have_attribute("aria-expanded", "true")
                title, badges, artist = (album.locator(s).bounding_box() for s in (".al-t", ".al-c", ".al-s a"))
                self.assertLessEqual(title["y"] + title["height"], badges["y"])
                self.assertLessEqual(badges["y"] + badges["height"], artist["y"])
                star.click()
                expect(row).to_be_hidden()

    def test_albums_collapsed_from_five(self):
        # 5 albums or more: 3 shown, “Show more” reveals the others; 4 or fewer: all of them, without a button
        p = self.page
        self.open("/artist/the-beatles/?lang=fr")
        albums, button = p.locator("ol.al > li:visible"), p.locator("#albMore")
        expect(albums).to_have_count(3)
        expect(button).to_have_text("Afficher plus (5 albums)")
        button.click()
        expect(albums).to_have_count(8)
        expect(button).to_have_attribute("aria-expanded", "true")
        expect(button).to_have_text("Réduire")
        button.click()
        expect(albums).to_have_count(3)
        # no line below the last visible row: the 3rd when collapsed, the 8th when expanded
        lines = lambda: albums.evaluate_all("l => l.map(e => getComputedStyle(e).borderBottomWidth)")
        self.assertEqual(lines(), ["1px", "1px", "0px"])
        button.click()
        self.assertEqual(lines()[-2:], ["1px", "0px"])
        button.click()
        self.open("/artist/pixies/?lang=fr")
        expect(p.locator("ol.al > li:visible")).to_have_count(4)
        expect(p.locator("#albMore")).to_have_count(0)

    def test_core_discography_collapsed_and_sorted(self):
        # subgenre page: 10 albums, “Show more” reveals the others; recommended order, by ascending or descending date
        p = self.page
        self.open("/subgenre/shoegaze/?lang=fr")
        all_, albums, button = p.locator("#discList > li"), p.locator("#discList > li:visible"), p.locator("#discMore")
        sort = lambda v: p.locator(f'#discSort [data-v="{v}"]')
        names = lambda: p.locator("#discList > li .al-s a").all_text_contents()
        years = lambda: [int(y) for y in all_.evaluate_all("l => l.map(e => e.dataset.y)")]
        total = all_.count()
        self.assertGreater(total, 11)
        expect(albums).to_have_count(10)
        expect(button).to_have_text(f"Afficher plus ({total - 10} albums)")
        expect(sort("rec")).to_have_attribute("aria-pressed", "true")
        recommended = names()
        self.assertEqual(recommended, self.js("S['shoegaze'].artists.map(x => A[x].name)"))
        sort("old").click()
        self.assertEqual(years(), sorted(years()))
        expect(sort("old")).to_have_attribute("aria-pressed", "true")
        expect(sort("rec")).to_have_attribute("aria-pressed", "false")
        expect(albums).to_have_count(10)  # still collapsed: the 10 oldest
        self.assertEqual([i for i, v in enumerate(all_.evaluate_all("l => l.map(e => !e.hidden)")) if v], list(range(10)))
        sort("new").click()
        self.assertEqual(years(), sorted(years(), reverse=True))
        button.click()
        expect(albums).to_have_count(total)
        expect(button).to_have_text("Réduire")
        # order and expanded list kept on return from a page
        p.locator("#discList > li .al-s a").last.click()
        expect(p.locator("#albMore, .art-s").first).to_be_visible()
        p.go_back()
        expect(albums).to_have_count(total)
        expect(sort("new")).to_have_attribute("aria-pressed", "true")
        sort("rec").click()
        self.assertEqual(names(), recommended)
        button.click()
        expect(albums).to_have_count(10)

    def test_short_core_discography_without_button(self):
        # never “Show more” for a single hidden album: 11 albums or fewer, all shown
        p = self.page
        for sub in self.js_subgenres(lambda n: n in (10, 11)):
            self.open(f"/subgenre/{sub}/?lang=fr")
            expect(p.locator("#discList > li[hidden]")).to_have_count(0)
            expect(p.locator("#discMore")).to_have_count(0)

    def js_subgenres(self, keep):
        """One subgenre for each number of artists accepted by “keep”."""
        self.open("/?lang=fr")
        sizes = self.js("Object.values(S).map(s => [s.id, s.artists.length])")
        return {n: s for s, n in sizes if keep(n)}.values()

    def test_home_tiles_sorted_by_number_of_artists(self):
        # from most to least filled; on a tie, in alphabetical order in the language shown
        for lang in ("fr", "en"):
            self.open(f"/?lang={lang}")
            tiles = self.js("""[...document.querySelectorAll('.portal:not(.other)')].map(t => [...t.querySelectorAll('.clip li')].map(l => [+l.querySelector('small').textContent, l.querySelector('a').textContent]))""")
            self.assertEqual(len(tiles), self.js("DB.families.length"))
            # below the name: subgenres and artists (each counted once), as in the band of the family's page
            texts = self.js("[...document.querySelectorAll('.portal:not(.other) h3 span')].map(e => e.textContent)")
            expected_all = self.js("[...document.querySelectorAll('.portal:not(.other)')].map(t => { const f = DB.families.find(x => x.id === t.dataset.fam); return [f.subs.length, new Set(f.subs.flatMap(id => S[id].artists)).size]; })")
            self.assertEqual([[int(n) for n in re.findall(r"\d+", t)] for t in texts], expected_all)
            self.assertIn({"en": "subgenres", "es": "subgéneros", "fr": "sous-genres"}[lang], texts[0])
            for t in tiles:
                self.assertEqual(t, self.js(f"({json.dumps(t)}).sort((x, y) => y[0] - x[0] || x[1].localeCompare(y[1], '{lang}'))"))
        self.assertEqual(len({n for t in tiles for n, _ in t}) > 5, True)

    def test_icon_of_every_family(self):
        # one icon per tile, different from one family to the next, to the left of the name without covering it; desktop and mobile
        for width in (1400, 360):
            self.page.set_viewport_size({"width": width, "height": 900})
            self.open("/")
            icons = self.js("""[...document.querySelectorAll('.portal:not(.other) h3 a')].map(a => { const i = a.querySelector('svg'), t = a.querySelector('span').getBoundingClientRect(), r = i.getBoundingClientRect();
                return [i.innerHTML, r.width > 0 && r.right < t.left && a.scrollWidth <= a.clientWidth]; })""")
            self.assertEqual(len({d for d, _ in icons}), self.js("DB.families.length"))
            self.assertTrue(all(ok for _, ok in icons))

    def test_home_tiles_on_three_lines(self):
        # three whole lines visible before “Show all”; no button when everything fits; desktop and mobile
        p = self.page
        for width in (1400, 390):
            p.set_viewport_size({"width": width, "height": 900})
            self.open("/?lang=fr")
            p.evaluate("document.fonts.ready.then(() => 1)")
            for fam, rows, whole, cut, button in self.js("""[...document.querySelectorAll('.portal:not(.other)')].map(t => {
                  const c = t.querySelector('.clip'), bottom = c.getBoundingClientRect().bottom, li = [...c.querySelectorAll('li')],
                    tops = [...new Set(li.map(l => l.offsetTop))].sort((x, y) => x - y), l = tops.map(y => li.find(e => e.offsetTop === y).querySelector('a').getBoundingClientRect());
                  return [t.dataset.fam, tops.length, l.filter(r => r.bottom <= bottom + 1).length, l.filter(r => r.top < bottom - 1 && r.bottom > bottom + 1).length, !!t.querySelector('.all')]; })"""):
                with self.subTest(family=fam, width=width):
                    self.assertEqual((whole, cut, button), (min(rows, 3), 0, rows > 3))

    def test_never_show_more_for_a_single_artist(self):
        # 3 lines and a single hidden artist: collapsed to 2 lines, the rest behind “Show more”
        p = self.page
        p.set_viewport_size({"width": 1090, "height": 900})  # 2 columns, 7 artists: the last one would be alone on the 4th line
        self.open("/artist/david-bowie/?country=GB&comp=m&lang=fr")
        list_, button = p.locator("#simList"), p.locator("#simList + button.all")
        self.assertEqual(list_.locator("li").count(), 7, "the case needs an artist with 7 related artists")
        expect(button).to_be_visible()
        expect(button).not_to_have_text("Afficher plus (1 artiste)")
        self.assertEqual(list_.evaluate("u => new Set([...u.children].filter(l => !l.hidden).map(l => l.offsetTop)).size"), 2)

    def test_family_genres_collapsed_to_three_lines(self):
        # subgenre page: the family's other genres as pills, collapsed to 3 lines, expandable and collapsible
        p = self.page
        self.open("/subgenre/british-invasion/?lang=fr")
        expect(p.get_by_role("heading", name="Autres genres de la famille Rock")).to_be_visible()
        expect(p.get_by_text("Dans la famille")).to_have_count(0)
        list_, button = p.locator("#famList"), p.locator("#famList + button.all")
        total, visible = list_.locator("li").count(), list_.locator("li:visible").count()
        self.assertLessEqual(list_.evaluate("u => new Set([...u.children].filter(l => !l.hidden).map(l => l.offsetTop)).size"), 3)
        self.assertLess(visible, total)
        expect(button).to_have_text(f"Afficher plus ({total - visible} sous-genres)")
        button.click()
        expect(list_.locator("li:visible")).to_have_count(total)
        button.click()
        expect(list_.locator("li:visible")).to_have_count(visible)
        # aligned with their title, same margin on the right up to the information column
        g, d, title = self.js("""(() => { const r = s => document.querySelector(s).getBoundingClientRect(), u = r('#famList');
          return [u.left - r('aside').right, r('.infobox').left - u.right, u.left - document.querySelector('#famList').previousElementSibling.getBoundingClientRect().left]; })()""")
        self.assertLessEqual(abs(g - d), 1)
        self.assertLessEqual(abs(title), 1)

    def test_related_artists_collapsed_to_three_lines(self):
        # editorial links and same scene in a single list, collapsed to 3 lines; “Show more” reveals the rest
        p = self.page
        self.page.set_viewport_size({"width": 1280, "height": 900})  # narrow enough for the list to be collapsed
        self.open("/artist/the-beatles/?lang=fr")
        list_, button = p.locator("#simList"), p.locator("#simList + button.all")
        rows = lambda: list_.evaluate("u => new Set([...u.children].filter(l => !l.hidden).map(l => l.offsetTop)).size")
        total = list_.locator("li").count()
        visible = list_.locator("li:visible").count()
        self.assertLessEqual(rows(), 3)
        self.assertLess(visible, total)
        expect(button).to_have_text(f"Afficher plus ({total - visible} artistes)")
        expect(list_.locator("li").first.locator(".flag")).to_have_count(1)
        button.click()
        expect(list_.locator("li:visible")).to_have_count(total)
        expect(button).to_have_text("Réduire")
        button.click()
        expect(list_.locator("li:visible")).to_have_count(visible)

    def test_related_artists_on_two_lines(self):
        # pills at their own width, genre below the name, nothing cut; fixed spacing, lines aligned on the left with the title;
        # same margin on the left and right of the list
        p = self.page
        p.set_viewport_size({"width": 1280, "height": 900})
        self.open("/artist/bob-dylan/?lang=fr")
        p.locator("#simList + button.all").click()
        self.js("document.fonts.ready.then(() => new Promise(r => setTimeout(r, 100)))")
        l = self.js("""[...document.querySelectorAll('#simList li')].map(e => { const r = e.getBoundingClientRect(), g = e.querySelector('small').getBoundingClientRect(),
          a = e.querySelector('a').getBoundingClientRect(); return { x: r.left, d: r.right, y: r.top, below: g.top >= a.bottom - 4, left: Math.abs(g.left - a.left) < 1,
          cut: [e, e.querySelector('small')].some(x => x.scrollWidth > x.clientWidth) }; })""")
        self.assertTrue(all(x["below"] and x["left"] and not x["cut"] for x in l))
        self.assertEqual({round(b["x"] - a["d"]) for a, b in zip(l, l[1:]) if a["y"] == b["y"]}, {8})
        left, right, title = self.js("""(() => { const r = e => e.getBoundingClientRect(), u = document.querySelector('#simList'), z = document.querySelector('#main .ph');
          return [r(u).left - r(z).left, r(document.querySelector('.pg-main')).right - r(u).right, r(u.previousElementSibling).left - r(z).left]; })()""")
        self.assertAlmostEqual(left, title, delta=1)
        self.assertAlmostEqual(left, right, delta=1)
        self.assertEqual({round(x["x"]) for x in l if x["y"] != l[0]["y"]} & {round(l[0]["x"])}, {round(l[0]["x"])})

    def test_header_buttons(self):
        # desktop: the four buttons all have their text or none; mobile: logo and search, then six pills of the same width, 8 px apart (4 on a very small screen)
        p = self.page
        for lang in ("en", "es", "fr"):
            for w in (1600, 1251, 1250, 1100, 1001):
                with self.subTest(lang=lang, width=w):
                    p.set_viewport_size({"width": w, "height": 800})
                    self.open(f"/?lang={lang}")
                    texts = self.js("['#rnd', '#rank', '#mapbtn', '#graphbtn'].map(s => [...document.querySelectorAll(s + ' span:not(.star)')].some(e => e.offsetWidth > 0))")
                    self.assertEqual(texts, [w > 1250] * 4)
                    self.assertEqual(self.js("[document.documentElement.scrollWidth - innerWidth, new Set([...document.querySelectorAll('header>:is(.btn:not(.skip),.searchwrap)')].filter(e => e.offsetWidth).map(e => Math.round(e.getBoundingClientRect().top))).size]"), [0, 1])
            for w in (1000, 820, 390, 360, 320):
                with self.subTest(lang=lang, width=w):
                    p.set_viewport_size({"width": w, "height": 800})
                    self.open(f"/?lang={lang}")
                    b, r, logo, overflow = self.js("""(() => { const r = e => { const x = document.querySelector(e).getBoundingClientRect(); return [x.left, x.right, x.top, x.bottom, x.width, x.height]; };
                      return [['#menu', '#rnd', '#rank', '#mapbtn', '#graphbtn', '#settings'].map(r), r('#q'), r('#brand'), document.documentElement.scrollWidth - innerWidth]; })()""")
                    self.assertEqual(overflow, 0)
                    self.assertEqual({(round(x[2]), round(x[5])) for x in b}, {(round(b[0][2]), 44)})
                    self.assertAlmostEqual(min(x[4] for x in b), max(x[4] for x in b), delta=.1)
                    self.assertGreaterEqual(b[0][4], 44)
                    gaps = [y[0] - x[1] for x, y in zip(b, b[1:])]
                    for e in gaps:
                        self.assertAlmostEqual(e, 4 if w <= 360 else 8, delta=.1)
                    self.assertEqual([round(b[0][0]), round(b[-1][1])], [12, w - 12])
                    # same space above the search, between the two rows and below the pills
                    bottom = self.js("document.querySelector('header').getBoundingClientRect().bottom")
                    self.assertEqual([round(x, 1) for x in (r[2], b[0][2] - r[3], bottom - b[0][3])], [15, 15, 15])
                    self.assertGreaterEqual(r[0], logo[1])
                    self.assertLess(logo[2], r[3])
        self.assertEqual(self.js("getComputedStyle(document.querySelector('#rank .star')).color"), self.js("getComputedStyle(document.querySelector('#mapbtn')).color"))

    def test_settings_choices_of_the_same_size(self):
        # theme, language, listening: same width, height and alignment in every language; no text cut or overlapped;
        # all the buttons (hence the chosen pill) of the same size, with at least 4 px around the longest text; menu within the screen
        for width in (1280, 390, 320):
            self.page.set_viewport_size({"width": width, "height": 800})
            sizes, buttons = set(), set()
            for lang in ("en", "es", "fr"):
                self.open(f"/?lang={lang}")
                self.page.click("#settings")
                choice = self.js("[...document.querySelectorAll('.setrow>:is(.lsw,select)')].map(e => { const r = e.getBoundingClientRect(); return [r.width, r.height, r.x - e.closest('.setmenu').getBoundingClientRect().x].map(Math.round); })")
                self.assertEqual(len(choice), 4)
                b = self.js("""[...document.querySelectorAll('.setrow .lsw button')].map(e => { const r = document.createRange(), c = e.getBoundingClientRect();
                  r.selectNodeContents(e); return [c.width.toFixed(1), c.height.toFixed(1), (c.width - r.getBoundingClientRect().width) / 2 >= 4, e.parentElement.children.length]; })""")
                buttons |= {tuple(x) for x in b}
                self.assertGreaterEqual(self.js("document.querySelector('.setmenu').getBoundingClientRect().left"), 0)
                sizes |= {tuple(c) for c in choice}
                self.assertEqual(self.js("""[...document.querySelectorAll('.setrow .lsw, .setrow .lsw button, .setrow>span')].filter(e => e.scrollWidth > e.clientWidth + 1
                  || (e.matches('span') && (a => b => a.right > b.left && a.bottom > b.top)(e.getBoundingClientRect())(e.nextElementSibling.getBoundingClientRect()))).map(e => e.textContent)"""), [], lang)
            self.assertEqual(len(sizes), 1, sizes)
            self.assertEqual([sorted(x[3] for x in buttons), all(x[2] for x in buttons)], [[2, 3], True], buttons)  # thirds; halves (home page)

    def test_back_to_top(self):
        # every page, desktop and mobile: hidden at the top, visible after half a screen; goes back to the top, focus on the title;
        # at the end of the page, it covers neither the content nor the footer links
        p = self.page
        for size in ({"width": 1280, "height": 600}, {"width": 390, "height": 600}):
            p.set_viewport_size(size)
            for u in ("/", "/family/jazz/", "/subgenre/trip-hop/", "/artist/the-beatles/", "/ranking/", "/map/", "/about/", "/api/", "/?country=BE"):
                with self.subTest(page=u, width=size["width"]):
                    self.open(f"{u}{'&' if '?' in u else '?'}lang=fr")
                    button = p.locator("#toTop")
                    expect(button).to_be_hidden()
                    if u.startswith("/artist") and size["width"] > 1000:  # only the central part scrolls, once the lists are expanded
                        p.click("#albMore")
                        self.js("document.querySelector('.pg-main').scrollTo(0, 9999)")
                        if self.js("document.querySelector('.pg-main').scrollTop <= innerHeight / 2"):
                            continue
                    else:
                        self.js("scrollTo(0, innerHeight / 2 - 10)")
                        expect(button).to_be_hidden()
                        self.js("scrollTo(0, document.documentElement.scrollHeight)")
                    expect(button).to_be_visible()
                    expect(button).to_have_attribute("aria-label", "Remonter en haut de la page")
                    self.assertEqual(self.js("""(() => { const b = document.querySelector('#toTop').getBoundingClientRect();
                      return [...document.querySelectorAll('.foot a, .foot div, .pg-main a, .pg-main button, .w>.tbl a, .w>.tbl button, .pager button')].filter(e => { const r = e.getBoundingClientRect();
                        return r.width && r.left < b.right && r.right > b.left && r.top < b.bottom && r.bottom > b.top; }).map(e => e.textContent); })()"""), [])
                    button.click()
                    p.wait_for_function("Math.max(scrollY, document.querySelector('.pg-main')?.scrollTop || 0) === 0")
                    expect(p.locator("#main h2").first).to_be_focused()
                    expect(button).to_be_hidden()

    def test_whole_pill_clickable(self):
        # a click on the edge of the pill, far from the link, opens the page; artist page, subgenre and map
        p = self.page
        for u, pill in (("/artist/portishead/", "#simList li"), ("/subgenre/trip-hop/", "#famList li"), ("/map/?country=BE", "#main ul.inl li")):
            self.open(u)
            li = p.locator(pill).first
            href, b = li.locator("a").get_attribute("href"), li.bounding_box()
            li.click(position={"x": b["width"] - 6, "y": b["height"] / 2})
            p.wait_for_url(lambda x: href.split("?")[0] in x)

    def test_key_artists_collapsed(self):
        # family page: 10 key artists, “Show all” reveals the others; also as cards on mobile
        p = self.page
        for width in (1400, 390):
            p.set_viewport_size({"width": width, "height": 900})
            self.open("/family/jazz/?lang=fr")
            rows, button = p.locator("#main .tbl").first.locator("tr:has(td):visible"), p.locator("#famMore")
            expect(rows).to_have_count(10)
            expect(button).to_have_text("Afficher tout")
            button.click()
            expect(rows).to_have_count(25)
            expect(button).to_have_text("Réduire")
            expect(button).to_have_attribute("aria-expanded", "true")
            button.click()
            expect(rows).to_have_count(10)
            expect(button).to_be_in_viewport()

    def test_lists_limited_on_a_large_screen(self):
        # the listening links stay close to the titles; the information column takes the rest, up to the edge, its labels as wide as on a smaller screen
        js = """(() => { const b = s => document.querySelector(s)?.getBoundingClientRect(), l = b('#main :is(ol.al,.wl)'), i = b('.pg-info'), th = b('.infobox th');
          return [l.width, i && Math.abs(i.left - l.right), i && Math.abs(document.documentElement.clientWidth - i.right), th && th.width, document.documentElement.scrollWidth - innerWidth]; })()"""
        for u in ("/artist/the-beatles/", "/subgenre/british-invasion/", "/family/rock/", "/classical/family/opera/", "/classical/composer/clara-schumann/",
                  "/classical/work/wolfgang-amadeus-mozart-requiem-in-d-minor/"):
            labels = set()
            for w in (1400, 1920, 2560):
                with self.subTest(page=u, width=w):
                    self.page.set_viewport_size({"width": w, "height": 1000})
                    self.open(u + "?lang=fr")
                    width, gap, edge, label, overflow = self.js(js)
                    self.assertLessEqual(width, 1101 if w > 1600 else 1121)  # family at 1400: up to the edge, no narrow strip left
                    self.assertEqual(overflow, 0)
                    if gap is not None:
                        self.assertLessEqual(max(gap, edge), 1)
                        labels.add(round(label))
            self.assertLessEqual(len(labels), 1, u)

    def test_albums_over_the_full_width(self):
        # artist page: rows from one edge of the area to the other, content equally indented on both sides
        for width, indent in ((1400, 20), (390, 16)):
            self.page.set_viewport_size({"width": width, "height": 900})
            self.open("/artist/bob-dylan/?lang=fr")
            g, d, l, r, n, e = self.js("""(() => { const b = s => document.querySelector(s).getBoundingClientRect(), x = innerWidth > 1000;
              const li = b('.art-s ol.al li'), s = getComputedStyle(document.querySelector('.art-s ol.al li'), '::before');
              return [x ? b('aside').right : 0, x ? b('.infobox').left : innerWidth, li.left, li.right, parseFloat(s.left), li.right - b('.art-s ol.al li .ls').right]; })()""")
            self.assertLessEqual(max(abs(g - l), abs(d - r)), 1, width)
            self.assertEqual([round(n), round(e)], [indent, indent], width)
            self.assertLessEqual(self.js("document.documentElement.scrollWidth - innerWidth"), 0)
            # core discography of a subgenre: same thing; ranking: up to the edge of the page (cards on mobile)
            self.open("/subgenre/trip-hop/?lang=fr")
            g, d, l, r, t, e = self.js("""(() => { const b = s => document.querySelector(s).getBoundingClientRect(), x = innerWidth > 1000, li = b('ol.al li');
              return [x ? b('aside').right : 0, x ? b('.infobox').left : innerWidth, li.left, li.right, b('ol.al li .al-t').left - li.left, li.right - b('ol.al li .ls').right]; })()""")
            self.assertLessEqual(max(abs(g - l), abs(d - r)), 1, width)
            self.assertEqual([round(t), round(e)], [indent, indent], width)
            self.assertLessEqual(self.js("document.documentElement.scrollWidth - innerWidth"), 0)
            if width > 1000:
                for u, n in (("/family/jazz/?lang=fr", 3), ("/about/?lang=fr", 3), ("/api/?lang=fr", 2), ("/?lang=fr&country=BE&decade=1990", None)):
                    self.open(u)
                    gaps = self.js("""[...document.querySelectorAll('#main .tbl, #main ol.al')].map(x => { const r = x.getBoundingClientRect();
                  return [r.left - document.querySelector('aside').getBoundingClientRect().right, document.documentElement.clientWidth - r.right].map(Math.round); })""")
                    self.assertEqual(len(gaps), n or len(gaps), u)
                    self.assertLessEqual(max(abs(v) for e in gaps for v in e), 1, u)
                    self.assertLessEqual(self.js("document.documentElement.scrollWidth - innerWidth"), 0, u)
                self.open("/ranking/?lang=fr")
                g, d, e = self.js("""(() => { const b = s => document.querySelector(s).getBoundingClientRect(), r = b('table.rk tr:nth-child(2)');
                  return [r.left - b('aside').right, document.documentElement.clientWidth - r.right, r.right - b('table.rk tr:nth-child(2) .ls').right]; })()""")
                self.assertLessEqual(max(abs(g), abs(d)), 1)
                self.assertGreaterEqual(round(e), indent)
                self.assertLessEqual(self.js("document.documentElement.scrollWidth - innerWidth"), 0)

    def test_font_weights(self):
        # small texts at 400 or more, except the breadcrumb; <b> at 600, site name at 400; bolder home band (800, 400, 600, link 500)
        self.open("/?lang=fr")
        weight = lambda s: self.js(f"getComputedStyle(document.querySelector('{s}')).fontWeight")
        self.assertEqual([weight("body"), weight(".brand-t")], ["400", "400"])
        self.assertEqual([weight(s) for s in (".hero h2", ".hero p", ".hero .note b", ".hero .note a", ".hero .figs b", ".portal h3")], ["800", "400", "600", "500", "800", "700"])
        self.page.fill("#q", "rock")
        self.page.wait_for_selector("#sugg .sg-artist a")  # more than 100 subgenres in “rock”: the artists come with the next batch
        self.assertEqual([weight(f"#sugg .sg-{s}") for s in ("family b", "subgenre b", "artist a")], ["800", "600", "400"])
        for u in ("/", "/artist/the-beatles/", "/subgenre/trip-hop/?country=GB", "/ranking/", "/map/?country=BE"):
            self.open(u)
            ends = self.js("""[...document.querySelectorAll('body *')].filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.data.trim())
                && getComputedStyle(e).fontWeight < 400 && parseFloat(getComputedStyle(e).fontSize) < 16 && !e.closest('.crumb, script, style')).map(e => e.outerHTML.slice(0, 80)).slice(0, 5)""")
            self.assertEqual(ends, [], u)
        self.assertEqual(weight(".crumb"), "300")

    def test_header_single_height(self):
        # search and buttons of the header: same height, on desktop and mobile
        for width in (1400, 390):
            self.page.set_viewport_size({"width": width, "height": 900})
            self.open("/?lang=fr")
            h = self.js("[...document.querySelectorAll('header #q, header .btn:not(.skip)')].filter(e => e.offsetWidth).map(e => e.offsetHeight)")
            self.assertGreater(len(h), 4)
            self.assertEqual(set(h), {44}, width)

    def test_current_menu_row_visible(self):
        # light and dark: the current row stands out from the menu's background, and its grey text stays readable (4.5)
        p = self.page
        measure = """e => { const c = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
          const rgb = s => { c.fillStyle = s; c.fillRect(0, 0, 1, 1); return [...c.getImageData(0, 0, 1, 1).data].slice(0, 3); };
          const lum = v => v.map(x => (x /= 255) <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4).reduce((t, x, i) => t + x * [.2126, .7152, .0722][i], 0);
          const ratio = (a, b) => { const [m, n] = [lum(rgb(a)), lum(rgb(b))].sort((x, y) => y - x); return (m + .05) / (n + .05); };
          const menu = getComputedStyle(e.closest('#sugg, .dd')).backgroundColor, row = getComputedStyle(e).backgroundColor;
          const grey = Object.assign(document.createElement('i'), { className: 'meta' }); e.append(grey);
          const r = [ratio(menu, row), ratio(getComputedStyle(grey).color, row)]; grey.remove(); return r; }"""
        for theme in ("light", "dark"):
            p.emulate_media(color_scheme=theme)
            self.open("/?lang=fr")
            p.fill("#q", "rock")
            p.locator("#sugg a").nth(2).wait_for()
            p.keyboard.press("ArrowDown")
            search = p.locator("#sugg a.on").evaluate(measure)
            p.keyboard.press("Escape")
            p.locator(".ms input").first.click()
            option = p.locator(".ms .dd label").nth(2)
            option.hover()
            for name, (background, text) in (("recherche", search), ("filtres", option.evaluate(measure))):
                with self.subTest(theme=theme, list_=name):
                    self.assertGreaterEqual(background, 1.19)
                    self.assertGreaterEqual(text, 4.5)

    def test_pill_without_icon_if_composition_unverified(self):
        # Archive (composition not verified): no “?” in the pill, the icon of the other artists stays
        p = self.page
        self.open("/artist/portishead/?lang=fr")
        self.assertEqual(self.js("compOf(A['archive'])"), "u")
        pill = lambda i: p.locator("#simList li", has=p.locator(f'a[href="/artist/{i}/"]')).locator(".inline-ico:visible")
        expect(p.locator('#simList a[href="/artist/archive/"]')).to_be_visible()
        expect(pill("archive")).to_have_count(0)
        expect(pill("radiohead")).to_have_count(1)

    def test_artist_page_without_page_scrolling(self):
        # desktop: collapsed, the page fits in the screen; expanded, only the part with the albums and related artists scrolls
        p = self.page
        self.page.set_viewport_size({"width": 1280, "height": 900})  # narrow enough for the list to be collapsed
        self.open("/artist/the-beatles/?lang=fr")
        page = lambda: self.js("document.documentElement.scrollHeight - innerHeight")
        zone = lambda: self.js("(m => m.scrollHeight - m.clientHeight)(document.querySelector('.pg-main'))")
        p.wait_for_function("document.getElementById('dyn').textContent !== ''")
        self.assertLessEqual(page(), 0)
        self.assertLessEqual(zone(), 0)
        title = lambda: p.locator(".art-s h3").nth(1).bounding_box()["y"]
        before = title()
        p.locator("#simList + button.all").click()  # the artists appear below, the title does not move up
        self.assertEqual(title(), before)
        p.locator("#simList + button.all").click()
        p.locator("#albMore").click()
        self.assertLessEqual(page(), 0)
        self.assertGreater(zone(), 0)
        p.set_viewport_size({"width": 1280, "height": 720})  # low screen: the infobox gets tighter, the page does not scroll
        p.wait_for_timeout(300)
        self.assertLessEqual(page(), 0)

    def test_filtered_artist_page_without_page_scrolling(self):
        # “Active filters” at the top of the scrolling area (albums and related artists): the page as a whole does not scroll
        p = self.page
        self.open("/artist/the-beatles/?country=GB&comp=m&lang=fr")
        p.wait_for_function("document.getElementById('dyn').textContent !== ''")
        expect(p.locator("#main .pg-main > .art-s:first-of-type > .filt:first-child")).to_contain_text("Filtres actifs")
        self.assertLessEqual(self.js("document.documentElement.scrollHeight - innerHeight"), 0)

    def test_longest_country_not_cut(self):
        # “República Democrática del Congo”, the longest country name, fits on the 2 lines reserved for the origin
        self.open("/artist/papa-wemba/?lang=es")
        self.page.wait_for_function("document.getElementById('dyn').textContent !== ''")
        v = self.page.locator(".pg-info .infobox tr").nth(1).locator(".v")
        expect(v).to_contain_text("República Democrática del Congo")
        self.assertLessEqual(v.evaluate("e => e.scrollHeight - e.clientHeight"), 0)

    def test_information_column_down_to_the_footer(self):
        # on the page of an artist, not on that of a subgenre, where it stops after its content
        gap = "(() => { const b = s => document.querySelector(s).getBoundingClientRect().bottom; return b('.pg') - b('.pg-box'); })()"
        for path, full in (("/artist/david-bowie/", True), ("/subgenre/glam-rock/", False)):
            with self.subTest(path):
                self.open(path + "?lang=fr")
                self.page.wait_for_function("document.getElementById('dyn').textContent !== ''")
                (self.assertLess if full else self.assertGreater)(self.js(gap), 2 if full else 20)

    def test_general_information_identical_between_artists(self):
        # 6 rows always present, of the same height whichever fields are known; missing: grey mention
        p = self.page
        heights = lambda: p.locator(".pg-info .infobox tr").evaluate_all("l => l.map(r => Math.round(r.getBoundingClientRect().height))")
        self.open("/artist/the-beatles/?lang=fr")
        p.wait_for_function("document.getElementById('dyn').textContent !== ''")
        beatles = heights()
        self.assertEqual(len(beatles), 6)
        self.open("/artist/fief/?lang=fr")  # without a Wikipedia article or a year
        p.wait_for_function("document.getElementById('dyn').textContent !== ''")
        self.assertEqual(heights(), beatles)
        expect(p.locator(".pg-info .infobox .na").first).to_have_text("Pas d’article Wikipédia")
        self.open("/artist/nick-drake/?lang=fr")  # without a band: empty row
        p.wait_for_function("document.getElementById('dyn').textContent !== ''")
        self.assertEqual(heights(), beatles)
        self.open("/artist/bruce-springsteen/?lang=fr")  # genres on 2 lines: the margins give way, not the height
        p.wait_for_function("document.getElementById('dyn').textContent !== ''")
        self.assertEqual(heights(), beatles)

    def test_subtitle_links_to_the_band_or_the_members(self):
        # solo artist: link to their band; band: all its members who have a page; otherwise empty row
        p = self.page
        band = lambda: p.locator("#main .ph").evaluate("e => e.getBoundingClientRect().height")
        subgenre = p.locator("#main .ph > .sub-t")
        self.open("/artist/david-gilmour/?lang=fr")
        expect(subgenre).to_have_text(re.compile(r"^Groupe\s: Pink Floyd$"))
        height = band()
        subgenre.locator("a").click()
        expect(self.h2()).to_have_text("Pink Floyd")
        self.assertEqual(band(), height)
        self.assertEqual(set(subgenre.locator("a").all_text_contents()),
                         {"David Gilmour", "Roger Waters", "Syd Barrett"})
        self.open("/artist/nick-drake/?lang=fr")
        expect(subgenre).to_have_text("")
        self.assertEqual(band(), height)

    def test_general_information_without_scrolling_on_low_screen(self):
        p = self.page
        for h in (580, 640, 700, 768):
            p.set_viewport_size({"width": 1300, "height": h})
            for a in ("the-beatles", "deep-purple", "david-gilmour", "fief", "bruce-springsteen"):
                self.open(f"/artist/{a}/?lang=fr")
                p.wait_for_function("document.getElementById('dyn').textContent !== ''")
                self.assertLessEqual(self.js("() => document.documentElement.scrollHeight - innerHeight"), 0, (a, h))

    def test_family_links_in_medium_weight(self):
        # links in a family's colour in medium weight, pills and general information included; not the breadcrumb
        # nor the footer
        weight = """() => [...document.querySelectorAll('#main a:not(.btn)')].filter(a => !a.closest('.crumb, .foot'))
          .map(a => getComputedStyle(a).fontWeight)"""
        for u in ("/artist/black-sabbath/", "/subgenre/doom-metal/", "/family/metal/", "/artist/the-beatles/", "/subgenre/trip-hop/", "/family/jazz/"):
            self.open(u + "?lang=fr")
            self.assertEqual(set(self.js(weight)), {"500"}, u)
        self.assertNotIn("500", self.js("[...document.querySelectorAll('#main :is(.crumb, .foot) a')].map(a => getComputedStyle(a).fontWeight)"))

    def test_title_without_frame_after_a_search(self):
        # Enter in the search: the title of the page receives the focus (screen readers), without a frame around it
        p = self.page
        self.open("/?lang=fr")
        p.fill("#q", "portishead")
        p.wait_for_selector("#sugg a")
        p.keyboard.press("Enter")
        expect(self.h2()).to_have_text("Portishead")
        expect(self.h2()).to_be_focused()
        self.assertEqual(self.h2().evaluate("h => getComputedStyle(h).outlineStyle"), "none")

    def test_plural_without_variables(self):
        # regression: T() on a plural key without { n } raised a TypeError
        self.open("/?lang=fr")
        self.assertEqual(self.js("T('common.n_artists', { n: 2 })"), "2 artistes")
        self.assertEqual(self.js("T('common.n_artists')"), "{n} artistes")

    def test_most_cited_albums_publishers_on_hover(self):
        # the list of publishers (18 names) made the header longer: number of rankings, publishers on hover
        p = self.page
        self.open("/family/jazz/?lang=fr")
        small = p.locator("#main h3", has_text="Albums les plus cités").locator("small")
        expect(small).to_have_text(re.compile(r"^· \d+ classements$"))
        self.assertIn("Jazzwise", small.get_attribute("title"))

    def test_random_without_the_filters(self):
        p = self.page
        self.open("/?lang=fr&comp=f")
        self.mark()
        p.click("#rnd")
        expect(p).to_have_url(re.compile(r"/artist/[^/?]+/\?lang=fr$"))
        expect(p.locator("#main .infobox")).to_be_visible()
        self.assertTrue(self.same_page())

    def test_site_title_goes_home_without_filters(self):
        p = self.page
        self.open("/artist/the-beatles/?lang=fr&ranked=1")
        p.click("#brand")
        expect(p).to_have_url(re.compile(r"/\?lang=fr$"))
        expect(p.locator("#main .hero")).to_be_visible()
        expect(p).to_have_title("Musica Incognita")

    def test_home_page_columns(self):
        # three columns of 7, 8 and 7 families; two: 12 and 10, split after soul; a single one: same order; always the same gap
        a = ["rock", "hard-rock-heavy-metal-grunge", "metal", "punk", "blues", "jazz", "country-folk"]
        b, c = ["hip-hop-rap-rnb", "pop", "asian-pop", "french-chanson-pop", "soul-funk"], ["house-techno-dance", "electronic", "drum-bass"]
        d = ["reggae-caribbean", "latin-america", "africa", "middle-east-maghreb-asia", "western-northern-europe", "eastern-europe-balkans", "experimental-soundtracks"]
        for w, expected in ((1920, [a, b + c, d]), (1400, [a, b + c, d]), (1300, [a + b, c + d]), (1050, [a + b, c + d]), (900, [a + b, c + d]), (744, [a + b, c + d]), (600, [a + b + c + d]), (390, [a + b + c + d])):
            for lang in ("en", "fr"):
                with self.subTest(width=w, lang=lang):
                    self.page.set_viewport_size({"width": w, "height": 900})
                    self.open(f"/?lang={lang}")
                    cols = {}
                    for x, top, bottom, f in self.js("""[...document.querySelectorAll('.portal:not(.other)')].map(e => { const r = e.getBoundingClientRect();
                        return [Math.round(r.left), r.top, r.bottom, e.dataset.fam]; })"""):
                        cols.setdefault(x, []).append((top, bottom, f))
                    self.assertEqual([[f for _, _, f in cols[x]] for x in sorted(cols)], expected)
                    self.assertEqual({round(n[0] - p[1]) for l in cols.values() for p, n in zip(l, l[1:])}, {16})
                    self.assertEqual(len({round(l[0][0]) for l in cols.values()}), 1)  # aligned at the top

    def test_home_tile_sorting(self):
        # by family (fixed columns); by artists: from most to least filled, row by row; on a tie, the number of subgenres decides, then the alphabetical order
        p = self.page
        order = "[...document.querySelectorAll('.cols .portal:not(.other)')].map(e => e.dataset.fam)"
        # tiles read row by row: those of a row have the same top, then from left to right
        read = "[...document.querySelectorAll('.cols .portal:not(.other)')].map(e => [e.dataset.fam, e.getBoundingClientRect()]).sort((a, b) => a[1].top - b[1].top || a[1].left - b[1].left).map(x => x[0])"
        expected = """DB.families.map(f => [new Set(f.subs.flatMap(id => S[id].artists)).size, f.subs.length, f.name, f.id])
            .sort((a, b) => b[0] - a[0] || b[1] - a[1] || a[2].localeCompare(b[2], LANG)).map(x => x[3])"""
        # the tile of the classical site always comes last
        last = "[...document.querySelectorAll('.portal')].at(-1).matches('.other')"
        sort = lambda v: p.locator(f'#homeSort [data-v="{v}"]')
        for w, columns in ((1400, 3), (1050, 2), (390, 1)):
            for lang in ("fr", "en"):
                with self.subTest(width=w, lang=lang):
                    p.set_viewport_size({"width": w, "height": 900})
                    self.open(f"/?lang={lang}")
                    expect(sort("family")).to_have_attribute("aria-pressed", "true")
                    family = self.js(order)
                    sort("artists").click()
                    expect(sort("artists")).to_have_attribute("aria-pressed", "true")
                    expect(sort("family")).to_have_attribute("aria-pressed", "false")
                    self.assertEqual(self.js(read), self.js(expected))
                    self.assertEqual(self.js("new Set([...document.querySelectorAll('.portal:not(.other)')].map(e => Math.round(e.getBoundingClientRect().left))).size"), columns)
                    self.assertLessEqual(self.js("document.documentElement.scrollWidth"), w)
                    self.assertTrue(self.js(last))
                    sort("family").click()
                    self.assertEqual(self.js(order), family)
                    self.assertTrue(self.js(last))
        # expanded tile: it stays so when the order changes; order kept on return from a family
        p.locator(".portal[data-fam=rock] .all").click()
        sort("artists").click()
        expect(p.locator(".portal[data-fam=rock] .clip")).to_have_class(re.compile(r"\bopen\b"))
        p.click(".portal[data-fam=rock] h3 a")
        expect(p.locator("#homeSort")).to_have_count(0)
        p.go_back()
        expect(sort("artists")).to_have_attribute("aria-pressed", "true")
        self.assertEqual(self.js(order), self.js(expected))

    def test_band_or_members_as_subtitle(self):
        # regression: the direction came from the MusicBrainz type (King Diamond is a band there, The Faces is not)
        for a, text in (("king-diamond", "Groupe : Mercyful Fate"), ("the-faces", "Membres en solo : Ronnie Wood, Rod Stewart"),
                         ("the-beatles", "Membres en solo : George Harrison, John Lennon, Ringo Starr, Paul McCartney"), ("ronnie-wood", "The Faces")):
            with self.subTest(artist=a):
                self.open(f"/artist/{a}/?lang=fr")
                expect(self.page.locator(".ph .sub-t")).to_contain_text(text)

    def test_non_standard_wikipedia_languages(self):
        # regression: a code refused by Intl (zh-yue) prevented the page from being shown
        self.open("/?lang=fr")
        self.assertEqual(self.js("['zh-yue', 'ko', 'x!'].map(wikiLang)"), ["cantonais", "coréen", "x!"])
        self.js("PACK.wiki[DB.artists.indexOf(A['the-beatles'])] = ['zh-yue', '披頭四'], go('#/artist/the-beatles')")
        link = self.page.locator('.infobox a[hreflang="yue"]')
        expect(link).to_have_attribute("href", re.compile(r"^https://zh-yue\.wikipedia\.org/wiki/"))

    def test_logo_centred_on_the_filter_column(self):
        # logo and site name in the middle of the open column; they do not move when it is collapsed
        p = self.page
        for width in (1400, 1001):
            p.set_viewport_size({"width": width, "height": 900})
            self.open("/?lang=fr")
            logo, column = p.locator("#brand").bounding_box(), p.locator("#side").bounding_box()
            self.assertAlmostEqual(logo["x"] + logo["width"] / 2, column["x"] + column["width"] / 2, delta=1)
            p.click("#burger")
            expect(p.locator("body")).to_have_class(re.compile(r"\bside-off\b"))
            self.assertEqual(p.locator("#brand").bounding_box(), logo)
            p.click("#burger")

    def test_collapsible_column_remembered(self):
        p, burger = self.page, self.page.locator("#burger")
        self.open("/?lang=fr")
        expect(burger).to_have_attribute("aria-expanded", "true")
        burger.click()
        expect(p.locator("body")).to_have_class(re.compile(r"\bside-off\b"))
        expect(burger).to_have_attribute("aria-expanded", "false")
        p.reload()
        expect(p.locator("body")).to_have_class(re.compile(r"\bside-off\b"))
        # collapsed: the column becomes a narrow rail that keeps only the button
        expect(p.locator("#side .side-main")).to_be_hidden()
        self.assertLess(p.locator("#side").bounding_box()["width"], 100)
        burger.click()
        expect(p.locator("body")).not_to_have_class(re.compile(r"\bside-off\b"))
        expect(p.locator("#fCountry")).to_be_visible()

    def test_tab_titles(self):
        for path, title in (("/?lang=fr", "Musica Incognita"), ("/ranking/?lang=fr", "Classement des albums - Musica Incognita"),
                            ("/about/?lang=fr", "À propos - Musica Incognita"), ("/api/?lang=en", "API - Musica Incognita"),
                            ("/family/rock/?lang=en", "Rock - Musica Incognita"), ("/?lang=en&comp=nb", "Filtered search - Musica Incognita")):
            with self.subTest(path=path):
                self.open(path)
                expect(self.page).to_have_title(title)


class EnglishBrowser(PageTest):
    locale = "en-US"

    def test_english_by_default(self):
        self.open("/")
        expect(self.page.locator("html")).to_have_attribute("lang", "en")
        expect(self.page.locator("#rank")).to_contain_text("Album ranking")


if __name__ == "__main__":
    unittest.main()
