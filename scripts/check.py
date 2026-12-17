"""Vérifications du site : à lancer avant de committer. Deux modes : complet (par défaut), obligatoire avant tout push et
toute mise en prod ; minimal (--fast), pour les petits commits locaux faits en série.

    python3 scripts/check.py              # complet : contrôles statiques + fichiers + tous les tests + comparaison avec HEAD
    python3 scripts/check.py --fast       # minimal : sans comparaison, quelques adresses et tests d'interface essentiels
    python3 scripts/check.py --fast --tests mobile carte  # minimal, plus des tests choisis (fichier test_<nom>.py ou partie du nom d'un test)
    python3 scripts/check.py --ref a1b2c3 # comparaison avec un autre commit
    python3 scripts/check.py --static     # contrôles statiques et fichiers seulement (sans Chromium ni Pillow)

1. Contrôles statiques (src/) : tokens du design system inutilisés, variables CSS non déclarées, valeurs écrites en
   dur hors du bloc :root (avec ou sans unité, hors valeurs structurelles admises, voir
   docs/design-system/foundations.md), attributs style, footer immuable.
2. Fichiers : le site construit contient tout ce que la page et le manifeste appellent ; une page par adresse
   (artistes, sous-genres, familles…), chacune avec titre, description et image d'aperçu existante.
3. Pages ouvertes dans Chromium, servies comme sur GitHub Pages (scripts/server.py) : aucune erreur JavaScript ni
   valeur de l'URL injectée, sur les pages de référence et des adresses à risque ; liens internes en vrais chemins.
   Tests d'interface (tests/navigateur/, Playwright), en parallèle : clics, clavier, historique, filtres, recherche, mobile.
4. Comparaison avec un commit de référence (construit dans un git worktree temporaire, servi de même) : DOM de
   plusieurs pages (scripts et attributs techniques retirés) et captures d'écran (ordinateur, mobile, clair, sombre)
   comparées pixel à pixel. Un écart n'est pas forcément une erreur : il doit correspondre au changement voulu.

Le site courant est reconstruit au préalable (scripts/build.py). Code de sortie 1 si un contrôle statique ou de
fichiers échoue ; les écarts de rendu sont seulement affichés."""
import argparse
import ast
import json
import os
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import chrome  # noqa: E402
import common  # noqa: E402
from server import served  # noqa: E402
FOOTER = 'Made with <span class="heart" aria-label="love">♥</span> and Claude Code'

# variables locales des composants (posées par .sz-*, .dense, .airy, data-fam ou le JS), non déclarées dans :root
LOCAL_VARS = re.compile(r"--(fc|fs|clip|row-p|item-p|[cpk]-[a-z0-9]+)$")
# échelle des familles gardée complète, même si un niveau ne sert pas (docs/design-system/foundations.md)
SPARE = {"--f-1", "--f-3"}
# valeurs structurelles admises en dur (géométrie, pas un choix de design)
ALLOWED = {"0", "1", "-1", "1fr", "100%", "50%", "-50%", "1%", "-105%", "4"}
ALLOWED_PROPS = {"grid-area", "unicode-range"}

DOM_ROUTES = ["/?lang=fr", "/family/rock/?lang=en", "/subgenre/british-invasion/?lang=fr", "/artist/the-beatles/?lang=fr",
              "/ranking/?lang=en", "/?lang=fr&country=FR&decade=1970", "/artist/goldie/?lang=fr&subgenre=jungle",
              "/about/?lang=en", "/api/?lang=fr"]
SHOTS = [("1400,1000", "", "/artist/the-beatles/?lang=fr"), ("1400,1000", "", "/?lang=fr"),
         ("1400,1000", "--force-dark-mode", "/?lang=fr"), ("1400,1000", "--force-dark-mode", "/subgenre/british-invasion/?lang=fr"),
         ("1400,1000", "", "/ranking/?lang=fr"), ("1400,1000", "", "/family/rock/?lang=fr&country=FR"),
         ("1400,1000", "", "/about/?lang=en"), ("1400,1000", "", "/api/?lang=en"), ("400,1000", "", "/artist/the-beatles/?lang=fr"),
         ("400,1000", "--force-dark-mode", "/ranking/?lang=fr")]
