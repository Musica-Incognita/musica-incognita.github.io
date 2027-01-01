# Fondations

*[English](../../design-system/foundations.md) · Français*

Toutes les valeurs ci-dessous sont des variables CSS du bloc `:root` de `src/style.css`, sauf mention contraire.

## Principes (commentaire d'en-tête de `src/style.css`)

| Axe | Énoncé |
|---|---|
| Voix | Au quotidien : un disquaire indépendant, pour flâner entre les bacs |
| Idée | Les intercalaires colorés d'un bac à disques : chaque famille a sa couleur, reprise sur ses pages |
| Image | Le mur de familles en couleurs pleines à l'accueil ; pochettes numérotées teintées pour les albums |
| Couleur | Blanc / encre presque noire ; couleur de famille (oklch, une teinte par famille) ; gris ardoise pour les liens ; or pour ★ |
| Typographie | Archivo 700 (titres) + Inter (texte) ; Righteous pour le seul nom du site |
| Mise en page | Barre du haut + filtres à gauche ; page en bandeau teinté puis contenu ; mobile : filtres en tiroir, tableaux en fiches |

## Thèmes

- `color-scheme: light dark` : le thème suit le système (« Auto », par défaut). Le tiroir « Paramètres » de l'en-tête
  force un thème (« Clair », « Sombre » : `data-theme="light"` ou `"dark"` sur `<html>`, mémorisé dans `localStorage`
  sous `mi-theme` ; « Auto » retire les deux).
- Chaque couleur neutre est écrite `light-dark(<clair>, <sombre>)`.
- Un petit script en ligne dans le `<head>` applique le thème mémorisé avant l'affichage, pour éviter un flash.
- Barre du navigateur (mobile) : deux `<meta name="theme-color">` (`--bg` clair et sombre) suivent le système ;
  un thème forcé leur donne à toutes deux sa couleur (`paintTheme()`).

## Couleurs neutres et sémantiques

