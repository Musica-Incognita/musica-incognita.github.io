#!/usr/bin/env python3
"""Construit data/db.json et le site dans _site/ (publié par GitHub Actions) à partir des seeds et des caches d'enrichissement.

Usage : python3 scripts/build.py (ou python3 scripts/make.py site)
"""
import datetime, hashlib, html, shutil, statistics, subprocess
import json, re, sys, unicodedata
from pathlib import Path
from collections import Counter, defaultdict

ROOT = Path(__file__).resolve().parent.parent
SEEDS = ROOT / "data" / "seeds"
CACHE = ROOT / "data" / "cache"
OVERRIDES = ROOT / "data" / "overrides.json"
REPORTS = ROOT / "data" / "reports"  # rapports de contrôle (versionnés, non publiés)
SITE = ROOT / "_site"  # site construit, hors git
SITE_URL = "https://musica-incognita.github.io"
# agent des requêtes réseau (charts.py, enrich.py, worldmap.py) : un robot qui se présente comme tel, jamais comme
# un navigateur ; un site qui le refuse est exclu, sans contournement
USER_AGENT = f"MusicaIncognita (personal, non-commercial music discovery site; {SITE_URL})"
# Langues : une par fichier src/i18n/<code>.json (textes de l'interface, par clé ; "_lang" : nom et locale) ; les noms
# des familles, sous-genres, pays et classements sont dans data/i18n/<code>.json, sauf pour la langue des seeds.
DEFAULT_LANG = "en"  # langue par défaut : aperçus des liens, textes écrits dans les pages, clés manquantes ailleurs
DATA_LANG = "fr"     # langue des seeds (données) : pas de data/i18n/fr.json
I18N_KINDS = ("families", "subgenres", "countries", "charts")


def ui_languages():
    """{code: {"_lang": {name, locale}, clé: texte}} pour chaque src/i18n/<code>.json, langue par défaut en tête."""
    langs = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in sorted((ROOT / "src" / "i18n").glob("*.json"))}
    assert DEFAULT_LANG in langs and DATA_LANG in langs, sorted(langs)
    return {DEFAULT_LANG: langs.pop(DEFAULT_LANG), **langs}


def data_translations():
    """{code: {families|subgenres|countries|charts: {id: traduction}}} pour chaque data/i18n/<code>.json."""
    return {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in sorted((ROOT / "data" / "i18n").glob("*.json"))}
# Site personnel, partagé à des proches : pas d'indexation par les moteurs de recherche (choix de l'utilisateur).
# Les robots des moteurs sont exclus nommément ; les autres (robots d'aperçu de liens des messageries et réseaux, dont
# certains respectent robots.txt) restent autorisés pour que les liens partagés gardent leur aperçu. Chaque page porte
# aussi <meta name="robots" content="noindex"> pour les moteurs non listés.
SEARCH_BOTS = ["Googlebot", "Googlebot-Image", "Bingbot", "Slurp", "DuckDuckBot", "Baiduspider", "YandexBot",
               "Applebot", "Qwantbot", "Qwantify", "Ecosia", "SeznamBot", "Naverbot", "Yeti", "Sogou", "Exabot",
               "MojeekBot", "PetalBot", "Amazonbot"]
