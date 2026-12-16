#!/usr/bin/env python3
"""Vérifie et enrichit la base via MusicBrainz (API publique, sans clé ni jeton).

Étapes (toutes incrémentales, résultats bruts en cache dans data/cache/raw/) :
  mb      recherche des artistes sur MusicBrainz (requêtes groupées), choix du bon candidat
  mbrg    pour les albums non trouvés : liste complète des release groups MusicBrainz
  mbdisc  taille de la discographie (albums studio) -> nombre d'albums affichés par artiste
  export  écrit data/cache/musicbrainz.json pour build.py
  life    dates de fin (décès, séparation) des artistes identifiés -> data/cache/life.json (après export)
  members membres des groupes (relations MusicBrainz) -> data/cache/members.json (après export)
  wiki    Wikidata (CC0), par identifiant MusicBrainz : article Wikipédia dans chaque langue du site, pays et date
          (naissance ou création) pour le contrôle croisé -> data/cache/wikidata.json (après export)
  family  liens de parenté entre artistes de la base, d'après Wikidata -> data/cache/family.json (après wiki)

ListenBrainz n'est pas utilisé (il demande un jeton personnel), par choix.

Une réponse définitive (trouvé, ou 404 : rien) est mise en cache ; un échec réseau (coupure, 503 répétés) ne l'est
jamais : l'entrée sera redemandée au prochain passage.

Usage : python3 scripts/enrich.py [--retry-empty] [--refresh-life] [étape ...]   (sans étape : toutes)
  --refresh-life  redemande les dates de fin des artistes qui n'en avaient pas (décès, séparations depuis le dernier
                  passage) ; à lancer avec l'étape life
  --retry-empty  redemande les recherches et discographies vides du cache (anciens échecs réseau possibles)
"""
import json, os, sys, time, re, urllib.request, urllib.parse, urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import build  # noqa: E402

ROOT = build.ROOT
RAW = ROOT / "data" / "cache" / "raw"
RAW.mkdir(parents=True, exist_ok=True)
UA = build.USER_AGENT
norm = build.norm

_last = {"mb": 0.0, "wd": 0.0}
_stats = {"retry": 0, "failed": 0}


class NetworkError(Exception):
    """Pas de réponse définitive après tous les essais (coupure, 429/5xx répétés) : rien ne doit être mis en cache."""


def get(url, kind="mb", data=None, tries=5, ctype="application/json"):
    gap = float(os.environ.get("MB_GAP", "1.6")) if kind == "mb" else 2.0
    for i in range(tries):
        wait = _last[kind] + gap - time.time()
        if wait > 0:
            time.sleep(wait)
        _last[kind] = time.time()
        hdr = {"User-Agent": UA, "Accept": "application/json"}
        if data: hdr["Content-Type"] = ctype
        req = urllib.request.Request(url, data=data, headers=hdr)
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504):
                _stats["retry"] += 1
                time.sleep(2 + i); continue
            if e.code in (401, 403):  # refus, souvent passager : jamais « rien trouvé », rien n'est mis en cache
                if i < 2:
                    time.sleep(5); continue
                break
            if e.code in (400, 404):  # réponse définitive : rien à trouver
                print(f"\n  HTTP {e.code} ignoré : {url[:120]}", flush=True)
                return None
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError):  # ou réponse tronquée
            time.sleep(3 * (i + 1))
    _stats["failed"] += 1
    raise NetworkError(url)


def write(path, text):
    """Écriture atomique en UTF-8 : un arrêt (Ctrl+C) pendant l'écriture laisse l'ancien fichier intact."""
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def jload(name, default):
    p = RAW / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def jsave(name, obj):
    write(RAW / name, json.dumps(obj, ensure_ascii=False))


def search_name(name):
    return re.sub(r"\s*\((?:[A-Z]{2}|italo disco)\)$", "", name)  # « Magma (KR) » : pays ajouté pour distinguer un homonyme


def load_artists():
    """Artistes des seeds ; « pin » : identifiant MusicBrainz imposé par data/overrides.json (« mbid », None = ne pas
    identifier), pour corriger un homonyme que choose() ne peut pas départager ; « album_ids » : identifiants imposés à des
    albums (« album_mbid »), quand un autre disque de l'artiste porte le même titre."""
    _, _, artists, _ = build.parse_seeds(lambda *_: None)
    for aid, o in build.load_json(build.OVERRIDES, {}).items():
        if aid in artists and "mbid" in o:
            artists[aid]["pin"] = o["mbid"]
        if aid in artists and "album_mbid" in o:
            artists[aid]["album_ids"] = o["album_mbid"]
    return artists


def candidate(r, score=None):
    """Candidat tel que gardé dans mb_candidates.json, depuis un artiste de l'API MusicBrainz (recherche ou fiche)."""
    return {"mbid": r["id"], "name": r["name"], "score": r.get("score", 0) if score is None else score,
            "country": r.get("country"), "area": (r.get("area") or {}).get("name"), "type": r.get("type"),
            "gender": r.get("gender"), "begin": ((r.get("life-span") or {}).get("begin") or "")[:4],
            "dis": r.get("disambiguation", "")}


# ---------------------------------------------------------------- MusicBrainz search
def stage_mb(artists):
    cand = jload("mb_candidates.json", {})
    todo = [a for a in artists.values() if a["id"] not in cand]
    print(f"[mb] {len(todo)} artistes à chercher")

    def pick(a, results):
        n = norm(search_name(a["name"]))
        out = []
        for r in results:
            names = [r["name"]] + [x.get("name", "") for x in r.get("aliases", [])]
            if any(norm(x) == n for x in names) or norm(r["name"]).replace("the", "") == n.replace("the", ""):
                out.append(candidate(r))
        return out

    batch = 8
    for i in range(0, len(todo), batch):
        grp = todo[i:i + batch]
        q = " OR ".join('artist:"%s"' % search_name(a["name"]).replace('"', '') for a in grp)
        try:
            d = get("https://musicbrainz.org/ws/2/artist/?" + urllib.parse.urlencode({"query": q, "fmt": "json", "limit": 100}))
        except NetworkError:
            continue  # groupe redemandé au prochain passage
        res = (d or {}).get("artists", [])
        for a in grp:
            c = pick(a, res)
            if not c:  # repli : requête individuelle
                try:
                    d2 = get("https://musicbrainz.org/ws/2/artist/?" + urllib.parse.urlencode(
                        {"query": 'artist:"%s" OR alias:"%s"' % ((search_name(a["name"]).replace('"', ''),) * 2), "fmt": "json", "limit": 25}))
                except NetworkError:
                    continue
                c = pick(a, (d2 or {}).get("artists", []))
            cand[a["id"]] = c
        jsave("mb_candidates.json", cand)
        print(f"  {min(i + batch, len(todo))}/{len(todo)}", end="\r", flush=True)
    # identifiant imposé (overrides.json) absent des résultats de la recherche (nom dans un autre alphabet…) : sa fiche
    pins = [a for a in artists.values() if a.get("pin") and a["id"] in cand and all(c["mbid"] != a["pin"] for c in cand[a["id"]])]
    for a in pins:
        try:
            r = get(f"https://musicbrainz.org/ws/2/artist/{a['pin']}?fmt=json")
        except NetworkError:
            continue
        if r:
            cand[a["id"]].append(candidate(r, 100))
            jsave("mb_candidates.json", cand)
        else:
            print(f"\n  identifiant imposé introuvable sur MusicBrainz pour « {a['name']} » : {a['pin']}")
    print(f"\n  échecs réseau (redemandés au prochain passage) : {_stats['failed']}" if _stats["failed"] else "")


