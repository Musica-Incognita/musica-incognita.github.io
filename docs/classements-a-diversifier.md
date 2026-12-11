# Diversifier les classements : plan de recherche

Document de travail : trouver de nouveaux classements d'albums, pour couvrir les
familles et les langues que les 17 listes de départ laissaient de côté. Rien n'est encore décidé : chaque piste
ci-dessous est **à vérifier** (existence, taille, accès), puis l'utilisateur choisit ce qui entre dans le site.

État au 2026-12-11, version 2.5 : listes retenues intégrées (voir « Listes retenues »), tableau du constat recalculé.

## Constat

Au départ (2026-12-10), les 17 classements (Rolling Stone 500 et 21e siècle, NME 500, Paste 300, Apple Music 100,
Pitchfork par décennie, Rolling Stone Metal et Hip-hop, Metal Hammer, meilleures ventes) étaient tous anglo-saxons et
surtout rock : le rock fournissait 212 des 598 albums du classement agrégé, et cinq familles n'avaient aucun album
classé (Drum & bass, Rap francophone, Moyen-Orient & Asie, Musiques d'Europe, Musique classique).

Au 2026-12-11, après l'intégration des listes retenues, 27 classements. Le classement agrégé compte 1 000 albums,
dont 996 rattachés à une fiche ; le rock en fournit 298. Rap francophone et Musique classique n'ont toujours aucun
album classé ; Musiques d'Europe et Moyen-Orient & Asie ont des badges mais aucun album dans le classement agrégé
(listes nationales à 0,5, voir plus bas).

Part des albums affichés qui figurent dans au moins un classement, par famille (famille = celle du premier
sous-genre de l'artiste), au 2026-12-11 :

| Famille | Artistes | Albums | Albums classés | Part | Dans le classement agrégé |
|---|---|---|---|---|---|
| Rap francophone | 54 | 79 | 0 | 0 % | 0 |
| Musique classique | 69 | 98 | 0 | 0 % | 0 |
| Moyen-Orient, Maghreb & Asie | 340 | 383 | 5 | 1 % | 0 |
| Drum & bass | 87 | 123 | 3 | 2 % | 0 |
| Chanson & pop francophone | 104 | 191 | 11 | 6 % | 7 |
| Afrique | 158 | 218 | 17 | 8 % | 5 |
| Musiques d'Europe | 648 | 712 | 84 | 12 % | 0 |
| Blues | 91 | 139 | 21 | 15 % | 7 |
| Bass music | 80 | 111 | 21 | 19 % | 9 |
| Classique moderne, expérimental & BO | 157 | 263 | 54 | 21 % | 15 |
| Amérique latine | 403 | 580 | 151 | 26 % | 23 |
| Électronique | 396 | 601 | 169 | 28 % | 52 |
| Jazz | 280 | 483 | 144 | 30 % | 32 |
| Soul, R&B & funk | 267 | 474 | 144 | 30 % | 82 |
| Reggae & Caraïbes | 146 | 205 | 64 | 31 % | 10 |
| Metal | 429 | 695 | 225 | 32 % | 33 |
| Pop | 745 | 1076 | 349 | 32 % | 117 |
| Punk | 305 | 456 | 174 | 38 % | 93 |
| Hip-hop | 393 | 587 | 255 | 43 % | 123 |
| Country & folk | 299 | 490 | 222 | 45 % | 90 |
| Rock | 505 | 987 | 502 | 51 % | 298 |

Moyen-Orient & Asie reste presque vide : ses artistes indonésiens sont rangés en pop (« Pop & rock indonésiens »), et
les listes coréenne et taïwanaise sont reportées.

Pour recalculer ce tableau : lire `data/db.json` (après `build.py`), compter par famille les albums qui ont un
champ `c` (classements), et les albums de `charts.albums` par famille de leur artiste.

## Critères pour retenir une liste

- **Accès :** page publique lisible sans contourner de blocage. Exclus : RateYourMusic, NPR et tout site qui ferme
  l'accès aux robots (règle du projet : ne jamais contourner). Une liste répartie sur plusieurs pages ou dans une
  galerie reste possible si chaque page est lisible.
- **Source :** média reconnu ou institution (presse musicale, magazine spécialisé, radio publique, ouvrage de
  référence publié en ligne), avec un **classement** numéroté. Une sélection sans ordre ne convient pas à la formule
  du classement agrégé (points par position).
- **Taille :** au moins 50 albums environ.
- **Recouvrement :** la liste doit citer une part utile de nos albums ; sinon il faut d'abord ajouter les artistes
  manquants aux seeds (voir plus bas).
- **Pas de doublon :** une liste déjà couverte (même média, même liste mise à jour) remplace l'ancienne plutôt que de
  s'y ajouter.

## Comment une liste entre dans le site

Mécanisme existant (détail : `docs/donnees.md`, sections « Sources » et « Classement agrégé ») :

1. `scripts/canon.py` : un analyseur qui renvoie `{rang: (artiste, album, année)}`, ajouté à `lists` dans `main()`.
   Le cache des pages téléchargées va dans `data/cache/raw/canon/` (hors git) ; `canon.py` refuse d'écrire si une
   liste a moins de 90 % de ses entrées.
2. `scripts/build.py` : l'identifiant dans `CHART_LISTS`, l'adresse dans `CHART_URL` (page « À propos »), et le poids
   dans `CHART_WEIGHT` si la liste est consacrée à un genre (0,5 aujourd'hui pour Metal et Hip-hop).
3. Traduction du nom de la liste dans chaque `data/i18n/<code>.json` (`check.py` le vérifie).
4. Relancer `canon.py`, `build.py`, relire `data/reports/charts-artistes-absents.tsv` (artistes de la liste absents
   des seeds) et `data/reports/canon-unmatched.tsv` (albums non rapprochés), puis `check.py`.

### Place des listes de genre dans le classement agrégé (tranché le 2026-12-10)

Le classement agrégé compte désormais 1 000 albums (ou la dernière centaine complète) : les albums d'un poids total
d'au moins 2 en forment la tête (598 au 2026-12-10), les autres suivent par poids décroissant puis par moyenne. Les
albums cités par une seule liste généraliste (poids 1) remplissent déjà les 1 000 places : un album cité seulement
par une liste de genre ou nationale (poids 0,5) n'y entre pas (constaté avec Rolling Stone Italia, 2026-12-11). Il
lui faut un deuxième classement. Ces listes donnent surtout des étoiles et des badges sur les fiches et les pages de
famille.

## Où chercher, par famille

Pour chaque famille : les langues de recherche, le type de sources et des pistes. Les titres cités sont des
souvenirs à vérifier, pas des certitudes ; il peut en exister de meilleurs.

### Priorité 1 : familles sans aucun album classé

**Rap francophone** (79 albums)
- Langue : français.
- Sources : presse rap et généraliste française et belge (l'Abcdr du Son, Booska-P, Les Inrocks, Télérama, Rolling
  Stone France, Libération, Mouv' / Radio France, Le Monde).
- Recherches : « meilleurs albums de rap français », « 100 albums rap français classement », « classiques du rap
  français ».

**Drum & bass** (123 albums)
- Langue : anglais (scène britannique).
- Sources : Mixmag, DJ Mag, UKF, The Guardian, Fact Magazine, Resident Advisor.
- Recherches : « best drum and bass albums of all time », « greatest jungle albums ».

**Musiques d'Europe** (708 albums, la famille la plus grande sans classement)
- Langues : allemand, italien, espagnol, portugais, néerlandais, langues nordiques, polonais, grec, et langues
  d'Europe de l'Est selon les sous-genres de la famille (`data/seeds/`).
- Sources : éditions nationales de Rolling Stone (Italia, Germany, España…), presse musicale nationale, radios
  publiques.
- Pistes : Rolling Stone Italia et ses 100 disques italiens, listes de Musikexpress / Rolling Stone Germany sur les
  albums allemands, Rockdelux (Espagne), Blitz (Portugal), OOR (Pays-Bas).
- Recherches : « i 100 migliori dischi italiani », « die besten deutschen Alben aller Zeiten », « mejores discos
  españoles de la historia », « melhores discos portugueses ».

**Moyen-Orient, Maghreb & Asie** (382 albums)
- Langues : anglais, français, arabe, turc, persan, hindi, japonais, coréen, chinois, indonésien.
- Sources : Songlines, The Guardian, Rolling Stone et Billboard (éditions locales), presse nationale ; pour la Corée,
  le classement des 100 meilleurs albums de musique populaire coréenne (critiques et magazines coréens) ; pour le
  Japon, les listes de Rolling Stone Japan ou de magazines comme Music Magazine.
- Recherches : « 한국 대중음악 100대 명반 », « 日本のロック名盤 ランキング », « en iyi Türkçe albümler »,
  « أفضل الألبومات العربية ».

**Musique classique** (98 albums)
- Langues : anglais, français, allemand.
- Sources : Gramophone, BBC Music Magazine, Diapason, Classica.
- Difficulté : ces revues récompensent des **enregistrements** (une œuvre par un interprète), rarement classés ; le
  rapprochement avec nos albums sera délicat. À évaluer avant tout développement.

### Priorité 2 : familles très peu couvertes (5 à 6 %)

**Chanson & pop francophone** (191 albums)
- Langue : français (France, Belgique, Suisse, Québec).
- Sources : Les Inrocks, Télérama, Rolling Stone France, Libération, Le Devoir et La Presse (Québec), Radio France.
- Recherches : « meilleurs albums de la chanson française », « 100 albums essentiels chanson française »,
  « meilleurs albums québécois ».

**Amérique latine** (550 albums)
- Langues : espagnol, portugais (Brésil), anglais.
- Sources : Rolling Stone en Español, Rolling Stone Brasil, Billboard (listes latines), Al Borde (rock
  latino-américain), NPR Alt.Latino (NPR est exclu : vérifier s'il existe une source équivalente lisible).
- Pistes : la liste des 100 plus grands disques de la musique brésilienne de Rolling Stone Brasil ; les 250 albums
  du rock ibéro-américain d'Al Borde.
- Recherches : « mejores álbumes latinoamericanos de la historia », « 100 maiores discos da música brasileira ».

**Afrique** (218 albums)
- Langues : anglais, français, portugais.
- Sources : Songlines, The Guardian, Afropop Worldwide, OkayAfrica, RFI Musique, Jeune Afrique.
- Recherches : « best African albums of all time », « meilleurs albums africains », « greatest afrobeat albums ».

### Priorité 3 : familles à renforcer (12 à 15 %)

**Jazz** (438 albums)
- Langues : anglais, français.
- Sources : Jazzwise (« 100 Jazz Albums That Shook the World »), DownBeat, JazzTimes, The Guardian, Jazz Magazine,
  Télérama.

**Électronique et Bass music** (660 albums)
- Langues : anglais, allemand, français.
- Sources : Pitchfork (listes de genre, par exemple les meilleurs albums d'IDM ou d'ambient), Mixmag, Fact Magazine,
  Resident Advisor, Groove (Allemagne), Spex (Allemagne, archives), Tsugi (France).

**Reggae & Caraïbes** (180 albums)
- Langue : anglais.
- Sources : The Guardian, Rolling Stone, Clash, publications jamaïcaines (The Gleaner).

**Classique moderne, expérimental & BO** (249 albums)
- Langue : anglais.
- Sources : The Wire (« 100 Records That Set the World on Fire »), Fact Magazine, Pitchfork (listes d'ambient ou de
  musique expérimentale), listes de bandes originales (Empire, Pitchfork).

**Blues** (139 albums)
- Langue : anglais.
- Sources : Rolling Stone, Blues Magazine, Living Blues, The Guardian.

### Familles déjà bien couvertes

Rock, hip-hop, punk, country & folk, metal, soul et pop ont déjà des listes généralistes ou de genre. Une liste de
genre de plus (par exemple les meilleurs albums country, punk ou de rock progressif de Rolling Stone) n'est utile que
si elle fait monter des scènes de niche de ces familles.

## Résultats de la recherche (2026-12-10)

Méthode : recherches web par famille et par langue, puis **une seule requête par page** avec l'agent de `canon.py`
(`MusicaIncognita/0.1`), sans contournement : une page qui refuse l'accès est notée comme telle et exclue. La colonne
« Artistes cités » compte les artistes de la base dont le nom apparaît dans la page : c'est un **ordre de grandeur**
(le menu ou les articles liés d'une page peuvent ajouter des noms ; les noms écrits en coréen, chinois ou cyrillique ne
sont pas reconnus, d'où des chiffres bas pour ces listes). Le rapprochement exact se fera avec `canon.py`.

Wikipédia limite les requêtes rapprochées (réponse 429 après une dizaine d'appels de recherche) : espacer les appels.

### Listes accessibles, par famille

| Famille | Liste | Taille | Accès | Artistes cités (dont la famille) | Remarques |
|---|---|---|---|---|---|
| Musiques d'Europe | Rolling Stone Italia, *I 100 dischi italiani più belli di sempre* (2012) | 100 | Wikipédia (it), « I 100 migliori album italiani secondo Rolling Stone » | 101 (80) | Déjà utilisée pour repérer des artistes ; meilleur rendement de la recherche |
| Amérique latine | Rolling Stone Brasil, *Os 100 maiores discos da música brasileira* (2007) | 100 | Wikipédia (pt) | 55 (49) | Déjà utilisée pour repérer des artistes |
| Amérique latine | Rolling Stone (US), *The 50 Best Latin-American Rock Albums* (2023) | 50 | rollingstone.com, lisible | 130 (59) | Liste récente, six décennies |
| Amérique latine | Rolling Stone Argentina, *Los 100 mejores discos del rock nacional* (2013) | 100 | Wikipédia (en) | 20 (13) | Déjà utilisée ; peu de noms reconnus sur la page anglaise, à vérifier avec `canon.py` |
| Amérique latine | Ara (Catalogne), *Los 600 mejores discos latinoamericanos* (1920-2022) | 600 | es.ara.cat, lisible | 52 (39) | Vérifier qu'il s'agit d'un classement numéroté et non d'une sélection par décennie |
| Moyen-Orient & Asie | Kyunghyang Shinmun & Gaseum Network, *한국대중음악 100대 명반* (2007) | 100 | Wikipédia (ko) | 14 (noms en coréen non comptés) | Déjà utilisée ; Corée |
| Moyen-Orient & Asie | *台灣流行音樂200最佳專輯* (1975-1992) | 200 | Wikipédia (zh) | 2 (noms en chinois non comptés) | Déjà utilisée ; Taïwan |
| Moyen-Orient & Asie | Rolling Stone Indonesia, *150 Album Indonesia Terbaik* (2007) | 150 | Wikipédia (id) | 53 (46, comptés en pop) | Déjà utilisée ; artistes rangés surtout en pop |
| Moyen-Orient & Asie | Hürriyet Kelebek, *Türkiye'nin En İyi 100 Albümü* | 100 | Wikipédia (tr) | 19 (19) | Déjà utilisée ; vérifier la numérotation |
| Afrique | OkayAfrica, *The 100 Best African Albums (According To Our Readers)* | 100 | okayafrica.com, lisible (une page par album) | 64 (43) | Vote des lecteurs, comme Metal Hammer 2010s |
| Reggae & Caraïbes | MOJO, *The 50 Greatest Reggae Albums* | 50 | mojo4music.com, lisible | 44 (26) | Seule liste de magazine trouvée pour le reggae |
| Jazz | Jazzwise, *The 100 Jazz Albums That Shook the World* (1999, réédité 2021) | 100 | **jazzwise.com refuse l'accès (403)** ; liste complète sur Wikipédia (de) | 77 (60) | Passer par Wikipédia n'est pas un contournement (autre source publique), mais à faire valider par l'utilisateur |
| Électronique | Pitchfork, *The 50 Best IDM Albums of All Time* (2017) | 50 | pitchfork.com, lisible | 105 (32) | Vérifier que les 50 sont sur une seule page |
| Électronique, expérimental | Pitchfork, *The 50 Best Ambient Albums of All Time* (2016) | 50 | pitchfork.com, lisible | 127 (24 + 16) | Idem |
| Électronique | Rolling Stone, *The 30 Greatest EDM Albums of All Time* (2012) | 30 | rollingstone.com, lisible | 106 (27) | Moins de 50 albums |
| Électronique, drum & bass | Thump (Vice), *The 99 Greatest Dance Albums of All Time* | 99 | vice.com, lisible | 124 (32) | Couvre aussi jungle et drum & bass |
| Classique moderne, expérimental | The Wire, *100 Records That Set the World on Fire (While No One Was Listening)* (1998) | 100 (102) | Wikipédia (de) | 76 (jazz 14, expérimental 6) | Liste d'albums oubliés, mélange de genres |
| Musique classique | BBC Music Magazine, *The 50 greatest recordings of all time* | 50 | classical-music.com, lisible | 32 (8) | Enregistrements (œuvre + interprète) : rapprochement difficile |
| Rap francophone | Fnac L'Éclaireur, *Les 100 meilleurs albums du rap français* | 100 | leclaireur.fnac.com, lisible | 42 (26) | Enseigne, pas un média : mêle notes d'utilisateurs (SensCritique…) et sélections de médias. Critère « média reconnu » à trancher |
| Country & folk | Rolling Stone, *The 100 Greatest Country Albums of All Time* (2022) | 100 | rollingstone.com, lisible | 113 (55) | Famille déjà couverte ; utile pour ses scènes de niche |
| Metal (ibéro-américain) | Rolling Stone en Español, *25 grandes discos del metal iberoamericano* (2024) | 25 | es.rollingstone.com, lisible | 62 (metal 34, Amérique latine 11) | Moins de 50 albums |

### Pistes écartées ou à reprendre

- **Mixmag**, *The 50 most influential dance music albums of all time* (2018) : refuse l'accès (403). Exclue.
- **Gramophone**, *250 greatest recordings* (2021) : délai dépassé à la première requête ; à retenter une fois, sans
  insister.
- **Chanson & pop francophone** : rien de vérifié. La liste « Les Inrocks 100 Greatest French Albums (2017) » n'existe
  que sur BestEverAlbums, créée par un utilisateur ; aucune publication des Inrocks retrouvée. Pistes restantes :
  archives de Télérama, Rolling Stone France (hors-séries), Le Devoir et La Presse pour le Québec.
- **Rap francophone** : les « 100 classiques du rap français » de l'Abcdr du Son ne sont présentés que par un article
  de Slate ; la liste elle-même reste à trouver.
- **Drum & bass** : aucune liste d'albums de média reconnu (seulement des listes de morceaux ou d'utilisateurs) ; le
  genre serait couvert en partie par la liste de Thump.
- **Blues** : les listes de référence (Q et MOJO 2005, DownBeat 2003) ne sont pas en ligne ; uDiscover n'est pas
  numérotée.
- **Monde arabe** : pas de classement d'albums de tous les temps trouvé (seulement des listes annuelles ou de morceaux).
- **Rolling Stone Japan** (100 Greatest Japanese Rock Albums), **Rolling Stone Deutschland** (50 besten deutschen
  Alben) et **Afisha** (100 albums post-soviétiques) : déjà utilisées pour les seeds, mais leur page n'a pas été
  retrouvée cette fois (recherche Wikipédia interrompue par la limite de requêtes). À retrouver.

### Ce que ces listes apporteraient

- Elles donneraient enfin des badges aux familles qui n'en ont aucun : Musiques d'Europe (Rolling Stone Italia),
  Moyen-Orient & Asie (Corée, Taïwan, Indonésie, Turquie), rap francophone (si la liste Fnac est acceptée),
  musique classique (BBC, avec un rapprochement délicat).
- Comme toutes seraient des listes de genre ou nationales (poids 0,5), elles ne changeraient presque pas le
  classement agrégé, sauf décision sur le seuil (voir « Point à trancher »).

### Décisions de l'utilisateur (2026-12-10)

1. **Listes nationales : poids 0,5**, comme les listes de genre (`CHART_WEIGHT`).
2. **Wikipédia accepté** comme accès à une liste dont le site d'origine refuse les robots (Jazzwise, via Wikipédia
   en allemand). La source citée reste le média d'origine.
3. **Ni enseignes ni votes de lecteurs** : la liste Fnac (rap français) et celle d'OkayAfrica sont écartées.
4. Classement agrégé : 1 000 albums par centaines complètes, poids d'au moins 2 en tête (voir plus haut).

### Listes retenues

Après ces décisions, dans l'ordre d'intégration proposé (familles sans badge d'abord) :

1. Rolling Stone Italia, 100 albums italiens (Wikipédia it) : Musiques d'Europe. **Intégrée le 2026-12-11** (`RS Italia`,
   analyseur générique `wp_table()` de `canon.py`) : 99 albums rattachés, le 100e est une compilation (« Artisti vari »).
2. Moyen-Orient & Asie :
   - Rolling Stone Indonesia, 150 (Wikipédia id) : **intégrée le 2026-12-11** (`RS Indonesia`), 143 albums rattachés,
     les 7 autres sont des compilations.
   - Kyunghyang Shinmun & Gaseum Network, 100 albums coréens (Wikipédia ko) et les deux listes taïwanaises de 100
     (1975-1993 et 1993-2005, Wikipédia zh) : **reportées**. La base écrit ces artistes et ces titres en
     romanisation (« Sanullim », « Lo Ta-yu ») et la source en hangul ou en chinois : il faut d'abord une table de
     correspondance d'environ 300 noms et titres. Appels prêts : `wp_table("ko", …, ("pos", None, None, "artist",
     "album", "year"))` (ex æquo au 69e rang : décaler le suivant au 70e) ; `wp_table("zh", …, ("pos", "album",
     "artist", None, "year"), section=…)` avec les sections « 1975-1993台灣流行音樂百張最佳專輯 » et
     « 1993-2005台灣流行音樂百張最佳專輯 ».
   - Hürriyet, 100 albums turcs : **écartée**, Wikipédia (tr) n'en donne que les 10 premiers.
3. Amérique latine :
   - Rolling Stone Brasil, 100 (Wikipédia pt) : **intégrée** (`RS Brasil`), 98 albums rattachés.
   - Rolling Stone, 50 meilleurs albums de rock latino-américain (rollingstone.com, 2023) : **intégrée**
     (`RS Latin 50`), 50 albums. La source ne donne pas les années : elles sont dans `data/chart-years.json`, sauf
     *La Gran Feria* de Banda Nueva (année introuvable).
   - Rolling Stone Argentina, 100 : **écartée**, Wikipédia ne donne que les 20 (en) ou 10 (es) premiers.
4. Jazzwise, 100 albums de jazz (Wikipédia de, 2006) : **intégrée** (`Jazzwise 100`), 99 albums rattachés.
5. MOJO, 50 meilleurs albums reggae (mojo4music.com) : **intégrée** (`MOJO Reggae`). La page en ligne est la liste de
   2023 (*Catch a Fire* en tête), pas celle de 2012. 48 albums rattachés, 2 compilations.
6. Électronique et expérimental :
   - Pitchfork, 50 albums d'IDM (2017) et 50 albums d'ambient (2016) : **intégrées** (`Pitchfork IDM`,
     `Pitchfork Ambient`), 47 et 48 albums rattachés.
   - Thump, 99 albums dance (2015) : **intégrée** (`Thump 99`), 98 albums rattachés.
   - The Wire, 100 disques oubliés : **écartée**, la liste est alphabétique, sans classement.
7. Rolling Stone, 100 albums country (2022) : **intégrée** (`RS Country`), 99 albums rattachés.

Toutes pèsent 0,5. Les 203 artistes qu'elles citaient et qui manquaient à la base sont dans
`data/seeds/31_classements_genre.txt`, rangés dans des sous-genres existants. Les crédits qui désignent un artiste
déjà présent passent par `CHART_ARTIST_ALIASES` (« Roland Kirk », « The Maytals »…). Les albums non rattachés sont
des compilations, ou des albums écartés de fiches déjà pleines : un artiste qui a plusieurs albums classés en affiche
5 au plus (`MAX_ALBUMS`), ceux du classement agrégé d'abord, et un album cité par une seule liste à 0,5 passe après
(Miles Davis, Brian Eno, Madonna…). Deux corrections du code sont venues avec ces listes :
- `norm()` réduisait les noms en hangul ou en chinois à une chaîne vide, qui se rattachait à Sigur Rós « ( ) » ou à
  Justice « † » ;
- le rapprochement « artiste et album inversés » (propre à NME) rattachait « Hollie Cook – *Twice* » au groupe
  Twice. Il est désormais réservé aux listes NME.

Reportées : BBC Music Magazine (rapprochement des enregistrements classiques à étudier), listes de moins de 50
albums (Rolling Stone EDM, Rolling Stone en Español metal et punk).

Rappel : chaque liste ajoutée doit laisser `data/reports/charts-artistes-absents.tsv` vide (hors compilations). Les
artistes qu'elle cite et qui manquent à la base sont à ajouter aux seeds, comme pour les listes précédentes.

## Suite

Une fois ces décisions prises, intégrer les listes retenues une par une (voir « Comment une liste entre dans
le site »), en commençant par celles qui couvrent les familles sans aucun badge.

## Livrable attendu (rempli par la section « Résultats »)

Un tableau de propositions, sans rien ajouter au site, avec pour chaque liste trouvée :

- titre exact, média, année, adresse ;
- nombre d'albums et présence d'un classement numéroté ;
- accès vérifié (lisible sans blocage, une ou plusieurs pages) ;
- familles concernées ;
- nombre de ses albums déjà présents dans nos seeds, et nombre d'artistes manquants ;
- poids proposé (généraliste ou genre).

L'utilisateur choisit ensuite les listes à intégrer, et la règle d'entrée au classement agrégé (voir « Point à
trancher »).
