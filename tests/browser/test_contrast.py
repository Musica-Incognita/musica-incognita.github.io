"""Contrast, light and dark: colour scales (grey, gold, families), rule of the two levels (a small element that must stand
out is two levels above its background, a hovered row only one), readable text (WCAG AA: 4.5, or 3 when large), outline of the fields (3)."""
import os
import unittest

from shared import PageTest

# two levels apart: at least 1.22 between greys, 1.18 between a colour and a grey of the same level (barely lighter or darker)
TWO_LEVELS = 1.18
ONE_LEVEL = 1.08  # large surfaces (hovered row): visible, without being heavy
OUTLINE = 1.9  # buttons in light mode: white, set off by their outline
THEMES = ("light", "dark")
PAGES = ("/", "/family/rock/", "/family/classical/", "/subgenre/trip-hop/", "/artist/the-beatles/", "/artist/black-sabbath/", "/artist/portishead/",
         "/ranking/", "/map/?country=BE", "/graph/", "/graph/death-metal/", "/about/", "/api/", "/?country=BE&comp=f", "/not-found/")
if os.environ.get("MI_FAST"):  # check.py --fast
    PAGES = ("/", "/artist/portishead/", "/ranking/")

TOOLS = """
  const canvas = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
  const rgba = s => { canvas.clearRect(0, 0, 1, 1); canvas.fillStyle = s; canvas.fillRect(0, 0, 1, 1); const d = canvas.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const over = (a, b) => a[3] === 1 ? a : [0, 1, 2].map(i => a[i] * a[3] + b[i] * (1 - a[3])).concat(1);
  const luma = v => v.slice(0, 3).map(x => (x /= 255) <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4).reduce((t, x, i) => t + x * [.2126, .7152, .0722][i], 0);
  const ratio = (a, b) => { const [m, n] = [luma(a), luma(b)].sort((x, y) => y - x); return (m + .05) / (n + .05); };
  // real background of an element: transparent ones let the parent's show through
  const backdrop = e => e ? over(rgba(getComputedStyle(e).backgroundColor), backdrop(e.parentElement)) : [255, 255, 255, 1];
  // element that stands out: background two levels above, or a marked enough outline (buttons in light mode)
  const standsOut = (e, p) => { const f = backdrop(p), s = getComputedStyle(e), b = rgba(s.borderTopColor); return ratio(backdrop(e), f) >= TWO || parseFloat(s.borderTopWidth) > 0 && ratio(over(b, f), f) >= OUTLINED; };
  const visible = e => e.checkVisibility({ opacityProperty: true, visibilityProperty: true }) && e.getBoundingClientRect().width > 1;
  const label = e => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (e.classList.length ? '.' + [...e.classList].join('.') : '') + ' “' + e.textContent.trim().slice(0, 25) + '”';
"""