# adresses à risque : paramètres inconnus ou forgés, identifiants absents ou mal encodés. Chaque page doit s'afficher
# sans erreur JavaScript, et aucune valeur de l'URL ne doit arriver telle quelle dans la page. Une adresse inconnue
# reçoit 404.html du serveur ; un « # » dans l'adresse est ignoré.
XSS = "<img src=x onerror=document.title='XSS'>"
ROBUST_ROUTES = ["/?subgenre=inconnu", "/?comp=q&country=ZZ&ranked=x", "/ranking/?decade=1975,abc", f"/?decade={XSS}",
                 f"/?country={XSS}&subgenre={XSS}", "/artist/inconnu/", "/subgenre/inconnu/", "/family/inconnu/", "/artist/%E0/", "/inconnu/",
                 "/?lang=en&subgenre=jungle&decade=1990&comp=f,fx", "/#/a/the-beatles", "/artist/constructor/", "/family/__proto__/",
                 "/?subgenre=constructor&country=toString"]
# site classique (classical/, servi sous /classical/)
CLASSICAL_ROUTES = ["/classical/?lang=fr", "/classical/family/opera/?lang=en", "/classical/repertoire/romantic-piano-trio/?lang=fr",
                    "/classical/work/wolfgang-amadeus-mozart-requiem-in-d-minor/?lang=fr", "/classical/composer/clara-schumann/?lang=en",
                    "/classical/composers/?lang=fr", "/classical/?lang=fr&country=FR", "/classical/about/?lang=en", "/classical/api/?lang=fr"]
CLASSICAL_ROBUST = [f"/classical/?era={XSS}&country={XSS}", "/classical/work/constructor/", "/classical/inconnu/"]
CLASSICAL_SHOTS = [(size, flags, r) for size, flags in (("1400,1000", ""), ("1400,1000", "--force-dark-mode"), ("400,1000", ""))
                   for r in (CLASSICAL_ROUTES[0], CLASSICAL_ROUTES[2], CLASSICAL_ROUTES[3], CLASSICAL_ROUTES[5])]
FAST_ROUTES = ["/?lang=fr", "/artist/the-beatles/?lang=fr", "/ranking/?lang=en", "/?lang=fr&country=FR&decade=1970", f"/?decade={XSS}", "/inconnu/",
               *CLASSICAL_ROUTES[:1], *CLASSICAL_ROUTES[3:4], *CLASSICAL_ROBUST[2:]]
# --fast : tests d'interface essentiels (début du nom) ; test_contrastes.py se limite alors à quelques pages (MI_FAST)
FAST_TESTS = ["test_contrastes.", "test_mobile.", "test_interface.Interface.test_fiche_artiste_sans_defilement",
              "test_interface.Interface.test_liens_des_familles", "test_interface.Interface.test_artistes_proches",
              "test_app.App.test_navigation_et_historique", "test_app.App.test_chaque_page_de_la_base_s_affiche", "test_app.App.test_adresse_inconnue"]
BROWSER_TESTS = [ROOT / "tests" / "navigateur", ROOT / "classical" / "tests" / "navigateur"]
JOBS = min(4, os.cpu_count() or 1)  # navigateurs lancés en même temps


def site_dir(base):
    """Dossier du site construit : _site/ (déploiement par GitHub Actions) ou la racine (anciennes versions)."""
    return base / "_site" if (base / "_site" / "index.html").exists() else base


