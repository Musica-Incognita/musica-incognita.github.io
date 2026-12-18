"""Vérifie les enregistrements des seeds auprès de MusicBrainz : existence (interprète + compositeur + titre) et année.
Lent (une requête par seconde environ), à relancer sans risque : réponses en cache dans data/classical/cache/raw/recordings.json.
Écrit data/classical/reports/recordings-to-check.txt : rien n'est corrigé tout seul. Construire le site avant (data/classical/db.json)."""
import json
import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

import build
import classical
from enrich import write

DATA = Path(__file__).resolve().parent.parent / "data/classical"
CACHE = DATA / "cache/raw/recordings.json"
GAP = 1.2
STOP = set("the and for from les des une pour avec sur dans book livre libro no op major minor majeur mineur mayor menor music musique musica works oeuvres complete".split())


def norm(s):
    return unicodedata.normalize("NFKD", s.lower().replace("ł", "l").replace("ø", "o")).encode("ascii", "ignore").decode()


def search(q, cache):
    """Parutions [date, titre, artistes] ; None si le réseau échoue (jamais mis en cache)."""
    if q in cache:
        return cache[q]
    url = "https://musicbrainz.org/ws/2/release/?" + urllib.parse.urlencode({"query": q, "fmt": "json", "limit": 100})
    for k in range(20):
        time.sleep(GAP)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": build.USER_AGENT}), timeout=30) as r:
                d = json.load(r)
            cache[q] = [[x.get("date") or "", x["title"], "".join(a.get("name", "") + a.get("joinphrase", "") for a in x.get("artist-credit", []))] for x in d.get("releases", [])]
            write(CACHE, json.dumps(cache, ensure_ascii=False))
            return cache[q]
        except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError):
            time.sleep(1)  # 503 fréquents (service chargé) : on redemande, toujours à plus d'une seconde d'écart
    return None


def words(titles):
    """Mots du titre assez longs pour reconnaître une parution, réduits à leur racine (« symphonie », « symphony » -> « symph »)."""
    w = {x for t in titles for x in re.findall(r"[a-z]{4,}", norm(t)) if x not in STOP}
    return {x[:5] for x in w} | ({"trio"} if any("trio" in norm(t) for t in titles) else set())


def check(w, r, comp, names, titles, cache):
    last, lead = comp["short"].split()[-1], names[0]
    found = search(f'artist:"{lead}" AND (artist:"{last}" OR release:"{last}")', cache)
    if found is None:
        return "réseau", [], ""
    key = words(titles)
    hit = [x for x in found if any(k in norm(x[1]) for k in key)]
    if not hit:
        more = search(f'artist:"{lead}" AND release:({" OR ".join(sorted({x for t in titles for x in re.findall(r"[a-z]{4,}", norm(t)) if x not in STOP}) or [last])})', cache)
        if more is None:
            return "réseau", [], ""
        hit = [x for x in more if any(k in norm(x[1]) for k in key) and (norm(last) in norm(x[1] + x[2]) or len(key) > 1)]
    years = sorted({x[0][:4] for x in hit if x[0]})
    if hit:
        return "exact" if str(r["y"]) in years else "année", years[:5], hit[0][1]
    return ("compositeur" if found else "absent"), sorted({x[0][:4] for x in found if x[0]})[:5], found[0][1] if found else ""


def main():
    db = json.loads((DATA / "db.json").read_text("utf-8"))
    i18n = classical.build_db()[1]
    comp, perf = {c["id"]: c for c in db["composers"]}, {p["id"]: p["name"] for p in db["performers"]}
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    cache = json.loads(CACHE.read_text("utf-8")) if CACHE.exists() else {}
    out, n = {}, 0
    for w in db["works"]:
        titles = [w["title"], *(i18n[c]["works"].get(w["id"], "") for c in ("en", "es"))]
        for r in w["recs"]:
            st, years, title = check(w, r, comp[w["composer"]], [perf[p] for p in r["p"]], titles, cache)
            out.setdefault(st, []).append(" | ".join([comp[w["composer"]]["name"], w["title"], ", ".join(perf[p] for p in r["p"]), r["l"], str(r["y"]), " ".join(years), title[:70]]))
            n += 1
            print(n, st, out[st][-1], flush=True)
    heads = {"absent": "Introuvables : existence et année à confirmer", "compositeur": "Interprète trouvé avec ce compositeur, mais pas ce titre (souvent un coffret ou un récital)",
             "année": "Parution trouvée, mais jamais avec l'année du seed (souvent une réédition : MusicBrainz connaît mal les disques d'avant le CD)", "réseau": "Non vérifiés : réseau"}
    text = [f"# Enregistrements comparés à MusicBrainz le {date.today()} : {n}, dont {len(out.get('exact', []))} à l'année confirmée (non listés)"]
    for k, h in heads.items():
        if out.get(k):
            text += ["", f"## {h} ({len(out[k])})", *out[k]]
    (DATA / "reports/recordings-to-check.txt").write_text("\n".join(text) + "\n", "utf-8")
    print({k: len(v) for k, v in out.items()})


if __name__ == "__main__":
    main()
