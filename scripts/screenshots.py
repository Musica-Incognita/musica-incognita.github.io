#!/usr/bin/env python3
"""Takes the screenshots of the documentation again: docs/design-system/screenshots/ and docs/screenshots/ (top of both READMEs,
classical site for docs/classical.md).

To be run at each major or minor version, with the site built (python3 scripts/make.py screenshots builds it first).
Pages, sizes and themes: SCREENSHOTS list, described in docs/design-system/README.md. The site is served locally as
on GitHub Pages (scripts/server.py) and opened in Playwright's Chromium (tests/browser/requirements.txt), in
English except with ?lang=. A JavaScript error stops everything."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from server import served  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
REF = "design-system/screenshots/"
HOME, GENRE, ARTIST, RANKING = "/", "/subgenre/british-invasion/", "/artist/the-beatles/", "/ranking/"
GRAPH = "/graph/british-invasion/"
CLA, CLASSICAL = "screenshots/classical-", "/classical/"
REPERTOIRE, WORK = CLASSICAL + "repertoire/romantic-piano-trio/", CLASSICAL + "work/wolfgang-amadeus-mozart-requiem-in-d-minor/"

# file (under docs/), address, width, height, theme, element to click before the screenshot
SCREENSHOTS = [
    (REF + "web-home.png", HOME, 1400, 1100, "light", None),
    (REF + "web-home-dark.png", HOME, 1400, 1100, "dark", None),
    (REF + "web-home-by-artists.png", HOME, 1400, 1100, "light", "#homeSort [data-v=artists]"),
    (REF + "web-family.png", "/family/rock/", 1400, 1100, "light", None),
    (REF + "web-subgenre.png", GENRE, 1400, 1100, "light", None),
    (REF + "web-artist.png", ARTIST, 1400, 1000, "light", None),
    (REF + "web-artist-dark.png", ARTIST, 1400, 1000, "dark", None),
    (REF + "web-filters.png", "/?country=FR&decade=1970", 1400, 1000, "light", None),
    (REF + "web-ranking.png", RANKING, 1400, 1000, "light", None),
    (REF + "web-graph.png", "/graph/", 1400, 1100, "light", None),
    (REF + "web-graph-subgenre.png", GRAPH, 1400, 1100, "light", None),
    (REF + "mobile-graph.png", GRAPH, 400, 1000, "light", None),
    (REF + "mobile-home.png", HOME, 400, 1000, "light", None),
    (REF + "mobile-subgenre.png", GENRE, 400, 1000, "light", None),
    (REF + "mobile-artist.png", ARTIST, 400, 1000, "light", None),
    (REF + "mobile-ranking.png", RANKING, 400, 1000, "light", None),
    (REF + "mobile-filter-drawer.png", HOME, 400, 1000, "light", "#menu"),
    (REF + "mobile-home-collapsed.png", HOME, 400, 1000, "light", "#heroTgl"),
    (REF + "web-settings.png", HOME, 1400, 1000, "light", "#settings"),
    ("screenshots/home-en.png", "/?lang=en", 1400, 1100, "light", None),
    ("screenshots/home-fr.png", "/?lang=fr", 1400, 1100, "light", None),
    # classical site: same sizes, desktop and mobile
    (CLA + "home-en.png", CLASSICAL + "?lang=en", 1400, 1100, "light", None),
    (CLA + "home-fr.png", CLASSICAL + "?lang=fr", 1400, 1100, "light", None),
    (CLA + "home-dark.png", CLASSICAL, 1400, 1100, "dark", None),
    (CLA + "family.png", CLASSICAL + "family/opera/", 1400, 1100, "light", None),
    (CLA + "repertoire.png", REPERTOIRE, 1400, 1000, "light", None),
    (CLA + "work.png", WORK, 1400, 1000, "light", None),
    (CLA + "composer.png", CLASSICAL + "composer/clara-schumann/", 1400, 1000, "light", None),
    (CLA + "composers.png", CLASSICAL + "composers/", 1400, 1000, "light", None),
    (CLA + "mobile-home.png", CLASSICAL, 400, 1000, "light", None),
    (CLA + "mobile-repertoire.png", REPERTOIRE, 400, 1000, "light", None),
    (CLA + "mobile-work.png", WORK, 400, 1000, "light", None),
    (CLA + "mobile-filter-drawer.png", CLASSICAL, 400, 1000, "light", "#menu"),
]


def main():
    if not (ROOT / "_site" / "index.html").exists():
        sys.exit("site not built: python3 scripts/make.py screenshots")
    from playwright.sync_api import sync_playwright
    with served(ROOT / "_site") as base, sync_playwright() as pw:
        browser = pw.chromium.launch()
        for name, path, w, h, theme, click in SCREENSHOTS:
            ctx = browser.new_context(viewport={"width": w, "height": h}, locale="en-US", color_scheme=theme,
                                      reduced_motion="reduce")
            page, errors = ctx.new_page(), []
            page.on("pageerror", lambda e: errors.append(str(e)))
            r = page.goto(base + path, wait_until="networkidle")
            page.wait_for_selector("#main .w")
            if click:
                page.click(click)
            page.evaluate("document.fonts.ready")
            page.wait_for_timeout(400)  # end of the transitions
            if errors or r.status != 200:
                sys.exit(f"✗ {path}: code {r.status} {errors}")
            page.screenshot(path=str(DOCS / name))
            ctx.close()
            print(f"  docs/{name}: {path} ({w} × {h}, {theme})", flush=True)
        browser.close()
    print(f"{len(SCREENSHOTS)} screenshots taken: look at them before committing them")


if __name__ == "__main__":
    main()
