# Foundations

*English · [Français](../fr/design-system/foundations.md)*

All the values below are CSS variables from the `:root` block of `src/style.css`, unless stated otherwise.

## Principles (header comment of `src/style.css`)

| Axis | Statement |
|---|---|
| Voice | Everyday: an independent record shop, for browsing through the bins |
| Idea | The coloured dividers of a record bin: every family has its colour, carried over to its pages |
| Image | The wall of families in solid colours on the home page; numbered, tinted sleeves for albums |
| Colour | White / near-black ink; family colour (oklch, one hue per family); slate grey for links; gold for ★ |
| Typography | Archivo 700 (headings) + Inter (text); Righteous for the site name only |
| Layout | Top bar + filters on the left; pages open with a tinted band, then the content; mobile: filters in a drawer, tables as cards |

## Themes

- `color-scheme: light dark`: the theme follows the system (“Auto”, the default). The “Settings” drawer in the header
  forces a theme (“Light”, “Dark”: `data-theme="light"` or `"dark"` on `<html>`, remembered in `localStorage`
  under `mi-theme`; “Auto” removes both).
- Every neutral colour is written `light-dark(<light>, <dark>)`.
- A small inline script in the `<head>` applies the remembered theme before the page is displayed, to avoid a flash.
- Browser bar (mobile): two `<meta name="theme-color">` (light and dark `--bg`) follow the system;
  a forced theme gives both of them its colour (`paintTheme()`).

## Neutral and semantic colours

| Token | Light | Dark | Use |
|---|---|---|---|
| `--bg` | `--g-0` | `--g-0` | Background of the content and the header |
| `--page` | `--g-1` | `--g-1` | Page background (filter column) |
| `--fg` | `#16161a` | `#ececf0` | Main text |
| `--mut` | `--g-7` | `--g-7` | Secondary text, counters, labels (readable up to level 4) |
| `--line` | `--g-3` | `--g-3` | Rules |
| `--line-strong` | `--g-6` | `--g-6` | Border of input fields (contrast of at least 3) |
| `--el` | depends on the surface | same | Background of an element that must stand out: two levels above its surface |
| `--el-on` / `--line-on` | `--g-1` (`--g-2` on level 1) / `--g-6` | `--g-3` / `--g-4` (`--g-4` / `--g-5` on level 1) | Background and outline of a hovered button: one level away |
| `--btn-line` | `--g-5` | none | Outline of buttons and pills: white and outlined in light mode, `--el` fill without an outline in dark mode |
| `--menu` | `--g-0` | `--g-1` | Background of floating menus (`--g-4` border) |
| `--box` | `--g-1` | `--g-1` | Surfaces: information block, home page and page bands, cards, code blocks |
| `--input` | `--g-0` | `--g-0` | Background of fields |
| `--link` | `#41475e` | `#b4b8c8` | Links (neutral slate grey), keyboard focus, ticked boxes, badge of the Filters button; equals `--fc` on the pages of a family, a subgenre or an artist (`main[data-fam]`), in each subgenre of the filtered search (`.fres[data-fam]`) and for the artist of a row in the aggregate ranking (`table.rk td[data-fam]`) |
| `--gold` | `#845800` | `#f0c050` | Star of ranked albums |
| `--gold-ink` | `#664300` | `#f0c050` | Text of ranking badges |
| `--gold-2`, `--gold-3` / `--el-gold` | gold at the lightness of greys 2 and 3 | same | Background of ranking badges (`--el-gold`, follows `--el`) and of the “Active filters” band (`--gold-2`) |
| `--svc-tidal` / `-ink` | `#111111` / `#eeeeee` | `#eeeeee` / `#111111` | Tidal listening link (background / text) |
| `--svc-spotify` / `-ink` | `#1ed760` / `#111111` | same | Spotify listening link |
| `--svc-youtube` / `-ink` | `#ff0033` / `#eeeeee` | same | YouTube Music listening link |
| `--svc-apple` / `-ink` | `#fa2d48` / `#eeeeee` | same | Apple Music listening link |
| `--svc-amazon` / `-ink` | `#34dde6` / `#111111` | same | Amazon Music listening link |
| `--svc-deezer` / `-ink` | `#a238ff` / `#eeeeee` | same | Deezer listening link |
| `--svc-qobuz` / `-ink` | `#0070ef` / `#eeeeee` | same | Qobuz listening link |
| `--comp-f` | `#a31a93` | `#f08ae0` | Female icon, heart in the footer |
| `--comp-m` | `#2459a3` | `#8cb4f0` | Male icon |
| `--comp-nb` | `#037b60` | `#6fd6b4` | Non-binary icon |
| `--comp-u` | `--mut` | `--mut` | Icon for an unverified composition |
| `--on-fc` | `#eeeeee` | (identical) | White text on a dark family fill |
| `--ink` | `#16161a` | (identical) | Ink text on a light family fill |
| `--shade` | `#111111` | (identical) | Base colour of shadows and of the scrim |
| `--scrim` | `--shade` at 47% | (identical) | Scrim behind the drawers: settings, filters (mobile) |
| `--logo` | `url(logo.svg)` | `url(logo.svg)` | Logo in front of the site title (the same in both themes) |

