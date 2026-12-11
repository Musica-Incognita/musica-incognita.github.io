#!/usr/bin/env python3
"""Télécharge les classements d'albums et les associe aux albums de la base.

Sources : les listes de CHART_LISTS (scripts/build.py) : Rolling Stone, Pitchfork, NME, Paste, Apple Music,
Metal Hammer, la liste Wikipédia des meilleures ventes et des listes nationales (Rolling Stone Italia…) ; adresses dans CHART_URL, tailles attendues dans EXPECTED.

Résultats : data/cache/charts.json (toutes les entrées, lu par build.py) et data/cache/canon.json
{ "artiste|album" (normalisés) : ["RS500 #12", ...] } (lu par enrich.py pour choisir les artistes à vérifier) ;
rapport data/reports/canon-unmatched.tsv. Arrêt sans rien écrire si une liste est incomplète (--force pour passer outre).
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


# nombre d'entrées attendu par liste (taille publiée ; Ventes : longueur de la liste Wikipédia en 2026)
EXPECTED = {"RS500": 500, "NME 500": 500, "Paste 300": 300, "Apple 100": 100, "RS 21e": 250, "RS 2000s": 100,
            "Pitchfork 60s": 200, "Pitchfork 70s": 100, "Pitchfork 80s": 200, "Pitchfork 90s": 100, "Pitchfork 00s": 200,
            "Pitchfork 10s": 200, "RS Metal": 100, "RS Hip-hop": 200, "Hammer 21e": 100, "Hammer 10s": 50, "Ventes": 79,
            "RS Italia": 100, "RS Indonesia": 150,
            "RS Brasil": 100, "RS Latin 50": 50, "Jazzwise 100": 100, "MOJO Reggae": 50, "Pitchfork IDM": 50,
            "Pitchfork Ambient": 50, "Thump 99": 99, "RS Country": 100}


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
    """Liste Rolling Stone publiée en galerie (pmcGalleryExports), paginée. -> {rang: (artiste, album, année)}"""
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
            if extra and extra != "None" and not re.search(r"[‘’'“”\"]", t):  # titre = artiste, album à part (country)
                t = f"{t}, ‘{extra.strip(chr(39) + '‘’“”')}’"
            mm = re.match(r"^(.*?),\s*[‘'“\"]\s*(.*?)\s*[’'”\"]\s*(?:\((\d{4})\))?\s*$", t)
            mm = mm or re.match(r"^(.*?),\s*[‘'’]\s*(.*?)[’'‘\s]*\(\s*(\d{4})\)\s*$", t)  # guillemets mal fermés
            mm = mm or re.match(r"^(.*?),\s*’\s*(.*?)\s*’()\s*$", t)  # « Adele, ’21’ » : guillemet d'ouverture à l'envers
            y = re.search(r"(19|20)\d\d", (it.get("subtitle") or "") + " " + ((mm.group(3) or "") if mm else ""))  # « Label, 2004 » ou « (2004) »
            if mm and it.get("positionDisplay"):
                entries[int(it["positionDisplay"])] = (mm.group(1), mm.group(2), int(y.group(0)) if y else None)

    parse(first)
    for slug in pages:
        if len(entries) >= size:
            break
        parse(fetch(base + slug + "/", f"{tag}-{slug}.html"))
    print(f"  {tag} : {len(entries)} albums récupérés")
    return entries


def rs500():
    return rs_gallery("best-albums-of-all-time-1062063", "rs500", 500)


P4K_RE = r"\\n(\d{1,3})\.\\n([^\\:]{1,80}?): ([^\\]{1,150}?) \((\d{4})\)\\n"


def pitchfork2000s():
    s = fetch("https://pitchfork.com/features/lists-and-guides/7710-the-top-200-albums-of-the-2000s-20-1/", "p4k-00s.html")
    out = {int(p): (html.unescape(a).strip(), html.unescape(b).strip(), int(y)) for p, a, b, y in re.findall(P4K_RE, s)}
    print(f"  Pitchfork 2000s : {len(out)} albums récupérés")
    return out


def paste300():
    s = fetch("https://www.pastemagazine.com/music/greatest-albums/the-300-greatest-albums-of-all-time-2", "paste300.html")
    out = {}
    for p, a, b, y in re.findall(r"<h2>\s*(\d{1,3})\.\s*(.*?):\s*<em>(.*?)</em>\s*(?:\((\d{4})\))?", s):
        out[int(p)] = (html.unescape(re.sub(r"<[^>]+>", "", a)).strip(), html.unescape(re.sub(r"<[^>]+>", "", b)).strip(),
                       int(y) if y else None)
    print(f"  Paste 300 : {len(out)} albums récupérés")
    return out


def nme500():
    pages = ["500-401-1426363", "400-301-1426436", "300-201-1426482", "200-101-1426258", "100-1-1426116"]
    out = {}
    yr = r"(?:\s*\n?\s*\((\d{4})\))?"
    for pg in pages:
        s = fetch(f"https://www.nme.com/photos/the-500-greatest-albums-of-all-time-{pg}", f"nme-{pg}.html")
        t = html.unescape(re.sub(r"<[^>]+>", "\n", s))
        pats = [r"\n\s*(\d{1,3})\.\s*([^\n]{1,80}?),\s*[‘']([^\n]{1,150}?)[’']\s*\n" + yr,
                # « N. \n Artiste, ‘Album’ » ou « Artiste – ‘Album’ » (point exigé : les numéros sans point sont ceux des vignettes)
                r"\n(\d{1,3})\.\s*\n\s*([^\n]{1,80}?)\s*(?:,|–)\s*[‘']([^\n]{1,150}?)[’']\s*\n" + yr,
                # « N. \n Artiste, Album \n (année) »
                r"\n\s*(\d{1,3})\.\s*\n\s*([^\n]{1,80}?),\s*([^\n]{1,150}?)\s*\n\s*\((\d{4})\)"]
        for pat in pats:
            for p, a, b, y in re.findall(pat, t):
                out.setdefault(int(p), (a.strip(), b.strip().strip("‘’'"), int(y) if y else None))
    print(f"  NME 500 : {len(out)} albums récupérés")
    return out


def apple100():
    s = fetch("https://100best.music.apple.com/", "apple100.html")
    out = {}
    for item in re.findall(r'data-testid="album-link-(\d+)".*?album-title">(.*?)</p>.*?album-artist">(.*?)</p>', s, re.S):
        out[int(item[0])] = (html.unescape(item[2]).strip(), html.unescape(item[1]).strip(), None)
    print(f"  Apple Music 100 : {len(out)} albums récupérés")
    return out


def pitchfork():
    """Listes Pitchfork par décennie -> {(décennie, rang): (artiste, album, année)}"""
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
            if not found:  # ancien gabarit HTML
                txt = re.sub(r"<[^>]+>", "\n", s)
                found = re.findall(r"\n\s*(\d{1,3})\.\s*\n+\s*([^\n:]{1,80}?)\s*\n+\s*([^\n]{1,150}?)\s*\n+\s*\[?[^\n]*?((?:19|20)\d\d)", txt)
            for pos, art, alb, y in found:
                out[(dec, int(pos))] = (html.unescape(art).strip(), html.unescape(alb).strip(), int(y))
            if not found:
                break
    print(f"  Pitchfork 200/décennie : {len(out)} albums récupérés")
    return out


# --- Wikipédia : List of best-selling albums (tableaux wikitext, un tableau par palier de ventes)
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
    print(f"  wp-ventes : {len(rows)} albums récupérés")
    return {i + 1: (a.replace(" / Various artists", ""), t, y) for i, (a, t, y) in enumerate(rows)}


def wp_wikitext(lang, page, name):
    """Texte source d'une page Wikipédia (API, mis en cache)."""
    import urllib.parse
    url = f"https://{lang}.wikipedia.org/w/api.php?" + urllib.parse.urlencode(
        {"action": "parse", "page": page, "prop": "wikitext", "format": "json", "formatversion": "2", "redirects": "1"})
    raw = fetch(url, name)
    return json.loads(raw)["parse"]["wikitext"] if raw.startswith("{\"") else ""


