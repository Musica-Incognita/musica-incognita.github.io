# Rankings: coverage and leads

*English · [Français](rankings-wanted.fr.md)*

Working document: families and languages still poorly covered by the rankings, and lists to examine. The rules for
choosing a list (access, source, size, weight) and the procedure for adding one are in `docs/data.md` (“Adding a
ranking”). The history of searches and additions is in git.

## Coverage by family

Share of the displayed albums that appear in at least one ranking, by family (family = that of the artist's first
subgenre), as of 2026-12-16 (26 rankings; aggregate ranking: 1,000 albums, 996 of them attached to an artist
page):

| Family | Artists | Albums | Ranked albums | Share | In the aggregate ranking |
|---|---|---|---|---|---|
| Eastern Europe & Balkans | 253 | 299 | 0 | 0% | 0 |
| Classical music | 69 | 98 | 0 | 0% | 0 |
| Middle East, Maghreb & Asia | 332 | 377 | 5 | 1% | 0 |
| Drum & bass | 88 | 125 | 3 | 2% | 0 |
| French chanson & Pop | 113 | 209 | 11 | 5% | 7 |
| Africa | 159 | 219 | 17 | 8% | 5 |
| Asian pop | 341 | 454 | 56 | 12% | 3 |
| Blues | 97 | 150 | 21 | 14% | 7 |
| Western & Northern Europe | 308 | 357 | 65 | 18% | 0 |
| Bass music | 85 | 117 | 22 | 19% | 9 |
| Modern classical, Experimental & Soundtracks | 168 | 276 | 56 | 20% | 15 |
| Metal | 376 | 581 | 141 | 24% | 19 |
| Hard rock, Heavy metal & Grunge | 169 | 304 | 75 | 25% | 24 |
| Latin America | 335 | 508 | 142 | 28% | 23 |
| Electronic | 385 | 590 | 167 | 28% | 53 |
| Jazz | 293 | 508 | 145 | 29% | 32 |
| Soul & Funk | 204 | 370 | 106 | 29% | 60 |
| Reggae & Caribbean | 146 | 205 | 64 | 31% | 10 |
| Pop | 399 | 693 | 224 | 32% | 127 |
| Hip-Hop, Rap, R&B | 572 | 871 | 292 | 34% | 146 |
| Punk | 341 | 520 | 200 | 38% | 106 |
| Rock | 491 | 985 | 426 | 43% | 260 |
| Country & Folk | 312 | 507 | 223 | 44% | 90 |

To compute this table again: read `data/db.json` (after `build.py`), count by family the albums that have a
`c` field (rankings), and the albums of `charts.albums` by their artist's family.

## Open leads

- **Korea and Taiwan** (Asian pop): Kyunghyang Shinmun & Gaseum Network, *한국대중음악 100대
  명반* (2007, Wikipedia ko); *台灣流行音樂百張最佳專輯* 1975-1993 and 1993-2005 (Wikipedia zh). Postponed: the database
  writes these artists and titles in romanised form (“Sanullim”, “Lo Ta-yu”), the source in hangul or Chinese;
  a table of about 300 matching names and titles is needed first. Calls ready to use:
  `wp_table("ko", …, ("pos", None, None, "artist", "album", "year"))` (tie at 69th place: shift the next one to
  70th); `wp_table("zh", …, ("pos", "album", "artist", None, "year"), section=…)` with the sections
  “1975-1993台灣流行音樂百張最佳專輯” and “1993-2005台灣流行音樂百張最佳專輯”.
- **French-language rap**: no acceptable list found (searches of 2026-12-12: Abcdr du Son, Booska-P, Mouv', Les
  Inrocks, Télérama, Rolling Stone France, Quebec and Belgian press). That leaves print: special issues, books by
  Mehdi Maïzi (*Rap français : une exploration en 100 albums*, not numbered). See “Rejected”.
- **French chanson & Pop**: nothing verified. Leads: Télérama archives, special issues of Rolling Stone France,
  Le Devoir and La Presse (Quebec). The list “Les Inrocks 100 Greatest French Albums (2017)” exists only on
  BestEverAlbums, created by a user.
- **Classical music**: no acceptable list found (2026-12-12). Magazines rank recordings (a work by a performer), whereas
  our artist pages are the composers', with albums dated by composition: only a list of **works** ranked by critics (at
  least 50) would do. See “Rejected”.
- **Latin America**: Ara (Catalonia), *Los 600 mejores discos latinoamericanos* (1920-2022, readable): check
  that it is a numbered ranking and not a selection by decade.
- **Drum & bass**: no album list from a recognised publication found (only lists of tracks or by users).
- **Blues**: the reference lists (Q and MOJO 2005, DownBeat 2003) are not online.
- **Arab world**: no all-time album ranking found.
- **Africa**: leads: Songlines, The Guardian, RFI Musique, Jeune Afrique.
- **Lists of fewer than 50 albums**, to be reconsidered if the size rule changes: Rolling Stone, *The 30 Greatest EDM
  Albums* (2012); Rolling Stone en Español, *25 grandes discos del metal iberoamericano* (2024).
- **Pages to find again**: Rolling Stone Japan (100 Greatest Japanese Rock Albums), Rolling Stone Deutschland (50
  besten deutschen Alben), Afisha (100 post-Soviet albums), already used for the seeds.

## Rejected

| List | Reason |
|---|---|
| Mixmag, *The 50 most influential dance music albums* (2018) | Refuses access (403) |
| Fnac L'Éclaireur, *Les 100 meilleurs albums du rap français* | A retailer, not a publication |
| Abcdr du Son, *Les 100 classiques du rap français* (2009) | Ranks tracks, and voted by internet users |
| *Top 100 des albums rap français* by Yaniss (Le Rap en mieux, 2023) | A video maker's choice, on video; the Abcdr only presents it |
| BBC Music Magazine, *The 50 greatest recordings of all time* (2012) | Recordings; the magazine's page now ranks only 31 |
| BBC Music Magazine, best symphonies (21) and operas (20) | Works ranked by conductors and singers, but fewer than 50 |
| The Guardian, *The best classical music works of the 21st century* (2019) | 25 works |
| Ivan Hewett (The Telegraph, republished by Yahoo), *The 100 greatest classical music pieces* (2020) | Grouped by theme, without a ranking |
| Gramophone, *250 greatest recordings* | Refuses access (403); recordings |
| Classic FM, *100 Classical Music Recordings You Must Own* | Alphabetical order of composers |
| OkayAfrica, *The 100 Best African Albums* | Readers' poll |
| Metal Hammer, *The 50 Best Metal Albums of the 2010s* | Readers' poll (removed in v3) |
| Hürriyet Kelebek, *Türkiye'nin En İyi 100 Albümü* | Wikipedia (tr) gives only the first 10 |
| Rolling Stone Argentina, *Los 100 mejores discos del rock nacional* | Wikipedia gives only the first 20 (en) or 10 (es) |
| The Wire, *100 Records That Set the World on Fire* | Alphabetical list, without a ranking |

## Search method

Web searches by family and by language, then a single request per page with the `charts.py` agent, without getting around
anything: a page that refuses access is recorded as such and excluded. Wikipedia limits requests made close together
(429 response after about ten search calls): space the calls out.
