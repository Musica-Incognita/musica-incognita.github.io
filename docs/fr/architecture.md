# Comment le code est organisé

*[English](../architecture.md) · Français*

Où sont les choses et comment elles s'assemblent. Règles à suivre pour les modifier : [CLAUDE.md](../../CLAUDE.md) ; données : [data.md](data.md) ;
interface : [design-system/](design-system/) ; textes : [languages.md](languages.md).

## Deux sites, une application

`scripts/build.py` construit toujours les deux sites dans `_site/`, avec le même numéro de version : Musica Incognita à la racine, Musica Incognita Classique
sous `/classical/`. Ils partagent le gabarit des pages, la feuille de style et l'application ; un booléen, `isClassical` (`is_classical` en Python), choisit les quelques différences.

- Dans `src/index.html` et `src/style.css`, un passage propre à un site est balisé `<!--[main]-->…<!--[/main]-->` ou `<!--[classical]-->…<!--[/classical]-->`
  (`/*[main]*/…/*[/main]*/` en CSS) ; `pick()` dans `scripts/common.py` le retire pour l'autre.
- `<html class="classical">` redéfinit les variables de la feuille de style (`:root.classical`).
- Textes de l'interface : ceux du site principal (`src/i18n/`), complétés ou remplacés par `src/i18n/classical/`.
- Fichiers du seul site classique : `data/classical/`, `src/classical.js`, `src/timeline.js`, `src/i18n/classical/`, `src/static/classical/`, `docs/classical*.md`, `tests/**/test_classical*.py`.
- GitHub Pages ne sert que le `404.html` de la racine : sous `/classical/`, il affiche celui du site classique.

## Sources de l'interface

Les fichiers du code sont réunis en un seul, `assets/app.js`, dans l'ordre de `SCRIPTS` (`scripts/common.py`), puis `start()` est appelé.

| Fichier de `src/` | Contenu |
|---|---|
| `index.html` | Gabarit de toutes les pages : en-tête, colonne des filtres, paramètres, script de démarrage |
| `style.css` | Tout le style des deux sites ; tokens dans `:root` |
| `lang.js` | Choix de la langue, écrit dans chaque page |
| `app.js` | Application commune : langues, adresses, filtres, écoute, affichage, tiroirs, paramètres, recherche. Son en-tête liste ce que fournit chaque site |
| `map.js` | Carte du monde, commune |
| `main.js` | Site principal : lecture de la base compacte, filtres, pages, index de recherche |
| `families.js` | Site principal : couleur, place sur l'accueil et icône de chaque famille |
| `graph.js` | Site principal : généalogie (`/graph/`) ; ses liens sont dans `data/lineage.txt` |
| `classical.js` | Site classique : données, filtres, pages, index de recherche |
| `timeline.js` | Site classique : frise (`/classical/timeline/`) et pages des courants ; ils sont dans `data/classical/movements.txt` |
| `i18n/` | Textes de l'interface, un fichier par langue |
| `static/` | Fichiers copiés tels quels, même arborescence que le site : polices, logo, icônes, manifeste, images d'aperçu |

## Ce qu'écrit la construction

- **Pages** : un `index.html` par adresse, fait à partir du gabarit, avec le titre, la description et l'image d'aperçu en anglais (repères `__TITLE__`, `__OGTITLE__`, `__DESC__`, `__URL__`, `__IMAGE__`,
  `__IMAGEALT__`). Le contenu est dessiné par l'application. `404.html` : même gabarit, en-tête complet, sans la colonne des filtres (`notFound()`, classe `p404`).
