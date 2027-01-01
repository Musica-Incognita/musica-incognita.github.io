"""Build shared by both sites (main, and classical under /classical/): a single template, src/index.html, a single
style sheet, src/style.css, and a single application, src/app.js and src/map.js, completed by the files of each site (SCRIPTS). write_site() writes one site; build.py calls it for both, with their data and their pages.

is_classical chooses the site (isClassical in the JavaScript code). The differences in style go through the “classical” class of
<html> (CSS variables redefined in src/style.css); a passage for a single site is marked, and pick() removes it for the other:
    <!--[main]-->…<!--[/main]-->   <!--[classical]-->…<!--[/classical]-->   (HTML)
    /*[main]*/…/*[/main]*/                                                   (CSS)"""
import hashlib
import html
import json
import re
import shutil
from pathlib import Path

import minify

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "_site"  # built sites, outside git: the main one, and the classical one in _site/classical/
SITE_URL = "https://musica-incognita.github.io"
# Languages: one per src/i18n/<code>.json file (texts of the interface, by key; "_lang": name and locale); the names of the data
# are in data/i18n/<code>.json, except for the language of the seeds.
DEFAULT_LANG = "en"  # default language: link previews, texts written in the pages, keys missing elsewhere
DATA_LANG = "fr"     # language of the seeds (data): no data/i18n/fr.json
CREDIT = "/*! Musica Incognita, MIT licence. Readable sources: https://github.com/Musica-Incognita/musica-incognita.github.io/tree/main/src */\n"
SRC = ROOT / "src"
# files of src/ that make the code of each site (is_classical), in this order: application and map, shared, then pages of the site
SCRIPTS = {False: ("app.js", "map.js", "main.js", "families.js", "graph.js"), True: ("app.js", "map.js", "classical.js", "timeline.js")}


def french(text):
    """French text with its no-break spaces (before “: ; ? ! »”, after “«”): a sign never starts a line alone. Texts with
    plurals ({category: text}) too. The sources are written with plain spaces."""
    if isinstance(text, dict):
        return {k: french(v) for k, v in text.items()}
    return re.sub(r" (?=[:;?!»])", "\u00a0", text).replace("« ", "«\u00a0")


def ui_languages(is_classical=False):
    """{code: {"_lang": {name, locale}, key: text}} for each src/i18n/<code>.json, default language first; classical site:
    these same texts, completed or replaced by its own (src/i18n/classical/<code>.json)."""
    langs = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in sorted((SRC / "i18n").glob("*.json"))}
    assert DEFAULT_LANG in langs and DATA_LANG in langs, sorted(langs)
    if is_classical:
        langs = {c: {**d, **json.loads((SRC / "i18n" / "classical" / f"{c}.json").read_text(encoding="utf-8"))} for c, d in langs.items()}
    langs["fr"] = {k: v if k == "_lang" else french(v) for k, v in langs["fr"].items()}
    return {DEFAULT_LANG: langs.pop(DEFAULT_LANG), **langs}


def pick(text, is_classical):
    """Text of one of the two sites: passages of the other removed, markers too (with their line, if they are alone on it)."""
    own, other = ("classical", "main") if is_classical else ("main", "classical")
    mark = lambda name: rf"(?:<!--\[{name}\]-->|/\*\[{name}\]\*/)"
    for name in (own, other):
        assert len(re.findall(mark(name), text)) == len(re.findall(mark("/" + name), text)), f"marker [{name}] not closed"
    text = re.sub(rf"(?ms)^[ \t]*{mark(other)}\n.*?^[ \t]*{mark('/' + other)}\n", "", text)
    text = re.sub(rf"(?s){mark(other)}.*?{mark('/' + other)}", "", text)
    text = re.sub(rf"(?m)^[ \t]*{mark('/?' + own)}\n", "", text)
    text = re.sub(mark("/?" + own), "", text)
    return text


def style(is_classical):
    """Shared style sheet (src/style.css), for one of the two sites."""
    return pick((SRC / "style.css").read_text(encoding="utf-8"), is_classical)


def script(is_classical):
    """Code of one of the two sites: its files (SCRIPTS), then start-up."""
    return "\n".join((SRC / name).read_text(encoding="utf-8") for name in SCRIPTS[is_classical]) + "\nstart();\n"


def world_url():
    """Address of the map background, the same for both sites: loaded on the first visit to /map/, called with ?v=<hash>."""
    return f"/assets/world.js?v={hashlib.sha1((SRC / 'static/assets/world.js').read_bytes()).hexdigest()[:8]}"


def fill_i18n(page, ui):
    """Fixed texts of a page written in one language (the default one): content of the data-i18n="key" elements and
    data-i18n-placeholder / -title / -aria-label="key" attributes; the page is thus shown translated before the JavaScript."""
    page = re.sub(r'(data-i18n="([\w.]+)"[^>]*>)[^<]*', lambda m: m.group(1) + html.escape(ui[m.group(2)], quote=False), page)
    return re.sub(r'data-i18n-(placeholder|title|aria-label)="([\w.]+)"',
                  lambda m: f'{m.group(0)} {m.group(1)}="{html.escape(ui[m.group(2)], quote=True)}"', page)


