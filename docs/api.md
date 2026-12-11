# API statique (lecture seule)

Page de présentation sur le site : https://musica-incognita.github.io/api/ (`apiPage()` dans `src/app.js`).

Le site publie ses données en JSON sous `https://musica-incognita.github.io/api/`. Ce sont des fichiers écrits à
chaque construction par `scripts/api.py` (appelé par `build.py`) : seulement des requêtes GET, sans paramètres (une
adresse `?…` renvoie le même fichier), sans authentification. GitHub Pages répond avec
`Access-Control-Allow-Origin: *` (appel possible depuis n'importe quel site) et un cache de 10 minutes. Mise à jour
à chaque publication. Licence des données : CC BY 4.0, Musica Incognita (`LICENSE-DATA.md`).

Clés en anglais ; noms et descriptions en `{"fr": …, "en": …}` (une clé par langue des données : une nouvelle langue du site s'y ajoute ; texte non traduit : celui des seeds, en français). Les champs `api` sont relatifs à `/api/`. `url` :
la page du site. Un changement de format incrémente `version` (`VERSION` dans `scripts/api.py`).

| Adresse | Contenu |
|---|---|
| `/api/index.json` | `version`, `updated`, `license`, `stats` ; listes des familles, sous-genres, artistes (`id`, `name`, `country`, `api`) et pays ; `aliases` (ancienne ressource → nouvelle, ex. `subgenres/pop-rave-russes.json` → `families/musiques-d-europe.json`) |
| `/api/families/<id>.json` | famille : `name`, sous-genres (`era`, nombre d'artistes) |
| `/api/subgenres/<id>.json` | sous-genre : `name`, `family`, `era`, `description`, `artists` (avec `album` quand un album est mis en avant pour ce sous-genre) |
| `/api/artists/<id>.json` | artiste : `country`, `type` (Person, Group… d'après MusicBrainz), `begin`, `composition` (`male`, `female`, `mixed`, `non-binary`, `unknown` = non vérifiée : voir « Composition » dans `donnees.md`), `musicbrainz` (identifiant), `subgenres`, `albums`, `related` |
| `/api/charts.json` | `lists` (classements : nom, adresse, nombre d'entrées, `sales` pour une liste de ventes) et `albums` (classement agrégé : `rank`, positions dans chaque liste) |

Album d'un artiste : `title`, `year` (`null` si inconnue), `kind` (`live`, `compil`, `EP`, `single`, `BO` ou `null` pour un album
studio), `musicbrainz`, `fromCharts` (ajouté parce que classé), `aggregateRank` (rang dans le classement agrégé),
`charts` (`list`, `name`, `position` ; `list` : identifiant du classement, en anglais, sans espace, ex. `rs-500`,
`pitchfork-1990s`, `best-sellers` depuis la version 4). Artiste proche : `why` = `same-scene` (même sous-genre) et/ou `editorial`.

Les anciennes ressources (`aliases`) ont aussi leur fichier, copie de la nouvelle (version 2 ; en version 1,
`aliases` associait deux identifiants).

Exemple :

```sh
curl -s https://musica-incognita.github.io/api/artists/the-beatles.json | python3 -m json.tool | head
```
