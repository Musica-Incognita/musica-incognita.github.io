# Composants

*[English](../../design-system/components.md) · Français*

Inventaire des composants du site, avec leur classe CSS, leur anatomie et leurs états. Les variantes mobiles sont
décrites dans [mobile.md](mobile.md).

## Noms des composants

Chaque composant a un nom stable, utilisé dans cette doc et dans le commentaire d'en-tête de `src/style.css`. Le
tableau donne les sélecteurs CSS correspondants.

| Composant | Sélecteurs |
|---|---|
| Bouton | `.btn`, `.btn.ic` (icône seule) ; variantes `.solid`, `.quiet`, `.accent`, `.fam` |
| Contrôle segmenté (thème, langue, tri) | `.lsw` |
| Tiroir « Paramètres » | `#settings`, `.setmenu` (ouvert : `.open`), `.drawer-top`, `.setrow`, `.setfoot` |
| Lien-bouton | `.all` |
| Champ de recherche | `.searchwrap`, `#q` ; générique `.search > input` |
| Champ | `.field` (générique, même dessin que `.ms > input`) |
| Liste à choix multiples | `.ms`, `.ms > input`, `.ms .sel` |
| Menu flottant | `#sugg`, `.ms .dd` (ouvert : `.open`) |
| Pastille sm | `.tag`, `.ls a`, `.ls button` |
| Pastille md | `ul.inl li`, `.ms .sel > span` |
| Pastille générique | `.pill` ; variantes `.soft`, `.solid`, `.gold`, `.fam` |
| Badge de classement | `.tag.c` (= `.pill.gold`) |
| Liens d'écoute | `.ls` |
| Liste en ligne | `ul.inl` |
| Case à cocher | `label.chk` |
| Arbre des styles | `.tree` |
| Bandeau de page | `.ph` ; `.ph.fam` (familles, sous-genres, artistes) |
| Bandeau d'accueil | `.hero`, `.figs` |
| Bandeau de filtres | `.filt` |
| Carte de famille | `.portal[data-fam]` |
| Bloc coupé | `.clip` |
| Tableau | `table.wt` (dans `.tbl`) |
| Classement | `table.wt.rk` |
| Infobox | `.infobox` |
| Liste d'albums | `ol.al` |
| Pied de page | `.foot` |
| Icône | `.icon` (SVG seul, à la taille de l'échelle) |
| Carte générique | `.card` > `.card-h` + `.card-b` ; variante `.plain` |
| Taille (modificateur) | `.sz-xs`, `.sz-sm`, `.sz-md`, `.sz-lg`, `.sz-xl` |
| Densité (modificateur) | `.dense`, `.airy` |

## Échelle des tailles

Tous les composants dimensionnables partagent une seule échelle de cinq crans, **xs, sm, md, lg, xl**, pour prévoir
les évolutions sans inventer de nouvelles valeurs. Catalogue visuel de tous les composants, dans toutes les tailles et
variantes : [catalogue en ligne](https://musica-incognita.github.io/docs/design-system/catalogue.fr.html) (généré par
`scripts/catalogue.py` lors de `scripts/build.py` ; en local : `_site/docs/design-system/catalogue.fr.html`).

**Fonctionnement.** Une classe `.sz-*` pose des variables locales que les composants lisent avec repli sur leur taille
actuelle (`var(--c-h, var(--control-h))`) :

- `--c-*` pour les contrôles : hauteur `--c-h`, marge latérale `--c-px` (et `--c-px2` pour les segments), texte
  `--c-fs` (`--c-fs2` pour les segments), icône `--c-icon`, écart `--c-gap`, case `--c-check` ;
- `--p-*` pour les pastilles : `--p-py`, `--p-px`, `--p-fs`, `--p-lh` ;
- `--k-*` pour les cartes : rayon `--k-r`, marges `--k-px` / `--k-py`, titre `--k-fs`.

La classe se pose sur le composant (`<button class="btn sz-sm">`) ou sur un conteneur : tout ce qu'il contient prend la
taille (`<div class="sz-lg">…</div>`). Sans classe `.sz-*`, chaque composant garde sa taille par défaut, si bien que
l'ajout de l'échelle n'a rien changé au rendu du site.

| Cran | Contrôle (hauteur) | Marge | Texte | Icône | Case | Pastille (texte, marges) | Carte (rayon, titre) |
|---|---|---|---|---|---|---|---|
| xs | 28 px (32 mobile) | `--s-2` | `--t-xs` | 14 px | 12 px | `--t-2xs`, 0 / `--s-1` | `--r-sm`, `--t-ui` |
| sm | 32 px (36 mobile) | `--s-3` | `--t-sm` | 16 px | 14 px | `--t-xs`, `--s-0` / `--s-2` | `--r-sm`, `--t-lead` |
| md | 40 px (44 mobile) | `--s-4` | `--t-ui` | 20 px | 16 px | `--t-ui`, `--s-1` / `--s-3` | `--r-md`, `--t-md` |
| lg | 48 px | `--s-5` | `--t-lead` | 24 px | 20 px | `--t-lead`, `--s-2` / `--s-4` | `--r-lg`, `--t-lg` |
| xl | 56 px | `--s-6` | `--t-md` | 28 px | 24 px | `--t-md`, `--s-2` / `--s-5` | `--r-lg`, `--t-xl` |

Sur mobile, les crans xs, sm et md des contrôles gagnent 4 px pour rester touchables (44 px pour md, comme avant).

**Tailles par défaut des composants existants** (sans classe) :

| Composant | Cran par défaut |
|---|---|
| `.btn`, `.lsw`, `.ms > input`, `.field` | md |
| `#q`, `.search > input` | `--control-h-head` dans l'en-tête, lg ailleurs ; texte `--t-lead` |
| Pastilles `.tag`, `.ls a`, `.pill` | sm |
| Pastilles `ul.inl li`, `.ms .sel > span` | md (posé par `:where(ul.inl, .ms .sel)`, de spécificité nulle : une classe `.sz-*` sur la liste l'emporte) |
| Cases à cocher | md (lg sur mobile) |
| `.card` | md |

**Densité.** `.dense` et `.airy` changent l'espacement des cellules de tableau (`--row-p` : `--s-2` / `--s-3` par
défaut / `--s-4`) et des options de menu et lignes de `ol.al` (`--item-p` : `--s-1` / `--s-2` par défaut / `--s-3`).

**Règles d'usage.**

- Réutiliser un composant existant avec un modificateur plutôt que créer une classe : `.btn.sz-sm.quiet` plutôt qu'un
  nouveau bouton.
- Aligner les composants voisins sur le même cran (un champ sm à côté d'un bouton sm).
- Une valeur qui manque s'ajoute à l'échelle (tokens du `:root`), jamais en dur dans un composant.

## Variantes génériques

- **Bouton** : `.solid` (fond encre, texte inversé), `.quiet` (sans bordure, fond `--el` au survol), `.accent`
  (fond `--link`), `.fam` (aplat `--fs` de la famille, texte `--on-fs`) ; `:disabled` à `--o-dim`.
- **Pastille** `.pill` : neutre (même fond et même contour que les boutons, texte `--mut`), `.soft` (texte `--fg`, comme `ul.inl li`), `.solid`
  (encre, comme `.ms .sel > span`), `.gold` (comme le badge `.tag.c`), `.fam` (fond `--f-2`, texte `--fc`). En `<a>`
  ou `<button>`, elle s'inverse au survol comme les liens d'écoute.
- **Champ** `.field` : même dessin que le champ des listes à choix multiples ; `.search` reprend la recherche
  principale (loupe `.mag` + champ) hors de l'en-tête.
- **Icône** `.icon` : SVG seul, à la taille `--c-icon` du cran.
- **Carte** `.card` : modèle de l'infobox (bordure, fond `--box`, rayon), bande de titre `.card-h` à l'aplat de la
  famille, corps `.card-b` ; `.plain` garde le titre sur le fond de la carte.

## Boutons

### Bouton standard `.btn`
- Forme : hauteur `--control-h`, marge intérieure `0 --s-4`, rayon `--r-pill` ; en clair : blanc, contour `--btn-line` ; en sombre : fond `--el`, sans contour.
- Texte Inter 400 `--t-ui` en `--fg`, icône `--icon` à gauche, écart `--s-2`.
- **Survol** : fond `--el-on` et bordure `--line-on`, à un niveau du bouton au repos (bordure seule sur écran tactile). Pas de mise en valeur de la page en cours (« Classement des albums », « Carte ») : `aria-current` seulement.
- Variante **icône seule** `.btn.ic` : carré de `--control-h` (menu, thème, filtres).
- Utilisé pour : menu (masquer les filtres), « Classement des albums » (étoile de la couleur du texte), « Artiste au hasard », thème, filtres
  (mobile), « Fermer » (tiroir), « Réinitialiser les filtres » (pleine largeur, dans le pied fixe de la colonne des filtres `.side-foot`, toujours actif).

### Contrôle segmenté `.lsw`
- Même fond et même contour que les boutons, hauteur `--control-h` (`.sz-sm` dans le tiroir « Paramètres »), Inter 500 `--t-sm`,
  approche 0,04 em. Thème (`#themesw` : « Auto », « Clair », « Sombre ») ; langue (`#langsw` : un bouton par langue,
  code en capitales « EN », « FR », nom de la langue au survol, généré par `app.js` depuis la liste des langues ;
  au-delà de cinq ou six langues, à remplacer par une liste dans le menu). Tri des albums d'un sous-genre (`#discSort`, `.sz-sm`) et des cartes de famille (`#homeSort`, `.sz-sm`).
- Bouton actif : fond `--fg`, texte `--bg` (pilule pleine). Inactif : `--mut`, `--fg` au survol.

### Tiroir « Paramètres » `.setmenu`
- Bouton rond à icône seule `#settings` (roue dentée, `.btn.ic`), dernier de l'en-tête ; bordure `--fg` quand le tiroir est
  ouvert (`aria-expanded`).
- Même tiroir sur tous les écrans, venu de la droite, du côté de son bouton : fixe, large comme la colonne des filtres (`--side-w`, 280 px), fond `--bg`, ombre `--shadow-drawer`, glissement en
  `--dur`, voile `--scrim` derrière. Même modèle que le tiroir des filtres sur mobile ; de la place pour de futurs réglages.
- En haut, `.drawer-top` : « Paramètres » et un bouton « Fermer ». Puis un `.setrow` par réglage : libellé Inter 500 `--t-sm` au-dessus de son choix, qui
  prend toute la largeur, en `--control-h` : thème, langue (contrôles segmentés `.lsw`), service d'écoute (liste `select.field` : « Au choix » ou un
  service), bandeau d'accueil (déplié ou replié). Les boutons d'un contrôle segmenté se partagent sa largeur à parts égales : la pastille choisie ne change jamais de taille.
- En bas, pilule pleine `.btn.solid` vers l'autre site (`#othersite`, sur toute la largeur, nom à gauche, flèche dans un rond aux couleurs inversées à droite, au survol, couleur du site où elle mène, `--to-solid` et `--to-on` : bordeaux ou noir (blanc en sombre), avec l'écran de passage), puis `.setfoot` sous un filet `--line` : lien « À propos » et numéro de version (`--mut`), `--t-ui`.
- Reste ouvert après un choix (fermé en suivant « À propos ») ; fermé par « Fermer », Échap ou le voile, focus rendu au bouton. Tant qu'il est ouvert, le
  reste de la page est hors d'atteinte (`inert`) ; le focus va sur « Fermer ». Hors de l'en-tête dans le HTML (il resterait sinon sous le voile).

