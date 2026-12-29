# Static API (read-only)

*English · [Français](fr/api.md)*

Presentation page on the site: https://musica-incognita.github.io/api/ (`apiPage()` in `src/main.js`).

The site publishes its data as JSON under `https://musica-incognita.github.io/api/`. These are files written at every
build by `scripts/api.py` (called by `build.py`): GET requests only, without parameters (a `?…` address returns the same
file), without authentication. GitHub Pages answers with
`Access-Control-Allow-Origin: *` (can be called from any site) and a 10-minute cache. Updated with every publication.
Data license: CC BY 4.0, Musica Incognita (`LICENSE-DATA.md`).

Keys in English; names and descriptions as `{"en": …, "fr": …}` (one key per data language: a new site language is added to them; untranslated text: the seeds', in French). The `api` fields are relative to `/api/`. `url`:
the page on the site. A change of format increments `version` (`VERSION` in `scripts/api.py`).

| Address | Content |
|---|---|
| `/api/index.json` | `version`, `updated`, `license`, `stats`; lists of families, subgenres, artists (`id`, `name`, `countries`, `api`) and countries |
| `/api/families/<id>.json` | family: `name`, subgenres (`era`, number of artists) |
| `/api/subgenres/<id>.json` | subgenre: `name`, `family`, `era`, `description`, `artists` (with `album` when an album is highlighted for this subgenre) |
| `/api/artists/<id>.json` | artist: `countries` (list, the main one first), `type` (Person, Group… according to MusicBrainz), `begin` (year of birth or formation), `end` (year of death or split; `null` = no known end, not proof that the artist is active), `composition` (`male`, `female`, `mixed`, `non-binary`, `unknown` = not verified: see “Composition” in `data.md`), `musicbrainz` (id), `subgenres`, `albums`, `related` |
| `/api/ranking.json` | `charts` (rankings: name, address, number of entries, `sales` for a sales list) and `albums` (aggregate ranking of the `/ranking/` page: `rank`, `charts` = position in each ranking) |

An artist's album: `title`, `year` (`null` if unknown), `kind` (`live`, `compilation`, `EP`, `soundtrack` or
`null` for a studio album), `musicbrainz`, `source` (`editorial`: chosen for the artist page; `charts`: added because it is
ranked), `rank` (rank in the aggregate ranking, or `null`), `charts` (`chart`, `name`, `position`; `chart`:
ranking id, in English, without spaces, e.g. `rs-500`, `pitchfork-1990s`, `best-sellers`). Related artist: `why` = `same-scene` (same subgenre), `editorial`, `band-member` (a band and one of its members), `same-band` (two members of the same band), `family` (family link) and/or `spouse` (married couple, now or in the past).

A renamed resource no longer has a file at its old path.

Version 5 (site 4.2): artists: `country` → `countries`, a list, the main one first.

Version 4 (site 3.0): ids of families, subgenres and rankings in English; `url` as `/artist/`,
`/subgenre/`, `/family/`; `charts.json` becomes `ranking.json` (`lists` → `charts`); albums: `fromCharts` → `source`,
`aggregateRank` → `rank`, `list` → `chart`, `kind` in English words; artists: `end` added; no more `aliases`.

Example:

```sh
curl -s https://musica-incognita.github.io/api/artists/the-beatles.json | python3 -m json.tool | head
```
