"""Checks of the site: to be run before committing. Two modes: complete (the default), mandatory before any push and
any release; minimal (--fast), for small local commits made one after another.

    python3 scripts/check.py              # complete: static checks + files + all the tests + comparison with HEAD
    python3 scripts/check.py --fast       # minimal: no comparison, a few addresses and the essential interface tests
    python3 scripts/check.py --fast --tests mobile map  # minimal, plus chosen tests (file test_<name>.py or part of a test's name)
    python3 scripts/check.py --ref a1b2c3 # comparison with another commit
    python3 scripts/check.py --static     # static checks and files only (without Chromium or Pillow)
    python3 scripts/check.py --interface  # interface tests only, on the site already built (GitHub Actions)

1. Static checks (src/): unused tokens of the design system, undeclared CSS variables, values hard-coded
   outside the :root block (with or without a unit, apart from the accepted structural values, see
   docs/design-system/foundations.md), style attributes, untouchable footer.
2. Files: the built site contains everything that the page and the manifest call; one page per address
   (artists, subgenres, families…), each with a title, a description and an existing preview image.
3. Pages opened in Chromium, served as on GitHub Pages (scripts/server.py): no JavaScript error and no
   value injected from the URL, on the reference pages and on risky addresses; internal links as real paths.
   Interface tests (tests/browser/, Playwright), in parallel: clicks, keyboard, history, filters, search, mobile.
4. Comparison with a reference commit (built in a temporary git worktree, served in the same way): DOM of
   several pages (scripts and technical attributes removed) and screenshots (desktop, mobile, light, dark)
   compared pixel by pixel; skipped when everything is committed (HEAD is then the current site). A difference is not necessarily a mistake: it must correspond to the intended change.

The current site is rebuilt beforehand (scripts/build.py). Exit code 1 if a static or file
check fails; the differences in rendering are only displayed."""
import argparse
import ast
import asyncio
import io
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

# local variables of the components (set by .sz-*, .dense, .airy, data-fam or the JS), not declared in :root
LOCAL_VARS = re.compile(r"--(fc|fs|clip|row-p|item-p|[cpk]-[a-z0-9]+)$")
# scale of the families kept complete, even if a level is not used (docs/design-system/foundations.md)
SPARE = {"--f-1", "--f-3"}
# structural values accepted as hard-coded (geometry, not a design choice)
ALLOWED = {"0", "1", "-1", "1fr", "100%", "50%", "-50%", "1%", "-105%", "4"}
ALLOWED_PROPS = {"grid-area", "unicode-range"}

DOM_ROUTES = ["/?lang=fr", "/family/rock/?lang=en", "/subgenre/british-invasion/?lang=fr", "/artist/the-beatles/?lang=fr",
              "/ranking/?lang=en", "/?lang=fr&country=FR&decade=1970", "/artist/goldie/?lang=fr&subgenre=jungle",
              "/about/?lang=en", "/api/?lang=fr", "/graph/?lang=en", "/graph/metal/?lang=fr", "/graph/death-metal/?lang=fr"]
SHOTS = [("1400,1000", "", "/artist/the-beatles/?lang=fr"), ("1400,1000", "", "/?lang=fr"),
         ("1400,1000", "--force-dark-mode", "/?lang=fr"), ("1400,1000", "--force-dark-mode", "/subgenre/british-invasion/?lang=fr"),
         ("1400,1000", "", "/ranking/?lang=fr"), ("1400,1000", "", "/family/rock/?lang=fr&country=FR"),
         ("1400,1000", "", "/about/?lang=en"), ("1400,1000", "", "/api/?lang=en"), ("400,1000", "", "/artist/the-beatles/?lang=fr"),
         ("400,1000", "--force-dark-mode", "/ranking/?lang=fr")]
# risky addresses: unknown or forged parameters, missing or badly encoded ids. Each page must be shown
# without a JavaScript error, and no value from the URL may reach the page as is. An unknown address
# gets 404.html from the server; a “#” in the address is ignored.
XSS = "<img src=x onerror=document.title='XSS'>"
ROBUST_ROUTES = ["/?subgenre=unknown", "/?comp=q&country=ZZ&ranked=x", "/ranking/?decade=1975,abc", f"/?decade={XSS}",
                 f"/?country={XSS}&subgenre={XSS}", "/artist/unknown/", "/subgenre/unknown/", "/family/unknown/", "/artist/%E0/", "/unknown/",
                 "/?lang=en&subgenre=jungle&decade=1990&comp=f,fx", "/#/a/the-beatles", "/artist/constructor/", "/family/__proto__/", "/graph/unknown/",
                 "/?subgenre=constructor&country=toString"]