- **`assets/app.css` et `assets/app.js`** : les sources sans leurs commentaires (`scripts/minify.py` : rien n'est renommé ni réécrit, les chaînes et les expressions régulières sont copiées telles quelles).
- **`assets/db.js`** (`window.MI_DB`) : base compacte (`compact()` dans `build.py`) : artistes et sous-genres désignés par un numéro, artistes et albums en tableaux dans l'ordre de `ART_KEYS` et `ALB_KEYS`,
  albums du classement en renvois vers ceux des fiches, identifiant omis quand il vaut `slug(nom)`, champs inutilisés retirés. `unpack()`, en tête de `src/main.js`, rétablit la structure de `data/db.json`, qui reste
  complet. Un nouveau champ s'ajoute à `ART_KEYS` ou `ALB_KEYS`, dans les deux fichiers ; `compact()` refuse un champ inconnu.
- **`assets/i18n/<code>.js`** : une langue chacun, chargée seule.
- **`api/*.json`** : API statique ([api.md](api.md)). **`docs/design-system/catalogue.html`** : catalogue des composants.
- **`robots.txt`** : moteurs de recherche exclus (`SEARCH_BOTS` dans `build.py`) sans bloquer les robots des aperçus de liens ; chaque page porte `<meta name="robots" content="noindex">`. Pas de plan de site.

La feuille de style, le code et les données sont demandés avec `?v=<hash>` ; la configuration de démarrage (`MI_BOOT`) donne leurs adresses à la page.

## Adresses et état

- Le code travaille avec des routes : `#/`, `#/family/<famille>`, `#/subgenre/<sous-genre>`, `#/artist/<artiste>`, `#/ranking`, `#/map`, `#/graph`, `#/graph/<famille ou sous-genre>`, `#/about`, `#/api` (site classique : `repertoire`, `work`, `composer`,
  `performer`, `composers`). `route()` lit celle en cours. L'adresse visible est un vrai chemin (`/artist/<artiste>/`) : `fixLinks()` réécrit les liens, `go()` navigue par l'historique sans recharger.
- Filtres dans les paramètres de l'adresse : `country`, `comp`, `decade`, `subgenre`, `ranked`, mêmes clés que `st` ; `readFilters()` les lit au chargement et à chaque Précédent ou Suivant, `saveUrl()` les écrit (ainsi que l'adresse donnée au partage d'une page).
- Composition : codes des seeds (`f`, `fx`, `m`, `nb`, `u` pour non vérifié), mots dans l'API.
- Gardés dans l'entrée d'historique : la famille ou le sous-genre d'où l'on est arrivé sur une fiche (`from`), et une clé qui rend le défilement de sa partie centrale (`innerTop`). Gardées pendant la visite : les listes dépliées (`resOpen`, `opened`), jusqu'à un changement de filtre.
- Retenus par le navigateur (`localStorage`) : thème, langue, service d'écoute, colonne des filtres et bandeau d'accueil repliés.
- Listes de la colonne des filtres : construites seulement à leur ouverture.

## Carte du monde

Fond `src/static/assets/world.js` (`window.MI_WORLD`), écrit par `scripts/worldmap.py` à partir de Natural Earth 50m (domaine public) : projection Equal Earth, Antarctique retiré, micro-États en points, zones sans code ISO rattachées à un pays
(`PART_OF` : Somaliland, Chypre du Nord). Chargé à la première visite de la carte. Ne relancer le script que si un pays de la base y manque.

## Images

- Logo : vinyle dont l'étiquette est une roue des couleurs, `scripts/logo.py` → `src/static/assets/logo.svg`. Icônes : `scripts/icons.py`, en PNG ; fond opaque pour iOS et pour l'icône « maskable » (sinon iOS affiche une simple lettre ; il ne lit pas un SVG dans le manifeste).
- Aperçus des liens (1200 × 630) : `scripts/og.py`, une image générale et une par famille, utilisée par ses sous-genres et ses artistes. Les chiffres dessinés sont gardés dans `data/og-figures.json` : `check.py` échoue s'ils ne sont plus ceux de la base (un avertissement dans GitHub Actions).
- Drapeaux : émojis dessinés par la police Twemoji (`TwemojiCountryFlags.woff2`). Polices : hébergées sur le site ; les fichiers `*-letters.woff2` ne contiennent que les lettres latines étendues utilisées par les sites (`scripts/fonts.py`), chaque lettre annoncée par un seul fichier.

## Vérifications

| Commande | Contenu |
|---|---|
| `python3 scripts/check.py --fast` | Environ 1 minute : contrôles statiques, tests unitaires, quelques pages, tests d'interface essentiels, plus ceux donnés par `--tests <nom>…` |
| `python3 scripts/check.py` | Complet, 7 à 10 minutes : tous les tests d'interface, DOM et captures comparés au pixel avec `--ref` (HEAD par défaut ; sauté quand tout est commité), base compacte, pages servies comme sur GitHub Pages |
| `python3 -m unittest discover -s tests` | Tests unitaires : seeds, classement, base compacte, API, caches, documentation |
| `python3 -m unittest discover -s tests/browser` | Tests d'interface (Playwright) : navigation, filtres, recherche, langues, thème, mobile, carte, contraste, accessibilité (axe-core, copié dans `axe.min.js`) |
| `python3 scripts/verify_live.py` | Après une publication : version et pages principales du site public |

GitHub Actions lance les contrôles statiques et les tests d'interface sur `main`, sur les branches de version (`v*`) et sur les pull requests ; seul `main` est publié.
