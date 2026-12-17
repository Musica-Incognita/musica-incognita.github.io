// Musica Incognita · Classique : application d'une page. Les routes s'écrivent « #/work/<id> » dans le code ; l'adresse
// visible est un vrai chemin sous BOOT.base (/classical/work/<id>/), avec une page HTML par adresse (scripts/build.py).
const REPO = 'https://github.com/Musica-Incognita/musica-incognita.github.io';
const BOOT = window.MI_BOOT, DB = window.MI_DB;
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
// tables par identifiant, sans prototype : une adresse forgée (« constructor ») ne tombe pas sur une propriété d'Object
const byId = l => Object.assign(Object.create(null), Object.fromEntries(l.map(x => [x.id, x])));
const F = byId(DB.families), S = byId(DB.repertoires), W = byId(DB.works), C = byId(DB.composers), P = byId(DB.performers);
// bornes usuelles des époques (filtre) : les styles se chevauchent, une œuvre peut en sortir de quelques années
const ERA_YEARS = { medieval: '500-1400', renaissance: '1400-1600', baroque: '1600-1750', classical: '1750-1820', romantic: '1800-1910', modern: '1900-1945', contemporary: '1945-' };
const eraYears = e => ERA_YEARS[e].endsWith('-') ? T('since', { y: ERA_YEARS[e].slice(0, -1) }) : ERA_YEARS[e];
const ERAS = Object.keys(ERA_YEARS).filter(e => DB.repertoires.some(s => s.era === e));
const store = { get: k => { try { return localStorage.getItem(k); } catch (e) { return null; } },
  set: (k, v) => { try { localStorage.setItem(k, v); } catch (e) { /* stockage indisponible */ } },
  del: k => { try { localStorage.removeItem(k); } catch (e) { /* idem */ } } };

// ---------- langues ---------- (réglage partagé avec le site principal : mi-lang)
let LANG = BOOT.lang, PACK, LOCALE, PLURAL, REGIONS;
DB.families.forEach(f => { f.src = f.name; }); DB.repertoires.forEach(s => { s.src = [s.name, s.desc]; });
DB.works.forEach(w => { w.src = w.title; w.vsrc = w.versions.map(v => v[1]); });
function T(k, v) {
  let t = PACK.ui[k]; if (t == null) return k;
  if (typeof t === 'object') t = t[PLURAL.select(v.n)] ?? t.other;
  return v ? t.replace(/\{(\w+)\}/g, (m, x) => x in v ? (typeof v[x] === 'number' ? v[x].toLocaleString(LOCALE) : v[x]) : m) : t;
}
const country = c => REGIONS.of(c);
const flagChar = c => String.fromCodePoint(...[...c].map(x => 0x1F1A5 + x.charCodeAt(0)));
const flag = c => `<span class="flag" aria-hidden="true">${flagChar(c)}</span>`;
const sup = s => esc(s).replace(/\b([XVI]+)e siècle/g, '$1<sup>e</sup> siècle');
function applyLang() {
  PACK = window.MI_I18N[LANG]; LOCALE = T('locale'); PLURAL = new Intl.PluralRules(LOCALE); REGIONS = new Intl.DisplayNames([LOCALE], { type: 'region' });
  const D = PACK.data;
  DB.families.forEach(f => { f.name = D.families[f.id] || f.src; });
  DB.repertoires.forEach(s => { [s.name, s.desc] = D.repertoires[s.id] || s.src; });
  DB.works.forEach(w => { w.title = D.works[w.id] || w.src; w.versions.forEach((v, i) => { v[1] = D.versions[w.vsrc[i]] || w.vsrc[i]; }); });
  document.documentElement.lang = LANG;
  $$('[data-i18n]').forEach(e => { e.textContent = T(e.dataset.i18n); });
  [['title', 'i18nTitle'], ['aria-label', 'i18nAriaLabel'], ['placeholder', 'i18nPlaceholder']].forEach(([a, d]) => $$(`[data-i18n-${a}]`).forEach(e => e.setAttribute(a, T(e.dataset[d]))));
  $('#listensel').innerHTML = `<option value="">${T('listen.ask')}</option>` + SERVICES.map(([id, n]) => `<option value="${id}">${n}</option>`).join('');
  $('#listensel').value = service()?.[0] || '';
  $('#setver').textContent = T('header.version', { v: BOOT.version });
  press('#langsw', LANG); paintFilters(); buildIdx();
}
// choix en cours d'un groupe de boutons : valeur en data-v, data-t (thème) ou data-l (langue)
const press = (box, v) => $$(box + ' button').forEach(b => { const on = (b.dataset.v ?? b.dataset.t ?? b.dataset.l) === v; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); });
const loadLang = l => window.MI_I18N[l] ? Promise.resolve() : new Promise((ok, ko) => {
  const e = document.createElement('script'); e.src = BOOT.langs[l].src; e.onload = ok; e.onerror = ko; document.head.append(e); });