def static_checks():
    s = (ROOT / "src" / "style.css").read_text(encoding="utf-8")
    js = "".join((ROOT / "src" / f).read_text(encoding="utf-8") for f in ("app.js", "main.js", "classical.js"))
    pages = (ROOT / "src" / "index.html").read_text(encoding="utf-8")
    i = s.index(":root{")
    root = s[i:s.index("}", i)]
    toks = set(re.findall(r"(--[a-z0-9-]+):", root))
    used = set(re.findall(r"var\((--[a-z0-9-]+)", s + js))
    body = re.sub(r"/\*.*?\*/", "", s[s.index("/* couleur de famille"):], flags=re.S)
    hard = []
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", body):
        for d in m.group(2).split(";"):
            if ":" not in d or d.strip().startswith("--"):
                continue
            prop, v = (x.strip() for x in d.split(":", 1))
            if prop in ALLOWED_PROPS:
                continue
            while re.search(r"var\([^()]*\)", v):
                v = re.sub(r"var\([^()]*\)", "", v)
            v = re.sub(r'"[^"]*"|url\([^)]*\)', "", v)
            hard += [f"{m.group(1).strip()[-30:]} {{{prop}: {x}}}" for x in
                     re.findall(r"(?<![\w#-])-?\d*\.?\d+[a-z%]*|#[0-9a-fA-F]{3,8}\b", v) if x not in ALLOWED]
    results = [
        ("tokens déclarés mais inutilisés", sorted(toks - used - SPARE)),
        ("variables utilisées mais non déclarées", sorted(v for v in used - toks if not LOCAL_VARS.match(v))),
        ("valeurs écrites en dur hors :root", hard),
        ("attributs style / .style en JS", re.findall(r'style="', js + pages) + re.findall(r"\.style\.", js)),
        ("pied de page modifié", [] if FOOTER in js else ["« Made with ♥ and Claude Code » introuvable"]),
    ]
    return report("Contrôles statiques", results)


def i18n_checks(is_classical):
    """Traductions de l'interface d'un site (src/i18n/<code>.json, et classical/src/i18n/ pour les textes propres au site classique) :
    chaque clé appelée par le code (T('clé')) ou les pages (data-i18n…) existe dans chaque langue, aucune clé n'est orpheline, une
    traduction a les mêmes variables {x} que la langue par défaut, un texte au pluriel a sa forme « other » et les catégories CLDR de
    sa langue ; un texte propre au site classique diffère de celui du site principal."""
    langs = common.ui_languages(is_classical)
    code = common.script(is_classical)
    pages = common.pick((ROOT / "src" / "index.html").read_text(encoding="utf-8"), is_classical)
    # appelées = T('…'), T(condition ? '…' : '…') et pages ; citées = toute chaîne « section.nom » (conditions, listes)
    html_keys = set(re.findall(r'data-i18n(?:-[a-z-]+)?="([\w.]+)"', pages))
    called = set(re.findall(r"\bT\('([a-zA-Z0-9_.]+)'[,)]", code)) | html_keys
    called |= {k for pair in re.findall(r"\bT\([^()']*\? '([\w.]+)' : '([\w.]+)'", code) for k in pair}
    if not is_classical:
        called = {k for k in called if "." in k}  # sans section : texte du site classique, dans un passage isClassical du code commun
    used = set(re.findall(r"'([a-z]+\.[a-z0-9_]+)'", code)) | called
    ref = {k: v for k, v in langs[common.DEFAULT_LANG].items() if k != "_lang"}
    same = []
    if is_classical:  # seuls ses textes propres sont à chercher (ceux du site principal le sont déjà), aussi par préfixe : T('era.' + e)
        main, own = common.ui_languages(), {k for d in langs for k in json.loads((common.CLASSICAL / "src" / "i18n" / f"{d}.json").read_text(encoding="utf-8"))}
        prefix = lambda k: "." in k and re.search(rf"""['"`]{re.escape(k.split(".")[0])}(?:\.\w*_)?\.?['"`]""", code)
        used |= {k for k in ref if k not in own or prefix(k)}
        same = sorted(k for k in own if all(main[c].get(k) == langs[c].get(k) for c in langs))
    vars_of = lambda v: sorted(set(re.findall(r"\{(\w+)\}", json.dumps(v, ensure_ascii=False))))
    missing, extra, bad = [], [], []
    for c, d in langs.items():
        keys = set(d) - {"_lang"}
        missing += [f"{c}: {k}" for k in sorted((called | set(ref)) - keys)]
        extra += [f"{c}: {k}" for k in sorted(keys - used)]
        cats = set()
        try:
            import subprocess as sp  # catégories de pluriel de la langue (Intl.PluralRules), par Node si présent
            cats = set(json.loads(sp.run(["node", "-e", f"console.log(JSON.stringify(new Intl.PluralRules({json.dumps(d['_lang']['locale'])}).resolvedOptions().pluralCategories))"],
                                         capture_output=True, text=True, check=True).stdout))
        except Exception:
            pass
        for k in sorted(keys & set(ref)):
            v = d[k]
            if vars_of(v) != vars_of(ref[k]) and not (isinstance(v, dict) and set(vars_of(v)) <= set(vars_of(ref[k]) + ["n"])):
                bad.append(f"{c}: {k} (variables {vars_of(v)} au lieu de {vars_of(ref[k])})")
            if isinstance(v, dict) and ("other" not in v or (cats and not set(v) <= cats)):
                bad.append(f"{c}: {k} (formes de pluriel {sorted(v)})")
    results = [
        ("langues", [f"{c} ({d['_lang']['name']}, {len(d) - 1} textes)" for c, d in langs.items()]),
        ("clés appelées mais absentes", missing),
        ("clés inutilisées", extra),
        ("traductions incohérentes", bad),
        *([("textes identiques à ceux du site principal", same)] if is_classical else []),
    ]
    print(f"== Traductions de l'interface ({'site classique' if is_classical else 'site principal'})")
    for t, l in results:
        print(f"  {t} : {', '.join(l) or 'aucune'}")
    return not (missing or extra or bad or same)


