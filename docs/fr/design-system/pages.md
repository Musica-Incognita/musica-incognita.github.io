# Gabarits de pages

*[English](../../design-system/pages.md) · Français*

Chaque adresse a sa page HTML (`/artist/<artiste>/`…, générée depuis le même gabarit, avec son titre et son aperçu de
lien), mais l'interface est une seule application : le contenu de `<main>` change selon l'adresse, sans recharger.
Les titres ci-dessous donnent la route interne (`#/…`) ; l'adresse visible est le chemin correspondant : `/family/rock/`, etc. Chaque page se termine par le pied
de page. Si des filtres sont actifs, le bandeau « Filtres actifs » s'affiche en tête de toutes les pages.
Chaque page a aussi le bouton « Remonter en haut » (voir [components.md](components.md#boutons)).

La couleur de la page (`--fc`, `--fs`, `--f-1` à `--f-4`) est celle de la famille concernée : la famille elle-même, celle du
sous-genre ou, pour un artiste, celle d'où l'on vient (famille, sous-genre, bloc de la recherche filtrée ou fiche d'un
autre artiste) s'il en fait partie, sinon celle de son premier sous-genre (`artSub()` ; provenance dans l'entrée
d'historique, `state.from`, donc gardée au rechargement et par Précédent / Suivant, mais absente d'un lien partagé). L'accueil et le classement utilisent la teinte par défaut (45°).

## Accueil `#/`
1. Bandeau d'accueil `.hero` : titre « Écoute ce que tu ne connais pas encore. », introduction, note, quatre chiffres
   clés, filet arc-en-ciel ; peut être replié sur les chiffres.
2. Mur des familles : trois colonnes de sept, huit et huit cartes `.portal`, chacune dans sa couleur ; deux colonnes de 12 et 11 sur un écran moins large.
   La dernière, `.portal.other`, « Musica Incognita Classique », mène au site classique et reste la dernière quel que soit le tri.
   Au-dessus, à droite (`.fams-h`), « Trier par » (`#homeSort`) : « Famille » (ces colonnes fixes) ou « Artistes », du plus au moins fourni ; à égalité,
   le nombre de sous-genres tranche, puis l'ordre alphabétique. Triées par nombre, les cartes se placent ligne par ligne (`.cols.flat`) : les trois premières sur la première ligne. Le tri est gardé pendant la visite et les cartes dépliées le restent (`homeTiles()`).

Capture : [web-home.png](../../design-system/screenshots/web-home.png), [web-home-dark.png](../../design-system/screenshots/web-home-dark.png), [web-home-by-artists.png](../../design-system/screenshots/web-home-by-artists.png),
[mobile-home.png](../../design-system/screenshots/mobile-home.png), [mobile-home-collapsed.png](../../design-system/screenshots/mobile-home-collapsed.png).

## Recherche filtrée (accueil avec filtres)
1. Titre « Recherche filtrée » et résumé des filtres avec le nombre d'artistes.
2. Pour chaque famille concernée, un `details.ffam[data-fam]`, déplié par défaut : bandeau (`summary`) sur toute la largeur, à
   l'aplat de la famille (`--fs`, texte `--on-fs`), avec son nom (`h3`), son nombre d'artistes pour ces filtres et un
   chevron ; un clic sur le bandeau replie toute la famille.
3. Dedans, pour chaque sous-genre, un bloc `details.fres[data-fam]` (liens dans la couleur de sa famille), dont seul le premier
   de chaque famille est déplié par défaut (les deux s'il n'y en a que deux) : même bandeau, plus fin, à la teinte claire de la famille (`--f-2`), avec son nom (`h4`, lien vers sa
   page) et son nombre d'artistes, puis tableau d'artistes, sans numéros. À partir de 5 artistes, seuls les 3 premiers (`RES_TOP`)
   sont affichés, suivis du bouton `.all` « Afficher plus (n artistes) » / « Réduire » ; jusqu'à 4, tous (même règle que
   les albums d'un artiste). Ce qui a été replié ou déplié le reste au retour d'une fiche, jusqu'au prochain changement de filtre.
   Les familles vont de celle qui a le plus d'artistes trouvés à celle qui en a le moins, puis leurs sous-genres de même.
   Un artiste n'apparaît qu'une fois par famille, dans le premier de ses sous-genres sur la page ; avec un filtre de
   styles, seuls les sous-genres cochés ont un bloc. Tous les tableaux ont les mêmes largeurs de colonnes (`--res-art-w`,
   `--res-orig-w`, `--res-lk-w` ; l'album prend le reste).
4. Familles entières jusqu'à environ 300 artistes (`RES_STEP` ; 3 ou 4 comptés par sous-genre), puis bouton centré « Afficher la suite (n sous-genres) » (`#resMore`).
5. Sur mobile, bouton « Effacer » (`#clearf`, `.btn.sz-sm`) à droite du titre : les filtres sont dans le tiroir.

Capture : [web-filters.png](../../design-system/screenshots/web-filters.png).

## Famille `#/family/<famille>`
1. Bandeau `.ph` : fil d'Ariane, nom, « N sous-genres · N artistes · N albums » (albums affichés de ses artistes).
2. Chapeau coupé à deux lignes : liste des sous-genres, alignée sur les titres de section, même marge à droite.
3. « Artistes clés » : tableau des 25 premiers, colonne Sous-genre ; 10 affichés, les autres derrière
   le bouton `.all` « Afficher tout » / « Réduire » (`#famMore`). Comme la liste et le tableau suivants, sur toute la largeur de la page.
4. « Albums les plus cités par la critique » : liste numérotée de 10 albums (album - artiste, liens d'écoute en fin
   de ligne), badges de classement visibles sur une deuxième ligne `.al-c`.
5. « Sous-genres » : tableau (sous-genre, période, description, artistes clés).

Capture : [web-family.png](../../design-system/screenshots/web-family.png).

## Sous-genre `#/subgenre/<sous-genre>`
1. Bandeau `.ph` : fil d'Ariane, nom, description du sous-genre en sous-titre (`.sub-t`).
2. Colonne `.pg-info` à droite, du bandeau au pied de page, collée au bord, comme sur la fiche artiste : infobox
   « Informations générales » (famille, période, origines (3 pays), nombre d'artistes, composition, sous-genres voisins). Sur mobile, pleine
   largeur, après le contenu, l'essentiel étant sous le titre (`.facts`).
3. « Discographie de base » (avec « N/M avec les filtres » si besoin) : introduction `.hat` et liste sans numéros
   (`ol.al.plain`) d'un album par artiste, pour tous les artistes du sous-genre (pas de tableau d'artistes : il
   répétait ces albums) ; puis `.al-s` : badges de classement affichés par l'étoile, artiste (icône de composition), pays en dessous ;
   liens d'écoute centrés verticalement. En face de l'introduction (`.disc-h` ; en dessous sur mobile), le tri `#discSort`
   (`.lsw.sz-sm`) : « Recommandés » (ordre des seeds, par défaut), « Plus anciens », « Plus récents » (année de l'album
   affiché ; à année égale, ordre recommandé ; sans année : à la fin). Seuls les 10 premiers sont affichés (`DISC_TOP`),
   suivis du bouton `.all` « Afficher plus (n albums) » / « Réduire » (`#discMore`) ; jusqu'à 11, tous (jamais de bouton pour
   un seul album). Le tri est gardé d'un sous-genre à l'autre, et la liste dépliée au retour d'une fiche (`discList()`).
4. « Autres genres de la famille X » (lien vers la famille) : les autres sous-genres de la famille en pastilles
   (`ul.inl#famList`), repliées sur 3 lignes avec « Afficher plus (n sous-genres) » / « Réduire » (`foldRows`).

Titres de section `h3.sec` et contenu alignés sur le nom (`--gutter`), comme sur la fiche artiste.

Capture : [web-subgenre.png](../../design-system/screenshots/web-subgenre.png), [mobile-subgenre.png](../../design-system/screenshots/mobile-subgenre.png).

## Artiste `#/artist/<artiste>`
1. Bandeau `.ph` : fil d'Ariane (accueil › famille › sous-genre › artiste ; famille et sous-genre d'où l'on vient, comme
   la couleur), nom, groupes ou membres en solo en sous-titre (`.sub-t`, ligne vide s'il n'y en a pas).
