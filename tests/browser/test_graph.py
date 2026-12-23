"""Genealogy of the subgenres (#/graph): families, one family, one subgenre, search field, link from the subgenre page."""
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
        expect(p.locator(".gr-b")).to_have_count(self.js("DB.families.length + DB.families.filter(f => f.trad).length"))
        # the example that gave the idea: blues, rock, hard rock, metal, from top to bottom
        ys = [self.top(i) for i in ("blues", "rock", "hard-rock-heavy-metal-grunge", "metal")]
        self.assertEqual(ys, sorted(set(ys)))
        self.box("metal").click()
        expect(p).to_have_url(re.compile(r"/graph/metal/\?lang=fr$"))
        self.box("death-metal").click()
        expect(p).to_have_url(re.compile(r"/graph/death-metal/\?lang=fr$"))
        expect(self.h2()).to_have_text("Death metal")
        self.box("death-metal").click()  # box at the centre: page of the subgenre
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

    def test_search_field(self):
        p, rows = self.page, self.page.locator("#graphList a")
        self.open("/graph/?lang=fr")
        p.click("#graphQ")  # empty: the families
        expect(rows).to_have_count(self.js("DB.families.length"))
        p.fill("#graphQ", "beatles")  # no artist here
        expect(rows).to_have_count(0)
        expect(p.locator("#graphList .none")).to_be_visible()
        p.fill("#graphQ", "psyche")
        expect(rows.first).to_contain_text("psyché")
        p.press("#graphQ", "Escape")
        expect(p.locator("#graphList")).to_be_hidden()
        p.fill("#graphQ", "jungle")
        p.press("#graphQ", "Enter")
        expect(p).to_have_url(re.compile(r"/graph/jungle/"))
        p.fill("#graphQ", "metal")  # exact name first: the family, not the first subgenre that contains it
        p.press("#graphQ", "Enter")
        expect(p).to_have_url(re.compile(r"/graph/metal/"))
        p.fill("#graphQ", "shoegaze")
        rows.first.click()
        expect(p).to_have_url(re.compile(r"/graph/shoegaze/"))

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

    def test_only_child_right_below_its_parent(self):
        # regression: greek rock was slightly to the side of psychedelic rock, with an S-shaped line
        for a in ("greek-rock", "jungle", "death-metal", "amapiano"):
            self.open(f"/graph/{a}/")
            with self.subTest(page=a):
                self.assertEqual(self.js("""(() => { const l = [...document.querySelectorAll('.gr path')], n = (k, v) => l.filter(p => p.dataset[k] === v).length;
                  return l.filter(p => n('a', p.dataset.a) === 1 && n('b', p.dataset.b) === 1 && /[HQ]/.test(p.getAttribute('d'))).map(p => p.dataset.a + ' > ' + p.dataset.b); })()"""), [])

    def test_main_line_shows_what_the_tree_does_not(self):
        p, items = self.page, self.page.locator("#graphLine li:visible")
        one_row = "new Set([...document.querySelectorAll('#graphLine li')].filter(e => e.offsetWidth).map(e => e.offsetTop)).size"
        for w in (1400, 320):
            p.set_viewport_size({"width": w, "height": 900})
            for a in ("grunge", "death-metal", "hyperpop-pc-music"):
                self.open(f"/graph/{a}/?lang=fr")
                with self.subTest(page=a, width=w):
                    line = self.js(f"mainLine('{a}').map(i => [S[i].name, !!document.querySelector(`.gr-b[data-id=\"${{i}}\"]`)])")
                    names, first = [n for n, _ in line], [shown for _, shown in line].index(True)
                    self.assertTrue(0 < first < len(line) - 3)
                    want = names[:first] + ["…"] + names[-3:]
                    self.assertEqual(items.all_text_contents(), want)
                    self.assertEqual(p.locator("#main h3").all_text_contents()[:2], ["Lignée principale", "Généalogie"])
                    self.assertEqual(self.js(one_row), 1)
                    p.locator("#graphLine button").click()  # unfolded: everything, still on one line, without widening the page
                    self.assertEqual(items.all_text_contents(), names)
                    self.assertEqual(self.js(one_row), 1)
                    self.assertLessEqual(self.js("document.documentElement.scrollWidth"), w)
        for a in ("tango", "chicago-blues"):  # the tree shows the starting point: no line
            self.open(f"/graph/{a}/")
            expect(p.locator("#graphLine")).to_have_count(0)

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
            expect(old).to_contain_text("Traditionnel")
            expect(new).to_contain_text("Moderne")
        self.assertLess(max(self.top(f + ":trad") for f in regions), self.top("blues"))
        self.box("eastern-europe-balkans:trad").click()
        expect(p).to_have_url(re.compile(r"/graph/eastern-europe-balkans/"))
        framed = p.locator(".gr-b.trad").evaluate_all("l => l.map(e => e.dataset.id).sort()")
        self.assertEqual(framed, self.js("F['eastern-europe-balkans'].subs.filter(x => S[x].trad).sort()"))
        for parent in ("balkan-brass-romani-music", "global-bass-music"):  # balkancore: tradition and electronic music
            expect(p.locator(f'.gr path[data-a="{parent}"][data-b="balkan-electronic-balkancore"]')).to_have_count(1)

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
