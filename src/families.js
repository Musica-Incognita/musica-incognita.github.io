// Families of the main site: colour of each one (computed for the light and dark themes), order on the home page, icon. Added after main.js
// (common.SCRIPTS). A new family is added to the three tables: FAM_COLOR, FAM_COLS, FAM_ICO

// ---------- colours ----------
// one colour per family (dividers of a record bin), used again on its pages, designed column by column:
// 1st column, from red to indigo: rock red, hard rock, heavy metal & grunge burgundy (between the
//   red and the black), metal black, punk orange, blues blue, jazz dark indigo (halfway between the blues and
//   the soul), country & folk denim blue;
// 2nd column, brown, pink, purple and yellow: Hip-Hop, Rap, R&B brown, pop pink, Asian pop coral pink, French chanson magenta, soul & funk purple, house, techno & dance acid yellow
//   (the smiley of acid house), electronic yellow, drum & bass and bass music olive;
// 3rd column, from green to azure blue: Africa green, Latin America emerald, reggae turquoise, Western & Northern Europe teal,
//   Eastern Europe & Balkans azure blue,
//   Middle East & Asia petrol, experimental & soundtracks grey.
// tone: computed tone (black, burgundy, brown, denim, olive, petrol, grey) instead of a bright colour; light: light solid area imposed;
// l: lightness imposed (light text and solid area).
const FAM_COLOR = { rock: { h: 25 }, 'hard-rock-heavy-metal-grunge': { h: 20, tone: 'burgundy' }, metal: { h: 0, tone: 'black' }, punk: { h: 50 }, 'country-folk': { h: 250, tone: 'denim' },
  'soul-funk': { h: 308 }, jazz: { h: 286, l: .42 }, blues: { h: 264 },
  pop: { h: 352, light: true }, 'asian-pop': { h: 12, light: true }, 'french-chanson-pop': { h: 328 }, 'house-techno-dance': { h: 115 }, electronic: { h: 95 },
  'drum-bass': { h: 105, tone: 'olive' }, 'hip-hop-rap-rnb': { h: 55, tone: 'brown' },
  africa: { h: 146 }, 'latin-america': { h: 165 }, 'reggae-caribbean': { h: 190 }, 'western-northern-europe': { h: 212 }, 'eastern-europe-balkans': { h: 234 },
  'middle-east-maghreb-asia': { h: 195, tone: 'petrol' }, 'experimental-soundtracks': { h: 0, tone: 'grey' } };
const FAMC = Object.fromEntries(DB.families.map((f, i) => [f.id, FAM_COLOR[f.id] || { h: (i * 137) % 360 }]));
// strongest chroma that the sRGB screen can show for this lightness and this hue (bright colours without clipping)
// OKLCH -> linear sRGB (r, g, b)
const toRGB = (l, c, h) => { const a = c * Math.cos(h * Math.PI / 180), b = c * Math.sin(h * Math.PI / 180);
  const L = (l + .3963377774 * a + .2158037573 * b) ** 3, M = (l - .1055613458 * a - .0638541728 * b) ** 3, S_ = (l - .0894841775 * a - 1.291485548 * b) ** 3;
  return [4.0767416621 * L - 3.3077115913 * M + .2309699292 * S_, -1.2684380046 * L + 2.6097574011 * M - .3413193965 * S_, -.0041960863 * L - .7034186147 * M + 1.707614701 * S_]; };
