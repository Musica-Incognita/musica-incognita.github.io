"""Data and pages of the classical site (_site/classical/), from the seeds (data/classical/seeds/) and the translations
(data/classical/i18n/). Called by build.py, which builds both sites with the same version number. Fast, without the network.
An error in the data stops the build with the file and the line."""
import json
import re
import unicodedata
from collections import Counter

import classical_titles
from common import DATA_LANG, ROOT, SITE_URL, french, parse_countries, ui_languages

DATA = ROOT / "data" / "classical"
URL = SITE_URL + "/classical"
NAME = "Musica Incognita Classical"
ERAS = ["medieval", "renaissance", "baroque", "classical", "romantic", "modern", "contemporary"]
WORK_LIMIT = 29  # works per repertoire: a ceiling, not a target (about ten), as on the main site
COMPOSER_AIM, COMPOSER_LIMIT = 10, 12  # works per composer over the whole site: about 10 (reported beyond that), never more than 12


class SeedError(Exception):
    """Badly written data: file, line, reason."""


def slug(s):
    s = unicodedata.normalize("NFKD", s.lower().replace("œ", "oe").replace("ß", "ss").replace("ø", "o").replace("ł", "l").replace("ı", "i"))
    return re.sub(r"[^a-z0-9]+", "-", s.encode("ascii", "ignore").decode()).strip("-")


def approx(s):
    """Year “1450” or “c1450” (approximate) -> (1450, 0 or 1)."""
    return int(s.lstrip("c")), int(s.startswith("c"))


YEAR = r"c?\d{3,4}"


def cells(line, n):
    """Cells of an “a | b | c” line, completed with empty ones up to n."""
    c = [x.strip() for x in line.split("|")]
    return c + [""] * (n - len(c))


def parse_composers(text, name="00_composers.txt"):
    out = {}
    for i, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        n, countries, comp, born, died, alias = cells(line, 6)[:6]

        def bad(why):
            raise SeedError(f"{name}:{i}: {n}: {why}")
        if not (countries and comp in ("", "f", "m", "nb") and re.fullmatch(YEAR, born) and (not died or re.fullmatch(YEAR, died))):
            raise SeedError(f"{name}:{i}: badly written composer: {line}")
        if n in out:
            raise SeedError(f"{name}:{i}: {n} is already defined")
        out[n] = {"id": slug(n), "name": n, "countries": parse_countries(countries, bad), "comp": comp, "alias": alias}
        out[n]["born"], bca = approx(born)
        out[n]["died"], dca = approx(died) if died else (None, 0)
        out[n].update({k: 1 for k, v in (("bca", bca), ("dca", dca)) if v})  # approximate dates
    return out


def parse_recording(line, where):
    who, label, year, opts = cells(line[1:], 4)[:4]
    # “Choir of King's College, Cambridge”: a comma followed by a known place is part of the name
    names = [x.strip() for x in re.sub(r", (Cambridge|Oxford)\b", r"‚ \1", who).split(",")]
    r = {"p": [x.replace("‚", ",") for x in names], "l": label, "y": int(year) if year.isdigit() else None}
    if not (all(names) and label and r["y"]):
        raise SeedError(f"{where}: badly written recording (performers | label | year): {line}")
    for o in filter(None, (x.strip() for x in opts.split(","))):
        if o == "period":
            r["period"] = 1
        elif o.startswith("version:"):
            r["v"] = o[8:].strip()
        else:
            raise SeedError(f"{where}: unknown option “{o}”")
    return r


