// Pages of the classical site (/classical/: ensembles, repertoires, works, composers, performers); the rest of the application is in app.js
const DB = window.MI_DB;
const F = byId(DB.families), S = byId(DB.repertoires), W = byId(DB.works), C = byId(DB.composers), P = byId(DB.performers), MV = byId(DB.movements);
// usual limits of the eras (filter): the styles overlap, a work may fall outside by a few years
const ERA_YEARS = { medieval: '500-1400', renaissance: '1400-1600', baroque: '1600-1750', classical: '1750-1820', romantic: '1800-1910', modern: '1900-1945', contemporary: '1945-' };
const eraYears = e => ERA_YEARS[e].endsWith('-') ? T('since', { y: ERA_YEARS[e].slice(0, -1) }) : ERA_YEARS[e];
const ERAS = Object.keys(ERA_YEARS).filter(e => DB.repertoires.some(s => s.era === e));
// the original language of the data is kept (.src) to come back to it
DB.families.forEach(f => { f.src = f.name; }); DB.repertoires.forEach(s => { s.src = [s.name, s.desc]; });
DB.movements.forEach(m => { m.src = [m.name, m.desc]; });
DB.works.forEach(w => { w.src = w.title; w.vsrc = w.versions.map(v => v[1]); });
function nameData(D) {
  DB.families.forEach(f => { f.name = D.families[f.id] || f.src; });
  DB.repertoires.forEach(s => { [s.name, s.desc] = D.repertoires[s.id] || s.src; });
  DB.movements.forEach(m => { [m.name, m.desc] = D.movements[m.id] || m.src; });
  DB.works.forEach(w => { w.title = D.works[w.id] || w.src; w.versions.forEach((v, i) => { v[1] = D.versions[w.vsrc[i]] || w.vsrc[i]; }); });
}
// filters in the address: ?country=FR,DE&era=baroque,romantic&len=s,m&repertoire=…&start=1&women=1; composers and performers are found through the search
const st = { country: [], era: [], len: [], repertoire: [], start: '', women: '' };
const KNOWN = { country: x => DB.composers.some(c => c.countries.includes(x)), era: x => ERAS.includes(x), len: x => Object.hasOwn(LEN, x), repertoire: x => x in S };
// ---------- pieces of a page ----------
// search “Mozart Requiem in d minor Gardiner”: English title (that of the address, the same in every language of the site), first performer
const listen = (w, r) => listenBtn(encodeURIComponent(`${C[w.composer].short} ${w.id.slice(w.composer.length + 1).replace(/-/g, ' ').replace(/^./, c => c.toUpperCase())} ${P[r.p[0]].name}`));
const dot = (x, y, r = 1.5) => `<circle cx="${x}" cy="${y}" r="${r}" fill="currentColor" stroke="none"/>`;
// icons of the ensembles: stage plans seen from above, audience at the bottom (except keyboard and opera curtain)
const ICON = {
  // a dancer in a tutu; a guitar
  'ballet-stage': ic(dot(12, 4.600, 1.700) + '<path d="M12 8.600C8.400 8.200 6.900 5.200 9.200 2.300M12 8.600c3.600-.4 5.100-3.400 2.800-6.300M12 8.600v2.600M3.300 14c2-2.200 5.200-2.900 8.700-2.900s6.700.7 8.700 2.900c-2.400 1.300-5.400 1.800-8.700 1.800S5.700 15.300 3.300 14zM11.300 15.800l.5 6.200M13 15.800l3.800 1.900-4 1.700"/>', 1.5),
  'solo-instruments': ic('<g transform="rotate(42 12 12)"><path d="M12 9.500c-2.700 0-4 1.200-4 2.900 0 1.600.9 2 .9 3S6.600 16.900 6.600 19c0 2.400 2.400 3.900 5.400 3.900s5.400-1.500 5.400-3.900c0-2.100-2.300-2.600-2.300-3.600s.9-1.400.9-3c0-1.700-1.300-2.900-4-2.900zM12 9.500V1.200M10.200 1.200h3.600v-2.400h-3.600z"/><circle cx="12" cy="15.600" r="1.500"/><path d="M10 19.700h4"/></g>', 1.5),
  orchestra: ic('<path d="M2.5 17a9.5 9.5 0 0 1 19 0M6 17a6 6 0 0 1 12 0M9.4 17a2.6 2.6 0 0 1 5.2 0"/>' + dot(12, 20.6, 1.3), 1.6),
  concerto: ic('<path d="M2.5 14.5a9.5 9.5 0 0 1 19 0M6 14.5a6 6 0 0 1 12 0"/>' + dot(12, 18, 2.9), 1.6),
  'chamber-music': ic(dot(4.6, 15.5, 2.2) + dot(9, 8.6, 2.2) + dot(15, 8.6, 2.2) + dot(19.4, 15.5, 2.2)),
  keyboard: ic('<rect x="2.5" y="5.5" width="19" height="13" rx="1.2"/><path d="M7.25 18.5v-5M12 18.5v-5M16.75 18.5v-5"/><path d="M7.25 5.5v7.5M12 5.5v7.5M16.75 5.5v7.5" stroke-width="3" stroke-linecap="butt"/>', 1.5),
  opera: ic('<path d="M2.5 4.5h19v15h-19zM2.5 4.5c0 7 2 10 5.5 11M21.5 4.5c0 7-2 10-5.5 11M12 4.5c0 5-1.7 9-4 11v4M12 4.5c0 5 1.7 9 4 11v4"/>', 1.5),
  song: ic(dot(7, 12, 2.9) + '<path d="M12.5 8.3a5.500 5.500 0 0 1 0 7.400M15.8 5.700a9.500 9.500 0 0 1 0 12.600"/>', 1.6),
  'choral-sacred': ic([[6, 6], [10, 6], [14, 6], [18, 6], [4, 11.5], [8, 11.5], [12, 11.5], [16, 11.5], [20, 11.5], [6, 17], [10, 17], [14, 17], [18, 17]].map(p => dot(...p, 1.45)).join('')) };