// ---------- adresses ----------
const toPath = r => BOOT.base + (r.replace(/^#/, '').replace(/\/?$/, '/'));
const route = () => '/' + location.pathname.slice(BOOT.base.length).replace(/index\.html$/, '').replace(/^\/+|\/+$/g, '');
const fixLinks = root => $$('a[href^="#/"]', root).forEach(a => a.setAttribute('href', toPath(a.getAttribute('href'))));
// filtres dans l'adresse : ?country=FR,DE&era=baroque,romantic&len=s,m&repertoire=…&start=1&women=1 ; compositeurs et interprètes se trouvent par la recherche
const st = { country: [], era: [], len: [], repertoire: [], start: '', women: '' };
const anyFilter = () => Object.values(st).some(v => v.length);
function readFilters() {
  const u = new URLSearchParams(location.search), get = k => u.get(k) || '';
  st.country = uniq(get('country').split(',')).filter(x => DB.composers.some(c => c.country === x)); st.era = uniq(get('era').split(',')).filter(x => ERAS.includes(x));
  st.repertoire = uniq(get('repertoire').split(',')).filter(x => x in S);
  st.len = get('len').split(',').filter(x => 'sml'.includes(x) && x); st.start = get('start') ? '1' : ''; st.women = get('women') ? '1' : '';
}
function query(filters) {
  const u = new URLSearchParams(), l = new URLSearchParams(location.search).has('lang');
  if (l) u.set('lang', LANG);
  if (filters) for (const k in st) { const v = String(st[k]); if (v) u.set(k, v); }
  const q = u.toString().replace(/%2C/g, ','); return q ? '?' + q : '';
}
// les filtres suivent d'une page à l'autre, comme sur le site principal : chaque page réduit sa propre liste, l'accueil devient la recherche filtrée
function go(r) {
  const u = toPath(r) + query(true);
  if (u !== location.pathname + location.search) history.pushState(null, '', u);
  readFilters(); paintFilters(); side(false); render(); scrollTo(0, 0);
  focusPage();
}
// après une navigation : focus sur le titre de la page (clavier, lecteur d'écran), sans cadre
function focusPage() { const t = $('#heroT')?.hidden ? $('.figs') : $('#main h2'); t.tabIndex = -1; t.focus({ preventScroll: true }); }
document.addEventListener('click', e => {
  const a = e.target.closest('a[href]'); if (!a || a.target || e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
  const u = new URL(a.href); if (u.origin !== location.origin || !u.pathname.startsWith(BOOT.base + '/') || u.pathname.startsWith(BOOT.base + '/assets/') || u.pathname.endsWith('.json')) return;
  if (u.pathname === BOOT.base + '/map/') mapReset();
  e.preventDefault(); settings(false); go('#' + u.pathname.slice(BOOT.base.length)); });
addEventListener('popstate', () => { settings(false); readFilters(); paintFilters(); side(false); render(); focusPage(); });

// ---------- écoute ---------- (simples liens de recherche ; service partagé avec le site principal : mi-listen)
const SERVICES = [['tidal', 'Tidal', 'https://listen.tidal.com/search?q='], ['spotify', 'Spotify', 'https://open.spotify.com/search/'],
  ['youtube', 'YouTube Music', 'https://music.youtube.com/search?q='], ['apple', 'Apple Music', 'https://music.apple.com/search?term='],
  ['amazon', 'Amazon Music', 'https://music.amazon.com/search/'], ['deezer', 'Deezer', 'https://www.deezer.com/search/']];
const service = () => SERVICES.find(s => s[0] === store.get('mi-listen'));
const svg = (d, w = 2) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
const PLAY = svg('<path d="M7 4.5v15l12-7.5z"/>', 2.4), UP = svg('<path d="M12 19V5M5.5 11.5 12 5l6.5 6.5"/>');
const COPY = svg('<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1"/>'), OK = svg('<path d="M5 12.5 10 17.5 19 7"/>'), FAIL = svg('<path d="M6 6l12 12M18 6 6 18"/>');
// recherche « Mozart Requiem in d minor Gardiner » : titre anglais (celui de l'adresse, le même dans toutes les langues du site), premier interprète
function listen(w, r) {
  const t = w.id.slice(w.composer.length + 1).replace(/-/g, ' ').replace(/^./, c => c.toUpperCase()), q = encodeURIComponent(`${C[w.composer].short} ${t} ${P[r.p[0]].name}`), s = service();
  return `<span class="ls" data-q="${q}" data-w="${w.id}" data-r="${w.recs.indexOf(r)}">` + (s ? `<a class="lsgo" data-s="${s[0]}" target="_blank" rel="noopener" href="${s[2]}${q}" title="${esc(T('listen_on', { s: s[1] }))}">${PLAY}<span>${s[1]}</span></a>`
    : `<button class="lsm" type="button" aria-haspopup="menu" aria-expanded="false" aria-controls="lsmenu" title="${T('listen.choose')}">${PLAY}<span>${T('listen.listen')}</span></button>`)
    + `<button type="button" data-copy="${esc(decodeURIComponent(q))}" title="${T('copy')}" aria-label="${T('copy')}">${COPY}</button></span>`;
}
document.addEventListener('click', async e => { const b = e.target.closest('[data-copy]'); if (!b) return;
  let ok = true;
  try { await navigator.clipboard.writeText(b.dataset.copy); } catch (x) {  // presse-papiers bloqué : ancienne commande du navigateur
    const t = Object.assign(document.createElement('textarea'), { value: b.dataset.copy, readOnly: true, className: 'offscreen' });
    document.body.append(t); t.select(); try { ok = document.execCommand('copy'); } catch (y) { ok = false; } t.remove(); b.focus(); }
  b.innerHTML = ok ? OK : FAIL; b.classList.toggle('ok', ok); b.title = T(ok ? 'listen.copied' : 'listen.copy_failed');
  clearTimeout(b.t); b.t = setTimeout(() => { b.innerHTML = COPY; b.classList.remove('ok'); b.title = T('copy'); }, 1500); });
// liens d'écoute de la page et réglage redessinés après un changement de service, sans refaire la page
const paintListen = () => { $$('.ls[data-q]').forEach(e => { const w = W[e.dataset.w]; e.outerHTML = listen(w, w.recs[e.dataset.r]); }); $('#listensel').value = service()?.[0] || ''; };
const lsMenu = $('#lsmenu'); let lsFrom = null, lsSkip = false;
// clic sur le bouton du menu ouvert : le menu se ferme de lui-même, ce clic ne le rouvre pas
addEventListener('pointerdown', e => { lsSkip = lsMenu.matches(':popover-open') && e.target.closest('.lsm') === lsFrom; }, true);
lsMenu.addEventListener('toggle', e => { if (e.newState !== 'closed' || !lsFrom) return;
  lsFrom.classList.remove('anch'); lsFrom.setAttribute('aria-expanded', 'false'); });
lsMenu.addEventListener('keydown', e => { if (e.key !== 'Escape') return; e.preventDefault(); e.stopPropagation(); lsMenu.hidePopover(); if (lsFrom?.isConnected) lsFrom.focus(); });
lsMenu.addEventListener('focusout', e => { if (e.relatedTarget && !lsMenu.contains(e.relatedTarget) && lsMenu.matches(':popover-open')) lsMenu.hidePopover(); });
document.addEventListener('click', e => { const b = e.target.closest('.lsm'); if (!b) return;
  if (lsSkip) { lsSkip = false; return; }
  lsFrom = b; b.classList.add('anch'); b.setAttribute('aria-expanded', 'true');  // .anch : ancrage du menu (style.css)
  lsMenu.innerHTML = SERVICES.map(([id, n, u]) => `<a role="menuitem" target="_blank" rel="noopener" data-s="${id}" href="${u}${b.closest('.ls').dataset.q}">${n}</a>`).join('');
  lsMenu.showPopover();
  if (!e.detail) $('a', lsMenu).focus(); });
// service choisi : mémorisé, les boutons de la page deviennent des liens directs
lsMenu.addEventListener('click', e => { const s = e.target.closest('a')?.dataset.s; if (!s) return;
  store.set('mi-listen', s); setTimeout(() => { lsMenu.hidePopover(); paintListen(); }, 0); });

// ---------- morceaux de page ----------
const dot = (x, y, r = 1.5) => `<circle cx="${x}" cy="${y}" r="${r}" fill="currentColor" stroke="none"/>`;
// icônes des formations : plans de scène vus d'en haut, public en bas (sauf clavier et rideau d'opéra)
const ICON = {
  // une danseuse en tutu ; une guitare
  'ballet-stage': svg(dot(12, 4.600, 1.700) + '<path d="M12 8.600C8.400 8.200 6.900 5.200 9.200 2.300M12 8.600c3.600-.4 5.100-3.400 2.800-6.300M12 8.600v2.600M3.300 14c2-2.200 5.200-2.900 8.700-2.900s6.700.7 8.700 2.900c-2.400 1.300-5.400 1.800-8.700 1.800S5.700 15.300 3.300 14zM11.300 15.800l.5 6.200M13 15.800l3.800 1.900-4 1.700"/>', 1.5),
  'solo-instruments': svg('<g transform="rotate(42 12 12)"><path d="M12 9.500c-2.700 0-4 1.200-4 2.900 0 1.600.9 2 .9 3S6.600 16.900 6.600 19c0 2.400 2.400 3.900 5.400 3.900s5.400-1.500 5.400-3.900c0-2.100-2.300-2.600-2.300-3.600s.9-1.400.9-3c0-1.700-1.300-2.900-4-2.900zM12 9.500V1.200M10.200 1.200h3.600v-2.400h-3.600z"/><circle cx="12" cy="15.600" r="1.500"/><path d="M10 19.700h4"/></g>', 1.5),
  orchestra: svg('<path d="M2.5 17a9.5 9.5 0 0 1 19 0M6 17a6 6 0 0 1 12 0M9.4 17a2.6 2.6 0 0 1 5.2 0"/>' + dot(12, 20.6, 1.3), 1.6),
  concerto: svg('<path d="M2.5 14.5a9.5 9.5 0 0 1 19 0M6 14.5a6 6 0 0 1 12 0"/>' + dot(12, 18, 2.9), 1.6),
  'chamber-music': svg(dot(4.6, 15.5, 2.2) + dot(9, 8.6, 2.2) + dot(15, 8.6, 2.2) + dot(19.4, 15.5, 2.2)),
  keyboard: svg('<rect x="2.5" y="5.5" width="19" height="13" rx="1.2"/><path d="M7.25 18.5v-5M12 18.5v-5M16.75 18.5v-5"/><path d="M7.25 5.5v7.5M12 5.5v7.5M16.75 5.5v7.5" stroke-width="3" stroke-linecap="butt"/>', 1.5),
  opera: svg('<path d="M2.5 4.5h19v15h-19zM2.5 4.5c0 7 2 10 5.5 11M21.5 4.5c0 7-2 10-5.5 11M12 4.5c0 5-1.7 9-4 11v4M12 4.5c0 5 1.7 9 4 11v4"/>', 1.5),
  song: svg(dot(7, 12, 2.9) + '<path d="M12.5 8.3a5.500 5.500 0 0 1 0 7.400M15.8 5.700a9.500 9.500 0 0 1 0 12.600"/>', 1.6),
  'choral-sacred': svg([[6, 6], [10, 6], [14, 6], [18, 6], [4, 11.5], [8, 11.5], [12, 11.5], [16, 11.5], [20, 11.5], [6, 17], [10, 17], [14, 17], [18, 17]].map(p => dot(...p, 1.45)).join('')) };
// icônes des époques : un objet de chaque temps (vitrail, luth, violon, temple, lune, gramophone, onde)
const ERA_ICON = {
  medieval: svg('<path d="M5 21.500V11.500C5 7 8.500 4 12 2c3.500 2 7 5 7 9.500v10zM12 11v10.500M5 13.500c0-2.500 2-4 3.500-5 1.500 1 3.500 2.500 3.500 5 0-2.500 2-4 3.500-5 1.500 1 3.500 2.500 3.500 5"/>' + dot(12, 6.500, 1.400), 1.5),
  renaissance: svg('<path d="M12.600 8.200c3.200 3 4.700 5.700 4.700 8.200a5.300 5.300 0 0 1-10.600 0c0-2.500 1.500-5.200 4.700-8.200zM11.400 8.200V3.200M12.600 8.200V3.200M10.500 3.200h3L17.500 5M9.500 19.200h5"/><circle cx="12" cy="14.800" r="1.700"/>', 1.5),
  baroque: svg('<path d="M12 8.500c-2.600 0-4.300 1-4.300 2.800 0 1.700 1.200 1.900 1.200 3.100S6.800 16.200 6.800 18.200c0 2.300 2.200 3.600 5.200 3.600s5.200-1.300 5.200-3.600c0-2-2.100-2.600-2.100-3.800s1.200-1.400 1.200-3.100c0-1.800-1.700-2.800-4.300-2.800z"/><path d="M12 2.200V13M10 3.600h4M10.500 18.500h3M9.900 13.500v2.600M14.100 13.500v2.600"/>', 1.4),
  classical: svg('<path d="M2.500 8.500 12 3l9.500 5.500zM3.500 20.500h17M5.500 8.500v12M9.800 8.500v12M14.200 8.500v12M18.500 8.500v12"/>', 1.5),
  romantic: svg('<path d="M19.500 14.500A8.300 8.300 0 1 1 10 3.500a6.800 6.800 0 0 0 9.500 11z"/><path d="M17 3.500v4M15 5.500h4"/>', 1.6),
  modern: svg('<path d="M4 15.500h12.500v5.500H4zM10.200 15.500v-3.300M10.200 12.200C13 11.500 14.500 9.500 14.800 7M10.200 12.200c4.300.8 7.300.3 10.300-1.200M14.800 7c-.3-1.800 0-3.300 1-4.500 2.700 1.500 5 4.700 5.200 8-2-.2-4.700-1.500-6.200-3.500z"/>', 1.5),
  contemporary: svg('<path d="M2.500 10.500v3M5.700 7.500v9M8.900 3.500v17M12.100 8.500v7M15.300 5v14M18.500 9v6M21.500 11v2"/>', 1.8) };
const link = (kind, x, t) => `<a href="#/${kind}/${x.id}">${t ?? esc(x.name)}</a>`;
// composition, comme sur le site principal : compositrice ou compositeur, dessiné en SVG
const COMP = { f: '<circle cx="6" cy="6" r="4"/><path d="M6 10v5.200M3.400 12.700h5.200"/>', m: '<circle cx="5.500" cy="10" r="4"/><path d="M8.400 7.100 13 2.500M9 2.500h4v4"/>' };
const compIco = c => COMP[c.comp] ? `<span class="inline-ico comp-${c.comp}" title="${T('comp.' + c.comp)}"><svg viewBox="0 0 ${c.comp === 'f' ? 12 : 14} 16" fill="none" stroke="var(--comp-${c.comp})" stroke-width="1.700" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${COMP[c.comp]}</svg></span>` : '';
// le dernier mot du nom et l'icône dans un même bloc insécable : jamais l'icône seule à la ligne
const compLink = c => { const i = c.name.lastIndexOf(' ') + 1; return link('composer', c, `${esc(c.name.slice(0, i))}<span class="nb">${esc(c.name.slice(i))}&nbsp;${compIco(c)}</span>`); };
// année approximative (seeds : « c1450 ») : « v. 1450 »
const yr = (y, ca) => ca ? T('circa', { y: String(y) }) : String(y);
const life = c => c.died ? yr(c.born, c.bca) + (c.bca || c.dca ? ' - ' : '-') + yr(c.died, c.dca) : T('born', { y: yr(c.born, c.bca) });
const mins = n => n < 60 ? T('min', { n }) : `${Math.floor(n / 60)} h${n % 60 ? ' ' + String(n % 60).padStart(2, '0') : ''}`;
const startTag = w => w.start ? `<span class="tag start">${T('start')}</span>` : '';
const cat = w => w.cat ? esc(w.cat).replace(/ (?=\d)/g, ' ') : '';
// une œuvre dans une liste ; rec : l'enregistrement montré (le premier par défaut) ; who : compositeur affiché ou non
const row = (w, { who = true, rec = w.recs[0] } = {}) => `<li><div><div class="t">${link('work', w, esc(w.title))}</div>
  <div class="d">${[who ? `<b>${esc(C[w.composer].name)}</b>&nbsp;${compIco(C[w.composer])}` : '', cat(w), yr(w.y, w.ca)].filter(Boolean).join(', ')}</div></div>
  <div class="m"><span class="st">${startTag(w)}</span><span>${esc(P[rec.p[0]].name)} (${rec.y})</span><span class="min">${mins(w.min)}</span></div>${listen(w, rec)}</li>`;
// liste repliée après « top » éléments, suivie de « Afficher plus » ; jamais pour un seul élément caché. « opened » : listes dépliées, gardées au
// retour sur la page (Précédent) et oubliées quand un filtre change
const TOP = { tile: 6, result: 3, block: 5, page: 10, people: 20 }, opened = new Set();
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
// pastilles repliées sur n lignes entières, recalculées quand la largeur ou les polices changent ; what vide : le reste est masqué, sans bouton
const pillRows = (id, what, items, n = 3) => `<ul class="inl${what ? ' duo' : ''}" data-rows="${n}" data-what="${what}" data-key="${esc(route() + '|' + id)}">${items.join('')}</ul>`;
const pillObs = new ResizeObserver(es => es.forEach(e => fitPills(e.target)));
function fitPills(ul) {
  const { rows: n, what, key } = ul.dataset, li = [...ul.children], open = opened.has(key); let b = ul.nextElementSibling; if (!b?.matches('.all')) b = null;
  li.forEach(x => { x.hidden = false; });
  const tops = [...new Set(li.map(x => x.offsetTop))].sort((x, y) => x - y), from = k => tops[k] === undefined ? [] : li.filter(x => x.offsetTop >= tops[k]);
  // jamais « Afficher plus » pour un seul élément : on replie une ligne plus tôt
  let hide = from(+n); if (hide.length === 1 && what) hide = from(n - 1);
  if (!open) hide.forEach(x => { x.hidden = true; });
  if (!what) return;
  if (!hide.length) { b?.remove(); return; }
  if (!b) { b = Object.assign(document.createElement('button'), { className: 'all', type: 'button' }); ul.after(b);
    b.onclick = () => { opened[opened.has(key) ? 'delete' : 'add'](key); fitPills(ul); if (!opened.has(key)) b.scrollIntoView({ block: 'nearest' }); }; }
  b.setAttribute('aria-expanded', open); b.textContent = open ? T('common.show_less') : moreText(what, hide.length);
}
document.fonts.addEventListener('loadingdone', () => $$('ul.inl[data-rows]').forEach(fitPills));
const rows = (l, { id = 'l', top = TOP.page, ...o } = {}) => fold('wl', id, 'works', l.map(w => row(w, o)), top);
// nombre d'œuvres d'une page : « 12 œuvres », ou « 3/12 avec les filtres »
const count = (l, all, what = 'n.works') => l.length === all.length ? T(what, { n: all.length }) : T('subgenre.shown_with_filters', { shown: l.length, total: all.length });
const none = () => `<p class="empty">${T('no_match')}</p>`;
// titre d'une liste de la page ; avec des filtres, la part qui reste
const worksTitle = (l, all) => `<h3 class="sec">${T('works')}${l.length === all.length ? '' : ` <small>· ${count(l, all)}</small>`}</h3>`;
// bandeau de page, comme sur le site principal : fam, à la teinte de la page et filet de la formation à part (collé sous l'en-tête) ; .stay : reste
// collé sous l'en-tête sur mobile ; roll : seul le titre y reste, le sous-titre défile dessous (carte). by : compositeur d'une œuvre
const head = ({ fam, crumb = [], title, by = '', sub = '', roll = false }) => { const t = `${crumb ? `<nav class="crumb"><a href="#/">${T('common.home')}</a>${crumb.map(c => ' › ' + c).join('')}</nav>` : ''}<h2>${title}</h2>`;
  return `<div class="ph ${roll ? 'roll' : 'stay'}${fam ? ' fam' : ''}">${roll ? `<div class="ph-t">${t}</div>` : t}${by ? `<div class="by">${by}</div>` : ''}${sub ? `<div class="sub-t">${sub}</div>` : ''}</div>`
    + (fam ? '<div class="ph-line"></div>' : roll ? '<div class="ph-line rainbow"></div>' : ''); };
// contenu et colonne d'informations à droite (au-dessus du contenu sur mobile) ; rows : [libellé, valeur], les valeurs vides sont omises
const withInfo = (body, rows) => `<div class="pg"><div class="pg-main">${body}</div>
  <div class="pg-info"><div class="pg-box"><table class="infobox"><caption>${T('common.general_information')}</caption>${rows.filter(x => x[1]).map(([k, v]) => `<tr><th>${k}</th><td>${v}</td></tr>`).join('')}</table></div></div></div>`;
// pays des œuvres, du plus au moins représenté (trois au plus)
function origins(l) { const n = {}; l.forEach(w => { const c = C[w.composer].country; n[c] = (n[c] || 0) + 1; });
  return Object.keys(n).sort((a, b) => n[b] - n[a]).slice(0, 3).map(c => `${flag(c)} ${esc(country(c))}`).join('<br>'); }
const worksOf = s => s.works.map(id => W[id]);
const uniq = l => [...new Set(l)];

// ---------- pages ----------
// bandeau déplié (tout) ou replié (chiffres seulement), comme sur le site principal : choix mémorisé (mi-hero), par le triangle ou dans les paramètres.
// Mobile : en descendant, seuls les chiffres restent sous l'en-tête, comme s'il était replié
let heroOn = store.get('mi-hero') !== 'off';
const still = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
function heroState() {
  const b = $('#heroTgl'); if (!b) return;
  const stuck = getComputedStyle($('.figs')).position === 'sticky' && $('#heroT').getBoundingClientRect().bottom <= $('header').getBoundingClientRect().bottom + 1;
  const open = heroOn && !stuck, to = open ? $('#heroT') : $('.figs'); b.setAttribute('aria-expanded', open);
  // en haut à droite de ce qui est visible : le texte, sinon les chiffres (changer de place fait perdre le focus : rendu)
  if (b.parentNode !== to) { const f = document.activeElement === b; to.prepend(b); if (f) b.focus({ preventScroll: true }); }
  b.title = T(open ? 'home.collapse' : 'home.expand'); b.setAttribute('aria-label', b.title);
}
function heroShow(on) {
  heroOn = on; if (on) store.del('mi-hero'); else store.set('mi-hero', 'off'); press('#herosw', on ? 'on' : 'off');
  const t = $('#heroT'); if (!t) return;
  t.getAnimations().forEach(x => x.cancel());
  const end = () => { t.classList.remove('anim'); t.hidden = !heroOn; heroState(); };
  if (still() || t.hidden === !on) { end(); return; }
  t.hidden = false; t.classList.add('anim'); heroState();
  const c = getComputedStyle(t), v = getComputedStyle(document.documentElement), f = [{ height: 0, paddingTop: 0, paddingBottom: 0, opacity: 0 }, { height: c.height, paddingTop: c.paddingTop, paddingBottom: c.paddingBottom, opacity: 1 }];
  t.animate(on ? f : f.reverse(), { duration: parseFloat(v.getPropertyValue('--dur-side')) * 1000, easing: v.getPropertyValue('--ease-side').trim() }).finished.then(end, () => {});
}
function heroClick() {
  const open = $('#heroTgl').getAttribute('aria-expanded') === 'true';
  if (open === heroOn) heroShow(!open);  // sinon : déplié, mais le texte est plus haut que l'écran
  if (scrollY) scrollTo(smooth());
}
// rangement de l'accueil (formation ou époque) et ordre des tuiles, un choix gardé pour chacun des deux
let homeBy = 'family';
const homeSort = { family: 'size', era: 'old' }, SORTS = { family: ['size', 'works'], era: ['old', 'new'] };
// formations, du plus grand effectif au plus petit (ordre éditorial : solistes, chœur et orchestre à l'opéra, jusqu'à l'instrument seul)
const BY_SIZE = ['opera', 'choral-sacred', 'orchestra', 'ballet-stage', 'concerto', 'chamber-music', 'song', 'keyboard', 'solo-instruments'];
const nWorks = x => x.subs.reduce((n, s) => n + s.works.length, 0), sizeRank = x => (BY_SIZE.indexOf(x.id) + 1) || 99;
// ordre en cours, en lien discret : un clic passe à l'autre (title) ; k : préfixe des textes (sort ou people)
const ICO_SORT = svg('<path d="M8 5v14M4.500 15.500 8 19l3.500-3.500M16 19V5M12.500 8.500 16 5l3.500 3.500"/>', 2.2);
const ordBtn = (id, k, v, other, cls = '') => `<button type="button" class="ord${cls}" id="${id}" data-v="${v}" title="${T('sort_to', { v: T(`${k}.${other}`).replace(/<[^>]*>/g, '') })}">${ICO_SORT}<span>${T(`${k}.${v}`)}</span></button>`;
const otherSort = () => SORTS[homeBy].find(v => v !== homeSort[homeBy]);
const paintSort = () => { const b = $('#homesort'); if (!b) return; press('#homeby', homeBy); b.outerHTML = ordBtn('homesort', 'sort', homeSort[homeBy], otherSort()); };
function tiles() {
  const g = homeBy === 'family' ? DB.families.map(f => ({ id: f.id, name: sup(f.name), href: ` href="#/family/${f.id}"`, icon: ICON[f.id] || '', subs: f.subs.map(x => S[x]) }))
    : ERAS.map(e => ({ id: e, name: `${sup(T('era.' + e))} <small class="yrs">(${eraYears(e)})</small>`, href: '', icon: ERA_ICON[e], subs: DB.repertoires.filter(s => s.era === e) }));
  if (homeBy === 'era') { if (homeSort.era === 'new') g.reverse(); } else g.sort(homeSort.family === 'works' ? (a, b) => nWorks(b) - nWorks(a) : (a, b) => sizeRank(a) - sizeRank(b));
  const t = g.map(x => `<section class="portal" data-fam="${x.id}"><h4><a${x.href}>${x.icon}<b>${x.name}</b><span>${T('n.repertoires', { n: x.subs.length })} - ${T('n.works', { n: nWorks(x) })}</span></a></h4>
    ${fold('reps', homeBy + x.id, 'repertoires', x.subs.map(s => `<li>${link('repertoire', s, sup(s.name))}&nbsp;<small>${s.works.length}</small><p>${uniq(worksOf(s).map(w => w.composer)).map(c => esc(C[c].short)).join(', ')}</p></li>`), TOP.tile)}</section>`);
  // colonnes dans l'ordre de lecture, au plus une tuile d'écart entre elles (7 = 2, 2 et 3, jamais une tuile seule) ; parmi ces découpages,
  // celui dont la colonne la plus haute est la moins haute. Hauteur estimée en lignes : titre de la tuile, puis nom et compositeurs de chaque répertoire
  const lines = g.map(x => { const n = x.subs.length > TOP.tile + 1 ? TOP.tile : x.subs.length;
    return 5 + x.subs.slice(0, n).reduce((h, s) => h + 1.6 + Math.ceil(uniq(worksOf(s).map(w => C[w.composer].short)).join(', ').length / 38), 0); });
  const n = tileCols(), low = Math.floor(t.length / n), sum = (i, k) => lines.slice(i, i + k).reduce((a, b) => a + b, 0);
  const splits = (i, c) => c === 1 ? [[t.length - i]] : [low, low + 1].flatMap(k => splits(i + k, c - 1).map(r => [k, ...r]));
  const tallest = p => { let i = 0; return Math.max(...p.map(k => sum((i += k) - k, k))); };
  const best = splits(0, n).filter(p => p.every(k => k === low || k === low + 1)).reduce((a, p) => tallest(p) < tallest(a) ? p : a);
  let i = 0; return best.map(k => `<div class="col">${t.slice(i, i += k).join('')}</div>`).join('');
}
const tileCols = () => { const w = $('#main').clientWidth; return w >= 920 ? 3 : w >= 640 ? 2 : 1; };
const paintTiles = () => { const b = $('.tiles'); if (b) { b.dataset.n = tileCols(); b.innerHTML = tiles(); fixLinks(b); } };
// la largeur change (fenêtre, colonne des filtres) : seulement si le nombre de colonnes n'est plus le bon
new ResizeObserver(() => { const b = $('.tiles'); if (b && +b.dataset.n !== tileCols()) paintTiles(); }).observe($('#main'));
function home() {
  if (anyFilter()) return results();
  const figs = [[DB.repertoires.length, 'repertoires'], [DB.works.length, 'works'], [DB.works.reduce((n, w) => n + w.recs.length, 0), 'recordings'], [DB.composers.length, 'composers']];
  // une douzaine d'œuvres pour commencer, prises dans des répertoires différents : la première marquée « + » dans les seeds
  const all = DB.repertoires.map(s => worksOf(s).find(w => w.start)).filter(Boolean), first = all.filter((_, i) => i % Math.ceil(all.length / 12) === 0);
  return { html: `<section class="hero"><div class="hero-t" id="heroT"${heroOn ? '' : ' hidden'}><h2>${T('home.tagline')}</h2><div><p>${T('intro')}</p><p class="note">${T('note')}</p></div></div>
    <div class="figs" tabindex="-1">${figs.map(([n, k]) => `<div><b>${n.toLocaleString(LOCALE)}</b>${T('fig.' + k, { n })}</div>`).join('')}<button class="btn ic sz-xs quiet" id="heroTgl" type="button" aria-controls="heroT"><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 7l8 10H4z"/></svg></button></div></section>
    <div class="tabs"><span id="homeby" role="group" aria-label="${T('sort_by')}"><button type="button" data-v="family">${T('by_family')}</button><button type="button" data-v="era">${T('by_era')}</button></span><button type="button" class="ord" id="homesort"></button></div>
    <div class="tiles" data-n="${tileCols()}">${tiles()}</div>
    <h3>${T('start_home')}</h3>${pills(first)}` };
}
const pills = l => pillRows('pills', 'works', l.map(w => `<li>${link('work', w, esc(w.title))}<small>${esc(C[w.composer].name)}${w.cat ? ', ' + cat(w) : ''}</small></li>`));
const composerPills = (id, l) => pillRows(id, 'composers', l.map(x => `<li>${link('composer', x)} ${compIco(x)}<small>${flag(x.country)} ${life(x)}</small></li>`));
const LEN = { s: w => w.min < 30, m: w => w.min >= 30 && w.min <= 60, l: w => w.min > 60 };
// skip : filtre ignoré, pour compter ce que donnerait chacun de ses choix
const pass = (w, skip) => (skip === 'country' || !st.country.length || st.country.includes(C[w.composer].country))
  && (skip === 'era' || !st.era.length || st.era.includes(S[w.sub].era)) && (skip === 'len' || !st.len.length || st.len.some(k => LEN[k](w)))
  && (skip === 'repertoire' || !st.repertoire.length || st.repertoire.includes(w.sub)) && (skip === 'start' || !st.start || w.start) && (skip === 'women' || !st.women || C[w.composer].comp === 'f');
// répertoires cochés : le nom de la formation quand tous les siens le sont
const repNames = () => { const f = DB.families.filter(x => x.subs.every(s => st.repertoire.includes(s))); return [...f.map(x => x.name), ...st.repertoire.filter(s => !f.some(x => x.subs.includes(s))).map(s => S[s].name)]; };
const filterNames = () => [...st.country.map(country), ...repNames(), ...st.era.map(e => T('era.' + e)), ...st.len.map(k => T('len.' + k)), ...(st.start ? [T('start')] : []), ...(st.women ? [T('f.women')] : [])].map(sup);
// recherche filtrée : un bandeau repliable par formation, puis par répertoire, du plus au moins fourni ; dans chaque formation, seul le premier
// répertoire est déplié (les deux s'il n'y en a que deux). bands : ce qui a été replié ou déplié, gardé jusqu'au prochain changement de filtre
const bands = new Map();
const band = (cls, id, open, title, n, html) => `<details class="${cls}" data-band="${id}" data-fam="${S[id]?.family || id}"${bands.get(id) ?? open ? ' open' : ''}><summary>${title}<span>${T('n.works', { n })}</span></summary>${html}</details>`;
$('#main').addEventListener('toggle', e => { const id = e.target.dataset.band; if (id) bands.set(id, e.target.open); }, true);
function results() {
  const l = DB.works.filter(w => pass(w)), by = k => (a, b) => k(b).length - k(a).length, inSub = s => l.filter(w => w.sub === s.id), inFam = f => l.filter(w => S[w.sub].family === f.id);
  return { title: T('common.filtered_search'), html: head({ title: T('common.filtered_search'), sub: `${filterNames().join(' · ')} - ${T('n.works', { n: l.length })}` }) + `${DB.families.filter(f => inFam(f).length).sort(by(inFam)).map(f => {
    const subs = f.subs.map(x => S[x]).filter(s => inSub(s).length).sort(by(inSub));
    return band('ffam', f.id, true, `<h3>${sup(f.name)}</h3>`, inFam(f).length, subs.map((s, i) => band('fres', s.id, !i || subs.length === 2, `<h4>${link('repertoire', s, sup(s.name))}</h4>`, inSub(s).length,
      rows(inSub(s), { id: s.id, top: TOP.result }))).join('')); }).join('') || none()}` };
}
function family(f) {
  const all = f.subs.flatMap(id => worksOf(S[id])), l = all.filter(w => pass(w));
  return { title: f.name, fam: f.id, html: head({ fam: f.id, crumb: [sup(f.name)], title: sup(f.name), sub: `${T('n.repertoires', { n: f.subs.length })} · ${count(l, all)}` })
    + `<p class="lead wide">${f.subs.map(id => link('repertoire', S[id], sup(S[id].name))).join(' · ')}</p>${f.subs.map(id => { const x = l.filter(w => w.sub === id); return x.length ? `<h3 class="sec">${link('repertoire', S[id], sup(S[id].name))}</h3><p class="hat">${esc(S[id].desc)}</p>${rows(x, { id, top: TOP.block })}` : ''; }).join('') || none()}` };
}
const subPills = (id, l) => pillRows(id, 'repertoires', l.map(s => `<li>${link('repertoire', s, sup(s.name))}<small>${T('n.works', { n: s.works.length })}</small></li>`));
function repertoire(s) {
  const f = F[s.family], all = worksOf(s), l = all.filter(w => pass(w)), others = f.subs.filter(x => x !== s.id).map(x => S[x]), same = DB.repertoires.filter(x => x.era === s.era && x.family !== s.family);
  return { title: s.name, fam: f.id, html: head({ fam: f.id, crumb: [link('family', f, sup(f.name)), sup(s.name)], title: sup(s.name), sub: esc(s.desc) })
    + withInfo(`${worksTitle(l, all)}${l.length ? rows(l) : none()}${others.length ? `<h3 class="sec">${T('other_reps')} ${link('family', f, sup(f.name))}</h3>${subPills('fam', others)}` : ''}${same.length ? `<h3 class="sec">${T('same_era')}</h3>${subPills('era', same)}` : ''}`,
      [[T('family'), link('family', f, sup(f.name))], [T('era'), `${sup(T('era.' + s.era))} (${eraYears(s.era)})`], [T('subgenre.origins'), origins(all)], [T('works'), all.length],
        [T('composers'), uniq(all.map(w => w.composer)).length], [T('fig.recordings', { n: 2 }).replace(/^./, c => c.toUpperCase()), all.reduce((n, w) => n + w.recs.length, 0)]]) };
}
// œuvres voisines : du même compositeur, puis du même répertoire, les plus proches dans le temps
function nearby(w) {
  const near = l => l.filter(x => x !== w).sort((a, b) => Math.abs(a.y - w.y) - Math.abs(b.y - w.y));
  return uniq([...near(DB.works.filter(x => x.composer === w.composer)).slice(0, 3), ...near(worksOf(S[w.sub]))]).slice(0, 6);
}
function work(w) {
  const c = C[w.composer], s = S[w.sub], f = F[s.family];
  const recs = w.recs.map(r => { const [a, ...b] = r.p.map(id => P[id]);
    const tags = [r.v && T('version', { v: r.v }), r.period && T('period_instr')].filter(Boolean).map(t => `<span class="tag">${esc(t)}</span>`).join('');
    return `<li><span class="al-t"><i>${link('performer', a)}</i> (${r.y})</span>${listen(w, r)}<div class="al-s"><div>${[...b.map(p => link('performer', p)), esc(r.l)].join(', ')}</div>${tags ? `<div>${tags}</div>` : ''}</div></li>`; }).join('');
  const info = [[T('composer'), `${flag(c.country)} ${compLink(c)} (${life(c)})`], [T('catalogue'), cat(w)], [T('year'), yr(w.y, w.ca)], [T('duration'), w.min < 60 ? T('about_min', { n: w.min }) : mins(w.min)],
    [T('era'), sup(T('era.' + s.era))], [T('repertoire'), link('repertoire', s, sup(s.name))], [T('family'), link('family', f, sup(f.name))]];
  const vers = w.versions.map(([n, t]) => { const m = n.match(/^(.*) \((\d+)\)$/); return `<div><b>${esc(m ? m[1] : n)}</b><span>${m ? m[2] : ''}</span><em>${esc(t)}</em></div>`; }).join('');
  return { title: `${w.title}, ${c.name}`, fam: f.id, html: head({ fam: f.id, crumb: [link('family', f, sup(f.name)), link('repertoire', s, sup(s.name))], title: esc(w.title), by: [`<b>${compLink(c)}</b>`, cat(w), yr(w.y, w.ca)].filter(Boolean).join(', ') + ' ' + startTag(w) })
    + withInfo(`<h3 class="sec">${T('recordings')}</h3><ol class="al">${recs}</ol>${vers ? `<h3 class="sec">${T('versions')}</h3><div class="vers">${vers}</div>` : ''}<h3 class="sec">${T('nearby')}</h3>${pills(nearby(w))}`, info) };
}
const eraOf = c => ERAS.find(e => DB.works.some(w => w.composer === c.id && S[w.sub].era === e));
// compositeurs proches : ceux qui partagent un de ses répertoires, les plus proches par l'année de naissance d'abord
function peers(c) {
  const subs = new Set(DB.works.filter(w => w.composer === c.id).map(w => w.sub));
  return uniq(DB.works.filter(w => subs.has(w.sub) && w.composer !== c.id).map(w => w.composer)).map(x => C[x]).sort((a, b) => Math.abs(a.born - c.born) - Math.abs(b.born - c.born)).slice(0, 12);
}
// article Wikipédia (data/wikipedia.json) : dans la langue du site, sinon en anglais ou dans une autre, signalée après le titre
function wikiLink(c) {
  const l = [LANG, 'en', ...Object.keys(c.wiki)].find(x => c.wiki[x]); if (!l) return '';
  const other = l === LANG ? '' : ` <small>(${esc(new Intl.DisplayNames(LOCALE, { type: 'language' }).of(l))})</small>`;
  return `<a href="https://${l}.wikipedia.org/wiki/${encodeURIComponent(c.wiki[l].replace(/ /g, '_'))}" target="_blank" rel="noopener" hreflang="${l}" lang="${l}">${esc(c.wiki[l])}</a>${other}`;
}
function composer(c) {
  const all = DB.works.filter(w => w.composer === c.id).sort((a, b) => a.y - b.y), l = all.filter(w => pass(w)), near = peers(c);
  return { title: c.name, html: head({ crumb: [`<a href="#/composers">${T('composers')}</a>`, esc(c.name)], title: esc(c.name) })
    + withInfo(`${worksTitle(l, all)}${l.length ? rows(l, { who: false }) : none()}${near.length ? `<h3 class="sec">${T('near_composers')}</h3>${composerPills('near', near)}` : ''}`,
      [[T('artist.wikipedia'), wikiLink(c)], [T('common.origin'), `${flag(c.country)} ${esc(country(c.country))}`], [T('common.composition'), COMP[c.comp] ? `${compIco(c)} ${T('comp.' + c.comp)}` : ''], [T(c.died ? 'life' : 'birth'), c.died ? life(c) : yr(c.born, c.bca)], [T('era'), sup(T('era.' + eraOf(c)))], [T('works'), all.length],
        [T('repertoires'), uniq(all.map(w => w.sub)).map(x => link('repertoire', S[x], sup(S[x].name))).join(' · ')]]) };
}
function performer(p) {
  const all = DB.works.flatMap(w => w.recs.filter(r => r.p.includes(p.id)).map(r => [w, r])), l = all.filter(([w]) => pass(w));
  return { title: p.name, html: head({ title: esc(p.name), sub: count(l, all, 'n.recordings') }) + `${l.length ? fold('wl one', 'l', 'recordings', l.map(([w, r]) => `<li><div><div class="t">${link('work', w, esc(w.title))}</div>
    <div class="d"><b>${esc(C[w.composer].name)}</b>&nbsp;${compIco(C[w.composer])}${r.p.filter(x => x !== p.id).map(x => ', ' + esc(P[x].name)).join('')}</div></div><div class="m"><span>${esc(r.l)}, ${r.y}</span></div></li>`), TOP.page) : none()}` };
}
let peopleSort = 'old';  // page des compositeurs : naissances les plus anciennes ou les plus récentes d'abord (époques et noms)
document.addEventListener('click', e => { if (!e.target.closest('#peoplesort')) return;
  peopleSort = peopleSort === 'old' ? 'new' : 'old'; render(); $('#peoplesort').focus({ preventScroll: true }); });
function composers() {
  const ok = new Set(DB.works.filter(w => pass(w)).map(w => w.composer));
  const turn = l => peopleSort === 'new' ? [...l].reverse() : l, all = DB.composers, shown = turn(all.filter(c => ok.has(c.id)));
  return { title: T('composers'), html: head({ crumb: [T('composers')], title: T('composers'), sub: count(shown, all, 'n.composers') }) + `${ordBtn('peoplesort', 'people', peopleSort, peopleSort === 'old' ? 'new' : 'old', ' solo')}${turn(ERAS).map(e => { const l = shown.filter(c => eraOf(c) === e);
    return l.length ? `<h3>${sup(T('era.' + e))}</h3>${fold('cl', e, 'composers', l.map(c => `<li><div>${flag(c.country)} ${compLink(c)}</div><span>${life(c)} · ${T('n.works', { n: DB.works.filter(w => w.composer === c.id).length })}</span></li>`), TOP.people)}` : ''; }).join('') || none()}` };
}
const ext = (u, t) => `<a href="${u}" target="_blank" rel="noopener">${t}</a>`;
const table = (heads, l) => `<div class="tbl"><table class="wt"><tr>${heads.map(h => `<th>${h}</th>`).join('')}</tr>${l.map(r => `<tr>${r.map((c, i) => `<td${i ? '' : ' class="t"'} data-l="${esc(heads[i])}">${c}</td>`).join('')}</tr>`).join('')}</table></div>`;
function about() {
  const src = [[ext('https://www.wikipedia.org/', 'Wikipedia'), T('about.use_wikipedia'), 'CC BY-SA 4.0'], [ext('https://www.wikidata.org/', 'Wikidata'), T('about.use_wikidata'), 'CC0'], [ext('https://musicbrainz.org/', 'MusicBrainz'), T('about.use_musicbrainz'), 'CC0'],
    [ext('https://www.naturalearthdata.com/', 'Natural Earth'), T('about.use_map'), T('about.public_domain')], [SERVICES.map(s => s[1]).join(', '), T('about.use_streaming'), '-']];
  const lic = [[ext(REPO + '/blob/main/LICENSE', T('about.site_code')), 'MIT'], [ext(REPO + '/blob/main/LICENSE-DATA.md', T('about.editorial')), 'CC BY 4.0'],
    [ext('https://github.com/twitter/twemoji', T('about.flags')), 'CC BY 4.0'], [T('about.fonts'), 'SIL OFL 1.1']];
  return { title: T('common.about'), html: head({ crumb: [T('common.about')], title: T('common.about') }) + `<p class="lead wide">${T('about.1')}</p><p>${T('about.2')}</p><p>${T('about.3')}</p>
    <h3>${T('about.sources')}</h3>${table([T('about.source'), T('about.used_for'), T('about.licence')], src)}<h3>${T('about.licences')}</h3>${table([T('common.content'), T('about.licence')], lic)}` };
}
// présentation de l'API statique (scripts/api.py), servie sur /api/ à côté de ses fichiers
function api() {
  const base = `https://musica-incognita.github.io${BOOT.base}/api/`, w = DB.works.find(x => x.composer === 'wolfgang-amadeus-mozart' && x.cat.includes('626')), code = t => `<code>${esc(t)}</code>`;
  const ends = [['index.json', 'index.json', 'index'], ['families/<id>.json', `families/${S[w.sub].family}.json`, 'family'], ['repertoires/<id>.json', `repertoires/${w.sub}.json`, 'repertoire'],
    ['works/<id>.json', `works/${w.id}.json`, 'work'], ['composers/<id>.json', `composers/${w.composer}.json`, 'composer'], ['performers/<id>.json', `performers/${w.recs[0].p[0]}.json`, 'performer']];
  return { title: 'API', html: head({ crumb: ['API'], title: 'API', sub: T('api.subtitle') }) + `<p class="lead">${T('api.intro', { base: code(base), works: DB.works.length, composers: DB.composers.length })}</p>
    <h3>${T('api.endpoints')}</h3>${table([T('api.endpoint'), T('common.content')], ends.map(([p, u, k]) => [`<a href="${BOOT.base}/api/${u}">${code('/api/' + p)}</a>`, T('api.' + k)]))}
    <h3>${T('api.main_fields')}</h3>${table([T('api.field'), T('common.description')], ['name', 'url', 'api', 'approximate', 'recordings', 'versions'].map(k => [code(k), T('api.f_' + k)]))}
    <h3>${T('api.examples')}</h3><pre class="code"><code>curl ${esc(base)}works/${w.id}.json</code></pre>
    <pre class="code"><code>${esc(`const r = await fetch('${base}works/${w.id}.json');\nconst work = await r.json();\nconsole.log(work.recordings.map(x => x.performers[0].name));`)}</code></pre>
    <h3>${T('api.rules')}</h3><ul>${['get', 'cors', 'updates', 'license'].map(k => `<li>${T('api.rule_' + k)}</li>`).join('')}<li>${ext(REPO + '/blob/main/classical/' + T('api.documentation_file'), T('api.full_documentation'))}</li></ul>` };
}
const notFound = () => ({ lost: true, title: T('page.not_found'), html: head({ crumb: null, title: T('page.not_found') }) + `<p class="lead">${T('page.not_found_explain')}</p><p><a class="btn solid" href="#/">${T('page.back_to_home')}</a></p>` });

// ---------- carte du monde (#/map) ---------- (même carte et même code que le site principal, aux couleurs de ce site)
// fond : assets/world.js (Natural Earth, projection Equal Earth ; copié du site principal, où scripts/worldmap.py l'écrit), chargé à la première visite.
// La carte est construite une fois par langue puis replacée à chaque rendu : zoom et position restent, sauf quand on y vient par un lien « Carte »
let mapW = null, mapLang = '', mapLoading = false, mapPrev = null, mapClicked = false, mapCnt = {}, mapApply, mapZoomTo, mapRetip, mapObs;
document.fonts.addEventListener('loadingdone', () => { if (mapW?.isConnected) mapRetip(); });
const mapV = { cx: null, cy: null, k: 1 }, MAP_ZOOM = 16;
const mapReset = () => { Object.assign(mapV, { cx: null, cy: null, k: 1 }); mapPrev = [...st.country]; };
const MAP_STEPS = [1, 2, 3, 5, 10, 20], mapLevel = n => MAP_STEPS.filter(x => n >= x).length;
const nArt = n => T('n.composers', { n }), num = n => n.toLocaleString(LOCALE);
const inCountry = skip => { const ok = new Set(DB.works.filter(w => pass(w, skip)).map(w => w.composer)); return DB.composers.filter(c => ok.has(c.id)); };
const mapCounts = () => { const n = {}; inCountry('country').forEach(c => { n[c.country] = (n[c.country] || 0) + 1; }); return n; };
function mapPage() {
  const cnt = mapCounts(), top = Object.keys(cnt).sort((a, b) => cnt[b] - cnt[a]), l = inCountry();
  return { title: T('common.world_map'), html: head({ crumb: [T('common.map')], title: T('common.world_map'), sub: T('map.help'), roll: true }) + `<div id="mapbox"><p class="empty">${T('map.loading')}</p></div>
    ${st.country.length ? st.country.map(c => { const x = l.filter(y => y.country === c);
      return `<h3>${flag(c)} ${esc(country(c))} <small>· ${nArt(x.length)}</small></h3>${x.length ? composerPills('map' + c, x) : `<p class="empty">${T('map.none')}</p>`}`; }).join('')
    : `<h3>${T('map.top_countries')}</h3>${pillRows('top', '', top.map(c => `<li><a href="#" data-pick="${c}">${flag(c)} ${esc(country(c))}</a> <small>${cnt[c]}</small></li>`), 2)}`}` };
}
// pays ajouté au filtre ou retiré ; sans compositeur (avec les autres filtres) : rien à filtrer
function mapPick(c, fromMap) {
  if (!mapCnt[c] && !st.country.includes(c)) return;
  mapClicked = fromMap; setFilters(() => { st.country = st.country.includes(c) ? st.country.filter(x => x !== c) : [...st.country, c]; });
}
function mapRandom() {
  const l = Object.keys(mapCounts()).filter(c => !st.country.includes(c)); if (!l.length) return;
  mapClicked = false; setFilters(() => { st.country = [l[Math.floor(Math.random() * l.length)]]; });
}
document.addEventListener('click', e => { const b = e.target.closest('[data-pick]'); if (b) { e.preventDefault(); mapPick(b.dataset.pick, false); }
  if (e.target.closest('[data-rnd-country]')) mapRandom(); });
function mountMap() {
  const box = $('#mapbox');
  if (!window.MI_WORLD) {
    if (!mapLoading) { mapLoading = true; const s = document.createElement('script'); s.src = BOOT.world;
      s.onload = () => { if (route() === '/map') render(); };
      s.onerror = () => { mapLoading = false; const b = $('#mapbox'); if (b) b.innerHTML = `<p class="empty">${T('map.unavailable')}</p>`; };
      document.head.append(s); }
    return;
  }
  if (!mapW || mapLang !== LANG) { mapObs?.disconnect(); mapW = buildMap(); mapLang = LANG; }
  box.replaceChildren(mapW);
  mapCnt = mapCounts();
  // classes de niveau ; au clavier (Tab, puis Entrée ou Espace), seuls les pays choisis ou qui ont des artistes
  mapW.querySelectorAll('svg [data-c]').forEach(n => { const c = n.dataset.c, on = st.country.includes(c);
    n.setAttribute('class', `l${mapLevel(mapCnt[c] || 0)}${on ? ' on' : ''}`);
    n.setAttribute('tabindex', on || mapCnt[c] ? 0 : -1); n.setAttribute('aria-pressed', on);
    n.setAttribute('aria-label', `${country(c)} · ${nArt(mapCnt[c] || 0)}`); });
  // pays ajouté par la colonne des filtres, la liste des pays ou l'adresse : la carte le cadre (pas après un clic sur la carte)
  const added = mapPrev ? st.country.filter(c => !mapPrev.includes(c)) : st.country;
  mapApply();
  if (added.length && !mapClicked) mapZoomTo(added);
  mapClicked = false; mapPrev = [...st.country];
  mapRetip();  // pays survolé qui vient d'être choisi ou retiré : texte de la bulle à jour
}
function buildMap() {
  const W = window.MI_WORLD, el = document.createElement('div');
  const last = MAP_STEPS.length - 1;
  const range = i => i === last ? num(MAP_STEPS[i]) + '+' : MAP_STEPS[i + 1] - 1 === MAP_STEPS[i] ? num(MAP_STEPS[i]) : `${num(MAP_STEPS[i])}–${num(MAP_STEPS[i + 1] - 1)}`;
  el.className = 'mapw';
  const rnd = `<button type="button" class="btn" data-rnd-country title="${T('map.random_country_title')}"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><rect x="3.5" y="3.5" width="17" height="17" rx="4"/><circle cx="8.5" cy="8.5" r="1.3" fill="currentColor" stroke="none"/><circle cx="15.5" cy="15.5" r="1.3" fill="currentColor" stroke="none"/><circle cx="12" cy="12" r="1.3" fill="currentColor" stroke="none"/></svg>${T('map.random_country')}</button>`;
  el.innerHTML = `<div class="map-bar">${rnd}<div class="map-z"><button type="button" class="btn ic" data-z="2" aria-label="${T('map.zoom_in')}" title="${T('map.zoom_in')}">${svg('<path d="M12 6v12M6 12h12"/>')}</button><button type="button" class="btn ic" data-z=".5" aria-label="${T('map.zoom_out')}" title="${T('map.zoom_out')}">${svg('<path d="M6 12h12"/>')}</button><button type="button" class="btn ic" data-z="0" aria-label="${T('map.whole_world')}" title="${T('map.whole_world')}">${svg('<circle cx="12" cy="12" r="7.5"/><path d="M4.5 12h15M12 4.5c3.2 3.6 3.2 11.4 0 15M12 4.5c-3.2 3.6-3.2 11.4 0 15"/>')}</button></div></div>
   <div class="map-frame"><svg class="map" role="group" aria-label="${T('common.world_map')}"><path class="land" d="${W.land}"/>${Object.entries(W.p).map(([c, d]) => `<path data-c="${c}" d="${d}"/>`).join('')}${Object.entries(W.dots).map(([c, [x, y]]) => `<circle data-c="${c}" cx="${x}" cy="${y}"/>`).join('')}<g class="tip"><rect/><text><tspan class="flag"></tspan><tspan></tspan></text></g></svg><p class="map-hint" aria-hidden="true">${T('map.wheel_hint')}</p>
</div>
   <div class="map-leg"><b>${T('composers')}</b>${MAP_STEPS.map((x, i) => `<span class="l${i + 1}" title="${range(i)}"><i></i><small>${num(x)}${i === last ? '+' : ''}</small></span>`).join('')}</div>`;
  const map = el.querySelector('svg.map'), tip = map.querySelector('.tip'), [tFlag, tName] = tip.querySelectorAll('tspan');
  const size = () => { const r = map.getBoundingClientRect(); return [r.width || 1, r.height || 1]; };
  // unités du fond par pixel : au zoom 1, le monde entier avec une marge (hors du fondu des bords)
  const base = () => { const [w, h] = size(); return Math.max(W.w / w, W.h / h) * 1.06; }, unit = () => base() / mapV.k;
  mapApply = () => { const [w, h] = size(), u = unit();
    if (mapV.cx === null) Object.assign(mapV, { cx: W.w / 2, cy: W.h / 2 });
    mapV.cx = Math.min(W.w, Math.max(0, mapV.cx)); mapV.cy = Math.min(W.h, Math.max(0, mapV.cy));
    map.setAttribute('viewBox', `${mapV.cx - w * u / 2} ${mapV.cy - h * u / 2} ${w * u} ${h * u}`);
    map.querySelectorAll('circle').forEach(d => d.setAttribute('r', 5 * u)); };  // points des micro-États : 5 px à tout zoom
  // zoom de facteur f autour d'un point de l'écran (px, py), qui reste sous le curseur
  const zoomAt = (px, py, f) => { const [w, h] = size(), u = unit(), wx = mapV.cx + (px - w / 2) * u, wy = mapV.cy + (py - h / 2) * u;
    mapV.k = Math.min(MAP_ZOOM, Math.max(1, mapV.k * f)); const u2 = unit();
    mapV.cx = wx - (px - w / 2) * u2; mapV.cy = wy - (py - h / 2) * u2; mapApply(); };
  // cadrage sur des pays : territoire principal (boîte calculée par worldmap.py), marge autour
  mapZoomTo = codes => { const b = codes.map(c => W.box[c]).filter(Boolean); if (!b.length) return;
    const x0 = Math.min(...b.map(r => r[0])), y0 = Math.min(...b.map(r => r[1])), x1 = Math.max(...b.map(r => r[0] + r[2])), y1 = Math.max(...b.map(r => r[1] + r[3]));
    const [w, h] = size(), b0 = base();
    mapV.k = Math.min(MAP_ZOOM, Math.max(1, Math.min(w * b0 / ((x1 - x0) * 1.8 || 1), h * b0 / ((y1 - y0) * 1.8 || 1))));
    mapV.cx = (x0 + x1) / 2; mapV.cy = (y0 + y1) / 2; mapApply(); };
  el.querySelectorAll('[data-z]').forEach(b => b.onclick = () => { const f = +b.dataset.z, [w, h] = size();
    if (f) zoomAt(w / 2, h / 2, f); else { mapReset(); mapApply(); } });
  // molette : la page défile ; Ctrl ou Cmd + molette (et le pincement du pavé tactile, qui arrive ainsi) zoome
  const hint = el.querySelector('.map-hint'); let hintT;
  map.addEventListener('wheel', e => {
    if (!e.ctrlKey && !e.metaKey) { hint.classList.add('show'); clearTimeout(hintT); hintT = setTimeout(() => hint.classList.remove('show'), 1200); return; }
    e.preventDefault(); hover(null); hint.classList.remove('show'); const r = map.getBoundingClientRect();
    zoomAt(e.clientX - r.left, e.clientY - r.top, Math.exp(-e.deltaY * (e.deltaMode ? .05 : .0015))); }, { passive: false });
  // survol : pays mis en avant (contour, au premier plan) et bulle près du curseur (nom, nombre d'artistes, sélection)
  let hov = null, lastE = null;
  mapRetip = () => { if (hov && lastE) hover(hov, lastE); };
  const hover = (n, e) => {
    if (n !== hov) {
      hov?.classList.remove('hov'); hov = n;
      // au premier plan (contour entier), sauf au focus : déplacer l'élément lui ferait perdre le focus
      if (n && n.tagName === 'path' && document.activeElement !== n) map.insertBefore(n, map.querySelector('circle') || tip);
      // nouveau texte : Chromium en donne une mesure fausse au premier calcul, juste à l'image suivante
      if (n && e) requestAnimationFrame(() => { if (hov === n && lastE) hover(n, lastE); });
    }
    n?.classList.add('hov');  // gardé même si le rendu a réécrit les classes (clic sur le pays survolé)
    tip.classList.toggle('show', !!n);
    if (!n || !e) return;
    const c = n.dataset.c;
    tFlag.textContent = flagChar(c) + '\u00a0';
    tName.textContent = `${country(c)} · ${nArt(mapCnt[c] || 0)}${st.country.includes(c) ? ' · ' + T('map.in_filter') : ''}`;
    // bulle en pixels d'écran (groupe mis à l'échelle u), au-dessus à droite du curseur, retournée près des bords
    const px = 8, py = 4;
    const t = tip.querySelector('text');
    t.setAttribute('y', 0);  // mesure depuis la ligne de base 0 : bb.y est alors la hauteur au-dessus de la ligne de base
    const bb = t.getBBox(), tw = bb.width + 2 * px, th = bb.height + 2 * py, gap = 2 * px;
    tip.querySelector('rect').setAttribute('width', tw); tip.querySelector('rect').setAttribute('height', th);
    t.setAttribute('x', px); t.setAttribute('y', py - bb.y); lastE = e;
    const r = map.getBoundingClientRect(), [w, h] = size(), u = unit(), mx = e.clientX - r.left, my = e.clientY - r.top;
    const x = mx + gap + tw > w ? mx - gap - tw : mx + gap, y = my - gap - th < 0 ? my + gap : my - gap - th;
    tip.setAttribute('transform', `translate(${mapV.cx + (x - w / 2) * u} ${mapV.cy + (y - h / 2) * u}) scale(${u})`);
  };
  // glisser : déplacer ; deux doigts : zoomer ; clic sans déplacement : choisir le pays
  const pts = new Map(); let moved = 0, downOn = null, pinch = 0;
  // preventDefault : pas de focus au clic (réservé au clavier), pas de sélection de texte
  map.addEventListener('pointerdown', e => { e.preventDefault(); map.setPointerCapture(e.pointerId); pts.set(e.pointerId, [e.clientX, e.clientY]); pinch = 0;
    // clic gauche seulement (un clic droit ou du milieu ne choisit pas le pays)
    if (pts.size === 1) { moved = 0; downOn = e.button === 0 ? e.target.closest('[data-c]')?.dataset.c || null : null; } else downOn = null; });
  map.addEventListener('pointermove', e => { const p = pts.get(e.pointerId);
    if (!p) { if (e.pointerType === 'mouse') { byFocus = false; hover(e.target.closest('[data-c]'), e); } return; }
    const dx = e.clientX - p[0], dy = e.clientY - p[1]; pts.set(e.pointerId, [e.clientX, e.clientY]);
    if (pts.size === 1) { moved += Math.abs(dx) + Math.abs(dy); if (moved > 4) { map.classList.add('drag'); hover(null); }
      const u = unit(); mapV.cx -= dx * u; mapV.cy -= dy * u; mapApply(); return; }
    const [a, b] = [...pts.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]), r = map.getBoundingClientRect();
    if (pinch) zoomAt((a[0] + b[0]) / 2 - r.left, (a[1] + b[1]) / 2 - r.top, d / pinch);
    pinch = d; moved = Infinity; });
  const up = e => { if (!pts.delete(e.pointerId)) return; pinch = 0;
    if (!pts.size) { map.classList.remove('drag'); if (e.type === 'pointerup' && moved <= 4 && downOn) mapPick(downOn, true); } };
  map.addEventListener('pointerup', up); map.addEventListener('pointercancel', up);
  map.addEventListener('pointerleave', () => hover(null));
  // clavier : pays au focus mis en avant (bulle à son centre), Entrée ou Espace pour le choisir ou le retirer
  const center = n => { const r = n.getBoundingClientRect(); return { clientX: r.left + r.width / 2, clientY: r.top + r.height / 2 }; };
  let byFocus = false;  // bulle ouverte par le focus clavier (et non par la souris) : refermée quand il part
  map.addEventListener('focusin', e => { const n = e.target.closest('[data-c]'); if (n) { byFocus = true; hover(n, center(n)); } });
  map.addEventListener('focusout', () => { if (byFocus) { byFocus = false; hover(null); } });
  map.addEventListener('keydown', e => { const n = e.target.closest('[data-c]');
    if (n && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); const c = n.dataset.c; mapPick(c, true);
      el.querySelector(`[data-c="${c}"]`)?.focus(); } });  // le rendu a replacé la carte : focus rendu au pays
  mapObs = new ResizeObserver(() => mapApply()); mapObs.observe(map);
  return el;
}

function render() {
  const [, kind, id] = route().split('/'), page = { family: [F, family], repertoire: [S, repertoire], work: [W, work], composer: [C, composer], performer: [P, performer] }[kind];
  const r = !kind ? home() : kind === 'composers' && !id ? composers() : kind === 'about' && !id ? about() : kind === 'api' && !id ? api() : kind === 'map' && !id ? mapPage() : page && id in page[0] ? page[1](page[0][id]) : notFound();
  document.title = (r.title ? r.title + ' - ' : '') + 'Musica Incognita ' + T('label');
  const m = $('#main');
  const foot = [['#/about', T('common.about')], ['#/composers', T('composers')], ['#/map', T('common.map')], ['#/api', 'API'], [REPO, 'GitHub', ' target="_blank" rel="noopener"']];
  document.body.classList.toggle('p404', !!r.lost);
  if (r.fam) m.dataset.fam = r.fam; else delete m.dataset.fam;
  m.innerHTML = `<div class="w">${r.html}</div><button class="btn ic totop" id="toTop" type="button" title="${T('page.back_to_top')}" aria-label="${T('page.back_to_top')}">${UP}</button>
    <footer class="foot"><div>Made with <span class="heart" aria-label="love">♥</span> and Claude Code</div>
    <nav class="foot-nav" aria-label="${T('page.footer')}">${foot.map(([u, t, a = '']) => `<a href="${u}"${a}>${t}</a>`).join('<span aria-hidden="true">|</span>')}</nav></footer>`;
  // filtres actifs, en tête du contenu ; la recherche filtrée les dit déjà dans son sous-titre
  if (kind && !r.lost && anyFilter()) { const t = `<div class="filt">${T('filters.active')} - ${filterNames().join(' · ')} · <a href="#" id="clearf">${T('filters.clear')}</a></div>`;
    if ($('.pg')) $('.pg').insertAdjacentHTML('afterbegin', t); else ($('.ph-line') || $('.ph')).insertAdjacentHTML('afterend', t); }
  pgSize.disconnect(); ['header', '.ph-t', '#main .ph', '#main .foot'].map(x => $(x)).filter(Boolean).forEach(e => pgSize.observe(e));
  fixLinks(m); onScroll(); pillObs.disconnect(); $$('ul.inl[data-rows]', m).forEach(u => pillObs.observe(u)); if (kind === 'map' && !r.lost) mountMap();
  // page en cours : annoncée aux lecteurs d'écran, sans mise en valeur
  for (const [b, k] of [['#people', 'composers'], ['#mapbtn', 'map']]) if (kind === k && !r.lost) $(b).setAttribute('aria-current', 'page'); else $(b).removeAttribute('aria-current'); paintSort();
}
const smooth = () => ({ top: 0, behavior: still() ? 'auto' : 'smooth' });
function onScroll() { $('#toTop').classList.toggle('show', scrollY > innerHeight / 2); heroState(); }
addEventListener('scroll', onScroll, { passive: true });
$('#main').addEventListener('click', e => { if (e.target.closest('#heroTgl')) heroClick();
  if (e.target.closest('#toTop')) { focusPage(); scrollTo(smooth()); }
  if (e.target.closest('#clearf')) { e.preventDefault(); $('#reset').click(); } const tab = e.target.closest('#homeby button'), sort = e.target.closest('#homesort'); if (!tab && !sort) return;
  if (sort) homeSort[homeBy] = otherSort(); else homeBy = tab.dataset.v;
  paintTiles(); paintSort(); if (sort) $('#homesort').focus({ preventScroll: true }); });

// ---------- filtres ----------
function paintFilters() {
  multis.forEach(m => m.paint());
  $$('#fLen input').forEach(i => { i.checked = st.len.includes(i.value); }); $('#fStart').checked = !!st.start; $('#fWomen').checked = !!st.women;
  const n = Object.values(st).reduce((k, v) => k + v.length, 0), b = $('.badge'); b.textContent = n || ''; $('#menu').setAttribute('aria-label', T('common.filters') + (n ? ` (${n})` : ''));
  $('#foldLen .fold-n').textContent = st.len.length || ''; $('#foldRepertoire .fold-n').textContent = st.repertoire.length || ''; paintTree(); 
  const cnt = (c, skip, ok) => { const k = DB.works.filter(w => pass(w, skip) && ok(w)).length, e = $(`[data-c=${c}]`); e.textContent = k; e.parentNode.classList.toggle('dim', !k); };
  for (const k in LEN) cnt(k, 'len', LEN[k]); cnt('start', 'start', w => w.start); cnt('women', 'women', w => C[w.composer].comp === 'f');
}
// arbre des répertoires, rangés par formation : une formation cochée = tous les siens ; celui de la page en cours est en gras, sa formation dépliée
const tree = $('#tree');
function paintTree() {
  const [, kind, id] = route().split('/'), cur = kind === 'repertoire' ? id : kind === 'work' ? W[id]?.sub : '', curFam = kind === 'family' ? id : S[cur]?.family;
  const open = new Set($$('details[open]', tree).map(d => d.dataset.f)), n = {}, focus = document.activeElement.closest?.('#tree input')?.dataset;
  DB.works.filter(w => pass(w, 'repertoire')).forEach(w => { n[w.sub] = (n[w.sub] || 0) + 1; });
  tree.innerHTML = DB.families.map(f => { const on = f.subs.filter(x => st.repertoire.includes(x)).length, tot = f.subs.reduce((k, x) => k + (n[x] || 0), 0), mixed = on && on < f.subs.length;
    return `<details data-f="${f.id}"${f.id === curFam || open.has(f.id) || mixed ? ' open' : ''} class="${tot ? '' : 'dim'}"><summary><input type="checkbox" data-family="${f.id}"${on === f.subs.length ? ' checked' : ''}${mixed ? ' data-mixed' : ''} aria-label="${esc(f.name)}"><a href="#/family/${f.id}">${sup(f.name)}</a><span class="cnt">${tot}</span></summary>
      ${f.subs.map(x => `<label class="s${x === cur ? ' cur' : ''}${n[x] ? '' : ' dim'}"><input type="checkbox" data-sub="${x}"${st.repertoire.includes(x) ? ' checked' : ''}><a href="#/repertoire/${x}">${sup(S[x].name)}</a><span class="cnt">${n[x] || 0}</span></label>`).join('')}</details>`; }).join('');
  $$('[data-mixed]', tree).forEach(i => { i.indeterminate = true; }); fixLinks(tree);
  if (focus) $(focus.sub ? `[data-sub="${focus.sub}"]` : `[data-family="${focus.family}"]`, tree).focus({ preventScroll: true });
}
tree.addEventListener('change', e => { const { sub, family: fam } = e.target.dataset, l = sub ? [sub] : F[fam].subs;
  setFilters(() => { st.repertoire = e.target.checked ? uniq([...st.repertoire, ...l]) : st.repertoire.filter(x => !l.includes(x)); }); });
function setFilters(change) {
  const was = route() !== '/' || anyFilter(); change(); opened.clear(); bands.clear();
  // seul le passage de l'accueil à la recherche filtrée crée une étape dans l'historique ; ailleurs, la page en cours est seulement réduite
  history[was ? 'replaceState' : 'pushState'](null, '', location.pathname + query(true)); paintFilters(); render(); if (route() === '/') scrollTo(0, 0);
}
$('#side').addEventListener('change', e => { if (e.target.closest('.ms, .tree')) return;
  setFilters(() => { st.len = $$('#fLen input:checked').map(i => i.value); st.start = $('#fStart').checked ? '1' : ''; st.women = $('#fWomen').checked ? '1' : ''; }); });
const clearFilters = () => { Object.assign(st, { country: [], era: [], len: [], repertoire: [], start: '', women: '' }); multis.forEach(m => m.clear()); };
$('#reset').onclick = () => setFilters(clearFilters);
// liste à choix multiples avec recherche et nombre d'œuvres, comme sur le site principal (pays, époques).
// values() : choix dans l'ordre ; of(w) : choix d'une œuvre ; html(v) : libellé ; chip(v) : libellé de la pastille ; text(v) : texte cherché
function multi(key, { values, of, text, html, chip = html }) {
  const box = $('#ms' + key[0].toUpperCase() + key.slice(1)), inp = $('input', box), list = $('.dd', box), sel = $('.sel', box);
  const open = on => { box.classList.toggle('open', on); inp.setAttribute('aria-expanded', on); };
  function paint() {
    const n = {}; DB.works.filter(w => pass(w, key)).forEach(w => { n[of(w)] = (n[of(w)] || 0) + 1; });
    const v = norm(inp.value), l = values().filter(x => (' ' + norm(text(x))).includes(' ' + v));
    list.innerHTML = l.map(x => `<label><input type="checkbox" data-v="${x}"${st[key].includes(x) ? ' checked' : ''}><span>${html(x)}</span><span class="cnt">${n[x] || 0}</span></label>`).join('') || `<div class="none">${T('common.no_results')}</div>`;
    sel.innerHTML = st[key].map(x => `<span title="${esc(text(x))}"><span>${chip(x)}</span><button type="button" data-v="${x}" title="${T('filters.remove')}" aria-label="${T('filters.remove')} : ${esc(text(x))}">×</button></span>`).join('');
  }
  // la liste est redessinée à chaque choix : le focus du clavier revient sur la même case
  function toggle(x) {
    const kb = list.contains(document.activeElement), chips = sel.contains(document.activeElement); inp.value = '';
    setFilters(() => { st[key] = st[key].includes(x) ? st[key].filter(k => k !== x) : [...st[key], x]; });
    if (kb) $(`[data-v="${x}"]`, list).focus(); else if (chips) $('button', sel)?.focus();
  }
  ['focus', 'click'].forEach(t => inp.addEventListener(t, () => open(true)));
  inp.addEventListener('input', () => { open(true); paint(); });
  box.addEventListener('keydown', e => {
    if (e.key === 'Escape' && box.classList.contains('open')) { e.stopPropagation(); inp.focus(); open(false); }
    // Entrée coche le premier choix trouvé par la saisie
    else if (e.key === 'Enter' && e.target === inp) { const f = inp.value.trim() && $('input', list); if (f) toggle(f.dataset.v); else open(true); } });
  list.addEventListener('mousedown', e => e.preventDefault());
  list.addEventListener('click', e => { const l = e.target.closest('label'); if (l) { e.preventDefault(); toggle($('input', l).dataset.v); } });
  sel.addEventListener('click', e => { const x = e.target.closest('button')?.dataset.v; if (x) toggle(x); });
  ['click', 'focusin'].forEach(t => document.addEventListener(t, e => { if (!box.classList.contains('open') || !e.target.isConnected || box.contains(e.target)) return;
    open(false); if (inp.value) { inp.value = ''; paint(); } }));
  return { paint, clear: () => { inp.value = ''; } };
}
const multis = [
  multi('country', { values: () => uniq(DB.composers.map(c => c.country)).sort((a, b) => country(a).localeCompare(country(b), LOCALE)), of: w => C[w.composer].country, text: country, html: c => `${flag(c)} ${esc(country(c))}` }),
  multi('era', { values: () => ERAS, of: w => S[w.sub].era, text: e => `${T('era.' + e)} ${eraYears(e)}`, html: e => `${sup(T('era.' + e))} <small>(${eraYears(e)})</small>`, chip: e => sup(T('era.' + e)) })];
function side(on) { const was = document.body.classList.contains('nav'); document.body.classList.toggle('nav', on); $('#menu').setAttribute('aria-expanded', on); $('header').inert = $('#main').inert = on; if (on) $('#close').focus(); else if (was) $('#menu').focus(); }
// ordinateur : colonne repliée en un rail qui ne garde que son bouton ; choix mémorisé, partagé avec le site principal (mi-side)
function rail(off) { document.body.classList.toggle('side-off', off); const b = $('#burger'); b.setAttribute('aria-expanded', !off);
  b.dataset.i18nTitle = off ? 'side.show_filters' : 'side.hide_filters'; b.title = T(b.dataset.i18nTitle); }
$('#burger').onclick = () => { const off = !document.body.classList.contains('side-off'); rail(off); store.set('mi-side', off ? 'off' : 'on'); };
$('#menu').onclick = () => side(true); $('#close').onclick = () => side(false);
matchMedia('(max-width:800px)').addEventListener('change', () => side(false));
// au hasard et nom du site : filtres réinitialisés, comme sur le site principal
$('#brand').addEventListener('click', clearFilters);
$('#rnd').onclick = () => { clearFilters(); const l = DB.works.filter(w => route() !== '/work/' + w.id); go('#/work/' + l[Math.floor(Math.random() * l.length)].id); };

// ---------- recherche ----------
// chaque mot saisi doit commencer un mot du nom (« d 960 » n'est pas « Dmitri… 1960 ») ; ponctuation et accents ignorés (« k 626 », « K. 626 », « k626 »)
const norm = s => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/œ/g, 'oe').replace(/ø/g, 'o').replace(/ł/g, 'l').replace(/[^a-z0-9]+/g, ' ').trim();
let IDX = [], sel = 0;
function buildIdx() {
  const item = (kind, x, name, meta, more = '', bold = false) => { const k = norm(`${name} ${more}`), l = sup(name); // s : la suite du nom sans espaces à partir de chaque mot (« saintsaens », « k626 », « d960 »)
    const p = k.split(' '); return { h: toPath(`#/${kind}/${x.id}`), k, s: p.map((_, i) => p.slice(i).join('')), n: norm(name), l: `${bold ? `<b>${l}</b>` : l}${meta ? ` <span class="meta">· ${meta}</span>` : ''}` }; };
  // toujours dans cet ordre, du plus large au plus précis, comme sur le site principal (familles, sous-genres, artistes)
  IDX = [['families', DB.families.map(f => item('family', f, f.name, '', '', true))],
    ['repertoires', DB.repertoires.map(s => item('repertoire', s, s.name, sup(F[s.family].name), '', true))],
    ['composers', DB.composers.map(c => item('composer', c, c.name, life(c), c.alias))],
    ['works', DB.works.map(w => item('work', w, w.title, esc(C[w.composer].name) + (w.cat ? ', ' + cat(w) : ''), `${w.cat} ${C[w.composer].name} ${C[w.composer].alias} ${w.src} ${w.y}`))],
    ['performers', DB.performers.map(p => item('performer', p, p.name, ''))]];
}
const box = $('#sugg'), q = $('#q'), opts = () => $$('a[href]', box);
function closeSugg() { box.classList.remove('open'); box.innerHTML = ''; q.setAttribute('aria-expanded', 'false'); q.removeAttribute('aria-activedescendant'); }
function pick(i) { const l = opts(); sel = (i + l.length) % l.length; l.forEach((a, j) => { a.classList.toggle('on', j === sel); a.setAttribute('aria-selected', j === sel); });
  q.setAttribute('aria-activedescendant', l[sel].id); l[sel].scrollIntoView({ block: 'nearest' }); if (!sel) box.scrollTop = 0; }
