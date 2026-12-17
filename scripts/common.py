"""Construction commune aux deux sites (principal, et classique sous /classical/) : un seul gabarit, src/index.html, une seule
feuille de style, src/style.css, et une seule application, src/app.js, complétée par les pages de chaque site (src/main.js ou
src/classical.js). write_site() écrit un site ; build.py l'appelle pour les deux, avec leurs données et leurs pages.

is_classical choisit le site (isClassical dans le code JavaScript). Les différences de style passent par la classe « classical » de
<html> (variables CSS redéfinies dans src/style.css) ; un passage propre à un seul site est balisé, et pick() le retire pour l'autre :
    <!--[main]-->…<!--[/main]-->   <!--[classical]-->…<!--[/classical]-->   (HTML)
    /*[main]*/…/*[/main]*/                                                   (CSS)"""
import hashlib
import html
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLASSICAL = ROOT / "classical"  # données, textes et images du site classique
SITE = ROOT / "_site"  # sites construits, hors git : le principal, et le classique dans _site/classical/
SITE_URL = "https://musica-incognita.github.io"
# Langues : une par fichier src/i18n/<code>.json (textes de l'interface, par clé ; "_lang" : nom et locale) ; les noms des données
# sont dans data/i18n/<code>.json, sauf pour la langue des seeds.
DEFAULT_LANG = "en"  # langue par défaut : aperçus des liens, textes écrits dans les pages, clés manquantes ailleurs
DATA_LANG = "fr"     # langue des seeds (données) : pas de data/i18n/fr.json
SRC = ROOT / "src"


def ui_languages(is_classical=False):
    """{code: {"_lang": {name, locale}, clé: texte}} pour chaque src/i18n/<code>.json, langue par défaut en tête ; site classique :
    ces mêmes textes, complétés ou remplacés par les siens (classical/src/i18n/<code>.json)."""
    langs = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in sorted((SRC / "i18n").glob("*.json"))}
    assert DEFAULT_LANG in langs and DATA_LANG in langs, sorted(langs)
    if is_classical:
        langs = {c: {**d, **json.loads((CLASSICAL / "src" / "i18n" / f"{c}.json").read_text(encoding="utf-8"))} for c, d in langs.items()}
    return {DEFAULT_LANG: langs.pop(DEFAULT_LANG), **langs}


def pick(text, is_classical):
    """Texte d'un des deux sites : passages de l'autre retirés, balises aussi (avec leur ligne, si elles y sont seules)."""
    own, other = ("classical", "main") if is_classical else ("main", "classical")
    mark = lambda name: rf"(?:<!--\[{name}\]-->|/\*\[{name}\]\*/)"
    for name in (own, other):
        assert len(re.findall(mark(name), text)) == len(re.findall(mark("/" + name), text)), f"balise [{name}] non refermée"
    text = re.sub(rf"(?ms)^[ \t]*{mark(other)}\n.*?^[ \t]*{mark('/' + other)}\n", "", text)
    text = re.sub(rf"(?s){mark(other)}.*?{mark('/' + other)}", "", text)
    text = re.sub(rf"(?m)^[ \t]*{mark('/?' + own)}\n", "", text)
    text = re.sub(mark("/?" + own), "", text)
    return text


def style(is_classical):
    """Feuille de style commune (src/style.css), pour un des deux sites."""
    return pick((SRC / "style.css").read_text(encoding="utf-8"), is_classical)


def script(is_classical):
    """Code d'un des deux sites : application commune (src/app.js), pages du site, puis démarrage."""
    read = lambda name: (SRC / name).read_text(encoding="utf-8")
    return read("app.js") + "\n" + read("classical.js" if is_classical else "main.js") + "\nstart();\n"


def world_url():
    """Adresse du fond de la carte, le même pour les deux sites : chargé à la première visite de /map/, appelé avec ?v=<empreinte>."""
    return f"/assets/world.js?v={hashlib.sha1((SRC / 'static/assets/world.js').read_bytes()).hexdigest()[:8]}"


def fill_i18n(page, ui):
    """Textes fixes d'une page écrits dans une langue (celle par défaut) : contenu des éléments data-i18n="clé" et
    attributs data-i18n-placeholder / -title / -aria-label="clé" ; la page s'affiche ainsi traduite avant le JavaScript."""
    page = re.sub(r'(data-i18n="([\w.]+)"[^>]*>)[^<]*', lambda m: m.group(1) + html.escape(ui[m.group(2)], quote=False), page)
    return re.sub(r'data-i18n-(placeholder|title|aria-label)="([\w.]+)"',
                  lambda m: f'{m.group(0)} {m.group(1)}="{html.escape(ui[m.group(2)], quote=True)}"', page)


