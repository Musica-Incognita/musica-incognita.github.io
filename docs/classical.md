# Musica Incognita Classical

*English · [Français](fr/classical.md)*

The classical part of [Musica Incognita](https://musica-incognita.github.io/), served under `/classical/`: composer → work → recommended
recordings. Static site, no framework, in English, Spanish and French. Since version 4 it is part of the main repository: one
build, one version number, one publication. The page template, the style, the application and the scripts are shared. What is its own: its data (`data/classical/`), its pages (`src/classical.js`), its interface texts (`src/i18n/classical/`), its logo and images (`src/static/classical/`).

## Running it

From the root of the repository, as for the main site ([README](../README.md#development)): `./serve.sh`, then
http://127.0.0.1:8000/classical/. Theme, language and streaming service are shared by both sites.

| Command (from the root) | Effect |
|---|---|
| `python3 scripts/make.py site` | builds both sites (`_site/`, `_site/classical/`) |
| `python3 scripts/make.py check` | builds and checks both sites |
| `python3 scripts/make.py images` | makes the icons and the link preview images of both sites again (after a change of a logo or the fonts) |

## Interface

Same display rules as the main site (its design system: [design-system/](design-system/README.md)), in this site's colours. The page template
and the style are the main site's (`src/index.html`, `src/style.css`): the colours are variables under `:root.classical`, and the components that exist only here (lists of works, versions,
tabs of the home page, list of composers) are in its `/*[classical]*/` passages. Intended differences: a plain rule, in the colour of the ensemble or burgundy, replaces the multicoloured one, the gradient of the fields goes from burgundy to beige, works stay as rows (not cards) on mobile.

Also different, because of the data: no album ranking (the list of composers takes its place in the header), filters by period, length and repertoire, “Listen” button reduced to its icon in
narrow lists. The pages are in `src/classical.js`, the rest of the application (navigation, filters, search, settings, map) is the main site's, `src/app.js` and `src/map.js`. The map's background (`world.js`), the language selection (`lang.js`) and the fonts, except Pinyon Script, are the main site's files.

Composer page: the works to start with first, then by year; from 7 works upwards, only 5 are shown (`TOP.composer`). “Where to start”, at the bottom of the home page: exactly three full lines at every width, without a button (`fillPills()`).

Timeline `#/timeline` (`/classical/timeline/`), trial of 4.4: code in `src/timeline.js`, movements in `data/classical/movements.txt`, button in the header to the right of the map, like the main site's graph. One drawing (SVG), time from top to bottom: on the left the periods and the years, always visible, then each
movement as a block (`.tl-m`) that fills its whole duration, in the colour of its period (full in the heading and the line on the left, light behind the text) and its notable composers as pills (first names as initials, `initials()` in `scripts/classical.py`). Movements of the same time stand side by side, never overlapping (`timeColumns()`): six at most at any time, so that the drawing fits a desktop page (tested); on a narrow screen the frame scrolls sideways. The scale stretches where
the texts need room (`timeHeights()`). On the home page, the tiles by ensemble list the repertoires, those by period the movements; the title of a period opens the timeline there. A title opens the page of the movement (`#/movement/<id>`): all its composers, their works of those years and the repertoires of these works (the page of a repertoire lists its movements in the same way); the page of a composer links to it. The periods have the dates of the whole site (`ERA_YEARS`). The buttons above, all the same size and in the colour of their period, scroll to it and stay under the header (on mobile, on one line that scrolls sideways, instead of the title); the filters apply.

## Screenshots

Retaken with the main site's, by `python3 scripts/make.py screenshots` (list in `scripts/screenshots.py`).

![Musica Incognita Classical home page](screenshots/classical-home-en.png)

Desktop:

| Home page, dark theme | Ensemble | Repertoire |
|---|---|---|
| ![](screenshots/classical-home-dark.png) | ![](screenshots/classical-family.png) | ![](screenshots/classical-repertoire.png) |

| Work | Composer | List of composers |
|---|---|---|
| ![](screenshots/classical-work.png) | ![](screenshots/classical-composer.png) | ![](screenshots/classical-composers.png) |

Mobile:

| Home page | Filters | Repertoire | Work |
|---|---|---|---|
| ![](screenshots/classical-mobile-home.png) | ![](screenshots/classical-mobile-filter-drawer.png) | ![](screenshots/classical-mobile-repertoire.png) | ![](screenshots/classical-mobile-work.png) |

## API

The data is also published as read-only JSON: [classical-api.md](classical-api.md).

## Data

One file per ensemble in `data/classical/seeds/`, in French; a family is an ensemble, a repertoire is an ensemble and a period.

```
# FAMILY Chœur & sacré | choral-sacred
## Messes & requiems classiques | classical-masses-requiems | classical | Description.
Wolfgang Amadeus Mozart | Requiem en ré mineur | K. 626 | 1791 | 50 | +
- Charles Mackerras, Scottish Chamber Orchestra | Linn Records | 2003 | version: Levin
~ Levin (1991) | What sets this version apart.
```

| Line | Meaning |
|---|---|
| `##` | repertoire: name, id, period (`medieval`, `renaissance`, `baroque`, `classical`, `romantic`, `modern`, `contemporary`), description |
| no mark | work: composer, title, catalogue, year, length in minutes, `+` if good to start with |
| `-` | recording: performers (the main one first), label, year of first release, options `period` (period instruments), `version: …` |
| `~` | version or completion of the work |

- Composers are declared in `data/classical/seeds/00_composers.txt` (country, composition, dates, other spellings for the search). Several countries: `DE, GB`, the main one first, same rules as on the main site (`docs/data.md`). `c1450`, for a composer or a work, means an approximate date.
- English and Spanish titles and descriptions: `data/classical/i18n/`; titles that stay the same everywhere: `same-titles.json`. Generic titles (“Symphonie n° 3”, “Concerto pour violon en ré mineur”) are translated by rule (`scripts/classical_titles.py`), nicknames through `nicknames.json`. The build
  fails if a translation is missing.
- About ten works per repertoire, 29 at most; about ten per composer over the whole site, 12 at most (`COMPOSER_LIMIT` in `scripts/classical.py`); one to four recordings per work, two where possible for those that are good to start with. Each work of a cycle has its own page, unless the
  cycle is played as a whole (song cycles, preludes).
- `data/classical/movements.txt`: movements of the timeline, `## name | id | period | start-end | description`, then their notable composers on one line, four at most (`MOVEMENT_LIMIT`), each one once in the whole file, and never more than six movements at the same time; a `+` line: other composers, on the page of the movement only; translations in `data/classical/i18n/` (`movements`).
- `data/classical/repertoires-plan.txt`: the planned repertoires, with those already filled (✓).
- `scripts/classical_awards.py` gathers the critics' awards listed by Wikipedia (help for choosing recordings); `scripts/classical_recordings.py` (slow)
  compares the recordings with MusicBrainz.
- `scripts/classical_wikipedia.py` finds each composer's Wikipedia article (through Wikidata, comparing the dates of birth and death) and writes `data/classical/wikipedia.json`: run it again after adding one.
- `data/classical/reports/recordings-to-check.txt`: recordings whose year or existence MusicBrainz did not confirm; `recordings-confirmed.txt`: those found elsewhere, confirmed by hand, not reported again.

## Licences

Code: MIT ([LICENSE](../LICENSE)). Editorial content: CC BY 4.0. Fonts Archivo, Inter, Righteous and Pinyon Script, and the treble clef of the
logo (from Bravura): SIL OFL 1.1. Flags: Twemoji, CC BY 4.0.
Details: [LICENSE-DATA.md](../LICENSE-DATA.md). Map background: Natural Earth, public domain.
