# Page templates

*English · [Français](../fr/design-system/pages.md)*

Every address has its own HTML page (`/artist/<artist>/`…, generated from the same template, with its title and link
preview), but the interface is a single application: the content of `<main>` changes with the address, without reloading.
The headings below give the internal route (`#/…`); the visible address is the matching path: `/family/rock/`, etc. Every page ends with the
footer. If filters are active, the “Active filters” band is shown at the top of every page.
Every page also has the “Back to top” button (see [components.md](components.md#buttons)).

The page colour (`--fc`, `--fs`, `--f-1` to `--f-4`) is that of the family concerned: the family itself, the subgenre's or, for an
artist, the one the visitor comes from (family, subgenre, block of the filtered search or another artist's page) if the
artist belongs to it, otherwise that of their first subgenre (`artSub()`; the origin is stored in the history entry,
`state.from`, so it is kept on reload and through Back / Forward, but absent from a shared link). The home page and the ranking use the default hue (45°).

## Home page `#/`
1. Home page band `.hero`: title “Listen to what you don't know yet.”, introduction, note, four key figures, rainbow
   rule; can be collapsed to the key figures.
2. Wall of families: three columns of seven, eight and eight `.portal` cards, each in its colour; two columns of 12 and 11 on a narrower screen.
   The last one, `.portal.other`, “Musica Incognita Classical”, leads to the classical site and stays last whatever the sort order.
   Above it, on the right (`.fams-h`), “Sort by” (`#homeSort`): “Family” (these fixed columns) or “Artists”, from the most to the fewest; on a tie,
   the number of subgenres decides, then alphabetical order. Sorted by number, the cards are placed row by row (`.cols.flat`): first, second and third on the first row. The sort order is kept during the visit and unfolded cards stay so (`homeTiles()`).

Screenshot: [web-home.png](screenshots/web-home.png), [web-home-dark.png](screenshots/web-home-dark.png), [web-home-by-artists.png](screenshots/web-home-by-artists.png),
[mobile-home.png](screenshots/mobile-home.png), [mobile-home-collapsed.png](screenshots/mobile-home-collapsed.png).

## Filtered search (home page with filters)
1. Title “Filtered search” and summary of the filters with the number of artists.
2. For each family concerned, a `details.ffam[data-fam]`, unfolded by default: full-width band (`summary`) in the family's solid
   colour (`--fs`, `--on-fs` text) with its name (`h3`), its number of artists for these filters and a chevron; a click
   on the band folds the whole family.
3. Inside, for each subgenre, a `details.fres[data-fam]` block (links in its family's colour), of which only the first
   in each family is unfolded by default (both when there are only two): same band, thinner, in the family's light tint (`--f-2`), with its name (`h4`, link to its page) and its
   number of artists, then a table of artists, without numbers. From 5 artists upwards, only the first 3 (`RES_TOP`) are
   shown, followed by the `.all` button “Show more (n artists)” / “Show less”; with 4 or fewer, all of them (same rule as
   the albums of an artist). What has been folded or unfolded stays so when coming back from a page, until a filter changes.
   Families go from the one with the most matching artists to the one with the fewest, then their subgenres likewise.
   An artist appears only once per family, in the first of their subgenres on the page; with a style filter, only the
   ticked subgenres have a block. Every table has the same column widths (`--res-art-w`, `--res-orig-w`, `--res-lk-w`; the album
   takes the rest).
4. Whole families up to about 300 artists (`RES_STEP`; 3 or 4 counted per subgenre), then the centred button “Show more (n subgenres)” (`#resMore`).
5. On mobile, “Clear” button (`#clearf`, `.btn.sz-sm`) to the right of the title: the filters are in the drawer.

Screenshot: [web-filters.png](screenshots/web-filters.png).

## Family `#/family/<family>`
1. `.ph` band: breadcrumb, name, “N subgenres · N artists · N albums” (albums shown for its artists).
2. Lead clipped to two lines: list of subgenres, aligned with the section headings, same margin on the right.
3. “Key artists”: table of the first 25, Subgenre column; 10 shown, the others behind the `.all` button
   “Show all” / “Show less” (`#famMore`). Like the list and the table below, across the full width of the page.
4. “Albums most cited by critics”: numbered list of 10 albums (album - artist, listening links at the end of the row),
   ranking badges visible on a second line `.al-c`.
5. “Subgenres”: table (subgenre, period, description, key artists).

Screenshot: [web-family.png](screenshots/web-family.png).

## Subgenre `#/subgenre/<subgenre>`
1. `.ph` band: breadcrumb, name, description of the subgenre as a subtitle (`.sub-t`).
2. `.pg-info` column on the right, from the band to the footer, against the edge, as on the artist page: “General
   information” infobox (family, period, origins (3 countries), number of artists, composition, neighbouring subgenres). On mobile, full
   width, after the content, the main facts being below the title (`.facts`).
3. “Core discography” (with “N/M with the filters” if needed): `.hat` introduction and unnumbered list
   (`ol.al.plain`) of one album per artist, for every artist in the subgenre (no table of artists: it would repeat those
   albums); then `.al-s`: ranking badges shown by the star, artist (composition icon), country below;
   listening links centred vertically. Opposite the introduction (`.disc-h`; below it on mobile), the sort order `#discSort`
   (`.lsw.sz-sm`): “Recommended” (order of the seeds, the default), “Oldest”, “Newest” (year of the album shown; at the same
   year, recommended order; no year: at the end). Only the first 10 are shown (`DISC_TOP`), followed by the `.all` button
   “Show more (n albums)” / “Show less” (`#discMore`); up to 11, all of them (never a button for a single album). The sort
   order is kept from one subgenre to the next, and the unfolded list when coming back from an artist page (`discList()`).
4. “Other genres in the X family” (link to the family): the family's other subgenres as pills
   (`ul.inl#famList`), folded to 3 rows with “Show more (n subgenres)” / “Show less” (`foldRows`).

Section headings `h3.sec` and content aligned with the name (`--gutter`), as on the artist page.

Screenshot: [web-subgenre.png](screenshots/web-subgenre.png), [mobile-subgenre.png](screenshots/mobile-subgenre.png).

## Artist `#/artist/<artist>`
1. `.ph` band: breadcrumb (home › family › subgenre › artist; the family and subgenre the visitor comes from, like the
   colour), name, bands or solo members as a subtitle (`.sub-t`, empty line if there are none).
2. `.pg-info` column on the right, from the band to the footer, against the edge: general information infobox
   (Wikipedia, origin, type, composition, born or lived / formed in or active, genres, family). On mobile, after the related artists, the main facts being below the name (`.facts`).
3. “Essential albums”: numbered list of albums (1 to 5 depending on the discography and the rankings; all those in the aggregate ranking, up to 9).
   The album highlighted in the subgenre the visitor comes from (`picks`) moves to the top.
   From 5 albums upwards, only the first 3 are shown, followed by the `.all` button “Show more (n albums)” /
   “Show less”; with 4 albums or fewer, all of them (the button would reveal only one).
4. “Related artists”: the band, then its other members, then relatives and spouses (always first), editorial links then the same scene, closest period and country first (those related only through a subgenre other than
   the one the visitor comes from move to the end), as a list of pills (name, composition, flag,
   genre on a second line: the one the visitor comes from if it is shared, otherwise one from the same family, otherwise a shared one
   (`simSub()`); the artist page opens under that genre), folded to 3 rows (`foldRows()`) with “Show more (n artists)” / “Show less”;
   never for a single hidden item: the list then folds to 2 rows (a `foldRows()` rule, as for albums).

On desktop, the page does not scroll: the albums and related artists part (`.pg-main`) fits between the band and the
footer (screen height minus the header, `--band-h` and `--foot-h`) and scrolls on its own, with its own bar, when a list
is unfolded (“Show more”), its position being given back on Back and Forward (`innerTop`); its bar touches the information column (`--s-6` gap as right padding of the content, as on the
subgenre page). Sections (`section.art-s`: albums, related artists): the albums take at least the top half of the area (`min-height: 50%`, plus `--s-6` under “Show more” when they fill it: short screen), the
related artists take the rest, growing only downwards: “Related artists” is in the middle of the area and does not move when its artists are unfolded (the area scrolls); headings without a top margin; “Show more” at `--s-2` from its list, so
as not to leave a large gap under the last one. `h3.sec` headings and content
aligned with the artist's name. The album comes before the category: section headings in `--t-lead`, album titles and
numbers in `--t-lg` (year in `--t-md`); on mobile, albums in `--t-md` (year in `--t-lead`).

Screenshot: [web-artist.png](screenshots/web-artist.png), [web-artist-dark.png](screenshots/web-artist-dark.png),
[mobile-artist.png](screenshots/mobile-artist.png).

## Aggregate ranking `#/ranking`
1. `.ph` band: breadcrumb, “Aggregate album ranking”, sentence “The 1,000 albums most cited by N rankings” listing the
   rankings used, the longest first.
2. `table.rk` table: rank, album (title, year), artist (link in their family's colour, `td[data-fam]`), positions in the rankings, listening links in a
   separate column at the end of the row (`td.lk`), positions separated by commas in a narrowed column
   (`--rk-pos-w`, 30 em); every row as high as three
   lines of positions (`--rk-pos-lines`), album title in `--t-md`; table across the full width of the page, content `--gutter` from the edges; hovered row tinted (`--g-1`, like every `table.wt`).
3. Pagination `nav.pager`, centred, above and below the table: one `.btn.sz-sm` button per hundred, all of the same width (`--pg-w`), labelled by
   hundred (“1-100”, “101-200”…; with filters, the overall ranks covered, “3-510”), current page in `.solid` with `aria-current="page"`; the page is kept in
   the address (`?page=2`) and reset to 1 when the filters change. From the bottom bar, back to the top one. Always on one line: when the ten hundreds do not fit
   (less than 892 px, container query), two arrows appear at each end (`.nav`: first and previous, next and
   last; disabled when there is no such page) and the hundreds scroll between them (`.pg-strip`), the current one in the middle (`stripAt()`), the others without border or background, like `.quiet`.

No score and no explanation of the calculation on this page, by editorial choice.

Screenshot: [web-ranking.png](screenshots/web-ranking.png), [mobile-ranking.png](screenshots/mobile-ranking.png).

## World map `#/map` (`/map/`)
1. `.ph` band: breadcrumb, “World map”, instructions (click, Ctrl + scroll or pinch, drag, “Country” field; on a touch screen: tap, two fingers).
2. `.map-bar` bar: “Random country” (among the countries that have artists with the other filters; replaces the countries
   chosen) and zoom (`.map-z`: +, −, whole world; + doubles the zoom, up to × 16, i.e. four clicks).
3. `.map-frame` map with no background or outline (the sea is the page, edges faded by a mask when zoomed in): SVG
   built once per language from `assets/world.js` (loaded on the first visit), zoom and position kept from one
   render to the next; the “Map” button in the header (and the footer link) resets it to the whole world, without framing the countries already chosen. Countries coloured in seven levels by number of artists (`MAP_STEPS`: 1, 5, 10, 25, 50, 100, 500+;
   `--map-1` to `--map-7`, from pale yellow to very dark turquoise, the reverse in dark mode), chosen countries `--map-on`,
   micro-states as 5 px dots. The wheel alone scrolls the page (brief `.map-hint` message “Ctrl + scroll to
   zoom”). Hover: outline and bubble (flag, name, number of artists) near the cursor. Keyboard: Tab through the countries that
   have artists (bubble in the centre), Enter or Space to choose. A left click
   adds the country to the `country` filter, a second one removes it; a country added elsewhere (“Country” field, list, address)
   is brought into view.
4. `.map-leg` legend under the map (threshold under each box, range on hover).
5. With no country chosen: “Best represented countries” (`data-pick` links) on two full rows (`data-rows="2"
   data-fit`, recomputed when the width changes). With countries: for each, its artists as pills on three
   rows, then “Show the other N” (`data-rows="3"`).

## Genealogy `#/graph` (`/graph/`)
Main site only; code in `src/graph.js`, links in `data/lineage.txt`. Links to it: “Graph” button in the header, figures line in the band of a family, “General information” of a subgenre (no room for a sixth link in the mobile footer).
1. `.ph` band. No search field of its own: here, the search of the header leads to the families and subgenres of the genealogy (its placeholder says so), and to the pages of the artists, last. A subgenre is opened from its own box, a family from the link in the subtitle.
2. `/graph/`: the families and their strongest influences. A region with traditional music has two boxes of the same colour, to the same page: traditional (`.gr-b.trad`, name in italics followed by a small “(traditional)” unless it already says so, at the very top) and “Modern”, further down. “Classical music” (`.other`, colours of the classical site) is at the top too; it is not a link. In all the trees, an arrowhead at the child's end of each line.
   `/graph/<family>/`: its subgenres (traditional music in italics, at the top) and those of other families from which they come directly.
   `/graph/<subgenre>/`: in a strip of another shade at the bottom of the band, its complete main line, from the starting point to the subgenre (`.gr-line`, plain text with links, on a single line; too long for the width, “…” replaces the genres of the middle and the `#graphFold` button on the right (bold text, no pill), “Expand” / “Collapse”, shows them all, scrolling sideways, without changing the height of the strip (`--gr-line-h`); when the page scrolls, it is the only part of the band that stays, stuck below the header; nothing for a starting point), then up to three generations of ancestors above and two of descendants
   below (12 direct descendants at first, “Show all” beyond that).
3. `.gr-frame` drawing (SVG): family tree from top to bottom, right-angled lines, links of one parent on a shared trunk; a line leaves a box and arrives on it where it is straightest, at least 24 px from the corners (`graphStraighten()`); a generation wider than
   the page takes several rows, laid out again when the width changes; it scrolls sideways only if it has to. Boxes `.gr-b` in the colour of their family (`--f-2`, the centre in `--fs`), thick line
   for the main origin, thin line for another influence. Hover or focus: the links of the box stand out; hover or keyboard focus: outline inside the box (the drawing would cut it outside), no underlining. A click makes the
   box the centre; the centre itself, marked “Open the page →” instead of its dates, leads to the page of the subgenre. Boxes without an artist that passes the filters are dimmed.
4. `.gr-leg` legend (`.card` inside): block in the top right corner (`--gr-leg-w`), like the general information of a subgenre: its title right below the rule of the band and in the same colour, no taller than its text, in view while scrolling; up to 1100 px wide and on mobile, card below the drawing.

Screenshot: [web-graph.png](screenshots/web-graph.png), [web-graph-subgenre.png](screenshots/web-graph-subgenre.png),
[mobile-graph.png](screenshots/mobile-graph.png).

## About `#/about`
1. `.ph` band: breadcrumb, “About” (no subtitle). Full-width `.lead.wide`
   introduction.
2. `p.lead` paragraph presenting the project (figures taken from the database).
3. `table.wt` tables: sources (MusicBrainz, Wikipedia, gueuleuses.com, listening links), album rankings (link
   to each list, address in `data/chart-lists.json`), licenses.

Links to this page: footer of every page (`.foot-nav`) and “Settings” drawer. Version number in the “Settings” drawer (“Version x.y.z”: `stats.version`, computed by `site_version()` in `build.py` from the git tags). No
explanation of the ranking calculation here either.

## API `#/api` (`/api/`)
1. `.ph` band: breadcrumb, “API”, “The site's data as JSON, read-only”.
2. `p.lead` paragraph: base address and figures taken from the database.
3. `table.wt` tables: addresses (links to an example of each file, in `code`), main fields.
4. Examples in `pre.code` blocks (curl, `fetch`), then rules as a list (GET only, CORS, updates, version,
   license, link to `docs/api.md`).

The page is served on `/api/`, next to the JSON files (`_site/api/index.html`, written by `pages()`). Linked from the
footer (`.foot-nav`).

## Page not found
Id missing from the database or address that does not exist (GitHub Pages' `404.html`, written by `build.py` from the same
template as the other pages): `notFound()`, `.p404` class on `body`. Full site header (search, random artist,
ranking, map, settings), without the filter column or, on mobile, its button; thicker `.ph` band (`--s-9` above and below the title), a
sentence and a `.btn.solid` button to the home page, centred; footer at the bottom of the screen.
