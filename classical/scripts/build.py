"""Construit le site classique dans _site/classical/ à partir des seeds (data/seeds/), des traductions (data/i18n/, src/i18n/) et de src/.
Lancé par scripts/build.py, qui construit les deux sites et donne le numéro de version ; seul, il ne refait que /classical/.
Rapide, sans réseau. Une erreur dans les données arrête la construction avec le fichier et la ligne."""
import hashlib
import json
import re
import shutil
import sys
import unicodedata
from collections import Counter
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[2] / "scripts"))  # à la fin : build et api restent ceux du site classique
import api
import common  # scripts/common.py : gabarit et style communs aux deux sites
import titles

ROOT = Path(__file__).resolve().parent.parent
MAIN = ROOT.parent / "src"  # site principal : polices, fond de carte et choix de la langue, communs aux deux sites
BASE = "/classical"  # chemin du site sous musica-incognita.github.io
SITE = ROOT.parent / "_site" / "classical"
SITE_URL = "https://musica-incognita.github.io" + BASE
ERAS = ["medieval", "renaissance", "baroque", "classical", "romantic", "modern", "contemporary"]
WORK_LIMIT = 29  # œuvres par répertoire : un plafond, pas une cible (une dizaine), comme sur le site principal
COMPOSER_AIM, COMPOSER_LIMIT = 10, 12  # œuvres par compositeur ou compositrice sur tout le site : environ 10 (signalé au-delà), jamais plus de 12
LANGS = {"en": "English", "es": "Español", "fr": "Français"}  # en : langue par défaut
OG_IMAGE = (f"{SITE_URL}/assets/og.png", "Musica Incognita Classical")


class SeedError(Exception):
    """Donnée mal écrite : fichier, ligne, raison."""


def slug(s):
    s = unicodedata.normalize("NFKD", s.lower().replace("œ", "oe").replace("ß", "ss").replace("ø", "o").replace("ł", "l"))
    return re.sub(r"[^a-z0-9]+", "-", s.encode("ascii", "ignore").decode()).strip("-")


def approx(s):
    """Année « 1450 » ou « c1450 » (approximative) -> (1450, 0 ou 1)."""
    return int(s.lstrip("c")), int(s.startswith("c"))


YEAR = r"c?\d{3,4}"


def cells(line, n):
    """Cases d'une ligne « a | b | c », complétées par des vides jusqu'à n."""
    c = [x.strip() for x in line.split("|")]
    return c + [""] * (n - len(c))


def parse_composers(text, name="00_composers.txt"):
    out = {}
    for i, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        n, country, comp, born, died, alias = cells(line, 6)[:6]
        if not (re.fullmatch(r"[A-Z]{2}", country) and comp in ("", "f", "m", "nb") and re.fullmatch(YEAR, born) and (not died or re.fullmatch(YEAR, died))):
            raise SeedError(f"{name}:{i} : compositeur mal écrit : {line}")
        if n in out:
            raise SeedError(f"{name}:{i} : {n} est déjà défini")
        out[n] = {"id": slug(n), "name": n, "country": country, "comp": comp, "alias": alias}
        out[n]["born"], bca = approx(born)
        out[n]["died"], dca = approx(died) if died else (None, 0)
        out[n].update({k: 1 for k, v in (("bca", bca), ("dca", dca)) if v})  # dates approximatives
    return out


def parse_recording(line, where):
    who, label, year, opts = cells(line[1:], 4)[:4]
    # « Choir of King's College, Cambridge » : une virgule suivie d'un lieu connu fait partie du nom
    names = [x.strip() for x in re.sub(r", (Cambridge|Oxford)\b", r"‚ \1", who).split(",")]
    r = {"p": [x.replace("‚", ",") for x in names], "l": label, "y": int(year) if year.isdigit() else None}
    if not (all(names) and label and r["y"]):
        raise SeedError(f"{where} : enregistrement mal écrit (interprètes | label | année) : {line}")
    for o in filter(None, (x.strip() for x in opts.split(","))):
        if o == "period":
            r["period"] = 1
        elif o.startswith("version:"):
            r["v"] = o[8:].strip()
        else:
            raise SeedError(f"{where} : option inconnue « {o} »")
    return r


