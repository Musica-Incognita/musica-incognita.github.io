# Documentation de Musica Incognita

*[English](../README.md) · Français*

Chaque document existe en anglais (`docs/`, la référence) et en français (`docs/fr/`), sous le même nom et avec la même structure : un
changement se fait dans les deux (contrôlé par `tests/test_docs.py`).

| Document | Contenu |
|---|---|
| [architecture.md](architecture.md) | Organisation du code : les deux sites, fichiers sources, ce qu'écrit la construction, adresses, carte, images, vérifications |
| [data.md](data.md) | Données : chaîne de fabrication, sources, format des seeds, conventions, règles d'affichage, classement agrégé, rapports de contrôle, procédures (ajouter un artiste, un sous-genre, un classement) |
| [api.md](api.md) | API statique en lecture seule (`/api/*.json`) : adresses et format |
| [classical.md](classical.md), [classical-api.md](classical-api.md) | Site de musique classique (`/classical/`) : données, format des seeds, différences avec le site principal ; son API statique en lecture seule |
| [languages.md](languages.md) | Langues du site : fichiers, textes de l'interface, chargement, ajout d'une langue |
| [rankings-wanted.md](rankings-wanted.md) | Classements : couverture par famille, pistes, listes écartées |
| [design-system/](design-system/README.md) | Interface : fondations (tokens, couleurs de famille, typographie), composants et échelle de tailles, gabarits de pages, web et mobile, constats ; [catalogue en ligne](https://musica-incognita.github.io/docs/design-system/catalogue.fr.html) |
| [screenshots/](../screenshots/) | Captures utilisées par les README et par la page du site classique |

Les commandes sont réunies dans `scripts/make.py` (`site`, `check`, `serve`, `images`, `screenshots`, `data`, `all`) ; les licences
dans [LICENSE](../../LICENSE) (code) et [LICENSE-DATA.md](../../LICENSE-DATA.md) (contenu éditorial).

## Construction et publication

`python3 scripts/build.py` (ou `make.py site`) construit `_site/` à partir de `src/` et `data/` ; le dossier est vidé
à chaque fois et n'est pas versionné.

```
_site/index.html, 404.html       pages (gabarit src/index.html)
_site/artist/, subgenre/, …      une page par adresse, avec titre, description et image d'aperçu en anglais
_site/robots.txt                 moteurs de recherche exclus (avec <meta name="robots" content="noindex">)
_site/assets/app.css, app.js     tirés de src/style.css et du code de src/ (SCRIPTS dans scripts/common.py), sans commentaires
_site/assets/db.js               données (window.MI_DB, base compacte)
_site/docs/design-system/        catalogue des composants
_site/api/                       API statique (JSON, scripts/api.py)
_site/classical/                 site de musique classique (données et pages : scripts/classical.py)
_site/…                          copie de src/static/ : polices, logo, icônes, manifeste, images d'aperçu, favicon
```

`app.css` et `app.js` sont publiés sans les commentaires des sources (`scripts/minify.py` : rien n'est renommé ni réécrit).
`app.css`, `app.js` et `db.js` sont appelés avec `?v=<empreinte>` : après une mise à jour, les visiteurs ne
retéléchargent que ce qui a changé. Les autres fichiers (polices, logo, icônes, images d'aperçu) changent rarement et
n'ont pas d'empreinte. En local : `./serve.sh` (Linux, macOS) ou `serve.bat` (Windows), qui appellent `make.py serve --open` : le site est
servi comme GitHub Pages et le navigateur s'ouvre (le site ne s'ouvre pas en `file://`).

À chaque push sur `main` ou sur une branche de version (`v*`), et pour chaque pull request, GitHub Actions (`.github/workflows/pages.yml`) lance `build.py`, `check.py --static` et les
tests d'interface (`check.py --interface` : `tests/browser/`, Playwright et son Chromium sans affichage, plusieurs à la fois) avec Python 3.12, puis, pour `main` seulement, publie
`_site/` sur GitHub Pages ; un contrôle ou un test en échec bloque la publication. Le job de construction n'a que des droits de lecture ; seul celui
de publication peut déployer. Les actions sont épinglées par empreinte de commit.

## Mise en production d'une version

Une version majeure ou mineure (`X.Y.0`) naît de la fusion d'une branche de version dans `main`, avec un tag `vX.Y.0` sur
le commit de fusion. Marche à suivre complète (documentation, journal, captures, contrôles, fusion, vérification en ligne,
suppression de la branche) : [.claude/skills/release/SKILL.md](../../.claude/skills/release/SKILL.md) (en anglais).
`python3 scripts/verify_live.py` attend la publication, puis vérifie que le site public sert bien la version et le commit
voulus et que ses pages principales s'affichent sans erreur.