**Scales.** Greys, gold and each family share the same background levels (0 to 4), at the same lightness; only the hue changes. Greys go on to 7, with wider steps, for outlines and text:

| Level | Grey, light | Grey, dark | Lightness (light / dark) | Family | Use |
|---|---|---|---|---|---|
| 0 | `--g-0` `#eeeeee` | `#121214` | 0.949 / 0.18 | — | Content, header, fields |
| 1 | `--g-1` `#e4e4e6` | `#1c1c20` | 0.918 / 0.228 | `--f-1` | Surfaces: filter column, neutral bands, information block, hovered row |
| 2 | `--g-2` `#d8d8de` | `#28282e` | 0.885 / 0.279 | `--f-2` | Elements on level 0, family cards and bands |
| 3 | `--g-3` `#cdcdd4` | `#34343c` | 0.85 / 0.328 | `--f-3` | Elements on level 1, rules |
| 4 | `--g-4` `#c2c2cb` | `#41414b` | 0.816 / 0.379 | `--f-4` | Elements on level 2, menu borders |
| 5 | `--g-5` `#a1a1ad` | `#5a5a66` | 0.712 / 0.472 | — | Outline of buttons and pills (`--btn-line`, light mode) |
| 6 | `--g-6` `#777781` | `#767683` | 0.573 / 0.57 | — | Outline of fields (`--line-strong`) |
| 7 | `--g-7` `#4c4c55` | `#b2b2be` | 0.42 / 0.767 | — | Secondary text (`--mut`) |

No pure white or black: the site's white is `#eeeeee` (`--g-0` in light mode, `--on-fc`), its black `#111111` (`--shade`, listening services). The other light levels were darkened to match, to keep the same contrast steps.

**Two-level rule.** A small element that must stand out (button, pill, badge, segmented control, counter, chosen row of a menu) is
always two levels above its background: grey 2 on white, grey 3 on grey 1. Large surfaces (hovered row of a table or list,
band, column) are only one level above: on a wide area, two would look heavy. **Buttons and pills** (`.btn`, `.lsw`, listening links, `.pill`, `ul.inl li`) follow it in dark mode; in light mode, they are white with a
`--btn-line` outline (contrast of at least 1.9 with the surface), which sets them apart from grey labels (`.tag`). Components never choose their grey: they use `--el`, which each surface declares (“surfaces” block of
`src/style.css`). A new surface declares its `--el`, and `--el-gold` if it holds ranking badges.

Two levels are at least 1.18 apart in contrast, `--fg`, `--mut` and `--link` keep at least 4.5 on every level, family text (`--fc`) on levels
0 to 2. `tests/browser/test_contrast.py` checks it on every kind of page, in both themes, on desktop and mobile:
scales, elements against their background, hovered rows, menus, all the displayed text (WCAG AA), outline of the fields.

## Family colours

Every family of styles has a hue (oklch angle). On load, the JavaScript (`famVars()`) derives variables from it and
writes them to a generated style sheet (`<style id="fam-colors">`), as `[data-fam="<family>"]{…}` rules. Setting
`data-fam` on an element is enough to give it a family's colour: `#main` (current page), each `.portal` card on the
home page and each related artist's pill (the family of that artist, not of the page). The default values (hue 45°, home page and ranking) are declared in the `:root` of `src/style.css`. No `style`
attribute is used.

| Variable | Role |
|---|---|
| `--fcl` / `--fcd` | Text and rule colour, light / dark version |
| `--fsl` / `--fsd` | Fill (solid background) under text, light / dark version |
| `--on-fs` | Colour of the text placed on the fill: `--on-fc` (white) or `--ink` (ink) |
| `--fc` | `light-dark(--fcl, --fcd)`: card titles, album numbers |
| `--fs` | `light-dark(--fsl, --fsd)`: band of family cards and of the families in the filtered search, caption of the infobox, rule of the family, subgenre and artist bands |
| `--f-1` to `--f-4` | Scale of the family (`famScale()`), at the lightness of greys 1 to 4: page band and home page card (2), elements placed on them (4); 1 and 3 spare. Chroma reduced for tones that are not very colourful |