q.addEventListener('input', () => { const v = norm(q.value), t = v.split(' '), tight = v.replace(/ /g, ''); if (v.length < 2) return closeSugg();
  const hit = x => t.every(m => (' ' + x.k).includes(' ' + m)) || x.s.some(y => y.startsWith(tight));
  // dans un groupe : les noms qui commencent par la saisie d'abord, puis les plus courts (œuvres : ordre de la base). Entrée ouvre le nom exact s'il existe, sinon le premier
  let exact = -1;
  let n = 0; box.innerHTML = IDX.map(([g, l]) => { const r = l.filter(hit).sort((a, b) => !a.n.startsWith(v) - !b.n.startsWith(v) || (g === 'works' ? 0 : a.n.length - b.n.length));
    return r.length ? `<div role="group" class="sg-${g}" aria-labelledby="g-${g}"><div class="gt" id="g-${g}">${T(g)}</div>${r.map(x => { if (exact < 0 && x.n === v) exact = n; return `<a role="option" tabindex="-1" id="o-${n++}" href="${x.h}">${x.l}</a>`; }).join('')}</div>` : ''; }).join('') || `<a class="meta">${T('common.no_results')}</a>`;
  box.classList.add('open'); q.setAttribute('aria-expanded', 'true'); if (n) pick(Math.max(0, exact)); else q.removeAttribute('aria-activedescendant'); });
