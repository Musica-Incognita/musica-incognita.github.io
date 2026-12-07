# Constats de l'état des lieux

Écarts relevés en décrivant le site, **sans correction** : ils serviront à la prochaine étape. Classés du plus visible
au plus technique.

## Visuel

1. **Logo en thème sombre** : le disque noir se confond avec le fond de l'en-tête (`#121214`) ; seuls l'étiquette,
   le liseré et les reflets restent visibles.
2. **Deux familles de texte d'interface pour un même rôle** : les libellés de groupe des filtres sont en `--t-sm` 600,
   alors que les en-têtes de tableau et les sous-titres d'infobox (`.hd`) sont en `--t-xs` 600. Trois rôles proches
   (« titre de groupe ») utilisent deux tailles.
3. **Aplats de famille clairs ou foncés** : selon la teinte, l'aplat des cartes et de l'infobox porte un texte blanc
   (rock, jazz…) ou encre (pop, punk, électronique…). C'est voulu (contraste), mais le mur de l'accueil mélange les
   deux.

## Tokens

4. **Tokens définis mais inutilisés** : `--h` (265) et `--s-10` (64 px).
5. **Variables posées par le JavaScript et absentes du `:root`** : `--rainbow`, `--fcl`, `--fcd`, `--fsl`, `--fsd`,
   `--tbl`, `--on-fs`. Elles ne sont documentées que dans les commentaires du code.
6. **Valeurs en dur dans le CSS** (hors `:root`), contraires à la règle « que des tokens » :
   - largeurs et hauteurs : recherche 720 px, colonnes de l'accueil 340 px, menu déroulant 280 px, suggestions 60 vh,
     tiroir `min(330px, 86vw)`, chapeau 72 ch, libellé d'infobox 40 % ;
   - chevron de l'arbre des styles : 6 px, marge 5 px, trait 1,6 px ;
   - décalages : soulignement 3 px (deux fois), contour de focus 2 px, icône de composition −0,14 em ;
   - titre mobile : `clamp(14px, 4.4vw, …)` (14 px n'est pas dans l'échelle `--t-*`) ;
   - bandeau d'accueil : `clamp(--s-6, 3.5vw, --s-9)` ;
   - divers : approche des boutons de langue 0,04 em, opacités 0,4 (`.dim`) et 0,7 (croix des sélections),
     interlignes 1 et 1,1 (titre du site, cartes), 11 % et 12 % de teinte (`--tint`, cartes en sombre).
7. **Couleurs en dur dans les ombres et le voile** : `#0002`, `#0004`, `#0007`, alors que le reste passe par des tokens
   nommés.

## Code

8. **Attribut `style` en ligne** : chaque carte de famille de l'accueil reçoit ses variables de couleur par un
   attribut `style="…"` (seule exception à la règle « pas d'attribut style » dans le HTML généré). Le menu de
   suggestions est affiché ou masqué par `style.display` en JavaScript, au lieu d'une classe comme `.ms.open`.
9. **Règle CSS en double** : `.crumb` est déclaré deux fois de suite (taille et couleur, puis marge).
10. **Classe sans style** : `.hlink` (bouton « Classement des albums ») n'a aucune règle CSS.
11. **Commentaire périmé en tête de `src/style.css`** :
    - il renvoie au design system « Musica Incognita — Design system », un artefact claude.ai supprimé ;
    - il annonce un point de rupture à 1180 px (« bandeau d'accueil sur une colonne ») qui n'existe plus dans le CSS.
12. **Deux mécanismes de masquage du mobile** : `.mob` (masqué sur ordinateur, `inline-flex` sur mobile) et une
    requête `min-width: 801px` pour `#ov` et `.drawer-top`.

## Documentation

13. **Pas de nom de composant stable** : les composants sont désignés par leurs sélecteurs (`ul.inl li`, `.ms .sel > span`,
    `table.wt`…). Plusieurs composants partagent une même règle (les pastilles sm et md), ce qui rend leur frontière
    floue.
14. **Couleurs de famille** : le calcul (contraste 5:1 et 7:1, règles par teinte) n'est décrit que dans les
    commentaires de `src/app.js`, et les valeurs obtenues n'apparaissent nulle part en clair (voir le tableau de
    [fondations.md](fondations.md#couleurs-de-famille)).
