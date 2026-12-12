"""Fond de la carte du monde (page /map/) : src/static/assets/world.js, chargé par src/app.js à la première visite.

    python3 scripts/worldmap.py

Source : Natural Earth, pays au 1:50 m (domaine public), téléchargé une fois dans data/cache/raw/naturalearth/ (hors
git). Projection Equal Earth (aires respectées), Antarctique retiré, tracés simplifiés (Douglas-Peucker) et écrits en
chemins SVG relatifs, en centièmes d'unité (entiers). Chaque pays est désigné par son code ISO 3166-1 alpha-2, celui
de data/db.json ; les zones sans code (Somaliland, Chypre du Nord…) sont dessinées comme terre, sans être cliquables.
Les pays trop petits pour être vus à l'échelle du monde (Vatican, Singapour…) reçoivent un point, placé au point
d'étiquette de Natural Earth ; chaque pays a la boîte de son territoire principal (cadrage après une recherche)."""
import json
import math
import urllib.request
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SRC = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_0_countries.geojson"
RAW = ROOT / "data" / "cache" / "raw" / "naturalearth" / "ne_50m_admin_0_countries.geojson"
OUT = ROOT / "src" / "static" / "assets" / "world.js"
WIDTH = 100000      # largeur de la carte, en unités du viewBox (centièmes d'une carte de 1000 de large)
TOLERANCE = 6       # simplification, en unités (0,006 % de la largeur : invisible même zoomé 30 fois)
TINY = 400          # pays dont le plus grand côté est sous ce seuil (en unités) : un point en plus du tracé
SKIP = {"AQ"}       # Antarctique : aucun artiste, et une bande blanche en bas de la carte

A1, A2, A3, A4, M = 1.340264, -0.081106, 0.000893, 0.003796, math.sqrt(3) / 2


def equal_earth(lon, lat):
    """Projection Equal Earth (Šavrič, Patterson, Jenny, 2018) : (x, y) pour une carte de 2 × 2,7064 de large, y vers le bas."""
    lam, phi = math.radians(lon), math.radians(lat)
    t = math.asin(M * math.sin(phi))
    t2 = t * t
    t6 = t2 * t2 * t2
    x = lam * math.cos(t) / (M * (A1 + 3 * A2 * t2 + t6 * (7 * A3 + 9 * A4 * t2)))
    y = t * (A1 + A2 * t2 + t6 * (A3 + A4 * t2))
    return x, -y


def simplify(pts, tol):
    """Douglas-Peucker (itératif) sur une liste de points [(x, y)…]."""
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        (ax, ay), (bx, by) = pts[a], pts[b]
        dx, dy = bx - ax, by - ay
        n = math.hypot(dx, dy)
        best, idx = -1, None
        for i in range(a + 1, b):
            px, py = pts[i]
            d = abs(dy * (px - ax) - dx * (py - ay)) / n if n else math.hypot(px - ax, py - ay)
            if d > best:
                best, idx = d, i
        if idx is not None and best > tol:
            keep[idx] = True
            stack += [(a, idx), (idx, b)]
    return [p for p, k in zip(pts, keep) if k]


def code_of(props):
    c = props.get("ISO_A2_EH")
    if c in (None, "-99"):
        c = props.get("ISO_A2")
    return None if c in (None, "-99") else c


def main():
    if not RAW.exists():
        RAW.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(SRC, headers={"User-Agent": build.USER_AGENT})
        RAW.write_bytes(urllib.request.urlopen(req, timeout=60).read())
    feats = json.loads(RAW.read_text(encoding="utf-8"))["features"]
    # échelle : la carte fait WIDTH unités de large ; origine en haut à gauche, après retrait de l'Antarctique
    proj = []
    for f in feats:
        code = code_of(f["properties"])
        if code in SKIP:
            continue
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        rings = [[equal_earth(lon, lat) for lon, lat in ring] for poly in polys for ring in poly]
        p = f["properties"]
        proj.append((code, rings, equal_earth(p["LABEL_X"], p["LABEL_Y"])))
    xs = [x for _, rings, _ in proj for r in rings for x, _ in r]
    ys = [y for _, rings, _ in proj for r in rings for _, y in r]
    k = WIDTH / (max(xs) - min(xs))
    x0, y0 = min(xs), min(ys)
    height = round((max(ys) - y0) * k)
    to_units = lambda pt: (round((pt[0] - x0) * k), round((pt[1] - y0) * k))
    paths, land, sizes = {}, [], {}
    for code, rings, label in proj:
        rings = [[to_units(pt) for pt in r] for r in rings]
        big = max(rings, key=lambda r: (max(x for x, _ in r) - min(x for x, _ in r)) * (max(y for _, y in r) - min(y for _, y in r)))
        d = []
        for r in rings:
            s = simplify(r, TOLERANCE)
            s = [p for i, p in enumerate(s) if i == 0 or p != s[i - 1]]
            if len(s) < 4:  # anneau réduit à un trait : gardé seulement s'il est le plus grand du pays (micro-États)
                if r is not big:
                    continue
                s = [p for i, p in enumerate(r) if i == 0 or p != r[i - 1]]
            out = [f"M{s[0][0]} {s[0][1]}"]
            for (ax, ay), (bx, by) in zip(s, s[1:-1]):
                out.append(f"{bx - ax} {by - ay}".replace(" -", "-"))
            d.append(out[0] + "l" + " ".join(out[1:]).replace(" -", "-") + "z")
        if not d:
            continue
        if code is None:
            land += d
            continue
        paths[code] = paths.get(code, "") + "".join(d)
        allx = [x for r in rings for x, _ in r]
        ally = [y for r in rings for _, y in r]
        size = max(max(allx) - min(allx), max(ally) - min(ally))
        # territoire principal (le plus grand anneau) : cadrage de la carte sur le pays choisi (la France sans la Guyane)
        bx = [x for x, _ in big]
        by = [y for _, y in big]
        main = [min(bx), min(by), max(bx) - min(bx), max(by) - min(by)]
        # un code peut couvrir plusieurs entités (Australie, îles Ashmore…) : la plus grande décide
        if size > sizes.get(code, (-1,))[0]:
            sizes[code] = (size, list(to_units(label)), main)
    dots = {c: lab for c, (size, lab, _) in sizes.items() if size < TINY}
    boxes = {c: main for c, (_, _, main) in sizes.items()}
    data = {"w": WIDTH, "h": height, "p": paths, "land": "".join(land), "dots": dots, "box": boxes}
    OUT.write_text("/* Fond de carte : Natural Earth (domaine public), projection Equal Earth ; généré par scripts/worldmap.py */\n"
                   "window.MI_WORLD = " + json.dumps(data, separators=(",", ":")) + ";\n", encoding="utf-8")
    print(f"{OUT.relative_to(ROOT)} : {len(paths)} pays, {len(dots)} points, {OUT.stat().st_size // 1024} Ko ({WIDTH} x {height})")


if __name__ == "__main__":
    main()