def data_checks():
    """Cohérence de la base générée (data/db.json)."""
    print("== Cohérence des données")
    db = json.loads((ROOT / "data" / "db.json").read_text(encoding="utf-8"))
    arts = {a["id"]: a for a in db["artists"]}
    miss = [f"{g['a']} : {g['t']}" for g in db["charts"]["albums"]
            if g.get("a") and not any(x["t"] == g["t"] for x in arts[g["a"]]["albums"])]
    print(f"  albums du classement agrégé absents de leur fiche : {', '.join(miss) or 'aucun'}")
    empty = [a["id"] for a in db["artists"] if not a["albums"]]
    print(f"  artistes sans album : {', '.join(empty) or 'aucun'}")
    from build import FAM_LIMIT, SUB_LIMIT, crowded, crowded_families
    big, wide = crowded(db["subgenres"]), crowded_families(db["families"])
    print(f"  sous-genres de {SUB_LIMIT} artistes ou plus : {', '.join(big) or 'aucun'}")
    print(f"  familles de {FAM_LIMIT} sous-genres ou plus : {', '.join(wide) or 'aucune'}")
    # crédits de classement qu'aucune fiche n'accueille : le rapport doit rester vide, hors compilations
    absent = [l.split("\t")[0] for l in (ROOT / "data" / "reports" / "charts-artistes-absents.tsv").read_text(encoding="utf-8").splitlines()
              if l.strip() and not re.search(r"various|compil|soundtrack|bande originale", l, re.I)]
    print(f"  crédits de classement sans fiche (charts-artistes-absents.tsv) : {', '.join(absent) or 'aucun'}")
    # traductions des données (data/i18n/<code>.json) : pays utilisés, et classements dont le nom est en français
    no_en = []
    for f in sorted((ROOT / "data" / "i18n").glob("*.json")):
        tr = json.loads(f.read_text(encoding="utf-8"))
        no_en += [f"{f.stem}: {c}" for c in sorted({a["country"] for a in db["artists"] if a.get("country")} - set(tr["countries"]))]
        no_en += [f"{f.stem}: {l['id']}" for l in db["charts"]["lists"] if l["id"] not in tr["charts"]
                  and re.search(r"\b(des|vote|ventes|lecteurs|siècle|meilleures)\b", l["name"] + " " + l["short"], re.I)]
    print(f"  traductions manquantes (pays, classements) : {', '.join(no_en) or 'aucune'}")
    return not (miss or empty or big or wide or absent or no_en)


def unit_tests():
    """Tests unitaires (tests/) : lecture des seeds, classement agrégé, albums affichés, base compacte,
    cache de enrich.py (sans réseau)."""
    return run_tests("Tests unitaires (tests/)", "tests") & run_tests("Tests unitaires du site classique (classical/tests/)", "classical/tests")