const inGamut = (l, c, h) => toRGB(l, c, h).every(v => v >= 0 && v <= 1);
const vivid = (l, cap, h) => `oklch(${l} ${Math.min(cap, cMax(l, h)).toFixed(3)} ${h})`;
// Solid colour of a family (--fs): the brightest possible, either dark under light text #eeeeee (contrast 4.5:1), or light
// under ink text (7:1). The light one wins as soon as it reaches 80% of the chroma of the dark one, except for the blues
// and purples (240-300°), more intense when dark. Greens and cyans (120-235°): lightness ≤ .80 and chroma ≤ .15, otherwise fluorescent. --fcl / --fcd: colour of text and rules (light / dark).
const lum = (l, c, h) => { const [r, g, b] = toRGB(l, c, h); return .2126 * r + .7152 * g + .0722 * b; };
const cMax = (l, h) => { let lo = 0, hi = .4; for (let k = 0; k < 24; k++) { const m = (lo + hi) / 2; inGamut(l, m, h) ? lo = m : hi = m; } return lo * .97; };
const bestSolid = (h, l0, l1, ok, cap = 1) => { let best = null; for (let l = l0; l <= l1 + 1e-9; l += .01) { const c = Math.min(cap, cMax(l, h));
  if (ok(lum(l, c, h)) && (!best || c > best.c)) best = { l: +l.toFixed(2), c }; } return best; };
const solid = (h, preferLight) => { const green = h >= 120 && h <= 235, dark = bestSolid(h, .40, .60, y => .905 / (y + .05) >= 4.5), light = green ? bestSolid(h, .66, .80, y => (y + .05) / .0587 >= 7, .15) : bestSolid(h, .66, .90, y => (y + .05) / .0587 >= 7);
  const useLight = light && (preferLight || ((!dark || light.c >= .8 * dark.c) && !(h >= 240 && h <= 300)));
  const p = useLight ? light : dark; return { css: `oklch(${p.l} ${p.c.toFixed(3)} ${h})`, ink: useLight }; };
// tones: black (metal), burgundy (hard rock, heavy metal & grunge: backgrounds slightly less tinted, k), brown (Hip-Hop, Rap, R&B), denim blue (country), olive (drum & bass, bass music), petrol (Middle East), grey (experimental & soundtracks); the solid black gets a little lighter in the dark theme to stay visible
const TONES = { black: h => ({ fcl: 'oklch(.265 0 0)', fcd: 'oklch(.84 0 0)', fsl: 'oklch(.20 0 0)', fsd: 'oklch(.34 0 0)' }),
  burgundy: h => ({ fcl: `oklch(.385 .155 ${h})`, fcd: `oklch(.75 .12 ${h})`, fsl: `oklch(.39 .148 ${h})`, fsd: `oklch(.41 .15 ${h})`, k: .75 }),
  grey: h => ({ fcl: 'oklch(.435 0 0)', fcd: 'oklch(.77 0 0)', fsl: 'oklch(.53 0 0)', fsd: 'oklch(.53 0 0)' }),
  denim: h => ({ fcl: `oklch(.425 .10 ${h})`, fcd: `oklch(.77 .09 ${h})`, fsl: `oklch(.53 .105 ${h})`, fsd: `oklch(.53 .105 ${h})` }),
  olive: h => ({ fcl: `oklch(.415 .09 ${h})`, fcd: `oklch(.80 .10 ${h})`, fsl: `oklch(.45 .09 ${h})`, fsd: `oklch(.45 .09 ${h})` }),
  petrol: h => ({ fcl: `oklch(.415 .08 ${h})`, fcd: `oklch(.80 .08 ${h})`, fsl: `oklch(.45 .085 ${h})`, fsd: `oklch(.45 .085 ${h})` }),
  brown: h => ({ fcl: `oklch(.405 .09 ${h})`, fcd: `oklch(.76 .08 ${h + 5})`, fsl: `oklch(.45 .095 ${h})`, fsd: `oklch(.45 .095 ${h})` }) };
// scale of the family (--f-1 to --f-4): same lightness as the greys --g-1 to --g-4 of src/style.css, tinted; the rule of the two
// levels (an element, two levels above its background) therefore holds between greys and colours. Low-colour tones: hue reduced accordingly
const SCALE = [[.918, .022, .228, .025], [.885, .045, .279, .04], [.85, .07, .328, .05], [.816, .095, .379, .06]];
const famScale = (h, k = 1) => { const c = (l, t) => `oklch(${l} ${Math.min(t * k, cMax(l, h)).toFixed(3)} ${h})`;
  return SCALE.map(([l, t, ld, td], i) => `--f-${i + 1}:light-dark(${c(l, t)},${c(ld, td)})`).join(';'); };
