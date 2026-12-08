"""Vérifications du site : à lancer après chaque changement, avant de committer.

    python3 scripts/check.py              # contrôles statiques + fichiers + comparaison avec HEAD
    python3 scripts/check.py --ref a1b2c3 # comparaison avec un autre commit
    python3 scripts/check.py --static     # contrôles statiques et fichiers seulement (sans Chromium ni Pillow)

1. Contrôles statiques (src/) : tokens du design system inutilisés, variables CSS non déclarées, valeurs écrites en
   dur hors du bloc :root (avec ou sans unité, hors valeurs structurelles admises, voir
   docs/design-system/fondations.md), attributs style, footer immuable.
2. Fichiers : le site construit contient tout ce que la page et le manifeste appellent ; une page par adresse
   (artistes, sous-genres, familles…), chacune avec titre, description et image d'aperçu existante.
3. Comparaison avec un commit de référence (construit dans un git worktree temporaire) : DOM de plusieurs pages
   (scripts et attributs techniques retirés) et captures d'écran (ordinateur, mobile, clair, sombre) comparées pixel
   à pixel. Un écart n'est pas forcément une erreur : il doit correspondre au changement voulu.
4. Mode en ligne (vraies adresses /a/<id>/, servies par un serveur local) : même rendu qu'en file:// (#/…), liens
   internes en chemins.

Le site courant est reconstruit au préalable (scripts/build.py). Code de sortie 1 si un contrôle statique ou de
fichiers échoue ; les écarts de rendu sont seulement affichés."""
import argparse
import functools
import http.server
import json
from collections import Counter
import threading
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOOTER = 'Made with <span class="heart" aria-label="love">♥</span> and Claude Code'

# variables locales des composants (posées par .sz-*, .dense, .airy, data-fam ou le JS), non déclarées dans :root
LOCAL_VARS = re.compile(r"--(fc|fs|tint|clip|row-p|item-p|[cpk]-[a-z0-9]+)$")
# valeurs structurelles admises en dur (géométrie, pas un choix de design)
ALLOWED = {"0", "1", "-1", "1fr", "100%", "50%", "-50%", "1%", "-105%", "4"}
ALLOWED_PROPS = {"grid-area", "unicode-range"}

DOM_ROUTES = ["?lang=fr#/", "?lang=en#/f/rock", "?lang=fr#/g/british-invasion", "?lang=fr#/a/the-beatles",
              "?lang=en#/classements", "?lang=fr&country=FR&dec=1970#/", "?lang=fr&sty=jungle#/a/goldie",
              "?lang=en#/a-propos", "?lang=fr#/api"]
SHOTS = [("1400,1000", "", "?lang=fr#/a/the-beatles"), ("1400,1000", "", "?lang=fr#/"),
         ("1400,1000", "--force-dark-mode", "?lang=fr#/"), ("1400,1000", "--force-dark-mode", "?lang=fr#/g/british-invasion"),
         ("1400,1000", "", "?lang=fr#/classements"), ("1400,1000", "", "?lang=fr&country=FR#/f/rock"),
         ("1400,1000", "", "?lang=en#/a-propos"), ("1400,1000", "", "?lang=en#/api"), ("400,1000", "", "?lang=fr#/a/the-beatles"),
         ("400,1000", "--force-dark-mode", "?lang=fr#/classements")]
# adresses à risque : paramètres inconnus ou forgés, identifiants absents ou mal encodés. Chaque page doit s'afficher
# sans erreur JavaScript, et aucune valeur de l'URL ne doit arriver telle quelle dans la page.
XSS = "<img src=x onerror=document.title='XSS'>"
ROBUST_ROUTES = ["?sty=inconnu#/", "?sex=q&country=ZZ&canon=x#/", "?dec=1975,abc#/classements", f"?dec={XSS}#/",
                 f"?country={XSS}&sty={XSS}#/r", "#/a/inconnu", "#/g/inconnu", "#/f/inconnu", "#/a/%E0", "#/g/%",
                 "#/inconnu", "?lang=en&sty=jungle&dec=1990&sex=f,x#/r", "#/f/bass-music-uk", "#/a/knaan"]
CHROME = ["chromium", "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars"]


def site_dir(base):
    """Dossier du site construit : _site/ (déploiement par GitHub Actions) ou la racine (anciennes versions)."""
    return base / "_site" if (base / "_site" / "index.html").exists() else base


