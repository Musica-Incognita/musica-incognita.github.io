"""Small fonts of the extended Latin letters that both sites really use (“ō” of kankyō, “ř” of Dvořák…), drawn from the complete
ones: src/static/assets/fonts/inter-latin-ext.woff2 (85 KB) gives inter-letters.woff2, archivo-latin-ext.woff2 archivo-letters.woff2
(12 KB each). In src/style.css, the unicode-range of the small fonts is written, and these letters are taken out of that of the others:
a browser downloads every font that announces a letter, even if one is enough.

The complete fonts stay declared: a letter missing from the small ones is still displayed, through a bigger download. To be run
again when a new letter reaches a home page (tests/browser/test_languages.py says so), after a build:
python3 -m pip install fonttools brotli; python3 scripts/make.py site; python3 scripts/fonts.py"""
import re

from fontTools import subset
from fontTools.ttLib import TTFont

from common import ROOT

FONTS = ROOT / "src" / "static" / "assets" / "fonts"
STYLE = ROOT / "src" / "style.css"


def site_letters():
    """Characters of the databases and of the texts of both sites, in upper and lower case."""
    files = [f for a in ("_site/assets", "_site/classical/assets") for f in [ROOT / a / "db.js", *(ROOT / a / "i18n").glob("*.js")]]
    text = "".join(f.read_text(encoding="utf-8") for f in files)
    return {ord(c) for x in set(text) for c in x + x.upper() + x.lower()}


def ranges(codes):
    """[0x100, 0x101, 0x107] -> “U+0100-0101,U+0107”."""
    out = []
    for c in sorted(codes):
        if out and c == out[-1][1] + 1:
            out[-1][1] = c
        else:
            out.append([c, c])
    return ",".join(f"U+{a:04X}" + (f"-{b:04X}" if b > a else "") for a, b in out)


def codes_of(text):
    """Reverse of ranges()."""
    return {c for r in text.split(",") for a, _, b in [r.strip().removeprefix("U+").partition("-")] for c in range(int(a, 16), int(b or a, 16) + 1)}


def find(css, file):
    """@font-face of a file in the style sheet: [1] up to its unicode-range, [2] its unicode-range."""
    # the last one: inter-latin.woff2 is first declared for the “&” of the titles alone
    return list(re.finditer(rf"(/{re.escape(file)}\) format\(\"woff2\"\);unicode-range:)([^;}}]*)", css))[-1]


def with_range(css, file, codes):
    m = find(css, file)
    return css[:m.start()] + m[1] + ranges(codes) + css[m.end():]


def main():
    css, letters = STYLE.read_text(encoding="utf-8"), site_letters()
    for name in ("archivo", "inter"):
        source, target = FONTS / f"{name}-latin-ext.woff2", FONTS / f"{name}-letters.woff2"
        # outside the main Latin file, which every page loads
        latin = TTFont(FONTS / f"{name}-latin.woff2").getBestCmap()
        codes = {c for c in TTFont(source).getBestCmap() if c in letters and c not in latin}
        subset.main([str(source), "--unicodes=" + ranges(codes).replace("U+", ""), "--flavor=woff2", "--layout-features=*", f"--output-file={target}"])
        before = codes_of(find(css, target.name)[2])
        css = with_range(css, target.name, codes)
        for other in (f"{name}-latin-ext.woff2", f"{name}-vietnamese.woff2"):  # the letters of the previous run are given back first
            kept = codes_of(find(css, other)[2]) | (before & set(TTFont(FONTS / other).getBestCmap()))
            css = with_range(css, other, kept - codes - codes_of(find(css, f"{name}-latin.woff2")[2]))  # “œ”: in the main file
        print(f"{target.name}: {len(codes)} letters, {target.stat().st_size / 1000:.1f} KB (complete font: {source.stat().st_size / 1000:.1f} KB)")
    STYLE.write_text(css, encoding="utf-8")


if __name__ == "__main__":
    main()