def interface_ids():
    """Tests d'interface des deux sites, [(dossier, module.Classe.test)], lus sans les importer."""
    out = []
    for d, f in ((d, f) for d in BROWSER_TESTS for f in sorted(d.glob("test_*.py"))):
        for c in ast.parse(f.read_text(encoding="utf-8")).body:
            if isinstance(c, ast.ClassDef):
                out += [(d, f"{f.stem}.{c.name}.{m.name}") for m in c.body if isinstance(m, ast.FunctionDef) and m.name.startswith("test")]
    return out


def interface_tests(fast=False, extra=()):
    """Tests d'interface (tests/navigateur/, Playwright) : le site servi comme GitHub Pages, piloté au clavier et à la
    souris (navigation, historique, filtres, recherche, langue, thème, tiroir mobile). Aussi lancés par GitHub Actions
    avant chaque publication."""
    try:
        import playwright  # noqa: F401
    except ImportError:
        print("== Tests d'interface (tests/navigateur/)\n  Playwright absent : pip install --user -r tests/navigateur/requirements.txt,"
              " puis python3 -m playwright install --only-shell chromium")
        return False
    ids = interface_ids()
    for x in extra:
        if not any(i.startswith(f"test_{x}.") or x in i for _, i in ids):
            sys.exit(f"--tests {x} : aucun test de ce nom dans tests/navigateur/ ni classical/tests/navigateur/")
    if fast:
        ids = [(d, i) for d, i in ids if i.startswith(tuple(FAST_TESTS)) or any(i.startswith(f"test_{x}.") or x in i for x in extra)]
    print(f"== Tests d'interface des deux sites (Playwright, {JOBS} à la fois)")
    # lots de quelques tests, chacun dans son processus (son serveur et son navigateur) ; les plus longs seuls et d'abord
    long = [(d, [i]) for d, i in ids if i.startswith("test_contrastes.")]
    rest = {d: [i for x, i in ids if x == d and not i.startswith("test_contrastes.")] for d in BROWSER_TESTS}
    lots = long + [(d, l[k:k + 5]) for d, l in rest.items() for k in range(0, len(l), 5)]
    env = {**os.environ, **({"MI_FAST": "1"} if fast else {})}
    run = lambda lot: subprocess.run([sys.executable, "-m", "unittest", *lot[1]], cwd=lot[0], capture_output=True, text=True, env=env)
    with ThreadPoolExecutor(JOBS) as pool:
        res = list(pool.map(run, lots))
    ran = sum(int(m.group(1)) for r in res for m in re.finditer(r"^Ran (\d+) test", r.stderr, re.M))
    ok = ran == len(ids) and not any(r.returncode for r in res)
    print(f"  {ran} tests sur {len(ids)} ; {'OK' if ok else 'FAILED'}")
    for r in res:
        for l in r.stderr.splitlines():
            if r.returncode and l.startswith(("FAIL:", "ERROR:", "AssertionError", "playwright._impl")):
                print("  " + l[:400])
    return ok


def run_tests(title, start):
    print(f"== {title}")
    r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", start], cwd=ROOT, capture_output=True, text=True)
    last = [l for l in r.stderr.splitlines() if l.startswith(("Ran ", "OK", "FAILED"))]
    print("  " + " ; ".join(last))
    if r.returncode:
        print("\n".join("  " + l for l in r.stderr.splitlines() if l.startswith(("FAIL:", "ERROR:"))))
    return r.returncode == 0


