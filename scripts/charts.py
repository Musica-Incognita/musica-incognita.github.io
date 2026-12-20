#!/usr/bin/env python3
"""Downloads and reads the album rankings (they are matched with the artists' pages in build.py).

Sources: the lists of data/chart-lists.json (name, address, expected size, weight): Rolling Stone, Pitchfork, NME,
Paste, Apple Music, Metal Hammer, the Wikipedia list of best-selling albums, genre and national lists.

Result: data/cache/charts.json, all the entries {list, pos, artist, album, y}, read by build.py. Stops without writing
anything if a list is incomplete (--force to write anyway). Raw pages cached in data/cache/raw/charts/."""
import html, json, re, sys, time, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import build  # noqa: E402

ROOT = build.ROOT
RAW = ROOT / "data" / "cache" / "raw" / "charts"
RAW.mkdir(parents=True, exist_ok=True)
UA = build.USER_AGENT


# number of entries expected per list: “size” in data/chart-lists.json (published size)
EXPECTED = {k: c["size"] for k, c in build.CHARTS.items()}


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
        print("  failed", url, e)
        return ""
    p.write_text(s, encoding="utf-8")
    return s


def rs_gallery(path, tag, size):
    """Rolling Stone list published as a gallery (pmcGalleryExports), in several pages. -> {rank: (artist, album, year)}"""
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
            t = html.unescape(re.sub(r"<[^>]+>", "", it.get("title", ""))).replace("\ufeff", "")
            extra = html.unescape(it.get("additionalDescription") or "").strip()
            if extra and extra != "None" and not re.search(r"[‘’'“”\"]", t):  # title = artist, album elsewhere (country)
                t = f"{t}, ‘{extra.strip(chr(39) + '‘’“”')}’"
            mm = re.match(r"^(.*?),\s*[‘'“\"]\s*(.*?)\s*[’'”\"]\s*(?:\((\d{4})\))?\s*$", t)
            mm = mm or re.match(r"^(.*?),\s*[‘'’]\s*(.*?)[’'‘\s]*\(\s*(\d{4})\)\s*$", t)  # quotation marks closed badly
            mm = mm or re.match(r"^(.*?),\s*’\s*(.*?)\s*’()\s*$", t)  # “Adele, ’21’”: opening quotation mark the wrong way round
            y = re.search(r"(19|20)\d\d", (it.get("subtitle") or "") + " " + ((mm.group(3) or "") if mm else ""))  # “Label, 2004” or “(2004)”
            if mm and it.get("positionDisplay"):
                entries[int(it["positionDisplay"])] = (mm.group(1), mm.group(2), int(y.group(0)) if y else None)

    parse(first)
    for slug in pages:
        if len(entries) >= size:
            break
        parse(fetch(base + slug + "/", f"{tag}-{slug}.html"))
    print(f"  {tag}: {len(entries)} albums read")
    return entries


def rs500():
    return rs_gallery("best-albums-of-all-time-1062063", "rs500", 500)


P4K_RE = r"\\n(\d{1,3})\.\\n([^\\:]{1,80}?): ([^\\]{1,150}?) \((\d{4})\)\\n"


def pitchfork2000s():
    s = fetch("https://pitchfork.com/features/lists-and-guides/7710-the-top-200-albums-of-the-2000s-20-1/", "p4k-00s.html")
    out = {int(p): (html.unescape(a).strip(), html.unescape(b).strip(), int(y)) for p, a, b, y in re.findall(P4K_RE, s)}
    print(f"  Pitchfork 2000s: {len(out)} albums read")
    return out


def paste300():
    s = fetch("https://www.pastemagazine.com/music/greatest-albums/the-300-greatest-albums-of-all-time-2", "paste300.html")
    out = {}
    for p, a, b, y in re.findall(r"<h2>\s*(\d{1,3})\.\s*(.*?):\s*<em>(.*?)</em>\s*(?:\((\d{4})\))?", s):
        out[int(p)] = (html.unescape(re.sub(r"<[^>]+>", "", a)).strip(), html.unescape(re.sub(r"<[^>]+>", "", b)).strip(),
                       int(y) if y else None)
    print(f"  Paste 300: {len(out)} albums read")
    return out