COUNTRY_BONUS = 8  # candidat du pays de la seed : départage des homonymes de scores proches, sans écraser un écart net


def foreign(a, c):
    """Candidat d'un autre pays que la seed. Un candidat sans pays n'est pas étranger : la recherche MusicBrainz ne
    donne souvent qu'une ville (« Berkeley », « Wallsend »), y compris pour l'artiste le plus connu du nom."""
    return bool(c.get("country")) and c["country"] != a["country"] and c["country"] not in ("XE", "XW")


def ranked_candidates(a, cand):
    """Candidats plausibles (pays de la seed ou inconnu) d'abord, puis par score MusicBrainz décroissant."""
    return sorted(cand.get(a["id"], []), key=lambda x: (foreign(a, x), -x["score"]))


def to_check(a, cand):
    """Candidats dont la discographie vaut d'être interrogée (mbrg) : les trois plausibles les mieux notés et les trois
    mieux notés tous pays confondus (l'artiste peut être rattaché à un autre pays que la seed sur MusicBrainz)."""
    c = cand.get(a["id"], [])
    return list({x["mbid"]: x for x in ranked_candidates(a, cand)[:3] + sorted(c, key=lambda x: -x["score"])[:3]}.values())


# ---------------------------------------------------------------- album matching
def tnorm(t):
    t = re.sub(r"\(.*?\)|\[.*?\]", "", t)
    return norm(t)


# ordre de préférence des types de release-group ; un EP n'égale un album que si la seed le dit (« k ») ; un single ne
# sert qu'à reconnaître l'artiste : ce n'est pas un album (signalé par build.py)
RG_TYPE_ORDER = {"Album": 0, None: 1, "EP": 2, "Single": 3}
SEED_KIND_TYPE = {"EP": "EP"}
# release-group qui désigne une autre version, écarté sauf si la seed la nomme (« Thousand Knives (Thundercat remodel) »)
DERIVED = re.compile(r"\b(remix(es|ed)?|remodel(led)?|edits?|versions?|mixes|reworks?|rmx)\b", re.I)


def match_album(title, rgs, year=None, kind=None):
    """Release-group correspondant au titre ; parmi plusieurs candidats (single ou EP homonymes, rééditions, coffrets),
    préfère un album (ou, à égalité, un EP si la seed le dit : `kind`), puis l'année la plus proche de celle de la seed
    (ou la plus ancienne). Pour un album de la seed, un single ou un EP à plus d'un an de son année est
    écarté (Trans-Europe Express, 1977 : pas le single de 1999)."""
    n, n2 = norm(title), tnorm(title)
    want = SEED_KIND_TYPE.get(kind)
    order = dict(RG_TYPE_ORDER, **{want: 0}) if want else RG_TYPE_ORDER
    def best(hits):
        if not hits:
            return None
        return min(hits, key=lambda rg: (order.get(rg.get("type"), 4),
                                         abs(rg["y"] - year) if year and rg.get("y") else (rg.get("y") or 9999) - 1900 if not year else 9999))
    if not DERIVED.search(title):
        rgs = [rg for rg in rgs if not DERIVED.search(rg["t"])]
    if year and not want:  # album de la seed : un single ou un EP d'une autre année est le morceau-titre ou une réédition
        rgs = [rg for rg in rgs if rg.get("type") not in ("Single", "EP") or not rg.get("y") or abs(rg["y"] - year) <= 1]
    exact = [rg for rg in rgs if norm(rg["t"]) == n or tnorm(rg["t"]) == n2]
    if exact:
        return best(exact)
    # titre inclus dans l'autre (sous-titre, nom de l'artiste) : à plus de 2 ans de la seed, c'est une compilation, un
    # coffret ou une réédition (« Trans Europe Express / Numbers / … » de 1997, « The Best of The Specials »)
    return best([rg for rg in rgs if len(n2) >= 6 and (n2 in norm(rg["t"]) or (len(norm(rg["t"])) >= 6 and norm(rg["t"]) in n))
                 and not (year and rg.get("y") and abs(rg["y"] - year) > 2)])


def choose(a, cand, rgs_full):
    """Choisit le candidat MusicBrainz dont la discographie colle le mieux aux albums de la seed. Sans album retrouvé
    (discographie non interrogée, hors RISKY_SUBS), le mieux noté des trois premiers candidats plausibles, avec un
    bonus s'il est du pays de la seed : le pays départage des scores proches, il ne l'emporte pas sur un écart net
    (Sting 99 face à un « one-off disco act » 66). Un candidat sans pays ni album retrouvé n'est pas retenu si un
    homonyme d'un autre pays est mieux noté (artiste russe ou japonais absent des résultats latins : aucun candidat
    plutôt qu'un homonyme)."""
    if "pin" in a:  # identifiant imposé par overrides.json (None : pas d'identification)
        return next((c for c in cand.get(a["id"], []) if c["mbid"] == a["pin"]), None)
    # homonyme impossible : actif seulement après le premier album de la seed (ex. collectif « Pink Floyd » de 2023)
    first = min((x["y"] for x in a["albums"] if x.get("y")), default=None)
    ok = [c for c in ranked_candidates(a, cand)
          if not (first and (c.get("begin") or "")[:4].isdigit() and int(c["begin"][:4]) > first + 1)]
    top = {c["mbid"] for c in [c for c in ok if not foreign(a, c)][:3]}
    foreign_max = max((c["score"] for c in ok if foreign(a, c)), default=0)
    best, best_key = None, None
    for c in ok:
        hits = sum(1 for x in a["albums"] if match_album(x["t"], rgs_full.get(c["mbid"], [])))
        if not hits and c["mbid"] not in top:
            continue  # aucun album en commun : autre pays (homonyme), ou trop loin dans la liste
        if not hits and not c.get("country") and c["score"] < foreign_max:
            continue  # pays inconnu et homonyme étranger mieux noté : le nom est ambigu, mieux vaut ne pas identifier
        key = (hits, c["score"] + (COUNTRY_BONUS if c.get("country") == a["country"] else 0))
        if best_key is None or key > best_key:
            best, best_key = c, key
    return best


