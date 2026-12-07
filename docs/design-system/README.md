# Design system de Musica Incognita : état des lieux

Ce dossier décrit le design system **tel qu'il existe dans le site aujourd'hui**, sans rien proposer ni modifier. Il
servira de base à un travail ultérieur.

- Relevé : décembre 2026, d'après `src/style.css`, `src/app.js` et `src/index.html` (commit `dd9905a`).
- Seule source de vérité : le code. Si ce document et le code divergent, c'est le code qui fait foi.
- Les valeurs de couleur de famille ont été lues dans la page rendue (elles sont calculées en JavaScript).

## Sommaire

| Fichier | Contenu |
|---|---|
| [fondations.md](fondations.md) | Principes, tokens (couleurs, typographie, espacements, rayons, traits, ombres, dimensions, durée), couleurs de famille, icônes, logo, drapeaux |
| [composants.md](composants.md) | Inventaire des composants : boutons, champs, menus flottants, pastilles, filtres, bandeaux, cartes, tableaux, infobox, listes d'albums… |
| [pages.md](pages.md) | Gabarits des six types de pages et ordre de leurs blocs |
| [web.md](web.md) | Mise en page sur ordinateur (plus de 800 px de large) |
| [mobile.md](mobile.md) | Différences sur mobile (800 px de large ou moins) |
| [constats.md](constats.md) | Écarts et incohérences relevés pendant l'état des lieux (sans correction) |
| [captures/](captures/) | Captures de référence, web et mobile, thèmes clair et sombre |

## En bref

- **Esprit** : un disquaire indépendant où l'on flâne entre les bacs. Chaque famille de styles a sa couleur, comme les
  intercalaires colorés d'un bac à disques, et cette couleur est reprise sur toutes ses pages.
- **Couleurs** : fond blanc et encre presque noire ; une couleur par famille, en oklch ; bleu électrique pour les liens ;
  or pour les albums classés (★). Thème clair et sombre par `light-dark()`.
- **Typographie** : Archivo (800) pour les titres, Inter pour le texte, toutes deux chargées depuis Google Fonts.
- **Mise en page** : barre du haut, colonne de filtres à gauche, contenu à droite ; chaque page s'ouvre sur un bandeau
  teinté de la couleur de sa famille. Sur mobile, les filtres passent dans un tiroir et les tableaux deviennent des fiches.
- **Règle de fabrication** : pas de valeur en dur ni d'attribut `style` dans le code (seulement les tokens). Cette règle
  est largement suivie, avec quelques exceptions listées dans [constats.md](constats.md).

## Où vivent les choses

| Élément | Emplacement |
|---|---|
| Tokens (variables CSS) | bloc `:root` en tête de `src/style.css` |
| Couleurs de famille (calcul) | `FAM_COLOR`, `TONES`, `famVars()`, `solid()`, `vivid()` dans `src/app.js` |
| Ordre des familles à l'accueil | `FAM_COLS` dans `src/app.js` |
| Icônes de composition | `ICO` dans `src/app.js` ; icônes de boutons en SVG dans `src/index.html` |
| Logo | `assets/logo.svg`, généré par `scripts/logo.py` |
| Police des drapeaux | `assets/fonts/TwemojiCountryFlags.woff2` |
| Fichiers servis | `index.html`, `assets/app.css`, `assets/app.js`, `assets/db.js`, générés par `scripts/build.py` |