def nme500():
    pages = ["500-401-1426363", "400-301-1426436", "300-201-1426482", "200-101-1426258", "100-1-1426116"]
    out = {}
    yr = r"(?:\s*\n?\s*\((\d{4})\))?"
    for pg in pages:
        s = fetch(f"https://www.nme.com/photos/the-500-greatest-albums-of-all-time-{pg}", f"nme-{pg}.html")
        t = html.unescape(re.sub(r"<[^>]+>", "\n", s))
        pats = [r"\n\s*(\d{1,3})\.\s*([^\n]{1,80}?),\s*[‘']([^\n]{1,150}?)[’']\s*\n" + yr,
                # “N. \n Artist, ‘Album’” or “Artist – ‘Album’” (full stop required: numbers without one are those of the thumbnails)
                r"\n(\d{1,3})\.\s*\n\s*([^\n]{1,80}?)\s*(?:,|–)\s*[‘']([^\n]{1,150}?)[’']\s*\n" + yr,
                # “N. \n Artist, Album \n (year)”
                r"\n\s*(\d{1,3})\.\s*\n\s*([^\n]{1,80}?),\s*([^\n]{1,150}?)\s*\n\s*\((\d{4})\)"]
        for pat in pats:
            for p, a, b, y in re.findall(pat, t):
                out.setdefault(int(p), (a.strip(), b.strip().strip("‘’'"), int(y) if y else None))
    print(f"  NME 500: {len(out)} albums read")
    return out


def apple100():
    s = fetch("https://100best.music.apple.com/", "apple100.html")
    out = {}
    for item in re.findall(r'data-testid="album-link-(\d+)".*?album-title">(.*?)</p>.*?album-artist">(.*?)</p>', s, re.S):
        out[int(item[0])] = (html.unescape(item[2]).strip(), html.unescape(item[1]).strip(), None)
    print(f"  Apple Music 100: {len(out)} albums read")
    return out


def pitchfork():
    """Pitchfork lists by decade -> {(decade, rank): (artist, album, year)}"""
    out = {}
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
            found = re.findall(P4K_RE, s)
            if not found:  # old HTML template
                txt = re.sub(r"<[^>]+>", "\n", s)
                found = re.findall(r"\n\s*(\d{1,3})\.\s*\n+\s*([^\n:]{1,80}?)\s*\n+\s*([^\n]{1,150}?)\s*\n+\s*\[?[^\n]*?((?:19|20)\d\d)", txt)
            for pos, art, alb, y in found:
                out[(dec, int(pos))] = (html.unescape(art).strip(), html.unescape(alb).strip(), int(y))
            if not found:
                break
    print(f"  Pitchfork 200/decade: {len(out)} albums read")
    return out


# --- Wikipedia: List of best-selling albums (wikitext tables, one table per level of sales)
def _wp_clean(x):
    x=re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>","",x,flags=re.S)
    x=re.sub(r"\s*<br\s*/?>\s*"," ",x)
    x=re.sub(r"\{\{sortname\|([^|}]*)\|([^|}]*)[^}]*\}\}",r"\1 \2",x)
    x=re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]",r"\1",x)
    x=re.sub(r"\{\{[^}]*\}\}","",x)
    return re.sub(r"''+","",x).replace("&nbsp;"," ").strip()