ROBOTS = ("# Musica Incognita : site personnel, à ne pas indexer par les moteurs de recherche.\n"
          "# Les robots d'aperçu de liens (messageries, réseaux sociaux) restent autorisés.\n"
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
COUNTRIES.update({"AF": "Afghanistan", "AL": "Albanie", "AD": "Andorre", "AG": "Antigua-et-Barbuda", "AZ": "Azerbaïdjan", "BS": "Bahamas", "BH": "Bahreïn", "BD": "Bangladesh", "BZ": "Belize", "BT": "Bhoutan", "BO": "Bolivie", "BA": "Bosnie-Herzégovine", "BW": "Botswana", "BN": "Brunei", "BG": "Bulgarie", "BF": "Burkina Faso", "BI": "Burundi", "KH": "Cambodge", "CF": "Centrafrique", "TD": "Tchad", "KM": "Comores", "CG": "Congo", "HR": "Croatie", "CY": "Chypre", "DJ": "Djibouti", "DM": "Dominique", "SV": "Salvador", "GQ": "Guinée équatoriale", "ER": "Érythrée", "FJ": "Fidji", "GA": "Gabon", "GE": "Géorgie", "GD": "Grenade", "GT": "Guatemala", "GW": "Guinée-Bissau", "GY": "Guyana", "HN": "Honduras", "ID": "Indonésie", "IQ": "Irak", "JO": "Jordanie", "KZ": "Kazakhstan", "KI": "Kiribati", "KP": "Corée du Nord", "KG": "Kirghizistan", "LA": "Laos", "LV": "Lettonie", "LS": "Lesotho", "LR": "Liberia", "LY": "Libye", "LI": "Liechtenstein", "LT": "Lituanie", "LU": "Luxembourg", "MW": "Malawi", "MY": "Malaisie", "MV": "Maldives", "MT": "Malte", "MH": "Îles Marshall", "MR": "Mauritanie", "MU": "Maurice", "FM": "Micronésie", "MC": "Monaco", "ME": "Monténégro", "MM": "Birmanie", "NA": "Namibie", "NR": "Nauru", "NP": "Népal", "NI": "Nicaragua", "MK": "Macédoine du Nord", "OM": "Oman", "PW": "Palaos", "PG": "Papouasie-Nouvelle-Guinée", "PY": "Paraguay", "PH": "Philippines", "QA": "Qatar", "RO": "Roumanie", "RW": "Rwanda", "KN": "Saint-Christophe-et-Niévès", "LC": "Sainte-Lucie", "VC": "Saint-Vincent-et-les-Grenadines", "WS": "Samoa", "SM": "Saint-Marin", "ST": "Sao Tomé-et-Principe", "SA": "Arabie saoudite", "RS": "Serbie", "SC": "Seychelles", "SG": "Singapour", "SK": "Slovaquie", "SB": "Îles Salomon", "SO": "Somalie", "SS": "Soudan du Sud", "LK": "Sri Lanka", "SD": "Soudan", "SR": "Suriname", "TJ": "Tadjikistan", "TZ": "Tanzanie", "TH": "Thaïlande", "TL": "Timor oriental", "TG": "Togo", "TO": "Tonga", "TM": "Turkménistan", "TV": "Tuvalu", "UG": "Ouganda", "AE": "Émirats arabes unis", "UZ": "Ouzbékistan", "VU": "Vanuatu", "VN": "Viêt Nam", "YE": "Yémen", "ZW": "Zimbabwe", "PS": "Palestine", "VA": "Vatican", "XK": "Kosovo", "GL": "Groenland"})  # autres pays membres de l'ONU, observateurs, Kosovo, Groenland

ALBUM_RE = re.compile(r"^(.*\S)\s*\((\d{4})(?:,\s*([^)]+))?\)\s*$")
# natures d'album admises (sans mention : album studio). Jamais de single : l'EP, l'album ou la compilation qui le contient
KINDS = {"compil":"compil","live":"live","ep":"EP","EP":"EP","bo":"BO","BO":"BO"}


# identifiants d'artistes choisis à la main : nom sans lettre latine ni chiffre (slug() n'en tire qu'un identifiant de
# secours en « a-<hexadécimal> », signalé à la construction), ou adresse déjà publiée à garder (Jim O'Rourke, The La's)
ARTIST_IDS = {"!!!": "chk-chk-chk", "Jim O'Rourke": "jim-orourke", "The La's": "the-las"}


def slug(s):
    s0 = s
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "a-" + "".join(f"{ord(c):x}" for c in s0)


def norm(s):
    """Forme comparable d'un nom ou d'un titre : lettres latines sans accents et chiffres. Un nom sans lettre latine
    (hangul, chinois, « † », « ( ) ») garde ses caractères : sinon tous deviendraient « » et se confondraient."""
    a = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    a = re.sub(r"[^a-z0-9]+", "", a.replace("&", "and"))
    return a or re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", s).lower()) or re.sub(r"\s+", "", s)


def parse_albums(txt, warn, who):
    out = []
    for part in [p.strip() for p in txt.split(";") if p.strip()]:
        m = ALBUM_RE.match(part)
        if not m:
            warn(f"album illisible pour {who}: {part!r}")
            out.append({"t": part, "y": None})
            continue
        a = {"t": m.group(1), "y": int(m.group(2))}
        if m.group(3):
            kind = m.group(3).strip()
            if kind not in KINDS:
                warn(f"nature d'album refusée pour {who}: {part!r} (compil, live, EP ou BO ; un single se remplace par "
                     "l'EP, l'album ou la compilation qui le contient)")
            a["k"] = KINDS.get(kind, kind)
        if any(norm(x["t"]) == norm(a["t"]) for x in out):  # le titre désigne l'album partout (classements, MusicBrainz, API)
            warn(f"titre en double pour {who}: {a['t']!r} (préciser entre parenthèses : « Weezer (Green Album) »)")
        out.append(a)
    return out


def parse_seeds(warn):
    families, subgenres, artists = [], [], {}
    pos = {}  # (sous-genre, artiste) -> rang de sa ligne
    refs = []  # (sous-genre, nom, fichier, ligne, album choisi, rang de la ligne)
    fam = sub = None
    order = 0  # ordre de définition des artistes (départage des proches à égalité)
    seq = 0  # rang de chaque ligne d'artiste : l'ordre d'un sous-genre est celui de ses lignes (définitions et « @ »)
    for f in sorted(SEEDS.glob("*.txt")):
        sub = None  # chaque fichier ouvre ses propres sous-genres (ou reprend une famille par « # FAMILY »)
        for ln, raw in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            line = raw.strip()
            if line.startswith(("# ORDER ", "# MOVE ")):
                warn(f"{f.name}:{ln} directive retirée (2026-12) : ranger le sous-genre à sa place dans le fichier de sa famille")
                continue
            if not line or (line.startswith("#") and not line.startswith(("# FAMILY", "## "))):
                continue
            if line.startswith("# FAMILY"):
                # « # FAMILY Nom | identifiant » (00_familles.txt : identifiant anglais, adresse /family/<identifiant>/) ;
                # ensuite « # FAMILY Nom » suffit. Sans identifiant, celui-ci est tiré du nom.
                name, _, fid = (p.strip() for p in line[8:].partition("|"))
                fam = next((x for x in families if x["name"] == name), None)
                if not fam:
                    fam = {"id": fid or slug(name), "name": name, "subs": []}
                    families.append(fam)
                elif fid and fid != fam["id"]:
                    warn(f"{f.name}:{ln} famille « {name} » : identifiant « {fid} » différent de « {fam['id']} » (ignoré)")
                sub = None  # un artiste doit suivre un « ## sous-genre » de cette famille
                continue
            if line.startswith("## "):
                if fam is None:
                    warn(f"{f.name}:{ln} sous-genre avant tout « # FAMILY » : ligne ignorée")
                    continue
                # « ## Nom | identifiant | période | description » ; « ## Nom » rouvre un sous-genre de la famille
                # (ou en crée un, identifiant tiré du nom : tests)
                parts = [p.strip() for p in line[3:].split("|")]
                name = parts[0]
                same = next((x for x in subgenres if x["name"] == name and x["family"] == fam["id"]), None)
                if same:  # sous-genre déjà défini : on le complète
                    sub = same
                    continue
                if len(parts) == 1:
                    parts.append(slug(name))
                elif len(parts) != 4 or not parts[1]:
                    warn(f"{f.name}:{ln} sous-genre « {name} » : il faut « ## Nom | identifiant | période | description »")
                    parts = [name, slug(name)] + parts[1:3]
                sid = parts[1]
                if sid != slug(sid) or any(s["id"] == sid for s in subgenres):
                    warn(f"{f.name}:{ln} sous-genre « {name} » : identifiant « {sid} » invalide ou déjà pris")
                    sid = slug(fam["id"] + " " + sid)
                sub = {"id": sid, "name": name, "family": fam["id"],
                       "era": parts[2] if len(parts) > 2 else "",
                       "desc": parts[3] if len(parts) > 3 else "", "artists": []}
                subgenres.append(sub)
                fam["subs"].append(sid)
                continue
            if sub is None:
                warn(f"{f.name}:{ln} artiste avant tout « ## sous-genre » : ligne ignorée")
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
                refs.append((sub, name, f.name, ln, "", seq))  # ligne « nom seul » = référence
                continue
            sims = []
            if " > " in rest:
                head, tail = rest.rsplit(" > ", 1)
                if not re.search(r"\(\d{4}", tail):
                    rest = head
                    sims = [s.strip() for s in tail.split(",") if s.strip()]
            kind = None  # « [groupe] » ou « [solo] » en fin de ligne : nature de l'artiste, prime sur MusicBrainz (merge_mb)
            mk = re.search(r"\s*\[(groupe|solo)\]\s*$", rest)
            if mk:
                kind, rest = {"solo": "Person", "groupe": "Group"}[mk.group(1)], rest[:mk.start()]
            if parts[2].lower() not in ("", "f", "fx", "m", "nb"):
                warn(f"{f.name}:{ln} composition inconnue « {parts[2]} » pour « {name} » (attendu : vide, f, fx, m ou nb)")
            aid = ARTIST_IDS.get(name) or slug(name)
            if re.fullmatch(r"a-[0-9a-f]+", aid) and not re.search(r"[A-Za-z0-9]", name):
                warn(f"{f.name}:{ln} « {name} » : identifiant de secours « {aid} », en choisir un dans ARTIST_IDS")
            if aid in artists:
                warn(f"{f.name}:{ln} doublon « {name} » (déjà défini) -> traité comme référence")
                refs.append((sub, name, f.name, ln, "", seq))
                continue
            order += 1
            artists[aid] = {
                "id": aid, "name": name, "country": parts[1].upper(),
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
            warn(f"{fn}:{ln} référence inconnue « {name} »")
            continue
        if pick:
            idx = next((i for i, x in enumerate(artists[aid]["albums"]) if norm(x["t"]) == norm(pick)), None)
            if idx is None:
                warn(f"{fn}:{ln} album « {pick} » absent de la fiche de {name}")
            else:
                sub.setdefault("picks", {})[aid] = idx
        if sub["id"] not in artists[aid]["subs"]:
            artists[aid]["subs"].append(sub["id"])
            sub["artists"].append(aid)
            pos[sub["id"], aid] = rank
    # artistes d'un sous-genre dans l'ordre éditorial : ordre de leurs lignes dans le bloc du sous-genre
    for s in subgenres:
        s["artists"].sort(key=lambda aid: pos[s["id"], aid])
    # même artiste écrit autrement (« Big Brother & the Holding Company », « The Magnetic Fields ») : deux fiches
    spellings = defaultdict(list)
    for a in artists.values():
        spellings[norm(a["name"]).removeprefix("the")].append(a["name"])
    for names in spellings.values():
        if len(names) > 1:
            warn(f"artiste défini sous deux graphies : {' / '.join(names)} (garder une ligne, les autres en référence @…)")
    return families, subgenres, artists, byname


def load_json(p, default):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


# classements : une entrée par liste (id, nom complet, libellé court, adresse citée sur la page « À propos », taille
# attendue, poids s'il n'est pas 1, « sales » pour une liste de ventes, note), dans l'ordre d'affichage. L'analyseur de
# chaque liste est dans scripts/charts.py (main) ; un nouveau classement a sa traduction dans data/i18n/<code>.json.
CHARTS = {c["id"]: c for c in load_json(ROOT / "data" / "chart-lists.json", [])}


def chart_weight(lid):
    """Poids d'un classement : 1 (tous genres), 0,5 (genre ou pays : choix de l'utilisateur, 2026-12-10)."""
    return CHARTS.get(lid, {}).get("weight", 1)


def publishers(lists=None):
    """Éditeurs des classements critiques (hors ventes), dans l'ordre des listes (le nom complet commence par l'éditeur)."""
    return list(dict.fromkeys(c["name"].split(",")[0] for c in (lists or CHARTS).values() if not c.get("sales")))


def composition(comp, m, sure=True):
    """Composition affichée : celle des seeds si elle est donnée (f, fx, m, nb) ; sinon « m » pour une personne que
    MusicBrainz dit de genre masculin, si l'identification est sûre (sure, calculé par merge_mb()) ; sinon vide = non vérifiée (jamais « homme par défaut » :
    un homonyme mal choisi donnerait son genre). Un groupe n'est masculin que si les seeds le disent (m), après
    vérification de tous ses membres."""
    if comp: return comp
    if sure and m.get("type") == "Person" and (m.get("gender") or "").lower() == "male": return "m"
    return ""


def wiki_item(a, items, warn):
    """Élément Wikidata de l'artiste a parmi ceux de son MBID (enrich.py wiki) : {"wiki": {langue: titre}, "sex", …}.
    Plusieurs éléments (erreur de Wikidata) : celui dont l'année de naissance ou de création est celle de l'artiste à
    deux ans près, s'il est seul ; sinon aucun, et c'est signalé."""
    if len(items) > 1:
        y = a.get("begin")
        items = [e for e in items if y and e.get("year") and abs(e["year"] - y) <= 2]
        if len(items) != 1:
            warn(f"Wikidata : plusieurs éléments pour le MBID de « {a['name']} », aucun retenu (« wiki » dans overrides.json)")
            return None
    return items[0] if items else None


# sexe ou genre (P21) dans Wikidata : homme (dont homme trans), femme (dont femme trans) ; les autres valeurs (non
# binaire, genderqueer…) sont seulement signalées : « nb » demande une déclaration publique claire, vérifiée à la main
WD_MALE, WD_FEMALE = {"Q6581097", "Q2449503"}, {"Q6581072", "Q1052281"}


def wiki_composition(a, e, warn):
    """Composition d'une personne non vérifiée d'après son élément Wikidata e (sûrement identifié) : « m » ou « f » si
    Wikidata la dit humaine et donne un seul sexe ou genre, homme ou femme ; sinon inchangée. Un désaccord avec une
    composition écrite est signalé."""
    sex = set(e.get("sex") or [])
    if not e.get("human") or not sex or a.get("type") not in (None, "Person"):
        return a["comp"]
    k = "m" if sex <= WD_MALE else "f" if sex <= WD_FEMALE else None
    if k is None:  # signalé seulement si la composition est vide : une composition écrite a déjà été choisie à la main
        if not a["comp"]:
            warn(f"Wikidata : sexe ou genre « {', '.join(sorted(sex))} » pour « {a['name']} » (non binaire ? à vérifier à la main)")
        return a["comp"]
    if a["comp"] in ("m", "f") and a["comp"] != k:
        warn(f"Wikidata indique {'un homme' if k == 'm' else 'une femme'} pour « {a['name']} » (marqué {a['comp']})")
    return a["comp"] or k


def life_end(a, life, o, warn):
    """Année de fin (décès ou séparation) de l'artiste, None si elle n'est pas connue : « end » dans overrides.json (o ;
    null : aucune), sinon celle de MusicBrainz (life : data/cache/life.json, par MBID). Fin avant le début : ignorée.
    Album studio d'un groupe sorti plus d'un an après sa fin : signalé (homonyme, ou compilation non marquée), sauf si « end » confirme
    l'année. Pour une personne, un album posthume est courant : rien n'est signalé."""
    if "end" in o:
        return o["end"]
    end = life.get(a.get("mbid"))
    if end is None:
        return None
    if end < a.get("begin", end):
        warn(f"fin en {end} avant le début en {a['begin']} pour « {a['name']} » (ignorée)")
        return None
    last = max((x["y"] for x in a["albums"] if x.get("y") and not x.get("k")), default=end)
    if a.get("type") != "Person" and last > end + 1:
        warn(f"« {a['name']} » terminé en {end}, mais un album est de {last} (à vérifier : « end » dans overrides.json)")
    return end


GROUP_TYPES = {"Group", "Orchestra", "Choir"}  # types MusicBrainz compatibles avec « [groupe] »


def merge_mb(a, m, disc, warn, checked=None, pinned=False):
    """Ajoute à l'artiste les données MusicBrainz (m : son entrée de data/cache/musicbrainz.json, vide s'il n'est pas
    identifié ; disc : albums studio par MBID). La nature écrite dans les seeds (« [solo] », « [groupe] ») prime sur
    celle de MusicBrainz, et un désaccord est signalé (homonyme probable : voir « mbid » dans overrides.json) ; la
    nature d'une ligne « * solo » ou « * groupe » (ajout depuis un classement) n'est qu'un repli. Un écart d'année
    déjà examiné (checked : data/year-checks.json, clé « Artiste|Titre », mêmes années seed et MB) n'est plus signalé.
    Identification sûre (pour déduire « m » du genre MusicBrainz) : identifiant imposé (pinned : overrides.json), un
    album des seeds retrouvé, ou, discographie jamais interrogée, le même pays dans les seeds et sur MusicBrainz.
    Discographie interrogée sans aucun album retrouvé : homonyme possible, composition laissée non vérifiée."""
    seed = a.pop("seedType", None)
    if not m.get("mbid"):
        return False
    a["mbid"] = m["mbid"]
    first = min((x["y"] for x in a["albums"] if x.get("y")), default=9999)
    if m.get("begin") and m["begin"] <= first + 1: a["begin"] = m["begin"]  # garde-fou chronologique
    if m.get("type"):
        if seed and m["type"] != seed and not (seed == "Group" and m["type"] in GROUP_TYPES):
            warn(f"MB indique {m['type']} pour « {a['name']} », marqué {'[solo]' if seed == 'Person' else '[groupe]'} "
                 "dans les seeds (gardé)")
        else:
            a["type"] = m["type"]
    v = disc.get(m["mbid"])
    n = v.get("n") if isinstance(v, dict) else v if (isinstance(v, int) and v > 6) else None
    if n:  # 0 album studio trouvé : identification douteuse, discographie traitée comme inconnue
        a["disc"] = n
    # contrôle croisé genre (personnes uniquement ; MusicBrainz écrit « male », « female », « non-binary »)
    person = a.get("type") == "Person" and m.get("type") == "Person"
    gender = (m.get("gender") or "").lower() if person else ""
    if gender == "female" and a["comp"] in ("", "m"):
        warn(f"MB indique une femme pour « {a['name']} » (marquée {a['comp'] or 'non vérifiée'})")
    if gender == "male" and a["comp"] in ("f", "nb"):
        warn(f"MB indique un homme pour « {a['name']} » (marquée {a['comp']})")
    if gender == "non-binary" and a["comp"] != "nb":
        warn(f"MB indique une personne non binaire pour « {a['name']} » (marquée {a['comp'] or 'non vérifiée'}) : "
             "nb seulement sur déclaration publique claire")
    for alb in a["albums"]:
        hit = (m.get("albums") or {}).get(alb["t"])
        if hit:
            alb["v"] = 1
            seen = (checked or {}).get(f"{a['name']}|{alb['t']}") or {}
            if hit.get("y") and alb.get("y") and abs(hit["y"] - alb["y"]) >= 1 and not alb.get("k") \
                    and (seen.get("seed"), seen.get("mb")) != (alb["y"], hit["y"]):
                warn(f"année différente pour {a['name']} – {alb['t']}: seed {alb['y']} / MB {hit['y']}")
            if hit.get("id"): alb["mb"] = hit["id"]
    sure = pinned or any(alb.get("v") for alb in a["albums"]) or (not m.get("queried") and m.get("country") == a["country"])
    a["comp"] = composition(a["comp"], m if person else dict(m, type=a.get("type")), sure)
    return sure


def seed_links(a, byname, warn):
    """Identifiants des proches écrits après « > » dans les seeds (a["seedSims"] : morceaux séparés par des virgules).
    Un nom qui contient une virgule (« Emerson, Lake & Palmer ») est recollé : la plus longue suite de morceaux qui
    forme un nom connu l'emporte. Un nom inconnu est signalé."""
    p, i, out = a["seedSims"], 0, []
    while i < len(p):
        j = next((j for j in range(len(p), i, -1) if norm(", ".join(p[i:j])) in byname), None)
        if j:
            out.append(byname[norm(", ".join(p[i:j]))])
            i = j
        else:
            warn(f"proche inconnu « {p[i]} » pour {a['name']}")
            i += 1
    return out


def version_from_describe(s):
    """« v1.3.0-4-gb968bbf » (git describe --tags --long) -> « 1.3.4 » : majeure et mineure du dernier tag, correctif =
    nombre de commits depuis ce tag."""
    m = re.fullmatch(r"v(\d+)\.(\d+)(?:\.\d+)?-(\d+)-g[0-9a-f]+", s)
    return m and f"{m[1]}.{m[2]}.{m[3]}"


def site_version():
    """Numéro de version du site (x.y.z), affiché dans le menu « Paramètres », et empreinte du
    commit. x.y : dernier tag git vX.Y.0 (un tag par jalon : v1.0.0 = passage sur GitHub Pages) ; z : commits depuis ce
    tag. Calculé à chaque construction : seul un nouveau jalon demande un tag (git tag -a vX.Y.0, puis git push --tags)."""
    try:
        run = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
        return (version_from_describe(run("describe", "--tags", "--long", "--match", "v[0-9]*")),
                run("rev-parse", "--short=7", "HEAD"))
    except (OSError, subprocess.CalledProcessError):
        return None, None


def data_date():
    """Date de la dernière modification des données (seeds, caches, traductions) : date du dernier commit qui les
    touche, ou aujourd'hui si elles ont des changements non committés. Affichée sur la page « À propos »."""
    paths = ["data/seeds", "data/cache", "data/i18n", "data/chart-years.json", "data/year-checks.json"]
    try:
        run = lambda *a: subprocess.run(["git", *a, "--", *paths], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
        if not run("status", "--porcelain"):
            return run("log", "-1", "--format=%cs") or None
    except (OSError, subprocess.CalledProcessError):
        pass
    return datetime.date.today().isoformat()



def title_contains(x, y):
    """Un titre normalisé contient l'autre, hors simple numérotation (« ledzeppelinii » / « ledzeppeliniii »)."""
    short, long_ = sorted((x, y), key=len)
    if len(short) < 6 or short not in long_:
        return False
    rest = long_.replace(short, "", 1)
    return not re.fullmatch(r"[ivx0-9]+", rest)


# corrections des crédits des classements (data/chart-fixes.json : alias d'artistes, albums attribués, compilations)
_FIX = load_json(ROOT / "data" / "chart-fixes.json", {})
CHART_ARTIST_ALIASES = _FIX.get("artist_aliases", {})
ALBUM_ARTIST = _FIX.get("album_artist", {})
ALBUM_TITLES = _FIX.get("album_titles", {})
NOT_AN_ARTIST = set(_FIX.get("not_an_artist", []))


def chart_artist_resolver(artists):
    """Nom crédité dans un classement -> id d'artiste de la base (ou None)."""
    from difflib import SequenceMatcher
    names = {}
    for a in artists.values():
        n = norm(a["name"])
        names.setdefault(n, a["id"]); names.setdefault(n.removeprefix("the"), a["id"])
    keys = list(names)

    def resolve(name):
        cands = [CHART_ARTIST_ALIASES.get(name, name), name]
        base = cands[0]
        cands.append(re.sub(r"\s+(?:&|and|with)\s+(?:the\s+|his\s+|her\s+)?[\w’'. ]+$", "", base, flags=re.I))  # « X & the Y »
        cands.append(re.sub(r"\s+(?:trio|quartet|quintet|sextet|band|orchestra)$", "", base, flags=re.I))
        cands += [p.strip() for p in re.split(r"\s*/\s*|,\s+", base)[:1]]  # collaborations : premier crédité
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
    """Entrées gardées : toutes, sauf pour une liste nationale longue (« keep_top », « keep_albums » et « country » de
    data/chart-lists.json), où seuls les artistes classés « keep_top » ou mieux, ou cités pour « keep_albums » albums,
    doivent avoir une fiche. Les autres entrées ne comptent que si l'artiste a déjà la sienne, dans le ou les pays de la liste, ou
    l'album (nom crédité autrement : « Benyamin S. ») : sinon un homonyme recevrait leurs albums (Gigi, d'Indonésie ou d'Éthiopie)."""
    def local(e):
        aid = resolve(e["artist"])
        pays = CHARTS[e["list"]]["country"]
        return aid if aid and artists[aid]["country"] in ([pays] if isinstance(pays, str) else pays) else None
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


SUB_LIMIT = 30  # 29 artistes au plus par sous-genre (règle depuis la 3.4.0, vérifiée par check.py) : un plafond, la bonne taille est de 10 à 15


def crowded(subgenres):
    """Sous-genres trop gros (SUB_LIMIT artistes ou plus) : à réduire aux artistes majeurs ou à découper."""
    return [f"{s['name']} ({len(s['artists'])})" for s in subgenres if len(s["artists"]) >= SUB_LIMIT]


FAM_LIMIT = 50  # 49 sous-genres au plus par famille (règle depuis la 3.5.0, vérifiée par check.py)


def crowded_families(families):
    """Familles trop grosses (FAM_LIMIT sous-genres ou plus) : déplacer des sous-genres vers une famille voisine, ou la couper."""
    return [f"{f['name']} ({len(f['subs'])})" for f in families if len(f["subs"]) >= FAM_LIMIT]


MAX_ALBUMS = 5  # albums affichés par artiste au plus (cas des artistes à plusieurs albums classés)
AGG_MAX = 1000  # taille du classement agrégé : 1 000 albums au plus, coupé à la dernière centaine complète


def albums_for(disc):
    """Albums affichés pour un artiste sans plusieurs albums classés, selon la taille de sa discographie (albums
    studio d'après MusicBrainz) : 3 ou moins -> 1, 4 à 6 -> 2, au-delà -> 3. Discographie inconnue : 3."""
    if disc is None:
        return 3
    return 1 if disc <= 3 else 2 if disc <= 6 else 3


def single_warnings(artists, mb, warn):
    """Signale les titres des seeds que MusicBrainz classe comme singles (enrich.py export, champ « single »). Un album
    classé n'est pas signalé : les listes critiques ne classent que des albums (« Life Is...Too Short », que
    MusicBrainz écrit « Too $hort »)."""
    for a in artists.values():
        known = (mb.get(a["id"]) or {}).get("albums") or {}
        for alb in a["albums"]:
            if known.get(alb["t"], {}).get("single") and not alb.get("c"):
                warn(f"single d'après MusicBrainz pour {a['name']}: {alb['t']!r} (mettre l'EP, l'album ou la compilation "
                     "qui le contient, ou préciser EP)")


def trim_albums(artists, subgenres, charts, limit, keep_also={}, warn=print):
    """Garde au plus `limit` albums par artiste : les mieux classés d'abord (rang du classement agrégé, puis meilleure
    position pondérée dans un classement critique, puis classement des ventes), les albums non classés ensuite.
    L'ordre d'affichage d'origine est conservé ; les albums « porte d'entrée » des sous-genres sont réindexés.
    Les albums du classement agrégé sont toujours gardés, même au-delà de `limit` (9 au plus, Bob Dylan) : la page du
    classement filtre ses albums d'après la fiche, et chaque ligne du classement mène à une fiche qui le cite.
    keep_also : {artiste: titres} toujours gardés, en plus des autres (« albums_kept » dans overrides.json)."""
    agg = {(g.get("a"), g["t"]): g["r"] for g in charts["albums"]}
    for a in artists.values():
        ranked = [i for i, x in enumerate(a["albums"]) if x.get("c")]
        if len(ranked) >= 2:  # plusieurs albums classés : jusqu'à `limit`, et seulement les classés s'il y en a 3 ou plus
            n = limit if len(ranked) < 3 else min(limit, len(ranked))
        else:  # sinon, selon la taille de la discographie (l'album classé éventuel passe en premier)
            n = albums_for(a.get("disc"))
        n = max(n, sum((a["id"], x["t"]) in agg for x in a["albums"]))
        forced = keep_also.get(a["id"], [])
        for t in set(forced) - {x["t"] for x in a["albums"]}:
            warn(f"album à garder inconnu pour {a['name']}: {t!r} (« albums_kept » dans overrides.json)")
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
    """Rapprochement direct d'une entrée de classement avec un album des seeds -> clé « artiste|album » (normalisés) ou
    None : même artiste (alias, article « The ») et même titre, ou un titre contenu dans l'autre (sauf album éponyme) ;
    artistes composés (« Simon & Garfunkel ») en dernier recours. aggregate_charts() complète par ses propres règles."""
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
                    # inclusion d'un titre dans l'autre, sauf album éponyme (« Led Zeppelin » ≠ « Led Zeppelin IV »)
                    if title_contains(nb, k) and not {nb, k} & {na, "the" + na.removeprefix("the"), cand}:
                        return v
        # artistes composés (« Simon & Garfunkel », « Eric B. & Rakim ») ou crédits avec « and »
        for k, albs in index.items():
            if len(k) > 5 and (k in na or na in k):
                nb = norm(alb)
                if nb in albs:
                    return albs[nb]
        return None
    return find


def aggregate_charts(artists):
    """Classement agrégé : chaque position vaut autant de points que son rang (1er = 1 point) ; une place dans le
    top 3 d'un classement compte trois fois dans la moyenne, dans le top 10 deux fois ; on classe par moyenne croissante, puis par nombre de classements décroissant, puis en comparant les positions triées
    (la meilleure d'abord) ; à égalité parfaite, ex aequo (rang partagé, le suivant saute : 1, 2, 2, 4).
    Les albums d'un poids total d'au moins 2 passent d'abord ; les autres suivent, par poids décroissant puis par
    moyenne. Le classement compte AGG_MAX albums au plus, coupé à la dernière centaine complète (moins de 100 : tous)."""
    find, resolve = chart_album_finder(artists), chart_artist_resolver(artists)
    plain = lambda t: t.replace("’", "'")  # apostrophe droite, comme dans les seeds
    entries = [dict(e, artist=plain(e["artist"]), album=ALBUM_TITLES.get(plain(e["album"]), plain(e["album"])))
               for e in load_json(CACHE / "charts.json", [])]  # entrées de scripts/charts.py : liste, rang, artiste, album, année
    sizes = Counter(e["list"] for e in entries)
    entries = major_entries(entries, artists, resolve, find)
    entries = [dict(e, key=find(e["artist"], e["album"]), an=norm(CHART_ARTIST_ALIASES.get(e["artist"], e["artist"])).removeprefix("the"))
               for e in entries]
    bykey = defaultdict(list)
    for a in artists.values():
        for i, alb in enumerate(a["albums"]):
            bykey[norm(a["name"]) + "|" + norm(alb["t"])].append((a, i))

    def closest(items, y, year=lambda x: x.get("y")):  # plusieurs albums possibles (titres qui ne diffèrent que par
        # une parenthèse : « Weezer (Blue Album) », « Weezer (Green Album) ») : le plus proche de l'année du classement
        return min(items, key=lambda x: abs(year(x) - y) if year(x) and y else 0)
    # regroupement : même artiste (alias résolus) et même titre, ou un titre contenu dans l'autre
    # (« The Beatles » / « The Beatles (The White Album) »), parenthèses ignorées
    TITLE_ALIASES = {"whitealbum": "thebeatles", "thewhitealbum": "thebeatles", "blond": "blonde",
                     "threefeethighandrising": "3feethighandrising"}

    def uncensor(t):  # « F*****g », « F**k », « Sh*t » : mots censurés par certaines listes
        t = re.sub(r"(?i)\bf[*•]+(?:in)?g\b|\bf[*•]+ing\b", "fucking", t)
        return re.sub(r"(?i)\bf[*•]+k\b", "fuck", re.sub(r"(?i)\bsh?[*•]+t\b", "shit", t))

    def tn(t):
        t = uncensor(t)
        n = norm(re.sub(r"\s*[\(\[].*?[\)\]]", "", t)) or norm(t)
        return TITLE_ALIASES.get(n, n)
    from difflib import SequenceMatcher

    def canon_t(t):  # forme comparable : variantes courantes neutralisées
        t = norm(uncensor(t))
        for a, b in (("volume", "vol"), ("street", "st"), ("and", ""), ("three", "3"), ("fking", "fucking"), ("fcking", "fucking")):
            t = t.replace(a, b)
        return TITLE_ALIASES.get(t, t)

    def nums(t):  # numérotation finale (II, III, 2…) : deux albums de numéros différents ne fusionnent jamais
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
        if e["artist"] in ALBUM_ARTIST:  # compilation attribuable à un artiste (producteur)
            e = dict(e, artist=ALBUM_ARTIST[e["artist"]].get(e["album"], e["artist"]))
        # artiste et album inversés par la source : NME seulement (ailleurs, un titre peut être le nom d'un autre artiste)
        if e["list"] == "nme-500" and not e["key"] and not aid_of(e) and resolve(e["album"]):
            e = dict(e, artist=e["album"], album=e["artist"])
        if re.fullmatch(r"[IVX]+", e["album"].strip()):  # titre réduit à un numéro (« IV ») : préfixé par l'artiste
            e = dict(e, album=e["artist"] + " " + e["album"].strip())
        an = an_of(e)
        g = None
        # artistes candidats : même nom, ou nom très proche (fautes de frappe) parmi ceux de même initiale
        for c in buckets[an[:2]]:
            if not (c["an"] == an or (min(len(an), len(c["an"])) >= 5 and SequenceMatcher(None, an, c["an"]).ratio() >= 0.85)):
                continue
            if (e["key"] and c.get("key") == e["key"]) or same_title(e, c):
                if not any(r[0] == e["list"] for r in c["ranks"]):  # jamais deux entrées d'une même liste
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
            # à égalité, la dernière ligne des seeds (deux artistes de même nom normalisé)
            a, i = closest(bykey[e["key"]][::-1], e.get("y"), lambda ai: ai[0]["albums"][ai[1]].get("y"))
            g.update(key=e["key"], t=a["albums"][i]["t"], ar=a["name"], a=a["id"], y=a["albums"][i].get("y"))
    # chaque album classé apparaît sur la fiche de son artiste (ajouté s'il n'y est pas encore) ;
    # les badges viennent du regroupement (toutes listes, y compris les titres orthographiés autrement)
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
            # année inconnue : champ absent, comme pour les albums des seeds (la base compacte l'omet aussi)
            added[aid].append((g["ranks"][0][1], {"t": g["t"], **({"y": y} if y else {}), "c": tags, "ch": 1}))
            g["y"] = y
        g.update(a=aid, ar=a["name"])
    for aid, lst in added.items():
        artists[aid]["albums"] += [x for _, x in sorted(lst, key=lambda t: t[0])]
    years = load_json(ROOT / "data" / "chart-years.json", {})  # années absentes des sources
    for a in artists.values():
        for x in a["albums"]:
            if not x.get("y") and years.get(a["name"] + "|" + x["t"]):
                x["y"] = years[a["name"] + "|" + x["t"]]
    for g in groups.values():
        if g.get("a") and not g.get("y"):
            g["y"] = next((x.get("y") for x in artists[g["a"]]["albums"] if x["t"] == g["t"]), None)
    (REPORTS / "charts-artistes-absents.tsv").write_text(
        "".join(f"{n}\t" + " ; ".join(f"{t} ({y})" for t, y in v) + "\n" for n, v in sorted(absent.items())), encoding="utf-8")

    # pondération : un classement tous genres confondus vaut 1, un classement consacré à un genre vaut 0,5.
    # Une position y compte double (10e du classement metal = 20 points) et la présence ne compte que pour moitié :
    # un poids total d'au moins 2 (deux classements généralistes, ou un généraliste et deux de genre…) place l'album
    # dans la tête du classement ; les albums de poids moindre suivent (poids décroissant, puis moyenne).
    out = []
    for g in groups.values():
        crit = [(l, p) for l, p in g["ranks"] if chart_weight(l)]  # poids 0 : liste exclue du calcul (la liste des ventes compte comme un classement normal)
        pts = sorted(p / chart_weight(l) for l, p in crit) or [0]
        w = sum(chart_weight(l) for l, _ in crit)
        # une place dans le top 3 d'un classement compte trois fois dans la moyenne, dans le top 10 deux fois
        def mult(p):
            return 3 if p <= 3 else 2 if p <= 10 else 1
        num = sum(mult(p) * p / chart_weight(l) for l, p in crit)
        den = sum(mult(p) for _, p in crit) or 1
        mean = num / den
        g["m"] = round(mean, 2)
        g["ranks"].sort(key=lambda r: r[1])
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
    """Texte coupé à n caractères au plus, sur une fin de mot."""
    return text if len(text) <= n else text[:n - 1].rsplit(" ", 1)[0].rstrip(",;:·—") + "…"


def pages(db):
    """Une page HTML par adresse du site, pour l'aperçu des liens partagés et les moteurs de recherche : route (#/…),
    titre, titre d'aperçu, description et image (une par famille, sinon l'image générale), en anglais."""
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
    # langues du site : leur nom dans leur propre langue (src/i18n/<code>.json), la langue par défaut en tête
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
                                         country(a["country"]) if a.get("country") else ""]))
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


