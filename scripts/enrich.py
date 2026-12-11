#!/usr/bin/env python3
"""Vérifie et enrichit la base via MusicBrainz (API publique, sans clé ni jeton).

Étapes (toutes incrémentales, résultats bruts en cache dans data/cache/raw/) :
  mb      recherche des artistes sur MusicBrainz (requêtes groupées), choix du bon candidat
  mbrg    pour les albums non trouvés : liste complète des release groups MusicBrainz
  mbdisc  taille de la discographie (albums studio) -> nombre d'albums affichés par artiste
  export  écrit data/cache/musicbrainz.json pour build.py
  wiki    Wikidata (CC0), par identifiant MusicBrainz : article Wikipédia dans chaque langue du site, pays et date
          (naissance ou création) pour le contrôle croisé -> data/cache/wikidata.json (après export)

ListenBrainz n'est pas utilisé (il demande un jeton personnel), par choix.

Une réponse définitive (trouvé, ou 404 : rien) est mise en cache ; un échec réseau (coupure, 503 répétés) ne l'est
jamais : l'entrée sera redemandée au prochain passage.

Usage : python3 scripts/enrich.py [--retry-empty] [étape ...]   (sans étape : toutes)
  --retry-empty  redemande les recherches et discographies vides du cache (anciens échecs réseau possibles)
"""
import json, os, sys, time, re, urllib.request, urllib.parse, urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import build  # noqa: E402

