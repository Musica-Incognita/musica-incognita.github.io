# Musica Incognita

Une page web locale, unique et minimale, pour **explorer la musique par scènes** : pour chaque sous-genre précis
(jungle, neurofunk, dub, city pop, spiritual jazz, coldwave…), les artistes incontournables ; pour chaque artiste,
**3 albums par lesquels commencer** et des **liens vers des artistes proches**.

Ce n'est ni un lecteur, ni un catalogue exhaustif, ni un agrégateur de liens : juste une base à parcourir.

## Utilisation

Ouvrir `index.html` dans un navigateur (double-clic). Aucun serveur, aucune connexion requise : les données sont
intégrées dans la page.

- **Filtres** (pays, composition ♀ féminin / ♀♂ mixte / ♂ masculin / ⚲ non binaire — cumulables en OU —, avec un album classé ★, décennie de l'album) : ils s'appliquent à la page
  affichée — tableaux d'une famille ou d'un sous-genre, artistes proches d'une fiche, liste filtrée sur l'accueil.
  Pays et décennies : liste déroulante avec recherche, sélection multiple ; plusieurs valeurs d'un même filtre se
  combinent en OU (France ou Japon), les différents filtres en ET. La décennie porte sur les albums conseillés
  (combinée avec ★, il faut un album classé sorti dans l'une des décennies). Les filtres sont conservés dans l'URL.
- **Navigation** : le sommaire à gauche (familles → sous-genres) et les liens de chaque page ; cliquer sur « Musica Incognita » revient à l’accueil et efface les filtres.
- **Recherche** (touche `/`) : artistes, albums, sous-genres.
- **Au hasard** : un artiste tiré au sort dans toute la base (les filtres sont ignorés).
- **Classement agrégé** (`#/classements`) : albums des 17 classements (Rolling Stone, Pitchfork, NME, Paste, Apple Music, Metal Hammer),
  classés par moyenne de leurs points (1er = 1 point). Les classements consacrés à un genre (Rolling Stone Metal et Hip-hop,
  Metal Hammer) pèsent moitié moins (`CHART_WEIGHT`) : une position y vaut le double de points et la présence n'y compte
  que pour 0,5. Il faut un poids total d'au moins 2 (par ex. deux classements généralistes, ou un généraliste et deux de genre).
  À moyenne égale, le plus grand poids passe devant, puis les meilleures positions ; égalité parfaite = ex æquo. Les filtres s'y appliquent (albums de la base seulement).
- **Fiche artiste** : 3 albums conseillés (« Par où commencer », ★ = présent dans un classement), suivis
  des autres albums classés de l'artiste : dans la limite de 5 albums par fiche (`MAX_ALBUMS`), les mieux classés étant gardés.
  Les artistes absents de la sélection éditoriale mais présents dans un classement sont ajoutés
  (`data/seeds/12_classements.txt`, albums `*` repris des classements) ; albums les plus écoutés selon ListenBrainz, artistes proches (lien éditorial ou auditeurs communs) et même scène.

## Les données

| Source | Rôle |
|---|---|
| Sélection éditoriale (`data/seeds/*.txt`) | Taxonomie des sous-genres, artistes incontournables, 3 albums d'entrée, liens transversaux, pays, présence de femmes (♀) |
| [MusicBrainz](https://musicbrainz.org) | Identification de chaque artiste, vérification de l'existence et de l'année des albums, contrôle du pays et du genre |
| [ListenBrainz](https://listenbrainz.org) | Popularité (nombre d'auditeurs) pour classer les artistes d'une scène, albums les plus écoutés, artistes similaires (sessions d'écoute) |
| Rolling Stone *500 Greatest Albums* (2020/2023) | Badge « classique » (★) sur les albums + détection des grands noms manquants |
| Pitchfork, meilleurs albums des années 60/70/80/90/2000/2010 | Idem |
| NME 500 (2013), Paste 300 (2024), Apple Music 100 (2024), Rolling Stone 2000s (2011) et XXIe siècle (2025) | Idem ; ensemble, les 16 listes alimentent le classement agrégé |
| Rolling Stone Metal 100 (2017) et Hip-hop 200 (2022) ; Metal Hammer : 100 meilleurs albums metal du XXIe siècle, 50 meilleurs des années 2010 (vote des lecteurs) | Idem ; artistes absents ajoutés dans `data/seeds/13_classements_metal_hiphop.txt` |
| Wikipédia, *List of best-selling albums* (79 albums vendus à 20 millions d'exemplaires ou plus) | Badge « Meilleures ventes » sur les fiches ; poids 0 : hors classement critique agrégé |
| [gueuleuses.com](https://gueuleuses.com/) (répertoire de chanteuses metal/punk au chant saturé) | Sélection de groupes reconnus ajoutés dans `data/seeds/14_gueuleuses_trans_ventes.txt` |

RateYourMusic n'a pas pu être utilisé : le site bloque tout accès automatisé (HTTP 403) et n'a pas d'API.

### Format des seeds

```
# FAMILY Drum & bass
## Jungle | 1992-1997 | Description courte du sous-genre.
Goldie | GB | | Timeless (1995); Saturnz Return (1998); The Journey Man (2017) > Rufige Kru, A Guy Called Gerald
DJ Rap | GB | f | Learning Curve (1999)
@A Guy Called Gerald : Black Secret Technology
```

- `Artiste | pays ISO | genre | albums > proches` ; genre : `f` = femme ou groupe féminin, `fx` = groupe mixte comptant
  une femme parmi ses membres permanents et reconnus (quel que soit son rôle), `nb` = personne non binaire
  (d'après MusicBrainz), vide = homme ou groupe exclusivement masculin. Le site affiche ♀, ♀♂, ⚲ ou ♂.
- Albums : `Titre (année)` ou `Titre (année, compil|live|EP|single|BO)`, dans l'ordre de recommandation.
- `@Artiste` ajoute un artiste déjà défini à un autre sous-genre ; `@Artiste : Album` précise l'album à mettre en
  avant dans ce sous-genre.
- `data/overrides.json` (facultatif) permet de corriger pays/genre : `{"slug-artiste": {"country": "FR", "g": "f"}}`.

### Reconstruire

```sh
python3 scripts/enrich.py      # interroge MusicBrainz/ListenBrainz (incrémental, cache dans data/cache/raw)
                               # albums vérifiés seulement pour les scènes de niche (RISKY_SUBS) hors albums classés ;
                               # MB_SCOPE=tout pour tout vérifier, MB_GAP=secondes entre requêtes (1.6 par défaut)
python3 scripts/canon.py       # classements Rolling Stone / Pitchfork
python3 scripts/build.py       # génère data/db.json et index.html
```

Fichiers de contrôle produits : `data/verification-report.tsv` (albums introuvables, pays/genre divergents),
`data/build-warnings.txt`, `data/canon-unmatched.tsv` (albums classés dont l'artiste ou l'album manque à la base). `canon.py` produit aussi
`data/cache/charts.json` (toutes les entrées de classement), agrégé par `build.py`, qui rattache aussi chaque
entrée à une fiche (variantes de noms et collaborations : `CHART_ARTIST_ALIASES` ; années manquantes : `data/chart-years.json` ;
crédits non résolus : `data/charts-artistes-absents.tsv`, vide hors compilations).