# langues parlées dans chaque pays, la principale d'abord (domaines de Wikipédia) : article Wikipédia d'un artiste qui n'en a
# dans aucune langue du site. Seulement les pays dont une langue n'est pas l'anglais, le français ou l'espagnol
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
# grandes Wikipédias en alphabet latin, hors langues du site, par nombre de lecteurs (les petites et celles écrites
# surtout par des robots passent après la langue de l'artiste)
LATIN_WIKIS = "de pt it nl pl sv cs ca fi no da hu ro tr id hr sk sl et lt vi gl eu ms".split()


def wiki_fallback(a, w):
    """Langue de l'article d'un artiste qui n'en a dans aucune langue du site (w : {langue: titre}) : celle de son pays si elle s'écrit en alphabet
    latin, sinon une grande langue en alphabet latin, sinon celle de son pays (Hangul, cyrillique…), sinon une autre."""
    own = COUNTRY_LANGS.get(a.get("country"), [])
    order = [l for l in own if l in LATIN_WIKIS] + LATIN_WIKIS + own + sorted(w)
    return next(l for l in order if l in w)


def wiki_links(artists, code):
    """Article Wikipédia de chaque artiste pour la langue code, dans l'ordre des artistes de la base (même numéro que
    dans assets/db.js) : titre dans cette langue, sinon ["en", titre] en anglais, sinon dans une autre langue du site
    (["fr", titre]…), sinon dans celle que choisit wiki_fallback() (["ko", titre]…) ; 1 à la place du titre quand c'est le nom de l'artiste, 0 sans article.
    Duo sans article commun : liste des articles de chacun ([["fr", titre], ["en", titre]])."""
    out, site = [], sorted(ui_languages())
    best = lambda a, w: next((l for l in (code, "en", *site) if l in w), None) or (wiki_fallback(a, w) if w else None)
    for a in artists:
        w = a.get("wiki") or {}
        if isinstance(w, list):
            out.append([[l, x[l]] for x in w if x for l in [best(a, x)]] or 0)  # un des deux peut n'avoir aucun article
            continue
        l = best(a, w)
        t = 1 if l and w[l] == a["name"] else w.get(l, 0)
        out.append(t if l in (code, None) else [l, t])
    while out and out[-1] == 0:
        out.pop()
    return out


