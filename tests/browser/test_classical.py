"""Interface of the classical site, served under /classical/ as it is online."""
import json
import re
import unittest
from collections import Counter

from shared import ROOT, PageTest, expect

REQ = "/work/wolfgang-amadeus-mozart-requiem-in-d-minor/"


class Base(PageTest):
    """Pages opened by open(), a new window each time (size, language… as needed)."""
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
    def test_navigation_and_history(self):
        p = self.open()
        p.click(".portal[data-fam=choral-sacred] h3 a")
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

    def test_every_page_of_the_database_renders(self):
        p = self.open()
        n = p.evaluate("""() => { let n = 0; for (const [k, l] of [['family', DB.families], ['repertoire', DB.repertoires], ['work', DB.works], ['composer', DB.composers], ['performer', DB.performers], ['movement', DB.movements]])
            for (const x of l) { history.replaceState(null, '', toPath(`#/${k}/${x.id}`)); render(); if (/undefined|NaN|\\[object/.test(document.querySelector('#main').innerHTML) || !document.querySelector('.ph h2').textContent) throw Error(k + ' ' + x.id); n++; } return n; }""")
        self.assertGreater(n, 250)

    def test_internal_links_are_served(self):
        for path in ("/", REQ, "/composers/", "/timeline/", "/movement/minimal-music/", "/api/"):
            p = self.open(path)
            for u in set(p.eval_on_selector_all("main a[href^='/classical/']", "l => l.map(a => a.href)")):
                self.assertEqual(p.request.get(u).status, 200, u)

    def test_living_woman_composer_in_the_feminine(self):
        for lang, woman, il in (("fr", "née en 1942", "né en 1936"), ("es", "nacida en 1942", "nacido en 1936"), ("en", "born in 1942", "born in 1936")):
            p = self.open(f"/composers/?lang={lang}")
            for name, text in (("Meredith Monk", woman), ("Steve Reich", il)):
                self.assertIn(text, p.evaluate("n => [...document.querySelectorAll('.cl li')].find(l => l.textContent.includes(n.split(' ')[1])).textContent", name))

    def test_back_forgets_the_bands_of_another_filter(self):
        p = self.open("/?era=baroque")
        opened = "[...document.querySelectorAll('details[data-band]')].map(d => [d.dataset.band, d.open])"
        before = p.evaluate(opened)
        p.click(".wl .t a >> nth=0")
        p.click("#brand")
        p.fill("#fCountry", "allem")
        p.press("#fCountry", "Enter")
        expect(p).to_have_url(re.compile("country=DE"))
        for _ in range(3):  # home page, work, search for “baroque”
            p.go_back()
        expect(p).to_have_url(re.compile(r"/classical/\?era=baroque$"))
        p.wait_for_function("document.querySelector('details[data-band]')")
        self.assertEqual(p.evaluate(opened), before)

    def test_last_tile_to_the_other_site(self):
        p = self.open("/?lang=fr")
        root = self.base.removesuffix("/classical")
        for name, words, address in (("Musica Incognita", ["sous-genres", "artistes", "albums", "pays"], "/"),
                                   ("Musica Incognita Classique", ["répertoires", "compositeurs", "œuvres", "enregistrements"], "/classical/")):
            t = p.locator(".portal").last
            expect(t.locator("h3 b")).to_have_text(name)
            # regression: beige on both sites, once the genealogy had taken over the colours of the classical site
            expect(t.locator("h3")).to_have_css("background-color", "rgb(22, 22, 26)" if address == "/" else "oklch(0.84 0.06 80)")
            figures = t.locator(".o-figs > span").evaluate_all("l => l.map(e => [e.querySelector('strong').textContent, e.lastChild.textContent.trim()])")
            self.assertEqual([m for _, m in figures], words)
            # on one line, in four equal columns, without overlapping or overflowing the tile, from phones to wide screens
            for w in (320, 360, 390, 1024, 1300, 1400):
                p.set_viewport_size({"width": w, "height": 900})
                expect(t.locator(".o-figs")).to_be_visible()
                p.wait_for_timeout(200)
                m = t.evaluate("""e => { const b = e.getBoundingClientRect(), r = [...e.querySelectorAll('.o-figs > span')].map(x => x.getBoundingClientRect()), c = r.map(x => (x.left + x.right) / 2);
                  return { tops: new Set(r.map(x => Math.round(x.top))).size, steps: c.slice(1).map((x, i) => Math.round(x - c[i])), gap: Math.min(...r.slice(1).map((x, i) => x.left - r[i].right)), edge: Math.min(r[0].left - b.left, b.right - r[3].right) }; }""")
                with self.subTest(to=name, w=w):
                    self.assertEqual(m["tops"], 1)
                    self.assertLessEqual(max(m["steps"]) - min(m["steps"]), 1)
                    self.assertGreaterEqual(m["gap"], 1)
                    self.assertGreaterEqual(m["edge"], 1)
            # round button to the right of the title, in the strip; it changes colour when the tile is hovered
            p.mouse.move(0, 0)
            round_, title = t.locator("i").bounding_box(), t.locator("h3 b").bounding_box()
            self.assertEqual(round_["width"], round_["height"])
            self.assertGreaterEqual(round_["x"], title["x"] + title["width"])
            self.assertAlmostEqual(t.bounding_box()["x"] + t.bounding_box()["width"] - round_["x"] - round_["width"], 16, delta=1)
            # on hover: the button and all the texts change colour, and the tile has a thin outline, without a shadow
            colours = lambda: t.evaluate("""e => [getComputedStyle(e.querySelector('i')).backgroundColor,
              ...['h3 b', '.o-figs strong', '.o-figs span'].map(s => getComputedStyle(e.querySelector(s)).color)]""")
            idle = colours()
            t.hover(position={"x": 20, "y": 90})
            p.wait_for_timeout(500)
            for before, after in zip(idle, colours()):
                self.assertNotEqual(before, after)
            expect(t).to_have_css("box-shadow", "none")
            expect(t).to_have_css("outline-style", "solid")
            # one big button: a single link, to the other site's home page, over the whole tile
            self.assertEqual(t.locator("a").evaluate_all("l => l.map(a => a.getAttribute('href'))"), [address])
            self.assertEqual(t.evaluate("e => e.offsetHeight - e.querySelector('a').offsetHeight"), 0)
            t.click(position={"x": 5, "y": t.bounding_box()["height"] - 8})
            p.wait_for_url(re.compile(re.escape(root + address) + r"(\?.*)?$"))
            # the same figures as on the other site's home page
            self.assertEqual(sorted(p.locator(".figs div b").all_text_contents()), sorted(n for n, _ in figures))
            expect(p.locator(".portal").first).to_be_visible()

    def test_tile_outline_when_its_title_is_hovered(self):
        # family (main site), ensemble, era: outline around the tile, and nothing when the rest is hovered
        p = self.open("/?lang=fr")
        root = self.base.removesuffix("/classical")
        for address, grouping in (("/", None), ("/classical/", "family"), ("/classical/", "era")):
            with self.subTest(address=address, grouping=grouping):
                p.goto(root + address + "?lang=fr")
                if grouping:
                    p.click(f"#homeby [data-v={grouping}]")
                t = p.locator(".portal").nth(1)
                t.locator("li").first.hover()
                expect(t).to_have_css("outline-style", "none")
                t.locator("h3 a").hover()
                expect(t).to_have_css("outline-style", "solid")
                self.assertEqual(p.locator(".portal").evaluate_all("l => l.filter(e => getComputedStyle(e).outlineStyle !== 'none').length"), 1)

    def test_link_to_the_other_site_in_the_settings(self):
        # from any page, through the same transition screen
        p = self.open("/composers/?lang=fr")
        root = self.base.removesuffix("/classical")
        for text, address in (("Musica Incognita", "/"), ("Musica Incognita Classique", "/classical/")):
            p.click("#settings")
            link = p.locator("#othersite")
            expect(link).to_have_text(text)
            # pill at the bottom of the drawer, just above the rule of the version
            p.wait_for_timeout(400)
            b, footer, drawer = link.bounding_box(), p.locator(".setfoot").bounding_box(), p.locator("#setmenu").bounding_box()
            # on hover: colour of the site it leads to
            idle = link.evaluate("e => getComputedStyle(e).backgroundColor")
            link.hover()
            expect(link).not_to_have_css("background-color", idle)
            # name on the left, arrow in a circle on the right, nothing sticks out
            name, round_ = link.locator("span").bounding_box(), link.locator("i").bounding_box()
            self.assertLess(name["x"] - b["x"], 24)
            self.assertEqual(round_["width"], round_["height"])
            self.assertTrue(name["x"] + name["width"] < round_["x"] < b["x"] + b["width"] - round_["width"], (name, round_, b))
            self.assertTrue(0 < footer["y"] - b["y"] - b["height"] < 30, (b, footer))
            self.assertLess(drawer["y"] + drawer["height"] - footer["y"] - footer["height"], 40)
            expect(link).to_have_attribute("href", address)
            link.click()
            p.wait_for_url(re.compile(re.escape(root + address) + r"(\?.*)?$"))
            expect(p.locator("#pass")).to_be_visible()
            expect(p.locator("#pass")).to_be_hidden()
            expect(p.locator("#setmenu")).to_be_hidden()

    def test_logo_flips_before_changing_site(self):
        # the other site's page is held back (204: we stay here): the logo of the site being left has flipped, the other one is on the back
        root = self.base.removesuffix("/classical")
        for motion, theme in (("no-preference", "light"), ("reduce", "light"), ("no-preference", "dark")):
            for page, address, logos in (("/?lang=fr", "/", ["/classical/assets/logo.svg", "/assets/logo.svg"]),
                                         ("/classical/?lang=fr", "/classical/", ["/assets/logo.svg", "/classical/assets/logo.svg"])):
                with self.subTest(motion=motion, theme=theme, to=address):
                    p = self.open(page, reduced_motion=motion) if address == "/" else p
                    if address != "/":
                        p.unroute_all()
                        p.goto(root + "/?lang=fr")
                    p.emulate_media(color_scheme=theme, reduced_motion=motion)
                    seen = []
                    p.route(lambda u: u == root + address + "?lang=fr", lambda r: (seen.append(1), r.fulfill(status=204)))
                    # background of the screen recorded at every frame: it starts from this site's and ends on the other's
                    p.evaluate("""() => { window.backgrounds = []; const t0 = performance.now(), f = () => { const e = document.querySelector('#pass.to');
                      if (e) { const c = getComputedStyle(e).backgroundColor; if (backgrounds.at(-1) !== c) backgrounds.push(c); } if (performance.now() - t0 < 4000) requestAnimationFrame(f); }; f(); }""")
                    p.locator(".portal.other").click(no_wait_after=True)
                    expect(p.locator("#pass .disc.flip img")).to_have_count(2)
                    p.wait_for_timeout(1500)
                    self.assertEqual(seen, [1])
                    self.assertEqual(p.evaluate("[...document.querySelectorAll('#pass img')].map(i => new URL(i.src).pathname)"), logos)
                    self.assertTrue(p.evaluate("[...document.querySelectorAll('#pass img')].every(i => i.naturalWidth > 0)"))
                    backgrounds = p.evaluate("backgrounds")  # light grey and cream, black and dark burgundy
                    colours = {"light": {"/": "rgb(238, 238, 238)", "/classical/": "rgb(255, 253, 248)"}, "dark": {"/": "rgb(18, 18, 20)", "/classical/": "rgb(42, 12, 19)"}}[theme]
                    self.assertEqual(backgrounds[-1], colours[address])
                    if motion == "no-preference":
                        self.assertEqual(backgrounds[0], colours["/classical/" if address == "/" else "/"])
                        self.assertGreater(len(backgrounds), 3, "background changed all at once")
                    # complete half-turn: the horizontal axis is reversed
                    self.assertLess(p.evaluate("new DOMMatrix(getComputedStyle(document.querySelector('#pass .disc')).transform).m11"), -.99)

    def test_transition_screen_between_the_two_sites(self):
        p = self.open("/?lang=fr")
        expect(p.locator("#pass")).to_be_hidden()  # direct arrival: no screen
        end = "new MutationObserver((l, o) => { const e = document.getElementById('pass'); if (e && !e.hidden) { window.seen = e.innerText; o.disconnect(); } }).observe(document, {childList: true, subtree: true, attributes: true})"
        p.add_init_script(end)
        root = self.base.removesuffix("/classical")
        for address in ("/", "/classical/"):
            p.locator(".portal.other").click()
            p.wait_for_url(re.compile(re.escape(root + address) + r"(\?.*)?$"))
            # the page reached starts covered, then is uncovered; below the name, the “Classical” label being written, or nothing on the main site
            p.wait_for_function("window.seen")
            self.assertEqual(p.evaluate("seen.trim().split(/\\n+/)[0]"), "Musica Incognita")
            if address == "/classical/":
                expect(p.locator("#pass .pass-lab.on")).to_have_text("Classique")
                expect(p.locator("#pass .pass-lab")).to_have_css("font-family", re.compile("Pinyon"))
            else:
                self.assertEqual(p.evaluate("seen.trim()"), "Musica Incognita")
            expect(p.locator("#pass")).to_be_hidden()
            self.assertIsNone(p.evaluate("sessionStorage.getItem('mi-pass')"))
        p.reload()
        p.wait_for_selector(".portal")
        self.assertFalse(p.evaluate("!!window.seen"))
        p.go_back()  # the page left is found again without its screen
        expect(p.locator(".portal.other")).to_be_visible()
        expect(p.locator("#pass")).to_be_hidden()

    def test_language_of_the_address_follows_to_the_other_site(self):
        # browser in English, link shared in French: the other site stays in French; without ?lang=, the address stays bare
        root = self.base.removesuffix("/classical")
        for query, lang in (("?lang=fr", "fr"), ("", "en")):
            for page, address in (("/", "/classical/"), ("/classical/", "/")):
                for click in (".portal.other", "#othersite"):
                    with self.subTest(query=query, to=address, click=click):
                        p = self.open("/", locale="en-US")
                        p.goto(root + page + query)
                        if click == "#othersite":
                            p.click("#settings")
                        p.locator(click).click()
                        p.wait_for_url(root + address + query)
                        expect(p.locator("html")).to_have_attribute("lang", lang)

    def test_transition_screen_never_stays(self):
        # a file of the page reached does not load, or never answers: the screen goes away all the same
        root = self.base.removesuffix("/classical")
        for address in ("/", "/classical/"):
            for case in ("failed", "pending"):
                with self.subTest(to=address, case=case):
                    p = self.open()
                    p.evaluate("sessionStorage.setItem('mi-pass', 1)")
                    if case == "pending":
                        p.clock.install()
                    held = []
                    p.route("**/app.js*", lambda r: r.abort() if case == "failed" else held.append(r))
                    p.goto(root + address, wait_until="commit")
                    if case == "pending":
                        expect(p.locator("#pass")).to_be_visible()
                        p.clock.run_for(14000)
                        expect(p.locator("#pass")).to_be_visible()
                        p.clock.run_for(2000)
                    expect(p.locator("#pass")).to_be_hidden()
                    self.assertEqual(p.locator(".foot").count(), 0)  # the application did not start: the page was uncovered without it
                    for r in held:
                        r.abort()

    def test_enter_pressed_twice_changes_site_once(self):
        # regression: the second press built the screen again, from one already changed (JavaScript error)
        root = self.base.removesuffix("/classical")
        for start, other in (("/classical/", "/"), ("/", "/classical/")):
            with self.subTest(start=start):
                p = self.open()
                p.goto(root + start)
                errors = []
                p.on("pageerror", lambda e: errors.append(str(e)))
                p.locator(".portal.other h3 a").focus()
                p.keyboard.press("Enter")
                p.keyboard.press("Enter")
                self.assertEqual(p.locator("#pass .disc img").count(), 2)
                p.wait_for_url(root + other)
                expect(p.locator("#pass")).to_be_hidden()
                self.assertEqual(errors, [])

    def test_safety_of_the_arrival_does_not_cut_a_later_transition(self):
        p = self.open()
        p.evaluate("sessionStorage.setItem('mi-pass', 1)")
        p.reload()
        expect(p.locator("#pass")).to_be_hidden()
        p.evaluate("() => { const c = window.clearTimeout; window.cleared = []; window.clearTimeout = i => { cleared.push(i); c(i); }; document.querySelector('#pass').hidden = false; passEnd(); }")
        self.assertTrue(p.evaluate("!!MI_PASS && cleared.includes(MI_PASS)"))

    def test_filtered_search_has_no_breadcrumb(self):
        # it is the home page: a “Home” link would keep the filters and do nothing. The logo does reset them
        for width in (1300, 400):
            p = self.open("/?era=baroque", width=width)
            expect(p.locator(".ph h2")).to_have_text("Recherche filtrée")
            expect(p.locator(".ph .sub-t")).to_contain_text("Baroque")
            expect(p.locator(".crumb")).to_have_count(0)
            p.click("#brand")
            expect(p).to_have_url(self.base + "/")
            expect(p.locator(".portal").first).to_be_visible()

    def test_unknown_address(self):
        for path in ("/work/constructor/", "/constructor/foo/", "/rien/"):
            p = self.open(path)
            self.assertEqual(self.status, 404)
            expect(p.locator(".ph h2")).to_have_text("Page introuvable")
            expect(p.locator("#side")).to_be_hidden()
            p.click(".w .btn")
            expect(p.locator(".portal")).to_have_count(10)
            expect(p.locator("#side")).to_be_visible()

    def test_search(self):
        p = self.open()
        for typed, expected in (("k626", "Requiem en ré mineur"), ("mozart requiem", "Requiem en ré mineur"), ("dvorak", "Antonín Dvořák"), ("haendel", "George Frideric Handel"), ("kronos", "Kronos Quartet"), ("fazil say", "Fazıl Say"), ("saintsaens", "Camille Saint-Saëns"), ("k 626", "Requiem en ré mineur")):
            p.fill("#q", typed)
            expect(p.locator("#sugg a.on")).to_contain_text(expected)
        p.fill("#q", "d. 960")
        p.press("#q", "Enter")
        expect(p.locator(".ph h2")).to_have_text("Sonate pour piano n° 21")
        # groups always in the same order, separated; the exact name is chosen beforehand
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

    def test_filters(self):
        p = self.open()
        p.check("#fWomen")
        names = p.locator(".wl .d b").all_text_contents()
        self.assertEqual(set(names), set(p.evaluate("DB.composers.filter(c => c.comp === 'f').map(c => c.name)")))
        p.click("#fEra")
        p.click("#msEra .dd [data-v=romantic]")
        expect(p).to_have_url(re.compile(r"\?era=romantic&women=1$"))
        n = p.locator(".wl li").count()
        self.assertLess(n, len(names))
        p.locator(".wl a").first.click()  # the filters follow from one page to the next
        expect(p.locator(".badge")).to_have_text("2")
        p.go_back()
        expect(p.locator(".wl li")).to_have_count(n)
        expect(p.locator("#fWomen")).to_be_checked()
        p.click("#reset")
        expect(p.locator(".portal")).to_have_count(10)

    def test_country_filter(self):
        p = self.open()
        p.click("#fCountry")
        expect(p.locator("#msCountry .dd label")).to_have_count(p.evaluate("new Set(DB.composers.flatMap(c => c.countries)).size"))
        p.click("#msCountry .dd label:has-text('France')")
        n = p.locator(".wl li").count()
        p.fill("#fCountry", "tche")  # list still open: typing narrows it, Enter ticks
        p.press("#fCountry", "Enter")
        expect(p).to_have_url(re.compile(r"\?country=FR,CZ$"))
        self.assertGreater(p.locator(".wl li").count(), n)
        expect(p.locator("#msCountry .sel > span")).to_have_count(2)
        p.press("#fCountry", "Escape")
        expect(p.locator("#msCountry .dd")).to_be_hidden()
        p.click("#msCountry .sel button[data-v=CZ]")
        expect(p.locator(".wl li")).to_have_count(n)
        self.assertEqual(p.evaluate("DB.works.filter(w => C[w.composer].countries.includes('FR')).length"), n)
        p.go_back()  # refining created only one history step
        expect(p.locator(".portal")).to_have_count(10)
        expect(p.locator("#msCountry .sel > span")).to_have_count(0)

    def test_era_filter(self):
        p = self.open()
        p.click("#fEra")
        self.assertEqual(p.locator("#msEra .dd label > span:first-of-type").all_text_contents(), ["Moyen Âge (500-1400)", "Renaissance (1400-1600)", "Baroque (1600-1750)", "Classique (1750-1820)", "Romantique (1800-1910)", "Moderne (1900-1945)", "Contemporain (depuis 1945)"])
        p.click("#msEra .dd [data-v=baroque]")
        p.click("#msEra .dd [data-v=modern]")
        expect(p).to_have_url(re.compile(r"\?era=baroque,modern$"))
        self.assertEqual(p.locator("#msEra .sel > span").all_inner_texts(), ["Baroque\n×", "Moderne\n×"])
        self.assertEqual(p.locator(".wl li").count(), p.evaluate("DB.works.filter(w => ['baroque', 'modern'].includes(S[w.sub].era)).length"))
        p.click("#fCountry")  # only one list open at a time
        expect(p.locator("#msEra .dd")).to_be_hidden()
        p.reload()
        expect(p.locator("#msEra .sel > span")).to_have_count(2)

    def test_collapsible_band(self):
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

    def test_settings_column(self):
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

    def test_languages_and_theme(self):
        p = self.open(REQ, locale="en-GB")
        expect(p.locator(".ph h2")).to_have_text("Requiem in D minor")
        expect(p.locator(".lab")).to_have_text("Classical")
        p.click("#settings")
        p.click("#langsw [data-l=es]")
        expect(p.locator(".ph h2")).to_have_text("Réquiem en re menor")
        p.click("#themesw [data-t=dark]")
        p.reload()
        self.assertEqual(p.evaluate("[document.documentElement.lang, document.documentElement.dataset.theme]"), ["es", "dark"])

    def test_listening(self):
        p = self.open(REQ)
        p.click("ol.al li:first-child .lsm")
        a = p.locator("#lsmenu a", has_text="Deezer")
        self.assertTrue(a.get_attribute("href").startswith("https://www.deezer.com/search/Mozart%20Requiem"))
        p.evaluate("document.querySelector('#lsmenu a[data-s=deezer]').removeAttribute('href')")
        a.click()
        expect(p.locator("ol.al .ls a").first).to_have_text("Deezer")

    def test_tile_order(self):
        p = self.open()
        names = "[...document.querySelectorAll('.portal:not(.other) h3 b')].map(h => h.firstChild.textContent.trim())"
        # default order by size: every ensemble is ranked there
        self.assertEqual(p.evaluate("DB.families.filter(f => !BY_SIZE.includes(f.id)).length"), 0)
        n = p.evaluate(names)
        self.assertEqual((n[0], n[-1]), ("Opéra", "Instruments seuls"))
        p.click("#homesort")
        expect(p.locator("#homesort")).to_have_text("Par œuvres")
        expect(p.locator("#homesort")).to_have_attribute("title", "Changer l’ordre\u00a0: Par effectif")
        expect(p.locator("#homesort")).to_be_focused()
        c = p.evaluate("[...document.querySelectorAll('.portal:not(.other) h3 span')].map(e => +e.textContent.match(/(\\d+) œuvres?$/)[1])")
        self.assertEqual(c, sorted(c, reverse=True))
        p.click("#homeby [data-v=era]")
        self.assertEqual(p.evaluate(names)[0], "Moyen Âge")
        p.click("#homesort")
        self.assertEqual(p.evaluate(names)[::6], ["Contemporain", "Moyen Âge"])
        h = p.evaluate("[...document.querySelectorAll('.tiles > .col')].map(c => c.offsetHeight)")
        self.assertLess(max(h) / min(h), 1.6, h)  # best possible split in this order, with the other site on top
        p.locator(".portal li a").first.click()
        p.go_back()  # grouping and order kept on return
        self.assertEqual(p.evaluate(names)[0], "Contemporain")
        p.click("#homeby [data-v=family]")
        expect(p.locator("#homesort")).to_have_text("Par œuvres")

    def test_home_page_tabs(self):
        for lang in ("fr-FR", "en-GB", "es-ES"):
            for width in (1400, 390, 360):
                p = self.open(locale=lang, width=width)
                frame = "(() => { const r = document.querySelector('.tabs').getBoundingClientRect(); return [r.left, r.width, r.height]; })()"
                before = p.evaluate(frame)
                for click in ("#homesort", "#homeby [data-v=era]", "#homesort"):
                    p.click(click)
                    self.assertEqual(p.evaluate(frame), before, (lang, width))
                    self.assertTrue(p.evaluate("document.querySelector('#homeby').getBoundingClientRect().right + 6 <= document.querySelector('#homesort').getBoundingClientRect().left"), (lang, width))
                    self.assertEqual(p.evaluate("document.documentElement.scrollWidth - innerWidth"), 0, (lang, width))

    def test_wikipedia_link(self):
        for lang, url, title in (("fr-FR", "https://fr.wikipedia.org/wiki/John_Adams_(compositeur)", "John Adams (compositeur)"), ("en-GB", "https://en.wikipedia.org/wiki/John_Adams_(composer)", "John Adams (composer)")):
            p = self.open("/composer/john-adams/", locale=lang)
            a = p.locator(".infobox a[href*='wikipedia.org']")
            expect(a).to_have_attribute("href", url)
            expect(a).to_have_text(title)
            expect(a).to_have_attribute("target", "_blank")
        p = self.open("/composer/johann-paul-von-westhoff/", locale="es-ES")  # no article in Spanish
        expect(p.locator(".infobox td").first).to_contain_text("(inglés)")
        self.assertEqual(p.evaluate("DB.composers.filter(c => !c.wiki.en).map(c => c.name)"), [])

    def test_timeline(self):
        for lang in ("fr", "en", "es"):
            p = self.open(f"/timeline/?lang={lang}")
            p.evaluate("document.fonts.ready")
            self.assertEqual(p.locator(".tl-m").count(), p.evaluate("DB.movements.length"))
            self.assertEqual(p.locator(".tl-m .pill").count(), p.evaluate("DB.movements.flatMap(m => m.composers).length"))
            # blocks never touch, their text and pills stay inside
            self.assertEqual(p.evaluate("""() => { const b = [...document.querySelectorAll('.tl-m')].map(e => [e, e.getBoundingClientRect()]), bad = [];
                b.forEach(([e, r], i) => { b.slice(i + 1).forEach(([f, s]) => { if (r.left < s.right && s.left < r.right && r.top < s.bottom && s.top < r.bottom) bad.push(e.textContent.slice(0, 20) + ' / ' + f.textContent.slice(0, 20)); });
                  if (e.scrollWidth > e.clientWidth || r.height > e.parentElement.height.baseVal.value + 1) bad.push(e.textContent.slice(0, 30)); });
                return bad; }"""), [], lang)
        # time goes down the page: each block fills its line, from its first year to its last, and the drawing starts before the first one
        at = p.evaluate("DB.movements.map(m => { const r = document.querySelector(`[data-m=${m.id}] > rect`), f = document.querySelector(`[data-m=${m.id}] foreignObject`), v = e => [e.y.baseVal.value, e.height.baseVal.value]; return [m.from, m.to ?? 9999, ...v(r), ...v(f)]; })")
        self.assertTrue(all(a[2:4] == a[4:] for a in at))
        for k, y in ((0, lambda a: a[2]), (1, lambda a: a[2] + a[3])):
            self.assertEqual([y(a) for a in sorted(at, key=lambda a: (a[k], y(a)))], sorted(y(a) for a in at))
        self.assertGreater(min(a[2] for a in at), 20)
        expect(p.locator(".tl-m .pill[title='Wolfgang Amadeus Mozart']")).to_contain_text("W.A. Mozart")
        expect(p.locator(".tl-axis text").first).to_have_text("750")
        self.assertTrue(p.evaluate("(b => b.scrollWidth <= b.clientWidth)(document.querySelector('#timeBox'))"), "wider than the page")
        self.assertEqual(p.evaluate("new Set([...document.querySelectorAll('.tl-nav .btn')].map(b => `${b.offsetWidth} ${b.offsetHeight}`)).size"), 1)
        for width in (1300, 400):  # a period leads to its first movement, not hidden by the header
            p.set_viewport_size({"width": width, "height": 900})
            p.evaluate("scrollTo(0, 0)")
            p.click(".tl-nav [data-era=romantic]")
            p.wait_for_function("""() => { const r = document.querySelector('[data-m=italian-opera] h3').getBoundingClientRect(), e = document.elementFromPoint(r.left + 5, r.top + 5);
                return r.top < 300 && !!e?.closest('[data-m=italian-opera]'); }""")
            self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth"), width)
            # the buttons stay under the header, in the colour of their period
            self.assertAlmostEqual(p.evaluate("document.querySelector('.tl-nav').getBoundingClientRect().top - document.querySelector('header').getBoundingClientRect().bottom"), 0, delta=1.5)
            self.assertTrue(p.evaluate("[...document.querySelectorAll('.tl-nav .btn')].every(b => getComputedStyle(b).backgroundColor === getComputedStyle(document.querySelector(`.tl-m`).closest('.tl').querySelector(`[data-fam=${b.dataset.era}] h3`)).backgroundColor)"))
        p.click("[data-m=italian-opera] .pill:first-of-type")
        expect(p).to_have_url(re.compile("/composer/gioachino-rossini/"))
        # a composer leads back to the movement, whose page lists everyone and only works of its years
        p.click(".infobox a:text('Opéra italien')" if p.evaluate("LANG") == "fr" else ".infobox a[href*='/movement/']")
        expect(p).to_have_url(re.compile("/movement/italian-opera/"))
        self.assertEqual(p.locator("main ul.inl a[href*='/composer/']").count(), 10)
        p = self.open("/timeline/")
        p.click("[data-m=minimal-music] h3 a")
        expect(p.locator(".ph h2")).to_have_text("Minimalisme")
        # movements and repertoires lead to each other; the periods have the dates of the rest of the site
        p.click("main ul.inl a:text-is('Orchestre minimaliste')")
        expect(p.locator(".ph h2")).to_have_text("Orchestre minimaliste")
        p.click("main ul.inl a:text-is('Minimalisme')")
        expect(p).to_have_url(re.compile("/movement/minimal-music/"))
        p.click(".crumb a:text-is('Frise')")
        # even with the name of a repertoire, a movement has its own page; the repertoire keeps its own
        self.assertEqual(p.evaluate("[...document.querySelectorAll('.tl-m h3 a')].filter(a => !a.pathname.includes('/movement/')).length"), 0)
        p.click("[data-m=roman-school] h3 a")
        expect(p).to_have_url(re.compile("/movement/roman-school/"))
        p.click("main ul.inl a:text-is('Polyphonie romaine & ibérique')")
        expect(p).to_have_url(re.compile("/repertoire/roman-iberian-polyphony/"))
        p.goto(self.base + "/timeline/")
        self.assertEqual(p.evaluate("[...document.querySelectorAll('.tl-nav small')].map(e => e.textContent)"), p.evaluate("ERAS.map(eraYears)"))
        self.assertTrue(p.evaluate("DB.movements.every(m =>  DB.works.some(w => moveWho(m).some(c => c.id === w.composer)))"))
        p = self.open("/timeline/?women=1", width=400)
        self.assertEqual(p.locator(".tl-m .comp-m").count(), 0)
        self.assertGreater(p.locator(".tl-m .comp-f").count(), 15)
        self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth"), 400)

    def test_composer_sorting(self):
        p = self.open("/composers/")
        names = "[...document.querySelectorAll('.cl li:not([hidden]) a')].map(a => a.textContent.trim())"
        eras = "[...document.querySelectorAll('.w h3')].map(h => h.textContent)"
        self.assertEqual(p.evaluate(names)[0], "Kassia")
        # the unbreakable block (last word and icon) keeps the look of the name
        self.assertTrue(p.evaluate("[...document.querySelectorAll('.cl .nb')].every(n => ['color', 'fontSize', 'fontWeight'].every(k => getComputedStyle(n)[k] === getComputedStyle(n.parentElement)[k]))"))
        e = p.evaluate(eras)
        p.click("#peoplesort")
        expect(p.locator("#peoplesort")).to_have_text("Plus récents d’abord")
        expect(p.locator("#peoplesort")).to_be_focused()
        self.assertEqual(p.evaluate(eras), e[::-1])
        n = p.evaluate("[...document.querySelector('.cl').querySelectorAll('li a')].map(a => DB.composers.find(c => c.name === a.textContent.trim()).born)")
        self.assertEqual(n, sorted(n, reverse=True))
        p.locator(".cl a").first.click()
        p.go_back()
        self.assertEqual(p.evaluate(eras), e[::-1])

    def test_grouping_by_era(self):
        p = self.open()
        p.click("#homeby [data-v=era]")
        self.assertEqual(p.locator(".portal .yrs").all_text_contents()[2:4], ["(1600-1750)", "(1750-1820)"])
        expect(p.locator(".portal .yrs").last).to_have_text("(depuis 1945)")
        cols = "[...document.querySelectorAll('.tiles > .col')].map(c => [...c.querySelectorAll('h3 b')].map(h => h.firstChild.textContent.trim()))"
        # 7 eras and the tile of the other site: columns of 3, 3 and 2, never a lone tile, in order and of similar heights
        got = p.evaluate(cols)
        self.assertEqual(sum(got, []), ["Moyen Âge", "Renaissance", "Baroque", "Classique", "Romantique", "Moderne", "Contemporain", "Musica Incognita"])
        self.assertEqual(sorted(len(c) for c in got), [2, 3, 3])
        h = p.evaluate("[...document.querySelectorAll('.tiles > .col')].map(c => c.offsetHeight)")
        self.assertLess(max(h) / min(h), 1.4, h)
        expect(p.locator(".portal h3 a > svg")).to_have_count(8)
        # the eras list the movements of the timeline, and their title opens it at that period; the ensembles list the repertoires
        self.assertEqual(p.evaluate("[...document.querySelectorAll('.portal[data-fam=contemporary] li a')].map(a => a.textContent)"), p.evaluate("DB.movements.filter(m => m.era === 'contemporary').map(m => m.name)"))
        self.assertGreater(p.evaluate("new Set(DB.movements.flatMap(m => moveWorks(m))).size / DB.works.length"), .85)
        p.click(".portal[data-fam=romantic] h3 a")
        p.wait_for_function("""() => { const r = document.querySelector('[data-m=italian-opera] h3')?.getBoundingClientRect(); return r && r.top > 80 && r.top < 300; }""")
        p.go_back()
        p.set_viewport_size({"width": 900, "height": 900})
        expect(p.locator(".tiles > .col")).to_have_count(2)
        self.assertEqual(sorted(len(c) for c in p.evaluate(cols)), [4, 4])
        p.click("#homeby [data-v=family]")
        expect(p.locator(".portal h3 a > svg")).to_have_count(10)

    def test_filter_on_the_current_page(self):
        p = self.open("/repertoire/romantic-piano-trio/")
        total = p.locator(".wl li").count()
        p.check("#fWomen")  # the page stays, its list gets shorter
        expect(p).to_have_url(re.compile(r"/repertoire/romantic-piano-trio/\?women=1$"))
        self.assertEqual(p.locator(".wl .d b").all_text_contents(), ["Clara Schumann", "Fanny Mendelssohn"])
        expect(p.locator("h3.sec small").first).to_have_text(f"· 2/{total} avec les filtres")
        p.click(".crumb a:text('Musique de chambre')")
        expect(p).to_have_url(re.compile(r"/family/chamber-music/\?women=1$"))
        self.assertLessEqual(set(p.locator(".wl .d b").all_text_contents()), set(p.evaluate("DB.composers.filter(c => c.comp === 'f').map(c => c.name)")))
        p.click("#brand")  # the site's name resets
        expect(p.locator(".portal")).to_have_count(10)

    def test_show_more(self):
        p = self.open()
        b = p.locator(".portal .all").first
        expect(p.locator(".portal").first.locator("li:visible")).to_have_count(6)
        self.assertRegex(b.text_content(), r"^Afficher plus \(\d+ répertoires\)$")
        b.click()
        expect(b).to_have_text("Réduire")
        n = p.locator(".portal").first.locator("li:visible").count()
        self.assertEqual(n, p.evaluate("F.opera.subs.length"))
        p.locator(".portal").first.locator("li a").last.click()
        p.go_back()  # the expanded list stays so on return
        expect(p.locator(".portal").first.locator("li:visible")).to_have_count(n)
        # never “Show more” for a single item
        self.assertFalse(p.evaluate("[...document.querySelectorAll('.all[aria-expanded=false]')].some(b => b.previousElementSibling.querySelectorAll(':scope > [hidden]').length < 2)"))

    def test_aligned_columns(self):
        for lang in ("fr-FR", "en-GB", "es-ES"):
            p = self.open("/family/opera/", locale=lang)
            x = p.evaluate("[...document.querySelectorAll('.wl .tag.start')].filter(e => e.offsetParent).map(e => Math.round(e.getBoundingClientRect().left))")
            self.assertEqual(len(set(x)), 1)
            self.assertTrue(p.evaluate("[...document.querySelectorAll('.wl .st')].every(e => e.scrollWidth <= e.clientWidth)"), lang)
            # last visible row without a line
            self.assertEqual(p.evaluate("[...new Set([...document.querySelectorAll('.wl')].map(u => getComputedStyle([...u.children].filter(l => !l.hidden).at(-1)).borderBottomWidth))]"), ["0px"])

    def test_approximate_date(self):
        p = self.open("/composer/josquin-des-prez/")
        expect(p.locator(".infobox")).to_contain_text("v. 1450 - 1521")

    def test_header_like_the_main_site(self):
        p = self.open()
        box = p.evaluate("(() => { const r = s => document.querySelector(s).getBoundingClientRect(); const b = r('#brand'); return [r('header').height, r('#q').height, r('#rnd').height, (b.left + b.right) / 2, r('#q').left]; })()")
        self.assertEqual(box[:3], [85, 44, 44])
        self.assertAlmostEqual(box[3], 140, delta=1.5)  # logo and name centred on the filter column
        self.assertEqual(box[4], 292)
        # the timeline takes the place of the main site's graph: to the right of the map
        self.assertEqual(p.evaluate("[...document.querySelectorAll('header > .btn:not(.skip)')].filter(b => b.offsetWidth).map(b => b.id)"), ["rnd", "people", "mapbtn", "timebtn", "settings"])
        p.set_viewport_size({"width": 1240, "height": 900})  # medium screen: every button loses its text
        self.assertEqual(p.evaluate("[...document.querySelectorAll('header > .btn:not(.skip)')].filter(b => b.offsetWidth).map(b => b.offsetWidth)"), [44] * 5)
        p.keyboard.press("/")
        expect(p.locator("#q")).to_be_focused()
        expect(p.locator(".searchwrap kbd")).to_be_hidden()

    def test_collapsible_filter_column(self):
        p = self.open()
        p.click("#burger")
        expect(p.locator(".side-main")).to_be_hidden()
        p.wait_for_function("document.querySelector('#side').offsetWidth === 64")
        p.reload()
        expect(p.locator("#burger")).to_have_attribute("aria-expanded", "false")
        p.get_by_role("button", name="Afficher les filtres").click()
        expect(p.locator("#reset")).to_be_visible()

    def test_footer(self):
        for width in (1300, 360):
            p = self.open("/rien/", width=width)  # short page
            expect(p.locator(".foot > div")).to_have_text("Made with ♥ and Claude Code")
            self.assertEqual(p.locator(".foot-nav a").all_text_contents(), ["À propos", "Compositeurs", "Carte", "API", "GitHub"])
            self.assertEqual(p.locator(".foot-nav a").nth(4).get_attribute("href"), "https://github.com/Musica-Incognita/musica-incognita.github.io")
            self.assertEqual(p.evaluate("new Set([...document.querySelectorAll('.foot-nav a')].map(a => a.offsetTop)).size"), 1)
            self.assertEqual(p.evaluate("Math.round(document.querySelector('.foot').getBoundingClientRect().bottom + parseFloat(getComputedStyle(document.querySelector('main')).paddingBottom))"), 900)  # at the bottom of a short page, give or take the margin
            self.assertEqual(p.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)

    def test_active_filters_and_grouped_search(self):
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
        self.assertEqual(sum(n), p.evaluate("DB.works.filter(w => C[w.composer].countries.includes('FR')).length"))
        second = p.locator(".ffam").first.locator(".fres").nth(1)
        expect(second.locator(".wl")).to_be_hidden()
        second.locator("summary > span").click()
        second.locator(".wl a").first.click()
        p.go_back()
        expect(p.locator(".ffam").first.locator(".fres").nth(1).locator(".wl")).to_be_visible()

    def test_back_to_top(self):
        for width in (1300, 390):
            p = self.open(width=width)
            expect(p.locator("#toTop")).to_be_hidden()
            p.evaluate("scrollTo(0, 1500)")
            p.click("#toTop")
            p.wait_for_function("scrollY === 0")
            expect(p.locator("#toTop")).to_be_hidden()

    def test_copy(self):
        p = self.open(REQ)
        p.context.grant_permissions(["clipboard-read", "clipboard-write"])
        expect(p.locator("ol.al [data-copy]").first).to_have_attribute("title", re.compile("compositeur œuvre interprète"))
        p.locator("ol.al [data-copy]").first.click()
        expect(p.locator("ol.al [data-copy]").first).to_have_attribute("title", "Copié")
        self.assertEqual(p.evaluate("navigator.clipboard.readText()"), "Mozart Requiem in d minor John Eliot Gardiner")

    def test_listen_menu_like_the_main_site(self):
        p = self.open(REQ)
        b, menu = p.locator("ol.al .lsm").first, p.locator("#lsmenu")
        b.click()
        expect(b).to_have_attribute("aria-expanded", "true")
        b.click()  # second click: closed, not reopened
        expect(menu).to_be_hidden()
        expect(b).to_have_attribute("aria-expanded", "false")
        b.focus()
        p.keyboard.press("Enter")
        expect(p.locator("#lsmenu a").first).to_be_focused()
        p.keyboard.press("Escape")
        expect(menu).to_be_hidden()
        expect(b).to_be_focused()

    def test_listen_in_the_lists(self):
        for width in (1400, 390):
            p = self.open("/family/opera/", width=width)
            self.assertEqual(p.locator(".wl .lsm").count(), p.locator(".wl li").count())
            expect(p.locator(".wl .lsm").first).to_have_accessible_name("Écouter")
            p.locator(".wl .lsm").first.click()  # opens the menu, not the page of the work
            expect(p.locator("#lsmenu")).to_be_visible()
            p.locator("#lsmenu a").first.focus()
            p.keyboard.press("Escape")
            p.locator(".wl li").first.click(position={"x": 60, "y": 40})  # the rest of the row leads to the work
            expect(p).to_have_url(re.compile("/work/"))

    def test_repertoire_tree(self):
        p = self.open("/repertoire/romantic-piano-trio/")
        expect(p.locator("#foldRepertoire")).not_to_have_attribute("open", "")  # sections collapsed at first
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

    def test_pills_on_three_lines(self):
        for width in (1400, 390):
            p = self.open("/composer/clara-schumann/", width=width)
            rows = "new Set([...document.querySelectorAll('ul.inl li')].filter(l => !l.hidden).map(l => l.offsetTop)).size"
            self.assertLessEqual(p.evaluate(rows), 3)
            if p.locator("ul.inl + .all").count():
                self.assertGreater(p.evaluate("document.querySelectorAll('ul.inl [hidden]').length"), 1)
                p.click("ul.inl + .all")
                self.assertEqual(p.evaluate("document.querySelectorAll('ul.inl [hidden]').length"), 0)

    def test_where_to_start_fills_three_lines(self):
        # home page: three full lines at every width, the rest of the list hidden without a button
        p = self.open(width=1400)
        lines = """() => { const u = document.querySelector('ul.inl[data-fill]'), full = u.getBoundingClientRect().width, r = {};
            for (const l of u.children) if (!l.hidden) r[l.offsetTop] = (r[l.offsetTop] || 0) + l.getBoundingClientRect().width / full;
            return Object.values(r); }"""
        for width in (1400, 390, 2200, 760):
            p.set_viewport_size({"width": width, "height": 900})
            p.wait_for_timeout(200)
            got = p.evaluate(lines)
            self.assertEqual(len(got), 3, width)
            self.assertGreater(min(got), .75, width)
            self.assertEqual(p.locator("ul.inl[data-fill] + .all").count(), 0)

    def test_composer_shows_five_works(self):
        # 5 works, those to start with first; the last row of the information column goes down to the footer
        p = self.open("/composer/johann-sebastian-bach/")
        expect(p.locator(".wl > li:visible")).to_have_count(5)
        expect(p.locator(".wl > li:visible .tag.start")).to_have_count(5)
        bottom = "e => document.querySelector(e).getBoundingClientRect().bottom"
        self.assertAlmostEqual(p.evaluate(bottom, ".infobox tr:last-child"), p.evaluate(bottom, ".pg-main"), delta=2)
        p.locator(".wl + .all").click()
        expect(p.locator(".wl > li:visible")).to_have_count(p.evaluate("DB.works.filter(w => w.composer === 'johann-sebastian-bach').length"))
        self.assertAlmostEqual(p.evaluate(bottom, ".infobox tr:last-child"), p.evaluate(bottom, ".pg-main"), delta=2)

    def test_information_column_of_a_repertoire(self):
        # it stops after its content: only a composer or a work fills the column down to the footer
        p = self.open("/repertoire/viennese-classical-symphony/")
        bottom = "e => document.querySelector(e).getBoundingClientRect().bottom"
        self.assertLess(p.evaluate(bottom, ".pg-box"), p.evaluate(bottom, ".pg-main") - 20)
        self.assertEqual(p.evaluate("getComputedStyle(document.querySelector('.pg-info')).backgroundColor"), "rgba(0, 0, 0, 0)")

    def test_composer_of_several_countries(self):
        p = self.open("/map/?country=GB")
        expect(p.locator("#main li", has_text="Handel").first.locator(".flag")).to_have_count(2)
        p = self.open("/composer/george-frideric-handel/?lang=en")
        expect(p.locator(".infobox tr", has_text="Origin").locator("td")).to_have_text(re.compile(r"Germany, .*United Kingdom$"))

    def test_world_map(self):
        p = self.open()
        p.click("#mapbtn")
        expect(p).to_have_url(self.base + "/map/")
        expect(p.locator("#mapbtn")).to_have_attribute("aria-current", "page")
        p.wait_for_selector(".map [data-c=FR]")
        db = json.loads((ROOT / "data/classical/db.json").read_text("utf-8"))
        numbers = Counter(k for c in db["composers"] for k in c["countries"])
        self.assertEqual(p.evaluate("[...document.querySelectorAll('.map .l6')].map(e => e.dataset.c).sort()"),
                         sorted(c for c, n in numbers.items() if n >= 20))  # last level: 20 and more
        p.locator(".map [data-c=FR]").focus()
        n = numbers["FR"]
        expect(p.locator(".map .tip")).to_contain_text(f"France · {n} compositeurs")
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

    def test_back_gives_the_focus_to_the_title(self):
        p = self.open()
        p.click(".portal h3 a")
        expect(p.locator(".ph h2")).to_be_focused()
        p.click("p.lead a")
        p.go_back()
        expect(p.locator(".ph h2")).to_be_focused()

    def test_theme_and_browser_bar(self):
        p = self.open()
        c = "[...document.querySelectorAll('meta[name=theme-color]')].map(m => m.content)"
        light, dark = p.evaluate(c)
        p.click("#settings")
        p.click("#themesw [data-t=dark]")
        self.assertEqual(p.evaluate(c), [dark, dark])
        p.click("#themesw [data-t=auto]")
        self.assertEqual(p.evaluate(c), [light, dark])

    def test_api_page(self):
        p = self.open("/api/")
        self.assertEqual(self.status, 200)
        for u in p.eval_on_selector_all(".wt a", "l => l.map(a => a.href)"):
            self.assertIn("id" if "index" not in u else "version", p.request.get(u).json(), u)
        p.click(".wt a")  # a JSON file opens without going through the application
        expect(p).to_have_url(self.base + "/api/index.json")

    def test_mobile_sticky_bands(self):
        p = self.open("/repertoire/romantic-piano-trio/", width=390)
        # main facts, works, then the whole information
        tops = p.evaluate("['.facts', '.wl', '.pg-info'].map(s => document.querySelector(s).getBoundingClientRect().top)")
        self.assertEqual(tops, sorted(tops))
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
        p.focus("#q")  # search: it takes the place of the name
        p.wait_for_function("document.querySelector('.searchwrap').offsetWidth > 300")

    def test_mobile_drawers_full_height(self):
        p = self.open("/", width=400)
        top = lambda s: p.evaluate("s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.top, r.bottom - innerHeight]; }", s)
        for button, drawer, close in (("#menu", "#side", "#close"), ("#settings", "#setmenu", "#setclose")):
            p.click(button)
            expect(p.locator(drawer)).to_be_visible()
            self.assertEqual(top(drawer), [0, 0], drawer)
            p.click(close)
            expect(p.locator(drawer)).to_be_hidden()
        p.click("#menu")  # “Reset”: at the bottom of the screen, even if the filters do not fill the whole height
        self.assertEqual(top(".side-foot")[1], 0)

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