**Computing the vivid colours** (`vivid()`, `solid()`):
- text and rules: lightness 0.49 in light mode, 0.75 in dark mode, with the highest chroma an sRGB screen can display
  (capped at 0.21 and 0.18);
- fill: the most vivid colour possible, either dark under white text (contrast 4.5:1) or light under ink text (7:1). The
  light one wins as soon as it reaches 80% of the dark one's chroma, except for blues and purples (240 to 300°). For
  greens and cyans (120 to 235°), the light fill is limited to a lightness of 0.80 and a chroma of 0.15, to avoid a
  fluorescent effect. A family can force the light fill (`light: true`, as pop and Asian pop do)
  or its lightness, text and fill alike (`l`, as jazz does: 0.42, darker, halfway between blues and soul);
- some families use a fixed **tone** rather than a vivid colour (`TONES`): black (metal), burgundy (hard rock, heavy metal & grunge, between the red of rock and the black of metal; slightly less tinted backgrounds), brown (Hip-Hop, Rap, R&B), denim blue (country & folk), olive (drum & bass, bass music), petrol (Middle East), grey (experimental & soundtracks, lighter than the black of metal). The black fill gets slightly lighter in the dark
  theme;
- links in a family's colour are in medium weight (`--fw-medium`), whatever the family, except those in the breadcrumb and the footer.

**Rainbow rule** (`--rainbow`, computed by the generated style sheet and copied into `:root` for display before that computation and for the catalogue;
an interface test checks that they are equal): horizontal gradient of the families' vivid colours (lightness 0.66), sorted
by hue starting from red, under the home page band and the page bands other than families, subgenres and artists (with the
`--box` background). Families with a tone do not appear in it.

**Arrangement on the home page** (`FAM_COLS`): three fixed columns of seven, eight and seven families, each with its own range:
1. red to indigo, then denim blue: guitars, blues, jazz and country;
2. brown, pink, coral pink, purple, acid yellow (house, techno and dance: the smiley of acid house), yellow and olive: rap (the largest family, at the top), pop, Asian pop, soul, then the three electronic families;
3. green to turquoise and sky blue: music from around the world, then grey: experimental and soundtracks.

On two columns, the middle one is split after Soul & Funk: rap, pop and soul end the first column (12 families), house,
techno and dance start the second (10).

Values read in the rendered page (light theme for the fill):

