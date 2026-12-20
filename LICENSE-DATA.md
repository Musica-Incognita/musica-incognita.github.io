# Data license — Creative Commons Attribution 4.0 International (CC BY 4.0)

Copyright (c) 2026 Musica Incognita

The **editorial content** of Musica Incognita is licensed under the
[Creative Commons Attribution 4.0 International License](https://creativecommons.org/licenses/by/4.0/)
([full legal code](https://creativecommons.org/licenses/by/4.0/legalcode)).

You may share and adapt it for any purpose, including commercially, provided you give appropriate credit
(“Musica Incognita, https://musica-incognita.github.io/”), link to the license and indicate if changes were made.

## What this covers

- the selection and classification of styles, subgenres and artists, and the choice of albums
  (`data/seeds/`, `data/chart-years.json`);
- the descriptions of subgenres and their translations (`data/i18n/`);
- for the classical site (`/classical/`): the selection of works and recordings, the repertoires, the descriptions and their translations
  (`data/classical/seeds/`, `data/classical/i18n/`);
- the corresponding parts of the generated database (`data/db.json` and `assets/db.js`, built by `scripts/build.py`).

The source code (everything else in this repository, mainly `src/` and `scripts/`, and the site built from it)
is licensed under the MIT License, see [LICENSE](LICENSE).

## What this does not cover (third-party material)

| Material | Source | License |
|---|---|---|
| Artist and album metadata (countries, dates, identifiers, discographies) | [MusicBrainz](https://musicbrainz.org/) | CC0 1.0 (core data) |
| Album rankings (positions in published lists) | the publishers listed in [docs/data.md](docs/data.md#sources) (Rolling Stone, Pitchfork, NME, Paste, Apple Music, Metal Hammer, Jazzwise, MOJO, Thump) | cited for reference; the lists belong to their publishers |
| Wikipedia article links, family links, some compositions and dates | [Wikidata](https://www.wikidata.org/) | CC0 1.0 |
| World map outlines | [Natural Earth](https://www.naturalearthdata.com/) | public domain |
| Best-selling albums, categories of non-binary artists | [Wikipedia](https://en.wikipedia.org/) | CC BY-SA 4.0 |
| Metal and punk bands with female harsh vocalists | [gueuleuses.com](https://gueuleuses.com/) | used as a reference list |
| Country flags | [Twemoji](https://github.com/twitter/twemoji), © Twitter, Inc. and contributors | CC BY 4.0 |
| Fonts Archivo, Inter, Righteous and Pinyon Script | [Google Fonts](https://fonts.google.com/) | SIL Open Font License 1.1 (`src/static/assets/fonts/`; Pinyon Script: `src/static/classical/assets/fonts/`) |
| Treble clef of the “Classical music” icon and of the classical site’s logo | outline from the font [Bravura](https://github.com/steinbergmedia/bravura), © Steinberg Media Technologies GmbH | SIL Open Font License 1.1 |