def static_checks():
    s = (ROOT / "src" / "style.css").read_text(encoding="utf-8")
    js = (ROOT / "src" / "app.js").read_text(encoding="utf-8")
    pages = "".join((ROOT / "src" / f).read_text(encoding="utf-8") for f in ("index.html", "404.html"))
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
        ("tokens déclarés mais inutilisés", sorted(toks - used)),
        ("variables utilisées mais non déclarées", sorted(v for v in used - toks if not LOCAL_VARS.match(v))),
        ("valeurs écrites en dur hors :root", hard),
        ("attributs style / .style en JS", re.findall(r'style="', js + pages) + re.findall(r"\.style\.", js)),
        ("pied de page modifié", [] if FOOTER in js and FOOTER in pages else ["« Made with ♥ and Claude Code » introuvable"]),
    ]
    return report("Contrôles statiques", results)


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
    # crédits de classement qu'aucune fiche n'accueille : le rapport doit rester vide, hors compilations
    absent = [l.split("\t")[0] for l in (ROOT / "data" / "reports" / "charts-artistes-absents.tsv").read_text(encoding="utf-8").splitlines()
              if l.strip() and not re.search(r"various|compil|soundtrack|bande originale", l, re.I)]
    print(f"  crédits de classement sans fiche (charts-artistes-absents.tsv) : {', '.join(absent) or 'aucun'}")
    # traductions : pays utilisés, et classements dont le nom est en français
    en = json.loads((ROOT / "data" / "i18n" / "en.json").read_text(encoding="utf-8"))
    no_en = sorted({a["country"] for a in db["artists"] if a.get("country")} - set(en["countries"]))
    no_en += [l["id"] for l in db["charts"]["lists"] if l["id"] not in en["charts"]
              and re.search(r"\b(des|vote|ventes|lecteurs|siècle|meilleures)\b", l["name"] + " " + l["short"], re.I)]
    print(f"  traductions anglaises manquantes (pays, classements) : {', '.join(no_en) or 'aucune'}")
    bad = [r for r in db.get("alias", {}).values() if not re.match(r"#/(a|g|f)/", r)
           or r.split("/", 3)[2] not in {"a": arts, "g": {s["id"] for s in db["subgenres"]}, "f": {f["id"] for f in db["families"]}}[r[2]]]
    print(f"  anciennes adresses menant à une page inexistante : {', '.join(bad) or 'aucune'}")
    return not (miss or empty or absent or no_en or bad)


def unit_tests():
    """Tests unitaires (tests/) : lecture des seeds, classement agrégé, albums affichés, base compacte,
    cache de enrich.py (sans réseau)."""
    print("== Tests unitaires (tests/)")
    r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=ROOT, capture_output=True, text=True)
    last = [l for l in r.stderr.splitlines() if l.startswith(("Ran ", "OK", "FAILED"))]
    print("  " + " ; ".join(last))
    if r.returncode:
        print("\n".join("  " + l for l in r.stderr.splitlines() if l.startswith(("FAIL:", "ERROR:"))))
    return r.returncode == 0


def unpack_check(site):
    """unpack() (src/app.js) doit rendre exactement data/db.json, moins les champs que compact() retire : test dans
    Chromium, avec le vrai assets/db.js."""
    import html as H
    print("== Base compacte : unpack(compact(db)) = db")
    app = (ROOT / "src" / "app.js").read_text(encoding="utf-8")
    src = app[app.index("const TYPES = "):app.index("\n}\n", app.index("function unpack(")) + 3]
    db_js = next((site / "assets").glob("db.js"))
    page = site / "unpack-test.html"
    page.write_text(f'<!DOCTYPE html><meta charset="utf-8"><body><script src="assets/{db_js.name}"></script><script>{src}\n'
                    "document.body.textContent = JSON.stringify(unpack(window.MI_DB));</script>", encoding="utf-8")
    try:
        out = subprocess.run(CHROME + ["--virtual-time-budget=5000", "--dump-dom", page.as_uri()], capture_output=True, text=True).stdout
    finally:
        page.unlink()
    got = json.loads(H.unescape(re.search(r"<body>(.*)</body>", out, re.S).group(1)))
    db = json.loads((ROOT / "data" / "db.json").read_text(encoding="utf-8"))
    for a in db["artists"]:
        for k in ("mbid", "disc"):
            a.pop(k, None)
        for x in a["albums"]:
            x.pop("mb", None); x.pop("v", None)
    for g in db["charts"]["albums"]:
        g.pop("m", None)
    db["stats"] = {k: v for k, v in db["stats"].items() if k not in ("mb", "verifiedAlbums", "women", "families")}
    diff = sorted(k for k in set(db) | set(got) if db.get(k) != got.get(k))
    print(f"  clés différentes : {', '.join(diff) or 'aucune'}")
    return not diff