# Scènes de niche, non anglophones ou underground : c'est là que les titres approximatifs sont les plus probables.
# Par défaut, la vérification des albums se limite à leurs artistes (MB_SCOPE=tout pour tout vérifier).
RISKY_SUBS = set("""
canterbury-scene italian-progressive-rock zeuhl-french-prog krautrock experimental-rock-avant-rock
coldwave-darkwave blackgaze-post-black-metal sludge-metal post-metal grindcore death-metal black-metal
midwest-emo math-rock slowcore-sadcore lo-fi-indie-rock electronic-pioneers berlin-school-cosmic-music
japanese-techno-pop industrial-music ebm-electro-industrial synthwave vaporwave chillwave italo-disco
microhouse-minimal electro-detroit-miami dub-techno goa-psytrance gabber-hardcore breakbeat-hardcore-uk-rave
breakcore kankyo-ongaku deconstructed-club footwork-juke hyperpop-pc-music jungle intelligent-dnb techstep
neurofunk liquid-funk jump-up halftime-minimal-dnb uk-garage-2-step grime post-dubstep-future-garage
uk-funky-bassline global-bass-music memphis-rap instrumental-hip-hop drill cloud-rap-emo-rap
contemporary-alternative-rap bounce-dirty-south 90s-french-rap french-rap classic-womens-blues
hill-country-blues freak-folk-new-weird-america american-primitive new-uk-jazz-scene spiritual-jazz
european-jazz-ecm city-pop shibuya-kei 90s-2000s-j-rock japanese-indie japanese-noise-underground
80s-90s-mandopop mandopop-since-1994 new-taiwanese-song cantopop k-pop quebec-chanson uk-dub-steppers
lovers-rock dancehall calypso-soca kompa-zouk funk-carioca cumbia-chicha nueva-cancion-latin-folk
highlife-juju amapiano south-african-music mande-malian-music senegalese-music-mbalax-more
congolese-rumba-soukous tuareg-desert-blues ethiopian-music-ethio-jazz ghiwane-moroccan-music
chaabi-kabyle-tunisian-song levant-maghreb-alternative rai tarab-classical-arabic-music
anatolian-iranian-psych golden-age-filmi 70s-80s-filmi-bollywood-disco bollywood-since-1990
indian-classical-qawwali drone-experimental-ambient noise-power-electronics rebetiko-laiko entekhno
greek-rock nordic-folk-joik klezmer french-regional-music 80s-soviet-rock russian-rock-since-1990
russian-bards-chanson movida-spanish-song belgian-rap quebec-rap french-speaking-african-rap german-rap
italian-rap japanese-korean-rap spanish-latin-rap uk-hip-hop-road-rap horrorcore bay-area-mob-music-hyphy
anarcho-punk crust-dbeat horror-punk-deathrock no-wave garage-punk powerviolence japanese-punk psychobilly
symphonic-black-metal brazilian-metal dungeon-synth witch-house lo-fi-house-outsider-house
balearic-cosmic-disco northern-soul go-go japanese-jazz polish-jazz brazilian-jazz aacm-avant-garde-jazz
piedmont-blues swamp-blues boogie-woogie-piano-blues jump-blues western-swing old-time-appalachian-music
neofolk cajun-zydeco texas-country-red-dirt mento dub-poetry mizik-rasin-haitian-music
forro-baiao-mangue-beat axe-samba-reggae choro sertanejo andean-afro-peruvian-music tejano-tex-mex
kwaito-gqom-afro-house chimurenga-jit zamrock-afro-rock israeli-music enka-traditional-japanese
glitch-microsound exotica-space-age-pop contemporary-avant-garde fado 60s-cantautori-genoa-milan
70s-80s-cantautori neapolitan-scene 60s-80s-italian-pop neue-deutsche-welle liedermacher deutschrock
hamburger-schule-german-indie dark-ambient chiptune-bitpop hauntology minimal-synth
aggrotech-electro-industrial drill-n-bass turntablism lo-fi-hip-hop-chillhop wonky-glitch-hop trap-metal
detroit-trap-street-rap pub-rock screamo-skramz new-york-hardcore-youth-crew melodic-hardcore cowpunk
queercore synth-punk melodic-black-metal pagan-black-metal twee-pop-c86 kayokyoku hypnagogic-pop
easy-listening-lounge psychedelic-folk-acid-folk chamber-folk sea-shanties north-american-indigenous-music
third-stream dark-jazz chamber-jazz ragtime-stride indo-jazz-world-jazz free-improvisation swamp-pop
street-soul-brit-soul gnawa persian-ottoman-art-music music-of-china-korea hawaii-indigenous-oceania
candombe-uruguayan-music schlager field-recordings-soundscapes hi-nrg freestyle hardstyle-happy-hardcore
great-performers-recordings italian-mainstream-rock italian-new-wave-punk italian-alternative-indie
italian-pop-since-1989 90s-2000s-russian-pop russian-indie-electronic ukrainian-pop
60s-70s-japanese-new-rock 1975-1988-japanese-rock japanese-folk korean-folk korean-rock korean-pop-ballads
korean-indie-rock russian-language-rap 60s-70s-argentine-rock argentine-rock-since-1980 brazilian-rock
nederbeat nederpop-dutch-rock kleinkunst dutch-scandinavian-rap 80s-90s-belgian-rock-pop belgian-indie-rock
contemporary-belgian-pop swedish-language-rock swedish-indie-alternative scandinavian-visa swedish-progg
norwegian-language-rock norwegian-indie-alternative 70s-80s-danish-rock danish-indie-pop
polish-big-beat-prog 80s-polish-rock polish-rock-pop-since-1990 czech-song-folk czechoslovak-big-beat-prog
czech-underground-alternative czech-rock-pop-since-1990 eastern-european-balkan-rap
60s-80s-hungarian-beat-rock hungarian-underground-alternative 70s-80s-romanian-rock
romanian-moldovan-alternative romanian-folk eastern-european-traditions ukrainian-rock
ukrainian-folk-neofolk greek-pop-indie 60s-90s-spanish-rock spanish-indie 60s-70s-chilean-rock
80s-90s-chilean-rock chilean-indie-pop turkish-pop turkish-rock-alternative turkish-singer-songwriters-ozgun
arabesk anatolian-folk-turku persian-pop egyptian-song-rock mahraganat-cairo-scene south-asian-rock-indie
dangdut-keroncong luk-thung-mor-lam vietnamese-song-tan-nhac taiwanese-campus-folk 80s-taiwanese-rock-pop
chinese-rock 60s-80s-indonesian-pop-rock indonesian-rock-indie-since-1980 thai-song-songs-for-life
80s-2000s-thai-pop-rock thai-indie v-pop vietnamese-rock-indie vietnamese-rap
""".split())


