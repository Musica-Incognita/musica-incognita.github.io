# How the code is organised

*English · [Français](fr/architecture.md)*

Where things are and how they fit together. Rules to follow when changing them: [CLAUDE.md](../CLAUDE.md); data: [data.md](data.md);
interface: [design-system/](design-system/); texts: [languages.md](languages.md).

## Two sites, one application

`scripts/build.py` always builds both sites in `_site/`, with the same version number: Musica Incognita at the root, Musica Incognita Classical
under `/classical/`. They share the page template, the style sheet and the application; a boolean, `isClassical` (`is_classical` in Python), picks the few differences.

- In `src/index.html` and `src/style.css`, a passage for one site only is tagged `<!--[main]-->…<!--[/main]-->` or `<!--[classical]-->…<!--[/classical]-->`
  (`/*[main]*/…/*[/main]*/` in CSS); `pick()` in `scripts/common.py` removes it for the other.
- `<html class="classical">` redefines the variables of the style sheet (`:root.classical`).
- Interface texts: those of the main site (`src/i18n/`), completed or replaced by `src/i18n/classical/`.
- Files of the classical site only: `data/classical/`, `src/classical.js`, `src/timeline.js`, `src/i18n/classical/`, `src/static/classical/`, `docs/classical*.md`, `tests/**/test_classical*.py`.
- GitHub Pages serves only the `404.html` of the root: under `/classical/`, it shows that of the classical site.

## Sources of the interface

The files of the code are joined in one, `assets/app.js`, in the order of `SCRIPTS` (`scripts/common.py`), then `start()` is called.

| File in `src/` | Content |
|---|---|
| `index.html` | Template of every page: header, filter column, settings, start-up script |
| `style.css` | Whole style of both sites; tokens in `:root` |
| `lang.js` | Choice of the language, written in each page |
| `app.js` | Shared application: languages, addresses, filters, listening, rendering, drawers, settings, search. Its header lists what each site provides |
| `map.js` | World map, shared |
| `main.js` | Main site: reading of the compact database, filters, pages, search index |
| `families.js` | Main site: colour, place on the home page and icon of each family |
| `graph.js` | Main site: genealogy (`/graph/`); its links are in `data/lineage.txt` |
| `classical.js` | Classical site: data, filters, pages, search index |
| `timeline.js` | Classical site: timeline (`/classical/timeline/`) and pages of the movements; they are in `data/classical/movements.txt` |
| `i18n/` | Interface texts, one file per language |
| `static/` | Files copied as they are, same tree as the site: fonts, logo, icons, manifest, preview images |

## What the build writes

- **Pages**: one `index.html` per address, made from the template, with the title, the description and the preview image in English (markers `__TITLE__`, `__OGTITLE__`, `__DESC__`, `__URL__`, `__IMAGE__`,
  `__IMAGEALT__`). The content is drawn by the application. `404.html`: same template, full header, without the filter column (`notFound()`, class `p404`).
- **`assets/app.css` and `assets/app.js`**: the sources without their comments (`scripts/minify.py`: nothing renamed or rewritten, strings and regular expressions copied as they are).
- **`assets/db.js`** (`window.MI_DB`): compact database (`compact()` in `build.py`): artists and subgenres referred to by number, artists and albums as arrays in the order of `ART_KEYS` and `ALB_KEYS`,
  albums of the ranking as references to those of the artist pages, id omitted when it equals `slug(name)`, unused fields removed. `unpack()`, at the top of `src/main.js`, restores the structure of `data/db.json`, which stays
  complete. A new field is added to `ART_KEYS` or `ALB_KEYS`, in both files; `compact()` rejects an unknown field.
- **`assets/i18n/<code>.js`**: one language each, loaded alone.
- **`api/*.json`**: static API ([api.md](api.md)). **`docs/design-system/catalogue.html`**: catalogue of the components.
- **`robots.txt`**: search engines excluded (`SEARCH_BOTS` in `build.py`) without blocking the robots of link previews; every page has `<meta name="robots" content="noindex">`. No sitemap.

The style sheet, the code and the data are requested with `?v=<hash>`; the start-up configuration (`MI_BOOT`) gives their addresses to the page.

## Addresses and state

- The code works with routes: `#/`, `#/family/<family>`, `#/subgenre/<subgenre>`, `#/artist/<artist>`, `#/ranking`, `#/map`, `#/graph`, `#/graph/<family or subgenre>`, `#/about`, `#/api` (classical site: `repertoire`, `work`, `composer`,
  `performer`, `composers`). `route()` reads the current one. The visible address is a real path (`/artist/<artist>/`): `fixLinks()` rewrites the links, `go()` navigates through the history without reloading.
- Filters in the query string: `country`, `comp`, `decade`, `subgenre`, `ranked`, same keys as `st`; `readFilters()` reads them on loading and on every Back or Forward, `saveUrl()` writes them (and the address given when a page is shared).
- Composition: codes of the seeds (`f`, `fx`, `m`, `nb`, `u` for not verified), words in the API.
- Kept in the history entry: the family or subgenre an artist page was reached from (`from`), and a key that gives back the scrolling of its central part (`innerTop`). Kept during the visit: expanded lists (`resOpen`, `opened`), until a filter changes.
- Remembered by the browser (`localStorage`): theme, language, listening service, filter column and home page band collapsed.
- Lists of the filter column: built only when they are opened.

## World map

Background `src/static/assets/world.js` (`window.MI_WORLD`), written by `scripts/worldmap.py` from Natural Earth 50m (public domain): Equal Earth projection, Antarctica removed, microstates as dots, areas without an ISO code joined to a country
(`PART_OF`: Somaliland, Northern Cyprus). Loaded on the first visit to the map. Run the script again only if a country of the database is missing from it.

## Images

- Logo: vinyl record with a colour wheel as its label, `scripts/logo.py` → `src/static/assets/logo.svg`. Icons: `scripts/icons.py`, in PNG; opaque background for iOS and for the maskable icon (otherwise iOS shows a plain letter; it does not read an SVG in the manifest).
- Link previews (1200 × 630): `scripts/og.py`, one general image and one per family, used by its subgenres and artists. The figures drawn are kept in `data/og-figures.json`: `check.py` fails if they are no longer those of the database (a warning in GitHub Actions).
- Flags: emoji drawn by the Twemoji font (`TwemojiCountryFlags.woff2`). Fonts: self-hosted; the `*-letters.woff2` files hold only the extended Latin letters that the sites use (`scripts/fonts.py`), each letter announced by one file only.

## Checks

| Command | Content |
|---|---|
| `python3 scripts/check.py --fast` | About 1 minute: static checks, unit tests, a few pages, essential interface tests, plus those given by `--tests <name>…` |
| `python3 scripts/check.py` | Complete, 7 to 10 minutes: every interface test, DOM and screenshots compared to the pixel with `--ref` (HEAD by default; skipped when everything is committed), compact database, pages served as on GitHub Pages |
| `python3 -m unittest discover -s tests` | Unit tests: seeds, ranking, compact database, API, caches, documentation |
| `python3 -m unittest discover -s tests/browser` | Interface tests (Playwright): navigation, filters, search, languages, theme, mobile, map, contrast, accessibility (axe-core, copied in `axe.min.js`) |
| `python3 scripts/verify_live.py` | After a publication: version and main pages of the public site |

GitHub Actions runs the static checks and the interface tests on `main`, on the version branches (`v*`) and on pull requests; only `main` is published.
