"""“Listen” button: menu of services on the first click, service remembered, setting in the “Settings” menu."""
import unittest

from shared import PageTest, expect


class Listen(PageTest):
    def setUp(self):
        super().setUp()
        # no request to the services: their search pages are simulated
        self.ctx.route("https://**/*", lambda r: r.fulfill(body="ok") if "127.0.0.1" not in r.request.url else r.continue_())

    def test_first_click_menu_then_service_remembered(self):
        p = self.page
        self.open("/artist/the-beatles/?lang=fr")
        ls = p.locator(".ls").first
        # no service yet: a single “Listen” button, which opens the menu (Tidal first)
        expect(ls.locator("a.lsgo")).to_have_count(0)
        expect(ls.locator(".lsm")).to_have_text("Écouter")
        ls.locator(".lsm").click()
        menu = p.locator("#lsmenu")
        expect(menu).to_be_visible()
        expect(ls.locator(".lsm")).to_have_attribute("aria-expanded", "true")
        self.assertEqual(menu.locator("a").all_inner_texts(),
                         ["Tidal", "Spotify", "YouTube Music", "Apple Music", "Amazon Music", "Deezer", "Qobuz"])
        expect(menu.locator("a").first).to_have_attribute("href", "https://listen.tidal.com/search?q=The%20Beatles%20Abbey%20Road")
        # Deezer chosen: the search opens, the service is remembered for every album
        with self.ctx.expect_page() as tab:
            menu.locator('a[data-s="deezer"]').click()
        tab.value.close()
        expect(menu).to_be_hidden()
        expect(ls.locator("a.lsgo")).to_have_text("Deezer")
        expect(ls.locator("a.lsgo")).to_have_attribute("href", "https://www.deezer.com/search/The%20Beatles%20Abbey%20Road")
        # in the service's colours on hover only: Deezer purple, white text
        p.mouse.move(5, 5)
        expect(ls.locator("a.lsgo")).not_to_have_css("background-color", "rgb(162, 56, 255)")
        ls.locator("a.lsgo").hover()
        expect(ls.locator("a.lsgo")).to_have_css("background-color", "rgb(162, 56, 255)")
        expect(ls.locator("a.lsgo")).to_have_css("color", "rgb(238, 238, 238)")
        self.assertEqual(p.locator(".ls a.lsgo").count(), p.locator(".ls").count())
        # no menu next to the link: the service is changed in the “Settings” menu
        expect(p.locator(".ls .lsm")).to_have_count(0)
        self.assertEqual(p.evaluate("localStorage.getItem('mi-listen')"), "deezer")
        # kept from one page to the next; the setting in the “Settings” menu shows it
        self.open("/subgenre/shoegaze/?lang=fr")
        expect(p.locator(".ls a.lsgo").first).to_have_text("Deezer")
        self.settings()
        expect(p.locator("#listensel")).to_have_value("deezer")
        # “Ask each time”: back to the “Listen” button
        p.select_option("#listensel", "")
        expect(p.locator(".ls .lsm").first).to_have_text("Écouter")
        self.assertIsNone(p.evaluate("localStorage.getItem('mi-listen')"))
        p.select_option("#listensel", "tidal")
        expect(p.locator(".ls a.lsgo").first).to_have_text("Tidal")

    def test_qobuz_in_the_shop_of_the_language(self):
        p = self.page
        for lang, shop in (("en", "us-en"), ("es", "es-es"), ("fr", "fr-fr")):
            self.open(f"/artist/the-beatles/?lang={lang}")
            p.evaluate("localStorage.removeItem('mi-listen')")
            p.reload()
            p.locator(".ls .lsm").first.click()
            url = f"https://www.qobuz.com/{shop}/search?q=The%20Beatles%20Abbey%20Road"
            expect(p.locator('#lsmenu a[data-s="qobuz"]')).to_have_attribute("href", url)
            p.evaluate("localStorage.setItem('mi-listen', 'qobuz')")
            p.reload()
            expect(p.locator(".ls a.lsgo").first).to_have_attribute("href", url)

    def test_menu_follows_the_album_clicked(self):
        # menu open on one album, click on “Listen” of another: a single anchor, the second button
        p = self.page
        self.open("/subgenre/british-invasion/?lang=fr")
        b = p.locator(".ls .lsm")
        b.nth(2).click()
        b.nth(0).click()
        expect(p.locator("#lsmenu")).to_be_visible()
        expect(p.locator(".lsm.anch")).to_have_count(1)
        expect(b.nth(0)).to_have_attribute("aria-expanded", "true")
        expect(b.nth(2)).to_have_attribute("aria-expanded", "false")

    def test_menu_with_the_keyboard_and_closing(self):
        p = self.page
        self.open("/artist/the-beatles/?lang=fr")
        b = p.locator(".ls .lsm").first
        b.focus()
        p.keyboard.press("Enter")
        expect(p.locator("#lsmenu a").first).to_be_focused()
        p.keyboard.press("Escape")
        expect(p.locator("#lsmenu")).to_be_hidden()
        expect(b).to_be_focused()
        expect(b).to_have_attribute("aria-expanded", "false")
        # second click on the button: the menu closes
        b.click()
        expect(p.locator("#lsmenu")).to_be_visible()
        b.click()
        expect(p.locator("#lsmenu")).to_be_hidden()
        # click elsewhere: closed
        b.click()
        p.mouse.click(5, 600)
        expect(p.locator("#lsmenu")).to_be_hidden()


if __name__ == "__main__":
    unittest.main()
