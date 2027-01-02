# Musica Incognita

*English · [Français](README.fr.md)*

**→ https://musica-incognita.github.io/**

![Musica Incognita home page](docs/screenshots/home-en.png)

A static website for **discovering music styles**: for each precise subgenre (jungle, city pop, Ethio-jazz, coldwave,
blackgaze…), the essential artists; for each artist, **the albums to start with** and **links to related artists and
neighbouring scenes**.

It is neither a player nor an exhaustive catalogue: it is a selection to browse, broad rather than deep (many subgenres and countries, usually 10 to 15 artists in each, never more than 29), with a “Listen” search link for every
album (Tidal, Spotify, YouTube Music, Apple Music, Amazon Music, Deezer or Qobuz, chosen once and remembered, changeable in the settings).
About 6,600 artists, 611 subgenres in 22 families, 191 countries; the interface is in English (by default), Spanish and
French.

**Classical music** has its own site, on the same model, at **https://musica-incognita.github.io/classical/**: 92 repertoires by ensemble and
period, 613 works with the recordings to start with, 276 composers. A button at the end of the home page, and a link in the
settings, lead from one site to the other.

## Using the site

Every artist, subgenre and family has its own address (`/artist/the-beatles/`, `/subgenre/jungle/`, `/family/rock/`) and its own
preview when the link is shared.

- **Filters**: country (an artist can have several), composition (♀ female, ♀♂ mixed, ♂ male, ⚲ non-binary), ranked album ★, album decade, styles.
  Several values of one filter combine with OR, different filters with AND; they stay in the address.
  Results are grouped by family, then by subgenre, the most represented first, in bands that fold and unfold.
- **Navigation**: style tree on the left (names open the pages, checkboxes filter; a drawer on mobile), families on
  the home page, links on every page, aggregate album ranking (`/ranking/`) in the header.
- **Search** (`/` key): artists, subgenres, families. **Random artist**: an artist from the whole database.
- **World map**: countries coloured by number of artists; a click adds a country to the filter, a second click removes it.
- **Genealogy** (`/graph/`): a family tree of styles, from top to bottom: which subgenre comes from which, for each family and each subgenre.
- **Subgenre page**: one album per artist to get into the scene, the first 10 then “Show more”; sorted by recommendation, or
  from the oldest or the newest.
- **Artist page**: the albums to start with (1 to 5, depending on the discography and ranked albums; more if the artist has more albums in the aggregate ranking), then related
  artists: the band and its members, relatives, artists from the same scene.
- **Home page**: its band folds down to the key figures (triangle at the top right, or in the settings). Family cards are arranged by
  kinship or sorted by number of artists.
- **Settings** (gear): drawer with the theme, language, listening service and home page band, all remembered. On the first visit, the browser’s language, otherwise English;
  `?lang=en`, `?lang=es` or `?lang=fr` forces one.
- **About** (`/about/`): sources, a link to every ranking, licenses.

## Development

Run the site locally: `./serve.sh` (Linux, macOS) or `serve.bat` (Windows, a double-click is enough), from the root
of the repository. Either one builds the site, serves it at http://127.0.0.1:8000/ exactly like GitHub Pages and opens
the browser; Ctrl+C stops it. Another port: `./serve.sh 8080`. The site cannot be opened from the file system
(`file://`).

```sh
python3 scripts/make.py site      # builds the site into _site/
python3 scripts/make.py serve     # serves it locally like GitHub Pages (http://127.0.0.1:8000/; --open: opens the browser)
python3 scripts/make.py check     # checks (tests, tokens, files, rendering compared with the last commit)
python3 scripts/make.py images    # logo, icons, share preview images
python3 scripts/make.py screenshots  # documentation screenshots (every major or minor version)
python3 scripts/make.py data      # rankings and MusicBrainz (long, network)
```

Python 3.10 or later, on its own, for the data and the site; Chromium and Pillow for the images and the checks; Playwright for the
interface tests (`tests/browser/`: navigation, filters, search, mobile; `pip install -r tests/browser/requirements.txt`,
then `python3 -m playwright install --only-shell chromium`). On every push to `main`, GitHub Actions builds the site,
runs the checks and the interface tests, and publishes it to GitHub Pages only if they pass; the built site is not
versioned.

```
src/                 pages, style (design tokens), code; src/static/: files copied as is
data/                seeds (editorial selection), i18n, caches, check reports
scripts/             make (entry point), build, check, enrich, charts, logo, icons, og, worldmap, catalogue,
                     api, screenshots, verify_live, server, chrome, common (what both sites share), classical*
tests/               unit tests; tests/browser/: interface tests (Playwright)
docs/                data, design system, screenshots; in English, and in French in docs/fr/ (same tree)
```

The classical music site ([docs/classical.md](docs/classical.md), `data/classical/`, `src/classical.js`) is built, checked and published with the main one.

Documentation: [data format and procedures](docs/data.md) · [read-only JSON API](docs/api.md) · [design system](docs/design-system/) ·
[contents](docs/README.md).
Release history: [changelog](CHANGELOG.md).

## Licenses and credits

- Code: [MIT](LICENSE). Editorial content (selection, descriptions, translations): [CC BY 4.0](LICENSE-DATA.md);
  please credit “Musica Incognita, https://musica-incognita.github.io/”.
- Data: [MusicBrainz](https://musicbrainz.org/) and [Wikidata](https://www.wikidata.org/) (CC0), Natural Earth (public domain), Wikipedia
  (CC BY-SA 4.0), rankings (owned by their publishers, cited for reference); details in [LICENSE-DATA.md](LICENSE-DATA.md).
- Flags: [Twemoji](https://github.com/twitter/twemoji) (© Twitter, Inc. and contributors, CC BY 4.0). Fonts:
  [Archivo](https://github.com/Omnibus-Type/Archivo), [Inter](https://github.com/rsms/inter) and
  [Righteous](https://fonts.google.com/specimen/Righteous) (SIL Open Font License 1.1).
- Accessibility tests: [axe-core](https://github.com/dequelabs/axe-core) (© Deque Systems, MPL 2.0), copied in `tests/browser/axe.min.js`, not published with the site.
