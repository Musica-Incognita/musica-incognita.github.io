# Musica Incognita documentation

*English · [Français](fr/README.md)*

Every document exists in English (the reference) and in French in `docs/fr/`, under the same name and with the same structure: a
change is made in both (checked by `tests/test_docs.py`).

| Document | Content |
|---|---|
| [architecture.md](architecture.md) | Organisation of the code: the two sites, source files, what the build writes, addresses, map, images, checks |
| [data.md](data.md) | Data: build chain, sources, seed format, conventions, display rules, aggregate ranking, check reports, procedures (adding an artist, a subgenre, a ranking) |
| [api.md](api.md) | Read-only static API (`/api/*.json`): addresses and format |
| [classical.md](classical.md), [classical-api.md](classical-api.md) | Classical music site (`/classical/`): data, seed format, differences from the main site; its read-only static API |
| [languages.md](languages.md) | Site languages: files, interface texts, loading, adding a language |
| [rankings-wanted.md](rankings-wanted.md) | Rankings: coverage by family, leads, rejected lists |
| [design-system/](design-system/) | Interface: foundations (tokens, family colours, typography), components and size scale, page templates, desktop and mobile, findings; [online catalogue](https://musica-incognita.github.io/docs/design-system/catalogue.html) |
| [screenshots/](screenshots/) | Screenshots used by the READMEs and by the classical site's page |

The commands are gathered in `scripts/make.py` (`site`, `check`, `serve`, `images`, `screenshots`, `data`, `all`); the licenses
are in [LICENSE](../LICENSE) (code) and [LICENSE-DATA.md](../LICENSE-DATA.md) (editorial content).

## Building and publishing

`python3 scripts/build.py` (or `make.py site`) builds `_site/` from `src/` and `data/`; the folder is emptied every time
and is not versioned.

```
_site/index.html, 404.html       pages (template src/index.html)
_site/artist/, subgenre/, …      one page per address, with title, description and preview image in English
_site/robots.txt                 search engines excluded (with <meta name="robots" content="noindex">)
_site/assets/app.css, app.js     from src/style.css and the code of src/ (SCRIPTS in scripts/common.py), without comments
_site/assets/db.js               data (window.MI_DB, compact database)
_site/docs/design-system/        component catalogue
_site/api/                       static API (JSON, scripts/api.py)
_site/classical/                 classical music site (data and pages: scripts/classical.py)
_site/…                          copy of src/static/: fonts, logo, icons, manifest, preview images, favicon
```

`app.css` and `app.js` are published without the comments of the sources (`scripts/minify.py`: nothing is renamed or rewritten).
`app.css`, `app.js` and `db.js` are requested with `?v=<hash>`: after an update, visitors download again only what has
changed. The other files (fonts, logo, icons, preview images) rarely change and have no hash. Locally: `./serve.sh`
(Linux, macOS) or `serve.bat` (Windows), which call `make.py serve --open`: the site is served like GitHub Pages and the
browser opens (the site cannot be opened with `file://`).

On every push to `main` or to a version branch (`v*`), and for every pull request, GitHub Actions (`.github/workflows/pages.yml`) runs `build.py`, `check.py --static` and the
interface tests (`check.py --interface`: `tests/browser/`, Playwright and its headless Chromium, several at a time) with Python 3.12, then, for `main` only, publishes
`_site/` to GitHub Pages; a failed check or test blocks publication. The build job has read-only rights; only the
publishing job can deploy. Actions are pinned by commit hash.

## Releasing a version

A major or minor version (`X.Y.0`) comes from merging a version branch into `main`, with a `vX.Y.0` tag on the merge
commit. Full procedure (documentation, changelog, screenshots, checks, merge, online verification, deletion of the
branch): [.claude/skills/release/SKILL.md](../.claude/skills/release/SKILL.md).
`python3 scripts/verify_live.py` waits for the publication, then checks that the public site serves the expected version
and commit and that its main pages display without errors.
