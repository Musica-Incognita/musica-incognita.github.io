# Musica Incognita

*English · [Français](README.fr.md)*

**→ https://musica-incognita.github.io/**

![Musica Incognita home page](docs/screenshots/home-en.png)

A static website for **discovering music styles**: for each precise subgenre (jungle, city pop, Ethio-jazz, coldwave,
blackgaze…), the essential artists; for each artist, **the albums to start with** and **links to related artists and
neighbouring scenes**.

It is neither a player nor an exhaustive catalogue: it is a selection to browse, with Spotify and Tidal search links
for every album.

About 4,300 artists, 457 subgenres in 21 families, 184 countries. The interface is in English and French.

## Using the site

Open https://musica-incognita.github.io/. Every artist, subgenre and family has its own address
(`/a/the-beatles/`, `/g/jungle/`, `/f/rock/`) with its own link preview. Locally, after `python3 scripts/build.py`:
`python3 -m http.server -d _site`, or open `_site/index.html` directly (addresses then use `#/…`). The data is
embedded in the page. The fonts are served with the site (`src/static/assets/fonts/`), so the site makes no requests to third
parties and also works offline.

- **Filters**: country, line-up (♀ female, ♀♂ mixed, ♂ male, ⚲ non-binary), ranked album ★, album decade, styles
  (families and subgenres; ticking a family ticks all its subgenres). Filters apply to the page you are on. Several
  values of one filter combine with OR (France or Japan), different filters with AND. Filters are kept in the URL.
- **Navigation**: the style tree in the left column (names open the pages, checkboxes filter), the families on the
  home page and the links on every page. The aggregate ranking is in the header. Clicking “Musica Incognita” goes
  back home and clears the filters. On desktop, the menu button (☰) hides or shows the filter column. On mobile, the
  filters open in a drawer.
- **Search** (`/` key): artists, albums, subgenres.
- **Random**: picks an artist from the whole database and resets the filters.
- **Artist page**: the number of albums depends on the size of the discography (studio albums counted on
  MusicBrainz): 1 album for 3 studio albums or fewer, 2 for 4 to 6, 3 above that or when the discography is unknown.
  An artist with at least 2 ranked albums shows them (up to 5, `MAX_ALBUMS`); with 3 or more ranked albums, only those
  are kept. Ranked albums come first. Then come related artists (editorial link or shared listeners) and artists from
  the same scene.
- **Aggregate ranking** (`/classements/`): see below.
- **About** (`/a-propos/`): sources, links to every ranking, licenses and the date of the data.
- **Language**: English or French (EN / FR buttons). On the first visit, the language follows the browser (French if
  preferred, English otherwise). The choice is then remembered. `?lang=fr` or `?lang=en` in the URL forces a language.
  Artist names and album titles are not translated.

## Data

