#!/usr/bin/env python3
"""Builds both sites into _site/ (published by GitHub Actions): the main one, from the seeds and the enrichment caches
(data/db.json), then the classical one (classical.py).

Usage: python3 scripts/build.py (or python3 scripts/make.py site)"""
import datetime, shutil, statistics, subprocess
import json, re, sys, unicodedata
from collections import Counter, defaultdict

import api
import catalogue
import classical
import classical_api
import common
from common import DATA_LANG, DEFAULT_LANG, ROOT, SITE, SITE_URL, parse_countries, ui_languages

SEEDS = ROOT / "data" / "seeds"
CACHE = ROOT / "data" / "cache"
OVERRIDES = ROOT / "data" / "overrides.json"
REPORTS = ROOT / "data" / "reports"  # control reports (versioned, not published)
# agent of the network requests (charts.py, enrich.py, worldmap.py): a robot that introduces itself as one, never as
# a browser; a site that refuses it is left out, without any workaround
USER_AGENT = f"MusicaIncognita (personal, non-commercial music discovery site; {SITE_URL})"
I18N_KINDS = ("families", "subgenres", "countries", "charts")


def data_translations():
    """{code: {families|subgenres|countries|charts: {id: translation}}} for each data/i18n/<code>.json."""
    return {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in sorted((ROOT / "data" / "i18n").glob("*.json"))}
# Personal site, shared with friends: no indexing by search engines (the user's choice).
# The robots of the search engines are excluded by name; the others (link preview robots of messaging apps and networks, some of
# which respect robots.txt) stay allowed so that shared links keep their preview. Each page also
# carries <meta name="robots" content="noindex"> for the search engines that are not listed.
SEARCH_BOTS = ["Googlebot", "Googlebot-Image", "Bingbot", "Slurp", "DuckDuckBot", "Baiduspider", "YandexBot",
               "Applebot", "Qwantbot", "Qwantify", "Ecosia", "SeznamBot", "Naverbot", "Yeti", "Sogou", "Exabot",
               "MojeekBot", "PetalBot", "Amazonbot"]
ROBOTS = ("# Musica Incognita: personal site, not to be indexed by search engines.\n"
          "# Link preview robots (messaging apps, social networks) stay allowed.\n"
          + "".join(f"User-agent: {b}\n" for b in SEARCH_BOTS) + "Disallow: /\n\nUser-agent: *\nAllow: /\n")

COUNTRIES = {
 "MN":"Mongolie","MD":"Moldavie","US":"États-Unis","GB":"Royaume-Uni","FR":"France","DE":"Allemagne","JP":"Japon","CA":"Canada","BR":"Brésil",
 "JM":"Jamaïque","SE":"Suède","IT":"Italie","ZA":"Afrique du Sud","NL":"Pays-Bas","NG":"Nigeria","AR":"Argentine",
 "BE":"Belgique","NO":"Norvège","ML":"Mali","KR":"Corée du Sud","IN":"Inde","CU":"Cuba","CO":"Colombie","AU":"Australie",
 "PR":"Porto Rico","ES":"Espagne","CD":"RD Congo","TR":"Turquie","ET":"Éthiopie","DZ": "Algérie", "DO": "République dominicaine","SN":"Sénégal",
 "MX":"Mexique","GH":"Ghana","TT":"Trinité-et-Tobago","CL":"Chili","IE":"Irlande","IS":"Islande","HK":"Hong Kong",
 "FI":"Finlande","RU":"Russie","PK":"Pakistan","PE":"Pérou","NZ":"Nouvelle-Zélande","NE":"Niger","IL":"Israël",
 "DK":"Danemark","TW":"Taïwan","LB":"Liban","IR":"Iran","HT":"Haïti","EG":"Égypte","CH":"Suisse","AT":"Autriche",
 "VE":"Venezuela","UA":"Ukraine","SY":"Syrie","PL":"Pologne","PA":"Panama","MA":"Maroc","GN":"Guinée",
 "EH":"Sahara occidental","CN":"Chine","CI":"Côte d'Ivoire","ZM":"Zambie","UY":"Uruguay","TN":"Tunisie",
 "SZ":"Eswatini","SL":"Sierra Leone","SI":"Slovénie","GR":"Grèce","GM":"Gambie","EE":"Estonie","BY":"Biélorussie",
 "BB":"Barbade","AM":"Arménie","CZ":"Tchéquie","PT":"Portugal","HU":"Hongrie","MZ":"Mozambique","KE":"Kenya",
 "CM":"Cameroun","EC":"Équateur","KW":"Koweït","CV":"Cap-Vert","AO":"Angola","BJ":"Bénin","MG":"Madagascar","XW":"International","CR":"Costa Rica",
}
COUNTRIES.update({"AF": "Afghanistan", "AL": "Albanie", "AD": "Andorre", "AG": "Antigua-et-Barbuda", "AZ": "Azerbaïdjan", "BS": "Bahamas", "BH": "Bahreïn", "BD": "Bangladesh", "BZ": "Belize", "BT": "Bhoutan", "BO": "Bolivie", "BA": "Bosnie-Herzégovine", "BW": "Botswana", "BN": "Brunei", "BG": "Bulgarie", "BF": "Burkina Faso", "BI": "Burundi", "KH": "Cambodge", "CF": "Centrafrique", "TD": "Tchad", "KM": "Comores", "CG": "Congo", "HR": "Croatie", "CY": "Chypre", "DJ": "Djibouti", "DM": "Dominique", "SV": "Salvador", "GQ": "Guinée équatoriale", "ER": "Érythrée", "FJ": "Fidji", "GA": "Gabon", "GE": "Géorgie", "GD": "Grenade", "GT": "Guatemala", "GW": "Guinée-Bissau", "GY": "Guyana", "HN": "Honduras", "ID": "Indonésie", "IQ": "Irak", "JO": "Jordanie", "KZ": "Kazakhstan", "KI": "Kiribati", "KP": "Corée du Nord", "KG": "Kirghizistan", "LA": "Laos", "LV": "Lettonie", "LS": "Lesotho", "LR": "Liberia", "LY": "Libye", "LI": "Liechtenstein", "LT": "Lituanie", "LU": "Luxembourg", "MW": "Malawi", "MY": "Malaisie", "MV": "Maldives", "MT": "Malte", "MH": "Îles Marshall", "MR": "Mauritanie", "MU": "Maurice", "FM": "Micronésie", "MC": "Monaco", "ME": "Monténégro", "MM": "Birmanie", "NA": "Namibie", "NR": "Nauru", "NP": "Népal", "NI": "Nicaragua", "MK": "Macédoine du Nord", "OM": "Oman", "PW": "Palaos", "PG": "Papouasie-Nouvelle-Guinée", "PY": "Paraguay", "PH": "Philippines", "QA": "Qatar", "RO": "Roumanie", "RW": "Rwanda", "KN": "Saint-Christophe-et-Niévès", "LC": "Sainte-Lucie", "VC": "Saint-Vincent-et-les-Grenadines", "WS": "Samoa", "SM": "Saint-Marin", "ST": "Sao Tomé-et-Principe", "SA": "Arabie saoudite", "RS": "Serbie", "SC": "Seychelles", "SG": "Singapour", "SK": "Slovaquie", "SB": "Îles Salomon", "SO": "Somalie", "SS": "Soudan du Sud", "LK": "Sri Lanka", "SD": "Soudan", "SR": "Suriname", "TJ": "Tadjikistan", "TZ": "Tanzanie", "TH": "Thaïlande", "TL": "Timor oriental", "TG": "Togo", "TO": "Tonga", "TM": "Turkménistan", "TV": "Tuvalu", "UG": "Ouganda", "AE": "Émirats arabes unis", "UZ": "Ouzbékistan", "VU": "Vanuatu", "VN": "Viêt Nam", "YE": "Yémen", "ZW": "Zimbabwe", "PS": "Palestine", "VA": "Vatican", "XK": "Kosovo", "GL": "Groenland", "FO": "Îles Féroé", "NC": "Nouvelle-Calédonie"})  # other UN member countries, observers, Kosovo, Greenland, New Caledonia

ALBUM_RE = re.compile(r"^(.*\S)\s*\((\d{4})(?:,\s*([^)]+))?\)\s*$")
# accepted album types (no mention: studio album). Never a single: the EP, album or compilation that contains it
KINDS = {"compil":"compil","live":"live","ep":"EP","EP":"EP","bo":"BO","BO":"BO"}


# artist ids chosen by hand: name without a Latin letter or a digit (slug() only gets a fallback id
# from it, “a-<hexadecimal>”, reported at build time), or an address already published that must be kept (Jim O'Rourke, The La's)
ARTIST_IDS = {"!!!": "chk-chk-chk", "Jim O'Rourke": "jim-orourke", "The La's": "the-las"}


def slug(s):
    s0 = s
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "a-" + "".join(f"{ord(c):x}" for c in s0)


def norm(s):
    """Comparable form of a name or a title: Latin letters without accents, and digits. A name without a Latin letter
    (hangul, Chinese, “†”, “( )”) keeps its characters: otherwise they would all become “” and be taken for one another."""
    a = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    a = re.sub(r"[^a-z0-9]+", "", a.replace("&", "and"))
    return a or re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", s).lower()) or re.sub(r"\s+", "", s)


def parse_albums(txt, warn, who):
    out = []
    for part in [p.strip() for p in txt.split(";") if p.strip()]:
        m = ALBUM_RE.match(part)
        if not m:
            warn(f"unreadable album for {who}: {part!r}")
            out.append({"t": part, "y": None})
            continue
        a = {"t": m.group(1), "y": int(m.group(2))}
        if m.group(3):
            kind = m.group(3).strip()
            if kind not in KINDS:
                warn(f"album type refused for {who}: {part!r} (compil, live, EP or BO; a single is replaced by "
                     "the EP, album or compilation that contains it)")
            a["k"] = KINDS.get(kind, kind)
        if any(norm(x["t"]) == norm(a["t"]) for x in out):  # the title means the album everywhere (rankings, MusicBrainz, API)
            warn(f"duplicate title for {who}: {a['t']!r} (tell them apart in parentheses: “Weezer (Green Album)”)")
        out.append(a)
    return out