def ranked_albums():
    """Titres (normalisés) des albums classés de chaque artiste, d'après la dernière base construite (data/db.json,
    rattachements de build.py) ; base absente : aucun album classé (périmètre plus large)."""
    db = build.load_json(ROOT / "data" / "db.json", {"artists": []})
    return {a["id"]: {build.norm(x["t"]) for x in a["albums"] if x.get("c")} for a in db["artists"]}


_RANKED = ranked_albums()


def in_scope(a):
    """Artiste à vérifier : présent dans une scène de niche, avec au moins un album absent des classements."""
    if os.environ.get("MB_SCOPE") == "tout":
        return True
    unranked = any(build.norm(x["t"]) not in _RANKED.get(a["id"], ()) for x in a["albums"])
    return unranked and any(s in RISKY_SUBS for s in a["subs"])


def stage_mbrg(artists):
    artists = {k: a for k, a in artists.items() if in_scope(a)}
    cand = jload("mb_candidates.json", {})
    full = jload("mb_rgs.json", {})
    todo = []
    for a in artists.values():
        c = choose(a, cand, full)
        if c and c["mbid"] not in full and a["albums"]:
            todo.append(c["mbid"])
    # 2e passe : candidats alternatifs pour les artistes dont aucune discographie récupérée ne contient un album de la seed
    for a in artists.values():
        cs = to_check(a, cand)
        fetched = [c for c in cs if c["mbid"] in full]
        if fetched and a["albums"] and not any(match_album(x["t"], full[c["mbid"]]) for c in fetched for x in a["albums"]):
            todo += [c["mbid"] for c in cs if c["mbid"] not in full]
    todo = list(dict.fromkeys(todo))
    print(f"[mbrg] {len(todo)} artistes à vérifier sur MusicBrainz")
    titles = {}
    for a in artists.values():
        for c in to_check(a, cand):
            titles.setdefault(c["mbid"], []).extend(x["t"] for x in a["albums"])
    for i, m in enumerate(todo):
        ts = list(dict.fromkeys(titles.get(m, [])))[:6]
        if not ts:
            full[m] = []; continue
        def q(t):
            t = re.sub(r'[\\"+\-!(){}\[\]^~*?:/]|&&|\|\|', " ", t).strip()
            return f'releasegroup:"{t}"'
        query = f'arid:{m} AND (' + " OR ".join(q(t) for t in ts) + ")"
        try:
            d = get("https://musicbrainz.org/ws/2/release-group/?" + urllib.parse.urlencode({"query": query, "fmt": "json", "limit": 100}))
        except NetworkError:
            continue  # redemandé au prochain passage
        out = []
        for x in (d or {}).get("release-groups", []):
            y = (x.get("first-release-date") or "")[:4]
            out.append({"t": x["title"], "id": x["id"], "type": x.get("primary-type"), "y": int(y) if y.isdigit() else None})
        full[m] = out
        if i % 25 == 0:
            jsave("mb_rgs.json", full); print(f"  {i}/{len(todo)} (réessais : {_stats['retry']})", end="\r", flush=True)
    jsave("mb_rgs.json", full)
    print(f"\n  échecs réseau (redemandés au prochain passage) : {_stats['failed']}" if _stats["failed"] else "")


def chosen_map(artists):
    cand = jload("mb_candidates.json", {})
    full = jload("mb_rgs.json", {})
    return {aid: choose(a, cand, full) for aid, a in artists.items()}, full


def stage_export(artists):
    ch, full = chosen_map(artists)
    mb_out, report = {}, []
    for aid, a in artists.items():
        c = ch.get(aid)
        if not c:
            report.append(f"INTROUVABLE\t{a['name']}")
            continue
        rgs = full.get(c["mbid"], [])
        albums = {}
        for x in a["albums"]:
            want = a.get("album_ids", {}).get(x["t"])
            h = next((rg for rg in rgs if rg["id"] == want), None) or match_album(x["t"], rgs, x.get("y"), x.get("k"))
            if h:
                albums[x["t"]] = {"y": h.get("y"), "id": h["id"], "title": h["t"]}
                if h.get("type") == "Single" and not x.get("k"):  # pas un album : signalé par build.py
                    albums[x["t"]]["single"] = True
            elif c["mbid"] in full:  # seulement si la discographie a été interrogée
                report.append(f"ALBUM?\t{a['name']}\t{x['t']} ({x.get('y')})")
        if not albums and a["albums"] and c["mbid"] in full:
            report.append(f"MATCH-DOUTEUX\t{a['name']}\t{c['name']} [{c.get('country')}] {c.get('dis')}")
        mb_out[aid] = {"mbid": c["mbid"], "country": c.get("country"), "gender": c.get("gender"), "type": c.get("type"),
                       "begin": int(c["begin"]) if (c.get("begin") or "").isdigit() else None, "albums": albums,
                       "queried": c["mbid"] in full}  # discographie interrogée (albums cherchés) : sinon albums vide
        if c.get("country") and c["country"] != a["country"] and c["country"] not in ("XE", "XW"):
            report.append(f"PAYS\t{a['name']}\tseed {a['country']} / MB {c['country']}")
        if (c.get("gender") or "").lower() == "female" and a["comp"] in ("", "m"):
            report.append(f"GENRE\t{a['name']}\tMB: Female, seed: non-f")
        if (c.get("gender") or "").lower() == "male" and a["comp"] == "f":
            report.append(f"GENRE\t{a['name']}\tMB: Male, seed: f")
    write(ROOT / "data" / "cache" / "musicbrainz.json", json.dumps(mb_out, ensure_ascii=False, indent=0))
    write(ROOT / "data" / "reports" / "verification-report.tsv", "\n".join(sorted(report)) + "\n")
    kinds = {}
    for r in report:
        kinds[r.split("\t")[0]] = kinds.get(r.split("\t")[0], 0) + 1
    print(f"[export] {len(mb_out)}/{len(artists)} artistes identifiés ; rapport : {kinds}")


def stage_mbdisc(artists):
    """Taille de la discographie : nombre d'albums studio (release groups « Album » sans type secondaire : ni live,
    ni compilation, ni BO…) de chaque artiste identifié. Toutes les pages sont lues (les albums studio d'un artiste
    très réédité peuvent être loin dans la liste). Cache : {mbid: {"n": albums studio, "rg": albums au total}} ;
    les anciennes valeurs entières de 6 ou moins, lues sur une seule page, sont recomptées."""
    disc = jload("mb_disc.json", {})
    mb = json.loads((ROOT / "data" / "cache" / "musicbrainz.json").read_text(encoding="utf-8"))  # écrit par export

    def done(m):
        v = disc.get(m)
        return isinstance(v, dict) or (isinstance(v, int) and v > 6)
    todo = [mb[k]["mbid"] for k, a in artists.items() if k in mb and in_scope(a) and not done(mb[k]["mbid"])]
    todo = list(dict.fromkeys(todo))
    print(f"[mbdisc] {len(todo)} discographies à compter")
    for i, m in enumerate(todo):
        n, off, total, ok = 0, 0, None, True
        while total is None or off < total:
            try:
                d = get("https://musicbrainz.org/ws/2/release-group?" + urllib.parse.urlencode({"artist": m, "type": "album", "fmt": "json", "limit": 100, "offset": off}))
            except NetworkError:
                d = None
            if d is None:
                ok = False
                break
            rgs = d.get("release-groups", [])
            total = d.get("release-group-count", len(rgs))
            n += sum(1 for x in rgs if x.get("primary-type") == "Album" and not x.get("secondary-types"))
            off += 100
            if not rgs:
                break
        if ok:
            disc[m] = {"n": n, "rg": total or 0}
        if i % 25 == 0:
            jsave("mb_disc.json", disc); print(f"  {i}/{len(todo)} (réessais : {_stats['retry']})", end="\r", flush=True)
    jsave("mb_disc.json", disc)
    print()