def template(is_classical, ui, lang, locales, css, boot):
    """Gabarit d'un site, sans ce qui change d'une page à l'autre. ui : textes de la langue par défaut (lang) ; locales : {code:
    locale} de chaque langue ; css : adresse de la feuille de style ; boot : configuration du démarrage (MI_BOOT), complétée ici."""
    boot = {"classical": is_classical, "base": "/classical" if is_classical else "", "world": world_url(), **boot}
    tpl = fill_i18n(pick((SRC / "index.html").read_text(encoding="utf-8"), is_classical), ui)
    og = lambda c: locales[c].replace("-", "_")
    og_locales = "\n".join([f'<meta property="og:locale" content="{og(lang)}">']
                           + [f'<meta property="og:locale:alternate" content="{og(c)}">' for c in locales if c != lang])
    for mark, val in (("/*__CSS__*/", css), ("/*__BOOT__*/", json.dumps(boot, ensure_ascii=False)),
                      ("/*__LANGJS__*/", (SRC / "lang.js").read_text(encoding="utf-8").strip()), ("__OGLOCALES__", og_locales), ("__LANG__", lang)):
        assert tpl.count(mark) == 1, mark
        tpl = tpl.replace(mark, val)
    return tpl.replace("__BASE__", "/classical" if is_classical else "")


def fill_page(tpl, title, og, desc, url, img):
    """Une page : titre de l'onglet, titre d'aperçu, description, adresse complète, image d'aperçu (adresse, texte)."""
    for mark, val in (("__TITLE__", title), ("__OGTITLE__", og), ("__DESC__", desc), ("__URL__", url), ("__IMAGE__", img[0]), ("__IMAGEALT__", img[1])):
        tpl = tpl.replace(mark, html.escape(val, quote=True))
    assert not re.search(r"__[A-Z]+__", tpl), title
    return tpl


def fill_404(tpl, title, og, desc, img):
    """Page 404 : même gabarit (en-tête complet) ; l'application affiche « Page introuvable » (notFound()), la classe p404 retire la
    colonne des filtres dès l'affichage. Ni adresse canonique ni og:url : elle sert partout."""
    page = fill_page(re.sub(r'<(?:link rel="canonical"|meta property="og:url")[^>]*>\n', "", tpl), title, og, desc, "", img)
    assert page.count("<body>") == 1
    return page.replace("<body>", '<body class="p404">')


def write_site(is_classical, db, packs, pages, version):
    """Un des deux sites, dans _site/ ou _site/classical/ ; renvoie {fichier d'assets: empreinte}.
    - src/static/ du site copié tel quel (logo, icônes, manifeste, images d'aperçu ; polices : celles du site principal) ;
    - assets/app.css, assets/app.js (tirés de src/) et assets/db.js (db, window.MI_DB), appelés avec ?v=<empreinte> pour que le
      navigateur et GitHub Pages servent tout de suite la nouvelle version ;
    - une langue = assets/i18n/<code>.js : textes de l'interface (clés manquantes prises dans la langue par défaut) et packs[code]
      (noms des données) ;
    - pages : [{route, title, og, desc, img}], l'accueil en tête ; une page par adresse : index.html à la racine et <route>/index.html
      (/artist/the-beatles/index.html…), toutes tirées du gabarit src/index.html (chemins absolus : le site est servi en http,
      jamais en file://) ; 404.html (même gabarit)."""
    base = "/classical" if is_classical else ""
    dest = SITE / "classical" if is_classical else SITE
    shutil.copytree((CLASSICAL if is_classical else ROOT) / "src" / "static", dest)
    dump = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    files = {"app.css": style(is_classical), "app.js": script(is_classical), "db.js": f"window.MI_DB = {dump(db)};\n"}
    langs, ui = ui_languages(is_classical), {}
    for code, d in langs.items():
        ui[code] = {k: v for k, v in {**langs[DEFAULT_LANG], **d}.items() if k != "_lang"}
        pack = {"name": d["_lang"]["name"], "locale": d["_lang"]["locale"], "ui": ui[code], **packs[code]}
        files[f"i18n/{code}.js"] = f"(window.MI_I18N = window.MI_I18N || {{}})[{json.dumps(code)}] = {dump(pack)};\n"
    (dest / "assets" / "i18n").mkdir()
    ver = {}
    for name, text in files.items():
        (dest / "assets" / name).write_text(text, encoding="utf-8")
        ver[name] = hashlib.sha1(text.encode("utf-8")).hexdigest()[:8]
    asset = lambda name: f"{base}/assets/{name}?v={ver[name]}"
    boot = {"version": version, "def": DEFAULT_LANG, "langs": {c: {"name": d["_lang"]["name"], "src": asset(f"i18n/{c}.js")} for c, d in langs.items()},
            "db": asset("db.js"), "app": asset("app.js")}
    tpl = template(is_classical, ui[DEFAULT_LANG], DEFAULT_LANG, {c: d["_lang"]["locale"] for c, d in langs.items()}, asset("app.css"), boot)
    for p in pages:
        path = p["route"][1:].strip("/")  # "" pour l'accueil, "artist/the-beatles"…
        url = f"{SITE_URL}{base}/{path + '/' if path else ''}"
        (dest / path).mkdir(parents=True, exist_ok=True)
        (dest / path / "index.html").write_text(fill_page(tpl, p["title"], p["og"], p["desc"], url, p["img"]), encoding="utf-8")
    title = ui[DEFAULT_LANG]["page.not_found"]
    p404 = fill_404(tpl, f"{title} - {pages[0]['title']}", title, ui[DEFAULT_LANG]["page.not_found_explain"], pages[0]["img"])
    (dest / "404.html").write_text(p404, encoding="utf-8")
    return ver