def og_checks(strict):
    """Images d'aperçu à jour : les chiffres et les sous-genres dessinés (data/og-figures.json, écrit par og.py) doivent être ceux de
    la base. En local, un écart fait échouer check.py ; en CI (--static, sans Chromium), il est seulement signalé."""
    sys.path.insert(0, str(ROOT / "scripts"))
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
    for page in ("index.html", "404.html"):
        p = site / page
        if not p.exists():
            missing.append(page)
            continue
        for ref in re.findall(r'(?:href|src|content)="([^"#?]+)', p.read_text(encoding="utf-8")):
            if ref.startswith(("http", "data:", "mailto:")) or " " in ref or "." not in ref.split("/")[-1]:
                continue
            if not (site / ref.lstrip("/")).exists():
                missing.append(f"{page} → {ref}")
    css = site / "assets" / "app.css"
    if css.exists():
        missing += [f"app.css → {u}" for u in re.findall(r"url\(([^)\"']+)\)", css.read_text(encoding="utf-8"))
                    if not (css.parent / u).exists()]
    man = site / "assets" / "site.webmanifest"
    if man.exists():
        missing += [f"manifeste → {u}" for u in re.findall(r'"src": "([^"]+)"', man.read_text(encoding="utf-8"))
                    if not (man.parent / u).exists()]
    for f in ("favicon.ico", "apple-touch-icon.png", "assets/og.png", "docs/design-system/catalogue.html", "robots.txt",
              "api/index.json", "api/charts.json"):
        if not (site / f).exists():
            missing.append(f)
    results = [("fichiers manquants", missing)]
    db = ROOT / "data" / "db.json"
    if site != ROOT and db.exists():  # pages par adresse (depuis la réorganisation en _site/)
        d = json.loads(db.read_text(encoding="utf-8"))
        want = {""} | {f"f/{x['id']}" for x in d["families"]} | {f"g/{x['id']}" for x in d["subgenres"]} \
            | {f"a/{x['id']}" for x in d["artists"]} | {"classements", "a-propos", "api"}
        bad = [f"/{w}/ absente" for w in sorted(want) if not (site / w / "index.html").exists()]
        for w in sorted(want):
            f = site / w / "index.html"
            if not f.exists():
                continue
            h = f.read_text(encoding="utf-8").split("<body", 1)[0]
            img = re.search(r'property="og:image" content="https://[^/]+/([^"]+)"', h)
            if not re.search(r"<title>[^<]+ — Musica Incognita</title>|<title>Musica Incognita</title>", h) \
                    or not re.search(r'name="description" content="[^"]{40,}"', h) or not img or not (site / img.group(1)).exists():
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


def dom(site, route):
    out = subprocess.run(CHROME + ["--virtual-time-budget=5000", "--dump-dom", (site / "index.html").as_uri() + route],
                         capture_output=True, text=True)
    return strip_dom(out.stdout)


def js_errors(site):
    """Erreurs JavaScript (console « Uncaught ») et page vide ou injectée, sur toutes les routes de référence et les
    adresses à risque."""
    print("== Erreurs JavaScript et adresses à risque")
    bad = 0
    for r in DOM_ROUTES + ROBUST_ROUTES:
        out = subprocess.run(CHROME + ["--enable-logging=stderr", "--v=0", "--virtual-time-budget=5000", "--dump-dom",
                                       (site / "index.html").as_uri() + r], capture_output=True, text=True)
        errs = [m.group(1) for m in re.finditer(r'CONSOLE[^\]]*\] "(Uncaught[^"]*)"', out.stderr)]
        if 'class="w"' not in out.stdout:
            errs.append("page vide")
        if "onerror=" in out.stdout or "<title>XSS" in out.stdout:
            errs.append("valeur de l'URL injectée dans la page")
        if errs:
            bad += 1
            print(f"  {r} : {' ; '.join(errs)}")
    print(f"  {'aucune' if not bad else f'{bad} adresse(s) en erreur'} ({len(DOM_ROUTES + ROBUST_ROUTES)} adresses)")
    return not bad