const famVars = c => { const { h, tone, light, l } = typeof c === 'number' ? { h: c } : c;
  if (tone) { const t = TONES[tone](h); return `--fcl:${t.fcl};--fcd:${t.fcd};--fsl:${t.fsl};--fsd:${t.fsd};--on-fs:var(--on-fc);${famScale(h, t.k || Math.min(1, t.fcl.split(' ')[1] / .12))}`; }
  const fcl = vivid(+((l || .49) - .035).toFixed(3), .21, h), so = l ? { css: vivid(l, 1, h) } : solid(h, light);
  return `--fcl:${fcl};--fcd:${vivid(.75, .18, h)};--fsl:${so.css};--fsd:${so.css};--on-fs:${so.ink ? 'var(--ink)' : 'var(--on-fc)'};${famScale(h)}`; };
// family colours: a style sheet generated on loading ([data-fam=<family>] rules), without a style attribute;
// the default hue (45°) is declared in the :root of src/style.css
// rainbow rule: the bright colours of the families, sorted by hue starting from red (value copied into the :root
// of src/style.css, for what is shown before this script and for the catalogue: test_rainbow_rule_copied)
(() => { const st = document.createElement('style'); st.id = 'fam-colors';
  st.textContent = ':root{--rainbow:linear-gradient(90deg,' + DB.families.map(f => FAMC[f.id]).filter(c => !c.tone)
    .map(c => c.h).sort((a, b) => ((a - 20 + 360) % 360) - ((b - 20 + 360) % 360)).map(h => vivid(.66, .22, h)).join(',') + ')}\n'
    + DB.families.map(f => `[data-fam="${f.id}"]{${famVars(FAMC[f.id])}}`).join('\n');
  document.head.append(st); })();

// ---------- order on the home page ----------
// family cards: fixed columns, expanding a card moves nothing to another column. Related families together,
// the largest first, each satellite family right below its large one: guitars, blues, jazz and country,
// then rap, pop, soul and electronic, then music of the world. The middle column is in two groups: on three columns, one below
// the other; on two, rap, pop and soul end the first, electronic starts the second. A family missing from the table goes last.
const FAM_COLS = [['rock', 'hard-rock-heavy-metal-grunge', 'metal', 'punk', 'blues', 'jazz', 'country-folk'],
  ['hip-hop-rap-rnb', 'pop', 'asian-pop', 'french-chanson-pop', 'soul-funk'], ['house-techno-dance', 'electronic', 'drum-bass'],
  ['reggae-caribbean', 'latin-america', 'africa', 'middle-east-maghreb-asia', 'western-northern-europe', 'eastern-europe-balkans', 'experimental-soundtracks']];