WP_ATTR = re.compile(r'^\s*(?:[a-z-]+\s*=\s*(?:"[^"]*"|[^\s|]+)\s*)+\|(?!\|)')


def wp_table(lang, page, tag, cols, section=None, fix=None):
    """Classement présenté en tableau Wikipédia, une ligne par album. cols nomme les colonnes dans l'ordre
    (« pos », « album », « artist », « year », None pour une colonne ignorée) ; section : titre de la section
    qui contient le tableau ; sinon le premier tableau « wikitable » de la page. Les cellules sur plusieurs lignes
    (rowspan : un artiste pour deux albums consécutifs) sont reportées sur les lignes suivantes. fix(artiste, album)
    corrige un crédit propre à la page (« Chrisye dkk. »)."""
    w = wp_wikitext(lang, page, f"wp-{tag}.json")
    if section:
        w = w[w.find(f"== {section} =="):]
    k = w.find("wikitable")
    w = w[w.rfind("{|", 0, k) if k >= 0 else w.find("{|"):]
    w = w[:w.find("\n|}")]
    out, carry = {}, {}  # carry : colonne -> [texte, lignes restantes]
    for row in re.split(r"\n\|-[^\n]*", w)[1:]:
        if row.lstrip().startswith("!") or not row.strip():
            continue  # ligne d'en-tête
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
        while col in carry:  # colonnes reportées en fin de ligne
            cells.append(carry[col][0]); carry[col][1] -= 1
            if not carry[col][1]:
                del carry[col]
            col += 1
        v = dict(zip(cols, cells))
        pos, year = re.match(r"\d+", v.get("pos", "")), re.search(r"\d{4}", v.get("year", ""))
        if pos and v.get("album") and v.get("artist"):
            art, alb = fix(v["artist"], v["album"]) if fix else (v["artist"], v["album"])
            out.setdefault(int(pos.group()), (art, alb, int(year.group()) if year else None))
    print(f"  {tag} : {len(out)} albums récupérés")
    return out