def parse_seeds(files, composers):
    """files : [(nom, texte)] -> familles, répertoires, œuvres, dans l'ordre des fichiers."""
    families, subs, works, fam, sub, work = [], [], [], None, None, None
    for name, text in files:
        for i, raw in enumerate(text.splitlines(), 1):
            line, where = raw.strip(), f"{name}:{i}"
            if line.startswith("# FAMILY "):
                n, fid = cells(line[9:], 2)[:2]
                fam, sub, work = {"id": fid or slug(n), "name": n, "subs": []}, None, None
                families.append(fam)
            elif line.startswith("## "):
                n, sid, era, desc = cells(line[3:], 4)[:4]
                if not fam or era not in ERAS or not sid or not desc:
                    raise SeedError(f"{where} : répertoire mal écrit (nom | identifiant | époque | description) : {line}")
                sub, work = {"id": sid, "name": n, "era": era, "desc": desc, "family": fam["id"], "works": []}, None
                subs.append(sub)
                fam["subs"].append(sid)
            elif not line or line.startswith("#"):
                continue
            elif line.startswith("- "):
                if not work:
                    raise SeedError(f"{where} : enregistrement sans œuvre")
                work["recs"].append(parse_recording(line, where))
            elif line.startswith("~ "):
                n, t = cells(line[2:], 2)[:2]
                if not work or not t:
                    raise SeedError(f"{where} : version mal écrite (nom (année) | texte) : {line}")
                work["versions"].append([n, t])
            else:
                c, title, cat, year, mins, start = cells(line, 6)[:6]
                if c not in composers:
                    raise SeedError(f"{where} : « {c} » absent de 00_composers.txt")
                if not (sub and title and re.fullmatch(YEAR, year) and mins.isdigit() and start in ("", "+")):
                    raise SeedError(f"{where} : œuvre mal écrite (compositeur | titre | catalogue | année | minutes | +) : {line}")
                work = {"composer": composers[c]["id"], "title": title, "cat": cat, "y": approx(year)[0], "min": int(mins), "start": int(start == "+"),
                        "sub": sub["id"], "recs": [], "versions": [], "key": f"{c} | {title}", "where": where}
                if approx(year)[1]:
                    work["ca"] = 1
                works.append(work)
    for w in works:
        if not w["recs"]:
            raise SeedError(f"{w['where']} : aucun enregistrement pour « {w['title']} »")
        known = [v.split(" (")[0] for v, _ in w["versions"]]
        for r in w["recs"]:
            if known and "v" in r and r["v"] not in known:
                raise SeedError(f"{w['where']} : version « {r['v']} » non décrite (lignes ~)")
    return families, subs, works


SHORT = {"Élisabeth Jacquet de La Guerre": "Jacquet de La Guerre",
         "Ruth Crawford Seeger": "Crawford Seeger",
         "Ralph Vaughan Williams": "Vaughan Williams",
         "Comtessa de Dia": "Comtessa de Dia",
         "Alfonso X": "Alfonso X",
         "Adam de la Halle": "Adam de la Halle",
         "Walther von der Vogelweide": "Walther von der Vogelweide",
         "Bernart de Ventadorn": "Bernart de Ventadorn",
         "Raimbaut de Vaqueiras": "Raimbaut de Vaqueiras",
         "Hildegard von Bingen": "Hildegard von Bingen",
         "Josquin des Prez": "Josquin",
         "Giovanni Antonio Pandolfi Mealli": "Pandolfi Mealli",
         "Maddalena Laura Lombardini Sirmen": "Lombardini Sirmen",
         "Vicente Martín y Soler": "Martín y Soler",
         "Monsieur de Sainte-Colombe": "Sainte-Colombe",
         "Manuel de Falla": "de Falla",
         "Nicolas de Grigny": "de Grigny",
         "Cipriano de Rore": "de Rore"}


def short_names(composers):
    """Nom court (tuiles, recherche d'écoute) : nom de famille, ou nom complet si deux compositeurs le partagent."""
    composers = list(composers)
    last = [SHORT.get(c["name"], c["name"].split()[-1]) for c in composers]
    for c, n in zip(composers, last):
        c["short"] = n if last.count(n) == 1 else c["name"]


def unique(items, what):
    seen = set()
    for x in items:
        if x["id"] in seen:
            raise SeedError(f"{what} : identifiant en double « {x['id']} »")
        seen.add(x["id"])


def load_i18n():
    data = {c: json.loads((ROOT / "data/i18n" / f"{c}.json").read_text("utf-8")) for c in LANGS if c != "fr"}
    data["fr"] = {"families": {}, "repertoires": {}, "works": {}, "versions": {}}
    return data, json.loads((ROOT / "data/i18n/same-titles.json").read_text("utf-8"))


def fill_titles(works, data):
    """Titres génériques traduits par règle ; une traduction écrite à la main l'emporte."""
    for c in data:
        if c != "fr":
            for w in works:
                if w["key"] not in data[c]["works"] and (t := titles.translate(w["title"], c)):
                    data[c]["works"][w["key"]] = t