def parse_seeds(warn):
    families, subgenres, artists = [], [], {}
    pos = {}  # (subgenre, artist) -> rank of its line
    refs = []  # (subgenre, name, file, line, chosen album, rank of the line)
    fam = sub = None
    order = 0  # order in which the artists are defined (decides between related artists on a tie)
    seq = 0  # rank of each artist line: the order of a subgenre is that of its lines (definitions and “@”)
    for f in sorted(SEEDS.glob("*.txt")):
        sub = None  # each file opens its own subgenres (or resumes a family with “# FAMILY”)
        for ln, raw in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            line = raw.strip()
            if line.startswith(("# ORDER ", "# MOVE ")):
                warn(f"{f.name}:{ln} directive removed (2026-12): put the subgenre in its place in the file of its family")
                continue
            if not line or (line.startswith("#") and not line.startswith(("# FAMILY", "## "))):
                continue
            if line.startswith("# FAMILY"):
                # “# FAMILY Name | id” (00_families.txt: English id, address /family/<id>/);
                # afterwards “# FAMILY Name” is enough. Without an id, it is derived from the name.
                name, _, fid = (p.strip() for p in line[8:].partition("|"))
                fam = next((x for x in families if x["name"] == name), None)
                if not fam:
                    fam = {"id": fid or slug(name), "name": name, "subs": []}
                    families.append(fam)
                elif fid and fid != fam["id"]:
                    warn(f"{f.name}:{ln} family “{name}”: id “{fid}” differs from “{fam['id']}” (ignored)")
                sub = None  # an artist must follow a “## subgenre” of this family
                continue
            if line.startswith("## "):
                if fam is None:
                    warn(f"{f.name}:{ln} subgenre before any “# FAMILY”: line ignored")
                    continue
                # “## Name | id | period | description”; “## Name” reopens a subgenre of the family
                # (or creates one, id derived from the name: tests)
                parts = [p.strip() for p in line[3:].split("|")]
                name = parts[0]
                same = next((x for x in subgenres if x["name"] == name and x["family"] == fam["id"]), None)
                if same:  # subgenre already defined: it is completed
                    sub = same
                    continue
                if len(parts) == 1:
                    parts.append(slug(name))
                elif len(parts) != 4 or not parts[1]:
                    warn(f"{f.name}:{ln} subgenre “{name}”: expected “## Name | id | period | description”")
                    parts = [name, slug(name)] + parts[1:3]
                sid = parts[1]
                if sid != slug(sid) or any(s["id"] == sid for s in subgenres):
                    warn(f"{f.name}:{ln} subgenre “{name}”: id “{sid}” invalid or already taken")
                    sid = slug(fam["id"] + " " + sid)
                sub = {"id": sid, "name": name, "family": fam["id"],
                       "era": parts[2] if len(parts) > 2 else "",
                       "desc": parts[3] if len(parts) > 3 else "", "artists": []}
                subgenres.append(sub)
                fam["subs"].append(sid)
                continue
            if sub is None:
                warn(f"{f.name}:{ln} artist before any “## subgenre”: line ignored")
                continue
            seq += 1
            if line.startswith("@"):
                nm, _, pick = line[1:].partition(" : ")
                refs.append((sub, nm.strip(), f.name, ln, pick.strip(), seq))
                continue
            parts = [p.strip() for p in line.split("|")]
            name = parts[0]
            rest = "|".join(parts[3:]) if len(parts) > 3 else ""
            if len(parts) < 4 or not rest.strip():
                refs.append((sub, name, f.name, ln, "", seq))  # line with a name alone = reference
                continue
            sims = []
            if " > " in rest:
                head, tail = rest.rsplit(" > ", 1)
                if not re.search(r"\(\d{4}", tail):
                    rest = head
                    sims = [s.strip() for s in tail.split(",") if s.strip()]
            kind = None  # “[groupe]” or “[solo]” at the end of the line: type of the artist, wins over MusicBrainz (merge_mb)
            mk = re.search(r"\s*\[(groupe|solo)\]\s*$", rest)
            if mk:
                kind, rest = {"solo": "Person", "groupe": "Group"}[mk.group(1)], rest[:mk.start()]
            if parts[2].lower() not in ("", "f", "fx", "m", "nb"):
                warn(f"{f.name}:{ln} unknown composition “{parts[2]}” for “{name}” (expected: empty, f, fx, m or nb)")
            aid = ARTIST_IDS.get(name) or slug(name)
            if re.fullmatch(r"a-[0-9a-f]+", aid) and not re.search(r"[A-Za-z0-9]", name):
                warn(f"{f.name}:{ln} “{name}”: fallback id “{aid}”, choose one in ARTIST_IDS")
            if aid in artists:
                warn(f"{f.name}:{ln} duplicate “{name}” (already defined) -> treated as a reference")
                refs.append((sub, name, f.name, ln, "", seq))
                continue
            order += 1
            artists[aid] = {
                "id": aid, "name": name, "countries": parse_countries(parts[1], lambda m: warn(f"{f.name}:{ln} “{name}”: {m}")),
                "comp": parts[2].lower(), "albums": [] if rest.strip().startswith("*") else parse_albums(rest, warn, name),
                **({"type": {"solo": "Person", "groupe": "Group"}[rest.split()[1]]} if re.fullmatch(r"\*\s+(solo|groupe)", rest.strip()) else {}),
                **({"type": kind, "seedType": kind} if kind else {}),
                "subs": [sub["id"]], "seedSims": sims, "order": order,
            }
            sub["artists"].append(aid)
            pos[sub["id"], aid] = seq
    byname = {norm(a["name"]): a["id"] for a in artists.values()}
    for sub, name, fn, ln, pick, rank in refs:
        aid = byname.get(norm(name))
        if not aid:
            warn(f"{fn}:{ln} unknown reference “{name}”")
            continue
        if pick:
            idx = next((i for i, x in enumerate(artists[aid]["albums"]) if norm(x["t"]) == norm(pick)), None)
            if idx is None:
                warn(f"{fn}:{ln} album “{pick}” missing from the page of {name}")
            else:
                sub.setdefault("picks", {})[aid] = idx
        if sub["id"] not in artists[aid]["subs"]:
            artists[aid]["subs"].append(sub["id"])
            sub["artists"].append(aid)
            pos[sub["id"], aid] = rank
    # artists of a subgenre in editorial order: order of their lines in the subgenre's block
    for s in subgenres:
        s["artists"].sort(key=lambda aid: pos[s["id"], aid])
    # same artist spelt differently (“Big Brother & the Holding Company”, “The Magnetic Fields”): two pages
    spellings = defaultdict(list)
    for a in artists.values():
        spellings[norm(re.sub("[øØ]", "o", a["name"])).removeprefix("the")].append(a["name"])
    for names in spellings.values():
        if len(names) > 1:
            warn(f"artist defined under two spellings: {' / '.join(names)} (keep one line, the others as @… references)")
    return families, subgenres, artists, byname


def load_json(p, default):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


# rankings: one entry per list (id, full name, short label, address cited on the “About” page, expected
# size, weight if it is not 1, “sales” for a sales list, note), in the order of display. The parser of
# each list is in scripts/charts.py (main); a new ranking has its translation in data/i18n/<code>.json.
CHARTS = {c["id"]: c for c in load_json(ROOT / "data" / "chart-lists.json", [])}


def chart_weight(lid):
    """Weight of a ranking: 1 (all genres), 0.5 (genre or country: the user's choice, 2026-12-10)."""
    return CHARTS.get(lid, {}).get("weight", 1)


def publishers(lists=None):
    """Publishers of the critics' rankings (sales excluded), in the order of the lists (the full name starts with the publisher)."""
    return list(dict.fromkeys(c["name"].split(",")[0] for c in (lists or CHARTS).values() if not c.get("sales")))


def composition(comp, m, sure=True):
    """Composition shown: that of the seeds if it is given (f, fx, m, nb); otherwise “m” for a person whose gender is
    male on MusicBrainz, if the identification is certain (sure, computed by merge_mb()); otherwise empty = not verified (never
    “male by default”: a wrongly chosen namesake would give their gender). A band is male only if the seeds say so (m), after
    all its members have been checked."""
    if comp: return comp
    if sure and m.get("type") == "Person" and (m.get("gender") or "").lower() == "male": return "m"
    return ""


def wiki_item(a, items, warn):
    """Wikidata item of artist a among those of its MBID (enrich.py wiki): {"wiki": {language: title}, "sex", …}.
    Several items (a Wikidata mistake): the one whose year of birth or creation is that of the artist within
    two years, if it is the only one; otherwise none, and it is reported."""
    if len(items) > 1:
        y = a.get("begin")
        items = [e for e in items if y and e.get("year") and abs(e["year"] - y) <= 2]
        if len(items) != 1:
            warn(f"Wikidata: several items for the MBID of “{a['name']}”, none kept (“wiki” in overrides.json)")
            return None
    return items[0] if items else None


# sex or gender (P21) in Wikidata: male (including trans man), female (including trans woman); the other values (non-binary,
# genderqueer…) are only reported: “nb” requires a clear public statement, checked by hand
WD_MALE, WD_FEMALE = {"Q6581097", "Q2449503"}, {"Q6581072", "Q1052281"}