Capture : [web-settings.png](../../design-system/screenshots/web-settings.png).

### « Remonter en haut » `.btn.ic.totop`
- Sur toutes les pages, en bas à droite : rond, flèche, ombre `--shadow-pop`, `--s-1` de plus que les autres boutons (44 px, 48 sur mobile).
- Collé au bas de l'écran (`position:sticky`), il apparaît en fondu une fois la page descendue d'un demi-écran, puis se pose
  dans la marge au-dessus du pied de page, sans occuper de place. Fiche artiste sur ordinateur : il suit la partie centrale, qui défile seule.
- Retour en haut (défilement doux sauf mouvement réduit) et focus sur le titre.

### Lien-bouton `.all`
- Texte seul, Inter 500 `--t-sm`, couleur `--link`, souligné au survol.
- « Afficher tout » / « Réduire » sous un bloc coupé (`.clip`) : trois lignes dans une tuile de famille, deux ailleurs.

## Champs

### Recherche principale `#q` (dans `.searchwrap`)
- Pilule de `--control-h-head`, même hauteur que les boutons voisins, toute la place libre de l'en-tête (`.search` ailleurs : jusqu'à `--search-w`, 720 px), bordure `--line-strong`, fond `--input`, Inter 400 `--t-lead`.
- Loupe à gauche (`--icon`, `--mut`) ; indication de raccourci `/` à droite (petite touche bordée, `--t-xs`), masquée
  au focus.