| Col. | Family | Id | Hue | Type | Light text `--fcl` | Dark text `--fcd` | Fill `--fsl` | Text on the fill |
|---|---|---|---|---|---|---|---|---|
| 1 | Rock | `rock` | 25° | vivid | `oklch(0.455 0.179 25)` | `oklch(0.75 0.146 25)` | `oklch(0.55 0.216 25)` | white `--on-fc` |
| 1 | Hard rock, Heavy metal & Grunge | `hard-rock-heavy-metal-grunge` | 20° | “burgundy” tone | `oklch(.385 .155 20)` | `oklch(.75 .12 20)` | `oklch(.39 .148 20)` | white `--on-fc` |
| 1 | Metal | `metal` | 0° | “black” tone | `oklch(.265 0 0)` | `oklch(.84 0 0)` | `oklch(.20 0 0)` | white `--on-fc` |
| 1 | Punk | `punk` | 50° | vivid | `oklch(0.455 0.117 50)` | `oklch(0.75 0.161 50)` | `oklch(0.73 0.177 50)` | ink `--ink` |
| 1 | Blues | `blues` | 264° | vivid | `oklch(0.455 0.210 264)` | `oklch(0.75 0.124 264)` | `oklch(0.49 0.276 264)` | white `--on-fc` |
| 1 | Jazz | `jazz` | 286° | vivid, fixed lightness | `oklch(0.385 0.210 286)` | `oklch(0.75 0.131 286)` | `oklch(0.42 0.236 286)` | white `--on-fc` |
| 1 | Country & Folk | `country-folk` | 250° | “denim” tone | `oklch(.425 .10 250)` | `oklch(.77 .09 250)` | `oklch(.53 .105 250)` | white `--on-fc` |
| 2 | Hip-Hop, Rap, R&B | `hip-hop-rap-rnb` | 55° | “brown” tone | `oklch(.405 .09 55)` | `oklch(.76 .08 60)` | `oklch(.45 .095 55)` | white `--on-fc` |
| 2 | Pop | `pop` | 352° | vivid, light fill forced | `oklch(0.455 0.183 352)` | `oklch(0.75 0.171 352)` | `oklch(0.74 0.180 352)` | ink `--ink` |
| 2 | Asian pop | `asian-pop` | 12° | vivid, light fill forced | `oklch(0.455 0.176 12)` | `oklch(0.75 0.149 12)` | `oklch(0.74 0.157 12)` | ink `--ink` |
| 2 | French chanson & Pop | `french-chanson-pop` | 328° | vivid | `oklch(0.455 0.203 328)` | `oklch(0.75 0.180 328)` | `oklch(0.75 0.250 328)` | ink `--ink` |
| 2 | Soul & Funk | `soul-funk` | 308° | vivid | `oklch(0.455 0.210 308)` | `oklch(0.75 0.163 308)` | `oklch(0.57 0.283 308)` | white `--on-fc` |
| 2 | House, Techno & Dance | `house-techno-dance` | 115° | vivid | `oklch(0.455 0.100 115)` | `oklch(0.75 0.165 115)` | `oklch(0.9 0.198 115)` | ink `--ink` |
| 2 | Electronic | `electronic` | 95° | vivid | `oklch(0.455 0.091 95)` | `oklch(0.75 0.149 95)` | `oklch(0.88 0.175 95)` | ink `--ink` |
| 2 | Drum & bass, Bass music | `drum-bass` | 105° | “olive” tone | `oklch(.415 .09 105)` | `oklch(.80 .10 105)` | `oklch(.45 .09 105)` | white `--on-fc` |
| 3 | Reggae & Caribbean | `reggae-caribbean` | 190° | vivid | `oklch(0.455 0.076 190)` | `oklch(0.75 0.126 190)` | `oklch(0.8 0.134 190)` | ink `--ink` |
| 3 | Latin America | `latin-america` | 165° | vivid | `oklch(0.455 0.093 165)` | `oklch(0.75 0.153 165)` | `oklch(0.74 0.150 165)` | ink `--ink` |
| 3 | Africa | `africa` | 146° | vivid | `oklch(0.455 0.135 146)` | `oklch(0.75 0.180 146)` | `oklch(0.7 0.150 146)` | ink `--ink` |
| 3 | Middle East, Maghreb & Asia | `middle-east-maghreb-asia` | 195° | “petrol” tone | `oklch(.415 .08 195)` | `oklch(.80 .08 195)` | `oklch(.45 .085 195)` | white `--on-fc` |
| 3 | Western & Northern Europe | `western-northern-europe` | 212° | vivid | `oklch(0.455 0.077 212)` | `oklch(0.75 0.127 212)` | `oklch(0.8 0.135 212)` | ink `--ink` |
| 3 | Eastern Europe & Balkans | `eastern-europe-balkans` | 234° | vivid | `oklch(0.455 0.092 234)` | `oklch(0.75 0.148 234)` | `oklch(0.74 0.150 234)` | ink `--ink` |
| 3 | Experimental & Soundtracks | `experimental-soundtracks` | 0° | “grey” tone | `oklch(.435 0 0)` | `oklch(.77 0 0)` | `oklch(.53 0 0)` | white `--on-fc` |
## Typography

| Token | Value |
|---|---|
| `--disp` | `"Archivo", system-ui, sans-serif` (headings, figures) |
| `--txt` | `"Inter", system-ui, -apple-system, "Segoe UI", sans-serif` (text) |
| `--brand-font` | `"Righteous", var(--disp)` (site name in the header and preview images; file reduced to the letters of the name) |
| `--flag` | `"Twemoji Country Flags"` (flags only) |
| `--mono` | `ui-monospace, "SF Mono", Menlo, Consolas, monospace` (code: system fonts, nothing to download) |

Fonts are self-hosted in `src/static/assets/fonts/` (served from `assets/fonts/`) (no request to Google), declared by the `@font-face` rules at the top of
`src/style.css`: variable files, one per alphabet (Latin, extended Latin, Vietnamese; plus Cyrillic and Greek for
Inter), each downloaded only if the page contains a character in its range. The two Latin files are preloaded
(`<link rel="preload">` in `src/index.html`). Available weights: Archivo 600 to 800; Inter 300 to 800 (the files go from 100 to 900).
Licenses: `src/static/assets/fonts/OFL-Archivo.txt`, `OFL-Inter.txt`, `OFL-Righteous.txt`.

**Weights**

