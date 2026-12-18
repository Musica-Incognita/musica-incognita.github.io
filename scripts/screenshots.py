#!/usr/bin/env python3
"""Refait les captures de la documentation : docs/design-system/screenshots/ et docs/screenshots/ (accueil des deux README,
site classique pour docs/classical.md).

À lancer à chaque version majeure ou mineure, site construit (python3 scripts/make.py screenshots le construit d'abord).
Pages, tailles et thèmes : liste CAPTURES, décrite dans docs/design-system/README.md. Le site est servi en local comme
sur GitHub Pages (scripts/server.py) et ouvert dans le Chromium de Playwright (tests/browser/requirements.txt), en
anglais sauf ?lang=. Une erreur JavaScript arrête tout."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from server import served  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
REF = "design-system/screenshots/"
HOME, GENRE, ARTIST, RANKING = "/", "/subgenre/british-invasion/", "/artist/the-beatles/", "/ranking/"
CLA, CLASSICAL = "screenshots/classical-", "/classical/"
REPERTOIRE, WORK = CLASSICAL + "repertoire/romantic-piano-trio/", CLASSICAL + "work/wolfgang-amadeus-mozart-requiem-in-d-minor/"

# fichier (sous docs/), adresse, largeur, hauteur, thème, élément à cliquer avant la capture
CAPTURES = [
    (REF + "web-home.png", HOME, 1400, 1100, "light", None),
    (REF + "web-home-dark.png", HOME, 1400, 1100, "dark", None),
    (REF + "web-home-by-artists.png", HOME, 1400, 1100, "light", "#homeSort [data-v=artists]"),
    (REF + "web-family.png", "/family/rock/", 1400, 1100, "light", None),
    (REF + "web-subgenre.png", GENRE, 1400, 1100, "light", None),
    (REF + "web-artist.png", ARTIST, 1400, 1000, "light", None),
    (REF + "web-artist-dark.png", ARTIST, 1400, 1000, "dark", None),
    (REF + "web-filters.png", "/?country=FR&decade=1970", 1400, 1000, "light", None),
    (REF + "web-ranking.png", RANKING, 1400, 1000, "light", None),
    (REF + "mobile-home.png", HOME, 400, 1000, "light", None),
    (REF + "mobile-subgenre.png", GENRE, 400, 1000, "light", None),
    (REF + "mobile-artist.png", ARTIST, 400, 1000, "light", None),
    (REF + "mobile-ranking.png", RANKING, 400, 1000, "light", None),
    (REF + "mobile-filter-drawer.png", HOME, 400, 1000, "light", "#menu"),
    (REF + "mobile-home-collapsed.png", HOME, 400, 1000, "light", "#heroTgl"),
    (REF + "web-settings.png", HOME, 1400, 1000, "light", "#settings"),
    ("screenshots/home-en.png", "/?lang=en", 1400, 1100, "light", None),
    ("screenshots/home-fr.png", "/?lang=fr", 1400, 1100, "light", None),
    # site classique : mêmes tailles, ordinateur et mobile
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
        sys.exit("site non construit : python3 scripts/make.py screenshots")
    from playwright.sync_api import sync_playwright
    with served(ROOT / "_site") as base, sync_playwright() as pw:
        browser = pw.chromium.launch()
        for name, path, w, h, theme, click in CAPTURES:
            ctx = browser.new_context(viewport={"width": w, "height": h}, locale="en-US", color_scheme=theme,
                                      reduced_motion="reduce")
            page, errors = ctx.new_page(), []
            page.on("pageerror", lambda e: errors.append(str(e)))
            r = page.goto(base + path, wait_until="networkidle")
            page.wait_for_selector("#main .w")
            if click:
                page.click(click)
            page.evaluate("document.fonts.ready")
            page.wait_for_timeout(400)  # fin des transitions
            if errors or r.status != 200:
                sys.exit(f"✗ {path} : code {r.status} {errors}")
            page.screenshot(path=str(DOCS / name))
            ctx.close()
            print(f"  docs/{name} : {path} ({w} × {h}, {'sombre' if theme == 'dark' else 'clair'})", flush=True)
        browser.close()
    print(f"{len(CAPTURES)} captures refaites : les regarder avant de les committer")


if __name__ == "__main__":
    main()
