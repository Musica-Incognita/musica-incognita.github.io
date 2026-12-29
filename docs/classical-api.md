# Static API (read-only)

*English · [Français](fr/classical-api.md)*

Presentation page on the site: `/classical/api/` (`api()` in `src/classical.js`).

The site publishes its data as JSON under `https://musica-incognita.github.io/classical/api/`. These are files
written on every build by `scripts/classical_api.py` (called by `build.py`): GET requests only, no parameters, no authentication. GitHub Pages answers with
`Access-Control-Allow-Origin: *` and a 10-minute cache. Data licence: CC BY 4.0, Musica Incognita.

Keys in English; names of ensembles and repertoires, titles and descriptions as `{"en": …, "es": …, "fr": …}`. The `api` fields are relative to
`/classical/api/`; `url`: the page of the site. A change of format increments `version` (`VERSION` in `scripts/classical_api.py`).

| Address | Content |
|---|---|
| `index.json` | `version`, `license`, `stats`; lists `families`, `repertoires`, `works`, `composers`, `performers` |
| `families/<id>.json` | ensemble: `name`, `repertoires` (`era`, number of works) |
| `repertoires/<id>.json` | repertoire: `name`, `family`, `era`, `description`, `works` |
| `works/<id>.json` | work: `title`, `composer`, `catalogue` (or `null`), `year`, `approximate`, `minutes`, `startHere` (recommended to start with), `repertoire`, `family`, `recordings`, `versions` |
| `composers/<id>.json` | composer: `countries` (list, the main one first; `country` before version 2), `composition` (`female`, `male`, `unknown` = not verified), `born` and `died` (`year`, `approximate`; `died` is `null` if no death is known), `wikipedia` (address of the article by language: `en`, `es`, `fr`; a language without an article is missing), `works` |
| `performers/<id>.json` | performer: `recordings`, each with its work (`work`) |

Recording: `performers` (the main one first), `label`, `year` (first release), `periodInstruments`, `version` (version of the work that is played, or `null`).
Version of a work: `name`, `year` (or `null`), `description`.

Example:

```sh
curl -s https://musica-incognita.github.io/classical/api/works/wolfgang-amadeus-mozart-requiem-in-d-minor.json
```
