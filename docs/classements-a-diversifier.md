# Diversifier les classements : plan de recherche

Document de travail pour une prochaine session : trouver de nouveaux classements d'albums, pour couvrir les
familles et les langues que les 17 listes actuelles laissent de côté. Rien n'est encore décidé : chaque piste
ci-dessous est **à vérifier** (existence, taille, accès), puis l'utilisateur choisit ce qui entre dans le site.

État au 2026-12-10, version 2.5.

## Constat

Les 17 classements actuels (Rolling Stone 500 et 21e siècle, NME 500, Paste 300, Apple Music 100, Pitchfork par
décennie, Rolling Stone Metal et Hip-hop, Metal Hammer, meilleures ventes) sont tous anglo-saxons et surtout rock.
Le rock fournit à lui seul 212 des 598 albums du classement agrégé, et cinq familles n'ont aucun album classé.

Part des albums affichés qui figurent dans au moins un classement, par famille (famille = celle du premier
sous-genre de l'artiste) :

| Famille | Artistes | Albums | Albums classés | Part | Dans le classement agrégé |
|---|---|---|---|---|---|
| Drum & bass | 87 | 123 | 0 | 0 % | 0 |
| Rap francophone | 54 | 79 | 0 | 0 % | 0 |
| Moyen-Orient, Maghreb & Asie | 339 | 382 | 0 | 0 % | 0 |
| Musiques d'Europe | 648 | 708 | 0 | 0 % | 0 |
| Musique classique | 69 | 98 | 0 | 0 % | 0 |
| Chanson & pop francophone | 104 | 191 | 9 | 5 % | 1 |
| Amérique latine | 392 | 550 | 29 | 5 % | 5 |
| Afrique | 158 | 218 | 14 | 6 % | 1 |
| Reggae & Caraïbes | 126 | 180 | 21 | 12 % | 2 |
| Jazz | 253 | 438 | 58 | 13 % | 16 |
| Classique moderne, expérimental & BO | 146 | 249 | 33 | 13 % | 2 |
| Électronique | 363 | 550 | 80 | 15 % | 21 |
| Bass music | 80 | 110 | 16 | 15 % | 5 |
| Blues | 91 | 139 | 21 | 15 % | 2 |
| Pop | 681 | 990 | 203 | 21 % | 61 |
| Soul, R&B & funk | 267 | 474 | 143 | 30 % | 60 |
| Metal | 429 | 693 | 223 | 32 % | 14 |
| Country & folk | 263 | 442 | 145 | 33 % | 55 |
| Punk | 305 | 456 | 174 | 38 % | 64 |
| Hip-hop | 393 | 582 | 244 | 42 % | 75 |
| Rock | 504 | 978 | 487 | 50 % | 212 |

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

### Point à trancher avant d'ajouter des listes de genre

Un album n'entre au classement agrégé qu'avec un **poids total d'au moins 2** (`build.py`, `g["_w"] >= 2`). Une liste
de genre pèse 0,5 : un album de jazz cité seulement par des listes de jazz devrait figurer dans **quatre** d'entre
elles pour y entrer. En pratique, les nouvelles listes de genre donneront surtout des étoiles et des badges sur les
fiches et les pages de famille, pas des entrées au classement agrégé.

Options à présenter à l'utilisateur : garder la règle (le classement agrégé reste généraliste), donner un poids plus
fort aux listes de genre des familles peu couvertes, ou abaisser le seuil pour les albums cités par plusieurs
listes de genre. Ne rien changer sans son accord.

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

## Livrable attendu de la prochaine session

Un tableau de propositions, sans rien ajouter au site, avec pour chaque liste trouvée :

- titre exact, média, année, adresse ;
- nombre d'albums et présence d'un classement numéroté ;
- accès vérifié (lisible sans blocage, une ou plusieurs pages) ;
- familles concernées ;
- nombre de ses albums déjà présents dans nos seeds, et nombre d'artistes manquants ;
- poids proposé (généraliste ou genre).

L'utilisateur choisit ensuite les listes à intégrer, et la règle d'entrée au classement agrégé (voir « Point à
trancher »).