q.addEventListener('keydown', e => { const l = opts();
  if (e.key === 'Escape') { closeSugg(); q.value = ''; q.blur(); }
  else if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && l.length) { e.preventDefault(); pick(sel + (e.key === 'ArrowDown' ? 1 : -1)); }
  else if (e.key === 'Enter' && l.length) l[sel].click(); });
box.addEventListener('mousedown', e => e.preventDefault());  // le curseur reste dans le champ
box.addEventListener('click', e => { if (e.target.closest('a[href]')) { closeSugg(); q.value = ''; q.blur(); } });
q.addEventListener('blur', closeSugg);
document.addEventListener('keydown', e => {
  if (e.key === '/' && !e.target.closest('input,select')) { e.preventDefault(); q.focus(); }
  if (e.key === 'Escape') { if (document.body.classList.contains('nav')) side(false); settings(false, true); } });

// ---------- paramètres ---------- (partagés avec le site principal : mi-theme, mi-lang, mi-listen, mi-hero)
// colonne venue de la droite, sous un voile ; le reste de la page est hors d'atteinte (inert) tant qu'elle est ouverte
function settings(on, focus) {
  const m = $('#setmenu'); if (on === m.classList.contains('open')) return;
  m.classList.toggle('open', on); document.body.classList.toggle('set', on); $('#settings').setAttribute('aria-expanded', on);
  $('header').inert = $('.layout').inert = on;
  if (on) $('#setclose').focus(); else if (focus) $('#settings').focus();
}
$('#settings').onclick = () => settings(true);
$('#setclose').onclick = () => settings(false, true);
$('#ov').onclick = () => { side(false); settings(false, true); };
$('#herosw').onclick = e => { const v = e.target.closest('button')?.dataset.v; if (v && (v === 'on') !== heroOn) heroShow(v === 'on'); };
$('#langsw').innerHTML = Object.entries(BOOT.langs).map(([c, l]) => `<button type="button" data-l="${c}" lang="${c}" title="${esc(l.name)}">${c.toUpperCase()}</button>`).join('');
$('#langsw').onclick = e => { const l = e.target.closest('button')?.dataset.l; if (!l || l === LANG) return;
  loadLang(l).then(() => { LANG = l; store.set('mi-lang', l); applyLang(); if (new URLSearchParams(location.search).has('lang')) history.replaceState(null, '', location.pathname + query(anyFilter())); render(); }, () => { /* hors ligne : la langue reste */ }); };
