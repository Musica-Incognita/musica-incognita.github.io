# Langues

*[English](../languages.md) · Français*

Le site est pensé pour un nombre quelconque de langues ; il en a trois aujourd'hui, l'anglais (langue par défaut),
l'espagnol et le français (langue des seeds). Ajouter une langue, c'est surtout ajouter ses fichiers ; les quelques lignes de code à compléter sont indiquées [plus bas](#ajouter-une-langue).

Le projet est **« English first »** : l'anglais est la langue par défaut du site, de ses pages et des aperçus de liens, et
la référence de la documentation, qui existe aussi en entier en français (`docs/` et `docs/fr/`).

## Fichiers

| Fichier | Contenu |
|---|---|
| `src/i18n/<code>.json` | Textes de l'interface, par clé (`"map.zoom_in": "Zoom in"`), et `"_lang": {"name", "locale"}` : nom de la langue dans sa propre langue (survol du sélecteur) et locale (nombres, pluriels, listes). |
| `data/i18n/<code>.json` | Noms des familles, sous-genres (nom et description), pays et classements, par identifiant. Pas de fichier pour le français : c'est la langue des seeds. |
| `src/i18n/classical/<code>.json` | Site classique : ses propres textes d'interface, qui complètent ou remplacent ceux de `src/i18n/<code>.json`. Obligatoire pour chaque langue. |
| `data/classical/i18n/<code>.json` | Site classique : noms et descriptions des formations et des répertoires, titres des œuvres ; avec `nicknames.json` et `same-titles.json` (voir [classical.md](classical.md)). Pas de fichier pour le français. |

Le code de langue est le nom du fichier (`de`, `es`, `pt-br`…). La langue par défaut (`DEFAULT_LANG`) et celle des
données (`DATA_LANG`) sont fixées en tête de `scripts/common.py`.

## Textes de l'interface

- Clés « section.nom » en anglais (`artist.essential_albums`, `filters.reset`), triées dans le fichier.
- Code : `T('clé')`, ou `T('clé', { nom: valeur })` pour un texte à variables `{nom}`. Les nombres passés en variable
  sont écrits au format de la langue (`1 234`, `1,234`) ; une année doit donc être passée en texte.
- Pluriel : un objet par catégorie CLDR de la langue (`one`, `few`, `many`, `other`… ; `other` obligatoire),
  choisie d'après la variable `n` :
  `"common.n_artists": {"one": "{n} artiste", "other": "{n} artistes"}`.
- Phrases entières, jamais assemblées par morceaux : l'ordre des mots et les accords changent d'une langue à l'autre
  (`charts.subtitle`, `filters.banner_countries`…). Les listes
  « a, b et c » / « a, b ou c » passent par `andList()` / `orList()` (`Intl.ListFormat`).
- La ponctuation fait partie du texte (`"filters.remove_value": "Retirer : {v}"`), jamais ajoutée par le code. Français : espaces simples dans
  les fichiers ; `french()` dans `scripts/common.py` rend insécables celles qui précèdent « : ; ? ! » » ou suivent « « », dans les textes de
  l'interface comme dans les descriptions des seeds.
- Textes fixes des pages (`src/index.html`) : `data-i18n="clé"` (contenu), `data-i18n-placeholder`,
  `data-i18n-title`, `data-i18n-aria-label`. `build.py` y écrit les textes de la langue par défaut (page lisible avant
  le JavaScript, aperçus de liens) ; `applyLang()` les retraduit.
- Une clé absente d'une langue est complétée par la langue par défaut dans son fichier construit ; `check.py` signale
  toutefois toute clé manquante, inutilisée, ou dont les variables diffèrent de la langue par défaut.

## Chargement

- `build.py` écrit pour chaque langue `assets/i18n/<code>.js` (`window.MI_I18N[code]` : textes de l'interface et
  noms des données, une traduction de donnée manquante reprenant celle de la langue par défaut, puis celle des seeds),
  appelé avec `?v=<empreinte>`.
- Le script de démarrage des pages (`src/lang.js`, inséré par `build.py`) choisit la langue : `?lang=`, sinon le
  dernier choix (`localStorage` `mi-lang`), sinon une langue du navigateur, sinon la langue par défaut. Il ne charge
  que ce fichier, en parallèle de la base et du code. Une autre langue est chargée au premier clic sur son bouton.
- Le sélecteur (`#langsw`, contrôle segmenté du tiroir « Paramètres ») a un bouton par langue, généré depuis la liste des langues.
- Les pages construites (titre, description, image d'aperçu) sont dans la langue par défaut : une adresse sert toutes
  les langues.

## Ajouter une langue

1. `src/i18n/<code>.json` : copie de `src/i18n/en.json`, `_lang` et textes traduits (pluriels selon les catégories
   CLDR de la langue).
2. `data/i18n/<code>.json` : même structure que `data/i18n/en.json` (familles, sous-genres, pays, classements).
3. Site classique : `src/i18n/classical/<code>.json` et `data/classical/i18n/<code>.json` (copies des fichiers anglais), les formes
   de la langue dans `scripts/classical_titles.py` et ses surnoms dans `nicknames.json`, son code dans `LANGS` de `scripts/classical_wikipedia.py`, à relancer.
4. La boutique Qobuz de la langue dans `QOBUZ_SHOPS` (`src/app.js`) ; sans elle, celle des États-Unis.
5. `python3 scripts/check.py` : traductions complètes (sections « Translations of the interface », et traductions
   manquantes des données), puis vérification visuelle des deux sites avec `?lang=<code>`.
6. Au-delà de cinq ou six langues, le sélecteur en boutons ne tiendra plus dans le tiroir « Paramètres » : le
   remplacer alors par une liste.
7. `python3 scripts/enrich.py wiki` : les articles Wikipédia des artistes dans la nouvelle langue (lien de la fiche) ;
   le cache note ses langues, une langue nouvelle fait redemander tous les artistes (quelques minutes).
8. L'API (`docs/fr/api.md`) ajoute d'elle-même une clé par langue des données à ses textes traduits.
