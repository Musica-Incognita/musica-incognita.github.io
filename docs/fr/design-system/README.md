# Design system de Musica Incognita

*[English](../../design-system/README.md) · Français*

Ce dossier décrit le design system du site. Il est né d'un état des lieux (décembre 2026, commit `dd9905a`) ; les
écarts relevés ont ensuite été corrigés (voir [findings.md](findings.md)) et la description mise à jour.

- Décrit d'après `src/style.css`, `src/index.html` et le code de `src/` (fichiers : [architecture.md](../architecture.md)).
- Seule source de vérité : le code. Si ce document et le code divergent, c'est le code qui fait foi.
- Les valeurs de couleur de famille ont été lues dans la page rendue (elles sont calculées en JavaScript).

## Sommaire

| Fichier | Contenu |
|---|---|
| [foundations.md](foundations.md) | Principes, tokens (couleurs, typographie, espacements, rayons, traits, ombres, dimensions, durée), couleurs de famille, icônes, logo, drapeaux |
| [components.md](components.md) | Échelle des tailles xs à xl, variantes génériques, inventaire des composants : boutons, champs, menus flottants, pastilles, filtres, bandeaux, cartes, tableaux, infobox, listes d'albums… |
| [pages.md](pages.md) | Gabarits des pages (accueil, famille, sous-genre, artiste, classement, à propos, 404) et ordre de leurs blocs |
| [web.md](web.md) | Mise en page sur ordinateur (plus de 1 000 px de large) |
| [mobile.md](mobile.md) | Différences sur mobile et tablette à la verticale (1 000 px de large ou moins) |
| [Catalogue](https://musica-incognita.github.io/docs/design-system/catalogue.fr.html) | Catalogue visuel : tous les composants dans toutes les tailles (xs à xl) et variantes (généré par `scripts/catalogue.py` lors de la construction ; mise en page : `catalogue.css`) |
| [findings.md](findings.md) | Écarts relevés pendant l'état des lieux et corrections apportées |
| [screenshots/](../../design-system/screenshots/) | Captures de référence, web et mobile, thèmes clair et sombre, refaites à chaque version majeure ou mineure (voir ci-dessous) |

## En bref

- **Esprit** : un disquaire indépendant où l'on flâne entre les bacs. Chaque famille de styles a sa couleur, comme les
  intercalaires colorés d'un bac à disques, et cette couleur est reprise sur toutes ses pages.
- **Couleurs** : fond blanc et encre presque noire ; une couleur par famille, en oklch ; gris ardoise neutre pour les liens
  (couleur de la famille sur ses pages) ; or pour les albums classés (★). Thème clair et sombre par `light-dark()`.
- **Typographie** : Archivo (600, 700, 800) pour les titres, Inter pour le texte, toutes deux hébergées avec le site (`src/static/assets/fonts/`, licence SIL OFL 1.1).
- **Mise en page** : barre du haut, colonne de filtres à gauche, contenu à droite ; chaque page s'ouvre sur un bandeau
  teinté de la couleur de sa famille. Les paramètres s'ouvrent dans un tiroir à droite. Sur mobile, les filtres passent dans un tiroir et les tableaux deviennent des fiches.
- **Règle de fabrication** : pas de valeur en dur ni d'attribut `style` dans le code, seulement les tokens du `:root`.
  Les couleurs de famille passent par l'attribut `data-fam` et une feuille de style générée.

## Où vivent les choses

| Élément | Emplacement |
|---|---|
| Tokens (variables CSS) | bloc `:root` en tête de `src/style.css` |
| Couleurs de famille (calcul) | `FAM_COLOR`, `TONES`, `famVars()`, `solid()`, `vivid()` dans `src/families.js` ; règles `[data-fam]` dans `<style id="fam-colors">` |
| Ordre des familles à l'accueil | `FAM_COLS` dans `src/families.js` |
| Icônes de composition | `ICO` dans `src/app.js` ; icônes de boutons en SVG dans `src/index.html` |
| Logo | `src/static/assets/logo.svg` (un seul logo pour les deux thèmes) et ses icônes PNG/ICO, générés par `scripts/logo.py` et `scripts/icons.py` |
| Police des drapeaux | `src/static/assets/fonts/TwemojiCountryFlags.woff2` |
| Fichiers servis | dossier `_site/` construit par `scripts/build.py` (pages, `assets/app.css`, `app.js`, `db.js`, copie de `src/static/`) et publié par GitHub Actions |

## Captures

Refaites à chaque version majeure ou mineure (2.5 → 2.6, 2.x → 3.0), pas à chaque version de build (2.5.1 → 2.5.2),
par `python3 scripts/make.py screenshots` (liste dans `scripts/screenshots.py`), sur le site servi en local, en anglais sauf les accueils montrés dans les documents en français, sans
défilement :

| Fichier | Adresse | Taille | Thème |
|---|---|---|---|
| `web-home.png`, `web-home-dark.png` | `/` | 1400 × 1100 | clair, sombre |
| `web-home-by-artists.png` | `/`, trié par nombre d'artistes | 1400 × 1100 | clair |
| `web-family.png` | `/family/rock/` | 1400 × 1100 | clair |
| `web-subgenre.png` | `/subgenre/british-invasion/` | 1400 × 1100 | clair |
| `web-artist.png`, `web-artist-dark.png` | `/artist/the-beatles/` | 1400 × 1000 | clair, sombre |
| `web-filters.png` | `/?country=FR&decade=1970` | 1400 × 1000 | clair |
| `web-ranking.png` | `/ranking/` | 1400 × 1000 | clair |
| `web-graph.png`, `web-graph-subgenre.png` | `/graph/`, `/graph/british-invasion/` | 1400 × 1100 | clair |
| `mobile-graph.png` | `/graph/british-invasion/` | 400 × 1000 | clair |
| `mobile-home.png`, `mobile-subgenre.png`, `mobile-artist.png`, `mobile-ranking.png` | mêmes pages | 400 × 1000 | clair |
| `mobile-filter-drawer.png` | `/`, bouton Filtres ouvert | 400 × 1000 | clair |
| `mobile-home-collapsed.png` | `/`, bandeau replié | 400 × 1000 | clair |
| `web-settings.png` | `/`, tiroir « Paramètres » ouvert | 1400 × 1000 | clair |
| `docs/screenshots/home-en.png`, `home-fr.png` (les deux README) | `/?lang=en`, `/?lang=fr` | 1400 × 1100 | clair |
| `docs/screenshots/classical-home-en.png`, `classical-home-fr.png`, `classical-home-dark.png` | `/classical/` | 1400 × 1100 | clair, sombre |
| `docs/screenshots/classical-family.png` | `/classical/family/opera/` | 1400 × 1100 | clair |
| `docs/screenshots/classical-repertoire.png`, `classical-work.png`, `classical-composer.png`, `classical-composers.png` | Trio romantique, *Requiem* de Mozart, Clara Schumann, `/classical/composers/` | 1400 × 1000 | clair |
| `docs/screenshots/classical-mobile-home.png`, `classical-mobile-repertoire.png`, `classical-mobile-work.png`, `classical-mobile-filter-drawer.png` | mêmes pages, et bouton Filtres ouvert | 400 × 1000 | clair |
