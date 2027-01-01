// Application shared by both sites: the main one and the classical one (/classical/). common.py puts this file first,
// then that of the site (main.js or classical.js: its own data, pages and filters), then start().
// isClassical chooses the few differences. Each site provides:
//   DB, F (families), S (subgenres or repertoires), nameData(): names of the data in the language;
//   st (filters, by parameter of the address), KNOWN (accepted values), pass(), fillSelects(), subCounts(), filterTxt(), resetLimits();
//   pageOf(): the page of a route { html, title, fam, stay, roll, lost }; afterRender(): what makes it active; randomPage();
//   buildIdx(), findRows(): search; MAP_STEPS, MAP_TITLE(), nArt(), mapCounts(): map.
const BOOT = window.MI_BOOT, LANGS = Object.keys(BOOT.langs), isClassical = BOOT.classical;
const REPO = 'https://github.com/Musica-Incognita/musica-incognita.github.io';
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const uniq = l => [...new Set(l)];
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
// tables by id, without a prototype: an id coming from the address (“constructor”, “__proto__”…) never
// lands on a property inherited from Object
const byId = l => Object.assign(Object.create(null), Object.fromEntries(l.map(x => [x.id, x])));

// ---------- languages ----------
// One language = src/i18n/<code>.json (texts of the interface, by key) + data/i18n/<code>.json (names of the families,
// subgenres, countries and rankings; the French of the data comes from the seeds), and likewise in classical/. build.py joins them in
// assets/i18n/<code>.js (window.MI_I18N[code], missing keys completed from the default language). The start-up
// script of the page (src/lang.js) chooses the language and loads only that one; the others are loaded on a change.
const store = { get: k => { try { return localStorage.getItem(k); } catch (e) { return null; } },
  set: (k, v) => { try { localStorage.setItem(k, v); } catch (e) { /* storage not available (isolated frame) */ } },
  del: k => { try { localStorage.removeItem(k); } catch (e) { /* same here */ } } };
// listening services: plain search links “artist album” (no data exchanged with them); order of the menu,
// Tidal first (the user's choice). A site cannot know which service one is logged in to: the service is
// chosen on the first click on “Listen” and remembered (mi-listen), and can be changed in the “Settings” menu
const SERVICES = [['tidal', 'Tidal', 'https://listen.tidal.com/search?q='], ['spotify', 'Spotify', 'https://open.spotify.com/search/'],
  ['youtube', 'YouTube Music', 'https://music.youtube.com/search?q='], ['apple', 'Apple Music', 'https://music.apple.com/search?term='],
  ['amazon', 'Amazon Music', 'https://music.amazon.com/search/'], ['deezer', 'Deezer', 'https://www.deezer.com/search/'],
  ['qobuz', 'Qobuz', 'https://www.qobuz.com/{shop}/search?q=']];
// Qobuz: search of its public site (its web player cannot be opened on a search), in the shop of the site's language
const QOBUZ_SHOPS = { en: 'us-en', es: 'es-es', fr: 'fr-fr' };
const searchUrl = (s, q) => s[2].replace('{shop}', QOBUZ_SHOPS[LANG] || 'us-en') + q;
const service = () => SERVICES.find(s => s[0] === store.get('mi-listen'));
let LANG = BOOT.lang, PACK, LOCALE, PLURAL;
// T('…', { n, … }): text in the current language; {name} replaced by the variable (numbers in the format of the language);
// plural text = object by CLDR category (one, few, many, other…), chosen from n
const num = n => n.toLocaleString(LOCALE);
function T(k, v) {
  let t = PACK.ui[k];
  if (t == null) return k;  // unknown key: visible as is (check.py checks that none is missing)
  // plural without a number (called without variables): “other” form, rather than an error that would block the page
  if (typeof t === 'object') t = (typeof v?.n === 'number' ? t[PLURAL.select(v.n)] : null) ?? t.other;
  return v ? t.replace(/\{(\w+)\}/g, (m, x) => x in v ? (typeof v[x] === 'number' ? num(v[x]) : v[x]) : m) : t;
}
// lists “a, b and c” / “a, b or c” in each language
const andList = l => new Intl.ListFormat(LOCALE, { type: 'conjunction' }).format(l);
const orList = l => new Intl.ListFormat(LOCALE, { type: 'disjunction' }).format(l);
// current choice of a group of buttons: value in data-v, data-t (theme) or data-l (language)
const press = (box, v) => $$(box + ' button').forEach(b => { const on = (b.dataset.v ?? b.dataset.t ?? b.dataset.l) === v; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); });
function applyLang() {
  PACK = window.MI_I18N[LANG]; LOCALE = PACK.locale; PLURAL = new Intl.PluralRules(LOCALE);
  nameData(PACK.data);
  document.documentElement.lang = LANG;
  // fixed texts of the page: data-i18n (text), data-i18n-placeholder, data-i18n-title, data-i18n-aria-label
  $$('[data-i18n]').forEach(e => { e.textContent = T(e.dataset.i18n); });
  [['placeholder', 'i18nPlaceholder'], ['title', 'i18nTitle'], ['aria-label', 'i18nAriaLabel']].forEach(([a, d]) =>
    $$(`[data-i18n-${a}]`).forEach(e => e.setAttribute(a, T(e.dataset[d]))));
  // version number (site_version() in build.py), the same for both sites, in the “Settings” menu
  const v = BOOT.version;
  $('#setver').textContent = v ? T('header.version', { v }) : '';
  // listening service: “Ask each time” (menu every time) or one service
  $('#listensel').innerHTML = `<option value="">${T('listen.ask')}</option>` + SERVICES.map(([id, n]) => `<option value="${id}">${n}</option>`).join('');
  $('#listensel').value = service()?.[0] || '';
  press('#langsw', LANG);
}
// language selector: one button per language (code), name of the language in its own language on hover
$('#langsw').innerHTML = LANGS.map(l => `<button type="button" data-l="${l}" lang="${l}" title="${esc(BOOT.langs[l].name)}">${l.toUpperCase()}</button>`).join('');
// another language: its file is loaded the first time (a single request per language)
const loadLang = l => window.MI_I18N[l] ? Promise.resolve() : new Promise((ok, ko) => {
  const e = document.createElement('script'); e.src = BOOT.langs[l].src; e.onload = ok; e.onerror = ko; document.head.append(e); });
const setFam = (el, id) => { if (id) el.dataset.fam = id; else delete el.dataset.fam; };
// letters without a decomposed form, written as people type them (“Fazıl” -> “fazil”, “Lindstrøm” -> “lindstrom”)
const PLAIN = { ı: 'i', ø: 'o', ł: 'l', đ: 'd', ð: 'd', œ: 'oe', æ: 'ae', ß: 'ss' };
const norm = s => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[ıøłđðœæß]/g, c => PLAIN[c]);
// name of a family, a subgenre, an era, as HTML; classical site: “XIXe siècle” with its e as a superscript
const sup = s => isClassical ? esc(s).replace(/\b([XVI]+)e siècle/g, '$1<sup>e</sup> siècle') : esc(s);
const flag = c => c && c.length === 2 && /^[A-Z]{2}$/.test(c) && c !== 'XW' ? String.fromCodePoint(...[...c].map(x => 127397 + x.charCodeAt(0))) : '';
// name of a country: on the main site, that of the database; otherwise (classical site, country of the map without an artist), that of the browser
let REGIONS, REGIONS_LANG;
const country = c => { const own = !isClassical && (PACK.data.countries[c] || DB.countries[c]); if (own) return own;
  if (REGIONS_LANG !== LOCALE) { REGIONS = new Intl.DisplayNames([LOCALE], { type: 'region' }); REGIONS_LANG = LOCALE; }
  return REGIONS.of(c); };
// flags: emoji drawn by the embedded font “Twemoji Country Flags” (--flag variable), so that they are also shown
// on Windows and on Linux without an emoji font. Returns HTML.
const flagOf = c => flag(c) ? `<span class="flag" aria-hidden="true">${flag(c)}</span>` : '';
// name of the country preceded by its flag (HTML)
const countryF = c => (flag(c) ? flagOf(c) + '\u00a0' : '') + esc(country(c));
// every country of an artist or a composer, the main one first: flags and names, or flags alone where space is tight
const originF = x => x.countries.map(countryF).join(', ');
const flagsOf = x => x.countries.map(flagOf).join(' ');

