# Findings of the review and fixes

*English · [Français](../fr/design-system/findings.md)*

The December 2026 review had found 14 inconsistencies (the 15th was found later). They were handled in three rounds of fixing and
checking (rendering compared with the previous version, automatic checks, interaction tests). This table
keeps a record of each finding and of what was done.

| # | Finding | Status | What was done |
|---|---|---|---|
| 1 | Logo hard to see in the dark theme (black record on a near-black background) | Fixed | Charcoal record and a more marked edge; first a dark variant, then a single logo for both themes (the user's choice) |
| 2 | Group headings in two sizes (filters in `--t-sm`, table headers and infobox subheadings in `--t-xs`) | Fixed | All in Inter 500 `--t-sm`; only the colour changes (`--fg` in the filters, `--mut` elsewhere) |
| 3 | Light (ink text) and dark (white text) family fills mixed on the home page wall | Kept, intended | Each fill is the most vivid colour that keeps a contrast of 5:1 (white text) or 7:1 (ink text). Forcing everything dark would dull pop, punk, electronic and the green families, whose colours were chosen one by one. The rule is documented in [foundations.md](foundations.md#family-colours) |
| 4 | Unused tokens `--h` and `--s-10` | Fixed | Removed |
| 5 | Variables set by JavaScript missing from `:root` | Fixed | `--fcl`, `--fcd`, `--fsl`, `--fsd`, `--on-fs` (default hue 45°) and `--rainbow` are declared in `:root`, with a comment |
| 6 | About twenty hard-coded values outside `:root` | Fixed | New tokens: `--search-w`, `--col-min`, `--text-w`, `--label-w`, `--menu-h`, `--sugg-h`, `--drawer-w`, `--viewport-h`, `--hero-pad`, `--chev`, `--chev-gap`, `--chev-bw`, `--inline-ico-size`, `--inline-ico-shift`, `--underline-offset`, `--focus-offset`, `--t-title-mob`, `--tr-caps`, `--lh-none`, `--lh-card`, `--o-dim`, `--o-soft`, `--mix-tint`, `--mix-tile`. Still written directly, by nature: `100%`, `50%` (centring), `1%` (column reduced to its content), `-105%` (drawer off screen) |
| 7 | Hard-coded colours in shadows and the scrim | Fixed | `--shade` token (`#000`); shadows and scrim as `color-mix` of `--shade` (same opacities as before) |
| 8 | `style` attribute on family cards; suggestions shown through `style.display` | Fixed | Family colours in a generated style sheet (`[data-fam]`), set by the `data-fam` attribute; suggestions opened by the `.open` class. No `style` attribute and no `.style` left in the code |
| 9 | Duplicate `.crumb` rule | Fixed | A single rule |
| 10 | `.hlink` class without any style | Fixed | Removed from the HTML |
| 11 | Outdated comment in `src/style.css` (deleted artifact, breakpoint at 1180 px) | Fixed | Refers to `docs/design-system/`, states the only breakpoint (800 px then, 1,000 px today) and lists the component names |
| 12 | Two mechanisms to hide mobile elements | Fixed | A single one: `.mob`, `.drawer-top` and `#ov` are hidden by default and shown in the mobile block; the `min-width: 801px` query is gone |
| 13 | No stable component names | Fixed | Table of names and selectors at the top of [components.md](components.md), repeated in the header comment of `src/style.css` |
| 14 | Computation and values of family colours only in code comments | Fixed | Described in [foundations.md](foundations.md#family-colours), with the table of values |
| 15 | Hard-coded unitless values, missed by the first check (which only looked for numbers with a unit): line height `1` of the home page figures, weights 400 to 800, z-index 5/10/15/20, chevron angle, 2 lines of the clipped block | Fixed | Tokens `--lh-none`, `--fw-*`, `--z-*`, `--chev-rot`, `--clip-lines`; rendering unchanged |

## Visible changes

The fixes did not change the pages' DOM (apart from technical attributes) or the layout, except for:
- the header logo in the dark theme (finding 1);
- table headers and infobox subheadings, slightly larger (12 → 13 px, finding 2), which shifts the content below them a
  little.
