"""Static, read-only API (GET), served by GitHub Pages under /api/: JSON files written at each
build by build.py, from data/db.json. No code runs on the server: the address parameters
(?…) are ignored, each resource is a file. GitHub Pages answers with Access-Control-Allow-Origin: *.

  /api/index.json               version, licence, figures, families, subgenres, artists, countries
  /api/families/<id>.json       a family and its subgenres
  /api/subgenres/<id>.json      a subgenre, its description and its artists
  /api/artists/<id>.json        an artist: albums, rankings, subgenres, related artists, MusicBrainz id
  /api/ranking.json             the album rankings and the aggregate ranking (/ranking/ page of the site)

Format described in docs/api.md. Keys in English; texts as {"fr": …, "en": …} (one key per language of the data). Any change to the format
increments VERSION."""
import json
import re
from pathlib import Path

VERSION = 5  # 2: aliases as resource paths (a removed subgenre may point to a family); 3: composition “unknown”;
# 4: ids of the rankings in English, without spaces (rs-500, best-sellers…); no more former resources
# (aliases and their files); ids of the families and subgenres in English; url of the pages as /artist/,
# /subgenre/, /family/; charts.json becomes ranking.json (lists -> charts); albums: fromCharts -> source,
# aggregateRank -> rank, charts[].list -> chart, kind as English words (compilation, soundtrack); 5: artists: “country” becomes “countries”, a list
LICENSE = "CC BY 4.0, Musica Incognita (LICENSE-DATA.md)"
KIND = {"compil": "compilation", "BO": "soundtrack"}  # codes of the seeds -> English words (live, EP: unchanged)
COMPOSITION = {"": "unknown", "m": "male", "f": "female", "fx": "mixed", "nb": "non-binary"}  # docs/data.md, “Composition”
WHY = {"s": "same-scene", "e": "editorial", "g": "band-member", "b": "band-member", "m": "same-band", "p": "family", "c": "spouse"}


def build_api(db, site_url):
    """Resources of the API: {path relative to /api/: JSON object}."""
    # translated texts: one key per language of the data (“fr”, language of the seeds, then data/i18n/<code>.json), missing
    # translation = text of the seeds
    tr = db["i18n"]
    multi = lambda src, get: {**{c: get(t) if get(t) is not None else src for c, t in tr.items()}, "fr": src}
    fam_by, sub_by, art_by = ({x["id"]: x for x in db[k]} for k in ("families", "subgenres", "artists"))
    lists = {x["id"]: x for x in db["charts"]["lists"]}
    countries = dict(db["countries"]) if not isinstance(db["countries"], dict) else db["countries"]

    def fam_name(i):
        return multi(fam_by[i]["name"], lambda t: t["families"].get(i))

    def sub_name(i):
        return multi(sub_by[i]["name"], lambda t: (t["subgenres"].get(i) or [None])[0])

    def country(c):
        return {"code": c, **multi(countries.get(c, c), lambda t: t["countries"].get(c))}

    def chart_name(lid):
        return multi(lists[lid]["short"], lambda t: (t["charts"].get(lid) or [None, None])[1])

    def rank(tag):  # “rs-500 #12” -> {"chart": "rs-500", "name": …, "position": 12}
        m = re.fullmatch(r"(.*) #(\d+)", tag)
        if not m or m.group(1) not in lists:
            return {"chart": tag}
        return {"chart": m.group(1), "name": chart_name(m.group(1)), "position": int(m.group(2))}

    def ref(kind, i):
        return f"{kind}/{i}.json"

    def page(route):
        return f"{site_url}/{route}/"

    def art_short(a):
        return {"id": a["id"], "name": a["name"], "countries": a["countries"], "api": ref("artists", a["id"])}

    out = {}
    agg = {(g["a"], g["t"]): g["r"] for g in db["charts"]["albums"]}
    for a in db["artists"]:
        out[ref("artists", a["id"])] = {
            "id": a["id"], "name": a["name"], "url": page(f"artist/{a['id']}"),
            "countries": [country(c) for c in a["countries"]],
            "type": a.get("type"), "begin": a.get("begin"), "end": a.get("end"),
            "composition": COMPOSITION.get(a["comp"], a["comp"]),
            "musicbrainz": a.get("mbid"),
            "subgenres": [{"id": s, "name": sub_name(s), "api": ref("subgenres", s)} for s in a["subs"]],
            "albums": [{"title": x["t"], "year": x.get("y"), "kind": KIND.get(x.get("k"), x.get("k")), "musicbrainz": x.get("mb"),
                        "source": "charts" if x.get("ch") else "editorial", "rank": agg.get((a["id"], x["t"])),
                        "charts": [rank(c) for c in x.get("c", [])]} for x in a["albums"]],
            "related": [dict(art_short(art_by[b]), why=[WHY[w] for w in why if w in WHY]) for b, why in a["sim"] if b in art_by],
        }
    for s in db["subgenres"]:
        picks = s.get("picks", {})
        out[ref("subgenres", s["id"])] = {
            "id": s["id"], "name": sub_name(s["id"]), "url": page(f"subgenre/{s['id']}"),
            "family": {"id": s["family"], "name": fam_name(s["family"]), "api": ref("families", s["family"])},
            "era": s.get("era"),
            # missing translation: text of the seeds, as for the names (multi)
            "description": multi(s.get("desc"), lambda t, i=s["id"]: ((t["subgenres"].get(i) or []) + [None, None])[1]),
            "artists": [dict(art_short(art_by[i]), **({"album": art_by[i]["albums"][picks[i]]["t"]} if i in picks else {}))
                        for i in s["artists"]],
        }
    for f in db["families"]:
        out[ref("families", f["id"])] = {
            "id": f["id"], "name": fam_name(f["id"]), "url": page(f"family/{f['id']}"),
            "subgenres": [{"id": s, "name": sub_name(s), "era": sub_by[s].get("era"),
                           "artists": len(sub_by[s]["artists"]), "api": ref("subgenres", s)} for s in f["subs"]],
        }
    out["ranking.json"] = {
        "charts": [{"id": l["id"], "name": multi(l["name"], lambda t, i=l["id"]: (t["charts"].get(i) or [None])[0]),
                   "short": chart_name(l["id"]), "url": l.get("u"), "entries": l.get("n"), "sales": bool(l.get("sales"))}
                  for l in db["charts"]["lists"]],
        "albums": [{"rank": g["r"], "title": g["t"], "artist": g["ar"], "year": g.get("y"), "api": ref("artists", g["a"]),
                    "charts": [{"chart": l, "position": p} for l, p in g["ranks"]]} for g in db["charts"]["albums"]],
    }
    st = db["stats"]
    out["index.json"] = {
        "version": VERSION, "updated": st.get("updated"), "license": LICENSE, "site": site_url + "/",
        "stats": {k: st[k] for k in ("families", "subgenres", "artists", "albums", "countries") if k in st},
        "families": [{"id": f["id"], "name": fam_name(f["id"]), "api": ref("families", f["id"])} for f in db["families"]],
        "subgenres": [{"id": s["id"], "name": sub_name(s["id"]), "family": s["family"], "api": ref("subgenres", s["id"])}
                      for s in db["subgenres"]],
        "artists": [art_short(a) for a in db["artists"]],
        "countries": [country(c) for c in sorted({c for a in db["artists"] for c in a["countries"]})],
        "ranking": "ranking.json",
    }
    return out


def write(dest, files):
    """Writes an API (files: {path: object}) into dest: _site/api/, or _site/classical/api/ (classical_api.py)."""
    for path, obj in files.items():
        p = Path(dest) / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return len(files)