// icons of the eras: an object of each time (stained glass, lute, violin, temple, moon, gramophone, wave)
const ERA_ICON = {
  medieval: ic('<path d="M5 21.500V11.500C5 7 8.500 4 12 2c3.500 2 7 5 7 9.500v10zM12 11v10.500M5 13.500c0-2.500 2-4 3.500-5 1.500 1 3.500 2.500 3.500 5 0-2.500 2-4 3.500-5 1.500 1 3.500 2.500 3.500 5"/>' + dot(12, 6.500, 1.400), 1.5),
  renaissance: ic('<path d="M12.600 8.200c3.200 3 4.700 5.700 4.700 8.200a5.300 5.300 0 0 1-10.600 0c0-2.500 1.500-5.200 4.700-8.200zM11.400 8.200V3.200M12.600 8.200V3.200M10.500 3.200h3L17.500 5M9.500 19.200h5"/><circle cx="12" cy="14.800" r="1.700"/>', 1.5),
  baroque: ic('<path d="M12 8.500c-2.600 0-4.300 1-4.300 2.800 0 1.700 1.200 1.900 1.200 3.100S6.800 16.200 6.800 18.200c0 2.300 2.200 3.600 5.200 3.600s5.200-1.300 5.200-3.600c0-2-2.100-2.600-2.100-3.800s1.200-1.400 1.200-3.100c0-1.800-1.700-2.800-4.300-2.800z"/><path d="M12 2.200V13M10 3.600h4M10.500 18.500h3M9.900 13.500v2.600M14.100 13.500v2.600"/>', 1.4),
  classical: ic('<path d="M2.500 8.500 12 3l9.500 5.500zM3.500 20.500h17M5.500 8.500v12M9.800 8.500v12M14.200 8.500v12M18.500 8.500v12"/>', 1.5),
  romantic: ic('<path d="M19.500 14.500A8.300 8.300 0 1 1 10 3.500a6.800 6.800 0 0 0 9.500 11z"/><path d="M17 3.500v4M15 5.500h4"/>', 1.6),
  modern: ic('<path d="M4 15.500h12.500v5.500H4zM10.200 15.500v-3.300M10.200 12.200C13 11.500 14.500 9.500 14.800 7M10.200 12.200c4.300.8 7.300.3 10.300-1.200M14.800 7c-.3-1.800 0-3.300 1-4.500 2.700 1.500 5 4.700 5.200 8-2-.2-4.700-1.500-6.200-3.500z"/>', 1.5),
  contemporary: ic('<path d="M2.500 10.500v3M5.700 7.500v9M8.900 3.500v17M12.100 8.500v7M15.300 5v14M18.500 9v6M21.500 11v2"/>', 1.8) };
const link = (kind, x, t) => `<a href="#/${kind}/${x.id}">${t ?? esc(x.name)}</a>`;
// female or male composer
const compIco = c => c.comp === 'f' || c.comp === 'm' ? `<span class="inline-ico comp-${c.comp}" title="${T('comp.' + c.comp)}">${ICO[c.comp]}</span>` : '';
// the last word of the name and the icon in one unbreakable block: never the icon alone on a line
const compLink = c => { const i = c.name.lastIndexOf(' ') + 1; return link('composer', c, `${esc(c.name.slice(0, i))}<span class="nb">${esc(c.name.slice(i))}&nbsp;${compIco(c)}</span>`); };
// approximate year (seeds: “c1450”): “c. 1450”
const yr = (y, ca) => ca ? T('circa', { y: String(y) }) : String(y);
const life = c => c.died ? yr(c.born, c.bca) + (c.bca || c.dca ? ' - ' : '-') + yr(c.died, c.dca) : c.comp === 'f' ? T('born_f', { y: yr(c.born, c.bca) }) : T('born', { y: yr(c.born, c.bca) });
const mins = n => n < 60 ? T('min', { n }) : `${Math.floor(n / 60)} h${n % 60 ? ' ' + String(n % 60).padStart(2, '0') : ''}`;
const startTag = w => w.start ? `<span class="tag start">${T('start')}</span>` : '';
const cat = w => w.cat ? esc(w.cat).replace(/ (?=\d)/g, ' ') : '';
// a work in a list; rec: the recording shown (the first by default); who: composer shown or not
const row = (w, { who = true, rec = w.recs[0] } = {}) => `<li><div><div class="t">${link('work', w, esc(w.title))}</div>
  <div class="d">${[who ? `<b>${esc(C[w.composer].name)}</b>&nbsp;${compIco(C[w.composer])}` : '', cat(w), yr(w.y, w.ca)].filter(Boolean).join(', ')}</div></div>
  <div class="m"><span class="st">${startTag(w)}</span><span>${esc(P[rec.p[0]].name)} (${rec.y})</span><span class="min">${mins(w.min)}</span></div>${listen(w, rec)}</li>`;
// list collapsed after “top” items, followed by “Show more”; never for a single hidden item. “opened”: expanded lists, kept on
// return to the page (Back) and forgotten when a filter changes
const TOP = { tile: 6, result: 3, block: 5, composer: 5, page: 10, people: 20 }, opened = new Set();
const moreText = (what, n) => T('more', { what: T('n.' + what, { n }) });
function fold(cls, id, what, items, top) {
  const key = route() + '|' + id, cut = items.length > top + 1, open = opened.has(key);
  return `<ul${cls ? ` class="${cls}"` : ''}>${items.map((x, i) => cut && !open && i >= top ? x.replace('<li', '<li hidden') : x).join('')}</ul>`
    + (cut ? `<button class="all" type="button" data-fold="${esc(key)}" data-what="${what}" data-top="${top}" aria-expanded="${open}">${open ? T('common.show_less') : moreText(what, items.length - top)}</button>` : '');
}
document.addEventListener('click', e => { const b = e.target.closest('[data-fold]'); if (!b) return;
  const li = [...b.previousElementSibling.children], top = +b.dataset.top, open = b.getAttribute('aria-expanded') !== 'true';
  opened[open ? 'add' : 'delete'](b.dataset.fold); li.forEach((x, i) => { x.hidden = !open && i >= top; });
  b.setAttribute('aria-expanded', open); b.textContent = open ? T('common.show_less') : moreText(b.dataset.what, li.length - top);
  if (!open) b.scrollIntoView({ block: 'nearest' }); });
