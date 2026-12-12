# Changelog

*English · [Français](CHANGELOG.fr.md)*

Changes to Musica Incognita, version by version. The x.y number comes from the latest git tag `vX.Y.0`; the third
number counts the commits published since that tag (see the site's “Settings” menu).

## Unreleased: 3.0.0 (`v3` branch)

Breaking release: old addresses are no longer redirected.

**Addresses and API**
- Addresses in English words: `/artist/`, `/subgenre/`, `/family/`, `/ranking/`, `/about/`; family and subgenre ids
  in English; awkward artist ids fixed by hand.
- Filter parameters in English (`country`, `comp`, `decade`, `subgenre`, `ranked`).
- Old links (`#/…`, aliases, `?fem=1`): no more redirects.
- API version 4: ranking ids in English, vocabulary aligned with the site (`ranking.json`, `source`, `rank`),
  composition as seed codes (`comp` field).

**Data**
- Wikidata fills in artist pages: Wikipedia articles also found by title, composition taken from sex or gender when
  it was missing; 19 people checked by hand.
- Wikipedia articles in any language when there is none in English, French or Spanish (Korean, Hungarian,
  Indonesian…): 139 artists without an article, down from 508. Duos: one article for each member.
- “Man” inferred from MusicBrainz only on a certain match.
- 70 supergroups linked to their members' bands; 10 albums added.
- Rankings: a single place where lists are matched, a single description per list; Metal Hammer 2010s removed (a
  readers' poll).

**Search**
- Punctuation, spaces, case and accents are optional.

**Artist page**
- General information in a right-hand column, from the banner to the footer, sticky on scroll: 6 rows always
  present and the same height for every artist (Wikipedia, origin, composition, year, genres, family), grey note when
  something is missing.
- The page no longer scrolls: only the albums and related artists part scrolls, when unfolded.
- “Essential album(s)”: 3 albums shown from 5 up, “Show more” for the rest.
- “Related artists” and “Same scene” merged, with each artist's flag and genre, folded to 3 rows.
- Introduction sentence removed; composition on one line (“Male band”, “Female band”).
- Mobile: banner reduced to the centred name, general information full width.
- Artists in several families: colour and breadcrumb of the family or subgenre you came from.
- The album recommended by the subgenre you came from comes first among the essential albums.
- Related artists: at least 3 for each of the artist's subgenres, those of the subgenre you came from first.
- Related artists: the genre shown is the one the two artists share, no longer always the first one.
- Related artists: when equally related, those of the same era and country first, instead of the same names everywhere
  (over 1,600 artists were never suggested).

**Subgenre pages**
- Same column layout as the artist page; description as the banner subtitle.
- “Other genres in the X family” as pills, folded to 3 rows.

**Interface**
- Active filters right below the banner; not shown on the filtered search, whose subtitle already lists them.
- Filters column header stays fixed when the column scrolls.
- Folded lists: never “Show more” for a single item.
- No rule under the last visible row of a table or album list.
- Footer rule across the full width.
- Mobile: no more needless scrolling on short pages.
- 404 page with the site's full header: search, random artist, ranking, map and settings.

## 2.5.x (published continuously since 2026-12-10)

- Discographies counted on MusicBrainz for every artist.
- Aggregated ranking: 1,000 albums, in pages of 100, “Back to top” button.
- Ten new genre and national rankings (Rolling Stone Italia, Indonesia, Brazil, Latin rock, country, jazz, reggae,
  IDM, ambient, dance).
- Album years corrected from MusicBrainz.
- Seeds: one file per family.
- `/ranking/` and `/about/` addresses in English.
- Family page: number of rankings instead of the publishers.
- Grey text links always underlined; coloured artist links in the filtered search.
- GitHub Actions on Node 24.

## 2.5.0 (2026-12-10)

Spanish, “Listen” button, links in genre colours, pages reworked.

- Links in the family colour on its pages and in the filtered search.
- Subgenre page: full core discography (one album per artist), no artist table; description across the full width.
- Artist and subgenre tables on two lines, content centred.
- “Settings” menu the same width in every language.

## 2.1.0 (2026-12-10)

Artists' Wikipedia link, “Settings” menu, Spanish language, “Listen” button, header and banners reworked.

- Spanish language; one language per file, loaded on demand, so more can be added.
- Artist page: “General information” box with the link to the Wikipedia article.
- “Settings” menu (gear): theme, language, “About”, version number.
- “Listen” button: streaming service chosen once and remembered, service colour on hover.
- Star of ranked albums: shows or hides the album's rankings.
- Page banners in the home page colours; footer stuck to the bottom of the screen.
- Aggregated ranking: listen column, tighter positions.
- Lighter database: `db.js` down from 1.63 to 1.03 MB.
- 57 album years corrected in the seeds.

## 2.0.0 (2026-12-09)

World map and a light redesign.

- World map (`/map/`): artists by country, clickable countries, country search, most represented countries.
- Filters column as an animated rail; “Composition” and “Styles” collapsible.
- Logo: site name in Righteous, on two lines, centred on the filters column.
- Footer with grey links (About, ranking, map, API, GitHub).

## 1.5.0 (2026-12-09)

Site always served over http, interface tests before every publication.

- Composition checked for more than 2,400 artists (MusicBrainz, Wikipedia, Wikidata); only official, lasting members
  of a band count.
- MusicBrainz data: 5,401 artists identified, 3,075 albums checked; better choice among namesakes.
- No more `file://` mode: `serve.sh` (Linux, macOS) and `serve.bat` (Windows) start a local server.
- Playwright interface tests, run before every publication.
- Unknown route: “Page not found”; MusicBrainz artist types translated.

## 1.4.0 (2026-12-08)

Unverified composition, no more “man” by default.

- An unknown composition is “not verified”, never “man” by default.
- 955 artists found in rankings in twenty other languages; 88 women and non-binary artists found in dedicated
  rankings.
- x.y.z version number taken from git tags.

## 1.3.0 (2026-12-08)

Artists from non-English national rankings.

- 390 artists found in non-English national rankings.
- API documentation page on the site (`/api/`).

## 1.2.0 (2026-12-08)

Read-only static API under `/api/`.

- Static JSON API: families, subgenres, artists, rankings.
- `scripts/make.py`: one command to build, check, serve and regenerate.
- No indexing by search engines.
- Filters and addresses validated; Country and Decade lists usable with the keyboard; accessible search (ARIA).
- Checks: JavaScript errors, screenshots compared pixel by pixel, unit tests.

## 1.1.0 (2026-12-08)

Real pages: one address and one link preview per artist, subgenre and family.

## 1.0.0 (2026-12-08)

Site built in `_site/` and published on GitHub Pages by GitHub Actions. This release gathers all the work since the
first database, on 2026-12-05:

- Editorial database: families, subgenres and artists, each with the albums to start with; number of albums shown
  depending on the size of the discography.
- Aggregated album ranking from the major critics' rankings, weighted (genre rankings count half, top 10 and top 3
  places count more).
- Filters in the address: country, composition, album decade, styles, ranked albums.
- Composition of each artist (woman, man, mixed, non-binary) with SVG icons.
- English version, English by default; dark mode; mobile version with filters in a drawer.
- Design: self-hosted Archivo and Inter fonts, one colour per family, documented design system.
- Prominent search (`/` shortcut), “Random artist”, listen and copy buttons.
- Vinyl logo, home screen icons, share previews, 404 page, MIT (code) and CC BY 4.0 (content) licences.