def write_site(payload, db):
    """Site complet dans _site/, vidé puis reconstruit à chaque fois :
    - src/static/ copié tel quel (polices, logo, icônes, manifeste, images d'aperçu, favicon) ;
    - assets/app.css, assets/app.js (copies de src/) et assets/db.js (base compacte, window.MI_DB), appelés avec
      ?v=<empreinte> pour que le navigateur et GitHub Pages servent tout de suite la nouvelle version ;
    - une page par adresse (pages()) : index.html à la racine et <route>/index.html (/artist/the-beatles/index.html…),
      toutes tirées du gabarit src/index.html (chemins absolus : le site est servi en http, jamais en file://) ;
      robots.txt (pas d'indexation par les moteurs de recherche, voir ROBOTS) ;
    - 404.html (même gabarit) et le catalogue du design system (docs/design-system/) ;
    - l'API statique en lecture seule, api/*.json (scripts/api.py)."""
    src = ROOT / "src"
    if SITE.exists():
        shutil.rmtree(SITE)
    shutil.copytree(src / "static", SITE)
    out = SITE / "assets"
    # fond de la carte, chargé par app.js à la première visite de /map/ : appelé lui aussi avec ?v=<empreinte>
    world = hashlib.sha1((src / "static" / "assets" / "world.js").read_bytes()).hexdigest()[:8]
    app_js = (src / "app.js").read_text(encoding="utf-8")
    assert app_js.count("/*__WORLDJS__*/") == 1
    files = {
        "app.css": (src / "style.css").read_text(encoding="utf-8"),
        "app.js": app_js.replace("/*__WORLDJS__*/", f"/assets/world.js?v={world}"),
        "db.js": "window.MI_DB = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n",
    }
    # une langue = assets/i18n/<code>.js : textes de l'interface (clés manquantes prises dans la langue par défaut) et
    # noms des données (manquants : ceux de la langue par défaut, sinon ceux des seeds, gardés par app.js)
    langs, ui = ui_languages(), {}
    for code, d in langs.items():
        ui[code] = {**{k: v for k, v in langs[DEFAULT_LANG].items() if k != "_lang"}, **{k: v for k, v in d.items() if k != "_lang"}}
        tr = {} if code == DATA_LANG else {k: {**db["i18n"].get(DEFAULT_LANG, {}).get(k, {}), **db["i18n"].get(code, {}).get(k, {})}
                                            for k in I18N_KINDS}
        pack = {"name": d["_lang"]["name"], "locale": d["_lang"]["locale"], "ui": ui[code],
                "data": {k: tr.get(k, {}) for k in I18N_KINDS}, "wiki": wiki_links(db["artists"], code)}
        files[f"i18n/{code}.js"] = (f"(window.MI_I18N = window.MI_I18N || {{}})[{json.dumps(code)}] = "
                                    + json.dumps(pack, ensure_ascii=False, separators=(",", ":")) + ";\n")
    (out / "i18n").mkdir()
    ver = {}
    for name, text in files.items():
        (out / name).write_text(text, encoding="utf-8")
        ver[name] = hashlib.sha1(text.encode("utf-8")).hexdigest()[:8]
    asset = lambda name: f"/assets/{name}?v={ver[name]}"
    lang_js = (src / "lang.js").read_text(encoding="utf-8").strip()
    boot = {"def": DEFAULT_LANG, "langs": {c: {"name": d["_lang"]["name"], "src": asset(f"i18n/{c}.js")} for c, d in langs.items()},
            "db": asset("db.js"), "app": asset("app.js")}
    tpl = fill_i18n((src / "index.html").read_text(encoding="utf-8"), ui[DEFAULT_LANG])
    locale_og = lambda c: langs[c]["_lang"]["locale"].replace("-", "_")
    og_locales = "\n".join([f'<meta property="og:locale" content="{locale_og(DEFAULT_LANG)}">']
                           + [f'<meta property="og:locale:alternate" content="{locale_og(c)}">' for c in langs if c != DEFAULT_LANG])
    for mark, val in (("/*__CSS__*/", asset("app.css")), ("/*__BOOT__*/", json.dumps(boot, ensure_ascii=False)),
                      ("/*__LANGJS__*/", lang_js), ("__OGLOCALES__", og_locales), ("__LANG__", DEFAULT_LANG)):
        assert tpl.count(mark) == 1, mark
        tpl = tpl.replace(mark, val)
    urls, written = [], {}
    for p in pages(db):
        path = p["route"][1:].strip("/")  # "" pour l'accueil, "artist/the-beatles"…
        url = f"{SITE_URL}/{path + '/' if path else ''}"
        page = tpl
        for mark, val in (("__TITLE__", p["title"]), ("__OGTITLE__", p["og"]), ("__DESC__", p["desc"]),
                          ("__URL__", url), ("__IMAGE__", p["img"][0]), ("__IMAGEALT__", p["img"][1])):
            page = page.replace(mark, html.escape(val, quote=True))
        assert not re.search(r"__(TITLE|OGTITLE|DESC|URL|IMAGE|IMAGEALT)__", page), p["route"]
        dest = SITE / path / "index.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(page, encoding="utf-8")
        urls.append(url)
        written[p["route"]] = page
    (SITE / "robots.txt").write_text(ROBOTS, encoding="utf-8")
    # page 404 de GitHub Pages : même gabarit (en-tête complet) ; l'application affiche « Page introuvable » (notFound()),
    # la classe p404 retire la colonne des filtres dès l'affichage. Ni adresse canonique ni og:url : elle sert partout
    p404 = re.sub(r'<(?:link rel="canonical"|meta property="og:url")[^>]*>\n', "", tpl)
    title, (img, alt) = ui[DEFAULT_LANG]["page.not_found"], next(p["img"] for p in pages(db) if p["route"] == "#/")
    for mark, val in (("__TITLE__", f"{title} - Musica Incognita"), ("__OGTITLE__", title),
                      ("__DESC__", ui[DEFAULT_LANG]["page.not_found_explain"]), ("__IMAGE__", img), ("__IMAGEALT__", alt)):
        p404 = p404.replace(mark, html.escape(val, quote=True))
    assert p404.count("<body>") == 1 and "__URL__" not in p404
    p404 = p404.replace("<body>", '<body class="p404">')
    # GitHub Pages n'a qu'une page 404, celle de la racine : sous /classical/, elle écrit à sa place celle du site classique ;
    # <plaintext> neutralise la suite de la page (ni ses scripts, ni ses styles ne sont lus). Provisoire, jusqu'au gabarit commun
    assert p404.count("<head>\n") == 1
    p404 = p404.replace("<head>\n", "<head>\n<script>if (location.pathname.startsWith('/classical/')) { const x = new XMLHttpRequest();"
                        " x.open('GET', '/classical/404.html', false); x.send(); document.write(x.responseText + '<plaintext hidden>');"
                        " addEventListener('DOMContentLoaded', () => document.querySelector('plaintext').remove()); }</script>\n")
    (SITE / "404.html").write_text(p404, encoding="utf-8")
    # catalogue du design system, servi sur /docs/design-system/catalogue.html
    sys.path.insert(0, str(ROOT / "scripts"))
    import catalogue
    ds = SITE / "docs" / "design-system"
    ds.mkdir(parents=True)
    shutil.copy(ROOT / "docs" / "design-system" / "catalogue.css", ds)
    catalogue.write(ds / "catalogue.html", ver["app.css"])
    catalogue.write(ds / "catalogue.fr.html", ver["app.css"], fr=True)
    import api  # API statique en lecture seule : _site/api/ (scripts/api.py, docs/api.md)
    api.write(SITE / "api", db, SITE_URL)
    return len(urls)