# classical site, served under /classical/
CLASSICAL_ROUTES = ["/classical/?lang=fr", "/classical/family/opera/?lang=en", "/classical/repertoire/romantic-piano-trio/?lang=fr",
                    "/classical/work/wolfgang-amadeus-mozart-requiem-in-d-minor/?lang=fr", "/classical/composer/clara-schumann/?lang=en",
                    "/classical/composers/?lang=fr", "/classical/?lang=fr&country=FR", "/classical/about/?lang=en", "/classical/api/?lang=fr"]
CLASSICAL_ROBUST = [f"/classical/?era={XSS}&country={XSS}", "/classical/work/constructor/", "/classical/constructor/foo/", "/classical/unknown/"]
CLASSICAL_SHOTS = [(size, flags, r) for size, flags in (("1400,1000", ""), ("1400,1000", "--force-dark-mode"), ("400,1000", ""))
                   for r in (CLASSICAL_ROUTES[0], CLASSICAL_ROUTES[2], CLASSICAL_ROUTES[3], CLASSICAL_ROUTES[5])]
FAST_ROUTES = ["/?lang=fr", "/artist/the-beatles/?lang=fr", "/ranking/?lang=en", "/?lang=fr&country=FR&decade=1970", f"/?decade={XSS}", "/unknown/",
               *CLASSICAL_ROUTES[:1], *CLASSICAL_ROUTES[3:4], *CLASSICAL_ROBUST[3:]]
# --fast: essential interface tests (start of the name); test_contrast.py then limits itself to a few pages (MI_FAST)
FAST_TESTS = ["test_contrast.", "test_classical_contrast.", "test_mobile.", "test_interface.Interface.test_artist_page_without",
              "test_interface.Interface.test_family_links", "test_interface.Interface.test_related_artists",
              "test_classical.App.test_navigation_and_history", "test_classical.App.test_every_page_of_the_database_renders",
              "test_classical.App.test_unknown_address"]
BROWSER_TESTS = ROOT / "tests" / "browser"
JOBS = min(4, os.cpu_count() or 1)  # browsers running at the same time


def site_dir(base):
    """Folder of the built site: _site/ (deployment by GitHub Actions) or the root (old versions)."""
    return base / "_site" if (base / "_site" / "index.html").exists() else base


def static_checks():
    s = (ROOT / "src" / "style.css").read_text(encoding="utf-8")
    js = "".join((ROOT / "src" / f).read_text(encoding="utf-8") for f in dict.fromkeys(common.SCRIPTS[False] + common.SCRIPTS[True]))
    pages = (ROOT / "src" / "index.html").read_text(encoding="utf-8")
    i = s.index(":root{")
    root = s[i:s.index("}", i)]
    toks = set(re.findall(r"(--[a-z0-9-]+):", root))
    used = set(re.findall(r"var\((--[a-z0-9-]+)", s + js))
    body = re.sub(r"/\*.*?\*/", "", s[s.index("/* family colour"):], flags=re.S)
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
        ("tokens declared but not used", sorted(toks - used - SPARE)),
        ("variables used but not declared", sorted(v for v in used - toks if not LOCAL_VARS.match(v))),
        ("values hard-coded outside :root", hard),
        ("style attributes / .style in JS", re.findall(r'style="', js + pages) + re.findall(r"\.style\.", js)),
        ("footer changed", [] if FOOTER in js else ["“Made with ♥ and Claude Code” not found"]),
    ]
    return report("Static checks", results)