2. Colonne `.pg-info` à droite, du bandeau au pied de page, collée au bord : infobox des informations générales
   (Wikipédia, origine, type, composition, naissance ou vie / formé en ou activité, genres, famille). Sur mobile, après les artistes proches, l'essentiel étant sous le nom (`.facts`).
3. « Albums incontournables » : liste numérotée des albums (1 à 5 selon la discographie et les classements ; tous ceux du classement agrégé, jusqu'à 9).
   L'album mis en avant dans le sous-genre d'où l'on vient (`picks`) passe en tête.
   À partir de 5 albums, seuls les 3 premiers sont affichés, suivis du bouton `.all` « Afficher plus (n albums) » /
   « Réduire » ; avec 4 albums ou moins, tous (le bouton n'en montrerait qu'un).
4. « Artistes proches » : le groupe, puis ses autres membres, puis les parents et conjoints (toujours en tête), liens éditoriaux puis même scène, époque et pays les plus proches d'abord (ceux qui ne sont proches que par un autre sous-genre que
   celui d'où l'on vient passent à la fin), en une liste de pastilles (nom, composition, drapeau,
   genre sur une deuxième ligne : celui d'où l'on vient s'il est commun, sinon un de la même famille, sinon un commun
   (`simSub()`) ; la fiche s'ouvre sous ce genre), repliée sur 3 lignes (`foldRows()`) avec « Afficher plus (n artistes) » / « Réduire » ;
   jamais pour un seul élément caché : la liste se replie alors sur 2 lignes (règle de `foldRows()`, comme les albums).

Sur ordinateur, la page ne défile pas : la partie albums et artistes proches (`.pg-main`) tient entre le bandeau et
le pied de page (hauteur de l'écran moins l'en-tête, `--band-h` et `--foot-h`) et défile seule, avec sa barre, quand
on déplie une liste (« Afficher plus »), sa position étant rendue par Précédent et Suivant (`innerTop`) ; sa barre touche la colonne d'informations (écart `--s-6` en marge
intérieure droite du contenu, comme sur la page de sous-genre). Sections (`section.art-s` : albums, artistes proches) : les albums au moins la moitié haute de la zone (`min-height: 50%`, plus `--s-6` sous « Afficher plus » quand ils la remplissent : écran bas), les
artistes proches le reste, ne grandissant que vers le bas : « Artistes proches » est au milieu de la zone et ne bouge pas quand on déplie ses artistes (la zone défile) ; titres sans marge haute ; « Afficher plus » à `--s-2` de sa liste, pour
ne pas laisser de grand vide sous la dernière. Titres `h3.sec` et contenu
alignés sur le nom de l'artiste. L'album prime sur la catégorie : titres de section en `--t-lead`, titres d'albums et
numéros en `--t-lg` (année en `--t-md`) ; sur mobile, albums en `--t-md` (année en `--t-lead`).