// ---------- icons ----------
// line icon; w: thickness
const ic = (p, w = 2.2) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${p}</svg>`;
// composition symbols drawn in SVG (the glyphs ♀ ♂ ⚲ are aligned differently from one font to another)
const ICO = (() => { const F = (x, c) => `<g stroke="${c}"><circle cx="${x + 6}" cy="6" r="4"/><path d="M${x + 6} 10v5.2M${x + 3.4} 12.7h5.2"/></g>`,
    M = (x, c) => `<g stroke="${c}"><circle cx="${x + 5.5}" cy="10" r="4"/><path d="M${x + 8.4} 7.1l4.6-4.6M${x + 9} 2.5h4v4"/></g>`,
    svg = (w, b) => `<svg viewBox="0 0 ${w} 16" width="${w / 16}em" height="1em" fill="none" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${b}</svg>`;
  return { f: svg(12, F(0, 'var(--comp-f)')), m: svg(14, M(0, 'var(--comp-m)')), fx: svg(29, F(0, 'var(--comp-f)') + M(14.5, 'var(--comp-m)')),
    nb: svg(12, `<g stroke="var(--comp-nb)"><circle cx="6" cy="6" r="4"/><path d="M6 10v5.2"/></g>`),
    u: svg(12, `<g stroke="var(--comp-u)"><path d="M3 5.2a3 3 0 1 1 4.2 2.7C6.4 8.3 6 8.9 6 9.8v1"/><path d="M6 14.2v.1"/></g>`) }; })();
// search links (neither playback nor platform id: the search is filled in with artist + album)
// icons of the “Copy” button: two overlapping sheets; tick after the copy; cross on a failure
const ICO_COPY = ic('<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1"/>');
const ICO_OK = ic('<path d="M5 12.5 10 17.5 19 7"/>'), ICO_FAIL = ic('<path d="M6 6l12 12M18 6 6 18"/>');
const ICO_PLAY = ic('<path d="M7 4.5v15l12-7.5z"/>');
const ICO_UP = ic('<path d="M12 19V5M5.5 11.5 12 5l6.5 6.5"/>');

// ---------- addresses ----------
// The code works with routes “#/artist/<id>”; the visible address is a real path (/artist/<id>/, an HTML page generated
// by build.py for the preview of shared links) and the internal navigation goes through the history, without a reload.
// The site is always served over http (GitHub Pages, or python3 scripts/make.py serve locally), never as file://.
// BOOT.base: '' or '/classical', at the start of every address of the site.
const toPath = r => BOOT.base + r.replace(/^#/, '').replace(/\/?$/, '/');                                        // #/artist/x -> /artist/x/
const toRoute = p => '#' + (p.slice(BOOT.base.length).replace(/index\.html$/, '').replace(/\/+$/, '') || '/');                             // /artist/x/ -> #/artist/x
const route = () => toRoute(location.pathname);
// opens a route (#/artist/x or /artist/x/); replace: replaces the history entry instead of adding one;
// from: origin (that of the page shown by default)
function go(r, replace, from = isClassical ? null : pageFrom()) {
  r = r.startsWith('#') ? r : toRoute(r);
  // the ranking opens at its first page; Back and Forward give back the page that was left (readFilters)
  if (!isClassical) chartPage = 0;
  const u = toPath(r) + location.search.replace(/([?&])page=[^&]*&?/, '$1').replace(/[?&]$/, '');
  if (replace) history.replaceState({ from, key: history.state?.key }, '', u); else if (location.pathname + location.search !== u) history.pushState({ from, key: Date.now() }, '', u);
  drawer(false); render(); if (!replace) { window.scrollTo(0, 0); focusPage(); }
}
// internal links written #/… in the code: real paths (copy the link, new tab, robots)
// last tile of the home page: one big button to the home page of the other site, with its name and its four figures (PACK.other, written by build.py).
// No direct link to its families: one would change site without noticing
const OTHER_ICO = isClassical ? '<circle cx="12" cy="12" r="9.5"/><circle cx="12" cy="12" r="3.2"/><circle cx="12" cy="12" r=".9" fill="currentColor" stroke="none"/><path d="M5.8 12A6.2 6.2 0 0 1 12 5.8M18.2 12a6.2 6.2 0 0 1-6.2 6.2"/>'
  : '<path d="M376 415C374 427 376 428 382 434C398 449 419 470 438 491C522 583 572 702 572 815C572 902 548 988 507 1048C492 1070 466 1098 455 1098C441 1098 410 1072 390 1050C316 968 292 843 292 739C292 681 299 616 306 575C308 563 309 561 297 551C233 498 164 437 112 373C43 287 0 194 0 87C0 -87 119 -252 364 -252C387 -252 413 -250 433 -246C444 -244 446 -243 448 -255C460 -322 475 -409 475 -456C475 -604 375 -622 316 -622C262 -622 236 -606 236 -593C236 -586 245 -583 268 -576C299 -567 335 -540 335 -482C335 -427 300 -380 239 -380C172 -380 132 -433 132 -495C132 -560 171 -658 322 -658C389 -658 519 -628 519 -458C519 -401 501 -306 490 -244C488 -232 489 -233 503 -227C604 -187 671 -102 671 11C671 139 577 252 430 252C404 252 404 252 401 270ZM470 943C503 943 530 916 530 861C530 792 497 728 419 650C403 634 379 611 356 591C349 585 345 586 343 599C339 625 337 659 337 691C337 847 409 943 470 943ZM361 262C364 243 364 244 346 238C258 208 201 129 201 44C201 -46 248 -110 316 -133C324 -136 336 -139 343 -139C351 -139 355 -134 355 -128C355 -121 347 -118 340 -115C298 -97 268 -54 268 -8C268 49 307 92 368 109C384 113 386 112 388 101L438 -197C440 -208 439 -208 424 -211C408 -214 388 -216 368 -216C193 -216 80 -119 80 20C80 79 90 158 173 252C233 319 279 356 326 394C336 402 338 401 340 390ZM430 103C428 115 429 118 441 117C522 110 589 42 589 -46C589 -109 551 -160 495 -188C483 -194 481 -194 479 -182Z" transform="translate(7.91 14.68) scale(0.0122 -0.0122)" fill="currentColor" stroke="none"/>';
function otherTile() {
  return `<div class="portal other"><h3><a href="${isClassical ? '/' : '/classical/'}"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${OTHER_ICO}</svg><b>${T('home.other')}</b><i><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg></i>
    <span class="o-figs">${PACK.other.map(([n, what]) => `<span><strong>${num(n)}</strong> ${what}</span>`).join('')}</span></a></h3></div>`;
}
// transition screen to the other site: in its colours (.to), with its logo, which the page reached takes over (mi-pass) and keeps for PASS_MIN ms
// once it is ready. At the start, the logo of the site being left flips like a coin and shows the other one on its back (.disc.flip). Towards the classical site, an empty space below the name, where its handwritten label
// (.pass-lab) is written on arrival (its font is loaded only there)
const PASS_MIN = 700;
// adds a class and waits for the end of the animations that it starts on the element
const played = (e, c) => { e.classList.add(c); return Promise.allSettled(e.getAnimations().map(a => a.finished)); };
function passTo(to) {
  if ($('#pass.to')) return;  // already leaving: Enter pressed twice
  const p = $('#pass'), own = p.cloneNode(true), undo = () => { clearTimeout(late); p.replaceWith(own); };
  try { sessionStorage.setItem('mi-pass', 1); } catch (e) { /* storage blocked: screen at the start only */ }
  const disc = $('.disc', p), back = new Image(), s = $('span', p); back.alt = ''; back.src = to + 'assets/logo.svg'; disc.append(back);
  if (isClassical) s.remove(); p.hidden = false;
  // page shown again as it was by Back, or other site that cannot be reached: the screen goes away
  const late = setTimeout(() => { undo(); try { sessionStorage.removeItem('mi-pass'); } catch (e) { /* storage blocked */ } }, 15000);
  addEventListener('pageshow', e => { if (e.persisted) undo(); }, { once: true });
  Promise.all([played(p, 'to'), back.decode().catch(() => {})]).then(() => played(disc, 'flip')).then(() => { location.href = to + (inLang() ? '?lang=' + LANG : ''); });
}
function passEnd() {
  clearTimeout(window.MI_PASS);  // safety of the start-up (index.html): it must not cut a later passTo()
  const p = $('#pass'), lab = $('.pass-lab', p); if (p.hidden) return;
  const wait = ms => new Promise(ok => setTimeout(ok, ms));
  // the label waits for its font, two seconds at most
  (lab ? Promise.race([document.fonts.load(getComputedStyle(lab).font).catch(() => {}), wait(2000)]).then(() => played(lab, 'on')) : Promise.resolve())
    .then(() => wait(PASS_MIN)).then(() => played(p, 'end')).then(() => { p.hidden = true; p.classList.remove('end'); });
}
// what scrolls inside the page (central part of an artist page on a desktop computer): the browser gives back the scrolling of the page on Back and
// Forward, not that one. Position of each history entry (key: none for the page opened first), kept during the visit
const innerTop = new Map();
document.addEventListener('scroll', e => { if (e.target.isConnected && e.target.matches?.('.pg-main')) innerTop.set(history.state?.key, e.target.scrollTop); }, { passive: true, capture: true });
const fixLinks = root => $$('a[href^="#/"]', root).forEach(a => a.setAttribute('href', toPath(a.getAttribute('href'))));

// ---------- filters ----------
// read from the address on loading and at each Back / Forward (each history entry keeps its filters);
// only the known values are kept (old link, typing mistake, forged link)
function readFilters() {
  const u = new URLSearchParams(location.search);
  for (const k in st) { const v = u.get(k) || ''; st[k] = Array.isArray(st[k]) ? uniq(v.split(',')).filter(x => x && KNOWN[k](x)) : v && '1'; }
  if (!isClassical) chartPage = Math.max(0, (parseInt(u.get('page'), 10) || 1) - 1);
}
const nFilters = () => Object.values(st).reduce((n, v) => n + v.length, 0), anyFilter = () => nFilters() > 0;
const resetFilters = () => { for (const k in st) st[k] = Array.isArray(st[k]) ? [] : ''; resetLimits(); };
// ?lang= stays in the address if it was there (link shared in one language), up to date if the language changes; also towards the other site (passTo)
const inLang = () => new URLSearchParams(location.search).has('lang');
function saveUrl() {
  const u = new URLSearchParams(); if (inLang()) u.set('lang', LANG);
  for (const k in st) { const v = Array.isArray(st[k]) ? st[k].join(',') : st[k]; if (v) u.set(k, v); }
  if (!isClassical && chartPage && route() === '#/ranking') u.set('page', chartPage + 1);
  // commas kept as they are (comp=f,fx rather than comp=f%2Cfx): readable shared links
  const q = u.toString().replace(/%2C/g, ','), page = location.pathname + (q ? '?' + q : ''); try { history.replaceState(history.state, '', page + location.hash); } catch (e) { /* isolated frame: the URL cannot be changed */ }
  // address given by the “Share” button of phones: the page shown with its filters, not the one opened first (404.html has none)
  [['link[rel=canonical]', 'href'], ['meta[property="og:url"]', 'content']].forEach(([s, a]) => { const e = $(s); if (e) e.setAttribute(a, new URL(page, e.getAttribute(a)).href); });
}
// change of filter: the current page is narrowed down. Classical site: the home page becomes the filtered search, a step in the history
function setFilters(change) {
  const home = isClassical && route() === '#/' && !anyFilter(); change(); resetLimits();
  if (home && anyFilter()) { history.pushState(history.state, '', location.href); window.scrollTo(0, 0); }
  render(); announce();
}
// number of results of the filters, said by screen readers: the page changes without anything receiving the focus. matchTxt: “12 artists”
const announce = () => { $('#live').textContent = T(anyFilter() ? 'filters.status' : 'filters.status_none', { v: matchTxt() }); };
// tree of the subgenres (or repertoires) by family: a ticked family = all of its own; that of the current page is in bold, its family expanded
const SUB = isClassical ? 'repertoire' : 'subgenre', treeFold = $(isClassical ? '#foldRepertoire' : '#foldSubgenre');
// built only when its section is open (half of the elements of the home page): otherwise when it opens
let treeOld = true;
treeFold.addEventListener('toggle', () => { if (treeFold.open && treeOld) { tree(); fixLinks($('#tree')); } });
function tree() {
  treeOld = !treeFold.open; if (treeOld) return;
  const [, word, id] = route().match(/^#\/(\w+)\/(.+)/) || [];
  const cur = word === SUB ? id : isClassical && word === 'work' ? W[id]?.sub : undefined;
  const curFam = cur ? S[cur]?.family : word === 'family' ? id : undefined;
  const open = new Set($$('#tree details[open]').map(d => d.dataset.f)), focus = document.activeElement.closest?.('#tree input')?.dataset;
  const { sub: n, fam: total } = subCounts();
  $('#tree').innerHTML = DB.families.map(f => {
    const tot = total(f), sel = f.subs.filter(x => st[SUB].includes(x)).length;
    return `<details data-f="${f.id}" ${f.id === curFam || open.has(f.id) || (sel && sel < f.subs.length) ? 'open' : ''} class="${tot ? '' : 'dim'}"><summary><input type="checkbox" data-fam="${f.id}" ${sel === f.subs.length ? 'checked' : ''} ${sel && sel < f.subs.length ? 'data-mixed="1"' : ''} aria-label="${esc(f.name)}"> <a href="#/family/${f.id}">${sup(f.name)}</a> <span>${tot}</span></summary>` +
      f.subs.map(id => { const k = n(id); return `<label class="s ${id === cur ? 'cur' : ''} ${k ? '' : 'dim'}"><input type="checkbox" data-sub="${id}" ${st[SUB].includes(id) ? 'checked' : ''}> <a href="#/${SUB}/${id}">${sup(S[id].name)}</a><span>${k}</span></label>`; }).join('') + '</details>';
  }).join('');
  $$('#tree input[data-mixed]').forEach(i => i.indeterminate = true);
  // tree redrawn: the box ticked with the keyboard gets the focus back
  if (focus) $(focus.sub ? `#tree [data-sub="${focus.sub}"]` : `#tree [data-fam="${focus.fam}"]`).focus({ preventScroll: true });
}
$('#tree').addEventListener('change', e => { const i = e.target, l = i.dataset.sub ? [i.dataset.sub] : F[i.dataset.fam].subs;
  setFilters(() => { st[SUB] = st[SUB].filter(x => !l.includes(x)).concat(i.checked ? l : []); }); });