def parse_seeds(files, composers):
    """files: [(name, text)] -> families, repertoires, works, in the order of the files."""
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
                    raise SeedError(f"{where}: badly written repertoire (name | id | era | description): {line}")
                sub, work = {"id": sid, "name": n, "era": era, "desc": desc, "family": fam["id"], "works": []}, None
                subs.append(sub)
                fam["subs"].append(sid)
            elif not line or line.startswith("#"):
                continue
            elif line.startswith("- "):
                if not work:
                    raise SeedError(f"{where}: recording without a work")
                work["recs"].append(parse_recording(line, where))
            elif line.startswith("~ "):
                n, t = cells(line[2:], 2)[:2]
                if not work or not t:
                    raise SeedError(f"{where}: badly written version (name (year) | text): {line}")
                work["versions"].append([n, t])
            else:
                c, title, cat, year, mins, start = cells(line, 6)[:6]
                if c not in composers:
                    raise SeedError(f"{where}: “{c}” missing from 00_composers.txt")
                if not (sub and title and re.fullmatch(YEAR, year) and mins.isdigit() and start in ("", "+")):
                    raise SeedError(f"{where}: badly written work (composer | title | catalogue | year | minutes | +): {line}")
                work = {"composer": composers[c]["id"], "title": title, "cat": cat, "y": approx(year)[0], "min": int(mins), "start": int(start == "+"),
                        "sub": sub["id"], "recs": [], "versions": [], "key": f"{c} | {title}", "where": where}
                if approx(year)[1]:
                    work["ca"] = 1
                works.append(work)
    for w in works:
        if not w["recs"]:
            raise SeedError(f"{w['where']}: no recording for “{w['title']}”")
        known = [v.split(" (")[0] for v, _ in w["versions"]]
        for r in w["recs"]:
            if known and "v" in r and r["v"] not in known:
                raise SeedError(f"{w['where']}: version “{r['v']}” not described (~ lines)")
    return families, subs, works


MOVEMENT_LIMIT = 4  # notable composers per movement of the timeline


def parse_movements(text, composers, name="movements.txt"):
    """Movements of the timeline (/classical/timeline/), in the order of the file: dates, description, notable composers."""
    out, seen = [], set()
    for i, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.startswith("# "):
            continue
        where = f"{name}:{i}"
        if line.startswith("## "):
            n, mid, era, years, desc = cells(line[3:], 5)[:5]
            m = re.fullmatch(r"(\d{3,4})-(\d{4})?", years)
            if not (n and mid and desc and era in ERAS and m) or (m[2] and int(m[1]) >= int(m[2])):
                raise SeedError(f"{where}: badly written movement (name | id | period | start-end | description): {line}")
            if out and ERAS.index(era) < ERAS.index(out[-1]["era"]):
                raise SeedError(f"{where}: movements go from the oldest period to the most recent")
            out.append({"id": mid, "name": n, "era": era, "from": int(m[1]), "to": int(m[2]) if m[2] else None, "desc": desc, "composers": [], "more": []})
            continue
        more = line.startswith("+ ")  # only on the page of the movement
        for c in cells(line.removeprefix("+ ").replace(",", "|"), 1):
            if c not in composers or c in seen or not out:
                raise SeedError(f"{where}: “{c}” " + ("already in a movement" if c in seen else "missing from 00_composers.txt, or before the first movement"))
            seen.add(c)
            x = composers[c]
            if (x["died"] or 9999) < out[-1]["from"] or x["born"] > (out[-1]["to"] or 9999):
                raise SeedError(f"{where}: {c} did not live during “{out[-1]['name']}”")
            out[-1]["more" if more else "composers"].append(x["id"])
    if empty := [m["name"] for m in out if not m["composers"]]:
        raise SeedError(f"{name}: movements without a composer: " + ", ".join(empty))
    if over := [m["name"] for m in out if len(m["composers"]) > MOVEMENT_LIMIT]:
        raise SeedError(f"{name}: more than {MOVEMENT_LIMIT} composers: " + ", ".join(over))
    unique(out, "movements")
    return out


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
    """Short name (tiles, listening search): surname, or full name if two composers share it."""
    composers = list(composers)
    last = [SHORT.get(c["name"], c["name"].split()[-1]) for c in composers]
    for c, n in zip(composers, last):
        c["short"] = n if last.count(n) == 1 else c["name"]