def wiki_composition(a, e, warn):
    """Composition of an unverified person from their Wikidata item e (identified with certainty): “m” or “f” if
    Wikidata says they are human and gives a single sex or gender, male or female; otherwise unchanged. A disagreement with a
    written composition is reported."""
    sex = set(e.get("sex") or [])
    if not e.get("human") or not sex or a.get("type") not in (None, "Person"):
        return a["comp"]
    k = "m" if sex <= WD_MALE else "f" if sex <= WD_FEMALE else None
    if k is None:  # reported only if the composition is empty: a written one has already been chosen by hand
        if not a["comp"]:
            warn(f"Wikidata: sex or gender “{', '.join(sorted(sex))}” for “{a['name']}” (non-binary? to be checked by hand)")
        return a["comp"]
    if a["comp"] in ("m", "f") and a["comp"] != k:
        warn(f"Wikidata says {'male' if k == 'm' else 'female'} for “{a['name']}” (marked {a['comp']})")
    return a["comp"] or k


def life_end(a, life, o, warn):
    """End year (death or split) of the artist, None if it is not known: “end” in overrides.json (o;
    null: none), otherwise that of MusicBrainz (life: data/cache/life.json, by MBID). End before the start: ignored.
    Studio album of a band released more than a year after its end: reported (namesake, or compilation not marked as one), unless “end”
    confirms the year. For a person, a posthumous album is common: nothing is reported."""
    if "end" in o:
        return o["end"]
    end = life.get(a.get("mbid"))
    if end is None:
        return None
    if end < a.get("begin", end):
        warn(f"end in {end} before the start in {a['begin']} for “{a['name']}” (ignored)")
        return None
    last = max((x["y"] for x in a["albums"] if x.get("y") and not x.get("k")), default=end)
    if a.get("type") != "Person" and last > end + 1:
        warn(f"“{a['name']}” ended in {end}, but an album is from {last} (to be checked: “end” in overrides.json)")
    return end


GROUP_TYPES = {"Group", "Orchestra", "Choir"}  # MusicBrainz types compatible with “[groupe]”


def merge_mb(a, m, disc, warn, checked=None, pinned=False):
    """Adds the MusicBrainz data to the artist (m: its entry in data/cache/musicbrainz.json, empty if it is not
    identified; disc: studio albums by MBID). The type written in the seeds (“[solo]”, “[groupe]”) wins over
    that of MusicBrainz, and a disagreement is reported (probable namesake: see “mbid” in overrides.json); the
    type of a “* solo” or “* groupe” line (added from a ranking) is only a fallback. A difference in year
    already examined (checked: data/year-checks.json, key “Artist|Title”, same seed and MB years) is no longer reported.
    Certain identification (to derive “m” from the MusicBrainz gender): id imposed (pinned: overrides.json), an
    album of the seeds found, or, when the discography was never queried, the same country in the seeds and on MusicBrainz.
    Discography queried without finding any album: possible namesake, composition left unverified."""
    seed = a.pop("seedType", None)
    if not m.get("mbid"):
        return False
    a["mbid"] = m["mbid"]
    first = min((x["y"] for x in a["albums"] if x.get("y")), default=9999)
    if m.get("begin") and m["begin"] <= first + 1: a["begin"] = m["begin"]  # chronological safeguard
    if m.get("type"):
        if seed and m["type"] != seed and not (seed == "Group" and m["type"] in GROUP_TYPES):
            warn(f"MB says {m['type']} for “{a['name']}”, marked {'[solo]' if seed == 'Person' else '[groupe]'} "
                 "in the seeds (kept)")
        else:
            a["type"] = m["type"]
    v = disc.get(m["mbid"])
    n = v.get("n") if isinstance(v, dict) else v if (isinstance(v, int) and v > 6) else None
    if n:  # 0 studio albums found: doubtful identification, discography treated as unknown
        a["disc"] = n
    # cross-check of the gender (persons only; MusicBrainz writes “male”, “female”, “non-binary”)
    person = a.get("type") == "Person" and m.get("type") == "Person"
    gender = (m.get("gender") or "").lower() if person else ""
    if gender == "female" and a["comp"] in ("", "m"):
        warn(f"MB says female for “{a['name']}” (marked {a['comp'] or 'not verified'})")
    if gender == "male" and a["comp"] in ("f", "nb"):
        warn(f"MB says male for “{a['name']}” (marked {a['comp']})")
    if gender == "non-binary" and a["comp"] != "nb":
        warn(f"MB says non-binary for “{a['name']}” (marked {a['comp'] or 'not verified'}): "
             "nb only on a clear public statement")
    for alb in a["albums"]:
        hit = (m.get("albums") or {}).get(alb["t"])
        if hit:
            alb["v"] = 1
            seen = (checked or {}).get(f"{a['name']}|{alb['t']}") or {}
            if hit.get("y") and alb.get("y") and abs(hit["y"] - alb["y"]) >= 1 and not alb.get("k") \
                    and (seen.get("seed"), seen.get("mb")) != (alb["y"], hit["y"]):
                warn(f"different year for {a['name']} – {alb['t']}: seed {alb['y']} / MB {hit['y']}")
            if hit.get("id"): alb["mb"] = hit["id"]
    sure = pinned or any(alb.get("v") for alb in a["albums"]) or (not m.get("queried") and m.get("country") in a["countries"])
    a["comp"] = composition(a["comp"], m if person else dict(m, type=a.get("type")), sure)
    return sure


def seed_links(a, byname, warn):
    """Ids of the related artists written after “>” in the seeds (a["seedSims"]: pieces separated by commas).
    A name that contains a comma (“Emerson, Lake & Palmer”) is joined again: the longest run of pieces that
    forms a known name wins. An unknown name is reported."""
    p, i, out = a["seedSims"], 0, []
    while i < len(p):
        j = next((j for j in range(len(p), i, -1) if norm(", ".join(p[i:j])) in byname), None)
        if j:
            out.append(byname[norm(", ".join(p[i:j]))])
            i = j
        else:
            warn(f"unknown related artist “{p[i]}” for {a['name']}")
            i += 1
    return out


def version_from_describe(s):
    """“v1.3.0-4-gb968bbf” (git describe --tags --long) -> “1.3.4”: major and minor of the last tag, patch =
    number of commits since that tag."""
    m = re.fullmatch(r"v(\d+)\.(\d+)(?:\.\d+)?-(\d+)-g[0-9a-f]+", s)
    return m and f"{m[1]}.{m[2]}.{m[3]}"


def site_version():
    """Version number of the site (x.y.z), shown in the “Settings” menu, and hash of the
    commit. x.y: last git tag vX.Y.0 (one tag per milestone: v1.0.0 = move to GitHub Pages); z: commits since that
    tag. Computed at each build: only a new milestone needs a tag (git tag -a vX.Y.0, then git push --tags)."""
    try:
        run = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
        return (version_from_describe(run("describe", "--tags", "--long", "--match", "v[0-9]*")),
                run("rev-parse", "--short=7", "HEAD"))
    except (OSError, subprocess.CalledProcessError):
        return None, None