def i18n_checks(is_classical):
    """Translations of a site's interface (src/i18n/<code>.json, and src/i18n/classical/ for the texts of the classical site):
    each key called by the code (T('key')) or the pages (data-i18n…) exists in each language, no key is orphaned, a
    translation has the same {x} variables as the default language, a plural text has its “other” form (its other forms: tests/browser/test_languages.py);
    a text of the classical site differs from that of the main site."""
    langs = common.ui_languages(is_classical)
    code = common.script(is_classical)
    pages = common.pick((ROOT / "src" / "index.html").read_text(encoding="utf-8"), is_classical)
    # called = T('…'), T(condition ? '…' : '…') and pages; quoted = any “section.name” string (conditions, lists)
    html_keys = set(re.findall(r'data-i18n(?:-[a-z-]+)?="([\w.]+)"', pages))
    called = set(re.findall(r"\bT\('([a-zA-Z0-9_.]+)'[,)]", code)) | html_keys
    called |= {k for pair in re.findall(r"\bT\([^()']*\? '([\w.]+)' : '([\w.]+)'", code) for k in pair}
    if not is_classical:
        called = {k for k in called if "." in k}  # without a section: text of the classical site, in an isClassical passage of the shared code
    used = set(re.findall(r"'([a-z]+\.[a-z0-9_]+)'", code)) | called
    ref = {k: v for k, v in langs[common.DEFAULT_LANG].items() if k != "_lang"}
    same = []
    if is_classical:  # only its own texts have to be looked for (those of the main site already are), also by prefix: T('era.' + e)
        main, own = common.ui_languages(), {k for d in langs for k in json.loads((ROOT / "src" / "i18n" / "classical" / f"{d}.json").read_text(encoding="utf-8"))}
        prefix = lambda k: "." in k and re.search(rf"""['"`]{re.escape(k.split(".")[0])}(?:\.\w*_)?\.?['"`]""", code)
        used |= {k for k in ref if k not in own or prefix(k)}
        same = sorted(k for k in own if all(main[c].get(k) == langs[c].get(k) for c in langs))
    vars_of = lambda v: sorted(set(re.findall(r"\{(\w+)\}", json.dumps(v, ensure_ascii=False))))
    missing, extra, bad = [], [], []
    for c, d in langs.items():
        keys = set(d) - {"_lang"}
        missing += [f"{c}: {k}" for k in sorted((called | set(ref)) - keys)]
        extra += [f"{c}: {k}" for k in sorted(keys - used)]
        for k in sorted(keys & set(ref)):
            v = d[k]
            if vars_of(v) != vars_of(ref[k]) and not (isinstance(v, dict) and set(vars_of(v)) <= set(vars_of(ref[k]) + ["n"])):
                bad.append(f"{c}: {k} (variables {vars_of(v)} instead of {vars_of(ref[k])})")
            if isinstance(v, dict) and "other" not in v:
                bad.append(f"{c}: {k} (plural forms {sorted(v)})")
    results = [
        ("languages", [f"{c} ({d['_lang']['name']}, {len(d) - 1} texts)" for c, d in langs.items()]),
        ("keys called but missing", missing),
        ("unused keys", extra),
        ("inconsistent translations", bad),
        *([("texts identical to those of the main site", same)] if is_classical else []),
    ]
    print(f"== Translations of the interface ({'classical site' if is_classical else 'main site'})")
    for t, l in results:
        print(f"  {t}: {', '.join(l) or 'none'}")
    return not (missing or extra or bad or same)