| Source | Role |
|---|---|
| Editorial selection (`data/seeds/*.txt`) | Subgenres, artists, entry albums, links between artists, countries, line-up |
| [MusicBrainz](https://musicbrainz.org) (CC0) | Artist identification, existence and year of albums, country and genre checks, “active since” date (bands) or birth date (solo artists), discography size |
| [ListenBrainz](https://listenbrainz.org) (CC0) | Popularity, most-listened albums, similar artists (requires `LISTENBRAINZ_TOKEN`) |
| Rolling Stone 500 (2020), 2000s (2011), 21st century (2025) | Album positions: ★ badges and aggregate ranking |
| Pitchfork: 1960s, 70s, 80s, 90s, 2000s, 2010s | Same |
| NME 500 (2013), Paste 300 (2024), Apple Music 100 (2024) | Same |
| Rolling Stone Metal 100 (2017) and Hip-hop 200 (2022); Metal Hammer: 21st century (100) and 2010s (50, readers’ poll) | Same, with a lower weight (genre rankings) |
| Wikipedia, *List of best-selling albums* | “Best-selling” badge and aggregate ranking (counted as a general ranking) |
| [gueuleuses.com](https://gueuleuses.com/) | Metal and punk bands with female harsh vocalists (best-known ones) |
| Wikipedia categories, MusicBrainz | Non-binary artists (code `nb`) |

Only the artist, title, year and position are taken from the rankings. The source is cited on every badge and, with
a link to each list, on the site’s About page. RateYourMusic could not be used, because it blocks all automated access.

### Aggregate ranking

Each position is worth points (1st = 1 point); the best album has the lowest average. A top-3 place in a ranking
counts three times in the average, a 4th to 10th place twice. Genre rankings (Rolling Stone Metal and Hip-hop, Metal
Hammer) weigh half as much (`CHART_WEIGHT` in `scripts/build.py`): a position there is worth double the points, and
being listed only counts for 0.5. An album needs a total weight of at least 2 to be ranked (for example two general
rankings). With equal averages, the greater weight comes first, then the best positions; a perfect tie is shown as
tied. The best-selling list counts as a general ranking. Filters apply to the ranking.

## Building

```sh
python3 scripts/enrich.py      # MusicBrainz / ListenBrainz (incremental, cache in data/cache/raw)
python3 scripts/canon.py       # rankings (downloads the lists, writes data/cache/charts.json)
python3 scripts/build.py       # writes data/db.json and the whole site into _site/
python3 scripts/check.py       # checks: tokens, files, rendering compared with the last commit
python3 scripts/icons.py       # icons (favicon, iPhone home screen, Android) from src/static/assets/logo.svg
python3 scripts/og.py          # share preview images, general and per family (after build.py)
```

Python 3 only for the data and the site; Chromium and Pillow for the images and `check.py`. On every push to `main`,
GitHub Actions (`.github/workflows/pages.yml`) builds the site, runs the static checks and publishes `_site/` to GitHub
Pages: the built site is not versioned. Each file is loaded with
`?v=<hash>`, so after an update visitors only download what changed.

The seed format, the data conventions and the check files are documented in French in [README.fr.md](README.fr.md).
The design system is described in [docs/design-system/](docs/design-system/), in French, with a
[visual catalogue](https://musica-incognita.github.io/docs/design-system/catalogue.html) of every component.

## Structure

```
src/                            pages, style (design tokens in :root), code; src/static/: files copied as is
data/seeds/                     editorial selection
data/i18n/en.json               English translation of the data
data/cache/                     MusicBrainz / ListenBrainz responses and ranking entries
data/reports/                   check reports
scripts/                        build, check, enrichment, rankings, logo, icons, share image, catalogue
docs/design-system/             design system
.github/workflows/pages.yml     build and publication
_site/, data/db.json            generated, not versioned
```

## Licenses

- Code (`src/`, `scripts/`, generated site): [MIT](LICENSE).
- Editorial content (selection of styles, artists and albums, descriptions, translations):
  [CC BY 4.0](LICENSE-DATA.md); please credit “Musica Incognita, https://musica-incognita.github.io/”.
- Third-party data: MusicBrainz and ListenBrainz (CC0), Wikipedia (CC BY-SA 4.0), rankings (owned by their publishers,
  cited for reference). Details in [LICENSE-DATA.md](LICENSE-DATA.md).

## Credits

- Country flags: [Twemoji](https://github.com/twitter/twemoji) (© Twitter, Inc. and contributors),
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), via the “Twemoji Country Flags” font (`src/static/assets/fonts/`).
- Fonts: [Archivo](https://github.com/Omnibus-Type/Archivo) and [Inter](https://github.com/rsms/inter),
  [SIL Open Font License 1.1](https://openfontlicense.org/) (`src/static/assets/fonts/OFL-*.txt`).
- Data: [MusicBrainz](https://musicbrainz.org/), [ListenBrainz](https://listenbrainz.org/), Wikipedia and the rankings
  listed above.
