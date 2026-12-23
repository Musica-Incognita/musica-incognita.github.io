# Desktop layout (more than 1,000 px)

*English · [Français](../fr/design-system/web.md)*

![Home page on desktop](screenshots/web-home.png)

## General grid

```
┌───────────────────────────────────── header (85 px, sticky) ────────────────────────────────────┐
│ ◉ Musica Incognita      [ 🔍 Search for an artist…      / ]  ⚄ Random artist  ★ Album ranking  ◍ Map  ⚙ │
├──────────────┬──────────────────────────────────────────────────────────────────────────────────┤
│ Filters      │ (Active filters)                                                                 │
│ 280 px       │ ┌ full-width tinted band ────────────────────────────────────────────────────┐   │
│ sticky,      │ │ breadcrumb / title / subtitle                                               │   │
│ scrolls      │ └──────────────────────────── 4 px rule, family colour ───────────────────────┘   │
│ on its own   │ content (side margins --gutter: 16 to 40 px)              ┌ 300 px infobox ┐      │
│              │ (artist page: 380 px information column against the right edge, band to footer)   │
│ bg --page    │ bg --bg, left rule --line                                 └────────────────┘      │
└──────────────┴──────────────────────────────────────────────────────────────────────────────────┘
```

- `.layout`: `--side-w` (280 px) grid + the rest. The ☰ button hides the column (`body.side-off`), and the content then
  takes the full width; the choice is remembered.
- The filter column is sticky under the header and scrolls on its own (thin scrollbar); its header
  (“Filters” and fold button, no top margin) stays fixed when it scrolls; “Reset filters” is separated from the rest by
  spacing alone (no rule).
- `main`: `--bg` background, `--line` left rule, `--foot-p` bottom margin (as above the footer's signature). Content in `.w` with `--gutter` margins.
  The footer's rule runs from the filter column to the right edge of the screen (inner `--gutter` margins).

## Header
- One `--header-h` (85 px) line, sticky, `--bg` background, `--line` bottom rule, `0 --s-6` padding, `--s-3` gap.
- Order: logo + title (centred over the open filter column; they do not move when it is folded) · search (takes all the remaining space) · “Random artist” · “Album ranking” ·
  “Map” · “Graph” (main site) · “Settings” (cogwheel: theme and language). Buttons are as wide as their text, with the same
  `--s-3` gap between each of them and the search.
- Medium screen, to stay on one line: from 1,001 to 1,250 px, “Random artist”, “Album ranking”, “Map” and “Graph” all become round
  icon-only buttons together (label in a tooltip): either every button has its text, or none.
- The star of “Album ranking” has the colour of the other icons (gold everywhere else).
- Filter column: “Filters” title and, on the right, a button to fold it (arrow pointing outwards); once folded, it
  becomes a `--rail-w` rail that keeps only the menu button (☰). Opening and closing are animated in JS (width,
  `--dur-side`, `--ease-side`; no animation if the user asks for reduced motion), state remembered (`mi-side`).
- Mobile-only elements (“Filters” button, header of the filter drawer) are hidden; the mobile block shows them.

## Content
- **Home page**: centred band, then family cards in one, two or three columns of at least 330 px (`.cols`), `--s-4`
  gap; on two columns, the middle one is shared between the other two (see `FAM_COLS` in [foundations.md](foundations.md)).
- **Infobox**: floats to the right of the text (300 px), with text and lists flowing around it.
- **Tables**: real tables, visible headers, row hover.

## Breakpoints
- 1,000 px: switch to the mobile layout (see [mobile.md](mobile.md)); below that, the filters and the information column would leave too little room for the albums.
- From 1,001 to 1,250 px (tablet on its side): information column of 320 px instead of 380; on the artist page, long values on three lines instead of two if the screen is more than 700 px high.
- Home page columns: depending on the width of the content, not of the screen (container `.fams`): two from 676 px, three from 1022 px.