def data_checks():
    """Consistency of the generated database (data/db.json)."""
    print("== Consistency of the data")
    db = json.loads((ROOT / "data" / "db.json").read_text(encoding="utf-8"))
    arts = {a["id"]: a for a in db["artists"]}
    # every album of the ranking has its artist, whose page shows it, and appears only once
    agg = [(g.get("a"), g["t"]) for g in db["charts"]["albums"]]
    miss = [f"{a}: {t}" for a, t in agg if a not in arts or not any(x["t"] == t for x in arts[a]["albums"]) or agg.count((a, t)) > 1]
    print(f"  albums of the aggregate ranking missing from their artist's page, without an artist or listed twice: {', '.join(miss) or 'none'}")
    empty = [a["id"] for a in db["artists"] if not a["albums"]]
    print(f"  artists without an album: {', '.join(empty) or 'none'}")
    from build import FAM_LIMIT, FAM_MIN, FAM_MIN_ARTISTS, SUB_LIMIT, SUB_MIN, crowded, crowded_families, sparse, sparse_families
    big, small, wide = crowded(db["subgenres"]), sparse(db["subgenres"]), crowded_families(db["families"])
    narrow = sparse_families(db["families"], db["subgenres"])
    print(f"  subgenres with {SUB_LIMIT} artists or more: {', '.join(big) or 'none'}")
    print(f"  subgenres with fewer than {SUB_MIN} artists: {', '.join(small) or 'none'}")
    print(f"  families with {FAM_LIMIT} subgenres or more: {', '.join(wide) or 'none'}")
    print(f"  families with fewer than {FAM_MIN} subgenres or {FAM_MIN_ARTISTS} artists: {', '.join(narrow) or 'none'}")
    # ranking credits that no artist page receives: the report must stay empty, compilations aside
    absent = [l.split("\t")[0] for l in (ROOT / "data" / "reports" / "charts-missing-artists.tsv").read_text(encoding="utf-8").splitlines()
              if l.strip() and not re.search(r"various|compil|soundtrack|bande originale", l, re.I)]
    print(f"  ranking credits without a page (charts-missing-artists.tsv): {', '.join(absent) or 'none'}")
    # translations of the data (data/i18n/<code>.json): countries in use, and rankings whose name is in French
    no_en = []
    for f in sorted((ROOT / "data" / "i18n").glob("*.json")):
        tr = json.loads(f.read_text(encoding="utf-8"))
        no_en += [f"{f.stem}: {c}" for c in sorted({c for a in db["artists"] for c in a["countries"]} - set(tr["countries"]))]
        no_en += [f"{f.stem}: {l['id']}" for l in db["charts"]["lists"] if l["id"] not in tr["charts"]
                  and re.search(r"\b(des|vote|ventes|lecteurs|siècle|meilleures)\b", l["name"] + " " + l["short"], re.I)]
    print(f"  missing translations (countries, rankings): {', '.join(no_en) or 'none'}")
    return not (miss or empty or big or small or wide or narrow or absent or no_en)


def unit_tests():
    """Unit tests (tests/): reading the seeds, aggregate ranking, albums shown, compact database,
    cache of enrich.py (without the network)."""
    return run_tests("Unit tests (tests/)", "tests")


def interface_ids():
    """Interface tests of both sites, [module.Class.test], read without importing them."""
    out = []
    for f in sorted(BROWSER_TESTS.glob("test_*.py")):
        for c in ast.parse(f.read_text(encoding="utf-8")).body:
            if isinstance(c, ast.ClassDef):
                out += [f"{f.stem}.{c.name}.{m.name}" for m in c.body if isinstance(m, ast.FunctionDef) and m.name.startswith("test")]
    return out


def interface_tests(fast=False, extra=(), details=False):
    """Interface tests (tests/browser/, Playwright): the site served as GitHub Pages does, driven with the keyboard and the
    mouse (navigation, history, filters, search, language, theme, mobile drawer). Also run by GitHub Actions
    before each publication (--interface: details=True, whole report of the batches that fail)."""
    print(f"== Interface tests of both sites (Playwright, {JOBS} at a time)", flush=True)
    if not has_playwright():
        return False
    ids = interface_ids()
    for x in extra:
        if not any(i.startswith(f"test_{x}.") or x in i for i in ids):
            sys.exit(f"--tests {x}: no test with this name in tests/browser/")
    if fast:
        ids = [i for i in ids if i.startswith(tuple(FAST_TESTS)) or any(i.startswith(f"test_{x}.") or x in i for x in extra)]
    # batches of a few tests, each in its own process (with its server and its browser); the longest alone and first
    long, rest = ([i for i in ids if ("contrast." in i) == x] for x in (True, False))
    batches = [[i] for i in long] + [rest[k:k + 5] for k in range(0, len(rest), 5)]
    env = {**os.environ, **({"MI_FAST": "1"} if fast else {})}
    run = lambda batch: subprocess.run([sys.executable, "-m", "unittest", *batch], cwd=BROWSER_TESTS, capture_output=True, text=True, env=env)
    with ThreadPoolExecutor(JOBS) as pool:
        res = list(pool.map(run, batches))
    ran = sum(int(m.group(1)) for r in res for m in re.finditer(r"^Ran (\d+) test", r.stderr, re.M))
    ok = ran == len(ids) and not any(r.returncode for r in res)
    print(f"  {ran} tests out of {len(ids)}; {'OK' if ok else 'FAILED'}")
    for r in res:
        if r.returncode and details:
            print(r.stderr)
            continue
        for l in r.stderr.splitlines():
            if r.returncode and l.startswith(("FAIL:", "ERROR:", "AssertionError", "playwright._impl")):
                print("  " + l[:400])
    return ok


