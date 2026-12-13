"""Contrastes, en clair et en sombre : échelles de couleur (gris, or, familles), règle des deux niveaux (un petit élément qui
doit ressortir est deux niveaux au-dessus de son fond, une ligne survolée un seul), texte lisible (WCAG AA : 4,5, ou 3 en grand), contour des champs (3)."""
import os
import unittest

from commun import PageTest

# deux niveaux d'écart : 1,22 au moins entre gris, 1,18 entre une couleur et un gris de même niveau (à peine plus claire ou foncée)
DEUX_NIVEAUX = 1.18
UN_NIVEAU = 1.08  # grandes surfaces (ligne survolée) : visible, sans peser
CONTOUR = 1.9  # boutons en clair : blancs, détachés par leur contour
THEMES = ("light", "dark")
PAGES = ("/", "/family/rock/", "/family/classical/", "/subgenre/trip-hop/", "/artist/the-beatles/", "/artist/black-sabbath/", "/artist/portishead/",
         "/ranking/", "/map/?country=BE", "/about/", "/api/", "/?country=BE&comp=f", "/introuvable/")
if os.environ.get("MI_FAST"):  # check.py --fast
    PAGES = ("/", "/artist/portishead/", "/ranking/")

OUTILS = """
  const toile = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
  const rgba = s => { toile.clearRect(0, 0, 1, 1); toile.fillStyle = s; toile.fillRect(0, 0, 1, 1); const d = toile.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const sur = (a, b) => a[3] === 1 ? a : [0, 1, 2].map(i => a[i] * a[3] + b[i] * (1 - a[3])).concat(1);
  const lumi = v => v.slice(0, 3).map(x => (x /= 255) <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4).reduce((t, x, i) => t + x * [.2126, .7152, .0722][i], 0);
  const ratio = (a, b) => { const [m, n] = [lumi(a), lumi(b)].sort((x, y) => y - x); return (m + .05) / (n + .05); };
  // fond réel d'un élément : les fonds transparents laissent voir celui du parent
  const fond = e => e ? sur(rgba(getComputedStyle(e).backgroundColor), fond(e.parentElement)) : [255, 255, 255, 1];
  // élément qui ressort : fond deux niveaux au-dessus, ou contour assez marqué (boutons en clair)
  const ressort = (e, p) => { const f = fond(p), s = getComputedStyle(e), b = rgba(s.borderTopColor); return ratio(fond(e), f) >= DEUX || parseFloat(s.borderTopWidth) > 0 && ratio(sur(b, f), f) >= CERNE; };
  const visible = e => e.checkVisibility({ opacityProperty: true, visibilityProperty: true }) && e.getBoundingClientRect().width > 1;
  const nom = e => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (e.classList.length ? '.' + [...e.classList].join('.') : '') + ' « ' + e.textContent.trim().slice(0, 25) + ' »';
"""


