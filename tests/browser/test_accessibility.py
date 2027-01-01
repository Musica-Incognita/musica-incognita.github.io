"""Accessibility of both sites: axe-core rules on every kind of page, keyboard (stops, hidden elements, focus), screen readers, large text, high contrast.
Colour contrast has its own tests (test_contrast.py)."""
import re
import unittest
from pathlib import Path

from shared import PageTest, expect

AXE = (Path(__file__).parent / "axe.min.js").read_text(encoding="utf-8")  # axe-core 4.10.3, licence MPL 2.0
TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"]
# known and accepted: the name of a subgenre in its collapsible band is a link (both can be reached with the keyboard), smaller than the band around it
ACCEPTED = {"nested-interactive": ".fres>summary", "target-size": ".fres>summary a"}
MAIN = ["/", "/family/rock/", "/subgenre/jungle/", "/artist/the-beatles/", "/ranking/", "/map/", "/graph/jungle/", "/about/", "/api/", "/?country=FR&comp=f", "/nope/"]
CLASSICAL = ["/classical/", "/classical/family/opera/", "/classical/composers/", "/classical/map/", "/classical/about/", "/classical/api/",
             "/classical/composer/johann-sebastian-bach/", "/classical/?era=baroque", "/classical/timeline/", "/classical/movement/minimal-music/"]