def shot(site, size, flags, route, png):
    subprocess.run(CHROME + ["--virtual-time-budget=6000", f"--window-size={size}", *flags.split(),
                             f"--screenshot={png}", (site / "index.html").as_uri() + route], capture_output=True)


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
            old, new = site_dir(wt), site_dir(ROOT)
            print(f"== DOM comparé à {ref}")
            same = 0
            for r in DOM_ROUTES:
                if dom(old, r) == dom(new, r):
                    same += 1
                else:
                    print(f"  différent : {r}")
            print(f"  identiques : {same} / {len(DOM_ROUTES)}")
            print(f"== Captures comparées à {ref}")
            for size, flags, route in SHOTS:
                a, b = Path(tmp) / "a.png", Path(tmp) / "b.png"
                shot(old, size, flags, route, a)
                shot(new, size, flags, route, b)
                print(f"  {size:9} {flags or 'clair':17} {route:34} {diff_shots(a, b)}")
        finally:
            subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=ROOT)


def to_path(route):
    """?lang=fr#/a/x -> /a/x/?lang=fr (adresse en ligne)."""
    q, _, h = route.partition("#")
    p = h.strip("/")
    return "/" + (p + "/" if p else "") + q


def path_mode(site):
    """Le site servi en http (vraies adresses) doit s'afficher comme en file:// (routes #/…)."""
    handler = functools.partial(type("Q", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None}), directory=str(site))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    # liens de page : /a/x/ en ligne, #/a/x en file:// ; fichiers de l'API : /api/….json en ligne, api/….json en file://
    norm = lambda h: re.sub(r'href="/((?:[afg]|classements|a-propos|api)[^"]*?)/?"', lambda m: f'href="#/{m.group(1)}"',
                            re.sub(r'href="/(api/[^"]+\.json)"', r'href="\1"', h)).replace('href="/"', 'href="#/"')
    try:
        print("== Mode en ligne (vraies adresses) comparé au mode file://")
        same = 0
        for r in DOM_ROUTES:
            out = subprocess.run(CHROME + ["--virtual-time-budget=5000", "--dump-dom", base + to_path(r)], capture_output=True, text=True)
            online = strip_dom(out.stdout)
            if '"#/' in online.replace('href="#/"', ""):
                print(f"  liens #/… restants : {to_path(r)}")
            if norm(online) == dom(site, r):
                same += 1
            else:
                print(f"  différent : {to_path(r)}")
        print(f"  DOM identiques : {same} / {len(DOM_ROUTES)}")
        with tempfile.TemporaryDirectory() as tmp:
            for size, flags, r in SHOTS[:2] + SHOTS[-2:]:
                a, b = Path(tmp) / "a.png", Path(tmp) / "b.png"
                shot(site, size, flags, r, a)
                subprocess.run(CHROME + ["--virtual-time-budget=6000", f"--window-size={size}", *flags.split(),
                                         f"--screenshot={b}", base + to_path(r)], capture_output=True)
                print(f"  {size:9} {flags or 'clair':17} {to_path(r):34} {diff_shots(a, b)}")
    finally:
        srv.shutdown()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--ref", default="HEAD", help="commit de référence pour la comparaison (HEAD par défaut)")
    ap.add_argument("--static", action="store_true", help="contrôles statiques et fichiers seulement")
    ap.add_argument("--no-build", action="store_true", help="ne pas reconstruire le site (déjà construit, ex. en CI)")
    args = ap.parse_args()
    if not args.no_build:
        b = subprocess.run([sys.executable, "scripts/build.py"], cwd=ROOT, capture_output=True, text=True)
        if b.returncode:
            sys.exit(f"build.py a échoué :\n{b.stdout}{b.stderr}")
    ok = static_checks()
    ok &= unit_tests()
    ok &= data_checks()
    ok &= og_checks(strict=not args.static)
    ok &= file_checks(site_dir(ROOT))
    if not args.static:
        if not shutil.which("chromium"):
            sys.exit("chromium introuvable : comparaison impossible (utiliser --static)")
        ok &= js_errors(site_dir(ROOT))
        ok &= unpack_check(site_dir(ROOT))
        compare(args.ref)
        if site_dir(ROOT) != ROOT:
            path_mode(site_dir(ROOT))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
