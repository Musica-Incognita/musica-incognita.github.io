// Pages of the main site (families, subgenres, artists, ranking); the rest of the application is in app.js
// the database (assets/db.js, window.MI_DB) is compact (see compact() in scripts/build.py): the structure
// of data/db.json is restored (objects, ids)
const TYPES = { P: 'Person', G: 'Group', C: 'Choir', O: 'Orchestra', H: 'Character', X: 'Other' };
const ART_KEYS = ['id', 'name', 'countries', 'comp', 'albums', 'subs', 'sim', 'begin', 'end', 'type'], ALB_KEYS = ['t', 'y', 'c', 'k', 'ch'];
// id of an artist derived from their name: same calculation as slug() in scripts/build.py
const slug = s => s.normalize('NFKD').replace(/[^\x00-\x7f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '')
  || 'a-' + [...s].map(c => c.codePointAt(0).toString(16)).join('');
// array of values -> object (null = missing field)
const obj = (r, keys) => { const o = {}; keys.forEach((k, i) => { if (r[i] != null) o[k] = r[i]; }); return o; };
function unpack(d) {
  d.artists = d.artists.map(r => { const a = obj(r, ART_KEYS); a.id = a.id || slug(a.name);
    a.countries = a.countries.split(','); a.albums = a.albums.map(x => obj(x, ALB_KEYS)); a.subs = a.subs.map(i => d.subgenres[i].id); return a; });
  const ids = d.artists.map(a => a.id);
  d.artists.forEach(a => { if (a.type in TYPES) a.type = TYPES[a.type]; });
  d.artists.forEach(a => { a.sim = a.sim.map(x => typeof x === 'number' ? [ids[x], 's'] : [ids[x[0]], x[1]]); });
  d.subgenres.forEach(s => { s.artists = s.artists.map(i => ids[i]); s.from = s.from.map(i => i < 0 ? 'classical' : d.subgenres[i].id); });
  // album of the ranking: [artist, position among their albums, rank if tied]; the rest comes from the artist's page
  d.charts.albums = d.charts.albums.map(([i, k, r], n) => { const a = d.artists[i], { t, y, c } = a.albums[k];
    return { t, ar: a.name, a: a.id, ...(y && { y }), r: r || n + 1, ranks: c.map(x => { const [l, p] = x.split(' #'); return [l, +p]; }) }; });
  return d;
}
const DB = unpack(window.MI_DB);
const A = byId(DB.artists), S = byId(DB.subgenres), F = byId(DB.families);
// the original language of the data is kept (.src) to come back to it
DB.subgenres.forEach(s => s.src = [s.name, s.desc]); DB.families.forEach(f => f.src = f.name); DB.charts.lists.forEach(l => l.src = [l.name, l.short]);
function nameData(E) {
  DB.subgenres.forEach(s => { [s.name, s.desc] = E.subgenres[s.id] || s.src; });
  DB.families.forEach(f => { f.name = E.families[f.id] || f.src; });
  DB.charts.lists.forEach(l => { [l.name, l.short] = E.charts[l.id] || l.src; });
}
// one colour per family (dividers of a record bin), used again on its pages, designed column by column:
// 1st column, from red to indigo: rock red, hard rock, heavy metal & grunge burgundy (between the
//   red and the black), metal black, punk orange, blues blue, jazz dark indigo (halfway between the blues and
//   the soul), country & folk denim blue;
// 2nd column, brown, pink, purple and yellow: Hip-Hop, Rap, R&B brown, pop pink, Asian pop coral pink, French chanson magenta, soul & funk purple, electronic yellow, drum & bass yellow-green,
//   bass music olive;
// 3rd column, from green to azure blue: Africa green, Latin America emerald, reggae turquoise, Western & Northern Europe teal,
//   Eastern Europe & Balkans azure blue,
//   Middle East & Asia petrol, experimental & soundtracks grey.
// tone: computed tone (black, burgundy, brown, denim, olive, petrol, grey) instead of a bright colour; light: light solid area imposed;
// l: lightness imposed (light text and solid area).
const FAM_COLOR = { rock: { h: 25 }, 'hard-rock-heavy-metal-grunge': { h: 20, tone: 'burgundy' }, metal: { h: 0, tone: 'black' }, punk: { h: 50 }, 'country-folk': { h: 250, tone: 'denim' },
  'soul-funk': { h: 308 }, jazz: { h: 286, l: .42 }, blues: { h: 264 },
  pop: { h: 352, light: true }, 'asian-pop': { h: 12, light: true }, 'french-chanson-pop': { h: 328 }, electronic: { h: 95 }, 'drum-bass': { h: 112 },
  'bass-music': { h: 105, tone: 'olive' }, 'hip-hop-rap-rnb': { h: 55, tone: 'brown' },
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
// tones: black (metal), burgundy (hard rock, heavy metal & grunge: backgrounds slightly less tinted, k), brown (Hip-Hop, Rap, R&B), denim blue (country), olive (bass music), petrol (Middle East), grey (experimental & soundtracks); the solid black gets a little lighter in the dark theme to stay visible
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
// key of the global search: without accents, capitals, spaces or punctuation (“dr dre” finds “Dr. Dre”,
// “ac dc” “AC/DC”, “clin d oeil” “Clin d'Œil”); “&” equals “and”; letters of every alphabet kept;
// nothing but punctuation (“!!!”): kept as is
const searchKey = s => norm(s).replace(/&/g, 'and')
  .replace(/[^\p{L}\p{N}]/gu, '') || norm(s).replace(/\s/g, '');
DB.artists.forEach((a, i) => { a.order = i; a.fam = [...new Set(a.subs.map(s => S[s].family))]; });

// origin of an artist page (family or subgenre, as a route), kept in the history entry (state.from: follows
// Back / Forward and the reload, not the shared links): an artist from several families is shown in the
// colour and the breadcrumb of the one it was reached from
const fromOf = r => /^#\/(subgenre|family)\//.test(r) ? r : null;
// subgenre under which the page is shown: the one it was reached from, otherwise its first of the same family, otherwise its first
function artSub(a) {
  const [, word, id] = (history.state?.from || '').match(/^#\/(subgenre|family)\/(.+)/) || [];
  if (word === 'subgenre' && a.subs.includes(id)) return id;
  const fam = word === 'subgenre' ? S[id]?.family : id;
  return a.subs.find(x => S[x].family === fam) || a.subs[0];
}
// subgenre announced for x, an artist related to a, whose page is shown under s, and under which x's page will open: s if x
// belongs to it, otherwise one of the same family (the colour is kept), otherwise a subgenre shared by a and x, otherwise its first
function simSub(a, s, x) {
  const pts = y => (y === s ? 4 : 0) + (S[y].family === S[s].family ? 2 : 0) + (a.subs.includes(y) ? 1 : 0);
  return x.subs.reduce((best, y) => pts(y) > pts(best) ? y : best);
}
// origin given by the page shown; from one artist page to another (related artists), the subgenre of the page being left
function pageFrom() {
  const r = route(), a = A[(r.match(/^#\/artist\/(.+)/) || [])[1]];
  return a ? '#/subgenre/' + artSub(a) : fromOf(r);
}
// page opened in a new tab: origin read in the address of the original page
if (!history.state && document.referrer.startsWith(location.origin + '/'))
  history.replaceState({ from: fromOf(toRoute(new URL(document.referrer).pathname)) }, '');
// ---------- filters ----------
// countries and decades: multiple selection, combined with OR inside the filter
// composition: codes of the seeds (f, fx, m, nb), u = not verified (empty in the seeds); same codes in the address (comp=)
const COMPS = ['f', 'fx', 'm', 'nb', 'u'];
const st = { country: [], comp: [], decade: [], subgenre: [], ranked: '' };  // names of the parameters of the address
// page of the aggregate ranking, by hundreds (0: ranks 1 to 100), kept in the address (?page=2 for the second)
let chartPage = 0;
const KNOWN = { country: c => Object.hasOwn(DB.countries, c), comp: k => COMPS.includes(k), decade: d => /^(19[0-9]0|20[0-9]0)$/.test(d), subgenre: x => x in S };
// number of artists of a subgenre, of a family, with the other filters (tree of the column)
const subCounts = () => { const ok = DB.artists.filter(a => pass(a, 'subgenre'));
  return { sub: id => S[id].artists.filter(x => pass(A[x], 'subgenre')).length, fam: f => ok.filter(a => a.fam.includes(f.id)).length }; };
function pass(a, ignore) {
  if (st.country.length && ignore !== 'country' && !a.countries.some(c => st.country.includes(c))) return false;
  if (st.subgenre.length && ignore !== 'subgenre' && !a.subs.some(x => st.subgenre.includes(x))) return false;
  if (st.comp.length && ignore !== 'comp' && !st.comp.includes(compOf(a))) return false;
  if ((st.ranked || st.decade.length) && !a.albums.some(x => albumOk(x, ignore))) return false;
  return true;
}
// criteria about the albums: ranked album, decade of release
const decadeOf = x => !x.y ? '' : String(Math.floor(x.y / 10) * 10);
const decadeName = d => T('filters.decade', { d });
const albumOk = (x, ignore) => (!st.ranked || x.c) && (!st.decade.length || ignore === 'decade' || st.decade.includes(decadeOf(x)));
const albumFilter = () => st.ranked || st.decade.length;
const decadeTxt = () => T('filters.albums_from', { decades: orList(st.decade.map(decadeName)) });
// styles: ticked families and subgenres, combined with OR; a ticked family = all its subgenres
const subgenreTxt = () => { const fams = DB.families.filter(f => f.subs.every(x => st.subgenre.includes(x)));
  const rest = st.subgenre.filter(x => !fams.some(f => f.subs.includes(x)));
  return orList(fams.map(f => f.name).concat(rest.map(x => S[x].name))); };
function fillSelects() {
  const cnt = (key, fn) => { const m = {}; DB.artists.filter(a => pass(a, key)).forEach(a => fn(a).forEach(k => m[k] = (m[k] || 0) + 1)); return m; };
  const cc = cnt('country', a => a.countries);
  multi('#msCountry', 'country', Object.keys(DB.countries).sort((x, y) => country(x).localeCompare(country(y), LANG)), cc, { label: country, pre: flagOf });
  const dc = cnt('decade', a => [...new Set(a.albums.filter(x => x.y && albumOk(x, 'decade')).map(decadeOf))]);
  multi('#msDecade', 'decade', Object.keys(dc).concat(st.decade).filter((v, i, l) => l.indexOf(v) === i).sort(), dc, { label: d => { const t = decadeName(d); return t[0].toUpperCase() + t.slice(1); } });
  const sc = cnt('comp', a => [compOf(a)]);
  document.querySelectorAll('#fComp input').forEach(i => { i.checked = st.comp.includes(i.value); i.parentNode.querySelector('.cnt').textContent = sc[i.value] || 0; });
  $('#fRanked').checked = !!st.ranked;
  // collapsible sections: number of active choices next to the title, visible even when collapsed
  $('#foldComp .fold-n').textContent = st.comp.length || ''; $('#foldSubgenre .fold-n').textContent = st.subgenre.length || '';
}
// ---------- renderings ----------
// composition: f = woman or all-female band, x = mixed band, n = non-binary person, m = man or all-male
// band (verified), u = not verified (empty composition in the database: never “male by default”)
const compOf = a => a.comp || 'u';
// type of the artist according to MusicBrainz (the six values of TYPES)
const isGroup = a => a.type === 'Group' || a.type === 'Orchestra' || a.type === 'Choir' || (a.type !== 'Person' && compOf(a) === 'fx');
const compName = k => ({ f: T('comp.female'), fx: T('comp.mixed'), m: T('comp.male'), nb: T('comp.non_binary'), u: T('comp.unverified') })[k];
const compTitle = a => { const k = compOf(a), g = isGroup(a);
  return k === 'u' ? T('comp.title_unverified') : k === 'nb' ? T('comp.title_non_binary') : k === 'fx' ? T('comp.title_mixed_band') : k === 'f' ? (g ? T('comp.title_female_band') : T('comp.title_woman')) : (g ? T('comp.title_male_band') : T('comp.title_man')); };
// star of the ranked albums: same line drawing as the icons of the buttons (map, dice), in --gold (.star)
const ICO_STAR = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3.2l2.7 5.5 6.1.9-4.4 4.3 1 6.1L12 17.1 6.6 20l1-6.1-4.4-4.3 6.1-.9z"/></svg>';
const compTip = a => compOf(a) === 'u' ? '' : compTitle(a);  // nothing if the composition is not verified
const compSym = a => `<span class="inline-ico comp-${compOf(a)}" title="${compTitle(a)}">${ICO[compOf(a)]}</span>`;
const compMark = a => ' ' + compSym(a);
// from: subgenre from which the page will be opened (data-from, read on click), otherwise the page shown
const aLink = (a, from) => `<a href="#/artist/${a.id}"${from ? ` data-from="#/subgenre/${from}"` : ''}>${esc(a.name)}</a>${compMark(a)}`;
const sLink = id => `<a href="#/subgenre/${id}">${esc(S[id].name)}</a>`;
const pickOf = (a, sub) => { const p = a.albums[(S[sub] && S[sub].picks && S[sub].picks[a.id]) || 0];
  return p && albumFilter() && !albumOk(p) ? (a.albums.find(x => albumOk(x)) || p) : p; };
// star of a ranked album: names of the rankings on hover; in the album lists of the artist and subgenre pages (id), a button that shows or hides
// the row of ranking badges (#id), hidden at first to keep the list light
const star = (x, id) => !x || !x.c ? '' : id
  ? ` <button type="button" class="star" aria-expanded="false" aria-controls="${id}" title="${esc(x.c.map(chartName).join(' · '))}" aria-label="${T('artist.show_rankings')}">${ICO_STAR}</button>`
  : ` <span class="star" title="${esc(x.c.map(chartName).join(' · '))}">${ICO_STAR}</span>`;
const albumTxt = (x, id) => x ? `<i>${esc(x.t)}</i> (${x.y || '?'})${x.k ? `<span class="tag">${esc(({ compil: T('album.kind_compil'), BO: T('album.kind_soundtrack'), live: T('album.kind_live'), EP: T('album.kind_ep') })[x.k] || x.k)}</span>` : ''}${star(x, id)}` : '';
const listen = (a, x) => { if (!a || !x) return '';
  const q = encodeURIComponent(a.name.replace(/\s*\([^)]*\)$/, '') + ' ' + x.t.replace(/\s*\[[^\]]*\]/g, ''));
  return listenBtn(q); };
// star of an album list: shows or hides the rankings of the album (solid star when they are visible)
document.addEventListener('click', e => { const b = e.target.closest('button.star[aria-controls]'); if (!b) return;
  const on = b.getAttribute('aria-expanded') !== 'true';
  b.setAttribute('aria-expanded', on); $('#' + b.getAttribute('aria-controls')).hidden = !on;
  b.setAttribute('aria-label', T(on ? 'artist.hide_rankings' : 'artist.show_rankings')); });
// ranking badge: “RS 21e #3” -> “Rolling Stone XXIe #3”, full name on hover
// “rs-500 #5” (internal id) -> “Rolling Stone 500 #5” (translated short name); full name as a tooltip
const chartOf = c => { const m = c.match(/^(.*) #(\d+)$/), l = m && DB.charts.lists.find(x => x.id === m[1]); return l ? [l, m[2]] : null; };
const chartName = c => { const o = chartOf(c); return o ? o[0].short + ' #' + o[1] : c; };
const ctag = c => { const o = chartOf(c);
  return `<span class="tag c" title="${esc(o ? o[0].name : c)}">${esc(chartName(c))}</span>`; };
// row of ranking badges of an album, hidden at first (shown by its star)
const chartRow = (x, id) => x.c?.length ? `<div class="al-c" id="${id}" hidden>${x.c.map(ctag).join('')}</div>` : '';
// pills; fams: family of each (its links take its colour), otherwise that of the page; tips: tooltip of
// each (its link covers the whole pill: the tooltips of its elements would not be shown)
const inl = (items, fams, tips) => items.length ? `<ul class="inl">${items.map((x, i) => `<li${fams ? ` data-fam="${fams[i]}"` : ''}${tips ? ` title="${esc(tips[i])}"` : ''}>${x}</li>`).join('')}</ul>` : '';
// table of artists; sub: subgenre of the table, or function that gives that of each artist (Subgenre column
// added); max: rows shown, the next ones collapsed (data-more)
function artistTable(list, sub, max = Infinity) {
  if (!list.length) return `<p class="empty">${T('table.none')}</p>`;
  // labels of the columns set here (cells as cards on mobile) rather than by render(): large tables
  const hd = [T('common.artist'), T('common.origin'), T('table.album_to_start'), T('common.subgenre')], col = typeof sub === 'function';
  const l = i => ` data-l="${esc(hd[i])}"`;
  return `<table class="wt tall"><tr>${hd.slice(0, col ? 4 : 3).map(h => `<th>${h}</th>`).join('')}<th class="lk"><span class="vh">${T('listen.listen')}</span></th></tr>` +
    list.map((a, i) => { const s = col ? sub(a) : sub;
      return `<tr${i >= max ? ' data-more hidden' : ''}><td class="t"${l(0)}>${aLink(a)}</td><td${a.countries.length > 1 ? '' : ' class="nowrap"'}${l(1)}>${originF(a)}</td><td${l(2)}>${albumTxt(pickOf(a, s))}</td>${col ? `<td${l(3)}>${sLink(s)}</td>` : ''}<td class="lk">${listen(a, pickOf(a, s))}</td></tr>`; }).join('') + '</table>';
}
// ---------- aggregate ranking ----------
const CHART_PAGE = 100;  // albums per page of the aggregate ranking
function chartsPage() {
  const C = DB.charts, L = Object.fromEntries(C.lists.map(l => [l.id, l]));
  const short = id => (L[id] && L[id].short) || id;
  // filters: only the albums whose artist and album pass the filters stay shown (global rank kept)
  const ok = g => { if (!anyFilter()) return true; const a = A[g.a]; if (!pass(a)) return false;
    return !albumFilter() || albumOk(a.albums.find(y => y.t === g.t)); };
  const list = C.albums.filter(ok);
  const cnt = {}; C.albums.forEach(g => cnt[g.r] = (cnt[g.r] || 0) + 1);
  const pages = Math.ceil(list.length / CHART_PAGE);
  chartPage = Math.min(chartPage, Math.max(0, pages - 1));
  const from = chartPage * CHART_PAGE;
  // not enough room for all the hundreds on one line: the CSS shows “first, previous” and “next, last” at each
  // end, and the hundreds scroll between the two
  const step = (d, to, label, d1) => `<button class="btn ic sz-sm nav" type="button" data-step="${d}" data-page="${to}" aria-label="${label}" title="${label}"${to === chartPage || to < 0 || to >= pages ? ' disabled' : ''}>${ic(`<path d="${d1}"/>`)}</button>`;
  // one page per hundred: “101-200” without a filter; with filters, the global ranks that it covers (“3-510”)
  const pager = label => pages > 1 ? `<nav class="pager" aria-label="${label}">${step('first', 0, T('charts.page_first'), 'M12 6l-6 6 6 6M19 6l-6 6 6 6')}${step('previous', chartPage - 1, T('charts.page_previous'), 'M15 6l-6 6 6 6')}<div class="pg-strip">${Array.from({ length: pages }, (_, i) => {
    const last = Math.min(list.length, (i + 1) * CHART_PAGE);
    const r = anyFilter() ? `${list[i * CHART_PAGE].r}-${list[last - 1].r}` : `${i * CHART_PAGE + 1}-${last}`;
    return `<button class="btn sz-sm${i === chartPage ? ' solid' : ''}" type="button" data-page="${i}"${i === chartPage ? ' aria-current="page"' : ''}>${r}</button>`; }).join('')}</div>${step('next', chartPage + 1, T('charts.page_next'), 'M9 6l6 6-6 6')}${step('last', pages - 1, T('charts.page_last'), 'M5 6l6 6-6 6M12 6l6 6-6 6')}</nav>` : '';
  const rows = list.slice(from, from + CHART_PAGE).map(g => { const a = A[g.a];
    return `<tr><td class="r">${g.r}${cnt[g.r] > 1 ? ` <span class="eq">${T('charts.tied')}</span>` : ''}</td>
      <td class="t"><i>${esc(g.t)}</i>${g.y ? ` (${g.y})` : ''}</td>
      <td data-fam="${S[a.subs[0]].family}">${aLink(a)}</td>
      <td class="p">${g.ranks.map(([l, p]) => `<span title="${esc(L[l].name)}">${esc(short(l))} #${p}</span>`).join(', ')}</td>
      <td class="lk">${listen(a, { t: g.t })}</td></tr>`; }).join('');
  const big = [...C.lists].sort((x, y) => y.n - x.n);  // the longest first: on mobile, the rest is cut
  return `<div class="crumb"><a href="#/">${T('common.home')}</a> › ${T('charts.aggregate_ranking')}</div>
  <h2>${T('charts.title')}</h2><div class="sub-t"><span class="intro">${T('charts.subtitle', { n: C.albums.length, k: C.lists.length })}</span> <span class="lists">${big.map((l, i) => `<span>${i ? ', ' : ''}<span title="${esc(l.name)}">${esc(l.short)}</span></span>`).join('')}</span>${anyFilter() ? `<span class="match"><span class="sep"> · </span>${T('charts.matching', { n: list.length })}</span>` : ''}</div>
  ${pager(T('charts.pages'))}
  ${list.length ? `<table class="wt rk"><tr><th class="r">${T('charts.rank')}</th><th>${T('common.album')}</th><th>${T('common.artist')}</th><th>${T('charts.positions')}</th><th class="lk"><span class="vh">${T('listen.listen')}</span></th></tr>${rows}</table>` : `<p class="empty">${T('charts.none')}</p>`}
  ${pager(T('charts.pages_bottom'))}`;
}
// ---------- about: sources, licences ----------
function aboutPage() {
  const s = DB.stats;
  const src = [
    [ext('https://musicbrainz.org/', 'MusicBrainz'), T('about.use_musicbrainz'), 'CC0'],
    [ext('https://en.wikipedia.org/wiki/List_of_best-selling_albums', 'Wikipedia'), T('about.use_wikipedia'), 'CC BY-SA 4.0'],
    [ext('https://www.wikidata.org/', 'Wikidata'), T('about.use_wikidata'), 'CC0'],
    [ext('https://gueuleuses.com/', 'gueuleuses.com'), T('about.use_gueuleuses'), '-'],
    [SERVICES.map(s => s[1]).join(', '), T('about.use_streaming'), '-']];
  const lic = [
    [ext(REPO + '/blob/main/LICENSE', T('about.site_code')), 'MIT'],
    [ext(REPO + '/blob/main/LICENSE-DATA.md', T('about.editorial')), 'CC BY 4.0'],
    [ext('https://github.com/twitter/twemoji', T('about.flags')), 'CC BY 4.0'],
    [T('about.fonts'), 'SIL OFL 1.1']];
  return `<div class="crumb"><a href="#/">${T('common.home')}</a> › ${T('common.about')}</div>
  <h2>${T('common.about')}</h2>
  <p class="lead wide">${T('about.intro', { subgenres: s.subgenres, artists: s.artists })}</p>
  <h3>${T('about.sources')}</h3>
  <table class="wt"><tr><th>${T('about.source')}</th><th>${T('about.used_for')}</th><th>${T('common.license')}</th></tr>
  ${src.map(([a, b, c]) => `<tr><td class="t">${a}</td><td>${b}</td><td>${c}</td></tr>`).join('')}</table>
  <h3>${T('about.album_rankings')} <small>· ${DB.charts.lists.length}</small></h3>
  <table class="wt"><tr><th>${T('about.ranking')}</th><th>${T('about.albums_used')}</th></tr>
  ${DB.charts.lists.map(l => `<tr><td class="t">${ext(l.u, esc(l.name))}</td><td>${l.n}</td></tr>`).join('')}</table>
  <h3>${T('about.licenses')}</h3>
  <table class="wt"><tr><th>${T('common.content')}</th><th>${T('common.license')}</th></tr>
  ${lic.map(([a, b]) => `<tr><td class="t">${a}</td><td>${b}</td></tr>`).join('')}</table>`;
}
// documentation of the static API (scripts/api.py, docs/api.md); the files are served next to this page
function apiPage() {
  const base = 'https://musica-incognita.github.io/api/', href = p => '/api/' + p;
  const u = (p, label) => `<a href="${href(p)}"><code>${esc(label || '/api/' + p)}</code></a>`;
  const ends = [
    ['index.json', T('api.endpoint_index')],
    ['families/rock.json', T('api.endpoint_family'), '/api/families/<id>.json'],
    ['subgenres/70s-hard-rock.json', T('api.endpoint_subgenre'), '/api/subgenres/<id>.json'],
    ['artists/the-beatles.json', T('api.endpoint_artist'), '/api/artists/<id>.json'],
    ['ranking.json', T('api.endpoint_ranking')]];
  const fields = [
    ['name', T('api.field_name')],
    ['url', T('api.field_url')],
    ['api', T('api.field_href')],
    ['composition', '<code>male</code>, <code>female</code>, <code>mixed</code>, <code>non-binary</code>, <code>unknown</code>'],
    ['albums', T('api.field_albums')],
    ['related', T('api.field_similar')]];
  const js = `const r = await fetch('${base}artists/the-beatles.json');\nconst artist = await r.json();\nconsole.log(artist.albums.map(a => a.title));`;
  return `<div class="crumb"><a href="#/">${T('common.home')}</a> › API</div>
  <h2>API</h2><div class="sub-t">${T('api.subtitle')}</div>
  <p class="lead">${T('api.intro', { base, subgenres: DB.stats.subgenres, artists: DB.stats.artists })}</p>
  <h3>${T('api.endpoints')}</h3>
  <table class="wt"><tr><th>${T('api.endpoint')}</th><th>${T('common.content')}</th></tr>
  ${ends.map(([p, d, label]) => `<tr><td class="t">${u(p, label)}</td><td>${d}</td></tr>`).join('')}</table>
  <h3>${T('api.main_fields')}</h3>
  <table class="wt"><tr><th>${T('api.field')}</th><th>${T('common.description')}</th></tr>
  ${fields.map(([k, d]) => `<tr><td class="t"><code>${k}</code></td><td>${d}</td></tr>`).join('')}</table>
  <h3>${T('api.examples')}</h3>
  <pre class="code" tabindex="0"><code>curl ${base}artists/the-beatles.json</code></pre>
  <pre class="code" tabindex="0"><code>${esc(js)}</code></pre>
  <h3>${T('api.rules')}</h3>
  <ul class="txt">
  <li>${T('api.rule_get')}</li>
  <li>${T('api.rule_cors')}</li>
  <li>${T('api.rule_updates')}</li>
  <li>${T('api.rule_license', { license: ext(REPO + '/blob/main/LICENSE-DATA.md', 'CC BY 4.0') })}
  ${T('api.full_documentation', { link: ext(REPO + '/blob/main/' + T('api.documentation_file'), T('api.documentation_file')) })}</li>
  </ul>`;
}
// family cards: fixed columns, expanding a card moves nothing to another column. Related families together,
// the largest first, each satellite family right below its large one: guitars, blues, jazz and country,
// then rap, pop, soul and electronic, then music of the world. The middle column is in two groups: on three columns, one below
// the other; on two, rap, pop and soul end the first, electronic starts the second. A family missing from the table goes last.
const FAM_COLS = [['rock', 'hard-rock-heavy-metal-grunge', 'metal', 'punk', 'blues', 'jazz', 'country-folk'],
  ['hip-hop-rap-rnb', 'pop', 'asian-pop', 'french-chanson-pop', 'soul-funk'], ['electronic', 'drum-bass', 'bass-music'],
  ['reggae-caribbean', 'latin-america', 'africa', 'middle-east-maghreb-asia', 'western-northern-europe', 'eastern-europe-balkans', 'experimental-soundtracks']];
// ---------- world map (#/map) ----------
// colour levels: round thresholds, roughly logarithmic (1-4, 5-9, 10-24, 25-49, 50-99, 100-499, 500 and more);
// the step at 25 splits the most crowded range (31 countries with 10 to 49 artists, in December 2026)
const MAP_STEPS = [1, 5, 10, 25, 50, 100, 500];
const MAP_TITLE = () => T('common.artists');  // legend
const mapCounts = () => { const m = {}; DB.artists.filter(a => pass(a, 'country')).forEach(a => a.countries.forEach(c => m[c] = (m[c] || 0) + 1)); return m; };
const nArt = n => T('common.n_artists', { n });
function mapPage() {
  const cnt = mapCounts(), top = Object.keys(cnt).sort((x, y) => cnt[y] - cnt[x]).slice(0, 60);
  const list = c => DB.artists.filter(a => a.countries.includes(c) && pass(a));
  return `<div class="crumb"><a href="#/">${T('common.home')}</a> › ${T('common.map')}</div>
  <h2>${T('common.world_map')}</h2><div class="sub-t">${T('map.help')}</div>
  <div id="mapbox"><p class="empty">${T('map.loading')}</p></div>
  ${st.country.length ? st.country.map(c => { const l = list(c);
    return `<h3>${countryF(c)} <small>· ${nArt(l.length)}</small></h3>${l.length
      ? `<div data-rows="3" data-key="${c}">${inl(l.map(a => `${aLink(a)} <small>${esc(S[a.subs[0]].name)}</small>`), null, l.map(compTip))}</div>`
      : `<p class="empty">${T('map.none')}</p>`}`; }).join('')
  : `<h3>${T('map.top_countries')}</h3>
  <div data-rows="2" data-fit>${inl(top.map(c => `<a href="#" data-pick="${c}">${countryF(c)}</a> <small>${cnt[c]}</small>`))}</div>`}`;
}
// list of pills limited to n whole lines (data-rows="n"): the next ones are hidden until the click;
// with data-fit, they stay so (no button). Computed again when the width of the list changes (window, filter
// column collapsed or expanded)
function rowsClip(c) {
  const li = [...c.querySelectorAll('li')], n = +c.dataset.rows;
  li.forEach(l => l.classList.remove('x'));
  if (c.nextElementSibling?.classList.contains('all')) c.nextElementSibling.remove();
  const tops = [...new Set(li.map(l => l.offsetTop))];
  const hid = tops.length > n ? li.filter(l => l.offsetTop >= tops[n]) : [];
  hid.forEach(l => l.classList.add('x'));
  if (!hid.length || 'fit' in c.dataset) return;
  const b = Object.assign(document.createElement('button'), { className: 'all' }), key = 'rows/' + c.dataset.key;
  const paint = () => { const o = resOpen.has(key); c.classList.toggle('open', o); b.setAttribute('aria-expanded', o); b.textContent = o ? T('common.show_less') : T('common.show_others', { n: hid.length }); };
  b.onclick = () => { resOpen[resOpen.has(key) ? 'delete' : 'add'](key); paint(); }; paint(); c.after(b);
}
const rowsW = new WeakMap(), rowsObs = new ResizeObserver(es => es.forEach(({ target: c, contentRect: r }) => {
  if (rowsW.get(c) !== r.width) { rowsW.set(c, r.width); rowsClip(c); } }));  // width only: hiding changes the height
// subtitle of the ranking: on mobile, three lines at most (line-clamp); the names that do not fit whole are hidden and
// “…” (cut class) follows the last complete name. On desktop, the list is inline (clientHeight: 0): nothing to cut;
// Firefox gives it a scrollHeight all the same, Chromium does not
function listsClip() {
  const c = $('.ph .lists'); if (!c) return;
  const it = [...c.children], over = () => c.clientHeight && c.scrollHeight > c.clientHeight + 1;
  it.forEach(x => x.hidden = false); c.classList.remove('cut');
  if (!over()) return;
  // positions read all at once, then one name at a time only to make room for “…”: each new measurement lays out the whole page again
  const end = c.getBoundingClientRect().top + c.clientHeight + 1, n = Math.max(1, it.filter(x => x.getBoundingClientRect().bottom <= end).length);
  it.forEach((x, i) => x.hidden = i >= n); c.classList.add('cut');
  for (let i = n - 1; i > 0 && over(); i--) it[i].hidden = true;
}
// current hundred in the middle of the scrolling strip; from: starting position, for a slide from the previous page
function stripAt(from) {
  document.querySelectorAll('.pg-strip').forEach(s => { const c = s.querySelector('[aria-current]'), left = c.offsetLeft - s.offsetLeft - (s.clientWidth - c.offsetWidth) / 2;
    if (from === undefined || matchMedia('(prefers-reduced-motion: reduce)').matches) { s.scrollLeft = left; return; }
    s.scrollLeft = from; s.scrollTo({ left, behavior: 'smooth' }); });
}
const listsObs = new ResizeObserver(() => { listsClip(); stripAt(); });  // watches the header: the list itself changes height when it is cut
document.fonts.addEventListener('loadingdone', listsClip);
const famCols = () => { const F = Object.fromEntries(DB.families.map(f => [f.id, f])), placed = new Set(FAM_COLS.flat());
  const cols = FAM_COLS.map(c => c.filter(id => F[id]).map(id => F[id]));
  cols[cols.length - 1].push(...DB.families.filter(f => !placed.has(f.id))); return [cols.slice(0, 2), cols.slice(2)]; };  // two halves
// subgenres of a tile: from the most to the least filled with artists, in alphabetical order (language shown) on a tie
const bySize = ids => [...ids].sort((x, y) => S[y].artists.length - S[x].artists.length || S[x].name.localeCompare(S[y].name, LANG));
const famSize = f => new Set(f.subs.flatMap(id => S[id].artists)).size;  // artists of the family, each counted once
// order of the tiles: by family (fixed columns, FAM_COLS), or from the most to the least filled with artists, then
// row by row (.flat); on a tie, the number of subgenres decides, then the alphabetical order. The cards are moved, not made again: those expanded stay so.
// Kept during the visit
let homeSort = 'family';
function homeTiles() {
  const cols = $('.cols'), sort = $('#homeSort'); if (!sort) return;
  const other = cols.querySelector('.other'), last = other.parentNode;  // always last
  const tiles = [...cols.querySelectorAll('.portal:not(.other)')].map(el => ({ el, col: el.parentNode, f: F[el.dataset.fam] }));
  const paint = () => {
    const flat = homeSort === 'artists'; cols.classList.toggle('flat', flat);
    if (flat) cols.append(...[...tiles].sort((a, b) => famSize(b.f) - famSize(a.f) || b.f.subs.length - a.f.subs.length || a.f.name.localeCompare(b.f.name, LANG)).map(t => t.el));
    else tiles.forEach(t => t.col.append(t.el));
    (flat ? cols : last).append(other);
    sort.querySelectorAll('button').forEach(b => { const on = b.dataset.v === homeSort; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); }); };
  sort.onclick = e => { const v = e.target.closest('button')?.dataset.v; if (v) { homeSort = v; paint(); } };
  paint();
}
// icon of each family (titles of the tiles of the home page): an instrument, an object or a sign, as a line drawing like the other icons
const FAM_ICO = {
  'rock': '<path d="M21.5 2.5l-9 9M19.6 1.7l2.7 2.7"/><path d="M13.8 10.2c-1.2-1.5-3.1-1.3-3.7.2-.5 1.3-1.5 1.7-3 1.7-3 0-4.9 2-4.9 4.7 0 3 2.2 5 5 5 2.8 0 4.7-1.9 4.7-4.9 0-1.5.4-2.5 1.7-3 1.5-.6 1.7-2.5.2-3.7z"/><path d="M6.3 15.2l2.5 2.5"/>',
  'hard-rock-heavy-metal-grunge': '<rect x="4" y="2.5" width="16" height="19" rx="1.5"/><path d="M4 8h16"/><circle cx="12" cy="14.8" r="4"/><circle cx="12" cy="14.8" r="1.2" fill="currentColor" stroke="none"/><circle cx="7.5" cy="5.3" r="1" fill="currentColor" stroke="none"/><circle cx="10.5" cy="5.3" r="1" fill="currentColor" stroke="none"/><circle cx="13.5" cy="5.3" r="1" fill="currentColor" stroke="none"/><circle cx="16.5" cy="5.3" r="1" fill="currentColor" stroke="none"/>',
  'metal': '<path d="M5 14.5V3.7a1.6 1.6 0 0 1 3.2 0V10M15.8 10V4.7a1.6 1.6 0 0 1 3.2 0V15c0 4.2-2.7 7-7 7s-7-2.8-7-7"/><path d="M8.2 12.8v-2.7a1.9 1.9 0 0 1 3.8 0v2.7M12 10.1a1.9 1.9 0 0 1 3.8 0v4"/><path d="M5.2 13.7c.5-.6 1.2-.9 2-.9h5.6a1.7 1.7 0 0 1 0 3.4H10c0 1.5-.6 2.5-1.6 3.2"/>',
  'punk': '<circle cx="12" cy="12.5" r="8.7"/><path d="M5.5 22.5 12.3 2l6.2 20.5M2 15.3l20-1.6" stroke-width="2"/>',
  'electronic': '<rect x="2.5" y="4" width="19" height="16" rx="2"/><path d="M7 7.5v9M12 7.5v9M17 7.5v9"/><path d="M5.3 13.5h3.4M10.3 9.8h3.4M15.3 12h3.4" stroke-width="3"/>',
  'drum-bass': '<ellipse cx="12" cy="11" rx="8.5" ry="3.3"/><path d="M3.5 11v6.2c0 1.8 3.8 3.3 8.5 3.3s8.5-1.5 8.5-3.3V11M7.5 14v5.8M16.5 14v5.8M12 14.3v6"/><path d="M9.5 10 3.5 2.8M14.5 10l6-7.2"/>',
  'bass-music': '<circle cx="12" cy="12" r="9.5"/><circle cx="12" cy="12" r="5.8"/><circle cx="12" cy="12" r="2.3" fill="currentColor" stroke="none"/>',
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
function home() {
  if (anyFilter()) return results();
  const s = DB.stats;
  return `<section class="hero"><div class="hero-t" id="heroT"${heroOn ? '' : ' hidden'}><h2>${T('home.tagline')}</h2>
  <div><p>${T('home.intro')}</p>
  <p class="note">${T('home.note')}</p></div></div>
  <div class="figs" tabindex="-1">${[[s.subgenres, 'home.fig_subgenres'], [s.artists, 'home.fig_artists'], [s.albums, 'home.fig_albums'], [s.countries, 'home.fig_countries']].map(([n, k]) => `<div><b>${num(n)}</b>${T(k, { n })}</div>`).join('')}<button class="btn ic sz-xs quiet" id="heroTgl" type="button" aria-controls="heroT"><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 7l8 10H4z"/></svg></button></div></section>
  <div class="fams"><div class="fams-h"><span class="hat" aria-hidden="true">${T('home.sort_by')}</span><div class="lsw sz-sm" id="homeSort" role="group" aria-label="${T('home.sort')}">
    ${[['family', T('home.sort_family'), T('home.sort_family_hint')], ['artists', T('home.sort_artists'), T('home.sort_artists_hint')]]
      .map(([v, n, t]) => `<button type="button" data-v="${v}" title="${t}">${n}</button>`).join('')}</div></div><div class="cols">${famCols().map((half, i) => `<div class="half">${half.map((col, j) => `<div class="col">${col.map(f => `<div class="portal" data-fam="${f.id}"><h3><a href="#/family/${f.id}">${famIco(f.id)}${esc(f.name)}<span>${T('common.n_subgenres', { n: f.subs.length })} - ${nArt(famSize(f))}</span></a></h3>
    <div class="clip">${inl(bySize(f.subs).map(id => `${sLink(id)} <small>${S[id].artists.length}</small>`))}</div></div>`).join('')}${i && j ? otherTile() : ''}</div>`).join('')}</div>`).join('')}</div></div>`;
}
const RES_STEP = 300;  // artists shown by the filtered search before “Show more”, and added at each click
let resultLimit = RES_STEP;
const RES_TOP = 3;  // artists shown per subgenre of the filtered search, the others behind “Show more”
const resOpen = new Set();  // lists expanded with “Show more”, by subgenre (filtered search) or “<list>/<id of the page>” (“disc/jungle”): they stay so on return from a page
// collapsible bands: at first, families expanded and, in each, only the first subgenre (both if there are only
// two); resFlip: addresses of those that have been changed, kept in the same way
const resFlip = new Set();
const resBand = (cls, data, key, def, head, n, body) => `<details class="${cls}" ${data} data-key="${key}" data-def="${def}"${def !== resFlip.has(key) ? ' open' : ''}><summary>${head}<span>${nArt(n)}</span></summary>${body}</details>`;
// a filter changes the list: “Show more” starts again from the beginning (filtered search and aggregate ranking), subgenres
// and families as at first
const resetLimits = () => { resultLimit = RES_STEP; chartPage = 0; resOpen.clear(); resFlip.clear(); };
function results() {
  const list = DB.artists.filter(a => pass(a));
  const parts = [];
  if (st.subgenre.length) parts.push(subgenreTxt());
  if (st.comp.length) parts.push(orList(st.comp.map(compName)));
  if (st.country.length) parts.push(orList(st.country.map(country)));
  if (st.decade.length) parts.push(decadeTxt());
  if (st.ranked) parts.push(T('results.ranked'));  // followed by the star (HTML) in the subtitle
  // families from the most to the least represented, then their subgenres (those kept by the filter) likewise; an
  // artist appears only once per family, in the first of its subgenres: each turn takes the subgenre that has the
  // most artists not placed yet, so the numbers shown keep decreasing (on a tie, order of the site)
  const ok = new Set(list.map(a => a.id)), fams = new Map();
  DB.subgenres.forEach(s => { if (st.subgenre.length && !st.subgenre.includes(s.id)) return;
    const ids = s.artists.filter(id => ok.has(id)); if (!ids.length) return;
    if (!fams.has(s.family)) fams.set(s.family, []); fams.get(s.family).push({ s, ids }); });
  const groups = [...fams].map(([f, left]) => { const subs = [];
    while (left.length) { const top = left.reduce((m, b) => b.ids.length > m.ids.length ? b : m), put = new Set(top.ids); subs.push(top);
      left = left.filter(b => b !== top).map(b => ({ s: b.s, ids: b.ids.filter(id => !put.has(id)) })).filter(b => b.ids.length); }
    return { f, subs, n: subs.reduce((n, b) => n + b.ids.length, 0) }; }).sort((x, y) => y.n - x.n);
  // same rule as the albums of an artist page: 3 artists from 5 on, all of them up to 4 (the button would reveal only one)
  const folds = b => b.ids.length > RES_TOP + 1, shown = b => folds(b) ? RES_TOP : b.ids.length;
  // whole families up to about resultLimit artists shown, then a button for the rest: a broad filter stays fast
  let n = 0, k = 0;
  while (k < groups.length && n < resultLimit) n += groups[k++].subs.reduce((m, b) => m + shown(b), 0);
  const rest = groups.slice(k).reduce((m, g) => m + g.subs.length, 0);
  return `<h2>${T('common.filtered_search')}</h2><div class="sub-t cut">${esc(parts.join(' · '))}${st.ranked ? ` <span class="star">${ICO_STAR}</span>` : ''} - ${nArt(list.length)}</div>
   ${list.length ? '' : `<p class="empty">${T('results.none')}</p>`}
   ${groups.slice(0, k).map(g => resBand('ffam', `data-fam="${g.f}"`, '#/family/' + g.f, true, `<h3>${esc(F[g.f].name)}</h3>`, g.n, g.subs.map((b, i) => {
     const id = b.s.id, u = '#/subgenre/' + id, more = b.ids.length - RES_TOP, open = resOpen.has(id);
     return resBand('fres', `data-fam="${g.f}" data-from="${u}"`, u, !i || g.subs.length < 3, `<h4>${sLink(id)}</h4>`, b.ids.length, artistTable(b.ids.map(x => A[x]), id, folds(b) && !open ? RES_TOP : Infinity)
       + (folds(b) ? `<button class="all" data-sub="${id}" data-n="${more}" aria-expanded="${open}">${open ? T('common.show_less') : T('artist.show_more_artists', { n: more })}</button>` : '')); }).join(''))).join('')}
   ${rest ? `<div class="more"><button class="btn" id="resMore" data-n="${n}">${T('results.show_more', { n: rest })}</button></div>` : ''}`;
}
const FAM_TOP = 10;  // key artists shown first, the others behind “Show all”
function famPage(id) {
  const f = F[id]; if (!f) return notFound();
  const pos = {};
  f.subs.forEach(sid => S[sid].artists.forEach((x, i) => { if (!(x in pos) || i < pos[x].i) pos[x] = { i, sid }; }));
  Object.keys(pos).forEach(x => { pos[x].sid = A[x].subs.find(sid => S[sid].family === id) || pos[x].sid; });
  const all = Object.keys(pos).map(x => A[x]).filter(a => pass(a));
  const top = all.slice().sort((a, b) => pos[a.id].i - pos[b.id].i || a.order - b.order).slice(0, 25);
  const albs = [];
  // critics only: the sales rankings do not count among the citations
  const sales = new Set(DB.charts.lists.filter(l => l.sales).map(l => l.id)), crit = x => (x.c || []).filter(c => !sales.has(c.replace(/ #\d+$/, '')));
  all.forEach(a => a.albums.forEach(x => { const c = crit(x); if (c.length) albs.push({ a, x, n: c.length, best: Math.min(...c.map(c => +c.split('#')[1] || 999)) }); }));
  albs.sort((p, q) => q.n - p.n || p.best - q.best);
  // header: number of critics' rankings, their publishers on hover (the full list would be too long)
  return `<div class="crumb"><a href="#/">${T('common.home')}</a> › ${esc(f.name)}</div><h2>${esc(f.name)}</h2>
   <div class="sub-t">${T('common.n_subgenres', { n: f.subs.length })} · ${nArt(Object.keys(pos).length)} · ${T('common.n_albums', { n: Object.keys(pos).reduce((n, x) => n + A[x].albums.length, 0) })} · <a href="#/graph/${id}">${T('graph.see')}</a></div>
   <div class="clip"><p class="lead">${T('family.subgenres_list', { list: f.subs.map(sLink).join(' · ') })}</p></div>
   <h3 class="sec">${T('family.key_artists')} <small>· ${T('family.all_subgenres')}</small></h3>
   ${artistTable(top, a => pos[a.id].sid, FAM_TOP)}
   ${top.length > FAM_TOP ? `<button class="all" id="famMore" aria-expanded="false">${T('page.show_all')}</button>` : ''}
   ${albs.length ? `<h3 class="sec">${T('family.most_cited_albums')} <small title="${esc(DB.charts.publishers.join(', '))}">· ${T('family.n_rankings', { n: DB.charts.lists.filter(l => !l.sales).length })}</small></h3>
   <ol class="al">${albs.slice(0, 10).map(o => `<li><span class="al-t"><i>${esc(o.x.t)}</i>${o.x.y ? ` (${o.x.y})` : ''} - ${aLink(o.a)}</span>${listen(o.a, o.x)}<div class="al-c">${o.x.c.map(ctag).join('')}</div></li>`).join('')}</ol>` : ''}
   <h3 class="sec">${T('family.subgenres')}</h3>
   <table class="wt tall"><tr><th>${T('common.subgenre')}</th><th>${T('common.period')}</th><th>${T('common.description')}</th><th>${T('family.key_artists')}</th></tr>${f.subs.map(sid => { const s = S[sid]; const ar = s.artists.map(x => A[x]).filter(a => pass(a));
     return `<tr><td class="t">${sLink(sid)}</td><td class="nowrap">${esc(s.era)}</td><td>${esc(s.desc)}</td><td>${ar.slice(0, 4).map(a => aLink(a)).join(', ') || '<span class="meta">-</span>'}</td></tr>`; }).join('')}</table>`;
}
// core discography of a subgenre: the first 10 albums, then “Show more” (never for a single hidden album,
// as on the artist page); order to choose: recommended (order of the seeds), from the oldest to the most recent or the reverse,
// kept from one subgenre to the next during the visit
const DISC_TOP = 10;
let discSort = 'rec';
function discList(id) {
  const ol = $('#discList'), more = $('#discMore'), sort = $('#discSort'), key = 'disc/' + id; if (!ol) return;
  const rec = [...ol.children], year = li => +li.dataset.y;
  const paint = () => {
    const way = discSort === 'old' ? 1 : -1, open = !more || resOpen.has(key);
    // same year: recommended order; without a year: at the end, in both directions
    const rows = discSort === 'rec' ? rec : [...rec].sort((a, b) => !year(a) - !year(b) || way * (year(a) - year(b)));
    rows.forEach((li, i) => li.hidden = !open && i >= DISC_TOP); ol.append(...rows);
    if (more) { more.setAttribute('aria-expanded', open); more.textContent = open ? T('common.show_less') : T('artist.show_more_albums', { n: rec.length - DISC_TOP }); }
    sort?.querySelectorAll('button').forEach(b => { const on = b.dataset.v === discSort; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); }); };
  if (sort) sort.onclick = e => { const v = e.target.closest('button')?.dataset.v; if (v) { discSort = v; paint(); } };
  if (more) more.onclick = () => { const o = !resOpen.has(key); resOpen[o ? 'add' : 'delete'](key); paint();
    if (!o) more.scrollIntoView({ block: 'center' }); };  // collapsed: the button stays in view
  paint();
}
function subPage(id) {
  const s = S[id]; if (!s) return notFound();
  const f = F[s.family];
  const ar = s.artists.map(x => A[x]);
  const shown = ar.filter(a => pass(a));
  const rel = {};
  ar.forEach(a => a.subs.forEach(x => { if (x !== id) rel[x] = (rel[x] || 0) + 1; }));
  ar.forEach(a => a.sim.forEach(([b]) => A[b].subs.forEach(x => { if (x !== id && !s.artists.includes(b)) rel[x] = (rel[x] || 0) + .3; })));
  const related = Object.entries(rel).sort((a, b) => b[1] - a[1]).slice(0, 8).map(e => e[0]);
  const cc = {}; ar.forEach(a => cc[a.countries[0]] = (cc[a.countries[0]] || 0) + 1);
  const topC = Object.entries(cc).sort((a, b) => b[1] - a[1]).slice(0, 3).map(e => countryF(e[0]));
  const ns = Object.fromEntries(COMPS.map(k => [k, 0])); ar.forEach(a => ns[compOf(a)]++);
  return `<div class="crumb"><a href="#/">${T('common.home')}</a> › <a href="#/family/${f.id}">${esc(f.name)}</a> › ${esc(s.name)}</div>
  <h2>${esc(s.name)}</h2><div class="sub-t">${esc(s.desc)}</div>
  <div class="pg"><div class="pg-main">
  <h3 class="sec">${T('subgenre.core_discography')}${shown.length !== ar.length ? ` <small>· ${T('subgenre.shown_with_filters', { shown: shown.length, total: ar.length })}</small>` : ''}</h3>
  <div class="disc-h"><p class="hat">${T('subgenre.core_discography_note')}</p>${shown.length > 1 ? `<div class="lsw sz-sm" id="discSort" role="group" aria-label="${T('subgenre.sort_albums')}">
    ${[['rec', T('subgenre.sort_recommended')], ['old', T('subgenre.sort_oldest')], ['new', T('subgenre.sort_newest')]].map(([v, n]) => `<button type="button" data-v="${v}">${n}</button>`).join('')}</div>` : ''}</div>
  ${shown.length ? `<ol class="al plain" id="discList">${shown.filter(a => a.albums[0]).map((a, i) => { const x = pickOf(a, id);
    return `<li data-y="${x.y || ''}"><span class="al-t">${albumTxt(x, x.c?.length && 'alc-' + i)}</span>${listen(a, x)}<div class="al-s">${chartRow(x, 'alc-' + i)}<div>${aLink(a)}</div><div>${originF(a)}</div></div></li>`; }).join('')}</ol>${shown.length > DISC_TOP + 1 ? '<button class="all" id="discMore"></button>' : ''}` : `<p class="empty">${T('table.none')}</p>`}
  <h3 class="sec">${T('subgenre.other_in_family', { family: `<a href="#/family/${f.id}">${esc(f.name)}</a>` })}</h3>
  ${inl(f.subs.filter(x => x !== id).map(sLink)).replace('<ul ', '<ul id="famList" ')}</div>
  <div class="pg-info">
  <div class="pg-box"><table class="infobox"><caption>${T('common.general_information')}</caption>
    <tr><th>${T('common.family')}</th><td><a href="#/family/${f.id}">${esc(f.name)}</a></td></tr>
    <tr><th>${T('common.period')}</th><td>${esc(s.era)}</td></tr>
    <tr><th>${T('subgenre.origins')}</th><td>${topC.join(', ')}</td></tr>
    <tr><th>${T('common.artists')}</th><td>${ar.length}</td></tr>
    <tr><th>${T('common.composition')}</th><td>${COMPS.filter(k => ns[k]).map(k => `${ns[k]} <span class="inline-ico comp-${k}">${ICO[k]}</span>`).join(' · ')}</td></tr>
    <tr><th>${T('graph.lineage')}</th><td><a href="#/graph/${id}">${T('graph.see')}</a></td></tr>
    ${related.length ? `<tr><td colspan="2"><div class="hd">${T('subgenre.neighbouring_subgenres')}</div>${related.map(sLink).join(' · ')}</td></tr>` : ''}
   </table></div>
  </div></div>`;
}
const WHY = () => ({ g: T('related.band_member'), b: T('related.band_member'), m: T('related.same_band'), p: T('related.family'), c: T('related.spouse'), e: T('related.editorial_link'), s: T('related.same_scene') });
function artistPage(id) {
  const a = A[id]; if (!a) return notFound();
  const sims = a.sim.map(([b, why]) => ({ a: A[b], why })).filter(x => pass(x.a));
  // related artists: band and members, relatives and spouses, editorial links, then same scene; flag and genre of each
  const near = sims.filter(x => x.why !== 's');
  const scene = sims.filter(x => x.why === 's');
  const s0 = S[artSub(a)];
  // page shown under one of its subgenres: the artists who are related only through another one go to the end,
  // except the band, then its other members, then the relatives and spouses, always first
  const other = x => !/[gmpc]/.test(x.why) && !x.a.subs.includes(s0.id) && x.a.subs.some(y => a.subs.includes(y));
  const related = near.concat(scene).sort((x, y) => other(x) - other(y));
  const fams = a.fam;
  // albums: editorial selection first (“essential albums”); the albums taken from the rankings next.
  // For an artist who comes from the rankings only, their 3 best ranked albums serve as a starting point.
  // album, then listening link on the same line; rankings on a second line, shown by the star
  // 5 albums or more: the first 3, then “Show more” (4 albums or fewer: all of them, the button would reveal only one)
  const fold = a.albums.length >= 5;
  const albLi = (x, i) => `<li${fold && i >= 3 ? ' data-more hidden' : ''} class="${albumFilter() && !albumOk(x) ? 'dim' : ''}"><span class="al-t">${albumTxt(x, x.c?.length && 'alc-' + i)}</span>${listen(a, x)}${chartRow(x, 'alc-' + i)}</li>`;
  const ed = a.albums.filter(x => !x.ch), chA = a.albums.filter(x => x.ch);
  // album highlighted in the subgenre shown (picks, choice of the seeds): first
  const pick = a.albums[s0.picks?.[a.id]], albs = (ed.length ? ed.concat(chA) : chA).sort((x, y) => (y === pick) - (x === pick));
  return `<div class="crumb"><a href="#/">${T('common.home')}</a> › <a href="#/family/${s0.family}">${esc(F[s0.family].name)}</a> › ${sLink(s0.id)} › ${esc(a.name)}</div>
  <h2>${esc(a.name)}</h2>${bandLine(a)}
  <div class="pg"><div class="pg-main">
  <section class="art-s"><h3 class="sec">${T('artist.essential_albums', { n: a.albums.length })}</h3>
  <ol class="al">${albs.map(albLi).join('')}</ol>
  ${fold ? `<button class="all" id="albMore" aria-expanded="false">${T('artist.show_more_albums', { n: a.albums.length - 3 })}</button>` : ''}</section>
  ${sims.length ? `<section class="art-s"><h3 class="sec">${T('artist.related_artists')}</h3>${inl(related.map(x => ({ ...x, s: simSub(a, s0.id, x.a) })).map(x => `${aLink(x.a, x.s)} <span>${flagsOf(x.a)}</span><small>${esc(S[x.s].name)}</small>`), related.map(x => S[simSub(a, s0.id, x.a)].family),
    related.map(x => [compTip(x.a), x.a.countries.map(country).join(', '), x.why.split('').map(w => WHY()[w]).join(' + ')].filter(Boolean).join(' · '))).replace('<ul class="inl">', '<ul class="inl" id="simList">')}</section>` : ''}</div>
  <div class="pg-info">
  <div class="pg-box"><table class="infobox"><caption>${T('common.general_information')}</caption>
    ${wikiRow(a)}
    ${infoRow(T('common.origin'), `<span class="whole">${originF(a)}</span>`, 2, a.countries.map(country).join(', '))}
    ${infoRow(T('common.composition'), `${compSym(a)} ${compTitle(a)}`, 1, compTitle(a))}
    ${lifeRow(a)}
    ${infoRow(T('artist.genres'), a.subs.map(sLink).join(', '), 2, a.subs.map(x => S[x].name).join(', '))}
    ${infoRow(fams.length > 1 ? T('artist.families') : T('common.family'), fams.map(x => `<a href="#/family/${x}">${esc(F[x].name)}</a>`).join(', '), 2, fams.map(x => F[x].name).join(', '))}
   </table></div>
  </div></div>`;
}

// subtitle of the page: band(s) of a solo artist, or all the members of a band who have a page (“g” links
// of the related artists, whatever the filters); without a link, empty line kept: same band height for every artist
function bandLine(a) {
  // b: the other artist is their band; g: it is one of its members. The MusicBrainz type is not enough: King Diamond is a band there
  const part = (code, key) => { const l = a.sim.filter(([, why]) => why.includes(code)).map(([b]) => `<a href="#/artist/${b}">${esc(A[b].name)}</a>`);
    return l.length ? T(key, { n: l.length, v: l.join(', ') }) : ''; };
  return `<div class="sub-t">${[part('b', 'artist.bands'), part('g', 'artist.solo_members')].filter(Boolean).join(' · ')}</div>`;
}

// Wikipedia subdomains that are not valid language codes (Cantonese…); another unknown one is shown as is
const WIKI_TAGS = { 'zh-yue': 'yue', 'zh-min-nan': 'nan', 'zh-classical': 'lzh', 'bat-smg': 'sgs', 'fiu-vro': 'vro', 'roa-rup': 'rup' };
const wikiLang = l => { try { return new Intl.DisplayNames(LOCALE, { type: 'language' }).of(WIKI_TAGS[l] || l); } catch (e) { return l; } };
// Wikipedia article (Wikidata, through the MusicBrainz id; build.py wiki_links()): in the chosen language, otherwise
// in English, otherwise in another language, indicated after the title; a duo without a shared article has that of each
function wikiRow(a) {
  const w = PACK.wiki[DB.artists.indexOf(a)];
  if (!w) return infoRow(T('artist.wikipedia'), '', 2, '', T('artist.no_wikipedia'));
  const arts = (!Array.isArray(w) ? [[LANG, w]] : Array.isArray(w[0]) ? w : [w]).map(([l, t]) => [l, t === 1 ? a.name : t]);
  const link = ([l, title]) => {
    const url = `https://${l}.wikipedia.org/wiki/${encodeURIComponent(title.replace(/ /g, '_'))}`;
    const other = l === LANG ? '' : ` <small>(${esc(wikiLang(l))})</small>`;
    return ext(url, esc(title)).replace('<a ', `<a hreflang="${WIKI_TAGS[l] || l}" lang="${WIKI_TAGS[l] || l}" `) + other; };
  return infoRow(T('artist.wikipedia'), arts.map(link).join(', '), 2, arts.map(x => x[1]).join(', '));
}
// row of the infobox of the artist page: 6 rows always present (no type: the composition says band or person), of the same height for every artist; value
// on n reserved lines (1: composition, year; 2: Wikipedia, origin, genres, family), cut beyond that (whole text as a tooltip);
// missing value: grey mention
// birth and death of a person, formation and split of a band: a single row (unknown type: neutral label)
const lifeRow = a => {
  const [start, span] = a.type === 'Person' ? ['artist.born', 'artist.born_died'] : a.type ? ['artist.formed', 'artist.active_years'] : ['artist.born_or_formed', 'artist.active_years'];
  return infoRow(T(a.end ? span : start), a.end && a.end !== a.begin ? `${a.begin || '?'} – ${a.end}` : a.begin, 1);
};
const infoRow = (label, html, n, title = '', none = T('artist.not_available')) =>
  `<tr class="l${n}"><th>${label}</th><td><div class="v"${title ? ` title="${esc(title)}"` : ''}>${html || `<span class="na">${none}</span>`}</div></td></tr>`;

// inline list collapsed to FOLD_ROWS lines (one fewer if a single item were left hidden), followed by “Show more (n)” / “Show less”; collapsed, it is
// computed again when its width changes (lines that fit depend on the width of the screen)
const FOLD_ROWS = 3;
function foldRows(ul, key, label) {
  const b = Object.assign(document.createElement('button'), { className: 'all' }); b.setAttribute('aria-expanded', resOpen.has(key)); ul.after(b);
  const fit = () => { if (resOpen.has(key)) { b.textContent = T('common.show_less'); return; }
    const li = [...ul.children]; li.forEach(l => l.hidden = false);
    const tops = [...new Set(li.map(l => l.offsetTop))].sort((x, y) => x - y), from = k => tops[k] === undefined ? [] : li.filter(l => l.offsetTop >= tops[k]);
    // never “Show more (1)”: with a single hidden item, collapse one line earlier (like the albums: 3 out of 5 and more)
    let hide = from(FOLD_ROWS); if (hide.length === 1) hide = from(FOLD_ROWS - 1);
    hide.forEach(l => l.hidden = true); b.hidden = !hide.length; b.textContent = label(hide.length); };
  b.onclick = () => { const o = !resOpen.has(key); resOpen[o ? 'add' : 'delete'](key); b.setAttribute('aria-expanded', o);
    if (o) [...ul.children].forEach(l => l.hidden = false); fit(); };
  new ResizeObserver(fit).observe(ul);
  fit(); document.fonts.ready.then(fit);  // the fonts of the site (text, flags) change the width of the items: computed again when they arrive
}

// active filters, given at the head of the page
function filterTxt() {
  const fl = [];
  if (st.subgenre.length) fl.push(T('filters.banner_styles', { v: esc(subgenreTxt()) }));
  if (st.country.length) fl.push(T('filters.banner_countries', { n: st.country.length, v: esc(orList(st.country.map(country))) }));
  if (st.comp.length) fl.push(T('filters.banner_composition', { v: orList(st.comp.map(k => compName(k) + ' ' + `<span class="inline-ico">${ICO[k]}</span>`)) }));
  if (st.decade.length) fl.push(esc(decadeTxt()));
  if (st.ranked) fl.push(`${T('filters.banner_ranked')} <span class="star">${ICO_STAR}</span>`);
  return fl;
}
function pageOf(h, word, key) {
  const lost = { html: notFound(), title: T('page.not_found'), lost: true };
  if (word === 'artist') { const a = A[key]; return a ? { html: artistPage(key), title: a.name, fam: S[artSub(a)].family } : lost; }
  if (word === 'subgenre') return S[key] ? { html: subPage(key), title: S[key].name, fam: S[key].family } : lost;
  if (word === 'family') return F[key] ? { html: famPage(key), title: F[key].name, fam: key } : lost;
  if (h === '#/ranking') return { html: chartsPage(), title: T('common.album_ranking'), roll: true };
  if (h === '#/about') return { html: aboutPage(), title: T('common.about'), stay: true };
  if (h === '#/api') return { html: apiPage(), title: 'API', stay: true };
  if (h === '#/map') return { html: mapPage(), title: T('common.world_map'), roll: true };
  if (h === '#/graph') return { html: graphPage(), title: T('graph.title'), stay: true };
  if (word === 'graph') { const x = S[key] || F[key]; return x ? { html: graphPage(key), title: `${x.name} - ${T('graph.graph')}`, fam: x.family || key } : lost; }
  if (h === '#/') return { html: home(), title: anyFilter() ? T('common.filtered_search') : '', stay: true };
  return lost;
}
// blocks clipped to a few lines (.clip: tiles of the home page, subgenres of a family), with “Show all” if something goes beyond. What is hidden is out of
// reach of the keyboard (data-cut). Everything is measured, then written: one layout for all the blocks. Computed again when the width or the fonts change
const clipW = new WeakMap(), clipObs = new ResizeObserver(es => fitClips(es.map(e => e.target).filter(c => clipW.get(c) !== c.clientWidth)));
document.fonts.addEventListener('loadingdone', () => fitClips($$('#main .clip')));
function fitClips(l) {
  l.forEach(c => c.classList.remove('fits', 'open'));
  const seen = l.map(c => { const li = [...c.querySelectorAll('li')], top = c.offsetTop + c.clientHeight - 2;
    clipW.set(c, c.clientWidth);
    return { fits: li.length ? new Set(li.map(x => x.offsetTop)).size <= +getComputedStyle(c).getPropertyValue('--clip-lines') : c.scrollHeight <= c.clientHeight + 2,
      out: (li.length ? li : [...c.querySelectorAll('a')]).map(x => [x, x.offsetTop >= top]) }; });
  l.forEach((c, i) => { const { fits, out } = seen[i], key = c.dataset.key; let b = c.nextElementSibling?.matches('.all') ? c.nextElementSibling : null;
    c.classList.toggle('fits', fits);
    if (fits) { b?.remove(); out.forEach(([x]) => x.toggleAttribute('data-cut', false)); return; }
    if (!b) { b = Object.assign(document.createElement('button'), { className: 'all' }); c.after(b); }
    const paint = () => { const o = resOpen.has(key); c.classList.toggle('open', o); b.setAttribute('aria-expanded', o); b.textContent = o ? T('common.show_less') : T('page.show_all');
      out.forEach(([x, cut]) => x.toggleAttribute('data-cut', cut && !o)); };
    b.onclick = () => { resOpen[resOpen.has(key) ? 'delete' : 'add'](key); paint(); }; paint(); });
}
const matchTxt = () => nArt(DB.artists.filter(a => pass(a)).length);  // results of the filters (announce)
function afterRender(h, w, word, key) {
  document.querySelectorAll('.inline-ico:empty').forEach(e => e.innerHTML = ICO[e.className.match(/\bcomp-(f|fx|m|nb|u)\b/)[1]]);
  const clips = [...w.querySelectorAll('.clip')]; clips.forEach(c => { c.dataset.key = `clip/${h}/${c.parentNode.dataset.fam || ''}`; });
  clipObs.disconnect(); fitClips(clips); clips.forEach(c => clipObs.observe(c));
  homeTiles();
  const sl = $('#simList'); if (sl) foldRows(sl, 'sim/' + key, n => T('artist.show_more_artists', { n }));
  const famL = $('#famList'); if (famL) foldRows(famL, 'near/' + key, n => T('subgenre.show_more_subgenres', { n }));
  if (word === 'subgenre') discList(key);
  if ($('#graphBox')) mountGraph(key);
  const hint = inGraph() ? 'graph.search' : 'header.search_placeholder'; $('#q').dataset.i18nPlaceholder = hint; $('#q').placeholder = T(hint);  // the search adapts to the genealogy
  const fm = $('#famMore');  // collapsed key artists of a family
  if (fm) { const id = 'top/' + key, paint = () => { const o = resOpen.has(id);
      w.querySelectorAll('tr[data-more]').forEach(r => r.hidden = !o); fm.setAttribute('aria-expanded', o); fm.textContent = o ? T('common.show_less') : T('page.show_all'); };
    fm.onclick = () => { const o = !resOpen.has(id); resOpen[o ? 'add' : 'delete'](id); paint();
      if (!o) fm.scrollIntoView({ block: 'center' }); };  // collapsed: the button stays in view
    paint(); }
  w.querySelectorAll('details[data-key]').forEach(d => d.ontoggle = () => resFlip[d.open === (d.dataset.def === 'true') ? 'delete' : 'add'](d.dataset.key));
  w.querySelectorAll('.fres>.all').forEach(b => b.onclick = () => {  // collapsed artists of a subgenre of the filtered search
    const o = b.getAttribute('aria-expanded') !== 'true'; resOpen[o ? 'add' : 'delete'](b.dataset.sub);
    [...b.parentNode.querySelectorAll('tr')].slice(1 + RES_TOP).forEach(r => r.hidden = !o); b.setAttribute('aria-expanded', o);
    b.textContent = o ? T('common.show_less') : T('artist.show_more_artists', { n: +b.dataset.n });
    if (!o) b.scrollIntoView({ block: 'center' }); });  // collapsed: the button stays in view
  const am = $('#albMore');  // collapsed albums of the artist page
  if (am) { const id = 'alb/' + key, paint = () => { const o = resOpen.has(id);
      w.querySelectorAll('ol.al li[data-more]').forEach(li => li.hidden = !o); am.setAttribute('aria-expanded', o);
      am.textContent = o ? T('common.show_less') : T('artist.show_more_albums', { n: A[key].albums.length - 3 }); };
    am.onclick = () => { resOpen[resOpen.has(id) ? 'delete' : 'add'](id); paint(); }; paint(); }
  listsObs.disconnect(); if ($('.ph .lists')) { listsClip(); stripAt(); listsObs.observe($('header')); }
  rowsObs.disconnect(); w.querySelectorAll('[data-rows]').forEach(c => rowsObs.observe(c));  // immediate first call: rowsClip
  // more families: the button goes away with the old page, the focus goes to the first family added
  const rm = $('#resMore'); if (rm) rm.onclick = () => { const y = window.scrollY, k = $$('.ffam').length; resultLimit = +rm.dataset.n + RES_STEP; render();
    $$('.ffam>summary')[k]?.focus({ preventScroll: true }); window.scrollTo(0, y); };
  // change of page in the ranking: the page stays in place from the top bar; from the bottom one, back
  // to the top bar (below the fixed header), to read the new page from its start
  document.querySelectorAll('.pager [data-page]').forEach(b => b.onclick = () => {
    const bar = b.closest('.pager'), bottom = bar !== $('.pager'), y = window.scrollY, d = b.dataset.step, x = bar.querySelector('.pg-strip').scrollLeft;
    chartPage = +b.dataset.page; render(); stripAt(x);
    const top = $('.pager');
    // the keyboard focus stays on the arrow (the current hundred if there is no further page on that side)
    if (d) ($(`.pager [data-step="${d}"]:enabled`) || top.querySelector('[aria-current]')).focus({ preventScroll: true });
    if (!bottom) { window.scrollTo(0, y); return; }
    // mobile: the title and its rule stay stuck below the header
    const t = $('.ph.roll>.ph-t'), stuck = t && getComputedStyle(t).position === 'sticky' ? t.offsetHeight + $('.ph-line').offsetHeight : 0;
    window.scrollTo(0, top.getBoundingClientRect().top + window.scrollY - $('header').offsetHeight - (stuck || top.offsetHeight) - (stuck && parseFloat(getComputedStyle(top).marginTop)));
  });
}
const randomPage = () => '#/artist/' + DB.artists[Math.floor(Math.random() * DB.artists.length)].id;
function onFilter() {
  setFilters(() => { st.comp = $$('#fComp input:checked').map(i => i.value); st.ranked = $('#fRanked').checked ? '1' : ''; });
}
$('#fRanked').addEventListener('change', onFilter);
$$('#fComp input').forEach(i => i.addEventListener('change', onFilter));

// ---------- search ----------
// what has a page (not the albums), in three groups always in this order: families, subgenres, artists
function buildIdx() {
  const row = (kind, x, name, meta) => ({ k: searchKey(x.name), h: `#/${kind}/${x.id}`, l: name + (meta ? ` <span class="meta">· ${esc(meta)}</span>` : '') });
  IDX = [
    { id: 'family', title: T('search.families'), rows: DB.families.map(f => row('family', f, `<b>${esc(f.name)}</b>`)) },
    { id: 'subgenre', title: T('search.subgenres'), rows: DB.subgenres.map(s => row('subgenre', s, `<b>${esc(s.name)}</b>`, F[s.family].name)) },
    { id: 'artist', title: T('common.artists'), rows: DB.artists.map(a => row('artist', a, esc(a.name), S[a.subs[0]].name)) }];
}
// in the genealogy, families and subgenres lead to their place in it; artists have none: always their page
const inGraph = () => /^#\/graph\b/.test(route());
function findRows(text) {
  const q = searchKey(text), graph = inGraph();
  // a single letter: the exact name only (“X”), otherwise nothing
  const hit = q.length > 1 ? x => x.k.includes(q) : x => x.k === q;
  if (!q || (q.length < 2 && !IDX.some(g => g.rows.some(hit)))) return null;
  // within a group: the names that start with the input first, then the shortest
  return IDX.flatMap(g => g.rows.filter(hit)
    .sort((a, b) => !a.k.startsWith(q) - !b.k.startsWith(q) || a.k.length - b.k.length).map(x => ({ ...x, h: graph && g.id !== 'artist' ? x.h.replace(/^#\/\w+/, '#/graph') : x.h, g: g.id, exact: x.k === q })));
}
