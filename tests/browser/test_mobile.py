"""Mobile (400 px): filter drawer, focus, content out of reach (inert), badge with the number of filters."""
import re
import unittest

from shared import PageTest, expect


class Mobile(PageTest):
    viewport = {"width": 400, "height": 850}

    def inert(self, sel):
        return self.js(f"document.querySelector({sel!r}).inert")

    def test_three_countries_not_cut(self):
        # three countries on 3 lines: all visible, in a row at most a few pixels taller than for a single country
        row = self.page.locator(".pg-info .infobox tr").nth(1)
        heights = []
        self.page.set_viewport_size({"width": 360, "height": 850})  # wider, they fit on two lines
        for artist in ("the-beatles", "crosby-stills-nash-young"):
            self.open(f"/artist/{artist}/?lang=fr")
            self.page.wait_for_function("document.getElementById('dyn').textContent !== ''")
            heights.append(round(row.evaluate("e => e.getBoundingClientRect().height")))
        v = row.locator(".v")
        expect(v).to_contain_text("Canada")
        self.assertGreater(v.evaluate("e => e.clientHeight / parseFloat(getComputedStyle(e).lineHeight)"), 2.5)
        self.assertLessEqual(v.evaluate("e => e.scrollHeight - e.clientHeight"), 0)
        self.assertLessEqual(heights[1] - heights[0], 4)

    def test_drawer_opened_then_closed_with_the_keyboard(self):
        p, menu = self.page, self.page.locator("#menu")
        self.open("/?lang=fr")
        self.assertTrue(self.inert("#side"), "drawer closed: its fields must be out of reach")
        menu.click()
        expect(p.locator("body")).to_have_class(re.compile(r"\bnav\b"))
        expect(menu).to_have_attribute("aria-expanded", "true")
        expect(p.locator("#close")).to_be_focused()
        self.assertFalse(self.inert("#side"))
        self.assertTrue(self.inert("main"), "drawer open: the rest of the page must be out of reach")
        p.keyboard.press("Escape")
        expect(p.locator("body")).not_to_have_class(re.compile(r"\bnav\b"))
        expect(menu).to_be_focused()
        self.assertTrue(self.inert("#side"))
        self.assertFalse(self.inert("main"))

    def test_closed_drawer_without_shadow(self):
        # filter drawer closed: nothing sticks out on the left edge, not even its shadow; visible as soon as it opens
        side = self.page.locator("#side")
        self.open("/?lang=fr")
        expect(side).to_be_hidden()
        self.page.click("#menu")
        expect(side).to_be_visible()
        self.page.click("#close")
        expect(side).to_be_hidden()

    def test_breadcrumb_hidden(self):
        # family, subgenre, artist: no breadcrumb on mobile; kept elsewhere and on desktop
        for u, hide in (("/family/rock/", True), ("/subgenre/british-invasion/", True), ("/artist/the-beatles/", True), ("/ranking/", False), ("/about/", False)):
            with self.subTest(page=u):
                self.page.set_viewport_size({"width": 390, "height": 800})
                self.open(u + "?lang=fr")
                expect(self.page.locator("#main .crumb")).to_be_visible(visible=not hide)
                self.page.set_viewport_size({"width": 1280, "height": 800})
                expect(self.page.locator("#main .crumb")).to_be_visible()

    def test_tablet(self):
        # tablets: the albums always have at least 380 px and nothing is cut on the right; upright, filters as a drawer and
        # the families of the home page in two columns
        p = self.page
        for w, h in ((744, 1133), (820, 1180), (1000, 1200), (1001, 768), (1024, 768), (1180, 820)):
            p.set_viewport_size({"width": w, "height": h})
            for u in ("/subgenre/shoegaze/", "/artist/the-beatles/", "/ranking/", "/family/rock/"):
                with self.subTest(page=u, width=w):
                    self.open(u + "?lang=fr")
                    self.assertEqual(self.inert("#side"), w <= 1000)
                    room, right = self.js("""(() => { const l = document.querySelector('ol.al') || document.querySelector('table.wt'), r = l.getBoundingClientRect();
                      return [r.width, Math.max(...[...l.querySelectorAll('.ls')].map(e => e.getBoundingClientRect().right)) - (document.querySelector('.pg-info') && innerWidth > 1000 ? document.querySelector('.pg-info').getBoundingClientRect().left : innerWidth)]; })()""")
                    self.assertGreaterEqual(room, 380)
                    self.assertLessEqual(right, 0)
            if w <= 1000:
                self.open("/?lang=fr")
                self.assertEqual(self.js("getComputedStyle(document.querySelector('.cols')).gridTemplateColumns.split(' ').length"), 2)

    def test_settings_as_a_drawer(self):
        # every screen: drawer coming from the right; the rest of the page out of reach; closed with Close, Esc, the veil or “About”
        p, menu, btn, close = self.page, self.page.locator("#setmenu"), self.page.locator("#settings"), self.page.locator("#setclose")
        for w in (1600, 1001, 1000, 390, 320):
            with self.subTest(width=w):
                p.set_viewport_size({"width": w, "height": 700})
                self.open("/ranking/?lang=fr")
                expect(menu).to_be_hidden()
                self.assertEqual(self.js("document.documentElement.scrollWidth - innerWidth"), 0)
                btn.click()
                expect(menu).to_be_visible()
                expect(close).to_be_focused()
                p.wait_for_timeout(350)
                self.assertEqual(self.js("(() => { const r = document.querySelector('#setmenu').getBoundingClientRect(); return [r.top, innerWidth - r.right, innerHeight - r.bottom, r.width]; })()"), [0, 0, 0, 280])  # as wide as the filter column
                self.assertEqual([self.inert("header"), self.inert(".layout")], [True] * 2)
                self.assertFalse(self.inert("#setmenu"))
                close.click()
                expect(menu).to_be_hidden()
                expect(btn).to_be_focused()
                self.assertEqual([self.inert("header"), self.inert(".layout"), self.inert("main")], [False] * 3)
                self.assertEqual(self.inert("#side"), w <= 1000)  # filter drawer closed
        btn.click()
        self.choose_lang("en", close=False)  # a choice does not close it
        expect(menu).to_be_visible()
        self.assertTrue(self.inert(".layout"))
        p.keyboard.press("Escape")
        expect(menu).to_be_hidden()
        expect(btn).to_be_focused()
        btn.click()
        p.mouse.click(10, 400)  # the veil
        expect(menu).to_be_hidden()
        self.assertFalse(self.inert(".layout"))
        btn.click()
        p.click("#setmenu a[href='/about/']")
        expect(p).to_have_url(re.compile(r"/about/"))
        expect(menu).to_be_hidden()
        self.assertFalse(self.inert(".layout"))
        # the filter drawer still works; a change of layout closes the settings one
        p.click("#menu")
        p.click("#foldComp summary")
        self.assertTrue(self.inert("main"))
        p.keyboard.press("Escape")
        btn.click()
        p.set_viewport_size({"width": 1280, "height": 700})
        expect(menu).to_be_hidden()
        self.assertFalse(self.inert(".layout"))

    def test_short_page_without_scrolling(self):
        # header on two rows: a short page fits in the screen, footer stuck to the bottom (404, short search)
        for path in ("/inexistant/", "/?country=AD&lang=fr"):
            with self.subTest(path=path):
                self.open(path)
                self.assertEqual(self.js("document.documentElement.scrollHeight - innerHeight"), 0)
                bottom = self.page.locator("main").evaluate("e => e.getBoundingClientRect().bottom")
                self.assertAlmostEqual(bottom, self.js("innerHeight"), delta=1)

    def test_no_sideways_scrolling_on_a_narrow_screen(self):
        # regression: figures of the classical home page (French) and order of the albums of a subgenre (Spanish) wider than 320 px
        p = self.page
        for path in ("/", "/subgenre/british-invasion/", "/artist/the-beatles/", "/ranking/", "/map/", "/classical/", "/classical/composers/",
                     "/classical/repertoire/romantic-piano-trio/", "/classical/work/wolfgang-amadeus-mozart-requiem-in-d-minor/"):
            for lang in ("en", "es", "fr"):
                p.set_viewport_size({"width": 320, "height": 660})
                self.open(f"{path}?lang={lang}")
                p.evaluate("document.fonts.ready.then(() => 1)")
                for w in (320, 360):
                    with self.subTest(path=path, lang=lang, width=w):
                        p.set_viewport_size({"width": w, "height": 660})
                        self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth"), w)

    def test_pill_too_long_is_cut(self):
        # “Traveling Wilburys”, “Pop & rock singer-songwriters (80s-2020s)”: never any sideways scrolling; a name or a
        # genre longer than the screen is cut with “…”
        p = self.page
        for width in (320, 390):
            p.set_viewport_size({"width": width, "height": 800})
            for path in ("/artist/bob-dylan/", "/artist/george-harrison/", "/artist/christine-and-the-queens/"):
                with self.subTest(path=path, width=width):
                    self.open(path + "?lang=fr")
                    more = p.locator("#simList + button.all")
                    if more.is_visible():
                        more.click()
                    self.assertEqual(self.js("document.documentElement.scrollWidth - innerWidth"), 0)
                    for sel in ("a", "small"):
                        self.js(f"document.querySelector('#simList li {sel}').textContent = 'Very long '.repeat(12)")
                        p.set_viewport_size({"width": width + 1, "height": 800})  # the list is measured again
                        p.wait_for_timeout(100)
                        self.assertEqual(self.js("document.documentElement.scrollWidth - innerWidth"), 0)
                        p.set_viewport_size({"width": width, "height": 800})
        self.assertEqual(self.js("['li', 'small'].map(s => getComputedStyle(document.querySelector('#simList ' + s)).textOverflow)"), ["ellipsis"] * 2)

    def test_collapsing_computed_again_when_fonts_arrive(self):
        # late fonts: pills first measured with another font; the collapsing must be done again with the right one
        p = self.page
        p.route("**/*.woff2", lambda r: (p.wait_for_timeout(400), r.continue_()))
        visible = "[...document.querySelectorAll('#simList li')].filter(e => !e.hidden).length"
        for width in (375, 390, 430):
            with self.subTest(width=width):
                p.set_viewport_size({"width": width, "height": 844})
                self.open("/artist/bob-dylan/?lang=fr")
                self.js("document.fonts.ready.then(() => new Promise(r => setTimeout(r, 100)))")
                before = self.js(visible)
                p.set_viewport_size({"width": width + 200, "height": 844})  # back and forth: collapsing computed again, fonts loaded
                p.wait_for_timeout(100)
                p.set_viewport_size({"width": width, "height": 844})
                p.wait_for_timeout(100)
                self.assertEqual(before, self.js(visible))

    def test_name_centred_in_the_band(self):
        # without a band or members: same margin above and below the name (one or two lines); same band height as with a group
        measure = """(() => { const r = e => e.getBoundingClientRect(), b = document.querySelector('#main .ph'), h = r(b.querySelector('h2')), s = getComputedStyle(b);
          const top = r(b).top + parseFloat(s.borderTopWidth), bottom = r(b).bottom - parseFloat(s.borderBottomWidth); return [h.top - top, bottom - h.bottom, bottom - top]; })()"""
        self.open("/artist/bob-dylan/?lang=fr")  # “Band: Traveling Wilburys”
        with_band = self.js(measure)[2]
        for a, one_line in (("bjork", True), ("christine-and-the-queens", False)):
            with self.subTest(artist=a):
                self.open(f"/artist/{a}/?lang=fr")
                above, below, height = self.js(measure)
                self.assertAlmostEqual(above, below, delta=.5)
                if one_line:
                    self.assertAlmostEqual(height, with_band, delta=.5)

    def test_sticky_bands(self):
        # artist, subgenre, family, filtered search, “About”, API: the band stays below the header, without moving by a pixel; home page: only the
        # figures stay, expanded or collapsed; nothing passes over it; phone held sideways: nothing stays stuck
        edges = """(s => { const r = e => document.querySelector(e).getBoundingClientRect(); return [r(s).top, r(s).bottom, r('header').bottom]; })"""
        motion = """(s => { const e = document.querySelector(s), y = []; for (let i = 0; i <= 60; i += 1.5) { scrollTo(0, i); y.push(e.getBoundingClientRect().top); }
          scrollTo(0, 0); return Math.max(...y) - Math.min(...y); })"""
        for w, h, stuck in ((390, 660, True), (320, 560, True), (700, 390, False)):
            self.page.set_viewport_size({"width": w, "height": h})
            for u in ("/artist/the-beatles/?", "/artist/bjork/?", "/subgenre/70s-soul/?", "/family/jazz/?", "/?country=BE&", "/about/?", "/api/?"):
                with self.subTest(page=u, width=w):
                    self.open(f"{u}lang=fr")
                    if stuck:
                        self.assertEqual(self.js(motion + "('#main .ph')"), 0)
                    self.js("scrollTo(0, 400)")
                    self.page.wait_for_timeout(100)
                    top, bottom, header = self.js(edges + "('#main .ph')")
                    if stuck:
                        self.assertAlmostEqual(top, header, delta=.1)
                        self.assertTrue(self.js(f"[0.1, .5, .9].every(x => document.elementFromPoint(innerWidth * x, {bottom - 8}).closest('.ph'))"))
                    else:
                        self.assertLess(bottom, header)
            for lang in ("en", "es", "fr"):
                with self.subTest(home=lang, width=w):
                    self.open(f"/?lang={lang}")
                    for y in (600, 2500):
                        self.js(f"scrollTo(0, {y})")
                        self.page.wait_for_timeout(100)
                        (_, tb, header), (f, fb, _) = self.js(edges + "('.hero h2')"), self.js(edges + "('.hero .figs')")
                        self.assertLess(tb, header)  # the title scrolls with the text
                        if not stuck:
                            self.assertLess(fb, header)
                            continue
                        self.assertAlmostEqual(f, header, delta=.1)
                        self.assertLess(fb - f, 90)
                        self.assertTrue(self.js(f"[{f + 4}, {fb - 6}].every(y => [.05, .5, .95].every(x => document.elementFromPoint(innerWidth * x, y).closest('.figs')))"))
                    if stuck:  # collapsed: the figures do not move at all
                        self.js("scrollTo(0, 0)")
                        self.page.click("#heroTgl")
                        self.page.wait_for_function("document.querySelector('#heroT').hidden")
                        self.assertEqual(self.js(motion + "('.hero .figs')"), 0)
                        self.page.click("#heroTgl")
                        self.page.wait_for_function("!document.querySelector('#heroT').classList.contains('anim')")
            self.assertEqual(self.js("document.documentElement.scrollWidth - innerWidth"), 0)

    def test_sticky_title_on_ranking_and_map(self):
        # the title does not move, the subtitle disappears below it, the rule sticks under the title; desktop: band in one piece
        p = self.page
        for w in (390, 320):
            p.set_viewport_size({"width": w, "height": 660})
            for u in ("/ranking/?lang=fr", "/map/?lang=fr", "/map/?lang=en", "/map/?lang=es"):
                with self.subTest(page=u, width=w):
                    self.open(u)
                    self.assertEqual(self.js("""(() => { const e = document.querySelector('.ph-t'), y = []; for (let i = 0; i <= 60; i += 1.5) { scrollTo(0, i); y.push(e.getBoundingClientRect().top); }
                      return Math.max(...y) - Math.min(...y); })()"""), 0)
                    self.js("scrollTo(0, 300)")
                    p.wait_for_timeout(100)
                    header, t, tb, s, f = self.js("""(() => { const r = e => document.querySelector(e).getBoundingClientRect();
                      return [r('header').bottom, r('.ph-t').top, r('.ph-t').bottom, r('.ph .sub-t').bottom, r('.ph-line').top]; })()""")
                    self.assertAlmostEqual(t, header, delta=.1)
                    self.assertLess(s, tb)
                    self.assertAlmostEqual(f, tb - 1, delta=.6)
                    self.assertEqual(self.js("document.documentElement.scrollWidth - innerWidth"), 0)
        p.set_viewport_size({"width": 1280, "height": 800})
        expect(p.locator(".ph-line")).to_be_hidden()

    def test_ranking_subtitle(self):
        # one line of introduction, three of rankings (the longest first), cut after a whole name
        for w in (430, 390, 375, 360, 320):
            self.page.set_viewport_size({"width": w, "height": 800})
            for lang in ("en", "es", "fr"):
                with self.subTest(lang=lang, width=w):
                    self.open(f"/ranking/?lang={lang}")
                    self.page.evaluate("document.fonts.ready.then(() => 0)")
                    intro, overflow, lists, cut, seen, rest = self.js("""(() => { const i = document.querySelector('.ph .intro'), l = document.querySelector('.ph .lists');
                      const r = document.createRange(), lines = e => e.clientHeight / parseFloat(getComputedStyle(e).lineHeight); r.selectNodeContents(i);
                      return [lines(i), r.getBoundingClientRect().right > i.getBoundingClientRect().right, lines(l), l.scrollHeight > l.clientHeight + 1,
                        [...l.children].map(e => !e.hidden), getComputedStyle(l, '::after').content]; })()""")
                    self.assertEqual([round(intro), overflow, round(lists), cut, rest], [1, False, 3, False, '"…"'])
                    self.assertGreater(seen.count(True), 5)
                    self.assertEqual(seen, sorted(seen, reverse=True))  # only the last ones are hidden
                    self.assertTrue(self.js("document.querySelector('.ph .lists').textContent").startswith("Rolling Stone 500, NME 500, Paste 300, "))
        self.page.set_viewport_size({"width": 1280, "height": 800})  # screen made larger: the list comes back in full
        self.page.wait_for_function("![...document.querySelectorAll('.ph .lists>span')].some(e => e.hidden)")

    def test_ranking_subtitle_whole_on_desktop(self):
        # all the rankings cited, including in Firefox, which gives a scrollHeight to inline elements (imitated here)
        self.page.add_init_script("""(() => { const d = Object.getOwnPropertyDescriptor(Element.prototype, 'scrollHeight');
          Object.defineProperty(Element.prototype, 'scrollHeight', { configurable: true, get() {
            return getComputedStyle(this).display === 'inline' ? Math.round(this.getBoundingClientRect().height) : d.get.call(this); } }); })()""")
        hidden = "[...document.querySelectorAll('.ph .lists > span')].map(e => e.hidden)"
        for w in (1400, 1001):
            with self.subTest(width=w):
                self.page.set_viewport_size({"width": w, "height": 900})
                self.open("/ranking/?lang=fr")
                seen = self.js(hidden)
                self.assertGreater(len(seen), 20)
                self.assertFalse(any(seen))
        self.page.set_viewport_size({"width": 390, "height": 800})  # window made narrower then wider: cut, then whole again
        self.page.wait_for_function(f"{hidden}.some(x => x)")
        self.page.set_viewport_size({"width": 1400, "height": 900})
        self.page.wait_for_function(f"!{hidden}.some(x => x)")

    def test_ranking_pages_on_one_line(self):
        # all the hundreds, or two arrows at each end and the hundreds scrolling between them, the current one in the middle
        p = self.page
        measure = """(() => { const n = document.querySelector('.pager'), s = n.querySelector('.pg-strip'), r = e => e.getBoundingClientRect(), seen = [...n.querySelectorAll('.btn')].filter(e => e.offsetWidth);
          const f = [...n.querySelectorAll('.nav')].filter(e => e.offsetWidth).map(r), c = r(s.querySelector('[aria-current]')), b = r(s);
          return { lines: new Set(seen.map(e => Math.round(r(e).top))).size, cut: seen.some(e => e.scrollWidth > e.clientWidth), arrows: f.length, scrolls: s.scrollWidth > s.clientWidth,
            edges: f.length ? [f[0].left, innerWidth - f[3].right] : [], visible: b.width / c.width, centre: (c.left + c.right - b.left - b.right) / 2, page: document.documentElement.scrollWidth - innerWidth }; })()"""
        for lang in ("en", "es", "fr"):
            for w in (1600, 1280, 1001, 820, 800, 390, 375, 360, 320):
                with self.subTest(lang=lang, width=w):
                    p.set_viewport_size({"width": w, "height": 800})
                    self.open(f"/ranking/?lang={lang}&page=5")
                    m = self.js(measure)
                    self.assertEqual((m["lines"], m["cut"], m["page"]), (1, False, 0))
                    self.assertEqual((m["arrows"], m["scrolls"]), (0, False) if w >= 1280 else (4, True))
                    if w < 1280:
                        self.assertAlmostEqual(m["centre"], 0, delta=1.5)
                    if w <= 390:
                        self.assertEqual([round(x) for x in m["edges"]], [8, 8])
                        self.assertGreater(m["visible"], 2.3)
        p.set_viewport_size({"width": 390, "height": 700})
        self.open("/ranking/?lang=fr")
        top, bottom = p.locator(".pager").first, p.locator(".pager").last
        button = lambda bar, name: bar.get_by_role("button", name=name)
        expect(button(top, "Première page")).to_be_disabled()
        expect(button(top, "Page précédente")).to_be_disabled()
        # from the top: the page stays in place; from the bottom: back to the top bar, below the stuck title
        button(top, "Page suivante").click()
        expect(p).to_have_url(re.compile(r"page=2$"))
        expect(button(top, "Page suivante")).to_be_focused()
        button(bottom, "Page suivante").click()
        expect(top.locator('[aria-current="page"]')).to_have_text("201-300")
        gap = self.js("document.querySelector('.pager .solid').getBoundingClientRect().top - document.querySelector('.ph-line').getBoundingClientRect().bottom")
        self.assertTrue(0 <= gap <= 20, gap)
        button(top, "Page précédente").click()
        expect(p).to_have_url(re.compile(r"page=2$"))
        button(top, "Dernière page").click()
        expect(p).to_have_url(re.compile(r"page=10$"))
        expect(button(top, "Dernière page")).to_be_disabled()
        expect(button(top, "Page suivante")).to_be_disabled()
        # scrolling the hundreds does not change page; touching one does
        p.wait_for_timeout(600)
        self.js("document.querySelector('.pg-strip').scrollLeft = 0")
        expect(p).to_have_url(re.compile(r"page=10$"))
        button(top, "101-200").click()
        expect(p).to_have_url(re.compile(r"page=2$"))
        p.wait_for_timeout(600)
        self.assertAlmostEqual(self.js(measure)["centre"], 0, delta=1.5)  # after the swipe

    def test_search_widened_on_focus(self):
        # the site's name folds away gradually, the logo stays, the search takes the space; the reverse when leaving it
        measure = """(() => { const r = s => document.querySelector(s).getBoundingClientRect(), q = r('#q');
          return [r('header .brand-t').width, q.left, q.right, r('header').height, r('#menu').top, r('#brand').left, document.documentElement.scrollWidth - innerWidth]; })()"""
        for w in (1000, 820, 430, 390, 361, 320):
            with self.subTest(width=w):
                self.page.set_viewport_size({"width": w, "height": 700})
                self.open("/?lang=fr")
                before = self.js(measure)
                # successive widths of the field, frame by frame, while it opens
                step = self.js("""new Promise(ok => { const q = document.querySelector('#q'), l = [], t = performance.now(); q.focus();
                  (function f() { l.push(q.getBoundingClientRect().left); performance.now() - t < 500 ? requestAnimationFrame(f) : ok(l); })(); })""")
                opened = self.js(measure)
                self.assertEqual(opened[2:], before[2:])  # right edge, height of the header, buttons and logo do not move
                self.assertAlmostEqual(opened[1], 60, delta=.5)  # margin of 12, logo 36, gap 12
                if w > 360:
                    self.assertEqual(opened[0], 0)
                    self.assertGreater(before[1] - opened[1], 70)
                    self.assertGreater(len({round(x) for x in step}), 3)  # gradual
                    self.assertEqual(step, sorted(step, reverse=True))
                self.js("document.querySelector('#q').blur()")
                self.page.wait_for_timeout(400)
                self.assertEqual(self.js(measure), before)

    def test_footer_links_on_one_line(self):
        for lang in ("en", "es", "fr"):
            for w in (1280, 430, 402, 393, 375, 360, 320):
                with self.subTest(lang=lang, width=w):
                    self.page.set_viewport_size({"width": w, "height": 700})
                    self.open(f"/about/?lang={lang}")
                    tops, gaps, overflow = self.js("""(() => { const n = document.querySelector('.foot-nav'), r = [...n.querySelectorAll('a')].map(a => a.getBoundingClientRect()), b = n.getBoundingClientRect();
                      return [new Set(r.map(x => Math.round(x.top))).size, r.slice(1).map((x, i) => x.left - r[i].right), r[0].left < b.left - .5 || r.at(-1).right > b.right + .5 || document.documentElement.scrollWidth > innerWidth]; })()""")
                    self.assertEqual((tops, overflow), (1, False))
                    self.assertAlmostEqual(min(gaps), max(gaps), delta=.1)
                    self.assertGreater(min(gaps), 5)
                    if w == 1280:
                        self.assertAlmostEqual(gaps[0], 28, delta=.5)

    def test_artist_page_headings_centred(self):
        self.open("/artist/bob-dylan/?lang=fr")
        centred = self.js("""[...document.querySelectorAll('.art-s > h3')].map(e => { const r = document.createRange(); r.selectNodeContents(e);
          const b = r.getBoundingClientRect(); return (b.left + b.right) / 2 - innerWidth / 2; })""")
        self.assertEqual(len(centred), 2)
        for gap in centred:
            self.assertAlmostEqual(gap, 0, delta=1)

    def test_title_of_a_single_word_too_long(self):
        self.page.set_viewport_size({"width": 320, "height": 800})
        self.open("/artist/seeyouspacecowboy/?lang=fr")
        self.assertEqual(self.js("document.documentElement.scrollWidth - innerWidth"), 0)

    def test_cards_without_superfluous_label(self):
        # tables as cards: rank, name and listening links without a label, in every language; the other cells have one
        for lang, colon in (("en", ": "), ("es", ": "), ("fr", "\u00a0: ")):
            for u in ("/ranking/", "/family/jazz/", "/?country=BE"):
                self.open(f"{u}{'&' if '?' in u else '?'}lang={lang}")
                seen = self.js("""[...document.querySelectorAll('table.wt td')].filter(e => e.offsetParent && e.matches('.n,.t,.r,.lk'))
                  .map(e => getComputedStyle(e, '::before').content).filter(c => c !== 'none')""")
                with self.subTest(lang=lang, page=u):
                    self.assertEqual(seen, [])
                    self.assertRegex(self.js("getComputedStyle(document.querySelector('table.wt td:not(.n,.t,.r,.lk)'), '::before').content"), rf'^"\w+{colon}"$')

    def test_close_button(self):
        p = self.page
        self.open("/?lang=fr")
        p.click("#menu")
        p.click("#close")
        expect(p.locator("body")).not_to_have_class(re.compile(r"\bnav\b"))
        expect(p.locator("#menu")).to_be_focused()

    def test_badge_with_the_number_of_filters(self):
        p = self.page
        self.open("/?lang=fr")
        p.click("#menu")
        p.click("#foldComp summary")
        p.check('#fComp input[value="f"]')
        p.check("#fRanked")
        expect(p.locator("#menu .badge")).to_have_text("2")
        expect(p.locator("#menu")).to_have_attribute("aria-label", "Filtres (2)")

    def test_drawer_link_closes_the_drawer(self):
        p = self.page
        self.open("/?lang=fr")
        p.click("#menu")
        p.click("#foldSubgenre summary")
        p.click('#tree a[href="/family/rock/"]')
        expect(p).to_have_url(re.compile(r"/family/rock/\?lang=fr$"))
        expect(p.locator("body")).not_to_have_class(re.compile(r"\bnav\b"))
        self.assertTrue(self.inert("#side"))

    def test_content_before_the_information(self):
        # the main facts in a strip below the title, then the albums or the works, then the whole table; on desktop, the table alone
        p = self.page
        for u, facts in (("/artist/the-beatles/", "Royaume-Uni · Groupe masculin · 1960 – 1970 · British Invasion"), ("/artist/bjork/", "Islande · Femme · Naissance 1965"),
                         ("/subgenre/british-invasion/", "Rock · 1963-1967 · Royaume-Uni · 10 artistes"),
                         ("/classical/repertoire/romantic-piano-trio/", "Musique de chambre · Romantique · 8 œuvres"),
                         ("/classical/composer/clara-schumann/", "Allemagne · Femme · 1819-1896 · Romantique"),
                         ("/classical/movement/roman-school/", "Renaissance · "),
                         ("/classical/work/wolfgang-amadeus-mozart-requiem-in-d-minor/", "Messes & requiems classiques · Classique · 50 min")):
            with self.subTest(page=u):
                p.set_viewport_size({"width": 400, "height": 850})
                self.open(u + "?lang=fr")
                text = re.sub(r"[^\w\s·&–-]", "", p.locator(".facts").inner_text())
                self.assertIn(facts, re.sub(r"\s+", " ", text))
                tops = self.js("['.ph', '.facts', '.pg-main :is(ol.al,.wl)', '.pg-info', '.foot'].map(s => document.querySelector(s).getBoundingClientRect().top)")
                self.assertEqual(tops, sorted(tops))
                self.assertLess(tops[2], 850 if "/movement/" in u else 850 / 2 + 20)  # movement: its composers come before the works
                p.set_viewport_size({"width": 1400, "height": 900})
                expect(p.locator(".facts")).to_be_hidden()
                self.assertEqual(*self.js("['.pg', '.pg-info'].map(s => Math.round(document.querySelector(s).getBoundingClientRect().top))"))

    def test_same_left_edge(self):
        # title, subtitle, section titles, lists and tables start at the same distance from the edge, on desktop too
        p = self.page
        js = """[...document.querySelectorAll('#main :is(.ph>h2,.ph-t>h2,.crumb,.ph>.sub-t,.by,h3.sec,.hat,.lead,.wl .t,ol.al.plain .al-t,table.rk tr:first-child th:first-child)')].filter(e => e.checkVisibility()).map(e => {
          const r = document.createRange(); r.selectNodeContents(e); return Math.round(r.getClientRects()[0].left); })"""
        for w in (1400, 400):
            p.set_viewport_size({"width": w, "height": 900})
            for u in ("/subgenre/british-invasion/", "/family/rock/", "/ranking/", "/about/", "/classical/repertoire/romantic-piano-trio/", "/classical/composers/", "/classical/family/opera/", "/classical/timeline/", "/classical/movement/minimal-music/"):
                with self.subTest(width=w, page=u):
                    self.open(u + "?lang=fr")
                    edges = self.js(js)
                    self.assertGreater(len(edges), 2)
                    self.assertLessEqual(max(edges) - min(edges), 1, edges)

    def test_header_on_one_row_held_sideways(self):
        p = self.page
        for w, h in ((568, 320), (667, 375), (850, 400), (932, 430)):
            for u in ("/?lang=fr", "/classical/?lang=fr"):
                with self.subTest(width=w, page=u):
                    p.set_viewport_size({"width": w, "height": h})
                    self.open(u)
                    height, rows, overflow = self.js("""[document.querySelector('header').offsetHeight, new Set([...document.querySelectorAll('header>:is(.btn:not(.skip),.searchwrap)')].filter(e => e.offsetWidth)
                      .map(e => Math.round(e.getBoundingClientRect().top))).size, document.documentElement.scrollWidth - innerWidth]""")
                    self.assertEqual([rows, overflow], [1, 0])
                    self.assertLessEqual(height, 90)
                    self.assertGreaterEqual(p.locator("#q").bounding_box()["width"], 120)
                    p.fill("#q", "ba")
                    box = p.locator("#sugg").bounding_box()
                    self.assertGreaterEqual(box["x"], 0)
                    self.assertLessEqual(box["x"] + box["width"], w)
                    self.assertGreaterEqual(box["width"], 300)

    def test_clear_the_filters_from_the_results(self):
        # the filters are in the drawer: a button in the band of the results clears them; on desktop, the column has its own
        p = self.page
        for u in ("/", "/classical/"):
            with self.subTest(site=u):
                p.set_viewport_size({"width": 400, "height": 850})
                self.open(u + "?lang=fr&country=FR")
                button = p.get_by_role("button", name="Effacer les filtres", exact=True)
                expect(button).to_be_in_viewport()
                title, middle = self.js("['#main h2', '#clearf'].map(s => { const r = document.querySelector(s).getBoundingClientRect(); return (r.top + r.bottom) / 2; })")
                self.assertAlmostEqual(title, middle, delta=1)
                button.click()
                expect(p).to_have_url(re.compile(re.escape(u) + r"\?lang=fr$"))
                expect(p.locator(".portal").first).to_be_visible()
                p.go_back()
                p.set_viewport_size({"width": 1400, "height": 850})
                expect(p.locator("#clearf")).to_be_hidden()


if __name__ == "__main__":
    unittest.main()
