"""Wikipedia articles of the composers (en, es, fr), through Wikidata: writes data/classical/wikipedia.json, read by classical.py.
A person is kept only if their year of birth or death in Wikidata is that of the seeds (within 3 years, 30 for a “c” date);
the others are listed: to be settled by hand in MANUAL. Also shows the dates of the seeds that differ. Fast (about twenty requests).
Build the site first (data/classical/db.json)."""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

import build

DATA = Path(__file__).resolve().parent.parent / "data/classical"
OUT = DATA / "wikipedia.json"
LANGS = ("en", "es", "fr")
MANUAL = {}  # id on the site -> Wikidata item, when the name alone is not enough


def get(host, **q):
    url = f"https://{host}/w/api.php?" + urllib.parse.urlencode({"format": "json", "formatversion": 2, "maxlag": 5, **q})
    for k in range(6):
        time.sleep(1 + 4 * k)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": build.USER_AGENT}), timeout=40) as r:
                d = json.load(r)
            if "error" not in d:
                return d
        except OSError:
            pass
    raise SystemExit(f"network: {host}")


def packs(l, n=50):
    return [l[i:i + n] for i in range(0, len(l), n)]


def by_title(names):
    """Name -> Wikidata item of the English article with this title."""
    out = {}
    for p in packs(names):
        q = get("en.wikipedia.org", action="query", titles="|".join(p), redirects=1, prop="pageprops", ppprop="wikibase_item")["query"]
        to = {x["from"]: x["to"] for k in ("normalized", "redirects") for x in q.get(k, [])}
        item = {x["title"]: x.get("pageprops", {}).get("wikibase_item") for x in q["pages"]}
        for n in p:
            t = n
            for _ in range(3):
                t = to.get(t, t)
            out[n] = item.get(t)
    return out


def entities(ids):
    out = {}
    for p in packs(sorted(set(ids))):
        out |= get("www.wikidata.org", action="wbgetentities", ids="|".join(p), props="claims|sitelinks|labels", languages="en", sitefilter="|".join(c + "wiki" for c in LANGS))["entities"]
    return out


def years(e, prop):
    """Years of a date property, the preferred value alone if there is one."""
    l = [c for c in e.get("claims", {}).get(prop, []) if c["mainsnak"].get("datavalue") and c["rank"] != "deprecated"]
    l = [c for c in l if c["rank"] == "preferred"] or l
    return [int(c["mainsnak"]["datavalue"]["value"]["time"][:5]) for c in l]


def same(c, e):
    b, d = years(e, "P569"), years(e, "P570")
    ok = lambda y, l, about: y and any(abs(y - x) <= (30 if about else 3) for x in l)
    return ok(c["born"], b, c.get("bca")) or ok(c.get("died"), d, c.get("dca"))


def main():
    comp = json.loads((DATA / "db.json").read_text("utf-8"))["composers"]
    ids = by_title([c["name"] for c in comp])
    pick = {c["id"]: MANUAL.get(c["id"]) or ids[c["name"]] for c in comp}
    ent = entities([x for x in pick.values() if x])
    bad = [c for c in comp if not (pick[c["id"]] and (c["id"] in MANUAL or same(c, ent[pick[c["id"]]])))]
    for c in bad:  # namesake or another spelling: search by name, kept only if the dates match
        pick[c["id"]] = None
        found = [x["id"] for x in get("www.wikidata.org", action="wbsearchentities", search=c["name"], language="en", limit=10)["search"]]
        if found:
            more = entities(found)
            ent |= more
            pick[c["id"]] = next((x for x in found if same(c, more[x])), None)
        print("by search:", c["name"], c["born"], "->", pick[c["id"]], ent[pick[c["id"]]]["labels"].get("en", {}).get("value") if pick[c["id"]] else "NOT FOUND")
    out = {}
    for c in comp:
        if not pick[c["id"]]:
            continue
        e = ent[pick[c["id"]]]
        out[c["id"]] = {"item": pick[c["id"]], **{l: e["sitelinks"][l + "wiki"]["title"] for l in LANGS if l + "wiki" in e.get("sitelinks", {})}}
        for k, prop in (("born", "P569"), ("died", "P570")):
            y = years(e, prop)
            if y and c.get(k) and c[k] not in y or y and not c.get(k):
                print("date:", c["name"], k, c.get(k), "approximate" if c.get("bca" if k == "born" else "dca") else "", "| Wikidata", y)
        if len(out[c["id"]]) < 4:
            print("languages:", c["name"], [l for l in LANGS if l not in out[c["id"]]], "missing")
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=0, sort_keys=True) + "\n", "utf-8")
    print(f"{len(out)}/{len(comp)} -> data/classical/{OUT.name}")


if __name__ == "__main__":
    main()