class Contrast(PageTest):
    def pages(self, addresses=PAGES, widths=(1400, 390)):
        for theme in THEMES:
            self.page.emulate_media(color_scheme=theme, reduced_motion="reduce")
            for width in widths:
                self.page.set_viewport_size({"width": width, "height": 900})
                for a in addresses:
                    self.open(a + ("&" if "?" in a else "?") + "lang=fr")
                    self.page.wait_for_timeout(150)
                    yield f"{a} {theme} {width} px"

    def measure(self, body):
        return self.js(f"(() => {{ const TWO = {TWO_LEVELS}, OUTLINED = {OUTLINE};" + TOOLS + body + "})()")

    def test_scales(self):
        # grey, gold and every family: two levels always distinct, and the same lightness at the same level; readable text
        for theme in THEMES:
            self.page.emulate_media(color_scheme=theme)
            self.open("/?lang=fr")
            r = self.measure("""
              const read = (name, fam) => { const e = document.body.appendChild(document.createElement('i')); if (fam) e.dataset.fam = fam;
                e.style.color = `var(${name})`; const c = rgba(getComputedStyle(e).color); e.remove(); return c; };
              const greys = [0, 1, 2, 3, 4].map(i => read('--g-' + i)), scales = { greys }, texts = [];
              scales.gold = [greys[0], null, 2, 3].map(i => typeof i === 'number' ? read('--gold-' + i) : i);
              DB.families.forEach(f => scales[f.id] = [greys[0], 1, 2, 3, 4].map(i => typeof i === 'number' ? read('--f-' + i, f.id) : i));
              const gaps = Object.entries(scales).flatMap(([n, e]) => e.slice(0, 3).map((c, i) => c && e[i + 2] && [n + ' ' + i + '-' + (i + 2), ratio(c, e[i + 2])]).filter(Boolean));
              const levels = Object.entries(scales).flatMap(([n, e]) => e.map((c, i) => c && [n + ' ' + i, ratio(c, greys[i])]).filter(Boolean));
              for (const t of ['--fg', '--mut', '--link']) greys.forEach((g, i) => texts.push([t + ' on grey ' + i, ratio(read(t), g)]));
              for (const [n, e] of Object.entries(scales)) e.forEach((c, i) => c && texts.push(['--fg on ' + n + ' ' + i, ratio(read('--fg'), c)], ['--mut on ' + n + ' ' + i, ratio(read('--mut'), c)]));
              scales.gold.forEach((c, i) => c && texts.push(['--gold-ink on gold ' + i, ratio(read('--gold-ink'), c)]));
              DB.families.forEach(f => [0, 1, 2].forEach(i => texts.push(['--fc on ' + f.id + ' ' + i, ratio(read('--fc', f.id), scales[f.id][i])], ['--fc ' + f.id + ' on grey ' + i, ratio(read('--fc', f.id), greys[i])])));
              return { gaps, levels, texts };""")
            with self.subTest(theme=theme):
                self.assertEqual([x for x in r["gaps"] if x[1] < TWO_LEVELS], [], "two levels too close")
                self.assertEqual([x for x in r["levels"] if x[1] > 1.06], [], "level with a lightness other than the grey of the same rank")
                self.assertEqual([x for x in r["texts"] if x[1] < 4.5], [], "unreadable text")

    def test_elements_and_text(self):
        # one visit of each page (opening it is what takes time), two measures
        for where in self.pages():
            # buttons, pills, labels, segmented controls, counters, keys and code: never tone on tone with their background
            with self.subTest(page=where, measure="elements two levels above the background"):
                self.assertEqual(self.measure("""
                  const els = [...document.querySelectorAll('.btn:not(.quiet), .pill, .tag, .ls a, .ls button, ul.inl li, .ms .sel > span, .lsw, .fold-n:not(:empty), kbd, code, .filt')];
                  // narrow strip of the ranking pages: neighbouring hundreds as quiet buttons, like .quiet
                  const quiet = e => innerWidth <= 1000 && e.matches('.pg-strip .btn:not(.solid)');
                  return els.filter(e => visible(e) && !quiet(e) && !e.closest('.portal, pre')).filter(e => !standsOut(e, e.parentElement)).map(label).slice(0, 8);"""), [])
            # all the text shown: at least 4.5 against its background, 3 if it is large (24 px, or 18.66 px in bold)
            with self.subTest(page=where, measure="readable text"):
                self.assertEqual(self.measure("""
                  const r = new Map(), w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
                  while (w.nextNode()) { const e = w.currentNode.parentElement;
                    if (!w.currentNode.data.trim() || e.closest('script, style, svg, .flag, .foot-nav span, [disabled], .offscreen') || !visible(e)) continue;
                    let o = 1; for (let p = e; p; p = p.parentElement) o *= getComputedStyle(p).opacity;
                    const s = getComputedStyle(e), f = backdrop(e), c = rgba(s.color), t = parseFloat(s.fontSize), k = ratio(over([c[0], c[1], c[2], c[3] * o], f), f);
                    if (k < (t >= 24 || t >= 18.66 && s.fontWeight >= 700 ? 3 : 4.5)) r.set(label(e).split(' “')[0] + ' ' + k.toFixed(2), label(e)); }
                  return [...r.values()].slice(0, 8).map((n, i) => [n, [...r.keys()][i]]);"""), [])

    def test_hovered_rows(self):
        # hovered row: one level above the page (large surface), its buttons and labels two levels above it
        for where in self.pages(("/ranking/", "/artist/portishead/", "/family/rock/"), (1400,)):
            row = self.page.locator("#main ol.al li, #main table.wt tr:has(td)").first
            row.hover()
            with self.subTest(page=where):
                self.assertEqual(self.measure("""
                  const l = document.querySelector('#main :is(ol.al li, table.wt tr:has(td)):hover');
                  return [...l.querySelectorAll('.ls a, .ls button, .tag')].filter(visible).filter(e => !standsOut(e, e.parentElement)).map(label);"""), [])
                gap = self.measure("""
                  const l = document.querySelector('#main :is(ol.al li, table.wt tr:has(td)):hover');
                  return ratio(backdrop(l.matches('tr') ? l.querySelector('td') : l), backdrop(l.parentElement));""")
                self.assertTrue(ONE_LEVEL <= gap < TWO_LEVELS, gap)

    def test_hovered_buttons(self):
        # header and filter column: the background changes on hover (one level), not only the outline; no highlight on its own page
        for theme in THEMES:
            self.page.emulate_media(color_scheme=theme)
            self.page.set_viewport_size({"width": 1400, "height": 900})
            self.open("/ranking/?lang=fr")
            for s in ("#rnd", "#mapbtn", "#settings", "#burger", "aside .side-foot .btn"):
                with self.subTest(theme=theme, button=s):
                    self.page.mouse.move(700, 600)
                    idle = self.measure(f"return backdrop(document.querySelector('{s}'));")
                    self.page.locator(s).first.hover()
                    self.assertGreaterEqual(self.measure(f"const e = document.querySelector('{s}'); return Math.min(ratio(backdrop(e), {idle}), ratio(rgba(getComputedStyle(e).color), backdrop(e)) / 4.5 * {ONE_LEVEL});"), ONE_LEVEL)
            self.page.mouse.move(700, 600)
            self.assertEqual(self.measure("return ratio(backdrop(document.querySelector('#rank')), backdrop(document.querySelector('#rnd')));"), 1)
            self.assertEqual(self.js("document.querySelector('#rank').getAttribute('aria-current')"), "page")

    def test_hovered_pills(self):
        # the background changes when the pill is hovered (not only the link); name and genre readable in the colour of every family
        for theme in THEMES:
            self.page.emulate_media(color_scheme=theme)
            self.page.set_viewport_size({"width": 1400, "height": 900})
            self.open("/artist/portishead/?lang=fr")
            p = self.page.locator("#simList li").first
            idle = self.measure("return backdrop(document.querySelector('#simList li'));")
            p.hover(position={"x": 4, "y": 20})
            with self.subTest(theme=theme):
                self.assertGreaterEqual(self.measure(f"return ratio(backdrop(document.querySelector('#simList li')), {idle});"), ONE_LEVEL)
                self.assertEqual(self.measure("""const li = document.querySelector('#simList li'), f = backdrop(li);
                  return DB.families.filter(x => { li.dataset.fam = x.id; return [li.querySelector('a'), li.querySelector('small')].some(e => ratio(rgba(getComputedStyle(e).color), f) < 4.5); }).map(x => x.id);"""), [])

    def test_field_outlines(self):
        # input fields and lists: an outline of at least 3 against their background
        for where in self.pages(("/", "/map/")):
            with self.subTest(page=where):
                self.assertEqual(self.measure("""
                  return [...document.querySelectorAll('#q, .field, .ms > input')].map(e => [label(e), +ratio(rgba(getComputedStyle(e).borderTopColor), backdrop(e.parentElement)).toFixed(2)]).filter(x => x[1] < 3);"""), [])

    def test_menus(self):
        # settings menu and “Listen” menu: controls and current row two levels above the menu
        for theme in THEMES:
            self.page.emulate_media(color_scheme=theme)
            self.open("/artist/portishead/?lang=fr")
            self.page.locator("#settings").click()
            with self.subTest(theme=theme):
                self.assertTrue(self.measure("const e = document.querySelector('.setmenu .lsw'); return standsOut(e, e.parentElement);"))
            self.page.keyboard.press("Escape")
            self.page.locator(".ls .lsm").first.click()
            self.page.locator(".lsmenu a").nth(1).hover()
            with self.subTest(theme=theme, menu="listen"):
                self.assertGreaterEqual(self.measure("const e = document.querySelector('.lsmenu a:hover'); return ratio(backdrop(e), backdrop(e.parentElement));"), TWO_LEVELS)


if __name__ == "__main__":
    unittest.main()