def unpack_check(site, base):
    """unpack() (src/main.js) doit rendre exactement data/db.json, moins les champs que compact() retire : test dans
    Chromium, avec le vrai assets/db.js (site servi à l'adresse base)."""
    import html as H
    print("== Base compacte : unpack(compact(db)) = db")
    app = (ROOT / "src" / "main.js").read_text(encoding="utf-8")
    src = app[app.index("const TYPES = "):app.index("\n}\n", app.index("function unpack(")) + 3]
    db_js = next((site / "assets").glob("db.js"))
    page = site / "unpack-test.html"
    page.write_text(f'<!DOCTYPE html><meta charset="utf-8"><body><script src="assets/{db_js.name}"></script><script>{src}\n'
                    "document.body.textContent = JSON.stringify(unpack(window.MI_DB));</script>", encoding="utf-8")
    try:
        out = chrome.run("--virtual-time-budget=5000", "--dump-dom", f"{base}/{page.name}", capture_output=True, text=True).stdout
    finally:
        page.unlink()
    got = json.loads(H.unescape(re.search(r"<body>(.*)</body>", out, re.S).group(1)))
    db = json.loads((ROOT / "data" / "db.json").read_text(encoding="utf-8"))
    for a in db["artists"]:
        for k in ("mbid", "disc", "wiki"):  # articles Wikipédia : servis par langue
            a.pop(k, None)
        for x in a["albums"]:
            x.pop("mb", None); x.pop("v", None)
    for g in db["charts"]["albums"]:
        g.pop("m", None)
    db["stats"] = {k: v for k, v in db["stats"].items() if k not in ("mb", "verifiedAlbums", "withWomen", "families")}
    del db["i18n"]  # traductions des données : servies à part (assets/i18n/<code>.js)
    diff = sorted(k for k in set(db) | set(got) if db.get(k) != got.get(k))
    print(f"  clés différentes : {', '.join(diff) or 'aucune'}")
    return not diff


def og_checks(strict):
    """Images d'aperçu à jour : les chiffres et les sous-genres dessinés (data/og-figures.json, écrit par og.py) doivent être ceux de
    la base. En local, un écart fait échouer check.py ; en CI (--static, sans Chromium), il est seulement signalé."""
    import og
    print("== Images d'aperçu")
    f = ROOT / "data" / "og-figures.json"
    db = json.loads((ROOT / "data" / "db.json").read_text(encoding="utf-8"))
    old, new = (json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}), og.figures(db)
    stale = [k for k in new["site"] if old.get("site", {}).get(k) != new["site"][k]]
    stale += [i for i in new["families"] if old.get("families", {}).get(i) != new["families"][i]]
    print(f"  chiffres périmés : {', '.join(stale) or 'aucun'}"
          + (" (python3 scripts/make.py images)" if stale else ""))
    return not (stale and strict)


def file_checks(site):
    """Tout fichier local appelé par les pages, la feuille de style ou le manifeste doit exister dans le site."""
    missing = []
    for page in ("index.html", "404.html", "classical/index.html", "classical/404.html"):
        p = site / page
        if not p.exists():
            missing.append(page)
            continue
        text = p.read_text(encoding="utf-8")
        # fichiers chargés par le script de démarrage (MI_BOOT : langues, base, code), puis attributs
        refs = re.findall(r'"(?:src|db|app|world)": ?"([^"#?]+)', text) + re.findall(r'(?:href|src|content)="([^"#?]+)', text)
        for ref in refs:
            if ref.startswith(("http", "data:", "mailto:")) or " " in ref or "." not in ref.split("/")[-1]:
                continue
            if not (site / ref.lstrip("/")).exists():
                missing.append(f"{page} → {ref}")
    for css in (site / "assets" / "app.css", site / "classical" / "assets" / "app.css"):
        missing += [f"{css.relative_to(site)} → {u}" for u in re.findall(r"url\(([^)\"']+)\)", css.read_text(encoding="utf-8"))
                    if not (site / u[1:] if u.startswith("/") else css.parent / u).exists()]
    for man in (site / "assets" / "site.webmanifest", site / "classical" / "assets" / "site.webmanifest"):
        missing += [f"{man.relative_to(site)} → {u}" for u in re.findall(r'"src": "([^"]+)"', man.read_text(encoding="utf-8"))
                    if not (man.parent / u).exists()]
    for f in ("favicon.ico", "apple-touch-icon.png", "assets/og.png", "docs/design-system/catalogue.html", "docs/design-system/catalogue.fr.html", "robots.txt",
              "api/index.json", "api/ranking.json", "classical/api/index.json"):
        if not (site / f).exists():
            missing.append(f)
    results = [("fichiers manquants", missing)]
    db = ROOT / "data" / "db.json"
    if site != ROOT and db.exists():  # pages par adresse (depuis la réorganisation en _site/)
        d, cd = (json.loads(f.read_text(encoding="utf-8")) for f in (db, common.CLASSICAL / "data" / "db.json"))
        ids = lambda d, **kinds: {f"{k}/{x['id']}" for k, name in kinds.items() for x in d[name]}
        want = {"", "ranking", "about", "map", "api"} | ids(d, family="families", subgenre="subgenres", artist="artists")
        want |= {f"classical/{w}".strip("/") for w in {"", "composers", "about", "map", "api"} | ids(
            cd, family="families", repertoire="repertoires", work="works", composer="composers", performer="performers")}
        bad = [f"/{w}/ absente" for w in sorted(want) if not (site / w / "index.html").exists()]
        for w in sorted(want):
            f = site / w / "index.html"
            if not f.exists():
                continue
            h = f.read_text(encoding="utf-8").split("<body", 1)[0]
            img = re.search(r'property="og:image" content="https://[^/]+/([^"]+)"', h)
            name = "Musica Incognita" + " Classical" * (w.split("/")[0] == "classical")
            if not re.search(rf"<title>([^<]+ - )?{name}</title>", h) or not re.search(r'name="description" content="[^"]{30,}"', h) or not img or not (site / img.group(1)).exists():
                bad.append(f"/{w}/ : titre, description ou image d'aperçu manquant")
        results.append((f"pages par adresse ({len(want)} attendues)", bad))
    return report(f"Fichiers du site ({site.relative_to(ROOT) if site != ROOT else '.'})", results)