def check_composers(works, composers):
    """Au plus COMPOSER_LIMIT œuvres par compositeur ou compositrice ; rend ceux qui dépassent la cible."""
    n = Counter(w["composer"] for w in works)
    if over := [f"{c['name']} ({n[c['id']]})" for c in composers.values() if n[c["id"]] > COMPOSER_LIMIT]:
        raise SeedError(f"plus de {COMPOSER_LIMIT} œuvres : " + ", ".join(over))
    return [f"{c['name']} ({n[c['id']]})" for c in composers.values() if n[c["id"]] > COMPOSER_AIM]


def missing_translations(families, subs, works, data, same):
    """Textes des données sans traduction, par langue : la construction échoue s'il en reste."""
    out = []
    for c, d in data.items():
        if c == "fr":
            continue
        out += [f"{c} : famille {f['id']}" for f in families if f["id"] not in d["families"]]
        out += [f"{c} : répertoire {s['id']}" for s in subs if len(d["repertoires"].get(s["id"], [])) != 2]
        out += [f"{c} : titre « {w['key']} »" for w in works if w["key"] not in d["works"] and w["title"] not in same]
        out += [f"{c} : version « {t} »" for w in works for _, t in w["versions"] if t not in d["versions"]]
    return out


def build_db():
    seeds = ROOT / "data/seeds"
    composers = parse_composers((seeds / "00_composers.txt").read_text("utf-8"))
    files = [(p.name, p.read_text("utf-8")) for p in sorted(seeds.glob("*.txt")) if p.name != "00_composers.txt"]
    families, subs, works = parse_seeds(files, composers)
    data, same = load_i18n()
    fill_titles(works, data)
    if miss := missing_translations(families, subs, works, data, same):
        raise SeedError("traductions manquantes (data/i18n/) :\n  " + "\n  ".join(miss))
    bysub = {s["id"]: s for s in subs}
    performers = {}
    for w in works:
        # adresse en anglais : compositeur puis titre anglais
        w["id"] = slug(w["composer"] + " " + data["en"]["works"].get(w["key"], w["title"]))
        bysub[w["sub"]]["works"].append(w["id"])
        for r in w["recs"]:
            for n in r["p"]:
                performers.setdefault(slug(n), {"id": slug(n), "name": n})
            r["p"] = [slug(n) for n in r["p"]]
    for s in subs:
        if not 0 < len(s["works"]) <= WORK_LIMIT:
            raise SeedError(f"{s['id']} : {len(s['works'])} œuvres (de 1 à {WORK_LIMIT})")
    if many := check_composers(works, composers):
        print(f"plus de {COMPOSER_AIM} œuvres : " + ", ".join(many))
    short_names(composers.values())
    used = {w["composer"] for w in works}
    if idle := [c["name"] for c in composers.values() if c["id"] not in used]:
        raise SeedError("compositeurs sans œuvre : " + ", ".join(idle))
    for items, what in ((families, "familles"), (subs, "répertoires"), (works, "œuvres"), (list(composers.values()), "compositeurs")):
        unique(items, what)
    i18n = {c: {"families": d["families"], "repertoires": d["repertoires"], "versions": d["versions"],
                "works": {w["id"]: d["works"][w["key"]] for w in works if w["key"] in d["works"]}} for c, d in data.items()}
    for w in works:
        del w["key"], w["where"]
    wiki = json.loads((ROOT / "data/wikipedia.json").read_text("utf-8"))  # scripts/wikipedia.py
    for c in composers.values():
        c["wiki"] = {k: v for k, v in wiki.get(c["id"], {}).items() if k != "item"}
    if bare := [c["name"] for c in composers.values() if not c["wiki"]]:
        print("sans article Wikipédia (scripts/wikipedia.py) : " + ", ".join(bare))
    db = {"families": families, "repertoires": subs, "works": works, "composers": sorted(composers.values(), key=lambda c: (c["born"], c["name"])),
          "performers": sorted(performers.values(), key=lambda p: slug(p["name"]))}
    return db, i18n


