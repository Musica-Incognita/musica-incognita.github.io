# Gabarits de pages

Chaque adresse a sa page HTML (`/a/<artiste>/`…, générée depuis le même gabarit, avec son titre et son aperçu de
lien), mais l'interface est une seule application : le contenu de `<main>` change selon l'adresse, sans recharger.
Les titres ci-dessous donnent la route interne (`#/…`) ; l'adresse visible est le chemin correspondant : `/f/rock/`, etc. Chaque page se termine par le pied
de page. Si des filtres sont actifs, le bandeau « Filtres actifs » s'affiche en tête de toutes les pages.

La couleur de la page (`--fc`, `--fs`, `--tint`) est celle de la famille concernée : la famille elle-même, celle du
sous-genre, ou celle du premier sous-genre de l'artiste. L'accueil et le classement utilisent la teinte par défaut (45°).

## Accueil `#/`
1. Bandeau d'accueil `.hero` : titre « Écoute ce que tu ne connais pas encore. », introduction, note, quatre chiffres
   clés, filet arc-en-ciel.
2. Mur des familles : trois colonnes fixes de sept cartes `.portal`, chacune dans sa couleur.

Capture : [web-accueil.png](captures/web-accueil.png), [web-accueil-sombre.png](captures/web-accueil-sombre.png),
[mobile-accueil.png](captures/mobile-accueil.png).

## Recherche filtrée (accueil avec filtres)
1. Titre « Recherche filtrée » et résumé des filtres avec le nombre d'artistes.
2. Pour chaque sous-genre concerné : `h3` (sous-genre · famille) puis tableau d'artistes.

Capture : [web-filtres.png](captures/web-filtres.png).

## Famille `#/f/<famille>`
1. Bandeau `.ph` : fil d'Ariane, nom, « Portail · N sous-genres · N artistes ».
2. Chapeau coupé à deux lignes : liste des sous-genres.
3. « Artistes les plus populaires » : tableau des 25 premiers, colonne Sous-genre.
4. « Albums les plus cités par la critique » : liste numérotée de 10 albums avec badges de classement.
5. « Sous-genres » : tableau (sous-genre, période, description, artistes clés).

Capture : [web-famille.png](captures/web-famille.png).

## Sous-genre `#/g/<sous-genre>`
1. Bandeau `.ph` : fil d'Ariane, nom, « Sous-genre · famille ».
2. Infobox : famille, période, origines (3 pays), nombre d'artistes, composition, sous-genres voisins.
3. Chapeau : nom en gras, période, description.
4. « Discographie de base » : introduction `.hat` et liste numérotée de 8 albums (un par artiste).
5. « Artistes incontournables » : tableau d'artistes (avec « N/M avec les filtres » si besoin).
6. « Voir aussi » : les autres sous-genres de la famille.

Capture : [web-sous-genre.png](captures/web-sous-genre.png), [mobile-sous-genre.png](captures/mobile-sous-genre.png).

## Artiste `#/a/<artiste>`
1. Bandeau `.ph` : fil d'Ariane (accueil › famille › sous-genre › artiste), nom, « Fiche artiste ».
2. Infobox : informations générales (origine, type, composition, actif depuis / naissance, genres, famille).
3. Chapeau : « X est un groupe (pays), figure de la scène … ».
4. « Par où commencer » : liste numérotée des albums (1 à 5 selon la discographie et les classements ; tous ceux du classement agrégé, jusqu'à 8).
5. « Artistes proches » puis « Même scène » : listes en ligne de pastilles.

Capture : [web-artiste.png](captures/web-artiste.png), [web-artiste-sombre.png](captures/web-artiste-sombre.png),
[mobile-artiste.png](captures/mobile-artiste.png).

## Classement agrégé `#/classements`
1. Bandeau `.ph` : fil d'Ariane, « Classement agrégé des albums », phrase listant les classements utilisés.
2. Tableau `table.rk` : rang, album (titre, année, liens d'écoute), artiste, positions dans les classements.
3. Bouton « Afficher les 100 suivants » et compteur.

Aucune note ni explication du calcul sur cette page, par choix éditorial.

Capture : [web-classement.png](captures/web-classement.png), [mobile-classement.png](captures/mobile-classement.png).

## À propos `#/a-propos`
1. Bandeau `.ph` : fil d'Ariane, « À propos », « Sources, licences et mise à jour ».
2. Paragraphe `p.lead` présentant le projet (chiffres tirés de la base).
3. Tableaux `table.wt` : sources (MusicBrainz, Wikipédia, gueuleuses.com, liens d'écoute), classements d'albums (lien
   vers chaque liste, adresse dans `CHART_URL` de `scripts/build.py`), licences.
4. Mise à jour : date des données (`stats.updated`, calculée par `data_date()` dans `build.py`) et lien vers le dépôt.

Liens vers cette page : bas de la colonne des filtres (`#about`, lien-bouton `.all`) et note du bandeau d'accueil. Sous le lien de la colonne : numéro de version `.ver` (`#ver`, petit texte atténué « Version x.y.z » : `stats.version`, calculé par `site_version()` dans `build.py` à partir des tags git). Pas
d'explication du calcul du classement ici non plus.

## API `#/api` (`/api/`)
1. Bandeau `.ph` : fil d'Ariane, « API », « Les données du site en JSON, en lecture seule ».
2. Paragraphe `p.lead` : adresse de base et chiffres tirés de la base.
3. Tableaux `table.wt` : adresses (liens vers un exemple de chaque fichier, en `code`), champs principaux.
4. Exemples en blocs `pre.code` (curl, `fetch`), puis règles en liste (GET seulement, CORS, mise à jour, version,
   licence, lien vers `docs/api.md`).

La page est servie sur `/api/`, à côté des fichiers JSON (`_site/api/index.html`, écrite par `pages()`). Lien depuis
« À propos » (paragraphe Mise à jour).

## Page introuvable
- Ancien lien `#/a/…` vers un identifiant absent de la base : message `.empty` « Page introuvable. » et lien de retour à l'accueil.
- Adresse inexistante sur le serveur : `404.html` de GitHub Pages (source `src/404.html`, écrite dans `_site/` par `build.py`, chemins
  absolus), avec l'en-tête réduit au titre, un bandeau `.ph` bilingue, un bouton `.btn.solid` vers l'accueil et le
  pied de page.