| Token | Value | Main uses |
|---|---|---|
| `--fw-light` | 300 | Breadcrumb, and text of 16 px or more only: introductions (`p.lead`), album years on the artist page |
| `--fw-regular` | 400 | Running text (`body`), all small text, site name (Righteous, a single weight), buttons, search field, ranking badge, infobox headers |
| `--fw-medium` | 500 | Group headings, table headers, names in tables, language selector |
| `--fw-semibold` | 600 | `h3` section headings, infobox title, card titles |
| `--fw-bold` | 700 | Page titles, family cards, positions |
| `--fw-black` | 800 | Home page band (title and key figures) and families in the search suggestions |

**Size scale**

Sizes in `rem` in the code (16 px = 1 rem), given in px here: they follow the text size chosen in the browser, like the
heights of the controls and of the header, and the width thresholds of the media and container queries.

| Token | Value | Main uses |
|---|---|---|
| `--t-2xs` | 11 px | xs pills (component scale) |
| `--t-xs` | 12 px | Counters, sm pills, footer, positions in rankings |
| `--t-sm` | 13 px | Group headings (filters, table headers, infobox subheadings), breadcrumb, infobox, “Active filters” band, subgenres in cards |
| `--t-ui` | 14 px | Buttons, menus, md pills, tables, filter column |
| `--t-body` | 15 px | Running text |
| `--t-lead` | 16 px | Leads (`p.lead`), search field, album titles, album numbers |
| `--t-md` | 18 px | Infobox caption, ranks in the ranking; `h3` on mobile |
| `--t-lg` | 22 px | `h3`, site title, titles of family cards |
| `--t-xl` | 24 to 36 px (`clamp`, 2.6 vw) | Figures in the home page band |
| `--t-2xl` | 30 to 46 px (`clamp`, 4.2 vw) | `h2` (page title) |
| `--t-3xl` | 32 to 56 px (`clamp`, 4.6 vw) | Home page title |
| `--t-title-mob` | 14 to 18 px (`clamp(--t-ui, 4.4 vw, --t-md)`) | Site title on mobile |

**Line heights and tracking**

| Token | Value | Use |
|---|---|---|
| `--lh-none` | 1 | Site title, language buttons, `/` key, composition icons |
| `--lh-tight` | 1.05 | Page titles |
| `--lh-card` | 1.1 | Titles of family cards |
| `--lh-snug` | 1.2 | `h3`, md pills, infobox caption |
| `--lh-body` | 1.55 | Running text |
| `--tr-display` | −0.025 em | Page titles |
| `--tr-title` | −0.015 em | `h3`, site title, family cards, figures |
| `--tr-caps` | 0.04 em | EN / ES / FR buttons |

**Text styles**

| Element | Style |
|---|---|
| `h2` (page title) | Archivo 700, `--t-2xl`, `--lh-tight`, `--tr-display` |
| `h3` (section) | Archivo 600, `--t-lg`, `--lh-snug`, `--tr-title`, top margin `--s-7`; an optional `<small>` in Inter 400 `--t-ui` `--mut` |
| Site title | Righteous 400 (`--brand-font`), `--t-brand` (30 px), line height 1, on two lines, vinyl at `--logo-size` (56 px), left-aligned with the content of the filter column (`--s-6` margin); 80 px header |
| `p.lead` (lead) | `--t-lead`, `--text-w` (72 characters) wide at most |
| Group heading | Inter 500 `--t-sm`: filter labels (`--fg`), table headers and infobox subheadings (`--mut`) |
| `.sub-t`, `.hat` (subtitle, introduction of a list) | `--t-ui`, `--mut` |
| `.crumb` (breadcrumb) | `--t-sm`, `--mut`, links in the same colour |
| `.meta`, `.empty` | `--mut` |
| Body | Inter `--t-body` / `--lh-body`, colour `--fg` |
| Links | `--link` (the family's colour on its pages and for artists in the ranking, that of the artist in a related artist's pill, slate grey elsewhere), not underlined, except the grey links in text (paragraphs, `td.t` outside any `[data-fam]`: home page, About, API; not the filtered search), permanently underlined with a faded line (`--link-line`), in the weight of the text (500 in the home page note); underlined on hover (offset `--underline-offset`, 3 px) |

## Spacing (4 px steps)

| `--s-0` | `--s-1` | `--s-2` | `--s-3` | `--s-4` | `--s-5` | `--s-6` | `--s-7` | `--s-9` |
|---|---|---|---|---|---|---|---|---|
| 2 px | 4 px | 8 px | 12 px | 16 px | 20 px | 24 px | 32 px | 48 px |

(`--s-8`, 40 px, removed: no longer used since the margin under the footer moved to `--s-5`, then to `--foot-p`.)