def data_date():
    """Date of the last change to the data (seeds, caches, corrections, translations): date of the last commit that touches
    them, or today if they have uncommitted changes. Published in the API (`updated`)."""
    paths = ["data/seeds", "data/cache", "data/i18n", "data/chart-years.json", "data/year-checks.json",
             "data/overrides.json", "data/chart-fixes.json", "data/chart-lists.json"]
    try:
        run = lambda *a: subprocess.run(["git", *a, "--", *paths], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
        if not run("status", "--porcelain"):
            return run("log", "-1", "--format=%cs") or None
    except (OSError, subprocess.CalledProcessError):
        pass
    return datetime.date.today().isoformat()



def title_contains(x, y):
    """One normalised title contains the other, beyond a mere numbering (“ledzeppelinii” / “ledzeppeliniii”)."""
    short, long_ = sorted((x, y), key=len)
    if len(short) < 6 or short not in long_:
        return False
    rest = long_.replace(short, "", 1)
    return not re.fullmatch(r"[ivx0-9]+", rest)


# corrections to the credits of the rankings (data/chart-fixes.json: artist aliases, attributed albums, compilations)
_FIX = load_json(ROOT / "data" / "chart-fixes.json", {})
CHART_ARTIST_ALIASES = _FIX.get("artist_aliases", {})
ALBUM_ARTIST = _FIX.get("album_artist", {})
ALBUM_TITLES = _FIX.get("album_titles", {})
NOT_AN_ARTIST = set(_FIX.get("not_an_artist", []))


def chart_artist_resolver(artists):
    """Name credited in a ranking -> artist id in the database (or None)."""
    from difflib import SequenceMatcher
    names = {}
    for a in artists.values():
        n = norm(a["name"])
        names.setdefault(n, a["id"]); names.setdefault(n.removeprefix("the"), a["id"])
    keys = list(names)

    def resolve(name):
        cands = [CHART_ARTIST_ALIASES.get(name, name), name]
        base = cands[0]
        cands.append(re.sub(r"\s+(?:&|and|with)\s+(?:the\s+|his\s+|her\s+)?[\w’'. ]+$", "", base, flags=re.I))  # “X & the Y”
        cands.append(re.sub(r"\s+(?:trio|quartet|quintet|sextet|band|orchestra)$", "", base, flags=re.I))
        cands += [p.strip() for p in re.split(r"\s*/\s*|,\s+", base)[:1]]  # collaborations: first one credited
        for c in cands:
            n = norm(c)
            for k in (n, n.removeprefix("the")):
                if k in names:
                    return names[k]
        n = norm(base).removeprefix("the")
        if len(n) >= 5:
            for k in keys:
                if k[:3] == n[:3] and abs(len(k) - len(n)) <= 2 and SequenceMatcher(None, k, n).ratio() >= 0.9:  # Roy ≠ Joy Orbison
                    return names[k]
        return None
    return resolve


def major_entries(entries, artists, resolve, find):
    """Entries kept: all of them, except for a long national list (“keep_top”, “keep_albums” and “country” in
    data/chart-lists.json), where only the artists ranked “keep_top” or better, or cited for “keep_albums” albums,
    must have a page. The other entries count only if the artist already has theirs, in the country or countries of the list, or
    the album (name credited differently: “Benyamin S.”): otherwise a namesake would get their albums (Gigi, from Indonesia or Ethiopia)."""
    def local(e):
        aid = resolve(e["artist"])
        where_from = CHARTS[e["list"]]["country"]
        return aid if aid and set(artists[aid]["countries"]) & set([where_from] if isinstance(where_from, str) else where_from) else None
    ranks = defaultdict(list)
    for e in entries:
        if CHARTS.get(e["list"], {}).get("keep_top"):
            ranks[e["list"], local(e) or norm(e["artist"])].append(e["pos"])

    def keep(e):
        c = CHARTS.get(e["list"], {})
        if not c.get("keep_top") or local(e) or find(e["artist"], e["album"]):
            return True
        r = ranks[e["list"], norm(e["artist"])]
        return min(r) <= c["keep_top"] or len(r) >= c["keep_albums"]
    return [e for e in entries if keep(e)]


SUB_LIMIT = 26  # 25 artists at most per subgenre (rule since 4.3.6, 29 since 3.4.0; checked by check.py): a ceiling, the right size is 10 to 15


LINEAGE = ROOT / "data" / "lineage.txt"


def read_lineage(text, subgenres, families, warn=print):
    """Genealogy of the subgenres, and of the families (/graph/): {id: [parents, the main one first]}, lines “child < parent, parent”.
    An unknown or repeated id, a link between a family and a subgenre or a loop stops the build; a missing line is reported.
    “classical”, among the parents: classical music, on the other site (no line of its own).
    “*id”: traditional music (see read_traditions()); a family with such subgenres has a second box, “family:trad”."""
    ids, fams, out = {s["id"] for s in subgenres}, {f["id"] for f in families}, {}
    if ids & fams:  # /graph/<id>/ serves both
        sys.exit(f"✗ same id for a family and a subgenre: {', '.join(sorted(ids & fams))}")
    fams |= {f + ":trad" for f in read_traditions(text, subgenres)}
    for ln, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        child, sep, rest = line.partition("<")
        marked, child, parents = child.strip().startswith("*"), child.strip().removeprefix("*"), [x.strip() for x in rest.split(",") if x.strip()]
        bad = [x for x in [child, *parents] if x not in (fams if child in fams else ids) and not (x == "classical" and x != child)]
        if not sep or bad or child in out or len(set(parents)) < len(parents):
            sys.exit(f"✗ lineage.txt:{ln} unknown or repeated id, or missing “<”: {line}")
        if marked and child in fams:
            sys.exit(f"✗ lineage.txt:{ln} “*” is for subgenres, not families: {line}")
        out[child] = parents
    done = set()
    def climb(x, path):
        if x in path:
            sys.exit(f"✗ lineage.txt: loop {' < '.join([*path[path.index(x):], x])}")
        if x not in done:
            for p in out.get(x, []):
                climb(p, [*path, x])
            done.add(x)
    for x in out:
        climb(x, [])
    for x in [*families, *subgenres]:
        if x["id"] not in out: warn(f"missing from data/lineage.txt: {x['id']}")
    for x in sorted(fams - set(out)):
        if x.endswith(":trad"): warn(f"missing from data/lineage.txt: {x}")
    return out


def read_traditions(text, subgenres):
    """Traditional subgenres of data/lineage.txt (“*id < …”), by family: {family: {ids}}."""
    marked, out = set(re.findall(r"(?m)^\s*\*([\w-]+)\s*<", text)), {}
    for s in subgenres:
        if s["id"] in marked:
            out.setdefault(s["family"], set()).add(s["id"])
    return out


def crowded(subgenres):
    """Subgenres that are too big (SUB_LIMIT artists or more): to be reduced to the major artists, or split."""
    return [f"{s['name']} ({len(s['artists'])})" for s in subgenres if len(s["artists"]) >= SUB_LIMIT]


SUB_MIN = 5  # at least 5 artists per subgenre (rule since 4.0.0, checked by check.py)


def sparse(subgenres):
    """Subgenres that are too small (fewer than SUB_MIN artists): find artists for them, or merge them with a neighbour."""
    return [f"{s['name']} ({len(s['artists'])})" for s in subgenres if len(s["artists"]) < SUB_MIN]


FAM_LIMIT = 49  # 48 subgenres at most per family (rule since 4.3.8, 49 since 3.5.0; checked by check.py)


def crowded_families(families):
    """Families that are too big (FAM_LIMIT subgenres or more): move subgenres to a neighbouring family, or split it."""
    return [f"{f['name']} ({len(f['subs'])})" for f in families if len(f["subs"]) >= FAM_LIMIT]


FAM_MIN = 10  # at least 10 subgenres per family (rule since 4.3.8, checked by check.py)
FAM_MIN_ARTISTS = 100  # at least 100 artists per family, each counted once (same rule)


def sparse_families(families, subgenres):
    """Families that are too small (fewer than FAM_MIN subgenres or FAM_MIN_ARTISTS artists): fill them out, or merge them."""
    artists = {}
    for s in subgenres:
        artists.setdefault(s["family"], set()).update(s["artists"])
    sizes = [(f["name"], len(f["subs"]), len(artists.get(f["id"], ()))) for f in families]
    return [f"{name} ({subs}, {arts})" for name, subs, arts in sizes if subs < FAM_MIN or arts < FAM_MIN_ARTISTS]


MAX_ALBUMS = 5  # albums shown per artist at most (case of the artists with several ranked albums)
AGG_MAX = 1000  # size of the aggregate ranking: 1,000 albums at most, cut at the last complete hundred


def albums_for(disc):
    """Albums shown for an artist without several ranked albums, depending on the size of the discography (studio
    albums according to MusicBrainz): 3 or fewer -> 1, 4 to 6 -> 2, more -> 3. Unknown discography: 3."""
    if disc is None:
        return 3
    return 1 if disc <= 3 else 2 if disc <= 6 else 3


def single_warnings(artists, mb, warn):
    """Reports the titles of the seeds that MusicBrainz files as singles (enrich.py export, “single” field). A ranked
    album is not reported: the critics' lists only rank albums (“Life Is...Too Short”, which
    MusicBrainz writes “Too $hort”)."""
    for a in artists.values():
        known = (mb.get(a["id"]) or {}).get("albums") or {}
        for alb in a["albums"]:
            if known.get(alb["t"], {}).get("single") and not alb.get("c"):
                warn(f"single according to MusicBrainz for {a['name']}: {alb['t']!r} (use the EP, album or compilation "
                     "that contains it, or specify EP)")


def trim_albums(artists, subgenres, charts, limit, keep_also={}, warn=print):
    """Keeps at most `limit` albums per artist: the best ranked first (rank in the aggregate ranking, then best
    weighted position in a critics' ranking, then sales ranking), the unranked albums next.
    The original order of display is kept; the “starting point” albums of the subgenres are indexed again.
    The albums of the aggregate ranking are always kept, even beyond `limit` (9 at most, Bob Dylan): the ranking
    page filters its albums from the artist's page, and each row of the ranking leads to a page that cites it.
    keep_also: {artist: titles} always kept, on top of the others (“albums_kept” in overrides.json)."""
    agg = {(g["a"], g["t"]): g["r"] for g in charts["albums"]}
    for a in artists.values():
        ranked = [i for i, x in enumerate(a["albums"]) if x.get("c")]
        if len(ranked) >= 2:  # several ranked albums: up to `limit`, and only the ranked ones if there are 3 or more
            n = limit if len(ranked) < 3 else min(limit, len(ranked))
        else:  # otherwise, depending on the size of the discography (a ranked album, if any, goes first)
            n = albums_for(a.get("disc"))
        n = max(n, sum((a["id"], x["t"]) in agg for x in a["albums"]))
        forced = keep_also.get(a["id"], [])
        for t in set(forced) - {x["t"] for x in a["albums"]}:
            warn(f"unknown album to keep for {a['name']}: {t!r} (“albums_kept” in overrides.json)")
        n += sum(x["t"] in forced and not x.get("c") for x in a["albums"])
        if len(a["albums"]) <= n:
            continue

        def score(ix):
            i, x = ix
            if x["t"] in forced:
                return (-1, 0, i)
            if (a["id"], x["t"]) in agg:
                return (0, agg[(a["id"], x["t"])], i)
            crit = [int(c.rsplit("#", 1)[1]) / chart_weight(c.rsplit(" #", 1)[0])
                    for c in x.get("c", []) if chart_weight(c.rsplit(" #", 1)[0])]
            if crit:
                return (1, min(crit), i)
            if x.get("c"):
                return (2, min(int(c.rsplit("#", 1)[1]) for c in x["c"]), i)
            return (3, 0, i)
        keep = sorted(i for i, _ in sorted(enumerate(a["albums"]), key=score)[:n])
        old = a["albums"]
        a["albums"] = [old[i] for i in keep]
        for sub in subgenres:
            p = sub.get("picks", {}).get(a["id"])
            if p is not None:
                if p in keep:
                    sub["picks"][a["id"]] = keep.index(p)
                else:
                    del sub["picks"][a["id"]]


def chart_album_finder(artists):
    """Direct match of a ranking entry with an album of the seeds -> key “artist|album” (normalised) or
    None: same artist (alias, “The” article) and same title, or one title contained in the other (except a self-titled album);
    compound artists (“Simon & Garfunkel”) as a last resort. aggregate_charts() completes it with its own rules."""
    index = {}
    for a in artists.values():
        for x in a["albums"]:
            index.setdefault(norm(a["name"]), {})[norm(x["t"])] = norm(a["name"]) + "|" + norm(x["t"])
    alias = {norm(a["name"]).removeprefix("the"): norm(a["name"]) for a in artists.values()}

    def find(art, alb):
        art = CHART_ARTIST_ALIASES.get(art, art)
        na = norm(art)
        for cand in (na, na.removeprefix("the"), alias.get(na.removeprefix("the"), "")):
            if cand in index:
                albs = index[cand]
                nb = norm(alb)
                if nb in albs:
                    return albs[nb]
                for k, v in albs.items():
                    # one title included in the other, except a self-titled album (“Led Zeppelin” ≠ “Led Zeppelin IV”)
                    if title_contains(nb, k) and not {nb, k} & {na, "the" + na.removeprefix("the"), cand}:
                        return v
        # compound artists (“Simon & Garfunkel”, “Eric B. & Rakim”) or credits with “and”
        for k, albs in index.items():
            if len(k) > 5 and (k in na or na in k):
                nb = norm(alb)
                if nb in albs:
                    return albs[nb]
        return None
    return find


def aggregate_charts(artists):
    """Aggregate ranking: each position is worth as many points as its rank (1st = 1 point); a place in the
    top 3 of a ranking counts three times in the average, in the top 10 twice; albums are ranked by ascending average, then by descending number of rankings, then by comparing the sorted positions
    (the best first); on a perfect tie, equal (shared rank, the next one skips: 1, 2, 2, 4).
    The albums with a total weight of at least 2 come first; the others follow, by descending weight then by
    average. The ranking has AGG_MAX albums at most, cut at the last complete hundred (fewer than 100: all)."""
    find, resolve = chart_album_finder(artists), chart_artist_resolver(artists)
    plain = lambda t: t.replace("’", "'")  # straight apostrophe, as in the seeds
    entries = [dict(e, artist=plain(e["artist"]), album=ALBUM_TITLES.get(plain(e["album"]), plain(e["album"])))
               for e in load_json(CACHE / "charts.json", [])]  # entries from scripts/charts.py: list, rank, artist, album, year
    sizes = Counter(e["list"] for e in entries)
    entries = major_entries(entries, artists, resolve, find)
    entries = [dict(e, key=find(e["artist"], e["album"]), an=norm(CHART_ARTIST_ALIASES.get(e["artist"], e["artist"])).removeprefix("the"))
               for e in entries]
    bykey = defaultdict(list)
    for a in artists.values():
        for i, alb in enumerate(a["albums"]):
            bykey[norm(a["name"]) + "|" + norm(alb["t"])].append((a, i))

    def closest(items, y, year=lambda x: x.get("y")):  # several possible albums (titles that differ only by
        # a parenthesis: “Weezer (Blue Album)”, “Weezer (Green Album)”): the closest to the year of the ranking
        return min(items, key=lambda x: abs(year(x) - y) if year(x) and y else 0)
    # grouping: same artist (aliases resolved) and same title, or one title contained in the other
    # (“The Beatles” / “The Beatles (The White Album)”), parentheses ignored
    TITLE_ALIASES = {"whitealbum": "thebeatles", "thewhitealbum": "thebeatles", "blond": "blonde",
                     "threefeethighandrising": "3feethighandrising"}

    def uncensor(t):  # “F*****g”, “F**k”, “Sh*t”: words censored by some lists
        t = re.sub(r"(?i)\bf[*•]+(?:in)?g\b|\bf[*•]+ing\b", "fucking", t)
        return re.sub(r"(?i)\bf[*•]+k\b", "fuck", re.sub(r"(?i)\bsh?[*•]+t\b", "shit", t))

    def tn(t):
        t = uncensor(t)
        n = norm(re.sub(r"\s*[\(\[].*?[\)\]]", "", t)) or norm(t)
        return TITLE_ALIASES.get(n, n)
    from difflib import SequenceMatcher

    def canon_t(t):  # comparable form: common variants neutralised
        t = norm(uncensor(t))
        for a, b in (("volume", "vol"), ("street", "st"), ("and", ""), ("three", "3"), ("fking", "fucking"), ("fcking", "fucking")):
            t = t.replace(a, b)
        return TITLE_ALIASES.get(t, t)

    def nums(t):  # final numbering (II, III, 2…): two albums with different numbers never merge
        m = re.search(r"(?:^|\s)((?:[ivx]+|\d+))\W*$", re.sub(r"\s*[\(\[].*?[\)\]]", "", t.lower()))
        return m.group(1) if m else ""

    def same_title(e, g):
        t1, t2 = tn(e["album"]), canon_t(e["album"])
        if nums(e["album"]) != g["num"]:
            return False
        for y in g["tn"]:
            for x in (t1, t2):
                if x == y or (title_contains(x, y) and an_of(e) not in (x, y) and "the" + an_of(e) not in (x, y)):
                    return True
                if min(len(x), len(y)) >= 6 and SequenceMatcher(None, x, y).ratio() >= 0.9:
                    return True
        return False

    rcache = {}

    def aid_of(e):
        if e["artist"] not in rcache:
            rcache[e["artist"]] = resolve(e["artist"])
        return rcache[e["artist"]]

    def an_of(e):
        if e["key"]:
            return e["key"].split("|")[0].removeprefix("the")
        aid = aid_of(e)
        return norm(artists[aid]["name"]).removeprefix("the") if aid else (e.get("an") or norm(e["artist"]))

    groups, buckets = {}, defaultdict(list)
    for e in entries:
        if e["artist"] in ALBUM_ARTIST:  # compilation that can be attributed to an artist (producer)
            e = dict(e, artist=ALBUM_ARTIST[e["artist"]].get(e["album"], e["artist"]))
        # artist and album swapped by the source: NME only (elsewhere, a title can be another artist's name)
        if e["list"] == "nme-500" and not e["key"] and not aid_of(e) and resolve(e["album"]):
            e = dict(e, artist=e["album"], album=e["artist"])
        if re.fullmatch(r"[IVX]+", e["album"].strip()):  # title reduced to a number (“IV”): prefixed with the artist
            e = dict(e, album=e["artist"] + " " + e["album"].strip())
        an = an_of(e)
        g = None
        # candidate artists: same name, or a very close one (typing mistakes) among those with the same initial
        for c in buckets[an[:2]]:
            if not (c["an"] == an or (min(len(an), len(c["an"])) >= 5 and SequenceMatcher(None, an, c["an"]).ratio() >= 0.85)):
                continue
            if (e["key"] and c.get("key") == e["key"]) or same_title(e, c):
                if not any(r[0] == e["list"] for r in c["ranks"]):  # never two entries from the same list
                    g = c; break
        if g is None:
            g = {"t": e["album"], "ar": CHART_ARTIST_ALIASES.get(e["artist"], e["artist"]), "ranks": [], "tn": set(), "an": an,
                 "num": nums(e["album"]), "aid": aid_of(e), "ys": []}
            buckets[an[:2]].append(g); groups[id(g)] = g
        g["tn"] |= {tn(e["album"]), canon_t(e["album"])}
        g["ranks"].append([e["list"], e["pos"]])
        if e.get("y"):
            g["ys"].append(e["y"])
        if e["key"] in bykey:
            # on a tie, the last line of the seeds (two artists with the same normalised name)
            a, i = closest(bykey[e["key"]][::-1], e.get("y"), lambda ai: ai[0]["albums"][ai[1]].get("y"))
            g.update(key=e["key"], t=a["albums"][i]["t"], ar=a["name"], a=a["id"], y=a["albums"][i].get("y"))
    # each ranked album appears on its artist's page (added if it is not there yet);
    # the badges come from the grouping (all lists, including titles spelt differently)
    added, absent = defaultdict(list), defaultdict(list)
    for a in artists.values():
        for x in a["albums"]:
            x.pop("c", None)

    def tag(alb, tags):
        alb["c"] = sorted(set(alb.get("c", [])) | set(tags), key=lambda t: (int(t.rsplit("#", 1)[1]), t))
    for g in groups.values():
        g["ranks"].sort(key=lambda r: r[1])
        tags = [f"{l} #{p}" for l, p in g["ranks"]]
        y = min(g["ys"]) if g["ys"] else None
        if g.get("a"):
            alb = next(x for x in artists[g["a"]]["albums"] if x["t"] == g["t"])
            tag(alb, tags)
            continue
        aid = g.get("aid")
        if not aid:
            if norm(g["ar"]) not in NOT_AN_ARTIST:
                absent[g["ar"]].append((g["t"], y))
            continue
        a = artists[aid]
        hits = [x for x in a["albums"] if same_title({"album": x["t"], "key": None, "artist": a["name"]}, g)]
        hit = closest(hits, y) if hits else None
        if hit:
            tag(hit, tags)
            g.update(t=hit["t"], y=hit.get("y"))
        else:
            # unknown year: field missing, as for the albums of the seeds (the compact database leaves it out too)
            added[aid].append((g["ranks"][0][1], {"t": g["t"], **({"y": y} if y else {}), "c": tags, "ch": 1}))
            g["y"] = y
        g.update(a=aid, ar=a["name"])
    for aid, lst in added.items():
        artists[aid]["albums"] += [x for _, x in sorted(lst, key=lambda t: t[0])]
    years = load_json(ROOT / "data" / "chart-years.json", {})  # years missing from the sources
    for a in artists.values():
        for x in a["albums"]:
            if not x.get("y") and years.get(a["name"] + "|" + x["t"]):
                x["y"] = years[a["name"] + "|" + x["t"]]
    for g in groups.values():
        if g.get("a") and not g.get("y"):
            g["y"] = next((x.get("y") for x in artists[g["a"]]["albums"] if x["t"] == g["t"]), None)
    (REPORTS / "charts-missing-artists.tsv").write_text(
        "".join(f"{n}\t" + " ; ".join(f"{t} ({y})" for t, y in v) + "\n" for n, v in sorted(absent.items())), encoding="utf-8")

    # weighting: a ranking of all genres is worth 1, a ranking devoted to one genre 0.5.
    # A position counts double there (10th in the metal ranking = 20 points) and the presence counts only for half:
    # a total weight of at least 2 (two general rankings, or one general and two genre ones…) puts the album
    # in the head of the ranking; the albums with less weight follow (descending weight, then average).
    # only albums attached to an artist: each one is on its artist's page (a compilation by various artists has none)
    out = []
    for g in (g for g in groups.values() if g.get("a")):
        crit = [(l, p) for l, p in g["ranks"] if chart_weight(l)]  # weight 0: list left out of the calculation (the sales list counts as a normal ranking)
        pts = sorted(p / chart_weight(l) for l, p in crit) or [0]
        w = sum(chart_weight(l) for l, _ in crit)
        # a place in the top 3 of a ranking counts three times in the average, in the top 10 twice
        def mult(p):
            return 3 if p <= 3 else 2 if p <= 10 else 1
        num = sum(mult(p) * p / chart_weight(l) for l, p in crit)
        den = sum(mult(p) for _, p in crit) or 1
        mean = num / den
        g["m"] = round(mean, 2)
        g["ranks"].sort(key=lambda r: (r[1], r[0]))  # same order as the badges of the album (tag())
        g["_k"] = (mean, -w, pts)
        g["_w"] = w
        out.append(g)
    for g in out:
        mean, w, pts = g["_k"][0], -g["_k"][1], g["_k"][2]
        g["_k"] = (0, mean, -w, pts) if w >= 2 else (1, -w, mean, pts)
    out.sort(key=lambda g: g["_k"])
    out = out[:len(out) if len(out) < 100 else min(AGG_MAX, len(out) - len(out) % 100)]
    for i, g in enumerate(out):
        g["r"] = out[i - 1]["r"] if i and out[i - 1]["_k"] == g["_k"] else i + 1
    for g in out:
        for k in ("_k", "_w", "tn", "key", "an", "num", "aid", "ys"):
            g.pop(k, None)
    return {"lists": [{"id": k, "name": c["name"], "short": c["short"], "u": c["url"], "n": sizes[k],
                       **({"sales": 1} if c.get("sales") else {})} for k, c in CHARTS.items()],
            "publishers": publishers(),
            "albums": out}


def clip(text, n=200):
    """Text cut at n characters at most, at the end of a word."""
    return text if len(text) <= n else text[:n - 1].rsplit(" ", 1)[0].rstrip(",;:·—") + "…"


def pages(db):
    """One HTML page per address of the site, for the preview of shared links and the search engines: route (#/…),
    title, preview title, description and image (one per family, otherwise the general one), in English."""
    en, F = db["i18n"][DEFAULT_LANG], {f["id"]: f for f in db["families"]}
    S, A = {s["id"]: s for s in db["subgenres"]}, {a["id"]: a for a in db["artists"]}
    fam = lambda i: en["families"].get(i, F[i]["name"])
    sub = lambda i: en["subgenres"].get(i, [S[i]["name"]])[0]
    sub_desc = lambda i: (en["subgenres"].get(i) or [None, S[i].get("desc", "")])[1] or ""
    country = lambda c: en["countries"].get(c, db["countries"].get(c, c))
    names = lambda ids, n=3: ", ".join(A[x]["name"] for x in ids[:n] if x in A)
    st = db["stats"]
    def image(f=None):
        if f and (ROOT / "src" / "static" / "assets" / "og" / f"{f}.png").exists():
            return f"{SITE_URL}/assets/og/{f}.png", f"Musica Incognita - {fam(f)}"
        return f"{SITE_URL}/assets/og.png", "Musica Incognita: a vinyl record with a colour-wheel label, and the site’s title"
    # languages of the site: their name in their own language (src/i18n/<code>.json), the default language first
    langs = [d["_lang"]["name"] for d in ui_languages().values()]
    out = [dict(route="#/", title="Musica Incognita", og="Musica Incognita - Listen to what you don’t know yet",
                desc=f"Discover music styles: for {st['subgenres']} subgenres, the essential artists and the album to start "
                     f"with, plus related artists and neighbouring scenes. In {', '.join(langs[:-1])} and {langs[-1]}.",
                img=image())]
    for f in db["families"]:
        arts = {x for i in f["subs"] for x in S[i]["artists"]}
        out.append(dict(route=f"#/family/{f['id']}", title=fam(f["id"]),
                        desc=clip(f"{fam(f['id'])}: {len(f['subs'])} styles and {len(arts)} artists. "
                                  + ", ".join(sub(i) for i in f["subs"]) + "."), img=image(f["id"])))
    for i, s in S.items():
        era = f" · {s['era']}" if s.get("era") else ""
        d = sub_desc(i).rstrip(".")
        out.append(dict(route=f"#/subgenre/{i}", title=sub(i), img=image(s["family"]),
                        desc=clip(f"{sub(i)} · {fam(s['family'])}{era}. {d + '. ' if d else ''}"
                                  f"{len(s['artists'])} artists: {names(s['artists'], 4)}…", 220)))
    for a in db["artists"]:
        where = " · ".join(filter(None, [", ".join(sub(x) for x in a["subs"][:2]), fam(S[a["subs"][0]]["family"]),
                                         ", ".join(map(country, a["countries"]))]))
        albums = ", ".join(f"{x['t']} ({x['y']})" if x.get("y") else x["t"] for x in a["albums"][:3])
        rel = names([x if isinstance(x, str) else x[0] for x in a.get("sim", [])])
        out.append(dict(route=f"#/artist/{a['id']}", title=a["name"], img=image(S[a["subs"][0]]["family"]),
                        desc=clip(f"{where}. Start with: {albums}." + (f" Related: {rel}." if rel else ""), 220)))
    out.append(dict(route="#/ranking", title="Album ranking", img=image(),
                    desc=clip(f"The {len(db['charts']['albums']):,} albums most cited by {len(db['charts']['lists'])} published "
                              f"album rankings, in one ranking: {', '.join(publishers())}, best-selling albums.", 220)))
    out.append(dict(route="#/map", title="World map", img=image(),
                    desc=f"A world map of the {len(db['countries'])} countries of Musica Incognita: click a country to "
                         f"list its artists, click it again to remove it."))
    out.append(dict(route="#/graph", title="Genre genealogy", img=image(),
                    desc=f"Which style comes from which: the family tree of {st['subgenres']} subgenres, from the blues to extreme metal."))
    for i, name, f in [(f["id"], fam(f["id"]), f["id"]) for f in db["families"]] + [(i, sub(i), s["family"]) for i, s in S.items()]:
        out.append(dict(route=f"#/graph/{i}", title=f"{name} - Graph", img=image(f), desc=f"{name}: the styles it comes from, and those it led to."))
    out.append(dict(route="#/api", title="API", img=image(),
                    desc=f"Read-only JSON API of Musica Incognita: {st['subgenres']} subgenres and {st['artists']:,} "
                         f"artists with their albums and rankings, as static files."))
    out.append(dict(route="#/about", title="About", img=image(),
                    desc=f"Sources, licenses and data updates of Musica Incognita, a personal selection of "
                         f"{st['subgenres']} subgenres and {st['artists']:,} artists."))
    for p in out:
        if p["route"] != "#/":
            p.setdefault("og", f"{p['title']} - Musica Incognita")
            p["title"] = f"{p['title']} - Musica Incognita"
    return out


# languages spoken in each country, the main one first (Wikipedia domains): Wikipedia article of an artist who has
# none in any of the site's languages. Only the countries with a language other than English, French or Spanish
COUNTRY_LANGS = {k: v.split() for k, v in {
    "AD": "ca", "AL": "sq", "AM": "hy", "AO": "pt", "AT": "de", "AZ": "az", "BA": "bs hr sr", "BD": "bn", "BE": "nl de", "BG": "bg",
    "BR": "pt", "BY": "be ru", "CH": "de it", "CN": "zh", "CV": "pt", "CY": "el tr", "CZ": "cs", "DE": "de", "DK": "da", "DZ": "ar",
    "EE": "et", "EG": "ar", "ES": "ca eu gl", "ET": "am", "FI": "fi sv", "FO": "fo da", "GE": "ka", "GL": "kl da", "GR": "el", "GW": "pt",
    "HK": "zh-yue zh", "HR": "hr", "HU": "hu", "ID": "id jv su", "IE": "ga", "IL": "he", "IN": "hi ta te bn ml", "IQ": "ar ku", "IR": "fa",
    "IS": "is", "IT": "it", "JO": "ar", "JP": "ja", "KH": "km", "KR": "ko", "KW": "ar", "KZ": "kk ru", "LA": "lo", "LB": "ar", "LT": "lt",
    "LU": "lb de", "LV": "lv", "LY": "ar", "MA": "ar", "MD": "ro", "ME": "sr", "MK": "mk", "MM": "my", "MN": "mn", "MY": "ms zh",
    "MZ": "pt", "NL": "nl", "NO": "no nn", "NP": "ne", "PH": "tl", "PK": "ur", "PL": "pl", "PS": "ar", "PT": "pt", "RO": "ro hu", "RS": "sr",
    "RU": "ru", "SA": "ar", "SD": "ar", "SE": "sv", "SI": "sl", "SK": "sk", "SO": "so", "SY": "ar", "TH": "th", "TN": "ar", "TR": "tr",
    "TW": "zh", "TZ": "sw", "UA": "uk ru", "UZ": "uz", "VN": "vi", "YE": "ar"}.items()}
# large Wikipedias in the Latin alphabet, apart from the site's languages, by number of readers (the small ones and those written
# mostly by robots come after the artist's language)
LATIN_WIKIS = "de pt it nl pl sv cs ca fi no da hu ro tr id hr sk sl et lt vi gl eu ms".split()


def country_langs(a):
    """Languages spoken in the countries of an artist, those of the main country first."""
    return list(dict.fromkeys(l for c in a["countries"] for l in COUNTRY_LANGS.get(c, [])))


def wiki_fallback(a, w):
    """Language of the article of an artist who has none in any of the site's languages (w: {language: title}): that of their country if it is
    written in the Latin alphabet, otherwise a major language in the Latin alphabet, otherwise that of their country (hangul, Cyrillic…), otherwise another one."""
    own = country_langs(a)
    order = [l for l in own if l in LATIN_WIKIS] + LATIN_WIKIS + own + sorted(w)
    return next(l for l in order if l in w)


def wiki_links(artists, code):
    """Wikipedia article of each artist for the language code, in the order of the artists in the database (same number as
    in assets/db.js): title in this language, otherwise ["en", title] in English, otherwise in another language of the site
    (["fr", title]…), otherwise in the one chosen by wiki_fallback() (["ko", title]…); 1 instead of the title when it is the artist's name, 0 without an article.
    Duo without a shared article: list of each one's articles ([["fr", title], ["en", title]])."""
    out, site = [], sorted(ui_languages())
    best = lambda a, w: next((l for l in (code, "en", *site) if l in w), None) or (wiki_fallback(a, w) if w else None)
    for a in artists:
        w = a.get("wiki") or {}
        if isinstance(w, list):
            out.append([[l, x[l]] for x in w if x for l in [best(a, x)]] or 0)  # one of the two may have no article
            continue
        l = best(a, w)
        t = 1 if l and w[l] == a["name"] else w.get(l, 0)
        out.append(t if l in (code, None) else [l, t])
    while out and out[-1] == 0:
        out.pop()
    return out


def write_site(db):
    """Both sites, in _site/, emptied then rebuilt each time (common.write_site()), and what is not a page:
    - the read-only static API of each, api/*.json (api.py, classical_api.py);
    - robots.txt (no indexing by search engines, see ROBOTS);
    - the catalogue of the design system (docs/design-system/).
    Returns the number of pages of each site."""
    cdb, i18n = classical.build_db()  # first: an error in its seeds leaves the site already built in place
    if SITE.exists():
        shutil.rmtree(SITE)
    packs = {}  # names of the data in each language (missing ones: those of the default language, otherwise those of the seeds, kept by main.js)
    for code in ui_languages():
        tr = {} if code == DATA_LANG else {k: {**db["i18n"].get(DEFAULT_LANG, {}).get(k, {}), **db["i18n"].get(code, {}).get(k, {})}
                                            for k in I18N_KINDS}
        packs[code] = {"data": {k: tr.get(k, {}) for k in I18N_KINDS}, "wiki": wiki_links(db["artists"], code)}
    # tile of the home page that leads to the other site: the four figures of its home page, [number, word] in each language
    st, ui = db["stats"], common.ui_languages(True)  # texts of the classical site: those of the main site are in it too
    figs = lambda c, l: [[n, ui[c][k]["one" if n == 1 else "other"]] for k, n in l]
    to_main = [("home.fig_subgenres", st["subgenres"]), ("home.fig_artists", st["artists"]), ("home.fig_albums", st["albums"]), ("home.fig_countries", st["countries"])]
    # long words separated by a short one: they fit in four equal columns
    to_classical = [("fig.repertoires", len(cdb["repertoires"])), ("fig.composers", len(cdb["composers"])), ("fig.works", len(cdb["works"])),
                    ("fig.recordings", sum(len(w["recs"]) for w in cdb["works"]))]
    for c, p in packs.items():
        p["other"] = figs(c, to_classical)
    version, main_pages = db["stats"]["version"], pages(db)
    ver = common.write_site(False, compact(db), packs, main_pages, version)
    api.write(SITE / "api", api.build_api(db, SITE_URL))
    classical_pages = classical.pages(cdb, i18n[DEFAULT_LANG])
    common.write_site(True, cdb, {c: {"data": d, "other": figs(c, to_main)} for c, d in i18n.items()}, classical_pages, version)
    api.write(SITE / "classical" / "api", classical_api.build_api(cdb, i18n, classical.URL))
    # GitHub Pages has only one 404 page, that of the root: under /classical/, it writes that of the classical site in its place;
    # <plaintext> neutralises the rest of the page (neither its scripts nor its styles are read)
    p404 = (SITE / "404.html").read_text(encoding="utf-8")
    assert p404.count("<head>\n") == 1
    p404 = p404.replace("<head>\n", "<head>\n<script>if (location.pathname.startsWith('/classical/')) { const x = new XMLHttpRequest();"
                        " x.open('GET', '/classical/404.html', false); x.send(); document.write(x.responseText + '<plaintext hidden>');"
                        " addEventListener('DOMContentLoaded', () => document.querySelector('plaintext').remove()); }</script>\n")
    (SITE / "404.html").write_text(p404, encoding="utf-8")
    (SITE / "robots.txt").write_text(ROBOTS, encoding="utf-8")
    ds = SITE / "docs" / "design-system"  # served at /docs/design-system/catalogue.html
    ds.mkdir(parents=True)
    shutil.copy(ROOT / "docs" / "design-system" / "catalogue.css", ds)
    catalogue.write(ds / "catalogue.html", ver["app.css"])
    catalogue.write(ds / "catalogue.fr.html", ver["app.css"], fr=True)
    return len(main_pages), len(classical_pages)


# fields of an artist and of an album in the compact database, in this order (unpack() in src/main.js: same lists)
ART_KEYS = ("id", "name", "countries", "comp", "albums", "subs", "sim", "begin", "end", "type")
ALB_KEYS = ("t", "y", "c", "k", "ch")
TYPE_CODE = {"Person": "P", "Group": "G", "Choir": "C", "Orchestra": "O", "Character": "H", "Other": "X"}  # unpack() : TYPES


def compact(db):
    """Lighter version of the site's database (assets/db.js) (data/db.json stays complete).

    - removes the fields that the page does not use: MusicBrainz ids (artists, albums), Wikipedia articles
      (served with the language, assets/i18n/<code>.js),
      verified album (v), average score in the ranking (m), MusicBrainz counters of the stats;
    - refers to the artists by their number (position in artists): related artists, artists of the subgenres;
    - an album of the ranking is only a reference to the album of its artist's page, which has its title, year and
      positions: [artist, position among their albums], followed by its rank on a tie (otherwise, its place in the list);
    - a related artist of the “same scene” only is a plain number, otherwise [number, reasons];
    - MusicBrainz artist type coded on one letter (TYPE_CODE); countries of an artist as one text (“GB,LK”);
    - artists and albums as arrays of values in the order of ART_KEYS / ALB_KEYS (null = missing field, trailing
      null values removed) rather than as objects: the field names are not repeated;
    - id of an artist left out (null) when it equals slug(name), which is nearly always; subgenres of an
      artist referred to by their number (position in subgenres);
    - without the translations of the data (i18n), served separately, language by language (assets/i18n/<code>.js).
    unpack() in src/main.js rebuilds the structure of data/db.json on loading.
    """
    idx = {a["id"]: i for i, a in enumerate(db["artists"])}
    sidx = {s["id"]: i for i, s in enumerate(db["subgenres"])}
    def row(d, keys):
        assert set(d) <= set(keys), sorted(set(d) - set(keys))  # new field: to be added to ART_KEYS / ALB_KEYS
        r = [d.get(k) for k in keys]
        while r and r[-1] is None:
            r.pop()
        return r
    artists = []
    for a in db["artists"]:
        d = {k: v for k, v in a.items() if k not in ("mbid", "disc", "wiki")}
        if d.get("type") in TYPE_CODE:
            d["type"] = TYPE_CODE[d["type"]]
        if d["id"] == slug(d["name"]):
            del d["id"]
        d["albums"] = [row({k: v for k, v in x.items() if k not in ("mb", "v")}, ALB_KEYS) for x in a["albums"]]
        d["countries"] = ",".join(a["countries"])
        d["subs"] = [sidx[x] for x in a["subs"]]
        d["sim"] = [idx[b] if why == "s" else [idx[b], why] for b, why in a["sim"]]
        artists.append(row(d, ART_KEYS))
    subgenres = [dict(s, artists=[idx[x] for x in s["artists"]], **{"from": [sidx.get(x, -1) for x in s.get("from", [])]}) for s in db["subgenres"]]
    albums = []
    for i, g in enumerate(db["charts"]["albums"]):
        a = db["artists"][idx[g["a"]]]
        k = next(k for k, x in enumerate(a["albums"]) if x["t"] == g["t"])
        x = a["albums"][k]
        assert (x.get("y"), x["c"]) == (g.get("y"), [f"{l} #{p}" for l, p in g["ranks"]]), f"ranking and artist page differ: {g}"
        albums.append([idx[g["a"]], k] + ([g["r"]] if g["r"] != i + 1 else []))
    stats = {k: v for k, v in db["stats"].items() if k not in ("mb", "verifiedAlbums", "withWomen", "families")}
    out = dict(db, artists=artists, subgenres=subgenres, charts=dict(db["charts"], albums=albums), stats=stats)
    del out["i18n"]
    return out


RELATED = 10       # related artists on an artist's page
RELATED_SCENE = 3  # at least as many for each of their subgenres (if there are enough), even if it means going beyond RELATED

ERA_STEP = 5         # distance in time counted in steps of 5 years: below that, the order of the seeds (the best known) decides
OTHER_COUNTRY = 10   # no country in common takes two artists as far apart as 10 years
UNKNOWN_ERA = 15     # distance assumed when one of the two has no dated album


def era(a):
    """Era of an artist: median year of its albums (None without a dated album)."""
    years = [x["y"] for x in a["albums"] if x.get("y")]
    return statistics.median(years) if years else None


def distance(a, b):
    """Distance between two artists of equal kinship (links, shared subgenres): era, then country."""
    ya, yb = era(a), era(b)
    gap = UNKNOWN_ERA if ya is None or yb is None else abs(ya - yb)
    return (gap + (OTHER_COUNTRY if set(a["countries"]).isdisjoint(b["countries"]) else 0)) // ERA_STEP


def band_links(artists, members, overrides={}):
    """Artists linked by a band: {pair: code}, “g” for (band, one of its members who has a page), in this direction, “m” for
    two members of the same band (sorted pair) (members: data/cache/members.json, matched by MusicBrainz id).
    In overrides.json, “not_members”: pages not to be counted (touring musician, no album with the band);
    “members”: pages to add (member known to MusicBrainz under another name: MF DOOM, “Zev Love X” in KMD)."""
    bymbid = {a["mbid"]: a["id"] for a in artists.values() if a.get("mbid")}
    pairs, same = {}, set()
    for g in dict.fromkeys([*members, *(g for g, o in overrides.items() if "members" in o)]):
        if g not in artists: continue
        o = overrides.get(g, {})
        ids = [i for i in dict.fromkeys([*(bymbid.get(p["mbid"]) for p in members.get(g, [])), *o.get("members", [])])
               if i in artists and i != g and i not in o.get("not_members", [])]
        for i, x in enumerate(ids):
            pairs[g, x] = "g"
            same.update(tuple(sorted((x, y))) for y in ids[i + 1:])
    pairs.update({p: "m" for p in sorted(same) if p not in pairs and p[::-1] not in pairs})
    return pairs


def family_links(artists, family, overrides={}):
    """Artists of the same family: {sorted pair: code}, “p” for relatives, “c” for a married couple (family:
    data/cache/family.json, from Wikidata). In overrides.json, “family” adds relatives to an artist,
    “not_family” removes a relative or a spouse (distant link, not established or wrong)."""
    both = lambda field: {tuple(sorted((a, b))) for a, o in overrides.items() for b in o.get(field, [])}
    pairs = {tuple(sorted(p[:2])): "c" if p[2] == "spouse" else "p" for p in family}
    pairs.update(dict.fromkeys(both("family"), "p"))
    out = both("not_family")
    return {p: why for p, why in sorted(pairs.items()) if p not in out and p[0] in artists and p[1] in artists}


def pick_related(a, ranked, artists, band=0):
    """Related artists kept, among all the neighbours sorted from closest to least close: the first RELATED (or
    the first “band”: their band, its members, their relatives and spouses, and RELATED_SCENE others), then enough to have RELATED_SCENE artists from
    each of their subgenres (Ulver: black metal, but also trip-hop)."""
    kept = ranked[:max(RELATED, band + RELATED_SCENE if band else 0)]
    for s in a["subs"]:
        scene = [b for b in ranked if s in artists[b]["subs"]]
        missing = RELATED_SCENE - sum(b in kept for b in scene)
        kept += [b for b in scene if b not in kept][:max(0, missing)]
    return [b for b in ranked if b in kept]


def main():
    warnings = []
    version, commit = site_version()
    warn = warnings.append
    families, subgenres, artists, byname = parse_seeds(warn)
    for x in subgenres:
        x["desc"] = common.french(x["desc"])
    text = LINEAGE.read_text(encoding="utf-8")
    lineage, trad = read_lineage(text, subgenres, families, warn), read_traditions(text, subgenres)
    for x in [*families, *subgenres]:
        x["from"] = lineage.get(x["id"], [])
    for x in families:  # parents of its second box in the graph, traditional music
        if x["id"] in trad: x["trad"] = lineage.get(x["id"] + ":trad", [])
    for x in subgenres:
        if x["id"] in trad.get(x["family"], ()): x["trad"] = True
    mb = load_json(CACHE / "musicbrainz.json", {})
    disc = load_json(CACHE / "raw" / "mb_disc.json", {})  # number of studio albums by MBID (enrich.py mbdisc)
    ov = load_json(OVERRIDES, {})
    year_checks = load_json(ROOT / "data" / "year-checks.json", {})  # differences in year already examined
    life = load_json(CACHE / "life.json", {})  # end year by MBID (enrich.py life)
    wikidata = load_json(CACHE / "wikidata.json", {})  # Wikidata items by MBID (enrich.py wiki)
    site_langs = ui_languages()
    wikinames = load_json(CACHE / "wikidata-names.json", {})  # by article title, artists without an item by MBID

    # --- MusicBrainz enrichment ---------------------------------------------------
    for a in artists.values():
        o = ov.get(a["id"], {})
        sure = merge_mb(a, mb.get(a["id"]) or {}, disc, warn, year_checks, pinned=bool(o.get("mbid")))
        if o.get("countries"): a["countries"] = o["countries"]
        # Wikidata item: that of its MBID (certain if the MusicBrainz identification is, or if Wikidata gives the country
        # of the seeds), otherwise the one found through the title of the article (enrich.py: a single candidate, everything matches)
        e = wiki_item(a, wikidata.get(a.get("mbid") or "", []), warn)
        if a["id"] in wikinames and e and (o.get("q") or not set(e["wiki"]) & set(site_langs)):
            e = None  # imposed item, or article in a language of the site found through its title: preferred to an article in another language
        if e is not None:
            sure = sure or bool(set(a["countries"]) & set(e.get("cc") or []))
        elif a["id"] in wikinames:
            e, sure = wikinames[a["id"]], True
        if e and sure and "comp" not in o:
            a["comp"] = wiki_composition(a, e, warn)
        if "comp" in o: a["comp"] = o["comp"]
        # Wikipedia articles {language: title}: those of this item; “wiki” in overrides.json imposes them
        # ({language: title}) or removes them (null)
        wiki = o["wiki"] if "wiki" in o else (e or {}).get("wiki")
        # a list for a duo without a shared article (“q”: two items)
        if wiki: a["wiki"] = [dict(sorted(w.items())) for w in wiki] if isinstance(wiki, list) else dict(sorted(wiki.items()))

    # badges of the rankings: put by aggregate_charts() from data/cache/charts.json (scripts/charts.py)
    charts = aggregate_charts(artists)
    single_warnings(artists, mb, warn)
    for a in artists.values():  # after the rankings: their albums are used for the check
        a["end"] = life_end(a, life, ov.get(a["id"], {}), warn)
    trim_albums(artists, subgenres, charts, MAX_ALBUMS, {i: o["albums_kept"] for i, o in ov.items() if "albums_kept" in o}, warn)

    # --- Similarities --------------------------------------------------------------
    edges = defaultdict(lambda: defaultdict(float))
    reasons = defaultdict(lambda: defaultdict(set))

    def link(x, y, w, why, back=None):  # back: reason seen from y, if it differs
        if x == y: return
        edges[x][y] += w; edges[y][x] += w
        reasons[x][y].add(why); reasons[y][x].add(back or why)

    for a in artists.values():
        for b in seed_links(a, byname, warn):
            link(a["id"], b, 5, "e")
    for (x, y), why in band_links(artists, load_json(CACHE / "members.json", {}), ov).items():
        link(x, y, 0, why, "b" if why == "g" else None)  # g: y is a member of x; b: x is the band of y
    for (x, y), why in family_links(artists, load_json(CACHE / "family.json", []), ov).items():
        link(x, y, 0, why)
    for s in subgenres:
        ids = s["artists"]
        for i, x in enumerate(ids):
            for y in ids[i + 1:]:
                link(x, y, 1, "s")

    def order(aid):
        return artists[aid]["order"]

    for a in artists.values():
        nb = edges[a["id"]]
        why = reasons[a["id"]]
        # their band (or its members, for a band), the other members of their band, their relatives, their spouses, then editorial links and scene:
        # shared subgenres, era and country, order of the seeds
        ranked = sorted(nb, key=lambda b: (not why[b] & {"g", "b"}, "m" not in why[b], "p" not in why[b], "c" not in why[b], -nb[b], distance(a, artists[b]), order(b)))
        a["sim"] = [[b, "".join(sorted(why[b]))] for b in pick_related(a, ranked, artists, sum(bool(w & {"g", "b", "m", "p", "c"}) for w in why.values()))]

    # --- Output -------------------------------------------------------------------
    out_artists = []
    for a in sorted(artists.values(), key=lambda a: a["order"]):
        d = {k: a[k] for k in ("id", "name", "countries", "comp", "albums", "subs", "sim")}
        for k in ("begin", "end", "type", "mbid", "wiki"):
            if a.get(k) is not None: d[k] = a[k]
        out_artists.append(d)
    used = sorted({c for a in artists.values() for c in a["countries"]})
    for c in used:
        if c not in COUNTRIES: warn(f"country without a name: {c}")
    # translations of the data (families, subgenres, countries, names of the rankings): data/i18n/<code>.json
    i18n = data_translations()
    for code, tr in i18n.items():
        for s in subgenres:
            if s["id"] not in tr["subgenres"]: warn(f"subgenre without a translation ({code}): {s['id']}")
        for f in families:
            if f["id"] not in tr["families"]: warn(f"family without a translation ({code}): {f['id']}")
    db = {
        "charts": charts,
        "i18n": {code: {k: {i: v for i, v in tr.get(k, {}).items() if k != "countries" or i in used} for k in I18N_KINDS}
                 for code, tr in i18n.items()},
        "families": families, "subgenres": subgenres, "artists": out_artists,
        "countries": {c: COUNTRIES.get(c, c) for c in used},
        "stats": {
            "artists": len(artists), "subgenres": len(subgenres), "families": len(families),
            "albums": sum(len(a["albums"]) for a in artists.values()),
            "withWomen": sum(1 for a in artists.values() if a["comp"] in ("f", "fx")),
            "countries": len(used),
            "mb": sum(1 for a in artists.values() if a.get("mbid")),
            "verifiedAlbums": sum(1 for a in artists.values() for x in a["albums"] if x.get("v")),
            "updated": data_date(),
            "version": version, "commit": commit,
        },
    }
    (ROOT / "data" / "db.json").write_text(json.dumps(db, ensure_ascii=False, indent=0), encoding="utf-8")
    (REPORTS / "build-warnings.txt").write_text("\n".join(warnings) + "\n", encoding="utf-8")
    try:
        n_main, n_classical = write_site(db)
    except classical.SeedError as e:
        sys.exit(f"✗ classical site: {e}")
    st = db["stats"]
    print(f"{st['artists']} artists, {st['albums']} albums, {st['subgenres']} subgenres, "
          f"{st['families']} families, {st['countries']} countries, {st['withWomen']} female artists or bands with at least one woman")
    print(f"MusicBrainz: {st['mb']} artists identified, {st['verifiedAlbums']} albums verified")
    print(f"{len(warnings)} warnings -> data/reports/build-warnings.txt")
    print(f"sites -> _site/ ({n_main} pages), _site/classical/ ({n_classical} pages); locally: python3 scripts/make.py serve")


if __name__ == "__main__":
    main()