def run_tests(title, start):
    print(f"== {title}")
    r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", start], cwd=ROOT, capture_output=True, text=True)
    last = [l for l in r.stderr.splitlines() if l.startswith(("Ran ", "OK", "FAILED"))]
    print("  " + "; ".join(last))
    if r.returncode:
        print("\n".join("  " + l for l in r.stderr.splitlines() if l.startswith(("FAIL:", "ERROR:"))))
    return r.returncode == 0


def unpack_check(site, base):
    """unpack() (src/main.js) must give back exactly data/db.json, minus the fields that compact() removes: test in
    Chromium, with the real assets/db.js (site served at the address base)."""
    import html as H
    print("== Compact database: unpack(compact(db)) = db")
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
        for k in ("mbid", "disc", "wiki"):  # Wikipedia articles: served by language
            a.pop(k, None)
        for x in a["albums"]:
            x.pop("mb", None); x.pop("v", None)
    for g in db["charts"]["albums"]:
        g.pop("m", None)
    db["stats"] = {k: v for k, v in db["stats"].items() if k not in ("mb", "verifiedAlbums", "withWomen", "families")}
    del db["i18n"]  # translations of the data: served separately (assets/i18n/<code>.js)
    diff = sorted(k for k in set(db) | set(got) if db.get(k) != got.get(k))
    print(f"  keys that differ: {', '.join(diff) or 'none'}")
    return not diff


def og_checks(strict):
    """Preview images up to date: the figures and the subgenres drawn (data/og-figures.json, written by og.py) must be those of
    the database. Locally, a difference makes check.py fail; in CI (--static, without Chromium), it is only reported."""
    import og
    print("== Preview images")
    f = ROOT / "data" / "og-figures.json"
    db = json.loads((ROOT / "data" / "db.json").read_text(encoding="utf-8"))
    old, new = (json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}), og.figures(db)
    stale = [k for k in new["site"] if old.get("site", {}).get(k) != new["site"][k]]
    stale += [i for i in new["families"] if old.get("families", {}).get(i) != new["families"][i]]
    print(f"  outdated figures: {', '.join(stale) or 'none'}"
          + (" (python3 scripts/make.py images)" if stale else ""))
    return not (stale and strict)


def file_checks(site):
    """Every local file called by the pages, the style sheet or the manifest must exist in the site."""
    missing = []
    for page in ("index.html", "404.html", "classical/index.html", "classical/404.html"):
        p = site / page
        if not p.exists():
            missing.append(page)
            continue
        text = p.read_text(encoding="utf-8")
        # files loaded by the start-up script (MI_BOOT: languages, base, code), then attributes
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
    results = [("missing files", missing)]
    db = ROOT / "data" / "db.json"
    if site != ROOT and db.exists():  # pages by address (since the reorganisation into _site/)
        d, cd = (json.loads(f.read_text(encoding="utf-8")) for f in (db, ROOT / "data" / "classical" / "db.json"))
        ids = lambda d, **kinds: {f"{k}/{x['id']}" for k, name in kinds.items() for x in d[name]}
        want = {"", "ranking", "about", "map", "graph", "api"} | ids(d, family="families", subgenre="subgenres", artist="artists")
        want |= {f"graph/{x['id']}" for x in d["families"] + d["subgenres"]}
        want |= {f"classical/{w}".strip("/") for w in {"", "composers", "about", "map", "api"} | ids(
            cd, family="families", repertoire="repertoires", work="works", composer="composers", performer="performers")}
        bad = [f"/{w}/ missing" for w in sorted(want) if not (site / w / "index.html").exists()]
        for w in sorted(want):
            f = site / w / "index.html"
            if not f.exists():
                continue
            h = f.read_text(encoding="utf-8").split("<body", 1)[0]
            img = re.search(r'property="og:image" content="https://[^/]+/([^"]+)"', h)
            name = "Musica Incognita" + " Classical" * (w.split("/")[0] == "classical")
            if not re.search(rf"<title>([^<]+ - )?{name}</title>", h) or not re.search(r'name="description" content="[^"]{30,}"', h) or not img or not (site / img.group(1)).exists():
                bad.append(f"/{w}/: title, description or preview image missing")
        results.append((f"pages by address ({len(want)} expected)", bad))
    return report(f"Files of the site ({site.relative_to(ROOT) if site != ROOT else '.'})", results)


