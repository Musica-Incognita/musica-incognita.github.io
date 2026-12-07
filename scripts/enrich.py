#!/usr/bin/env python3
"""Vérifie et enrichit la base via MusicBrainz et ListenBrainz (API publiques, sans clé).

Étapes (toutes incrémentales, résultats bruts en cache dans data/cache/raw/) :
  mb      recherche des artistes sur MusicBrainz (requêtes groupées), choix du bon candidat
  lbtop   albums les plus écoutés par artiste (ListenBrainz) -> vérification des titres
  mbrg    pour les albums non trouvés : liste complète des release groups MusicBrainz
  mbdisc  taille de la discographie (albums studio) -> nombre d'albums affichés par artiste
  lbpop   nombre d'auditeurs par artiste (ListenBrainz)
  lbsim   artistes similaires d'après les sessions d'écoute (ListenBrainz labs)
  export  écrit data/cache/musicbrainz.json et listenbrainz.json pour build.py

Usage : python3 scripts/enrich.py [étape ...]   (sans argument : toutes)
"""
import json, os, sys, time, re, urllib.request, urllib.parse, urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import build  # noqa: E402

ROOT = build.ROOT
RAW = ROOT / "data" / "cache" / "raw"
RAW.mkdir(parents=True, exist_ok=True)
UA = "MusicaIncognita/0.1 (personal, non-commercial music discovery project)"
LB_TOKEN = os.environ.get("LISTENBRAINZ_TOKEN", "").strip()  # jeton personnel : https://listenbrainz.org/settings/
LB_SIM_ALGO = "session_based_days_7500_session_300_contribution_5_threshold_10_limit_100_filter_True_skip_30"
norm = build.norm

_last = {"mb": 0.0, "lb": 0.0}
_stats = {"retry": 0}


def get(url, kind="mb", data=None, tries=5):
    gap = float(os.environ.get("MB_GAP", "1.6")) if kind == "mb" else 0.34
    for i in range(tries):
        wait = _last[kind] + gap - time.time()
        if wait > 0:
            time.sleep(wait)
        _last[kind] = time.time()
        hdr = {"User-Agent": UA, "Accept": "application/json"}
        if data: hdr["Content-Type"] = "application/json"
        if kind == "lb" and LB_TOKEN: hdr["Authorization"] = "Token " + LB_TOKEN
        req = urllib.request.Request(url, data=data, headers=hdr)
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code in (429, 503, 502, 504):
                _stats["retry"] += 1
                time.sleep(2 + i); continue
            if e.code in (401, 403) and i < 2:
                time.sleep(5); continue
            if e.code in (400, 401, 403, 404, 500):
                print(f"\n  HTTP {e.code} ignoré : {url[:120]}", flush=True)
                return None
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            time.sleep(3 * (i + 1))
    return None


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
    return re.sub(r"\s*\((?:UK|IT|italo disco|JP)\)$", "", name)


def load_artists():
    _, _, artists, _ = build.parse_seeds(lambda *_: None)
    return artists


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
                out.append({"mbid": r["id"], "name": r["name"], "score": r.get("score", 0), "country": r.get("country"),
                            "area": (r.get("area") or {}).get("name"), "type": r.get("type"), "gender": r.get("gender"),
                            "begin": ((r.get("life-span") or {}).get("begin") or "")[:4], "dis": r.get("disambiguation", "")})
        return out

    batch = 8
    for i in range(0, len(todo), batch):
        grp = todo[i:i + batch]
        q = " OR ".join('artist:"%s"' % search_name(a["name"]).replace('"', '') for a in grp)
        d = get("https://musicbrainz.org/ws/2/artist/?" + urllib.parse.urlencode({"query": q, "fmt": "json", "limit": 100}))
        res = (d or {}).get("artists", [])
        for a in grp:
            c = pick(a, res)
            if not c:  # repli : requête individuelle
                d2 = get("https://musicbrainz.org/ws/2/artist/?" + urllib.parse.urlencode(
                    {"query": 'artist:"%s" OR alias:"%s"' % ((search_name(a["name"]).replace('"', ''),) * 2), "fmt": "json", "limit": 25}))
                c = pick(a, (d2 or {}).get("artists", []))
            cand[a["id"]] = c
        jsave("mb_candidates.json", cand)
        print(f"  {min(i + batch, len(todo))}/{len(todo)}", end="\r", flush=True)
    print()