def life_order(mb):
    """Identifiants MusicBrainz à interroger pour la date de fin, des débuts les plus anciens (les plus susceptibles d'avoir
    une fin) aux plus récents, puis sans date de début."""
    return list(dict.fromkeys(m["mbid"] for m in sorted(mb.values(), key=lambda m: m.get("begin") or 9999) if m.get("mbid")))


def end_year(r):
    """Année de fin (décès ou séparation) d'un artiste de l'API MusicBrainz, None s'il n'est pas marqué terminé ou sans date."""
    life = r.get("life-span") or {}
    y = (life.get("end") or "")[:4]
    return int(y) if life.get("ended") and y.isdigit() else None


def stage_life(artists):
    """Année de fin des artistes identifiés : data/cache/life.json, {mbid: année, ou null : pas de fin connue (en activité,
    ou inconnue de MusicBrainz)}. Les null ne sont redemandés qu'avec --refresh-life. 100 artistes par requête ; un
    identifiant absent de la réponse (fiche fusionnée) est lu seul."""
    path = ROOT / "data" / "cache" / "life.json"
    life = build.load_json(path, {})
    mb = json.loads((ROOT / "data" / "cache" / "musicbrainz.json").read_text(encoding="utf-8"))  # écrit par export
    mb = {k: m for k, m in mb.items() if k in artists}
    order = life_order(mb)
    life = {m: life[m] for m in order if m in life}
    todo = [m for m in order if m not in life]
    print(f"[life] {len(todo)} artistes à demander")
    missed = 0
    for i in range(0, len(todo), 100):
        part = todo[i:i + 100]
        try:
            d = get("https://musicbrainz.org/ws/2/artist?" + urllib.parse.urlencode({"query": f"arid:({' OR '.join(part)})", "fmt": "json", "limit": 100}))
            found = {r["id"]: r for r in (d or {}).get("artists", [])}
            for m in part:
                r = found.get(m) or get(f"https://musicbrainz.org/ws/2/artist/{m}?fmt=json")
                life[m] = end_year(r or {})
        except NetworkError:
            missed += len(part)
            continue  # redemandés au prochain passage
        write(path, json.dumps({m: life[m] for m in sorted(life)}, indent=0))
        print(f"  {min(i + 100, len(todo))}/{len(todo)} : {sum(y is not None for y in life.values())} dates de fin (réessais : {_stats['retry']})", end="\r", flush=True)
    print(f"\n  échecs réseau : {missed} artistes à redemander (relancer l'étape)" if missed else "")


def stage_members(artists):
    """Membres des groupes identifiés (relation « member of band » de MusicBrainz), membres passés compris : pour relier un
    groupe à la carrière solo de ses membres. Cache data/cache/raw/mb_members.json : {mbid du groupe: [membre]}, [] =
    aucun ; sortie data/cache/members.json, par identifiant d'artiste. Un membre de tournée ou un invité
    (attribut « guest » ou « minor ») est écarté. """
    raw = jload("mb_members.json", {})
    mb = json.loads((ROOT / "data" / "cache" / "musicbrainz.json").read_text(encoding="utf-8"))  # écrit par export
    groups = {k: mb[k]["mbid"] for k in artists if mb.get(k, {}).get("mbid") and mb[k].get("type") != "Person"}
    todo = [m for m in dict.fromkeys(groups.values()) if m not in raw]
    print(f"[members] {len(todo)} groupes à lire")

    def save():
        jsave("mb_members.json", raw)
        out = {k: raw[m] for k, m in groups.items() if raw.get(m)}
        write(ROOT / "data" / "cache" / "members.json", json.dumps(out, ensure_ascii=False, indent=0, sort_keys=True))
        return out
    save()  # membres déjà connus : utilisables par build.py sans attendre la fin
    for i, m in enumerate(todo):
        try:
            d = get(f"https://musicbrainz.org/ws/2/artist/{m}?inc=artist-rels&fmt=json")
        except NetworkError:
            continue
        people = {}
        for r in (d or {}).get("relations", []):
            x = r.get("artist") or {}
            if r.get("type") != "member of band" or r.get("direction") != "backward" or x.get("type") not in (None, "Person"):
                continue
            if {"guest", "minor"} & set(r.get("attributes") or []):
                continue
            # plusieurs périodes : une seule entrée, de la première arrivée au dernier départ (None : toujours membre)
            p = people.setdefault(x["id"], {"mbid": x["id"], "name": x["name"], "spans": []})
            p["spans"].append([(r.get("begin") or "")[:4], (r.get("end") or "")[:4] if r.get("ended") else None])
        raw[m] = list(people.values())
        if i % 25 == 0:
            save(); print(f"  {i}/{len(todo)} (réessais : {_stats['retry']})", end="\r", flush=True)
    out = save()
    print(f"\n[members] {len(out)} groupes avec des membres connus, {len({p['mbid'] for l in out.values() for p in l})} personnes")


# ordre par défaut : mbdisc après export, dont il lit le résultat (identifiants des artistes ajoutés)
# champs lus pour chaque élément : articles, pays, année de naissance ou de création, sexe ou genre (P21), humain (P31 Q5)
WIKI_FIELDS = """
  OPTIONAL { ?art schema:about ?item ; schema:inLanguage ?lang ; schema:name ?title ; schema:isPartOf ?site .
             FILTER(?lang IN (%s) && ?site = IRI(CONCAT("https://", ?lang, ".wikipedia.org/"))) }
  OPTIONAL { ?item wdt:P27|wdt:P495|wdt:P17 ?c . ?c wdt:P297 ?cc . }
  OPTIONAL { ?item wdt:P569|wdt:P571 ?date . }
  OPTIONAL { ?item wdt:P21 ?sex . }
  OPTIONAL { ?item wdt:P31 ?human . FILTER(?human = wd:Q5) }"""
WIKI_SPARQL = """SELECT ?mbid ?item ?lang ?title ?cc ?date ?sex ?human WHERE {
  VALUES ?mbid { %s }
  ?item wdt:P434 ?mbid .""" + WIKI_FIELDS + "\n}"