def pages(db, en):
    """(chemin, titre, description) de chaque page, en anglais, la langue par défaut (aperçu des liens partagés)."""
    comp = {c["id"]: c["name"] for c in db["composers"]}
    title = lambda w: en["works"].get(w["id"], w["title"])
    yield "", "", "Discover classical music by ensemble and period: the essential works and the recording to start with."
    for f in db["families"]:
        yield f"family/{f['id']}", en["families"][f["id"]], f"{en['families'][f['id']]}: repertoires, works and recommended recordings."
    for s in db["repertoires"]:
        yield f"repertoire/{s['id']}", *en["repertoires"][s["id"]]
    for w in db["works"]:
        yield f"work/{w['id']}", f"{title(w)}, {comp[w['composer']]}", f"{comp[w['composer']]}, {title(w)} ({w['y']}): recommended recordings."
    for kind, items, what in (("composer", db["composers"], "works and recommended recordings"), ("performer", db["performers"], "recommended recordings")):
        for x in items:
            yield f"{kind}/{x['id']}", x["name"], f"{x['name']}: {what}."
    yield "composers", "Composers", "Every composer in the database, from the oldest to the most recent."
    yield "about", "About", "What this site is, where its data comes from, licences."
    yield "map", "World map", "The composers of the database by country."
    yield "api", "API", "The site's data as JSON, read-only."


def js(v):
    """JSON placé dans un script : « < » échappé (jamais de </script> dans les données)."""
    return json.dumps(v, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def ui_texts(code, own):
    """Textes de l'interface : ceux du site principal (src/i18n/), complétés ou remplacés par ceux du site classique (classical/src/i18n/)."""
    main = json.loads((MAIN / "i18n" / f"{code}.json").read_text("utf-8"))
    return {**{k: v for k, v in main.items() if k != "_lang"}, **own}


def write_site(db, i18n, version):
    shutil.rmtree(SITE, ignore_errors=True)
    shutil.copytree(ROOT / "src/static", SITE)
    assets = SITE / "assets"
    (assets / "i18n").mkdir()
    # style commun, puis celui des pages, encore propre à ce site
    out = {"app.css": common.style(True) + (ROOT / "src/style.css").read_text("utf-8"), "app.js": (ROOT / "src/app.js").read_text("utf-8"), "db.js": f"window.MI_DB={js(db)};"}
    own = {c: json.loads((ROOT / "src/i18n" / f"{c}.json").read_text("utf-8")) for c in LANGS}
    ui = {c: ui_texts(c, own[c]) for c in LANGS}
    for c in LANGS:
        if diff := set(own["en"]) ^ set(own[c]):
            raise SeedError(f"src/i18n/{c}.json : clés en trop ou manquantes : {', '.join(sorted(diff))}")
        out[f"i18n/{c}.js"] = f"(window.MI_I18N??={{}}).{c}={js({'ui': ui[c], 'data': i18n[c]})};"
    ver = {}
    for name, text in out.items():
        (assets / name).write_text(text, "utf-8")
        ver[name] = f"{BASE}/assets/{name}?v={hashlib.sha256(text.encode()).hexdigest()[:10]}"
    boot = {"base": BASE, "version": version, "def": "en", "db": ver["db.js"], "app": ver["app.js"],
            "world": f"/assets/world.js?v={hashlib.sha1((MAIN / 'static/assets/world.js').read_bytes()).hexdigest()[:8]}",  # même adresse que le site principal : un seul téléchargement
            "langs": {c: {"name": n, "src": ver[f"i18n/{c}.js"]} for c, n in LANGS.items()}}
    tpl = common.template(True, ui["en"], "en", {c: ui[c]["locale"] for c in LANGS}, ver["app.css"], boot)
    n = 0
    for path, title, desc in pages(db, i18n["en"]):
        full = (title + " - " if title else "") + "Musica Incognita Classical"
        f = SITE / path / "index.html"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(common.fill_page(tpl, full, full, desc, f"{SITE_URL}/{path + '/' if path else ''}", OG_IMAGE), "utf-8")
        n += 1
    title = ui["en"]["page.not_found"]
    (SITE / "404.html").write_text(common.fill_404(tpl, f"{title} - Musica Incognita Classical", title, ui["en"]["page.not_found_explain"], OG_IMAGE), "utf-8")
    api.write(SITE / "api", db, i18n, SITE_URL)
    return n


def main():
    db, i18n = build_db()
    (ROOT / "data/db.json").write_text(json.dumps(db, ensure_ascii=False, indent=1), "utf-8")
    n = write_site(db, i18n, sys.argv[1] if len(sys.argv) > 1 else "dev")
    print(f"{len(db['families'])} formations, {len(db['repertoires'])} répertoires, {len(db['works'])} œuvres, "
          f"{sum(len(w['recs']) for w in db['works'])} enregistrements, {len(db['composers'])} compositeurs, {len(db['performers'])} interprètes")
    print(f"site classique -> _site/classical/ ({n} pages)")


if __name__ == "__main__":
    try:
        main()
    except SeedError as e:
        raise SystemExit(f"✗ {e}")