def p4k_list(slug, tag):
    """Liste Pitchfork sur une seule page (« N.\nArtiste: Album (année) »)."""
    s = fetch("https://pitchfork.com/features/lists-and-guides/" + slug + "/", f"{tag}-1.html")
    out = {int(p): (html.unescape(a).strip(), html.unescape(b).strip(), int(y)) for p, a, b, y in re.findall(P4K_RE, s)}
    print(f"  {tag} : {len(out)} albums récupérés")
    return out


def thump99():
    """Thump (Vice), The 99 Greatest Dance Albums of All Time : « 99. Artiste: Album [Label] 2013 »."""
    s = fetch("https://www.vice.com/en/article/the-99-greatest-dance-albums-of-all-time", "thump99.html")
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s)))
    out = {}
    for p, a, b, lab, y in re.findall(r"(?<![\d,])(\d{1,2})\.\s+([^:\[\]]{1,60}?)\s*:\s*([^\[\]]{1,120}?)\s*\[([^\]]*?)\]\s*(\d{4})?", t):
        y = y or next(iter(re.findall(r"\d{4}", lab)), None)  # « [Elektra 1990] »
        out.setdefault(int(p), (a.strip(), b.strip(), int(y) if y else None))
    print(f"  thump99 : {len(out)} albums récupérés")
    return out


