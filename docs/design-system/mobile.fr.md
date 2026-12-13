# Mise en page sur mobile (800 px ou moins)

*[English](mobile.md) · Français*

Tout ce qui n'est pas listé ici est identique à l'ordinateur. Règles dans le bloc `@media (max-width:800px)` de
`src/style.css` : c'est le seul point de rupture. Les éléments propres au mobile (`.mob`, `.drawer-top`, `#ov`) sont
masqués par défaut et affichés dans ce bloc.

| Accueil | Tiroir des filtres | Sous-genre | Classement |
|---|---|---|---|
| ![](screenshots/mobile-home.png) | ![](screenshots/mobile-filter-drawer.png) | ![](screenshots/mobile-subgenre.png) | ![](screenshots/mobile-ranking.png) |

## Tokens modifiés
- `--control-h` : 44 px (au lieu de 40) ; `--check` : 20 px (au lieu de 16). Cibles tactiles plus grandes.

## En-tête sur deux lignes
```
┌───────────────────────────────────────────────┐
│ ◉ Musica    [ 🔍 Chercher un artiste…       ]  │
│   Incognita                                   │
│ (  ⚟  )  (  ⚄  )  (  ★  )  (  ◍  )  (  ⚙  )   │
└───────────────────────────────────────────────┘
```
- Rangée qui passe à la ligne (`flex-wrap`), hauteur automatique, marges `--s-3` sur les côtés, 15 px en haut et 14 px en bas (plus le filet) : 130 px en tout. La page (`body` en colonne) remplit l'écran visible
  (`--viewport-h` : `100dvh`) et le contenu prend le reste : une page courte ne défile pas.
- Ligne 1 : logo + nom du site sur deux lignes (`--t-title-mob` ; sous 360 px, logo seul, nom gardé pour les lecteurs d'écran), puis la
  recherche, qui prend le reste ; ses suggestions occupent toute la largeur de l'écran. Tant que la recherche a le focus,
  le nom du site se replie en `--dur` (le logo reste) et la recherche s'élargit ; l'inverse en la quittant (sans animation si l'utilisateur réduit les animations).
- Ligne 2 : cinq pastilles à icône seule de même largeur, qui se partagent toute la ligne, à `--s-2` l'une de l'autre : « Filtres »
  (avec badge du nombre de filtres actifs : pastille `--link`), « Artiste au hasard », « Classement », « Carte », « Paramètres » (tiroir, voir plus bas).
- Masqués : le bouton ☰, les libellés de « Classement », « Carte » et « Artiste au hasard », la touche `/`.
- Champs en `--t-lead` (16 px), pour éviter le zoom automatique d'iOS ; texte d'aide en `--t-ui`.

## Filtres en tiroir
- La colonne devient un tiroir fixé à gauche (`--drawer-w` : 330 px ou 86 % de l'écran), fond `--bg`, ombre `--shadow-drawer`,
  ouvert par le bouton « Filtres » (glissement en `--dur`).
- Voile `--scrim` derrière ; la page ne défile plus tant que le tiroir est ouvert.
- En tête du tiroir : « Filtres » et bouton « Fermer ».
- Lignes plus hautes : cases et sous-genres avec marge `--s-2`, options des listes avec `--s-3`, texte en `--t-body`.

## Paramètres en tiroir
- Même tiroir que les filtres, venu de la droite, du côté de son bouton : `.setmenu` fixe, `--drawer-w`, mêmes ombre, voile et durée ; « Paramètres »
  et un bouton « Fermer » en haut, le lien « À propos » et le numéro de version en bas.
- Chaque libellé au-dessus de son choix, qui prend toute la largeur, en `--control-h`.
- `src/app.js` sort le menu de l'en-tête à cette largeur (il resterait sinon sous le voile). Fermé par « Fermer », Échap ou le voile, focus
  rendu au bouton ; le reste de la page est hors d'atteinte (`inert`) tant qu'il est ouvert.

## Contenus
- `main` sans filet ; contenu pleine largeur.
- `h3` en `--t-md`.
- Fiche artiste : bandeau réduit au nom, centré (fil d'Ariane masqué) ; bloc des informations pleine largeur collé au
  bandeau, sans sa légende « Informations générales » (masquée à l'écran, gardée pour les lecteurs d'écran) ;
  titres « Albums incontournables » et « Artistes proches » centrés. Artiste sans groupe ni membre à afficher : nom centré
  en hauteur dans le bandeau, qui garde la même hauteur.
- Famille, sous-genre, artiste et recherche filtrée : le bandeau entier (`.ph.stay`, avec son filet) reste collé sous l'en-tête au défilement, sans aucun mouvement.
- Accueil : une seule colonne de cartes ; chiffres clés plus serrés (`--s-4`). Au défilement, le bandeau passe de déplié à replié : titre et introduction sortent de l'écran, seuls les chiffres clés se collent sous l'en-tête, au-dessus des cartes. Le triangle pointe alors vers le bas : il ramène en haut, bandeau déplié.
- Bandeaux collés : pas sur un écran de moins de 480 px de haut (téléphone couché), qu'ils rempliraient.
- Classement et carte du monde : le fil d'Ariane et le titre ne bougent pas, le sous-titre glisse dessous, puis le filet
  multicolore (`.ph-line.rainbow`) se colle sous le titre (`.ph.roll`, `.ph-t`).
- Classement : sous-titre sur quatre lignes, la présentation sur une (`.intro`, `--intro-fs`), puis `--list-lines` (3) lignes de classements, les
  plus longs d'abord, coupées par « … » après le dernier nom qui tient en entier (`listsClip()` ; ils sont tous sur la page « À propos ») ; pages sur une ligne :
  flèches « première » et « précédente » au bord gauche, « suivante » et « dernière » au bord droit, et entre elles les centaines, trois à la
  fois, qui défilent au doigt.
- Recherche filtrée : sous-titre (liste des filtres) coupé à `--cut-lines` (5) lignes, avec « … » ; les filtres sont dans le tiroir.
- **Infobox** : ne flotte plus, pleine largeur, au-dessus du texte.
- **Tableaux en fiches** : chaque ligne devient une carte (bordure `--line`, rayon `--r-md`, fond `--box`, marge
  `--s-3`) ; la ligne d'en-têtes disparaît et chaque valeur est précédée de son libellé (« Origine : … », en `--t-xs`
  `--mut`). Le numéro et le nom restent sur la même ligne, le nom en `--t-lead`. Au classement, rang et « ex æquo »
  sont sur une ligne.
