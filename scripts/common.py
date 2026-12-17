"""Pages communes aux deux sites (principal, et classique sous /classical/) : un seul gabarit, src/index.html, une seule
feuille de style, src/style.css, et une seule application, src/app.js, complétée par les pages de chaque site (src/main.js ou
src/classical.js). Utilisé par scripts/build.py et classical/scripts/build.py.

is_classical choisit le site (isClassical dans le code JavaScript). Les différences de style passent par la classe « classical » de <html> (variables CSS redéfinies
dans src/style.css) ; un passage propre à un seul site est balisé, et pick() le retire pour l'autre :
    <!--[main]-->…<!--[/main]-->   <!--[classical]-->…<!--[/classical]-->   (HTML)
    /*[main]*/…/*[/main]*/                                                   (CSS : règles pas encore communes)"""
import hashlib
import html
import json
import re
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src"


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
