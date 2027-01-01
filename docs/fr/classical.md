# Musica Incognita Classique

*[English](../classical.md) · Français*

La partie classique de [Musica Incognita](https://musica-incognita.github.io/), servie sous `/classical/` : compositeur → œuvre →
enregistrements recommandés. Site statique, sans framework, en anglais, espagnol et français. Depuis la version 4, elle fait partie du
dépôt principal : un seul build, un seul numéro de version, une seule publication. Le gabarit des pages, le style, l'application et les scripts sont communs. Ce qui lui est propre : ses données (`data/classical/`), ses pages (`src/classical.js`), ses textes d'interface (`src/i18n/classical/`), son logo et ses images (`src/static/classical/`).

## Lancer le site

Depuis la racine du dépôt, comme pour le site principal ([README](../../README.fr.md#développement)) : `./serve.sh`, puis
http://127.0.0.1:8000/classical/. Thème, langue et service d'écoute sont communs aux deux sites.

| Commande (depuis la racine) | Effet |
|---|---|
| `python3 scripts/make.py site` | construit les deux sites (`_site/`, `_site/classical/`) |
| `python3 scripts/make.py check` | construit et vérifie les deux sites |
| `python3 scripts/make.py images` | refait les icônes et les images d'aperçu des deux sites (après un changement d'un logo ou des polices) |

## Interface

Mêmes règles d'affichage que le site principal (son système de design : [design-system/](design-system/README.md)), aux couleurs de ce site. Le gabarit des pages
et le style sont ceux du site principal (`src/index.html`, `src/style.css`) : les couleurs sont des variables sous `:root.classical`, et les composants qui n'existent qu'ici (listes
d'œuvres, versions, onglets de l'accueil, liste des compositeurs) sont dans ses passages `/*[classical]*/`. Différences voulues : un filet uni, de la couleur de la formation ou bordeaux, remplace le filet multicolore, le dégradé des champs va du bordeaux au beige, les œuvres restent en lignes (pas en fiches) sur mobile.

Aussi différents, à cause des données : pas de classement des albums (la liste des compositeurs en tient lieu dans l'en-tête), filtres par époque, durée et répertoire, bouton « Écouter » réduit à
son icône dans les listes étroites. Les pages sont dans `src/classical.js`, le reste de l'application (navigation, filtres, recherche, paramètres, carte) est celui du site principal, `src/app.js` et `src/map.js`. Le fond de la carte (`world.js`), le choix de la langue (`lang.js`) et les polices, sauf Pinyon Script, sont les fichiers du site principal.

Fiche d'un compositeur : les œuvres « Pour commencer » d'abord, puis par année ; à partir de 7 œuvres, seules 5 sont affichées (`TOP.composer`). « Par où commencer », en bas de l'accueil : exactement trois lignes pleines à toutes les largeurs, sans bouton (`fillPills()`).

## Captures

Refaites avec celles du site principal, par `python3 scripts/make.py screenshots` (liste dans `scripts/screenshots.py`) ; en anglais, sauf la première.

![Accueil de Musica Incognita Classique](../screenshots/classical-home-fr.png)

Ordinateur :

| Accueil, thème sombre | Formation | Répertoire |
|---|---|---|
| ![](../screenshots/classical-home-dark.png) | ![](../screenshots/classical-family.png) | ![](../screenshots/classical-repertoire.png) |

| Œuvre | Compositrice | Liste des compositeurs |
|---|---|---|
| ![](../screenshots/classical-work.png) | ![](../screenshots/classical-composer.png) | ![](../screenshots/classical-composers.png) |

Mobile :

| Accueil | Filtres | Répertoire | Œuvre |
|---|---|---|---|
| ![](../screenshots/classical-mobile-home.png) | ![](../screenshots/classical-mobile-filter-drawer.png) | ![](../screenshots/classical-mobile-repertoire.png) | ![](../screenshots/classical-mobile-work.png) |

## API

Les données sont aussi publiées en JSON, en lecture seule : [classical-api.md](classical-api.md).

## Données

Un fichier par formation dans `data/classical/seeds/`, en français ; une famille est une formation, un répertoire une formation et une époque.

```
# FAMILY Chœur & sacré | choral-sacred
## Messes & requiems classiques | classical-masses-requiems | classical | Description.
Wolfgang Amadeus Mozart | Requiem en ré mineur | K. 626 | 1791 | 50 | +
- Charles Mackerras, Scottish Chamber Orchestra | Linn Records | 2003 | version: Levin
~ Levin (1991) | Ce qui distingue cette version.
```

| Ligne | Sens |
|---|---|
| `##` | répertoire : nom, identifiant, époque (`medieval`, `renaissance`, `baroque`, `classical`, `romantic`, `modern`, `contemporary`), description |
| sans signe | œuvre : compositeur, titre, catalogue, année, durée en minutes, `+` si elle convient pour commencer |
| `-` | enregistrement : interprètes (le principal d'abord), label, année de première parution, options `period` (instruments d'époque), `version: …` |
| `~` | version ou complétion de l'œuvre |

- Les compositeurs sont déclarés dans `data/classical/seeds/00_composers.txt` (pays, composition, dates, autres graphies pour la recherche). Plusieurs pays : `DE, GB`, le principal en premier, mêmes règles que sur le site principal (`docs/fr/data.md`). `c1450`, pour une personne ou une œuvre, veut dire date approximative.
- Titres et descriptions en anglais et en espagnol : `data/classical/i18n/` ; titres identiques partout : `same-titles.json`. Les titres génériques (« Symphonie n° 3 », « Concerto pour violon en ré mineur ») sont traduits par règle (`scripts/classical_titles.py`), les surnoms par `nicknames.json`. La construction
  échoue s'il manque une traduction.
- Une dizaine d'œuvres par répertoire, 29 au plus ; une dizaine par compositeur ou compositrice sur tout le site, 12 au plus (`COMPOSER_LIMIT` dans `scripts/classical.py`) ; un à quatre enregistrements par œuvre, deux si possible pour celles « Pour commencer ». Chaque œuvre d'un cycle a sa fiche,
  sauf si le cycle se joue en entier (cycles de lieder, préludes).
- `data/classical/repertoires-plan.txt` : les répertoires prévus, avec ceux déjà remplis (✓).
- `scripts/classical_awards.py` rassemble les palmarès de la critique recopiés par Wikipédia (aide au choix des enregistrements) ; `scripts/classical_recordings.py`
  (lent) compare les enregistrements à MusicBrainz.
- `scripts/classical_wikipedia.py` cherche l'article Wikipédia de chaque compositeur ou compositrice (par Wikidata, dates de vie comparées) et écrit `data/classical/wikipedia.json` : à relancer après un ajout.
- `data/classical/reports/recordings-to-check.txt` : enregistrements dont MusicBrainz n'a pas confirmé l'année ou l'existence ; `recordings-confirmed.txt` : ceux trouvés ailleurs, confirmés à la main, plus signalés.

## Licences

Code : MIT ([LICENSE](../../LICENSE)). Contenu éditorial : CC BY 4.0. Polices Archivo, Inter, Righteous et Pinyon Script, et clé de sol du logo
(tirée de Bravura) : SIL OFL 1.1. Drapeaux : Twemoji, CC BY 4.0.
Détails : [LICENSE-DATA.md](../../LICENSE-DATA.md). Fond de carte : Natural Earth, domaine public.