Capture : [web-artist.png](../../design-system/screenshots/web-artist.png), [web-artist-dark.png](../../design-system/screenshots/web-artist-dark.png),
[mobile-artist.png](../../design-system/screenshots/mobile-artist.png).

## Classement agrégé `#/ranking`
1. Bandeau `.ph` : fil d'Ariane, « Classement agrégé des albums », phrase « Les 1 000 albums les plus cités par N
   classements » listant les classements utilisés, les plus longs d'abord.
2. Tableau `table.rk` : rang, album (titre, année), artiste (lien dans la couleur de sa famille, `td[data-fam]`), positions dans les classements, liens d'écoute dans une
   colonne à part en fin de ligne (`td.lk`), positions séparées par des virgules dans une colonne resserrée
   (`--rk-pos-w`, 30 em) ; toutes les lignes à la hauteur de trois
   lignes de positions (`--rk-pos-lines`), titre de l'album en `--t-md` ; tableau sur toute la largeur de la page, contenu à `--gutter` des bords ; ligne survolée teintée (`--g-1`, comme tous les `table.wt`).
3. Pagination `nav.pager`, centrée, au-dessus et au-dessous du tableau : un bouton `.btn.sz-sm` par centaine, tous de la même largeur (`--pg-w`), étiqueté par
   centaine (« 1-100 », « 101-200 »… ; avec des filtres, les rangs globaux couverts, « 3-510 »), page courante en `.solid` avec `aria-current="page"` ; page gardée dans
   l'adresse (`?page=2`), remise à 1 quand les filtres changent. Depuis la barre du bas, retour à celle du haut. Toujours sur une ligne : quand les dix centaines n'y tiennent
   pas (moins de 892 px, requête de conteneur), deux flèches apparaissent à chaque bout (`.nav` : première et
   précédente, suivante et dernière ; désactivées s'il n'y a pas de page de ce côté) et les centaines défilent entre elles (`.pg-strip`), celle en cours au milieu (`stripAt()`), les autres sans contour ni fond, comme `.quiet`.

