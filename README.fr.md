# Musica Incognita

*[English](README.md) · Français*

**→ https://musica-incognita.github.io/**

![Accueil de Musica Incognita](docs/design-system/captures/web-accueil.png)

Un site statique pour **découvrir des styles musicaux** : pour chaque sous-genre précis (jungle, city pop, éthio-jazz,
coldwave, blackgaze…), les artistes incontournables ; pour chaque artiste, **les albums par lesquels commencer** et des
**liens vers des artistes et des scènes voisines**.

Ce n'est ni un lecteur ni un catalogue exhaustif : une base à parcourir, avec pour chaque album un lien de recherche
Spotify et Tidal.

Environ 4 300 artistes, 457 sous-genres répartis en 21 familles, 184 pays.

## Utilisation

Ouvrir https://musica-incognita.github.io/. Chaque artiste, sous-genre et famille a sa propre adresse
(`/a/the-beatles/`, `/g/jungle/`, `/f/rock/`) et son propre aperçu quand on partage le lien. En local, après
`python3 scripts/build.py` : `python3 -m http.server -d _site`, ou ouvrir `_site/index.html` directement (les adresses
sont alors en `#/…`). Les données sont intégrées dans la page.
Les polices (Archivo, Inter) sont hébergées avec le site (`src/static/assets/fonts/`) : aucune requête vers un service tiers, et la page fonctionne aussi hors ligne.

- **Filtres** : pays, composition (♀ féminin, ♀♂ mixte, ♂ masculin, ⚲ non binaire), album classé ★, décennie de
  l'album, styles (familles et sous-genres à cocher ; cocher une famille coche tous ses sous-genres). Ils s'appliquent à la page affichée. Plusieurs valeurs d'un même filtre se combinent en OU (France ou Japon),
  les différents filtres en ET. Les filtres sont conservés dans l'URL.
- **Navigation** : la liste des styles de la colonne de gauche (les noms mènent aux pages, les cases filtrent), les
  familles de l'accueil et les liens de chaque page ; le classement agrégé est accessible depuis l'en-tête. Cliquer sur « Musica Incognita » revient à l'accueil et efface les filtres. Sur ordinateur, le bouton
  menu (☰) replie ou affiche la colonne des filtres ; sur mobile, les filtres s'ouvrent en tiroir.
