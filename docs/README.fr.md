# Documentation de Musica Incognita

*[English](README.md) · Français*

Chaque document existe en anglais (`nom.md`, la référence) et en français (`nom.fr.md`), avec la même structure : un
changement se fait dans les deux (contrôlé par `tests/test_docs.py`).

| Document | Contenu |
|---|---|
| [data.fr.md](data.fr.md) | Données : chaîne de fabrication, sources, format des seeds, conventions, règles d'affichage, classement agrégé, rapports de contrôle, procédures (ajouter un artiste, un sous-genre, un classement) |
| [api.fr.md](api.fr.md) | API statique en lecture seule (`/api/*.json`) : adresses et format |
| [classical.fr.md](classical.fr.md), [classical-api.fr.md](classical-api.fr.md) | Site de musique classique (`/classical/`) : données, format des seeds, différences avec le site principal ; son API statique en lecture seule |
| [languages.fr.md](languages.fr.md) | Langues du site : fichiers, textes de l'interface, chargement, ajout d'une langue |
| [rankings-wanted.fr.md](rankings-wanted.fr.md) | Classements : couverture par famille, pistes, listes écartées |
| [design-system/](design-system/README.fr.md) | Interface : fondations (tokens, couleurs de famille, typographie), composants et échelle de tailles, gabarits de pages, web et mobile, constats ; [catalogue en ligne](https://musica-incognita.github.io/docs/design-system/catalogue.fr.html) |
| [screenshots/](screenshots/) | Captures utilisées par les README et par la page du site classique |

Les commandes sont réunies dans `scripts/make.py` (`site`, `check`, `serve`, `images`, `captures`, `data`, `all`) ; les licences
dans [LICENSE](../LICENSE) (code) et [LICENSE-DATA.md](../LICENSE-DATA.md) (contenu éditorial).

## Construction et publication

`python3 scripts/build.py` (ou `make.py site`) construit `_site/` à partir de `src/` et `data/` ; le dossier est vidé
à chaque fois et n'est pas versionné.

```
_site/index.html, 404.html       pages (gabarit src/index.html)
_site/artist/, subgenre/, …      une page par adresse, avec titre, description et image d'aperçu en anglais
_site/robots.txt                 moteurs de recherche exclus (avec <meta name="robots" content="noindex">)
_site/assets/app.css, app.js     tirés de src/style.css, et de src/app.js suivi de src/main.js
_site/assets/db.js               données (window.MI_DB, base compacte)
_site/docs/design-system/        catalogue des composants
_site/api/                       API statique (JSON, scripts/api.py)
_site/classical/                 site de musique classique (données et pages : scripts/classical.py)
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

## Mise en production d'une version

Une version majeure ou mineure (`X.Y.0`) naît de la fusion d'une branche de version dans `main`, avec un tag `vX.Y.0` sur
le commit de fusion. Marche à suivre complète (documentation, journal, captures, contrôles, fusion, vérification en ligne,
suppression de la branche) : [.claude/skills/mise-en-prod/SKILL.md](../.claude/skills/mise-en-prod/SKILL.md) (en anglais).
`python3 scripts/verify_live.py` attend la publication, puis vérifie que le site public sert bien la version et le commit
voulus et que ses pages principales s'affichent sans erreur.
