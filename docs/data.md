# The data behind Musica Incognita

*English · [Français](fr/data.md)*

Maintenance manual for the database: where the data comes from, how to write it, how to check it. For the interface,
see [design-system/](design-system/); for using the site, the [README](../README.md).

## Contents

- [Build chain](#build-chain)
- [Sources](#sources)
- [Seed format](#seed-format)
- [Conventions](#conventions)
- [Where the artists come from](#where-the-artists-come-from)
- [Supporting files](#supporting-files)
- [Display rules](#display-rules)
- [Aggregate ranking](#aggregate-ranking)
- [Check reports](#check-reports)
- [Procedures](#procedures)

## Build chain

```
data/seeds/*.txt ─┐
data/i18n/en.json ┤
rankings ─────────┼─ charts.py ─→ data/cache/charts.json ────────┐
MusicBrainz ──────┴─ enrich.py ─→ data/cache/*.json, raw/*.json ─┴─ build.py ─→ data/db.json + _site/
```

| Command | Effect |
|---|---|
| `python3 scripts/make.py data [stages]` | `charts.py` (rankings), `build.py`, `enrich.py` (MusicBrainz), then `build.py` again. Long, needs the network |
| `python3 scripts/make.py site` | `build.py` alone: a few seconds, no network |
| `python3 scripts/make.py check` | builds and checks (see [Check reports](#check-reports)) |

- `charts.py` only downloads and reads the lists; `build.py` attaches their entries to the artist pages. `enrich.py`
  reads those attachments in `data/db.json` to choose which artists to check: hence a build before it.
- `enrich.py` is incremental (cache in `data/cache/raw/`): it can be stopped and started again. Stages: `mb` (artists),
  `mbrg` (albums), `export`, `mbdisc` (size of discographies, after `export`, whose result it reads), `life` (end dates, after `export`; oldest artists first; `--refresh-life life` asks again for those without an end date). Example: `python3 scripts/make.py data mb mbrg export mbdisc`. Caches are written atomically:
  stopping in the middle of a write does not corrupt them. A network failure (lost connection, repeated 503s) is never cached:
  the entry is requested again on the next run. `--retry-empty` also requests again the empty searches and member lists already cached
  (`python3 scripts/enrich.py --retry-empty mb mbrg export mbdisc`). `charts.py` stops without writing anything if a list has fewer than 90%
  of the expected entries (`size` in `data/chart-lists.json`), unless `--force` is given.
- Identification (`choose()` in `enrich.py`): among the namesakes found by the search, the one whose discography
  contains albums from the seed. Otherwise (discography not requested), the one MusicBrainz scores highest among the
  first three plausible candidates (country of the seed, or unknown), with an 8-point bonus for the seed's country
  (`COUNTRY_BONUS`): a namesake from the same country does not win against a clear gap. A candidate with no country and
  no matching album is not kept if a namesake from another country scores higher: the name is ambiguous and the artist is
  left unidentified (then add `[groupe]` or `[solo]` in the seeds). The choice is recomputed without the network:
  `python3 scripts/enrich.py export`. A namesake these rules cannot settle (artist missing from the results, name
  written in another alphabet on MusicBrainz) is fixed with `"mbid"` in `data/overrides.json`.
- Matching an album (`match_album()`): identical title (parentheses ignored), otherwise one title contained in the other
  (subtitle, artist's name) within 2 years of the seed's year. An album is preferred to an EP or a single with the same
  title; an EP only ranks equally if the seed says so (`EP`), and for an album in the seed, a single or an EP more than a year away from its year is rejected (title track, reissue). Remixes and other versions
  (“remix”, “remodel”, “edit”, “version”…) are rejected unless the seed names them. An unmatched album is listed in
  `verification-report.tsv` (`ALBUM?`).
- Variables: `MB_GAP` (seconds between two MusicBrainz requests, 1.6 by default); `MB_SCOPE=all` to check every
  discography. By default, only the niche scenes (`RISKY_SUBS` in `enrich.py`) are checked.
  `MB_SCOPE=all` takes several hours of requests: run it only on purpose.
- The ranking pages downloaded by `charts.py` (`data/cache/raw/charts/`) stay out of the repository: they are copies of
  third-party sites, downloaded again if needed.
- `data/db.json` (full database) is generated and stays out of the repository; the page receives a compact version of it (`assets/db.js`).

## Sources

| Source | Role |
|---|---|
| Editorial selection (`data/seeds/*.txt`) | Families, subgenres, artists, albums to start with, links between artists, country, composition |
| [MusicBrainz](https://musicbrainz.org) (CC0) | Identification of artists, existence and year of albums, check of country and gender, years of formation and end (bands) or of birth and death (solo artists), number of studio albums |
| Rolling Stone 500 (2020), 2000s (2011), 21st century (2025) | Album positions: ★ badges and aggregate ranking |
| Pitchfork: 1960s, 70s, 80s, 90s, 2000s, 2010s | Same |
| NME 500 (2013), Paste 300 (2024), Apple Music 100 (2024) | Same |
| Rolling Stone Metal 100 (2017) and Hip-hop 200 (2022); Metal Hammer: 21st century (100) | Same, with a reduced weight (genre rankings) |
| Wikipedia, *List of best-selling albums* | “Best sellers” badge and aggregate ranking (like an all-genre ranking) |
| [gueuleuses.com](https://gueuleuses.com/) | Metal and punk bands whose female singers use harsh vocals (a selection of the best known) |
| Wikipedia categories, MusicBrainz | Non-binary artists (code `nb`) |
| National rankings (2026-12): Rolling Stone Deutschland, Argentina, Brasil, Japan and Italia; El País (top 10); Kyunghyang Shinmun & Gaseum Network (Korea); Afisha Daily (post-Soviet countries) | Finding missing artists in non-English-speaking scenes (sources: [Where the artists come from](#where-the-artists-come-from)). No badge and no place in the aggregate ranking |
| National rankings, second series (2026-12): 台灣流行音樂200最佳專輯 (Taiwan); Rolling Stone Indonesia; Rolling Stone Chile and Nación Rock; Rolling Stone en Español (Colombia); Hürriyet Kelebek (Turkey); Telex and HVG (Hungary); Lust for Life (Netherlands); Espreso (Ukraine); Mr & Mrs 55 and Film Companion (Bollywood); failing that, BestEverAlbums country rankings, completed by an editorial selection | Same for twenty other languages |
| Female and non-binary artists (2026-12): DigitalDreamDoor (200 Best Albums by Female Artists); The FADER (150 More Great Albums Made by Women); Autostraddle, WhatCulture and Stacker (queer, trans and non-binary artists); LatFem and Ruidosa; Billboard (50 Best Female Latin Pop Artists) | Artists missing from the database |

Only the artist, title, year and position are taken from the rankings. The source is named on every badge and, with a
link to every list (`url` in `data/chart-lists.json`), on the site's “About” page.
ListenBrainz (popularity, similar artists) is not used: it requires a personal token.
RateYourMusic could not be used: the site blocks all automated access (do not try to get around a block).

## Seed format

One file per family, `data/seeds/NN_<family>.txt` (`01_rock.txt` … `22_experimental-soundtracks.txt`, named after the id), in the order of the
families; `00_families.txt` sets that order (place on the home page, colour) and each family's English id. Files are read in alphabetical order.
The order of the `##` blocks in a file is the order of the family's subgenres on the site (by lineage and by period; on the home page cards, by number of artists); the
order of the lines in a block is the order of its artists (definitions and `@` references mixed). The seeds are written in
French. Example:

```
# FAMILY Drum & bass, Bass music
## Jungle | 1992-1997 | Description courte du sous-genre.
Goldie | GB | | Timeless (1995); Saturnz Return (1998) > Rufige Kru, A Guy Called Gerald
DJ Rap | GB | f | Learning Curve (1999)
The Hold Steady | US | | * groupe
Burial | GB | | Untrue (2007) [solo]
@A Guy Called Gerald : Black Secret Technology
LTJ Bukem
```

| Line | Meaning |
|---|---|
| `# FAMILY Name \| id` | Declares a family and its English id (address `/family/<id>/`, colour, preview image), in `00_families.txt` |
| `# FAMILY Name` | Opens a family already declared (or creates it, with an id derived from the name) |
| `## Name \| id \| period \| description` | Opens a subgenre. The id, in English (slug of the English name), makes the address `/subgenre/<id>/` and the translation key; period and description may be left empty. A `## Name` already defined in the same family adds to the existing subgenre |
| `Artist \| country \| composition \| albums > related` | Defines an artist in the current subgenre |
| `@Artist` or `Artist` alone | Adds an artist already defined elsewhere to the current subgenre |
| `@Artist : Album` | Same, naming the album to highlight in this subgenre |
| `# anything else` | Comment |

Fields of an artist line:

- **country**: two-letter ISO code (`GB`, `FR`, `JP`…), or several separated by commas (`GB, LK`), the main one first.
  - Main country: the one the artist is first associated with, usually that of their scene (Handel: Germany, despite his career in London). It always comes first.
  - Other countries: a proven origin or double culture that matters in their life or their music (M.I.A., Manu Chao),
    confirmed by an independent source. Wikidata only suggests candidates: it mixes origin, late naturalisation and honorary passports.
  - Left out: a mere place of residence, a late or tax-related naturalisation, a country that no longer exists.
  - Band: the country where it was formed and made its career, not those of its members' passports. A second country only if it
    was founded by musicians from several countries and that is its identity (Heilung, Lamomali), if it made a major part of
    its work in two countries (Bee Gees), or if a lasting change of line-up made it binational for its major records.
    A single member, even a legendary one, is not enough: Mayhem stays Norwegian, despite Dead (Sweden) and Attila Csihar (Hungary).
    When in doubt: would someone who filters on this country expect to find the band?
  - Born in another country: it counts if a parent comes from there or if the artist began their music there (Rezz: Ukraine; Cheikh Lô: Burkina Faso),
    not if their parents were only passing through (Joe Strummer, Femi Kuti).
  - Two countries, three as an exception. They are all shown, in this order, wherever the artist appears with their origin; the country filter and the map count the artist in each.
- **composition** (who the artist is: woman, man, mixed band…): see [Conventions](#conventions).
- **never a single**: an album is a studio album, a live album, an EP, a compilation or a soundtrack. For an artist
  known for a single, use the album or EP that contains it, otherwise a compilation by the artist; a title MusicBrainz
  classes as a single is reported in `build-warnings.txt`, and a test rejects `single` in the seeds. If no record by the
  artist contains the track: another EP or album by the artist, or a various-artists compilation if there is none.
- **albums**: `Title (year)` or `Title (year, compil|live|EP|BO)` (`BO`: soundtrack), separated by `;`, in recommended
  order. `* solo` or `* groupe` instead of albums: an artist added from a ranking, whose albums come from the rankings.
  The title identifies the album everywhere (rankings, MusicBrainz, API): two albums by one artist have distinct titles,
  with a detail in parentheses if needed, which rankings and MusicBrainz ignore (“Weezer (Blue Album) (1994); Weezer
  (Green Album) (2001)”, “Peter Gabriel (III) (1980)”). A repeated title is reported in `build-warnings.txt`.
- **Straight apostrophe** (`'`) in names and titles; `build.py` straightens those of the rankings.
- **`> related`**: related artists, separated by commas (editorial links, shown on the artist page). Do not repeat a link
  that is found automatically (band and member, family, marriage).
- **`[groupe]` or `[solo]`** at the end of a line: band or solo artist. It takes precedence over MusicBrainz; a
  disagreement is reported in `build-warnings.txt` (often a namesake: see `"mbid"` in `data/overrides.json`). The type of
  a `* solo` or `* groupe` line, guessed when the artist was added from a ranking, is only a fallback when MusicBrainz
  does not give one.

The id (and the address `/artist/<id>/`) is derived from the name: “The Beatles” → `the-beatles`. A name with no Latin
letter or digit gets an id chosen in `ARTIST_IDS` (`build.py`: “!!!” → `chk-chk-chk`; also for an address already
published that must be kept: “The La's” → `the-las`); otherwise `build.py` reports it. An artist defined twice is reported,
and the second line becomes a plain reference. An artist spelled in two ways (“&” or “and”, article “The”) is also
reported: keep one line and turn the others into `@Artist` references (the address of the page that disappears is not
redirected).

An artist is defined once, in their main subgenre (the first on their page); their other subgenres cite them with
`@Artist`, in their own family. The old `# MOVE` and `# ORDER` directives are gone (2026-12): `build-warnings.txt` reports
them.

## Conventions

- **Composition** (`comp` field; same codes in the address filter, `comp=f,fx`, with `u` for “not verified”):
  - `f`: woman, or all-female band;
  - `fx`: mixed band with at least one woman among its permanent members;
  - `nb`: non-binary person, only on a clear public statement by the artist; when in doubt, change nothing and
    report it;
  - `m`: man, or all-male band, only if verified (for a band: the gender of all its permanent members is
    known);
  - empty: composition not verified (“Not verified” filter), never “male by default”. At build time, a person whom
    MusicBrainz lists as male becomes `m` (`composition()` in `build.py`) if the identification is certain: an album from
    the seeds found on MusicBrainz, an id set by hand (`overrides.json`), or, when the discography was never requested,
    the same country in the seeds and on MusicBrainz (since version 3: a discography that was requested without any
    matching album leaves the artist unverified, as it may be a namesake). A person still unverified gets `m` or `f` from
    the sex or gender of their Wikidata item (P21: man, woman, including trans), if that item is certain: linked by a
    certain MusicBrainz id or by the seed's country, or found by the title of its article (see “Sources”). Any other value
    (non-binary, genderqueer…) is only reported in `build-warnings.txt`. A band stays unverified until the seeds say `m`
    or `fx`.
  Only official, lasting members count: a backing singer, a guest or a touring musician does not turn a male band into a
  mixed one (Pink Floyd is `m`). A collective whose members change often, with men and women depending on the album, is
  `fx`.
  A band known to have at least one woman and one man is `fx`. A trans woman is coded `f`, a trans man `m`. The artist is
  classified, not the character: a virtual band by its real members (Gorillaz), a drag artist by their own gender (Verka
  Serduchka, Big Freedia).
- **Broad rather than deep**: the site exists to discover subgenres. It covers as many subgenres and countries as
  possible, without going very deep into each one: **10 to 15 artists** per subgenre is the right size, with 2 or 3 albums
  each. 20 to 25 can be justified for a major genre, but must stay the exception; a small scene with 5 good artists
  deserves its subgenre. A name such as “Pop & rock of <country>” is a country, not a style: as soon as it grows, look for
  the real scenes in it (period, movement, language, style) and split it, rather than cutting artists.
- **25 artists at most per subgenre** (the user's rule, since version 4.3.6; 29 from 3.4.0 to 4.3.5): a ceiling, not a target. A subgenre that reaches 26 artists is either reduced to its major artists (by limiting what is taken from
  a ranking or a list: `keep_top`, `keep_albums`), or split (by period, by scene, by style). The limit is `SUB_LIMIT` in
  `build.py`; `check.py` fails if a subgenre reaches it. An artist cited with `@` counts in each of their subgenres.
- **At least 5 artists per subgenre** (the user's rule, since version 4.0.0; `SUB_MIN` in `build.py`, checked by `check.py`): a
  subgenre that falls below finds artists who really belong to the scene, or joins a neighbouring subgenre. Never an
  artist added only to make up the number.
- **45 subgenres at most per family** (the user's rule, since version 4.3.9, 49 since 3.5.0; `FAM_LIMIT` in `build.py`, checked by `check.py`): a
  family that reaches 46 gives subgenres to a neighbouring family, preferably a smaller one where some of their artists already are, or is split.
- **At least 10 subgenres and 100 artists per family** (the user's rule, since version 4.3.8; `FAM_MIN` and `FAM_MIN_ARTISTS` in
  `build.py`, checked by `check.py`; an artist of several subgenres counts once): a smaller family is filled out, or joins a neighbouring one.
- **Adding or removing an artist**: five questions, on the database as it is that day. When in doubt: do not add, and
  remove only if room is needed.
  1. Does the subgenre have room (beyond 15 artists, a good reason is needed), and does the artist bring something it lacks (country, period, style, women)?
  2. How important are they to the scene (place in the rankings, founding role)?
  3. How well known are they (number of Wikipedia languages of their Wikidata item)?
  4. Are they linked to artists already present (band, members, family), or already represented by their band?
  5. Is it worth it for someone discovering the scene?
- **Artists added from rankings**: `* solo` / `* groupe` albums, placed in existing subgenres where possible.
- **Translations**: every new subgenre, family or ranking has its translation in each `data/i18n/<code>.json`
  (languages: `docs/languages.md`).
- **Seeds in French** (subgenre names, descriptions); the English comes from `en.json`.

## Where the artists come from

The seeds were first written in waves of additions, one file per wave; they have been grouped by family since 2026-12
(the history is in git). The waves, in order:

- **Initial database**: ten genre files (rock, metal, electronic, drum & bass and UK bass, hip-hop, soul jazz blues, folk country pop, French-language, world, experimental and classical).
- **Iteration 2**: gaps revealed by comparison with the Rolling Stone 500 and Pitchfork rankings, and big names that had been forgotten.
- **Critics' rankings**: artists in the rankings but missing from the database, all-genre lists first, then metal and hip-hop (Rolling Stone, Metal Hammer); `*` albums taken from the rankings.
- **Harsh female vocals, trans artists, sales**: metal and punk bands whose female singers use harsh vocals (gueuleuses.com directory), trans and non-binary artists, artists from the best-selling albums (Wikipedia).
- **Requested additions**: missing artists reported by the user.
- **Grammys**: winner of Album of the Year, or at least two best-album Grammys, or two Album of the Year nominations.
- **Countries**: one artist (the best known internationally) for every country missing from the database.
- **Missing scenes**: a pass over metal, European music, rap outside France and the United States, then every family; scenes spotted in RateYourMusic's classification (consulted by hand: the site blocks automated access).
- **Classical music**: from medieval music to 20th-century modernism (moved to the classical site in version 4.0.0).
- **National rankings (2026-12)**: artists missing from the database, found in album rankings published in German, Spanish, Portuguese, Japanese, Korean, Italian and Russian, to reduce the bias of English- and French-language sources. Sources: Rolling Stone Deutschland (Die 50 besten deutschen Alben, 2010), Rolling Stone Argentina (Los 100 mejores discos del rock nacional, 2013), El País (Los 50 mejores discos españoles del último medio siglo, 2025, top 10), Rolling Stone Brasil (Os 100 maiores discos da música brasileira, 2007), Rolling Stone Japan (100 Greatest Japanese Rock Albums, 2007), Kyunghyang Shinmun & Gaseum Network (한국대중음악 100대 명반, 2007), Rolling Stone Italia (I 100 dischi italiani più belli di sempre, 2012), Afisha Daily (100 лучших постсоветских альбомов, 2022). Albums: those of the rankings.
- **National rankings, second series (2026-12)**: artists missing from the database, found in album rankings in Chinese, Indonesian, Spanish, Arabic, Turkish, Polish, Persian, Thai, Vietnamese, Swedish, Norwegian, Dutch, Flemish, Greek, Ukrainian, Danish, Hindi, Czech, Hungarian and Romanian. Sources: 台灣流行音樂200最佳專輯 (1975-1992, Taiwan), Rolling Stone Indonesia (150 Album Indonesia Terbaik, 2007), Rolling Stone Chile (Los 50 mejores discos chilenos, 2008), Nación Rock (51 mejores discos de rock chileno, 2016), Rolling Stone en Español (50 grandes álbumes colombianos del siglo XXI), Hürriyet Kelebek (Türkiye'nin en iyi 100 albümü), Telex (A 100 legfontosabb magyar lemez, 2026) and HVG (Minden idők legjobb magyar lemezei, 2014), Lust for Life (Holland Troef, 2018), Espreso (30 альбомів України, 2021), Mr & Mrs 55 (Top 30 classic Bollywood soundtracks) and Film Companion (albums of the 2010s); where no national critics' ranking was accessible (Sweden, Norway, Denmark, Belgium, Poland, Czech Republic, Romania, Greece, Mexico, Spain, Egypt, Lebanon, Morocco, Tunisia, Syria, Iraq, Iran, India, Thailand, Vietnam): BestEverAlbums country rankings, completed by an editorial selection of the major artists of those scenes. Albums: those of the rankings when they give one.
- **Female and non-binary artists (2026-12)**: artists missing from the database, found in rankings devoted to women and to queer, trans and non-binary artists. Sources: DigitalDreamDoor (200 Best Albums by Female Artists, 2025), The FADER (150 More Great Albums Made by Women, 2017), Autostraddle (50 best albums of the 2010s by queer and trans musicians), WhatCulture (10 transgender and non-binary musicians), Stacker (50 best albums by LGBTQ musicians), LatFem and Ruidosa (encuesta de discos de artistas latinoamericanas, 2021), Billboard (50 Best Female Latin Pop Artists of All Time, 2025). No French-language critics' ranking was found. NPR (Turning the Tables) and Rolling Stone (Women Who Rock) refuse automated access: not consulted. Albums: those of the rankings when they give one.
- **Genre and national rankings, third series (2026-12-11)**: artists missing from the database, cited by Rolling Stone Indonesia (150 Album Indonesia Terbaik, 2007), Rolling Stone Brasil (2007), Rolling Stone (50 Best Latin-American Rock Albums, 2023; 100 Greatest Country Albums, 2022), Jazzwise (100 Jazz Albums That Shook the World, 2006), MOJO (50 Greatest Reggae Albums, 2023), Pitchfork (50 Best IDM Albums, 2017; 50 Best Ambient Albums, 2016) and Thump (99 Greatest Dance Albums, 2015). Albums: those of the rankings. Composition: women from MusicBrainz, men inferred from MusicBrainz at build time; bands not verified.
- **European scenes (2026-12-15)**: fewer than 30 artists per subgenre, from 3.4.0 on; each removal was judged on the place in the rankings, the role in the scene, the number of Wikipedia languages and the links with the other artists. Ukrainian rock & pop, from 38 to 25 artists: Espreso's list (30 альбомів України, 2021) has no ranking, hence an editorial choice; Okean Elzy moves there from “Russian & Soviet rock”. Russian & Soviet rock, from 31 to 20: solo careers of leaders represented by their band (Boris Grebenshchikov, Leonid Fyodorov, Egor i Opizdenevshie) and the least known bands removed. Swedish pop & rock, from 37 to 24, editorial choice: no national critics' ranking could be accessed; Lars Gullin and Jan Johansson move to “European jazz & ECM”, Monica Zetterlund to “Vocal jazz”. Dutch pop & rock, from 30 to 22, editorial choice.
- **Italian rock and song (2026-12-15)**: Italian rock reduced from 36 to 25 artists, Italian song from 31 to 23. Kept: those ranked 50th or better by Rolling Stone Italia (I 100 dischi italiani più belli di sempre, 2012), plus Marlene Kuntz, Gianna Nannini, Litfiba, Skiantos and Krisma for rock, Paolo Conte, Gino Paoli, Mina, Enzo Jannacci, Antonello Venditti, Mia Martini, Piero Ciampi and Nuova Compagnia di Canto Popolare for song, by editorial choice. From this list, only artists ranked 50th or better, or cited for at least 2 albums, must now have a page (`keep_top`, `keep_albums`); the others keep their badge if they already have one.
- **Turkish pop & rock, Chilean rock (2026-12-15)**: Turkey reduced from 37 to 24 artists, with the same criteria; the jury list published by Hürriyet (100 albums, 2017) is only known for its first 10 places, hence an editorial choice for the rest (Nur Yoldaş, 10th, is kept). Chile reduced from 31 to 22: the 19 artists of this subgenre cited by Rolling Stone Chile (Los 50 mejores discos chilenos, 2008), plus Chancho en Piedra, Javiera Mena and Camila Moreno by editorial choice. The lists are only used for this selection, not for the aggregate ranking.
- **Splits for 3.4.0 (2026-12-15)**: no artist cited by a ranking leaves. Korea, 62 artists in two subgenres, becomes “Korean folk” (12), “Korean rock & blues” (15), “Korean pop & ballads (before K-pop)” (12) and “Korean indie rock (Hongdae)” (12); 11 artists removed, ranked 75th or lower with a single album in the list of Kyunghyang Shinmun & Gaseum Network (2007), or already represented by their band; Lee So-ra kept by editorial choice. “2000s indie rock” becomes “2000s North American indie rock” (26) and “2000s British indie rock” (6); Brandon Flowers and Peter Doherty, represented by their bands, removed. “Mandopop & cantopop” becomes “Mandopop” (24) and “Cantopop” (9, Faye Wong is in both); Cui Jian stays in “Chinese rock”. “Raï & North African music” becomes “Raï” (10) and “Chaâbi, Kabyle & Maghreb music” (21); Hamid El Kasri and Hasna El Becharia move to “Gnawa”. “Metalcore & mathcore” becomes “Metalcore” (23) and “Mathcore” (7); Suicide Silence and Despised Icon stay in “Deathcore” only. “2000s Scandinavian indie pop” (8) leaves “Experimental pop & 2000s indie pop” (22). Six subgenres changed name and address.
- **International genres trimmed (2026-12-15)**: only artists cited by no ranking, mostly solo careers and supergroups whose musicians are still represented by their bands. Alt-country & americana: John Butler Trio, Levon Helm, Lydia Loveless and Whiskeytown removed (27 left). Indie folk: Philip Selway and Monsters of Folk (28). Art pop: FFS and The Good, the Bad & the Queen (28). Alternative R&B: Zayn (29).
- **Pop artists added (2026-12-15)**: nine major artists missing since the split by decade, at the user's request: Robbie Williams, Take That, Savage Garden and Natalie Imbruglia (90s), Nelly Furtado and Lily Allen (2000s), Ed Sheeran (2010s), RAYE and Tate McRae (2020s). None is cited by a ranking of the site. “2010s pop” is now at 29 artists.
- **Sleep Token (2026-12-15)**: added to “Progressive metal” by the user's editorial choice; cited by no ranking of the site. Its members are masked and anonymous: composition left unverified.
- **Hard rock & Heavy metal, a family of its own (2026-12-15)**: what descends directly from 1970s hard rock (hard rock, heavy metal, glam, power, shred, doom, stoner). Thrash and everything that comes from it, sludge, death-doom and the hybrids (nu metal, metalcore, progressive…) stay in Metal, which keeps its name: “extreme metal” would be wrong for a third of it.
- **Hip-Hop, Rap, R&B, a single family (2026-12-15)**: no boundary to draw between hip-hop and rap, nor by period or country. Order of its subgenres: American hip-hop, French-language rap, rap from other countries, then R&B from new jack swing on. Neo-soul and everything before it stay in Soul & Funk.
- **Splits for 3.5.0 (2026-12-16)**: 35 catch-all subgenres, most of them “pop & rock of <country>”, become 95 scenes, by period and by style (Norway: “Norwegian-language rock” and “Norwegian indie & alternative”); some scenes cross borders (visa in Sweden and Norway, kleinkunst in the Netherlands and Flanders, rap from Eastern Europe). Artists better placed elsewhere moved: Jaga Jazzist to “Downtempo & nu jazz”, Radka Toneff and Supersilent to “European jazz & ECM”, Zeki Müren to Persian & Ottoman art music, Shonen Knife to “Japanese punk”. 12 artists cited by no ranking removed, mostly solo careers of musicians represented by their band; Jean-Louis Aubert kept at the user's request.
- **At least 5 artists per subgenre (2026-12-19)**: 46 artists added to the 21 subgenres that had 3 or 4, at the user's request: founders missing until then (Métal Urbain, Ilê Aiyê, Narciso Martínez, Louise Bennett), women (Chabuca Granda, Luzmila Carpio, Toto Bissainthe, Chiwoniso, Keiko Fuji), other countries (Denmark and Finland for neofolk, Italy for electro swing). Albums and years checked on MusicBrainz; *Para la gente* (Little Joe y la Familia, 1972), missing there, was checked on the web.
- **Western & Northern Europe, Eastern Europe & Balkans, Asian pop (2026-12-16)**: European music, 61 subgenres after the splits, is cut in two; Greece goes with the Balkans, klezmer with Eastern Europe. Asian pop gathers the pop, rock and indie of East and South-East Asia (K-pop, J-pop, Mandopop, V-pop…), taken out of Pop; traditional music and older song (enka, dangdut, luk thung) stay in Middle East, Maghreb & Asia.
- **Small scenes completed (2026-12-16)**: 126 artists added to 31 subgenres, most of them born from the splits, to bring them towards ten artists (Swedish progg from 3 to 10, Japanese folk from 3 to 11, ex-Yugoslav rock & pop from 5 to 12); chosen for their role in the scene, not from a ranking. Identity, albums and years checked on MusicBrainz; titles in other scripts are romanised and often not matched there. The Matadors (Czechoslovakia) and Liberato, not found on MusicBrainz, were not added.
- **Rock relieved of seven subgenres (2026-12-16)**: grunge and post-grunge, heirs to 1970s hard rock as much as to punk, join “Hard rock, Heavy metal & Grunge” (formerly “Hard rock & Heavy metal”); new wave goes to Punk after post-punk, industrial rock to Metal, Celtic rock to Country & Folk, piano rock and 1990s women singer-songwriters to Pop, where the other singer-songwriters already were. Jazz-rock, 60s garage rock, power pop, funk rock and zeuhl stay in Rock. Splitting Rock in two (alternative and indie apart) was considered and not retained.
- **Electronic and Hip-Hop, Rap, R&B relieved of six subgenres (2026-12-16)**: wonky & glitch hop goes to Bass music, Balkan electronic to Eastern Europe & Balkans, dark ambient and plunderphonics to Modern classical, Experimental & Soundtracks, hi-NRG to Soul & Funk after disco, eurobeat to Pop. R&B and national rap scenes stay with rap. Twee pop & C86 stays in Pop, at the user's request.
- **No more classical music on the main site (2026-12-18)**: it has its own site, under `/classical/`. Criterion: a work written by someone, then played or recorded by others, goes to the classical site; music whose album is the work (tape, drones, player piano, the author's own records) stays here. The “Classical music” family and the “Sacred music & polyphony” subgenre are removed, “Modern classical, Experimental & Soundtracks” becomes “Experimental & Soundtracks” (`experimental-soundtracks`). John Cage, Arvo Pärt, John Adams, Simeon ten Holt, Caroline Shaw, Fazıl Say and Berta Rojas move to the classical site. Minimalism stays, with the artists cited by the rankings (Reich, Riley, Glass, La Monte Young…), who are on both sites. The monks of Silos go to “New age”; Tommy Cash and Luis Alberto del Paraná y Los Paraguayos keep a place for Estonia and Paraguay, which only Arvo Pärt and Berta Rojas represented.
- **Family names**: when a name brings several styles together, each one takes a capital letter, in every language (“Country & Folk”, “Hard rock, Heavy metal & Grunge”); “Drum & bass” is a single style. Subgenre names keep a capital on the first word only.
- **Several countries (2026-12-29)**: whole database checked for 4.2.0. Candidates: Wikidata (nationality, birthplace, place of formation), MusicBrainz, the “emigrants to…” and “of … descent” categories of the English Wikipedia, and a reading of all the names. Evidence: authority files of the French and German national libraries, otherwise press, label or the Wikipedia article; no evidence, no second country. Left with one country, not to be proposed again without a new reason: Carlos Gardel, Mayhem, Main Source, My Bloody Valentine, Garbage, Rubén Blades, Nana Mouskouri, Exuma, Naftule Brandwein, Moses Sumney, Flora Purim, Joni Mitchell, Drake, Freddie Mercury, MC Solaar, Tony Allen, Helene Fischer, Zedd, Keith Urban, Róisín Murphy, Skepta, Tarkan, Étienne Daho, Nikolai Medtner, Paul Hindemith, and more generally descent alone (Frank Sinatra, Adele) or birth by chance (Diam's, Alain Souchon). Buffy Sainte-Marie is American only: she confirmed it in 2025.
- **Several countries, second pass (2026-12-31)**: about 240 candidates of the 4.2.0 check had been set aside without a decision being written down (Rezz, for example). All read again for 4.2.1, along with the Wikidata descriptions: 38 artists and 4 composers corrected. Left with one country: birth by chance (Aphex Twin, Joe Strummer, Femi Kuti, J. Cole, Robert Miles, Sebastian Bach, Phil Lynott, Ángela Aguilar, Rita Marley); childhood abroad without a parent from there (Ayra Starr, Fatoumata Diawara, Phum Viphurit, Young MC); residence, exile or late naturalisation (Tina Turner, Tiësto, Tarja, Googoosh, Khánh Ly, Yasmine Hamdan, Marty Friedman, Andrés Calamaro); births before the partition of India (Mehdi Hassan, S. D. Burman, O. P. Nayyar); Puerto Ricans whose career is not in New York (Bad Bunny, Ismael Rivera); a single foreign member (Aqua, Savages, Franz Ferdinand). Not enough evidence: Peter Kater, Linda, Kid606.
- **DJs of the DJ Mag Top 100 (2027-01-01)**: 60 artists added to Electronic, at the user's request, 58 of them from the 30 yearly lists from 1997 to 2026. It is a readers' poll: it only serves to spot missing artists, with no badge and no place in the aggregate ranking. Lists read on sites that reproduce them (EverybodyWiki for 1997-2017, music sites since), as the `robots.txt` of djmag.com refuses robots. Order of the DJs: 100 points for a first place down to 1 for a hundredth, added up over the years. Considered: the first hundred of this total, then those after it who bring something a subgenre lacks (Anyma, Jamie Jones, Kygo, Cosmic Gate, Brennan Heart, Coone, Astrix, Armand Van Helden). Albums checked on MusicBrainz; for DJs who mostly publish mixes, their best-known mix albums. “EDM & electro house” would have reached 36 artists: “Big room house” is split from it, then “Tropical house” (Kygo and Lost Frequencies, joined by Robin Schulz, in the lists, and by Felix Jaehn and Klingande, outside them, for their role in the birth of the genre). Deborah De Luca: the user's editorial choice, with *Hard Pop, Vol. 2*. Left out, not to be proposed again without a new reason: already represented by their band or alias (Richie Hawtin: Plastikman; Steve Angello, Axwell and Sebastian Ingrosso: Swedish House Mafia; Nick Warren: Way Out West; Andy C: Origin Unknown and Ram Trilogy; Darren Emerson: Underworld); no album or EP on MusicBrainz (VINAI); mixes only, in subgenres that already have DJs of the same profile (James Zabiela, Danny Howells, Steve Lawler, Dave Seaman, Seb Fontaine, Eddie Halliwell); lack of room or a lesser contribution (Pete Tong, Laidback Luke, Christopher Lawrence, Andy Moor, Ummet Ozcan, Danny Avila, Kura, Tujamo, Tall Paul, Lisa Lashes, Danny Rampling, Derrick Carter).
- **Three electronic families (2027-01-01)**: Electronic, at 43 subgenres out of 49, is cut in two, at the user's request: “House, Techno & Dance” (`house-techno-dance`: what is made for the dance floor, from Italo disco to big room, plus Eurodance taken from Pop) and “Electronic” (what is listened to: ambient, IDM, trip-hop, synthwave… and EBM). To stay at 22 families, Drum & bass and Bass music, of ten subgenres each and of one lineage (UK rave and sound systems), become “Drum & bass, Bass music”, at the address of the first (`drum-bass`). Same subgenres, same artists. Prepared from RateYourMusic's classification, read by hand by the user.
- **Electronic subgenres divided (2027-01-01)**: nine subgenres that held several scenes become nineteen, with 84 artists added to bring the small halves to about ten. New ids, without redirection: `progressive-house` and `tech-house`, `microhouse` and `minimal-techno`, `goa-trance` and `psytrance`, `electro-house` and `edm`, `kwaito`, `gqom` and `afro-house`; `industrial-techno` leaves European techno, `romanian-popcorn` leaves Eurodance for Eastern Europe & Balkans, `kuduro-batida` leaves Global bass music for Africa, `digital-cumbia` leaves Cumbia & chicha. Identity, albums and years checked on MusicBrainz, country compared with Wikidata when it has one. Left out, not to be proposed again without a new reason: no album or EP of their own there, or undated ones (Arthur Mafokate, Trompies, DJ Tira, Que DJ, Zakes Bantwini, Elena Gheorghe, Os Lambas); discography mixed with that of a namesake (Da Capo); same musicians as an artist kept (Etnica: Pleiadians; British Murder Boys: Surgeon and Regis). Kept for the “melodic house & techno” scene: Stephan Bodzin.
- **18 new electronic subgenres (2027-01-01)**: scenes present in RateYourMusic's classification and missing from the site, 186 artists added, 8 to 16 per subgenre (5 for `singeli`, 7 for `tecnobrega`, whose artists publish few dated albums). Artists already present are referred to (`@`) rather than repeated; The Orb and The KLF move to `ambient-house-techno`, Perturbator and Carpenter Brut to `darksynth`, Anyma to `melodic-house-techno`. LFO, The Sabres of Paradise and The Grid join `90s-uk-electronica-rave`. Genealogy: early trance comes before trance and Goa trance, ghetto house before footwork. Identity, albums and years checked on MusicBrainz, country compared with Wikidata when it has one. Jaloo is `nb` (interview with ELLE Brasil: identifies as genderfluid). Left out, not to be proposed again without a new reason: no album or EP of their own on MusicBrainz (Age of Love, Radium, MCZO, Rod Lee, DJ Longo); same musicians as an artist kept (Spicelab and Oliver Lieb: L.S.G.; IG Culture: New Sector Movements; Agent K: Kaidi Tatham; H.U.V.A. Network: Solar Fields and Aes Dana; Digital Orgasm: Praga Khan; Dive: Sonar; Keila: Gang do Eletro); country or identity not confirmed (Mat Weasel Busters, UZ, DJ Slugo, DJ Nasty, Ixindamix); little left to add once the subgenre had its ten or so artists (Innellea, Nora En Pure, Mind Against, Le Bask, L.A. Style, Frank De Wulf, Antigen Shift, Asche, Scandroid, Kalax, Left Spine Down, DJ Class, Mighty Mark).
- **Small electronic subgenres filled up (2027-01-01)**: the 19 that had 5 to 7 artists now have 10 to 12, with 85 additions; those that already had 8 or 9 are left as they are. Same checks as above. Single country kept for Amon Tobin (Brazil; career in the United Kingdom), DJ Python (United States; family from Ecuador) and Dubmood (Sweden; lives in France); Jai Wolf has two (United States, Bangladesh, where he was born). Left out, not to be proposed again without a new reason: same musician as an artist kept (Luke Vibert and Wagon Christ: Plug; The Mover and Mescalinum United: Marc Acardipane; edIT: The Glitch Mob; Humanoid: The Future Sound of London); composition to be confirmed by a public statement (Internet Club, Sewerslvt); militaristic imagery (Nachtmahr, Feindflug); little left to add once the subgenre had its ten artists (Jonas Blue, Sigala, Nora En Pure, Goto80, 8 Bit Weapon, Slushii, Seven Lions, Legowelt, DJ Boring, Brothertiger, Samiyam, Lunice, Aeroplane, Bjørn Torske, Company B, Will to Power, Evil Activities, DJ Mad Dog, Mkwaju Ensemble, Aesthetic Perfection, God Module, Infinity Frequencies, Pictureplane, Sickboy, Goreshit, Ill Blu, Adonis, Crim3s, Geeneus).
- **15 new metal subgenres (2027-01-02)**: prepared from RateYourMusic's classification, read by hand by the user: of its 76 metal genres, 43 were already covered, alone or within a combined subgenre. Created from scenes that were missing: `technical-thrash-metal`, `goregrind` (with gorenoise and pornogrind), `hellenic-black-metal`, `funk-metal`, `celtic-metal`, `mittelalter-metal`, `christian-metal` (with unblack), `us-power-metal`, `epic-doom-metal`, `stenchcore` (in Punk, after crust). Divided, with new ids and without redirection: `symphonic-gothic-metal` into `symphonic-metal` and `gothic-metal`, `progressive-metal-djent` into `progressive-metal` and `djent` (with thall), `technical-brutal-death-metal` into `technical-death-metal`, `brutal-death-metal-slam` and `dissonant-death-metal`; `melodic-metalcore` leaves `metalcore`. 9 to 15 artists in each, 150 added; Suicidal Tendencies and Therion, missing until then, join crossover thrash and symphonic metal. Babymetal and Cradle of Filth are now defined in Japanese metal and symphonic black metal. Genres not created, not to be proposed again without a new reason: already represented elsewhere (Gothenburg sound, atmospheric sludge, traditional doom, deathgrind, doomgaze); too narrow or too vague (black 'n' roll, death 'n' roll, black noise, mincecore, noisegrind, cybergrind, downtempo deathcore, thall on its own, cyber metal). Left open: southern metal and trance metal. Identity, albums and years checked on MusicBrainz, country compared with Wikidata when it has one. Years kept against MusicBrainz in `data/year-checks.json`. Skyharbor has two countries (India, where it was formed, and the United States), Macabre Omen too (Greece, formed in Rhodes; United Kingdom, where it settled). Atlantean Kodex and Incubus are `fx`: a woman has joined as a permanent member (2019, 2023). Left out, not to be proposed again without a new reason: dArtagnan (folk rock rather than metal), Bootsauce (little left to add).
- **Black metal divided into four, well-known metal bands (2027-01-02)**: `black-metal`, at its ceiling of 29 artists, becomes `first-wave-black-metal`, `norwegian-black-metal`, `orthodox-dissonant-black-metal` and `us-black-metal`, at the user's request, without redirection; 18 artists added. Darkspace, Sigh and Rotting Christ keep only their other subgenre, where they are now defined; Opera IX goes to pagan black metal, Gallhammer to Japanese metal, Cadaveria to gothic metal. Metal would have reached 50 subgenres: `dungeon-synth`, music for keyboards alone, moves to Electronic, and Metal stays at 49, its ceiling: the next new metal subgenre needs one to leave. 38 well-known bands missing until then added, most of them in metal, where a check of the major names showed the gaps; Nile, Portal and Cerebral Bore leave death metal, where room was needed, for their more precise subgenre. The choice is made on the importance to the scene, not on the conduct of the musicians (Taake and Judas Iscariot are added on that ground, as Burzum was): the user's choice. Hellhammer is not added (same musicians as Celtic Frost). Looked at and left out for lack of room or of weight: Massacre, Unleashed, Benediction, Malevolent Creation, Onslaught, Vio-lence, Drowning Pool, Hoobastank, Adema, Ill Niño, Seether, Chevelle, Breaking Benjamin, I Prevail, Wage War. Same checks as above.
- **21 new subgenres around pop (2027-01-02)**: same method as for metal, from RateYourMusic's pop genres, read by hand by the user. Created, each in the family of its region rather than all in Pop: `boy-bands`, `europop`, `alt-pop`, `classical-crossover`, `brill-building`; `idol-kayo`, `yakousei-vocaloid`, `trot`, `opm`, `cambodian-pop`; `turbo-folk`, `chalga-manele`, `disco-polo`, `soviet-estrada`; `balada-romantica`, `jovem-guarda`, `rumba-catalana-flamenco-pop` (next to flamenco, in Latin America); `stomp-holler`, `bro-country`; `alte`, `township-bubblegum`. Troye Sivan, Sky Ferreira and Marina go from 2010s pop, full, to alt-pop; `brazilian-rock` no longer names the Jovem Guarda, which has its own subgenre, but keeps Roberto and Erasmo Carlos. Hachi is not added: it is the first name of Kenshi Yonezu. Hatsune Miku is a voice, not an artist: her producers are listed. Titles in Japanese, Korean or Cyrillic are transcribed like the others, and the page is then set by hand on MusicBrainz (`"mbid"` in `overrides.json`). Soviet artists take the country of today that Wikidata gives them. Not created: already represented (twee pop, C86, synthpop, sophisti-pop, hyperpop, city pop, Shibuya-kei, Romanian popcorn, dangdut, Persian and Turkish pop, sertanejo, schlager, yé-yé, Russian chanson…), too narrow or without five artists with a real album (Hmong pop, rigsar, pop Batak, pop Minang, Lokal musik, rabiz, talempong goyang…), or too vague (electro hop, progressive pop, pop soul). Same checks as for metal.
- **13 new punk subgenres (2027-01-02)**: same method as for metal and pop, from RateYourMusic's punk genres, read by hand by the user. Created: `mod-revival`, `punk-blues`, `deutschpunk`, `skacore`, `beatdown-hardcore`, `emo-pop`, `celtic-punk`, `gypsy-punk`, `deathrock`, `sass`, `swancore`, `electronicore`, `egg-punk`. Three combined subgenres are thereby divided and lose the second half of their name and of their address: `pop-punk-emo-pop` becomes `pop-punk`, `folk-punk-celtic-punk` becomes `folk-punk`, `horror-punk-deathrock` becomes `horror-punk`; each is completed with the big names it lacked (Sum 41, The Queers, Frank Turner, AFI…). The Pogues are no longer in folk punk, only in Celtic punk. The Punk family is then almost full (48 subgenres out of 49). Not created: already represented (emocore, screamo, grindcore and its variants, which are in Metal, digital hardcore, art punk, oi!, d-beat…), or too narrow (bedroom screamo, rustic stomp, gorenoise, burning spirits…). Same checks as for metal.
- **11 new subgenres around rock (2027-01-02)**: same method, from RateYourMusic's rock genres, read by hand by the user. Rock had only 4 places left under the limit of 49: `aor`, `neo-prog`, `avant-prog-rio` and `post-britpop` take them, and the family is full. The user chose not to divide it, nor to move Italian progressive rock and zeuhl. The others go to the neighbouring family: `british-rhythm-and-blues` (Blues), `heavy-psych-occult-rock` (Hard rock), `rock-andaluz` (Western Europe), `reggae-rock` (Reggae), `christian-rock-ccm` (Pop), `eleki-group-sounds` and `malay-rock` (Asian pop). Univers Zéro and Art Zoyd are both in zeuhl and in avant-prog. Dunedin sound and Paisley Underground do not get a subgenre: their bands are added to `jangle-pop-indie-pop`, `lo-fi-indie-rock`, `neo-psychedelia` and `80s-alternative-rock`. Not created: already represented (C86, slowcore, garage rock revival, post-punk revival, baggy…), too narrow (dolewave, shitgaze, cuddlecore, math pop…), or too vague (acoustic rock, geek rock, pop rock). Same checks as for metal.
- **Fullest subgenres brought down to 25 artists (2027-01-02)**: 23 subgenres had 26 to 29 artists. The user chose only two new ones: `country-rock` (Gram Parsons, The Flying Burrito Brothers and Emmylou Harris leave alt-country; 8 artists added) and `2000s-2020s-art-pop` (14 artists who started after 2000 leave `art-pop`). Everywhere else, only minor artists move: to a neighbouring subgenre (Kate Wolf to the American folk revival, Larry Carlton to smooth jazz, Cleo Sol and Sault to neo soul…), or by losing a second mention (Damso, Shay and Hamza stay in Belgian rap only). Major artists do not move, even when they are in several subgenres. Three minor K-pop entries leave the site: Jessica, Yuri and SuperM. The user then made 25 the limit (`SUB_LIMIT`), instead of 29: `check.py` fails from 26 artists on.
- **Five subgenres moved to hard rock (2027-01-02)**: at the user's request, to balance the families (Rock and Metal were full, Hard rock had 15 subgenres). `southern-rock` and `aor` leave Rock; `alternative-metal`, `funk-metal` and `nu-metal-rap-metal` leave Metal together, since each comes from the one before: they are the direct heirs of grunge and 90s hard rock. This changes the choice of 2026-12-15, which kept these hybrids in Metal. Rock goes down to 47, Metal to 46, Hard rock goes up to 20. Not moved: glam rock, stadium rock and acid rock (too few hard rock bands), industrial metal and rock (to be kept together), symphonic metal (half of it comes from extreme metal), proto-punk.
- **Chanson & Pop francophone filled out (2027-01-02)**: at the user's request, this family had only 9 subgenres and lacked major names. Created: `60s-70s-french-variete`, `70s-french-folk-protest`, `jeunes-gens-modernes`, `neo-realist-chanson`, `french-indie`, `new-quebec-scene`. `french-regional-music` leaves Western & Northern Europe; it stays traditional music in the genealogy, so the family has a second box there. French-speaking rap stays in Hip-Hop, like the German, Italian or Japanese ones; French touch, coldwave and the Belgian scenes do not move either: they are French or Belgian by origin, not by language; zeuhl stays in Rock (the user's choice). Not created: French-language rock opera (works rather than artists).
- **45 subgenres at most per family (2027-01-02)**: the user's rule; Punk (48), Rock (47), Metal and Hip-Hop (46) were above. Moved: `2-tone-ska-revival` to Reggae & Caribbean, `coldwave-darkwave` to Electronic, `funk-rock` and `industrial-rock` to Hard rock, `jazz-rock` to Jazz. Merged, without redirection: `skacore` into `ska-punk`, `crunk-snap` into `bounce-dirty-south`. These four families are exactly at the limit: a new subgenre there means moving or merging another. R&B stays with rap, Italian prog and zeuhl stay in Rock (the user's choices).
- **Blues filled out (2027-01-02)**: it was the family with the fewest artists (115); prepared from RateYourMusic's blues genres, read by hand by the user, without aiming for completeness: about ten artists per subgenre, the major ones first. Created: `texas-country-blues`, `memphis-blues-jug-bands`, `acoustic-chicago-blues`, `electric-texas-blues`, `contemporary-blues` (taken out of `soul-blues`). Not created, for want of five artists with an album: Bentonia school (Skip James and Jimmy "Duck" Holmes are in `delta-blues`) and fife and drum blues (Otha Turner is in `hill-country-blues`). Artists from before the LP have a compilation, dated by MusicBrainz.
- **Long national lists (2026-12-14)**: the site aims for about ten artists per subgenre, not for completeness. For Rolling Stone Indonesia (150 albums), only artists ranked 20th or better, or cited for at least 2 albums, must have a page (`keep_top`, `keep_albums`): 85 artists removed from “Indonesian pop & rock”, 25 kept. The other entries only count for an artist of that country (`country`) who already has a page: a namesake does not receive their albums (`major_entries()` in `build.py`).
- **Pop by decade (2026-12-14)**: “Pop 2000-2025” (68 artists) split into 90s, 2000s, 2010s and 2020s pop. An artist gets a single decade, that of the featured album; only major pop artists get several, with a different album each time (`@Artist : Album`). “90s pop” draws on artists already present in other subgenres. 13 minor solo careers of band members removed.
- **Singer-songwriters by period (2026-12-14)**: “Pop & rock singer-songwriters (80s-2020s)” (45 artists) split into 80s, 90s and 2000-2025, a single subgenre per artist, based on the featured album. John Prine, Joan Armatrading and Marianne Faithfull move to “70s singer-songwriters”; Jeff Buckley and Elliott Smith leave “Women singer-songwriters in rock (90s)”, reserved for women, for the 90s; David Knopfler, SuperHeavy, Rob Thomas and Mary Lambert removed.
- **Contemporary indie rock (2026-12-14)**: “Contemporary indie rock” (43 artists) split into “Indie singer-songwriters 2010-2025” (23) and “Indie rock bands 2010-2025” (16). Gerard Way, Miles Kane, Mal Devisa and Aye Nako, not cited by any ranking, removed.
- **Latin rock (2026-12-14)**: reduced from 41 to 23 artists. Kept: the 13 ranked 25th or better by Rolling Stone (The 50 Best Latin-American Rock Albums, 2023), a list devoted to the genre, plus Manu Chao, Mano Negra, Luis Alberto Spinetta, Maná, Héroes del Silencio, Extremoduro, El Tri, Mon Laferte, Zoé and The Warning by editorial choice. From this list, only artists ranked 25th or better, or cited for at least 2 albums, must now have a page (`keep_top`, `keep_albums`); the others keep their badge if they already have one.
- **Polish rock & pop (2026-12-14)**: reduced from 43 to 22 artists. Kept: 17 of the 22 cited by Porcys (Najlepsze polskie płyty XX wieku, 100 albums ranked by its critics, 2014), plus Breakout and Budka Suflera (Magazyn Perkusista, 100 polskich płyt), Armia and Lao Che (1st and 2nd of Teraz Rock's list, 2021) and Brodka, for the years after 2000. Five artists cited by Porcys were removed by editorial choice: Obywatel G.C. (its leader is represented by Republika), Księżyc, Justyna Steczkowska, Varius Manx and T.Love. The lists are only used for this selection, not for the aggregate ranking.
- **Danish pop & rock (2026-12-14)**: reduced from 43 to 21 artists. Kept: the 9 of the Kulturkanon (popular music, Danish Ministry of Culture, 2006) and the 8 found in the first 25 places of Soundvenue (Århundredets 50 mest banebrydende danske album, 2025), plus Burnin Red Ivanhoe, Sort Sol, Kashmir and Lukas Graham by editorial choice. Oh Land and Lowly keep their page through their other subgenre. The lists are only used for this selection, not for the aggregate ranking.
- **Hard rock and progressive rock (2026-12-14)**: “Hard rock” (55 artists) split into 70s, 80s-90s and 2000-2025, “Progressive rock” (53) into classic, European (outside the United Kingdom) and modern, based on the featured album. 26 solo careers and 6 supergroups removed: their musicians are still represented by their bands. Page & Plant replaces Jimmy Page; Uriah Heep, Whitesnake, Gentle Giant, Marillion and Porcupine Tree added. Joe Satriani and Steve Vai stay in “Shred & neoclassical metal” only.
- **Argentine rock (2026-12-14)**: reduced from 67 to 21 artists. Kept: those ranked 20th or better by Rolling Stone Argentina (Los 100 mejores discos del rock nacional, 2013), or cited for at least 2 albums (20 artists), plus El Mató a un Policía Motorizado, cited by Rolling Stone's 50 Latin American rock albums. The list is only used for this selection, not for the aggregate ranking.
- **Hungarian rock & pop (2026-12-14)**: reduced to the 20 artists of this subgenre found in HVG's Top 30 (Minden idők legjobb magyar lemezei, 2014, compiled with 20 critics); 48 removed, mostly from Telex's unranked list. The Top 30 is only used for this selection: too short (fewer than 50 albums), it is not part of the aggregate ranking.
- **Solo careers (2026-12-12)**: members of bands in the database who released under their own name at least one studio album with an article in 5 or more Wikipedia languages (Wikidata: P463 / P527, then P175), a search completed with the members known to MusicBrainz (P434). A leader already represented by their band (Jimi Hendrix, Santana, John Mayall…) has no second page.
- **Supergroups (2026-12-11)**: bands formed by members already known elsewhere, from the list in Wikipedia's (fr) “Supergroupe” article; only those that released at least one studio album, not those brought together for a concert, a tour or a charity project. Each is linked with “>” to the bands and artists of its members present in the database (Chickenfoot: Van Halen, Joe Satriani, Red Hot Chili Peppers); supergroups already present were given the same links. Composition based on the permanent members.

## Supporting files

| File | Content |
|---|---|
| `data/i18n/en.json` | English translation of families, subgenres (name and description), countries and ranking names, by id. A subgenre without a translation is shown in French and reported in `build-warnings.txt` |
| `data/lineage.txt` | Genealogy of the families and subgenres (`/graph/`, since 4.1): one line each, `child < parent, parent` (ids), 1 to 3 parents, the main one first; nothing after `<`: starting point; `*` before the id: traditional music. A family with such subgenres also has a `family:trad` line: two boxes in the graph, one family everywhere else. `classical`, among the parents: classical music, a box that is not a link (its genres are on the other site). Editorial choice, compared with the “stylistic origins” of the English Wikipedia (2026-12-23) where an article exists. An unknown id or a loop stops the build, a missing line is reported in `build-warnings.txt` |
| `data/chart-years.json` | Years of ranked albums that the sources do not give (key `Artist\|Title`) |
| `data/year-checks.json` | Differences between seed and MusicBrainz years already examined (key `Artist\|Title`: `seed`, `mb`, `note`): no longer reported in `build-warnings.txt` as long as those two years do not change |
| `data/cache/wikidata.json` | Wikipedia articles by MusicBrainz id, in every language of the site (`enrich.py wiki`, Wikidata, CC0): `{mbid: [{"q": item, "wiki": {language: title}, "cc", "year", "sex" (P21), "human"}]}`. Several items (a Wikidata error): `build.py` keeps the one whose year is within two years of the artist's. Link on the artist page: article in the chosen language, otherwise in English, otherwise in another language of the site. An artist without an article in any language of the site keeps those of all other languages (`other_articles()`, cache `data/cache/raw/wikidata_other.json`); `wiki_fallback()` chooses: the country's language (`COUNTRY_LANGS`) if it is written in the Latin alphabet, otherwise a major language in the Latin alphabet (`LATIN_WIKIS`), otherwise the country's language (Korean, Russian…), otherwise another one; the language is shown after the title |
| `data/cache/life.json` | Year of death or split by MusicBrainz id (`enrich.py life`): `{mbid: year}`, `null` = no known end (active, or unknown to MusicBrainz: nothing is claimed on the page). `build.py` (`life_end()`) ignores an end before the start and reports a band with an album released more than a year after its end. MusicBrainz gives one overall period: a band's breaks and reunions do not show |
| `data/cache/members.json` | Past and present members of the identified bands (`enrich.py members`, MusicBrainz “member of band” relationship, without guests): `{band id: [{"mbid", "name", "spans": [[joined, left]]}]}`; `null` as the leaving date: still a member. Cache: `data/cache/raw/mb_members.json` |
| `data/cache/family.json` | Family links between artists in the database (`enrich.py family`, Wikidata): `[[artist, artist, link]]`, `parent` (the first is the parent of the second), `sibling`, `relative` (cousin, uncle, in-law) or `spouse` (marriage) |
| `data/cache/wikidata-names.json` | Same thing, by artist id, for artists that no item links through their MBID (Mk.gee…): item found by the exact title of an article in English, French or Spanish (name alone or followed by a musical disambiguation suffix: “(musician)”, “(groupe)”…), only a person with a music profession or a band, kept if it is the only candidate, if its country or year confirms the artist page (country of the seeds, birth at least 12 years before the first album or formation before it), if its type agrees and if none of its articles carries a suffix unrelated to music (`name_match()` in `enrich.py`; search cache: `data/cache/raw/wikidata_titles.json`). Failing that, search by item name (label or alias, also in the languages of the country), with the same checks. Also contains the items set by `q` in `overrides.json` |
| `data/overrides.json` (optional) | Corrections by artist, in alphabetical order of id: `{"artist-id": {"countries": ["FR"], "comp": "f", "mbid": "…", "wiki": {"fr": "…"}, "q": "Q…", "not_members": ["…"], "members": ["…"], "album_mbid": {"title": "…"}, "albums_kept": ["title"], "end": 1970, "family": ["…"], "not_family": ["…"], "note": "…"}}`. `family` and `not_family` add a family link, or remove a family or marriage link (artist ids; one of the two artists is enough). `members` (band): members who have a page but whom MusicBrainz knows under another name (MF DOOM is “Zev Love X” in KMD) or does not list (Damon Albarn in Gorillaz). `end` sets the year of death or split (`null`: none), or confirms MusicBrainz's when it is reported. `album_mbid` sets the MusicBrainz id of an album, by title, when another record by the artist has the same one (the two *Plastic Ono Band* albums of 11 December 1970); read by `enrich.py export`. `albums_kept`: albums from the seeds always shown on the page, along with the ranked ones (Céline Dion: *D'eux*). `not_members` (band): artists whom MusicBrainz counts as members and who are not for us (a tour, no album recorded with the band). `q` sets the Wikidata item, or the list of items for the two halves of a duo with no shared article (“Miss Kittin & The Hacker”: both links are shown) (different country, romanised name, leader of a band without an article…), read by `enrich.py wiki`; `wiki` sets the Wikipedia articles, in any language (`null`: none). `country` and `comp` (composition) take precedence over the seeds; `mbid` sets the MusicBrainz id (`null`: do not identify), read by `enrich.py` (run `enrich.py mb export` again: `mb` fetches an id missing from the search results); `note`: the reason (in French) |
| `data/chart-lists.json` | Rankings used, in display order: `id`, `name` (full name, publisher before the comma), `short` (label), `url` (“About” page), `size` (size expected by `charts.py`), `weight` (0.5 for a genre or national list; 1 by default), `country`, `keep_top` and `keep_albums` (long national list: see “Long national lists”), `sales` (sales list), `note` |
| `data/chart-fixes.json` | Corrections to ranking credits: `album_titles` (title misspelled by a ranking -> exact title), `artist_aliases` (artist names in the rankings that differ from those in the database), `album_artist`, `not_an_artist` (compilation credits), `notes` |
| `album_artist` (`data/chart-fixes.json`) | Album credited to a name other than its artist's, by album (producer's compilation, a band's album credited to its leader); in addition, only the NME lists have their artist and album columns swapped when the artist is unknown |

## Display rules

- **Albums on an artist page**, according to the size of the discography (studio albums counted on MusicBrainz, `mbdisc`
  stage): 1 album for 3 studio albums or fewer, 2 for 4 to 6, 3 beyond that or if the discography is unknown.
  An artist with at least 2 ranked albums shows them (up to 5, `MAX_ALBUMS`); with 3 or more ranked albums, only those are
  kept, plus those named by `albums_kept` in `data/overrides.json`. Ranked albums come first.
  Albums in the aggregate ranking are always shown, even beyond 5 (up to 9 for Bob Dylan since the ranking grew to 1,000 albums): every
  line of the ranking leads to an artist page that cites the album, and the page builds the ranking from those albums.
- **Related artists**: first the artist's band (or, for a band, its members who have a page), then the other members of
  that band (`band_links()`, from `data/cache/members.json`; all kept, and at least 3 other related artists after them), then their family (`family_links()`, from
  `data/cache/family.json`: parents, children, siblings, cousins…), their spouses (marriage, even ended; not partners), then editorial links (`> related`),
  then the same scene, by number of shared subgenres;
  when equal, by distance (`distance()`): gap between the median years of their albums, plus 10 years without a country
  in common, in steps of 5 years; then the order of the seeds (best known first). 10 per artist, and at least 3 from each of
  their subgenres (`pick_related()`), even if that goes beyond 10.
- **Order of the artists** in a subgenre: the order of its lines in the seeds, the genre's essentials first. An artist
  added later goes in the right place, not at the end of the block: never in the first third, then by how well known they
  are (number of Wikimedia pages of their Wikidata item). Elsewhere (family, search, map, related artists when
  equal): order of definition in the seeds, family by family.

## Aggregate ranking

Every position is worth points (1st = 1 point); the best-placed album has the lowest average. A place in a ranking's
top 3 counts three times in the average, a place from 4th to 10th twice. Rankings devoted to one genre or one country
(Rolling Stone Metal, Jazzwise, Rolling Stone Italia…) weigh half as much (`weight` in `data/chart-lists.json`): a
position there is worth twice the points, and being listed counts for only 0.5. Albums with a total weight of at least 2
(for example two all-genre rankings) form the top of the ranking: when averages are equal, the greater weight comes first,
then the best positions; a perfect tie = joint place. Albums with a lower weight follow, by decreasing weight, then by
average. The ranking stops at 1,000 albums (`AGG_MAX`), or at the last full hundred if there are fewer; the page shows it
by hundreds. The best-sellers list counts as an all-genre ranking. Filters apply to the ranking.

Every album of the ranking belongs to an artist of the database and is on their page. A compilation by various artists (*Dirty Dancing*,
*Grease*…) is left out, unless `album_artist` (`data/chart-fixes.json`) gives it to the artist it is known for (*Saturday Night Fever*: Bee Gees).

This calculation is documented here only: the ranking page shows neither score nor explanation, by editorial choice.

An album cited by a single genre or national list (weight 0.5) does not make it into the 1,000 albums: the albums of a
single all-genre list already fill them. Those lists mostly give badges on artist pages.

Coverage by family and leads for new rankings: `docs/rankings-wanted.md`.

## Check reports

In `data/reports/`, versioned so that changes can be followed from one update to the next:

| File | Written by | Content | Expected |
|---|---|---|---|
| `build-warnings.txt` | `build.py` | Years that differ from MusicBrainz, unknown references, duplicates, missing translations | To be read again after every change to the seeds |
| `charts-missing-artists.tsv` | `build.py` | Ranking credits that no artist page covers | Empty, apart from compilations |
| `verification-report.tsv` | `enrich.py` | Albums not found, country or gender that differ according to MusicBrainz | To be examined case by case |

`check.py` (even with `--static`, so on every deployment) also rejects: a ranking album without an artist, listed twice or missing from its artist page, an
artist without an album, a subgenre of 26 artists or more or of fewer than 5, a family of 46 subgenres or more, or of fewer than 10 subgenres or 100 artists, a ranking credit without an artist page (apart from
compilations), a missing English translation of a country or ranking. `python3 scripts/make.py check` also checks the interface and the built site (tokens, files, one
page per address, rendering compared with the last commit).

## Procedures

**Adding an artist**

1. Ask the five questions of “Adding or removing an artist” ([Conventions](#conventions)); a subgenre already at 25
   artists needs a removal first.
2. In the seed file of their family, under the right `## Subgenre`: `Name | country | composition | Album (year); …`.
3. `python3 scripts/make.py site`, then read `data/reports/build-warnings.txt`.
4. Optional: `python3 scripts/make.py data mb mbrg export mbdisc` to have MusicBrainz verify them.

**Removing an artist**

1. Ask the same five questions. Never remove an artist cited by an all-genre or genre ranking (`c` field of their albums
   in `data/db.json`): `charts-missing-artists.tsv` must stay empty. Exception: a long national list limited by
   `keep_top`, `keep_albums` and `country` in `data/chart-lists.json`.
2. Delete their line in the seeds. If they are cited elsewhere with `@Artist`, move the full definition there instead; also
   delete their name after the `>` of other artists.
3. `data/overrides.json`: delete their block and their id in `members`, `not_members`, `family` and `not_family`.
   `data/year-checks.json`: delete their `Artist|Album` entries.
4. Search for their name in `data/chart-fixes.json`, `tests/`, `docs/`, `scripts/`, `src/` and in the descriptions of the
   subgenre (seeds and `data/i18n/`).
5. `python3 scripts/make.py images`, then compare with the previous database: expected number of artists, same aggregate
   ranking, `git diff data/reports`.

**Adding a subgenre**

1. `## Name | id | period | description` in its family's file, in its place among the other blocks, followed by its
   artists. Id: the English name in lower case, words joined by hyphens (`psychedelic-rock`).
2. Its translation in `data/i18n/en.json` (`"subgenres": {"id": ["Name", "Description."]}`).
3. `python3 scripts/make.py site`: `build-warnings.txt` reports a missing translation.

**Renaming an artist, a subgenre or a family**

An artist: the id (and the address) follows the name. A subgenre or family: only the name changes, the English id (and
the address) stays, unless it is changed too. Since version 3, old addresses are no longer redirected: a link already
shared leads to the 404 page. Rename sparingly, and release a new major version if many addresses change.

**Moving a subgenre to another family**

Move its `##` block (with its lines) to its place in the other family's file. The subgenre's address does not change (it
comes from its id).

**Adding a ranking**

Criteria (decided by the user, 2026-12-10):

- **Access**: a public page that can be read without getting around a block (no RateYourMusic, no NPR, no site closed to
  robots). A Wikipedia page that reproduces the list is accepted when the original site refuses robots; the source cited
  is still the original publisher.
- **Source**: a recognised publication or institution, with a numbered ranking (not an unordered selection). No retailer
  (Fnac…), no readers' poll.
- **Size**: at least about 50 albums.
- **Weight**: 1 for an all-genre list, 0.5 for a genre or national list.
- **No duplicates**: a newer version of the same list replaces the old one.
- The artists it cites that are missing from the database are added to the seeds: `charts-missing-artists.tsv` stays
  empty (apart from compilations). Long national list: major artists only (`country`, `keep_top`, `keep_albums`).

1. In `charts.py`: a parser that returns `{rank: (artist, album, year)}`, added to `lists` in `main()`. A list in a Wikipedia table is read with `wp_table()` (language, page, columns).
2. Its entry in `data/chart-lists.json` (name, label, address, size, `weight` at 0.5 for a genre or national ranking). An
   artist credited differently from the database (“Zucchero Fornaciari”) goes into `artist_aliases` in
   `data/chart-fixes.json`.
3. The English name in `data/i18n/en.json` (`charts`) if needed.
4. `python3 scripts/make.py data`, then read `charts-missing-artists.tsv`.
