#!/usr/bin/env python3
"""Récupère des classements « canoniques » d'albums et les associe aux albums de la base.

Sources :
  - Rolling Stone, The 500 Greatest Albums of All Time (édition 2020, mise à jour 2023)
  - Pitchfork, The 200 Best Albums of the 1960s / 1970s / 1980s / 1990s / 2000s / 2010s (si accessibles)

Résultat : data/cache/canon.json  { "artiste|album" (normalisés) : ["RS500 #12", ...] }
Les pages brutes sont mises en cache dans data/cache/raw/canon/.
"""
import html, json, re, sys, time, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import build  # noqa: E402

ROOT = build.ROOT
RAW = ROOT / "data" / "cache" / "raw" / "canon"
RAW.mkdir(parents=True, exist_ok=True)
UA = "Mozilla/5.0 (X11; Linux x86_64) MusicaIncognita/0.1"
norm = build.norm


def fetch(url, name):
    p = RAW / name
    if p.exists():
        return p.read_text(encoding="utf-8")
    time.sleep(1.5)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            s = r.read().decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        print("  échec", url, e)
        return ""
    p.write_text(s, encoding="utf-8")
    return s


def rs_gallery(path, tag, size):
    """Liste Rolling Stone publiée en galerie (pmcGalleryExports), paginée."""
    base = "https://www.rollingstone.com/music/music-lists/" + path + "/"
    first = fetch(base, f"{tag}-0.html")
    pages = sorted(set(re.findall(re.escape(path) + r"/([a-z0-9%-]+-\d{5,10})", first)))
    entries = {}

    def parse(s):
        m = re.search(r"var pmcGalleryExports = (\{.*?\});\s*\n", s, re.S)
        if not m:
            return
        try:
            g = json.loads(m.group(1))
        except json.JSONDecodeError:
            return
        for it in g.get("gallery", []):
            t = html.unescape(it.get("title", "")).replace("\ufeff", "")
            mm = re.match(r"^(.*?),\s*[‘']\s*(.*?)\s*[’']\s*$", t)
            if mm and it.get("positionDisplay"):
                entries[int(it["positionDisplay"])] = (mm.group(1), mm.group(2))

    parse(first)
    for slug in pages:
        if len(entries) >= size:
            break
        parse(fetch(base + slug + "/", f"{tag}-{slug}.html"))
    print(f"  {tag} : {len(entries)} albums récupérés")
    return entries


def rs500():
    return rs_gallery("best-albums-of-all-time-1062063", "rs500", 500)


def pitchfork2000s():
    s = fetch("https://pitchfork.com/features/lists-and-guides/7710-the-top-200-albums-of-the-2000s-20-1/", "p4k-00s.html")
    found = re.findall(r"\\n(\d{1,3})\.\\n([^\\:]{1,80}?): ([^\\]{1,150}?) \(\d{4}\)\\n", s)
    out = {int(p): (html.unescape(a).strip(), html.unescape(b).strip()) for p, a, b in found}
    print(f"  Pitchfork 2000s : {len(out)} albums récupérés")
    return out


def paste300():
    s = fetch("https://www.pastemagazine.com/music/greatest-albums/the-300-greatest-albums-of-all-time-2", "paste300.html")
    out = {}
    for p, a, b in re.findall(r"<h2>\s*(\d{1,3})\.\s*(.*?):\s*<em>(.*?)</em>", s):
        out[int(p)] = (html.unescape(re.sub(r"<[^>]+>", "", a)).strip(), html.unescape(re.sub(r"<[^>]+>", "", b)).strip())
    print(f"  Paste 300 : {len(out)} albums récupérés")
    return out