WIKI_ITEMS_SPARQL = """SELECT ?item ?lang ?title ?cc ?date ?sex ?human WHERE {
  VALUES ?item { %s }""" + WIKI_FIELDS + "\n}"
# recherche par titre d'article (artistes sans élément relié par leur MBID) : personnes et groupes de musique seulement
WIKI_TITLES_SPARQL = """SELECT ?title ?item WHERE {
  VALUES ?title { %s }
  ?art schema:name ?title ; schema:isPartOf ?site ; schema:about ?item .
  FILTER(?site IN (<https://en.wikipedia.org/>, <https://fr.wikipedia.org/>, <https://es.wikipedia.org/>))
  { ?item wdt:P31 wd:Q5 ; wdt:P106/wdt:P279* ?occ .
    VALUES ?occ { wd:Q639669 wd:Q177220 wd:Q36834 wd:Q130857 wd:Q183945 wd:Q753110 wd:Q2252262 wd:Q488205 } }
  UNION { ?item wdt:P31/wdt:P279* wd:Q215380 }
}"""  # personnes : métier de la musique (musicien, chanteur, compositeur, DJ, producteur, auteur, rappeur, chanteur-compositeur)
# articles Wikipédia d'un élément dans toutes les langues (domaine du site : « no », « zh-yue »…), pour les artistes qui n'en
# ont dans aucune langue du site
WIKI_OTHER_SPARQL = """SELECT ?item ?site ?title WHERE {
  VALUES ?item { %s }
  ?art schema:about ?item ; schema:isPartOf ?site ; schema:name ?title . FILTER(CONTAINS(STR(?site), ".wikipedia.org"))
}"""
# recherche par nom d'élément (libellé ou autre nom), avec les mêmes métiers et natures que la recherche par titre
WIKI_LABELS_SPARQL = WIKI_TITLES_SPARQL.replace("""  ?art schema:name ?title ; schema:isPartOf ?site ; schema:about ?item .
  FILTER(?site IN (<https://en.wikipedia.org/>, <https://fr.wikipedia.org/>, <https://es.wikipedia.org/>))
""", "  ?item rdfs:label|skos:altLabel ?title .\n")
# suffixes d'homonymie des titres d'articles, par langue
WIKI_SUFFIXES = {"en": ["", " (musician)", " (band)", " (rapper)", " (singer)", " (DJ)", " (producer)", " (record producer)",
                        " (group)", " (composer)"],
                 "fr": ["", " (musicien)", " (groupe)", " (rappeur)", " (chanteur)", " (chanteuse)", " (DJ)"],
                 "es": ["", " (músico)", " (banda)", " (grupo)", " (rapero)", " (cantante)"]}
WIKI_VERSION = 2  # 2 : sexe ou genre (P21) et humain (P31 Q5) dans chaque élément
WIKI_TITLES_VERSION = 2  # 2 : personnes limitées aux métiers de la musique


def wiki_rows(d, key, out):
    """Lignes SPARQL -> out[clé][élément] = {"wiki", "cc", "year", "sex", "human"} (key : variable de la clé)."""
    for b in d["results"]["bindings"]:
        k, item = b[key]["value"].rsplit("/", 1)[-1], b["item"]["value"].rsplit("/", 1)[1]
        e = out.setdefault(k, {}).setdefault(item, {"wiki": {}, "cc": [], "year": None, "sex": [], "human": False})
        if "title" in b: e["wiki"][b["lang"]["value"]] = b["title"]["value"]
        if "cc" in b and b["cc"]["value"] not in e["cc"]: e["cc"].append(b["cc"]["value"])
        y = re.match(r"-?\d+", b.get("date", {}).get("value", "")) if "date" in b else None
        if y and (e["year"] is None or int(y[0]) < e["year"]): e["year"] = int(y[0])
        s = b.get("sex", {}).get("value", "").rsplit("/", 1)[-1]
        if s and s not in e["sex"]: e["sex"].append(s)
        if "human" in b: e["human"] = True


def sparql(q):
    """Requête SPARQL en POST (en GET, une requête longue est refusée : 429) ; None si Wikidata est injoignable."""
    try:
        return get("https://query.wikidata.org/sparql", kind="wd", data=urllib.parse.urlencode({"query": q, "format": "json"}).encode(),
                   ctype="application/x-www-form-urlencoded")
    except NetworkError:
        return None


def other_articles(items):
    """{élément: {langue: titre}} : articles de chaque élément dans toutes les langues de Wikipédia. Cache
    data/cache/raw/wikidata_other.json ({} = aucun article, réponse définitive)."""
    raw = jload("wikidata_other.json", {})
    todo = sorted(set(items) - set(raw))
    for i in range(0, len(todo), 150):
        part = todo[i:i + 150]
        d = sparql(WIKI_OTHER_SPARQL % " ".join(f"wd:{q}" for q in part))
        if d is None:  # Wikidata injoignable : redemandé au prochain passage
            continue
        raw.update({q: {} for q in part})
        for b in d["results"]["bindings"]:
            raw[b["item"]["value"].rsplit("/", 1)[1]][re.match(r"https://([\w-]+)", b["site"]["value"])[1]] = b["title"]["value"]
        jsave("wikidata_other.json", raw)
    return {q: raw[q] for q in items if raw.get(q)}


def name_match(a, items, kind=None, begin=None):
    """Élément Wikidata trouvé par titre d'article retenu pour l'artiste a : le seul candidat dont le pays (s'il est
    connu) est celui de l'artiste, dont l'année de naissance ou de création précède son premier album (de 70 ans au
    plus, et d'au moins 12 ans pour une personne), dont la naissance concorde à deux ans près avec celle de MusicBrainz
    (begin), dont la nature (kind : « Person » ou autre,
    d'après MusicBrainz ou les seeds) concorde, dont aucun article en anglais, français ou espagnol ne porte un suffixe d'homonymie étranger à la musique (« Hiroshi Suzuki (swimmer) ») et que confirme un pays ou une
    année connus (sans eux, un homonyme passerait : « Cheng Yi ») ; sinon aucun."""
    first = min((x["y"] for x in a["albums"] if x.get("y")), default=None)
    music = {s.strip() for l in WIKI_SUFFIXES.values() for s in l if s}
    def ok(e):
        if not e["wiki"] or (e["cc"] and a["country"] not in e["cc"]):
            return False
        if any(re.search(r"\s\([^)]*\)$", t) and re.search(r"\([^)]*\)$", t)[0] not in music for l, t in e["wiki"].items() if l in WIKI_SUFFIXES):
            return False
        if begin and e["human"] and e["year"] is not None and abs(e["year"] - begin) > 2:
            return False
        if first is not None and e["year"] is not None and not first - 70 <= e["year"] <= (first - 12 if e["human"] else first + 1):
            return False
        if kind and (kind == "Person") != e["human"]:
            return False
        return bool(e["cc"] or e["year"])
    found = [(q, e) for q, e in items.items() if ok(e)]
    return found[0] if len(found) == 1 else None


