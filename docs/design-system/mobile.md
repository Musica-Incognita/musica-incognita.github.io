# Mobile layout (1,000 px or less)

*English · [Français](../fr/design-system/mobile.md)*

Anything not listed here is identical to the desktop. Rules are in the `@media (max-width:62.5rem)` (1,000 px) block of
`src/style.css`: it is the only breakpoint. Mobile-only elements (`.mob`, `aside .drawer-top`) are hidden by default and
shown in that block.

| Home page | Filter drawer | Subgenre | Ranking |
|---|---|---|---|
| ![](screenshots/mobile-home.png) | ![](screenshots/mobile-filter-drawer.png) | ![](screenshots/mobile-subgenre.png) | ![](screenshots/mobile-ranking.png) |

## Modified tokens
- `--control-h`: 44 px (instead of 40); `--check`: 20 px (instead of 16). Larger touch targets.

## Two-line header
```
┌───────────────────────────────────────────────┐
│ ◉ Musica    [ 🔍 Search for an artist…      ]  │
│   Incognita                                   │
│ (  ⚟  )  (  ⚄  )  (  ★  )  (  ◍  )  (  ⚙  )   │
└───────────────────────────────────────────────┘
```
- Wrapping row (`flex-wrap`), automatic height, `--s-3` side margins, same space (`--head-p`, 15 px) above, between and below the two lines, rule included: 133 px in all. The page (`body` as a column) fills the visible screen
  (`--viewport-h`: `100dvh`) and the content takes the rest: a short page does not scroll.
- Line 1: logo + site name on two lines (`--t-title-mob`; below 360 px, logo only, name kept for screen readers), then the search, which
  takes the rest; its suggestions use the full width of the screen. While the search has the focus, the site name
  folds away in `--dur` (the logo stays) and the search widens; the reverse on leaving it (no animation if the user asks for reduced motion).
- Line 2: six icon-only pills of the same width, sharing the whole line, `--s-2` apart (`--s-1` up to 360 px): “Filters”
  (with a badge for the number of active filters: `--link` dot), “Random artist”, “Album ranking”, “Map”, “Graph” (main site only: five pills on the classical one), “Settings” (same drawer as on desktop).
- Phone held sideways (560 px wide or more, less than 480 px high): a single row, logo and name (logo only up to 640 px on the main site), search, then the round buttons; 75 px instead of 133. The suggestions start from the left edge of the search.
- Hidden: the ☰ button, the labels of “Album ranking”, “Map”, “Graph” and “Random artist”, the `/` key.
- Fields in `--t-lead` (16 px), to avoid iOS's automatic zoom; placeholder in `--t-ui`.

## Filters in a drawer
- The column becomes a drawer fixed on the left (`--drawer-w`: 330 px or 86% of the screen), `--bg` background, `--shadow-drawer` shadow, hidden when closed (shadow included),
  opened by the “Filters” button (slides in `--dur`).
- `--scrim` behind it; the page no longer scrolls while the drawer is open.
- At the top of the drawer: “Filters” and a “Close” button.
- Taller lines: checkboxes and subgenres with `--s-2` padding, list options with `--s-3`, `--t-body` text.

## Content
- `main` without a rule; full-width content.
- `h3` in `--t-md`.
- Pages with an information block (artist, subgenre, repertoire, work, composer): the content first, the block after it. The main facts are in a strip
  (`.facts`) against the band: country, composition, dates and subgenre for an artist.
- Artist page: band reduced to the name, centred, like the strip;
  “Essential albums” and “Related artists” headings centred. Artist with no band or member to show: name centred vertically
  in the band, which keeps the same height.
- Family, subgenre and artist: no breadcrumb, for a lower band; the family or the subgenre stays within reach in the strip of the main facts.
- Family, subgenre, artist, filtered search, About and API: the whole band (`.ph.stay`, with its rule) stays stuck under the header when scrolling, without moving at all.
- Home page: a single column of cards, two on a tablet (content of 676 px or more); key figures closer together (`--s-4`). When scrolling, the band goes from expanded to collapsed: title and introduction leave the screen, only the key figures stick under the header, above the cards. The triangle then points down: it goes back to the top, expanded.
- Stuck bands: not on a screen less than 480 px high (phone held sideways), which they would fill.
- Ranking and world map: breadcrumb and title do not move, the subtitle slides beneath them, then the rainbow rule
  (`.ph-line.rainbow`) sticks under the title (`.ph.roll`, `.ph-t`).
- Ranking: subtitle on four lines, the introduction on one (`.intro`, `--intro-fs`), then `--list-lines` (3) lines of rankings, the longest
  first, cut with “…” after the last name that fits in full (`listsClip()`; all of them are on the About page); pages on one line: “first” and “previous” arrows on the left edge, “next” and “last” on the right edge, and between them the hundreds, three at a time, scrolling with a finger.
- World map: one finger scrolls the page, two fingers move and zoom the map; a finger that slides sideways shows “Two fingers to move the map” (`.map-hint`).
- Filtered search: subtitle (list of filters) cut to `--cut-lines` (5) lines, with “…”; the filters are in the drawer, a “Clear” button to the right of the title removes them all.
- **Infobox**: no longer floats, full width, after the content.
- **Tables as cards**: each row becomes a card (`--line` border, `--r-md` radius, `--box` background, `--s-3`
  padding); the header row disappears and each value is preceded by its label (“Origin: …”, in `--t-xs`
  `--mut`). The number and the name stay on the same line, the name in `--t-lead`. In the ranking, the rank and joint
  places are on one line.