class Accessibility(PageTest):
    def axe(self, pages, width, height):
        p = self.page
        p.set_viewport_size({"width": width, "height": height})
        for address in pages:
            with self.subTest(page=address, width=width):
                self.open(address)
                if "/map/" in address:
                    expect(p.locator("svg.map [data-c]").first).to_be_attached()
                p.evaluate(AXE)
                found = p.evaluate("""([tags, accepted]) => axe.run(document, { resultTypes: ['violations'], runOnly: tags, rules: { 'color-contrast': { enabled: false } } })
                  .then(r => r.violations.flatMap(v => v.nodes.filter(n => !(accepted[v.id] && document.querySelector(n.target[0])?.matches(accepted[v.id])))
                    .slice(0, 3).map(n => `${v.id}: ${n.target[0]} ${n.html.slice(0, 120)}`)))""", [TAGS, ACCEPTED])
                self.assertEqual(found, [])

    def test_axe_main_site_desktop(self):
        self.axe(MAIN, 1400, 900)

    def test_axe_main_site_mobile(self):
        self.axe(MAIN, 400, 850)

    def test_axe_classical_site_desktop(self):
        self.axe(CLASSICAL, 1400, 900)

    def test_axe_classical_site_mobile(self):
        self.axe(CLASSICAL, 400, 850)

    def test_skip_link(self):
        p = self.page
        for address in ("/artist/the-beatles/", "/classical/composers/"):
            with self.subTest(address):
                self.open(address)
                p.keyboard.press("Tab")
                expect(p.locator("#skip")).to_be_focused()
                self.assertGreater(self.js("document.querySelector('#skip').getBoundingClientRect().width"), 80)
                self.assertEqual(self.js("getComputedStyle(document.querySelector('#skip')).clipPath"), "none")
                p.keyboard.press("Enter")
                expect(self.h2()).to_be_focused()
                self.assertNotIn("#", self.path())
                expect(p.locator("#skip")).to_have_css("clip-path", "inset(50%)")

    def test_hidden_subgenres_out_of_reach(self):
        # regression: 463 links hidden by the tiles of the home page received the focus, and the tile scrolled
        p = self.page
        hidden = """[...document.querySelectorAll('.clip:not(.open,.fits)')].flatMap(c => { const b = c.getBoundingClientRect();
          return [...c.querySelectorAll('a')].filter(a => a.getBoundingClientRect().top >= b.bottom - 1 && a.checkVisibility({ visibilityProperty: true })).map(a => a.textContent); })"""
        for address in ("/", "/family/rock/"):
            for width in (1400, 400):
                p.set_viewport_size({"width": width, "height": 850})
                self.open(address)
                self.assertGreater(p.locator(".clip [data-cut]").count(), 5)
                self.assertEqual(self.js(hidden), [])
        # wider: the lines are not the same any more, nothing visible is left out
        self.open("/")
        for width in (1400, 700, 1100):
            p.set_viewport_size({"width": width, "height": 850})
            p.wait_for_timeout(150)
            self.assertEqual(self.js(hidden), [])
            self.assertEqual(self.js("""[...document.querySelectorAll('.clip:not(.open) [data-cut]')].filter(x => x.getBoundingClientRect().bottom <= x.closest('.clip').getBoundingClientRect().bottom).length"""), 0)
        tile = p.locator('.portal[data-fam="rock"]')
        button = tile.locator(".all")
        expect(button).to_have_attribute("aria-expanded", "false")
        button.click()
        expect(button).to_have_attribute("aria-expanded", "true")
        self.assertEqual(tile.locator("[data-cut]").count(), 0)
        tile.locator("li a").last.focus()
        expect(tile.locator("li a").last).to_be_focused()

    def test_every_show_more_button_says_its_state(self):
        for address in ("/", "/family/rock/", "/artist/david-bowie/", "/map/?country=FR", "/?country=FR", "/classical/", "/classical/map/?country=FR"):
            with self.subTest(address):
                self.open(address)
                expect(self.page.locator(".all").first).to_be_attached()
                self.assertEqual(self.page.locator(".all:not([aria-expanded])").count(), 0)

    def test_focus_never_below_the_sticky_bands(self):
        # regression: going back with Shift+Tab, links received the focus below the header or the band of the page
        p = self.page
        below = """(() => { const e = document.activeElement; if (!document.querySelector('#main').contains(e)) return null;
          const r = e.getBoundingClientRect(), t = document.elementFromPoint(r.left + Math.min(r.width / 2, 20), r.top + r.height / 2);
          return !!t && !(e.contains(t) || t.contains(e)) && !!t.closest('header, .ph, .ph-t, .figs') && !t.closest('header, .ph, .ph-t, .figs').contains(e) ? e.textContent.trim().slice(0, 40) : ''; })()"""
        for address, width, height in (("/family/rock/", 1400, 900), ("/family/rock/", 400, 850), ("/subgenre/jungle/", 400, 850), ("/ranking/", 400, 850), ("/", 400, 850),
                                       ("/classical/composers/", 1400, 900), ("/classical/", 400, 850),
                                       ("/classical/timeline/", 1400, 900), ("/classical/timeline/", 400, 850)):
            with self.subTest(page=address, width=width):
                p.set_viewport_size({"width": width, "height": height})
                self.open(address)
                self.js("""(() => { const l = [...document.querySelectorAll('#main .w a[href]')].filter(e => e.checkVisibility({ visibilityProperty: true })), e = l[Math.min(l.length - 1, 90)];
                  e.scrollIntoView(); e.focus(); })()""")
                hidden = []
                for _ in range(45):
                    p.keyboard.press("Shift+Tab")
                    name = self.js(below)
                    if name is None:
                        break
                    if name:
                        hidden.append(name)
                self.assertEqual(hidden, [])

    def test_focus_kept_when_its_element_goes_away(self):
        # regression: focus on <body> after “Show more” of the filtered search and after “clear” in the band of the active filters
        p = self.page
        self.open("/?comp=m")
        families = p.locator(".ffam").count()
        p.locator("#resMore").focus()
        p.keyboard.press("Enter")
        expect(p.locator(".ffam > summary").nth(families)).to_be_focused()
        for address in ("/ranking/?country=FR", "/classical/composers/?country=FR"):
            self.open(address)
            p.locator("#clearf").focus()
            p.keyboard.press("Enter")
            expect(p.locator("#clearf")).to_have_count(0)
            expect(self.h2()).to_be_focused()

    def test_number_of_results_announced(self):
        p = self.page
        for address, text in (("/ranking/?lang=en", "artist"), ("/classical/composers/?lang=en", "work")):
            self.open(address)
            live = p.locator("#live[role=status]")
            expect(live).to_have_text("")
            p.focus("#fCountry")
            p.keyboard.type("fran")
            p.keyboard.press("Enter")
            expect(live).to_have_text(re.compile(rf"^Results with the filters: [\d,]+ {text}s$"))
            p.click("#reset")
            expect(live).to_have_text(re.compile(rf"^No filter: [\d,]+ {text}s$"))

    def test_map_with_the_arrows(self):
        # regression: 207 stops of the Tab key to cross the map
        p = self.page
        for address in ("/map/?lang=en", "/classical/map/?lang=en"):
            with self.subTest(address):
                self.open(address)
                stop = p.locator('svg.map [tabindex="0"]')
                expect(stop).to_have_count(1)
                stop.focus()
                code = lambda: self.js("document.activeElement.dataset.c")
                p.keyboard.press("Home")
                first = code()
                p.keyboard.press("ArrowRight")
                second = code()
                self.assertNotEqual(first, second)
                names = [self.js(f"country('{c}')") for c in (first, second)]
                self.assertEqual(names, sorted(names))
                p.keyboard.press("ArrowLeft")
                self.assertEqual(code(), first)
                p.keyboard.press("ArrowUp")  # before the first one: the last one
                last = code()
                p.keyboard.press("End")
                self.assertEqual(code(), last)
                p.keyboard.press("i")
                self.assertTrue(self.js("country(document.activeElement.dataset.c)").startswith("I"))
                expect(stop).to_have_count(1)
                chosen = code()
                p.keyboard.press("Enter")
                expect(p).to_have_url(re.compile(rf"country={chosen}"))
                expect(p.locator(f'svg.map [data-c="{chosen}"]')).to_be_focused()
                # zoomed in on this country: the map follows the focus
                p.keyboard.press("End")
                self.assertTrue(self.js("""(() => { const a = document.activeElement.getBoundingClientRect(), b = document.querySelector('svg.map').getBoundingClientRect(), x = a.left + a.width / 2, y = a.top + a.height / 2;
                  return x >= b.left && x <= b.right && y >= b.top && y <= b.bottom; })()"""))