// pills collapsed to n whole lines, computed again when the width or the fonts change; what empty: the rest is hidden, without a button
const pillRows = (id, what, items, { n = 3, fill = false } = {}) => `<ul class="inl${what ? ' duo' : ''}" data-rows="${n}"${fill ? ' data-fill' : ''} data-what="${what}" data-key="${esc(route() + '|' + id)}">${items.join('')}</ul>`;
const pillObs = new ResizeObserver(es => es.forEach(e => fitPills(e.target)));
function fitPills(ul) {
  if ('fill' in ul.dataset) return fillPills(ul);
  const { rows: n, what, key } = ul.dataset, li = [...ul.children], open = opened.has(key); let b = ul.nextElementSibling; if (!b?.matches('.all')) b = null;
  li.forEach(x => { x.hidden = false; });
  const tops = [...new Set(li.map(x => x.offsetTop))].sort((x, y) => x - y), from = k => tops[k] === undefined ? [] : li.filter(x => x.offsetTop >= tops[k]);
  // never “Show more” for a single item: collapse one line earlier
  let hide = from(+n); if (hide.length === 1 && what) hide = from(n - 1);
  if (!open) hide.forEach(x => { x.hidden = true; });
  if (!what) return;
  if (!hide.length) { b?.remove(); return; }
  if (!b) { b = Object.assign(document.createElement('button'), { className: 'all', type: 'button' }); ul.after(b);
    b.onclick = () => { opened[opened.has(key) ? 'delete' : 'add'](key); fitPills(ul); if (!opened.has(key)) b.scrollIntoView({ block: 'nearest' }); }; }
  b.setAttribute('aria-expanded', open); b.textContent = open ? T('common.show_less') : moreText(what, hide.length);
}
// exactly n lines filled from a longer list, without a button: in each line, the first pills of the list that still fit; the others are hidden
function fillPills(ul) {
  const left = ul.items ||= [...ul.children], gap = parseFloat(getComputedStyle(ul).columnGap), shown = [];
  left.forEach(x => { x.hidden = false; });
  const full = ul.getBoundingClientRect().width, size = new Map(left.map(x => [x, x.getBoundingClientRect().width]));
  for (let k = 0; k < +ul.dataset.rows; k++) {
    let room = full + gap - .1;  // rounding: a line full to the last tenth of a pixel would wrap
    left.forEach(x => { if (!shown.includes(x) && size.get(x) + gap <= room) { room -= size.get(x) + gap; shown.push(x); } });
  }
  left.forEach(x => { x.hidden = !shown.includes(x); });
  ul.append(...shown);
}
document.fonts.addEventListener('loadingdone', () => $$('ul.inl[data-rows]').forEach(fitPills));
const rows = (l, { id = 'l', top = TOP.page, ...o } = {}) => fold('wl', id, 'works', l.map(w => row(w, o)), top);
// number of works on a page: “12 works”, or “3/12 with the filters”
const count = (l, all, what = 'n.works') => l.length === all.length ? T(what, { n: all.length }) : T('subgenre.shown_with_filters', { shown: l.length, total: all.length });
const none = () => `<p class="empty">${T('no_match')}</p>`;
// title of a list of the page; with filters, the share that is left
const worksTitle = (l, all) => `<h3 class="sec">${T('works')}${l.length === all.length ? '' : ` <small>· ${count(l, all)}</small>`}</h3>`;
// breadcrumb, title and subtitle, which render() puts in the band of the page; by: composer of a work
const head = ({ crumb = [], title, by = '', sub = '' }) => `<div class="crumb"><a href="#/">${T('common.home')}</a>${crumb.map(c => ' › ' + c).join('')}</div><h2>${title}</h2>${by ? `<div class="by">${by}</div>` : ''}${sub ? `<div class="sub-t">${sub}</div>` : ''}`;
// content and information column on the right (below the content on mobile, where keys, the main facts, follow the title); rows: [label, value], empty values are left out;
// fill (short pages): the table goes down to the footer, its rows sharing the height (“fill”) or the last one taking what is left (“fill last”)
const withInfo = (body, rows, keys, fill = '') => `<div class="pg">${facts(keys)}<div class="pg-main">${body}</div>
  <div class="pg-info ${fill}"><div class="pg-box"><table class="infobox"><caption>${T('common.general_information')}</caption>${rows.filter(x => x[1]).map(([k, v]) => `<tr><th>${k}</th><td>${v}</td></tr>`).join('')}</table></div></div></div>`;
// countries of the works, from the most to the least represented (three at most)
function origins(l) { const n = {}; l.forEach(w => { const c = C[w.composer].countries[0]; n[c] = (n[c] || 0) + 1; });
  return Object.keys(n).sort((a, b) => n[b] - n[a]).slice(0, 3).map(c => countryF(c)).join('<br>'); }
const worksOf = s => s.works.map(id => W[id]);

