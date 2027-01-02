"""Filters: address kept up to date, reload, Back / Forward, multiple-choice lists, display limits."""
import itertools
import re
import unittest

from shared import PageTest, expect


class Filters(PageTest):
    def test_composition_in_the_address_and_on_reload(self):
        p = self.page
        self.open("/?lang=fr")
        p.click("#foldComp summary")
        p.check('#fComp input[value="f"]')
        expect(self.h2()).to_have_text("Recherche filtrée")
        p.check('#fComp input[value="fx"]')
        # readable commas in the address (comp=f,fx, not comp=f%2Cfx)
        expect(p).to_have_url(re.compile(r"/\?lang=fr&comp=f,fx$"))
        # filtered search: no “Active filters” band, the subtitle already gives the filters
        expect(p.locator("#main .filt")).to_have_count(0)
        expect(p.locator("#main .ph .sub-t")).to_be_visible()
        p.reload()
        expect(p.locator('#fComp input[value="f"]')).to_be_checked()
        expect(p.locator('#fComp input[value="fx"]')).to_be_checked()
        expect(self.h2()).to_have_text("Recherche filtrée")
        p.click("#reset")
        expect(p).to_have_url(re.compile(r"/\?lang=fr$"))
        expect(p.locator("#main .hero")).to_be_visible()

    def test_clear_link_of_the_band(self):
        self.open("/artist/the-beatles/?lang=fr&comp=m&ranked=1")
        expect(self.page.locator("#fRanked")).to_be_checked()
        self.page.click("#clearf")
        expect(self.page).to_have_url(re.compile(r"/artist/the-beatles/\?lang=fr$"))
        expect(self.page.locator("#main .filt")).to_have_count(0)

    def test_unknown_values_ignored(self):
        self.open("/?subgenre=constructor&country=toString&comp=q&decade=abc")
        expect(self.page).to_have_url(re.compile(r"/$"))
        expect(self.page.locator("#main .hero")).to_be_visible()

    def test_filters_read_again_on_each_back(self):
        p = self.page
        self.open("/?lang=fr&comp=f")
        p.click('#main a[href^="/artist/"]')
        expect(p).to_have_url(re.compile(r"/artist/[^/]+/\?lang=fr&comp=f$"))
        p.click("#foldComp summary")
        p.uncheck('#fComp input[value="f"]')
        expect(p).to_have_url(re.compile(r"/artist/[^/]+/\?lang=fr$"))
        p.go_back()
        expect(p).to_have_url(re.compile(r"/\?lang=fr&comp=f$"))
        expect(p.locator('#fComp input[value="f"]')).to_be_checked()
        expect(self.h2()).to_have_text("Recherche filtrée")

    def test_artists_collapsed_by_subgenre(self):
        # filtered search: no numbers; 5 artists or more in a subgenre: 3 shown, “Show more” reveals the
        # others; 4 or fewer: all of them, without a button; also as cards on mobile
        p = self.page
        block = lambda s: p.locator(f'.fres[data-from="#/subgenre/{s}"]')
        n_rows = lambda s: block(s).locator("tr:has(td):visible")
        for width in (1400, 390):
            p.set_viewport_size({"width": width, "height": 900})
            self.open("/?lang=fr&country=FR")
            # at first, only the first subgenre of each family is expanded, both if there are only two
            for fam in p.locator(".ffam").all():
                opened = fam.locator(".fres").evaluate_all("l => l.map(e => e.open)")
                self.assertEqual(opened, [i == 0 or len(opened) < 3 for i in range(len(opened))])
            expect(n_rows("downtempo-nu-jazz")).to_have_count(0)
            expect(block("downtempo-nu-jazz").locator("summary span")).to_have_text("3 artistes")
            block("downtempo-nu-jazz").locator("summary span").click()
            expect(block("downtempo-nu-jazz").locator("tr").nth(1).locator("td").first).to_have_text("Air")
            expect(n_rows("downtempo-nu-jazz")).to_have_count(3)
            expect(block("downtempo-nu-jazz").locator(".all")).to_have_count(0)
            button = block("gypsy-jazz").locator(".all")
            expect(n_rows("gypsy-jazz")).to_have_count(3)
            expect(button).to_have_text("Afficher plus (3 artistes)")
            button.click()
            expect(n_rows("gypsy-jazz")).to_have_count(6)
            expect(button).to_have_text("Réduire")
            expect(button).to_have_attribute("aria-expanded", "true")
            # the other subgenres stay collapsed; on return from a page, this one is still expanded
            expect(n_rows("zeuhl-french-prog")).to_have_count(3)
            block("gypsy-jazz").locator('a[href^="/artist/hot-club-de-france/"]').click()
            expect(p).to_have_url(re.compile(r"/artist/hot-club-de-france/"))
            p.go_back()
            expect(n_rows("gypsy-jazz")).to_have_count(6)
            button.click()
            expect(n_rows("gypsy-jazz")).to_have_count(3)
            expect(button).to_have_text("Afficher plus (3 artistes)")
            expect(button).to_be_in_viewport()
            # a change of filter puts everything back as it was at first
            button.click()
            self.js("document.querySelector('#fRanked').click()")
            self.js("document.querySelector('#fRanked').click()")
            expect(n_rows("gypsy-jazz")).to_have_count(3)
            expect(n_rows("downtempo-nu-jazz")).to_have_count(0)
        # the name of a subgenre opens its page
        self.open("/?lang=fr&subgenre=trip-hop")
        block("trip-hop").locator("h4 a").click()
        expect(self.h2()).to_have_text("Trip-hop")

    def test_artist_of_several_countries(self):
        # found with each of their countries, all shown in the results and on their page, the main one first
        p = self.page
        for country in ("GB", "LK"):
            self.open(f"/?lang=en&country={country}&subgenre=global-bass-music")
            row = p.locator("#main tr", has=p.locator('a[href^="/artist/m-i-a/"]')).first
            expect(row.locator("td").nth(1)).to_have_text(re.compile(r"United Kingdom, .*Sri Lanka$"))
        self.open("/artist/m-i-a/?lang=en")
        expect(p.locator(".infobox tr", has_text="Origin").locator(".v")).to_have_text(re.compile(r"United Kingdom, .*Sri Lanka$"))

    def test_most_represented_subgenres_first(self):
        # Jamaica: reggae first, its subgenres from most to least represented, a subgenre with a single artist at the end
        p = self.page
        self.open("/?lang=fr&country=JM")
        blocks = p.locator("#main .fres").evaluate_all(
            "l => l.map(e => [e.dataset.fam, e.dataset.from.replace('#/subgenre/', ''), e.querySelectorAll('td.t').length])")
        self.assertEqual([b[1] for b in blocks[:2]] + [blocks[-1][2]], ["roots-reggae", "dancehall", 1])
        # families in one piece, by number of artists; within each, decreasing numbers
        for country in ("JM", "FR"):
            self.open("/?lang=fr&country=" + country)
            blocks = p.locator("#main .fres").evaluate_all("l => l.map(e => [e.dataset.fam, e.querySelectorAll('td.t').length])")
            fams = [(f, [n for _, n in g]) for f, g in itertools.groupby(blocks, key=lambda b: b[0])]
            self.assertEqual(len(fams), len({f for f, _ in fams}))
            totals = [sum(n) for _, n in fams]
            self.assertEqual(totals, sorted(totals, reverse=True))
            for f, n in fams:
                self.assertEqual(n, sorted(n, reverse=True), f)

    def test_collapsible_families(self):
        # family band: the whole width of the page, number of artists matching the filter; a click collapses the family, still
        # collapsed on return from a page, expanded when a filter changes
        p = self.page
        for width in (1400, 390):
            p.set_viewport_size({"width": width, "height": 900})
            self.open("/?lang=fr&country=JM")
            reggae = p.locator('.ffam[data-fam="reggae-caribbean"]')
            band, blocks = reggae.locator("> summary"), reggae.locator(".fres")
            expect(band.locator("h3")).to_have_text("Reggae & Caraïbes")
            n = len(set(reggae.locator("td.t a").evaluate_all("l => l.map(a => a.getAttribute('href'))")))
            expect(band.locator("span")).to_have_text(f"{n} artistes")
            edges = self.js("['.ffam summary', '#main'].map(s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.right, r.width]; })")
            self.assertAlmostEqual(edges[0][0], edges[1][0], delta=1)
            self.assertAlmostEqual(edges[0][1], edges[1][1], delta=1)
            band.click()
            expect(blocks.first).to_be_hidden()
            p.click('.fres[data-from="#/subgenre/disco"] td.t a')
            expect(self.h2()).not_to_have_text("Recherche filtrée")
            p.go_back()
            expect(self.h2()).to_have_text("Recherche filtrée")
            expect(blocks.first).to_be_hidden()
            band.press("Enter")
            expect(blocks.first).to_be_visible()
            band.click()
            self.js("document.querySelector('#fRanked').click()")
            expect(blocks.first).to_be_visible()

    def test_same_columns_in_every_table(self):
        # identical column widths from one subgenre and one family to the next, with nothing sticking out
        # (YouTube Music: the longest service name on the listening button)
        for lang, width, service in (("fr", 1400, ""), ("es", 1400, "youtube"), ("es", 820, "youtube")):
            self.page.set_viewport_size({"width": width, "height": 900})
            self.open(f"/?lang={lang}&comp=f,nb")
            self.js(f"localStorage.setItem('mi-listen', '{service}')")
            self.page.reload()
            widths, overflow = self.js("""(() => { document.querySelectorAll('.fres').forEach(d => d.open = true);
              document.querySelectorAll('.fres tr[hidden]').forEach(r => r.hidden = false);
              return [[...new Set([...document.querySelectorAll('.fres table')].map(t => [...t.rows[0].cells].map(c => Math.round(c.getBoundingClientRect().width)).join()))],
                [...document.querySelectorAll('.fres td')].filter(c => c.scrollWidth > c.clientWidth + 1).map(c => c.textContent)]; })()""")
            self.assertEqual(len(widths), 1, widths[:3])
            self.assertEqual(overflow, [])
        # mobile, as cards: copy button next to the listening button, not below
        self.page.set_viewport_size({"width": 390, "height": 900})
        tops = self.js("[...document.querySelector('.fres td.lk .ls').children].map(e => Math.round(e.getBoundingClientRect().top))")
        self.assertAlmostEqual(tops[0], tops[1], delta=2)

    def test_show_more_adds_families(self):
        # centred button; each click adds at least a whole family, even after a very large one
        p = self.page
        self.open("/?lang=fr&comp=m")
        fams, more = p.locator(".ffam"), p.locator("#resMore")
        b, m = more.bounding_box(), p.locator("#main").bounding_box()
        self.assertAlmostEqual(b["x"] + b["width"] / 2, m["x"] + m["width"] / 2, delta=2)
        for _ in range(2):
            n = fams.count()
            more.click()
            self.assertGreater(fams.count(), n)

    def test_artist_only_once_per_family(self):
        # within a family, the artist is only in the first of its subgenres shown (the one with the most artists); with a style filter,
        # only the ticked subgenres count
        p = self.page
        blocks = lambda a: p.locator(".fres", has=p.locator(f'td.t a[href^="/artist/{a}/"]')).evaluate_all(
            "l => l.map(e => e.dataset.from.replace('#/subgenre/', ''))")
        for address, artist, expected in (
                ("country=FR", "art-zoyd", ["zeuhl-french-prog"]),
                ("subgenre=zeuhl-french-prog,avant-prog-rio", "art-zoyd", ["avant-prog-rio"]),
                ("subgenre=avant-prog-rio", "art-zoyd", ["avant-prog-rio"]),
                ("country=NO", "ulver", ["norwegian-black-metal", "trip-hop"]),
                ("country=NO&subgenre=avant-garde-metal,trip-hop", "ulver", ["avant-garde-metal", "trip-hop"])):
            with self.subTest(address=address, artist=artist):
                self.open("/?lang=fr&" + address)
                self.assertEqual(blocks(artist), expected)
        expect(p.locator("#main .fres")).to_have_count(2)  # no block for the subgenres that are not ticked

    def test_sections_collapsed_by_default_with_the_number_of_choices(self):
        p = self.page
        self.open("/?lang=fr&comp=f,fx&subgenre=surf-rock")
        for sec in ("#foldComp", "#foldSubgenre"):
            expect(p.locator(sec)).not_to_have_attribute("open", "")
        expect(p.locator("#fComp")).to_be_hidden()
        expect(p.locator("#reset")).to_be_in_viewport()
        expect(p.locator("#foldComp .fold-n")).to_have_text("2")
        expect(p.locator("#foldSubgenre .fold-n")).to_have_text("1")
        p.click("#foldComp summary")
        expect(p.locator('#fComp input[value="f"]')).to_be_visible()
        p.uncheck('#fComp input[value="f"]')
        expect(p.locator("#foldComp .fold-n")).to_have_text("1")

    def test_reset_always_enabled(self):
        p = self.page
        self.open("/?lang=fr")
        expect(p.locator("#reset")).to_be_enabled()
        p.check("#fRanked")
        expect(p.locator("#reset")).to_have_text("Réinitialiser les filtres")
        p.click("#reset")
        expect(p).to_have_url(re.compile(r"/\?lang=fr$"))
        expect(p.locator("#reset")).to_be_enabled()

    def test_tree_locates_the_page(self):
        # regression: the tree looked for the addresses from before version 3; current subgenre in bold, its family expanded
        p = self.page
        for url, family, sub in (("/subgenre/jungle/", "drum-bass", "jungle"), ("/family/rock/", "rock", None), ("/ranking/", None, None)):
            with self.subTest(url=url):
                self.open(url + "?lang=fr")
                p.click("#foldSubgenre > summary")
                expect(p.locator("#tree > details")).to_have_count(self.js("DB.families.length"))
                self.assertEqual(self.js("[...document.querySelectorAll('#tree details[open]')].map(d => d.dataset.f)"), [family] if family else [])
                self.assertEqual(self.js("[...document.querySelectorAll('#tree label.cur input')].map(i => i.dataset.sub)"), [sub] if sub else [])

    def test_lists_built_when_opened(self):
        # the lists of the closed filters were more than half of the elements of the home page
        p = self.page
        for address, fold, field, key in (("/", "#foldSubgenre", "#fDecade", "#msDecade"), ("/classical/", "#foldRepertoire", "#fEra", "#msEra")):
            with self.subTest(address):
                self.open(address)
                self.assertEqual(p.locator("#tree *, .ms .dd *").count(), 0)
                p.click(field)
                expect(p.locator(f"{key} .dd label").first).to_be_visible()
                p.locator(f"{key} .dd label").nth(1).click()
                expect(p.locator(f"{key} .dd input:checked")).to_have_count(1)
                p.keyboard.press("Escape")  # the open list covers the section
                p.click(f"{fold} > summary")
                box = p.locator("#tree input[data-fam]").first
                box.click()
                expect(box).to_be_checked()
                # closed, then another page: up to date when it opens again
                p.click(f"{fold} > summary")
                p.click("#reset")
                p.click(f"{fold} > summary")
                expect(box).not_to_be_checked()

    def test_ranking_link_goes_to_the_start(self):
        # regression: the link in the header reopened the last page viewed; Back does give it back
        p, page = self.page, self.page.locator('.pager >> nth=0').locator('[aria-current="page"]')
        self.open("/ranking/?lang=fr&page=7")
        expect(page).to_have_text("601-700")
        p.locator("#main table.rk td a").first.click()
        expect(p).to_have_url(re.compile(r"/artist/[^?]+/\?lang=fr$"))
        p.click("#rank")
        expect(p).to_have_url(re.compile(r"/ranking/\?lang=fr$"))
        expect(page).to_have_text("1-100")
        p.go_back()
        p.go_back()
        expect(p).to_have_url(re.compile(r"/ranking/\?lang=fr&page=7$"))
        expect(page).to_have_text("601-700")

    def test_family_ticked_in_the_tree(self):
        p = self.page
        self.open("/?lang=fr")
        p.click("#foldSubgenre summary")
        p.check('#tree input[data-fam="rock"]')
        expect(p).to_have_url(re.compile(r"[?&]subgenre=rock-n-roll,surf-rock,british-invasion,"))
        expect(p.locator("#main .ph .sub-t")).to_contain_text("Rock")
        p.uncheck('#tree input[data-fam="rock"]')
        expect(p).to_have_url(re.compile(r"/\?lang=fr$"))

    def test_country_chosen_with_the_keyboard_then_removed(self):
        p = self.page
        self.open("/?lang=fr")
        p.fill("#fCountry", "fran")
        expect(p.locator("#msCountry")).to_have_class(re.compile(r"\bopen\b"))
        p.press("#fCountry", "Enter")
        expect(p).to_have_url(re.compile(r"[?&]country=FR$"))
        expect(p.locator("#fCountry")).to_have_value("")
        expect(p.locator("#msCountry .sel")).to_contain_text("France")
        # the list stays open to tick others (it then covers the chosen countries): Esc closes it
        p.press("#fCountry", "Escape")
        p.click('#msCountry .sel button[data-v="FR"]')
        expect(p).to_have_url(re.compile(r"/\?lang=fr$"))
        expect(p.locator("#msCountry .sel")).to_have_text("")

    def test_country_name_too_long_is_cut(self):
        # pill never wider than the column: “…” at the end of the name, full on hover, cross visible and usable
        p = self.page
        name = "Saint-Vincent-et-les-Grenadines"
        self.open("/?lang=fr&country=VC,FR")
        long, short = p.locator("#msCountry .sel > span").first, p.locator("#msCountry .sel > span").last
        expect(long).to_have_attribute("title", name)
        cut = "e => e.firstElementChild.scrollWidth > e.firstElementChild.clientWidth"
        self.assertTrue(long.evaluate(cut))
        self.assertFalse(short.evaluate(cut))
        edge = lambda e: e.bounding_box()["x"] + e.bounding_box()["width"]
        column = edge(p.locator("#fCountry"))
        self.assertLessEqual(edge(long), column + 1)
        self.assertLess(edge(long.locator("button")), edge(long))
        long.locator("button").click()
        expect(p).to_have_url(re.compile(r"[?&]country=FR$"))

    def test_filters_with_the_keyboard_keep_the_focus(self):
        # the page is redrawn at each choice: the box ticked in the tree, then the next pill, keep the focus
        p = self.page
        self.open("/?lang=fr&country=FR,JP")
        cross = p.locator("#msCountry .sel button")
        expect(cross.first).to_have_accessible_name("Retirer : France")
        cross.first.focus()
        p.keyboard.press("Enter")
        expect(p).to_have_url(re.compile(r"[?&]country=JP$"))
        expect(cross).to_have_count(1)
        expect(cross).to_be_focused()
        p.click("#foldSubgenre > summary")
        case = p.locator('#tree input[data-fam="rock"]')
        case.focus()
        p.keyboard.press("Space")
        expect(case).to_be_checked()
        expect(case).to_be_focused()

    def test_list_closed_when_the_focus_leaves(self):
        p = self.page
        self.open("/?lang=fr")
        p.click("#fCountry")
        expect(p.locator("#msCountry")).to_have_class(re.compile(r"\bopen\b"))
        p.focus("#reset")
        expect(p.locator("#msCountry")).not_to_have_class(re.compile(r"\bopen\b"))

    def test_enter_on_the_closed_list_ticks_nothing(self):
        # regression: Enter on the closed list (Esc) ticked the first country found by the previous input
        p = self.page
        self.open("/?lang=fr")
        p.fill("#fCountry", "fran")
        p.press("#fCountry", "Escape")
        expect(p.locator("#msCountry")).not_to_have_class(re.compile(r"\bopen\b"))
        p.press("#fCountry", "Enter")
        expect(p.locator("#msCountry")).to_have_class(re.compile(r"\bopen\b"))
        self.assertNotIn("country=", self.path())

    def test_click_outside_closes_the_list(self):
        p = self.page
        self.open("/?lang=fr")
        p.fill("#fDecade", "19")
        expect(p.locator("#msDecade")).to_have_class(re.compile(r"\bopen\b"))
        p.click("#main h2")
        expect(p.locator("#msDecade")).not_to_have_class(re.compile(r"\bopen\b"))
        expect(p.locator("#fDecade")).to_have_value("")
        expect(p.locator("#fDecade")).to_have_attribute("aria-expanded", "false")

    def test_decade_ticked_with_the_mouse(self):
        p = self.page
        self.open("/ranking/?lang=fr")
        p.click("#fDecade")
        p.click('#msDecade .dd label:has(input[data-v="1970"])')
        expect(p).to_have_url(re.compile(r"/ranking/\?lang=fr&decade=1970$"))
        # the list stays open to tick others
        expect(p.locator("#msDecade")).to_have_class(re.compile(r"\bopen\b"))

    def test_ranking_pagination(self):
        # one page per hundred, kept in the address; a change of filter goes back to the first;
        # the page is not carried over to the other pages of the site
        p = self.page
        rows, first = p.locator("#main table.rk tr"), p.locator("#main table.rk tr:nth-child(2) td.r")
        self.open("/ranking/?lang=fr")
        expect(rows).to_have_count(101)
        expect(p.locator(".pager").first.locator("button:not(.nav)")).to_have_count(10)
        p.locator(".pager").last.get_by_role("button", name="601-700").click()
        expect(p).to_have_url(re.compile(r"/ranking/\?lang=fr&page=7$"))
        expect(p.locator(".pager").first.locator('[aria-current="page"]')).to_have_text("601-700")
        expect(first).to_contain_text("60")
        p.reload()
        expect(p.locator(".pager").first.locator('[aria-current="page"]')).to_have_text("601-700")
        p.click("#foldComp summary")
        p.check('#fComp input[value="m"]')
        expect(p).to_have_url(re.compile(r"/ranking/\?lang=fr&comp=m$"))
        expect(first).to_contain_text("1")
        p.locator(".pager").first.locator("button:not(.nav)").nth(1).click()
        expect(p).to_have_url(re.compile(r"&page=2$"))
        p.locator("#main table.rk td a").first.click()
        expect(p).to_have_url(re.compile(r"/artist/[^?]+/\?lang=fr&comp=m$"))


if __name__ == "__main__":
    unittest.main()
