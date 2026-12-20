"""Critics' awards, read on Wikipedia (API, one request every 5 s, cache in data/classical/cache/raw/, not in git).

    python3 scripts/classical_awards.py    # downloads what is missing, writes data/classical/cache/awards.json: [[award, year, text], …]

The text of an entry contains work, composer, performers and label, in an order that depends on the page. The sites of
Gramophone and the BBC refuse robots: they are not read."""
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

import build

DATA = Path(__file__).resolve().parent.parent / "data/classical"
RAW = DATA / "cache/raw"
G = "Grammy Award for Best "
PAGES = [("gramophone", "en", "Gramophone Classical Music Awards"), ("diapason", "en", "Diapason d'Or"), ("diapason", "fr", "Diapason d'or"),
         ("edison", "en", "Edison Award"), ("registry", "en", "National Recording Registry"),
         *(("grammy", "en", G + x) for x in ("Orchestral Performance", "Opera Recording", "Choral Performance", "Chamber Music/Small Ensemble Performance",
            "Chamber Music Performance", "Classical Instrumental Solo", "Classical Album", "Instrumental Soloist(s) Performance (with orchestra)",
            "Instrumental Soloist Performance (without orchestra)", "Classical Vocal Performance", "Classical Solo Vocal Album", "Small Ensemble Performance",
            "Contemporary Classical Composition", "Classical Compendium"))]


def fetch(lang, title):
    f = RAW / (re.sub(r"[^\w]+", "-", f"{lang}-{title}") + ".txt")
    if not f.exists():
        q = urllib.parse.urlencode({"action": "parse", "page": title, "prop": "wikitext", "format": "json", "redirects": 1, "formatversion": 2})
        for wait in (5, 30, 60):
            try:
                r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://{lang}.wikipedia.org/w/api.php?{q}", headers={"User-Agent": build.USER_AGENT}), timeout=30))
                if "parse" in r:
                    break
                why = r.get("error", {}).get("info", "answer without text")  # API error, returned with a 200 code
            except OSError as e:
                why = e
            time.sleep(wait)
        else:
            raise SystemExit(f"Wikipedia, {title}: {why}")  # nothing cached: asked again next time
        f.write_text(r["parse"]["wikitext"], "utf-8")
        time.sleep(5)
    return f.read_text("utf-8")


def plain(t):
    t = re.sub(r"<ref[^>]*/>|<ref.*?</ref>|<!--.*?-->", "", t, flags=re.S)
    t = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", t)
    t = re.sub(r"\{\{(?:sortname|sort)\|([^|}]*)\|([^|}]*)[^}]*\}\}", r"\1 \2", t)
    t = re.sub(r"\{\{[^{}]*\}\}|<[^>]+>|'{2,}|\[https?://\S+ ?|\]", " ", t)
    return re.sub(r"\s+", " ", t).strip(" |*!")


def gramophone(text):
    """Tables by groups of years: one column per year, one cell per winner."""
    for table in re.findall(r"(?ms)^\{\|.*?^\|\}", text):
        rows = re.split(r"(?m)^\|-.*$", table)
        years = [int(y) for r in rows[:2] for y in re.findall(r"!\s*((?:19|20)\d\d)\b", r)]
        for r in rows:
            r = re.sub(r"\{\{center\|[^}]*\}\}", "-", r.strip())
            cells = [plain(c) for c in re.split(r"\|\||\n\|", r) if c.strip()]
            for y, c in zip(years, cells[1:]):
                if len(c) > 12:
                    yield y, c


def grammy(text):
    """One row per year: the first two cells are the winner and the work; the nominees are ignored."""
    for r in re.split(r"(?m)^\|-.*$", text):
        y = re.search(r"Grammy Awards[^|\]]*\|\s*(\d{4})", r) or re.search(r"(?m)^!.*?\b((?:19|20)\d\d)\b", r)
        cells = re.split(r"\n\|(?![-}])|\|\|", r)[1:3]
        if y and len(cells) == 2:
            yield int(y[1]), plain(cells[0]) + " – " + plain(cells[1])


def bullets(text):
    y = 0
    for line in text.splitlines():
        years = re.findall(r"\b((?:19|20)\d\d)\b", line[:40])
        if line.startswith("*"):
            if len(line) > 20:
                yield (int(years[0]) if years and line.lstrip("*[ ").startswith(years[0]) else y), plain(line)
        elif years and line[0] in "=;'":
            y = int(years[0])


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    out = []
    for p, l, t in PAGES:
        if p == "registry":  # all genres together: read by hand, not matched automatically
            continue
        got = [(p, y, c) for y, c in {"gramophone": gramophone, "grammy": grammy}.get(p, bullets)(fetch(l, t))]
        print(f"{p:11}{len(got):5}  {t}")
        out += got
    out = sorted(set(out), key=lambda x: (x[0], x[1], x[2]))
    (DATA / "cache/awards.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), "utf-8")
    print(len(out), "entries -> data/classical/cache/awards.json")