ROOT = build.ROOT
RAW = ROOT / "data" / "cache" / "raw"
RAW.mkdir(parents=True, exist_ok=True)
UA = "MusicaIncognita/0.1 (personal, non-commercial music discovery project)"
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
            if e.code in (401, 403) and i < 2:
                time.sleep(5); continue
            if e.code in (400, 401, 403, 404):  # réponse définitive : rien à trouver
                print(f"\n  HTTP {e.code} ignoré : {url[:120]}", flush=True)
                return None
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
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
    identifier), pour corriger un homonyme que choose() ne peut pas départager."""
    _, _, artists, _ = build.parse_seeds(lambda *_: None)
    for aid, o in build.load_json(build.OVERRIDES, {}).items():
        if aid in artists and "mbid" in o:
            artists[aid]["pin"] = o["mbid"]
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


# ordre de préférence des types de release-group ; un EP ou un single n'égale un album que si la seed le dit (« k »)
RG_TYPE_ORDER = {"Album": 0, None: 1, "EP": 2, "Single": 3}
SEED_KIND_TYPE = {"EP": "EP", "single": "Single"}
# release-group qui désigne une autre version, écarté sauf si la seed la nomme (« Thousand Knives (Thundercat remodel) »)
DERIVED = re.compile(r"\b(remix(es|ed)?|remodel(led)?|edits?|versions?|mixes|reworks?|rmx)\b", re.I)


def match_album(title, rgs, year=None, kind=None):
    """Release-group correspondant au titre ; parmi plusieurs candidats (single ou EP homonymes, rééditions, coffrets),
    préfère un album (ou, à égalité, un EP ou un single si la seed le dit : `kind`), puis l'année la plus proche de
    celle de la seed (ou la plus ancienne). Un single de 1948 n'a souvent sur MusicBrainz qu'une réédition tardive : à
    égalité de type, l'année départage. Pour un album de la seed, un single ou un EP à plus d'un an de son année est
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
canterbury-scene rock-progressif-italien zeuhl-prog-francais krautrock rock-experimental-avant-rock coldwave-darkwave
blackgaze-post-black-metal sludge-metal post-metal grindcore death-metal black-metal emo-midwest-90s math-rock
slowcore-sadcore lo-fi-indie-rock-90s pionniers-electroniques-musique-concrete berlin-school-musique-planante
techno-pop-japonais musique-industrielle ebm-electro-indus synthwave vaporwave chillwave italo-disco microhouse-minimal
electro-detroit-miami dub-techno goa-psytrance gabber-hardcore breakbeat-hardcore-rave-uk breakcore
ambient-japonais-kankyo-ongaku deconstructed-club footwork-juke hyperpop-pc-music jungle atmospheric-intelligent-d-b
techstep neurofunk liquid-funk jump-up halftime-d-b-minimale uk-garage-2-step grime post-dubstep-future-garage
uk-funky-bassline bass-music-globale memphis-rap-chopped-and-screwed hip-hop-instrumental-beat-scene drill
cloud-rap-emo-rap rap-alternatif-contemporain bounce-dirty-south-2000s rap-francais-annees-90 rap-francais-2000-2025
blues-classique-feminin hill-country-blues freak-folk-new-weird-america fingerstyle-american-primitive
nouvelle-scene-jazz-uk spiritual-jazz jazz-europeen-ecm city-pop shibuya-kei j-rock-indie-japonais mandopop-cantopop
k-pop chanson-quebecoise dub-uk-dub-stepper lovers-rock dancehall calypso-soca kompa-zouk
funk-carioca-pop-bresilienne-actuelle cumbia-chicha nueva-cancion-folk-latino highlife-juju
amapiano-musiques-sud-africaines-actuelles musiques-sud-africaines-mbaqanga-jazz-pop musique-mandingue-malienne
musique-senegalaise-mbalax-co rumba-congolaise-soukous blues-touareg-desert musiques-ethiopiennes-ethio-jazz
rai-musiques-maghrebines tarab-musique-arabe-classique pop-psyche-anatolienne-et-iranienne musique-filmi-indienne
musique-classique-indienne-qawwali drone-ambient-experimental musique-bruitiste-noise-power-electronics
musiques-grecques-rebetiko-laiko-entekhno folk-nordique-joik klezmer-musiques-juives-d-europe
musiques-bretonnes-regionales-de-france rock-russe-sovietique movida-chanson-espagnole rap-belge rap-quebecois
rap-d-afrique-francophone rap-allemand rap-italien rap-japonais-coreen rap-espagnol-latino uk-hip-hop-road-rap horrorcore
bay-area-mob-music-hyphy anarcho-punk crust-d-beat horror-punk-deathrock no-wave garage-punk powerviolence punk-japonais
psychobilly black-metal-symphonique metal-bresilien dungeon-synth witch-house lo-fi-house-outsider-house
balearic-cosmic-disco northern-soul go-go jazz-japonais jazz-polonais jazz-bresilien aacm-jazz-d-avant-garde
piedmont-blues swamp-blues boogie-woogie-piano-blues jump-blues western-swing old-time-musiques-des-appalaches neofolk
cajun-zydeco texas-country-red-dirt mento dub-poetry mizik-rasin-musiques-haitiennes forro-baiao-mangue-beat
axe-samba-reggae choro sertanejo musiques-andines-afro-peruviennes tejano-tex-mex kwaito-gqom-afro-house chimurenga-jit
zamrock-afro-rock-70s musique-israelienne enka-musiques-traditionnelles-japonaises glitch-microsound
exotica-space-age-pop musique-contemporaine-avant-garde fado chanson-italienne-cantautori-canzone neue-deutsche-welle
rock-chanson-allemands
dark-ambient chiptune-bitpop hauntology minimal-synth aggrotech-electro-industriel drill-n-bass turntablism
lo-fi-hip-hop-chillhop wonky-glitch-hop trap-metal detroit-trap-street-rap pub-rock screamo-skramz
hardcore-new-yorkais-youth-crew melodic-hardcore cowpunk queercore synth-punk black-metal-melodique black-metal-paien
twee-pop-c86 kayokyoku hypnagogic-pop easy-listening-lounge-library-music folk-psychedelique-acid-folk chamber-folk
chants-de-marins musiques-autochtones-d-amerique-du-nord third-stream dark-jazz chamber-jazz ragtime-stride
indo-jazz-jazz-du-monde improvisation-libre swamp-pop street-soul-brit-soul gnawa musiques-savantes-persane-ottomane
musiques-de-chine-de-coree hawai-oceanie-autochtone candombe-musique-uruguayenne schlager field-recordings-paysages-sonores
hi-nrg freestyle hard-dance-hardstyle-happy-hardcore grands-interpretes-enregistrements
rock-italien pop-italienne-musica-leggera pop-russe-post-sovietique rock-japonais-annees-60-80 folk-rock-coreens
pop-indie-coreens-avant-la-k-pop rap-russe rock-argentin-rock-nacional rock-bresilien-jovem-guarda-brock
pop-rock-neerlandais-nederpop pop-rock-belges pop-rock-suedois pop-rock-norvegiens pop-rock-danois rock-pop-polonais
rock-chanson-tcheques rock-pop-hongrois rock-pop-roumains rock-pop-ukrainiens rock-pop-grecs rock-indie-espagnols
rock-chilien pop-rock-turcs arabesk folk-anatolien-turku pop-persane scene-alternative-arabe rock-indie-d-asie-du-sud
dangdut-keroncong luk-thung-mor-lam chanson-vietnamienne-tan-nhac folk-pop-taiwanais-campus-folk rock-chinois
pop-rock-indonesiens pop-rock-thailandais v-pop-indie-vietnamiens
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
            h = match_album(x["t"], rgs, x.get("y"), x.get("k"))
            if h:
                albums[x["t"]] = {"y": h.get("y"), "id": h["id"], "title": h["t"]}
            elif c["mbid"] in full:  # seulement si la discographie a été interrogée
                report.append(f"ALBUM?\t{a['name']}\t{x['t']} ({x.get('y')})")
        if not albums and a["albums"] and c["mbid"] in full:
            report.append(f"MATCH-DOUTEUX\t{a['name']}\t{c['name']} [{c.get('country')}] {c.get('dis')}")
        mb_out[aid] = {"mbid": c["mbid"], "country": c.get("country"), "gender": c.get("gender"), "type": c.get("type"),
                       "begin": int(c["begin"]) if (c.get("begin") or "").isdigit() else None, "albums": albums}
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