def nme500():
    pages = ["500-401-1426363", "400-301-1426436", "300-201-1426482", "200-101-1426258", "100-1-1426116"]
    out = {}
    for pg in pages:
        s = fetch(f"https://www.nme.com/photos/the-500-greatest-albums-of-all-time-{pg}", f"nme-{pg}.html")
        t = re.sub(r"<[^>]+>", "\n", s)
        for p, a, b in re.findall(r"\n\s*(\d{1,3})\.\s*([^\n]{1,80}?),\s*[‘']([^\n]{1,150}?)[’']\s*\n", html.unescape(t)):
            out.setdefault(int(p), (a.strip(), b.strip()))
        # « N. \n Artiste, ‘Album’ » ou « Artiste – ‘Album’ » (le point après le rang est exigé : les numéros sans point sont ceux des vignettes)
        for p, a, b in re.findall(r"\n(\d{1,3})\.\s*\n\s*([^\n]{1,80}?)\s*(?:,|–)\s*[‘']([^\n]{1,150}?)[’']\s*\n", html.unescape(t)):
            out.setdefault(int(p), (a.strip(), b.strip()))
        # variante de mise en page : « N. \n Artiste, Album \n (année) »
        for p, a, b in re.findall(r"\n\s*(\d{1,3})\.\s*\n\s*([^\n]{1,80}?),\s*([^\n]{1,150}?)\s*\n\s*\(\d{4}\)", html.unescape(t)):
            out.setdefault(int(p), (a.strip(), b.strip().strip("‘’'")))
    print(f"  NME 500 : {len(out)} albums récupérés")
    return out


def apple100():
    s = fetch("https://100best.music.apple.com/", "apple100.html")
    out = {}
    for item in re.findall(r'data-testid="album-link-(\d+)".*?album-title">(.*?)</p>.*?album-artist">(.*?)</p>', s, re.S):
        out[int(item[0])] = (html.unescape(item[2]).strip(), html.unescape(item[1]).strip())
    print(f"  Apple Music 100 : {len(out)} albums récupérés")
    return out


def pitchfork():
    out = []
    urls = {
        "60s": "https://pitchfork.com/features/lists-and-guides/the-200-best-albums-of-the-1960s/",
        "70s": "https://pitchfork.com/features/lists-and-guides/5932-top-100-albums-of-the-1970s/",
        "80s": "https://pitchfork.com/features/lists-and-guides/the-200-best-albums-of-the-1980s/",
        "90s": "https://pitchfork.com/features/lists-and-guides/5923-top-100-albums-of-the-1990s/",
        "10s": "https://pitchfork.com/features/lists-and-guides/the-200-best-albums-of-the-2010s/",
    }
    for dec, url in urls.items():
        pagesrc = ""
        for page in range(1, 11):
            s = fetch(url + (f"?page={page}" if page > 1 else ""), f"p4k-{dec}-{page}.html")
            if not s or s in pagesrc:
                break
            pagesrc += s
            found = re.findall(r"\\n(\d{1,3})\.\\n([^\\:]{1,80}?): ([^\\]{1,150}?) \(\d{4}\)\\n", s)
            if not found:  # ancien gabarit HTML
                txt = re.sub(r"<[^>]+>", "\n", s)
                found = re.findall(r"\n\s*(\d{1,3})\.\s*\n+\s*([^\n:]{1,80}?)\s*\n+\s*([^\n]{1,150}?)\s*\n+\s*\[?[^\n]*\d{4}", txt)
            for pos, art, alb in found:
                out.append((dec, int(pos), html.unescape(art).strip(), html.unescape(alb).strip()))
            if not found:
                break
    uniq = {(d, p): (a, b) for d, p, a, b in out}
    print(f"  Pitchfork 200/décennie : {len(uniq)} albums récupérés")
    return uniq