class Contrastes(PageTest):
    def pages(self, adresses=PAGES, largeurs=(1400, 390)):
        for theme in THEMES:
            self.page.emulate_media(color_scheme=theme, reduced_motion="reduce")
            for largeur in largeurs:
                self.page.set_viewport_size({"width": largeur, "height": 900})
                for a in adresses:
                    self.open(a + ("&" if "?" in a else "?") + "lang=fr")
                    self.page.wait_for_timeout(150)
                    yield f"{a} {theme} {largeur} px"

    def mesure(self, corps):
        return self.js(f"(() => {{ const DEUX = {DEUX_NIVEAUX}, CERNE = {CONTOUR};" + OUTILS + corps + "})()")

    def test_echelles(self):
        # gris, or et chaque famille : deux niveaux toujours distincts, et même clarté pour un même niveau ; texte lisible
        for theme in THEMES:
            self.page.emulate_media(color_scheme=theme)
            self.open("/?lang=fr")
            r = self.mesure("""
              const lire = (nom, fam) => { const e = document.body.appendChild(document.createElement('i')); if (fam) e.dataset.fam = fam;
                e.style.color = `var(${nom})`; const c = rgba(getComputedStyle(e).color); e.remove(); return c; };
              const gris = [0, 1, 2, 3, 4].map(i => lire('--g-' + i)), ech = { gris }, texte = [];
              ech.or = [gris[0], null, 2, 3].map(i => typeof i === 'number' ? lire('--gold-' + i) : i);
              DB.families.forEach(f => ech[f.id] = [gris[0], 1, 2, 3, 4].map(i => typeof i === 'number' ? lire('--f-' + i, f.id) : i));
              const ecarts = Object.entries(ech).flatMap(([n, e]) => e.slice(0, 3).map((c, i) => c && e[i + 2] && [n + ' ' + i + '-' + (i + 2), ratio(c, e[i + 2])]).filter(Boolean));
              const niveaux = Object.entries(ech).flatMap(([n, e]) => e.map((c, i) => c && [n + ' ' + i, ratio(c, gris[i])]).filter(Boolean));
              for (const t of ['--fg', '--mut', '--link']) gris.forEach((g, i) => texte.push([t + ' sur gris ' + i, ratio(lire(t), g)]));
              for (const [n, e] of Object.entries(ech)) e.forEach((c, i) => c && texte.push(['--fg sur ' + n + ' ' + i, ratio(lire('--fg'), c)], ['--mut sur ' + n + ' ' + i, ratio(lire('--mut'), c)]));
              ech.or.forEach((c, i) => c && texte.push(['--gold-ink sur or ' + i, ratio(lire('--gold-ink'), c)]));
              DB.families.forEach(f => [0, 1, 2].forEach(i => texte.push(['--fc sur ' + f.id + ' ' + i, ratio(lire('--fc', f.id), ech[f.id][i])], ['--fc ' + f.id + ' sur gris ' + i, ratio(lire('--fc', f.id), gris[i])])));
              return { ecarts, niveaux, texte };""")
            with self.subTest(theme=theme):
                self.assertEqual([x for x in r["ecarts"] if x[1] < DEUX_NIVEAUX], [], "deux niveaux trop proches")
                self.assertEqual([x for x in r["niveaux"] if x[1] > 1.06], [], "niveau d'une autre clarté que le gris de même rang")
                self.assertEqual([x for x in r["texte"] if x[1] < 4.5], [], "texte illisible")

    def test_elements_deux_niveaux_au_dessus_du_fond(self):
        # boutons, pastilles, étiquettes, contrôles segmentés, compteurs, touches et code : jamais ton sur ton avec leur fond
        for ou in self.pages():
            with self.subTest(page=ou):
                self.assertEqual(self.mesure("""
                  const els = [...document.querySelectorAll('.btn:not(.quiet), .pill, .tag, .ls a, .ls button, ul.inl li, .ms .sel > span, .lsw, .fold-n:not(:empty), kbd, code, .filt')];
                  // bande étroite des pages du classement : centaines voisines en boutons discrets, comme .quiet
                  const discret = e => innerWidth <= 800 && e.matches('.pg-strip .btn:not(.solid)');
                  return els.filter(e => visible(e) && !discret(e) && !e.closest('.portal, pre')).filter(e => !ressort(e, e.parentElement)).map(nom).slice(0, 8);"""), [])

    def test_lignes_survolees(self):
        # ligne survolée : un niveau au-dessus de la page (grande surface), ses boutons et étiquettes deux niveaux au-dessus d'elle
        for ou in self.pages(("/ranking/", "/artist/portishead/", "/family/rock/"), (1400,)):
            ligne = self.page.locator("#main ol.al li, #main table.wt tr:has(td)").first
            ligne.hover()
            with self.subTest(page=ou):
                self.assertEqual(self.mesure("""
                  const l = document.querySelector('#main :is(ol.al li, table.wt tr:has(td)):hover');
                  return [...l.querySelectorAll('.ls a, .ls button, .tag')].filter(visible).filter(e => !ressort(e, e.parentElement)).map(nom);"""), [])
                ecart = self.mesure("""
                  const l = document.querySelector('#main :is(ol.al li, table.wt tr:has(td)):hover');
                  return ratio(fond(l.matches('tr') ? l.querySelector('td') : l), fond(l.parentElement));""")
                self.assertTrue(UN_NIVEAU <= ecart < DEUX_NIVEAUX, ecart)

    def test_boutons_survoles(self):
        # en-tête et colonne des filtres : le fond change au survol (un niveau), pas seulement le contour ; pas de mise en valeur sur sa page
        for theme in THEMES:
            self.page.emulate_media(color_scheme=theme)
            self.page.set_viewport_size({"width": 1400, "height": 900})
            self.open("/ranking/?lang=fr")
            for s in ("#rnd", "#mapbtn", "#settings", "#burger", "aside .side-foot .btn"):
                with self.subTest(theme=theme, bouton=s):
                    self.page.mouse.move(700, 600)
                    repos = self.mesure(f"return fond(document.querySelector('{s}'));")
                    self.page.locator(s).first.hover()
                    self.assertGreaterEqual(self.mesure(f"const e = document.querySelector('{s}'); return Math.min(ratio(fond(e), {repos}), ratio(rgba(getComputedStyle(e).color), fond(e)) / 4.5 * {UN_NIVEAU});"), UN_NIVEAU)
            self.page.mouse.move(700, 600)
            self.assertEqual(self.mesure("return ratio(fond(document.querySelector('#rank')), fond(document.querySelector('#rnd')));"), 1)
            self.assertEqual(self.js("document.querySelector('#rank').getAttribute('aria-current')"), "page")

    def test_pastilles_survolees(self):
        # le fond change au survol de la pastille (pas seulement du lien) ; nom et genre lisibles dans la couleur de chaque famille
        for theme in THEMES:
            self.page.emulate_media(color_scheme=theme)
            self.page.set_viewport_size({"width": 1400, "height": 900})
            self.open("/artist/portishead/?lang=fr")
            p = self.page.locator("#simList li").first
            repos = self.mesure("return fond(document.querySelector('#simList li'));")
            p.hover(position={"x": 4, "y": 20})
            with self.subTest(theme=theme):
                self.assertGreaterEqual(self.mesure(f"return ratio(fond(document.querySelector('#simList li')), {repos});"), UN_NIVEAU)
                self.assertEqual(self.mesure("""const li = document.querySelector('#simList li'), f = fond(li);
                  return DB.families.filter(x => { li.dataset.fam = x.id; return [li.querySelector('a'), li.querySelector('small')].some(e => ratio(rgba(getComputedStyle(e).color), f) < 4.5); }).map(x => x.id);"""), [])

    def test_texte_lisible(self):
        # tout le texte affiché : 4,5 au moins avec son fond, 3 s'il est grand (24 px, ou 18,66 px en gras)
        for ou in self.pages():
            with self.subTest(page=ou):
                self.assertEqual(self.mesure("""
                  const r = new Map(), w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
                  while (w.nextNode()) { const e = w.currentNode.parentElement;
                    if (!w.currentNode.data.trim() || e.closest('script, style, svg, .flag, .foot-nav span, [disabled], .offscreen') || !visible(e)) continue;
                    let o = 1; for (let p = e; p; p = p.parentElement) o *= getComputedStyle(p).opacity;
                    const s = getComputedStyle(e), f = fond(e), c = rgba(s.color), t = parseFloat(s.fontSize), k = ratio(sur([c[0], c[1], c[2], c[3] * o], f), f);
                    if (k < (t >= 24 || t >= 18.66 && s.fontWeight >= 700 ? 3 : 4.5)) r.set(nom(e).split(' «')[0] + ' ' + k.toFixed(2), nom(e)); }
                  return [...r.values()].slice(0, 8).map((n, i) => [n, [...r.keys()][i]]);"""), [])

    def test_contour_des_champs(self):
        # champs de saisie et listes : un contour d'au moins 3 avec leur fond
        for ou in self.pages(("/", "/map/")):
            with self.subTest(page=ou):
                self.assertEqual(self.mesure("""
                  return [...document.querySelectorAll('#q, .field, .ms > input')].map(e => [nom(e), +ratio(rgba(getComputedStyle(e).borderTopColor), fond(e.parentElement)).toFixed(2)]).filter(x => x[1] < 3);"""), [])

    def test_menus(self):
        # menu des paramètres et menu « Écouter » : contrôles et ligne courante deux niveaux au-dessus du menu
        for theme in THEMES:
            self.page.emulate_media(color_scheme=theme)
            self.open("/artist/portishead/?lang=fr")
            self.page.locator("#settings").click()
            with self.subTest(theme=theme):
                self.assertTrue(self.mesure("const e = document.querySelector('.setmenu .lsw'); return ressort(e, e.parentElement);"))
            self.page.keyboard.press("Escape")
            self.page.locator(".ls .lsm").first.click()
            self.page.locator(".lsmenu a").nth(1).hover()
            with self.subTest(theme=theme, menu="écouter"):
                self.assertGreaterEqual(self.mesure("const e = document.querySelector('.lsmenu a:hover'); return ratio(fond(e), fond(e.parentElement));"), DEUX_NIVEAUX)


if __name__ == "__main__":
    unittest.main()