def ranked_candidates(a, cand):
    c = cand.get(a["id"], [])
    # préfère le bon pays, puis le score, puis l'artiste ayant des infos
    return sorted(c, key=lambda x: (x.get("country") != a["country"] and x.get("area") is not None, -x["score"]))


# ---------------------------------------------------------------- album matching
def tnorm(t):
    t = re.sub(r"\(.*?\)|\[.*?\]", "", t)
    return norm(t)


def match_album(title, rgs, year=None):
    """Release-group correspondant au titre ; parmi plusieurs candidats (rééditions, coffrets, compilations
    homonymes), préfère un album studio puis l'année la plus proche de celle de la seed (ou la plus ancienne)."""
    n, n2 = norm(title), tnorm(title)
    def best(hits):
        if not hits:
            return None
        return min(hits, key=lambda rg: (rg.get("type") not in ("Album", "EP", "Single", None),
                                         abs(rg["y"] - year) if year and rg.get("y") else (rg.get("y") or 9999) - 1900 if not year else 9999))
    exact = [rg for rg in rgs if norm(rg["t"]) == n or tnorm(rg["t"]) == n2]
    if exact:
        return best(exact)
    return best([rg for rg in rgs if len(n2) >= 6 and (n2 in norm(rg["t"]) or (len(norm(rg["t"])) >= 6 and norm(rg["t"]) in n))])


def stage_lbtop(artists):
    cand = jload("mb_candidates.json", {})
    top = jload("lb_top.json", {})
    need = set()
    for a in artists.values():
        for c in ranked_candidates(a, cand)[:3]:
            need.add(c["mbid"])
    todo = [m for m in need if m not in top]
    print(f"[lbtop] {len(todo)} artistes")
    for i, m in enumerate(todo):
        d = get(f"https://api.listenbrainz.org/1/popularity/top-release-groups-for-artist/{m}", "lb")
        top[m] = [{"t": x["release_group"]["name"], "id": x["release_group_mbid"], "type": x["release_group"].get("type"),
                   "y": int(x["release_group"]["date"][:4]) if (x["release_group"].get("date") or "")[:4].isdigit() else None,
                   "n": x.get("total_listen_count", 0)} for x in (d or [])]
        if i % 50 == 0:
            jsave("lb_top.json", top); print(f"  {i}/{len(todo)}", end="\r", flush=True)
    jsave("lb_top.json", top)
    print()


