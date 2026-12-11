# Documentation de Musica Incognita

| Document | Contenu |
|---|---|
| [donnees.md](donnees.md) | Données : chaîne de fabrication, sources, format des seeds, conventions, règles d'affichage, classement agrégé, rapports de contrôle, procédures (ajouter un artiste, un sous-genre, un classement) |
| [api.md](api.md) | API statique en lecture seule (`/api/*.json`) : adresses et format |
| [design-system/](design-system/) | Interface : fondations (tokens, couleurs de famille, typographie), composants et échelle de tailles, gabarits de pages, web et mobile, constats ; [catalogue en ligne](https://musica-incognita.github.io/docs/design-system/catalogue.html) |
| [screenshots/](screenshots/) | Captures utilisées par les README |

Les commandes sont réunies dans `scripts/make.py` (`site`, `check`, `serve`, `images`, `data`, `all`) ; les licences
dans [LICENSE](../LICENSE) (code) et [LICENSE-DATA.md](../LICENSE-DATA.md) (contenu éditorial).

## Construction et publication

`python3 scripts/build.py` (ou `make.py site`) construit `_site/` à partir de `src/` et `data/` ; le dossier est vidé
à chaque fois et n'est pas versionné.

```
_site/index.html, 404.html       pages (gabarits src/index.html et src/404.html)
_site/a/, g/, f/, ranking/…      une page par adresse, avec titre, description et image d'aperçu en anglais
_site/robots.txt                 moteurs de recherche exclus (avec <meta name="robots" content="noindex">)
_site/assets/app.css, app.js     copies de src/style.css et src/app.js
_site/assets/db.js               données (window.MI_DB, base compacte)
_site/docs/design-system/        catalogue des composants
_site/api/                       API statique (JSON, scripts/api.py)
_site/…                          copie de src/static/ : polices, logo, icônes, manifeste, images d'aperçu, favicon
```

`app.css`, `app.js` et `db.js` sont appelés avec `?v=<empreinte>` : après une mise à jour, les visiteurs ne
retéléchargent que ce qui a changé. Les autres fichiers (polices, logo, icônes, images d'aperçu) changent rarement et
n'ont pas d'empreinte. En local : `./serve.sh` (Linux, macOS) ou `serve.bat` (Windows), qui appellent `make.py serve --open` : le site est
servi comme GitHub Pages et le navigateur s'ouvre (le site ne s'ouvre pas en `file://`).

À chaque push sur `main`, GitHub Actions (`.github/workflows/pages.yml`) lance `build.py`, `check.py --static` et les
tests d'interface (`tests/navigateur/`, Playwright et son Chromium sans affichage) avec Python 3.12, puis publie
`_site/` sur GitHub Pages ; un contrôle ou un test en échec bloque la publication. Le job de construction n'a que des droits de lecture ; seul celui
de publication peut déployer. Les actions sont épinglées par empreinte de commit.