- **Focus** : bordure multicolore (dégradé `--rainbow` de l'accueil) et halo gris `--ring`.
- Suggestions dans un menu flottant `#sugg` (voir plus bas).

### Liste à choix multiples `.ms` (Pays, Décennie de l'album)
- Champ pilule de `--control-h`, bordure `--line-strong`, fond `--input`, avec texte d'aide (« Rechercher un pays… »).
- À l'ouverture (`.ms.open`), menu flottant `.dd` de `--menu-h` (280 px) de haut au plus : options = case + libellé (avec drapeau
  pour les pays) + compteur aligné à droite.
- Sélections affichées dessous en **pastilles pleines** (`.sel > span` : fond `--fg`, texte `--bg`, croix `×` à
  `--o-soft` d'opacité, opaque au survol). Jamais plus larges que la colonne : un nom trop long finit par « … », la croix reste
  visible et le nom complet s'affiche au survol.

### Cases à cocher
- Natives, `--check` de côté, couleur d'accent `--link`.
- Ligne `label.chk` : case, icône (centrée sur `--s-7` de large), libellé, compteur à droite.

## Menus flottants (`#sugg`, `.ms .dd`)
- Fond `--menu`, bordure `--g-4`, rayon `--r-md`, ombre `--shadow-pop`, marge intérieure `--s-1`.
- Options : marge `--s-2`, rayon `--r-sm`, `--t-ui` ; **survol / option active** : fond `--el`.
- Ouverture par une classe : `.ms.open` pour les listes, `#sugg.open` pour les suggestions.
- Suggestions de recherche : jusqu'à `--sugg-h` (60 % de la hauteur de l'écran), placées `--s-2` sous le champ, avec défilement au-delà : tous les résultats y sont, jamais tronqués.
  Les 100 premiers arrivent tout de suite, la suite par paquets de 100 ajoutés dessous quand la frappe s'arrête (`SUGG_STEP`, `SUGG_WAIT`). Les flèches parcourent la liste, Tab en sort et la ferme ; un clic sur un titre ne fait rien.
  Trois groupes toujours dans cet ordre : familles, sous-genres, artistes, chacun sous son titre (`.gt` : `--t-xs`, `--mut`) et séparés
  d'un filet `--line`. Trois graisses : 800, 600 et 400. Dans un groupe : les noms
  qui commencent par la saisie d'abord, puis les plus courts. Le nom exact, s'il existe, est choisi d'avance (Entrée l'ouvre).
  Listes déroulantes : jusqu'à `--menu-h` (280 px).