- **Recherche** (touche `/`) : artistes, albums, sous-genres.
- **Au hasard** : un artiste tiré au sort dans toute la base ; les filtres sont réinitialisés.
- **Fiche artiste** : le nombre d'albums dépend de la taille de la discographie (albums studio comptés sur
  MusicBrainz) : 1 album pour 3 albums studio ou moins, 2 de 4 à 6, 3 au-delà ou si la discographie est inconnue.
  Un artiste qui a au moins 2 albums classés les affiche (jusqu'à 5, `MAX_ALBUMS`) ; avec 3 albums classés ou plus,
  il ne garde que ceux-là. Les albums classés passent en premier. Suivent les artistes proches (lien éditorial ou auditeurs communs) et ceux de la même scène.
- **Classement agrégé** (`/classements/`) : voir plus bas.
- **Langue** : anglais ou français (boutons EN / FR en haut). Au premier passage, la langue suit le navigateur
  (français s'il le préfère, anglais sinon) ; le choix est ensuite mémorisé. `?lang=fr` ou `?lang=en` dans l'URL force une langue.
  Noms d'artistes et titres d'albums ne sont pas traduits.

## Publication

Le site est en ligne sur https://musica-incognita.github.io/. À chaque push sur `main`, GitHub Actions
(`.github/workflows/pages.yml`) lance `scripts/build.py`, les contrôles statiques de `scripts/check.py`, puis publie
le dossier `_site/` sur GitHub Pages. Le site construit n'est pas versionné.

`python3 scripts/build.py` construit `_site/` à partir de `src/` et `data/` (dossier vidé à chaque fois) :

```
_site/index.html, 404.html      pages (depuis src/index.html et src/404.html)
_site/a/, g/, f/, …             une page par adresse (titre, description, image d'aperçu)
_site/sitemap.xml, robots.txt   pour les moteurs de recherche
_site/assets/app.css, app.js    copies de src/style.css et src/app.js
_site/assets/db.js              données (window.MI_DB, base compacte)
_site/docs/design-system/       catalogue des composants (scripts/catalogue.py)
_site/…                         copie de src/static/ : polices, logo, icônes, manifeste, image d'aperçu, favicon
```

Chaque fichier est appelé avec `?v=<empreinte>` : après une mise à jour, les visiteurs ne retéléchargent que ce qui a
changé. La page fonctionne aussi hors ligne, en ouvrant `_site/index.html` par double-clic (adresses en `#/…`).

Les pages téléchargées pour lire les classements (`data/cache/raw/canon/`) sont exclues du dépôt : ce sont des copies
de sites tiers. `scripts/canon.py` les télécharge de nouveau si besoin.

## Les données

| Source | Rôle |
|---|---|
| Sélection éditoriale (`data/seeds/*.txt`) | Sous-genres, artistes, albums d'entrée, liens entre artistes, pays, composition |
| [MusicBrainz](https://musicbrainz.org) (CC0) | Identification des artistes, existence et année des albums, contrôle du pays et du genre, date « Actif depuis » (groupes) ou de naissance (artistes solo) |
| [ListenBrainz](https://listenbrainz.org) | Popularité, albums les plus écoutés, artistes similaires (nécessite `LISTENBRAINZ_TOKEN`) |
| Rolling Stone 500 (2020), 2000s (2011), XXIe siècle (2025) | Positions des albums : badges ★ et classement agrégé |
| Pitchfork : années 60, 70, 80, 90, 2000, 2010 | Idem |
| NME 500 (2013), Paste 300 (2024), Apple Music 100 (2024) | Idem |
| Rolling Stone Metal 100 (2017) et Hip-hop 200 (2022) ; Metal Hammer : XXIe siècle (100) et années 2010 (50, vote des lecteurs) | Idem, avec un poids réduit (classements de genre) |
| Wikipédia, *List of best-selling albums* | Badge « Meilleures ventes » et classement agrégé (comme un classement généraliste) |
| [gueuleuses.com](https://gueuleuses.com/) | Groupes metal et punk à chanteuses au chant saturé (sélection des plus connus) |
| Catégories Wikipédia, MusicBrainz | Artistes non binaires (code `nb`) |

Seuls l'artiste, le titre, l'année et la position sont repris des classements, avec la source citée sur chaque badge
et, avec un lien vers chaque liste, sur la page « À propos » du site (`/a-propos/`).
RateYourMusic n'a pas pu être utilisé : le site bloque tout accès automatisé.

### Classement agrégé

Chaque position vaut des points (1er = 1 point) ; l'album le mieux placé a la moyenne la plus basse. Une place dans
le top 3 d'un classement compte trois fois dans la moyenne, une place de 4e à 10e deux fois.
Les classements consacrés à un genre (Rolling Stone Metal et Hip-hop, Metal Hammer) pèsent moitié moins
(`CHART_WEIGHT` dans `scripts/build.py`) : une position y vaut le double de points, et la présence n'y compte que pour
0,5. Il faut un poids total d'au moins 2 pour figurer au classement (par exemple deux classements généralistes). À
moyenne égale, le plus grand poids passe devant, puis les meilleures positions ; égalité parfaite = ex æquo. La liste
des meilleures ventes compte comme un classement généraliste. Les filtres s'appliquent au classement.

### Format des seeds

```
# FAMILY Drum & bass
## Jungle | 1992-1997 | Description courte du sous-genre.
Goldie | GB | | Timeless (1995); Saturnz Return (1998) > Rufige Kru, A Guy Called Gerald
DJ Rap | GB | f | Learning Curve (1999)
The Hold Steady | US | | * groupe
@A Guy Called Gerald : Black Secret Technology
```

- `Artiste | pays ISO | composition | albums > proches`.
- Composition : `f` = femme ou groupe exclusivement féminin ; `fx` = groupe mixte comptant au moins une femme parmi
  ses membres permanents ; `nb` = personne non binaire (déclaration publique de l'artiste) ; vide = homme ou groupe
  exclusivement masculin. Une femme trans est codée `f`, un homme trans laissé vide.
- Albums : `Titre (année)` ou `Titre (année, compil|live|EP|single|BO)`, dans l'ordre de recommandation.
  `* solo` ou `* groupe` : albums repris des classements (artistes ajoutés depuis un classement).
- `data/seeds/00_familles.txt` fixe l'ordre des familles (place à l'accueil et couleur). Pour changer un sous-genre de
  famille, il suffit de placer son bloc `## Nom` sous un autre `# FAMILY` : l'ordre des familles ne bouge pas.
- `## Nom` déjà défini dans la même famille : complète le sous-genre existant au lieu d'en créer un nouveau.
- `@Artiste` ajoute un artiste déjà défini à un autre sous-genre ; `@Artiste : Album` précise l'album à y mettre en avant.
- `data/overrides.json` (facultatif) corrige pays ou composition : `{"slug-artiste": {"country": "FR", "g": "f"}}`.
- `data/chart-years.json` : années des albums classés que les sources ne donnent pas.
- `data/i18n/en.json` : traduction anglaise des familles, sous-genres (nom et description), pays et noms de classements,
  par identifiant. Un sous-genre ajouté sans traduction s'affiche en français et `build.py` le signale dans
  `data/reports/build-warnings.txt`.

### Reconstruire

```sh
python3 scripts/enrich.py      # MusicBrainz / ListenBrainz (incrémental, cache dans data/cache/raw)
                               # MB_SCOPE=tout pour vérifier toutes les discographies (sinon scènes de niche seulement)
                               # MB_GAP=secondes entre requêtes (1.6 par défaut)
python3 scripts/canon.py       # classements (télécharge les listes, écrit data/cache/charts.json)
python3 scripts/build.py       # génère data/db.json et le site dans _site/
python3 scripts/check.py       # vérifications (tokens, fichiers, rendu comparé au dernier commit)
python3 scripts/logo.py        # logo (src/static/assets/logo.svg), puis :
python3 scripts/icons.py       # icônes (favicon, écran d'accueil iPhone, Android)
python3 scripts/og.py          # images d'aperçu des liens partagés, générale et par famille (après build.py)
```

Python 3 seul pour les données et le site ; Chromium et Pillow pour les images et `check.py`. Rapports de contrôle
(`data/reports/`, versionnés pour suivre leur évolution) :

- `data/reports/verification-report.tsv` : albums introuvables, pays ou genre divergents d'après MusicBrainz.
- `data/reports/build-warnings.txt` : années différentes de MusicBrainz, références inconnues.
- `data/reports/canon-unmatched.tsv` : entrées de classement absentes de la sélection éditoriale.
- `data/reports/charts-artistes-absents.tsv` : crédits de classement qu'aucune fiche n'accueille (vide hors compilations).

## Structure

```
src/index.html, src/404.html    structure des pages
src/style.css, src/app.js       style (tokens du design system dans :root) et code de l'interface
src/static/                     fichiers copiés tels quels dans le site (polices, logo, icônes, manifeste…)
data/seeds/                     sélection éditoriale
data/i18n/en.json               traduction anglaise des données
data/cache/                     réponses MusicBrainz/ListenBrainz et entrées de classement
data/reports/                   rapports de contrôle
scripts/                        build, check, enrich, canon, logo, icons, og, catalogue
docs/design-system/             design system (fondations, composants, pages, captures)
.github/workflows/pages.yml     construction et publication
_site/, data/db.json            générés, hors git
```

## Licences

- Code (`src/`, `scripts/`, site généré) : [MIT](LICENSE).
- Contenu éditorial (sélection des styles, artistes et albums, descriptions, traductions) :
  [CC BY 4.0](LICENSE-DATA.md), en citant « Musica Incognita, https://musica-incognita.github.io/ ».
- Données de tiers : MusicBrainz et ListenBrainz (CC0), Wikipédia (CC BY-SA 4.0), classements (propriété de leurs
  éditeurs, cités en référence). Détail dans [LICENSE-DATA.md](LICENSE-DATA.md).

## Crédits

- Drapeaux des pays : [Twemoji](https://github.com/twitter/twemoji) (© Twitter, Inc. et contributeurs), licence
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), via la police « Twemoji Country Flags » (`src/static/assets/fonts/`).
- Polices : [Archivo](https://github.com/Omnibus-Type/Archivo) et [Inter](https://github.com/rsms/inter), licence
  [SIL Open Font License 1.1](https://openfontlicense.org/) (`src/static/assets/fonts/OFL-*.txt`).
- Données : [MusicBrainz](https://musicbrainz.org/), [ListenBrainz](https://listenbrainz.org/), Wikipédia et les
  classements listés plus haut.
