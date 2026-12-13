"""Catalogue du design system (_site/docs/design-system/catalogue.html en anglais, catalogue.fr.html en français, écrits par scripts/build.py) : tous les composants du design system dans toutes les tailles (xs à xl)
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


def body(I, fr):
    """Corps du catalogue, en anglais ou (fr) en français : L(anglais, français)."""
    S, H = SIZES, []
    L = lambda en, f: f if fr else en
    H.append(L('<h3>Scale</h3><p class="hat">A single scale for every component. The <code>.sz-*</code> class goes on a component '
               'or on a container (it then applies to everything inside). Without a class, each component keeps its '
               'default size.</p>',
               '<h3>Échelle</h3><p class="hat">Une seule échelle pour tous les composants. La classe <code>.sz-*</code> se '
               'pose sur un composant ou sur un conteneur (elle s\'applique alors à tout ce qu\'il contient). Sans classe, '
               'chaque composant garde sa taille par défaut.</p>'))
    cols = L(['Size', 'Control', 'Icon', 'Checkbox', 'Text', 'Pill', 'Card'],
             ['Taille', 'Contrôle', 'Icône', 'Case', 'Texte', 'Pastille', 'Carte'])
    H.append('<div class="tbl"><table class="wt"><tr>' + ''.join(f'<th>{c}</th>' for c in cols) + '</tr>' + ''.join(
                 f'<tr><td class="t">{line[0]}</td>' + ''.join(f'<td data-l="{c}">{v}</td>' for c, v in zip(cols[1:], line[1:])) + '</tr>' for line in [
                     ('xs', '28 px (32 mobile)', '14 px', '12 px', '--t-xs', '--t-2xs, 0 / --s-1', '--r-sm'),
                     ('sm', '32 px (36 mobile)', '16 px', '14 px', '--t-sm', '--t-xs, --s-0 / --s-2', '--r-sm'),
                     ('md', '40 px (44 mobile)', '20 px', '16 px', '--t-ui', '--t-ui, --s-1 / --s-3', '--r-md'),
                     ('lg', '48 px', '24 px', '20 px', '--t-lead', '--t-lead, --s-2 / --s-4', '--r-lg'),
                     ('xl', '56 px', '28 px', '24 px', '--t-md', '--t-md, --s-2 / --s-5', '--r-lg')]) + '</table></div>')
    H.append('<h3>' + L('Buttons', 'Boutons') + ' <small>· .btn</small></h3>')
    for v, lab in [('', 'Standard'), ('solid', L('Solid', 'Plein') + ' · .solid'), ('quiet', L('Quiet', 'Discret') + ' · .quiet'), ('accent', 'Accent · .accent'),
                   ('fam', L('Family', 'Famille') + ' · .fam'), ('on', L('Active', 'Actif') + ' · .on')]:
        H.append(row(lab, ''.join(f'<button class="btn {v} sz-{z}" type="button">{I["rnd"]}{z.upper()}</button>' for z in S)))
    H.append(row(L('Icon only', 'Icône seule') + ' · .ic', ''.join(f'<button class="btn ic sz-{z}" type="button" aria-label="{z}">{I["burger"]}</button>' for z in S)))
    H.append(row(L('Disabled', 'Désactivé') + ' · :disabled', ''.join(f'<button class="btn sz-{z}" type="button" disabled>{z.upper()}</button>' for z in S)))
    H.append('<h3>' + L('Segmented control', 'Contrôle segmenté') + ' <small>· .lsw</small></h3>')
    H.append(row(L('Sizes', 'Tailles'), ''.join(f'<div class="lsw sz-{z}" role="group"><button class="on" type="button">EN</button><button type="button">FR</button></div>' for z in S)))
    H.append('<h3>' + L('Fields', 'Champs') + ' <small>· .field, .search</small></h3>')
    for z in S:
        H.append(row(f'.field.sz-{z}', f'<input class="field sz-{z}" placeholder="{L("Search for a country…", "Rechercher un pays…")}">'))
    H.append(row(L('.search (lg by default)', '.search (lg par défaut)'), f'<div class="search">{I["mag"]}<input placeholder="{L("Search for an artist, album or subgenre…", "Chercher un artiste, un album, un sous-genre…")}"></div>'))
    H.append(row('.search.sz-sm', f'<div class="search sz-sm">{I["mag"]}<input placeholder="{L("Search…", "Chercher…")}"></div>'))
    H.append(L('<h3>Checkboxes</h3>', '<h3>Cases à cocher</h3>'))
    H.append(row(L('Sizes', 'Tailles'), ''.join(f'<label class="chk sz-{z} row"><input type="checkbox" checked> {z}</label>' for z in S)))
    H.append('<h3>' + L('Pills', 'Pastilles') + ' <small>· .pill</small></h3>')
    for v, lab in [('', L('Neutral', 'Neutre')), ('soft', L('Soft', 'Douce') + ' · .soft'), ('solid', L('Solid', 'Pleine') + ' · .solid'),
                   ('gold', L('Gold', 'Or') + ' · .gold'), ('fam', L('Family', 'Famille') + ' · .fam')]:
        H.append(row(lab, ''.join(f'<span class="pill {v} sz-{z}">{'<span class="star"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3.2l2.7 5.5 6.1.9-4.4 4.3 1 6.1L12 17.1 6.6 20l1-6.1-4.4-4.3 6.1-.9z"/></svg></span> ' if v == "gold" else ""}{L("Pill", "Pastille")} {z}</span>' for z in S)))
    H.append(row(L('Link (inverted on hover)', 'Lien (inversé au survol)'), ''.join(f'<a class="pill sz-{z}" href="#">Spotify</a>' for z in S)))
    H.append('<h3>' + L('Icons', 'Icônes') + ' <small>· .icon</small></h3>')
    H.append(row(L('Sizes', 'Tailles'), ''.join(I["menu"].replace('<svg ', f'<svg class="icon sz-{z}" ', 1) for z in S)))
    H.append('<h3>' + L('Cards', 'Cartes') + ' <small>· .card</small></h3><div class="grid">' + ''.join(
        f'<div class="card sz-{z}"><p class="card-h">{L("Card", "Carte")} {z}</p><div class="card-b">{L("Body of the card: text, lists or table.", "Corps de la carte : texte, listes ou tableau.")}</div></div>' for z in S)
        + '<div class="card plain">' + L('<p class="card-h">Card without a fill · .plain</p><div class="card-b">Title on the background of the card.</div>',
                                         '<p class="card-h">Carte sans aplat · .plain</p><div class="card-b">Titre sur le fond de la carte.</div>') + '</div></div>')
    H.append('<h3>' + L('Density', 'Densité') + ' <small>· .dense, .airy</small></h3><div class="grid">' + ''.join(
        f'<div class="stack"><code>{c or L("(default)", "(par défaut)")}</code><div class="tbl {c}"><table class="wt"><tr><th>#</th><th>{L("Artist", "Artiste")}</th><th>{L("Origin", "Origine")}</th></tr>'
        f'<tr><td class="n">1</td><td class="t">Can</td><td data-l="{L("Origin", "Origine")}">{L("Germany", "Allemagne")}</td></tr><tr><td class="n">2</td><td class="t">Neu!</td><td data-l="{L("Origin", "Origine")}">{L("Germany", "Allemagne")}</td></tr></table></div></div>'
        for c in ('dense', '', 'airy')) + '</div>')
    H.append(L('<h3>Typography</h3>', '<h3>Typographie</h3>') + ''.join(f'<div class="row"><span class="lab"><code>--t-{t}</code></span><span class="t-{t}">{L('Listen to what you don’t know yet', 'Écoute ce que tu ne connais pas encore')}</span></div>'
                                              for t in ('xs', 'sm', 'ui', 'body', 'lead', 'md', 'lg', 'xl', '2xl', '3xl')))
    H.append(L('<h3>Colours</h3>', '<h3>Couleurs</h3>') + ''.join(f'<div class="row"><span class="lab"><code>--{t}</code></span><span class="sw {t}"></span></div>'
                                           for t in ('g-0', 'g-1', 'g-2', 'g-3', 'g-4', 'fg', 'mut', 'line-strong', 'link', 'gold', 'gold-2', 'gold-3', 'gold-4', 'f-f', 'f-m', 'f-n', 'fs', 'f-1', 'f-2', 'f-3', 'f-4')))
    return ''.join(H)


def write(dest, css_version="", fr=False):
    """Écrit le catalogue, en anglais ou (fr) en français ; css_version : empreinte de assets/app.css (?v=), comme pour les pages du site."""
    title = "Catalogue des composants" if fr else "Component catalogue"
    sub = ('Tous les composants dans toutes les tailles et variantes · thème selon le système · <a href="catalogue.html">English</a>' if fr else
           'Every component in every size and variant · theme follows the system · <a href="catalogue.fr.html">Français</a>')
    page = f'''<!DOCTYPE html>
<html lang="{"fr" if fr else "en"}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>{title} - Musica Incognita</title>
<link rel="icon" href="../../assets/logo.svg" type="image/svg+xml">
<link rel="stylesheet" href="../../assets/app.css{"?v=" + css_version if css_version else ""}">
<link rel="stylesheet" href="catalogue.css">
</head>
<!-- Page générée par scripts/catalogue.py (lors de scripts/build.py). Composants : assets/app.css (copie de src/style.css). -->
<body class="cat">
<main><div class="w">
<div class="ph"><div class="crumb"><a href="../../index.html">Musica Incognita</a> › Design system</div><h2>{title}</h2><div class="sub-t">{sub}</div></div>
{body(icons(), fr)}
<div class="foot">Musica Incognita - design system</div>
</div></main>
</body>
</html>
'''
    dest.write_text(page, encoding="utf-8")