def main():
    _, _, artists, _ = build.parse_seeds(lambda *_: None)
    index = {}
    for a in artists.values():
        for x in a["albums"]:
            index.setdefault(norm(a["name"]), {})[norm(x["t"])] = norm(a["name"]) + "|" + norm(x["t"])
    alias = {norm(a["name"]).removeprefix("the"): norm(a["name"]) for a in artists.values()}

    ALIASES = {"Missy “Misdemeanor” Elliott": "Missy Elliott", "Joy Divison": "Joy Division", "GZA / Genius": "GZA",
               "Madvillain": "MF DOOM", "Elvis Costello & the Attractions": "Elvis Costello", "Elvis Costello and the Attractions": "Elvis Costello",
               "Jimi Hendrix": "The Jimi Hendrix Experience", "Nilsson": "Harry Nilsson", "Shirley and Dolly Collins": "Shirley Collins",
               "Too $hort": "Too Short", "Diana Ross and the Supremes": "The Supremes", "Derek and the Dominos": "Eric Clapton",
               "Kool G Rap / DJ Polo": "Kool G Rap", "Lee Hazlewood / Nancy Sinatra": "Nancy Sinatra", "Palace Music": "Will Oldham",
               "Bruce Springsteen and the E Street Band": "Bruce Springsteen", "Tom Petty": "Tom Petty and the Heartbreakers",
               "Bob Marley": "Bob Marley & the Wailers", "The Wailers": "Bob Marley & the Wailers", "Prince and the Revolution": "Prince",
               "Sly and the Family Stone": "Sly & the Family Stone", "Simon and Garfunkel": "Simon & Garfunkel",
               "Neil Young & Crazy Horse": "Neil Young", "Neil Young and Crazy Horse": "Neil Young"}

    def find(art, alb):
        art = ALIASES.get(art, art)
        na = norm(art)
        for cand in (na, na.removeprefix("the"), alias.get(na.removeprefix("the"), "")):
            if cand in index:
                albs = index[cand]
                nb = norm(alb)
                if nb in albs:
                    return albs[nb]
                for k, v in albs.items():
                    # inclusion d'un titre dans l'autre, sauf album éponyme (« Led Zeppelin » ≠ « Led Zeppelin IV »)
                    if build.title_contains(nb, k) and not {nb, k} & {na, "the" + na.removeprefix("the"), cand}:
                        return v
        # artistes composés (« Simon & Garfunkel », « Eric B. & Rakim ») ou crédits avec « and »
        for k, albs in index.items():
            if len(k) > 5 and (k in na or na in k):
                nb = norm(alb)
                if nb in albs:
                    return albs[nb]
        return None

    canon, unmatched, entries = {}, [], []
    for pos, (art, alb) in sorted(rs500().items()):
        key = find(art, alb)
        entries.append({"list": "RS500", "pos": pos, "artist": art, "album": alb, "key": key, "an": norm(ALIASES.get(art, art)).removeprefix("the")})
        if key:
            canon.setdefault(key, []).append(f"RS500 #{pos}")
        else:
            unmatched.append(f"RS500 #{pos}\t{art}\t{alb}")
    extra = [("RS 2000s", rs_gallery("100-best-albums-of-the-2000s-153375", "rs2000s", 100)),
             ("RS 21e", rs_gallery("best-albums-21st-century-1235177256", "rs21", 250)),
             ("Pitchfork 00s", pitchfork2000s()), ("Paste 300", paste300()), ("NME 500", nme500()), ("Apple 100", apple100())]
    for lid, lst in extra:
        for pos, (art, alb) in sorted(lst.items()):
            key = find(art, alb)
            entries.append({"list": lid, "pos": pos, "artist": art, "album": alb, "key": key,
                            "an": norm(ALIASES.get(art, art)).removeprefix("the")})
            if key:
                canon.setdefault(key, []).append(f"{lid} #{pos}")
            else:
                unmatched.append(f"{lid} #{pos}\t{art}\t{alb}")
    for (dec, pos), (art, alb) in sorted(pitchfork().items()):
        key = find(art, alb)
        entries.append({"list": f"Pitchfork {dec}", "pos": pos, "artist": art, "album": alb, "key": key, "an": norm(ALIASES.get(art, art)).removeprefix("the")})
        if key:
            canon.setdefault(key, []).append(f"Pitchfork {dec} #{pos}")
        else:
            unmatched.append(f"P4K {dec} #{pos}\t{art}\t{alb}")
    (ROOT / "data" / "cache" / "canon.json").write_text(json.dumps(canon, ensure_ascii=False, indent=0))
    # toutes les entrées de classement, y compris les albums absents de la base (page d'agrégation)
    (ROOT / "data" / "cache" / "charts.json").write_text(json.dumps(entries, ensure_ascii=False, indent=0))
    (ROOT / "data" / "canon-unmatched.tsv").write_text("\n".join(unmatched) + "\n")
    print(f"  {len(canon)} albums de la base figurent dans un classement ; {len(unmatched)} entrées de classement absentes de la base")


if __name__ == "__main__":
    main()