def stage_wiki(artists):
    """Articles Wikipédia des artistes identifiés sur MusicBrainz, par Wikidata (propriété P434 = identifiant
    MusicBrainz) : une requête SPARQL par paquet d'identifiants. Cache par identifiant (data/cache/raw/wikidata.json ;
    {} = aucun élément Wikidata, réponse définitive), puis data/cache/wikidata.json :
    {mbid: [{"q": élément, "wiki": {langue: titre}, "cc": [pays ISO], "year": année}, …]}, éléments avec au moins un
    article. Un artiste sans article dans une langue du site garde ceux de toutes les autres langues (other_articles() ;
    wiki_links() dans build.py choisit). Langues : celles du site (src/i18n/*.json), notées dans le cache ("_langs") : une langue ajoutée au site fait
    tout redemander. Plusieurs éléments pour un même identifiant (erreur de
    Wikidata : Neil Young et le physicien Thomas Young…) : build.py choisit par l'année."""
    langs = sorted(build.ui_languages())
    mb = json.loads((ROOT / "data" / "cache" / "musicbrainz.json").read_text(encoding="utf-8"))
    ids = sorted({v["mbid"] for v in mb.values() if v.get("mbid")})
    raw = jload("wikidata.json", {})
    if set(langs) - set(raw.get("_langs", [])) or raw.get("_v") != WIKI_VERSION:
        todo = ids  # nouvelle langue ou nouveaux champs : chaque identifiant est redemandé
    else:
        todo = [m for m in ids if m not in raw]
    failed = False
    print(f"[wiki] {len(ids)} identifiants MusicBrainz, {len(todo)} à demander à Wikidata")
    for i in range(0, len(todo), 150):
        part = todo[i:i + 150]
        d = sparql(WIKI_SPARQL % (" ".join(f'"{m}"' for m in part), ", ".join(f'"{l}"' for l in langs)))
        if d is None:  # Wikidata injoignable : paquet redemandé au prochain passage, les suivants sont tentés
            failed = True
            continue
        got = {m: {} for m in part}
        wiki_rows(d, "mbid", got)
        raw.update(got)
        jsave("wikidata.json", raw)
        print(f"\r[wiki] {min(i + 150, len(todo))}/{len(todo)}", end="", flush=True)
    if not failed:
        raw["_langs"], raw["_v"] = langs, WIKI_VERSION
        jsave("wikidata.json", raw)
    out = {}
    lone = {q for m in ids for q in raw.get(m) or {} if not any(e["wiki"] for e in raw[m].values())}
    other = other_articles(lone)
    for m in ids:
        items = [{"q": q, **e, "wiki": e["wiki"] or other.get(q, {})} for q, e in sorted((raw.get(m) or {}).items())]
        items = [e for e in items if e["wiki"]]
        if items:
            out[m] = items
    (ROOT / "data" / "cache" / "wikidata.json").write_text(json.dumps(out, ensure_ascii=False, indent=0, sort_keys=True) + "\n", encoding="utf-8")
    n = lambda l: sum(1 for v in out.values() if any(l in e["wiki"] for e in v))
    print(f"\n[wiki] {len(out)} éléments Wikidata ; articles : " + ", ".join(f"{l} {n(l)}" for l in langs))
    wiki_by_title(artists, mb, out, langs)


def wiki_by_title(artists, mb, by_mbid, langs):
    """Artistes sans élément Wikidata relié par leur MBID (Mk.gee…) : recherche par titre exact d'article (nom, puis nom
    suivi d'un suffixe d'homonymie : « (musician) », « (groupe) »…) en anglais, français et espagnol ; seuls les
    personnes et groupes de musique comptent, puis name_match() départage. À défaut, recherche par nom d'élément (« labels »)
    dans ces langues et celles du pays (build.COUNTRY_LANGS), et articles dans toutes les langues (other_articles()).
    Cache data/cache/raw/wikidata_titles.json ({titre@langue: [éléments]}, réponse définitive) ; résultat data/cache/wikidata-names.json : {artiste: élément}."""
    raw = jload("wikidata_titles.json", {})
    if raw.get("_v") != WIKI_TITLES_VERSION or set(langs) - set(raw.get("_langs", [])):
        raw = {"_v": WIKI_TITLES_VERSION, "_langs": langs, "titles": {}, "items": {}}
    raw.setdefault("labels", {})
    ov = build.load_json(build.OVERRIDES, {})
    known = lambda a, ls: any(not ls or set(e["wiki"]) & set(ls) for e in by_mbid.get((mb.get(a["id"]) or {}).get("mbid") or "", []))
    todo_a = [a for a in artists.values() if not known(a, langs) and not {"wiki", "q"} & set(ov.get(a["id"], {}))]
    keys = lambda a: [f"{a['name']}{s}@{l}" for l in WIKI_SUFFIXES for s in WIKI_SUFFIXES[l]]
    print(f"[wiki] {len(todo_a)} artistes sans élément relié par MusicBrainz ou sans article dans une langue du site")
    lit = lambda k: '"%s"@%s' % (k.rsplit("@", 1)[0].replace("\\", "\\\\").replace('"', '\\"'), k.rsplit("@", 1)[1])

    def search(kind, query, wanted):
        """Éléments trouvés pour chaque clé « texte@langue » (raw[kind]), puis leurs champs (raw["items"])."""
        todo = sorted(set(wanted) - set(raw[kind]))
        for i in range(0, len(todo), 200):
            part = todo[i:i + 200]
            d = sparql(query % " ".join(lit(k) for k in part))
            if d is None:
                continue
            found = {k: [] for k in part}
            for b in d["results"]["bindings"]:
                k = f"{b['title']['value']}@{b['title']['xml:lang']}"
                q = b["item"]["value"].rsplit("/", 1)[1]
                if k in found and q not in found[k]: found[k].append(q)
            raw[kind].update(found)
            jsave("wikidata_titles.json", raw)
            print(f"\r[wiki] {kind} {min(i + 200, len(todo))}/{len(todo)}", end="", flush=True)
        fields({q for k in wanted for q in raw[kind].get(k, [])})

    def fields(items):
        items = sorted(set(items) - set(raw["items"]))
        for i in range(0, len(items), 150):
            part = items[i:i + 150]
            d = sparql(WIKI_ITEMS_SPARQL % (" ".join(f"wd:{q}" for q in part), ", ".join(f'"{l}"' for l in langs)))
            if d is None:
                continue
            got = {}
            wiki_rows(d, "item", got)  # got[q][q]
            raw["items"].update({q: got.get(q, {}).get(q, {"wiki": {}, "cc": [], "year": None, "sex": [], "human": False}) for q in part})
            jsave("wikidata_titles.json", raw)

    def choose(a, kind, ks, other):
        m = mb.get(a["id"]) or {}
        cand = {q: raw["items"][q] for k in ks for q in raw[kind].get(k, []) if q in raw["items"]}
        cand = {q: {**e, "wiki": e["wiki"] or other.get(q, {})} for q, e in cand.items()}
        return name_match(a, cand, m.get("type") or a.get("seedType"), m.get("begin"))

    out = {}
    search("titles", WIKI_TITLES_SPARQL, {k for a in todo_a for k in keys(a)})
    for a in todo_a:
        if m := choose(a, "titles", keys(a), {}):
            out[a["id"]] = {"q": m[0], **m[1]}
    # éléments imposés (« q » dans overrides.json) ; une liste pour un duo sans article commun : « wiki » est alors la liste
    # de leurs articles, sans pays, année ni sexe (ceux de chacun ne sont pas ceux du duo)
    fixed = {i: o["q"] if isinstance(o["q"], list) else [o["q"]] for i, o in ov.items() if o.get("q") and i in artists}
    qs = {q for l in fixed.values() for q in l}
    fields(qs)
    other = other_articles({q for q in qs if not raw["items"].get(q, {}).get("wiki")})
    for i, l in fixed.items():
        es = [{"q": q, **raw["items"][q], "wiki": raw["items"][q]["wiki"] or other.get(q, {})} for q in l if q in raw["items"]]
        if len(es) == len(l):  # sinon Wikidata était injoignable : au prochain passage
            out[i] = es[0] if len(l) == 1 else {"q": l, "wiki": [e["wiki"] for e in es], "cc": [], "year": None, "sex": [], "human": False}
    # par nom d'élément : ceux qui n'ont encore aucun article, dans aucune langue
    rest = [a for a in todo_a if a["id"] not in out and not known(a, None)]
    labels = lambda a: [f"{a['name']}@{l}" for l in dict.fromkeys([*WIKI_SUFFIXES, "mul", *build.COUNTRY_LANGS.get(a["country"], [])])]
    search("labels", WIKI_LABELS_SPARQL, {k for a in rest for k in labels(a)})
    other = other_articles({q for a in rest for k in labels(a) for q in raw["labels"].get(k, []) if not raw["items"].get(q, {}).get("wiki")})
    n = len(out)
    for a in rest:
        if m := choose(a, "labels", labels(a), other):
            out[a["id"]] = {"q": m[0], **m[1]}
    print(f"\n[wiki] {len(out) - n} artistes sur {len(rest)} trouvés par le nom de leur élément")
    (ROOT / "data" / "cache" / "wikidata-names.json").write_text(json.dumps(out, ensure_ascii=False, indent=0, sort_keys=True) + "\n", encoding="utf-8")
    print(f"\n[wiki] {len(out)} artistes reliés par le titre de leur article")


