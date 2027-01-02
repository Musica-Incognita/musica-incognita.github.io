# CLAUDE.md

Static music discovery site, multilingual (English, Spanish and French today), in two sites from one application: Musica Incognita and, under
`/classical/`, Musica Incognita Classical. This file holds the rules; how things work is in the documents:

| Subject | Document |
|---|---|
| Usage, licences | `README.md` |
| Organisation of the code, build, addresses, map, images, checks | `docs/architecture.md` |
| Data: seed format, conventions, sources, ranking, reports, procedures | `docs/data.md` |
| Interface: tokens, components, pages, mobile, accessibility | `docs/design-system/` |
| Languages, adding one | `docs/languages.md` |
| Classical site | `docs/classical.md` |
| API | `docs/api.md`, `docs/classical-api.md` |
| Rankings to look for | `docs/rankings-wanted.md` |

Keep these documents up to date with the code, **in both languages**: every document exists in English (the reference) and in French:
`docs/X.md` and `docs/fr/X.md` (same tree), `README.md` and `README.fr.md`, `CHANGELOG.md` and `CHANGELOG.fr.md`; except this file and the
skills, in English only.

## Code and build

- Entry point: `python3 scripts/make.py site | check | serve | images | screenshots | data | all` runs the scripts in the right order (rankings before
  MusicBrainz, logo before icons, `og.py` between two builds).
- Edit only the sources in `src/`, never `_site/` (built by `python3 scripts/build.py`, emptied every time, not in git). A new file of code is added to `SCRIPTS`
  (`scripts/common.py`). Keep apart the code of the genealogy (`graph.js`), of the map (`map.js`) and of the families (`families.js`).
