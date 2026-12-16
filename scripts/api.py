"""API statique, en lecture seule (GET), servie par GitHub Pages sous /classical/api/ : des fichiers JSON écrits à chaque
construction par build.py. Aucun code côté serveur : les paramètres d'adresse (?…) sont ignorés, chaque ressource est un fichier.

  index.json               version, licence, chiffres, listes de tout ce qui a son fichier
  families/<id>.json       une formation et ses répertoires
  repertoires/<id>.json    un répertoire et ses œuvres
  works/<id>.json          une œuvre, ses enregistrements et ses versions
  composers/<id>.json      un compositeur et ses œuvres
  performers/<id>.json     un interprète et ses enregistrements

Format décrit dans docs/api.md (même principe que l'API du site principal) ; toute modification du format incrémente VERSION."""
from urllib.parse import quote
import json
import re

VERSION = 1
LICENSE = "CC BY 4.0, Musica Incognita"
COMPOSITION = {"f": "female", "m": "male"}


def build_api(db, i18n, site_url):
    """{chemin relatif à /api/ : objet JSON}. i18n : {langue: données traduites}, le français étant celui des seeds."""
    fam, rep, work, comp, perf = ({x["id"]: x for x in db[k]} for k in ("families", "repertoires", "works", "composers", "performers"))
    multi = lambda src, get: {**{c: get(d) or src for c, d in i18n.items()}, "fr": src}
    ref = lambda kind, i: f"{kind}/{i}.json"
    page = lambda kind, i: f"{site_url}/{kind}/{i}/"
    fam_name = lambda i: multi(fam[i]["name"], lambda d: d["families"].get(i))
    rep_text = lambda i, n: multi((rep[i]["name"], rep[i]["desc"])[n], lambda d: (d["repertoires"].get(i) or [None, None])[n])
    title = lambda w: multi(w["title"], lambda d: d["works"].get(w["id"]))
    year = lambda y, ca: {"year": y, "approximate": bool(ca)}

    def f_short(i):
        return {"id": i, "name": fam_name(i), "api": ref("families", i)}

    def r_short(i):
        return {"id": i, "name": rep_text(i, 0), "era": rep[i]["era"], "api": ref("repertoires", i)}

    def c_short(i):
        return {"id": i, "name": comp[i]["name"], "country": comp[i]["country"], "api": ref("composers", i)}

    def p_short(i):
        return {"id": i, "name": perf[i]["name"], "api": ref("performers", i)}

    def w_short(w, composer=True):
        return {"id": w["id"], "title": title(w), **({"composer": comp[w["composer"]]["name"]} if composer else {}), "catalogue": w["cat"] or None,
                **year(w["y"], w.get("ca")), "api": ref("works", w["id"])}

    def recording(r):
        return {"performers": [p_short(i) for i in r["p"]], "label": r["l"], "year": r["y"], "periodInstruments": bool(r.get("period")), "version": r.get("v")}

    def version(v):
        m = re.fullmatch(r"(.*) \((\d{4})\)", v[0])
        return {"name": m[1] if m else v[0], "year": int(m[2]) if m else None, "description": multi(v[1], lambda d: d["versions"].get(v[1]))}

    out, by_comp, by_perf = {}, {}, {}
    for w in db["works"]:
        by_comp.setdefault(w["composer"], []).append(w)
        for r in w["recs"]:
            for i in r["p"]:
                by_perf.setdefault(i, []).append((w, r))
        out[ref("works", w["id"])] = {
            "id": w["id"], "title": title(w), "url": page("work", w["id"]), "composer": c_short(w["composer"]), "catalogue": w["cat"] or None,
            **year(w["y"], w.get("ca")), "minutes": w["min"], "startHere": bool(w["start"]), "repertoire": r_short(w["sub"]), "family": f_short(rep[w["sub"]]["family"]),
            "recordings": [recording(r) for r in w["recs"]], "versions": [version(v) for v in w["versions"]]}
    for f in db["families"]:
        out[ref("families", f["id"])] = {"id": f["id"], "name": fam_name(f["id"]), "url": page("family", f["id"]),
                                         "repertoires": [{**r_short(i), "works": len(rep[i]["works"])} for i in f["subs"]]}
    for s in db["repertoires"]:
        out[ref("repertoires", s["id"])] = {"id": s["id"], "name": rep_text(s["id"], 0), "url": page("repertoire", s["id"]), "family": f_short(s["family"]), "era": s["era"],
                                            "description": rep_text(s["id"], 1), "works": [w_short(work[i]) for i in s["works"]]}
    for c in db["composers"]:
        out[ref("composers", c["id"])] = {
            "id": c["id"], "name": c["name"], "url": page("composer", c["id"]), "country": c["country"], "composition": COMPOSITION.get(c["comp"], "unknown"),
            "born": year(c["born"], c.get("bca")), "died": year(c["died"], c.get("dca")) if c.get("died") else None,
            "wikipedia": {k: f"https://{k}.wikipedia.org/wiki/" + quote(v.replace(" ", "_")) for k, v in c["wiki"].items()},
            "works": [w_short(w, False) for w in sorted(by_comp[c["id"]], key=lambda w: w["y"])]}
    for p in db["performers"]:
        out[ref("performers", p["id"])] = {"id": p["id"], "name": p["name"], "url": page("performer", p["id"]),
                                           "recordings": [{"work": w_short(w), **recording(r)} for w, r in by_perf[p["id"]]]}
    out["index.json"] = {
        "version": VERSION, "license": LICENSE, "site": site_url + "/",
        "stats": {"families": len(fam), "repertoires": len(rep), "works": len(work), "recordings": sum(len(w["recs"]) for w in db["works"]), "composers": len(comp), "performers": len(perf)},
        "families": [f_short(i) for i in fam], "repertoires": [{**r_short(i), "family": rep[i]["family"]} for i in rep],
        "works": [w_short(w) for w in db["works"]], "composers": [c_short(i) for i in comp], "performers": [p_short(i) for i in perf]}
    return out


def write(dest, db, i18n, site_url):
    files = build_api(db, i18n, site_url)
    for path, obj in files.items():
        (dest / path).parent.mkdir(parents=True, exist_ok=True)
        (dest / path).write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), "utf-8")
    return len(files)
