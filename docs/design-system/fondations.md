# Fondations

Toutes les valeurs ci-dessous sont des variables CSS du bloc `:root` de `src/style.css`, sauf mention contraire.

## Principes (commentaire d'en-tête de `src/style.css`)

| Axe | Énoncé |
|---|---|
| Voix | Au quotidien : un disquaire indépendant, pour flâner entre les bacs |
| Idée | Les intercalaires colorés d'un bac à disques : chaque famille a sa couleur, reprise sur ses pages |
| Image | Le mur de familles en couleurs pleines à l'accueil ; pochettes numérotées teintées pour les albums |
| Couleur | Blanc / encre presque noire ; couleur de famille (oklch, une teinte par famille) ; bleu électrique pour les liens ; or pour ★ |
| Typographie | Archivo 800 (titres) + Inter (texte) |
| Mise en page | Barre du haut + filtres à gauche ; page en bandeau teinté puis contenu ; mobile : filtres en tiroir, tableaux en fiches |

## Thèmes

- `color-scheme: light dark` : le thème suit le système. Le bouton lune / soleil de l'en-tête force un thème
  (`data-theme="light"` ou `"dark"` sur `<html>`, mémorisé dans `localStorage` sous `mi-theme`).
- Chaque couleur neutre est écrite `light-dark(<clair>, <sombre>)`.
- Un petit script en ligne dans le `<head>` applique le thème mémorisé avant l'affichage, pour éviter un flash.

## Couleurs neutres et sémantiques

| Token | Clair | Sombre | Usage |
|---|---|---|---|
| `--bg` | `#ffffff` | `#121214` | Fond du contenu, de l'en-tête, des boutons |
| `--page` | `#f4f4f6` | `#0c0c0e` | Fond de la page (colonne des filtres) |
| `--fg` | `#16161a` | `#ececf0` | Texte principal |
| `--mut` | `#62626c` | `#a2a2ae` | Texte secondaire, compteurs, libellés |
| `--line` | `#e4e4ea` | `#2a2a31` | Filets, bordures de boutons et pastilles |
| `--line-strong` | `#8e8e98` | `#686874` | Bordure des champs de saisie |
| `--soft` | `#f1f1f5` | `#1c1c21` | Survol dans les menus flottants |
| `--box` | `#f7f7fa` | `#18181c` | Fonds discrets : infobox, survol des lignes, pastilles d'artistes, bandeau d'accueil |
| `--tile` | `#ffffff` | `#2a2a31` | Base des cartes de famille en sombre |
| `--input` | `#fff` | `#1a1a1f` | Fond des champs et des menus flottants |
| `--link` | `#2b3cf0` | `#9aa5ff` | Liens, focus, cases cochées, badge du bouton Filtres |
| `--gold` | `#8f6200` | `#f0c050` | Étoile ★ et texte des badges de classement |
| `--goldbg` | `#fff4d6` | `#3a2e10` | Fond des badges de classement et du bandeau « Filtres actifs » |
| `--f-f` | `#b0279f` | `#f08ae0` | Icône féminin, cœur du pied de page |
| `--f-m` | `#2f63b0` | `#8cb4f0` | Icône masculin |
| `--f-n` | `#18866a` | `#6fd6b4` | Icône non binaire |
| `--on-fc` | `#ffffff` | (identique) | Texte blanc sur aplat de famille foncé |
| `--ink` | `#16161a` | (identique) | Texte encre sur aplat de famille clair |
| `--scrim` | `#0007` | (identique) | Voile derrière le tiroir des filtres (mobile) |
| `--logo` | `url(logo.svg)` | (identique) | Logo devant le titre du site |

## Couleurs de famille

Chaque famille de styles a une teinte (angle oklch). Le JavaScript (`famVars()`) en dérive des variables posées sur
`#main` (page courante), sur chaque carte `.portal` de l'accueil et, par défaut, sur `<html>` (teinte 45°) :

| Variable | Rôle |
|---|---|
| `--fcl` / `--fcd` | Couleur de texte et de filet, version claire / sombre |
| `--fsl` / `--fsd` | Aplat (fond plein) sous texte, version claire / sombre |
| `--tbl` | Base de la teinte de fond en thème clair |
| `--on-fs` | Couleur du texte posé sur l'aplat : `--on-fc` (blanc) ou `--ink` (encre) |
| `--fc` | `light-dark(--fcl, --fcd)` : titres de cartes, numéros d'albums, filets épais des bandeaux |
| `--fs` | `light-dark(--fsl, --fsd)` : bandeau des cartes de famille, légende de l'infobox |
| `--tint` | Fond teinté des bandeaux de page : 11 % de la couleur dans `--bg` |

