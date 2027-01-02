# Classements : couverture et pistes

*[English](../rankings-wanted.md) · Français*

Document de travail : familles et langues encore peu couvertes par les classements, et listes à examiner. Les règles
de choix d'une liste (accès, source, taille, poids) et la procédure d'ajout sont dans `docs/fr/data.md` (« Ajouter un
classement »). L'historique des recherches et des intégrations reste dans git.

## Couverture par famille

Part des albums affichés qui figurent dans au moins un classement, par famille (famille = celle du premier
sous-genre de l'artiste), au 2027-01-02 (26 classements ; classement agrégé : 1 000 albums, tous rattachés à une
fiche) :

| Famille | Artistes | Albums | Albums classés | Part | Dans le classement agrégé |
|---|---|---|---|---|---|
| Europe de l'Est & Balkans | 308 | 388 | 0 | 0 % | 0 |
| Moyen-Orient, Maghreb & Asie | 338 | 386 | 5 | 1 % | 0 |
| Chanson & Pop francophone | 237 | 431 | 11 | 3 % | 7 |
| Afrique | 217 | 295 | 17 | 6 % | 5 |
| Drum & bass, Bass music | 233 | 335 | 25 | 7 % | 9 |
| Pop asiatique | 419 | 583 | 56 | 10 % | 3 |
| Blues | 111 | 173 | 21 | 12 % | 7 |
| House, Techno & Dance | 423 | 618 | 79 | 13 % | 20 |
| Metal | 490 | 796 | 127 | 16 % | 14 |
| Europe de l'Ouest & du Nord | 313 | 368 | 65 | 18 % | 0 |
| Hard rock, Heavy metal & Grunge | 278 | 497 | 89 | 18 % | 29 |
| Électronique | 285 | 483 | 90 | 19 % | 35 |
| Expérimental & BO | 152 | 256 | 56 | 22 % | 15 |
| Amérique latine | 404 | 614 | 142 | 23 % | 23 |
| Punk | 536 | 857 | 200 | 23 % | 107 |
| Reggae & Caraïbes | 163 | 234 | 64 | 27 % | 10 |
| Pop | 453 | 817 | 224 | 27 % | 126 |
| Soul & Funk | 209 | 378 | 106 | 28 % | 60 |
| Jazz | 297 | 512 | 144 | 28 % | 33 |
| Hip-Hop, Rap, R&B | 576 | 872 | 291 | 33 % | 146 |
| Country & Folk | 343 | 565 | 221 | 39 % | 91 |
| Rock | 542 | 1085 | 426 | 39 % | 260 |

Pour recalculer ce tableau : lire `data/db.json` (après `build.py`), compter par famille les albums qui ont un
champ `c` (classements), et les albums de `charts.albums` par famille de leur artiste.

## Pistes ouvertes

- **Corée et Taïwan** (Pop asiatique) : Kyunghyang Shinmun & Gaseum Network, *한국대중음악 100대
  명반* (2007, Wikipédia ko) ; *台灣流行音樂百張最佳專輯* 1975-1993 et 1993-2005 (Wikipédia zh). Reportées : la base
  écrit ces artistes et ces titres en romanisation (« Sanullim », « Lo Ta-yu »), la source en hangul ou en chinois ;
  il faut d'abord une table de correspondance d'environ 300 noms et titres. Appels prêts :
  `wp_table("ko", …, ("pos", None, None, "artist", "album", "year"))` (ex æquo au 69e rang : décaler le suivant au
  70e) ; `wp_table("zh", …, ("pos", "album", "artist", None, "year"), section=…)` avec les sections
  « 1975-1993台灣流行音樂百張最佳專輯 » et « 1993-2005台灣流行音樂百張最佳專輯 ».