def _wp_parse(w):
    w=w[:w.find("Timeline of the best-selling")]
    rows,prev=[],None
    for b in re.split(r"\n\s*\|-[^\n]*",w):
        cells=[c.strip() for c in re.findall(r"(?m)^\s*\|(?!\})(?!-)\s?(.*)$",b)]
        for i,c in enumerate(cells):
            if c.startswith("''") and i+1<len(cells) and re.match(r"\d{4}",_wp_clean(cells[i+1])):
                c0=cells[i-1] if i>0 else None
                if c0 and re.match(r"\s*(rowspan|style|scope|align)[^|\[{]*\|",c0): c0=c0.split('|',1)[1]
                art=_wp_clean(c0) if c0 and not re.match(r"[\d.]",c0) else prev
                prev=art
                rows.append((art,_wp_clean(c),int(_wp_clean(cells[i+1])[:4])))
                break
    return rows


def wp_bestselling():
    import urllib.parse
    url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(
        {"action": "parse", "page": "List of best-selling albums", "prop": "wikitext", "format": "json", "formatversion": "2"})
    raw = fetch(url, "wp-bestselling.json")
    w = json.loads(raw)["parse"]["wikitext"] if raw.startswith("{\"") else raw
    rows = _wp_parse(w)
    print(f"  best-sellers: {len(rows)} albums read")
    return {i + 1: (a.replace(" / Various artists", ""), t, y) for i, (a, t, y) in enumerate(rows)}


def wp_wikitext(lang, page, name):
    """Source text of a Wikipedia page (API, cached)."""
    import urllib.parse
    url = f"https://{lang}.wikipedia.org/w/api.php?" + urllib.parse.urlencode(
        {"action": "parse", "page": page, "prop": "wikitext", "format": "json", "formatversion": "2", "redirects": "1"})
    raw = fetch(url, name)
    return json.loads(raw)["parse"]["wikitext"] if raw.startswith("{\"") else ""


WP_ATTR = re.compile(r'^\s*(?:[a-z-]+\s*=\s*(?:"[^"]*"|[^\s|]+)\s*)+\|(?!\|)')


def wp_table(lang, page, tag, cols, section=None, fix=None):
    """Ranking presented as a Wikipedia table, one row per album. cols names the columns in order
    (“pos”, “album”, “artist”, “year”, None for an ignored column); section: title of the section
    that contains the table; otherwise the first “wikitable” of the page. The cells spanning several rows
    (rowspan: one artist for two consecutive albums) are carried over to the next rows. fix(artist, album)
    corrects a credit specific to the page (“Chrisye dkk.”)."""
    w = wp_wikitext(lang, page, f"wp-{tag}.json")
    if section:
        w = w[w.find(f"== {section} =="):]
    k = w.find("wikitable")
    w = w[w.rfind("{|", 0, k) if k >= 0 else w.find("{|"):]
    w = w[:w.find("\n|}")]
    out, carry = {}, {}  # carry: column -> [text, rows left]
    for row in re.split(r"\n\|-[^\n]*", w)[1:]:
        if row.lstrip().startswith("!") or not row.strip():
            continue  # header row
        raw = re.split(r"\n\||\|\|", row.strip().removeprefix("|"))
        cells, col = [], 0
        for c in raw:
            while col in carry:
                cells.append(carry[col][0]); carry[col][1] -= 1
                if not carry[col][1]:
                    del carry[col]
                col += 1
            m = re.search(r'rowspan\s*=\s*"?(\d+)', WP_ATTR.match(c).group() if WP_ATTR.match(c) else "")
            c = _wp_clean(WP_ATTR.sub("", c))
            if m and int(m.group(1)) > 1:
                carry[col] = [c, int(m.group(1)) - 1]
            cells.append(c); col += 1
        while col in carry:  # columns carried over at the end of the row
            cells.append(carry[col][0]); carry[col][1] -= 1
            if not carry[col][1]:
                del carry[col]
            col += 1
        v = dict(zip(cols, cells))
        pos, year = re.match(r"\d+", v.get("pos", "")), re.search(r"\d{4}", v.get("year", ""))
        if pos and v.get("album") and v.get("artist"):
            art, alb = fix(v["artist"], v["album"]) if fix else (v["artist"], v["album"])
            out.setdefault(int(pos.group()), (art, alb, int(year.group()) if year else None))
    print(f"  {tag}: {len(out)} albums read")
    return out