def initials(name):
    """First names as initials (pills of the timeline): “W.A. Mozart”, “L. van Beethoven”, “J.-B. Lully”. Names that cannot be cut stay whole."""
    if name == "Joseph Bologne de Saint-George":  # Bologne is a surname
        return "J. Bologne de Saint-George"
    short, words = SHORT.get(name, ""), name.split()
    if len(words) == 1 or short == name or short == words[0]:  # Kassia, Hildegard von Bingen, Josquin des Prez
        return name
    n = len(words) - max(1, len(short.split()))  # start of the surname, with its particles (van, de, da…)
    while n > 1 and words[n - 1][0].islower():
        n -= 1
    return "".join("-".join(f"{x[0]}." for x in w.split("-")) for w in words[:n]) + " " + " ".join(words[n:])


def unique(items, what):
    seen = set()
    for x in items:
        if x["id"] in seen:
            raise SeedError(f"{what}: duplicate id “{x['id']}”")
        seen.add(x["id"])


def load_i18n():
    data = {c: json.loads((DATA / "i18n" / f"{c}.json").read_text("utf-8")) for c in ui_languages() if c != DATA_LANG}
    data[DATA_LANG] = {"families": {}, "repertoires": {}, "movements": {}, "works": {}, "versions": {}}
    return data, json.loads((DATA / "i18n/same-titles.json").read_text("utf-8"))


def fill_titles(works, data):
    """Generic titles translated by rule; a translation written by hand wins."""
    for c in data:
        if c != DATA_LANG:
            for w in works:
                if w["key"] not in data[c]["works"] and (t := classical_titles.translate(w["title"], c)):
                    data[c]["works"][w["key"]] = t


def check_composers(works, composers):
    """At most COMPOSER_LIMIT works per composer; returns those beyond the target."""
    n = Counter(w["composer"] for w in works)
    if over := [f"{c['name']} ({n[c['id']]})" for c in composers.values() if n[c["id"]] > COMPOSER_LIMIT]:
        raise SeedError(f"more than {COMPOSER_LIMIT} works: " + ", ".join(over))
    return [f"{c['name']} ({n[c['id']]})" for c in composers.values() if n[c["id"]] > COMPOSER_AIM]


def missing_translations(families, subs, works, data, same, movements=()):
    """Texts of the data without a translation, by language: the build fails if any are left."""
    out = []
    for c, d in data.items():
        if c == DATA_LANG:
            continue
        out += [f"{c}: family {f['id']}" for f in families if f["id"] not in d["families"]]
        out += [f"{c}: repertoire {s['id']}" for s in subs if len(d["repertoires"].get(s["id"], [])) != 2]
        out += [f"{c}: movement {m['id']}" for m in movements if len(d["movements"].get(m["id"], [])) != 2]
        out += [f"{c}: title “{w['key']}”" for w in works if w["key"] not in d["works"] and w["title"] not in same]
        out += [f"{c}: version “{t}”" for w in works for _, t in w["versions"] if t not in d["versions"]]
    return out