- **Rap francophone** : aucune liste recevable trouvée (recherches du 2026-12-12 : Abcdr du Son, Booska-P, Mouv', Les
  Inrocks, Télérama, Rolling Stone France, presse québécoise et belge). Reste le papier : hors-séries, livres de
  Mehdi Maïzi (*Rap français : une exploration en 100 albums*, non numéroté). Voir « Écartées ».
- **Chanson & Pop francophone** : rien de vérifié. Pistes : archives de Télérama, hors-séries de Rolling Stone France,
  Le Devoir et La Presse (Québec). La liste « Les Inrocks 100 Greatest French Albums (2017) » n'existe que sur
  BestEverAlbums, créée par un utilisateur.
- **Amérique latine** : Ara (Catalogne), *Los 600 mejores discos latinoamericanos* (1920-2022, lisible) : vérifier
  qu'il s'agit d'un classement numéroté et non d'une sélection par décennie.
- **Drum & bass** : aucune liste d'albums de média reconnu trouvée (seulement des listes de morceaux ou d'utilisateurs).
- **Blues** : les listes de référence (Q et MOJO 2005, DownBeat 2003) ne sont pas en ligne.
- **Monde arabe** : pas de classement d'albums de tous les temps trouvé.
- **Afrique** : pistes Songlines, The Guardian, RFI Musique, Jeune Afrique.
- **Listes de moins de 50 albums**, à reconsidérer si la règle de taille change : Rolling Stone, *The 30 Greatest EDM
  Albums* (2012) ; Rolling Stone en Español, *25 grandes discos del metal iberoamericano* (2024).
- **Pages à retrouver** : Rolling Stone Japan (100 Greatest Japanese Rock Albums), Rolling Stone Deutschland (50
  besten deutschen Alben), Afisha (100 albums post-soviétiques), déjà utilisées pour les seeds.

## Écartées

| Liste | Raison |
|---|---|
| Mixmag, *The 50 most influential dance music albums* (2018) | Refuse l'accès (403) |
| Fnac L'Éclaireur, *Les 100 meilleurs albums du rap français* | Enseigne, pas un média |
| Abcdr du Son, *Les 100 classiques du rap français* (2009) | Classe des morceaux, et vote des internautes |
| *Top 100 des albums rap français* de Yaniss (Le Rap en mieux, 2023) | Choix d'un vidéaste, en vidéo ; l'Abcdr ne fait que le présenter |
| BBC Music Magazine, *The 50 greatest recordings of all time* (2012) | Enregistrements ; la page de la revue n'en classe plus que 31 |
| BBC Music Magazine, meilleures symphonies (21) et opéras (20) | Œuvres classées par des chefs et des chanteurs, mais moins de 50 |
| The Guardian, *The best classical music works of the 21st century* (2019) | 25 œuvres |
| Ivan Hewett (The Telegraph, repris par Yahoo), *The 100 greatest classical music pieces* (2020) | Rangées par thème, sans classement |
| Gramophone, *250 greatest recordings* | Refuse l'accès (403) ; enregistrements |
| Classic FM, *100 Classical Music Recordings You Must Own* | Ordre alphabétique des compositeurs |
| OkayAfrica, *The 100 Best African Albums* | Vote des lecteurs |
| Metal Hammer, *The 50 Best Metal Albums of the 2010s* | Vote des lecteurs (retirée en v3) |
| Hürriyet Kelebek, *Türkiye'nin En İyi 100 Albümü* | Wikipédia (tr) n'en donne que les 10 premiers |
| Rolling Stone Argentina, *Los 100 mejores discos del rock nacional* | Wikipédia n'en donne que les 20 (en) ou 10 (es) premiers |
| The Wire, *100 Records That Set the World on Fire* | Liste alphabétique, sans classement |

## Méthode de recherche

Recherches web par famille et par langue, puis une seule requête par page avec l'agent de `charts.py`, sans
contournement : une page qui refuse l'accès est notée comme telle et exclue. Wikipédia limite les requêtes
rapprochées (réponse 429 après une dizaine d'appels de recherche) : espacer les appels.