// drop-down list with a search and tick boxes; label: text of a choice (searched, tooltip), pre: HTML placed before it (flag),
// html: HTML of the choice in the list, chip: in its pill. The list is built only when it is open (box.list: with the values of the last call)
function multi(sel, key, values, counts, { label, pre = () => '', html = v => `${pre(v) ? pre(v) + '\u00a0' : ''}${esc(label(v))}`, chip = html }) {
  const box = $(sel), inp = $('input', box), dd = $('.dd', box), chips = $('.sel', box);
  box.list = () => { const q = norm(inp.value.trim());
    const shown = values.filter(v => !q || norm(label(v)).split(/[\s'’-]+/).some(w => w.startsWith(q)) || norm(label(v)).startsWith(q));
    dd.innerHTML = shown.map(v => `<label><input type="checkbox" data-v="${esc(v)}" ${st[key].includes(v) ? 'checked' : ''}> ${html(v)}<span>${counts[v] || 0}</span></label>`).join('') || `<div class="none">${T('common.no_results')}</div>`; };
  if (box.classList.contains('open')) box.list(); else dd.replaceChildren();
  chips.innerHTML = st[key].map(v => `<span title="${esc(label(v))}"><span>${chip(v)}</span><button type="button" data-v="${esc(v)}" title="${T('filters.remove')}" aria-label="${esc(T('filters.remove_value', { v: label(v) }))}">×</button></span>`).join('');
  if (box.dataset.init) return;
  box.dataset.init = 1;
  // render() rebuilds the list and the pills: the keyboard focus comes back to the same box (the list stays open), or to the next pill
  const toggle = v => { const kb = dd.contains(document.activeElement), chip = chips.contains(document.activeElement);
    setFilters(() => { st[key] = st[key].includes(v) ? st[key].filter(x => x !== v) : st[key].concat(v); });
    if (kb) ($(`input[data-v="${CSS.escape(v)}"]`, dd) || inp).focus(); else if (chip) $('button', chips)?.focus(); };
  const show = b => { if (b && !box.classList.contains('open')) box.list(); box.classList.toggle('open', b); inp.setAttribute('aria-expanded', b); };
  inp.addEventListener('focus', () => show(true));
  inp.addEventListener('click', () => show(true));
  inp.addEventListener('input', () => { show(true); fillSelects(); });
  inp.addEventListener('keydown', e => { if (e.key === 'Escape' && box.classList.contains('open')) { e.stopPropagation(); show(false); }
    // Enter ticks the first item found by the input; list closed or field empty: only opens the list
    if (e.key === 'Enter') { const f = $('input', dd);
      if (f && box.classList.contains('open') && inp.value.trim()) { toggle(f.dataset.v); inp.value = ''; fillSelects(); } else show(true); } });
  dd.addEventListener('mousedown', e => e.preventDefault());
  dd.addEventListener('click', e => { const c = e.target.closest('label'); if (!c) return; e.preventDefault(); e.stopPropagation();
    if (inp.value) inp.value = ''; toggle($('input', c).dataset.v); });
  dd.addEventListener('keydown', e => { if (e.key === 'Escape') { e.stopPropagation(); inp.focus(); show(false); } });
  chips.addEventListener('click', e => { const v = e.target.closest('button')?.dataset.v; if (v) { e.stopPropagation(); toggle(v); } });
  // click or focus elsewhere: list closed; an element removed from the document by render() is not elsewhere
  ['click', 'focusin'].forEach(t => document.addEventListener(t, e => { if (e.target.isConnected && !box.contains(e.target)) { show(false); if (inp.value) { inp.value = ''; fillSelects(); } } }));
}

// ---------- listening ----------
// service chosen: link “▶ Tidal” (to change it: “Settings” menu); otherwise a “▶ Listen” button that opens the menu
const lsInner = q => { const s = service();
  return (s ? `<a class="lsgo" data-s="${s[0]}" href="${searchUrl(s, q)}" target="_blank" rel="noopener" title="${T('listen.search_on')} ${s[1]}">${ICO_PLAY}<span>${s[1]}</span></a>`
    : `<button type="button" class="lsm" aria-haspopup="menu" aria-expanded="false" aria-controls="lsmenu" title="${T('listen.choose')}">${ICO_PLAY}<span>${T('listen.listen')}</span></button>`)
    + `<button type="button" data-copy="${esc(decodeURIComponent(q))}" title="${T('listen.copy_title')}" aria-label="${T('listen.copy')}">${ICO_COPY}</button>`; };
// q: search, already encoded for an address
const listenBtn = q => `<span class="ls" data-q="${q}">${lsInner(q)}</span>`;
// listening links of the page and setting in the “Settings” menu redrawn after a change of service
function paintListen() {
  $$('.ls[data-q]').forEach(e => { e.innerHTML = lsInner(e.dataset.q); });
  $('#listensel').value = service()?.[0] || '';
}
// menu of the services: popover (top layer, never cut by a scrolling table), placed below the button with
// CSS anchoring (.anch); closed by a click elsewhere, Esc (focus given back to the button) or the focus leaving the menu
const lsMenu = $('#lsmenu'); let lsFrom = null, lsSkip = false;
// the previous button is no longer the anchor of the menu; also called on opening: from one album to another, the browser merges closing and
// reopening into a single “toggle” event
const lsFree = () => { lsFrom?.classList.remove('anch'); lsFrom?.setAttribute('aria-expanded', 'false'); };
// click on the button of the open menu: the popover closes by itself (click outside the menu), this click does not reopen it
addEventListener('pointerdown', e => { lsSkip = lsMenu.matches(':popover-open') && e.target.closest('.lsm') === lsFrom; }, true);
document.addEventListener('click', e => { const b = e.target.closest('.ls .lsm'); if (!b) return;
  if (lsSkip) { lsSkip = false; return; }
  const q = b.closest('.ls').dataset.q, cur = service()?.[0];
  lsMenu.innerHTML = SERVICES.map(s => `<a role="menuitem" href="${searchUrl(s, q)}" target="_blank" rel="noopener" data-s="${s[0]}"${s[0] === cur ? ' class="on"' : ''}>${s[1]}</a>`).join('');
  lsFree(); lsFrom = b; b.classList.add('anch'); b.setAttribute('aria-expanded', 'true');
  lsMenu.showPopover();
  if (e.detail === 0) lsMenu.querySelector('a').focus(); });
lsMenu.addEventListener('toggle', e => { if (e.newState === 'closed') lsFree(); });
lsMenu.addEventListener('keydown', e => { if (e.key !== 'Escape') return;
  e.preventDefault(); lsMenu.hidePopover(); lsFrom?.isConnected && lsFrom.focus(); });
lsMenu.addEventListener('focusout', e => { if (!lsMenu.contains(e.relatedTarget) && lsMenu.matches(':popover-open')) lsMenu.hidePopover(); });
// a service is chosen: the search opens (link), the service is remembered and the links of the page follow
lsMenu.addEventListener('click', e => { const s = e.target.closest('a[data-s]')?.dataset.s; if (!s) return;
  store.set('mi-listen', s);
  setTimeout(() => { lsMenu.hidePopover(); paintListen(); }, 0); });
$('#listensel').addEventListener('change', e => { e.target.value ? store.set('mi-listen', e.target.value) : store.del('mi-listen'); paintListen(); });
// “Copy” button: clipboard (with execCommand as a fallback if the API is blocked, for example in an iframe)
async function copyText(t) {
  try { await navigator.clipboard.writeText(t); return true; } catch (e) {}
  const f = document.activeElement, ta = document.createElement('textarea'); ta.value = t; ta.setAttribute('readonly', ''); ta.className = 'offscreen';
  document.body.appendChild(ta); ta.select(); let ok = false; try { ok = document.execCommand('copy'); } catch (e) {} ta.remove(); f?.focus(); return ok;
}
document.addEventListener('click', async e => { const b = e.target.closest('.ls button[data-copy]'); if (!b) return;
  const ok = await copyText(b.dataset.copy); b.innerHTML = ok ? ICO_OK : ICO_FAIL; b.classList.toggle('ok', ok);
  b.title = ok ? T('listen.copied') : T('listen.copy_failed');
  clearTimeout(b._t); b._t = setTimeout(() => { b.innerHTML = ICO_COPY; b.classList.remove('ok'); b.title = T('listen.copy_title'); }, 1500); });

// ---------- pages ----------
// page not found: unknown id, or address that does not exist (404.html, written by build.py from the same template as
// the other pages); render() then sets the p404 class: full header, without the filter column
const notFound = () => `<h2>${T('page.not_found')}</h2><p class="lead">${T('page.not_found_explain')}</p><p><a class="btn solid" href="#/">${T('page.back_to_home')}</a></p>`;

const ext = (u, t) => `<a href="${u}" target="_blank" rel="noopener">${t}</a>`;

// ---------- world map (#/map) ----------
// Background: assets/world.js (scripts/worldmap.py: Natural Earth, Equal Earth projection), loaded on the first visit.
// The map is built once (per language), then put back in each rendering: the zoom and the position stay,
// except when it is reached through a “Map” link (header, footer): it starts again from the whole world (mapReset).
// A click on a country adds it to the country filter (st.country), a second click removes it; a country added through the
// “Country” field of the filter column is framed by the map (microstates included).
let mapW = null, mapLang = '', mapLoading = false, mapPrev = null, mapClicked = false, mapCnt = {}, mapApply, mapZoomTo, mapRetip, mapObs;
// font loaded afterwards (flags): the tooltip shown is measured again (a single listener, for the current map)
document.fonts.addEventListener('loadingdone', () => { if (mapW?.isConnected) mapRetip(); });
const mapV = { cx: null, cy: null, k: 1 }, MAP_ZOOM = 16;  // centre (units of the background; null: that of the world), zoom (1: the whole world) and maximum zoom (four clicks on +)
const mapReset = () => { Object.assign(mapV, { cx: null, cy: null, k: 1 }); mapPrev = [...st.country]; };  // countries already chosen: no framing either
const mapLevel = n => MAP_STEPS.filter(x => n >= x).length;
// country added to the filter or removed; without an artist (with the other filters): nothing to filter
function mapPick(c, fromMap) {
  if (!mapCnt[c] && !st.country.includes(c)) return;
  mapClicked = fromMap;
  setFilters(() => { st.country = st.country.includes(c) ? st.country.filter(x => x !== c) : st.country.concat(c); });
}
// random country: drawn among the countries that have artists with the other filters, it replaces the chosen countries
function mapRandom() {
  const cnt = mapCounts(), l = Object.keys(cnt).filter(c => !st.country.includes(c));
  if (!l.length) return;
  mapClicked = false; setFilters(() => { st.country = [l[Math.floor(Math.random() * l.length)]]; });
}
document.addEventListener('click', e => { const b = e.target.closest('[data-pick]'); if (b) { e.preventDefault(); mapPick(b.dataset.pick, false); }
  if (e.target.closest('[data-rnd-country]')) mapRandom(); });
function mountMap() {
  const box = $('#mapbox');
  if (!window.MI_WORLD) {
    if (!mapLoading) { mapLoading = true; const s = document.createElement('script'); s.src = BOOT.world;  // /assets/world.js?v=<hash> (build.py), the same for both sites
      s.onload = () => { if (route() === '#/map') render(); };
      s.onerror = () => { mapLoading = false; const b = $('#mapbox'); if (b) b.innerHTML = `<p class="empty">${T('map.unavailable')}</p>`; };
      document.head.append(s); }
    return;
  }
  if (!mapW || mapLang !== LANG) { mapObs?.disconnect(); mapW = buildMap(); mapLang = LANG; }
  box.replaceChildren(mapW);
  mapCnt = mapCounts();
  const all = [...mapW.querySelectorAll('svg [data-c]')];
  all.forEach(n => { const c = n.dataset.c, on = st.country.includes(c);
    n.setAttribute('class', `l${mapLevel(mapCnt[c] || 0)}${on ? ' on' : ''}`); n.setAttribute('aria-pressed', on);
    n.setAttribute('aria-label', `${country(c)} · ${nArt(mapCnt[c] || 0)}`); });
  // keyboard: a single stop for Tab, then the arrows, among the countries that are chosen or have artists, in the order of their names. First stop:
  // the last country reached, otherwise the first chosen one, otherwise the most represented
  mapKeys = all.filter(n => st.country.includes(n.dataset.c) || mapCnt[n.dataset.c]).sort((a, b) => country(a.dataset.c).localeCompare(country(b.dataset.c), LANG));
  const most = Object.keys(mapCnt).sort((a, b) => mapCnt[b] - mapCnt[a]), has = c => mapKeys.some(n => n.dataset.c === c);
  mapStop([mapAt, st.country[0], ...most].find(has));
  // country added through the filter column, the list of countries or the address: the map frames it (not after a click on the map)
  const added = mapPrev ? st.country.filter(c => !mapPrev.includes(c)) : st.country;
  mapApply();
  if (added.length && !mapClicked) mapZoomTo(added);
  mapClicked = false; mapPrev = [...st.country];
  mapRetip();  // hovered country that has just been chosen or removed: text of the tooltip up to date
}
let mapKeys = [], mapAt = null;  // countries that the keyboard goes through, country that Tab reaches
const mapStop = c => { mapAt = c; mapW.querySelectorAll('svg [data-c]').forEach(n => n.setAttribute('tabindex', n.dataset.c === c ? 0 : -1)); };
// country to go to for a key: arrows, Home, End, or the first letter of a name
function mapGo(from, key) {
  const i = mapKeys.indexOf(from), n = mapKeys.length, step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[key];
  if (step) return mapKeys[i < 0 ? 0 : (i + step + n) % n];
  if (key === 'Home' || key === 'End') return mapKeys.at(key === 'Home' ? 0 : -1);
  return key.length === 1 && norm(key).trim() ? [...mapKeys.slice(i + 1), ...mapKeys.slice(0, i + 1)].find(x => norm(country(x.dataset.c)).startsWith(norm(key))) : null;
}
function buildMap() {
  const W = window.MI_WORLD, el = document.createElement('div');
  const last = MAP_STEPS.length - 1;
  const range = i => i === last ? num(MAP_STEPS[i]) + '+' : MAP_STEPS[i + 1] - 1 === MAP_STEPS[i] ? num(MAP_STEPS[i]) : `${num(MAP_STEPS[i])}–${num(MAP_STEPS[i + 1] - 1)}`;
  el.className = 'mapw';
  const rnd = `<button type="button" class="btn" data-rnd-country title="${T('map.random_country_title')}"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><rect x="3.5" y="3.5" width="17" height="17" rx="4"/><circle cx="8.5" cy="8.5" r="1.3" fill="currentColor" stroke="none"/><circle cx="15.5" cy="15.5" r="1.3" fill="currentColor" stroke="none"/><circle cx="12" cy="12" r="1.3" fill="currentColor" stroke="none"/></svg>${T('map.random_country')}</button>`;
  el.innerHTML = `<div class="map-bar">${rnd}<div class="map-z"><button type="button" class="btn ic" data-z="2" aria-label="${T('map.zoom_in')}" title="${T('map.zoom_in')}">${ic('<path d="M12 6v12M6 12h12"/>')}</button><button type="button" class="btn ic" data-z=".5" aria-label="${T('map.zoom_out')}" title="${T('map.zoom_out')}">${ic('<path d="M6 12h12"/>')}</button><button type="button" class="btn ic" data-z="0" aria-label="${T('map.whole_world')}" title="${T('map.whole_world')}">${ic('<circle cx="12" cy="12" r="7.5"/><path d="M4.5 12h15M12 4.5c3.2 3.6 3.2 11.4 0 15M12 4.5c-3.2 3.6-3.2 11.4 0 15"/>')}</button></div></div>
   <div class="map-frame"><p class="vh" id="mapKeys">${T('map.keys')}</p><svg class="map" role="group" aria-label="${T('common.world_map')}" aria-describedby="mapKeys"><path class="land" d="${W.land}"/>${Object.entries(W.p).map(([c, d]) => `<path role="button" data-c="${c}" d="${d}"/>`).join('')}${Object.entries(W.dots).map(([c, [x, y]]) => `<circle role="button" data-c="${c}" cx="${x}" cy="${y}"/>`).join('')}<g class="tip"><rect/><text><tspan class="flag"></tspan><tspan></tspan></text></g></svg><p class="map-hint" aria-hidden="true">${T('map.wheel_hint')}</p>
</div>
   <div class="map-leg"><b>${MAP_TITLE()}</b>${MAP_STEPS.map((x, i) => `<span class="l${i + 1}" title="${range(i)}"><i></i><small>${num(x)}${i === last ? '+' : ''}</small></span>`).join('')}</div>`;
  const svg = el.querySelector('svg.map'), tip = svg.querySelector('.tip'), [tFlag, tName] = tip.querySelectorAll('tspan');
  const size = () => { const r = svg.getBoundingClientRect(); return [r.width || 1, r.height || 1]; };
  // background units per pixel: at zoom 1, the whole world with a margin (outside the fading edges)
  const base = () => { const [w, h] = size(); return Math.max(W.w / w, W.h / h) * 1.06; }, unit = () => base() / mapV.k;
  mapApply = () => { const [w, h] = size(), u = unit();
    if (mapV.cx === null) Object.assign(mapV, { cx: W.w / 2, cy: W.h / 2 });
    mapV.cx = Math.min(W.w, Math.max(0, mapV.cx)); mapV.cy = Math.min(W.h, Math.max(0, mapV.cy));
    svg.setAttribute('viewBox', `${mapV.cx - w * u / 2} ${mapV.cy - h * u / 2} ${w * u} ${h * u}`);
    svg.querySelectorAll('circle').forEach(d => d.setAttribute('r', 5 * u)); };  // dots of the microstates: 5 px at any zoom
  // zoom by a factor f around a point of the screen (px, py), which stays under the pointer
  const zoomAt = (px, py, f) => { const [w, h] = size(), u = unit(), wx = mapV.cx + (px - w / 2) * u, wy = mapV.cy + (py - h / 2) * u;
    mapV.k = Math.min(MAP_ZOOM, Math.max(1, mapV.k * f)); const u2 = unit();
    mapV.cx = wx - (px - w / 2) * u2; mapV.cy = wy - (py - h / 2) * u2; mapApply(); };
  // framing on countries: main territory (box computed by worldmap.py), margin around it
  mapZoomTo = codes => { const b = codes.map(c => W.box[c]).filter(Boolean); if (!b.length) return;
    const x0 = Math.min(...b.map(r => r[0])), y0 = Math.min(...b.map(r => r[1])), x1 = Math.max(...b.map(r => r[0] + r[2])), y1 = Math.max(...b.map(r => r[1] + r[3]));
    const [w, h] = size(), b0 = base();
    mapV.k = Math.min(MAP_ZOOM, Math.max(1, Math.min(w * b0 / ((x1 - x0) * 1.8 || 1), h * b0 / ((y1 - y0) * 1.8 || 1))));
    mapV.cx = (x0 + x1) / 2; mapV.cy = (y0 + y1) / 2; mapApply(); };
  el.querySelectorAll('[data-z]').forEach(b => b.onclick = () => { const f = +b.dataset.z, [w, h] = size();
    if (f) zoomAt(w / 2, h / 2, f); else { mapReset(); mapApply(); } });
  // wheel: the page scrolls; Ctrl or Cmd + wheel (and the pinch on a touchpad, which arrives that way) zooms
  const hint = el.querySelector('.map-hint'); let hintT;
  svg.addEventListener('wheel', e => {
    if (!e.ctrlKey && !e.metaKey) { hint.classList.add('show'); clearTimeout(hintT); hintT = setTimeout(() => hint.classList.remove('show'), 1200); return; }
    e.preventDefault(); hover(null); hint.classList.remove('show'); const r = svg.getBoundingClientRect();
    zoomAt(e.clientX - r.left, e.clientY - r.top, Math.exp(-e.deltaY * (e.deltaMode ? .05 : .0015))); }, { passive: false });
  // hover: country highlighted (outline, in the foreground) and tooltip near the pointer (name, number of artists, selection)
  let hov = null, lastE = null;
  mapRetip = () => { if (hov && lastE) hover(hov, lastE); };
  const hover = (n, e) => {
    if (n !== hov) {
      hov?.classList.remove('hov'); hov = n;
      // in the foreground (whole outline), except on focus: moving the element would make it lose the focus
      if (n && n.tagName === 'path' && document.activeElement !== n) svg.insertBefore(n, svg.querySelector('circle') || tip);
      // new text: Chromium gives a wrong measure of it the first time, right on the next frame
      if (n && e) requestAnimationFrame(() => { if (hov === n && lastE) hover(n, lastE); });
    }
    n?.classList.add('hov');  // kept even if the rendering has rewritten the classes (click on the hovered country)
    tip.classList.toggle('show', !!n);
    if (!n || !e) return;
    const c = n.dataset.c;
    tFlag.textContent = flag(c) ? flag(c) + '\u00a0' : '';
    tName.textContent = `${country(c)} · ${nArt(mapCnt[c] || 0)}${st.country.includes(c) ? ' · ' + T('map.in_filter') : ''}`;
    // tooltip in screen pixels (group scaled by u), above and to the right of the pointer, flipped near the edges
    const css = getComputedStyle(document.documentElement), px = parseFloat(css.getPropertyValue('--s-2')), py = parseFloat(css.getPropertyValue('--s-1'));
    const t = tip.querySelector('text');
    t.setAttribute('y', 0);  // measured from the baseline 0: bb.y is then the height above the baseline
    const bb = t.getBBox(), tw = bb.width + 2 * px, th = bb.height + 2 * py, gap = 2 * px;
    tip.querySelector('rect').setAttribute('width', tw); tip.querySelector('rect').setAttribute('height', th);
    t.setAttribute('x', px); t.setAttribute('y', py - bb.y); lastE = e;
    const r = svg.getBoundingClientRect(), [w, h] = size(), u = unit(), mx = e.clientX - r.left, my = e.clientY - r.top;
    const x = mx + gap + tw > w ? mx - gap - tw : mx + gap, y = my - gap - th < 0 ? my + gap : my - gap - th;
    tip.setAttribute('transform', `translate(${mapV.cx + (x - w / 2) * u} ${mapV.cy + (y - h / 2) * u}) scale(${u})`);
  };
  // drag: move; two fingers: zoom; click without moving: choose the country
  const pts = new Map(); let moved = 0, downOn = null, pinch = 0;
  // preventDefault: no focus on click (reserved for the keyboard), no text selection
  svg.addEventListener('pointerdown', e => { e.preventDefault(); svg.setPointerCapture(e.pointerId); pts.set(e.pointerId, [e.clientX, e.clientY]); pinch = 0;
    // left click only (a right or middle click does not choose the country)
    if (pts.size === 1) { moved = 0; downOn = e.button === 0 ? e.target.closest('[data-c]')?.dataset.c || null : null; } else downOn = null; });
  svg.addEventListener('pointermove', e => { const p = pts.get(e.pointerId);
    if (!p) { if (e.pointerType === 'mouse') { byFocus = false; hover(e.target.closest('[data-c]'), e); } return; }
    const dx = e.clientX - p[0], dy = e.clientY - p[1]; pts.set(e.pointerId, [e.clientX, e.clientY]);
    if (pts.size === 1) { moved += Math.abs(dx) + Math.abs(dy); if (moved > 4) { svg.classList.add('drag'); hover(null); }
      const u = unit(); mapV.cx -= dx * u; mapV.cy -= dy * u; mapApply(); return; }
    const [a, b] = [...pts.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]), r = svg.getBoundingClientRect();
    if (pinch) zoomAt((a[0] + b[0]) / 2 - r.left, (a[1] + b[1]) / 2 - r.top, d / pinch);
    pinch = d; moved = Infinity; });
  const up = e => { if (!pts.delete(e.pointerId)) return; pinch = 0;
    if (!pts.size) { svg.classList.remove('drag'); if (e.type === 'pointerup' && moved <= 4 && downOn) mapPick(downOn, true); } };
  svg.addEventListener('pointerup', up); svg.addEventListener('pointercancel', up);
  svg.addEventListener('pointerleave', () => hover(null));
  // keyboard: focused country highlighted (tooltip at its centre), Enter or Space to choose or remove it; outside the frame (map zoomed in), the map
  // moves to it
  const center = n => { const r = n.getBoundingClientRect(); return { clientX: r.left + r.width / 2, clientY: r.top + r.height / 2 }; };
  let byFocus = false;  // tooltip opened by the keyboard focus (and not by the mouse): closed when it leaves
  svg.addEventListener('focusin', e => { const n = e.target.closest('[data-c]'); if (!n) return;
    const r = svg.getBoundingClientRect(), { clientX: x, clientY: y } = center(n), u = unit();
    if (x < r.left || x > r.right || y < r.top || y > r.bottom) { mapV.cx += (x - r.left - r.width / 2) * u; mapV.cy += (y - r.top - r.height / 2) * u; mapApply(); }
    mapStop(n.dataset.c); byFocus = true; hover(n, center(n)); });
  svg.addEventListener('focusout', () => { if (byFocus) { byFocus = false; hover(null); } });
  svg.addEventListener('keydown', e => { const n = e.target.closest('[data-c]');
    if (n && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); const c = n.dataset.c; mapPick(c, true);
      el.querySelector(`[data-c="${c}"]`)?.focus(); return; }
    const to = n && !e.ctrlKey && !e.metaKey && !e.altKey && mapGo(n, e.key); if (to) { e.preventDefault(); e.stopPropagation(); to.focus(); } });  // the rendering has put the map back: focus given back to the country
  mapObs = new ResizeObserver(() => mapApply()); mapObs.observe(svg);
  return el;
}

// ---------- home page ----------
// home band: expanded (everything) or collapsed (figures only); choice remembered (mi-hero, missing = expanded), with the triangle of the
// band or in the settings. Mobile: scrolling down, only the figures stay below the header, as if it were collapsed
let heroOn = store.get('mi-hero') !== 'off';
function heroState() {
  const b = $('#heroTgl'); if (!b) return;
  const stuck = getComputedStyle($('.figs')).position === 'sticky' && $('#heroT').getBoundingClientRect().bottom <= $('header').getBoundingClientRect().bottom + 1;
  const open = heroOn && !stuck, box = open ? $('#heroT') : $('.figs'); b.setAttribute('aria-expanded', open);
  // at the top right of what is visible: the text, otherwise the figures (moving it loses the focus: given back)
  if (b.parentNode !== box) { const f = document.activeElement === b; box.prepend(b); if (f) b.focus({ preventScroll: true }); }
  b.title = open ? T('home.collapse') : T('home.expand'); b.setAttribute('aria-label', b.title);
}
const paintHero = () => press('#herosw', heroOn ? 'on' : 'off');
function heroShow(on) {
  heroOn = on; if (on) store.del('mi-hero'); else store.set('mi-hero', 'off');
  paintHero();
  const t = $('#heroT'); if (!t) return;
  t.getAnimations().forEach(x => x.cancel());
  const end = () => { t.classList.remove('anim'); t.hidden = !heroOn; heroState(); }, opt = slideOpt();
  if (!opt || t.hidden === !on) { end(); return; }
  t.hidden = false; t.classList.add('anim'); heroState();
  const c = getComputedStyle(t), f = [{ height: 0, paddingTop: 0, paddingBottom: 0, opacity: 0 }, { height: c.height, paddingTop: c.paddingTop, paddingBottom: c.paddingBottom, opacity: 1 }];
  t.animate(on ? f : f.reverse(), opt).finished.then(end, () => {});
}
function heroClick() {
  const open = $('#heroTgl').getAttribute('aria-expanded') === 'true';
  if (open === heroOn) heroShow(!open);  // otherwise: expanded, but the text is taller than the screen
  if (window.scrollY) window.scrollTo({ top: 0, behavior: slideOpt() ? 'smooth' : 'auto' });  // the band is at the top of the page
}

// ---------- rendering ----------
// information column (artist and subgenre pages): heights of the band and the footer measured, written
// as :root tokens in the #dyn sheet (never a style attribute); the CSS derives the height of the sticky block from them.
// Mobile: heights of the header and of the title (ranking, map), below which some bands stay stuck
const DYN = document.head.appendChild(Object.assign(document.createElement('style'), { id: 'dyn' }));
const pgSize = new ResizeObserver(() => { const ph = $('#main .ph'), ln = $('#main .ph-line'), ft = $('#main .foot'), sub = $('.art-s') && $('#main .ph > .sub-t');
  const h = e => e ? e.getBoundingClientRect().height : 0;  // exact heights (fractions of a pixel): no scrolling by one pixel
  const css = `--top-h:${h($('header'))}px;--title-h:${h($('.ph-t'))}px` + ($('#main :is(.pg,.gr-line)') && ph && ft
    ? `;--band-h:${h(ph) + h(ln)}px;--sub-h:${h(sub)}px;--foot-h:${h(ft) + parseFloat(getComputedStyle($('#main')).paddingBottom)}px` : '');
  DYN.textContent = `:root{${css}}`;
  // bottom of what stays stuck at the top (header, then band, title or figures, depending on the page and the screen): the focus stops below it (scroll-padding)
  const stuck = Math.max(...['header', '#main .ph', '#main .ph-t', '#main .ph-line', '#main .figs', '#main .gr-line'].map(s => $(s)).filter(e => e && getComputedStyle(e).position === 'sticky')
    .map(e => parseFloat(getComputedStyle(e).top) + h(e)));
  DYN.textContent = `:root{${css};--stuck-h:${stuck}px}`; });

function render() {
  // page and id of the address; a badly encoded id (lone “%”) becomes not found
  const h = route(), [, word, id] = h.match(/^#\/(\w+)\/(.+)/) || [];
  const key = id === undefined ? null : (() => { try { return decodeURIComponent(id); } catch (e) { return ''; } })();
  const { html, title, fam, stay, roll, lost = false } = pageOf(h, word, key);
  document.body.classList.toggle('p404', lost);
  // filtered search: no band, its subtitle already gives the filters; page not found: nothing to filter
  const banner = anyFilter() && h !== '#/' && !lost ? `<div class="filt">${T('filters.active')} - ${filterTxt().join(' · ')} · <a href="#" id="clearf">${T('filters.clear')}</a></div>` : '';
  setFam($('#main'), fam);
  document.title = (title ? title + ' - ' : '') + 'Musica Incognita' + (isClassical ? ' ' + T('label') : '');
  // footer: signature, then grey links to the secondary pages and the repository, separated by bars
  const footL = [['#/about', T('common.about')], isClassical ? ['#/composers', T('composers')] : ['#/ranking', T('common.album_ranking')], ['#/map', T('common.map')], ['#/api', 'API']]
    .map(([u, t]) => `<a href="${u}">${t}</a>`).concat(ext(REPO, 'GitHub'));
  // footer outside .w: main is a column in which .w stretches, the footer stays at the bottom of a short page
  $('#main').innerHTML = '<div class="w">' + banner + html + `</div>
  <button class="btn ic totop" id="toTop" type="button" title="${T('page.back_to_top')}" aria-label="${T('page.back_to_top')}">${ICO_UP}</button>
  <footer class="foot"><div>Made with <span class="heart" aria-label="love">♥</span> and Claude Code</div>
  <nav class="foot-nav" aria-label="${T('page.footer')}">${footL.join('<span aria-hidden="true">|</span>')}</nav></footer>`;
  // page header (breadcrumb, title, subtitle) in a tinted band; tables in a scrolling frame
  const w = $('#main .w'), h2 = $(':scope>h2', w);
  // band in the colours of the home page, except families, subgenres and artists: colour of their family (.fam); on these pages,
  // the filtered search, “About” and the API, it stays stuck below the header on mobile (.stay)
  if (h2) { const ph = document.createElement('div'); ph.className = `ph${fam ? ' fam' : ''}${fam || stay ? ' stay' : ''}`;
    const cr = $(':scope>.crumb', w); h2.before(ph); if (cr) ph.append(cr); ph.append(h2);
    while (ph.nextElementSibling?.matches('.by,.sub-t,.gr-line')) ph.append(ph.nextElementSibling);  // subtitle; composer of a work; main line (genealogy)
    if (fam) ph.after(Object.assign(document.createElement('div'), { className: 'ph-line' }));
    // ranking and map: on mobile, the title stays at the top, the subtitle scrolls below it, then the rule sticks under the title
    if (roll) { const t = document.createElement('div'); t.className = 'ph-t'; ph.classList.add('roll'); ph.prepend(t); t.append(...[cr, h2].filter(Boolean));
      ph.after(Object.assign(document.createElement('div'), { className: 'ph-line rainbow' })); }
    // active filters at the top of the central part, right below the band: artist page, at the head of the first section
    // (they scroll with it); subgenre, at the head of the .pg grid; genealogy, above the drawing; elsewhere, after the band
    const fb = w.querySelector(':scope>.filt'), pg = w.querySelector(':scope>.pg, :scope>.gr-pg>.gr-main'), sec = pg && pg.querySelector('.pg-main>.art-s');
    if (fb) sec ? sec.prepend(fb) : pg ? pg.prepend(fb) : (w.querySelector(':scope>.ph-line') || ph).after(fb); }
  $$('table.wt', w).forEach(t => { const d = document.createElement('div'); d.className = 'tbl'; t.before(d); d.append(t); });
  pgSize.disconnect(); DYN.textContent = '';
  pgSize.observe($('header')); const tl = $('.ph-t'); if (tl) pgSize.observe(tl);
  ['.ph', '.figs', '.foot'].forEach(x => { const e = $('#main ' + x); if (e) pgSize.observe(e); });
  const ht = $('#heroTgl'); if (ht) { ht.onclick = heroClick; heroState(); }
  afterRender(h, w, word, key);
  if (h === '#/map') mountMap();
  fillSelects(); tree(); saveUrl(); fixLinks($('#main')); fixLinks($('#tree'));
  // current page: announced to screen readers, not highlighted on the screen
  for (const [b, on] of [isClassical ? ['#people', h === '#/composers'] : ['#rank', h === '#/ranking'], ['#mapbtn', h === '#/map'], ...(isClassical ? [] : [['#graphbtn', /^#\/graph\b/.test(h)]])]) if (on) $(b).setAttribute('aria-current', 'page'); else $(b).removeAttribute('aria-current');
  // labels of the columns, shown before each cell when the tables turn into cards (mobile)
  $$('#main table.wt').forEach(t => { if (t.rows[1]?.cells[0]?.dataset.l !== undefined) return; const hd = [...t.rows[0].cells].map(c => c.textContent);
    [...t.rows].slice(1).forEach(r => [...r.cells].forEach((c, i) => c.dataset.l = hd[i] || '')); });
  const nf = nFilters();
  $('#menu .badge').textContent = nf || '';
  $('#menu').setAttribute('aria-label', T('common.filters') + (nf ? ` (${nf})` : ''));
  toTopState(); $('#toTop').onclick = () => { const behavior = matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth';
    scrollers().forEach(e => e.scrollTo({ top: 0, behavior })); focusPage(); };
  const c = $('#clearf'); if (c) c.onclick = e => { e.preventDefault(); $('#reset').click(); focusPage(); };  // the link goes with the filters
}

// ---------- navigation and drawers ----------
$('#brand').onclick = e => { e.preventDefault(); resetFilters();
  if (route() !== '#/') go('#/'); else render(); };
$('#reset').onclick = () => { resetFilters(); render(); announce(); };
// random: filters reset, then a page drawn from the whole database (artist or work)
$('#rnd').onclick = () => { resetFilters(); go(randomPage()); };
// drawers closed first: the page that they make inert could not receive the focus
// classical site: filters different from those one is leaving forget the expanded lists and bands, like a change of filter
window.addEventListener('popstate', () => { const was = JSON.stringify(st); drawer(false); settingsOpen(false); readFilters();
  if (isClassical && JSON.stringify(st) !== was) resetLimits(); render(); focusPage();
  const m = $('.pg-main'); if (m) m.scrollTop = innerTop.get(history.state?.key) || 0; });
// a click on an internal link changes page without reloading (middle click, Ctrl, Cmd: normal behaviour)
document.addEventListener('click', e => {
  if (e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
  const a = e.target.closest('a[href^="/"]'); if (!a || a.target || a.hasAttribute('download')) return;
  const p = a.getAttribute('href').split('?')[0];
  if (p.startsWith('/classical/') !== isClassical) {  // the other site: loaded normally, behind a transition screen from the tile of the home page and the “Settings” menu
    if (a.closest('.other, #othersite')) { e.preventDefault(); passTo(p); } return; }
  if (/^\/(assets|docs)\//.test(p.slice(BOOT.base.length)) || /\.[a-z0-9]+$/i.test(p)) return;
  // filtered search: the origin is the subgenre of the block; related artists: the genre announced
  if (toRoute(p) === '#/map') mapReset();
  e.preventDefault(); go(p, false, a.closest('[data-from]')?.dataset.from); });
// mobile: filter drawer. Closed, its fields are out of reach (inert); open, the rest of the page is
const mobile = matchMedia('(max-width:62.5rem)');
function drawer(open, focus) {
  const was = document.body.classList.contains('nav');
  document.body.classList.toggle('nav', open); $('#menu').setAttribute('aria-expanded', open);
  $('#side').inert = mobile.matches && !open;
  document.querySelectorAll('header, main, footer').forEach(x => x.inert = open);
  if (focus && open) $('#close').focus(); else if (focus && was && !open) $('#menu').focus();
}
mobile.addEventListener('change', () => drawer(false));
$('#menu').onclick = () => drawer(true, true);
$('#skip').onclick = e => { e.preventDefault(); window.scrollTo(0, 0); focusPage(); };
document.addEventListener('keydown', e => { if (e.key === 'Escape' && document.body.classList.contains('nav')) drawer(false, true); });
// after a navigation: focus on the title of the new page (keyboard, screen reader), without a visible frame (style.css)
// “Back to top” button at the bottom right of each page, visible after scrolling down half a screen. What scrolls: the page or,
// on the artist page of a desktop computer, its central part (capture: the scrolling of an element does not bubble up to the document)
const scrollers = () => [document.documentElement, $('.pg-main')].filter(Boolean);
const toTopState = () => { const b = $('#toTop'); if (b) b.classList.toggle('show', scrollers().some(e => e.scrollTop > window.innerHeight / 2)); };
document.addEventListener('scroll', () => { toTopState(); heroState(); }, { passive: true, capture: true });
function focusPage() { const h = heroOn || !$('#heroT') ? $('#main h2') : $('.figs'); if (h) { h.setAttribute('tabindex', '-1'); h.focus({ preventScroll: true }); } }
// desktop: collapsible filter column (burger menu), state remembered
// duration and curve of the openings animated in JS; null: the user reduces animations
function slideOpt() {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return null;
  const css = getComputedStyle(document.documentElement);
  return { duration: parseFloat(css.getPropertyValue('--dur-side')) * 1000, easing: css.getPropertyValue('--ease-side').trim() };
}
function sideState(off) { document.body.classList.toggle('side-off', off); const b = $('#burger'); b.setAttribute('aria-expanded', !off);
  b.dataset.i18nTitle = off ? 'side.show_filters' : 'side.hide_filters'; b.title = T(b.dataset.i18nTitle); }
// animated opening and closing: width of the column before and after the change, then transition from one to the other
// (the grid column follows, the content of the page slides); content of the filters fading in on opening
$('#burger').onclick = () => {
  const a = $('#side'), off = !document.body.classList.contains('side-off'), w0 = a.getBoundingClientRect().width;
  a.getAnimations().forEach(x => x.cancel());
  sideState(off); store.set('mi-side', off ? 'off' : 'on');
  const w1 = a.getBoundingClientRect().width, opt = slideOpt();
  if (w0 === w1 || !opt) return;
  a.classList.add('anim');
  a.animate([{ width: `${w0}px` }, { width: `${w1}px` }], opt).finished.then(() => a.classList.remove('anim'), () => {});
  if (!off) a.querySelectorAll('.side-main,.side-foot').forEach(x => x.animate([{ opacity: 0 }, { opacity: 1 }], opt));
};
$('#close').onclick = $('#ov').onclick = () => drawer(false, true);

// ---------- settings ----------
// change of language: its file loaded (once), then the page translated again without a reload; langAsked: the last one asked for, the only one
// applied if another file arrives after it
let langAsked = LANG;
$('#langsw').addEventListener('click', e => { const l = e.target.closest('button[data-l]')?.dataset.l;
  if (!l) return;
  langAsked = l; if (l === LANG) return;
  loadLang(l).then(() => { if (l !== langAsked) return; LANG = l; store.set('mi-lang', LANG); applyLang(); buildIdx(); render(); })
    .catch(() => { /* language file that cannot be reached (offline): the current language stays */ }); });
// “Settings” menu (cogwheel of the header): theme and language, then “About” and the version number; stays open after a choice (several settings in
// a row), closed by Esc (focus given back to the button), a click or the focus elsewhere
const setBtn = $('#settings'), setMenu = $('#setmenu');
// drawer coming from the right, like that of the filters on mobile: veil, rest of the page out of reach (inert)
function settingsOpen(on, focus) {
  if (on === setMenu.classList.contains('open')) return;
  setMenu.classList.toggle('open', on); setBtn.setAttribute('aria-expanded', on); document.body.classList.toggle('set', on);
  document.querySelectorAll('header, .layout').forEach(x => x.inert = on);
  if (on) $('#setclose').focus(); else if (focus) setBtn.focus();
}
setBtn.onclick = () => settingsOpen(true);
$('#setclose').onclick = () => settingsOpen(false, true);
$('#ov').addEventListener('click', () => settingsOpen(false, true));
document.addEventListener('keydown', e => { if (e.key === 'Escape') settingsOpen(false, true); });
mobile.addEventListener('change', () => settingsOpen(false));
setMenu.addEventListener('click', e => { if (e.target.closest('a')) settingsOpen(false); });  // “About”: the page changes
// theme: automatic (follows the system), light or dark; the choice is remembered (mi-theme, missing = automatic)
const darkMq = matchMedia('(prefers-color-scheme: dark)');
const curTheme = () => document.documentElement.dataset.theme || (darkMq.matches ? 'dark' : 'light');
function paintTheme() {
  const t = document.documentElement.dataset.theme || 'auto';
  press('#themesw', t);
  // browser bar (mobile): both <meta name="theme-color"> follow the system; theme chosen:
  // both take the colour of that theme (original colours kept in data-c)
  const dark = curTheme() === 'dark', metas = [...document.querySelectorAll('meta[name="theme-color"]')];
  metas.forEach(m => { m.dataset.c ??= m.content; });
  const col = metas.find(m => m.media.includes(dark ? 'dark' : 'light'))?.dataset.c;
  metas.forEach(m => { m.content = document.documentElement.dataset.theme && col ? col : m.dataset.c; });
}
$('#themesw').addEventListener('click', e => { const t = e.target.closest('button[data-t]')?.dataset.t; if (!t) return;
  if (t === 'auto') { delete document.documentElement.dataset.theme; store.del('mi-theme'); }
  else { document.documentElement.dataset.theme = t; store.set('mi-theme', t); }
  paintTheme(); });
darkMq.addEventListener('change', paintTheme);
$('#herosw').addEventListener('click', e => { const v = e.target.closest('button[data-v]')?.dataset.v; if (v && (v === 'on') !== heroOn) heroShow(v === 'on'); });

// ---------- search ----------
// what has a page (neither the albums nor the recordings), in groups always in the same order, from the broadest to the most precise:
// IDX (buildIdx() of each site) = [{ id, title, rows: [{ h: route, l: HTML, … }] }]; findRows(input): rows found, in
// order, with g (group) and exact (exact name); null: input too short
let IDX = [];
let sel = 0, suggTodo = [], suggN = 0, suggTimer = 0;
// all the results are shown (the list scrolls), in batches added one after another, without redrawing those already there (a click in progress
// would have no effect): the first straight away, the others as soon as the typing stops; more than 1,000 at once (two letters)
// would block the typing on a phone
const SUGG_STEP = 100, SUGG_WAIT = 200;
function suggAdd(max) {
  const box = $('#sugg'), rows = suggTodo.splice(0, max);
  IDX.forEach(g => {
    const l = rows.filter(x => x.g === g.id); if (!l.length) return;
    if (!box.querySelector('.sg-' + g.id)) box.insertAdjacentHTML('beforeend', `<div role="group" class="sg-${g.id}" aria-labelledby="sugg-t-${g.id}"><div class="gt" id="sugg-t-${g.id}">${g.title}</div></div>`);
    // tabindex -1: the list is browsed with the arrows, Tab leaves it
    box.querySelector('.sg-' + g.id).insertAdjacentHTML('beforeend', l.map(x => `<a href="${x.h}" id="sugg-${suggN++}" role="option" tabindex="-1" aria-selected="false">${x.l}</a>`).join(''));
  });
  fixLinks(box);
}
function suggLater(wait) {
  clearTimeout(suggTimer);
  if (suggTodo.length) suggTimer = setTimeout(() => { suggAdd(SUGG_STEP); suggLater(0); }, wait);
}
$('#q').addEventListener('input', e => {
  const found = findRows(e.target.value); if (!found) { closeSugg(); return; }
  suggTodo = found;
  suggN = 0;
  // Enter opens the exact name if it exists (“Can”: the artist, not a subgenre that contains “can”), otherwise the first one
  const n = suggTodo.length, exact = Math.max(0, suggTodo.findIndex(x => x.exact));
  $('#sugg').innerHTML = n ? '' : `<a class="meta">${T('common.no_results')}</a>`;
  suggAdd(Math.max(SUGG_STEP, exact + 1)); suggLater(SUGG_WAIT);
  $('#sugg').classList.add('open'); $('#q').setAttribute('aria-expanded', 'true');
  if (n) pickSugg(exact); else $('#q').removeAttribute('aria-activedescendant');
});
const suggItems = () => [...$('#sugg').querySelectorAll('a[href]')];
// current suggestion, kept visible in the list (at the very top for the first one: the title of its group can be seen)
function pickSugg(i) {
  sel = i;
  suggItems().forEach((x, j) => { x.classList.toggle('on', j === i); x.setAttribute('aria-selected', j === i); });
  const box = $('#sugg'), x = $('#sugg-' + i);
  $('#q').setAttribute('aria-activedescendant', x.id);
  box.scrollTop = i ? Math.min(x.offsetTop, Math.max(box.scrollTop, x.offsetTop + x.offsetHeight - box.clientHeight)) : 0;
}
$('#q').addEventListener('keydown', e => {
  if (e.key === 'Escape') return close();
  // list closed (fewer than 2 characters, click elsewhere): neither arrows nor Enter on stale suggestions
  let items = $('#sugg').classList.contains('open') ? suggItems() : [];
  if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && items.length) { e.preventDefault();
    const to = sel + (e.key === 'ArrowDown' ? 1 : -1);
    // beyond one end of the list: complete it first, to reach the real last result
    if (suggTodo.length && !items[to]) { suggAdd(Infinity); items = suggItems(); }
    pickSugg((to + items.length) % items.length); }
  if (e.key === 'Enter' && items[sel]) { go(items[sel].getAttribute('href')); close(); }
});
function closeSugg() { clearTimeout(suggTimer); suggTodo = []; $('#sugg').classList.remove('open'); $('#sugg').innerHTML = ''; $('#q').setAttribute('aria-expanded', 'false'); $('#q').removeAttribute('aria-activedescendant'); }
function close() { closeSugg(); $('#q').value = ''; $('#q').blur(); }
// choosing a result closes the list; a group title does not. The cursor stays in the field (Esc and the arrows act there)
$('#sugg').addEventListener('click', e => { if (e.target.closest('a[href]')) setTimeout(close, 0); });
$('#sugg').addEventListener('mousedown', e => { if (e.target.closest('a, .gt')) e.preventDefault(); });
// Tab (or any move to another element): list closed, the input stays
$('.searchwrap').addEventListener('focusout', e => { if (e.relatedTarget && !e.relatedTarget.closest('.searchwrap')) closeSugg(); });
// click elsewhere: list closed (aria-expanded, aria-activedescendant included), the input stays
document.addEventListener('click', e => { if (!e.target.closest('.searchwrap')) closeSugg(); });
// “/”: go to the search, except when typing in a field
document.addEventListener('keydown', e => { if (e.key === '/' && !e.target.closest('input, textarea, select, [contenteditable]')) { e.preventDefault(); $('#q').focus(); } });

// last line of the code of each site (common.py)
function start() {
  readFilters(); applyLang(); buildIdx(); sideState(store.get('mi-side') === 'off'); drawer(false); paintTheme(); paintHero();
  fixLinks(document);  // fixed links of the header and the column (once)
  render(); passEnd();
}