def p4k_list(slug, tag):
    """Pitchfork list on a single page (“N.\nArtist: Album (year)”)."""
    s = fetch("https://pitchfork.com/features/lists-and-guides/" + slug + "/", f"{tag}-1.html")
    out = {int(p): (html.unescape(a).strip(), html.unescape(b).strip(), int(y)) for p, a, b, y in re.findall(P4K_RE, s)}
    print(f"  {tag}: {len(out)} albums read")
    return out


def thump99():
    """Thump (Vice), The 99 Greatest Dance Albums of All Time: “99. Artist: Album [Label] 2013”."""
    s = fetch("https://www.vice.com/en/article/the-99-greatest-dance-albums-of-all-time", "thump99.html")
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s)))
    out = {}
    for p, a, b, lab, y in re.findall(r"(?<![\d,])(\d{1,2})\.\s+([^:\[\]]{1,60}?)\s*:\s*([^\[\]]{1,120}?)\s*\[([^\]]*?)\]\s*(\d{4})?", t):
        y = y or next(iter(re.findall(r"\d{4}", lab)), None)  # “[Elektra 1990]”
        out.setdefault(int(p), (a.strip(), b.strip(), int(y) if y else None))
    print(f"  thump99: {len(out)} albums read")
    return out


def mojo_reggae():
    """MOJO, The 50 Greatest Reggae Albums: subheadings “50. Artist - Album”, year in the next paragraph."""
    s = fetch("https://www.mojo4music.com/articles/the-mojo-list/the-50-greatest-reggae-albums", "mojo-reggae.html")
    t = re.sub(r"\s*\n\s*", "\n", html.unescape(re.sub(r"<[^>]+>", "\n", s)))
    out = {int(p): (a.strip(), b.strip(), int(y))
           for p, a, b, y in re.findall(r"\n(\d{1,2})\.\s+([^\n]+?) - ([^\n]+)\n(?:[^\n]*\n){0,2}?\((\d{4})\)", t)}
    print(f"  mojo-reggae: {len(out)} albums read")
    return out


LOUDER_H = re.compile(r"^(\d{1,3})[.)]\s*(.+?)\s+[-–—]\s+(.+?)(?:\s*\((\d{4})\))?\s*$")


def louder(slug, tag, pages):
    """Louder / Metal Hammer list: subheadings “50. Artist - Album (2017)” spread over several pages."""
    out = {}
    for p in range(1, pages + 1):
        s = fetch(f"https://www.loudersound.com/features/{slug}" + ("" if p == 1 else f"/{p}"), f"{tag}-{p}.html")
        for h in re.findall(r"<h[23][^>]*>(.*?)</h[23]>", s, re.S):
            m = LOUDER_H.match(html.unescape(re.sub("<[^>]+>", "", h)).replace("\xa0", " ").strip())
            if m:
                out.setdefault(int(m.group(1)), (m.group(2), m.group(3), int(m.group(4)) if m.group(4) else None))
    print(f"  {tag}: {len(out)} albums read")
    return out


