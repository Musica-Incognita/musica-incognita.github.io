# Constats de l'état des lieux et corrections

*[English](../../design-system/findings.md) · Français*

L'état des lieux de décembre 2026 avait relevé 14 écarts (le 15e a été relevé plus tard). Ils ont été traités en trois itérations de correction et de
vérification (rendu comparé à la version précédente, contrôles automatiques, tests des interactions). Ce tableau
garde la trace de chaque constat et de ce qui a été fait.

| # | Constat | Statut | Ce qui a été fait |
|---|---|---|---|
| 1 | Logo peu visible en thème sombre (disque noir sur fond presque noir) | Corrigé | Disque gris anthracite et liseré plus marqué ; d'abord variante sombre, puis logo unique des deux thèmes (choix de l'utilisateur) |
| 2 | Titres de groupe en deux tailles (filtres en `--t-sm`, en-têtes de tableau et sous-titres d'infobox en `--t-xs`) | Corrigé | Tous en Inter 500 `--t-sm` ; seule la couleur change (`--fg` dans les filtres, `--mut` ailleurs) |
| 3 | Aplats de famille clairs (texte encre) ou foncés (texte blanc) mélangés sur le mur de l'accueil | Conservé, voulu | Chaque aplat est la couleur la plus vive qui garde un contraste de 5:1 (texte blanc) ou 7:1 (texte encre). Tout forcer en foncé ternirait la pop, le punk, l'électronique et les familles vertes, dont les couleurs ont été choisies une par une. La règle est documentée dans [foundations.md](foundations.md#couleurs-de-famille) |
| 4 | Tokens inutilisés `--h` et `--s-10` | Corrigé | Supprimés |
| 5 | Variables posées par le JavaScript absentes du `:root` | Corrigé | `--fcl`, `--fcd`, `--fsl`, `--fsd`, `--on-fs` (teinte par défaut 45°) et `--rainbow` sont déclarées dans le `:root`, avec un commentaire |
| 6 | Une vingtaine de valeurs en dur hors `:root` | Corrigé | Nouveaux tokens : `--search-w`, `--col-min`, `--text-w`, `--label-w`, `--menu-h`, `--sugg-h`, `--drawer-w`, `--viewport-h`, `--hero-pad`, `--chev`, `--chev-gap`, `--chev-bw`, `--inline-ico-size`, `--inline-ico-shift`, `--underline-offset`, `--focus-offset`, `--t-title-mob`, `--tr-caps`, `--lh-none`, `--lh-card`, `--o-dim`, `--o-soft`, `--mix-tint`, `--mix-tile`. Restent en dur, par nature : `100%`, `50%` (centrage), `1%` (colonne réduite au contenu), `-105%` (tiroir hors écran) |
| 7 | Couleurs en dur dans les ombres et le voile | Corrigé | Token `--shade` (`#000`) ; ombres et voile en `color-mix` de `--shade` (mêmes opacités qu'avant) |
| 8 | Attribut `style` sur les cartes de famille ; suggestions affichées par `style.display` | Corrigé | Couleurs de famille dans une feuille générée (`[data-fam]`), posées par l'attribut `data-fam` ; suggestions ouvertes par la classe `.open`. Plus aucun attribut `style` ni `.style` dans le code |
| 9 | Règle `.crumb` en double | Corrigé | Une seule règle |
| 10 | Classe `.hlink` sans style | Corrigé | Retirée du HTML |
| 11 | Commentaire de `src/style.css` périmé (artefact supprimé, rupture à 1180 px) | Corrigé | Renvoie à `docs/design-system/`, annonce le seul point de rupture (800 px alors, 1 000 px aujourd'hui) et liste les noms des composants |
| 12 | Deux mécanismes pour masquer les éléments du mobile | Corrigé | Un seul : `.mob`, `.drawer-top` et `#ov` sont masqués par défaut et affichés dans le bloc mobile ; la requête `min-width: 801px` est supprimée |
| 13 | Pas de nom de composant stable | Corrigé | Tableau des noms et sélecteurs en tête de [components.md](components.md), repris dans le commentaire d'en-tête de `src/style.css` |
| 14 | Calcul et valeurs des couleurs de famille seulement dans les commentaires du code | Corrigé | Décrits dans [foundations.md](foundations.md#couleurs-de-famille), avec le tableau des valeurs |
| 15 | Valeurs sans unité écrites en dur, non repérées par le premier contrôle (qui ne cherchait que les nombres avec unité) : interligne `1` des chiffres de l'accueil, graisses 400 à 800, z-index 5/10/15/20, angle du chevron, 2 lignes du bloc coupé | Corrigé | Tokens `--lh-none`, `--fw-*`, `--z-*`, `--chev-rot`, `--clip-lines` ; rendu inchangé |

## Changements visibles

Les corrections n'ont pas changé le DOM des pages (hors attributs techniques) ni la mise en page, sauf :
- le logo de l'en-tête en thème sombre (constat 1) ;
- les en-têtes de tableau et les sous-titres d'infobox, un peu plus grands (12 → 13 px, constat 2), ce qui décale
  légèrement le contenu situé en dessous.