// ---------- icons ----------
// icon of each family (titles of the tiles of the home page): an instrument, an object or a sign, as a line drawing like the other icons
const FAM_ICO = {
  'rock': '<path d="M21.5 2.5l-9 9M19.6 1.7l2.7 2.7"/><path d="M13.8 10.2c-1.2-1.5-3.1-1.3-3.7.2-.5 1.3-1.5 1.7-3 1.7-3 0-4.9 2-4.9 4.7 0 3 2.2 5 5 5 2.8 0 4.7-1.9 4.7-4.9 0-1.5.4-2.5 1.7-3 1.5-.6 1.7-2.5.2-3.7z"/><path d="M6.3 15.2l2.5 2.5"/>',
  'hard-rock-heavy-metal-grunge': '<rect x="4" y="2.5" width="16" height="19" rx="1.5"/><path d="M4 8h16"/><circle cx="12" cy="14.8" r="4"/><circle cx="12" cy="14.8" r="1.2" fill="currentColor" stroke="none"/><circle cx="7.5" cy="5.3" r="1" fill="currentColor" stroke="none"/><circle cx="10.5" cy="5.3" r="1" fill="currentColor" stroke="none"/><circle cx="13.5" cy="5.3" r="1" fill="currentColor" stroke="none"/><circle cx="16.5" cy="5.3" r="1" fill="currentColor" stroke="none"/>',
  'metal': '<path d="M5 14.5V3.7a1.6 1.6 0 0 1 3.2 0V10M15.8 10V4.7a1.6 1.6 0 0 1 3.2 0V15c0 4.2-2.7 7-7 7s-7-2.8-7-7"/><path d="M8.2 12.8v-2.7a1.9 1.9 0 0 1 3.8 0v2.7M12 10.1a1.9 1.9 0 0 1 3.8 0v4"/><path d="M5.2 13.7c.5-.6 1.2-.9 2-.9h5.6a1.7 1.7 0 0 1 0 3.4H10c0 1.5-.6 2.5-1.6 3.2"/>',
  'punk': '<circle cx="12" cy="12.5" r="8.7"/><path d="M5.5 22.5 12.3 2l6.2 20.5M2 15.3l20-1.6" stroke-width="2"/>',
  'house-techno-dance': '<circle cx="12" cy="12" r="9.5"/><path d="M6.6 13.6c.7 2.7 2.8 4.3 5.4 4.3s4.700-1.600 5.400-4.300"/><ellipse cx="9" cy="8.8" rx="1.1" ry="2" fill="currentColor" stroke="none"/><ellipse cx="15" cy="8.8" rx="1.1" ry="2" fill="currentColor" stroke="none"/>',
  'electronic': '<rect x="2.5" y="4" width="19" height="16" rx="2"/><path d="M7 7.5v9M12 7.5v9M17 7.5v9"/><path d="M5.3 13.5h3.4M10.3 9.8h3.4M15.3 12h3.4" stroke-width="3"/>',
  'drum-bass': '<ellipse cx="12" cy="11" rx="8.5" ry="3.3"/><path d="M3.5 11v6.2c0 1.8 3.8 3.3 8.5 3.3s8.5-1.5 8.5-3.3V11M7.5 14v5.8M16.5 14v5.8M12 14.3v6"/><path d="M9.5 10 3.5 2.8M14.5 10l6-7.2"/>',
  'hip-hop-rap-rnb': '<rect x="2" y="8" width="20" height="12.5" rx="2"/><path d="M6 8V5.5A1.5 1.5 0 0 1 7.5 4h9A1.5 1.5 0 0 1 18 5.5V8"/><circle cx="7.2" cy="14.8" r="2.7"/><circle cx="16.8" cy="14.8" r="2.7"/><path d="M11 11.3h2"/>',
  'soul-funk': '<path d="M11 1v3.5M9.6 4.5h2.8"/><circle cx="11" cy="13" r="8.5"/><path d="M3.4 9.3h15.2M2.5 13h17M3.4 16.7h15.2M11 4.5c-5 4.7-5 12.3 0 17M11 4.5c5 4.7 5 12.3 0 17" stroke-width="1.3"/><path d="M20.3 1.5l.8 2.1 2.1.8-2.1.8-.8 2.1-.8-2.1-2.1-.8 2.1-.8z" fill="currentColor" stroke="none"/>',
  'jazz': '<path d="M4 4.5c1-1.3 5.3-2.2 6.3.5.3.8.2 1.6.2 2.5v8.3c0 1.2.8 2 1.9 2s1.9-.8 1.9-2v-3.3L13 9.5h8l-1.7 3v3.3c0 3.7-3 6.2-6.9 6.2s-6.7-2.5-6.7-6.2V7"/><circle cx="8" cy="10.5" r="1" fill="currentColor" stroke="none"/><circle cx="8" cy="13.7" r="1" fill="currentColor" stroke="none"/>',
  'blues': '<rect x="2" y="7" width="20" height="10" rx="2.5"/><path d="M2 10h20"/><path d="M6 13.5h.01M9 13.5h.01M12 13.5h.01M15 13.5h.01M18 13.5h.01" stroke-width="2.4"/>',
  'country-folk': '<circle cx="8" cy="16" r="6"/><circle cx="8" cy="16" r="3.6" stroke-width="1"/><path d="M12.3 11.7 19 5M17.5 3.3l3.2 3.2 1-2.7-1.5-1.5zM6.3 17.7l2-2"/>',
  'pop': '<path d="M3.5 15v-2.5a8.5 8.5 0 0 1 17 0V15"/><rect x="2.5" y="14" width="4.5" height="7" rx="1.8"/><rect x="17" y="14" width="4.5" height="7" rx="1.8"/>',
  'asian-pop': '<circle cx="12" cy="8" r="5.3"/><path d="M9.8 13v2h4.4v-2M10.5 15v6.5h3V15"/><path d="M12 5.7l.8 1.6 1.7.2-1.2 1.2.3 1.7-1.6-.8-1.6.8.3-1.7-1.2-1.2 1.7-.2z" fill="currentColor" stroke="none"/><path d="M3.5 8H2.3M21.7 8h-1.2M5 3 4 2M19 3l1-1"/>',
  'french-chanson-pop': '<path d="M2.5 5h4.5v14H2.5zM17 5h4.5v14H17z"/><path d="M7 5.5l2 1.5 2-1.5 2 1.5 2-1.5 2 1.5M7 18.5 9 17l2 1.5 2-1.5 2 1.5 2-1.5M9 7v10M11 5.5v13M13 7v10M15 5.5v13"/><circle cx="4.75" cy="9" r="0.9" fill="currentColor" stroke="none"/><circle cx="4.75" cy="12" r="0.9" fill="currentColor" stroke="none"/><circle cx="4.75" cy="15" r="0.9" fill="currentColor" stroke="none"/>',
  'reggae-caribbean': '<ellipse cx="12" cy="8" rx="9.5" ry="4.5"/><path d="M2.5 8c0 6 4 9.5 9.5 9.5S21.5 14 21.5 8"/><path d="M7 16l-1.5 5.5M17 16l1.5 5.5"/><ellipse cx="12" cy="8.7" rx="2.3" ry="1.1" stroke-width="1.2"/><path d="M6.3 5.3c1.5 1.2 1.3 3.3-1 4.8M17.7 5.3c-1.5 1.2-1.3 3.3 1 4.8" stroke-width="1.2"/>',
  'latin-america': '<ellipse cx="7" cy="7.5" rx="3.8" ry="5"/><path d="M7 12.5V21M3.3 7.5h7.4"/><g transform="rotate(24 16.5 10)"><ellipse cx="16.5" cy="8" rx="3.8" ry="5"/><path d="M16.5 13v8.5M12.8 8h7.4"/></g>',
  'africa': '<ellipse cx="12" cy="4.8" rx="7" ry="2.3"/><path d="M5 4.8c0 4.7 4 6.7 4 10.2 0 2.5-1 4-1.5 6.5h9c-.5-2.5-1.5-4-1.5-6.5 0-3.5 4-5.5 4-10.2"/><path d="M6 8.5 9 6.9l3 2.8 3-2.8 3 1.6M9 15h6" stroke-width="1.2"/>',
  'middle-east-maghreb-asia': '<path d="M13.5 10.5c2.7 2.7 2.5 6.7-.2 9.2-2.6 2.4-6.5 2.5-8.8.2s-2.2-6.2.2-8.8c2.5-2.7 6.1-3.3 8.8-.6z"/><circle cx="8.7" cy="15.3" r="1.9"/><path d="M13 11l6.5-6.5L22 7M4.3 17.5l2.2 2.2"/>',
  'western-northern-europe': '<path d="M12.00 0.35 12.48 1.64 13.85 1.7 12.78 2.55 13.15 3.88 12.00 3.12 10.85 3.88 11.22 2.55 10.15 1.7 11.52 1.64zM16.85 1.65 17.33 2.94 18.7 3.00 17.63 3.85 18.00 5.18 16.85 4.42 15.7 5.18 16.07 3.85 15.00 3.00 16.37 2.94zM20.4 5.2 20.88 6.49 22.26 6.55 21.18 7.4 21.55 8.73 20.4 7.97 19.25 8.73 19.62 7.4 18.55 6.55 19.92 6.49zM21.7 10.05 22.18 11.34 23.55 11.4 22.48 12.25 22.85 13.58 21.7 12.82 20.55 13.58 20.92 12.25 19.85 11.4 21.22 11.34zM20.4 14.9 20.88 16.19 22.26 16.25 21.18 17.1 21.55 18.43 20.4 17.67 19.25 18.43 19.62 17.1 18.55 16.25 19.92 16.19zM16.85 18.45 17.33 19.74 18.7 19.8 17.63 20.65 18.00 21.98 16.85 21.22 15.7 21.98 16.07 20.65 15.00 19.8 16.37 19.74zM12.00 19.75 12.48 21.04 13.85 21.1 12.78 21.95 13.15 23.28 12.00 22.52 10.85 23.28 11.22 21.95 10.15 21.1 11.52 21.04zM7.15 18.45 7.63 19.74 9.00 19.8 7.93 20.65 8.3 21.98 7.15 21.22 6.00 21.98 6.37 20.65 5.3 19.8 6.67 19.74zM3.6 14.9 4.08 16.19 5.45 16.25 4.38 17.1 4.75 18.43 3.6 17.67 2.45 18.43 2.82 17.1 1.74 16.25 3.12 16.19zM2.3 10.05 2.78 11.34 4.15 11.4 3.08 12.25 3.45 13.58 2.3 12.82 1.15 13.58 1.52 12.25 0.45 11.4 1.82 11.34zM3.6 5.2 4.08 6.49 5.45 6.55 4.38 7.4 4.75 8.73 3.6 7.97 2.45 8.73 2.82 7.4 1.74 6.55 3.12 6.49zM7.15 1.65 7.63 2.94 9.00 3.00 7.93 3.85 8.3 5.18 7.15 4.42 6.00 5.18 6.37 3.85 5.3 3.00 6.67 2.94z" fill="currentColor" stroke="none"/><path d="M10.3 15.3V8.8l5-1.2v6.4"/><ellipse cx="9" cy="15.4" rx="1.5" ry="1.2" fill="currentColor"/><ellipse cx="14" cy="14.1" rx="1.5" ry="1.2" fill="currentColor"/>',
  'eastern-europe-balkans': '<path d="M12 10 3.5 20.5c5.5 1.3 11.5 1.3 17 0z"/><path d="M12 10V3M10 3h4v-1.2h-4zM9.5 18.5h5"/><circle cx="12" cy="15" r="1.2" fill="currentColor" stroke="none"/>',
  'experimental-soundtracks': '<path d="M11 21.5a9.5 9.5 0 1 1 9.5-9.5M11 21.5h11"/><circle cx="11" cy="7" r="2.3"/><circle cx="6.7" cy="14.5" r="2.3"/><circle cx="15.3" cy="14.5" r="2.3"/><path d="M20.5 12a9.5 9.5 0 0 1-9.5 9.5"/><circle cx="11" cy="12" r="1.1" fill="currentColor" stroke="none"/>' };
const famIco = id => FAM_ICO[id] ? `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${FAM_ICO[id]}</svg>` : '';