function paintTheme() {
  const t = document.documentElement.dataset.theme || 'auto', m = $$('meta[name="theme-color"]'); press('#themesw', t);
  m.forEach(x => { x.dataset.c ??= x.content; }); m.forEach((x, i) => { x.content = m[t === 'light' ? 0 : t === 'dark' ? 1 : i].dataset.c; });
}
$('#themesw').onclick = e => { const v = e.target.closest('button')?.dataset.t; if (!v) return;
  if (v === 'auto') { delete document.documentElement.dataset.theme; store.del('mi-theme'); } else { document.documentElement.dataset.theme = v; store.set('mi-theme', v); }
  paintTheme(); };
$('#listensel').onchange = e => { e.target.value ? store.set('mi-listen', e.target.value) : store.del('mi-listen'); paintListen(); };
// hauteurs mesurées (en-tête, titre, bandeau, pied), écrites en variables dans la feuille #dyn, comme sur le site principal : bandeaux collés sous
// l'en-tête sur mobile, hauteur de la colonne d'informations sur ordinateur
const DYN = document.head.appendChild(Object.assign(document.createElement('style'), { id: 'dyn' }));
const pgSize = new ResizeObserver(() => { const h = s => $(s)?.getBoundingClientRect().height || 0;
  DYN.textContent = `:root{--top-h:${h('header')}px;--title-h:${h('.ph-t')}px;--band-h:${h('#main .ph') + h('#main .ph-line')}px;--foot-h:${h('#main .foot') + parseFloat(getComputedStyle($('#main')).paddingBottom)}px}`; });
press('#herosw', heroOn ? 'on' : 'off');
readFilters(); applyLang(); rail(store.get('mi-side') === 'off'); paintTheme(); fixLinks(document); render();
