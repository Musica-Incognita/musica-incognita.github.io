# Design system de Musica Incognita

Ce dossier décrit le design system du site. Il est né d'un état des lieux (décembre 2026, commit `dd9905a`) ; les
écarts relevés ont ensuite été corrigés (voir [constats.md](constats.md)) et la description mise à jour.

- Décrit d'après `src/style.css`, `src/app.js` et `src/index.html`.
- Seule source de vérité : le code. Si ce document et le code divergent, c'est le code qui fait foi.
- Les valeurs de couleur de famille ont été lues dans la page rendue (elles sont calculées en JavaScript).

## Sommaire

| Fichier | Contenu |
|---|---|
| [fondations.md](fondations.md) | Principes, tokens (couleurs, typographie, espacements, rayons, traits, ombres, dimensions, durée), couleurs de famille, icônes, logo, drapeaux |
| [composants.md](composants.md) | Échelle des tailles xs à xl, variantes génériques, inventaire des composants : boutons, champs, menus flottants, pastilles, filtres, bandeaux, cartes, tableaux, infobox, listes d'albums… |
| [pages.md](pages.md) | Gabarits des pages (accueil, famille, sous-genre, artiste, classement, à propos, 404) et ordre de leurs blocs |
| [web.md](web.md) | Mise en page sur ordinateur (plus de 800 px de large) |
| [mobile.md](mobile.md) | Différences sur mobile (800 px de large ou moins) |
| [Catalogue](https://musica-incognita.github.io/docs/design-system/catalogue.html) | Catalogue visuel : tous les composants dans toutes les tailles (xs à xl) et variantes (généré par `scripts/catalogue.py` lors de la construction ; mise en page : `catalogue.css`) |
| [constats.md](constats.md) | Écarts relevés pendant l'état des lieux et corrections apportées |
| [captures/](captures/) | Captures de référence, web et mobile, thèmes clair et sombre, refaites à chaque version majeure ou mineure (voir ci-dessous) |

## En bref

- **Esprit** : un disquaire indépendant où l'on flâne entre les bacs. Chaque famille de styles a sa couleur, comme les
  intercalaires colorés d'un bac à disques, et cette couleur est reprise sur toutes ses pages.
- **Couleurs** : fond blanc et encre presque noire ; une couleur par famille, en oklch ; bleu électrique pour les liens ;
  or pour les albums classés (★). Thème clair et sombre par `light-dark()`.
- **Typographie** : Archivo (700, 800) pour les titres, Inter pour le texte, toutes deux hébergées avec le site (`src/static/assets/fonts/`, licence SIL OFL 1.1).
- **Mise en page** : barre du haut, colonne de filtres à gauche, contenu à droite ; chaque page s'ouvre sur un bandeau
  teinté de la couleur de sa famille. Sur mobile, les filtres passent dans un tiroir et les tableaux deviennent des fiches.
- **Règle de fabrication** : pas de valeur en dur ni d'attribut `style` dans le code, seulement les tokens du `:root`.
  Les couleurs de famille passent par l'attribut `data-fam` et une feuille de style générée.

## Où vivent les choses

| Élément | Emplacement |
|---|---|
| Tokens (variables CSS) | bloc `:root` en tête de `src/style.css` |
| Couleurs de famille (calcul) | `FAM_COLOR`, `TONES`, `famVars()`, `solid()`, `vivid()` dans `src/app.js` ; règles `[data-fam]` dans `<style id="fam-colors">` |
| Ordre des familles à l'accueil | `FAM_COLS` dans `src/app.js` |
| Icônes de composition | `ICO` dans `src/app.js` ; icônes de boutons en SVG dans `src/index.html` |
| Logo | `src/static/assets/logo.svg` (un seul logo pour les deux thèmes) et ses icônes PNG/ICO, générés par `scripts/logo.py` et `scripts/icons.py` |
| Police des drapeaux | `src/static/assets/fonts/TwemojiCountryFlags.woff2` |
| Fichiers servis | dossier `_site/` construit par `scripts/build.py` (pages, `assets/app.css`, `app.js`, `db.js`, copie de `src/static/`) et publié par GitHub Actions |

## Captures

Refaites à chaque version majeure ou mineure (2.5 → 2.6, 2.x → 3.0), pas à chaque version de build (2.5.1 → 2.5.2),
par `python3 scripts/make.py captures` (liste dans `scripts/captures.py`), sur le site servi en local, en français sauf la capture du README (anglais), sans
défilement :

| Fichier | Adresse | Taille | Thème |
|---|---|---|---|
| `web-accueil.png`, `web-accueil-sombre.png` | `/` | 1400 × 1100 | clair, sombre |
| `web-famille.png` | `/family/rock/` | 1400 × 1100 | clair |
| `web-sous-genre.png` | `/subgenre/british-invasion/` | 1400 × 1100 | clair |
| `web-artiste.png`, `web-artiste-sombre.png` | `/artist/the-beatles/` | 1400 × 1000 | clair, sombre |
| `web-filtres.png` | `/?country=FR&decade=1970` | 1400 × 1000 | clair |
| `web-classement.png` | `/ranking/` | 1400 × 1000 | clair |
| `mobile-accueil.png`, `mobile-sous-genre.png`, `mobile-artiste.png`, `mobile-classement.png` | mêmes pages | 400 × 1000 | clair |
| `mobile-tiroir-filtres.png` | `/`, bouton Filtres ouvert | 400 × 1000 | clair |
| `docs/screenshots/home-en.png` (README) | `/?lang=en` | 1400 × 1100 | clair |
