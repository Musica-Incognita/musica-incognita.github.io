# Languages

*English · [Français](fr/languages.md)*

The site is designed for any number of languages; it has three today: English (the default language), Spanish and French
(the language of the seeds). Adding a language is above all a matter of files; the few lines of code to complete are listed [below](#adding-a-language).

The project is **English first**: English is the default language of the site, its pages and link previews, and the
reference for the documentation, which also exists in full in French (`docs/` and `docs/fr/`).

## Files

| File | Content |
|---|---|
| `src/i18n/<code>.json` | Interface texts, by key (`"map.zoom_in": "Zoom in"`), and `"_lang": {"name", "locale"}`: name of the language in that language (shown when hovering over the selector) and locale (numbers, plurals, lists). |
| `data/i18n/<code>.json` | Names of families, subgenres (name and description), countries and rankings, by id. No file for French: it is the language of the seeds. |
| `src/i18n/classical/<code>.json` | Classical site: its own interface texts, which complete or replace those of `src/i18n/<code>.json`. Required for each language. |
| `data/classical/i18n/<code>.json` | Classical site: names and descriptions of ensembles and repertoires, titles of works; with `nicknames.json` and `same-titles.json` (see [classical.md](classical.md)). No file for French. |

The language code is the file name (`de`, `es`, `pt-br`…). The default language (`DEFAULT_LANG`) and the data language
(`DATA_LANG`) are set at the top of `scripts/common.py`.

## Interface texts

- “section.name” keys in English (`artist.essential_albums`, `filters.reset`), sorted in the file.
- Code: `T('key')`, or `T('key', { name: value })` for a text with `{name}` variables. Numbers passed as variables
  are written in the language's format (`1 234`, `1,234`); a year must therefore be passed as text.
- Plural: one object per CLDR category of the language (`one`, `few`, `many`, `other`…; `other` required),
  chosen from the variable `n`:
  `"common.n_artists": {"one": "{n} artist", "other": "{n} artists"}`.
- Whole sentences, never assembled from pieces: word order and agreement change from one language to another
  (`charts.subtitle`, `filters.banner_countries`…). Lists such as
  “a, b and c” / “a, b or c” go through `andList()` / `orList()` (`Intl.ListFormat`).
- Punctuation is part of the text (`"filters.remove_value": "Remove: {v}"`), never added by the code. French: plain spaces in the
  files; `french()` in `scripts/common.py` makes those before “: ; ? ! »” and after “«” unbreakable, in the interface texts as in the
  descriptions of the seeds.
- Fixed texts of the pages (`src/index.html`): `data-i18n="key"` (content), `data-i18n-placeholder`,
  `data-i18n-title`, `data-i18n-aria-label`. `build.py` writes the texts of the default language into them (page readable
  before the JavaScript runs, link previews); `applyLang()` translates them again.
- A key missing from a language is filled in from the default language in its built file; `check.py` nevertheless reports
  any key that is missing, unused, or whose variables differ from the default language.

## Loading

- For each language, `build.py` writes `assets/i18n/<code>.js` (`window.MI_I18N[code]`: interface texts and
  data names, a missing data translation taking that of the default language, then that of the seeds),
  requested with `?v=<hash>`.
- The pages' start-up script (`src/lang.js`, inserted by `build.py`) chooses the language: `?lang=`, otherwise the
  last choice (`localStorage` `mi-lang`), otherwise a language of the browser, otherwise the default language. It loads
  only that file, in parallel with the database and the code. Another language is loaded on the first click on its button.
- The selector (`#langsw`, a segmented control in the “Settings” drawer) has one button per language, generated from the list of languages.
- The built pages (title, description, preview image) are in the default language: one address serves every
  language.

## Adding a language

1. `src/i18n/<code>.json`: copy of `src/i18n/en.json`, with `_lang` and the texts translated (plurals according to the
   CLDR categories of the language).
2. `data/i18n/<code>.json`: same structure as `data/i18n/en.json` (families, subgenres, countries, rankings).
3. Classical site: `src/i18n/classical/<code>.json` and `data/classical/i18n/<code>.json` (copies of the English ones), the language's
   forms in `scripts/classical_titles.py` and its nicknames in `nicknames.json`, its code in `LANGS` of `scripts/classical_wikipedia.py`, to be run again.
4. The language's Qobuz shop in `QOBUZ_SHOPS` (`src/app.js`); without it, the American one.
5. `python3 scripts/check.py`: complete translations (“Translations of the interface” sections, and missing data
   translations), then a visual check of both sites with `?lang=<code>`.
6. Beyond five or six languages, the button selector will no longer fit in the “Settings” drawer: replace it with a list
   then.
7. `python3 scripts/enrich.py wiki`: the artists' Wikipedia articles in the new language (link on the artist page);
   the cache records its languages, and a new language causes every artist to be requested again (a few minutes).
8. The API (`docs/api.md`) adds by itself one key per data language to its translated texts.