def build_db():
    """(database, translations {language: names}); the database is also written to data/classical/db.json, read by the control scripts."""
    seeds = DATA / "seeds"
    composers = parse_composers((seeds / "00_composers.txt").read_text("utf-8"))
    files = [(p.name, p.read_text("utf-8")) for p in sorted(seeds.glob("*.txt")) if p.name != "00_composers.txt"]
    families, subs, works = parse_seeds(files, composers)
    movements = parse_movements((DATA / "movements.txt").read_text("utf-8"), composers)
    data, same = load_i18n()
    fill_titles(works, data)
    if miss := missing_translations(families, subs, works, data, same, movements):
        raise SeedError("missing translations (data/classical/i18n/):\n  " + "\n  ".join(miss))
    bysub = {s["id"]: s for s in subs}
    performers = {}
    for w in works:
        # address in English: composer then English title
        w["id"] = slug(w["composer"] + " " + data["en"]["works"].get(w["key"], w["title"]))
        bysub[w["sub"]]["works"].append(w["id"])
        for r in w["recs"]:
            for n in r["p"]:
                performers.setdefault(slug(n), {"id": slug(n), "name": n})
            r["p"] = [slug(n) for n in r["p"]]
    for s in subs:
        s["desc"] = french(s["desc"])
        if not 0 < len(s["works"]) <= WORK_LIMIT:
            raise SeedError(f"{s['id']}: {len(s['works'])} works (from 1 to {WORK_LIMIT})")
    if many := check_composers(works, composers):
        print(f"more than {COMPOSER_AIM} works: " + ", ".join(many))
    short_names(composers.values())
    on_timeline = {i for m in movements for i in m["composers"]}
    for c in composers.values():
        if c["id"] in on_timeline:
            c["ini"] = initials(c["name"])
    used = {w["composer"] for w in works}
    if idle := [c["name"] for c in composers.values() if c["id"] not in used]:
        raise SeedError("composers without a work: " + ", ".join(idle))
    for items, what in ((families, "families"), (subs, "repertoires"), (works, "works"), (list(composers.values()), "composers")):
        unique(items, what)
    i18n = {c: {"families": d["families"], "repertoires": d["repertoires"], "movements": d["movements"], "versions": d["versions"],
                "works": {w["id"]: d["works"][w["key"]] for w in works if w["key"] in d["works"]}} for c, d in data.items()}
    for w in works:
        del w["key"], w["where"]
    wiki = json.loads((DATA / "wikipedia.json").read_text("utf-8"))  # scripts/classical_wikipedia.py
    for c in composers.values():
        c["wiki"] = {k: v for k, v in wiki.get(c["id"], {}).items() if k != "item"}
    if bare := [c["name"] for c in composers.values() if not c["wiki"]]:
        print("without a Wikipedia article (scripts/classical_wikipedia.py): " + ", ".join(bare))
    db = {"families": families, "repertoires": subs, "works": works, "composers": sorted(composers.values(), key=lambda c: (c["born"], c["name"])),
          "performers": sorted(performers.values(), key=lambda p: slug(p["name"])), "movements": movements}
    (DATA / "db.json").write_text(json.dumps(db, ensure_ascii=False, indent=1), "utf-8")
    print(f"classical: {len(families)} ensembles, {len(subs)} repertoires, {len(works)} works, {sum(len(w['recs']) for w in works)} "
          f"recordings, {len(composers)} composers, {len(performers)} performers")
    return db, i18n


def pages(db, en):
    """One HTML page per address of the classical site, in English (en: translations of the data), like pages() in build.py."""
    img = f"{URL}/assets/og.png", NAME
    full = lambda title: f"{title} - {NAME}" if title else NAME
    return [{"route": "#/" + path, "title": full(title), "og": full(title), "desc": desc, "img": img} for path, title, desc in routes(db, en)]


def routes(db, en):
    """(path, title, description) of each page."""
    comp = {c["id"]: c["name"] for c in db["composers"]}
    title = lambda w: en["works"].get(w["id"], w["title"])
    yield "", "", "Discover classical music by ensemble and period: the essential works and the recording to start with."
    for f in db["families"]:
        yield f"family/{f['id']}", en["families"][f["id"]], f"{en['families'][f['id']]}: repertoires, works and recommended recordings."
    for s in db["repertoires"]:
        yield f"repertoire/{s['id']}", *en["repertoires"][s["id"]]
    for w in db["works"]:
        yield f"work/{w['id']}", f"{title(w)}, {comp[w['composer']]}", f"{comp[w['composer']]}, {title(w)} ({'c. ' if w.get('ca') else ''}{w['y']}): recommended recordings."
    for kind, items, what in (("composer", db["composers"], "works and recommended recordings"), ("performer", db["performers"], "recommended recordings")):
        for x in items:
            yield f"{kind}/{x['id']}", x["name"], f"{x['name']}: {what}."
    yield "composers", "Composers", "Every composer in the database, from the oldest to the most recent."
    yield "timeline", "Timeline", "The movements of classical music from the Middle Ages to today, and the women and men who made them."
    for m in db["movements"]:
        name, desc = en["movements"][m["id"]]
        yield f"movement/{m['id']}", name, f"{desc} Composers and recommended works, {m['from']}-{m['to'] or 'today'}."
    yield "about", "About", "What this site is, where its data comes from, licences."
    yield "map", "World map", "The composers of the database by country."
    yield "api", "API", "The site's data as JSON, read-only."
