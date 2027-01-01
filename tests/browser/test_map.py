"""World map (#/map): countries chosen with a click, framing, random country, list of the most represented countries."""
import re
import unittest

from shared import PageTest, expect


class WorldMap(PageTest):
    def open_map(self, query="?lang=fr"):
        self.open("/map/" + query)
        self.page.wait_for_selector('.map path[data-c="FR"]')

    def vb_width(self):
        return float(self.page.get_attribute(".map", "viewBox").split()[2])

    def test_click_adds_then_removes_the_country(self):
        p, br = self.page, self.page.locator('.map path[data-c="BR"]')
        self.open_map()
        expect(self.h2()).to_have_text("Carte du monde")
        br.click()
        expect(p).to_have_url(re.compile(r"/map/\?lang=fr&country=BR$"))
        expect(br).to_have_class(re.compile(r"\bon\b"))
        expect(p.locator("#main h3").first).to_contain_text("Brésil")
        expect(p.locator("#main [data-rows] li").first).to_be_visible()
        br.click()
        expect(p).to_have_url(re.compile(r"/map/\?lang=fr$"))
        expect(br).not_to_have_class(re.compile(r"\bon\b"))

    def test_country_from_the_filter_field_frames_the_map(self):
        p = self.page
        self.open_map()
        world = self.vb_width()
        p.fill("#fCountry", "andor")
        p.press("#fCountry", "Enter")
        expect(p).to_have_url(re.compile(r"country=AD$"))
        self.assertLess(self.vb_width(), world / 10)
        expect(p.locator('.map circle[data-c="AD"]')).to_have_class(re.compile(r"\bon\b"))
        p.click('[data-z="0"]')
        self.assertAlmostEqual(self.vb_width(), world, delta=1)

    def test_most_represented_countries_on_two_rows(self):
        p = self.page
        self.open_map()
        tops = p.evaluate("[...document.querySelectorAll('[data-fit] li')].filter(l => l.offsetParent).map(l => l.offsetTop)")
        self.assertEqual(len(set(tops)), 2)
        expect(p.locator("[data-fit] li").first).to_contain_text("États-Unis")
        p.locator("[data-pick]").first.click()
        expect(p).to_have_url(re.compile(r"country=US$"))

    def test_random_country(self):
        p = self.page
        self.open_map("?lang=fr&country=FR,DE")
        p.click("[data-rnd-country]")
        expect(p).to_have_url(re.compile(r"/map/\?lang=fr&country=[A-Z]{2}$"))
        self.assertNotIn(p.url[-2:], ("FR", "DE"))

    def test_tooltip_on_hover(self):
        p = self.page
        self.open_map()
        p.locator('.map path[data-c="BR"]').hover()
        expect(p.locator(".map .tip")).to_have_class(re.compile(r"\bshow\b"))
        expect(p.locator(".map .tip")).to_contain_text(re.compile(r"Brésil · \d+ artistes"))

    def test_every_country_has_a_name(self):
        # a country without an artist is not in the database: its name comes from the browser, never its code (“FM · 0 artists”)
        codes = "[...document.querySelectorAll('.map [data-c]')].filter(e => [e.dataset.c, undefined, ''].includes(country(e.dataset.c))).map(e => e.dataset.c)"
        for lang, name in (("en", "Micronesia"), ("fr", "Micronésie"), ("es", "Micronesia")):
            with self.subTest(lang):
                self.open_map("?lang=" + lang)
                self.assertEqual(self.page.evaluate(codes), [])
                self.assertTrue(self.page.get_attribute('.map [data-c="FM"]', "aria-label").startswith(name + " · "))

    def test_somaliland_and_northern_cyprus(self):
        # regression: grey areas that belonged to no country under the mouse. Points of the map (viewBox) inside each of them
        self.open_map()
        for country, point in {'SO': (62641, 20863), 'CY': (58313, 11522)}.items():
            with self.subTest(country):
                self.assertEqual(self.page.evaluate("""([x, y]) => { const s = document.querySelector('.map');
                  return [...s.querySelectorAll('path')].filter(e => e.isPointInFill(new DOMPoint(x, y))).map(e => e.dataset.c || 'none'); }""", list(point)), [country])

    def test_wheel_alone_scrolls_the_page(self):
        # regression: the wheel always zoomed, the page no longer scrolled above the map
        p = self.page
        self.open_map()
        world, box = self.vb_width(), p.locator(".map").bounding_box()
        p.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        y0 = p.evaluate("scrollY")
        p.mouse.wheel(0, 300)
        p.wait_for_function(f"scrollY > {y0}")
        self.assertAlmostEqual(self.vb_width(), world, delta=1)
        expect(p.locator(".map-hint")).to_have_class(re.compile(r"\bshow\b"))
        # the page has scrolled: mouse put back at the centre of the map (its position depends on the length of the page)
        box = p.locator(".map").bounding_box()
        p.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        p.keyboard.down("Control")
        p.mouse.wheel(0, -300)
        p.keyboard.up("Control")
        self.assertLess(self.vb_width(), world)

    def test_zoom_capped_at_four_clicks(self):
        # each click on + doubles the zoom, up to × 16: the fifth one changes nothing
        p = self.page
        self.open_map()
        plus, widths = p.locator('.map-z [data-z="2"]'), [self.vb_width()]
        for _ in range(5):
            plus.click()
            widths.append(self.vb_width())
        self.assertAlmostEqual(widths[0] / widths[4], 16, delta=0.25)
        self.assertAlmostEqual(widths[5], widths[4], delta=0.01)

    def test_map_button_shows_the_whole_world_again(self):
        p, plus = self.page, self.page.locator('.map-z [data-z="2"]')
        self.open_map()
        world = p.get_attribute(".map", "viewBox")
        # from the map itself, then coming back from another page; a chosen country stays chosen, without being framed
        for elsewhere in (False, True):
            with self.subTest(elsewhere=elsewhere):
                p.locator('.map path[data-c="BR"]').click()
                plus.click()
                self.assertNotEqual(p.get_attribute(".map", "viewBox"), world)
                if elsewhere:
                    p.click("#rank")
                    expect(p.locator(".map")).to_have_count(0)
                p.click("#mapbtn")
                expect(p.locator(".map")).to_have_attribute("viewBox", world)
                expect(p.locator('.map path[data-c="BR"]')).to_have_class(re.compile(r"\bon\b"))
                p.locator('.map path[data-c="BR"]').click()
        # the browser's “back” button does keep the view
        plus.click()
        view = p.get_attribute(".map", "viewBox")
        p.click("#rank")
        expect(p.locator(".map")).to_have_count(0)
        p.go_back()
        expect(p.locator(".map")).to_have_attribute("viewBox", view)

    def test_right_click_does_not_choose(self):
        # regression: a right (or middle) click on a country added it to the filter
        p = self.page
        self.open_map()
        for button in ("right", "middle"):
            p.locator('.map path[data-c="BR"]').click(button=button)
            p.wait_for_timeout(200)
            self.assertNotIn("country=", p.url, button)

    def test_country_with_the_keyboard(self):
        p, br = self.page, self.page.locator('.map path[data-c="BR"]')
        self.open_map()
        expect(br).to_have_attribute("tabindex", "-1")  # a single Tab stop on the map: the country reached (arrows: test_accessibility.py)
        br.focus()
        expect(br).to_have_attribute("tabindex", "0")
        self.assertEqual(p.locator('.map [data-c][tabindex="0"]').count(), 1)
        expect(p.locator(".map .tip")).to_contain_text("Brésil")
        p.keyboard.press("Enter")
        expect(p).to_have_url(re.compile(r"country=BR$"))
        expect(br).to_be_focused()
        expect(br).to_have_attribute("aria-pressed", "true")
        p.keyboard.press(" ")
        expect(p).to_have_url(re.compile(r"/map/\?lang=fr$"))

    def test_tooltip_up_to_date_after_the_click(self):
        # regression: the tooltip kept its old text until the next movement of the mouse
        p, br = self.page, self.page.locator('.map path[data-c="BR"]')
        self.open_map()
        br.hover()
        expect(p.locator(".map .tip")).not_to_contain_text("dans le filtre")
        br.click()
        expect(p.locator(".map .tip")).to_contain_text("dans le filtre")