def report(title, results):
    print(f"== {title}")
    ok = True
    for name, items in results:
        print(f"  {name} : {'aucun' if not items else ''}")
        for x in items[:30]:
            print(f"    - {x}")
        ok &= not items
    return ok


def strip_dom(html):
    html = html[html.find("<body"):]
    html = re.sub(r"<script\b[^>]*>.*?</script>", "", html, flags=re.S)
    html = re.sub(r' (style|data-fam)="[^"]*"', "", html)
    return re.sub(r">\s+<", "><", html)


def dom(base, route):
    out = chrome.run("--virtual-time-budget=5000", "--dump-dom", base + route, capture_output=True, text=True)
    return strip_dom(out.stdout)


def js_errors(base, routes):
    """Erreurs JavaScript (console « Uncaught ») et page vide ou injectée, sur toutes les routes de référence et les
    adresses à risque ; liens internes restés en #/… (fixLinks() les écrit en vrais chemins)."""
    print("== Erreurs JavaScript et adresses à risque")
    bad = 0
    load = lambda r: chrome.run("--enable-logging=stderr", "--v=0", "--virtual-time-budget=5000", "--dump-dom", base + r,
                                capture_output=True, text=True)
    with ThreadPoolExecutor(JOBS) as pool:
        outs = list(pool.map(load, routes))
    for r, out in zip(routes, outs):
        errs = [m.group(1) for m in re.finditer(r'CONSOLE[^\]]*\] "(Uncaught[^"]*)"', out.stderr)]
        if FOOTER not in out.stdout:  # pied de page, écrit par app.js sur chaque page des deux sites
            errs.append("page vide")
        if "onerror=" in out.stdout or "<title>XSS" in out.stdout:
            errs.append("valeur de l'URL injectée dans la page")
        if 'href="#/' in out.stdout:
            errs.append("liens internes en #/…")
        if errs:
            bad += 1
            print(f"  {r} : {' ; '.join(errs)}")
    print(f"  {'aucune' if not bad else f'{bad} adresse(s) en erreur'} ({len(routes)} adresses)")
    return not bad


def shot(base, size, flags, route, png):
    chrome.run("--virtual-time-budget=6000", f"--window-size={size}", *flags.split(), f"--screenshot={png}", base + route,
               capture_output=True)


def diff_shots(a, b):
    """Écart entre deux captures, au pixel près : les captures de Chromium sont reproductibles (aucun pixel ne varie
    d'une exécution à l'autre), donc tout écart vient d'un changement. Une variation de nuance compte autant qu'un
    déplacement ; les couleurs remplacées le plus souvent sont citées (ancienne → nouvelle)."""
    from PIL import Image, ImageChops
    ia, ib = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
    if ia.size != ib.size:
        return f"tailles différentes {ia.size} / {ib.size}"
    bb = ImageChops.difference(ia, ib).getbbox()
    if not bb:
        return "identique"
    pairs = Counter((x, y) for x, y in zip(ia.crop(bb).getdata(), ib.crop(bb).getdata()) if x != y)
    hexa = lambda c: "#%02x%02x%02x" % c
    top = ", ".join(f"{hexa(x)}→{hexa(y)} ({k})" for (x, y), k in pairs.most_common(3))
    return f"{sum(pairs.values())} px différents, zone {bb} ; couleurs : {top}"


