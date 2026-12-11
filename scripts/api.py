"""API statique, en lecture seule (GET), servie par GitHub Pages sous /api/ : des fichiers JSON écrits à chaque
construction par build.py, à partir de data/db.json. Aucun code ne tourne côté serveur : les paramètres d'adresse
(?…) sont ignorés, chaque ressource est un fichier. GitHub Pages répond avec Access-Control-Allow-Origin: *.

  /api/index.json               version, licence, chiffres, familles, sous-genres, artistes, pays, anciennes adresses
  /api/families/<id>.json       une famille et ses sous-genres
  /api/subgenres/<id>.json      un sous-genre, sa description et ses artistes
  /api/artists/<id>.json        un artiste : albums, classements, sous-genres, artistes proches, identifiant MusicBrainz
  /api/charts.json              les listes de classements et le classement agrégé des albums

Format décrit dans docs/api.md. Clés en anglais ; textes en {"fr": …, "en": …} (une clé par langue des données). Toute modification du format
incrémente VERSION."""
import json
import re
from pathlib import Path

VERSION = 4  # 2 : aliases en chemins de ressources (un sous-genre retiré peut renvoyer à une famille) ; 3 : composition « unknown » ;
# 4 : identifiants des classements en anglais, sans espace (rs-500, best-sellers…)
LICENSE = "CC BY 4.0, Musica Incognita (LICENSE-DATA.md)"
COMPOSITION = {"": "unknown", "m": "male", "f": "female", "fx": "mixed", "nb": "non-binary"}  # docs/donnees.md, « Composition »
WHY = {"s": "same-scene", "e": "editorial"}


KINDS = {"a": "artists", "g": "subgenres", "f": "families"}


def alias_path(route):
    """« #/g/x » -> « subgenres/x.json » (chemin de la ressource, relatif à /api/)."""
    _, k, i = route.split("/")
    return f"{KINDS[k]}/{i}.json"


def resource_aliases(db):
    """Anciennes ressources -> nouvelles. Une ancienne adresse de page (#/classements -> #/ranking) n'a pas de ressource."""
    return {alias_path(old): alias_path(new) for old, new in db.get("alias", {}).items() if new.split("/")[1] in KINDS}


def build_api(db, site_url):
    """Ressources de l'API : {chemin relatif à /api/ : objet JSON}."""
    # textes traduits : une clé par langue des données (« fr », langue des seeds, puis data/i18n/<code>.json), traduction
    # manquante = texte des seeds
    tr = db["i18n"]
    multi = lambda src, get: {"fr": src, **{c: get(t) if get(t) is not None else src for c, t in tr.items()}}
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

    def rank(tag):  # « rs-500 #12 » -> {"list": "rs-500", "name": …, "position": 12}
        m = re.fullmatch(r"(.*) #(\d+)", tag)
        if not m or m.group(1) not in lists:
            return {"list": tag}
        return {"list": m.group(1), "name": chart_name(m.group(1)), "position": int(m.group(2))}

    def ref(kind, i):
        return f"{kind}/{i}.json"

    def page(route):
        return f"{site_url}/{route}/"

    def art_short(a):
        return {"id": a["id"], "name": a["name"], "country": a["country"], "api": ref("artists", a["id"])}

    out = {}
    agg = {(g.get("a"), g["t"]): g["r"] for g in db["charts"]["albums"] if g.get("a")}
    for a in db["artists"]:
        out[ref("artists", a["id"])] = {
            "id": a["id"], "name": a["name"], "url": page(f"a/{a['id']}"),
            "country": country(a["country"]),
            "type": a.get("type"), "begin": a.get("begin"),
            "composition": COMPOSITION.get(a["comp"], a["comp"]),
            "musicbrainz": a.get("mbid"),
            "subgenres": [{"id": s, "name": sub_name(s), "api": ref("subgenres", s)} for s in a["subs"]],
            "albums": [{"title": x["t"], "year": x.get("y"), "kind": x.get("k"), "musicbrainz": x.get("mb"),
                        "fromCharts": bool(x.get("ch")), "aggregateRank": agg.get((a["id"], x["t"])),
                        "charts": [rank(c) for c in x.get("c", [])]} for x in a["albums"]],
            "related": [dict(art_short(art_by[b]), why=[WHY[w] for w in why if w in WHY]) for b, why in a["sim"] if b in art_by],
        }
    for s in db["subgenres"]:
        picks = s.get("picks", {})
        out[ref("subgenres", s["id"])] = {
            "id": s["id"], "name": sub_name(s["id"]), "url": page(f"g/{s['id']}"),
            "family": {"id": s["family"], "name": fam_name(s["family"]), "api": ref("families", s["family"])},
            "era": s.get("era"),
            # traduction manquante : texte des seeds, comme pour les noms (multi)
            "description": multi(s.get("desc"), lambda t, i=s["id"]: ((t["subgenres"].get(i) or []) + [None, None])[1]),
            "artists": [dict(art_short(art_by[i]), **({"album": art_by[i]["albums"][picks[i]]["t"]} if i in picks else {}))
                        for i in s["artists"]],
        }
    for f in db["families"]:
        out[ref("families", f["id"])] = {
            "id": f["id"], "name": fam_name(f["id"]), "url": page(f"f/{f['id']}"),
            "subgenres": [{"id": s, "name": sub_name(s), "era": sub_by[s].get("era"),
                           "artists": len(sub_by[s]["artists"]), "api": ref("subgenres", s)} for s in f["subs"]],
        }
    out["charts.json"] = {
        "lists": [{"id": l["id"], "name": multi(l["name"], lambda t, i=l["id"]: (t["charts"].get(i) or [None])[0]),
                   "short": chart_name(l["id"]), "url": l.get("u"), "entries": l.get("n"), "sales": bool(l.get("sales"))}
                  for l in db["charts"]["lists"]],
        "albums": [{"rank": g["r"], "title": g["t"], "artist": g.get("ar"), "year": g.get("y"),
                    **({"api": ref("artists", g["a"])} if g.get("a") else {}),
                    "charts": [{"list": l, "position": p} for l, p in g["ranks"]]} for g in db["charts"]["albums"]],
    }
    st = db["stats"]
    out["index.json"] = {
        "version": VERSION, "updated": st.get("updated"), "license": LICENSE, "site": site_url + "/",
        "stats": {k: st[k] for k in ("families", "subgenres", "artists", "albums", "countries") if k in st},
        "families": [{"id": f["id"], "name": fam_name(f["id"]), "api": ref("families", f["id"])} for f in db["families"]],
        "subgenres": [{"id": s["id"], "name": sub_name(s["id"]), "family": s["family"], "api": ref("subgenres", s["id"])}
                      for s in db["subgenres"]],
        "artists": [art_short(a) for a in db["artists"]],
        "countries": [country(c) for c in sorted({a["country"] for a in db["artists"]})],
        "aliases": resource_aliases(db),
        "charts": "charts.json",
    }
    return out


def write(dest, db, site_url):
    """Écrit l'API dans dest (_site/api/) ; les anciens identifiants (db["alias"]) reçoivent le fichier du nouveau."""
    files = build_api(db, site_url)
    for path, obj in files.items():
        p = Path(dest) / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    for old, new in resource_aliases(db).items():  # même type ou non (sous-genre retiré -> sa famille)
        (Path(dest) / old).write_bytes((Path(dest) / new).read_bytes())
    return len(files)
