"""Background of the world map (/map/ page): src/static/assets/world.js, loaded by src/app.js on the first visit.

    python3 scripts/worldmap.py

Source: Natural Earth, countries at 1:50 m (public domain), downloaded once into data/cache/raw/naturalearth/ (outside
git). Equal Earth projection (areas respected), Antarctica removed, outlines simplified (Douglas-Peucker) and written as
relative SVG paths, in hundredths of a unit (integers). Each country is identified by its ISO 3166-1 alpha-2 code, that
of data/db.json; two areas without a code join the country that ISO 3166 places them in (PART_OF: Somaliland, Northern Cyprus);
a last one (Siachen glacier) is drawn as land, without being clickable.
The countries too small to be seen at the scale of the world (Vatican City, Singapore…) get a dot, placed at the label
point of Natural Earth; each country has the box of its main territory (framing after a search)."""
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
WIDTH = 100000      # width of the map, in viewBox units (hundredths of a map 1000 wide)
TOLERANCE = 6       # simplification, in units (0.006% of the width: invisible even zoomed 30 times)
TINY = 400          # countries whose longest side is below this threshold (in units): a dot on top of the outline
SKIP = {"AQ"}       # Antarctica: no artist, and a white strip at the bottom of the map
PART_OF = {"SOL": "SO", "CYN": "CY"}  # areas that Natural Earth draws apart, without an ISO code (ADM0_A3): country they belong to on the map

A1, A2, A3, A4, M = 1.340264, -0.081106, 0.000893, 0.003796, math.sqrt(3) / 2


def equal_earth(lon, lat):
    """Equal Earth projection (Šavrič, Patterson, Jenny, 2018): (x, y) for a map 2 × 2.7064 wide, y downwards."""
    lam, phi = math.radians(lon), math.radians(lat)
    t = math.asin(M * math.sin(phi))
    t2 = t * t
    t6 = t2 * t2 * t2
    x = lam * math.cos(t) / (M * (A1 + 3 * A2 * t2 + t6 * (7 * A3 + 9 * A4 * t2)))
    y = t * (A1 + A2 * t2 + t6 * (A3 + A4 * t2))
    return x, -y


def simplify(pts, tol):
    """Douglas-Peucker (iterative) on a list of points [(x, y)…]."""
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


def join(rings):
    """Outline of neighbouring areas as a single one: the border they share (same points, in opposite directions) disappears."""
    edges = {(tuple(a), tuple(b)) for r in rings for a, b in zip(r, r[1:])}
    after = {}
    for a, b in sorted(edges):
        if (b, a) not in edges:
            after.setdefault(a, []).append(b)
    out = []
    while after:
        start = pt = next(iter(after))
        ring = [start]
        while pt != start or len(ring) == 1:
            nxt = after[pt].pop()
            if not after[pt]:
                del after[pt]
            pt = nxt
            ring.append(pt)
        out.append(ring)
    return out


def main():
    if not RAW.exists():
        RAW.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(SRC, headers={"User-Agent": build.USER_AGENT})
        RAW.write_bytes(urllib.request.urlopen(req, timeout=60).read())
    feats = json.loads(RAW.read_text(encoding="utf-8"))["features"]
    # scale: the map is WIDTH units wide; origin at the top left, after removing Antarctica
    proj, parts = [], {}
    outlines = lambda g: [r for poly in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]) for r in poly]
    for f in feats:
        if f["properties"]["ADM0_A3"] in PART_OF:
            parts.setdefault(PART_OF[f["properties"]["ADM0_A3"]], []).extend(outlines(f["geometry"]))
    for f in feats:
        p = f["properties"]
        code = code_of(p)
        if code in SKIP or p["ADM0_A3"] in PART_OF:
            continue
        rings = outlines(f["geometry"])
        if code in parts:
            rings = join(rings + parts.pop(code))
        rings = [[equal_earth(lon, lat) for lon, lat in ring] for ring in rings]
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
            if len(s) < 4:  # ring reduced to a line: kept only if it is the largest of the country (microstates)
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
        # main territory (the largest ring): framing of the map on the chosen country (France without French Guiana)
        bx = [x for x, _ in big]
        by = [y for _, y in big]
        main = [min(bx), min(by), max(bx) - min(bx), max(by) - min(by)]
        # a code may cover several entities (Australia, Ashmore Islands…): the largest decides
        if size > sizes.get(code, (-1,))[0]:
            sizes[code] = (size, list(to_units(label)), main)
    dots = {c: lab for c, (size, lab, _) in sizes.items() if size < TINY}
    boxes = {c: main for c, (_, _, main) in sizes.items()}
    data = {"w": WIDTH, "h": height, "p": paths, "land": "".join(land), "dots": dots, "box": boxes}
    OUT.write_text("/* Map background: Natural Earth (public domain), Equal Earth projection; generated by scripts/worldmap.py */\n"
                   "window.MI_WORLD = " + json.dumps(data, separators=(",", ":")) + ";\n", encoding="utf-8")
    print(f"{OUT.relative_to(ROOT)}: {len(paths)} countries, {len(dots)} points, {OUT.stat().st_size // 1024} KB ({WIDTH} x {height})")


if __name__ == "__main__":
    main()