# champs d'un artiste et d'un album dans la base compacte, dans cet ordre (unpack() dans src/app.js : mêmes listes)
ART_KEYS = ("id", "name", "country", "comp", "albums", "subs", "sim", "begin", "end", "type")
ALB_KEYS = ("t", "y", "c", "k", "ch")
TYPE_CODE = {"Person": "P", "Group": "G", "Choir": "C", "Orchestra": "O", "Character": "H", "Other": "X"}  # unpack() : TYPES


def fill_i18n(page, ui):
    """Textes fixes d'une page écrits dans une langue (celle par défaut) : contenu des éléments data-i18n="clé" et
    attributs data-i18n-placeholder / -title / -aria-label="clé" ; la page s'affiche ainsi traduite avant le JavaScript."""
    page = re.sub(r'(data-i18n="([\w.]+)"[^>]*>)[^<]*', lambda m: m.group(1) + html.escape(ui[m.group(2)], quote=False), page)
    return re.sub(r'data-i18n-(placeholder|title|aria-label)="([\w.]+)"',
                  lambda m: f'{m.group(0)} {m.group(1)}="{html.escape(ui[m.group(2)], quote=True)}"', page)


def compact(db):
    """Version allégée de la base du site (assets/db.js) (data/db.json reste complet).

    - retire les champs que la page n'utilise pas : identifiants MusicBrainz (artistes, albums), articles Wikipédia
      (servis avec la langue, assets/i18n/<code>.js),
      album vérifié (v), score moyen du classement (m), compteurs MusicBrainz des stats ;
    - désigne les artistes par leur numéro (position dans artists) : artistes proches, artistes
      des sous-genres, artiste d'un album du classement (dont le nom crédité devient inutile) ;
    - un artiste proche « même scène » seulement est un simple numéro, sinon [numéro, raisons] ;
    - type d'artiste MusicBrainz codé sur une lettre (TYPE_CODE) ;
    - artistes et albums en tableaux de valeurs dans l'ordre de ART_KEYS / ALB_KEYS (null = champ absent, valeurs
      null finales retirées) plutôt qu'en objets : les noms de champs ne sont pas répétés ;
    - identifiant d'un artiste omis (null) quand il vaut slug(nom), soit presque toujours ; sous-genres d'un
      artiste désignés par leur numéro (position dans subgenres) ;
    - sans les traductions des données (i18n), servies à part, langue par langue (assets/i18n/<code>.js).
    unpack() dans src/app.js reconstruit au chargement la structure de data/db.json.
    """
    idx = {a["id"]: i for i, a in enumerate(db["artists"])}
    sidx = {s["id"]: i for i, s in enumerate(db["subgenres"])}
    def row(d, keys):
        assert set(d) <= set(keys), sorted(set(d) - set(keys))  # nouveau champ : à ajouter à ART_KEYS / ALB_KEYS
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
        d["subs"] = [sidx[x] for x in a["subs"]]
        d["sim"] = [idx[b] if why == "s" else [idx[b], why] for b, why in a["sim"]]
        artists.append(row(d, ART_KEYS))
    subgenres = [dict(s, artists=[idx[x] for x in s["artists"]]) for s in db["subgenres"]]
    albums = []
    for g in db["charts"]["albums"]:
        d = {k: v for k, v in g.items() if k != "m"}
        if d.get("a"):
            d["a"] = idx[d["a"]]
            d.pop("ar", None)
        albums.append(d)
    stats = {k: v for k, v in db["stats"].items() if k not in ("mb", "verifiedAlbums", "withWomen", "families")}
    out = dict(db, artists=artists, subgenres=subgenres, charts=dict(db["charts"], albums=albums), stats=stats)
    del out["i18n"]
    return out