def compare(ref):
    with tempfile.TemporaryDirectory() as tmp:
        wt = Path(tmp) / "ref"
        subprocess.run(["git", "worktree", "add", "-q", "--detach", str(wt), ref], cwd=ROOT, check=True)
        try:
            subprocess.run([sys.executable, "scripts/build.py"], cwd=wt, check=True, capture_output=True)
            both = (wt / "classical").exists()  # absent des commits d'avant la version 4
            with served(site_dir(wt)) as old, served(site_dir(ROOT)) as new:
                compare_sites(ref, old, new, tmp, DOM_ROUTES + CLASSICAL_ROUTES * both, SHOTS + CLASSICAL_SHOTS * both)
        finally:
            subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=ROOT)


def compare_sites(ref, old, new, tmp, routes, shots):
    """old, new : adresses des sites servis (référence et site courant) ; routes, shots : pages et captures comparées."""
    print(f"== DOM comparé à {ref}")
    same = 0
    with ThreadPoolExecutor(JOBS) as pool:
        doms = list(pool.map(lambda r: (dom(old, r), dom(new, r)), routes))
    for r, (a, b) in zip(routes, doms):
        if a == b:
            same += 1
        else:
            print(f"  différent : {r}")
    print(f"  identiques : {same} / {len(routes)}")
    print(f"== Captures comparées à {ref}")

    def both(k):
        size, flags, route = shots[k]
        a, b = Path(tmp) / f"a{k}.png", Path(tmp) / f"b{k}.png"
        shot(old, size, flags, route, a)
        shot(new, size, flags, route, b)
        return f"  {size:9} {flags or 'clair':17} {route:66} {diff_shots(a, b)}"
    with ThreadPoolExecutor(JOBS) as pool:
        print("\n".join(pool.map(both, range(len(shots)))))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--ref", default="HEAD", help="commit de référence pour la comparaison (HEAD par défaut)")
    ap.add_argument("--fast", action="store_true", help="vérification minimale, pour un petit commit local (jamais avant un push)")
    ap.add_argument("--tests", nargs="+", default=[], metavar="NOM", help="avec --fast : tests d'interface en plus (fichier test_<nom>.py ou partie du nom)")
    ap.add_argument("--static", action="store_true", help="contrôles statiques et fichiers seulement")
    ap.add_argument("--no-build", action="store_true", help="ne pas reconstruire le site (déjà construit, ex. en CI)")
    args = ap.parse_args()
    if args.tests and not args.fast:
        ap.error("--tests va avec --fast (le mode complet lance déjà tous les tests)")
    if args.fast and args.static:
        ap.error("--fast ou --static, pas les deux")
    if not args.no_build:
        b = subprocess.run([sys.executable, "scripts/build.py"], cwd=ROOT, capture_output=True, text=True)
        if b.returncode:
            sys.exit(f"build.py a échoué :\n{b.stdout}{b.stderr}")
    ok = static_checks()
    ok &= i18n_checks(False)
    ok &= i18n_checks(True)
    ok &= unit_tests()
    ok &= data_checks()
    ok &= og_checks(strict=not args.static)
    ok &= file_checks(site_dir(ROOT))
    if not args.static:
        if not shutil.which("chromium"):
            sys.exit("chromium introuvable : comparaison impossible (utiliser --static)")
        with served(site_dir(ROOT)) as base:
            ok &= js_errors(base, FAST_ROUTES if args.fast else DOM_ROUTES + ROBUST_ROUTES + CLASSICAL_ROUTES + CLASSICAL_ROBUST)
            ok &= unpack_check(site_dir(ROOT), base)
        ok &= interface_tests(args.fast, args.tests)
        if args.fast:
            print("== Vérification minimale (--fast) : suffit pour un petit commit local, pas pour un push (check.py sans option)")
        else:
            compare(args.ref)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