**Calcul des couleurs vives** (`vivid()`, `solid()`) :
- texte et filets : clarté 0,49 en clair, 0,75 en sombre, avec la chroma la plus forte que l'écran sRGB affiche
  (plafonnée à 0,21 et 0,18) ;
- aplat : la couleur la plus vive possible, soit foncée sous texte blanc (contraste 5:1), soit claire sous texte encre
  (7:1). La claire l'emporte dès qu'elle atteint 80 % de la chroma de la foncée, sauf pour les bleus et violets
  (240 à 300°). Pour les verts et cyans (120 à 235°), l'aplat clair est limité à une clarté de 0,80 et une chroma de
  0,15, pour éviter un effet fluo. Une famille peut imposer l'aplat clair (`light: true`, cas de la pop) ;
- certaines familles utilisent un **ton** fixe plutôt qu'une couleur vive (`TONES`) : noir (metal), marron (hip-hop,
  rap francophone), bordeaux (country & folk), olive (bass music), pétrole (Moyen-Orient), ardoise (classique moderne),
  sapin (musique classique). L'aplat noir s'éclaircit un peu en thème sombre.

**Filet arc-en-ciel** (`--rainbow`, posé par le JavaScript) : dégradé horizontal des couleurs vives des familles
(clarté 0,66), rangées par teinte à partir du rouge, sous le bandeau d'accueil. Les familles à ton n'y figurent pas.

**Organisation à l'accueil** (`FAM_COLS`) : trois colonnes fixes de sept familles, chacune dans une gamme :
1. rouge vers violet : guitares et musiques afro-américaines ;
2. rose, jaune et marron : pop, électronique et rap ;
3. vert vers turquoise : musiques du monde et classique.

