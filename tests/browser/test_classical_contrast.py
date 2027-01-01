"""Contrast, light and dark (same rules as the main site): an element that stands out is two levels above its background or outlined, a hovered row one
level, readable text (WCAG AA: 4.5, or 3 when large), outline of the fields (3)."""
import unittest

import test_classical

PAGES = ("/", "/family/song/", "/family/keyboard/", "/repertoire/romantic-piano-trio/", test_classical.REQ, "/composer/clara-schumann/", "/composers/", "/timeline/", "/movement/minimal-music/", "/map/?country=BE", "/about/", "/api/", "/?country=BE", "/introuvable/")
TOOLS = """
  const canvas = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
  const rgba = s => { canvas.clearRect(0, 0, 1, 1); canvas.fillStyle = s; canvas.fillRect(0, 0, 1, 1); const d = canvas.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const over = (a, b) => a[3] === 1 ? a : [0, 1, 2].map(i => a[i] * a[3] + b[i] * (1 - a[3])).concat(1);
  const luma = v => v.slice(0, 3).map(x => (x /= 255) <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4).reduce((t, x, i) => t + x * [.2126, .7152, .0722][i], 0);
  const ratio = (a, b) => { const [m, n] = [luma(a), luma(b)].sort((x, y) => y - x); return (m + .05) / (n + .05); };
  const backdrop = e => e ? over(rgba(getComputedStyle(e).backgroundColor), backdrop(e.parentElement)) : [255, 255, 255, 1];
  const standsOut = (e, p) => { const f = backdrop(p), s = getComputedStyle(e), b = rgba(s.borderTopColor); return ratio(backdrop(e), f) >= 1.15 || parseFloat(s.borderTopWidth) > 0 && ratio(over(b, f), f) >= 1.9; };
  const visible = e => e.checkVisibility({ opacityProperty: true, visibilityProperty: true }) && e.getBoundingClientRect().width > 1;
  const label = e => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (e.classList.length ? '.' + [...e.classList].join('.') : '') + ' “' + e.textContent.trim().slice(0, 25) + '”';
"""
MEASURES = (
    ("""
const r = new Map(), w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
while (w.nextNode()) { const e = w.currentNode.parentElement;
  if (!w.currentNode.data.trim() || e.closest('script, style, svg, .flag, .foot-nav span, .dim') || !visible(e)) continue;
  const s = getComputedStyle(e), f = backdrop(e), t = parseFloat(s.fontSize), k = ratio(over(rgba(s.color), f), f);
  if (k < (t >= 24 || t >= 18.66 && s.fontWeight >= 700 ? 3 : 4.5)) r.set(label(e).split(' “')[0] + ' ' + k.toFixed(2), label(e)); }
return [...r].slice(0, 8);""", "unreadable text"),
    ("""
return [...document.querySelectorAll('.btn:not(#heroTgl), .tag, ul.inl li, .ls :is(a, button), .ms .sel > span, .lsw, .fold-n:not(:empty), kbd, code, .filt')].filter(e => visible(e) && !e.closest('pre'))
  .filter(e => !standsOut(e, e.parentElement)).map(label).slice(0, 8);""", "tone on tone"),
    ("""
return [...document.querySelectorAll('#q, .ms > input')].filter(visible).map(e => [label(e), ratio(rgba(getComputedStyle(e).borderTopColor), backdrop(e.parentElement))]).filter(x => x[1] < 3);""", "outline of the fields"),
    ("return document.documentElement.scrollWidth > innerWidth ? [document.documentElement.scrollWidth] : [];", "sideways scrolling"),
)


class Contrast(test_classical.Base):
    def pages(self, addresses=PAGES, widths=(1400, 390)):
        for theme in ("light", "dark"):
            for width in widths:
                for a in addresses:
                    p = self.open(a, width=width, color_scheme=theme, reduced_motion="reduce")
                    p.wait_for_timeout(100)
                    yield f"{a} {theme} {width} px", p
                    p.context.close()

    @staticmethod
    def measure(p, body):
        return p.evaluate("() => {" + TOOLS + body + "}")

    def test_text_and_elements(self):
        for where, p in self.pages():
            for body, default in MEASURES:
                with self.subTest(page=where, default=default):
                    self.assertEqual(self.measure(p, body), [])

    def test_timeline_tiles(self):  # drawn in an SVG, which the other measures leave out
        for where, p in self.pages(("/timeline/",), (1400,)):
            with self.subTest(page=where):
                self.assertEqual(self.measure(p, """return [...document.querySelectorAll('.tl-m :is(h3 a, h3 small, p, .pill, .pill small)')]
                  .map(e => { const f = backdrop(e); return [label(e), +ratio(over(rgba(getComputedStyle(e).color), f), f).toFixed(2)]; }).filter(x => x[1] < 4.5).slice(0, 8);"""), [])
                p.locator(".tl-m .pill").first.hover()
                self.assertGreater(self.measure(p, "const e = document.querySelector('.tl-m .pill:hover small'), f = backdrop(e); return ratio(rgba(getComputedStyle(e).color), f);"), 4.5)

    def test_hover(self):
        for where, p in self.pages(("/family/song/", test_classical.REQ), (1400,)):
            p.locator("#main :is(ul.wl, ol.al) li").first.hover()
            k = self.measure(p, "const l = document.querySelector('#main :is(ul.wl, ol.al) li:hover'); return ratio(backdrop(l), backdrop(l.parentElement));")
            self.assertTrue(1.06 <= k < 1.18, k)
            idle = self.measure(p, "return backdrop(document.querySelector('#rnd'));")
            p.hover("#rnd")
            self.assertGreaterEqual(self.measure(p, f"return ratio(backdrop(document.querySelector('#rnd')), {idle});"), 1.06)


if __name__ == "__main__":
    unittest.main()
