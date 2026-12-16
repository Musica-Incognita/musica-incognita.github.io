# Musica Incognita Classique

*[English](README.md) · Français*

Site voisin de [Musica Incognita](https://musica-incognita.github.io/) pour la musique classique : compositeur → œuvre →
enregistrements recommandés. Site statique, sans framework, en anglais, espagnol et français. Pas encore publié ; adresse
prévue : `https://musica-incognita.github.io/classical/` (dépôt GitHub `musica-incognita-classical` ; GitHub Pages donnerait au site l'adresse du nom du dépôt : pour `/classical/`, c'est la publication du site principal qui devra l'inclure).

## Lancer le site

`./serve.sh` construit le site et ouvre http://127.0.0.1:8001/classical/ (`./serve.sh 8090` pour un autre port). Si
`../musica-incognita` est construit, le site principal est servi à la racine, comme en ligne : thème, langue et service d'écoute sont partagés.

| Commande | Effet |
|---|---|
| `python3 scripts/make.py site` | construit `_site/` (sans réseau) |
| `python3 scripts/make.py check` | construit, puis lance les tests unitaires et d'interface |
| `python3 scripts/make.py serve [port] [--open]` | construit et sert |
| `python3 scripts/images.py` | refait les icônes et l'image d'aperçu des liens (après un changement du logo ou des polices) |

## Interface

Mêmes règles d'affichage que le site principal (son système de design : `docs/design-system/` de `musica-incognita`), aux couleurs de ce site. Une règle qui change là-bas est à
reporter ici. Différences voulues : un filet uni, de la couleur de la formation ou bordeaux, remplace le filet multicolore, le dégradé des champs va du bordeaux au beige, les œuvres restent en lignes (pas en fiches) sur mobile.

Aussi différents, à cause des données : pas de classement des albums (la liste des compositeurs en tient lieu dans l'en-tête), filtres par époque, durée et répertoire, bouton « Écouter » réduit à
son icône dans les listes étroites. La carte du monde (`/map/`) reprend le code du site principal et son fond `src/static/assets/world.js`, écrit là-bas par `scripts/worldmap.py` : à recopier s'il change.

## API

Les données sont aussi publiées en JSON, en lecture seule : [docs/api.fr.md](docs/api.fr.md).

## Données

Un fichier par formation dans `data/seeds/`, en français ; une famille est une formation, un répertoire une formation et une époque.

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

- Les compositeurs sont déclarés dans `data/seeds/00_composers.txt` (pays, composition, dates, autres graphies pour la recherche). `c1450`, pour une personne ou une œuvre, veut dire date approximative.
- Titres et descriptions en anglais et en espagnol : `data/i18n/` ; titres identiques partout : `same-titles.json`. Les titres génériques (« Symphonie n° 3 », « Concerto pour violon en ré mineur ») sont traduits par règle (`scripts/titles.py`), les surnoms par `nicknames.json`. La construction
  échoue s'il manque une traduction.
- Une dizaine d'œuvres par répertoire, 29 au plus ; une dizaine par compositeur ou compositrice sur tout le site, 12 au plus (`COMPOSER_LIMIT` dans `build.py`) ; deux ou trois enregistrements par œuvre. Chaque œuvre d'un cycle a sa fiche,
  sauf si le cycle se joue en entier (cycles de lieder, préludes).
- `data/repertoires-plan.txt` : les répertoires prévus, avec ceux déjà remplis (✓).
- `scripts/awards.py` rassemble les palmarès de la critique recopiés par Wikipédia (aide au choix des enregistrements) ; `scripts/check_recordings.py`
  (lent) compare les enregistrements à MusicBrainz.
- `scripts/wikipedia.py` cherche l'article Wikipédia de chaque compositeur ou compositrice (par Wikidata, dates de vie comparées) et écrit `data/wikipedia.json` : à relancer après un ajout.
- `data/reports/recordings-to-check.txt` : enregistrements dont MusicBrainz n'a pas confirmé l'année ou l'existence.

## Licences

Code : MIT (`LICENSE`). Contenu éditorial : CC BY 4.0. Polices Archivo, Inter, Righteous et Pinyon Script, et clé de sol du logo
(tirée de Bravura) : SIL OFL 1.1. Drapeaux : Twemoji, CC BY 4.0.
Contenu éditorial : `LICENSE-DATA.md`. Fond de carte : Natural Earth, domaine public.
