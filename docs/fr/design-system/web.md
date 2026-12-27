# Mise en page sur ordinateur (plus de 1 000 px)

*[English](../../design-system/web.md) · Français*

![Accueil sur ordinateur](../../design-system/screenshots/web-home.png)

## Grille générale

```
┌──────────────────────────────────── en-tête (85 px, collant) ───────────────────────────────────┐
│ ◉ Musica Incognita      [ 🔍 Chercher un artiste…            / ]  ⚄ Artiste au hasard  ★ Classement  ◍ Carte  ⚙ │
├──────────────┬──────────────────────────────────────────────────────────────────────────────────┤
│ Filtres      │ (Filtres actifs)                                                                 │
│ 280 px       │ ┌ bandeau teinté pleine largeur ─────────────────────────────────────────────┐   │
│ collant,     │ │ fil d'Ariane / titre / sous-titre                                           │   │
│ défile       │ └──────────────────────────── filet 4 px couleur de famille ──────────────────┘   │
│ seul         │ contenu (marges latérales --gutter : 16 à 40 px)          ┌ infobox 300 px ┐      │
│              │ (fiche artiste : colonne d'informations 380 px collée à droite, du bandeau au pied)   │
│ fond --page  │ fond --bg, filet gauche --line                            └────────────────┘      │
└──────────────┴──────────────────────────────────────────────────────────────────────────────────┘
```

- `.layout` : grille `--side-w` (280 px) + reste. Le bouton ☰ masque la colonne (`body.side-off`), le contenu prend
  alors toute la largeur ; le choix est mémorisé.
- La colonne des filtres est collante sous l'en-tête et défile seule (barre de défilement fine) ; son en-tête
  (« Filtres » et bouton de repli, sans marge haute) reste fixe quand elle défile ; « Réinitialiser les filtres » est
  séparé du reste par l'espacement seul (pas de filet).
- `main` : fond `--bg`, filet gauche `--line`, marge basse `--foot-p` (comme au-dessus de la signature du pied de page). Contenu dans `.w` avec des marges `--gutter`.
  Le filet du pied de page va de la colonne des filtres au bord droit de l'écran (marges `--gutter` intérieures).

## En-tête
- Une ligne de `--header-h` (85 px), collante, fond `--bg`, filet bas `--line`, marges `0 --s-6`, écart `--s-3`.
- Ordre : logo + titre (centrés sur la colonne des filtres ouverte ; ils ne bougent pas quand elle est repliée) · recherche (prend toute la place restante) · « Artiste au hasard » · « Classement des albums » ·
  « Carte » · « Graphe » (site principal) · « Paramètres » (roue dentée : thème et langue). Les boutons ont la largeur de leur texte, avec le même
  écart `--s-3` entre chacun et avec la recherche.
- Écran moyen, pour rester sur une ligne : de 1 001 à 1 250 px, « Artiste au hasard », « Classement des albums », « Carte » et « Graphe »
  deviennent ensemble des boutons ronds à icône seule (libellé en infobulle) : tous les boutons ont leur texte, ou aucun.
- L'étoile de « Classement des albums » a la couleur des autres icônes (dorée partout ailleurs).
- Colonne des filtres : titre « Filtres » et, à droite, bouton pour la replier (flèche vers l'extérieur) ; repliée, elle
  devient un rail de `--rail-w` qui ne garde que le bouton menu (☰). Ouverture et fermeture animées en JS (largeur,
  `--dur-side`, `--ease-side` ; aucune animation si l'utilisateur réduit les animations), état mémorisé (`mi-side`).
- Les éléments propres au mobile (bouton « Filtres », en-tête du tiroir des filtres) sont masqués ; le bloc mobile les affiche.

## Contenus
- **Accueil** : bandeau centré, puis cartes de familles en une, deux ou trois colonnes d'au moins 330 px (`.cols`), écart
  `--s-4` ; sur deux colonnes, celle du milieu est partagée entre les deux autres (voir `FAM_COLS` dans [foundations.md](foundations.md)).
- **Infobox** : flotte à droite du texte (300 px), le texte et les listes l'entourent.
- **Tableaux** : vrais tableaux, en-têtes visibles, survol de ligne.

## Points de rupture
- 1 000 px : passage à la mise en page mobile (voir [mobile.md](mobile.md)) ; en dessous, les filtres et la colonne d'informations laisseraient trop peu de place aux albums.
- De 1 001 à 1 250 px (tablette à l'horizontale) : colonne d'informations de 320 px au lieu de 380 ; sur la fiche artiste, valeurs longues sur trois lignes au lieu de deux si l'écran fait plus de 700 px de haut.
- Colonnes de l'accueil : selon la largeur du contenu, pas de l'écran (conteneur `.fams`) : deux à partir de 676 px, trois à partir de 1022 px.