// ---------- pages ----------
// grouping of the home page (by ensemble: its repertoires; by era: its movements, those of the timeline) and order of the tiles, a choice kept for each of the two
let homeBy = 'family';
const homeSort = { family: 'size', era: 'old' }, SORTS = { family: ['size', 'works'], era: ['old', 'new'] };
// ensembles, from the largest to the smallest (editorial order: from soloists, choir and orchestra at the opera to the single instrument)
const BY_SIZE = ['opera', 'choral-sacred', 'orchestra', 'ballet-stage', 'concerto', 'chamber-music', 'song', 'keyboard', 'solo-instruments'];
const nWorks = x => new Set(x.subs.flatMap(s => s.list)).size, sizeRank = x => (BY_SIZE.indexOf(x.id) + 1) || 99;
// current order, as a discreet link: a click switches to the other one (title); k: prefix of the texts (sort or people)
const ICO_SORT = ic('<path d="M8 5v14M4.500 15.500 8 19l3.500-3.500M16 19V5M12.500 8.500 16 5l3.500 3.500"/>', 2.2);
const ordBtn = (id, k, v, other, cls = '') => `<button type="button" class="ord${cls}" id="${id}" data-v="${v}" title="${T('sort_to', { v: T(`${k}.${other}`).replace(/<[^>]*>/g, '') })}">${ICO_SORT}<span>${T(`${k}.${v}`)}</span></button>`;
const otherSort = () => SORTS[homeBy].find(v => v !== homeSort[homeBy]);
const paintSort = () => { const b = $('#homesort'); if (!b) return; press('#homeby', homeBy); b.outerHTML = ordBtn('homesort', 'sort', homeSort[homeBy], otherSort()); };
function tiles() {
  const g = homeBy === 'family' ? DB.families.map(f => ({ id: f.id, name: sup(f.name), href: ` href="#/family/${f.id}"`, icon: ICON[f.id] || '', what: 'repertoires', subs: f.subs.map(x => ({ a: link('repertoire', S[x], sup(S[x].name)), list: worksOf(S[x]) })) }))
    : ERAS.map(e => ({ id: e, name: `${sup(T('era.' + e))} <small class="yrs">(${eraYears(e)})</small>`, href: ` href="#/timeline" data-go="${e}"`, icon: ERA_ICON[e], what: 'movements', subs: DB.movements.filter(m => m.era === e).map(m => ({ a: moveLink(m), list: moveWorks(m) })) }));
  if (homeBy === 'era') { if (homeSort.era === 'new') g.reverse(); } else g.sort(homeSort.family === 'works' ? (a, b) => nWorks(b) - nWorks(a) : (a, b) => sizeRank(a) - sizeRank(b));
  const t = g.map(x => `<section class="portal" data-fam="${x.id}"><h3><a${x.href}>${x.icon}<b>${x.name}</b><span>${T('n.' + x.what, { n: x.subs.length })} - ${T('n.works', { n: nWorks(x) })}</span></a></h3>
    ${fold('reps', homeBy + x.id, x.what, x.subs.map(s => `<li>${s.a}&nbsp;<small>${s.list.length}</small><p>${uniq(s.list.map(w => w.composer)).map(c => esc(C[c].short)).join(', ')}</p></li>`), TOP.tile)}</section>`);
  t.push(otherTile());  // always last
  // columns in reading order, at most one tile of difference between them, not counting that of the other site (never a lone tile); among these splits,
  // the one whose tallest column is the least tall. Height estimated in lines: title of the tile, then name and composers of each repertoire
  const lines = g.map(x => { const n = x.subs.length > TOP.tile + 1 ? TOP.tile : x.subs.length;
    return 5 + x.subs.slice(0, n).reduce((h, s) => h + 1.6 + Math.ceil(uniq(s.list.map(w => C[w.composer].short)).join(', ').length / 38), 0); }).concat(6);
  const n = tileCols(), low = Math.floor(g.length / n), sum = (i, k) => lines.slice(i, i + k).reduce((a, b) => a + b, 0);
  const splits = (i, c) => c === 1 ? [[t.length - i]] : [low, low + 1].filter(k => i + k < t.length).flatMap(k => splits(i + k, c - 1).map(r => [k, ...r]));
  const tallest = p => { let i = 0; return Math.max(...p.map(k => sum((i += k) - k, k))); };
  const best = splits(0, n).filter(p => p[n - 1] >= low && p[n - 1] <= low + 2).reduce((a, p) => tallest(p) < tallest(a) ? p : a);
  let i = 0; return best.map(k => `<div class="col">${t.slice(i, i += k).join('')}</div>`).join('');
}
const tileCols = () => { const w = $('#main').clientWidth; return w >= 920 ? 3 : w >= 640 ? 2 : 1; };
const paintTiles = () => { const b = $('.tiles'); if (b) { b.dataset.n = tileCols(); b.innerHTML = tiles(); fixLinks(b); } };
// the width changes (window, filter column): only if the number of columns is no longer the right one
new ResizeObserver(() => { const b = $('.tiles'); if (b && +b.dataset.n !== tileCols()) paintTiles(); }).observe($('#main'));
function home() {
  if (anyFilter()) return results();
  const figs = [[DB.repertoires.length, 'repertoires'], [DB.works.length, 'works'], [DB.works.reduce((n, w) => n + w.recs.length, 0), 'recordings'], [DB.composers.length, 'composers']];
  // works to start with: in each repertoire, the first one marked “+” in the seeds; every 8th repertoire, then the next ones, so that neighbours differ. Three lines of them are shown
  const all = DB.repertoires.map(s => worksOf(s).find(w => w.start)).filter(Boolean), first = [...Array(8).keys()].flatMap(k => all.filter((_, i) => i % 8 === k));
  return { html: `<section class="hero"><div class="hero-t" id="heroT"${heroOn ? '' : ' hidden'}><h2>${T('home.tagline')}</h2><div><p>${T('intro')}</p><p class="note">${T('note')}</p></div></div>
    <div class="figs" tabindex="-1">${figs.map(([n, k]) => `<div><b>${num(n)}</b>${T('fig.' + k, { n })}</div>`).join('')}<button class="btn ic sz-xs quiet" id="heroTgl" type="button" aria-controls="heroT"><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 7l8 10H4z"/></svg></button></div></section>
    <div class="tabs"><span id="homeby" role="group" aria-label="${T('sort_by')}"><button type="button" data-v="family">${T('by_family')}</button><button type="button" data-v="era">${T('by_era')}</button></span><button type="button" class="ord" id="homesort"></button></div>
    <div class="tiles" data-n="${tileCols()}">${tiles()}</div>
    <h3>${T('start_home')}</h3>${pills(first, { fill: true })}` };
}
const pills = (l, o) => pillRows('pills', 'works', l.map(w => `<li>${link('work', w, esc(w.title))}<small>${esc(C[w.composer].name)}${w.cat ? ', ' + cat(w) : ''}</small></li>`), o);
const composerPills = (id, l) => pillRows(id, 'composers', l.map(x => `<li>${link('composer', x)} ${compIco(x)}<small>${flagsOf(x)} ${life(x)}</small></li>`));
const LEN = { s: w => w.min < 30, m: w => w.min >= 30 && w.min <= 60, l: w => w.min > 60 };
// skip: filter ignored, to count what each of its choices would give
const pass = (w, skip) => (skip === 'country' || !st.country.length || C[w.composer].countries.some(c => st.country.includes(c)))
  && (skip === 'era' || !st.era.length || st.era.includes(S[w.sub].era)) && (skip === 'len' || !st.len.length || st.len.some(k => LEN[k](w)))
  && (skip === 'repertoire' || !st.repertoire.length || st.repertoire.includes(w.sub)) && (skip === 'start' || !st.start || w.start) && (skip === 'women' || !st.women || C[w.composer].comp === 'f');
