"""Genealogy of the subgenres (#/graph): families, one family, one subgenre, search of the header, links from the other pages."""
import re
import unittest

from shared import PageTest, expect


class Graph(PageTest):
    def box(self, i):
        return self.page.locator(f'.gr-b[data-id="{i}"]')

    def top(self, i):
        return self.box(i).bounding_box()["y"]

    def test_from_the_families_to_a_subgenre(self):
        p = self.page
        self.open("/graph/?lang=fr")
        expect(p.locator(".gr-b")).to_have_count(self.js("1 + DB.families.length + DB.families.filter(f => f.trad).length"))
        # the example that gave the idea: blues, rock, hard rock, metal, from top to bottom
        ys = [self.top(i) for i in ("blues", "rock", "hard-rock-heavy-metal-grunge", "metal")]
        self.assertEqual(ys, sorted(set(ys)))
        self.box("metal").click()
        expect(p).to_have_url(re.compile(r"/graph/metal/\?lang=fr$"))
        self.box("death-metal").click()
        expect(p).to_have_url(re.compile(r"/graph/death-metal/\?lang=fr$"))
        expect(self.h2()).to_have_text("Death metal")
        # the box at the centre says that it leaves the graph; the others stay there
        expect(self.box("death-metal")).to_contain_text("Ouvrir la page →")
        self.assertEqual(p.locator(".gr-b:not(.on)", has_text="Ouvrir la page").count(), 0)
        self.assertEqual(self.js("[...document.querySelectorAll('.gr-b:not(.on, .other)')].filter(e => !e.getAttribute('href').startsWith('/graph/')).length"), 0)
        self.box("death-metal").click()
        expect(p).to_have_url(re.compile(r"/subgenre/death-metal/\?lang=fr$"))
        p.locator('.infobox a[href^="/graph/"]').click()
        expect(p).to_have_url(re.compile(r"/graph/death-metal/\?lang=fr$"))
        p.go_back()
        expect(p).to_have_url(re.compile(r"/subgenre/death-metal/"))

    def test_generations(self):
        p = self.page
        # every parent above its child, no box over another
        for a in ("/graph/death-metal/", "/graph/psychedelic-rock/", "/graph/rock/", "/graph/tango/", "/graph/"):
            self.open(a)
            with self.subTest(page=a):
                self.assertEqual(self.js("""(() => { const b = Object.fromEntries([...document.querySelectorAll('.gr-b')].map(e => [e.dataset.id, e.getBoundingClientRect()]));
                  const l = Object.entries(b), bad = [...document.querySelectorAll('.gr path')].filter(p => b[p.dataset.a].bottom >= b[p.dataset.b].top).map(p => p.dataset.a + ' > ' + p.dataset.b);
                  l.forEach(([i, r], k) => l.slice(k + 1).forEach(([j, s]) => { if (r.left < s.right && s.left < r.right && r.top < s.bottom && s.top < r.bottom) bad.push(i + ' over ' + j); }));
                  return bad; })()"""), [])

    def test_header_button(self):
        p = self.page
        self.open("/subgenre/jungle/?lang=fr")
        p.click("#graphbtn")
        expect(p).to_have_url(re.compile(r"/graph/\?lang=fr$"))
        expect(p.locator("#graphbtn")).to_have_attribute("aria-current", "page")
        self.open("/classical/?lang=fr")
        expect(p.locator("#graphbtn")).to_have_count(0)

    def test_main_search_adapts_to_the_genealogy(self):
        p, q, rows = self.page, self.page.locator("#q"), self.page.locator("#sugg a")
        self.open("/graph/?lang=fr")
        expect(p.locator("#main input")).to_have_count(0)  # a single search field, that of the header
        expect(q).to_have_attribute("placeholder", "Chercher une famille, un sous-genre…")
        for text, url in (("jungle", "/graph/jungle/"), ("metal", "/graph/metal/")):  # exact name first: the family, not a subgenre that contains it
            q.fill(text)
            q.press("Enter")
            expect(p).to_have_url(re.compile(url))
        q.fill("shoegaze")
        rows.first.click()
        expect(p).to_have_url(re.compile("/graph/shoegaze/"))
        q.fill("rock")
        for group, start in (("family", "/graph/"), ("subgenre", "/graph/"), ("artist", "/artist/")):
            expect(p.locator(f"#sugg .sg-{group} a").first).to_have_attribute("href", re.compile("^" + start))
        q.fill("the beatles")  # an artist has no place there: its page
        q.press("Enter")
        expect(p).to_have_url(re.compile("/artist/the-beatles/"))
        expect(q).to_have_attribute("placeholder", "Chercher un artiste, un sous-genre…")  # elsewhere: as before
        q.fill("jungle")
        q.press("Enter")
        expect(p).to_have_url(re.compile("/subgenre/jungle/"))

    def test_way_out_to_the_page(self):
        # subgenre: its own box; family: link in the subtitle, like the opposite link on its page
        p = self.page
        for w in (1400, 320):
            p.set_viewport_size({"width": w, "height": 900})
            for a, link, url in (("metal", ".ph .sub-t a", "/family/metal/"), ("jungle", ".gr-b.on", "/subgenre/jungle/")):
                self.open(f"/graph/{a}/?lang=fr")
                with self.subTest(page=a, width=w):
                    expect(p.locator(link)).to_contain_text("Ouvrir la page")
                    p.click(link)
                    expect(p).to_have_url(re.compile(url))

    def test_every_descendant(self):
        p = self.page
        self.open("/graph/psychedelic-rock/")
        n = self.js("kidsOf('psychedelic-rock').length")
        self.assertLess(p.locator('.gr path[data-a="psychedelic-rock"]').count(), n)
        p.click("#graphMore")
        expect(p.locator('.gr path[data-a="psychedelic-rock"]')).to_have_count(n)
        expect(p.locator("#graphMore")).to_have_count(0)

    def test_every_view_is_drawn(self):
        # each family and each subgenre: no error, no NaN in the drawing
        self.open("/graph/")
        self.assertEqual(self.js("[...DB.families, ...DB.subgenres].map(x => x.id).filter(i => /NaN|undefined|Infinity/.test(graphPage(i) + graphDraw(i)))"), [])

    def test_lines_straight_when_possible_away_from_the_corners(self):
        self.open("/graph/")
        for w in (800, 368):
            with self.subTest(width=w):
                r = self.js("""(() => { graphW = WIDTH; const bad = [], kept = []; let bends = 0, links = 0;
                  for (const id of [null, ...DB.families.map(f => f.id), ...DB.subgenres.map(s => s.id)]) { const d = document.createElement('div'); d.innerHTML = graphDraw(id);
                    const box = Object.fromEntries([...d.querySelectorAll('.gr-b')].map(e => { const f = e.closest('foreignObject'); return [e.dataset.id, [+f.getAttribute('x'), +f.getAttribute('width')]]; }));
                    d.querySelectorAll('.gr path').forEach(p => { const t = p.getAttribute('d').split('m')[0], from = +t.match(/^M([\\d.]+)/)[1], h = t.match(/H/g), to = h ? +t.match(/ ([\\d.]+) [\\d.]+(?:V[\\d.]+)+$/)[1] : from;
                      links++; bends += (h || []).length;
                      for (const [b, x] of [[box[p.dataset.a], from], [box[p.dataset.b], to]]) if (x < b[0] + 20 || x > b[0] + b[1] - 20) bad.push([id, p.dataset.a, p.dataset.b, x - b[0]]); });  }
                  return { bad: bad.slice(0, 8), bends: bends / links }; })()""".replace("WIDTH", str(w)))
                self.assertEqual(r["bad"], [])
                self.assertLess(r["bends"], .85 if w == 800 else 1.2)  # always leaving from the middle: 1.15 and 1.57

    def test_only_child_right_below_its_parent(self):
        # regression: greek rock was slightly to the side of psychedelic rock, with an S-shaped line
        for a, w in ((a, w) for w in (1280, 1400) for a in ("greek-rock", "jungle", "death-metal", "amapiano")):
            self.page.set_viewport_size({"width": w, "height": 900})
            self.open(f"/graph/{a}/")
            with self.subTest(page=a, width=w):
                self.assertEqual(self.js("""(() => { const l = [...document.querySelectorAll('.gr path')], n = (k, v) => l.filter(p => p.dataset[k] === v).length;
                  return l.filter(p => n('a', p.dataset.a) === 1 && n('b', p.dataset.b) === 1 && /[HQ]/.test(p.getAttribute('d'))).map(p => p.dataset.a + ' > ' + p.dataset.b); })()"""), [])

    def test_main_line_in_the_band(self):
        p, items, fold = self.page, self.page.locator(".ph .gr-line li:visible"), self.page.locator("#graphFold")
        fits = "(e => e.scrollWidth <= e.clientWidth)(document.querySelector('#graphLine'))"
        one_row = "new Set([...document.querySelectorAll('.gr-line li')].filter(e => e.offsetWidth).map(e => e.offsetTop)).size"
        for w in (1400, 400, 320):
            p.set_viewport_size({"width": w, "height": 900})
            for a in ("grunge", "death-metal", "hyperpop-pc-music", "jump-blues"):
                self.open(f"/graph/{a}/?lang=fr")
                with self.subTest(page=a, width=w):
                    names, shown = self.js(f"mainLine('{a}').map(i => G[i].name)"), items.all_text_contents()
                    self.assertEqual(self.js(one_row), 1)
                    self.assertLessEqual(self.js("document.documentElement.scrollWidth"), w)
                    if shown == names:  # complete: no button
                        self.assertTrue(self.js(fits))
                        expect(fold).to_be_hidden()
                        continue
                    # too long: both ends around “…”, within the width; the button on the right shows everything, then folds again
                    k = shown.index("…")
                    self.assertTrue(k >= 1 and len(shown) - k >= 2)
                    self.assertEqual(shown, names[:k] + ["…"] + names[len(names) - (len(shown) - k - 1):])
                    self.assertTrue(self.js(fits))
                    expect(fold).to_have_text("Déplier")
                    fold.click()
                    self.assertEqual(items.all_text_contents(), names)
                    self.assertEqual(self.js(one_row), 1)
                    self.assertLessEqual(self.js("document.documentElement.scrollWidth"), w)
                    expect(fold).to_be_in_viewport(ratio=1)
                    expect(fold).to_have_text("Replier")
                    fold.click()
                    self.assertEqual(items.all_text_contents(), shown)
        p.set_viewport_size({"width": 1400, "height": 900})
        self.open("/graph/hyperpop-pc-music/?lang=fr")
        self.assertIn("…", items.all_text_contents())
        self.open("/graph/death-metal/?lang=fr")
        items.first.locator("a").click()
        expect(p).to_have_url(re.compile(r"/graph/delta-blues/"))
        expect(p.locator(".gr-line")).to_have_count(0)  # starting point: no line

    def test_main_line_of_two_genres(self):
        # regression: “A → … → B” on a phone, although nothing is hidden between them
        p = self.page
        for w in (400, 320):
            p.set_viewport_size({"width": w, "height": 800})
            self.open("/graph/golden-age-filmi/?lang=en")
            with self.subTest(width=w):
                expect(p.locator("#graphLine")).to_have_class("cut")
                self.assertEqual(p.locator("#graphLine li").all_text_contents(), self.js("mainLine('golden-age-filmi').map(i => G[i].name)"))
                self.assertTrue(self.js("(e => e.scrollWidth <= e.clientWidth)(document.querySelector('#graphLine'))"))
                self.assertGreater(min(self.js("[...document.querySelectorAll('#graphLine li>*')].map(e => e.clientWidth)")), 40)  # both can be seen

    def test_unfolding_the_main_line_moves_nothing(self):
        # real scrollbars (hidden by default in tests): the strip keeps its height, the text its place
        b = self._pw.chromium.launch(ignore_default_args=["--hide-scrollbars"])
        self.addCleanup(b.close)
        for w in (1400, 400):
            p = b.new_page(viewport={"width": w, "height": 900})
            p.goto(self.base + "/graph/hyperpop-pc-music/?lang=fr")
            fold = p.locator("#graphFold")
            expect(fold).to_have_text("Déplier")
            places = lambda: [p.locator(s).first.bounding_box()[k] for s, k in ((".gr-line", "height"), (".gr-line li", "y"), ("#graphFold", "y"), ("#graphBox", "y"))]
            before = places()
            fold.click()
            expect(fold).to_have_text("Replier")
            with self.subTest(width=w):
                self.assertGreater(p.evaluate("(e => e.offsetHeight - e.clientHeight)(document.querySelector('#graphLine'))"), 0)  # scrollbar there
                self.assertEqual(places(), before)
                self.assertGreaterEqual(p.evaluate("(e => e.getBoundingClientRect().top + e.clientHeight - e.firstElementChild.getBoundingClientRect().bottom)(document.querySelector('#graphLine'))"), 0)  # below the text

    def test_main_line_stays_in_view(self):
        p = self.page
        self.open("/graph/jungle/?lang=fr")
        for w in (1400, 1001):
            p.set_viewport_size({"width": w, "height": 700})
            with self.subTest(width=w):
                self.js("scrollTo(0, 0)")
                strip = p.locator(".gr-line")
                self.assertGreater(strip.bounding_box()["y"], p.locator(".ph h2").bounding_box()["y"])
                self.js("scrollTo(0, 450)")
                header, line, rule = (p.locator(x).bounding_box() for x in ("header", ".gr-line", ".ph-line"))
                self.assertAlmostEqual(line["y"], header["y"] + header["height"], delta=1)  # only the strip is left of the band
                self.assertAlmostEqual(rule["y"], line["y"] + line["height"], delta=1)
                self.assertTrue(self.js("(b => !!document.elementFromPoint(b.x + 30, b.y + b.height / 2).closest('.gr-line'))(document.querySelector('.gr-line').getBoundingClientRect())"))
                if w == 1400:
                    self.assertAlmostEqual(p.locator(".gr-leg-in").bounding_box()["y"], rule["y"] + rule["height"], delta=1)
                strip.get_by_role("link", name="Gospel").click()  # still clickable
                expect(p).to_have_url(re.compile("/graph/gospel/"))
                self.open("/graph/jungle/?lang=fr")

    def test_legend_in_view(self):
        # top right corner, like the information block of a subgenre: right below the rule of the band, no taller than its text
        p, legend = self.page, self.page.locator(".gr-leg-in")
        for a in ("/graph/?lang=fr", "/graph/rock/?lang=fr", "/graph/death-metal/?lang=fr", "/graph/death-metal/?lang=fr&country=FR"):  # active filters: beside it
            self.open(a)
            with self.subTest(page=a):
                self.assertGreaterEqual(legend.bounding_box()["x"], (lambda b: b["x"] + b["width"])(p.locator("#graphBox").bounding_box()))
                box, band, text = (p.locator(x).last.bounding_box() for x in (".gr-leg-in", ".ph-line, .ph", ".gr-leg p"))
                self.assertAlmostEqual(box["y"], band["y"] + band["height"], delta=1)
                self.assertAlmostEqual(box["x"] + box["width"], band["x"] + band["width"], delta=1)
                self.assertLess(box["y"] + box["height"] - text["y"] - text["height"], 32)
                self.js("scrollTo(0, 500)")
                expect(legend).to_be_in_viewport(ratio=1)  # still there further down
        p.set_viewport_size({"width": 400, "height": 800})  # mobile: below the drawing
        box = p.locator("#graphBox").bounding_box()
        self.assertGreaterEqual(legend.bounding_box()["y"], box["y"] + box["height"])

    def test_hovered_box_outlined_not_underlined(self):
        self.open("/graph/jungle/?lang=fr")
        for box in (self.box("jungle"), self.box("techstep")):  # at the centre, elsewhere
            expect(box).to_have_css("box-shadow", "none")
            box.hover()
            expect(box).to_have_css("text-decoration-line", "none")
            expect(box.locator("small").last).to_have_css("text-decoration-line", "none")
            self.assertIn("inset", box.evaluate("e => getComputedStyle(e).boxShadow"))

    def test_focused_box_outlined_inside(self):
        # regression: outline outside the box, hence cut by its <foreignObject>
        p = self.page
        self.open("/graph/jungle/?lang=fr")
        p.locator(".gr-frame").focus()
        seen = set()
        for _ in range(p.locator("a.gr-b").count()):
            p.keyboard.press("Tab")
            centre, style, width, offset = self.js("(e => { const c = getComputedStyle(e); return [e.matches('.on'), c.outlineStyle, parseFloat(c.outlineWidth), parseFloat(c.outlineOffset)]; })(document.activeElement)")
            seen.add(centre)
            self.assertEqual(style, "solid")
            self.assertLessEqual(width + offset, 0)
        self.assertEqual(seen, {True, False})

    def test_laid_out_once_when_the_filters_fold(self):
        # regression: whole tree laid out again at each step of the slide, which froze it
        p = self.page
        self.open("/graph/rock/?lang=fr")
        self.js("(() => { window.__n = 0; new MutationObserver(l => { window.__n += l.some(m => m.addedNodes.length); }).observe(document.querySelector('#graphBox'), { childList: true }); })()")
        for n in (1, 2):
            p.click("#burger")
            p.wait_for_function("n => window.__n >= n && graphW === document.querySelector('#graphBox').clientWidth && !document.querySelector('#side.anim')", arg=n)
            p.wait_for_timeout(300)
            self.assertEqual(self.js("window.__n"), n)

    def test_no_name_is_cut(self):
        # every box, in every language and at both widths of the boxes (regression: only the traditional ones had three lines)
        p = self.page
        for w in (1400, 400):
            p.set_viewport_size({"width": w, "height": 900})
            for lang in ("fr", "en", "es"):
                self.open(f"/graph/?lang={lang}")
                cut = self.js("""(() => { const box = document.querySelector('#graphBox'), bad = [];
                  for (const f of [null, ...DB.families.map(f => f.id)]) { box.innerHTML = graphDraw(f);
                    box.querySelectorAll('.gr-b').forEach(a => { const b = a.querySelector('b'); if (b.scrollHeight > b.clientHeight + 1 || a.scrollHeight > a.clientHeight + 1) bad.push(a.innerText); }); }
                  return bad; })()""")
                with self.subTest(width=w, lang=lang):
                    self.assertEqual(cut, [])

    def test_traditional_music_above_the_modern_scenes(self):
        p = self.page
        self.open("/graph/?lang=fr")
        regions = self.js("DB.families.filter(f => f.trad).map(f => f.id)")
        self.assertIn("eastern-europe-balkans", regions)
        for f in regions:  # two boxes of the same colour, to the same page
            old, new = self.box(f + ":trad"), self.box(f)
            self.assertLess(self.top(f + ":trad"), self.top(f))
            self.assertEqual(old.get_attribute("href"), new.get_attribute("href"))
            self.assertEqual(old.get_attribute("data-fam"), new.get_attribute("data-fam"))
            expect(old.locator("b")).to_contain_text("(traditionnel)")
            expect(old.locator("b")).to_have_css("font-style", "italic")
            expect(new).to_contain_text("Moderne")
        self.assertLess(max(self.top(f + ":trad") for f in regions), self.top("blues"))
        self.box("eastern-europe-balkans:trad").click()
        expect(p).to_have_url(re.compile(r"/graph/eastern-europe-balkans/"))
        old = p.locator(".gr-b.trad").evaluate_all("l => l.map(e => e.dataset.id).sort()")
        self.assertEqual(old, self.js("F['eastern-europe-balkans'].subs.filter(x => S[x].trad).sort()"))
        for parent in ("balkan-brass-romani-music", "global-bass-music"):  # balkancore: tradition and electronic music
            expect(p.locator(f'.gr path[data-a="{parent}"][data-b="balkan-electronic-balkancore"]')).to_have_count(1)

    def test_classical_music_as_a_starting_point(self):
        p = self.page
        self.open("/graph/?lang=fr")
        self.assertLess(self.top("classical"), self.top("experimental-soundtracks"))
        for a, children in (("experimental-soundtracks", ["film-music", "electronic-pioneers", "minimalism"]), ("film-music", ["film-music"]), ("art-rock", ["art-rock"])):
            self.open(f"/graph/{a}/?lang=fr")
            for c in children:
                with self.subTest(page=a, child=c):
                    expect(p.locator(f'.gr path.other[data-a="classical"][data-b="{c}"]')).to_have_count(1)
        self.open("/graph/video-game-music/?lang=fr")
        expect(self.box("classical")).to_contain_text("Musique classique")
        # its genres are on the other site: neither its box nor its name in the main line is a link
        self.assertEqual(self.box("classical").evaluate("e => [e.tagName, e.hasAttribute('href')]"), ["SPAN", False])
        expect(p.locator("#graphLine li", has_text="Musique classique")).to_have_count(1)
        expect(p.locator("#graphLine li", has_text="Musique classique").locator("a")).to_have_count(0)
        self.box("classical").click()
        expect(p).to_have_url(re.compile(r"/graph/video-game-music/"))

    def test_every_link_opens_a_page(self):
        self.open("/graph/")
        wrong = self.js("""(() => { const known = new Set([...DB.families, ...DB.subgenres].map(x => '/graph/' + x.id + '/').concat(DB.subgenres.map(s => '/subgenre/' + s.id + '/')));
          const bad = new Set(), d = document.createElement('div');
          for (const id of [null, ...DB.families.map(f => f.id), ...DB.subgenres.map(s => s.id)]) { d.innerHTML = graphDraw(id) + (S[id] ? lineStrip(id) : ''); fixLinks(d);
            d.querySelectorAll('a').forEach(a => { const h = a.getAttribute('href').split('?')[0]; if (!known.has(h)) bad.add(h); }); }
          return [...bad]; })()""")
        self.assertEqual(wrong, [])

    def test_arrowheads(self):
        for a in ("/graph/", "/graph/grunge/"):
            self.open(a)  # each line ends with an arrowhead, whose point touches the top of the child
            self.assertEqual(self.js("""[...document.querySelectorAll('.gr path')].filter(p => { const d = p.getAttribute('d'), m = d.match(/V([\\d.]+)m-4 -5l4 4l4 -4$/);
              const b = document.querySelector(`.gr-b[data-id="${p.dataset.b}"]`).closest('foreignObject'); return !m || +m[1] !== +b.getAttribute('y'); }).length"""), 0)

    def test_link_from_the_family_page(self):
        for w in (1400, 320):
            self.page.set_viewport_size({"width": w, "height": 900})
            self.open("/family/metal/?lang=fr")
            link = self.page.locator("#main .sub-t a")
            expect(link).to_be_in_viewport()
            link.click()
            expect(self.page).to_have_url(re.compile(r"/graph/metal/"))

    def test_unknown_id(self):
        self.open("/graph/constructor/")
        expect(self.page.locator("body")).to_have_class(re.compile("p404"))


class MobileGraph(PageTest):
    viewport = {"width": 400, "height": 800}

    def test_only_the_drawing_scrolls_sideways(self):
        self.open("/graph/death-metal/")
        self.assertLessEqual(self.js("document.documentElement.scrollWidth"), 400)
        b = self.page.locator(".gr-b.on").bounding_box()  # the subgenre is in view
        self.assertTrue(0 <= b["x"] and b["x"] + b["width"] <= 400)


if __name__ == "__main__":
    unittest.main()
