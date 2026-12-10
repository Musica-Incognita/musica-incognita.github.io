"""Catalogue du design system (_site/docs/design-system/catalogue.html, écrit par scripts/build.py) : tous les composants du design system dans toutes les tailles (xs à xl)
et variantes. Les composants viennent de assets/app.css (copie de src/style.css) ; la mise en page du catalogue est
dans docs/design-system/catalogue.css. Les icônes sont reprises de src/index.html. En ligne :
https://musica-incognita.github.io/docs/design-system/catalogue.html ; en local : _site/docs/design-system/catalogue.html."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SIZES = ["xs", "sm", "md", "lg", "xl"]


def icons():
    h = (ROOT / "src" / "index.html").read_text(encoding="utf-8")
    out = {k: re.search(r'id="%s"[^>]*>(<svg.*?</svg>)' % k, h).group(1) for k in ("burger", "rnd", "menu")}
    out["mag"] = re.search(r'<svg class="mag".*?</svg>', h).group(0)
    return out


def row(lab, items):
    return f'<div class="row"><span class="lab">{lab}</span>{items}</div>\n'


def body(I):
    S, H = SIZES, []
    H.append('<h3>Échelle</h3><p class="hat">Une seule échelle pour tous les composants. La classe <code>.sz-*</code> se '
             'pose sur un composant ou sur un conteneur (elle s\'applique alors à tout ce qu\'il contient). Sans classe, '
             'chaque composant garde sa taille par défaut.</p>')
    H.append('<div class="tbl"><table class="wt"><tr><th>Taille</th><th>Contrôle</th><th>Icône</th><th>Case</th><th>Texte</th>'
             '<th>Pastille</th><th>Carte</th></tr>' + ''.join(
                 f'<tr><td class="t">{a}</td><td data-l="Contrôle">{b}</td><td data-l="Icône">{c}</td><td data-l="Case">{d}</td><td data-l="Texte">{e}</td><td data-l="Pastille">{f}</td><td data-l="Carte">{g}</td></tr>' for a, b, c, d, e, f, g in [
                     ('xs', '28 px (32 mobile)', '14 px', '12 px', '--t-xs', '--t-2xs, 0 / --s-1', '--r-sm'),
                     ('sm', '32 px (36 mobile)', '16 px', '14 px', '--t-sm', '--t-xs, --s-0 / --s-2', '--r-sm'),
                     ('md', '40 px (44 mobile)', '20 px', '16 px', '--t-ui', '--t-ui, --s-1 / --s-3', '--r-md'),
                     ('lg', '48 px', '24 px', '20 px', '--t-lead', '--t-lead, --s-2 / --s-4', '--r-lg'),
                     ('xl', '56 px', '28 px', '24 px', '--t-md', '--t-md, --s-2 / --s-5', '--r-lg')]) + '</table></div>')
    H.append('<h3>Boutons <small>· .btn</small></h3>')
    for v, lab in [('', 'Standard'), ('solid', 'Plein · .solid'), ('quiet', 'Discret · .quiet'), ('accent', 'Accent · .accent'),
                   ('fam', 'Famille · .fam'), ('on', 'Actif · .on')]:
        H.append(row(lab, ''.join(f'<button class="btn {v} sz-{z}" type="button">{I["rnd"]}{z.upper()}</button>' for z in S)))
    H.append(row('Icône seule · .ic', ''.join(f'<button class="btn ic sz-{z}" type="button" aria-label="{z}">{I["burger"]}</button>' for z in S)))
    H.append(row('Désactivé · :disabled', ''.join(f'<button class="btn sz-{z}" type="button" disabled>{z.upper()}</button>' for z in S)))
    H.append('<h3>Contrôle segmenté <small>· .lsw</small></h3>')
    H.append(row('Tailles', ''.join(f'<div class="lsw sz-{z}" role="group"><button class="on" type="button">EN</button><button type="button">FR</button></div>' for z in S)))
    H.append('<h3>Champs <small>· .field, .search</small></h3>')
    for z in S:
        H.append(row(f'.field.sz-{z}', f'<input class="field sz-{z}" placeholder="Rechercher un pays…">'))
    H.append(row('.search (lg par défaut)', f'<div class="search">{I["mag"]}<input placeholder="Chercher un artiste, un album, un sous-genre…"></div>'))
    H.append(row('.search.sz-sm', f'<div class="search sz-sm">{I["mag"]}<input placeholder="Chercher…"></div>'))
    H.append('<h3>Cases à cocher</h3>')
    H.append(row('Tailles', ''.join(f'<label class="chk sz-{z} row"><input type="checkbox" checked> {z}</label>' for z in S)))
    H.append('<h3>Pastilles <small>· .pill</small></h3>')
    for v, lab in [('', 'Neutre'), ('soft', 'Douce · .soft'), ('solid', 'Pleine · .solid'), ('gold', 'Or · .gold'), ('fam', 'Famille · .fam')]:
        H.append(row(lab, ''.join(f'<span class="pill {v} sz-{z}">{'<span class="star"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3.2l2.7 5.5 6.1.9-4.4 4.3 1 6.1L12 17.1 6.6 20l1-6.1-4.4-4.3 6.1-.9z"/></svg></span> ' if v == "gold" else ""}Pastille {z}</span>' for z in S)))
    H.append(row('Lien (inversé au survol)', ''.join(f'<a class="pill sz-{z}" href="#">Spotify</a>' for z in S)))
    H.append('<h3>Icônes <small>· .icon</small></h3>')
    H.append(row('Tailles', ''.join(I["menu"].replace('<svg ', f'<svg class="icon sz-{z}" ', 1) for z in S)))
    H.append('<h3>Cartes <small>· .card</small></h3><div class="grid">' + ''.join(
        f'<div class="card sz-{z}"><p class="card-h">Carte {z}</p><div class="card-b">Corps de la carte : texte, listes ou tableau.</div></div>' for z in S)
        + '<div class="card plain"><p class="card-h">Carte sans aplat · .plain</p><div class="card-b">Titre sur le fond de la carte.</div></div></div>')
    H.append('<h3>Densité <small>· .dense, .airy</small></h3><div class="grid">' + ''.join(
        f'<div class="stack"><code>{c or "(par défaut)"}</code><div class="tbl {c}"><table class="wt"><tr><th>#</th><th>Artiste</th><th>Origine</th></tr>'
        f'<tr><td class="n">1</td><td class="t">Can</td><td data-l="Origine">Allemagne</td></tr><tr><td class="n">2</td><td class="t">Neu!</td><td data-l="Origine">Allemagne</td></tr></table></div></div>'
        for c in ('dense', '', 'airy')) + '</div>')
    H.append('<h3>Typographie</h3>' + ''.join(f'<div class="row"><span class="lab"><code>--t-{t}</code></span><span class="t-{t}">Écoute ce que tu ne connais pas encore</span></div>'
                                              for t in ('xs', 'sm', 'ui', 'body', 'lead', 'md', 'lg', 'xl', '2xl', '3xl')))
    H.append('<h3>Couleurs</h3>' + ''.join(f'<div class="row"><span class="lab"><code>--{t}</code></span><span class="sw {t}"></span></div>'
                                           for t in ('bg', 'page', 'fg', 'mut', 'line', 'line-strong', 'soft', 'box', 'link', 'gold', 'goldbg', 'f-f', 'f-m', 'f-n', 'fs', 'tint')))
    return ''.join(H)


def write(dest, css_version=""):
    """Écrit le catalogue ; css_version : empreinte de assets/app.css (?v=), comme pour les pages du site."""
    page = f'''<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>Catalogue des composants - Musica Incognita</title>
<link rel="icon" href="../../assets/logo.svg" type="image/svg+xml">
<link rel="stylesheet" href="../../assets/app.css{"?v=" + css_version if css_version else ""}">
<link rel="stylesheet" href="catalogue.css">
</head>
<!-- Page générée par scripts/catalogue.py (lors de scripts/build.py). Composants : assets/app.css (copie de src/style.css). -->
<body class="cat">
<main><div class="w">
<div class="ph"><div class="crumb"><a href="../../index.html">Musica Incognita</a> › Design system</div><h2>Catalogue des composants</h2><div class="sub-t">Tous les composants dans toutes les tailles et variantes · thème selon le système</div></div>
{body(icons())}
<div class="foot">Musica Incognita - design system</div>
</div></main>
</body>
</html>
'''
    dest.write_text(page, encoding="utf-8")