// ticked repertoires: the name of the ensemble when all of its own are ticked
const repNames = () => { const f = DB.families.filter(x => x.subs.every(s => st.repertoire.includes(s))); return [...f.map(x => x.name), ...st.repertoire.filter(s => !f.some(x => x.subs.includes(s))).map(s => S[s].name)]; };
const filterNames = () => [...st.country.map(country), ...repNames(), ...st.era.map(e => T('era.' + e)), ...st.len.map(k => T('len.' + k)), ...(st.start ? [T('start')] : []), ...(st.women ? [T('f.women')] : [])].map(sup);
// filtered search: a collapsible band per ensemble, then per repertoire, from the most to the least filled; in each ensemble, only the first
// repertoire is expanded (both if there are only two). No breadcrumb: it is the home page, where “Home” would keep the filters. bands: what has been collapsed or expanded, kept until the next change of filter
const bands = new Map();
const band = (cls, id, open, title, n, html) => `<details class="${cls}" data-band="${id}" data-fam="${S[id]?.family || id}"${bands.get(id) ?? open ? ' open' : ''}><summary>${title}<span>${T('n.works', { n })}</span></summary>${html}</details>`;
$('#main').addEventListener('toggle', e => { const id = e.target.dataset.band; if (id) bands.set(id, e.target.open); }, true);
function results() {
  const l = DB.works.filter(w => pass(w)), g = {}; l.forEach(w => { (g[w.sub] ||= []).push(w); });
  const by = k => (a, b) => k(b).length - k(a).length, inSub = s => g[s.id] || [], inFam = f => f.subs.flatMap(id => g[id] || []);
  return { title: T('common.filtered_search'), html: `<h2>${T('common.filtered_search')}</h2><div class="sub-t">${filterNames().join(' · ')} - ${T('n.works', { n: l.length })}</div>${DB.families.filter(f => inFam(f).length).sort(by(inFam)).map(f => {
    const subs = f.subs.map(x => S[x]).filter(s => inSub(s).length).sort(by(inSub));
    return band('ffam', f.id, true, `<h3>${sup(f.name)}</h3>`, inFam(f).length, subs.map((s, i) => band('fres', s.id, !i || subs.length === 2, `<h4>${link('repertoire', s, sup(s.name))}</h4>`, inSub(s).length,
      rows(inSub(s), { id: s.id, top: TOP.result }))).join('')); }).join('') || none()}` };
}
function family(f) {
  const all = f.subs.flatMap(id => worksOf(S[id])), l = all.filter(w => pass(w));
  return { title: f.name, fam: f.id, html: head({ crumb: [sup(f.name)], title: sup(f.name), sub: `${T('n.repertoires', { n: f.subs.length })} · ${count(l, all)}` })
    + `<p class="lead wide">${f.subs.map(id => link('repertoire', S[id], sup(S[id].name))).join(' · ')}</p>${f.subs.map(id => { const x = l.filter(w => w.sub === id); return x.length ? `<h3 class="sec">${link('repertoire', S[id], sup(S[id].name))}</h3><p class="hat">${esc(S[id].desc)}</p>${rows(x, { id, top: TOP.block })}` : ''; }).join('') || none()}` };
}
const subPills = (id, l) => pillRows(id, 'repertoires', l.map(s => `<li>${link('repertoire', s, sup(s.name))}<small>${T('n.works', { n: s.works.length })}</small></li>`));
function repertoire(s) {
  const f = F[s.family], all = worksOf(s), l = all.filter(w => pass(w)), moves = movesOf(s), others = f.subs.filter(x => x !== s.id).map(x => S[x]), same = DB.repertoires.filter(x => x.era === s.era && x.family !== s.family);
  return { title: s.name, fam: f.id, html: head({ crumb: [link('family', f, sup(f.name)), sup(s.name)], title: sup(s.name), sub: esc(s.desc) })
    + withInfo(`${worksTitle(l, all)}${l.length ? rows(l) : none()}${others.length ? `<h3 class="sec">${T('other_reps')} ${link('family', f, sup(f.name))}</h3>${subPills('fam', others)}` : ''}${moves.length ? `<h3 class="sec">${T('movements')}</h3>${sharePills('moves', 'movements', moveLink, moves)}` : ''}${same.length ? `<h3 class="sec">${T('same_era')}</h3>${subPills('era', same)}` : ''}`,
      [[T('family'), link('family', f, sup(f.name))], [T('era'), `${sup(T('era.' + s.era))} (${eraYears(s.era)})`], [T('subgenre.origins'), origins(all)], [T('works'), all.length],
        [T('composers'), uniq(all.map(w => w.composer)).length], [T('fig.recordings', { n: 2 }).replace(/^./, c => c.toUpperCase()), all.reduce((n, w) => n + w.recs.length, 0)]],
      [link('family', f, sup(f.name)), sup(T('era.' + s.era)), T('n.works', { n: all.length })]) };
}
// neighbouring works: by the same composer, then from the same repertoire, the closest in time
function nearby(w) {
  const near = l => l.filter(x => x !== w).sort((a, b) => Math.abs(a.y - w.y) - Math.abs(b.y - w.y));
  return uniq([...near(DB.works.filter(x => x.composer === w.composer)).slice(0, 3), ...near(worksOf(S[w.sub]))]).slice(0, 6);
}
function work(w) {
  const c = C[w.composer], s = S[w.sub], f = F[s.family];
  const recs = w.recs.map(r => { const [a, ...b] = r.p.map(id => P[id]);
    const tags = [r.v && T('version', { v: r.v }), r.period && T('period_instr')].filter(Boolean).map(t => `<span class="tag">${esc(t)}</span>`).join('');
    return `<li><span class="al-t"><i>${link('performer', a)}</i> (${r.y})</span>${listen(w, r)}<div class="al-s"><div>${[...b.map(p => link('performer', p)), esc(r.l)].join(', ')}</div>${tags ? `<div>${tags}</div>` : ''}</div></li>`; }).join('');
  const info = [[T('composer'), `${flagsOf(c)} ${compLink(c)} (${life(c)})`], [T('catalogue'), cat(w)], [T('year'), yr(w.y, w.ca)], [T('duration'), w.min < 60 ? T('about_min', { n: w.min }) : mins(w.min)],
    [T('era'), sup(T('era.' + s.era))], [T('repertoire'), link('repertoire', s, sup(s.name))], [T('family'), link('family', f, sup(f.name))]];
  const vers = w.versions.map(([n, t]) => { const m = n.match(/^(.*) \((\d+)\)$/); return `<div><b>${esc(m ? m[1] : n)}</b><span>${m ? m[2] : ''}</span><em>${esc(t)}</em></div>`; }).join('');
  return { title: `${w.title}, ${c.name}`, fam: f.id, html: head({ crumb: [link('family', f, sup(f.name)), link('repertoire', s, sup(s.name))], title: esc(w.title), by: [`<b>${compLink(c)}</b>`, cat(w), yr(w.y, w.ca)].filter(Boolean).join(', ') + ' ' + startTag(w) })
    + withInfo(`<h3 class="sec">${T('recordings')}</h3><ol class="al">${recs}</ol>${vers ? `<h3 class="sec">${T('versions')}</h3><div class="vers">${vers}</div>` : ''}<h3 class="sec">${T('nearby')}</h3>${pills(nearby(w))}`, info, [link('repertoire', s, sup(s.name)), sup(T('era.' + s.era)), mins(w.min)], 'fill') };
}
// first era and number of works of each composer: counted once, on loading
DB.composers.forEach(c => { c.nWorks = 0; c.eraRank = ERAS.length; });
DB.works.forEach(w => { const c = C[w.composer]; c.nWorks++; c.eraRank = Math.min(c.eraRank, ERAS.indexOf(S[w.sub].era)); });
const eraOf = c => ERAS[c.eraRank];
// related composers: those who share one of their repertoires, the closest by year of birth first
function peers(c) {
  const subs = new Set(DB.works.filter(w => w.composer === c.id).map(w => w.sub));
  return uniq(DB.works.filter(w => subs.has(w.sub) && w.composer !== c.id).map(w => w.composer)).map(x => C[x]).sort((a, b) => Math.abs(a.born - c.born) - Math.abs(b.born - c.born)).slice(0, 12);
}
// Wikipedia article (data/wikipedia.json): in the language of the site, otherwise in English or in another one, indicated after the title
function wikiLink(c) {
  const l = [LANG, 'en', ...Object.keys(c.wiki)].find(x => c.wiki[x]); if (!l) return '';
  const other = l === LANG ? '' : ` <small>(${esc(new Intl.DisplayNames(LOCALE, { type: 'language' }).of(l))})</small>`;
  return `<a href="https://${l}.wikipedia.org/wiki/${encodeURIComponent(c.wiki[l].replace(/ /g, '_'))}" target="_blank" rel="noopener" hreflang="${l}" lang="${l}">${esc(c.wiki[l])}</a>${other}`;
}
// works to start with first, then by year: only the first five are shown (TOP.composer)
function composer(c) {
  const all = DB.works.filter(w => w.composer === c.id).sort((a, b) => !!b.start - !!a.start || a.y - b.y), l = all.filter(w => pass(w)), near = peers(c);
  return { title: c.name, html: head({ crumb: [`<a href="#/composers">${T('composers')}</a>`, esc(c.name)], title: esc(c.name) })
    + withInfo(`${worksTitle(l, all)}${l.length ? rows(l, { who: false, top: TOP.composer }) : none()}${near.length ? `<h3 class="sec">${T('near_composers')}</h3>${composerPills('near', near)}` : ''}`,
      [[T('artist.wikipedia'), wikiLink(c)], [T('common.origin'), originF(c)], [T('common.composition'), compIco(c) ? `${compIco(c)} ${T('comp.' + c.comp)}` : ''], [T(c.died ? 'life' : 'birth'), c.died ? life(c) : yr(c.born, c.bca)], [T('era'), sup(T('era.' + eraOf(c)))], [T('movement'), moveOf(c)], [T('works'), all.length],
        [T('repertoires'), uniq(all.map(w => w.sub)).map(x => link('repertoire', S[x], sup(S[x].name))).join(' · ')]],
      [originF(c), compIco(c) ? `${compIco(c)} ${T('comp.' + c.comp)}` : '', life(c), sup(T('era.' + eraOf(c)))], 'fill last') };
}
function performer(p) {
  const all = DB.works.flatMap(w => w.recs.filter(r => r.p.includes(p.id)).map(r => [w, r])), l = all.filter(([w]) => pass(w));
  return { title: p.name, html: head({ title: esc(p.name), sub: count(l, all, 'n.recordings') }) + `${l.length ? fold('wl one', 'l', 'recordings', l.map(([w, r]) => `<li><div><div class="t">${link('work', w, esc(w.title))}</div>
    <div class="d"><b>${esc(C[w.composer].name)}</b>&nbsp;${compIco(C[w.composer])}${r.p.filter(x => x !== p.id).map(x => ', ' + esc(P[x].name)).join('')}</div></div><div class="m"><span>${esc(r.l)}, ${r.y}</span></div></li>`), TOP.page) : none()}` };
}
let peopleSort = 'old';  // page of the composers: oldest or most recent births first (eras and names)
document.addEventListener('click', e => { if (!e.target.closest('#peoplesort')) return;
  peopleSort = peopleSort === 'old' ? 'new' : 'old'; render(); $('#peoplesort').focus({ preventScroll: true }); });