Valeurs lues dans la page rendue (thème clair pour l'aplat) :

| Col. | Famille | Identifiant | Teinte | Type | Texte clair `--fcl` | Texte sombre `--fcd` | Aplat `--fsl` | Texte sur l'aplat |
|---|---|---|---|---|---|---|---|---|
| 1 | Rock | `rock` | 25° | vive | `oklch(0.49 0.193 25)` | `oklch(0.75 0.146 25)` | `oklch(0.57 0.224 25)` | blanc `--on-fc` |
| 1 | Metal | `metal` | 0° | ton « black » | `oklch(.30 0 0)` | `oklch(.84 0 0)` | `oklch(.20 0 0)` | blanc `--on-fc` |
| 1 | Punk | `punk` | 50° | vive | `oklch(0.49 0.126 50)` | `oklch(0.75 0.161 50)` | `oklch(0.73 0.177 50)` | encre `--ink` |
| 1 | Country & folk | `country-folk` | 12° | ton « wine » | `oklch(.45 .15 12)` | `oklch(.76 .11 12)` | `oklch(.42 .14 12)` | blanc `--on-fc` |
| 1 | Soul, R&B & funk | `soul-r-b-funk` | 308° | vive | `oklch(0.49 0.210 308)` | `oklch(0.75 0.163 308)` | `oklch(0.58 0.288 308)` | blanc `--on-fc` |
| 1 | Jazz | `jazz` | 280° | vive | `oklch(0.49 0.210 280)` | `oklch(0.75 0.127 280)` | `oklch(0.49 0.286 280)` | blanc `--on-fc` |
| 1 | Blues | `blues` | 264° | vive | `oklch(0.49 0.210 264)` | `oklch(0.75 0.124 264)` | `oklch(0.49 0.276 264)` | blanc `--on-fc` |
| 2 | Pop | `pop` | 352° | vive, aplat clair imposé | `oklch(0.49 0.197 352)` | `oklch(0.75 0.171 352)` | `oklch(0.74 0.180 352)` | encre `--ink` |
| 2 | Chanson & pop francophone | `chanson-pop-francophone` | 328° | vive | `oklch(0.49 0.210 328)` | `oklch(0.75 0.180 328)` | `oklch(0.75 0.250 328)` | encre `--ink` |
| 2 | Électronique | `electronique` | 95° | vive | `oklch(0.49 0.098 95)` | `oklch(0.75 0.149 95)` | `oklch(0.88 0.175 95)` | encre `--ink` |
| 2 | Drum & bass | `drum-bass` | 112° | vive | `oklch(0.49 0.105 112)` | `oklch(0.75 0.161 112)` | `oklch(0.9 0.193 112)` | encre `--ink` |
| 2 | Bass music | `bass-music` | 105° | ton « olive » | `oklch(.45 .09 105)` | `oklch(.80 .10 105)` | `oklch(.45 .09 105)` | blanc `--on-fc` |
| 2 | Hip-hop | `hip-hop` | 55° | ton « brown » | `oklch(.44 .09 55)` | `oklch(.76 .08 60)` | `oklch(.45 .095 55)` | blanc `--on-fc` |
| 2 | Rap francophone | `rap-francophone` | 35° | ton « brown » | `oklch(.44 .09 35)` | `oklch(.76 .08 40)` | `oklch(.45 .095 35)` | blanc `--on-fc` |
| 3 | Reggae & Caraïbes | `reggae-caraibes` | 190° | vive | `oklch(0.49 0.082 190)` | `oklch(0.75 0.126 190)` | `oklch(0.8 0.134 190)` | encre `--ink` |
| 3 | Amérique latine | `amerique-latine` | 165° | vive | `oklch(0.49 0.100 165)` | `oklch(0.75 0.153 165)` | `oklch(0.74 0.150 165)` | encre `--ink` |
| 3 | Afrique | `afrique` | 146° | vive | `oklch(0.49 0.145 146)` | `oklch(0.75 0.180 146)` | `oklch(0.7 0.150 146)` | encre `--ink` |
| 3 | Moyen-Orient, Maghreb & Asie | `moyen-orient-maghreb-asie` | 195° | ton « petrol » | `oklch(.45 .08 195)` | `oklch(.80 .08 195)` | `oklch(.45 .085 195)` | blanc `--on-fc` |
| 3 | Musiques d'Europe | `musiques-d-europe` | 212° | vive | `oklch(0.49 0.083 212)` | `oklch(0.75 0.127 212)` | `oklch(0.8 0.135 212)` | encre `--ink` |
| 3 | Classique moderne, expérimental & BO | `classique-moderne-experimental-bo` | 235° | ton « slate » | `oklch(.45 .05 235)` | `oklch(.80 .04 235)` | `oklch(.46 .05 235)` | blanc `--on-fc` |
| 3 | Musique classique | `musique-classique` | 155° | ton « forest » | `oklch(.45 .08 155)` | `oklch(.80 .09 155)` | `oklch(.42 .08 155)` | blanc `--on-fc` |
## Typographie

| Token | Valeur |
|---|---|
| `--disp` | `"Archivo", system-ui, sans-serif` (titres, chiffres) |
| `--txt` | `"Inter", system-ui, -apple-system, "Segoe UI", sans-serif` (texte) |
| `--flag` | `"Twemoji Country Flags"` (drapeaux seulement) |

Graisses chargées : Archivo 500, 700, 800 ; Inter 400, 500, 600, 700.

**Échelle des tailles**

| Token | Valeur | Usages principaux |
|---|---|---|
| `--t-xs` | 12 px | Compteurs, pastilles sm, en-têtes de tableau, pied de page, positions dans les classements |
| `--t-sm` | 13 px | Fil d'Ariane, libellés des filtres, infobox, bandeau « Filtres actifs », sous-genres des cartes |
| `--t-ui` | 14 px | Boutons, menus, pastilles md, tableaux, colonne des filtres |
| `--t-body` | 15 px | Texte courant |
| `--t-lead` | 16 px | Chapeaux (`p.lead`), champ de recherche, titres d'albums, numéros d'albums |
| `--t-md` | 18 px | Légende de l'infobox, rangs du classement ; `h3` sur mobile |
| `--t-lg` | 22 px | `h3`, titre du site, titres des cartes de famille |
| `--t-xl` | 24 à 36 px (`clamp`, 2,6 vw) | Chiffres du bandeau d'accueil |
| `--t-2xl` | 30 à 46 px (`clamp`, 4,2 vw) | `h2` (titre de page) |
| `--t-3xl` | 32 à 56 px (`clamp`, 4,6 vw) | Titre de l'accueil |

**Interlignes et approches**

| Token | Valeur | Usage |
|---|---|---|
| `--lh-tight` | 1,05 | Titres de page |
| `--lh-snug` | 1,2 | `h3`, pastilles md, légende de l'infobox |
| `--lh-body` | 1,55 | Texte courant |
| `--tr-display` | −0,025 em | Titres de page |
| `--tr-title` | −0,015 em | `h3`, titre du site, cartes de famille, chiffres |

**Styles de texte**

| Élément | Style |
|---|---|
| `h2` (titre de page) | Archivo 800, `--t-2xl`, `--lh-tight`, `--tr-display` |
| `h3` (section) | Archivo 700, `--t-lg`, `--lh-snug`, `--tr-title`, marge haute `--s-7` ; un `<small>` éventuel en Inter 400 `--t-ui` `--mut` |
| Titre du site | Archivo 800, `--t-lg`, interligne 1 |
| `p.lead` (chapeau) | `--t-lead`, 72 caractères de large au plus |
| `.sub-t`, `.hat` (sous-titre, introduction de liste) | `--t-ui`, `--mut` |
| `.crumb` (fil d'Ariane) | `--t-sm`, `--mut`, liens de même couleur |
| `.meta`, `.empty` | `--mut` |
| Corps | Inter `--t-body` / `--lh-body`, couleur `--fg` |
| Liens | `--link`, sans soulignement ; soulignés au survol (décalage 3 px) |

## Espacements (pas de 4 px)

| `--s-0` | `--s-1` | `--s-2` | `--s-3` | `--s-4` | `--s-5` | `--s-6` | `--s-7` | `--s-8` | `--s-9` | `--s-10` |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 px | 4 px | 8 px | 12 px | 16 px | 20 px | 24 px | 32 px | 40 px | 48 px | 64 px |

Marge latérale du contenu : `--gutter` = `clamp(16px, 3vw, 40px)`.

## Rayons, traits, ombres, focus

| Token | Valeur | Usage |
|---|---|---|
| `--r-sm` | 6 px | Options des menus, touche `/` |
| `--r-md` | 12 px | Menus flottants, cartes de famille, infobox, bandeau des filtres, fiches mobiles |
| `--r-pill` | 999 px | Boutons, champs, pastilles, sélecteur de langue |
| `--bw` | 1 px | Bordures et filets |
| `--bw-strong` | 2 px | Contour de focus clavier |
| `--bw-accent` | 4 px | Filet de couleur sous les bandeaux de page et d'accueil |
| `--shadow-pop` | `0 10px 30px #0002` | Menus flottants |
| `--shadow-drawer` | `2px 0 24px #0004` | Tiroir des filtres (mobile) |
| `--ring` | halo de 4 px, `--link` à 22 % | Focus des champs de saisie |

Focus clavier (`:focus-visible`) : contour `--bw-strong` en `--link`, décalé de 2 px. Les champs utilisent à la place
une bordure `--link` et le halo `--ring`.

## Dimensions

| Token | Ordinateur | Mobile | Usage |
|---|---|---|---|
| `--control-h` | 40 px | 44 px | Hauteur des boutons et champs ordinaires |
| `--control-h-lg` | 48 px | 48 px | Champ de recherche principal |
| `--icon` | 20 px | 20 px | Icônes des boutons et de la loupe |
| `--logo-size` | 28 px | 28 px | Logo devant le titre |
| `--check` | 16 px | 20 px | Cases à cocher |
| `--header-h` | 72 px | (hauteur automatique) | Hauteur de l'en-tête |
| `--side-w` | 260 px | (tiroir) | Largeur de la colonne des filtres |
| `--infobox-w` | 300 px | 100 % | Largeur de l'infobox |
| `--dur` | 0,2 s | 0,2 s | Durée des transitions (chevrons, tiroir) |

Les transitions sont coupées quand le système demande moins d'animations (`prefers-reduced-motion`).

## Icônes

- **Composition** (`ICO`, SVG en ligne, hauteur 1 em, trait 1,7) : féminin ♀ (`--f-f`), masculin ♂ (`--f-m`), mixte
  (les deux côte à côte), non binaire (cercle et trait, `--f-n`). Toujours en SVG, jamais en caractères Unicode, pour
  l'alignement.
- **Boutons** : SVG au trait (`stroke-width` 2 à 2,4, extrémités arrondies) en `currentColor` : menu, loupe, dé
  (« Au hasard »), lune / soleil, filtres, copier, coche, croix.
- **Étoile** ★ : caractère texte en `--gold`, marque des albums classés.
- **Chevron** des familles dans les filtres : petit angle dessiné en CSS (bordure), qui pivote à l'ouverture.

## Logo

Disque vinyle noir à sillons, étiquette en roue chromatique (rose, orange, vert, bleu, violet), reflets doux et liseré
clair. Fichiers : `assets/logo.svg` (onglet et en-tête), PNG 32, 180 et 512 px (le 512 sert d'avatar GitHub).
Il est affiché à `--logo-size` devant le titre « Musica Incognita ».

## Drapeaux

Emoji de pays dessinés par la police Twemoji Country Flags (`--flag`, plage Unicode des drapeaux seulement), pour
qu'ils s'affichent aussi sous Windows et Linux. Ils précèdent le nom du pays (`countryF()`), séparés par une espace
insécable. Licence CC BY 4.0, créditée dans un commentaire HTML et dans le README, jamais dans le pied de page.