# ordre par défaut : mbdisc après export, dont il lit le résultat (identifiants des artistes ajoutés)
WIKI_SPARQL = """SELECT ?mbid ?item ?lang ?title ?cc ?date WHERE {
  VALUES ?mbid { %s }
  ?item wdt:P434 ?mbid .
  OPTIONAL { ?art schema:about ?item ; schema:inLanguage ?lang ; schema:name ?title ; schema:isPartOf ?site .
             FILTER(?lang IN (%s) && ?site = IRI(CONCAT("https://", ?lang, ".wikipedia.org/"))) }
  OPTIONAL { ?item wdt:P27|wdt:P495|wdt:P17 ?c . ?c wdt:P297 ?cc . }
  OPTIONAL { ?item wdt:P569|wdt:P571 ?date . }
}"""


def stage_wiki(artists):
    """Articles Wikipédia des artistes identifiés sur MusicBrainz, par Wikidata (propriété P434 = identifiant
    MusicBrainz) : une requête SPARQL par paquet d'identifiants. Cache par identifiant (data/cache/raw/wikidata.json ;
    {} = aucun élément Wikidata, réponse définitive), puis data/cache/wikidata.json :
    {mbid: [{"q": élément, "wiki": {langue: titre}, "cc": [pays ISO], "year": année}, …]}, éléments avec au moins un
    article. Langues : celles du site (src/i18n/*.json), notées dans le cache ("_langs") : une langue ajoutée au site fait
    tout redemander. Plusieurs éléments pour un même identifiant (erreur de
    Wikidata : Neil Young et le physicien Thomas Young…) : build.py choisit par l'année."""
    langs = sorted(build.ui_languages())
    mb = json.loads((ROOT / "data" / "cache" / "musicbrainz.json").read_text(encoding="utf-8"))
    ids = sorted({v["mbid"] for v in mb.values() if v.get("mbid")})
    raw = jload("wikidata.json", {})
    if set(langs) - set(raw.get("_langs", [])):
        todo = ids  # nouvelle langue : chaque identifiant est redemandé, les titres dans toutes les langues
    else:
        todo = [m for m in ids if m not in raw]
    failed = False
    print(f"[wiki] {len(ids)} identifiants MusicBrainz, {len(todo)} à demander à Wikidata")
    for i in range(0, len(todo), 150):
        part = todo[i:i + 150]
        q = WIKI_SPARQL % (" ".join(f'"{m}"' for m in part), ", ".join(f'"{l}"' for l in langs))
        # POST : en GET, une requête de cette longueur est refusée (429)
        try:
            d = get("https://query.wikidata.org/sparql", kind="wd", data=urllib.parse.urlencode({"query": q, "format": "json"}).encode(),
                    ctype="application/x-www-form-urlencoded")
        except NetworkError:
            d = None  # Wikidata injoignable : paquet redemandé au prochain passage, les suivants sont tentés
        if d is None:
            failed = True
            continue
        got = {m: {} for m in part}
        for b in d["results"]["bindings"]:
            m, item = b["mbid"]["value"], b["item"]["value"].rsplit("/", 1)[1]
            e = got[m].setdefault(item, {"wiki": {}, "cc": [], "year": None})
            if "title" in b: e["wiki"][b["lang"]["value"]] = b["title"]["value"]
            if "cc" in b and b["cc"]["value"] not in e["cc"]: e["cc"].append(b["cc"]["value"])
            y = re.match(r"-?\d+", b.get("date", {}).get("value", "")) if "date" in b else None
            if y and (e["year"] is None or int(y[0]) < e["year"]): e["year"] = int(y[0])
        raw.update(got)
        jsave("wikidata.json", raw)
        print(f"\r[wiki] {min(i + 150, len(todo))}/{len(todo)}", end="", flush=True)
    if not failed:
        raw["_langs"] = langs
        jsave("wikidata.json", raw)
    out = {}
    for m in ids:
        items = [{"q": q, **e} for q, e in sorted((raw.get(m) or {}).items()) if e["wiki"]]
        if items:
            out[m] = items
    (ROOT / "data" / "cache" / "wikidata.json").write_text(json.dumps(out, ensure_ascii=False, indent=0, sort_keys=True) + "\n", encoding="utf-8")
    n = lambda l: sum(1 for v in out.values() if any(l in e["wiki"] for e in v))
    print(f"\n[wiki] {len(out)} éléments Wikidata ; articles : " + ", ".join(f"{l} {n(l)}" for l in langs))


STAGES = {"mb": stage_mb, "mbrg": stage_mbrg, "export": stage_export, "mbdisc": stage_mbdisc, "wiki": stage_wiki}

def retry_empty():
    """Retire du cache les recherches et listes de release groups vides : elles seront redemandées."""
    for name in ("mb_candidates.json", "mb_rgs.json"):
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
    arts = load_artists()
    stages = args or list(STAGES)
    unknown = [s for s in stages if s not in STAGES]
    if unknown:
        sys.exit(f"étape inconnue : {', '.join(unknown)} (étapes : {', '.join(STAGES)})")
    for s in stages:
        STAGES[s](arts)