def mojo_reggae():
    """MOJO, The 50 Greatest Reggae Albums : intertitres « 50. Artiste - Album », année dans le paragraphe suivant."""
    s = fetch("https://www.mojo4music.com/articles/the-mojo-list/the-50-greatest-reggae-albums", "mojo-reggae.html")
    t = re.sub(r"\s*\n\s*", "\n", html.unescape(re.sub(r"<[^>]+>", "\n", s)))
    out = {int(p): (a.strip(), b.strip(), int(y))
           for p, a, b, y in re.findall(r"\n(\d{1,2})\.\s+([^\n]+?) - ([^\n]+)\n(?:[^\n]*\n){0,2}?\((\d{4})\)", t)}
    print(f"  mojo-reggae : {len(out)} albums récupérés")
    return out


LOUDER_H = re.compile(r"^(\d{1,3})[.)]\s*(.+?)\s+[-–—]\s+(.+?)(?:\s*\((\d{4})\))?\s*$")


def louder(slug, tag, pages):
    """Liste Louder / Metal Hammer : intertitres « 50. Artiste - Album (2017) » répartis sur plusieurs pages."""
    out = {}
    for p in range(1, pages + 1):
        s = fetch(f"https://www.loudersound.com/features/{slug}" + ("" if p == 1 else f"/{p}"), f"{tag}-{p}.html")
        for h in re.findall(r"<h[23][^>]*>(.*?)</h[23]>", s, re.S):
            m = LOUDER_H.match(html.unescape(re.sub("<[^>]+>", "", h)).replace("\xa0", " ").strip())
            if m:
                out.setdefault(int(m.group(1)), (m.group(2), m.group(3), int(m.group(4)) if m.group(4) else None))
    print(f"  {tag} : {len(out)} albums récupérés")
    return out