| Token | Clair | Sombre | Usage |
|---|---|---|---|
| `--bg` | `--g-0` | `--g-0` | Fond du contenu et de l'en-tête |
| `--page` | `--g-1` | `--g-1` | Fond de page (colonne des filtres) |
| `--fg` | `#16161a` | `#ececf0` | Texte principal |
| `--mut` | `--g-7` | `--g-7` | Texte secondaire, compteurs, libellés (lisible jusqu'au niveau 4) |
| `--line` | `--g-3` | `--g-3` | Filets |
| `--line-strong` | `--g-6` | `--g-6` | Bordure des champs (contraste d'au moins 3) |
| `--el` | selon la surface | idem | Fond d'un élément qui doit ressortir : deux niveaux au-dessus de sa surface |
| `--el-on` / `--line-on` | `--g-1` (`--g-2` sur le niveau 1) / `--g-6` | `--g-3` / `--g-4` (`--g-4` / `--g-5` sur le niveau 1) | Fond et contour d'un bouton survolé : un niveau d'écart |
| `--btn-line` | `--g-5` | aucun | Contour des boutons et des pastilles : blancs et cernés en clair, fond `--el` sans contour en sombre |
| `--menu` | `--g-0` | `--g-1` | Fond des menus flottants (bordure `--g-4`) |
| `--box` | `--g-1` | `--g-1` | Surfaces : bloc d'informations, bandeaux d'accueil et de page, cartes, blocs de code |
| `--input` | `--g-0` | `--g-0` | Fond des champs |
| `--link` | `#41475e` | `#b4b8c8` | Liens (gris ardoise neutre), focus clavier, cases cochées, badge du bouton Filtres ; vaut `--fc` sur les pages d'une famille, d'un sous-genre ou d'un artiste (`main[data-fam]`), dans chaque sous-genre de la recherche filtrée (`.fres[data-fam]`) et pour l'artiste d'une ligne du classement agrégé (`table.rk td[data-fam]`) |
| `--gold` | `#845800` | `#f0c050` | Étoile des albums classés |
| `--gold-ink` | `#664300` | `#f0c050` | Texte des badges de classement |
| `--gold-2`, `--gold-3` / `--el-gold` | or à la clarté des gris 2 et 3 | idem | Fond des badges de classement (`--el-gold`, suit `--el`) et du bandeau « Filtres actifs » (`--gold-2`) |
| `--svc-tidal` / `-ink` | `#111111` / `#eeeeee` | `#eeeeee` / `#111111` | Lien d'écoute Tidal (fond / texte) |
| `--svc-spotify` / `-ink` | `#1ed760` / `#111111` | idem | Lien d'écoute Spotify |
| `--svc-youtube` / `-ink` | `#ff0033` / `#eeeeee` | idem | Lien d'écoute YouTube Music |
| `--svc-apple` / `-ink` | `#fa2d48` / `#eeeeee` | idem | Lien d'écoute Apple Music |
| `--svc-amazon` / `-ink` | `#34dde6` / `#111111` | idem | Lien d'écoute Amazon Music |
| `--svc-deezer` / `-ink` | `#a238ff` / `#eeeeee` | idem | Lien d'écoute Deezer |
| `--svc-qobuz` / `-ink` | `#0070ef` / `#eeeeee` | idem | Lien d'écoute Qobuz |
| `--comp-f` | `#a31a93` | `#f08ae0` | Icône féminin, cœur du pied de page |
| `--comp-m` | `#2459a3` | `#8cb4f0` | Icône masculin |
| `--comp-nb` | `#037b60` | `#6fd6b4` | Icône non binaire |
| `--comp-u` | `--mut` | `--mut` | Icône composition non vérifiée |
| `--on-fc` | `#eeeeee` | (identique) | Texte blanc sur aplat de famille foncé |
| `--ink` | `#16161a` | (identique) | Texte encre sur aplat de famille clair |
| `--shade` | `#111111` | (identique) | Couleur de base des ombres et du voile |
| `--scrim` | `--shade` à 47 % | (identique) | Voile derrière les tiroirs : paramètres, filtres (mobile) |
| `--logo` | `url(logo.svg)` | `url(logo.svg)` | Logo devant le titre du site (le même dans les deux thèmes) |

**Échelles.** Les gris, l'or et chaque famille ont les mêmes niveaux de fond (0 à 4), à la même clarté ; seule la teinte change. Les gris continuent jusqu'à 7, avec des écarts plus grands, pour les contours et le texte :

| Niveau | Gris clair | Gris sombre | Clarté (clair / sombre) | Famille | Usage |
|---|---|---|---|---|---|
| 0 | `--g-0` `#eeeeee` | `#121214` | 0,949 / 0,18 | — | Contenu, en-tête, champs |
| 1 | `--g-1` `#e4e4e6` | `#1c1c20` | 0,918 / 0,228 | `--f-1` | Surfaces : colonne des filtres, bandeaux neutres, bloc d'informations, ligne survolée |
| 2 | `--g-2` `#d8d8de` | `#28282e` | 0,885 / 0,279 | `--f-2` | Éléments sur le niveau 0, cartes et bandeaux de famille |
| 3 | `--g-3` `#cdcdd4` | `#34343c` | 0,85 / 0,328 | `--f-3` | Éléments sur le niveau 1, filets |
| 4 | `--g-4` `#c2c2cb` | `#41414b` | 0,816 / 0,379 | `--f-4` | Éléments sur le niveau 2, bordure des menus |
| 5 | `--g-5` `#a1a1ad` | `#5a5a66` | 0,712 / 0,472 | — | Contour des boutons et pastilles (`--btn-line`, en clair) |
| 6 | `--g-6` `#777781` | `#767683` | 0,573 / 0,57 | — | Contour des champs (`--line-strong`) |
| 7 | `--g-7` `#4c4c55` | `#b2b2be` | 0,42 / 0,767 | — | Texte secondaire (`--mut`) |

Ni blanc ni noir purs : le blanc du site est `#eeeeee` (`--g-0` en clair, `--on-fc`), son noir `#111111` (`--shade`, services d'écoute). Les autres niveaux clairs ont été foncés d'autant, pour garder les mêmes écarts de contraste.

**Règle des deux niveaux.** Un petit élément qui doit ressortir (bouton, pastille, badge, contrôle segmenté, compteur, ligne
choisie d'un menu) est toujours deux niveaux au-dessus de son fond : gris 2 sur blanc, gris 3 sur gris 1. Les grandes surfaces (ligne survolée d'un
tableau ou d'une liste, bandeau, colonne) n'ont qu'un niveau d'écart : sur une grande largeur, deux paraîtraient lourds. Les **boutons et pastilles** (`.btn`, `.lsw`, liens d'écoute, `.pill`, `ul.inl li`) la suivent en sombre ; en clair, ils sont blancs avec un
contour `--btn-line` (contraste d'au moins 1,9 avec la surface), ce qui les distingue des étiquettes grises (`.tag`). Les composants ne choisissent jamais leur gris : ils prennent
`--el`, que chaque surface déclare (bloc « surfaces » de `src/style.css`). Une nouvelle surface déclare son `--el`, et `--el-gold` si elle porte des badges de classement.

Deux niveaux ont au moins 1,18 de contraste entre eux ; `--fg`, `--mut` et `--link` gardent au moins 4,5 sur tous les niveaux, le texte de
famille (`--fc`) sur les niveaux 0 à 2. `tests/browser/test_contrast.py` le vérifie sur chaque sorte de page, dans les deux thèmes, sur
ordinateur et mobile : échelles, éléments sur leur fond, lignes survolées, menus, tout le texte affiché (WCAG AA), contour des champs.

## Couleurs de famille

Chaque famille de styles a une teinte (angle oklch). Au chargement, le JavaScript (`famVars()`) en dérive des
variables et les écrit dans une feuille de style générée (`<style id="fam-colors">`), sous forme de règles
`[data-fam="<famille>"]{…}`. Il suffit de poser `data-fam` sur un élément pour lui donner la couleur d'une famille :
`#main` (page courante), chaque carte `.portal` de l'accueil et chaque pastille d'artiste proche (famille de cet artiste,
pas de la page). Les valeurs par défaut (teinte 45°, accueil et
classement) sont déclarées dans le `:root` de `src/style.css`. Aucun attribut `style` n'est utilisé.

| Variable | Rôle |
|---|---|
| `--fcl` / `--fcd` | Couleur de texte et de filet, version claire / sombre |
| `--fsl` / `--fsd` | Aplat (fond plein) sous texte, version claire / sombre |
| `--on-fs` | Couleur du texte posé sur l'aplat : `--on-fc` (blanc) ou `--ink` (encre) |
| `--fc` | `light-dark(--fcl, --fcd)` : titres de cartes, numéros d'albums |
| `--fs` | `light-dark(--fsl, --fsd)` : bandeau des cartes de famille et des familles de la recherche filtrée, légende de l'infobox, filet des bandeaux de famille, sous-genre et artiste |
| `--f-1` à `--f-4` | Échelle de la famille (`famScale()`), à la clarté des gris 1 à 4 : bandeau de page et carte de l'accueil (2), éléments posés dessus (4) ; 1 et 3 en réserve. Chroma réduite pour les tons peu colorés |

**Calcul des couleurs vives** (`vivid()`, `solid()`) :
- texte et filets : clarté 0,49 en clair, 0,75 en sombre, avec la chroma la plus forte que l'écran sRGB affiche
  (plafonnée à 0,21 et 0,18) ;
- aplat : la couleur la plus vive possible, soit foncée sous texte blanc (contraste 4,5:1), soit claire sous texte encre
  (7:1). La claire l'emporte dès qu'elle atteint 80 % de la chroma de la foncée, sauf pour les bleus et violets
  (240 à 300°). Pour les verts et cyans (120 à 235°), l'aplat clair est limité à une clarté de 0,80 et une chroma de
  0,15, pour éviter un effet fluo. Une famille peut imposer l'aplat clair (`light: true`, comme la pop et la pop asiatique)
  ou sa clarté, pour le texte et l'aplat (`l`, cas du jazz : 0,42, plus foncé, à mi-chemin du blues et de la soul) ;
- certaines familles utilisent un **ton** fixe plutôt qu'une couleur vive (`TONES`) : noir (metal), bordeaux (hard rock, heavy metal & grunge, entre le rouge du rock et le noir du metal ; fonds un peu moins teintés), marron (Hip-Hop, Rap, R&B), bleu jean (country & folk), olive (drum & bass, bass music), pétrole (Moyen-Orient), gris (expérimental & BO, plus clair que le noir du metal). L'aplat noir s'éclaircit
  un peu en thème sombre ;
- les liens dans la couleur d'une famille sont en graisse medium (`--fw-medium`), quelle que soit la famille, sauf ceux du fil
  d'Ariane et du pied de page.

**Filet arc-en-ciel** (`--rainbow`, calculé par la feuille générée et recopié dans `:root` pour l'affichage avant ce calcul et le catalogue, égalité
vérifiée par un test d'interface) : dégradé horizontal des couleurs vives des familles (clarté 0,66), rangées par teinte
à partir du rouge, sous le bandeau d'accueil et les bandeaux de page hors familles, sous-genres et artistes (avec le
fond `--box`). Les familles à ton n'y figurent pas.

**Organisation à l'accueil** (`FAM_COLS`) : trois colonnes fixes de sept, huit et sept familles, chacune dans une gamme :
1. rouge vers indigo, puis bleu jean : guitares, blues, jazz et country ;
2. marron, rose, rose corail, violet, jaune acide (house, techno et dance : le smiley de l'acid house), jaune et olive : rap (la plus grande famille, en tête), pop, pop asiatique, soul, puis les trois familles électroniques ;
3. vert vers turquoise et bleu azur : musiques du monde, puis gris : expérimental et BO.

Sur deux colonnes, celle du milieu est coupée après Soul & Funk : le rap, la pop et la soul finissent la première colonne
(12 familles), la house, la techno et la dance commencent la seconde (10).

Valeurs lues dans la page rendue (thème clair pour l'aplat) :

| Col. | Famille | Identifiant | Teinte | Type | Texte clair `--fcl` | Texte sombre `--fcd` | Aplat `--fsl` | Texte sur l'aplat |
|---|---|---|---|---|---|---|---|---|
| 1 | Rock | `rock` | 25° | vive | `oklch(0.455 0.179 25)` | `oklch(0.75 0.146 25)` | `oklch(0.55 0.216 25)` | blanc `--on-fc` |
| 1 | Hard rock, Heavy metal & Grunge | `hard-rock-heavy-metal-grunge` | 20° | ton « burgundy » | `oklch(.385 .155 20)` | `oklch(.75 .12 20)` | `oklch(.39 .148 20)` | blanc `--on-fc` |
| 1 | Metal | `metal` | 0° | ton « black » | `oklch(.265 0 0)` | `oklch(.84 0 0)` | `oklch(.20 0 0)` | blanc `--on-fc` |
| 1 | Punk | `punk` | 50° | vive | `oklch(0.455 0.117 50)` | `oklch(0.75 0.161 50)` | `oklch(0.73 0.177 50)` | encre `--ink` |
| 1 | Blues | `blues` | 264° | vive | `oklch(0.455 0.210 264)` | `oklch(0.75 0.124 264)` | `oklch(0.49 0.276 264)` | blanc `--on-fc` |
| 1 | Jazz | `jazz` | 286° | vive, clarté imposée | `oklch(0.385 0.210 286)` | `oklch(0.75 0.131 286)` | `oklch(0.42 0.236 286)` | blanc `--on-fc` |
| 1 | Country & Folk | `country-folk` | 250° | ton « denim » | `oklch(.425 .10 250)` | `oklch(.77 .09 250)` | `oklch(.53 .105 250)` | blanc `--on-fc` |
| 2 | Hip-Hop, Rap, R&B | `hip-hop-rap-rnb` | 55° | ton « brown » | `oklch(.405 .09 55)` | `oklch(.76 .08 60)` | `oklch(.45 .095 55)` | blanc `--on-fc` |
| 2 | Pop | `pop` | 352° | vive, aplat clair imposé | `oklch(0.455 0.183 352)` | `oklch(0.75 0.171 352)` | `oklch(0.74 0.180 352)` | encre `--ink` |
| 2 | Pop asiatique | `asian-pop` | 12° | vive, aplat clair imposé | `oklch(0.455 0.176 12)` | `oklch(0.75 0.149 12)` | `oklch(0.74 0.157 12)` | encre `--ink` |
| 2 | Chanson & Pop francophone | `french-chanson-pop` | 328° | vive | `oklch(0.455 0.203 328)` | `oklch(0.75 0.180 328)` | `oklch(0.75 0.250 328)` | encre `--ink` |
| 2 | Soul & Funk | `soul-funk` | 308° | vive | `oklch(0.455 0.210 308)` | `oklch(0.75 0.163 308)` | `oklch(0.57 0.283 308)` | blanc `--on-fc` |
| 2 | House, Techno & Dance | `house-techno-dance` | 115° | vive | `oklch(0.455 0.100 115)` | `oklch(0.75 0.165 115)` | `oklch(0.9 0.198 115)` | encre `--ink` |
| 2 | Électronique | `electronic` | 95° | vive | `oklch(0.455 0.091 95)` | `oklch(0.75 0.149 95)` | `oklch(0.88 0.175 95)` | encre `--ink` |
| 2 | Drum & bass, Bass music | `drum-bass` | 105° | ton « olive » | `oklch(.415 .09 105)` | `oklch(.80 .10 105)` | `oklch(.45 .09 105)` | blanc `--on-fc` |
| 3 | Reggae & Caraïbes | `reggae-caribbean` | 190° | vive | `oklch(0.455 0.076 190)` | `oklch(0.75 0.126 190)` | `oklch(0.8 0.134 190)` | encre `--ink` |
| 3 | Amérique latine | `latin-america` | 165° | vive | `oklch(0.455 0.093 165)` | `oklch(0.75 0.153 165)` | `oklch(0.74 0.150 165)` | encre `--ink` |
| 3 | Afrique | `africa` | 146° | vive | `oklch(0.455 0.135 146)` | `oklch(0.75 0.180 146)` | `oklch(0.7 0.150 146)` | encre `--ink` |
| 3 | Moyen-Orient, Maghreb & Asie | `middle-east-maghreb-asia` | 195° | ton « petrol » | `oklch(.415 .08 195)` | `oklch(.80 .08 195)` | `oklch(.45 .085 195)` | blanc `--on-fc` |
| 3 | Europe de l'Ouest & du Nord | `western-northern-europe` | 212° | vive | `oklch(0.455 0.077 212)` | `oklch(0.75 0.127 212)` | `oklch(0.8 0.135 212)` | encre `--ink` |
| 3 | Europe de l'Est & Balkans | `eastern-europe-balkans` | 234° | vive | `oklch(0.455 0.092 234)` | `oklch(0.75 0.148 234)` | `oklch(0.74 0.150 234)` | encre `--ink` |
| 3 | Expérimental & BO | `experimental-soundtracks` | 0° | ton « grey » | `oklch(.435 0 0)` | `oklch(.77 0 0)` | `oklch(.53 0 0)` | blanc `--on-fc` |
## Typographie

| Token | Valeur |
|---|---|
| `--disp` | `"Archivo", system-ui, sans-serif` (titres, chiffres) |
| `--txt` | `"Inter", system-ui, -apple-system, "Segoe UI", sans-serif` (texte) |
| `--brand-font` | `"Righteous", var(--disp)` (nom du site dans l'en-tête et les images d'aperçu ; fichier réduit aux lettres du nom) |
| `--flag` | `"Twemoji Country Flags"` (drapeaux seulement) |
| `--mono` | `ui-monospace, "SF Mono", Menlo, Consolas, monospace` (code : polices du système, aucun téléchargement) |

Polices auto-hébergées dans `src/static/assets/fonts/` (servies sur `assets/fonts/`) (aucune requête vers Google), déclarées par les `@font-face` en tête de
`src/style.css` : fichiers variables, un par alphabet (latin, latin étendu, vietnamien ; plus cyrillique et grec pour
Inter), chacun téléchargé seulement si la page contient un caractère de sa plage. Les deux fichiers latins sont
préchargés (`<link rel="preload">` dans `src/index.html`). Graisses disponibles : Archivo 600 à 800 ; Inter 300 à 800 (les fichiers vont de 100 à 900).
Licences : `src/static/assets/fonts/OFL-Archivo.txt`, `OFL-Inter.txt`, `OFL-Righteous.txt`.

**Graisses**

| Token | Valeur | Usages principaux |
|---|---|---|
| `--fw-light` | 300 | Fil d'ariane, et textes de 16 px ou plus seulement : introductions (`p.lead`), années des albums sur la fiche artiste |
| `--fw-regular` | 400 | Texte courant (`body`), tous les petits textes, nom du site (Righteous, une seule graisse), boutons, champ de recherche, badge de classement, en-têtes de l'infobox |
| `--fw-medium` | 500 | Titres de groupe, en-têtes de tableau, noms dans les tableaux, sélecteur de langue |
| `--fw-semibold` | 600 | Titres de section `h3`, titre de l'infobox, titre des cartes |
| `--fw-bold` | 700 | Titres de page, cartes de famille, positions |
| `--fw-black` | 800 | Bandeau d'accueil (titre et chiffres clés) et familles dans les suggestions de recherche |

**Échelle des tailles**

Tailles en `rem` dans le code (16 px = 1 rem), données ici en px : elles suivent la taille de texte choisie dans le navigateur, comme les
hauteurs des contrôles et de l'en-tête, et les seuils de largeur des media queries et container queries.

| Token | Valeur | Usages principaux |
|---|---|---|
| `--t-2xs` | 11 px | Pastilles xs (échelle des composants) |
| `--t-xs` | 12 px | Compteurs, pastilles sm, pied de page, positions dans les classements |
| `--t-sm` | 13 px | Titres de groupe (filtres, en-têtes de tableau, sous-titres d'infobox), fil d'Ariane, infobox, bandeau « Filtres actifs », sous-genres des cartes |
| `--t-ui` | 14 px | Boutons, menus, pastilles md, tableaux, colonne des filtres |
| `--t-body` | 15 px | Texte courant |
| `--t-lead` | 16 px | Chapeaux (`p.lead`), champ de recherche, titres d'albums, numéros d'albums |
| `--t-md` | 18 px | Légende de l'infobox, rangs du classement ; `h3` sur mobile |
| `--t-lg` | 22 px | `h3`, titre du site, titres des cartes de famille |
| `--t-xl` | 24 à 36 px (`clamp`, 2,6 vw) | Chiffres du bandeau d'accueil |
| `--t-2xl` | 30 à 46 px (`clamp`, 4,2 vw) | `h2` (titre de page) |
| `--t-3xl` | 32 à 56 px (`clamp`, 4,6 vw) | Titre de l'accueil |
| `--t-title-mob` | 14 à 18 px (`clamp(--t-ui, 4,4 vw, --t-md)`) | Titre du site sur mobile |

**Interlignes et approches**

| Token | Valeur | Usage |
|---|---|---|
| `--lh-none` | 1 | Titre du site, boutons de langue, touche `/`, icônes de composition |
| `--lh-tight` | 1,05 | Titres de page |
| `--lh-card` | 1,1 | Titres des cartes de famille |
| `--lh-snug` | 1,2 | `h3`, pastilles md, légende de l'infobox |
| `--lh-body` | 1,55 | Texte courant |
| `--tr-display` | −0,025 em | Titres de page |
| `--tr-title` | −0,015 em | `h3`, titre du site, cartes de famille, chiffres |
| `--tr-caps` | 0,04 em | Boutons EN / ES / FR |

**Styles de texte**

| Élément | Style |
|---|---|
| `h2` (titre de page) | Archivo 700, `--t-2xl`, `--lh-tight`, `--tr-display` |
| `h3` (section) | Archivo 600, `--t-lg`, `--lh-snug`, `--tr-title`, marge haute `--s-7` ; un `<small>` éventuel en Inter 400 `--t-ui` `--mut` |
| Titre du site | Righteous 400 (`--brand-font`), `--t-brand` (30 px), interligne 1, sur deux lignes, vinyle `--logo-size` (56 px), aligné à gauche sur le contenu de la colonne des filtres (marge `--s-6`) ; en-tête de 80 px |
| `p.lead` (chapeau) | `--t-lead`, `--text-w` (72 caractères) de large au plus |
| Titre de groupe | Inter 500 `--t-sm` : libellés des filtres (`--fg`), en-têtes de tableau et sous-titres d'infobox (`--mut`) |
| `.sub-t`, `.hat` (sous-titre, introduction de liste) | `--t-ui`, `--mut` |
| `.crumb` (fil d'Ariane) | `--t-sm`, `--mut`, liens de même couleur |
| `.meta`, `.empty` | `--mut` |
| Corps | Inter `--t-body` / `--lh-body`, couleur `--fg` |
| Liens | `--link` (couleur de la famille sur ses pages et pour les artistes du classement, celle de l'artiste dans la pastille d'un artiste proche, gris ardoise ailleurs), sans soulignement, sauf les liens gris du texte (paragraphes, `td.t` hors de tout `[data-fam]` : accueil, À propos, API ; pas la recherche filtrée), soulignés en permanence d'un trait estompé (`--link-line`), dans la graisse du texte (500 dans la note de l'accueil) ; soulignés au survol (décalage `--underline-offset`, 3 px) |

## Espacements (pas de 4 px)

| `--s-0` | `--s-1` | `--s-2` | `--s-3` | `--s-4` | `--s-5` | `--s-6` | `--s-7` | `--s-9` |
|---|---|---|---|---|---|---|---|---|
| 2 px | 4 px | 8 px | 12 px | 16 px | 20 px | 24 px | 32 px | 48 px |

(`--s-8`, 40 px, retiré : plus utilisé depuis que la marge sous le pied de page est passée à `--s-5`, puis à `--foot-p`.)

Marge latérale du contenu : `--gutter-wide` = `clamp(16px, 3vw, 40px)` autour des cartes de l'accueil ; `--gutter` partout ailleurs : la moitié sur ordinateur,
la même sur mobile. Fil d'Ariane, titre, titres de section, textes, listes et tableaux commencent tous à `--gutter` du bord (`test_same_left_edge`). Marge haute du bandeau d'accueil : `--hero-pad` =
`clamp(--s-6, 3,5 vw, --s-9)`.

## Rayons, traits, ombres, focus

| Token | Valeur | Usage |
|---|---|---|
| `--r-sm` | 6 px | Options des menus, touche `/` |
| `--r-md` | 12 px | Menus flottants, cartes de famille, infobox, bandeau des filtres, fiches mobiles |
| `--r-lg` | 16 px | Cartes `.card` lg et xl (réserve) |
| `--r-pill` | 20 px | Boutons, champs, pastilles, sélecteur de langue (ses segments : `--s-0` de moins, pour rester parallèles) |
| `--bw` | 1 px | Bordures et filets |
| `--bw-strong` | 2 px | Contour de focus clavier |
| `--bw-accent` | 4 px | Filet de couleur sous les bandeaux de page et d'accueil |
| `--shadow-pop` | `0 10px 30px`, `--shade` à 13 % | Menus flottants |
| `--shadow-drawer` | `2px 0 24px`, `--shade` à 27 % | Tiroirs : paramètres, filtres (mobile) |
| `--ring` | halo de 4 px, `--fg` à 8 % | Focus des champs de saisie |
| `--focus-offset` | 2 px | Décalage du contour de focus |
| `--underline-offset` | 3 px | Décalage du soulignement des liens |
| `--link-line` | 45 % | Part de la couleur du lien dans le soulignement permanent des liens gris du texte |
| `--o-faint` | 0,2 | Liens de la généalogie qui ne concernent pas la case survolée (`.gr-frame.hot`) |
| `--o-dim` | 0,4 | Opacité d'un élément atténué (`.dim`) |
| `--o-soft` | 0,7 | Opacité de la croix des sélections (1 au survol) |

Focus clavier (`:focus-visible`) : contour `--bw-strong` en `--link`, décalé de `--focus-offset`. Les champs utilisent à la place
une bordure multicolore (`--rainbow` sous une bordure transparente) et le halo gris `--ring`.

## Accessibilité

Vérifiée sur chaque sorte de page des deux sites par `tests/browser/test_accessibility.py` (règles d'axe-core, clavier, texte agrandi, contraste élevé) et, pour les couleurs, `test_contrast.py`.

- **Clavier** : premier arrêt, « Aller au contenu » (`#skip`), affiché seulement quand il a le focus. Ce que cache un bloc replié est hors d'atteinte (`hidden`, ou `data-cut` dans
  les blocs `.clip`). Un élément atteint s'arrête sous ce qui reste collé en haut de la page (`--stuck-h`, mesuré, dans `scroll-padding-top`). Si l'élément utilisé disparaît, le
  focus va à ce qui le remplace, sinon au titre de la page.
- **Carte** : un seul arrêt pour Tab, puis les flèches d'un pays à l'autre (ordre alphabétique), Début, Fin ou une première lettre ; Entrée pour choisir.
- **Lecteurs d'écran** : nombre de résultats annoncé après un changement de filtre (`#live`, `role="status"`) ; chaque bouton « Afficher plus » dit son état (`aria-expanded`) ;
  texte pour eux seuls : classe `.vh`.
- **Taille de texte du navigateur** : suivie par tous les textes (`rem`). **Contraste élevé** (Windows, `forced-colors`) : ce qui est choisi prend les couleurs de sélection du système.
- Exception acceptée : dans la recherche filtrée, le nom d'un sous-genre est un lien dans le bandeau qui le replie ; les deux s'atteignent au clavier.

## Dimensions

Les trois échelles `--ctl-h-*`, `--icon-*` et `--check-*` alimentent les tailles xs à xl des composants (voir
[components.md](components.md#échelle-des-tailles)) ; les tokens par défaut (`--control-h`, `--icon`, `--check`) pointent sur leur cran md.

| Token | Ordinateur | Mobile | Usage |
|---|---|---|---|
| `--ctl-h-xs` … `--ctl-h-xl` | 28 / 32 / 40 / 48 / 56 px | 32 / 36 / 44 / 48 / 56 px | Échelle des hauteurs de contrôle (boutons, champs, sélecteur de langue) |
| `--icon-xs` … `--icon-xl` | 14 / 16 / 20 / 24 / 28 px | idem | Échelle des icônes |
| `--tile-ico` | 36px | idem | Icône de la famille dans le titre d'une carte de l'accueil |
| `--check-xs` … `--check-xl` | 12 / 14 / 16 / 20 / 24 px | idem | Échelle des cases à cocher |
| `--control-h` | 40 px (`--ctl-h-md`) | 44 px | Hauteur par défaut des boutons et champs ordinaires |
| `--control-h-head` | 44 px | 44 px | Recherche et boutons de l'en-tête : même hauteur |
| `--control-h-lg` | 48 px (`--ctl-h-lg`) | 48 px | Champ de recherche principal |
| `--icon` | 20 px (`--icon-md`) | 20 px | Icônes des boutons et de la loupe |
| `--logo-size` | 56 px | 36 px | Logo devant le titre |
| `--head-p` | - | 15 px | Espace au-dessus, entre et au-dessous des deux lignes de l'en-tête (filet compris) |
| `--brand-w` | - | 4,75 em | Largeur du nom du site, juste au-dessus de sa largeur réelle : départ de son repli quand la recherche est utilisée |
| `--check` | 16 px (`--check-md`) | 20 px (`--check-lg`) | Cases à cocher |
| `--header-h` | 85 px | (hauteur automatique) | Hauteur de l'en-tête |
| `--foot-p` | 15 px | 15 px | Marge haute et basse du pied de page (`--s-4` moins `--bw`) |
| `--side-w` | 280 px | (tiroir) | Largeur de la colonne des filtres |
| `--infobox-w` | 300 px | 100 % | Largeur de l'infobox (sous-genre) |
| `--info-col-w` | 380 px (320 px jusqu'à un écran de 1 250 px) | 100 % | Colonne des informations générales (fiches artiste et sous-genre) : au moins cette largeur, elle prend ce que laisse la liste |
| `--list-w` | 1 100 px | - | Plus grande largeur d'une liste d'albums ou d'œuvres : sur un grand écran, les liens d'écoute restent près des titres (pages sans colonne des informations : à partir d'un écran de 1 600 px) |
| `--info-th-w` | 40 % de `--info-col-w` | - | Largeur des libellés de la colonne des informations, la même sur un grand écran |
| `--gr-leg-w` | 260 px | 100 % | Légende de la généalogie |
| `--gr-line-h`, `--gr-line-p` | 52 px (40 px sur écran tactile) | idem | Bande de la lignée principale (généalogie) : hauteur fixe, espace au-dessus du texte |
| `--band-h` / `--foot-h` | mesurées | - | Hauteurs du bandeau et du pied de page, écrites par `src/app.js` (feuille `#dyn`) : hauteur du bloc collant `.pg-box` |
| `--top-h` / `--title-h` | - | mesurées | Hauteurs de l'en-tête et du titre (classement, carte), écrites par `src/app.js` (`#dyn`) : position des bandeaux collés |
| `--cut-lines` | - | 5 | Lignes affichées du sous-titre de la recherche filtrée |
| `--list-lines` | - | 3 | Lignes de classements affichées dans le sous-titre du classement |
| `--intro-fs` | - | 14 px au plus | Taille de la première ligne de ce sous-titre : tient sur une ligne dans toutes les langues |
| `--foot-sep` | 28 px | 28 px au plus | Largeur d'un « \| » entre deux liens du pied de page, espace compris ; se réduit quand la ligne est trop longue |
| `--foot-fs` | - | 12 px au plus | Taille des liens du pied de page : plus petite seulement sous 350 px environ, pour rester sur une ligne |
| `--pg-w` | 82 px | 82 px | Largeur des boutons de page du classement, celle du plus large (« 901-1000 ») |
| `--pg-min-w` | 60 px | 60 px | Plus petite largeur d'une centaine dans la bande défilante des pages du classement |
| `--pg-third` | un tiers | un tiers | Largeur d'une centaine dans cette bande, entre `--pg-min-w` et `--pg-w` : trois à la fois sur un téléphone |
| `--name-pad` | ≈ 27px | - | Mobile, fiche artiste sans groupe ni membre à afficher : marge au-dessus et au-dessous du nom (place de la ligne vide partagée) |
| `--info-unit` | calcul | 0 | Part de hauteur d'une ligne de texte de l'infobox de la fiche artiste (bloc en `--info-lines` parts) |
| `--info-lines` | 10 (14 de 1 001 à 1 250 px) | 0 | Lignes de texte réservées dans l'infobox de la fiche artiste |
| `--cap-p` | `--s-4` moins la moitié de `--sub-h`, plus `--cap-more` ; entre `--s-1` et `--s-4` | `--s-4` | Marge haute et basse de la légende de l'infobox |
| `--sub-h` | mesuré | 0 | Hauteur du sous-titre de la fiche artiste (groupes ou membres ; une ligne au moins) |
| `--cap-more` | `--s-1` (0 sous 640 px de haut) | 0 | Marge ajoutée en haut et en bas de la légende |
| `--cap-h` | calcul | calcul | Hauteur de cette légende, retirée du bloc avant le partage |
| `--v-lines` | 1 | 1 | Lignes de texte réservées par valeur de l'infobox de la fiche artiste (2 sur `tr.l2`) |
| `--gutter` | ½ `--gutter-wide` | `--gutter-wide` | Marge latérale des pages, et marge intérieure des listes et tableaux en pleine largeur |
| `--rk-pos-w` | 30 em | (cartes) | Colonne « Positions dans les classements » du classement agrégé |
| `--res-art-w`, `--res-orig-w`, `--res-lk-w` | 26 %, 15 % de la fenêtre (124 px au moins), 160 à 192 px | (cartes) | Colonnes Artiste, Origine et écoute, les mêmes dans tous les tableaux de la recherche filtrée |
| `--rk-pos-lines` | 3 | (cartes) | Hauteur minimale d'une ligne du classement agrégé, en lignes de positions |
| `--wt-lines` | 2 | (cartes) | Hauteur minimale d'une ligne des tableaux d'artistes et de sous-genres, en lignes de texte |
| `--search-w` | 720 px | (pleine largeur) | Largeur maximale de la recherche |
| `--text-w` | 72 ch | 72 ch | Largeur maximale d'un chapeau |
| `--label-w` | 40 % | 40 % | Colonne des libellés de l'infobox |
| `--menu-h` | 280 px | 280 px | Hauteur maximale d'une liste déroulante |
| `--sugg-h` | 60 vh | 60 vh | Hauteur maximale des suggestions de recherche |
| `--sugg-w` | - | écran moins `--s-3` de chaque côté | Largeur des suggestions de recherche |
| `--sugg-min` | - | 20 rem | Idem, au moins, sur un téléphone couché |
| `--drawer-w` | (inutilisé) | `min(330px, 86vw)` | Largeur du tiroir des filtres |
| `--viewport-h` | 100 vh | 100 vh | Hauteur de l'écran (colonne des filtres, mise en page) |
| `--chev`, `--chev-gap`, `--chev-bw`, `--chev-rot` | 6 px, 5 px, 1,6 px, 45° | idem | Chevron de l'arbre des styles : taille, marge, trait, angle (fermé : `-45°`, ouvert : `45°`) |
| `--clip-lines` | 2 | idem | Lignes visibles d'un bloc coupé `.clip` fermé |
| `--tile-lines` | 3 | idem | La même chose, dans une tuile de famille de l'accueil |
| `--inline-ico-size`, `--inline-ico-shift` | 1 em, −0,14 em | idem | Icône de composition : hauteur et décalage vertical |
| `--star-shift` | −0,22 em | idem | Étoile des albums classés dans le texte : décalage vertical (centrée à l'œil sur « Titre (année) ») |
| `--dur` | 0,2 s | 0,2 s | Durée des transitions (chevrons, tiroirs) |

## Empilement (z-index)

| Token | Valeur | Élément |
|---|---|---|
| `--z-sticky` | 4 | Filet de famille collé sous l'en-tête (`.ph-line`) |
| `--z-header` | 5 | En-tête collant |
| `--z-menu` | 10 | Menus flottants (suggestions, listes à choix multiples) |
| `--z-scrim` | 15 | Voile des tiroirs |
| `--z-drawer` | 20 | Tiroirs : paramètres, filtres (mobile) |
| `--z-pass` | 30 | Écran de passage entre les deux sites |

## Valeurs admises en dur

Hors du bloc `:root`, seules ces valeurs structurelles restent écrites telles quelles (elles décrivent une géométrie,
pas un choix de design) : `0` ; `1` (opacité pleine, `flex:1`, découpe de `border-image`) ; `-1` dans un `calc()` qui
inverse un token ; `100%`, `1fr`, `minmax(0, …)` ; le centrage `top:50%` + `translateY(-50%)` ; `width:1%` (colonne
ajustée à son contenu) ; `-105%` (tiroir hors écran) ; les numéros de lignes de grille (`grid-area`) ; les quatre
colonnes de chiffres du bandeau d'accueil ; le seuil `62.5rem` (1 000 px) des media queries et ceux des container queries (une
variable CSS n'y est pas utilisable) ; la géométrie des icônes SVG (`viewBox`, `stroke-width`). Tout le reste passe par un token. Le contrôle
automatique cherche aussi les nombres sans unité (graisses, z-index, interlignes, angles).


Les transitions sont coupées quand le système demande moins d'animations (`prefers-reduced-motion`).

## Icônes

- **Composition** (`ICO`, SVG en ligne, hauteur 1 em, trait 1,7) : féminin ♀ (`--comp-f`), masculin ♂ (`--comp-m`), mixte
  (les deux côte à côte), non binaire (cercle et trait, `--comp-nb`), non vérifiée (point d'interrogation, `--comp-u`). Toujours en SVG, jamais en caractères Unicode, pour
  l'alignement.
- **Boutons** : SVG au trait (`stroke-width` 2 à 2,4, extrémités arrondies) en `currentColor` : menu, loupe, dé
  (« Artiste au hasard »), étoile (« Classement des albums »), roue dentée (« Paramètres »), filtres, copier, coche, croix.
- **Étoile** (`ICO_STAR` dans `main.js`) : SVG au trait comme les autres icônes, en `--gold` (`.star`), marque des
  albums classés ; dans le texte, taille et ligne de base des icônes de composition (`--inline-ico-size`, `--inline-ico-shift`).
- **Chevron** des familles dans les filtres : petit angle dessiné en CSS (bordure), qui pivote à l'ouverture.

## Logo

Disque vinyle gris anthracite à sillons, étiquette en roue chromatique (rose, orange, vert, bleu, violet), reflets
doux et liseré clair marqué. Un seul logo, lisible sur fond clair comme sur fond presque noir (l'ancienne variante
sombre, devenue le logo unique). Fichiers, dans `src/static/` (copiés dans le site par `build.py`) : `assets/logo.svg` (onglet et en-tête, généré par
`scripts/logo.py`) et ses dérivés, générés par `scripts/icons.py` :
- fond transparent : `assets/logo-32.png`, `logo-192.png`, `logo-512.png` (le 512 sert d'avatar GitHub), `favicon.ico` ;
- fond opaque `#121214` (fond du thème sombre) : `apple-touch-icon.png` à la racine (180 px, disque à 86 %, écran
  d'accueil iOS, qui gère mal la transparence) et `assets/icon-maskable-512.png` (disque à 72 %, dans la zone sûre des
  icônes Android masquées).
Il est affiché à `--logo-size` devant le titre « Musica Incognita ».

## Drapeaux

Emoji de pays dessinés par la police Twemoji Country Flags (`--flag`, plage Unicode des drapeaux seulement), pour
qu'ils s'affichent aussi sous Windows et Linux. Ils précèdent le nom du pays (`countryF()`), séparés par une espace
insécable. Licence CC BY 4.0, créditée dans un commentaire HTML et dans le README, jamais dans le pied de page.
