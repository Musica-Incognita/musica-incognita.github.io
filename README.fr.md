# Musica Incognita

*[English](README.md) · Français*

**→ https://musica-incognita.github.io/**

![Accueil de Musica Incognita](docs/screenshots/home-fr.png)

Un site statique pour **découvrir des styles musicaux** : pour chaque sous-genre précis (jungle, city pop, éthio-jazz,
coldwave, blackgaze…), les artistes incontournables ; pour chaque artiste, **les albums par lesquels commencer** et des
**liens vers des artistes et des scènes voisines**.

Ce n'est ni un lecteur ni un catalogue exhaustif : une sélection à parcourir, large plutôt que profonde (beaucoup de sous-genres et de pays, en général 10 à 15 artistes dans chacun, jamais plus de 25), avec pour chaque album un lien de
recherche « Écouter » (Tidal, Spotify, YouTube Music, Apple Music, Amazon Music, Deezer ou Qobuz, choisi une fois et retenu,
modifiable dans les paramètres). Environ 7 200 artistes, 658 sous-genres répartis en 22 familles, 191 pays ; interface
en anglais (par défaut), en espagnol et en français.

**La musique classique** a son propre site, sur le même modèle, à l'adresse **https://musica-incognita.github.io/classical/** : 92 répertoires par formation et
par époque, 613 œuvres avec les enregistrements par lesquels commencer, 276 compositeurs et compositrices. Un bouton à la fin de l'accueil, et un lien dans les
paramètres, mènent d'un site à l'autre.

## Utilisation

Chaque artiste, sous-genre et famille a sa propre adresse (`/artist/the-beatles/`, `/subgenre/jungle/`, `/family/rock/`) et son propre
aperçu quand on partage le lien.

- **Filtres** : pays (un artiste peut en avoir plusieurs), composition (♀ féminin, ♀♂ mixte, ♂ masculin, ⚲ non binaire), album classé ★, décennie de
  l'album, styles. Plusieurs valeurs d'un filtre se combinent en OU, les filtres entre eux en ET ; ils restent dans
  l'adresse. Les résultats sont groupés par famille, puis par sous-genre, les plus représentés d'abord, en bandeaux qui se
  replient et se déplient.
- **Navigation** : arbre des styles à gauche (les noms ouvrent les pages, les cases filtrent ; tiroir sur mobile),
  familles de l'accueil, liens de chaque page, classement agrégé (`/ranking/`) dans l'en-tête.
- **Recherche** (touche `/`) : artistes, sous-genres, familles. **Artiste au hasard** : un artiste de toute la base.
- **Carte du monde** : pays colorés selon le nombre d'artistes ; un clic ajoute un pays au filtre, un second l'en retire.
- **Généalogie** (`/graph/`) : un arbre des styles, de haut en bas : quel sous-genre découle duquel, pour chaque famille et chaque sous-genre.
- **Page de sous-genre** : un album par artiste pour entrer dans la scène, les 10 premiers puis « Afficher plus » ; tri par
  recommandation, du plus ancien ou du plus récent.
- **Fiche artiste** : les albums par lesquels commencer (de 1 à 5 selon la discographie et les albums classés, plus si l'artiste a davantage d'albums au classement agrégé), puis
  les artistes proches : le groupe et ses membres, la famille, les artistes de la même scène.
- **Accueil** : son bandeau se replie sur les chiffres clés (triangle en haut à droite, ou dans les paramètres). Les tuiles des familles sont
  rangées par parenté ou triées par nombre d'artistes.
- **Paramètres** (roue dentée) : tiroir avec le thème, la langue, le service d'écoute et le bandeau d'accueil, tous mémorisés. Au premier passage, la langue du navigateur, sinon
  l'anglais ; `?lang=en`, `?lang=es` ou `?lang=fr` l'impose.
- **À propos** (`/about/`) : sources, lien vers chaque classement, licences.

## Développement

Lancer le site en local : `./serve.sh` (Linux, macOS) ou `serve.bat` (Windows, un double-clic suffit), depuis la
racine du dépôt. L'un comme l'autre construit le site, le sert sur http://127.0.0.1:8000/ exactement comme GitHub
Pages et ouvre le navigateur ; Ctrl+C l'arrête. Autre port : `./serve.sh 8080`. Le site ne s'ouvre pas depuis les
fichiers (`file://`).

```sh
python3 scripts/make.py site      # construit le site dans _site/
python3 scripts/make.py serve     # le sert en local comme GitHub Pages (http://127.0.0.1:8000/ ; --open : ouvre le navigateur)
python3 scripts/make.py check     # vérifie (tests, tokens, fichiers, rendu comparé au dernier commit)
python3 scripts/make.py images    # logo, icônes, images d'aperçu
python3 scripts/make.py screenshots  # captures de la documentation (à chaque version majeure ou mineure)
python3 scripts/make.py data      # classements et MusicBrainz (long, réseau)
```

Python 3.10 ou plus récent, seul, pour les données et le site ; Chromium et Pillow pour les images et les vérifications ; Playwright pour
les tests d'interface (`tests/browser/` : navigation, filtres, recherche, mobile ; `pip install -r tests/browser/requirements.txt`,
puis `python3 -m playwright install --only-shell chromium`). À chaque push sur `main`, GitHub Actions construit le site,
lance les vérifications et les tests d'interface, et ne le publie sur GitHub Pages que s'ils passent ; le site construit
n'est pas versionné.

```
src/                 pages, style (tokens du design system), code ; src/static/ : fichiers copiés tels quels
data/                seeds (sélection éditoriale), i18n, caches, rapports de contrôle
scripts/             make (point d'entrée), build, check, enrich, charts, logo, icons, og, worldmap, catalogue,
                     api, screenshots, verify_live, server, chrome, common (commun aux deux sites), classical*
tests/               tests unitaires ; tests/browser/ : tests d'interface (Playwright)
docs/                données, design system, captures ; en anglais, et en français dans docs/fr/ (même arborescence)
```

Le site de musique classique ([docs/fr/classical.md](docs/fr/classical.md), `data/classical/`, `src/classical.js`) est construit, vérifié et publié avec le site principal.

Documentation : [format des données et procédures](docs/fr/data.md) · [API JSON en lecture seule](docs/fr/api.md) · [design system](docs/fr/design-system/README.md) ·
[sommaire](docs/fr/README.md).
Historique des versions : [journal des versions](CHANGELOG.fr.md).

## Licences et crédits

- Code : [MIT](LICENSE). Contenu éditorial (sélection, descriptions, traductions) : [CC BY 4.0](LICENSE-DATA.md), en
  citant « Musica Incognita, https://musica-incognita.github.io/ ».
- Données : [MusicBrainz](https://musicbrainz.org/) et [Wikidata](https://www.wikidata.org/) (CC0), Natural Earth (domaine public), Wikipédia
  (CC BY-SA 4.0), classements (propriété de leurs éditeurs, cités en référence) ; détail dans
  [LICENSE-DATA.md](LICENSE-DATA.md).
- Drapeaux : [Twemoji](https://github.com/twitter/twemoji) (© Twitter, Inc. et contributeurs, CC BY 4.0). Polices :
  [Archivo](https://github.com/Omnibus-Type/Archivo), [Inter](https://github.com/rsms/inter) et
  [Righteous](https://fonts.google.com/specimen/Righteous) (SIL Open Font License 1.1).
- Tests d'accessibilité : [axe-core](https://github.com/dequelabs/axe-core) (© Deque Systems, MPL 2.0), copié dans `tests/browser/axe.min.js`, non publié avec le site.