function composers() {
  const ok = new Set(DB.works.filter(w => pass(w)).map(w => w.composer));
  const turn = l => peopleSort === 'new' ? [...l].reverse() : l, all = DB.composers, shown = turn(all.filter(c => ok.has(c.id)));
  return { title: T('composers'), html: head({ crumb: [T('composers')], title: T('composers'), sub: count(shown, all, 'n.composers') }) + `${ordBtn('peoplesort', 'people', peopleSort, peopleSort === 'old' ? 'new' : 'old', ' solo')}${turn(ERAS).map(e => { const l = shown.filter(c => eraOf(c) === e);
    return l.length ? `<h3>${sup(T('era.' + e))}</h3>${fold('cl', e, 'composers', l.map(c => `<li><div>${flagsOf(c)} ${compLink(c)}</div><span>${life(c)} · ${T('n.works', { n: c.nWorks })}</span></li>`), TOP.people)}` : ''; }).join('') || none()}` };
}
const table = (heads, l) => `<table class="wt"><tr>${heads.map(h => `<th>${h}</th>`).join('')}</tr>${l.map(r => `<tr>${r.map((c, i) => `<td${i ? '' : ' class="t"'}>${c}</td>`).join('')}</tr>`).join('')}</table>`;
function about() {
  const src = [[ext('https://www.wikipedia.org/', 'Wikipedia'), T('about.use_wikipedia'), 'CC BY-SA 4.0'], [ext('https://www.wikidata.org/', 'Wikidata'), T('about.use_wikidata'), 'CC0'], [ext('https://musicbrainz.org/', 'MusicBrainz'), T('about.use_musicbrainz'), 'CC0'],
    [ext('https://www.naturalearthdata.com/', 'Natural Earth'), T('about.use_map'), T('about.public_domain')], [SERVICES.map(s => s[1]).join(', '), T('about.use_streaming'), '-']];
  const lic = [[ext(REPO + '/blob/main/LICENSE', T('about.site_code')), 'MIT'], [ext(REPO + '/blob/main/LICENSE-DATA.md', T('about.editorial')), 'CC BY 4.0'],
    [ext('https://github.com/twitter/twemoji', T('about.flags')), 'CC BY 4.0'], [T('about.fonts'), 'SIL OFL 1.1']];
  return { title: T('common.about'), html: head({ crumb: [T('common.about')], title: T('common.about') }) + `<p class="lead wide">${T('about.1')}</p><p>${T('about.2')}</p><p>${T('about.3')}</p>
    <h3>${T('about.sources')}</h3>${table([T('about.source'), T('about.used_for'), T('about.licence')], src)}<h3>${T('about.licences')}</h3>${table([T('common.content'), T('about.licence')], lic)}` };
}
// presentation of the static API (scripts/api.py), served at /api/ next to its files
function api() {
  const base = `https://musica-incognita.github.io${BOOT.base}/api/`, w = DB.works.find(x => x.composer === 'wolfgang-amadeus-mozart' && x.cat.includes('626')), code = t => `<code>${esc(t)}</code>`;
  const ends = [['index.json', 'index.json', 'index'], ['families/<id>.json', `families/${S[w.sub].family}.json`, 'family'], ['repertoires/<id>.json', `repertoires/${w.sub}.json`, 'repertoire'],
    ['works/<id>.json', `works/${w.id}.json`, 'work'], ['composers/<id>.json', `composers/${w.composer}.json`, 'composer'], ['performers/<id>.json', `performers/${w.recs[0].p[0]}.json`, 'performer']];
  return { title: 'API', html: head({ crumb: ['API'], title: 'API', sub: T('api.subtitle') }) + `<p class="lead">${T('api.intro', { base: code(base), works: DB.works.length, composers: DB.composers.length })}</p>
    <h3>${T('api.endpoints')}</h3>${table([T('api.endpoint'), T('common.content')], ends.map(([p, u, k]) => [`<a href="${BOOT.base}/api/${u}">${code('/api/' + p)}</a>`, T('api.' + k)]))}
    <h3>${T('api.main_fields')}</h3>${table([T('api.field'), T('common.description')], ['name', 'url', 'api', 'approximate', 'recordings', 'versions'].map(k => [code(k), T('api.f_' + k)]))}
    <h3>${T('api.examples')}</h3><pre class="code" tabindex="0"><code>curl ${esc(base)}works/${w.id}.json</code></pre>
    <pre class="code" tabindex="0"><code>${esc(`const r = await fetch('${base}works/${w.id}.json');\nconst work = await r.json();\nconsole.log(work.recordings.map(x => x.performers[0].name));`)}</code></pre>
    <h3>${T('api.rules')}</h3><ul class="txt">${['get', 'cors', 'updates', 'license'].map(k => `<li>${T('api.rule_' + k)}</li>`).join('')}<li>${T('api.full_documentation', { link: ext(REPO + '/blob/main/' + T('api.documentation_file'), T('api.documentation_file')) })}</li></ul>` };
}