Aucune note ni explication du calcul sur cette page, par choix éditorial.

Capture : [web-ranking.png](../../design-system/screenshots/web-ranking.png), [mobile-ranking.png](../../design-system/screenshots/mobile-ranking.png).

## Carte du monde `#/map` (`/map/`)
1. Bandeau `.ph` : fil d'Ariane, « Carte du monde », mode d'emploi (clic, Ctrl + molette ou pincement, glisser, champ « Pays » ; sur écran tactile : appui, deux doigts).
2. Barre `.map-bar` : « Pays au hasard » (parmi les pays qui ont des artistes avec les autres filtres ; remplace les pays
   choisis) et zoom (`.map-z` : +, −, monde entier ; + double le zoom, jusqu'à × 16, soit quatre clics).
3. Carte `.map-frame` sans fond ni contour (la mer est la page, bords estompés par un masque quand on zoome) : SVG
   construit une fois par langue depuis `assets/world.js` (chargé à la première visite), zoom et position gardés d'un
   rendu à l'autre ; le bouton « Carte » de l'en-tête (et le lien du pied de page) remet le monde entier, sans cadrer les pays déjà choisis. Pays colorés en sept niveaux selon le nombre d'artistes (`MAP_STEPS` : 1, 5, 10, 25, 50, 100, 500+ ;
   `--map-1` à `--map-7`, du jaune pâle au turquoise très foncé, l'inverse en sombre), pays choisis `--map-on`,
   micro-États en points de 5 px. La molette seule fait défiler la page (message bref `.map-hint` « Ctrl + molette pour
   zoomer »). Survol : contour et bulle (drapeau, nom, nombre d'artistes) près du curseur. Clavier : Tab sur les pays qui
   ont des artistes (bulle au centre), Entrée ou Espace pour choisir. Un clic gauche
   ajoute le pays au filtre `country`, un second l'en retire ; un pays ajouté ailleurs (champ « Pays », liste, adresse)
   est cadré.
4. Légende `.map-leg` sous la carte (seuil sous chaque case, tranche au survol).
5. Sans pays choisi : « Pays les plus représentés » (liens `data-pick`) sur deux rangées entières (`data-rows="2"
   data-fit`, recalculé quand la largeur change). Avec des pays : pour chacun, ses artistes en pastilles sur trois
   rangées puis « Afficher les N autres » (`data-rows="3"`).

## Généalogie `#/graph` (`/graph/`)
Site principal seulement ; code dans `src/graph.js`, liens dans `data/lineage.txt`. Accès : bouton « Graphe » de l'en-tête, ligne des chiffres dans le bandeau d'une famille, « Informations générales » d'un sous-genre (pas la place pour un sixième lien dans le pied de page mobile).
1. Bandeau `.ph`. Pas de champ de recherche propre : ici, la recherche de l'en-tête mène aux familles et aux sous-genres de la généalogie (son texte d'invite le dit), et en dernier aux pages des artistes. Un sous-genre s'ouvre depuis sa propre case, une famille depuis le lien du sous-titre.
2. `/graph/` : les familles et leurs influences les plus fortes. Une région qui a des musiques traditionnelles a deux cases de même couleur, vers la même page : traditionnelle (`.gr-b.trad`, nom en italique suivi d'un petit « (traditionnel) » sauf s'il le dit déjà, tout en haut) et « Moderne », plus bas. « Musique classique » (`.other`, couleurs du site classique) est aussi en haut ; ce n'est pas un lien. Dans tous les arbres, une pointe de flèche au bout de chaque trait, côté enfant.
   `/graph/<famille>/` : ses sous-genres (musiques traditionnelles en italique, en haut) et ceux d'autres familles dont ils viennent directement.
   `/graph/<sous-genre>/` : dans une bande d'une autre teinte en bas du bandeau, sa lignée principale complète, du point de départ au sous-genre (`.gr-line`, texte simple avec des liens, sur une seule ligne ; trop longue pour la largeur, « … » remplace les genres du milieu et le bouton `#graphFold` (texte en gras, sans pastille) à droite, « Déplier » / « Replier », les montre tous, avec un défilement en largeur, sans changer la hauteur de la bande (`--gr-line-h`) ; au défilement, c'est la seule partie du bandeau qui reste, collée sous l'en-tête ; rien pour un point de départ), puis jusqu'à trois générations d'ancêtres au-dessus et deux de descendants
   en dessous (12 descendants directs d'abord, « Afficher » au-delà).
3. Dessin `.gr-frame` (SVG) : arbre généalogique de haut en bas, traits à angle droit, liens d'un même parent sur un tronc commun ; un trait part d'une case et y arrive là où il est le plus droit, à 24 px au moins des coins (`graphStraighten()`) ; une génération plus large
   que la page prend plusieurs rangées, recalculées quand la largeur change ; il ne défile en largeur que s'il le faut. Cases `.gr-b` à la couleur de leur famille (`--f-2`, le centre en `--fs`), trait épais
   pour l'origine principale, trait fin pour une autre influence. Survol ou focus : les liens de la case ressortent ; survol ou focus clavier : contour à l'intérieur de la case (le dessin le couperait à l'extérieur), sans soulignement. Un clic met la
   case au centre ; la case du centre, qui porte « Ouvrir la page → » à la place de ses dates, mène à la page du sous-genre. Les cases sans artiste qui passe les filtres sont estompées.
4. Légende `.gr-leg` (`.card` à l'intérieur) : bloc en haut à droite (`--gr-leg-w`), comme les informations générales d'un sous-genre : son titre juste sous le filet du bandeau et de la même couleur, pas plus haut que son texte, visible pendant le défilement ; jusqu'à 1100 px de large et sur mobile, carte sous le dessin.

Capture : [web-graph.png](../../design-system/screenshots/web-graph.png), [web-graph-subgenre.png](../../design-system/screenshots/web-graph-subgenre.png),
[mobile-graph.png](../../design-system/screenshots/mobile-graph.png).

## À propos `#/about`
1. Bandeau `.ph` : fil d'Ariane, « À propos » (sans sous-titre). Introduction `.lead.wide`
   sur toute la largeur.
2. Paragraphe `p.lead` présentant le projet (chiffres tirés de la base).
3. Tableaux `table.wt` : sources (MusicBrainz, Wikipédia, gueuleuses.com, liens d'écoute), classements d'albums (lien
   vers chaque liste, adresse dans `data/chart-lists.json`), licences.

Liens vers cette page : pied de page de toutes les pages (`.foot-nav`) et tiroir « Paramètres ». Numéro de version dans le tiroir « Paramètres » (« Version x.y.z » : `stats.version`, calculé par `site_version()` dans `build.py` à partir des tags git). Pas
d'explication du calcul du classement ici non plus.

## API `#/api` (`/api/`)
1. Bandeau `.ph` : fil d'Ariane, « API », « Les données du site en JSON, en lecture seule ».
2. Paragraphe `p.lead` : adresse de base et chiffres tirés de la base.
3. Tableaux `table.wt` : adresses (liens vers un exemple de chaque fichier, en `code`), champs principaux.
4. Exemples en blocs `pre.code` (curl, `fetch`), puis règles en liste (GET seulement, CORS, mise à jour, version,
   licence, lien vers `docs/fr/api.md`).

La page est servie sur `/api/`, à côté des fichiers JSON (`_site/api/index.html`, écrite par `pages()`). Lien depuis
le pied de page (`.foot-nav`).

## Page introuvable
Identifiant absent de la base ou adresse inexistante (`404.html` de GitHub Pages, écrite par `build.py` depuis le même
gabarit que les autres pages) : `notFound()`, classe `.p404` du `body`. En-tête complet du site (recherche, artiste au
hasard, classement, carte, paramètres), sans la colonne des filtres ni, sur mobile, son bouton ; bandeau `.ph` plus épais (`--s-9` au-dessus et au-dessous du titre), une
phrase et un bouton `.btn.solid` vers l'accueil, centrés ; pied de page collé au bas de l'écran.
