# API statique (lecture seule)

*[English](api.md) · Français*

Page de présentation sur le site : `/classical/api/` (`api()` dans `src/app.js`).

Le site publie ses données en JSON sous `https://musica-incognita.github.io/classical/api/` (adresse prévue, site pas encore en ligne). Ce sont des fichiers
écrits à chaque construction par `scripts/api.py` (appelé par `build.py`) : seulement des requêtes GET, sans paramètres ni authentification. GitHub Pages répond avec
`Access-Control-Allow-Origin: *` et un cache de 10 minutes. Licence des données : CC BY 4.0, Musica Incognita.

Clés en anglais ; noms des formations et des répertoires, titres et descriptions en `{"en": …, "es": …, "fr": …}`. Les champs `api` sont relatifs à
`/classical/api/` ; `url` : la page du site. Un changement de format incrémente `version` (`VERSION` dans `scripts/api.py`).

| Adresse | Contenu |
|---|---|
| `index.json` | `version`, `license`, `stats` ; listes `families`, `repertoires`, `works`, `composers`, `performers` |
| `families/<id>.json` | formation : `name`, `repertoires` (`era`, nombre d'œuvres) |
| `repertoires/<id>.json` | répertoire : `name`, `family`, `era`, `description`, `works` |
| `works/<id>.json` | œuvre : `title`, `composer`, `catalogue` (ou `null`), `year`, `approximate`, `minutes`, `startHere` (conseillée pour commencer), `repertoire`, `family`, `recordings`, `versions` |
| `composers/<id>.json` | compositeur ou compositrice : `country`, `composition` (`female`, `male`, `unknown` = non vérifié), `born` et `died` (`year`, `approximate` ; `died` vaut `null` si aucun décès n'est connu), `wikipedia` (adresse de l'article par langue : `en`, `es`, `fr` ; une langue sans article est absente), `works` |
| `performers/<id>.json` | interprète : `recordings`, chacun avec son œuvre (`work`) |

Enregistrement : `performers` (le principal d'abord), `label`, `year` (première parution), `periodInstruments`, `version` (version de l'œuvre jouée, ou `null`).
Version d'une œuvre : `name`, `year` (ou `null`), `description`.

Exemple :

```sh
curl -s https://musica-incognita.github.io/classical/api/works/wolfgang-amadeus-mozart-requiem-in-d-minor.json
```