def main():
    entries = []
    lists = [("rs-500", rs500()),
             ("rs-2000s", rs_gallery("100-best-albums-of-the-2000s-153375", "rs2000s", 100)),
             ("rs-21st-century", rs_gallery("best-albums-21st-century-1235177256", "rs21", 250)),
             ("pitchfork-2000s", pitchfork2000s()), ("paste-300", paste300()), ("nme-500", nme500()), ("apple-100", apple100())]
    lists += [("rs-metal", rs_gallery("the-100-greatest-metal-albums-of-all-time-113614", "rsmetal", 100)),
              ("rs-hip-hop", rs_gallery("best-hip-hop-albums-1323916", "rshiphop", 200)),
              ("metal-hammer-21st-century", louder("the-100-greatest-metal-albums-of-the-21st-century", "louder21m", 12))]
    lists.append(("best-sellers", wp_bestselling()))
    # national lists (weight 0.5: “weight” in data/chart-lists.json): Wikipedia pages when the original medium no longer has the list online
    lists += [("rs-italia", wp_table("it", "I 100 migliori album italiani secondo Rolling Stone", "rs-italia",
                                     ("pos", "album", "artist", "year"), section="Classifica")),
              ("rs-indonesia", wp_table("id", "150 Album Indonesia Terbaik", "rsid150", ("pos", "year", "album", "artist"),
                                        fix=lambda a, b: (re.sub(r"\s+dkk\.?$", "", a), b))),  # “dkk.”: et al.
              ("rs-brasil", wp_table("pt", "Lista dos 100 maiores discos da música brasileira pela Rolling Stone Brasil", "rsbr100",
                                     ("pos", "album", "year", "artist")))]
    # genre lists (weight 0.5)
    lists += [("rs-latin-rock", rs_gallery("best-latin-american-rock-albums-1234818717", "rslatin50", 50)),
              ("rs-country", rs_gallery("best-country-albums-1234581876", "rscountry", 100)),
              ("jazzwise-100", wp_table("de", "The 100 Jazz Albums That Shook the World", "jazzwise100",  # jazzwise.com : 403
                                        ("pos", "artist", "album", None, "year"))),
              ("mojo-reggae", mojo_reggae()),
              ("pitchfork-idm", p4k_list("10011-the-50-best-idm-albums-of-all-time", "p4k-idm")),
              ("pitchfork-ambient", p4k_list("9948-the-50-best-ambient-albums-of-all-time", "p4k-ambient")),
              ("thump-99", thump99())]
    p4k = pitchfork()
    for dec in ("60s", "70s", "80s", "90s", "10s"):
        lists.append((f"pitchfork-{'20' if dec == '10s' else '19'}{dec}", {p: v for (d, p), v in p4k.items() if d == dec}))
    # obvious mistakes in the sources (checked on the page: image and text contradict each other)
    CORRECTIONS = {("nme-500", 77): ("The White Stripes", "White Blood Cells", 2001),  # NME shows “De Stijl”, already ranked 395th
                   # badly formed entries on the page (swapped titles, punctuation in the name, colon after the rank)
                   ("rs-latin-rock", 1): ("Café Tacvba", "Ré", 1994), ("rs-latin-rock", 20): ("Moris", "Treinta minutos de vida", 1970),
                   ("pitchfork-idm", 45): ("M:I:5", "Maßstab 1:5", 1997), ("thump-99", 55): ("Björk", "Debut", 1993),
                   ("thump-99", 84): ("Classixx", "Hanging Gardens", 2013), ("thump-99", 14): ("Justice", "†", 2007),
                   ("mojo-reggae", 33): ("Augustus Pablo", "East of the River Nile", 1977)}
    for lid, lst in lists:
        for (l2, p2), v in CORRECTIONS.items():
            if l2 == lid:
                lst[p2] = v
        for pos, (art, alb, y) in sorted(lst.items()):
            entries.append({"list": lid, "pos": pos, "artist": art, "album": alb, "y": y})
    # a list that can no longer be downloaded, or whose page has changed, must not silently disappear from the ranking
    count = {lid: len(lst) for lid, lst in lists}
    short = [f"{lid}: {count.get(lid, 0)} entries out of {n}" for lid, n in EXPECTED.items() if count.get(lid, 0) < 0.9 * n]
    if short and "--force" not in sys.argv:
        sys.exit("Incomplete lists (less than 90% of the expected entries), nothing is written:\n  " + "\n  ".join(short)
                 + "\nCheck the source page (data/cache/raw/charts/), or run again with --force to write anyway.")
    # all the ranking entries; build.py matches them with the artists' pages (aggregate_charts)
    (ROOT / "data" / "cache" / "charts.json").write_text(json.dumps(entries, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"  {len(entries)} ranking entries, {len(lists)} lists -> data/cache/charts.json")


if __name__ == "__main__":
    main()