class LargeText(PageTest):
    """Default text size of the browser at 24 px instead of 16: the texts follow, nothing goes beyond the screen."""
    def test_text_size_of_the_browser(self):
        browser = self.page.context.browser.browser_type.launch(args=["--blink-settings=defaultFontSize=24"])
        try:
            for width, height in ((1500, 900), (1280, 800), (400, 850)):
                page = browser.new_page(viewport={"width": width, "height": height})
                for address in ("/", "/artist/the-beatles/", "/ranking/", "/?country=FR", "/graph/jungle/", "/classical/", "/classical/composers/", "/classical/timeline/"):
                    with self.subTest(page=address, width=width):
                        page.goto(self.base + address)
                        page.wait_for_selector("#main .w")
                        page.wait_for_timeout(200)
                        self.assertEqual(page.evaluate("getComputedStyle(document.body).fontSize"), "22.5px")
                        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)
                        self.assertEqual(page.evaluate("""[...document.querySelectorAll('header > *')].filter(e => e.checkVisibility() && !e.matches('.skip'))
                          .filter(e => { const r = e.getBoundingClientRect(); return r.right > innerWidth + 1 || r.left < -1; }).map(e => e.id || e.className)"""), [])
                page.close()
        finally:
            browser.close()


class HighContrast(PageTest):
    def test_chosen_state_with_forced_colours(self):
        # Windows high contrast: the backgrounds are replaced, the chosen segment must still stand out
        self.page.emulate_media(forced_colors="active")
        for address in ("/", "/classical/"):
            self.open(address)
            self.page.click("#settings")
            on, off, system = self.js("""(() => { const e = document.body.appendChild(Object.assign(document.createElement('i'), { id: 'sys' })), s = document.createElement('style');
              s.textContent = '#sys{background:Highlight}'; document.head.append(s);
              return ['#themesw button.on', '#themesw button:not(.on)', '#sys'].map(x => getComputedStyle(document.querySelector(x)).backgroundColor); })()""")
            self.assertEqual(on, system)
            self.assertNotEqual(off, system)


if __name__ == "__main__":
    unittest.main()