def report(title, results):
    print(f"== {title}")
    ok = True
    for name, items in results:
        print(f"  {name}: {'none' if not items else ''}")
        for x in items[:30]:
            print(f"    - {x}")
        ok &= not items
    return ok


def strip_dom(html):
    html = html[html.find("<body"):]
    html = re.sub(r"<script\b[^>]*>.*?</script>", "", html, flags=re.S)
    html = re.sub(r' (style|data-fam)="[^"]*"', "", html)
    return re.sub(r">\s+<", "><", html)


def has_playwright():
    try:
        import playwright  # noqa: F401
        return True
    except ImportError:
        print("  Playwright missing: pip install --user --break-system-packages -r tests/browser/requirements.txt,"
              " then python3 -m playwright install --only-shell chromium")
        return False


def open_pages(visits):
    """Opens addresses in a single Chromium (Playwright), JOBS at a time, each in its own context (empty storage).
    visits: [(address, "width,height", flags)], flags as in SHOTS, or None for no screenshot; result, in the same order:
    [(html, JavaScript errors, screenshot in PNG or None)]. The clock of the page is moved forward by five seconds, so that
    what the page does later on (timers) is seen too."""
    from playwright.async_api import Error, async_playwright

    async def visit(browser, url, size, flags):
        w, h = map(int, size.split(","))
        ctx = await browser.new_context(viewport={"width": w, "height": h}, color_scheme="dark" if "dark" in (flags or "") else "light")
        try:
            page, errors, png = await ctx.new_page(), [], None
            page.on("pageerror", lambda e: errors.append(f"Uncaught {e}"))
            await page.clock.install()
            try:
                await page.goto(url)
                await page.wait_for_selector("#main > *", state="attached", timeout=15000)
                await page.clock.run_for(5000)
                await page.evaluate("document.fonts.ready.then(() => 1)")
                if flags is not None:
                    png = await page.screenshot(animations="disabled")
            except Error as e:
                errors.append(str(e).splitlines()[0])
            return await page.content(), errors, png
        finally:
            await ctx.close()

    async def main():
        out, todo = [None] * len(visits), iter(enumerate(visits))

        async def worker(browser):
            for k, v in todo:
                out[k] = await visit(browser, *v)
        async with async_playwright() as pw:
            # without this flag, a tile repainted in part (fonts arriving) varies by one shade from one run to the next
            browser = await pw.chromium.launch(args=["--disable-partial-raster"])
            await asyncio.gather(*(worker(browser) for _ in range(JOBS)))
            await browser.close()
        return out
    return asyncio.run(main())


def js_errors(base, routes):
    """JavaScript errors and empty or injected page, on all the reference routes and the
    risky addresses; internal links still written as #/… (fixLinks() writes them as real paths)."""
    print("== JavaScript errors and risky addresses")
    if not has_playwright():
        return False
    bad = 0
    for r, (html, errs, _) in zip(routes, open_pages([(base + r, "1400,1000", None) for r in routes])):
        if FOOTER not in html:  # footer, written by app.js on each page of both sites
            errs.append("empty page")
        if "onerror=" in html or "<title>XSS" in html:
            errs.append("value from the URL injected into the page")
        if 'href="#/' in html:
            errs.append("internal links written as #/…")
        if errs:
            bad += 1
            print(f"  {r}: {'; '.join(errs)}")
    print(f"  {'none' if not bad else f'{bad} address(es) with errors'} ({len(routes)} addresses)")
    return not bad


def diff_shots(a, b):
    """Difference between two screenshots, to the pixel: Chromium's screenshots are reproducible (no pixel varies
    from one run to the next), so any difference comes from a change. A variation in shade counts as much as a
    shift; the colours replaced most often are given (old → new)."""
    if not a or not b:
        return "page not shown: no screenshot"
    from PIL import Image, ImageChops
    ia, ib = (Image.open(io.BytesIO(x)).convert("RGB") for x in (a, b))
    if ia.size != ib.size:
        return f"different sizes {ia.size} / {ib.size}"
    bb = ImageChops.difference(ia, ib).getbbox()
    if not bb:
        return "identical"
    pairs = Counter((x, y) for x, y in zip(ia.crop(bb).getdata(), ib.crop(bb).getdata()) if x != y)
    hexa = lambda c: "#%02x%02x%02x" % c
    top = ", ".join(f"{hexa(x)}→{hexa(y)} ({k})" for (x, y), k in pairs.most_common(3))
    return f"{sum(pairs.values())} px differ, area {bb}; colours: {top}"


