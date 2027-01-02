"""Search in the header: suggestions, keyboard, mouse, accessibility (ARIA combobox)."""
import re
import unicodedata
import unittest

from shared import PageTest, expect


class Search(PageTest):
    def test_slash_key(self):
        self.open("/?lang=fr")
        self.page.keyboard.press("/")
        expect(self.page.locator("#q")).to_be_focused()

    def test_suggestions_with_the_keyboard(self):
        p, q = self.page, self.page.locator("#q")
        self.open("/?lang=fr")
        self.mark()
        q.fill("jungle")
        expect(p.locator("#sugg")).to_have_class(re.compile(r"\bopen\b"))
        expect(q).to_have_attribute("aria-expanded", "true")
        expect(q).to_have_attribute("aria-activedescendant", "sugg-0")
        expect(p.locator("#sugg-0")).to_have_attribute("href", "/subgenre/jungle/")
        q.press("ArrowDown")
        expect(q).to_have_attribute("aria-activedescendant", "sugg-1")
        expect(p.locator("#sugg-1")).to_have_attribute("aria-selected", "true")
        expect(p.locator("#sugg-0")).to_have_attribute("aria-selected", "false")
        q.press("ArrowUp")
        expect(q).to_have_attribute("aria-activedescendant", "sugg-0")
        q.press("Enter")
        expect(p).to_have_url(re.compile(r"/subgenre/jungle/\?lang=fr$"))
        expect(self.h2()).to_have_text("Jungle")
        expect(q).to_have_value("")
        expect(q).to_have_attribute("aria-expanded", "false")
        self.assertTrue(self.same_page())

    def test_suggestion_chosen_with_the_mouse(self):
        p = self.page
        self.open("/?lang=fr")
        p.fill("#q", "the beatles")
        p.click('#sugg a[href="/artist/the-beatles/"] >> nth=0')
        expect(self.h2()).to_have_text("The Beatles")
        expect(p.locator("#q")).to_have_value("")
        expect(p.locator("#sugg")).not_to_have_class(re.compile(r"\bopen\b"))

    def test_punctuation_spaces_and_capitals_optional(self):
        # “dr dre” finds “Dr. Dre”: punctuation, spaces, capitals and accents do not count
        p = self.page
        self.open("/?lang=fr")
        for typed, href in (("altin gun", "/artist/altn-gun/"), ("dr dre", "/artist/dr-dre/"), ("DRDRE", "/artist/dr-dre/"), ("ac dc", "/artist/ac-dc/"),
                             ("coeur de pirate", "/artist/cur-de-pirate/"), ("motorhead", "/artist/motorhead/"),
                             ("simon and garfunkel", "/artist/simon-garfunkel/")):
            with self.subTest(typed=typed):
                p.fill("#q", typed)
                expect(p.locator(f'#sugg a[href="{href}"]').first).to_be_visible()

    def test_families_then_subgenres_then_artists(self):
        # three titled groups, always in this order; within a group, the names that start with the input first
        p = self.page
        self.open("/?lang=fr")
        groups = lambda: self.js("""[...document.querySelectorAll('#sugg [role=group]')].map(g => [g.querySelector('.gt').textContent,
            [...g.querySelectorAll('a')].map(a => a.getAttribute('href').split('/')[1]), [...g.querySelectorAll('a')].map(a => a.firstChild.textContent.trim())])""")
        p.fill("#q", "gar")
        (t1, k1, n1), (t2, k2, n2) = groups()
        self.assertEqual([t1, t2], ["Sous-genres", "Artistes"])
        self.assertEqual((set(k1), set(k2)), ({"subgenre"}, {"artist"}))
        starts = lambda names: [unicodedata.normalize("NFD", n).encode("ascii", "ignore").lower().startswith(b"gar") for n in names]  # accents ignored
        for names in (n1, n2):
            self.assertEqual(starts(names), sorted(starts(names), reverse=True), names)
        self.assertEqual(set(starts(n1)), {True, False}, n1)  # “Garage punk” first, then “UK garage & 2-step”
        p.fill("#q", "rock")
        p.wait_for_selector("#sugg .sg-artist a")  # more than 100 subgenres: the artists come with the next batch
        self.assertEqual([x[0] for x in groups()], ["Familles", "Sous-genres", "Artistes"])

    def test_all_results(self):
        # regression (3.5.0): the list stopped at 12 rows, “tri” did not show “Tri Yann”; it scrolls, and nothing is cut off
        p, q = self.page, self.page.locator("#q")
        for width in (1400, 390):
            p.set_viewport_size({"width": width, "height": 800})
            self.open("/?lang=fr")
            for typed in ("tri", "rock", "an"):
                with self.subTest(width=width, typed=typed):
                    q.fill(typed)
                    expected = self.js(f"[DB.families, DB.subgenres, DB.artists].map(l => l.filter(x => searchKey(x.name).includes('{typed}')).length).filter(n => n)")
                    expect(p.locator("#sugg a")).to_have_count(sum(expected))  # beyond 100, the rest arrives when the typing stops
                    self.assertEqual(self.js("[...document.querySelectorAll('#sugg [role=group]')].map(g => g.querySelectorAll('a').length)"), expected)
                    self.assertTrue(self.js("(s => s.scrollHeight > s.clientHeight && s.getBoundingClientRect().bottom <= innerHeight)(document.querySelector('#sugg'))"))
            # with the keyboard: up arrow from the first result, the last one is chosen and visible
            q.press("ArrowUp")
            self.assertTrue(self.js("""(() => { const b = document.querySelector('#sugg').getBoundingClientRect(), l = [...document.querySelectorAll('#sugg a')].pop(), a = l.getBoundingClientRect();
                return l.classList.contains('on') && a.top >= b.top && a.bottom <= b.bottom; })()"""))
            q.fill("tri")
            p.click('#sugg a[href="/artist/tri-yann/"]')
            expect(self.h2()).to_have_text("Tri Yann")

    def test_click_while_the_rest_arrives(self):
        # regression (3.5.1): the list was redrawn between the press and the release of the mouse, the click opened nothing
        p = self.page
        self.open("/?lang=fr")
        p.fill("#q", "an")
        link = p.locator("#sugg-3")
        href = link.get_attribute("href")
        link.hover()
        p.mouse.down()
        expect(p.locator("#sugg a")).to_have_count(self.js("IDX.flatMap(g => g.rows).filter(x => x.k.includes('an')).length"))
        p.mouse.up()
        expect(p).to_have_url(re.compile(re.escape(href)))

    def test_arrow_before_the_end_of_the_list(self):
        # regression (3.5.1): up arrow right after typing, the 100th result was chosen instead of the last
        p, q = self.page, self.page.locator("#q")
        self.open("/?lang=fr")
        total = self.js("IDX.flatMap(g => g.rows).filter(x => x.k.includes('an')).length")
        key = "k => document.querySelector('#q').dispatchEvent(new KeyboardEvent('keydown', { key: k, bubbles: true, cancelable: true }))"
        typed = "document.querySelector('#q').value = 'an'; document.querySelector('#q').dispatchEvent(new Event('input', { bubbles: true }));"
        # input and arrow in the same call: no batch had time to arrive
        self.assertEqual(p.evaluate(f"() => {{ {typed} const n = document.querySelectorAll('#sugg a').length; ({key})('ArrowUp'); return n; }}"), 100)
        expect(q).to_have_attribute("aria-activedescendant", f"sugg-{total - 1}")
        p.evaluate(f"() => {{ {typed} for (let i = 0; i < 100; i++) ({key})('ArrowDown'); }}")
        expect(q).to_have_attribute("aria-activedescendant", "sugg-100")
        expect(p.locator("#sugg a.on")).to_have_count(1)

    def test_rest_added_in_small_batches(self):
        # regression (3.5.1): more than 1,000 rows at once blocked the typing; never more than 100 at a time, without touching the first ones
        p = self.page
        self.open("/?lang=fr")
        p.evaluate("""() => { window.batches = []; new MutationObserver(l => window.batches.push(l.flatMap(m => [...m.addedNodes]).reduce((n, e) =>
            n + (e.nodeType !== 1 ? 0 : e.matches('a') ? 1 : 0), 0))).observe(document.querySelector('#sugg'), { childList: true, subtree: true }); }""")
        p.fill("#q", "an")
        p.evaluate("window.first = document.querySelector('#sugg-0')")
        expect(p.locator("#sugg a")).to_have_count(self.js("IDX.flatMap(g => g.rows).filter(x => x.k.includes('an')).length"))
        batches = self.js("window.batches")
        self.assertGreater(len(batches), 10)
        self.assertLessEqual(max(batches), 100)
        self.assertTrue(self.js("window.first.isConnected"))

    def test_tab_leaves_the_list(self):
        # regression: Tab went through every result, and the list stayed open
        p, q = self.page, self.page.locator("#q")
        self.open("/?lang=fr")
        q.fill("rock")
        expect(p.locator("#sugg")).to_have_class(re.compile(r"\bopen\b"))
        q.press("Tab")
        self.assertFalse(self.js("!!document.activeElement.closest('.searchwrap')"))
        expect(p.locator("#sugg")).not_to_have_class(re.compile(r"\bopen\b"))
        expect(q).to_have_attribute("aria-expanded", "false")
        expect(q).to_have_value("rock")

    def test_click_on_a_group_title(self):
        # regression: clicking “Artists” closed the list and cleared the input
        p, q = self.page, self.page.locator("#q")
        self.open("/?lang=fr")
        q.fill("gar")
        p.locator("#sugg .gt").last.click()
        p.wait_for_timeout(100)
        expect(q).to_have_value("gar")
        expect(q).to_be_focused()
        expect(p.locator("#sugg")).to_have_class(re.compile(r"\bopen\b"))

    def test_names_of_punctuation_or_one_letter(self):
        # regression: “!!!”, without a letter, could not be found; a single letter shows only the exact name (“X”)
        p, q = self.page, self.page.locator("#q")
        self.open("/?lang=fr")
        for typed, names in (("!!!", ["!!!"]), ("x", ["X"]), ("V", ["V"])):
            with self.subTest(typed=typed):
                q.fill(typed)
                self.assertEqual(self.js("[...document.querySelectorAll('#sugg a')].map(a => a.firstChild.textContent.trim())"), names)
        q.fill("!!!")
        q.press("Enter")
        expect(self.h2()).to_have_text("!!!")

    def test_exact_name_chosen_beforehand(self):
        # “Can”: some subgenres contain “can” and come first, but Enter opens the artist
        p, q = self.page, self.page.locator("#q")
        self.open("/?lang=fr")
        q.fill("can")
        expect(p.locator("#sugg a").first).to_have_attribute("href", re.compile("^/(family|subgenre)/"))
        expect(p.locator("#sugg a.on")).to_have_attribute("href", "/artist/can/")
        self.assertTrue(self.js("""(() => { const b = document.querySelector('#sugg').getBoundingClientRect(), a = document.querySelector('#sugg a.on').getBoundingClientRect();
            return a.top >= b.top && a.bottom <= b.bottom; })()"""))
        q.press("Enter")
        expect(self.h2()).to_have_text("Can")

    def test_no_albums(self):
        # an album has no page: neither an album title alone, nor an album next to an artist
        p = self.page
        self.open("/?lang=fr")
        p.fill("#q", "abbey road")
        expect(p.locator("#sugg")).to_contain_text("Aucun résultat")
        p.fill("#q", "portishead")
        expect(p.locator("#sugg a")).to_have_count(1)

    def test_escape_closes_and_clears(self):
        q = self.page.locator("#q")
        self.open("/?lang=fr")
        q.fill("beatles")
        q.press("Escape")
        expect(q).to_have_value("")
        expect(q).to_have_attribute("aria-expanded", "false")
        expect(self.page.locator("#sugg a")).to_have_count(0)

    def test_click_outside_closes_without_clearing(self):
        # regression: the list stayed open (and aria-expanded at true) after a click elsewhere
        q = self.page.locator("#q")
        self.open("/?lang=fr")
        q.fill("beatles")
        expect(q).to_have_attribute("aria-expanded", "true")
        self.page.click("#main h2")
        expect(q).to_have_attribute("aria-expanded", "false")
        expect(q).not_to_have_attribute("aria-activedescendant", re.compile(".*"))
        expect(q).to_have_value("beatles")
        # list closed: neither arrows nor Enter on stale suggestions
        q.press("Enter")
        self.assertEqual(self.path(), "/?lang=fr")

    def test_no_result_and_input_too_short(self):
        p, q = self.page, self.page.locator("#q")
        self.open("/?lang=fr")
        q.fill("zzqxw")
        expect(p.locator("#sugg")).to_contain_text("Aucun résultat")
        expect(q).not_to_have_attribute("aria-activedescendant", re.compile(".*"))
        q.press("Enter")
        self.assertEqual(self.path(), "/?lang=fr")
        q.fill("b")
        expect(p.locator("#sugg")).not_to_have_class(re.compile(r"\bopen\b"))


if __name__ == "__main__":
    unittest.main()