def template(is_classical, ui, lang, locales, css, boot):
    """Template of a site, without what changes from one page to the next. ui: texts of the default language (lang); locales: {code:
    locale} of each language; css: address of the style sheet; boot: start-up configuration (MI_BOOT), completed here."""
    boot = {"classical": is_classical, "base": "/classical" if is_classical else "", "world": world_url(), **boot}
    tpl = fill_i18n(pick((SRC / "index.html").read_text(encoding="utf-8"), is_classical), ui)
    og = lambda c: locales[c].replace("-", "_")
    og_locales = "\n".join([f'<meta property="og:locale" content="{og(lang)}">']
                           + [f'<meta property="og:locale:alternate" content="{og(c)}">' for c in locales if c != lang])
    for mark, val in (("/*__CSS__*/", css), ("/*__DB__*/", boot["db"]), ("/*__APP__*/", boot["app"]), ("/*__BOOT__*/", json.dumps(boot, ensure_ascii=False)),
                      ("/*__LANGJS__*/", minify.js((SRC / "lang.js").read_text(encoding="utf-8")).strip()), ("__OGLOCALES__", og_locales), ("__LANG__", lang)):
        assert tpl.count(mark) == 1, mark
        tpl = tpl.replace(mark, val)
    return tpl.replace("__BASE__", "/classical" if is_classical else "")


def fill_page(tpl, title, og, desc, url, img):
    """A page: tab title, preview title, description, full address, preview image (address, text)."""
    for mark, val in (("__TITLE__", title), ("__OGTITLE__", og), ("__DESC__", desc), ("__URL__", url), ("__IMAGE__", img[0]), ("__IMAGEALT__", img[1])):
        tpl = tpl.replace(mark, html.escape(val, quote=True))
    assert not re.search(r"__[A-Z]+__", tpl), title
    return tpl


def fill_404(tpl, title, og, desc, img):
    """404 page: same template (full header); the application shows “Page not found” (notFound()), the p404 class removes the
    filter column from the first display. Neither a canonical address nor og:url: it is used everywhere."""
    page = fill_page(re.sub(r'<(?:link rel="canonical"|meta property="og:url")[^>]*>\n', "", tpl), title, og, desc, "", img)
    assert page.count("<body>") == 1
    return page.replace("<body>", '<body class="p404">')


def write_site(is_classical, db, packs, pages, version):
    """One of the two sites, in _site/ or _site/classical/; returns {assets file: hash}.
    - src/static/ copied as is (fonts, logo, icons, manifest, preview images), with src/static/classical/: the main site
      is therefore written first;
    - assets/app.css, assets/app.js (taken from src/, without their comments: scripts/minify.py) and assets/db.js (db, window.MI_DB), called with ?v=<hash> so that the
      browser and GitHub Pages serve the new version straight away;
    - one language = assets/i18n/<code>.js: texts of the interface (missing keys taken from the default language) and packs[code]
      (names of the data);
    - pages: [{route, title, og, desc, img}], the home page first; one page per address: index.html at the root and <route>/index.html
      (/artist/the-beatles/index.html…), all made from the template src/index.html (absolute paths: the site is served over http,
      never as file://); 404.html (same template)."""
    base = "/classical" if is_classical else ""
    dest = SITE / "classical" if is_classical else SITE
    if not is_classical:
        shutil.copytree(SRC / "static", dest)
    dump = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    files = {"app.css": CREDIT + minify.css(style(is_classical)), "app.js": CREDIT + minify.js(script(is_classical)), "db.js": f"window.MI_DB = {dump(db)};\n"}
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
        path = p["route"][1:].strip("/")  # "" for the home page, "artist/the-beatles"…
        url = f"{SITE_URL}{base}/{path + '/' if path else ''}"
        (dest / path).mkdir(parents=True, exist_ok=True)
        (dest / path / "index.html").write_text(fill_page(tpl, p["title"], p["og"], p["desc"], url, p["img"]), encoding="utf-8")
    title = ui[DEFAULT_LANG]["page.not_found"]
    p404 = fill_404(tpl, f"{title} - {pages[0]['title']}", title, ui[DEFAULT_LANG]["page.not_found_explain"], pages[0]["img"])
    (dest / "404.html").write_text(p404, encoding="utf-8")
    return ver


def parse_countries(cell, warn):
    """Country cell of the seeds, as a list: “GB” or, for an artist of several countries, “GB, LK”, the main one first (the one
    they are first associated with, usually that of their scene)."""
    codes = [c.strip().upper() for c in cell.split(",")]
    kept = [c for c in dict.fromkeys(codes) if re.fullmatch(r"[A-Z]{2}", c)]
    if kept != codes:
        warn(f"country “{cell}”: expected two-letter codes separated by commas, each one once")
    return kept
