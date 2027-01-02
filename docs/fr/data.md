# Les données de Musica Incognita

*[English](../data.md) · Français*

Manuel de maintenance de la base : d'où viennent les données, comment les écrire, comment les vérifier. Pour
l'interface, voir [design-system/](design-system/README.md) ; pour l'usage du site, le [README](../../README.fr.md).

## Sommaire

- [Chaîne de fabrication](#chaîne-de-fabrication)
- [Sources](#sources)
- [Format des seeds](#format-des-seeds)
- [Origine des artistes](#origine-des-artistes)
- [Conventions](#conventions)
- [Fichiers complémentaires](#fichiers-complémentaires)
- [Règles d'affichage](#règles-daffichage)
- [Classement agrégé](#classement-agrégé)
- [Rapports de contrôle](#rapports-de-contrôle)
- [Procédures](#procédures)

## Chaîne de fabrication

```
data/seeds/*.txt ─┐
data/i18n/en.json ┤
classements ──────┼─ charts.py ─→ data/cache/charts.json ────────┐
MusicBrainz ──────┴─ enrich.py ─→ data/cache/*.json, raw/*.json ─┴─ build.py ─→ data/db.json + _site/
```

| Commande | Effet |
|---|---|
| `python3 scripts/make.py data [étapes]` | `charts.py` (classements), `build.py`, `enrich.py` (MusicBrainz), puis `build.py` à nouveau. Long, réseau |
| `python3 scripts/make.py site` | `build.py` seul : quelques secondes, sans réseau |
| `python3 scripts/make.py check` | construit et vérifie (voir [Rapports de contrôle](#rapports-de-contrôle)) |

- `charts.py` ne fait que télécharger et lire les listes ; `build.py` rattache leurs entrées aux fiches. `enrich.py`
  lit ces rattachements dans `data/db.json` pour choisir les artistes à vérifier : d'où une construction avant lui.
- `enrich.py` est incrémental (cache dans `data/cache/raw/`) : on peut l'arrêter et le relancer. Étapes : `mb` (artistes),
  `mbrg` (albums), `export`, `mbdisc` (taille des discographies, après `export` dont il lit le résultat), `life` (dates de fin, après `export` ; les artistes les plus anciens d'abord ; `--refresh-life life` redemande ceux qui n'ont pas de fin). Exemple : `python3 scripts/make.py data mb mbrg export mbdisc`. Les caches sont écrits de façon atomique :
  un arrêt en cours d'écriture ne les corrompt pas. Un échec réseau (coupure, 503 répétés) n'est jamais mis en cache :
  l'entrée est redemandée au passage suivant. `--retry-empty` redemande aussi les recherches et les listes de membres vides déjà en cache
  (`python3 scripts/enrich.py --retry-empty mb mbrg export mbdisc`). `charts.py` s'arrête sans rien écrire si une liste a moins de 90 %
  des entrées attendues (`size` dans `data/chart-lists.json`), sauf avec `--force`.
- Identification (`choose()` dans `enrich.py`) : parmi les homonymes trouvés par la recherche, celui dont la
  discographie contient des albums de la seed. Sinon (discographie non interrogée), le mieux noté par MusicBrainz parmi
  les trois premiers candidats plausibles (pays de la seed ou inconnu), avec un bonus de 8 points pour le pays de la
  seed (`COUNTRY_BONUS`) : un homonyme du même pays ne l'emporte pas sur un écart net. Un candidat sans pays, sans
  album retrouvé, n'est pas retenu si un homonyme d'un autre pays est mieux noté : nom ambigu, artiste laissé non
  identifié (préciser alors `[groupe]` ou `[solo]` dans les seeds). Le choix se recalcule sans réseau :
  `python3 scripts/enrich.py export`. Un homonyme que ces règles ne départagent pas (artiste absent des résultats,
  nom écrit dans un autre alphabet sur MusicBrainz) se corrige par `"mbid"` dans `data/overrides.json`.
- Rattachement d'un album (`match_album()`) : titre identique (parenthèses ignorées), sinon titre inclus dans l'autre
  (sous-titre, nom de l'artiste) à 2 ans au plus de l'année de la seed. Un album est préféré à un EP ou un single du
  même titre ; un EP n'est à égalité que si la seed le dit (`EP`), et pour un album de la seed, un single ou un EP à plus d'un an de son année est écarté (morceau-titre, réédition). Remixes et autres versions
  (« remix », « remodel », « edit », « version »…) écartés sauf si la seed les nomme. Un album non rattaché figure dans
  `verification-report.tsv` (`ALBUM?`).
- Variables : `MB_GAP` (secondes entre deux requêtes MusicBrainz, 1,6 par défaut) ; `MB_SCOPE=all` pour vérifier
  toutes les discographies. Par défaut, seules les scènes de niche (`RISKY_SUBS` dans `enrich.py`) sont vérifiées.
  `MB_SCOPE=all` demande plusieurs heures de requêtes : ne le lancer que volontairement.
- Les pages des classements téléchargées par `charts.py` (`data/cache/raw/charts/`) restent hors du dépôt : ce sont des
  copies de sites tiers, retéléchargées si besoin.
- `data/db.json` (base complète) est généré et hors du dépôt ; la page en reçoit une version compacte (`assets/db.js`).

## Sources

| Source | Rôle |
|---|---|
| Sélection éditoriale (`data/seeds/*.txt`) | Familles, sous-genres, artistes, albums d'entrée, liens entre artistes, pays, composition |
| [MusicBrainz](https://musicbrainz.org) (CC0) | Identification des artistes, existence et année des albums, contrôle du pays et du genre, années de formation et de fin (groupes) ou de naissance et de décès (artistes solo), nombre d'albums studio |
| Rolling Stone 500 (2020), 2000s (2011), XXIe siècle (2025) | Positions des albums : badges ★ et classement agrégé |
| Pitchfork : années 60, 70, 80, 90, 2000, 2010 | Idem |
| NME 500 (2013), Paste 300 (2024), Apple Music 100 (2024) | Idem |
| Rolling Stone Metal 100 (2017) et Hip-hop 200 (2022) ; Metal Hammer : XXIe siècle (100) | Idem, avec un poids réduit (classements de genre) |
| Wikipédia, *List of best-selling albums* | Badge « Meilleures ventes » et classement agrégé (comme un classement généraliste) |
| [gueuleuses.com](https://gueuleuses.com/) | Groupes metal et punk à chanteuses au chant saturé (sélection des plus connus) |
| Catégories Wikipédia, MusicBrainz | Artistes non binaires (code `nb`) |
| Classements nationaux (2026-12) : Rolling Stone Deutschland, Argentina, Brasil, Japan et Italia ; El País (top 10) ; Kyunghyang Shinmun & Gaseum Network (Corée) ; Afisha Daily (espace post-soviétique) | Repérage des artistes absents dans les scènes non anglophones (sources : [Origine des artistes](#origine-des-artistes)). Pas de badge ni de place dans le classement agrégé |
| Classements nationaux, seconde série (2026-12) : 台灣流行音樂200最佳專輯 (Taïwan) ; Rolling Stone Indonesia ; Rolling Stone Chile et Nación Rock ; Rolling Stone en Español (Colombie) ; Hürriyet Kelebek (Turquie) ; Telex et HVG (Hongrie) ; Lust for Life (Pays-Bas) ; Espreso (Ukraine) ; Mr & Mrs 55 et Film Companion (Bollywood) ; à défaut, classements par pays de BestEverAlbums, complétés par une sélection éditoriale | Idem pour vingt autres langues |
| Artistes femmes et non binaires (2026-12) : DigitalDreamDoor (200 Best Albums by Female Artists) ; The FADER (150 More Great Albums Made by Women) ; Autostraddle, WhatCulture et Stacker (artistes queer, trans et non binaires) ; LatFem et Ruidosa ; Billboard (50 Best Female Latin Pop Artists) | Artistes absentes de la base |

Seuls l'artiste, le titre, l'année et la position sont repris des classements. La source est citée sur chaque badge
et, avec un lien vers chaque liste (`url` dans `data/chart-lists.json`), sur la page « À propos » du site.
ListenBrainz (popularité, artistes similaires) n'est pas utilisé : il demande un jeton personnel.
RateYourMusic n'a pas pu être utilisé : le site bloque tout accès automatisé (ne pas chercher à contourner un blocage).

## Format des seeds

Un fichier par famille, `data/seeds/NN_<famille>.txt` (`01_rock.txt` … `22_experimental-soundtracks.txt`, nommés d'après l'identifiant), dans l'ordre des
familles ; `00_families.txt` fixe cet ordre (place à l'accueil, couleur) et l'identifiant anglais de chaque famille. Les fichiers sont lus dans l'ordre alphabétique.
L'ordre des blocs `##` d'un fichier est celui des sous-genres de la famille sur le site (par filiation et par époque ; dans les tuiles de l'accueil, par nombre d'artistes),
l'ordre des lignes d'un bloc celui de ses artistes (définitions et références `@` mêlées). Exemple :

```
# FAMILY Drum & bass, Bass music
## Jungle | 1992-1997 | Description courte du sous-genre.
Goldie | GB | | Timeless (1995); Saturnz Return (1998) > Rufige Kru, A Guy Called Gerald
DJ Rap | GB | f | Learning Curve (1999)
The Hold Steady | US | | * groupe
Burial | GB | | Untrue (2007) [solo]
@A Guy Called Gerald : Black Secret Technology
LTJ Bukem
```

| Ligne | Sens |
|---|---|
| `# FAMILY Nom \| identifiant` | Déclare une famille et son identifiant anglais (adresse `/family/<identifiant>/`, couleur, image d'aperçu), dans `00_families.txt` |
| `# FAMILY Nom` | Ouvre une famille déjà déclarée (ou la crée, identifiant tiré du nom) |
| `## Nom \| identifiant \| époque \| description` | Ouvre un sous-genre. L'identifiant, en anglais (slug du nom anglais), fait l'adresse `/subgenre/<identifiant>/` et la clé des traductions ; époque et description peuvent rester vides. Un `## Nom` déjà défini dans la même famille complète le sous-genre existant |
| `Artiste \| pays \| composition \| albums > proches` | Définit un artiste dans le sous-genre courant |
| `@Artiste` ou `Artiste` seul | Ajoute un artiste déjà défini ailleurs au sous-genre courant |
| `@Artiste : Album` | Idem, en précisant l'album à mettre en avant dans ce sous-genre |
| `# autre chose` | Commentaire |

Champs d'une ligne d'artiste :

- **pays** : code ISO à deux lettres (`GB`, `FR`, `JP`…), ou plusieurs séparés par des virgules (`GB, LK`), le principal en premier.
  - Pays principal : celui auquel on associe d'abord l'artiste, en général celui de sa scène (Haendel : l'Allemagne, malgré sa carrière à Londres). Il vient toujours en premier.
  - Autres pays : une origine ou une double culture avérée, qui compte dans sa vie ou sa musique (M.I.A., Manu Chao),
    confirmée par une source indépendante. Wikidata ne fait que suggérer des candidats : il mélange origine, naturalisation tardive et passeport honorifique.
  - Exclus : un simple lieu de résidence, une naturalisation tardive ou fiscale, un pays disparu.
  - Groupe : le pays où il s'est formé et a fait carrière, pas ceux des passeports de ses membres. Un deuxième pays seulement s'il
    a été fondé par des musiciens de plusieurs pays et que c'est son identité (Heilung, Lamomali), s'il a fait une part majeure de
    son œuvre dans deux pays (Bee Gees), ou si un changement durable de composition l'a rendu binational pour ses disques majeurs.
    Un membre seul, même légendaire, ne suffit pas : Mayhem reste norvégien, malgré Dead (Suède) et Attila Csihar (Hongrie).
    En cas de doute : en filtrant sur ce pays, s'attend-on à trouver le groupe ?
  - Naissance dans un autre pays : elle compte si un parent en vient ou si l'artiste y a commencé la musique (Rezz : Ukraine ; Cheikh Lô : Burkina Faso),
    pas si ses parents n'y étaient que de passage (Joe Strummer, Femi Kuti).
  - Deux pays, trois par exception. Ils sont tous affichés, dans cet ordre, partout où l'artiste apparaît avec son origine ; le filtre par pays et la carte comptent l'artiste dans chacun.
- **composition** (qui est l'artiste : femme, homme, groupe mixte…) : voir [Conventions](#conventions).
- **jamais de single** : un album est un album studio, un live, un EP, une compilation ou une bande originale. Pour un
  artiste connu par un single, mettre l'album ou l'EP qui le contient, sinon une compilation de l'artiste ; un titre que
  MusicBrainz classe comme single est signalé dans `build-warnings.txt`, et un test refuse `single` dans les seeds. À défaut
  de disque de l'artiste contenant le titre : un autre EP ou album de l'artiste, ou une compilation collective s'il n'en a
  aucun.
- **albums** : `Titre (année)` ou `Titre (année, compil|live|EP|BO)` (`BO` : bande originale), séparés par `;`, dans l'ordre de
  recommandation. `* solo` ou `* groupe` à la place des albums : artiste ajouté depuis un classement, dont les albums
  viennent des classements. Le titre désigne l'album partout (classements, MusicBrainz, API) : deux albums d'un
  artiste ont des titres distincts, précisés au besoin entre parenthèses, que classements et MusicBrainz ignorent
  (« Weezer (Blue Album) (1994) ; Weezer (Green Album) (2001) », « Peter Gabriel (III) (1980) »). Un titre répété est
  signalé dans `build-warnings.txt`.
- **Apostrophe droite** (`'`) dans les noms et les titres ; `build.py` redresse celles des classements.
- **`> proches`** : artistes proches, séparés par des virgules (liens éditoriaux, affichés sur la fiche). Ne pas y répéter
  un lien trouvé tout seul (groupe et membre, parenté, mariage).
- **`[groupe]` ou `[solo]`** en fin de ligne : nature de l'artiste. Elle prime sur MusicBrainz ; un désaccord est
  signalé dans `build-warnings.txt` (souvent un homonyme : voir `"mbid"` dans `data/overrides.json`). La nature d'une
  ligne `* solo` ou `* groupe`, devinée à l'ajout depuis un classement, n'est qu'un repli quand MusicBrainz ne la
  donne pas.

L'identifiant (et l'adresse `/artist/<identifiant>/`) est tiré du nom : « The Beatles » → `the-beatles`. Un nom sans lettre
latine ni chiffre reçoit un identifiant choisi dans `ARTIST_IDS` (`build.py` : « !!! » → `chk-chk-chk`, ou adresse déjà
publiée à garder : « The La's » → `the-las`) ; sinon
`build.py` le signale. Un artiste défini
deux fois est signalé, la seconde ligne devient une simple référence. Un artiste écrit sous deux graphies (« & » ou
« and », article « The ») est aussi signalé : garder une ligne, passer les autres en référence `@Artiste` (l'adresse de la
fiche disparue n'est pas redirigée).

Un artiste se définit une seule fois, dans le sous-genre principal (le premier de sa fiche) ; ses autres sous-genres le
citent par `@Artiste`, dans leur propre famille. Les anciennes directives `# MOVE` et `# ORDER` sont retirées (2026-12) :
`build-warnings.txt` les signale.

## Conventions

- **Composition** (champ `comp` ; mêmes codes dans le filtre de l'adresse, `comp=f,fx`, avec `u` pour « non vérifiée ») :
  - `f` : femme, ou groupe exclusivement féminin ;
  - `fx` : groupe mixte comptant au moins une femme parmi ses membres permanents ;
  - `nb` : personne non binaire, seulement sur déclaration publique claire de l'artiste ; dans le doute, ne rien
    changer et le signaler ;
  - `m` : homme, ou groupe exclusivement masculin, seulement si c'est vérifié (pour un groupe : le genre de tous
    ses membres permanents est connu) ;
  - vide : composition non vérifiée (filtre « Non vérifiée »), jamais « homme par défaut ». À la construction, une
    personne que MusicBrainz dit de genre masculin passe en `m` (`composition()` dans `build.py`), si son
    identification est sûre : un album des seeds retrouvé sur MusicBrainz, un identifiant imposé (`overrides.json`),
    ou, discographie jamais interrogée, le même pays dans les seeds et sur MusicBrainz (depuis la version 3 : une
    discographie interrogée sans album retrouvé laisse l'artiste non vérifié, l'homonyme est possible). Une personne
    encore non vérifiée prend `m` ou `f` d'après le sexe ou genre de son élément Wikidata (P21 : homme, femme, y
    compris trans), si cet élément est sûr : relié par son identifiant MusicBrainz sûr ou par le pays des seeds, ou
    trouvé par le titre de son article (voir « Sources »). Une autre valeur (non binaire, genderqueer…) est seulement
    signalée dans `build-warnings.txt`. Un groupe reste non vérifié tant que les seeds ne disent pas `m` ou `fx`.
  Seuls comptent les membres officiels et durables : une choriste, une invitée ou une musicienne de tournée ne
  fait pas d'un groupe masculin un groupe mixte (Pink Floyd est `m`). Un collectif dont les membres changent
  souvent, avec des hommes et des femmes selon les albums, est `fx`.
  Un groupe dont on sait qu'il compte au moins une femme et un homme est `fx`. Une femme trans est codée `f`, un
  homme trans `m`. On classe l'artiste, pas le personnage : un groupe virtuel selon ses membres réels
  (Gorillaz), une artiste de drag selon son propre genre (Verka Serduchka, Big Freedia).
- **Large plutôt que profond** : le site sert à découvrir des sous-genres. Il couvre le plus possible de sous-genres et de
  pays, sans aller très loin dans chacun : **10 à 15 artistes** par sous-genre, c'est la bonne taille, avec 2 ou 3 albums
  chacun. 20 à 25 peuvent se justifier pour un genre majeur, mais doivent rester l'exception ; une petite scène de 5 bons
  artistes mérite son sous-genre. Un nom comme « Pop & rock <pays> » désigne un pays, pas un style : dès qu'il grossit, y
  chercher les vraies scènes (époque, mouvement, langue, style) et le découper, plutôt que de couper dans les artistes.
- **25 artistes au plus par sous-genre** (règle de l'utilisateur, depuis la version 4.3.6 ; 29 de la 3.4.0 à la 4.3.5) : un plafond, pas une cible. Un sous-genre qui atteint 26 artistes est soit réduit à ses artistes majeurs (en limitant ce qui est
  repris d'un classement ou d'une liste : `keep_top`, `keep_albums`), soit découpé (par période, par scène, par style). La
  limite est `SUB_LIMIT` dans `build.py` ; `check.py` échoue si un sous-genre l'atteint. Un artiste cité avec `@` compte
  dans chacun de ses sous-genres.
- **5 artistes au moins par sous-genre** (règle de l'utilisateur, depuis la version 4.0.0 ; `SUB_MIN` dans `build.py`, vérifié par
  `check.py`) : un sous-genre qui passe en dessous reçoit des artistes qui appartiennent vraiment à la scène, ou rejoint
  un sous-genre voisin. Jamais un artiste ajouté seulement pour faire nombre.
- **45 sous-genres au plus par famille** (règle de l'utilisateur, depuis la version 4.3.9, 49 depuis la 3.5.0 ; `FAM_LIMIT` dans `build.py`, vérifié par `check.py`) :
  une famille qui en atteint 46 cède des sous-genres à une famille voisine, de préférence plus petite et où sont déjà certains de leurs artistes, ou se coupe en deux.
- **10 sous-genres et 100 artistes au moins par famille** (règle de l'utilisateur, depuis la version 4.3.8 ; `FAM_MIN` et `FAM_MIN_ARTISTS`
  dans `build.py`, vérifiés par `check.py` ; un artiste de plusieurs sous-genres compte une fois) : une famille plus petite est étoffée, ou rejoint une voisine.
- **Ajouter ou retirer un artiste** : cinq questions, sur la base telle qu'elle est ce jour-là. Dans le doute : ne pas
  ajouter, et ne retirer que s'il faut de la place.
  1. Le sous-genre a-t-il de la place (au-delà de 15 artistes, il faut une bonne raison), et l'artiste lui apporte-t-il quelque chose qui manque (pays, époque, style, femmes) ?
  2. Quelle est son importance dans la scène (place dans les classements, rôle fondateur) ?
  3. Quelle est sa notoriété (nombre de langues Wikipédia de son élément Wikidata) ?
  4. Est-il lié à des artistes déjà présents (groupe, membres, famille), ou déjà représenté par son groupe ?
  5. Est-ce que ça vaut le coup pour qui découvre la scène ?
- **Artistes ajoutés depuis les classements** : albums `* solo` / `* groupe`, rangés dans des sous-genres existants si
  possible.
- **Traductions** : tout nouveau sous-genre, famille ou classement a sa traduction dans chaque `data/i18n/<code>.json`
  (langues : `docs/fr/languages.md`).
- **Seeds en français** (noms des sous-genres, descriptions) ; l'anglais vient de `en.json`.

## Origine des artistes

Les seeds ont d'abord été écrits par vagues d'ajouts, un fichier par vague ; ils sont regroupés par famille
depuis 2026-12 (l'historique reste dans git). Vagues successives :

- **Base initiale** : dix fichiers de genres (rock, metal, électronique, drum & bass et UK bass, hip-hop, soul jazz blues, folk country pop, francophone, monde, expérimental et classique).
- **Itération 2** : trous révélés par la comparaison avec les classements Rolling Stone 500 et Pitchfork, et grands noms oubliés.
- **Classements de la critique** : artistes des classements absents de la base, généralistes puis metal et hip-hop (Rolling Stone, Metal Hammer) ; albums `*` repris des classements.
- **Gueuleuses, artistes trans, ventes** : groupes metal et punk à chanteuses au chant saturé (répertoire gueuleuses.com), artistes trans et non binaires, artistes des meilleures ventes d'albums (Wikipédia).
- **Ajouts demandés** : artistes absents signalés par l'utilisateur.
- **Grammys** : lauréat de l'album de l'année, ou au moins deux Grammys du meilleur album, ou deux nominations à l'album de l'année.
- **Pays** : un artiste (le plus connu à l'international) pour chaque pays absent de la base.
- **Scènes manquantes** : passe sur le metal, musiques d'Europe, rap hors de France et des États-Unis, puis toutes les familles ; scènes repérées dans la classification de RateYourMusic (consultée à la main : le site bloque l'accès automatisé).
- **Musique classique** : de la musique médiévale au modernisme du XXe siècle (passée sur le site classique dans la version 4.0.0).
- **Classements nationaux (2026-12)** : artistes absents de la base, relevés dans des classements d'albums publiés en allemand, espagnol, portugais, japonais, coréen, italien et russe, pour réduire le biais des sources anglophones et francophones. Sources : Rolling Stone Deutschland (Die 50 besten deutschen Alben, 2010), Rolling Stone Argentina (Los 100 mejores discos del rock nacional, 2013), El País (Los 50 mejores discos españoles del último medio siglo, 2025, top 10), Rolling Stone Brasil (Os 100 maiores discos da música brasileira, 2007), Rolling Stone Japan (100 Greatest Japanese Rock Albums, 2007), Kyunghyang Shinmun & Gaseum Network (한국대중음악 100대 명반, 2007), Rolling Stone Italia (I 100 dischi italiani più belli di sempre, 2012), Afisha Daily (100 лучших постсоветских альбомов, 2022). Albums : ceux de ces classements.
- **Classements nationaux, seconde série (2026-12)** : artistes absents de la base, relevés dans des classements d'albums en chinois, indonésien, espagnol, arabe, turc, polonais, persan, thaï, vietnamien, suédois, norvégien, néerlandais, flamand, grec, ukrainien, danois, hindi, tchèque, hongrois et roumain. Sources : 台灣流行音樂200最佳專輯 (1975-1992, Taïwan), Rolling Stone Indonesia (150 Album Indonesia Terbaik, 2007), Rolling Stone Chile (Los 50 mejores discos chilenos, 2008), Nación Rock (51 mejores discos de rock chileno, 2016), Rolling Stone en Español (50 grandes álbumes colombianos del siglo XXI), Hürriyet Kelebek (Türkiye'nin en iyi 100 albümü), Telex (A 100 legfontosabb magyar lemez, 2026) et HVG (Minden idők legjobb magyar lemezei, 2014), Lust for Life (Holland Troef, 2018), Espreso (30 альбомів України, 2021), Mr & Mrs 55 (Top 30 classic Bollywood soundtracks) et Film Companion (albums de la décennie 2010) ; à défaut de classement critique national accessible (Suède, Norvège, Danemark, Belgique, Pologne, République tchèque, Roumanie, Grèce, Mexique, Espagne, Égypte, Liban, Maroc, Tunisie, Syrie, Irak, Iran, Inde, Thaïlande, Viêt Nam) : classements par pays de BestEverAlbums, complétés par une sélection éditoriale des artistes majeurs de ces scènes. Albums : ceux des classements quand ils en donnent un.
- **Artistes femmes et non binaires (2026-12)** : artistes absentes de la base, relevées dans des classements consacrés aux femmes et aux artistes queer, trans et non binaires. Sources : DigitalDreamDoor (200 Best Albums by Female Artists, 2025), The FADER (150 More Great Albums Made by Women, 2017), Autostraddle (50 best albums of the 2010s by queer and trans musicians), WhatCulture (10 transgender and non-binary musicians), Stacker (50 best albums by LGBTQ musicians), LatFem et Ruidosa (encuesta de discos de artistas latinoamericanas, 2021), Billboard (50 Best Female Latin Pop Artists of All Time, 2025). Aucun classement critique en français n'a été trouvé. NPR (Turning the Tables) et Rolling Stone (Women Who Rock) refusent l'accès automatisé : non consultés. Albums : ceux des classements quand ils en donnent un.
- **Classements de genre et nationaux, troisième série (2026-12-11)** : artistes absents de la base, cités par Rolling Stone Indonesia (150 Album Indonesia Terbaik, 2007), Rolling Stone Brasil (2007), Rolling Stone (50 Best Latin-American Rock Albums, 2023 ; 100 Greatest Country Albums, 2022), Jazzwise (100 Jazz Albums That Shook the World, 2006), MOJO (50 Greatest Reggae Albums, 2023), Pitchfork (50 Best IDM Albums, 2017 ; 50 Best Ambient Albums, 2016) et Thump (99 Greatest Dance Albums, 2015). Albums : ceux des classements. Composition : femmes d'après MusicBrainz, hommes déduits de MusicBrainz au build ; groupes non vérifiés.
- **Scènes européennes (2026-12-15)** : moins de 30 artistes par sous-genre, à partir de la 3.4.0 ; chaque retrait a été jugé sur la place dans les classements, le rôle dans la scène, le nombre de langues Wikipédia et les liens avec les autres artistes. Rock & pop ukrainiens, de 38 à 25 artistes : la liste d'Espreso (30 альбомів України, 2021) n'a pas de rang, d'où un choix éditorial ; Okean Elzy y arrive depuis « Rock russe & soviétique ». Rock russe & soviétique, de 31 à 20 : carrières solo de leaders représentés par leur groupe (Boris Grebenshchikov, Leonid Fyodorov, Egor i Opizdenevshie) et groupes les moins connus retirés. Pop & rock suédois, de 37 à 24, choix éditorial : aucun classement critique national accessible ; Lars Gullin et Jan Johansson passent dans « Jazz européen & ECM », Monica Zetterlund dans « Jazz vocal ». Pop & rock néerlandais, de 30 à 22, choix éditorial.
- **Rock et chanson d'Italie (2026-12-15)** : rock italien réduit de 36 à 25 artistes, chanson italienne de 31 à 23. Gardés : ceux classés 50e ou mieux par Rolling Stone Italia (I 100 dischi italiani più belli di sempre, 2012), plus Marlene Kuntz, Gianna Nannini, Litfiba, Skiantos et Krisma pour le rock, Paolo Conte, Gino Paoli, Mina, Enzo Jannacci, Antonello Venditti, Mia Martini, Piero Ciampi et la Nuova Compagnia di Canto Popolare pour la chanson, par choix éditorial. De cette liste, seuls les artistes classés 50e ou mieux, ou cités pour au moins 2 albums, doivent désormais avoir une fiche (`keep_top`, `keep_albums`) ; les autres gardent leur badge s'ils en ont déjà une.
- **Pop & rock turcs, rock chilien (2026-12-15)** : Turquie réduite de 37 à 24 artistes, avec les mêmes critères ; de la liste du jury publiée par Hürriyet (100 albums, 2017), seules les 10 premières places sont connues, d'où un choix éditorial pour le reste (Nur Yoldaş, 10e, est gardée). Chili réduit de 31 à 22 : les 19 artistes de ce sous-genre cités par Rolling Stone Chile (Los 50 mejores discos chilenos, 2008), plus Chancho en Piedra, Javiera Mena et Camila Moreno par choix éditorial. Les listes ne servent qu'à ce choix, pas au classement agrégé.
- **Découpages de la 3.4.0 (2026-12-15)** : aucun artiste cité par un classement ne part. La Corée, 62 artistes en deux sous-genres, devient « Folk coréen » (12), « Rock & blues coréens » (15), « Pop & ballades coréennes (avant la K-pop) » (12) et « Rock indé coréen (Hongdae) » (12) ; 11 artistes retirés, classés 75e ou plus loin avec un seul album dans la liste de Kyunghyang Shinmun & Gaseum Network (2007), ou déjà représentés par leur groupe ; Lee So-ra gardée par choix éditorial. « Indie rock 2000s » devient « Indie rock nord-américain 2000s » (26) et « Indie rock britannique 2000s » (6) ; Brandon Flowers et Peter Doherty, représentés par leurs groupes, retirés. « Mandopop & cantopop » devient « Mandopop » (24) et « Cantopop » (9, Faye Wong est dans les deux) ; Cui Jian reste dans « Rock chinois ». « Raï & musiques maghrébines » devient « Raï » (10) et « Chaâbi, kabyle & musiques du Maghreb » (21) ; Hamid El Kasri et Hasna El Becharia passent dans « Gnawa ». « Metalcore & mathcore » devient « Metalcore » (23) et « Mathcore » (7) ; Suicide Silence et Despised Icon restent en « Deathcore » seulement. « Indie pop scandinave 2000s » (8) sort de « Pop expérimentale & indie pop 2000s » (22). Six sous-genres ont changé de nom et d'adresse.
- **Genres internationaux allégés (2026-12-15)** : seulement des artistes cités par aucun classement, surtout des carrières solo et des supergroupes dont les musiciens restent représentés par leurs groupes. Alt-country & americana : John Butler Trio, Levon Helm, Lydia Loveless et Whiskeytown retirés (27 restent). Indie folk : Philip Selway et Monsters of Folk (28). Art pop : FFS et The Good, the Bad & the Queen (28). R&B alternatif : Zayn (29).
- **Artistes pop ajoutés (2026-12-15)** : neuf artistes majeurs absents depuis le découpage par décennie, à la demande de l'utilisateur : Robbie Williams, Take That, Savage Garden et Natalie Imbruglia (90s), Nelly Furtado et Lily Allen (2000s), Ed Sheeran (2010s), RAYE et Tate McRae (2020s). Aucun n'est cité par un classement du site. « Pop 2010s » est désormais à 29 artistes.
- **Sleep Token (2026-12-15)** : ajouté à « Metal progressif » par choix éditorial de l'utilisateur ; cité par aucun classement du site. Ses membres sont masqués et anonymes : composition laissée non vérifiée.
- **Hard rock & Heavy metal, une famille à part (2026-12-15)** : ce qui descend directement du hard rock des années 70 (hard rock, heavy metal, glam, power, shred, doom, stoner). Le thrash et tout ce qui en vient, le sludge, le death-doom et les hybrides (nu metal, metalcore, progressif…) restent dans Metal, qui garde son nom : « metal extrême » serait faux pour un tiers.
- **Hip-Hop, Rap, R&B, une seule famille (2026-12-15)** : aucune limite à tracer entre hip-hop et rap, ni par époque ou par pays. Ordre de ses sous-genres : hip-hop américain, rap francophone, rap des autres pays, puis R&B à partir du new jack swing. La neo-soul et tout ce qui précède restent dans Soul & Funk.
- **Découpages de la 3.5.0 (2026-12-16)** : 35 sous-genres fourre-tout, pour la plupart « pop & rock de <pays> », deviennent 95 scènes, par période et par style (Norvège : « Rock chanté en norvégien » et « Indie & alternatif norvégien ») ; certaines scènes passent les frontières (visa en Suède et en Norvège, kleinkunst aux Pays-Bas et en Flandre, rap d'Europe de l'Est). Des artistes mieux à leur place ailleurs ont été déplacés : Jaga Jazzist dans « Downtempo & nu jazz », Radka Toneff et Supersilent dans « Jazz européen & ECM », Zeki Müren dans les musiques savantes persane & ottomane, Shonen Knife dans « Punk japonais ». 12 artistes cités par aucun classement retirés, surtout des carrières solo de musiciens représentés par leur groupe ; Jean-Louis Aubert gardé à la demande de l'utilisateur.
- **5 artistes au moins par sous-genre (2026-12-19)** : 46 artistes ajoutés aux 21 sous-genres qui en avaient 3 ou 4, à la demande de l'utilisateur : des fondateurs absents jusque-là (Métal Urbain, Ilê Aiyê, Narciso Martínez, Louise Bennett), des femmes (Chabuca Granda, Luzmila Carpio, Toto Bissainthe, Chiwoniso, Keiko Fuji), d'autres pays (Danemark et Finlande pour le neofolk, Italie pour l'electro swing). Albums et années vérifiés sur MusicBrainz ; *Para la gente* (Little Joe y la Familia, 1972), qui y manque, a été vérifié sur le web.
- **Europe de l'Ouest & du Nord, Europe de l'Est & Balkans, Pop asiatique (2026-12-16)** : les musiques d'Europe, 61 sous-genres après les découpages, sont coupées en deux ; la Grèce va avec les Balkans, le klezmer avec l'Europe de l'Est. Pop asiatique réunit la pop, le rock et l'indie d'Asie de l'Est et du Sud-Est (K-pop, J-pop, mandopop, V-pop…), sortis de Pop ; les musiques traditionnelles et la chanson plus ancienne (enka, dangdut, luk thung) restent dans Moyen-Orient, Maghreb & Asie.
- **Petites scènes complétées (2026-12-16)** : 126 artistes ajoutés à 31 sous-genres, pour la plupart nés des découpages, pour les rapprocher de la dizaine (progg suédois de 3 à 10, folk japonais de 3 à 11, rock & pop d'ex-Yougoslavie de 5 à 12) ; choisis pour leur rôle dans la scène, pas d'après un classement. Identité, albums et années vérifiés sur MusicBrainz ; les titres d'autres écritures sont en caractères latins et souvent non rapprochés. The Matadors (Tchécoslovaquie) et Liberato, introuvables sur MusicBrainz, n'ont pas été ajoutés.
- **Rock allégé de sept sous-genres (2026-12-16)** : grunge et post-grunge, héritiers du hard rock des années 70 autant que du punk, rejoignent « Hard rock, Heavy metal & Grunge » (avant, « Hard rock & Heavy metal ») ; la new wave va dans Punk après le post-punk, le rock industriel dans Metal, le rock celtique dans Country & Folk, le piano rock et les auteures-compositrices des années 90 dans Pop, où étaient déjà les autres singer-songwriters. Jazz-rock, garage rock 60s, power pop, funk rock et zeuhl restent dans Rock. Couper Rock en deux (alternatif et indie à part) a été envisagé, sans suite.
- **Électronique et Hip-Hop, Rap, R&B allégés de six sous-genres (2026-12-16)** : wonky & glitch hop va dans Bass music, l'électro balkanique dans Europe de l'Est & Balkans, dark ambient et plunderphonics dans Classique moderne, Expérimental & BO, la hi-NRG dans Soul & Funk après le disco, l'eurobeat dans Pop. Le R&B et les raps nationaux restent avec le rap. Twee pop & C86 reste dans Pop, à la demande de l'utilisateur.
- **Plus de musique classique sur le site principal (2026-12-18)** : elle a son site, sous `/classical/`. Critère : une œuvre écrite par quelqu'un puis jouée ou enregistrée par d'autres va au classique ; une musique dont l'album est l'œuvre (bandes, drones, piano mécanique, disques de l'auteur) reste ici. La famille « Musique classique » et le sous-genre « Musique sacrée & polyphonie » sont retirés, « Classique moderne, Expérimental & BO » devient « Expérimental & BO » (`experimental-soundtracks`). John Cage, Arvo Pärt, John Adams, Simeon ten Holt, Caroline Shaw, Fazıl Say et Berta Rojas passent au classique. Le minimalisme reste, avec les artistes cités par les classements (Reich, Riley, Glass, La Monte Young…), présents sur les deux sites. Les moines de Silos vont dans « New age » ; Tommy Cash et Luis Alberto del Paraná y Los Paraguayos gardent une place à l'Estonie et au Paraguay, que seuls Arvo Pärt et Berta Rojas représentaient.
- **Noms de familles** : quand un nom réunit plusieurs styles, chacun prend une majuscule, dans chaque langue (« Country & Folk », « Hard rock, Heavy metal & Grunge ») ; « Drum & bass » est un seul style. Les noms de sous-genres ne gardent la majuscule qu'au premier mot.
- **Plusieurs pays (2026-12-29)** : toute la base vérifiée pour la 4.2.0. Candidats : Wikidata (nationalité, lieu de naissance, lieu de formation), MusicBrainz, les catégories « emigrants to… » et « of … descent » de Wikipédia en anglais, et une relecture de tous les noms. Preuves : notices d'autorité des bibliothèques nationales de France et d'Allemagne, sinon presse, label ou article Wikipédia ; sans preuve, pas de second pays. Restent à un seul pays, à ne pas reproposer sans raison nouvelle : Carlos Gardel, Mayhem, Main Source, My Bloody Valentine, Garbage, Rubén Blades, Nana Mouskouri, Exuma, Naftule Brandwein, Moses Sumney, Flora Purim, Joni Mitchell, Drake, Freddie Mercury, MC Solaar, Tony Allen, Helene Fischer, Zedd, Keith Urban, Róisín Murphy, Skepta, Tarkan, Étienne Daho, Nikolai Medtner, Paul Hindemith, et plus généralement la simple ascendance (Frank Sinatra, Adele) ou la naissance fortuite (Diam's, Alain Souchon). Buffy Sainte-Marie est américaine seulement : elle l'a confirmé en 2025.
- **Plusieurs pays, second passage (2026-12-31)** : environ 240 candidats de la vérification de la 4.2.0 avaient été écartés sans décision écrite (Rezz, par exemple). Tous relus pour la 4.2.1, ainsi que les descriptions de Wikidata : 38 artistes et 4 compositeurs corrigés. Restent à un seul pays : naissance fortuite (Aphex Twin, Joe Strummer, Femi Kuti, J. Cole, Robert Miles, Sebastian Bach, Phil Lynott, Ángela Aguilar, Rita Marley) ; enfance à l'étranger sans parent qui en vienne (Ayra Starr, Fatoumata Diawara, Phum Viphurit, Young MC) ; résidence, exil ou naturalisation tardive (Tina Turner, Tiësto, Tarja, Googoosh, Khánh Ly, Yasmine Hamdan, Marty Friedman, Andrés Calamaro) ; naissances avant la partition de l'Inde (Mehdi Hassan, S. D. Burman, O. P. Nayyar) ; Portoricains dont la carrière n'est pas à New York (Bad Bunny, Ismael Rivera) ; un seul membre étranger (Aqua, Savages, Franz Ferdinand). Preuves insuffisantes : Peter Kater, Linda, Kid606.
- **DJ du Top 100 de DJ Mag (2027-01-01)** : 60 artistes ajoutés à Électronique, à la demande de l'utilisateur, dont 58 d'après les 30 classements annuels de 1997 à 2026. C'est un vote de lecteurs : il sert seulement à repérer les absents, sans badge ni place dans le classement agrégé. Listes lues sur des sites qui les reproduisent (EverybodyWiki pour 1997-2017, sites de musique ensuite), le `robots.txt` de djmag.com refusant les robots. Ordre des DJ : 100 points pour une première place, jusqu'à 1 pour une centième, additionnés sur toutes les années. Examinés : les cent premiers de ce total, puis ceux qui, au-delà, apportent ce qui manque à un sous-genre (Anyma, Jamie Jones, Kygo, Cosmic Gate, Brennan Heart, Coone, Astrix, Armand Van Helden). Albums vérifiés sur MusicBrainz ; pour les DJ qui publient surtout des mixes, leurs albums mixés les plus connus. « EDM & electro house » aurait atteint 36 artistes : « Big room house » en est séparé, puis « Tropical house » (Kygo et Lost Frequencies, rejoints par Robin Schulz, présent dans les classements, et par Felix Jaehn et Klingande, qui n'y sont pas, pour leur rôle dans la naissance du genre). Deborah De Luca : choix éditorial de l'utilisateur, avec *Hard Pop, Vol. 2*. Laissés de côté, à ne pas reproposer sans raison nouvelle : déjà représentés par leur groupe ou leur autre nom (Richie Hawtin : Plastikman ; Steve Angello, Axwell et Sebastian Ingrosso : Swedish House Mafia ; Nick Warren : Way Out West ; Andy C : Origin Unknown et Ram Trilogy ; Darren Emerson : Underworld) ; aucun album ni EP sur MusicBrainz (VINAI) ; uniquement des mixes, dans des sous-genres qui ont déjà des DJ au même profil (James Zabiela, Danny Howells, Steve Lawler, Dave Seaman, Seb Fontaine, Eddie Halliwell) ; manque de place ou apport moindre (Pete Tong, Laidback Luke, Christopher Lawrence, Andy Moor, Ummet Ozcan, Danny Avila, Kura, Tujamo, Tall Paul, Lisa Lashes, Danny Rampling, Derrick Carter).
- **Trois familles électroniques (2027-01-01)** : Électronique, à 43 sous-genres sur 49, est coupée en deux, à la demande de l'utilisateur : « House, Techno & Dance » (`house-techno-dance` : ce qui est fait pour la piste de danse, de l'italo disco au big room, plus l'Eurodance prise à Pop) et « Électronique » (ce qui s'écoute : ambient, IDM, trip-hop, synthwave… et l'EBM). Pour rester à 22 familles, Drum & bass et Bass music, de dix sous-genres chacune et d'une même lignée (rave et sound systems britanniques), deviennent « Drum & bass, Bass music », à l'adresse de la première (`drum-bass`). Mêmes sous-genres, mêmes artistes. Préparé d'après la classification de RateYourMusic, consultée à la main par l'utilisateur.
- **Sous-genres électroniques divisés (2027-01-01)** : neuf sous-genres qui réunissaient plusieurs scènes en deviennent dix-neuf, avec 84 artistes ajoutés pour amener les petites moitiés vers la dizaine. Nouveaux identifiants, sans redirection : `progressive-house` et `tech-house`, `microhouse` et `minimal-techno`, `goa-trance` et `psytrance`, `electro-house` et `edm`, `kwaito`, `gqom` et `afro-house` ; `industrial-techno` sort de la techno européenne, `romanian-popcorn` quitte l'Eurodance pour Europe de l'Est & Balkans, `kuduro-batida` quitte Bass music globale pour Afrique, `digital-cumbia` sort de Cumbia & chicha. Identité, albums et années vérifiés sur MusicBrainz, pays comparé à Wikidata quand il y figure. Laissés de côté, à ne pas reproposer sans raison nouvelle : aucun album ni EP à eux là-bas, ou sans date (Arthur Mafokate, Trompies, DJ Tira, Que DJ, Zakes Bantwini, Elena Gheorghe, Os Lambas) ; discographie mêlée à celle d'un homonyme (Da Capo) ; mêmes musiciens qu'un artiste retenu (Etnica : Pleiadians ; British Murder Boys : Surgeon et Regis). Gardé pour la scène « house & techno mélodiques » : Stephan Bodzin.
- **18 nouveaux sous-genres électroniques (2027-01-01)** : des scènes présentes dans la classification de RateYourMusic et absentes du site, 186 artistes ajoutés, 8 à 16 par sous-genre (5 pour `singeli`, 7 pour `tecnobrega`, dont les artistes publient peu d'albums datés). Les artistes déjà présents sont cités (`@`) plutôt que répétés ; The Orb et The KLF passent dans `ambient-house-techno`, Perturbator et Carpenter Brut dans `darksynth`, Anyma dans `melodic-house-techno`. LFO, The Sabres of Paradise et The Grid rejoignent `90s-uk-electronica-rave`. Filiation : la trance des origines précède la trance et la goa trance, la ghetto house précède le footwork. Identité, albums et années vérifiés sur MusicBrainz, pays comparé à Wikidata quand il y figure. Jaloo est `nb` (entretien à ELLE Brasil : s'identifie au genre fluide). Laissés de côté, à ne pas reproposer sans raison nouvelle : aucun album ni EP à eux sur MusicBrainz (Age of Love, Radium, MCZO, Rod Lee, DJ Longo) ; mêmes musiciens qu'un artiste retenu (Spicelab et Oliver Lieb : L.S.G. ; IG Culture : New Sector Movements ; Agent K : Kaidi Tatham ; H.U.V.A. Network : Solar Fields et Aes Dana ; Digital Orgasm : Praga Khan ; Dive : Sonar ; Keila : Gang do Eletro) ; pays ou identité non confirmés (Mat Weasel Busters, UZ, DJ Slugo, DJ Nasty, Ixindamix) ; peu d'apport une fois la dizaine d'artistes atteinte (Innellea, Nora En Pure, Mind Against, Le Bask, L.A. Style, Frank De Wulf, Antigen Shift, Asche, Scandroid, Kalax, Left Spine Down, DJ Class, Mighty Mark).
- **Petits sous-genres électroniques étoffés (2027-01-01)** : les 19 qui avaient 5 à 7 artistes en ont maintenant 10 à 12, avec 85 ajouts ; ceux qui en avaient déjà 8 ou 9 restent tels quels. Mêmes vérifications que ci-dessus. Un seul pays gardé pour Amon Tobin (Brésil ; carrière au Royaume-Uni), DJ Python (États-Unis ; famille d'Équateur) et Dubmood (Suède ; vit en France) ; Jai Wolf en a deux (États-Unis, Bangladesh, où il est né). Laissés de côté, à ne pas reproposer sans raison nouvelle : même musicien qu'un artiste retenu (Luke Vibert et Wagon Christ : Plug ; The Mover et Mescalinum United : Marc Acardipane ; edIT : The Glitch Mob ; Humanoid : The Future Sound of London) ; composition à confirmer par une déclaration publique (Internet Club, Sewerslvt) ; imagerie militariste (Nachtmahr, Feindflug) ; peu d'apport une fois la dizaine atteinte (Jonas Blue, Sigala, Nora En Pure, Goto80, 8 Bit Weapon, Slushii, Seven Lions, Legowelt, DJ Boring, Brothertiger, Samiyam, Lunice, Aeroplane, Bjørn Torske, Company B, Will to Power, Evil Activities, DJ Mad Dog, Mkwaju Ensemble, Aesthetic Perfection, God Module, Infinity Frequencies, Pictureplane, Sickboy, Goreshit, Ill Blu, Adonis, Crim3s, Geeneus).
- **15 nouveaux sous-genres de metal (2027-01-02)** : préparés à partir de la classification de RateYourMusic, lue à la main par l'utilisateur : sur ses 76 genres de metal, 43 étaient déjà couverts, seuls ou dans un sous-genre combiné. Créés à partir de scènes absentes : `technical-thrash-metal`, `goregrind` (avec gorenoise et pornogrind), `hellenic-black-metal`, `funk-metal`, `celtic-metal`, `mittelalter-metal`, `christian-metal` (avec l'unblack), `us-power-metal`, `epic-doom-metal`, `stenchcore` (dans Punk, après le crust). Divisés, avec de nouveaux identifiants et sans redirection : `symphonic-gothic-metal` en `symphonic-metal` et `gothic-metal`, `progressive-metal-djent` en `progressive-metal` et `djent` (avec le thall), `technical-brutal-death-metal` en `technical-death-metal`, `brutal-death-metal-slam` et `dissonant-death-metal` ; `melodic-metalcore` quitte `metalcore`. 9 à 15 artistes dans chacun, 150 ajoutés ; Suicidal Tendencies et Therion, absents jusque-là, rejoignent le crossover thrash et le metal symphonique. Babymetal et Cradle of Filth sont maintenant définis dans le metal japonais et le black metal symphonique. Genres non créés, à ne pas reproposer sans raison nouvelle : déjà représentés ailleurs (son de Göteborg, sludge atmosphérique, doom traditionnel, deathgrind, doomgaze) ; trop étroits ou trop flous (black 'n' roll, death 'n' roll, black noise, mincecore, noisegrind, cybergrind, downtempo deathcore, thall seul, cyber metal). Laissés ouverts : southern metal et trance metal. Identité, albums et années vérifiés sur MusicBrainz, pays comparé à Wikidata quand il en a un. Années maintenues contre MusicBrainz dans `data/year-checks.json`. Skyharbor a deux pays (l'Inde, où il s'est formé, et les États-Unis), Macabre Omen aussi (la Grèce, formé à Rhodes ; le Royaume-Uni, où il s'est installé). Atlantean Kodex et Incubus sont `fx` : une femme y est entrée comme membre permanente (2019, 2023). Écartés, à ne pas reproposer sans raison nouvelle : dArtagnan (folk rock plutôt que metal), Bootsauce (peu à apporter de plus).
- **Black metal divisé en quatre, grands noms du metal (2027-01-02)** : `black-metal`, à son plafond de 29 artistes, devient `first-wave-black-metal`, `norwegian-black-metal`, `orthodox-dissonant-black-metal` et `us-black-metal`, à la demande de l'utilisateur, sans redirection ; 18 artistes ajoutés. Darkspace, Sigh et Rotting Christ ne gardent que leur autre sous-genre, où ils sont maintenant définis ; Opera IX passe dans le black metal païen, Gallhammer dans le metal japonais, Cadaveria dans le metal gothique. Metal aurait atteint 50 sous-genres : `dungeon-synth`, musique de claviers seuls, passe dans Électronique, et Metal reste à 49, son plafond : le prochain sous-genre de metal demandera d'en sortir un. 38 grands noms absents jusque-là ajoutés, la plupart dans le metal, où une vérification des noms majeurs a montré les manques ; Nile, Portal et Cerebral Bore quittent le death metal, où il fallait de la place, pour leur sous-genre plus précis. Le choix se fait sur l'importance dans la scène, pas sur la conduite des musiciens (Taake et Judas Iscariot sont ajoutés à ce titre, comme Burzum l'était) : choix de l'utilisateur. Hellhammer n'est pas ajouté (mêmes musiciens que Celtic Frost). Examinés et écartés faute de place ou de poids : Massacre, Unleashed, Benediction, Malevolent Creation, Onslaught, Vio-lence, Drowning Pool, Hoobastank, Adema, Ill Niño, Seether, Chevelle, Breaking Benjamin, I Prevail, Wage War. Mêmes vérifications que ci-dessus.
- **21 nouveaux sous-genres autour de la pop (2027-01-02)** : même méthode que pour le metal, à partir des genres de pop de RateYourMusic, relevés à la main par l'utilisateur. Créés, chacun dans la famille de sa région plutôt que tous dans Pop : `boy-bands`, `europop`, `alt-pop`, `classical-crossover`, `brill-building` ; `idol-kayo`, `yakousei-vocaloid`, `trot`, `opm`, `cambodian-pop` ; `turbo-folk`, `chalga-manele`, `disco-polo`, `soviet-estrada` ; `balada-romantica`, `jovem-guarda`, `rumba-catalana-flamenco-pop` (à côté du flamenco, en Amérique latine) ; `stomp-holler`, `bro-country` ; `alte`, `township-bubblegum`. Troye Sivan, Sky Ferreira et Marina passent de la pop 2010s, pleine, à l'alt-pop ; `brazilian-rock` ne nomme plus la Jovem Guarda, qui a son sous-genre, mais garde Roberto et Erasmo Carlos. Hachi n'est pas ajouté : c'est le premier nom de Kenshi Yonezu. Hatsune Miku est une voix, pas un artiste : ce sont ses producteurs qui figurent. Les titres en japonais, en coréen ou en cyrillique sont transcrits comme les autres, et la fiche MusicBrainz est alors fixée à la main (`"mbid"` dans `overrides.json`). Les artistes soviétiques prennent le pays d'aujourd'hui que leur donne Wikidata. Non créés : déjà représentés (twee pop, C86, synthpop, sophisti-pop, hyperpop, city pop, Shibuya-kei, popcorn roumain, dangdut, pop persane et turque, sertanejo, schlager, yé-yé, chanson russe…), trop étroits ou sans cinq artistes avec un vrai album (pop hmong, rigsar, pop Batak, pop Minang, Lokal musik, rabiz, talempong goyang…), ou trop flous (electro hop, pop progressive, pop soul). Mêmes vérifications que pour le metal.
- **13 nouveaux sous-genres de punk (2027-01-02)** : même méthode que pour le metal et la pop, à partir des genres de punk de RateYourMusic, relevés à la main par l'utilisateur. Créés : `mod-revival`, `punk-blues`, `deutschpunk`, `skacore`, `beatdown-hardcore`, `emo-pop`, `celtic-punk`, `gypsy-punk`, `deathrock`, `sass`, `swancore`, `electronicore`, `egg-punk`. Trois sous-genres doubles sont ainsi divisés et perdent la seconde moitié de leur nom et de leur adresse : `pop-punk-emo-pop` devient `pop-punk`, `folk-punk-celtic-punk` devient `folk-punk`, `horror-punk-deathrock` devient `horror-punk` ; chacun est complété par les grands noms qui lui manquaient (Sum 41, The Queers, Frank Turner, AFI…). Les Pogues ne sont plus dans le folk punk, seulement dans le punk celtique. La famille Punk est alors presque pleine (48 sous-genres sur 49). Non créés : déjà représentés (emocore, screamo, grindcore et ses variantes, qui sont dans Metal, digital hardcore, art punk, oi!, d-beat…), ou trop étroits (bedroom screamo, rustic stomp, gorenoise, burning spirits…). Mêmes vérifications que pour le metal.
- **11 nouveaux sous-genres autour du rock (2027-01-02)** : même méthode, à partir des genres de rock de RateYourMusic, relevés à la main par l'utilisateur. Rock n'avait plus que 4 places sous la limite de 49 : `aor`, `neo-prog`, `avant-prog-rio` et `post-britpop` les prennent, et la famille est pleine. L'utilisateur a choisi de ne pas la diviser, ni de déplacer le rock progressif italien et le zeuhl. Les autres vont dans la famille voisine : `british-rhythm-and-blues` (Blues), `heavy-psych-occult-rock` (Hard rock), `rock-andaluz` (Europe de l'Ouest), `reggae-rock` (Reggae), `christian-rock-ccm` (Pop), `eleki-group-sounds` et `malay-rock` (Pop asiatique). Univers Zéro et Art Zoyd sont à la fois dans le zeuhl et dans l'avant-prog. Le Dunedin sound et le Paisley Underground n'ont pas de sous-genre : leurs groupes sont ajoutés à `jangle-pop-indie-pop`, `lo-fi-indie-rock`, `neo-psychedelia` et `80s-alternative-rock`. Non créés : déjà représentés (C86, slowcore, garage rock revival, post-punk revival, baggy…), trop étroits (dolewave, shitgaze, cuddlecore, math pop…), ou trop flous (acoustic rock, geek rock, pop rock). Mêmes vérifications que pour le metal.
- **Sous-genres les plus remplis ramenés à 25 artistes (2027-01-02)** : 23 sous-genres comptaient de 26 à 29 artistes. L'utilisateur n'a retenu que deux nouveaux sous-genres : `country-rock` (Gram Parsons, The Flying Burrito Brothers et Emmylou Harris quittent l'alt-country ; 8 artistes ajoutés) et `2000s-2020s-art-pop` (14 artistes apparus après 2000 quittent `art-pop`). Partout ailleurs, seuls des artistes secondaires bougent : vers un sous-genre voisin (Kate Wolf vers le folk revival américain, Larry Carlton vers le smooth jazz, Cleo Sol et Sault vers la neo soul…), ou en perdant une seconde mention (Damso, Shay et Hamza ne restent que dans le rap belge). Les artistes majeurs ne bougent pas, même présents dans plusieurs sous-genres. Trois entrées secondaires de K-pop quittent le site : Jessica, Yuri et SuperM. L'utilisateur a ensuite fait de 25 la limite (`SUB_LIMIT`), au lieu de 29 : `check.py` échoue à partir de 26 artistes.
- **Cinq sous-genres déplacés vers le hard rock (2027-01-02)** : à la demande de l'utilisateur, pour équilibrer les familles (Rock et Metal étaient pleins, Hard rock avait 15 sous-genres). `southern-rock` et `aor` quittent Rock ; `alternative-metal`, `funk-metal` et `nu-metal-rap-metal` quittent Metal ensemble, car chacun découle du précédent : ce sont les héritiers directs du grunge et du hard rock des années 90. Cela change le choix du 2026-12-15, qui gardait ces hybrides dans Metal. Rock descend à 47, Metal à 46, Hard rock monte à 20. Non déplacés : glam rock, stadium rock et acid rock (trop peu de groupes de hard rock), metal et rock industriels (à garder ensemble), metal symphonique (à moitié issu du metal extrême), proto-punk.
- **Chanson & Pop francophone étoffée (2027-01-02)** : à la demande de l'utilisateur, cette famille n'avait que 9 sous-genres et il y manquait des noms majeurs. Créés : `60s-70s-french-variete`, `70s-french-folk-protest`, `jeunes-gens-modernes`, `neo-realist-chanson`, `french-indie`, `new-quebec-scene`. `french-regional-music` quitte l'Europe de l'Ouest & du Nord ; elle reste une musique traditionnelle dans la généalogie, où la famille a donc une seconde case. Le rap francophone reste dans Hip-Hop, comme l'allemand, l'italien ou le japonais ; la French touch, la coldwave et les scènes belges ne bougent pas non plus : elles sont françaises ou belges par l'origine, pas par la langue ; le zeuhl reste dans Rock (choix de l'utilisateur). Non créé : l'opéra-rock francophone (des œuvres plus que des artistes).
- **45 sous-genres au plus par famille (2027-01-02)** : règle de l'utilisateur ; Punk (48), Rock (47), Metal et Hip-Hop (46) la dépassaient. Déplacés : `2-tone-ska-revival` vers Reggae & Caraïbes, `coldwave-darkwave` vers Électronique, `funk-rock` et `industrial-rock` vers Hard rock, `jazz-rock` vers Jazz. Fusionnés, sans redirection : `skacore` dans `ska-punk`, `crunk-snap` dans `bounce-dirty-south`. Ces quatre familles sont exactement à la limite : y créer un sous-genre oblige à en déplacer ou à en fusionner un autre. Le R&B reste avec le rap, le prog italien et le zeuhl restent dans Rock (choix de l'utilisateur).
- **Blues étoffé (2027-01-02)** : c'était la famille qui comptait le moins d'artistes (115) ; préparé à partir des genres de blues de RateYourMusic, relevés à la main par l'utilisateur, sans viser l'exhaustivité : une dizaine d'artistes par sous-genre, les majeurs d'abord. Créés : `texas-country-blues`, `memphis-blues-jug-bands`, `acoustic-chicago-blues`, `electric-texas-blues`, `contemporary-blues` (sorti de `soul-blues`). Non créés, faute de cinq artistes avec un album : l'école de Bentonia (Skip James et Jimmy « Duck » Holmes sont dans `delta-blues`) et le fife and drum (Otha Turner est dans `hill-country-blues`). Les artistes d'avant le 33 tours ont une compilation, datée par MusicBrainz.
- **Longues listes nationales (2026-12-14)** : le site vise une dizaine d'artistes par sous-genre, pas l'exhaustivité. Pour Rolling Stone Indonesia (150 albums), seuls les artistes classés 20e ou mieux, ou cités pour au moins 2 albums, doivent avoir une fiche (`keep_top`, `keep_albums`) : 85 artistes de « Pop & rock indonésiens » retirés, 25 gardés. Les autres entrées ne comptent que pour un artiste du pays (`country`) qui a déjà sa fiche : un homonyme ne reçoit pas leurs albums (`major_entries()` dans `build.py`).
- **Pop par décennie (2026-12-14)** : « Pop 2000-2025 » (68 artistes) découpée en Pop 90s, 2000s, 2010s et 2020s. Un artiste n'y a qu'une décennie, celle de l'album mis en avant ; seuls les artistes pop majeurs en ont plusieurs, avec un autre album à chaque fois (`@Artiste : Album`). « Pop 90s » reprend des artistes déjà présents dans d'autres sous-genres. 13 carrières solo mineures de membres de groupes retirées.
- **Singer-songwriters par période (2026-12-14)** : « Singer-songwriters pop & rock (80s-2020s) » (45 artistes) découpé en 80s, 90s et 2000-2025, un seul sous-genre par artiste, selon l'album mis en avant. John Prine, Joan Armatrading et Marianne Faithfull passent dans « Singer-songwriters 70s » ; Jeff Buckley et Elliott Smith quittent « Auteures-compositrices rock (90s) », réservé aux femmes, pour les 90s ; David Knopfler, SuperHeavy, Rob Thomas et Mary Lambert retirés.
- **Indie rock contemporain (2026-12-14)** : « Indie rock contemporain » (43 artistes) découpé en « Singer-songwriters indé 2010-2025 » (23) et « Groupes indie rock 2010-2025 » (16). Gerard Way, Miles Kane, Mal Devisa et Aye Nako, cités par aucun classement, retirés.
- **Rock latino (2026-12-14)** : réduit de 41 à 23 artistes. Gardés : les 13 classés 25e ou mieux par Rolling Stone (The 50 Best Latin-American Rock Albums, 2023), liste consacrée au genre, plus Manu Chao, Mano Negra, Luis Alberto Spinetta, Maná, Héroes del Silencio, Extremoduro, El Tri, Mon Laferte, Zoé et The Warning par choix éditorial. De cette liste, seuls les artistes classés 25e ou mieux, ou cités pour au moins 2 albums, doivent désormais avoir une fiche (`keep_top`, `keep_albums`) ; les autres gardent leur badge s'ils en ont déjà une.
- **Rock & pop polonais (2026-12-14)** : réduit de 43 à 22 artistes. Gardés : 17 des 22 cités par Porcys (Najlepsze polskie płyty XX wieku, 100 albums classés par sa rédaction, 2014), plus Breakout et Budka Suflera (Magazyn Perkusista, 100 polskich płyt), Armia et Lao Che (1er et 2e de la liste de Teraz Rock, 2021) et Brodka, pour les années d'après 2000. Cinq artistes cités par Porcys ont été retirés par choix éditorial : Obywatel G.C. (son leader est représenté par Republika), Księżyc, Justyna Steczkowska, Varius Manx et T.Love. Les listes servent seulement à cette sélection, pas au classement agrégé.
- **Pop & rock danois (2026-12-14)** : réduit de 43 à 21 artistes. Gardés : les 9 du Kulturkanon (musique populaire, ministère danois de la Culture, 2006) et les 8 présents dans les 25 premières places de Soundvenue (Århundredets 50 mest banebrydende danske album, 2025), plus Burnin Red Ivanhoe, Sort Sol, Kashmir et Lukas Graham par choix éditorial. Oh Land et Lowly gardent leur page grâce à leur autre sous-genre. Les listes servent seulement à cette sélection, pas au classement agrégé.
- **Hard rock et rock progressif (2026-12-14)** : « Hard rock » (55 artistes) découpé en 70s, 80s-90s et 2000-2025, « Rock progressif » (53) en classique, européen (hors Royaume-Uni) et moderne, selon l'album mis en avant. 26 carrières solo et 6 supergroupes retirés : leurs musiciens restent représentés par leurs groupes. Page & Plant remplace Jimmy Page ; Uriah Heep, Whitesnake, Gentle Giant, Marillion et Porcupine Tree ajoutés. Joe Satriani et Steve Vai restent dans « Shred & metal néo-classique » seulement.
- **Rock argentin (2026-12-14)** : réduit de 67 à 21 artistes. Gardés : ceux du classement de Rolling Stone Argentina (Los 100 mejores discos del rock nacional, 2013) classés 20e ou mieux, ou cités pour au moins 2 albums (20 artistes), plus El Mató a un Policía Motorizado, cité par les 50 albums de rock latino de Rolling Stone. La liste sert seulement à cette sélection, pas au classement agrégé.
- **Rock & pop hongrois (2026-12-14)** : réduit aux 20 artistes de ce sous-genre présents dans le Top 30 de HVG (Minden idők legjobb magyar lemezei, 2014, établi avec 20 critiques) ; 48 retirés, venus surtout de la liste non classée de Telex. Le Top 30 sert seulement à cette sélection : trop court (moins de 50 albums), il n'entre pas dans le classement agrégé.
- **Carrières solo (2026-12-12)** : membres des groupes de la base qui ont publié sous leur nom au moins un album studio présent dans 5 langues de Wikipédia ou plus (Wikidata : P463 / P527, puis P175), recherche complétée avec les membres connus de MusicBrainz (P434). Un meneur que son groupe représente déjà (Jimi Hendrix, Santana, John Mayall…) n'a pas de seconde fiche.
- **Supergroupes (2026-12-11)** : groupes formés de membres déjà connus ailleurs, d'après la liste de l'article « Supergroupe » de Wikipédia (fr) ; seulement ceux qui ont publié au moins un album studio, pas ceux réunis le temps d'un concert, d'une tournée ou d'une œuvre caritative. Chacun est relié par « > » aux groupes et artistes de ses membres présents dans la base (Chickenfoot : Van Halen, Joe Satriani, Red Hot Chili Peppers) ; les supergroupes déjà présents ont reçu les mêmes liens. Composition d'après les membres permanents.

## Fichiers complémentaires

| Fichier | Contenu |
|---|---|
| `data/i18n/en.json` | Traduction anglaise des familles, sous-genres (nom et description), pays et noms de classements, par identifiant. Un sous-genre sans traduction s'affiche en français et est signalé dans `build-warnings.txt` |
| `data/lineage.txt` | Généalogie des familles et sous-genres (`/graph/`, depuis la 4.1) : une ligne chacun, `enfant < parent, parent` (identifiants), 1 à 3 parents, le principal d'abord ; rien après `<` : point de départ ; `*` devant l'identifiant : musique traditionnelle. Une famille qui en contient a aussi une ligne `famille:trad` : deux cases dans le graphe, une seule famille partout ailleurs. `classical`, parmi les parents : la musique classique, une case qui n'est pas un lien (ses genres sont sur l'autre site). Choix éditorial, comparé aux « stylistic origins » de Wikipédia en anglais (2026-12-23) là où un article existe. Un identifiant inconnu ou une boucle arrête la construction, une ligne manquante est signalée dans `build-warnings.txt` |
| `data/chart-years.json` | Années des albums classés que les sources ne donnent pas (clé `Artiste\|Titre`) |
| `data/year-checks.json` | Écarts d'année seed / MusicBrainz déjà examinés (clé `Artiste\|Titre` : `seed`, `mb`, `note`) : plus signalés dans `build-warnings.txt` tant que ces deux années ne changent pas |
| `data/cache/wikidata.json` | Articles Wikipédia par identifiant MusicBrainz, dans chaque langue du site (`enrich.py wiki`, Wikidata, CC0) : `{mbid: [{"q": élément, "wiki": {langue: titre}, "cc", "year", "sex" (P21), "human"}]}`. Plusieurs éléments (erreur de Wikidata) : `build.py` garde celui dont l'année est celle de l'artiste à deux ans près. Lien de la fiche : article dans la langue choisie, sinon en anglais, sinon dans une autre langue du site. Un artiste sans article dans aucune langue du site garde ceux de toutes les autres langues (`other_articles()`, cache `data/cache/raw/wikidata_other.json`) ; `wiki_fallback()` choisit : langue du pays (`COUNTRY_LANGS`) si elle s'écrit en alphabet latin, sinon une grande langue en alphabet latin (`LATIN_WIKIS`), sinon celle du pays (coréen, russe…), sinon une autre ; la langue est signalée après le titre |
| `data/cache/life.json` | Année de décès ou de séparation par identifiant MusicBrainz (`enrich.py life`) : `{mbid: année}`, `null` = pas de fin connue (en activité, ou inconnue de MusicBrainz : la fiche n'affirme rien). `build.py` (`life_end()`) ignore une fin avant le début et signale un groupe dont un album est sorti plus d'un an après sa fin. MusicBrainz donne une seule période : les pauses et reformations d'un groupe ne se voient pas |
| `data/cache/members.json` | Membres, présents et passés, des groupes identifiés (`enrich.py members`, relation « member of band » de MusicBrainz, sans les invités) : `{identifiant du groupe: [{"mbid", "name", "spans": [[arrivée, départ]]}]}` ; départ `null` : toujours membre. Cache : `data/cache/raw/mb_members.json` |
| `data/cache/family.json` | Liens de parenté entre artistes de la base (`enrich.py family`, Wikidata) : `[[artiste, artiste, lien]]`, `parent` (le premier est le parent du second), `sibling`, `relative` (cousin, oncle, parent par alliance) ou `spouse` (mariage) |
| `data/cache/wikidata-names.json` | Même chose, par identifiant d'artiste, pour les artistes qu'aucun élément ne relie par leur MBID (Mk.gee…) : élément trouvé par le titre exact d'un article en anglais, français ou espagnol (nom seul ou suivi d'un suffixe d'homonymie musical : « (musician) », « (groupe) »…), seulement une personne exerçant un métier de la musique ou un groupe, gardé s'il est le seul candidat, que son pays ou son année confirme la fiche (pays des seeds, naissance au moins 12 ans avant le premier album ou création avant lui), que sa nature concorde et qu'aucun de ses articles ne porte un suffixe étranger à la musique (`name_match()` dans `enrich.py` ; cache des recherches : `data/cache/raw/wikidata_titles.json`). À défaut, recherche par nom d'élément (libellé ou autre nom, aussi dans les langues du pays), avec les mêmes contrôles. Contient aussi les éléments imposés par `q` dans `overrides.json` |
| `data/overrides.json` (facultatif) | Corrections par artiste, par ordre alphabétique d'identifiant : `{"identifiant-artiste": {"countries": ["FR"], "comp": "f", "mbid": "…", "wiki": {"fr": "…"}, "q": "Q…", "not_members": ["…"], "members": ["…"], "album_mbid": {"titre": "…"}, "albums_kept": ["titre"], "end": 1970, "family": ["…"], "not_family": ["…"], "note": "…"}}`. `family` et `not_family` ajoutent un lien de parenté, ou retirent un lien de parenté ou de mariage (identifiants d'artistes ; un seul des deux suffit). `members` (groupe) : membres qui ont une fiche mais que MusicBrainz connaît sous un autre nom (MF DOOM est « Zev Love X » dans KMD) ou ne cite pas (Damon Albarn dans Gorillaz). `end` impose l'année de décès ou de séparation (`null` : aucune), ou confirme celle de MusicBrainz quand elle est signalée. `album_mbid` impose l'identifiant MusicBrainz d'un album, par titre, quand un autre disque de l'artiste porte le même (les deux *Plastic Ono Band* du 11 décembre 1970) ; lu par `enrich.py export`. `albums_kept` : albums des seeds toujours affichés sur la fiche, avec les albums classés (Céline Dion : *D'eux*). `not_members` (groupe) : fiches que MusicBrainz compte comme membres et qui ne le sont pas pour nous (tournée, sans album enregistré avec le groupe). `q` impose l'élément Wikidata, ou la liste de ceux des deux moitiés d'un duo sans article commun (« Miss Kittin & The Hacker » : les deux liens sont affichés) (pays différent, nom romanisé, meneur d'un groupe sans article…), lu par `enrich.py wiki` ; `wiki` impose les articles Wikipédia, dans n'importe quelle langue (`null` : aucun). `country` et `comp` (composition) priment sur les seeds ; `mbid` impose l'identifiant MusicBrainz (`null` : ne pas identifier), lu par `enrich.py` (relancer `enrich.py mb export` : `mb` va chercher un identifiant absent des résultats de recherche) ; `note` : la raison |
| `data/chart-lists.json` | Classements utilisés, dans l'ordre d'affichage : `id`, `name` (nom complet, l'éditeur avant la virgule), `short` (libellé), `url` (page « À propos »), `size` (taille attendue par `charts.py`), `weight` (0,5 pour une liste de genre ou nationale ; 1 par défaut), `country`, `keep_top` et `keep_albums` (longue liste nationale : voir « Longues listes nationales »), `sales` (liste de ventes), `note` |
| `data/chart-fixes.json` | Corrections des crédits des classements : `album_titles` (titre mal écrit par un classement -> titre exact), `artist_aliases` (noms d'artistes des classements différents de ceux de la base), `album_artist`, `not_an_artist` (crédits de compilation), `notes` |
| `album_artist` (`data/chart-fixes.json`) | Album crédité à un autre nom que son artiste, par album (compilation de producteur, album d'un groupe crédité à son leader) ; seules les listes NME voient en plus leurs colonnes artiste et album inversées quand l'artiste est inconnu |

## Règles d'affichage

- **Albums d'une fiche artiste**, selon la taille de la discographie (albums studio comptés sur MusicBrainz, étape
  `mbdisc`) : 1 album pour 3 albums studio ou moins, 2 de 4 à 6, 3 au-delà ou si la discographie est inconnue.
  Un artiste qui a au moins 2 albums classés les affiche (jusqu'à 5, `MAX_ALBUMS`) ; avec 3 albums classés ou plus, il
  ne garde que ceux-là, plus ceux que nomme `albums_kept` dans `data/overrides.json`. Les albums classés passent en premier.
  Les albums du classement agrégé sont toujours affichés, même au-delà de 5 (jusqu'à 9 pour Bob Dylan depuis le classement à 1 000 albums) : chaque
  ligne du classement mène à une fiche qui cite l'album, et la page construit le classement à partir de ces albums.
- **Artistes proches** : d'abord le groupe de l'artiste (ou, pour un groupe, ses membres qui ont une fiche), puis les autres
  membres de ce groupe (`band_links()`, d'après `data/cache/members.json` ; tous gardés, et au moins 3 autres proches après eux), puis ses parents (`family_links()`, d'après
  `data/cache/family.json` : parents, enfants, frères et sœurs, cousins…), ses conjoints (mariage, même rompu ; pas les compagnons), puis liens éditoriaux (`> proches`),
  puis même scène, par nombre de sous-genres communs ;
  à égalité, par éloignement (`distance()`) : écart entre les années médianes de leurs albums, plus 10 ans sans pays
  en commun, par pas de 5 ans ; puis l'ordre des seeds (les plus connus). 10 par artiste, et au moins 3 de chacun de ses
  sous-genres (`pick_related()`), quitte à dépasser 10.
- **Ordre des artistes** d'un sous-genre : ordre de ses lignes dans les seeds, les incontournables du genre d'abord. Un
  artiste ajouté après coup se range à sa place, pas en fin de bloc : jamais dans le premier tiers, puis selon sa
  notoriété (nombre de pages Wikimedia de son élément Wikidata). Ailleurs (famille, recherche, carte,
  artistes proches à égalité) : ordre de définition dans les seeds, famille par famille.

## Classement agrégé

Chaque position vaut des points (1er = 1 point) ; l'album le mieux placé a la moyenne la plus basse. Une place dans
le top 3 d'un classement compte trois fois dans la moyenne, une place de 4e à 10e deux fois. Les classements
consacrés à un genre ou à un pays (Rolling Stone Metal, Jazzwise, Rolling Stone Italia…) pèsent moitié moins (`weight` dans `data/chart-lists.json`) : une
position y vaut le double de points, et la présence n'y compte que pour 0,5. Les albums d'un poids total d'au moins 2
(par exemple deux classements généralistes) forment la tête du classement : à moyenne égale, le plus grand poids passe
devant, puis les meilleures positions ; égalité parfaite = ex æquo. Les albums de poids moindre suivent, par poids
décroissant puis par moyenne. Le classement s'arrête à 1 000 albums (`AGG_MAX`), ou à la dernière centaine complète
s'il y en a moins ; la page le présente par centaines. La liste des meilleures ventes compte comme un classement
généraliste. Les filtres s'appliquent au classement.

Chaque album du classement appartient à un artiste de la base et figure sur sa fiche. Une compilation collective (*Dirty Dancing*,
*Grease*…) n'y entre pas, sauf si `album_artist` (`data/chart-fixes.json`) la donne à l'artiste qui l'a fait connaître (*Saturday Night Fever* : Bee Gees).

Ce calcul est documenté ici seulement : la page du classement n'affiche ni note ni explication, par choix éditorial.

Un album cité par une seule liste de genre ou nationale (poids 0,5) n'entre pas dans les 1 000 albums : les
albums d'une seule liste généraliste les remplissent déjà. Ces listes donnent surtout des badges sur les fiches.

Couverture par famille et pistes de nouveaux classements : `docs/fr/rankings-wanted.md`.

## Rapports de contrôle

Dans `data/reports/`, versionnés pour suivre leur évolution d'une mise à jour à l'autre :

| Fichier | Écrit par | Contenu | Attendu |
|---|---|---|---|
| `build-warnings.txt` | `build.py` | Années différentes de MusicBrainz, références inconnues, doublons, traductions manquantes | À relire après chaque changement de seeds |
| `charts-missing-artists.tsv` | `build.py` | Crédits de classement qu'aucune fiche n'accueille | Vide, hors compilations |
| `verification-report.tsv` | `enrich.py` | Albums introuvables, pays ou genre divergents d'après MusicBrainz | À examiner au cas par cas |

`check.py` (même en `--static`, donc à chaque déploiement) refuse aussi : un album du classement sans artiste, en double ou absent de sa fiche, un
artiste sans album, un sous-genre de 26 artistes ou plus ou de moins de 5, une famille de 46 sous-genres ou plus, ou de moins de 10 sous-genres ou 100 artistes, un crédit de classement sans fiche (hors compilations), une
traduction anglaise de pays ou de classement manquante. `python3 scripts/make.py check` vérifie en plus l'interface et le site construit (tokens, fichiers, une page par
adresse, rendu comparé au dernier commit).

## Procédures

**Ajouter un artiste**

1. Se poser les cinq questions d'« Ajouter ou retirer un artiste » ([Conventions](#conventions)) ; un sous-genre déjà à 25
   artistes demande d'abord un retrait.
2. Dans le fichier de seeds de sa famille, sous le bon `## Sous-genre` : `Nom | pays | composition | Album (année); …`.
3. `python3 scripts/make.py site`, puis relire `data/reports/build-warnings.txt`.
4. Facultatif : `python3 scripts/make.py data mb mbrg export mbdisc` pour le faire vérifier par MusicBrainz.

**Retirer un artiste**

1. Se poser les cinq mêmes questions. Ne jamais retirer un artiste cité par un classement généraliste ou de genre (champ
   `c` de ses albums dans `data/db.json`) : `charts-missing-artists.tsv` doit rester vide. Exception : une longue liste
   nationale limitée par `keep_top`, `keep_albums` et `country` dans `data/chart-lists.json`.
2. Supprimer sa ligne dans les seeds. S'il est cité ailleurs par `@Artiste`, y déplacer plutôt sa définition complète ;
   supprimer aussi son nom après le `>` d'autres artistes.
3. `data/overrides.json` : supprimer son bloc et son identifiant dans `members`, `not_members`, `family` et `not_family`.
   `data/year-checks.json` : supprimer ses entrées `Artiste|Album`.
4. Chercher son nom dans `data/chart-fixes.json`, `tests/`, `docs/`, `scripts/`, `src/` et dans les descriptions du
   sous-genre (seeds et `data/i18n/`).
5. `python3 scripts/make.py images`, puis comparer avec la base d'avant : nombre d'artistes attendu, même classement
   agrégé, `git diff data/reports`.

**Ajouter un sous-genre**

1. `## Nom | identifiant | époque | description` dans le fichier de sa famille, à sa place parmi les autres blocs, suivi
   de ses artistes. Identifiant : le nom anglais en minuscules, mots reliés par des tirets (`psychedelic-rock`).
2. Sa traduction dans `data/i18n/en.json` (`"subgenres": {"identifiant": ["Name", "Description."]}`).
3. `python3 scripts/make.py site` : `build-warnings.txt` signale une traduction manquante.

**Renommer un artiste, un sous-genre ou une famille**

Un artiste : l'identifiant (et l'adresse) suit le nom. Un sous-genre ou une famille : le nom change seul, l'identifiant
anglais (et l'adresse) reste, sauf à le changer lui aussi. Depuis la version 3, les anciennes adresses ne sont plus redirigées : un
lien déjà partagé mène à la page 404. Renommer avec parcimonie, et changer de version majeure si beaucoup d'adresses
changent.

**Changer un sous-genre de famille**

Déplacer son bloc `##` (avec ses lignes) à sa place dans le fichier de l'autre famille. L'adresse du sous-genre ne
change pas (elle vient de son identifiant).

**Ajouter un classement**

Critères (décisions de l'utilisateur, 2026-12-10) :

- **Accès** : page publique lisible sans contourner de blocage (ni RateYourMusic, ni NPR, ni aucun site fermé aux
  robots). Une page Wikipédia qui reproduit la liste est acceptée quand le site d'origine refuse les robots ; la
  source citée reste le média d'origine.
- **Source** : média reconnu ou institution, avec un classement numéroté (pas une sélection sans ordre). Ni enseigne
  (Fnac…), ni vote des lecteurs.
- **Taille** : 50 albums environ au moins.
- **Poids** : 1 pour une liste tous genres, 0,5 pour une liste de genre ou nationale.
- **Pas de doublon** : une version plus récente de la même liste remplace l'ancienne.
- Les artistes qu'elle cite et qui manquent à la base sont ajoutés aux seeds : `charts-missing-artists.tsv` reste
  vide (hors compilations). Longue liste nationale : les artistes majeurs seulement (`country`, `keep_top`, `keep_albums`).

1. Dans `charts.py` : un analyseur qui renvoie `{rang: (artiste, album, année)}`, ajouté à `lists` dans `main()`. Une liste en tableau Wikipédia se lit avec `wp_table()` (langue, page, colonnes).
2. Son entrée dans `data/chart-lists.json` (nom, libellé, adresse, taille, `weight` à 0,5 si c'est un classement de
   genre ou national). Un artiste crédité autrement que dans la base (« Zucchero Fornaciari ») va dans
   `artist_aliases` de `data/chart-fixes.json`.
3. Le nom anglais dans `data/i18n/en.json` (`charts`) si besoin.
4. `python3 scripts/make.py data`, puis relire `charts-missing-artists.tsv`.