RELATED = 10       # artistes proches d'une fiche
RELATED_SCENE = 3  # au moins autant pour chacun de ses sous-genres (s'il y en a assez), quitte à dépasser RELATED

ERA_STEP = 5         # écart d'époque compté par pas de 5 ans : en deçà, l'ordre des seeds (les plus connus) départage
OTHER_COUNTRY = 10   # un autre pays éloigne autant que 10 ans
UNKNOWN_ERA = 15     # écart supposé quand un des deux n'a pas d'album daté


def era(a):
    """Époque d'un artiste : année médiane de ses albums (None sans album daté)."""
    years = [x["y"] for x in a["albums"] if x.get("y")]
    return statistics.median(years) if years else None


def distance(a, b):
    """Éloignement de deux artistes de même parenté (liens, sous-genres communs) : époque, puis pays."""
    ya, yb = era(a), era(b)
    gap = UNKNOWN_ERA if ya is None or yb is None else abs(ya - yb)
    return (gap + (OTHER_COUNTRY if a["country"] != b["country"] else 0)) // ERA_STEP


def band_links(artists, members, overrides={}):
    """Artistes liés par un groupe : {paire: code}, « g » pour (groupe, un de ses membres qui a sa fiche), dans ce sens, « m » pour
    deux membres d'un même groupe (paire triée) (members : data/cache/members.json, rapproché par identifiant MusicBrainz).
    Dans overrides.json, « not_members » : fiches à ne pas compter (musicien d'une tournée, sans album avec le groupe) ;
    « members » : fiches à ajouter (membre connu de MusicBrainz sous un autre nom : MF DOOM, « Zev Love X » dans KMD)."""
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
    """Artistes d'une même famille : {paire triée: code}, « p » pour des parents, « c » pour un couple marié (family :
    data/cache/family.json, d'après Wikidata). Dans overrides.json, « family » ajoute des parents à un artiste,
    « not_family » retire un parent ou un conjoint (lien lointain, non établi ou faux)."""
    both = lambda field: {tuple(sorted((a, b))) for a, o in overrides.items() for b in o.get(field, [])}
    pairs = {tuple(sorted(p[:2])): "c" if p[2] == "spouse" else "p" for p in family}
    pairs.update(dict.fromkeys(both("family"), "p"))
    out = both("not_family")
    return {p: why for p, why in sorted(pairs.items()) if p not in out and p[0] in artists and p[1] in artists}


