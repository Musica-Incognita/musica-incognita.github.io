# Musica Incognita Classical

*English · [Français](README.fr.md)*

Sister site of [Musica Incognita](https://musica-incognita.github.io/) for classical music: composer → work → recommended
recordings. Static site, no framework, in English, Spanish and French. Not published yet; planned address:
`https://musica-incognita.github.io/classical/` (GitHub repository `musica-incognita-classical`; GitHub Pages would use the repository name as the address: for `/classical/`, the main site's publication will have to include this one).

## Running it

`./serve.sh` builds the site and opens http://127.0.0.1:8001/classical/ (`./serve.sh 8090` for another port). If
`../musica-incognita` is built, the main site is served at the root, as online: theme, language and streaming service are shared.

| Command | Effect |
|---|---|
| `python3 scripts/make.py site` | builds `_site/` (no network) |
| `python3 scripts/make.py check` | builds, then runs the unit and interface tests |
| `python3 scripts/make.py serve [port] [--open]` | builds and serves |
| `python3 scripts/images.py` | makes the icons and the link preview image again (after a change of the logo or the fonts) |

## Interface

Same display rules as the main site (its design system: `docs/design-system/` in `musica-incognita`), in this site's colours. A rule that changes there must be carried
over here. Intended differences: a plain rule, in the colour of the ensemble or burgundy, replaces the multicoloured one, the gradient of the fields goes from burgundy to beige, works stay as rows (not cards) on mobile.

Also different, because of the data: no album ranking (the list of composers takes its place in the header), filters by period, length and repertoire, “Listen” button reduced to its icon in
narrow lists. The world map (`/map/`) reuses the main site's code and its background `src/static/assets/world.js`, written there by `scripts/worldmap.py`: copy it again if it changes.

## API

The data is also published as read-only JSON: [docs/api.md](docs/api.md).

## Data

One file per ensemble in `data/seeds/`, in French; a family is an ensemble, a repertoire is an ensemble and a period.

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

- Composers are declared in `data/seeds/00_composers.txt` (country, composition, dates, other spellings for the search). `c1450`, for a composer or a work, means an approximate date.
- English and Spanish titles and descriptions: `data/i18n/`; titles that stay the same everywhere: `same-titles.json`. Generic titles (“Symphonie n° 3”, “Concerto pour violon en ré mineur”) are translated by rule (`scripts/titles.py`), nicknames through `nicknames.json`. The build
  fails if a translation is missing.
- About ten works per repertoire, 29 at most; about ten per composer over the whole site, 12 at most (`COMPOSER_LIMIT` in `build.py`); two or three recordings per work. Each work of a cycle has its own page, unless the
  cycle is played as a whole (song cycles, preludes).
- `data/repertoires-plan.txt`: the planned repertoires, with those already filled (✓).
- `scripts/awards.py` gathers the critics' awards listed by Wikipedia (help for choosing recordings); `scripts/check_recordings.py` (slow)
  compares the recordings with MusicBrainz.
- `scripts/wikipedia.py` finds each composer's Wikipedia article (through Wikidata, comparing the dates of birth and death) and writes `data/wikipedia.json`: run it again after adding one.
- `data/reports/recordings-to-check.txt`: recordings whose year or existence MusicBrainz did not confirm.

## Licences

Code: MIT (`LICENSE`). Editorial content: CC BY 4.0. Fonts Archivo, Inter, Righteous and Pinyon Script, and the treble clef of the
logo (from Bravura): SIL OFL 1.1. Flags: Twemoji, CC BY 4.0.
Editorial content: `LICENSE-DATA.md`. Map background: Natural Earth, public domain.