def main():
    _, _, artists, _ = build.parse_seeds(lambda *_: None)
    index = {}
    for a in artists.values():
        for x in a["albums"]:
            index.setdefault(norm(a["name"]), {})[norm(x["t"])] = norm(a["name"]) + "|" + norm(x["t"])
    alias = {norm(a["name"]).removeprefix("the"): norm(a["name"]) for a in artists.values()}

    ALIASES = build.CHART_ARTIST_ALIASES  # table unique, partagée avec build.py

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
    lists = [("RS500", rs500()),
             ("RS 2000s", rs_gallery("100-best-albums-of-the-2000s-153375", "rs2000s", 100)),
             ("RS 21e", rs_gallery("best-albums-21st-century-1235177256", "rs21", 250)),
             ("Pitchfork 00s", pitchfork2000s()), ("Paste 300", paste300()), ("NME 500", nme500()), ("Apple 100", apple100())]
    lists += [("RS Metal", rs_gallery("the-100-greatest-metal-albums-of-all-time-113614", "rsmetal", 100)),
              ("RS Hip-hop", rs_gallery("best-hip-hop-albums-1323916", "rshiphop", 200)),
              ("Hammer 21e", louder("the-100-greatest-metal-albums-of-the-21st-century", "louder21m", 12)),
              ("Hammer 10s", louder("the-50-best-metal-albums-of-the-2010s", "louder10s", 5))]
    lists.append(("Ventes", wp_bestselling()))
    # listes nationales (poids 0,5, CHART_WEIGHT) : pages Wikipédia quand le média d'origine n'a plus la liste en ligne
    lists += [("RS Italia", wp_table("it", "I 100 migliori album italiani secondo Rolling Stone", "rs-italia",
                                     ("pos", "album", "artist", "year"), section="Classifica")),
              ("RS Indonesia", wp_table("id", "150 Album Indonesia Terbaik", "rsid150", ("pos", "year", "album", "artist"),
                                        fix=lambda a, b: (re.sub(r"\s+dkk\.?$", "", a), b))),  # « dkk. » : et al.
              ("RS Brasil", wp_table("pt", "Lista dos 100 maiores discos da música brasileira pela Rolling Stone Brasil", "rsbr100",
                                     ("pos", "album", "year", "artist")))]
    # listes de genre (poids 0,5)
    lists += [("RS Latin 50", rs_gallery("best-latin-american-rock-albums-1234818717", "rslatin50", 50)),
              ("RS Country", rs_gallery("best-country-albums-1234581876", "rscountry", 100)),
              ("Jazzwise 100", wp_table("de", "The 100 Jazz Albums That Shook the World", "jazzwise100",  # jazzwise.com : 403
                                        ("pos", "artist", "album", None, "year"))),
              ("MOJO Reggae", mojo_reggae()),
              ("Pitchfork IDM", p4k_list("10011-the-50-best-idm-albums-of-all-time", "p4k-idm")),
              ("Pitchfork Ambient", p4k_list("9948-the-50-best-ambient-albums-of-all-time", "p4k-ambient")),
              ("Thump 99", thump99())]
    p4k = pitchfork()
    for dec in ("60s", "70s", "80s", "90s", "10s"):
        lists.append((f"Pitchfork {dec}", {p: v for (d, p), v in p4k.items() if d == dec}))
    # erreurs manifestes des sources (vérifiées sur la page : image et texte se contredisent)
    CORRECTIONS = {("NME 500", 77): ("The White Stripes", "White Blood Cells", 2001),  # NME affiche « De Stijl », déjà classé 395e
                   # entrées mal formées sur la page (titres inversés, ponctuation dans le nom, deux-points après le rang)
                   ("RS Latin 50", 1): ("Café Tacvba", "Ré", 1994), ("RS Latin 50", 20): ("Moris", "Treinta minutos de vida", 1970),
                   ("Pitchfork IDM", 45): ("M:I:5", "Maßstab 1:5", 1997), ("Thump 99", 55): ("Björk", "Debut", 1993),
                   ("Thump 99", 84): ("Classixx", "Hanging Gardens", 2013), ("Thump 99", 14): ("Justice", "†", 2007),
                   ("MOJO Reggae", 33): ("Augustus Pablo", "East of the River Nile", 1977)}
    for lid, lst in lists:
        for (l2, p2), v in CORRECTIONS.items():
            if l2 == lid:
                lst[p2] = v
        for pos, (art, alb, y) in sorted(lst.items()):
            key = find(art, alb)
            entries.append({"list": lid, "pos": pos, "artist": art, "album": alb, "y": y, "key": key,
                            "an": norm(ALIASES.get(art, art)).removeprefix("the")})
            if key:
                canon.setdefault(key, []).append(f"{lid} #{pos}")
            else:
                unmatched.append(f"{lid} #{pos}\t{art}\t{alb}")
    # une liste qui ne se télécharge plus, ou dont la page a changé, ne doit pas disparaître du classement en silence
    count = {lid: len(lst) for lid, lst in lists}
    short = [f"{lid} : {count.get(lid, 0)} entrées sur {n}" for lid, n in EXPECTED.items() if count.get(lid, 0) < 0.9 * n]
    if short and "--force" not in sys.argv:
        sys.exit("Listes incomplètes (moins de 90 % des entrées attendues), rien n'est écrit :\n  " + "\n  ".join(short)
                 + "\nVérifier la page source (data/cache/raw/canon/), ou relancer avec --force pour écrire quand même.")
    (ROOT / "data" / "cache" / "canon.json").write_text(json.dumps(canon, ensure_ascii=False, indent=0), encoding="utf-8")
    # toutes les entrées de classement, y compris les albums absents de la base (page d'agrégation)
    (ROOT / "data" / "cache" / "charts.json").write_text(json.dumps(entries, ensure_ascii=False, indent=0), encoding="utf-8")
    (ROOT / "data" / "reports" / "canon-unmatched.tsv").write_text("\n".join(unmatched) + "\n", encoding="utf-8")
    print(f"  {len(canon)} albums de la base figurent dans un classement ; {len(unmatched)} entrées de classement absentes de la base")


if __name__ == "__main__":
    main()