Side margin of the content: `--gutter-wide` = `clamp(16px, 3vw, 40px)` around the cards of the home page; `--gutter` everywhere else: half of it on desktop,
the same on mobile. Breadcrumb, title, section headings, text, lists and tables all start at `--gutter` from the edge (`test_same_left_edge`). Top margin of the home page band: `--hero-pad` =
`clamp(--s-6, 3.5 vw, --s-9)`.

## Radii, strokes, shadows, focus

| Token | Value | Use |
|---|---|---|
| `--r-sm` | 6 px | Menu options, `/` key |
| `--r-md` | 12 px | Floating menus, family cards, infobox, filter band, mobile cards |
| `--r-lg` | 16 px | lg and xl `.card` cards (reserved) |
| `--r-pill` | 20 px | Buttons, fields, pills, language selector (its segments: `--s-0` less, to stay parallel) |
| `--bw` | 1 px | Borders and rules |
| `--bw-strong` | 2 px | Keyboard focus outline |
| `--bw-accent` | 4 px | Coloured rule under the page and home page bands |
| `--shadow-pop` | `0 10px 30px`, `--shade` at 13% | Floating menus |
| `--shadow-drawer` | `2px 0 24px`, `--shade` at 27% | Drawers: settings, filters (mobile) |
| `--ring` | 4 px halo, `--fg` at 8% | Focus of input fields |
| `--focus-offset` | 2 px | Offset of the focus outline |
| `--underline-offset` | 3 px | Offset of link underlines |
| `--link-line` | 45% | Share of the link colour in the permanent underline of grey links in text |
| `--o-faint` | 0.2 | Links of the genealogy that do not concern the hovered box (`.gr-frame.hot`) |
| `--o-dim` | 0.4 | Opacity of a dimmed element (`.dim`) |
| `--o-soft` | 0.7 | Opacity of the cross of selections (1 on hover) |

Keyboard focus (`:focus-visible`): `--bw-strong` outline in `--link`, offset by `--focus-offset`. Fields use instead a
multicoloured border (`--rainbow` under a transparent border) and the grey `--ring` halo.

## Accessibility

Checked on every kind of page of both sites by `tests/browser/test_accessibility.py` (axe-core rules, keyboard, large text, high contrast) and, for colours, `test_contrast.py`.

- **Keyboard**: first stop, “Skip to content” (`#skip`), shown only when it has the focus. What is hidden by a collapsed block is out of reach (`hidden`, or `data-cut` in the
  `.clip` blocks). An element reached stops below what is stuck at the top of the page (`--stuck-h`, measured, in `scroll-padding-top`). If the element used goes away, the focus
  goes to what replaces it, otherwise to the title of the page.
- **Map**: a single stop for Tab, then the arrows from one country to another (alphabetical order), Home, End or a first letter; Enter to choose.
- **Screen readers**: number of results announced after a change of filter (`#live`, `role="status"`); every “Show more” button says its state (`aria-expanded`); text for
  them only: class `.vh`.
- **Text size of the browser**: followed by all the texts (`rem`). **High contrast** (Windows, `forced-colors`): what is chosen takes the selection colours of the system.
- Accepted exception: in the filtered search, the name of a subgenre is a link inside the band that collapses it; both can be reached with the keyboard.

## Dimensions