// ---------- world map ----------
const MAP_STEPS = [1, 2, 3, 5, 10, 20];
const nArt = n => T('n.composers', { n }), MAP_TITLE = () => T('composers');
const inCountry = skip => { const ok = new Set(DB.works.filter(w => pass(w, skip)).map(w => w.composer)); return DB.composers.filter(c => ok.has(c.id)); };
const mapCounts = () => { const n = {}; inCountry('country').forEach(c => c.countries.forEach(x => { n[x] = (n[x] || 0) + 1; })); return n; };
function mapPage() {
  const cnt = mapCounts(), top = Object.keys(cnt).sort((a, b) => cnt[b] - cnt[a]), l = inCountry();
  return { title: T('common.world_map'), roll: true, html: head({ crumb: [T('common.map')], title: T('common.world_map'), sub: mapHelp() }) + `<div id="mapbox"><p class="empty">${T('map.loading')}</p></div>
    ${st.country.length ? st.country.map(c => { const x = l.filter(y => y.countries.includes(c));
      return `<h3>${countryF(c)} <small>· ${nArt(x.length)}</small></h3>${x.length ? composerPills('map' + c, x) : `<p class="empty">${T('map.none')}</p>`}`; }).join('')
    : `<h3>${T('map.top_countries')}</h3>${pillRows('top', '', top.map(c => `<li><a href="#" data-pick="${c}">${countryF(c)}</a> <small>${cnt[c]}</small></li>`), 2)}`}` };
}