## Pastilles

Deux tailles, toutes en pilule :

| Taille | Classes | Style |
|---|---|---|
| sm | `.tag`, `.ls a`, `.ls button`, `.ms .sel > span` (base) | `--s-0 --s-2`, fond `--el`, texte `--mut` `--t-xs` |
| md | `ul.inl li`, `.ms .sel > span` | `--s-1 --s-3`, texte `--t-ui`, interligne `--lh-snug` |

Variantes :
- **Étiquette** `.tag` : précision sur un album (« compilation », « BO »).
- **Badge de classement** `.tag.c` : sans bordure, fond `--el-gold`, texte `--gold-ink` 400, ex. « Rolling Stone 500 #5 » ;
  nom complet du classement au survol.
- **Liens d'écoute** `.ls` : sans service choisi, un bouton `.lsm` « ▶ Écouter » qui ouvre le menu des services ;
  service choisi (mémorisé, `mi-listen`) : lien `.lsgo` « ▶ Tidal » (recherche artiste + album), seul : on change de
  service dans le tiroir « Paramètres ». Lien aux couleurs du service (`--svc-<service>`, texte `--svc-<service>-ink`)
  au survol seulement ; pastille habituelle sinon. Puis bouton « Copier » (icône deux feuilles). Icône au trait `--t-xs` centrée
  verticalement sur le texte (`inline-flex`). **Survol** :
  pastille pleine `--fg`. Après copie : coche et bordure `--fg` (`.ok`) pendant 1,5 s, ou croix en cas d'échec.
- **Menu des services** `#lsmenu.lsmenu` : popover (couche supérieure, jamais coupé par un tableau défilant), sous le
  bouton qui l'ouvre par ancrage CSS (bouton `.anch`, bordure `--fg`), retourné s'il manque de place, centré sans
  ancrage. Fond `--menu`, bordure `--g-4`, `--r-md`, `--shadow-pop` ; un lien par service (Tidal, Spotify, YouTube
  Music, Apple Music, Amazon Music, Deezer, Qobuz), `--t-ui`, fond `--el` au survol, service actuel en 600. Choisir un
  service ouvre sa recherche et le retient pour tous les albums. Fermé par Échap (focus rendu au bouton), un clic
  ailleurs, un second clic sur le bouton ou le focus hors du menu.