FAMILY_SPARQL = """SELECT ?a ?p ?b WHERE { VALUES ?a { %s } VALUES ?p { wdt:P22 wdt:P25 wdt:P40 wdt:P3373 wdt:P1038 wdt:P26 } ?a ?p ?b }"""
FAMILY_KINDS = {"P22": "parent", "P25": "parent", "P40": "child", "P3373": "sibling", "P1038": "relative", "P26": "spouse"}
FAMILY_ORDER = ["parent", "sibling", "relative", "spouse"]  # un seul lien par paire : le premier


def family_pairs(rows, ids):
    """Lignes Wikidata (élément, propriété, élément) -> [[artiste, artiste, lien]], triées, une par paire : « parent » (le
    premier est le parent du second), « sibling », « relative » ou « spouse ». ids : {élément: identifiants des artistes}."""
    out = {}
    for a, p, b in rows:
        for x in ids.get(a, ()):
            for y in ids.get(b, ()):
                if x == y: continue
                kind = FAMILY_KINDS[p]
                pair, kind = ((y, x), kind) if kind == "parent" else ((x, y), "parent") if kind == "child" else (tuple(sorted((x, y))), kind)
                key = tuple(sorted(pair))
                if key not in out or FAMILY_ORDER.index(kind) < FAMILY_ORDER.index(out[key][2]):
                    out[key] = [*pair, kind]
    return sorted(out.values())


def stage_family(artists):
    """Liens de parenté entre deux artistes de la base (Wikidata : père, mère, enfant, frères et sœurs, autre parent,
    conjoint ou ancien conjoint ; pas les compagnons). Une panne laisse l'ancien fichier intact."""
    cache = ROOT / "data" / "cache"
    mb, items, names = (json.loads((cache / f).read_text(encoding="utf-8")) for f in ("musicbrainz.json", "wikidata.json", "wikidata-names.json"))
    ids = {}
    for aid in artists:
        found = [e["q"] for e in items.get(mb.get(aid, {}).get("mbid") or "", [])]
        q = names.get(aid, {}).get("q") or []
        for e in found + (q if isinstance(q, list) else [q]):
            ids.setdefault(e, set()).add(aid)
    qs, rows = sorted(ids), []
    for i in range(0, len(qs), 300):
        d = sparql(FAMILY_SPARQL % " ".join(f"wd:{q}" for q in qs[i:i + 300]))
        if d is None:
            print("[family] Wikidata injoignable : liens inchangés")
            return
        rows += [tuple(b[k]["value"].rsplit("/", 1)[1] for k in "apb") for b in d["results"]["bindings"]]
    pairs = family_pairs(rows, ids)
    write(cache / "family.json", json.dumps(pairs, ensure_ascii=False, indent=0) + "\n")
    print(f"[family] {len(pairs)} liens de parenté, {len({i for p in pairs for i in p[:2]})} artistes")


STAGES = {"mb": stage_mb, "mbrg": stage_mbrg, "export": stage_export, "mbdisc": stage_mbdisc, "life": stage_life, "members": stage_members, "wiki": stage_wiki, "family": stage_family}

def retry_empty():
    """Retire du cache les recherches, listes de release groups et listes de membres vides : elles seront redemandées."""
    for name in ("mb_candidates.json", "mb_rgs.json", "mb_members.json"):
        d = jload(name, {})
        empty = [k for k, v in d.items() if v == []]
        for k in empty:
            del d[k]
        jsave(name, d)
        print(f"[retry-empty] {name} : {len(empty)} entrées vides redemandées")


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--retry-empty" in args:
        args.remove("--retry-empty")
        retry_empty()
    if "--refresh-life" in args:
        args.remove("--refresh-life")
        p = ROOT / "data" / "cache" / "life.json"
        write(p, json.dumps({m: y for m, y in build.load_json(p, {}).items() if y is not None}, indent=0))
    arts = load_artists()
    stages = args or list(STAGES)
    unknown = [s for s in stages if s not in STAGES]
    if unknown:
        sys.exit(f"étape inconnue : {', '.join(unknown)} (étapes : {', '.join(STAGES)})")
    for s in stages:
        STAGES[s](arts)
