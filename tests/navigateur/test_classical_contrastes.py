"""Contrastes, en clair et en sombre (mêmes règles que le site principal) : élément qui ressort deux niveaux au-dessus de son fond ou cerné, ligne survolée un
niveau, texte lisible (WCAG AA : 4,5, ou 3 en grand), contour des champs (3)."""
import unittest

import test_classical

PAGES = ("/", "/family/song/", "/family/keyboard/", "/repertoire/romantic-piano-trio/", test_classical.REQ, "/composer/clara-schumann/", "/composers/", "/map/?country=BE", "/about/", "/api/", "/?country=BE", "/introuvable/")
OUTILS = """
  const toile = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
  const rgba = s => { toile.clearRect(0, 0, 1, 1); toile.fillStyle = s; toile.fillRect(0, 0, 1, 1); const d = toile.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const sur = (a, b) => a[3] === 1 ? a : [0, 1, 2].map(i => a[i] * a[3] + b[i] * (1 - a[3])).concat(1);
  const lumi = v => v.slice(0, 3).map(x => (x /= 255) <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4).reduce((t, x, i) => t + x * [.2126, .7152, .0722][i], 0);
  const ratio = (a, b) => { const [m, n] = [lumi(a), lumi(b)].sort((x, y) => y - x); return (m + .05) / (n + .05); };
  const fond = e => e ? sur(rgba(getComputedStyle(e).backgroundColor), fond(e.parentElement)) : [255, 255, 255, 1];
  const ressort = (e, p) => { const f = fond(p), s = getComputedStyle(e), b = rgba(s.borderTopColor); return ratio(fond(e), f) >= 1.15 || parseFloat(s.borderTopWidth) > 0 && ratio(sur(b, f), f) >= 1.9; };
  const visible = e => e.checkVisibility({ opacityProperty: true, visibilityProperty: true }) && e.getBoundingClientRect().width > 1;
  const nom = e => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (e.classList.length ? '.' + [...e.classList].join('.') : '') + ' « ' + e.textContent.trim().slice(0, 25) + ' »';
"""
MESURES = (
    ("""
const r = new Map(), w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
while (w.nextNode()) { const e = w.currentNode.parentElement;
  if (!w.currentNode.data.trim() || e.closest('script, style, svg, .flag, .foot-nav span, .dim') || !visible(e)) continue;
  const s = getComputedStyle(e), f = fond(e), t = parseFloat(s.fontSize), k = ratio(sur(rgba(s.color), f), f);
  if (k < (t >= 24 || t >= 18.66 && s.fontWeight >= 700 ? 3 : 4.5)) r.set(nom(e).split(' «')[0] + ' ' + k.toFixed(2), nom(e)); }
return [...r].slice(0, 8);""", "texte illisible"),
    ("""
return [...document.querySelectorAll('.btn:not(#heroTgl), .tag, ul.inl li, .ls :is(a, button), .ms .sel > span, .lsw, .fold-n:not(:empty), kbd, code, .filt')].filter(e => visible(e) && !e.closest('pre'))
  .filter(e => !ressort(e, e.parentElement)).map(nom).slice(0, 8);""", "ton sur ton"),
    ("""
return [...document.querySelectorAll('#q, .ms > input')].filter(visible).map(e => [nom(e), ratio(rgba(getComputedStyle(e).borderTopColor), fond(e.parentElement))]).filter(x => x[1] < 3);""", "contour des champs"),
    ("return document.documentElement.scrollWidth > innerWidth ? [document.documentElement.scrollWidth] : [];", "défilement latéral"),
)


class Contrastes(test_classical.Base):
    def pages(self, adresses=PAGES, largeurs=(1400, 390)):
        for theme in ("light", "dark"):
            for largeur in largeurs:
                for a in adresses:
                    p = self.open(a, width=largeur, color_scheme=theme, reduced_motion="reduce")
                    p.wait_for_timeout(100)
                    yield f"{a} {theme} {largeur} px", p
                    p.context.close()

    @staticmethod
    def mesure(p, corps):
        return p.evaluate("() => {" + OUTILS + corps + "}")

    def test_texte_et_elements(self):
        for ou, p in self.pages():
            for corps, defaut in MESURES:
                with self.subTest(page=ou, defaut=defaut):
                    self.assertEqual(self.mesure(p, corps), [])

    def test_survol(self):
        for ou, p in self.pages(("/family/song/", test_classical.REQ), (1400,)):
            p.locator("#main :is(ul.wl, ol.al) li").first.hover()
            k = self.mesure(p, "const l = document.querySelector('#main :is(ul.wl, ol.al) li:hover'); return ratio(fond(l), fond(l.parentElement));")
            self.assertTrue(1.06 <= k < 1.18, k)
            repos = self.mesure(p, "return fond(document.querySelector('#rnd'));")
            p.hover("#rnd")
            self.assertGreaterEqual(self.mesure(p, f"return ratio(fond(document.querySelector('#rnd')), {repos});"), 1.06)


if __name__ == "__main__":
    unittest.main()
