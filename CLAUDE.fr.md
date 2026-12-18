# CLAUDE.md

*[English](CLAUDE.md) · Français*

Site statique de découverte musicale, multilingue (anglais, espagnol et français aujourd'hui). Usage : README.md ; données (format des seeds,
conventions, sources, classement, rapports, procédures) : `docs/data.fr.md` ; interface : `docs/design-system/` ;
langues : `docs/languages.fr.md` ; nouveaux classements à chercher : `docs/rankings-wanted.fr.md`.
Mettre ces documents à jour avec le code, **dans les deux langues** : chaque document existe en anglais (`X.md`, la
référence) et en français (`X.fr.md`), ce fichier et les skills compris (voir « Préférences de l'utilisateur »).

## Pipeline

- Point d'entrée : `python3 scripts/make.py site | check | serve | images | captures | data | all` enchaîne les scripts dans
  le bon ordre (classements avant MusicBrainz, logo avant icônes, `og.py` entre deux constructions). Chaque script
  reste utilisable seul.
- Interface : modifier seulement `src/index.html` (structure), `src/style.css` (style), `src/app.js` (application commune aux deux sites), `src/main.js`
  (pages du site principal) et `src/classical.js` (pages du site classique).
  `python3 scripts/build.py` construit les deux sites dans `_site/` (hors git, vidé à chaque fois) : copie de
  `src/static/` (polices, logo, icônes, manifeste, image d'aperçu, favicon : arborescence du site), `index.html`
  (page légère : `/*__CSS__*/` devient `/assets/app.css?v=<empreinte>`, `/*__BOOT__*/` la configuration du démarrage
  (langues, base et code, chacun avec `?v=<empreinte>`), `/*__LANGJS__*/` le script de choix de la langue `src/lang.js`),
  `assets/app.css`, `assets/app.js` (`app.js` puis `main.js`, `common.script()`), `assets/db.js` (`window.MI_DB = {…}`), `assets/i18n/<code>.js` (une
  langue chacun), `404.html` (`write_site()` dans `common.py`, même
  gabarit ; `notFound()` dans `app.js`, classe `p404` : en-tête complet, sans la colonne des filtres) et le catalogue `docs/design-system/catalogue.html` (`scripts/catalogue.py`).
  `src/index.html` est le gabarit de toutes les pages : `pages()` dans `build.py` écrit une page par adresse
  (accueil, `/family/<famille>/`, `/subgenre/<sous-genre>/`, `/artist/<artiste>/`, `/ranking/`, `/map/`, `/about/`, `/api/` : environ 6 650)
  avec titre, description et image d'aperçu dans la langue par défaut, l'anglais (marqueurs `__TITLE__`, `__OGTITLE__`, `__DESC__`, `__URL__`,
  `__IMAGE__`, `__IMAGEALT__` ; chemins absolus partout), plus `robots.txt`.
  Pas d'indexation par les moteurs de recherche (choix de l'utilisateur) : `robots.txt` exclut leurs robots
  (`SEARCH_BOTS` dans `build.py`) sans bloquer les robots d'aperçu de liens, et chaque page porte
  `<meta name="robots" content="noindex">`. Pas de sitemap. API statique en lecture seule : `_site/api/*.json`
  (`scripts/api.py`, format dans `docs/api.fr.md` ; incrémenter `VERSION` à tout changement de format), présentée par
  la page `#/api` (`apiPage()`, servie sur `/api/` à côté des fichiers ; la tenir à jour avec le format). Le site est toujours servi en http, jamais ouvert en
  `file://` (choix de l'utilisateur) : en local, `python3 scripts/make.py serve`, qui le sert comme GitHub Pages
  (`scripts/server.py` : vraies adresses, `404.html`, types MIME fixés ; aussi utilisé par `check.py` et `og.py`).
  Pour l'utilisateur, `./serve.sh` (Linux, macOS) et `serve.bat` (Windows, fins de ligne CRLF via `.gitattributes`)
  à la racine font de même et ouvrent le navigateur (`serve --open`). Scripts classiques,
  base intégrée à `assets/db.js`.
- Site de musique classique (depuis la version 4 ; `docs/classical.fr.md`), servi sous `/classical/`. `scripts/build.py` construit toujours
  les deux sites, avec un seul numéro de version ; `check.py` teste les deux. Ils forment une seule application, où un
  booléen `isClassical` choisit le style et les quelques différences (choix de l'utilisateur). Communs : le gabarit des pages (`src/index.html`),
  l'application (`src/app.js` : `isClassical` pour les quelques différences ; son en-tête liste ce que chaque site fournit dans `src/main.js` ou `src/classical.js`) et tout le style (`src/style.css` ; une page du site classique prend le balisage et les classes du site principal), par `scripts/common.py` (`is_classical`) :
  `<html class="classical">` redéfinit les variables (`:root.classical`), et un passage propre à un seul site est balisé
  `<!--[main]-->…<!--[/main]-->` ou `<!--[classical]-->…` (`/*[main]*/…/*[/main]*/` en CSS). Textes de l'interface : ceux du site principal
  (`src/i18n/`), complétés ou remplacés par `src/i18n/classical/`. Scripts : `common.write_site()`
  écrit chaque site, `build.py` l'appelle pour les deux, avec les données et les pages de `scripts/classical.py` et l'API de `classical_api.py` ; `icons.py` et `og.py` dessinent les images des deux. Ses fichiers propres : `data/classical/`,
  `src/classical.js`, `src/i18n/classical/`, `src/static/classical/` (logo, icônes), `docs/classical*.md`, `tests/**/test_classical*.py`. GitHub Pages ne sert que la `404.html` de la racine : sous `/classical/`, elle affiche celle du site classique.
- Carte du monde (`#/map`, `mapPage()` / `buildMap()` dans `src/app.js`) : fond `src/static/assets/world.js`
  (`window.MI_WORLD`, versionné) écrit par `scripts/worldmap.py` depuis Natural Earth 50m (domaine public, cache
  `data/cache/raw/naturalearth/` hors git), projection Equal Earth, Antarctique retiré, micro-États en points. À relancer
  seulement si un pays de la base manque sur la carte ; `app.js` l'appelle avec `?v=<empreinte>` (`MI_BOOT.world`, `common.world_url()`
  remplacé par `build.py`). Zoom par Ctrl + molette (la molette seule fait défiler la page), pays au clavier (Tab, Entrée).
- La base intégrée est compacte (`compact()` dans `build.py` : artistes et sous-genres désignés par leur numéro,
  artistes et albums en tableaux dans l'ordre de `ART_KEYS` / `ALB_KEYS`, identifiant d'artiste omis quand il vaut
  `slug(nom)` (même calcul en JS), champs inutilisés par la page retirés) ; `unpack()` en tête de `src/main.js` rétablit la structure de `data/db.json`,
  qui reste complet. Un nouveau champ d'artiste ou d'album s'ajoute à `ART_KEYS` / `ALB_KEYS` (dans `build.py` et `main.js`) ; `compact()` refuse un champ inconnu.
- `scripts/build.py` : lit `data/seeds/*.txt`, les caches MusicBrainz et `data/cache/charts.json`,
  rattache les albums classés aux fiches, calcule le classement agrégé, limite les albums (`MAX_ALBUMS`), écrit
  `data/db.json` (hors git), les rapports `data/reports/` et le site. Rapide (quelques secondes), sans réseau.
- `scripts/charts.py` : télécharge et lit les classements (cache dans `data/cache/raw/charts/`, hors git), écrit
  `data/cache/charts.json` ; `build.py` en rattache les entrées aux fiches (`aggregate_charts`). Pour ajouter une liste : un analyseur qui renvoie `{rang: (artiste, album, année)}`,
  l'entrée dans `lists` de `main()`, puis sa description dans `data/chart-lists.json` (une entrée par classement : nom,
  libellé, adresse, taille attendue, `weight` à 0,5 si liste de genre ou nationale ; la liste des meilleures ventes
  compte comme un classement normal, par choix de l'utilisateur). Corrections des crédits : `data/chart-fixes.json`.
- `scripts/enrich.py` : MusicBrainz (lent : limite de débit, beaucoup de 503 ; `MB_GAP`, `MB_SCOPE`). Étapes :
  `mb mbrg export mbdisc life members wiki family` (`life` : année de décès ou de séparation, `data/cache/life.json` ; `members` : membres des groupes, relations MusicBrainz, une requête par groupe ; `family` : liens de parenté, Wikidata, après `wiki` ; `wiki` : articles Wikipédia des artistes par Wikidata, après `export`,
  requêtes SPARQL en POST ; `data/cache/wikidata.json`, puis, pour les artistes sans élément relié par leur MBID,
  recherche par titre exact d'article : `data/cache/wikidata-names.json` ; servis par langue dans `assets/i18n/<code>.js` ;
  le sexe ou genre Wikidata complète une composition vide : `wiki_composition()` dans `build.py`). Un échec réseau lève `NetworkError` et n'est jamais mis en cache (seuls une réponse ou un
  404 le sont) ; `--retry-empty` redemande les entrées vides. Un homonyme mal choisi se corrige par `"mbid"`
  (identifiant imposé, ou `null`) dans `data/overrides.json` ; `[groupe]` / `[solo]` des seeds priment sur le type
  MusicBrainz. ListenBrainz n'est pas utilisé (jeton requis, choix de l'utilisateur) : ne pas le proposer. Le lancer en tâche de fond ; il est incrémental.
  `mbdisc` compte les albums studio de chaque artiste (`data/cache/raw/mb_disc.json`, lancé sur tous les artistes
  avec l'accord de l'utilisateur, `MB_SCOPE=tout` pour cette étape ; terminé le 2026-12-10 : tous les artistes identifiés sont comptés ; relance incrémentale pour les nouveaux) : `build.py` affiche 1 album si la discographie en compte 3 ou moins, 2 de 4 à 6,
  3 au-delà ou si elle est inconnue ; avec 2 albums classés ou plus, les albums classés passent (jusqu'à `MAX_ALBUMS`).
  Les albums du classement agrégé sont toujours gardés, même au-delà (`check.py` le vérifie).
  Par choix de l'utilisateur, la vérification des discographies est limitée aux scènes de niche (`RISKY_SUBS`) :
  ne pas utiliser `MB_SCOPE=tout` sans le lui demander.

## Conventions de données

Détail dans `docs/data.fr.md` (format des seeds : un fichier par famille, ordre des blocs et des lignes = ordre affiché ;
origine des artistes, fichiers complémentaires, procédures). Règles à
ne pas oublier :

- Composition `nb` seulement sur déclaration publique claire de l'artiste ; dans le doute, ne rien changer et le
  signaler. Composition vide = non vérifiée, jamais « homme par défaut » : `m` seulement si c'est vérifié (MusicBrainz
  pour une personne sûrement identifiée, tous les membres connus pour un groupe ; `composition()` et `merge_mb()` dans `build.py`). Seuls comptent les
  membres officiels et durables (une choriste ou une invitée ne rend pas un groupe mixte) ; un collectif aux membres
  changeants, hommes et femmes selon les albums, est `fx`. On classe l'artiste, pas le personnage (groupe virtuel, drag).