def choose(a, cand, top, rgs_full):
    """Choisit le candidat MusicBrainz dont la discographie colle le mieux aux albums de la seed."""
    best, best_score = None, -1
    # homonyme impossible : actif seulement après le premier album de la seed (ex. collectif « Pink Floyd » de 2023)
    first = min((x["y"] for x in a["albums"] if x.get("y")), default=None)
    ok = [c for c in ranked_candidates(a, cand)
          if not (first and (c.get("begin") or "")[:4].isdigit() and int(c["begin"][:4]) > first + 1)]
    for rank, c in enumerate(ok[:3]):
        rgs = top.get(c["mbid"], []) + rgs_full.get(c["mbid"], [])
        hits = sum(1 for x in a["albums"] if match_album(x["t"], rgs))
        if not hits and c.get("country") and c["country"] != a["country"] and c["country"] not in ("XE", "XW"):
            continue  # autre pays et aucun album en commun : homonyme

        score = hits * 10 + (3 if c.get("country") == a["country"] else 0) - rank
        if score > best_score:
            best, best_score = c, score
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
""".split())


_cp = ROOT / "data" / "cache" / "canon.json"
_CANON = json.loads(_cp.read_text()) if _cp.exists() else {}


def in_scope(a):
    """Artiste à vérifier : présent dans une scène de niche, avec au moins un album absent des classements."""
    if os.environ.get("MB_SCOPE") == "tout":
        return True
    unranked = any(f"{build.norm(a['name'])}|{build.norm(x['t'])}" not in _CANON for x in a["albums"])
    return unranked and any(s in RISKY_SUBS for s in a["subs"])


def stage_mbrg(artists):
    artists = {k: a for k, a in artists.items() if in_scope(a)}
    cand = jload("mb_candidates.json", {})
    top = jload("lb_top.json", {})
    full = jload("mb_rgs.json", {})
    todo = []
    for a in artists.values():
        c = choose(a, cand, top, full)
        if not c or c["mbid"] in full:
            continue
        rgs = top.get(c["mbid"], [])
        if any(not match_album(x["t"], rgs) for x in a["albums"]):
            todo.append(c["mbid"])
    # 2e passe : candidats alternatifs pour les artistes dont aucune discographie récupérée ne contient un album de la seed
    for a in artists.values():
        cs = ranked_candidates(a, cand)[:3]
        fetched = [c for c in cs if c["mbid"] in full]
        if fetched and a["albums"] and not any(match_album(x["t"], top.get(c["mbid"], []) + full[c["mbid"]]) for c in fetched for x in a["albums"]):
            todo += [c["mbid"] for c in cs if c["mbid"] not in full]
    todo = list(dict.fromkeys(todo))
    print(f"[mbrg] {len(todo)} artistes à vérifier sur MusicBrainz")
    titles = {}
    for a in artists.values():
        for c in ranked_candidates(a, cand)[:3]:
            titles.setdefault(c["mbid"], []).extend(x["t"] for x in a["albums"])
    for i, m in enumerate(todo):
        ts = list(dict.fromkeys(titles.get(m, [])))[:6]
        if not ts:
            full[m] = []; continue
        def q(t):
            t = re.sub(r'[\\"+\-!(){}\[\]^~*?:/]|&&|\|\|', " ", t).strip()
            return f'releasegroup:"{t}"'
        query = f'arid:{m} AND (' + " OR ".join(q(t) for t in ts) + ")"
        d = get("https://musicbrainz.org/ws/2/release-group/?" + urllib.parse.urlencode({"query": query, "fmt": "json", "limit": 100}))
        out = []
        for x in (d or {}).get("release-groups", []):
            y = (x.get("first-release-date") or "")[:4]
            out.append({"t": x["title"], "id": x["id"], "type": x.get("primary-type"), "y": int(y) if y.isdigit() else None})
        full[m] = out
        if i % 25 == 0:
            jsave("mb_rgs.json", full); print(f"  {i}/{len(todo)} (réessais : {_stats['retry']})", end="\r", flush=True)
    jsave("mb_rgs.json", full)
    print()


def chosen_map(artists):
    cand = jload("mb_candidates.json", {})
    top = jload("lb_top.json", {})
    full = jload("mb_rgs.json", {})
    return {aid: choose(a, cand, top, full) for aid, a in artists.items()}, top, full


def stage_lbpop(artists):
    ch, _, _ = chosen_map(artists)
    pop = jload("lb_pop.json", {})
    mbids = [c["mbid"] for c in ch.values() if c and c["mbid"] not in pop]
    print(f"[lbpop] {len(mbids)} artistes")
    for i in range(0, len(mbids), 100):
        d = get("https://api.listenbrainz.org/1/popularity/artist", "lb",
                data=json.dumps({"artist_mbids": mbids[i:i + 100]}).encode())
        for x in d or []:
            pop[x["artist_mbid"]] = {"listens": x.get("total_listen_count") or 0, "listeners": x.get("total_user_count") or 0}
    jsave("lb_pop.json", pop)


def stage_lbsim(artists):
    ch, _, _ = chosen_map(artists)
    sim = jload("lb_sim.json", {})
    todo = [c["mbid"] for c in ch.values() if c and c["mbid"] not in sim]
    print(f"[lbsim] {len(todo)} artistes")
    for i, m in enumerate(todo):
        d = get(f"https://labs.api.listenbrainz.org/similar-artists/json?artist_mbids={m}&algorithm={LB_SIM_ALGO}", "lb")
        sim[m] = [x["artist_mbid"] for x in (d or []) if isinstance(x, dict) and x.get("artist_mbid")][:100]
        if i % 50 == 0:
            jsave("lb_sim.json", sim); print(f"  {i}/{len(todo)}", end="\r", flush=True)
    jsave("lb_sim.json", sim)
    print()


def stage_export(artists):
    ch, top, full = chosen_map(artists)
    pop = jload("lb_pop.json", {})
    sim = jload("lb_sim.json", {})
    mb_out, lb_out, report = {}, {}, []
    for aid, a in artists.items():
        c = ch.get(aid)
        if not c:
            report.append(f"INTROUVABLE\t{a['name']}")
            continue
        rgs = top.get(c["mbid"], []) + full.get(c["mbid"], [])
        albums = {}
        for x in a["albums"]:
            h = match_album(x["t"], rgs, x.get("y"))
            if h:
                albums[x["t"]] = {"y": h.get("y"), "id": h["id"], "title": h["t"]}
            elif c["mbid"] in full:  # seulement si la discographie a été interrogée
                report.append(f"ALBUM?\t{a['name']}\t{x['t']} ({x.get('y')})")
        if not albums and a["albums"] and c["mbid"] in full:
            report.append(f"MATCH-DOUTEUX\t{a['name']}\t{c['name']} [{c.get('country')}] {c.get('dis')}")
        mb_out[aid] = {"mbid": c["mbid"], "country": c.get("country"), "gender": c.get("gender"), "type": c.get("type"),
                       "begin": int(c["begin"]) if (c.get("begin") or "").isdigit() else None, "albums": albums,
                       "top": [{"t": r["t"], "y": r["y"], "type": r["type"], "n": r["n"]} for r in top.get(c["mbid"], [])[:6]]}
        p = pop.get(c["mbid"], {})
        lb_out[c["mbid"]] = {"listeners": p.get("listeners"), "listens": p.get("listens"), "similar": sim.get(c["mbid"], [])}
        if c.get("country") and c["country"] != a["country"] and c["country"] not in ("XE", "XW"):
            report.append(f"PAYS\t{a['name']}\tseed {a['country']} / MB {c['country']}")
        if c.get("gender") == "Female" and not a["g"]:
            report.append(f"GENRE\t{a['name']}\tMB: Female, seed: non-f")
        if c.get("gender") == "Male" and a["g"] == "f":
            report.append(f"GENRE\t{a['name']}\tMB: Male, seed: f")
    write(ROOT / "data" / "cache" / "musicbrainz.json", json.dumps(mb_out, ensure_ascii=False, indent=0))
    write(ROOT / "data" / "cache" / "listenbrainz.json", json.dumps(lb_out, ensure_ascii=False, indent=0))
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
            d = get("https://musicbrainz.org/ws/2/release-group?" + urllib.parse.urlencode({"artist": m, "type": "album", "fmt": "json", "limit": 100, "offset": off}))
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
STAGES = {"mb": stage_mb, "lbtop": stage_lbtop, "mbrg": stage_mbrg, "lbpop": stage_lbpop, "lbsim": stage_lbsim, "export": stage_export, "mbdisc": stage_mbdisc}

if __name__ == "__main__":
    arts = load_artists()
    stages = sys.argv[1:] or list(STAGES)
    if not LB_TOKEN:
        skipped = [x for x in stages if x.startswith("lb")]
        stages = [x for x in stages if not x.startswith("lb")]
        if skipped:
            print(f"Pas de LISTENBRAINZ_TOKEN : étapes ListenBrainz ignorées ({', '.join(skipped)}). "
                  "Albums vérifiés via MusicBrainz uniquement.")
    for s in stages:
        STAGES[s](arts)