- The two sites are a single application, where `isClassical` picks the style and the few differences (the user's choice): a page of the classical site uses the
  main site's markup and classes. `build.py` always builds both; `check.py` tests both.
- The site is always served over http, never opened with `file://` (the user's choice): `python3 scripts/make.py serve`; for the user, `./serve.sh` and `serve.bat`
  (CRLF line endings through `.gitattributes`).
- No indexing by search engines (the user's choice): `robots.txt`, `noindex` on every page, no sitemap.
- API (`scripts/api.py`, `classical_api.py`): increment `VERSION` on any change of format, and keep its page (`apiPage()`) and its document up to date.
- Compact database: a new artist or album field is added to `ART_KEYS` / `ALB_KEYS`, in `build.py` and `main.js`.
- Genealogy: one line per family and subgenre in `data/lineage.txt`, to be added with every new one, `*` before a traditional one.
- Map: run `scripts/worldmap.py` again only if a country of the database is missing from it.
- `scripts/charts.py`: to add a list, a parser that returns `{rank: (artist, album, year)}`, the entry in `lists` in `main()`, then its description in
  `data/chart-lists.json` (name, label, address, expected size, `weight` at 0.5 for a genre or national list; the best-sellers list counts as a normal ranking,
  the user's choice). Credit corrections: `data/chart-fixes.json`.
- `scripts/enrich.py` (MusicBrainz, slow, incremental: run it in the background; stages and variables in `docs/data.md`): a network failure is never cached;
  a wrongly chosen namesake is fixed with `"mbid"` in `data/overrides.json`; `[groupe]` / `[solo]` in the seeds take precedence over MusicBrainz's type.
  By the user's choice, the checking of discographies is limited to niche scenes (`RISKY_SUBS`): do not use `MB_SCOPE=all` without asking, except for the stage
  `mbdisc` (number of studio albums, every artist; incremental runs for new ones).
- ListenBrainz is not used (token required, the user's choice): do not suggest it.
- Albums shown: 1 if the discography has 3 or fewer, 2 for 4 to 6, 3 beyond that or if it is unknown; with 2 or more ranked albums, the ranked ones come first (up
  to `MAX_ALBUMS`). Albums in the aggregate ranking are always kept (`check.py` verifies it).
- Never get around a site that blocks automated access (RateYourMusic, NPR…). All the scripts' requests identify themselves with `USER_AGENT` (`build.py`): a robot
  that says its name, never a browser.

## Data conventions

Details in `docs/data.md` (one file per family, order of blocks and lines = display order). Rules not to forget:

- Composition `nb` only on a clear public statement by the artist; when in doubt, change nothing and report it. Empty composition = not verified, never “male by
  default”: `m` only if verified (MusicBrainz for a person identified with certainty, all members known for a band; `composition()` and `merge_mb()` in
  `build.py`). Only official, lasting members count (a backing singer or a guest does not make a band mixed); a collective whose members change, men and women
  depending on the album, is `fx`. The artist is classified, not the character (virtual band, drag).
- Never a single: “album” means studio album, live album, EP, compilation or soundtrack. An artist known for a single gets the album or EP that contains it,
  otherwise a compilation by the artist; check the type on MusicBrainz (or Discogs) before adding a title.
- Several countries (`GB, LK` in the seeds, both sites): the main one first, the one they are first associated with, usually that of their scene; the others only
  for a proven origin or double culture, confirmed by an independent source, never imported from Wikidata as it is; a band: where it was formed and made its
  career, a single foreign member is not enough. In the code and the API, always a list, `countries`, shown in full with `originF()` or `flagsOf()`; only the most
  represented countries of a subgenre or a repertoire are counted on `countries[0]`.
- Broad rather than deep (the user's aim): as many subgenres and countries as possible, 10 to 15 artists in each; 20 to 25 stays the exception. A catch-all by
  country (“Pop & rock of <country>”) is split into its real scenes.
- Limits set by the user, checked by `build.py` and `check.py`; never change them:

  | Limit | Value | If it is reached |
  |---|---|---|
  | Artists in a subgenre, at most (`SUB_LIMIT`, since 4.3.6; 29 before) | 25: a ceiling, not a target | take less from a ranking or list (`keep_top`, `keep_albums` in `data/chart-lists.json`), or split the subgenre |
  | Artists in a subgenre, at least (`SUB_MIN`, since 4.0.0) | 5 | find artists who really belong to the scene, or merge it with a neighbour |
  | Subgenres in a family, at most (`FAM_LIMIT`, since 4.3.9; 49 before) | 45 | move subgenres to a neighbouring family, or split it |
  | Subgenres and artists in a family, at least (`FAM_MIN`, `FAM_MIN_ARTISTS`, since 4.3.8) | 10 and 100 | fill the family out, or merge it with a neighbour |

- Adding or removing an artist: ask the five questions of `docs/data.md` (“Conventions”: room and contribution, importance, renown, links, worth for discovery) on
  the current database. When in doubt, do not add; remove only if room is needed.
- Every new subgenre, family or ranking has its translation in each `data/i18n/<code>.json`.
- After a rebuild, read `data/reports/build-warnings.txt` (a difference in years that has been examined and kept goes into `data/year-checks.json`, a wrong year is
  fixed in the seed) and check that `data/reports/charts-missing-artists.tsv` stays empty (apart from compilations).

## Interface

- Vanilla JS. Write links as routes (`#/artist/<artist>`) and always navigate with `go()`, never `location.hash`. Old addresses are not redirected (since version
  3: no aliases, no `#/…` links, no `?fem=1`). Names of the parameters in English, same keys as `st`.
- No hard-coded value and no `style` attribute: tokens of the `:root` block of `src/style.css` (`--s-*`, `--t-*`, `--r-*`, `--ctl-h-*`, `--icon-*`, `--check-*`, `--fw-*`,
  `--z-*`); values allowed as they are: `docs/design-system/foundations.md`. Text sizes and width thresholds in `rem`: they follow the text size of the browser.
  Measured heights (`--band-h`, `--sub-h`, `--foot-h`, `--top-h`, `--title-h`, `--stuck-h`) only through the `#dyn` style sheet of `src/app.js`.
- Reuse the components (`.btn`, `.pill`, `.field`, `.card`, `.icon`, floating menus), their sizes (`.sz-xs` to `.sz-xl`), densities (`.dense`, `.airy`) and variants
  (`.solid`, `.quiet`, `.accent`, `.fam`, `.soft`, `.gold`). After a change of style, update `docs/design-system/`.
- Colours: one fixed colour per family (`FAM_COLOR`), through `data-fam`; `--fc` for text and rules, `--fs` for fills under white text, `--f-1` to `--f-4` for
  backgrounds; dark mode through `light-dark()`. A small element that must stand out (button, pill, label…) is always **two levels** above its background, a large
  surface (hovered row) only **one**, in light and dark mode: use `--el`, declared by each surface, never a grey chosen by hand; buttons and pills in light mode are
  white with a `--btn-line` outline (checked by `test_contrast.py`).
- Accessibility (rules in `docs/design-system/foundations.md`, checked by `test_accessibility.py`): everything works with the keyboard, what is hidden is out of its
  reach, the focus is never lost, a button that expands says its state.
- Footer: “Made with ♥ and Claude Code” never changes (`FOOTER` in `check.py`).
- No Google Fonts and no other request to a third party: an extra weight or alphabet is downloaded from the Google Fonts API (CSS2, generic user agent) and added to
  the `@font-face` rules. Site name in Righteous, reduced to its letters: download it again with `text=` if the name changes. Run `scripts/fonts.py` again if `test_languages.py` asks for it.
- Composition icons as SVG (`ICO`), not as Unicode characters (alignment). Twemoji (CC BY 4.0) is credited in an HTML comment and the README, not in the footer.
- After a change of the logo, the fonts or the key figures: `make.py images`. Never an SVG in the manifest (iOS does not read it).
- Languages: every interface text goes through `T('key')` or `T('key', { variables })`, whole sentences with their punctuation, in each `src/i18n/<code>.json` (CLDR plurals, lists
  through `andList()` / `orList()`); fixed HTML texts carry `data-i18n` / `data-i18n-placeholder` / `data-i18n-title` / `data-i18n-aria-label`. No reload when
  switching. Test with `--accept-lang=fr-FR`, `es-ES` and `en-US`.
- No notes and no explanation of the calculation on the aggregate ranking page.

## Tests and checks

- Two levels of checking, always with exit code 0 (the user's rule; the exit code of `check.py` itself, not that of a pipe): **`python3 scripts/check.py --fast`**
  (with the tests related to the change: `--tests <name>…`) before each small, iterative local commit; **`python3 scripts/check.py`**, complete, on the exact commit to
  be pushed, **before any push to GitHub**, and for every release. Any difference in rendering must match the intended change.
- A bug fixed in `build.py` gets a unit test (`tests/`). An interaction bug fixed in the JavaScript gets a test in `tests/browser/`, which must fail without the fix.
- No `__init__.py` in `tests/browser/` (unit test discovery does not go into it). Playwright, version pinned in `tests/browser/requirements.txt`:
  `pip install --user --break-system-packages -r tests/browser/requirements.txt` (to be done again when a system upgrade changes the version of Python), then
  `python3 -m playwright install --only-shell chromium`.
- **Four cases looked at for every delivery** (push or release), on top of `check.py`: Musica Incognita and Musica Incognita Classical, each on desktop (width 1400)
  and on mobile (width 400), the site being served:
  `python3 scripts/chrome.py --virtual-time-budget=4000 --window-size=1400,900 --screenshot=out.png "http://127.0.0.1:8000/artist/the-beatles/"` (`--force-dark-mode` for the
  dark theme). Never launch `chromium --headless` directly: each launch leaves a 2 MB profile in `~/.cache/chromium-headless` (51 GB in ten days); `chrome.py` deletes its own.

## Publishing

- Only place of publication: GitHub Pages (no more claude.ai artifacts, the user's choice). Repository `Musica-Incognita/musica-incognita.github.io` (remote
  `origin`, dedicated SSH key through the host `github-musicaincognita` in `~/.ssh/config`), published at https://musica-incognita.github.io/ by GitHub Actions
  (`.github/workflows/pages.yml`) on every push to `main`. Commits signed Musica-Incognita (GitHub noreply address).
- Version number x.y.z (`site_version()` in `build.py`): x.y = last git tag `vX.Y.0`, z = commits since that tag. x or y only increases by merging a version branch into
  `main`, with an annotated `vX.Y.0` tag on the merge commit. Each tag has its section in both changelogs: visible changes, in brief; what has been published since
  the last tag goes into the “x.y.x” or “Unreleased” section. For every major or minor version, retake the screenshots (`make.py screenshots`).
- Outside a release, no push without agreement. Before the merge, a version branch stays at X.Y.0: on every push of the branch, its tag is moved to its last commit.
  After the merge, the tag no longer moves.

### Releasing

When the user says to release a version (“mets en prod la version…”): follow the `release` skill (`.claude/skills/release/SKILL.md`), in full and in order. The
request counts as agreement for all of these steps:

1. documentation up to date, in English and in French (`README`, `docs/` and `docs/fr/`), and `CLAUDE.md`;
2. `CHANGELOG.md` and `CHANGELOG.fr.md`: the version's section dated and complete;
3. preview images and screenshots retaken (`make.py images`, `make.py screenshots`), then looked at;
4. `check.py` with exit code 0, and both sites looked at on desktop and on mobile;
5. merge into `main` (`--no-ff`), `vX.Y.0` tag on the merge commit, pushed together;
6. online site verified (`scripts/verify_live.py` with exit code 0);
7. only then, version branch deleted, locally and on GitHub.

## User preferences

- **English first**: English is the default language of the site and the reference for the documentation; the French documentation is complete too, updated in the same
  commit (`tests/test_docs.py` checks that both versions exist and have the same structure). The site must stay designed for any number of languages.
- **Code in English**: file and folder names, comments, docstrings, names of functions, classes and variables, tests, messages printed by the scripts, commit and tag
  messages (`tests/test_english.py` flags French coming back). French stays in the content: seeds (language of the names and descriptions) and their syntax
  (`[groupe]`, `compil`, `BO`…), notes in `data/`, translations, French documentation. Commits from before 4.0.0 stay in French.
- **Two sites, one change**: a change made to one site is, as far as possible, applied to and tested on the other one too, unless the user explicitly says otherwise.
  If it makes no sense there (data or page that only one has), say so.
- Commits in English, one per change, after a rebuild.
