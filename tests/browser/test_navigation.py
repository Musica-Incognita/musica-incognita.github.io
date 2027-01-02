"""Navigation: real addresses without a reload, history, old #/… links, pages not found."""
import re
import unittest

from shared import PageTest, expect


class Navigation(PageTest):
    def test_back_with_the_settings_open(self):
        # regression: the page, still made inert by the drawer, did not receive the focus, which fell on <body>
        p = self.page
        self.open("/ranking/?lang=fr")
        p.click("#brand")
        expect(p.locator(".portal").first).to_be_visible()
        p.click("#settings")
        expect(p.locator("#setclose")).to_be_focused()
        p.go_back()
        expect(p.locator("#main h2").first).to_be_focused()
        expect(p.locator("#setmenu")).not_to_have_class(re.compile(r"\bopen\b"))

    def test_internal_links_without_reload_and_history(self):
        p = self.page
        self.open("/?lang=fr")
        self.mark()
        p.click('.portal a[href="/family/rock/"]')
        expect(p).to_have_url(re.compile(r"/family/rock/\?lang=fr$"))
        expect(self.h2()).to_have_text("Rock")
        p.click('#main a[href="/subgenre/british-invasion/"]')
        expect(p).to_have_url(re.compile(r"/subgenre/british-invasion/\?lang=fr$"))
        p.click('#main a[href="/artist/the-beatles/"]')
        expect(self.h2()).to_have_text("The Beatles")
        expect(p).to_have_title("The Beatles - Musica Incognita")
        # the focus goes to the title of the new page (keyboard, screen reader)
        self.assertEqual(self.js("document.activeElement.tagName"), "H2")
        p.go_back()
        expect(p).to_have_url(re.compile(r"/subgenre/british-invasion/\?lang=fr$"))
        expect(self.h2()).to_have_text("British Invasion")
        p.go_back()
        expect(self.h2()).to_have_text("Rock")
        p.go_forward()
        expect(self.h2()).to_have_text("British Invasion")
        self.assertTrue(self.same_page(), "the internal navigation reloaded the page")

    def test_shared_address_follows_the_page(self):
        # regression: the “Share” button of phones gave the page opened first (canonical address never updated), without its filters
        p = self.page
        shared = lambda: self.js("[document.querySelector('link[rel=canonical]').href, document.querySelector('meta[property=\"og:url\"]').content]")
        site = "https://musica-incognita.github.io"
        self.open("/artist/the-beatles/")
        self.assertEqual(shared(), [site + "/artist/the-beatles/"] * 2)
        p.click('#main a[href="/subgenre/british-invasion/"]')
        expect(self.h2()).to_have_text("British Invasion")
        self.assertEqual(shared(), [site + "/subgenre/british-invasion/"] * 2)
        p.go_back()
        expect(self.h2()).to_have_text("The Beatles")
        self.assertEqual(shared(), [site + "/artist/the-beatles/"] * 2)
        self.open("/?country=FR&comp=f,fx")
        self.assertEqual(shared(), [site + "/?country=FR&comp=f,fx"] * 2)
        self.open("/classical/composers/")
        p.click('.foot-nav a[href="/classical/about/"]')
        expect(p).to_have_url(re.compile("/classical/about/$"))
        self.assertEqual(shared(), [site + "/classical/about/"] * 2)
        self.open("/unknown/")  # 404.html has neither: used everywhere
        self.assertEqual(p.locator('link[rel=canonical], meta[property="og:url"]').count(), 0)

    def test_back_restores_the_scrolling_and_the_lists_of_an_artist_page(self):
        # regression: the central part of an artist page scrolls on its own, the browser does not give its position back; lists collapsed again
        p, part = self.page, "document.querySelector('.pg-main')"
        p.set_viewport_size({"width": 1050, "height": 600})  # narrow: both lists are collapsed
        self.open("/artist/david-bowie/")
        p.click("#albMore")
        p.click("#simList + .all")
        # right at the bottom: brought back before the heights of the page were measured, the position was cut short
        self.js(f"{part}.scrollTop = {part}.scrollHeight")
        p.wait_for_timeout(100)  # the scrolling is announced on the next frame
        left = self.js(f"{part}.scrollTop")
        self.assertGreater(left, 500)
        self.js("[...document.querySelectorAll('#simList a')].at(-1).click()")  # p.click() could scroll by itself
        expect(self.h2()).not_to_have_text("David Bowie")
        self.assertEqual(self.js(f"{part}.scrollTop"), 0)
        p.go_back()
        expect(self.h2()).to_have_text("David Bowie")
        expect(p.locator("#albMore")).to_have_attribute("aria-expanded", "true")
        expect(p.locator("#simList + .all")).to_have_attribute("aria-expanded", "true")
        self.assertEqual(p.locator("ol.al li[hidden], #simList li[hidden]").count(), 0)
        self.assertEqual(self.js(f"{part}.scrollTop"), left)

    def test_back_keeps_the_expanded_lists(self):
        p = self.page
        self.open("/")
        tile = p.locator('.portal[data-fam="rock"]')
        tile.locator(".all").click()
        tile.locator("li a").last.click()
        expect(p.locator("#discList")).to_be_visible()
        p.go_back()
        expect(tile.locator(".clip")).to_have_class(re.compile(r"\bopen\b"))
        self.open("/family/rock/")
        p.click("#famMore")
        p.locator("table.wt.tall").first.locator("tr:not([hidden]) td.t a").last.click()
        expect(p.locator("#albMore, .art-s").first).to_be_visible()
        p.go_back()
        expect(p.locator("#famMore")).to_have_attribute("aria-expanded", "true")
        self.assertEqual(p.locator("tr[data-more][hidden]").count(), 0)

    def test_ctrl_click_opens_a_tab_without_changing_page(self):
        p = self.page
        self.open("/artist/the-beatles/?lang=fr")
        with self.ctx.expect_page() as tab:
            p.click('#main a[href="/subgenre/british-invasion/"]', modifiers=["Control"])
        tab.value.wait_for_load_state()
        self.assertIn("/subgenre/british-invasion/", tab.value.url)
        self.assertRegex(self.path(), r"^/artist/the-beatles/")
        expect(self.h2()).to_have_text("The Beatles")

    def test_artist_page_in_the_family_one_comes_from(self):
        # Ulver: black metal, avant-garde metal, trip-hop. The page keeps the colour and the breadcrumb of the page it was opened from
        p, main = self.page, self.page.locator("#main")
        metal, crumb = "metal", p.locator("#main .crumb a")
        trip = self.js_family("trip-hop")
        self.assertNotEqual(trip, metal)
        ulver = '#main a[href="/artist/ulver/"]'

        def artist_page(fam, sub):
            expect(self.h2()).to_have_text("Ulver")
            expect(main).to_have_attribute("data-fam", fam)
            expect(crumb.nth(1)).to_have_attribute("href", f"/family/{fam}/")
            expect(crumb.nth(2)).to_have_attribute("href", f"/subgenre/{sub}/")

        # address opened directly: first subgenre
        self.open("/artist/ulver/?lang=fr")
        artist_page(metal, "norwegian-black-metal")
        # from a subgenre, then reload, filter, Back and Forward
        self.open("/subgenre/trip-hop/?lang=fr")
        self.page.click("#discMore")  # Ulver, 13th, is collapsed
        p.click(ulver)
        artist_page(trip, "trip-hop")
        p.reload()
        artist_page(trip, "trip-hop")
        p.go_back()
        expect(self.h2()).to_have_text("Trip-hop")
        p.go_forward()
        artist_page(trip, "trip-hop")
        # the other metal subgenre, same family as the first
        self.open("/subgenre/avant-garde-metal/?lang=fr")
        p.click(ulver)
        artist_page(metal, "avant-garde-metal")
        # from the family (search: Ulver is not necessarily among the key artists)
        self.open(f"/family/{trip}/?lang=fr")
        self.js("go('#/artist/ulver')")
        artist_page(trip, "trip-hop")
        # from one artist to the next: the family is kept
        self.open("/subgenre/trip-hop/?lang=fr")
        p.click('#main a[href="/artist/portishead/"]')
        expect(self.h2()).to_have_text("Portishead")
        self.js("go('#/artist/ulver')")
        artist_page(trip, "trip-hop")
        # from a page without a family: first subgenre
        self.js("go('#/ranking')")
        expect(self.h2()).not_to_have_text("Ulver")
        self.js("go('#/artist/ulver')")
        artist_page(metal, "norwegian-black-metal")
        # filtered search: the subgenre of the block that was clicked
        self.open("/?lang=fr&subgenre=norwegian-black-metal,trip-hop")
        p.click('.fres[data-from="#/subgenre/trip-hop"] > .all')  # Ulver is not among the first three
        p.click('.fres[data-from="#/subgenre/trip-hop"] a[href="/artist/ulver/"]')
        artist_page(trip, "trip-hop")

    def test_genre_announced_for_related_artists(self):
        # Massive Attack and Ulver are related through trip-hop: that is the genre announced, not Ulver's first one (black metal),
        # and the page opens under that genre
        p = self.page
        self.page.set_viewport_size({"width": 1100, "height": 900})  # narrow enough for the list to be collapsed
        self.open("/artist/massive-attack/?lang=fr")
        related = p.locator("#simList li", has=p.locator('a[href="/artist/ulver/"]'))
        expect(related.locator("small")).to_have_text("Trip-hop")
        p.click("#simList + .all")  # Ulver is after the first three lines
        related.locator("a").click()
        expect(self.h2()).to_have_text("Ulver")
        expect(p.locator("#main .crumb a").nth(2)).to_have_attribute("href", "/subgenre/trip-hop/")
        # everywhere: the genre announced is that of the breadcrumb of the page opened, and a shared genre if there is one
        fake = self.js("""() => { const l = []; DB.artists.forEach(a => a.subs.forEach(s => a.sim.forEach(([b, w]) => {
          const x = A[b], y = simSub(a, s, x), shared = x.subs.filter(z => a.subs.includes(z));
          if (x.subs.includes(s) ? y !== s : w.includes('s') && !shared.includes(y) && S[y].family !== S[s].family) l.push([a.id, s, b, y]);
        }))); return l; }""")
        self.assertEqual(fake, [])
        # the other artist links announce no origin: that of the page shown
        self.open("/family/rock/?lang=fr")
        self.assertEqual(p.locator("#main a[data-from]").count(), 0)

    def test_band_and_members_first_among_related(self):
        # a band leads to its members, a member to their band and to the other members, before all the other related artists
        p = self.page
        names = lambda: p.locator("#simList li a").evaluate_all("l => l.map(x => x.getAttribute('href').split('/')[2])")
        solos = {"john-lennon", "paul-mccartney", "george-harrison", "ringo-starr"}
        self.open("/artist/the-beatles/?lang=fr")
        self.assertEqual(set(names()[:4]), solos)
        self.open("/artist/george-harrison/?lang=fr")
        self.assertEqual(set(names()[:2]), {"the-beatles", "traveling-wilburys"})
        self.assertLessEqual(solos - {"george-harrison"}, set(names()[2:8]))
        # David Gilmour: Pink Floyd, the other members who have a page, then other progressive rock artists
        self.open("/artist/david-gilmour/?lang=fr")
        self.assertEqual(names()[0], "pink-floyd")
        self.assertEqual(set(names()[1:3]), {"roger-waters", "syd-barrett"})
        self.assertGreaterEqual(len(names()), 8)
        self.open("/artist/george-harrison/?lang=fr")
        expect(p.locator("#simList li", has=p.locator('a[href="/artist/the-beatles/"]'))).to_have_attribute(
            "title", re.compile("Royaume-Uni · groupe et membre$"))
        # John Lennon: his two bands, their other members, then Sean Lennon, before the scene
        self.open("/artist/john-lennon/?lang=fr")
        self.assertEqual(set(names()[:2]), {"the-beatles", "plastic-ono-band"})
        self.assertEqual(set(names()[2:6]), solos - {"john-lennon"} | {"yoko-ono"})
        self.assertEqual(names()[6], "sean-lennon")

    def test_related_artists_from_the_scene_one_comes_from(self):
        # Ulver: related artists from trip-hop first when coming from trip-hop, from black metal otherwise
        p, genres = self.page, lambda: self.page.locator("#simList li small").all_text_contents()
        self.open("/subgenre/trip-hop/?lang=fr")
        p.click("#discMore")  # Ulver, 13th, is collapsed
        p.click('#main a[href="/artist/ulver/"]')
        expect(self.h2()).to_have_text("Ulver")
        self.assertEqual([g == "Trip-hop" for g in genres()[:4]], [True, True, True, False])
        self.open("/?lang=fr")  # opening the same address again would count as a reload: the origin would be kept
        self.open("/artist/ulver/?lang=fr")
        self.assertEqual("Black metal norvégien (deuxième vague)", genres()[0])
        self.assertEqual("Trip-hop", genres()[-1])

    def test_colour_of_related_artists(self):
        # each pill has the colour of its artist's family (that of the page it leads to), not of the page shown
        self.page.set_viewport_size({"width": 1280, "height": 900})  # narrow enough for the list to be collapsed
        self.open("/artist/ulver/?lang=fr")  # metal: trip-hop and other families among the related artists
        self.page.click("#simList + .all")
        links = self.js("""[...document.querySelectorAll('#simList li')].map(li => { const a = li.querySelector('a'), f = S[a.dataset.from.split('/').pop()].family,
          d = document.body.appendChild(document.createElement('i')); d.dataset.fam = f; d.style.color = 'var(--fc)'; const s = getComputedStyle(a), c = getComputedStyle(d).color; d.remove();
          return [f, li.dataset.fam, s.color === c, s.fontWeight >= 500]; })""")
        self.assertGreater(len({f for f, *_ in links}), 1)
        for fam, set_, colour, bold in links:
            self.assertEqual((set_, colour, bold), (fam, True, True))

    def test_album_of_the_scene_one_comes_from_first(self):
        # Ulver: the trip-hop page recommends Perdition City, first album of the page when coming from there; usual order otherwise
        p, albums = self.page, lambda: self.page.locator("ol.al li i").all_text_contents()
        self.open("/artist/ulver/?lang=fr")
        usual = albums()
        self.assertNotEqual(usual[0], "Perdition City")
        self.open("/subgenre/trip-hop/?lang=fr")
        p.click("#discMore")  # Ulver, 13th, is collapsed
        p.click('#main a[href="/artist/ulver/"]')
        expect(self.h2()).to_have_text("Ulver")
        self.assertEqual(albums(), ["Perdition City"] + [x for x in usual if x != "Perdition City"])

    def test_new_tab_keeps_the_family(self):
        self.open("/subgenre/trip-hop/?lang=fr")
        self.page.click("#discMore")  # Ulver, 13th, is collapsed
        with self.ctx.expect_page() as tab:
            self.page.click('#main a[href="/artist/ulver/"]', modifiers=["Control"])
        expect(tab.value.locator("#main")).to_have_attribute("data-fam", self.js_family("trip-hop"))

    def js_family(self, sub):
        """Family of a subgenre, read in the database (page of the site opened if needed)."""
        if not self.page.url.startswith("http"):
            self.open("/?lang=fr")
        return self.js(f"S['{sub}'].family")

    def test_grey_footer_links(self):
        p = self.page
        self.open("/?lang=fr")
        nav = p.locator("#main .foot-nav")
        expect(nav.locator("a", has_text="GitHub")).to_have_attribute("href", re.compile(r"^https://github\.com/"))
        nav.get_by_text("À propos").click()
        expect(p).to_have_url(re.compile(r"/about/\?lang=fr$"))
        expect(self.h2()).to_have_text("À propos")

    def test_page_opened_directly(self):
        r = self.open("/subgenre/british-invasion/?lang=en")
        self.assertEqual(r.status, 200)
        expect(self.h2()).to_have_text("British Invasion")
        expect(self.page).to_have_title("British Invasion - Musica Incognita")

    def test_unknown_id(self):
        # route to a missing id (internal navigation), including the names of Object's properties
        # (“constructor”…): neither an empty page nor a JavaScript error
        for route in ("#/artist/unknown", "#/subgenre/unknown", "#/artist/constructor", "#/subgenre/toString", "#/family/__proto__", "#/artist/%E0", "#/rankingfoo", "#/ranking/x", "#/aboutxyz"):
            with self.subTest(route=route):
                self.open("/?lang=fr")
                self.js(f"go('{route}')")
                expect(self.h2()).to_have_text("Page introuvable")
                expect(self.page).to_have_title("Page introuvable - Musica Incognita")

    def test_old_links_no_longer_supported(self):
        # v3: addresses of v2 (/a/, /g/, /f/, French ids) and older ones give a 404; a “#” is ignored
        for old in ("/a/the-beatles/", "/g/jungle/", "/f/rock/", "/subgenre/rock-psychedelique/", "/family/electronique/",
                    "/classements/", "/a-propos/", "/artist/knaan/"):
            with self.subTest(old=old):
                self.assertEqual(self.page.goto(self.base + old).status, 404)
        self.open("/?lang=fr#/a/the-beatles")
        expect(self.page).to_have_url(re.compile(r"/\?lang=fr#/a/the-beatles$"))
        expect(self.h2()).not_to_have_text("The Beatles")

    def test_folder_without_page_gives_404(self):
        # /family/, /subgenre/, /artist/ (and the folders of the API): the site's 404 page, like GitHub Pages, never the
        # list of files that the local server used to serve
        for path in ("/family/", "/subgenre/", "/artist/", "/api/artists/"):
            with self.subTest(path=path):
                self.assertEqual(self.page.goto(self.base + path).status, 404)
                expect(self.page.locator("h2")).to_have_text("Page introuvable")

    def test_missing_address_404(self):
        p = self.page
        r = self.open("/artist/unknown/?country=FR")
        self.assertEqual(r.status, 404)
        # 404 page in the browser's language (fr-FR), without filters (neither the column nor the “Active filters” band)
        expect(p).to_have_title("Page introuvable - Musica Incognita")
        expect(self.h2()).to_have_text("Page introuvable")
        expect(p.locator("html")).to_have_attribute("lang", "fr")
        expect(p.locator("#side")).to_be_hidden()
        expect(p.locator("#main .filt")).to_have_count(0)
        # same footer as the site, stuck to the bottom of the screen (short page)
        self.assertEqual(p.locator(".foot-nav a").evaluate_all("l => l.map(a => a.textContent)"),
                         ["À propos", "Classement des albums", "Carte", "API", "GitHub"])
        bottom = p.locator(".foot").evaluate("e => e.getBoundingClientRect().bottom + parseFloat(getComputedStyle(e.parentNode).paddingBottom)")
        self.assertAlmostEqual(bottom, self.viewport["height"], delta=1)
        # “Back to the home page” button: a button, never underlined like a link in a paragraph
        button = p.locator("a.btn", has_text="accueil")
        self.assertEqual(button.evaluate("e => getComputedStyle(e).textDecorationLine"), "none")
        self.open("/inexistant/")
        self.mark()
        button.click()
        expect(p.locator("#main .hero")).to_be_visible()
        self.assertEqual(self.path(), "/")
        expect(p.locator("#side")).to_be_visible()  # the filter column comes back, without a reload
        self.assertTrue(self.same_page())

    def test_404_page_with_the_full_header(self):
        # search, random artist, ranking, map, graph and settings, as on the other pages
        p = self.page
        self.open("/a/the-beatles/")
        for button in ("#brand", "#q", "#rnd", "#rank", "#mapbtn", "#graphbtn", "#settings"):
            expect(p.locator("header " + button)).to_be_visible()
        self.choose_lang("en")
        expect(self.h2()).to_have_text("Page not found")
        p.fill("#q", "the beatles")
        p.click('#sugg a[href="/artist/the-beatles/"] >> nth=0')
        expect(self.h2()).to_have_text("The Beatles")
        expect(p.locator("#side")).to_be_visible()
        p.go_back()
        expect(self.h2()).to_have_text("Page not found")
        expect(p.locator("#side")).to_be_hidden()
        p.click("#rank")
        expect(p).to_have_url(re.compile(r"/ranking/$"))


if __name__ == "__main__":
    unittest.main()