The three scales `--ctl-h-*`, `--icon-*` and `--check-*` feed the xs to xl sizes of the components (see
[components.md](components.md#size-scale)); the default tokens (`--control-h`, `--icon`, `--check`) point to their md step.

| Token | Desktop | Mobile | Use |
|---|---|---|---|
| `--ctl-h-xs` … `--ctl-h-xl` | 28 / 32 / 40 / 48 / 56 px | 32 / 36 / 44 / 48 / 56 px | Scale of control heights (buttons, fields, language selector) |
| `--icon-xs` … `--icon-xl` | 14 / 16 / 20 / 24 / 28 px | same | Icon scale |
| `--tile-ico` | 36px | same | Family icon in the title of a home page card |
| `--check-xs` … `--check-xl` | 12 / 14 / 16 / 20 / 24 px | same | Checkbox scale |
| `--control-h` | 40 px (`--ctl-h-md`) | 44 px | Default height of ordinary buttons and fields |
| `--control-h-lg` | 48 px (`--ctl-h-lg`) | 48 px | Search field outside the header |
| `--control-h-head` | 44 px | 44 px | Search field and buttons of the header: same height |
| `--icon` | 20 px (`--icon-md`) | 20 px | Icons of buttons and of the magnifying glass |
| `--logo-size` | 56 px | 36 px | Logo in front of the title |
| `--head-p` | - | 15 px | Space above, between and below the two lines of the header (rule included) |
| `--brand-w` | - | 4.75 em | Width of the site name, just above its real width: starting point of its folding when the search is in use |
| `--check` | 16 px (`--check-md`) | 20 px (`--check-lg`) | Checkboxes |
| `--header-h` | 85 px | (automatic height) | Height of the header |
| `--foot-p` | 15 px | 15 px | Top and bottom margin of the footer (`--s-4` minus `--bw`) |
| `--side-w` | 280 px | (drawer) | Width of the filter column |
| `--infobox-w` | 300 px | 100% | Width of the infobox (subgenre) |
| `--info-col-w` | 380 px (320 px up to a 1,250 px screen) | 100% | General information column (artist and subgenre pages): at least this width, it takes what the list leaves |
| `--list-w` | 1,100 px | - | Widest list of albums or works: on a large screen, the listening links stay close to the titles (pages without an information column: from a 1,600 px screen) |
| `--info-th-w` | 40% of `--info-col-w` | - | Width of the labels of the information column, the same on a large screen |
| `--gr-leg-w` | 260 px | 100% | Legend of the genealogy |
| `--gr-line-h`, `--gr-line-p` | 52 px (40 px on a touch screen) | same | Main line strip (genealogy): fixed height, space above the text |
| `--band-h` / `--foot-h` | measured | - | Heights of the band and the footer, written by `src/app.js` (`#dyn` style sheet): height of the sticky `.pg-box` block |
| `--top-h` / `--title-h` | - | measured | Heights of the header and of the title (ranking, map), written by `src/app.js` (`#dyn`): position of the stuck bands |
| `--cut-lines` | - | 5 | Lines shown of the subtitle of the filtered search |
| `--list-lines` | - | 3 | Lines of rankings shown in the subtitle of the ranking |
| `--intro-fs` | - | 14 px at most | Text size of the first line of that subtitle: fits on one line in every language |
| `--foot-sep` | 28 px | 28 px at most | Width of a “\|” between two footer links, space included; shrinks when the line is too long |
| `--foot-fs` | - | 12 px at most | Text size of the footer links: smaller only below about 350 px, to stay on one line |
| `--pg-w` | 82 px | 82 px | Width of the page buttons of the ranking, that of the widest (“901-1000”) |
| `--pg-min-w` | 60 px | 60 px | Smallest width of a hundred in the scrolling strip of the ranking pages |
| `--pg-third` | a third | a third | Width of a hundred in that strip, between `--pg-min-w` and `--pg-w`: three at a time on a phone |
| `--name-pad` | ≈ 27px | - | Mobile, artist page with no band or member to show: margin above and below the name (the empty line shared out) |
| `--info-unit` | computed | 0 | Share of height of one line of text in the artist page infobox (block in `--info-lines` shares) |
| `--info-lines` | 10 (14 from 1,001 to 1,250 px) | 0 | Lines of text reserved in the artist page infobox |
| `--cap-p` | `--s-4` minus half of `--sub-h`, plus `--cap-more`; between `--s-1` and `--s-4` | `--s-4` | Top and bottom margin of the infobox caption |
| `--sub-h` | measured | 0 | Height of the artist page subtitle (bands or members; at least one line) |
| `--cap-more` | `--s-1` (0 below 640 px high) | 0 | Margin added above and below the caption |
| `--cap-h` | computed | computed | Height of that caption, taken off the block before it is shared out |
| `--v-lines` | 1 | 1 | Lines of text reserved per value in the artist page infobox (2 on `tr.l2`) |
| `--gutter` | ½ `--gutter-wide` | `--gutter-wide` | Side margin of the pages, and side padding of the full-width lists and tables |
| `--rk-pos-w` | 30 em | (cards) | “Positions in the rankings” column of the aggregate ranking |
| `--res-art-w`, `--res-orig-w`, `--res-lk-w` | 26%, 15% of the window (124 px at least), 160 to 192 px | (cards) | Artist, Origin and listening columns, the same in every table of the filtered search |
| `--rk-pos-lines` | 3 | (cards) | Minimum height of a row in the aggregate ranking, in lines of positions |
| `--wt-lines` | 2 | (cards) | Minimum height of a row in artist and subgenre tables, in lines of text |
| `--search-w` | 720 px | (full width) | Maximum width of the search |
| `--text-w` | 72 ch | 72 ch | Maximum width of a lead |
| `--label-w` | 40% | 40% | Label column of the infobox |
| `--menu-h` | 280 px | 280 px | Maximum height of a drop-down list |
| `--sugg-h` | 60 vh | 60 vh | Maximum height of search suggestions |
| `--sugg-w` | - | screen minus `--s-3` on each side | Width of the search suggestions |
| `--sugg-min` | - | 20 rem | Same, at least, on a phone held sideways |
| `--drawer-w` | (unused) | `min(330px, 86vw)` | Width of the filter drawer |
| `--viewport-h` | 100 vh | 100 vh | Screen height (filter column, layout) |
| `--chev`, `--chev-gap`, `--chev-bw`, `--chev-rot` | 6 px, 5 px, 1.6 px, 45° | same | Chevron of the style tree: size, margin, stroke, angle (closed: `-45°`, open: `45°`) |
| `--clip-lines` | 2 | same | Visible lines of a closed `.clip` block |
| `--tile-lines` | 3 | same | The same, in a family card on the home page |
| `--inline-ico-size`, `--inline-ico-shift` | 1 em, −0.14 em | same | Composition icon: height and vertical shift |
| `--star-shift` | −0.22 em | same | Star of ranked albums in text: vertical shift (optically centred on “Title (year)”) |
| `--dur` | 0.2 s | 0.2 s | Duration of transitions (chevrons, drawers) |

## Stacking (z-index)

| Token | Value | Element |
|---|---|---|
| `--z-sticky` | 4 | Family rule stuck under the header (`.ph-line`) |
| `--z-header` | 5 | Sticky header |
| `--z-menu` | 10 | Floating menus (suggestions, multiple-choice lists) |
| `--z-scrim` | 15 | Scrim of the drawers |
| `--z-drawer` | 20 | Drawers: settings, filters (mobile) |
| `--z-pass` | 30 | Transition screen between the two sites |

## Values allowed as they are

Outside the `:root` block, only these structural values are still written directly (they describe a geometry, not a
design choice): `0`; `1` (full opacity, `flex:1`, `border-image` slicing); `-1` in a `calc()` that negates a token;
`100%`, `1fr`, `minmax(0, …)`; centring with `top:50%` + `translateY(-50%)`; `width:1%` (column fitted to its content);
`-105%` (drawer off screen); grid line numbers (`grid-area`); the four columns of figures in the home page band; the
`62.5rem` threshold (1,000 px) of media queries and those of container queries (a CSS variable cannot be used there); the geometry of SVG icons (`viewBox`,
`stroke-width`). Everything else goes through a token. The automatic check also looks for unitless numbers (weights,
z-index, line heights, angles).


Transitions are turned off when the system asks for reduced motion (`prefers-reduced-motion`).

## Icons

- **Composition** (`ICO`, inline SVG, 1 em high, 1.7 stroke): female ♀ (`--comp-f`), male ♂ (`--comp-m`), mixed
  (both side by side), non-binary (circle and line, `--comp-nb`), not verified (question mark, `--comp-u`). Always SVG, never Unicode characters, for
  alignment.
- **Buttons**: line SVG (`stroke-width` 2 to 2.4, rounded ends) in `currentColor`: menu, magnifying glass, die
  (“Random artist”), star (“Album ranking”), cogwheel (“Settings”), filters, copy, tick, cross.
- **Star** (`ICO_STAR` in `main.js`): line SVG like the other icons, in `--gold` (`.star`), marks ranked albums; in text,
  size and baseline of the composition icons (`--inline-ico-size`, `--inline-ico-shift`).
- **Chevron** of the families in the filters: a small angle drawn in CSS (border), which rotates when opened.

## Logo

A charcoal vinyl record with grooves, a colour-wheel label (pink, orange, green, blue, purple), soft reflections and a
marked light edge. A single logo, legible on a light background as well as on a near-black one (the former dark variant,
now the only logo). Files, in `src/static/` (copied into the site by `build.py`): `assets/logo.svg` (tab and header, generated by
`scripts/logo.py`) and its derivatives, generated by `scripts/icons.py`:
- transparent background: `assets/logo-32.png`, `logo-192.png`, `logo-512.png` (the 512 is used as the GitHub avatar), `favicon.ico`;
- opaque `#121214` background (the dark theme's): `apple-touch-icon.png` at the root (180 px, record at 86%, iOS home
  screen, which handles transparency badly) and `assets/icon-maskable-512.png` (record at 72%, within the safe zone of
  masked Android icons).
It is displayed at `--logo-size` in front of the title “Musica Incognita”.

## Flags

Country emoji drawn by the Twemoji Country Flags font (`--flag`, Unicode range of flags only), so that they also show on
Windows and Linux. They come before the country name (`countryF()`), separated by a non-breaking space. CC BY 4.0 license,
credited in an HTML comment and in the README, never in the footer.