class TouchMap(PageTest):
    """Map under the fingers (real touch events, through the protocol of Chromium)."""
    viewport = {"width": 400, "height": 850}

    def setUp(self):
        super().setUp()
        self.ctx.close()
        self.ctx = self.browser.new_context(viewport=self.viewport, locale=self.locale, has_touch=True, is_mobile=True)
        self.page = self.ctx.new_page()
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.addCleanup(self.ctx.close)
        self.cdp = self.ctx.new_cdp_session(self.page)

    def slide(self, *fingers, steps=8):
        """Fingers that slide together, each from a point to another."""
        send = lambda kind, pts: self.cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": x, "y": y, "id": i} for i, (x, y) in enumerate(pts)]})
        send("touchStart", [a for a, _ in fingers])
        for k in range(1, steps + 1):
            send("touchMove", [(a[0] + (b[0] - a[0]) * k / steps, a[1] + (b[1] - a[1]) * k / steps) for a, b in fingers])
            self.page.wait_for_timeout(16)
        send("touchEnd", [])
        self.page.wait_for_timeout(200)

    def view(self):
        return [float(x) for x in self.page.get_attribute(".map", "viewBox").split()]

    def test_one_finger_scrolls_two_move_the_map(self):
        p = self.page
        for site in ("", "/classical"):
            with self.subTest(site=site):
                self.open(site + "/map/?lang=fr")
                p.wait_for_selector('.map path[data-c="FR"]')
                expect(p.locator(".sub-t")).to_contain_text("deux doigts")
                expect(p.locator(".sub-t")).not_to_contain_text("molette")
                box = p.locator(".map").bounding_box()
                x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
                before = self.view()
                # one finger up: the page scrolls, the map does not move, no country is chosen
                self.slide(((x, y), (x, y - 120)))
                self.assertGreater(self.js("scrollY"), 60)
                self.assertEqual(self.view(), before)
                self.js("scrollTo(0, 0)")
                p.wait_for_timeout(100)
                # one finger sideways: nothing moves, the hint is shown
                self.slide(((x - 60, y), (x + 60, y)))
                expect(p.locator(".map-hint")).to_have_class(re.compile(r"\bshow\b"))
                expect(p.locator(".map-hint")).to_have_text("Deux doigts pour déplacer la carte")
                self.assertEqual(self.view(), before)
                # two fingers apart: zoom; then together to the right: the map follows; the page does not scroll
                self.slide(((x - 20, y), (x - 80, y)), ((x + 20, y), (x + 80, y)))
                zoomed = self.view()
                self.assertLess(zoomed[2], before[2] / 2)
                self.slide(((x - 40, y), (x + 20, y + 30)), ((x + 40, y), (x + 100, y + 30)))
                moved = self.view()
                self.assertAlmostEqual(moved[2], zoomed[2], delta=zoomed[2] / 50)
                self.assertAlmostEqual(moved[0], zoomed[0] - 60 * zoomed[2] / box["width"], delta=zoomed[2] / 30)
                self.assertLess(moved[1], zoomed[1])
                self.assertEqual(self.js("scrollY"), 0)
                expect(p).to_have_url(re.compile(r"/map/\?lang=fr$"))

    def test_touch_chooses_a_country(self):
        p = self.page
        self.open("/map/?lang=fr")
        p.wait_for_selector('.map path[data-c="BR"]')
        b = p.locator('.map path[data-c="BR"]').bounding_box()
        p.touchscreen.tap(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2)
        expect(p).to_have_url(re.compile(r"country=BR$"))


if __name__ == "__main__":
    unittest.main()