def compare(ref):
    git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    if git("rev-parse", ref + "^{commit}") == git("rev-parse", "HEAD") and not git("status", "--porcelain"):
        print("== Comparison with HEAD: skipped, everything is committed, the site would be compared with itself (--ref <commit> for another one)")
        return
    if not has_playwright():
        return
    with tempfile.TemporaryDirectory() as tmp:
        wt = Path(tmp) / "ref"
        subprocess.run(["git", "worktree", "add", "-q", "--detach", str(wt), ref], cwd=ROOT, check=True)
        try:
            subprocess.run([sys.executable, "scripts/build.py"], cwd=wt, check=True, capture_output=True)
            both = (site_dir(wt) / "classical").exists()  # missing from the commits before version 4
            with served(site_dir(wt)) as old, served(site_dir(ROOT)) as new:
                compare_sites(ref, old, new, DOM_ROUTES + CLASSICAL_ROUTES * both, SHOTS + CLASSICAL_SHOTS * both)
        finally:
            subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=ROOT)


def compare_sites(ref, old, new, routes, shots):
    """old, new: addresses of the sites served (reference and current site); routes, shots: pages and screenshots compared."""
    pages = [(r, "1400,1000", None) for r in routes] + [(r, size, flags) for size, flags, r in shots]
    res = open_pages([(base + r, size, flags) for r, size, flags in pages for base in (old, new)])
    pairs = list(zip(res[::2], res[1::2]))
    print(f"== DOM compared with {ref}")
    diff = [r for r, (a, b) in zip(routes, pairs) if strip_dom(a[0]) != strip_dom(b[0])]
    for r in diff:
        print(f"  different: {r}")
    print(f"  identical: {len(routes) - len(diff)} / {len(routes)}")
    print(f"== Screenshots compared with {ref}")
    for (size, flags, route), (a, b) in zip(shots, pairs[len(routes):]):
        print(f"  {size:9} {flags or 'light':17} {route:66} {diff_shots(a[2], b[2])}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--ref", default="HEAD", help="reference commit for the comparison (HEAD by default)")
    ap.add_argument("--fast", action="store_true", help="minimal check, for a small local commit (never before a push)")
    ap.add_argument("--tests", nargs="+", default=[], metavar="NAME", help="with --fast: extra interface tests (file test_<name>.py or part of the name)")
    ap.add_argument("--static", action="store_true", help="static checks and files only")
    ap.add_argument("--interface", action="store_true", help="interface tests only, on the site already built (GitHub Actions)")
    ap.add_argument("--no-build", action="store_true", help="do not rebuild the site (already built, e.g. in CI)")
    args = ap.parse_args()
    if args.tests and not args.fast:
        ap.error("--tests goes with --fast (the complete mode already runs every test)")
    if args.fast and args.static:
        ap.error("--fast or --static, not both")
    if args.interface:
        if args.fast or args.static:
            ap.error("--interface goes alone")
        sys.exit(0 if interface_tests(details=True) else 1)
    if not args.no_build:
        b = subprocess.run([sys.executable, "scripts/build.py"], cwd=ROOT, capture_output=True, text=True)
        if b.returncode:
            sys.exit(f"build.py failed:\n{b.stdout}{b.stderr}")
    ok = static_checks()
    ok &= i18n_checks(False)
    ok &= i18n_checks(True)
    ok &= unit_tests()
    ok &= data_checks()
    ok &= og_checks(strict=not args.static)
    ok &= file_checks(site_dir(ROOT))
    if not args.static:
        if not shutil.which("chromium"):
            sys.exit("chromium not found: comparison impossible (use --static)")
        with served(site_dir(ROOT)) as base:
            ok &= js_errors(base, FAST_ROUTES if args.fast else DOM_ROUTES + ROBUST_ROUTES + CLASSICAL_ROUTES + CLASSICAL_ROBUST)
            ok &= unpack_check(site_dir(ROOT), base)
        ok &= interface_tests(args.fast, args.tests)
        if args.fast:
            print("== Minimal check (--fast): enough for a small local commit, not for a push (check.py without options)")
        else:
            compare(args.ref)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
