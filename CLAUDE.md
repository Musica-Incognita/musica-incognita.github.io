# CLAUDE.md

Static music discovery site, multilingual (English, Spanish and French today). Usage: README.md; data (seed format,
conventions, sources, ranking, reports, procedures): `docs/data.md`; interface: `docs/design-system/`;
languages: `docs/languages.md`; new rankings to look for: `docs/rankings-wanted.md`.
Keep these documents up to date with the code, **in both languages**: every document exists in English (the reference) and in
French: `docs/X.md` and `docs/fr/X.md` (same tree), `README.md` and `README.fr.md`, `CHANGELOG.md` and `CHANGELOG.fr.md`; except this file and the skills, in English only (see “User preferences”).

## Pipeline

- Entry point: `python3 scripts/make.py site | check | serve | images | screenshots | data | all` runs the scripts in
  the right order (rankings before MusicBrainz, logo before icons, `og.py` between two builds). Each script
  can still be used on its own.
- Interface: edit only `src/index.html` (structure), `src/style.css` (style), `src/app.js` (application shared by both sites), `src/main.js`
  (pages of the main site) and `src/classical.js` (pages of the classical site).
  `python3 scripts/build.py` builds both sites in `_site/` (not in git, emptied every time): copy of
  `src/static/` (fonts, logo, icons, manifest, preview image, favicon: same tree as the site), `index.html`
  (light page: `/*__CSS__*/` becomes `/assets/app.css?v=<hash>`, `/*__BOOT__*/` the start-up configuration
  (languages, database and code, each with `?v=<hash>`), `/*__LANGJS__*/` the language selection script `src/lang.js`),
  `assets/app.css`, `assets/app.js` (`app.js` then `main.js`, `common.script()`), both without comments (`scripts/minify.py`), `assets/db.js` (`window.MI_DB = {…}`), `assets/i18n/<code>.js` (one
  language each), `404.html` (`write_site()` in `common.py`, same
  template; `notFound()` in `app.js`, class `p404`: full header, without the filter column) and the catalogue `docs/design-system/catalogue.html` (`scripts/catalogue.py`).
  `src/index.html` is the template of every page: `pages()` in `build.py` writes one page per address
  (home page, `/family/<family>/`, `/subgenre/<subgenre>/`, `/artist/<artist>/`, `/ranking/`, `/map/`, `/about/`, `/api/`: about 6,600)
  with title, description and preview image in the default language, English (markers `__TITLE__`, `__OGTITLE__`, `__DESC__`, `__URL__`,
  `__IMAGE__`, `__IMAGEALT__`; absolute paths everywhere), plus `robots.txt`.
  No indexing by search engines (the user's choice): `robots.txt` excludes their robots
  (`SEARCH_BOTS` in `build.py`) without blocking link preview robots, and every page carries
  `<meta name="robots" content="noindex">`. No sitemap. Read-only static API: `_site/api/*.json`
  (`scripts/api.py`, format in `docs/api.md`; increment `VERSION` on any change of format), presented by
  the `#/api` page (`apiPage()`, served on `/api/` next to the files; keep it up to date with the format). The site is always served over http, never opened with
  `file://` (the user's choice): locally, `python3 scripts/make.py serve`, which serves it like GitHub Pages
  (`scripts/server.py`: real addresses, `404.html`, fixed MIME types; also used by `check.py` and `og.py`).
  For the user, `./serve.sh` (Linux, macOS) and `serve.bat` (Windows, CRLF line endings through `.gitattributes`)
  at the root do the same and open the browser (`serve --open`). Classic scripts,
  database built into `assets/db.js`.
- Classical music site (since version 4; `docs/classical.md`), served under `/classical/`. `scripts/build.py` always builds
  both sites, with one version number; `check.py` tests both. They are a single application, where an
  `isClassical` boolean picks the style and the few differences (the user's choice). Shared: the page template (`src/index.html`),
  the application (`src/app.js`: `isClassical` for the few differences; its header lists what each site provides in `src/main.js` or `src/classical.js`) and the whole style (`src/style.css`; a page of the classical site uses the main site's markup and classes), through `scripts/common.py` (`is_classical`): `<html class="classical">`
  redefines the variables (`:root.classical`), and a passage for one site only is tagged `<!--[main]-->…<!--[/main]-->` or
  `<!--[classical]-->…` (`/*[main]*/…/*[/main]*/` in CSS). Interface texts: the main site's (`src/i18n/`), completed or replaced by
  `src/i18n/classical/`. Scripts: `common.write_site()`
  writes each site, `build.py` calls it for both, with the data and pages of `scripts/classical.py` and the API of `classical_api.py`; `icons.py` and `og.py` draw the images of both. Its own files: `data/classical/`,
  `src/classical.js`, `src/i18n/classical/`, `src/static/classical/` (logo, icons), `docs/classical*.md`, `tests/**/test_classical*.py`. GitHub Pages serves only the root `404.html`: under `/classical/`, it displays the classical site's.
- Genealogy (`#/graph`, since 4.1, main site only): `src/graph.js` (added after `main.js` by `common.script()`), links in `data/lineage.txt`
  (`read_lineage()` in `build.py`: one line per family and subgenre, to be added with every new one, `*` before a traditional one). Keep its code apart, in that file.
- World map (`#/map`, `mapPage()` / `buildMap()` in `src/app.js`): background `src/static/assets/world.js`
  (`window.MI_WORLD`, versioned) written by `scripts/worldmap.py` from Natural Earth 50m (public domain, cache
  `data/cache/raw/naturalearth/` not in git), Equal Earth projection, Antarctica removed, micro-states as dots, areas without an ISO code joined to a country (`PART_OF`: Somaliland, Northern Cyprus). To be run again
  only if a country in the database is missing from the map; `app.js` requests it with `?v=<hash>` (`MI_BOOT.world`, `common.world_url()`
  replaced by `build.py`). Zoom with Ctrl + wheel (the wheel alone scrolls the page), countries with the keyboard (one Tab stop, then arrows, a letter, Enter).
- The built-in database is compact (`compact()` in `build.py`: artists and subgenres referred to by number,
  artists and albums as arrays in the order of `ART_KEYS` / `ALB_KEYS`, albums of the ranking as references to those of the artist pages, artist id omitted when it equals
  `slug(name)` (same computation in JS), fields the page does not use removed); `unpack()` at the top of `src/main.js` restores the structure of `data/db.json`,
  which stays complete. A new artist or album field is added to `ART_KEYS` / `ALB_KEYS` (in `build.py` and `main.js`); `compact()` rejects an unknown field.
- `scripts/build.py`: reads `data/seeds/*.txt`, the MusicBrainz caches and `data/cache/charts.json`,
  attaches ranked albums to artist pages, computes the aggregate ranking, limits the albums (`MAX_ALBUMS`), writes
  `data/db.json` (not in git), the reports in `data/reports/` and the site. Fast (a few seconds), no network.
- `scripts/charts.py`: downloads and reads the rankings (cache in `data/cache/raw/charts/`, not in git), writes
  `data/cache/charts.json`; `build.py` attaches its entries to the artist pages (`aggregate_charts`). To add a list: a parser that returns `{rank: (artist, album, year)}`,
  the entry in `lists` in `main()`, then its description in `data/chart-lists.json` (one entry per ranking: name,
  label, address, expected size, `weight` at 0.5 for a genre or national list; the best-sellers list
  counts as a normal ranking, the user's choice). Credit corrections: `data/chart-fixes.json`.
- `scripts/enrich.py`: MusicBrainz (slow: rate limit, many 503s; `MB_GAP`, `MB_SCOPE`). Stages:
  `mb mbrg export mbdisc life members wiki family` (`life`: year of death or split, `data/cache/life.json`; `members`: band members, MusicBrainz relationships, one request per band; `family`: family links, Wikidata, after `wiki`; `wiki`: the artists' Wikipedia articles through Wikidata, after `export`,
  SPARQL requests by POST; `data/cache/wikidata.json`, then, for artists with no item linked by their MBID,
  search by exact article title: `data/cache/wikidata-names.json`; served by language in `assets/i18n/<code>.js`;
  Wikidata's sex or gender fills in an empty composition: `wiki_composition()` in `build.py`). A network failure raises `NetworkError` and is never cached (only an answer or a
  404 is); `--retry-empty` requests the empty entries again. A wrongly chosen namesake is fixed with `"mbid"`
  (id set by hand, or `null`) in `data/overrides.json`; `[groupe]` / `[solo]` in the seeds take precedence over MusicBrainz's
  type. ListenBrainz is not used (token required, the user's choice): do not suggest it. Run it in the background; it is incremental.
  `mbdisc` counts each artist's studio albums (`data/cache/raw/mb_disc.json`, run on every artist
  with the user's agreement, `MB_SCOPE=all` for this stage; finished on 2026-12-10: every identified artist is counted; incremental runs for new ones): `build.py` shows 1 album if the discography has 3 or fewer, 2 for 4 to 6,
  3 beyond that or if it is unknown; with 2 or more ranked albums, the ranked albums come first (up to `MAX_ALBUMS`).
  Albums in the aggregate ranking are always kept, even beyond that (`check.py` verifies it).
  By the user's choice, the checking of discographies is limited to niche scenes (`RISKY_SUBS`):
  do not use `MB_SCOPE=all` without asking.

## Data conventions

Details in `docs/data.md` (seed format: one file per family, order of blocks and lines = display order;
where the artists come from, supporting files, procedures). Rules not to forget:

- Composition `nb` only on a clear public statement by the artist; when in doubt, change nothing and
  report it. Empty composition = not verified, never “male by default”: `m` only if verified (MusicBrainz
  for a person identified with certainty, all members known for a band; `composition()` and `merge_mb()` in `build.py`). Only
  official, lasting members count (a backing singer or a guest does not make a band mixed); a collective whose members
  change, men and women depending on the album, is `fx`. The artist is classified, not the character (virtual band, drag).
- Never a single: “album” means studio album, live album, EP, compilation or soundtrack. An artist known for a
  single gets the album or EP that contains it, otherwise a compilation by the artist; check the type on MusicBrainz
  (or Discogs) before adding a title.
- Several countries (`GB, LK` in the seeds, both sites; since 4.2.0): the main one first, the one they are first associated with, usually that of their scene; the others only for a proven
  origin or double culture, confirmed by an independent source, never imported from Wikidata as it is; a band: where it was formed and made its career, a single foreign member is not enough (rules: `docs/data.md`). In the code and the API, always a list, `countries`, shown
  in full with `originF()` or `flagsOf()`; only the most represented countries of a subgenre or a repertoire are counted on `countries[0]`.
- Broad rather than deep (the user's aim): as many subgenres and countries as possible, 10 to 15 artists in each; 20 to 25
  stays the exception. A catch-all by country (“Pop & rock of <country>”) is split into its real scenes.
- Every subgenre MUST have at most 29 artists: a ceiling, not a target (the user's rule, since 3.4.0; `SUB_LIMIT` in `build.py`, `check.py` fails
  otherwise): limit what is taken from a ranking or list (`keep_top`, `keep_albums` in `data/chart-lists.json`), or split a
  subgenre that grows too big. Never raise the limit.
- Every subgenre MUST have at least 5 artists (the user's rule, since 4.0.0; `SUB_MIN` in `build.py`, `check.py` fails otherwise): find
  artists who really belong to the scene, or merge it with a neighbour. Never lower the limit.
- Every family MUST have at most 49 subgenres (the user's rule, since 3.5.0; `FAM_LIMIT` in `build.py`, `check.py` fails otherwise): move subgenres to a
  neighbouring family, or split it. Never raise the limit.
- Adding or removing an artist: ask the five questions of `docs/data.md` (“Conventions”: room and contribution, importance,
  renown, links, worth for discovery) on the current database. When in doubt, do not add; remove only if room is needed.
- Every new subgenre, family or ranking has its translation in each `data/i18n/<code>.json`.
- After a rebuild, read `data/reports/build-warnings.txt` (a difference in years that has been examined and kept goes into
  `data/year-checks.json`, a wrong year is fixed in the seed) and check that
  `data/reports/charts-missing-artists.tsv` stays empty (apart from compilations).
- Never get around a site that blocks automated access (RateYourMusic, NPR…). All the scripts' requests
  identify themselves with `USER_AGENT` (`build.py`): a robot that says its name, never a browser.

## Interface

- Vanilla JS. The code works with routes `#/`, `#/family/<family>`, `#/subgenre/<subgenre>`, `#/artist/<artist>`,
  `#/ranking`, `#/map`, `#/graph`, `#/graph/<family or subgenre>`, `#/about`, `#/api` (`route()`), and writes its links that way. The visible address is a real path
  (`/artist/<artist>/`): `fixLinks()` rewrites the links, `go()` navigates through the history without reloading. Old
  addresses are not redirected (version 3: no aliases, no `#/…` links, no `?fem=1`). Always navigate with `go()`, never `location.hash`.
  Filters in the query string (`country`, `comp`, `decade`, `subgenre`, `ranked`: English names, same keys as `st`; version 3), read again by `readFilters()` on
  load and on every Back / Forward; `?lang=` stays there if it was present (`saveUrl()`). Composition: seed codes everywhere (`f`, `fx`, `m`, `nb`, `u` = not verified;
  `comp` field), as words in the API.
- One fixed colour per family (`FAM_COLOR`: oklch hue, or black/burgundy/brown/denim/olive/petrol/grey tone, one range per home page column) carried over to its pages; dark mode through `light-dark()`. `--fc` for
  text and rules, `--fs` for fills under white text, `--f-1` to `--f-4` for backgrounds.
- Colour scales: greys `--g-0` to `--g-7` (0 to 4: backgrounds; 5: button outline; 6: field outline; 7: secondary text), families `--f-1` to `--f-4`, gold `--gold-2` and `--gold-3`, same lightness at the same level. A small element that must stand out (button, pill, label…) is always **two levels** above its background, a large surface (hovered row) only **one**, in light and dark mode: use `--el`, declared by each surface, never a grey chosen by hand; buttons and pills in light mode are white with a `--btn-line` outline (`docs/design-system/foundations.md`; checked by `test_contrast.py`).
- Design system: described in `docs/design-system/` (foundations, components, pages, web, mobile, findings,
  screenshots): update it after a change of style. Family colours: `data-fam` attribute (generated style sheet). Only measured values: `--band-h`, `--sub-h`, `--foot-h`, `--top-h`, `--title-h` and `--stuck-h` (heights of the band, its subtitle, the footer, the header, the title of the ranking and the map, and what is stuck at the top, written as `:root` tokens in the `#dyn` style sheet by `src/app.js`). Tokens are the CSS variables of the `:root` block of `src/style.css`. No hard-coded value and no
  `style` attribute: scales `--s-*` (4px steps), `--t-*` (rem: they follow the text size of the browser, like the width thresholds of the media queries), `--r-sm/md/lg/pill`, `--ctl-h-*`, `--icon-*`, `--check-*`,
  weights `--fw-*`, stacking `--z-*` (values allowed as they are: `docs/design-system/foundations.md`).
  Reuse the components (`.btn`, `.pill`, `.field`, `.card`, `.icon`, floating menus) with the size modifiers
  `.sz-xs` to `.sz-xl` (on the component or a container), the density ones `.dense`/`.airy` and the variants
  (`.solid`, `.quiet`, `.accent`, `.fam`, `.soft`, `.gold`); see `docs/design-system/components.md`. Catalogue of
  every component: `_site/docs/design-system/catalogue.html` (built by `build.py`).
- Logo: vinyl record with a colour-wheel label (token `--logo`, also in front of the site title), `scripts/logo.py` -> `src/static/assets/logo.svg`;
  `scripts/icons.py` derives the icons from it (in `src/static/`): `assets/logo-32/192/512.png` and `favicon.ico`
  (transparent), `apple-touch-icon.png` at the root and `assets/icon-maskable-512.png` (opaque background: otherwise iOS shows a plain
  letter; never an SVG in the manifest, iOS does not read it). Links and manifest (`assets/site.webmanifest`) in
  `src/index.html`.
- Sharing: Open Graph tags of the `src/index.html` template, filled in per page; images (1200 x 630) generated by
  `scripts/og.py` (after `build.py`): `src/static/assets/og.png` (general) and `og/<family>.png` (one per family,
  used by its subgenres and artists)
  (to be run again after a change of the logo, the fonts or the key figures: `make.py images`). `og.py` records the
  figures drawn in `data/og-figures.json`; `check.py` fails locally if they are no longer those of the database
  (a simple warning in CI). Tab title per page in `render()`.
- “About” page (`#/about`, `aboutPage()`): sources, addresses of the rankings (`url` of each entry in
  `data/chart-lists.json`), licenses. Repository licenses: `LICENSE` (MIT, code)
  and `LICENSE-DATA.md` (CC BY 4.0, editorial content).
- Archivo and Inter fonts self-hosted, plus Righteous for the site name only (`--brand-font`, reduced to the letters
  of “Musica Incognita”: download again with `text=` if the name changes) (`src/static/assets/fonts/*.woff2`, `@font-face` at the top of `src/style.css`,
  OFL license): no Google Fonts and no other request to a third party. An extra weight or alphabet is
  downloaded from the Google Fonts API (CSS2, generic user agent) and added to the `@font-face` rules. `*-letters.woff2`: the few extended
  Latin letters that the sites use, drawn from the complete files by `scripts/fonts.py` (to be run again if `test_languages.py` asks for it); each letter is announced by one file only.
- Version number x.y.z in the “Settings” drawer (`#setver`), computed by `site_version()`
  in `build.py` (`stats.version`): x.y = last git tag `vX.Y.0` (v1.0.0 = move to GitHub Pages), z = commits
  since that tag. x or y only increases by merging a version branch into `main`, with an annotated `vX.Y.0` tag
  on the merge commit (see “Releasing”).
  Each tag has its section in `CHANGELOG.md` (English) and `CHANGELOG.fr.md` (French): visible changes, in
  brief; what has been published since the last tag goes into the “x.y.x” or “Unreleased” section.
  For every major or minor version (x or y changes, not z): retake, with `make.py screenshots`, the screenshots in `docs/design-system/screenshots/` and
  `docs/screenshots/` (same pages, sizes and themes; list in `docs/design-system/README.md`).
- Composition icons as SVG (`ICO`), not as Unicode characters (alignment).
- Flags: country emoji drawn by the font `src/static/assets/fonts/TwemojiCountryFlags.woff2` (Twemoji, CC BY 4.0, credited
  in an HTML comment and the README, not in the footer), loaded by the `@font-face` in `src/style.css`
  (`url(/assets/fonts/…)`, the same for both sites). `countryF(c)` returns
  the HTML flag + name.
- Languages (details and adding a language: `docs/languages.md`): every interface text goes through `T('key')` or
  `T('key', { variables })`, texts in `src/i18n/<code>.json` (one language per file, CLDR plurals, whole sentences,
  lists through `andList()` / `orList()`); fixed HTML texts carry `data-i18n` / `data-i18n-placeholder` /
  `data-i18n-title` / `data-i18n-aria-label`. Data (families, subgenres, countries, rankings) is translated
  in `data/i18n/<code>.json` (French is the language of the seeds); `applyLang()` replaces `name`/`desc` in place,
  the original is kept in `.src`. Only the chosen language is loaded (`assets/i18n/<code>.js`), the others when switching.
  Language (`src/lang.js`): `?lang=`, otherwise `localStorage` (`mi-lang`), otherwise the browser, otherwise the default language (English). No reload when switching.
  Every new text or subgenre must have its translation in each language (`check.py` verifies it). Test with
  `--accept-lang=fr-FR`, `es-ES` and `en-US`.
- Unit tests: `tests/` (reading of the seeds, aggregate ranking, albums shown, compact database, API, cache of
  `enrich.py`, tidy data, Chromium launches, documentation in two languages), run
  by `check.py` (also in CI) or on their own: `python3 -m unittest discover -s tests`. A bug fixed in `build.py`
  gets a test there.
- Interface tests: `tests/browser/` (Playwright, `unittest`; shared tools in `shared.py`: site served by
  `scripts/server.py`, fresh page for each test, failure on any JavaScript error). Navigation and history, old links leading to 404,
  filters, multiple-choice lists, search (ARIA), languages (loading, plurals), theme, “Listen” button, mobile drawer, filter column, world map, contrast (light and dark), accessibility (`test_accessibility.py`: axe-core, copied in `axe.min.js`, keyboard, large text, high contrast; rules in `docs/design-system/foundations.md`). No `__init__.py`:
  unit test discovery does not go into it. Run by `check.py` and by GitHub Actions before every
  publication (a failure blocks publication), several at a time (`python3 scripts/check.py --interface`, site built beforehand), or one by one:
  `python3 -m unittest discover -s tests/browser`. Version pinned in `tests/browser/requirements.txt`; local installation:
  `pip install --user --break-system-packages -r tests/browser/requirements.txt` (Linux Mint's protected Python; to be done again when a system upgrade changes the version of Python),
  then `python3 -m playwright install --only-shell chromium`. An interaction bug fixed in the JavaScript code gets a
  test there, which must fail without the fix.
- Two levels of checking, always with exit code 0 (the user's rule): **`python3 scripts/check.py --fast`** (about 1 minute; a few pages, essential
  interface tests, plus those related to the change with `--tests <name>…`) before each small, iterative local commit; **`python3 scripts/check.py`**, complete (about
  7 minutes), on the exact commit to be pushed, **before any push to GitHub**, and for every release.
- The complete check (rebuilds the site; unit and interface tests; static checks of tokens, hard-coded
  values, `style` attributes, footer; interface translations; files requested by the pages; DOM and screenshots compared pixel by pixel with
  `--ref` = HEAD by default, to the pixel, changed colours listed, skipped when everything is committed; JavaScript errors and risky addresses;
  `unpack()` compared with `data/db.json` in Chromium; pages served as on GitHub Pages). Any
  difference in rendering must match the intended change. `--static` without Chromium; `--no-build` if the site is already built.
- Check visually with headless Chromium, the site being served (`python3 scripts/make.py serve`, in the background):
  `python3 scripts/chrome.py --virtual-time-budget=4000 --window-size=1400,900 --screenshot=out.png "http://127.0.0.1:8000/artist/the-beatles/"`
  (width 400 for mobile, `--force-dark-mode` for the dark theme). Never launch `chromium --headless` directly: each launch
  leaves a 2 MB profile in `~/.cache/chromium-headless` (51 GB in ten days); `chrome.run()` in `scripts/chrome.py` deletes its own.

## Publishing

- Only place of publication: GitHub Pages (no more claude.ai artifacts, the user's choice). Repository `Musica-Incognita/musica-incognita.github.io` (remote `origin`, dedicated SSH key through the host
  `github-musicaincognita` in `~/.ssh/config`), published at https://musica-incognita.github.io/ by
  GitHub Actions (`.github/workflows/pages.yml`: `build.py`, `check.py --static`, `check.py --interface`, publication of `_site/`) on every
  push to `main` (same checks, without publication, on version branches and pull requests). The built site is not versioned: commit the sources, then `git push`. Commits signed Musica-Incognita (GitHub noreply address).

### Releasing

When the user says to release a version (“mets en prod la version…”): follow the `release` skill
(`.claude/skills/release/SKILL.md`), in full and in order. The request counts as agreement for all of these steps:

1. documentation up to date, in English and in French (`README`, `docs/` and `docs/fr/`), and `CLAUDE.md`;
2. `CHANGELOG.md` and `CHANGELOG.fr.md`: the version's section dated and complete;
3. preview images and screenshots retaken (`make.py images`, `make.py screenshots`), then looked at;
4. `check.py` with exit code 0, and both sites looked at on desktop and on mobile;
5. merge into `main` (`--no-ff`), `vX.Y.0` tag on the merge commit, pushed together;
6. online site verified (`scripts/verify_live.py` with exit code 0);
7. only then, version branch deleted, locally and on GitHub.

Outside a release, no push without agreement. Before the merge, a version branch stays at X.Y.0: on every push of the
branch, its tag is moved to its last commit. After the merge, the tag no longer moves.

## User preferences

- **English first**: English is the default language of the site and the reference for the documentation, which also exists
  in full in French (`docs/fr/`, same tree as `docs/`; `README.fr.md` and `CHANGELOG.fr.md` at the root), updated in the same commit (`tests/test_docs.py` checks that both versions exist and have the
  same structure). The rules (this file) and the skills, read by Claude and not by visitors, are in English only.
- **Code in English**: file and folder names, comments, docstrings, names of functions, classes and variables, tests, messages printed by the
  scripts, commit and tag messages (`tests/test_english.py` flags French coming back). French stays in the content: seeds (language of the names and descriptions) and their
  syntax (`[groupe]`, `compil`, `BO`…), notes in `data/`, translations, French documentation. Commits from before 4.0.0 stay in French.
- Multilingual interface (English by default, Spanish, French; other languages planned), the site must stay designed for X languages. No notes and no explanation of the calculation on the aggregate ranking page.
- **Two sites, one change**: a change made to one site (Musica Incognita or Musica Incognita Classical) is, as far as possible,
  applied to and tested on the other one too, unless the user explicitly says otherwise. If it makes no sense there (data or page that only one has), say so.
- **Four cases tested for every delivery** (push or release): Musica Incognita and Musica Incognita Classical, each on desktop (width 1400)
  and on mobile (width 400). Look at the changed pages in all four, on top of `check.py`.
- Commits in English, one per change, after a rebuild.