def pick_related(a, ranked, artists, band=0):
    """Artistes proches gardés, parmi tous ses voisins rangés du plus proche au moins proche : les RELATED premiers (ou
    les « band » premiers, son groupe, les membres de celui-ci, ses parents et conjoints, et RELATED_SCENE autres), puis de quoi avoir RELATED_SCENE artistes de
    chacun de ses sous-genres (Ulver : black metal, mais aussi trip-hop)."""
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
    mb = load_json(CACHE / "musicbrainz.json", {})
    disc = load_json(CACHE / "raw" / "mb_disc.json", {})  # nombre d'albums studio par MBID (enrich.py mbdisc)
    ov = load_json(OVERRIDES, {})
    year_checks = load_json(ROOT / "data" / "year-checks.json", {})  # écarts d'année déjà examinés
    life = load_json(CACHE / "life.json", {})  # année de fin par MBID (enrich.py life)
    wikidata = load_json(CACHE / "wikidata.json", {})  # éléments Wikidata par MBID (enrich.py wiki)
    site_langs = ui_languages()
    wikinames = load_json(CACHE / "wikidata-names.json", {})  # par titre d'article, artistes sans élément par MBID

    # --- Enrichissement MusicBrainz ------------------------------------------------
    for a in artists.values():
        o = ov.get(a["id"], {})
        sure = merge_mb(a, mb.get(a["id"]) or {}, disc, warn, year_checks, pinned=bool(o.get("mbid")))
        if o.get("country"): a["country"] = o["country"]
        # élément Wikidata : celui de son MBID (sûr si l'identification MusicBrainz l'est, ou si Wikidata donne le pays
        # des seeds), sinon celui trouvé par le titre de l'article (enrich.py : un seul candidat, tout concorde)
        e = wiki_item(a, wikidata.get(a.get("mbid") or "", []), warn)
        if a["id"] in wikinames and e and (o.get("q") or not set(e["wiki"]) & set(site_langs)):
            e = None  # élément imposé, ou article dans une langue du site trouvé par son titre : préféré à un article dans une autre langue
        if e is not None:
            sure = sure or a["country"] in (e.get("cc") or [])
        elif a["id"] in wikinames:
            e, sure = wikinames[a["id"]], True
        if e and sure and "comp" not in o:
            a["comp"] = wiki_composition(a, e, warn)
        if "comp" in o: a["comp"] = o["comp"]
        # articles Wikipédia {langue: titre} : ceux de cet élément ; « wiki » dans overrides.json les impose
        # ({langue: titre}) ou les retire (null)
        wiki = o["wiki"] if "wiki" in o else (e or {}).get("wiki")
        # une liste pour un duo sans article commun (« q » : deux éléments)
        if wiki: a["wiki"] = [dict(sorted(w.items())) for w in wiki] if isinstance(wiki, list) else dict(sorted(wiki.items()))

    # badges des classements : posés par aggregate_charts() à partir de data/cache/charts.json (scripts/charts.py)
    charts = aggregate_charts(artists)
    single_warnings(artists, mb, warn)
    for a in artists.values():  # après les classements : leurs albums servent au contrôle
        a["end"] = life_end(a, life, ov.get(a["id"], {}), warn)
    trim_albums(artists, subgenres, charts, MAX_ALBUMS, {i: o["albums_kept"] for i, o in ov.items() if "albums_kept" in o}, warn)

    # --- Similarités ----------------------------------------------------------------
    edges = defaultdict(lambda: defaultdict(float))
    reasons = defaultdict(lambda: defaultdict(set))

    def link(x, y, w, why, back=None):  # back : raison vue de y, si elle diffère
        if x == y: return
        edges[x][y] += w; edges[y][x] += w
        reasons[x][y].add(why); reasons[y][x].add(back or why)

    for a in artists.values():
        for b in seed_links(a, byname, warn):
            link(a["id"], b, 5, "e")
    for (x, y), why in band_links(artists, load_json(CACHE / "members.json", {}), ov).items():
        link(x, y, 0, why, "b" if why == "g" else None)  # g : y est un membre de x ; b : x est le groupe de y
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
        # son groupe (ou ses membres, pour un groupe), les autres membres de son groupe, ses parents, ses conjoints, puis liens éditoriaux et scène :
        # sous-genres communs, époque et pays, ordre des seeds
        ranked = sorted(nb, key=lambda b: (not why[b] & {"g", "b"}, "m" not in why[b], "p" not in why[b], "c" not in why[b], -nb[b], distance(a, artists[b]), order(b)))
        a["sim"] = [[b, "".join(sorted(why[b]))] for b in pick_related(a, ranked, artists, sum(bool(w & {"g", "b", "m", "p", "c"}) for w in why.values()))]

    # --- Sortie -------------------------------------------------------------------
    out_artists = []
    for a in sorted(artists.values(), key=lambda a: a["order"]):
        d = {k: a[k] for k in ("id", "name", "country", "comp", "albums", "subs", "sim")}
        for k in ("begin", "end", "type", "mbid", "wiki"):
            if a.get(k) is not None: d[k] = a[k]
        out_artists.append(d)
    used = sorted({a["country"] for a in artists.values()})
    for c in used:
        if c not in COUNTRIES: warn(f"pays sans nom: {c}")
    # traductions des données (familles, sous-genres, pays, noms des classements) : data/i18n/<code>.json
    i18n = data_translations()
    for code, tr in i18n.items():
        for s in subgenres:
            if s["id"] not in tr["subgenres"]: warn(f"sous-genre sans traduction ({code}): {s['id']}")
        for f in families:
            if f["id"] not in tr["families"]: warn(f"famille sans traduction ({code}): {f['id']}")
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
    n_pages = write_site(compact(db), db)
    (REPORTS / "build-warnings.txt").write_text("\n".join(warnings) + "\n", encoding="utf-8")
    st = db["stats"]
    print(f"{st['artists']} artistes, {st['albums']} albums, {st['subgenres']} sous-genres, "
          f"{st['families']} familles, {st['countries']} pays, {st['withWomen']} artistes femmes ou groupes avec au moins une femme")
    print(f"MusicBrainz: {st['mb']} artistes identifiés, {st['verifiedAlbums']} albums vérifiés")
    print(f"{len(warnings)} avertissements -> data/reports/build-warnings.txt")
    print(f"site -> _site/ ({n_pages} pages ; en local : python3 scripts/make.py serve)", flush=True)
    # site classique (classical/), dans le même _site/ et avec le même numéro de version : toujours reconstruit avec le site principal
    if code := subprocess.run([sys.executable, str(ROOT / "classical" / "scripts" / "build.py"), version or "?"]).returncode:
        sys.exit(code)


if __name__ == "__main__":
    main()