- Jamais de single : « album » veut dire album studio, live, EP, compilation ou bande originale. Un artiste connu par un
  single a l'album ou l'EP qui le contient, sinon une compilation de l'artiste ; vérifier la nature sur MusicBrainz
  (ou Discogs) avant d'ajouter un titre.
- Large plutôt que profond (intention de l'utilisateur) : le plus possible de sous-genres et de pays, 10 à 15 artistes dans
  chacun ; 20 à 25 reste l'exception. Un fourre-tout par pays (« Pop & rock <pays> ») se découpe en vraies scènes.
- Chaque sous-genre DOIT avoir 29 artistes au plus : un plafond, pas une cible (règle de l'utilisateur, depuis la 3.4.0 ; `SUB_LIMIT` dans `build.py`,
  `check.py` échoue sinon) : limiter ce qui est repris d'un classement ou d'une liste (`keep_top`, `keep_albums` dans
  `data/chart-lists.json`), ou découper un sous-genre qui devient trop gros. Ne jamais relever la limite.
- Chaque famille DOIT avoir 49 sous-genres au plus (règle de l'utilisateur, depuis la 3.5.0 ; `FAM_LIMIT` dans `build.py`, `check.py` échoue sinon) :
  déplacer des sous-genres vers une famille voisine, ou la couper en deux. Ne jamais relever la limite.
- Ajouter ou retirer un artiste : se poser les cinq questions de `docs/data.fr.md` (« Conventions » : place et apport,
  importance, notoriété, liens, intérêt pour la découverte) sur la base actuelle. Dans le doute, ne pas ajouter ; ne retirer
  que s'il faut de la place.
- Tout nouveau sous-genre, famille ou classement a sa traduction dans chaque `data/i18n/<code>.json`.
- Après une reconstruction, relire `data/reports/build-warnings.txt` (un écart d'année examiné et gardé va dans
  `data/year-checks.json`, une année fausse se corrige dans la seed) et vérifier que
  `data/reports/charts-artistes-absents.tsv` reste vide (hors compilations).
- Ne jamais contourner un site qui bloque l'accès automatisé (RateYourMusic, NPR…). Toutes les requêtes des scripts
  se présentent sous `USER_AGENT` (`build.py`) : un robot qui dit son nom, jamais un navigateur.

## Interface

- JS vanilla. Le code raisonne sur des routes `#/`, `#/family/<famille>`, `#/subgenre/<sous-genre>`, `#/artist/<artiste>`,
  `#/ranking`, `#/map`, `#/about`, `#/api` (`route()`), et écrit ses liens ainsi. L'adresse visible est un vrai chemin
  (`/artist/<artiste>/`) : `fixLinks()` réécrit les liens, `go()` navigue par l'historique sans recharger. Les anciennes
  adresses ne sont pas redirigées (version 3 : ni alias, ni liens en `#/…`, ni `?fem=1`). Toujours naviguer avec `go()`, jamais `location.hash`.
  Filtres dans la query string (`country`, `comp`, `decade`, `subgenre`, `ranked` : noms anglais, mêmes clés que `st` ; version 3), relus par `readFilters()` au
  chargement et à chaque Précédent / Suivant ; `?lang=` y reste s'il était présent (`saveUrl()`). Composition : codes des seeds partout (`f`, `fx`, `m`, `nb`, `u` = non vérifiée ;
  champ `comp`), en mots dans l'API.
- Une couleur fixe par famille (`FAM_COLOR` : teinte oklch, ou ton noir/bordeaux/marron/bleu jean/olive/pétrole/gris, gamme par colonne de l’accueil) reprise sur ses pages ; mode sombre via `light-dark()`. `--fc` pour le
  texte et les filets, `--fs` pour les aplats sous texte blanc, `--f-1` à `--f-4` pour les fonds.
- Échelles de couleur : gris `--g-0` à `--g-7` (0 à 4 : fonds ; 5 : contour des boutons ; 6 : contour des champs ; 7 : texte secondaire), familles `--f-1` à `--f-4`, or `--gold-2` et `--gold-3`, même clarté pour un même niveau. Un petit élément qui doit ressortir (bouton, pastille, étiquette…) est toujours **deux niveaux** au-dessus de son fond, une grande surface (ligne survolée) **un seul**, en clair et en sombre : utiliser `--el`, déclaré par chaque surface, jamais un gris choisi à la main ; en clair, les boutons et pastilles sont blancs avec un contour `--btn-line` (`docs/design-system/foundations.fr.md` ; vérifié par `test_contrastes.py`).
- Design system : décrit dans `docs/design-system/` (fondations, composants, pages, web, mobile, constats,
  captures) : le mettre à jour après un changement de style. Couleurs de famille : attribut `data-fam` (feuille générée). Seules valeurs mesurées : `--band-h`, `--sub-h`, `--foot-h`, `--top-h` et `--title-h` (hauteurs du bandeau, de son sous-titre, du pied de page, de l'en-tête et du titre du classement et de la carte, écrites en tokens de `:root` dans la feuille `#dyn` par `src/app.js`). Les tokens sont les variables CSS du bloc `:root` de `src/style.css`. Aucune valeur en dur ni
  attribut `style` : échelles `--s-*` (pas de 4px), `--t-*`, `--r-sm/md/lg/pill`, `--ctl-h-*`, `--icon-*`, `--check-*`,
  graisses `--fw-*`, empilement `--z-*` (valeurs admises en dur : `docs/design-system/foundations.fr.md`).
  Réutiliser les composants (`.btn`, `.pill`, `.field`, `.card`, `.icon`, menus flottants) avec les modificateurs de
  taille `.sz-xs` à `.sz-xl` (sur le composant ou un conteneur), de densité `.dense`/`.airy` et les variantes
  (`.solid`, `.quiet`, `.accent`, `.fam`, `.soft`, `.gold`) ; voir `docs/design-system/components.fr.md`. Catalogue de
  tous les composants : `_site/docs/design-system/catalogue.html` (construit par `build.py`).
- Logo : disque vinyle à étiquette roue chromatique (token `--logo`, aussi devant le titre du site), `scripts/logo.py` -> `src/static/assets/logo.svg` ;
  `scripts/icons.py` en tire les icônes (dans `src/static/`) : `assets/logo-32/192/512.png` et `favicon.ico`
  (transparents), `apple-touch-icon.png` à la racine et `assets/icon-maskable-512.png` (fond opaque : iOS affiche sinon une simple
  lettre ; jamais de SVG dans le manifeste, iOS ne le lit pas). Liens et manifeste (`assets/site.webmanifest`) dans
  `src/index.html`.
- Partage : balises Open Graph du gabarit `src/index.html`, remplies par page ; images (1200 x 630) générées par
  `scripts/og.py` (après `build.py`) : `src/static/assets/og.png` (générale) et `og/<famille>.png` (une par famille,
  utilisée par ses sous-genres et ses artistes)
  (à relancer après un changement du logo, des polices ou des chiffres clés : `make.py images`). `og.py` enregistre les
  chiffres dessinés dans `data/og-figures.json` ; `check.py` échoue en local s'ils ne sont plus ceux de la base
  (simple avertissement en CI). Titre d'onglet par page dans `render()`.
- Page « À propos » (`#/about`, `aboutPage()`) : sources, adresses des classements (`url` de chaque entrée de
  `data/chart-lists.json`), licences. Licences du dépôt : `LICENSE` (MIT, code)
  et `LICENSE-DATA.md` (CC BY 4.0, contenu éditorial).
- Polices Archivo et Inter auto-hébergées, plus Righteous pour le seul nom du site (`--brand-font`, réduite aux lettres
  de « Musica Incognita » : à retélécharger avec `text=` si le nom change) (`src/static/assets/fonts/*.woff2`, `@font-face` en tête de `src/style.css`,
  licence OFL) : pas de Google Fonts ni d'autre requête vers un tiers. Une graisse ou un alphabet en plus se
  télécharge depuis l'API Google Fonts (CSS2, agent utilisateur générique) et s'ajoute aux `@font-face`.
- Numéro de version x.y.z dans le tiroir « Paramètres » (`#setver`), calculé par `site_version()`
  dans `build.py` (`stats.version`) : x.y = dernier tag git `vX.Y.0` (v1.0.0 = passage sur GitHub Pages), z = commits
  depuis ce tag. x ou y n'augmente que par la fusion d'une branche de version dans `main`, avec un tag annoté `vX.Y.0`
  sur le commit de fusion (voir « Mise en production »).
  Chaque tag a sa section dans `CHANGELOG.md` (anglais) et `CHANGELOG.fr.md` (français) : évolutions visibles, en
  bref ; ce qui est publié depuis le dernier tag va dans la section « x.y.x » ou « Non publié ».
  À chaque version majeure ou mineure (x ou y change, pas z) : refaire, par `make.py captures`, les captures de `docs/design-system/screenshots/` et
  `docs/screenshots/` (mêmes pages, tailles et thèmes ; liste dans `docs/design-system/README.fr.md`).
- Icônes de composition en SVG (`ICO`), pas en caractères Unicode (alignement).
- Drapeaux : emoji de pays dessinés par la police `src/static/assets/fonts/TwemojiCountryFlags.woff2` (Twemoji, CC BY 4.0, crédit
  dans un commentaire HTML et le README, pas dans le pied de page), chargée par le `@font-face` de `src/style.css`
  (`url(/assets/fonts/…)`, les mêmes pour les deux sites). `countryF(c)` renvoie
  le HTML drapeau + nom.
- Langues (détail et ajout d'une langue : `docs/languages.fr.md`) : tout texte d'interface passe par `T('clé')` ou
  `T('clé', { variables })`, textes dans `src/i18n/<code>.json` (une langue par fichier, pluriels CLDR, phrases entières,
  listes par `andList()` / `orList()`) ; les textes fixes du HTML portent `data-i18n` / `data-i18n-placeholder` /
  `data-i18n-title` / `data-i18n-aria-label`. Les données (familles, sous-genres, pays, classements) sont traduites
  dans `data/i18n/<code>.json` (le français est la langue des seeds) ; `applyLang()` remplace `name`/`desc` en place,
  l'original est gardé dans `.src`. Seule la langue choisie est chargée (`assets/i18n/<code>.js`), les autres au changement.
  Langue (`src/lang.js`) : `?lang=`, sinon `localStorage` (`mi-lang`), sinon navigateur, sinon la langue par défaut (anglais). Pas de rechargement au changement.
  Tout nouveau texte ou sous-genre doit avoir sa traduction dans chaque langue (`check.py` le vérifie). Tester avec
  `--accept-lang=fr-FR`, `es-ES` et `en-US`.
- Tests unitaires : `tests/` (lecture des seeds, classement agrégé, albums affichés, base compacte, API, cache de
  `enrich.py`, données rangées, lancements de Chromium, documentation en deux langues), lancés
  par `check.py` (aussi en CI) ou seuls : `python3 -m unittest discover -s tests`. Un bug corrigé dans `build.py` y
  reçoit un test.
- Tests d'interface : `tests/navigateur/` (Playwright, `unittest` ; outils communs dans `commun.py` : site servi par
  `scripts/server.py`, page neuve par test, échec sur toute erreur JavaScript). Navigation et historique, anciens liens en 404,
  filtres, listes à choix multiples, recherche (ARIA), langues (chargement, pluriels), thème, bouton « Écouter », tiroir mobile, colonne des filtres, carte du monde, contrastes (clair et sombre). Pas de `__init__.py` : la
  découverte des tests unitaires ne les parcourt pas. Lancés par `check.py` et par GitHub Actions avant chaque
  publication (un échec bloque la publication), ou seuls : `python3 -m unittest discover -s tests/navigateur` (site
  construit au préalable). Version épinglée dans `tests/navigateur/requirements.txt` ; installation locale :
  `pip install --user --break-system-packages -r tests/navigateur/requirements.txt` (Python protégé de Linux Mint),
  puis `python3 -m playwright install --only-shell chromium`. Un bug d'interaction corrigé dans le code JavaScript y reçoit un
  test, qui doit échouer sans le correctif.
- Deux niveaux de vérification, toujours en code 0 (règle de l'utilisateur) : **`python3 scripts/check.py --fast`** (environ 1 minute ; quelques pages, tests
  d'interface essentiels, plus ceux liés au changement avec `--tests <nom>…`) avant chaque petit commit local itératif ; **`python3 scripts/check.py`**, complet (environ
  4 minutes), sur le commit exact à pousser, **avant tout push vers GitHub**, et pour chaque mise en prod.
- La vérification complète (reconstruit le site ; tests unitaires et d'interface ; contrôles statiques des tokens, valeurs en
  dur, attributs `style`, pied de page ; traductions de l'interface ; fichiers appelés par les pages ; DOM et captures comparés pixel à pixel à
  `--ref` = HEAD par défaut, au pixel près, couleurs changées citées ; erreurs JavaScript et adresses à risque ;
  `unpack()` comparé à `data/db.json` dans Chromium ; pages servies comme sur GitHub Pages). Tout
  écart de rendu doit correspondre au changement voulu. `--static` sans Chromium ; `--no-build` si le site est déjà construit.
- Vérifier visuellement avec Chromium headless, le site servi (`python3 scripts/make.py serve`, en tâche de fond) :
  `python3 scripts/chrome.py --virtual-time-budget=4000 --window-size=1400,900 --screenshot=out.png "http://127.0.0.1:8000/artist/the-beatles/"`
  (largeur 400 pour le mobile, `--force-dark-mode` pour le thème sombre). Ne jamais lancer `chromium --headless` directement :
  chaque lancement laisse un profil de 2 Mo dans `~/.cache/chromium-headless` (51 Go en dix jours) ; `chrome.run()` de `scripts/chrome.py` supprime le sien.

## Publication

- Seule publication : GitHub Pages (plus d'artefacts claude.ai, par choix de l'utilisateur). Dépôt `Musica-Incognita/musica-incognita.github.io` (remote `origin`, clé SSH dédiée via l'hôte
  `github-musicaincognita` de `~/.ssh/config`), publié sur https://musica-incognita.github.io/ par
  GitHub Actions (`.github/workflows/pages.yml` : `build.py`, `check.py --static`, tests d'interface, publication de `_site/`) à chaque
  push sur `main`. Le site construit n'est pas versionné : committer les sources, puis `git push`. Commits signés Musica-Incognita (adresse noreply GitHub).

### Mise en production

Quand l'utilisateur dit de mettre en prod une version : suivre le skill `mise-en-prod`
(`.claude/skills/mise-en-prod/SKILL.fr.md`), en entier et dans l'ordre. Sa demande vaut accord pour toutes ces étapes :

1. documentation à jour, en anglais et en français (`README`, `docs/`, `CLAUDE` : `X.md` et `X.fr.md`) ;
2. `CHANGELOG.md` et `CHANGELOG.fr.md` : section de la version datée et complète ;
3. images d'aperçu et captures refaites (`make.py images`, `make.py captures`), puis regardées ;
4. `check.py` en code 0, et les deux sites regardés sur ordinateur et sur mobile ;
5. fusion dans `main` (`--no-ff`), tag `vX.Y.0` sur le commit de fusion, poussés ensemble ;
6. site en ligne vérifié (`scripts/verify_live.py` en code 0) ;
7. alors seulement, branche de version supprimée, en local et sur GitHub.

Hors mise en prod, aucun push sans accord. Avant la fusion, une branche de version reste en X.Y.0 : à chaque push de la
branche, son tag est déplacé sur son dernier commit. Après la fusion, le tag ne bouge plus.

## Préférences de l'utilisateur

- **« English first »** : l'anglais est la langue par défaut du site et la référence de la documentation, des règles et des
  skills ; tout existe aussi en entier en français (`X.fr.md`), mis à jour dans le même commit (`tests/test_docs.py`
  vérifie que les deux versions existent et ont la même structure).
- Interface multilingue (anglais par défaut, espagnol, français ; d'autres langues prévues), le site doit rester pensé pour X langues ; seeds, commentaires du code et commits en français. Pas de notes ni d'explication de calcul sur la page du classement agrégé.
- **Deux sites, un même changement** : une modification faite sur un site (Musica Incognita ou Musica Incognita Classique) est, dans la mesure du
  possible, appliquée et testée aussi sur l'autre, sauf mention explicite de l'utilisateur. Si elle n'y a pas de sens (donnée ou page propre à un seul), le dire.
- **Quatre cas testés à chaque livraison** (push ou mise en production) : Musica Incognita et Musica Incognita Classique, chacun sur ordinateur (largeur 1400)
  et sur mobile (largeur 400). Regarder les pages modifiées dans les quatre, en plus de `check.py`.
- Commits en français, un par changement, après reconstruction.