// ---------- rendering ----------
const matchTxt = () => T('n.works', { n: DB.works.filter(w => pass(w)).length });  // results of the filters (announce)
function pageOf(h, word, key) {
  const kinds = { family: [F, family], repertoire: [S, repertoire], work: [W, work], composer: [C, composer], performer: [P, performer], movement: [MV, movement] }, page = Object.hasOwn(kinds, word) && kinds[word];
  const r = { '#/': home, '#/composers': composers, '#/timeline': timeline, '#/about': about, '#/api': api, '#/map': mapPage }[h]?.() || (page && Object.hasOwn(page[0], key) ? page[1](page[0][key]) : { lost: true, title: T('page.not_found'), html: notFound() });
  return { ...r, stay: !r.roll };
}
function afterRender(h, w) { pillObs.disconnect(); $$('ul.inl[data-rows]', w).forEach(u => pillObs.observe(u)); paintSort(); mountTimeline(); }
// grouping and order of the tiles of the home page
$('#main').addEventListener('click', e => { const tab = e.target.closest('#homeby button'), sort = e.target.closest('#homesort'); if (!tab && !sort) return;
  if (sort) homeSort[homeBy] = otherSort(); else homeBy = tab.dataset.v;
  paintTiles(); paintSort(); if (sort) $('#homesort').focus({ preventScroll: true }); });
const randomPage = () => { const l = DB.works.filter(w => route() !== '#/work/' + w.id); return '#/work/' + l[Math.floor(Math.random() * l.length)].id; };

// ---------- filters ----------
const filterTxt = () => filterNames();
const resetLimits = () => { opened.clear(); bands.clear(); };
// number of works of a repertoire, of an ensemble, with the other filters (tree of the column)
const subCounts = () => { const n = {}; DB.works.filter(w => pass(w, 'repertoire')).forEach(w => { n[w.sub] = (n[w.sub] || 0) + 1; });
  return { sub: id => n[id] || 0, fam: f => f.subs.reduce((k, x) => k + (n[x] || 0), 0) }; };
function fillSelects() {
  const cnt = (key, of) => { const n = {}; DB.works.filter(w => pass(w, key)).forEach(w => [of(w)].flat().forEach(k => { n[k] = (n[k] || 0) + 1; })); return n; };
  multi('#msCountry', 'country', uniq(DB.composers.flatMap(c => c.countries)).sort((a, b) => country(a).localeCompare(country(b), LANG)), cnt('country', w => C[w.composer].countries), { label: country, pre: flagOf });
  multi('#msEra', 'era', ERAS, cnt('era', w => S[w.sub].era), { label: e => `${T('era.' + e)} ${eraYears(e)}`, html: e => `<span>${sup(T('era.' + e))} <small>(${eraYears(e)})</small></span>`, chip: e => sup(T('era.' + e)) });
  $$('#fLen input').forEach(i => { i.checked = st.len.includes(i.value); }); $('#fStart').checked = !!st.start; $('#fWomen').checked = !!st.women;
  $('#foldLen .fold-n').textContent = st.len.length || ''; $('#foldRepertoire .fold-n').textContent = st.repertoire.length || '';
  const check = (c, skip, ok) => { const k = DB.works.filter(w => pass(w, skip) && ok(w)).length, e = $(`#side [data-c=${c}]`); e.textContent = k; e.parentNode.classList.toggle('dim', !k); };
  for (const k in LEN) check(k, 'len', LEN[k]); check('start', 'start', w => w.start); check('women', 'women', w => C[w.composer].comp === 'f');
}
$$('#fLen input, #fStart, #fWomen').forEach(i => i.addEventListener('change', () =>
  setFilters(() => { st.len = $$('#fLen input:checked').map(i => i.value); st.start = $('#fStart').checked ? '1' : ''; st.women = $('#fWomen').checked ? '1' : ''; })));

// ---------- search ----------
// each word typed must start a word of the name (“d 960” is not “Dmitri… 1960”); punctuation and accents ignored (“k 626”, “K. 626”, “k626”)
const words = s => norm(s).replace(/[^a-z0-9]+/g, ' ').trim();
function buildIdx() {
  // k: words searched; s: the rest of the name without spaces from each word on (“saintsaens”, “k626”, “d960”); n: name alone
  const row = (kind, x, name, meta, more = '', bold = false) => { const k = words(`${name} ${more}`), p = k.split(' '), l = sup(name);
    return { h: `#/${kind}/${x.id}`, k, s: p.map((_, i) => p.slice(i).join('')), n: words(name), l: `${bold ? `<b>${l}</b>` : l}${meta ? ` <span class="meta">· ${meta}</span>` : ''}` }; };
  IDX = [{ id: 'family', title: T('families'), rows: DB.families.map(f => row('family', f, f.name, '', '', true)) },
    { id: 'repertoire', title: T('repertoires'), rows: DB.repertoires.map(s => row('repertoire', s, s.name, sup(F[s.family].name), '', true)) },
    { id: 'composer', title: T('composers'), rows: DB.composers.map(c => row('composer', c, c.name, life(c), c.alias)) },
    { id: 'work', title: T('works'), rows: DB.works.map(w => row('work', w, w.title, esc(C[w.composer].name) + (w.cat ? ', ' + cat(w) : ''), `${w.cat} ${C[w.composer].name} ${C[w.composer].alias} ${w.src} ${w.y}`)) },
    { id: 'performer', title: T('performers'), rows: DB.performers.map(p => row('performer', p, p.name, '')) }];
}
function findRows(text) {
  const v = words(text), t = v.split(' '), tight = v.replace(/ /g, ''); if (v.length < 2) return null;
  const hit = x => t.every(m => (' ' + x.k).includes(' ' + m)) || x.s.some(y => y.startsWith(tight));
  // within a group: the names that start with the input first, then the shortest (works: order of the database)
  return IDX.flatMap(g => g.rows.filter(hit).sort((a, b) => !a.n.startsWith(v) - !b.n.startsWith(v) || (g.id === 'work' ? 0 : a.n.length - b.n.length)).map(x => ({ ...x, g: g.id, exact: x.n === v })));
}
