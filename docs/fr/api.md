# API statique (lecture seule)

*[English](../api.md) · Français*

Page de présentation sur le site : https://musica-incognita.github.io/api/ (`apiPage()` dans `src/main.js`).

Le site publie ses données en JSON sous `https://musica-incognita.github.io/api/`. Ce sont des fichiers écrits à
chaque construction par `scripts/api.py` (appelé par `build.py`) : seulement des requêtes GET, sans paramètres (une
adresse `?…` renvoie le même fichier), sans authentification. GitHub Pages répond avec
`Access-Control-Allow-Origin: *` (appel possible depuis n'importe quel site) et un cache de 10 minutes. Mise à jour
à chaque publication. Licence des données : CC BY 4.0, Musica Incognita (`LICENSE-DATA.md`).

Clés en anglais ; noms et descriptions en `{"fr": …, "en": …}` (une clé par langue des données : une nouvelle langue du site s'y ajoute ; texte non traduit : celui des seeds, en français). Les champs `api` sont relatifs à `/api/`. `url` :
la page du site. Un changement de format incrémente `version` (`VERSION` dans `scripts/api.py`).

| Adresse | Contenu |
|---|---|
| `/api/index.json` | `version`, `updated`, `license`, `stats` ; listes des familles, sous-genres, artistes (`id`, `name`, `countries`, `api`) et pays |
| `/api/families/<id>.json` | famille : `name`, sous-genres (`era`, nombre d'artistes) |
| `/api/subgenres/<id>.json` | sous-genre : `name`, `family`, `era`, `description`, `artists` (avec `album` quand un album est mis en avant pour ce sous-genre) |
| `/api/artists/<id>.json` | artiste : `countries` (liste, le principal en premier), `type` (Person, Group… d'après MusicBrainz), `begin` (année de naissance ou de formation), `end` (année de décès ou de séparation ; `null` = pas de fin connue, ce qui ne prouve pas que l'artiste est en activité), `composition` (`male`, `female`, `mixed`, `non-binary`, `unknown` = non vérifiée : voir « Composition » dans `data.fr.md`), `musicbrainz` (identifiant), `subgenres`, `albums`, `related` |
| `/api/ranking.json` | `charts` (classements : nom, adresse, nombre d'entrées, `sales` pour une liste de ventes) et `albums` (classement agrégé de la page `/ranking/` : `rank`, `charts` = position dans chaque classement) |

Album d'un artiste : `title`, `year` (`null` si inconnue), `kind` (`live`, `compilation`, `EP`, `soundtrack` ou
`null` pour un album studio), `musicbrainz`, `source` (`editorial` : choisi pour la fiche ; `charts` : ajouté parce que
classé), `rank` (rang dans le classement agrégé, ou `null`), `charts` (`chart`, `name`, `position` ; `chart` :
identifiant du classement, en anglais, sans espace, ex. `rs-500`, `pitchfork-1990s`, `best-sellers`). Artiste proche : `why` = `same-scene` (même sous-genre), `editorial`, `band-member` (un groupe et un de ses membres), `same-band` (deux membres d'un même groupe), `family` (lien de parenté) et/ou `spouse` (couple marié, ou qui l'a été).

Une ressource renommée n'a plus de fichier à son ancien chemin.

Version 5 (site 4.2) : artistes : `country` → `countries`, une liste, le principal en premier.

Version 4 (site 3.0) : identifiants des familles, sous-genres et classements en anglais ; `url` en `/artist/`,
`/subgenre/`, `/family/` ; `charts.json` devient `ranking.json` (`lists` → `charts`) ; albums : `fromCharts` → `source`,
`aggregateRank` → `rank`, `list` → `chart`, `kind` en mots anglais ; artistes : `end` ajouté ; plus d'`aliases`.

Exemple :

```sh
curl -s https://musica-incognita.github.io/api/artists/the-beatles.json | python3 -m json.tool | head
```