- **Liste en ligne** `ul.inl` : pastilles md qui agissent comme des boutons (le lien couvre toute la pastille, infobulle sur le `li` ; survol : `--el-on`, `--line-on`), même fond et même contour que les boutons, texte `--fg`, précision en `<small>` `--mut`
  (artistes proches : genre, sur une deuxième ligne). Artistes proches (`#simList`) et autres genres de la famille (`#famList`) : pastilles à leur largeur naturelle, espacement fixe `--s-2`, alignées à gauche ; pas d'icône quand la composition n'est pas vérifiée ; liste alignée sur son titre, même marge à droite. Une pastille plus large que l'écran est coupée par « … », jamais de défilement latéral. Repliable sur `FOLD_ROWS` (3) lignes par `foldRows()` (`app.js`) : pastilles
  au-delà masquées (`li[hidden]`), bouton `.all` « Afficher plus (n) » / « Réduire », recalculé quand la largeur change.

## Colonne des filtres (`aside`)
- Titres de groupe (« Pays », « Composition », « Décennie de l'album », « Styles ») : Inter 500 `--t-sm`, `--fg`
  (même taille que les en-têtes de tableau et les sous-titres d'infobox).
- « Composition » et « Styles » sont repliables (`details.fold`), repliés par défaut pour garder « Réinitialiser » à
  portée : chevron à droite du titre, nombre de choix actifs dans une pastille (`.fold-n`) visible même replié.
- Composition : cinq cases avec icône ♀ / ♀♂ / ♂ / non binaire / ? (non vérifiée) et compteurs ; puis « Avec un album classé » (★).
- **Arbre des styles** `.tree` : une ligne par famille (`<details>` : chevron, case, nom en gras, compteur), qui se
  déplie sur ses sous-genres (indentés de `--s-6`, en `--mut`, `--fg` et gras si cochés ou courants).
- Case de famille partiellement cochée (état intermédiaire) quand une partie de ses sous-genres est sélectionnée.
- Compteurs `.cnt` : `--t-xs`, `--mut`, chiffres tabulaires, poussés à droite. Une famille ou un sous-genre sans
  résultat est atténué (`.dim`, opacité `--o-dim`).

## Bandeaux

### En-tête de page `.ph`
- Créé automatiquement autour du fil d'Ariane, du `h2` et du sous-titre de chaque page (sauf l'accueil).
- Pleine largeur (déborde de `--gutter`), marge intérieure `--s-4 --gutter` (au-dessus du fil d'Ariane comme sous le titre), fil
  d'Ariane aligné sur le titre, filet bas `--bw-accent`.
- Par défaut (classement, carte, à propos, API, recherche filtrée, 404) : comme le bandeau d'accueil, fond `--box` et
  filet multicolore `--rainbow`.
- `.fam` (familles, sous-genres, artistes) : fond `--f-2` ; le filet est un élément à part, `.ph-line` (créé par
  `render()` après le bandeau), à l'aplat `--fs` de la famille comme la légende de l'infobox, collé sous l'en-tête
  quand on fait défiler (ordinateur, `--z-sticky`).
- Fiche artiste : en sous-titre, liens vers les groupes d'un artiste (« Groupe : »), ou vers tous les membres d'un
  groupe qui ont leur fiche (« Membres en solo : »), selon le sens du lien (`g` : membre, `b` : groupe) et non le type de l'artiste ; sans lien, la ligne reste vide : même bandeau pour tous
  (`bandLine()`). Même distance entre les lettres du nom et celles du sous-titre qu'entre celles-ci et le filet. Centré sur mobile, comme le nom.
- Sans sous-titre, le nom n'a pas de marge basse : seule la marge intérieure le sépare du filet.

### Bandeau d'accueil `.hero`
- Pleine largeur, centré, fond `--box`, filet bas `--bw-accent` en arc-en-ciel (`--rainbow`).
- Titre `--t-3xl`, texte d'introduction `--t-lead` `--mut`, note en `--t-body` avec un début en gras.
- Chiffres clés `.figs` : grille de 4 colonnes (styles, artistes, albums, pays), nombre en Archivo 800 `--t-xl`,
  libellé `--t-sm` `--mut`.
- Deux versions : dépliée (tout) ou repliée (chiffres clés seulement : `#heroT` masqué). On passe de l'une à l'autre par le triangle `#heroTgl` (`.btn.ic.quiet`
  en `--mut`, sans fond ni contour, en haut à droite du bandeau ; vers le haut : replier, vers le bas : déplier), hauteur animée en `--dur-side`, ou dans le menu
  « Paramètres » (« Accueil »). Choix mémorisé (`localStorage` `mi-hero`, `off` s'il est replié). La page remonte en haut, où est le bandeau.

### Bandeau « Filtres actifs » `.filt`
- Fond `--gold-2`, rayon `--r-md`, `--t-sm` ; liste des filtres séparés par « · » et lien « effacer ».
- Juste sous le bandeau, en haut de la partie centrale, aligné sur les titres de section. Fiche
  artiste : en tête de la section des albums, dans la zone qui défile (il défile avec elle ; pas de défilement de la
  page). Fiche de sous-genre : première ligne de la grille `.pg` au-dessus de `.pg-main`, la colonne d'informations
  couvrant les deux lignes. Mobile : sous les informations
  générales. Absent de la recherche filtrée (son sous-titre dit déjà les filtres).

## Cartes de famille `.portal` (accueil)
- Couleur donnée par l'attribut `data-fam="<famille>"` (règles générées, voir [foundations.md](foundations.md#couleurs-de-famille)).
- Rayon `--r-md`, coins coupés ; fond `--f-2` (deux niveaux au-dessus de la page).
- **Titre** `h3` : bande pleine `--fs`, Archivo 700 `--t-lg` / `--lh-card`, texte `--on-fs` ; dessous, nombre de sous-genres et nombre d'artistes séparés par un tiret (Inter 400 `--t-sm`), les mêmes que dans le bandeau de la page de la famille.
- **Icône** à gauche du titre : un instrument, un objet ou un signe par famille (`FAM_ICO` dans `src/families.js`), au trait, couleur `--on-fs`, largeur `--tile-ico`, centrée sur la hauteur du titre ; décorative (`aria-hidden`). Une nouvelle famille a la sienne.
- **Corps** : sous-genres en liste en ligne sans pastille (`--t-sm`, `--fg`, couleur de la famille au survol), chacun
  suivi de son nombre d'artistes en `<small>`, du plus au moins fourni, puis par ordre alphabétique (`bySize()`).
- Coupé à trois lignes (`.clip`, `--tile-lines`) avec « Afficher tout » ; la carte s'agrandit sans changer de colonne.
- Titre survolé (famille, formation, époque) : contour fin et léger autour de la tuile (`--bw`, `--fc` à 40 %, `--o-line`), sans ombre.
- **Tuile de l'autre site** `.portal.other`, toujours la dernière (`otherTile()` dans `src/app.js`) : un gros bouton de la forme d'une tuile, icône, nom de l'autre site et bouton rond à flèche (couleurs inversées, à droite) sur un aplat `--fs`, puis les quatre chiffres de son accueil, centrés dans quatre colonnes égales, sur une ligne et sur le fond clair `--f-2` (`.o-figs` ; nombre `--t-lg`, mot `--t-xs` ; les mots longs sont séparés par un court), à sa propre couleur : beige à texte foncé `--ink` pour le classique (son bordeaux ressemblerait trop à celui du hard rock), noir et gris pour le site principal ; au survol, le bouton et tous les textes passent ensemble à une nuance voisine (`--c-on` sur le bandeau, `--c-fig` sur les chiffres) le nom est souligné et le même contour que les autres tuiles l'entoure (`--fc` y vaut `--c-fig`), sans ombre. Un seul lien, sur toute la tuile, vers l'accueil de l'autre site : aucun vers ses familles, pour ne pas changer de site sans le voir. Ses chiffres viennent de `build.py` (`PACK.other`).
- **Écran de passage** `.pass` : un clic sur cette tuile, ou sur le lien du tiroir « Paramètres », couvre la page, avec le logo du site quitté, qui se retourne comme une pièce pour montrer celui de l'autre (`.disc`, `--pass-logo`, `--dur-flip`) pendant que le fond passe de celui de ce site (`--pass-bg`) à celui de l'autre (`--pass-to`) : gris clair et crème, ou noir et bordeaux foncé en sombre, et « Musica Incognita » ; sous le nom, à l'arrivée sur le classique, l'étiquette manuscrite « Classique » (`.pass-lab`) s'écrit de gauche à droite ; la page d'arrivée s'ouvre sous le même écran (`mi-pass` dans `sessionStorage`), qui s'efface 0,7 s après que la page est prête et l'étiquette écrite. Sans animation si le système le demande. Aucun écran en arrivant par un autre chemin.

## Bloc coupé `.clip`
- Hauteur limitée à deux lignes, trois dans une tuile de famille (`--clip-lines`, `--clip`), contenu masqué au-delà ; `.open` ou `.fits` (contenu court) l'enlève.
- Le bouton `.all` « Afficher tout » / « Réduire » est ajouté seulement si le contenu dépasse. Dans une carte, il prend la couleur de la famille `--fc`.

## Tableaux

### Tableau d'artistes ou de sous-genres `table.wt`
- Pleine largeur, `--t-ui`, enveloppé dans `.tbl` (défilement horizontal si besoin).
- Sur toute la largeur de la page (bords de la colonne des filtres et de la fenêtre ; cartes sur mobile) : filets et fond de survol vont jusqu'aux bords, le contenu garde
  `--gutter` de chaque côté, aligné sur le texte.
- En-têtes : Inter 500 `--t-sm` `--mut`, filet bas `--line`.
- Cellules : marge `--s-3`, filet bas `--line`, alignées en haut ; tableaux d'artistes et de sous-genres `.tall` :
  hauteur minimale de `--wt-lines` (2) lignes de texte, contenu centré verticalement (pas sur mobile) ; **survol de ligne** : fond `--g-1`, ses étiquettes en `--g-3`.
- Règle commune aux tableaux `table.wt` et aux listes `ol.al` : aucun filet au-dessus de la première ligne, donc aucun
  sous la dernière ligne **visible** (lignes repliées par « Afficher plus » : `[hidden]`) ; sélecteur
  `:not([hidden]):not(:has(~ …:not([hidden])))`.
- Colonne spéciale : nom `.t` (500).
- Colonnes du tableau d'artistes : Artiste (avec icône de composition), Origine (drapeau + pays), Album pour
  commencer (titre en italique gras, année, ★), Sous-genre (seulement dans les « Artistes clés » d'une famille), puis liens d'écoute dans une colonne sans
  titre en fin de ligne (`td.lk`, alignée à droite ; sous la fiche sur mobile).

### Classement `table.rk` (en plus de `.wt`)
- Rang `.r` en Archivo 700 `--t-md`, colonne centrée (titre compris) ; « ex æquo » `.eq` en dessous, `--t-xs` `--mut`.
- Positions dans les classements `.p` en `--t-xs` `--mut`, séparées par des virgules.
- Cellules centrées verticalement.

## Infobox `.infobox`
- Encadré flottant à droite, `--infobox-w`, bordure `--line`, rayon `--r-md`, fond `--box`, `--t-sm`.
- Légende : bande pleine `--fs`, texte `--on-fs`, Archivo 600 `--t-md` (nom du sous-genre ; « Informations générales » sur
  la fiche artiste, dont le nom est déjà le titre de la page).
- Lignes : libellé (`--label-w`, 40 %, `--mut`, 400) et valeur, séparées par des filets `--line`.
- Sous-titres de section `.hd` (« Sous-genres voisins ») : `--t-sm` 500 `--mut`, dans la même case (`td[colspan]`) que leur contenu.
- Contenu (fiche artiste) : article Wikipédia (en premier, s'il existe), origine (drapeau), type, composition (icône),
  date, genres, famille.
- Fiches artiste et sous-genre (`.pg`) : l'infobox « Informations générales » est dans un bloc `.pg-box` à fond
  `--box`, sans bordure ni arrondi, trait gris `--line` dessous ; le tableau le remplit (lignes de même part de
  hauteur, libellés et valeurs centrés verticalement), texte `--t-body`, légende `--t-lg` centrée, cellules en
  `--s-3` / `--s-5`. Jamais de barre de défilement dans le bloc : il s'agrandit si son contenu l'exige (longue liste
  de sous-genres voisins).
  - Ordinateur : colonne `.pg-info` (`--info-col-w`, 380 px, 320 sur écran moyen, ce que laisse la liste sur un grand : `--list-w`) à droite de `.pg-main` (fiche artiste : albums,
    proches ; sous-genre : discographie, voir aussi), du filet du bandeau au pied de page, collée au bord
    droit, filet gauche `--line`. Le bloc est collant sous l'en-tête et le filet de famille, d'au moins la hauteur de
    l'écran moins l'en-tête, le bandeau et le pied de page (`--band-h`, `--foot-h` : mesurés par `src/app.js`, écrits
    en tokens de `:root` dans la feuille `#dyn`) ; dessous, la colonne reste blanche (sous-genre, répertoire). Site classique, fiches d'un compositeur et d'une
    œuvre (`.pg-info.fill`) : le tableau lui-même descend jusqu'au pied de page, ses lignes se partagent la hauteur ; pour un compositeur (`.last`), la dernière ligne (répertoires) prend ce qui reste. Sans défilement, le filet du
    pied de page (remonté de `--bw`) recouvre le trait gris du bloc.
  - Mobile : pleine largeur, sous le contenu, au-dessus du pied de page. L'essentiel (`.facts`, `facts()` dans `src/app.js`) est dans une bande collée au filet du bandeau : fond `--box`, `--t-ui`, séparé par « · »,
    avec un lien vers le sous-genre (artiste), la famille (sous-genre, répertoire) ou le répertoire (œuvre).
  - Tableau en mise en page fixe (colonnes identiques pour tous) : libellé 40 % (`--label-w`), marges `--s-5` aux bords
    et `--s-2` au milieu.
- Fiche artiste : 6 lignes toujours présentes (Wikipédia, origine, composition, naissance ou vie / formé en ou activité, genres,
  famille ; pas de type : la composition dit groupe ou personne), de même hauteur pour tous les artistes : `tr.l1`
  (composition, année) réserve 1 ligne de texte, `tr.l2` (Wikipédia, origine, genres, famille) 2 lignes (`--v-lines`) ; la valeur (`.v`) est coupée au-delà (texte entier en infobulle), sauf l'origine (`.whole`), dont tous les pays sont affichés, et
  centrée verticalement comme le libellé, sans marge haute ni basse fixe :
  une valeur sur 2 lignes réduit l'espace autour d'elle, jamais la hauteur de la ligne (le tableau n'est pas étiré). Valeur absente : mention grise `.na` (« Pas d’article Wikipédia », « Non
  renseigné »). Sur ordinateur, les lignes se partagent la hauteur du bloc en 10 parts, 14 sur écran moyen (`--info-unit`), sans
  descendre sous leurs lignes de texte : sur un écran bas, l'espace autour du texte disparaît, la page ne défile pas.
  Bandeau avec sous-titre : la légende cède en marges (`--cap-p`) la plus
  grande part de la hauteur de celui-ci (`--sub-h`). Mobile : lignes de texte réservées plus `--s-6`.

## Listes d'albums numérotées `ol.al`
- Une ligne par album, filet bas `--line`.
- Numéro en Archivo 700 `--t-lead`, couleur de la famille `--fc`, sur `--s-5`.
- La liste prend toute la largeur de sa zone, jusqu'à la colonne des filtres et à l'infobox (les bords de l'écran sur mobile) ; filets et fond de
  survol vont jusqu'aux bords, le contenu garde `--gutter` de chaque côté, aligné sur le titre de la section (numéros à gauche).
- Ligne en grille : album (`.al-t` : titre, année, artiste…) à gauche, liens d'écoute en fin de ligne, centrés
  verticalement sur l'album et sa ligne de classements, comme le numéro (zones `grid-template-areas`, `align-self:center` ; sur mobile, sur la ligne de l'album, classements
  sur toute la largeur) ; fond
  `--g-1` au survol.
- Titre en `--t-lead` 500 (italique annulé ; sur la fiche artiste, `--t-lg` 600), année, ★, liens d'écoute ; badges de classement
  sur une deuxième ligne `.al-c` (flex, écart `--s-1`), masquée au départ : l'étoile est un bouton `button.star`
  (`aria-expanded`, `aria-controls`) qui l'affiche ou la masque ; étoile pleine au survol et quand la ligne est visible.
- Variante `.plain` (discographie de base d'un sous-genre) : sans numéros ;
  sous l'album, `.al-s` (`--t-ui` `--mut`) : classements (`.al-c`, même bouton étoile), artiste (icône de composition), puis pays sur la ligne suivante.
- Album hors filtres de décennie : ligne atténuée `.dim` (opacité `--o-dim`).

## Petits éléments
- **Étoile** `.star` : icône SVG au trait (`ICO_STAR`) en `--gold`, avec la liste des classements au survol.
- **Icône de composition** `.inline-ico` : SVG aligné sur le texte, titre au survol (« Groupe mixte »…).
- **Drapeau** `.flag` : voir [foundations.md](foundations.md#drapeaux).
- **Pied de page** `.foot` (`<footer>`, dans `main` après `.w`, qui s'étire : en bas de l'écran sur une page courte) : filet au-dessus,
  même marge `--foot-p` (15 px) entre le filet et la signature et sous les liens, centré, `--t-xs` `--mut` ; « Made with ♥ and Claude Code »
  (immuable) avec le cœur en `--comp-f`, puis dessous les liens gris `.foot-nav` (À propos, Classement des albums, Carte, API, GitHub ;
  séparés par des barres `--line-strong`, soulignés au survol), toujours sur une ligne : l'espace autour des barres (`--s-3` de chaque
  côté) se réduit selon le besoin sur un écran étroit.
  Ce texte ne change jamais.
- **Code** `code` : `--mono` `--t-sm`, fond `--el`, rayon `--r-sm`, marge `0 --s-1`. **Bloc de code** `pre.code` :
  encadré `--line`, rayon `--r-md`, fond `--box`, marges `--s-3` / `--s-4`, défilement horizontal (page API).
- **Message vide** `.empty` : texte `--mut` (« Aucun artiste ne correspond aux filtres. »).
