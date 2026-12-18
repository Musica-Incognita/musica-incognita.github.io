// Application commune aux deux sites : le site principal et le site classique (/classical/). common.py met à la suite ce fichier,
// puis celui du site (main.js ou classical.js : données, pages, filtres propres), puis start().
// isClassical choisit les quelques différences. Chaque site fournit :
//   DB, F (familles), S (sous-genres ou répertoires), nameData() : noms des données dans la langue ;
//   st (filtres, par paramètre de l'adresse), KNOWN (valeurs admises), pass(), fillSelects(), subCounts(), filterTxt(), resetLimits() ;
//   pageOf() : la page d'une route { html, title, fam, stay, roll, lost } ; afterRender() : ce qui la rend active ; randomPage() ;
//   buildIdx(), findRows() : recherche ; MAP_STEPS, MAP_TITLE(), nArt(), mapCounts() : carte.
const BOOT = window.MI_BOOT, LANGS = Object.keys(BOOT.langs), isClassical = BOOT.classical;
const REPO = 'https://github.com/Musica-Incognita/musica-incognita.github.io';
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const uniq = l => [...new Set(l)];
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
// tables par identifiant, sans prototype : un identifiant venu de l'adresse (« constructor », « __proto__ »…) ne
// tombe jamais sur une propriété héritée d'Object
const byId = l => Object.assign(Object.create(null), Object.fromEntries(l.map(x => [x.id, x])));

// ---------- langues ----------
// Une langue = src/i18n/<code>.json (textes de l'interface, par clé) + data/i18n/<code>.json (noms des familles,
// sous-genres, pays et classements ; le français des données vient des seeds), et de même dans classical/. build.py les réunit dans
// assets/i18n/<code>.js (window.MI_I18N[code], clés manquantes complétées par la langue par défaut). Le script de
// démarrage de la page (src/lang.js) choisit la langue et ne charge que la sienne ; les autres le sont au changement.
const store = { get: k => { try { return localStorage.getItem(k); } catch (e) { return null; } },
  set: (k, v) => { try { localStorage.setItem(k, v); } catch (e) { /* stockage indisponible (cadre isolé) */ } },
  del: k => { try { localStorage.removeItem(k); } catch (e) { /* idem */ } } };
// services d'écoute : simples liens de recherche « artiste album » (aucune donnée échangée avec eux) ; ordre du menu,
// Tidal en tête (choix de l'utilisateur). Un site ne peut pas savoir à quel service on est connecté : le service est
// choisi au premier clic sur « Écouter » et mémorisé (mi-listen), modifiable dans le menu « Paramètres »
const SERVICES = [['tidal', 'Tidal', 'https://listen.tidal.com/search?q='], ['spotify', 'Spotify', 'https://open.spotify.com/search/'],
  ['youtube', 'YouTube Music', 'https://music.youtube.com/search?q='], ['apple', 'Apple Music', 'https://music.apple.com/search?term='],
  ['amazon', 'Amazon Music', 'https://music.amazon.com/search/'], ['deezer', 'Deezer', 'https://www.deezer.com/search/']];
const service = () => SERVICES.find(s => s[0] === store.get('mi-listen'));
let LANG = BOOT.lang, PACK, LOCALE, PLURAL;
// T('clé', { n, … }) : texte de la langue courante ; {nom} remplacé par la variable (nombres au format de la langue) ;
// texte au pluriel = objet par catégorie CLDR (one, few, many, other…), choisie d'après n
const num = n => n.toLocaleString(LOCALE);
function T(k, v) {
  let t = PACK.ui[k];
  if (t == null) return k;  // clé inconnue : visible telle quelle (check.py vérifie qu'aucune ne manque)
  // pluriel sans nombre (appel sans variables) : forme « other », plutôt qu'une erreur qui bloquerait la page
  if (typeof t === 'object') t = (typeof v?.n === 'number' ? t[PLURAL.select(v.n)] : null) ?? t.other;
  return v ? t.replace(/\{(\w+)\}/g, (m, x) => x in v ? (typeof v[x] === 'number' ? num(v[x]) : v[x]) : m) : t;
}
// listes « a, b et c » / « a, b ou c » selon la langue
const andList = l => new Intl.ListFormat(LOCALE, { type: 'conjunction' }).format(l);
const orList = l => new Intl.ListFormat(LOCALE, { type: 'disjunction' }).format(l);
// choix en cours d'un groupe de boutons : valeur en data-v, data-t (thème) ou data-l (langue)
const press = (box, v) => $$(box + ' button').forEach(b => { const on = (b.dataset.v ?? b.dataset.t ?? b.dataset.l) === v; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); });
function applyLang() {
  PACK = window.MI_I18N[LANG]; LOCALE = PACK.locale; PLURAL = new Intl.PluralRules(LOCALE);
  nameData(PACK.data);
  document.documentElement.lang = LANG;
  // textes fixes de la page : data-i18n (texte), data-i18n-placeholder, data-i18n-title, data-i18n-aria-label
  $$('[data-i18n]').forEach(e => { e.textContent = T(e.dataset.i18n); });
  [['placeholder', 'i18nPlaceholder'], ['title', 'i18nTitle'], ['aria-label', 'i18nAriaLabel']].forEach(([a, d]) =>
    $$(`[data-i18n-${a}]`).forEach(e => e.setAttribute(a, T(e.dataset[d]))));
  // numéro de version (site_version() dans build.py), le même pour les deux sites, dans le menu « Paramètres »
  const v = BOOT.version;
  $('#setver').textContent = v ? T('header.version', { v }) : '';
  // service d'écoute : « Au choix » (menu à chaque fois) ou un service
  $('#listensel').innerHTML = `<option value="">${T('listen.ask')}</option>` + SERVICES.map(([id, n]) => `<option value="${id}">${n}</option>`).join('');
  $('#listensel').value = service()?.[0] || '';
  press('#langsw', LANG);
}
// sélecteur de langue : un bouton par langue (code), nom de la langue dans sa propre langue au survol
$('#langsw').innerHTML = LANGS.map(l => `<button type="button" data-l="${l}" lang="${l}" title="${esc(BOOT.langs[l].name)}">${l.toUpperCase()}</button>`).join('');
// autre langue : son fichier est chargé la première fois (une seule requête par langue)
const loadLang = l => window.MI_I18N[l] ? Promise.resolve() : new Promise((ok, ko) => {
  const e = document.createElement('script'); e.src = BOOT.langs[l].src; e.onload = ok; e.onerror = ko; document.head.append(e); });
const setFam = (el, id) => { if (id) el.dataset.fam = id; else delete el.dataset.fam; };
// lettres sans forme décomposée, écrites comme on les tape (« Fazıl » -> « fazil », « Lindstrøm » -> « lindstrom »)
const PLAIN = { ı: 'i', ø: 'o', ł: 'l', đ: 'd', ð: 'd', œ: 'oe', æ: 'ae', ß: 'ss' };
const norm = s => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[ıøłđðœæß]/g, c => PLAIN[c]);
// nom d'une famille, d'un sous-genre, d'une époque, en HTML ; site classique : « XIXe siècle » avec son e en exposant
const sup = s => isClassical ? esc(s).replace(/\b([XVI]+)e siècle/g, '$1<sup>e</sup> siècle') : esc(s);
const flag = c => c && c.length === 2 && /^[A-Z]{2}$/.test(c) && c !== 'XW' ? String.fromCodePoint(...[...c].map(x => 127397 + x.charCodeAt(0))) : '';
let REGIONS, REGIONS_LANG;  // site classique : noms des pays donnés par le navigateur
const country = c => { if (!isClassical) return PACK.data.countries[c] || DB.countries[c] || c;
  if (REGIONS_LANG !== LOCALE) { REGIONS = new Intl.DisplayNames([LOCALE], { type: 'region' }); REGIONS_LANG = LOCALE; }
  return REGIONS.of(c); };
// drapeaux : emoji dessinés par la police intégrée « Twemoji Country Flags » (variable --flag), pour qu'ils s'affichent
// aussi sous Windows et sous Linux sans police emoji. Renvoie du HTML.
const flagOf = c => flag(c) ? `<span class="flag" aria-hidden="true">${flag(c)}</span>` : '';
// nom du pays précédé de son drapeau (HTML)
const countryF = c => (flag(c) ? flagOf(c) + '\u00a0' : '') + esc(country(c));

// ---------- icônes ----------
// icône au trait ; w : épaisseur
const ic = (p, w = 2.2) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${p}</svg>`;
// symboles de composition dessinés en SVG (les glyphes ♀ ♂ ⚲ s'alignent différemment selon les polices)
const ICO = (() => { const F = (x, c) => `<g stroke="${c}"><circle cx="${x + 6}" cy="6" r="4"/><path d="M${x + 6} 10v5.2M${x + 3.4} 12.7h5.2"/></g>`,
    M = (x, c) => `<g stroke="${c}"><circle cx="${x + 5.5}" cy="10" r="4"/><path d="M${x + 8.4} 7.1l4.6-4.6M${x + 9} 2.5h4v4"/></g>`,
    svg = (w, b) => `<svg viewBox="0 0 ${w} 16" width="${w / 16}em" height="1em" fill="none" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${b}</svg>`;
  return { f: svg(12, F(0, 'var(--comp-f)')), m: svg(14, M(0, 'var(--comp-m)')), fx: svg(29, F(0, 'var(--comp-f)') + M(14.5, 'var(--comp-m)')),
    nb: svg(12, `<g stroke="var(--comp-nb)"><circle cx="6" cy="6" r="4"/><path d="M6 10v5.2"/></g>`),
    u: svg(12, `<g stroke="var(--comp-u)"><path d="M3 5.2a3 3 0 1 1 4.2 2.7C6.4 8.3 6 8.9 6 9.8v1"/><path d="M6 14.2v.1"/></g>`) }; })();
// liens de recherche (pas de lecture ni d'identifiant de plateforme : la recherche est pré-remplie avec artiste + album)
// icônes du bouton « Copier » : deux feuilles superposées ; coche après copie ; croix en cas d'échec
const ICO_COPY = ic('<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1"/>');
const ICO_OK = ic('<path d="M5 12.5 10 17.5 19 7"/>'), ICO_FAIL = ic('<path d="M6 6l12 12M18 6 6 18"/>');
const ICO_PLAY = ic('<path d="M7 4.5v15l12-7.5z"/>');
const ICO_UP = ic('<path d="M12 19V5M5.5 11.5 12 5l6.5 6.5"/>');

// ---------- adresses ----------
// Le code raisonne sur des routes « #/artist/<id> » ; l'adresse visible est un vrai chemin (/artist/<id>/, une page HTML générée
// par build.py pour l'aperçu des liens partagés) et la navigation interne passe par l'historique, sans rechargement.
// Le site est toujours servi en http (GitHub Pages, ou python3 scripts/make.py serve en local), jamais en file://.
// BOOT.base : '' ou '/classical', en tête de toutes les adresses du site.
const toPath = r => BOOT.base + r.replace(/^#/, '').replace(/\/?$/, '/');                                        // #/artist/x -> /artist/x/
const toRoute = p => '#' + (p.slice(BOOT.base.length).replace(/index\.html$/, '').replace(/\/+$/, '') || '/');                             // /artist/x/ -> #/artist/x
const route = () => toRoute(location.pathname);
// ouvre une route (#/artist/x ou /artist/x/) ; replace : remplace l'entrée d'historique au lieu d'en ajouter une ;
// from : provenance (celle de la page affichée par défaut)
function go(r, replace, from = isClassical ? null : pageFrom()) {
  r = r.startsWith('#') ? r : toRoute(r);
  // le classement s'ouvre à sa première page ; Précédent et Suivant rendent la page quittée (readFilters)
  if (!isClassical) chartPage = 0;
  const u = toPath(r) + location.search.replace(/([?&])page=[^&]*&?/, '$1').replace(/[?&]$/, '');
  if (replace) history.replaceState({ from }, '', u); else if (location.pathname + location.search !== u) history.pushState({ from }, '', u);
  drawer(false); render(); if (!replace) { window.scrollTo(0, 0); focusPage(); }
}
// liens internes écrits #/… dans le code : vrais chemins (copier le lien, nouvel onglet, robots)
// dernière tuile de l'accueil : un gros bouton vers l'accueil de l'autre site, avec son nom et ses quatre chiffres (PACK.other, écrits par build.py).
// Pas de lien direct vers ses familles : on changerait de site sans s'en rendre compte
const OTHER_ICO = isClassical ? '<circle cx="12" cy="12" r="9.5"/><circle cx="12" cy="12" r="3.2"/><circle cx="12" cy="12" r=".9" fill="currentColor" stroke="none"/><path d="M5.8 12A6.2 6.2 0 0 1 12 5.8M18.2 12a6.2 6.2 0 0 1-6.2 6.2"/>'
  : '<path d="M376 415C374 427 376 428 382 434C398 449 419 470 438 491C522 583 572 702 572 815C572 902 548 988 507 1048C492 1070 466 1098 455 1098C441 1098 410 1072 390 1050C316 968 292 843 292 739C292 681 299 616 306 575C308 563 309 561 297 551C233 498 164 437 112 373C43 287 0 194 0 87C0 -87 119 -252 364 -252C387 -252 413 -250 433 -246C444 -244 446 -243 448 -255C460 -322 475 -409 475 -456C475 -604 375 -622 316 -622C262 -622 236 -606 236 -593C236 -586 245 -583 268 -576C299 -567 335 -540 335 -482C335 -427 300 -380 239 -380C172 -380 132 -433 132 -495C132 -560 171 -658 322 -658C389 -658 519 -628 519 -458C519 -401 501 -306 490 -244C488 -232 489 -233 503 -227C604 -187 671 -102 671 11C671 139 577 252 430 252C404 252 404 252 401 270ZM470 943C503 943 530 916 530 861C530 792 497 728 419 650C403 634 379 611 356 591C349 585 345 586 343 599C339 625 337 659 337 691C337 847 409 943 470 943ZM361 262C364 243 364 244 346 238C258 208 201 129 201 44C201 -46 248 -110 316 -133C324 -136 336 -139 343 -139C351 -139 355 -134 355 -128C355 -121 347 -118 340 -115C298 -97 268 -54 268 -8C268 49 307 92 368 109C384 113 386 112 388 101L438 -197C440 -208 439 -208 424 -211C408 -214 388 -216 368 -216C193 -216 80 -119 80 20C80 79 90 158 173 252C233 319 279 356 326 394C336 402 338 401 340 390ZM430 103C428 115 429 118 441 117C522 110 589 42 589 -46C589 -109 551 -160 495 -188C483 -194 481 -194 479 -182Z" transform="translate(7.91 14.68) scale(0.0122 -0.0122)" fill="currentColor" stroke="none"/>';
function otherTile() {
  return `<div class="portal other"><h4><a href="${isClassical ? '/' : '/classical/'}"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${OTHER_ICO}</svg><b>${T('home.other')}</b><i><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg></i>
    <span class="o-figs">${PACK.other.map(([n, what]) => `<span><strong>${num(n)}</strong> ${what}</span>`).join('')}</span></a></h4></div>`;
}
// écran de passage vers l'autre site : à ses couleurs (.to), avec son logo, que la page d'arrivée reprend (mi-pass) et garde encore PASS_MIN ms
// une fois prête. Au départ, le logo du site quitté se retourne comme une pièce et montre l'autre au dos (.disc.flip). Vers le classique, une place vide sous le nom, où son étiquette manuscrite
// (.pass-lab) s'écrit à l'arrivée (sa police n'est chargée que là)
const PASS_MIN = 700;
// ajoute une classe et attend la fin des animations qu'elle lance sur l'élément
const played = (e, c) => { e.classList.add(c); return Promise.allSettled(e.getAnimations().map(a => a.finished)); };
function passTo(to) {
  const p = $('#pass'), own = p.cloneNode(true), undo = () => { clearTimeout(late); p.replaceWith(own); };
  try { sessionStorage.setItem('mi-pass', 1); } catch (e) { /* stockage bloqué : écran au départ seulement */ }
  const disc = $('.disc', p), back = new Image(), s = $('span', p); back.alt = ''; back.src = to + 'assets/logo.svg'; disc.append(back);
  if (isClassical) s.remove(); p.hidden = false;
  // page rendue telle quelle par Précédent, ou autre site injoignable : l'écran s'en va
  const late = setTimeout(() => { undo(); try { sessionStorage.removeItem('mi-pass'); } catch (e) { /* stockage bloqué */ } }, 15000);
  addEventListener('pageshow', e => { if (e.persisted) undo(); }, { once: true });
  Promise.all([played(p, 'to'), back.decode().catch(() => {})]).then(() => played(disc, 'flip')).then(() => { location.href = to; });
}
function passEnd() {
  const p = $('#pass'), lab = $('.pass-lab', p); if (p.hidden) return;
  const wait = ms => new Promise(ok => setTimeout(ok, ms));
  // l'étiquette attend sa police, deux secondes au plus
  (lab ? Promise.race([document.fonts.load(getComputedStyle(lab).font).catch(() => {}), wait(2000)]).then(() => played(lab, 'on')) : Promise.resolve())
    .then(() => wait(PASS_MIN)).then(() => played(p, 'end')).then(() => { p.hidden = true; p.classList.remove('end'); });
}
const fixLinks = root => $$('a[href^="#/"]', root).forEach(a => a.setAttribute('href', toPath(a.getAttribute('href'))));

// ---------- filtres ----------
// lus dans l'adresse au chargement et à chaque Précédent / Suivant (chaque entrée d'historique garde ses filtres) ;
// seules les valeurs connues sont gardées (lien ancien, faute de frappe, lien forgé)
function readFilters() {
  const u = new URLSearchParams(location.search);
  for (const k in st) { const v = u.get(k) || ''; st[k] = Array.isArray(st[k]) ? uniq(v.split(',')).filter(x => x && KNOWN[k](x)) : v && '1'; }
  if (!isClassical) chartPage = Math.max(0, (parseInt(u.get('page'), 10) || 1) - 1);
}
const nFilters = () => Object.values(st).reduce((n, v) => n + v.length, 0), anyFilter = () => nFilters() > 0;
const resetFilters = () => { for (const k in st) st[k] = Array.isArray(st[k]) ? [] : ''; resetLimits(); };
// ?lang= reste dans l'adresse s'il y était (lien partagé dans une langue), à jour si l'on change de langue
function saveUrl() {
  const u = new URLSearchParams(); if (new URLSearchParams(location.search).has('lang')) u.set('lang', LANG);
  for (const k in st) { const v = Array.isArray(st[k]) ? st[k].join(',') : st[k]; if (v) u.set(k, v); }
  if (!isClassical && chartPage && route() === '#/ranking') u.set('page', chartPage + 1);
  // virgules gardées telles quelles (comp=f,fx plutôt que comp=f%2Cfx) : liens partagés lisibles
  const q = u.toString().replace(/%2C/g, ','); try { history.replaceState(history.state, '', location.pathname + (q ? '?' + q : '') + location.hash); } catch (e) { /* cadre isolé : l'URL ne peut pas être modifiée */ }
}
// changement de filtre : la page en cours est réduite. Site classique : l'accueil devient la recherche filtrée, une étape de l'historique
function setFilters(change) {
  const home = isClassical && route() === '#/' && !anyFilter(); change(); resetLimits();
  if (home && anyFilter()) { history.pushState(history.state, '', location.href); window.scrollTo(0, 0); }
  render();
}
// arbre des sous-genres (ou répertoires) par famille : une famille cochée = tous les siens ; celui de la page en cours est en gras, sa famille dépliée
const SUB = isClassical ? 'repertoire' : 'subgenre';
function tree() {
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
  // arbre redessiné : la case cochée au clavier retrouve le focus
  if (focus) $(focus.sub ? `#tree [data-sub="${focus.sub}"]` : `#tree [data-fam="${focus.fam}"]`).focus({ preventScroll: true });
}
$('#tree').addEventListener('change', e => { const i = e.target, l = i.dataset.sub ? [i.dataset.sub] : F[i.dataset.fam].subs;
  setFilters(() => { st[SUB] = st[SUB].filter(x => !l.includes(x)).concat(i.checked ? l : []); }); });
// liste déroulante avec recherche et cases à cocher ; label : texte d'un choix (cherché, infobulle), pre : HTML placé devant (drapeau),
// html : HTML du choix dans la liste, chip : dans sa pastille
function multi(sel, key, values, counts, { label, pre = () => '', html = v => `${pre(v) ? pre(v) + '\u00a0' : ''}${esc(label(v))}`, chip = html }) {
  const box = $(sel), inp = $('input', box), dd = $('.dd', box), chips = $('.sel', box);
  const q = norm(inp.value.trim());
  const shown = values.filter(v => !q || norm(label(v)).split(/[\s'’-]+/).some(w => w.startsWith(q)) || norm(label(v)).startsWith(q));
  dd.innerHTML = shown.map(v => `<label><input type="checkbox" data-v="${esc(v)}" ${st[key].includes(v) ? 'checked' : ''}> ${html(v)}<span>${counts[v] || 0}</span></label>`).join('') || `<div class="none">${T('common.no_results')}</div>`;
  chips.innerHTML = st[key].map(v => `<span title="${esc(label(v))}"><span>${chip(v)}</span><button type="button" data-v="${esc(v)}" title="${T('filters.remove')}" aria-label="${T('filters.remove')} : ${esc(label(v))}">×</button></span>`).join('');
  if (box.dataset.init) return;
  box.dataset.init = 1;
  // render() reconstruit la liste et les pastilles : le focus du clavier revient sur la même case (la liste reste ouverte), ou sur la pastille suivante
  const toggle = v => { const kb = dd.contains(document.activeElement), chip = chips.contains(document.activeElement);
    setFilters(() => { st[key] = st[key].includes(v) ? st[key].filter(x => x !== v) : st[key].concat(v); });
    if (kb) ($(`input[data-v="${CSS.escape(v)}"]`, dd) || inp).focus(); else if (chip) $('button', chips)?.focus(); };
  const show = b => { box.classList.toggle('open', b); inp.setAttribute('aria-expanded', b); };
  inp.addEventListener('focus', () => show(true));
  inp.addEventListener('click', () => show(true));
  inp.addEventListener('input', () => { show(true); fillSelects(); });
  inp.addEventListener('keydown', e => { if (e.key === 'Escape' && box.classList.contains('open')) { e.stopPropagation(); show(false); }
    // Entrée coche le premier élément trouvé par la saisie ; liste fermée ou champ vide : ouvre seulement la liste
    if (e.key === 'Enter') { const f = $('input', dd);
      if (f && box.classList.contains('open') && inp.value.trim()) { toggle(f.dataset.v); inp.value = ''; fillSelects(); } else show(true); } });
  dd.addEventListener('mousedown', e => e.preventDefault());
  dd.addEventListener('click', e => { const c = e.target.closest('label'); if (!c) return; e.preventDefault(); e.stopPropagation();
    if (inp.value) inp.value = ''; toggle($('input', c).dataset.v); });
  dd.addEventListener('keydown', e => { if (e.key === 'Escape') { e.stopPropagation(); inp.focus(); show(false); } });
  chips.addEventListener('click', e => { const v = e.target.closest('button')?.dataset.v; if (v) { e.stopPropagation(); toggle(v); } });
  // clic ou focus ailleurs : liste fermée ; un élément retiré du document par render() n'est pas ailleurs
  ['click', 'focusin'].forEach(t => document.addEventListener(t, e => { if (e.target.isConnected && !box.contains(e.target)) { show(false); if (inp.value) { inp.value = ''; fillSelects(); } } }));
}

// ---------- écoute ----------
// service choisi : lien « ▶ Tidal » (pour en changer : menu « Paramètres ») ; sinon bouton « ▶ Écouter » qui ouvre le menu
const lsInner = q => { const s = service();
  return (s ? `<a class="lsgo" data-s="${s[0]}" href="${s[2]}${q}" target="_blank" rel="noopener" title="${T('listen.search_on')} ${s[1]}">${ICO_PLAY}<span>${s[1]}</span></a>`
    : `<button type="button" class="lsm" aria-haspopup="menu" aria-expanded="false" aria-controls="lsmenu" title="${T('listen.choose')}">${ICO_PLAY}<span>${T('listen.listen')}</span></button>`)
    + `<button type="button" data-copy="${esc(decodeURIComponent(q))}" title="${T('listen.copy_title')}" aria-label="${T('listen.copy')}">${ICO_COPY}</button>`; };
// q : recherche, déjà encodée pour une adresse
const listenBtn = q => `<span class="ls" data-q="${q}">${lsInner(q)}</span>`;
// liens d'écoute de la page et réglage du menu « Paramètres » redessinés après un changement de service
function paintListen() {
  $$('.ls[data-q]').forEach(e => { e.innerHTML = lsInner(e.dataset.q); });
  $('#listensel').value = service()?.[0] || '';
}
// menu des services : popover (couche supérieure, jamais coupé par un tableau défilant), placé sous le bouton par
// ancrage CSS (.anch) ; fermé par un clic ailleurs, Échap (focus rendu au bouton) ou le focus hors du menu
const lsMenu = $('#lsmenu'); let lsFrom = null, lsSkip = false;
// le bouton précédent n'est plus l'ancre du menu ; appelé aussi à l'ouverture : d'un album à l'autre, le navigateur réunit fermeture et
// réouverture en un seul événement « toggle »
const lsFree = () => { lsFrom?.classList.remove('anch'); lsFrom?.setAttribute('aria-expanded', 'false'); };
// clic sur le bouton du menu ouvert : le popover se ferme de lui-même (clic hors du menu), ce clic ne le rouvre pas
addEventListener('pointerdown', e => { lsSkip = lsMenu.matches(':popover-open') && e.target.closest('.lsm') === lsFrom; }, true);
document.addEventListener('click', e => { const b = e.target.closest('.ls .lsm'); if (!b) return;
  if (lsSkip) { lsSkip = false; return; }
  const q = b.closest('.ls').dataset.q, cur = service()?.[0];
  lsMenu.innerHTML = SERVICES.map(([id, n, u]) => `<a role="menuitem" href="${u}${q}" target="_blank" rel="noopener" data-s="${id}"${id === cur ? ' class="on"' : ''}>${n}</a>`).join('');
  lsFree(); lsFrom = b; b.classList.add('anch'); b.setAttribute('aria-expanded', 'true');
  lsMenu.showPopover();
  if (e.detail === 0) lsMenu.querySelector('a').focus(); });
lsMenu.addEventListener('toggle', e => { if (e.newState === 'closed') lsFree(); });
lsMenu.addEventListener('keydown', e => { if (e.key !== 'Escape') return;
  e.preventDefault(); lsMenu.hidePopover(); lsFrom?.isConnected && lsFrom.focus(); });
lsMenu.addEventListener('focusout', e => { if (!lsMenu.contains(e.relatedTarget) && lsMenu.matches(':popover-open')) lsMenu.hidePopover(); });
// choix d'un service : la recherche s'ouvre (lien), le service est mémorisé et les liens de la page suivent
lsMenu.addEventListener('click', e => { const s = e.target.closest('a[data-s]')?.dataset.s; if (!s) return;
  store.set('mi-listen', s);
  setTimeout(() => { lsMenu.hidePopover(); paintListen(); }, 0); });
$('#listensel').addEventListener('change', e => { e.target.value ? store.set('mi-listen', e.target.value) : store.del('mi-listen'); paintListen(); });
// bouton « Copier » : presse-papiers (avec repli execCommand si l'API est bloquée, par exemple dans un iframe)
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
// page introuvable : identifiant inconnu, ou adresse inexistante (404.html, écrite par build.py depuis le même gabarit que
// les autres pages) ; render() pose alors la classe p404 : en-tête complet, sans la colonne des filtres
const notFound = () => `<h2>${T('page.not_found')}</h2><p class="lead">${T('page.not_found_explain')}</p><p><a class="btn solid" href="#/">${T('page.back_to_home')}</a></p>`;

const ext = (u, t) => `<a href="${u}" target="_blank" rel="noopener">${t}</a>`;

// ---------- carte du monde (#/map) ----------
// Fond : assets/world.js (scripts/worldmap.py : Natural Earth, projection Equal Earth), chargé à la première visite.
// La carte est construite une fois (par langue), puis replacée dans chaque rendu : le zoom et la position restent,
// sauf quand on y vient par un lien « Carte » (en-tête, pied de page) : elle repart du monde entier (mapReset).
// Un clic sur un pays l'ajoute au filtre des pays (st.country), un second clic l'en retire ; un pays ajouté par le
// champ « Pays » de la colonne des filtres est cadré par la carte (micro-États compris).
let mapW = null, mapLang = '', mapLoading = false, mapPrev = null, mapClicked = false, mapCnt = {}, mapApply, mapZoomTo, mapRetip, mapObs;
// police chargée après coup (drapeaux) : la bulle affichée est remesurée (un seul écouteur, pour la carte en cours)
document.fonts.addEventListener('loadingdone', () => { if (mapW?.isConnected) mapRetip(); });
const mapV = { cx: null, cy: null, k: 1 }, MAP_ZOOM = 16;  // centre (unités du fond ; null : celui du monde), zoom (1 : le monde entier) et zoom maximal (quatre clics sur +)
const mapReset = () => { Object.assign(mapV, { cx: null, cy: null, k: 1 }); mapPrev = [...st.country]; };  // pays déjà choisis : pas de cadrage non plus
const mapLevel = n => MAP_STEPS.filter(x => n >= x).length;
// pays ajouté au filtre ou retiré ; sans artiste (avec les autres filtres) : rien à filtrer
function mapPick(c, fromMap) {
  if (!mapCnt[c] && !st.country.includes(c)) return;
  mapClicked = fromMap;
  setFilters(() => { st.country = st.country.includes(c) ? st.country.filter(x => x !== c) : st.country.concat(c); });
}
// pays au hasard : tiré parmi les pays qui ont des artistes avec les autres filtres, il remplace les pays choisis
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
    if (!mapLoading) { mapLoading = true; const s = document.createElement('script'); s.src = BOOT.world;  // /assets/world.js?v=<empreinte> (build.py), le même pour les deux sites
      s.onload = () => { if (route() === '#/map') render(); };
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
  el.innerHTML = `<div class="map-bar">${rnd}<div class="map-z"><button type="button" class="btn ic" data-z="2" aria-label="${T('map.zoom_in')}" title="${T('map.zoom_in')}">${ic('<path d="M12 6v12M6 12h12"/>')}</button><button type="button" class="btn ic" data-z=".5" aria-label="${T('map.zoom_out')}" title="${T('map.zoom_out')}">${ic('<path d="M6 12h12"/>')}</button><button type="button" class="btn ic" data-z="0" aria-label="${T('map.whole_world')}" title="${T('map.whole_world')}">${ic('<circle cx="12" cy="12" r="7.5"/><path d="M4.5 12h15M12 4.5c3.2 3.6 3.2 11.4 0 15M12 4.5c-3.2 3.6-3.2 11.4 0 15"/>')}</button></div></div>
   <div class="map-frame"><svg class="map" role="group" aria-label="${T('common.world_map')}"><path class="land" d="${W.land}"/>${Object.entries(W.p).map(([c, d]) => `<path data-c="${c}" d="${d}"/>`).join('')}${Object.entries(W.dots).map(([c, [x, y]]) => `<circle data-c="${c}" cx="${x}" cy="${y}"/>`).join('')}<g class="tip"><rect/><text><tspan class="flag"></tspan><tspan></tspan></text></g></svg><p class="map-hint" aria-hidden="true">${T('map.wheel_hint')}</p>
</div>
   <div class="map-leg"><b>${MAP_TITLE()}</b>${MAP_STEPS.map((x, i) => `<span class="l${i + 1}" title="${range(i)}"><i></i><small>${num(x)}${i === last ? '+' : ''}</small></span>`).join('')}</div>`;
  const svg = el.querySelector('svg.map'), tip = svg.querySelector('.tip'), [tFlag, tName] = tip.querySelectorAll('tspan');
  const size = () => { const r = svg.getBoundingClientRect(); return [r.width || 1, r.height || 1]; };
  // unités du fond par pixel : au zoom 1, le monde entier avec une marge (hors du fondu des bords)
  const base = () => { const [w, h] = size(); return Math.max(W.w / w, W.h / h) * 1.06; }, unit = () => base() / mapV.k;
  mapApply = () => { const [w, h] = size(), u = unit();
    if (mapV.cx === null) Object.assign(mapV, { cx: W.w / 2, cy: W.h / 2 });
    mapV.cx = Math.min(W.w, Math.max(0, mapV.cx)); mapV.cy = Math.min(W.h, Math.max(0, mapV.cy));
    svg.setAttribute('viewBox', `${mapV.cx - w * u / 2} ${mapV.cy - h * u / 2} ${w * u} ${h * u}`);
    svg.querySelectorAll('circle').forEach(d => d.setAttribute('r', 5 * u)); };  // points des micro-États : 5 px à tout zoom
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
  svg.addEventListener('wheel', e => {
    if (!e.ctrlKey && !e.metaKey) { hint.classList.add('show'); clearTimeout(hintT); hintT = setTimeout(() => hint.classList.remove('show'), 1200); return; }
    e.preventDefault(); hover(null); hint.classList.remove('show'); const r = svg.getBoundingClientRect();
    zoomAt(e.clientX - r.left, e.clientY - r.top, Math.exp(-e.deltaY * (e.deltaMode ? .05 : .0015))); }, { passive: false });
  // survol : pays mis en avant (contour, au premier plan) et bulle près du curseur (nom, nombre d'artistes, sélection)
  let hov = null, lastE = null;
  mapRetip = () => { if (hov && lastE) hover(hov, lastE); };
  const hover = (n, e) => {
    if (n !== hov) {
      hov?.classList.remove('hov'); hov = n;
      // au premier plan (contour entier), sauf au focus : déplacer l'élément lui ferait perdre le focus
      if (n && n.tagName === 'path' && document.activeElement !== n) svg.insertBefore(n, svg.querySelector('circle') || tip);
      // nouveau texte : Chromium en donne une mesure fausse au premier calcul, juste à l'image suivante
      if (n && e) requestAnimationFrame(() => { if (hov === n && lastE) hover(n, lastE); });
    }
    n?.classList.add('hov');  // gardé même si le rendu a réécrit les classes (clic sur le pays survolé)
    tip.classList.toggle('show', !!n);
    if (!n || !e) return;
    const c = n.dataset.c;
    tFlag.textContent = flag(c) ? flag(c) + '\u00a0' : '';
    tName.textContent = `${country(c)} · ${nArt(mapCnt[c] || 0)}${st.country.includes(c) ? ' · ' + T('map.in_filter') : ''}`;
    // bulle en pixels d'écran (groupe mis à l'échelle u), au-dessus à droite du curseur, retournée près des bords
    const css = getComputedStyle(document.documentElement), px = parseFloat(css.getPropertyValue('--s-2')), py = parseFloat(css.getPropertyValue('--s-1'));
    const t = tip.querySelector('text');
    t.setAttribute('y', 0);  // mesure depuis la ligne de base 0 : bb.y est alors la hauteur au-dessus de la ligne de base
    const bb = t.getBBox(), tw = bb.width + 2 * px, th = bb.height + 2 * py, gap = 2 * px;
    tip.querySelector('rect').setAttribute('width', tw); tip.querySelector('rect').setAttribute('height', th);
    t.setAttribute('x', px); t.setAttribute('y', py - bb.y); lastE = e;
    const r = svg.getBoundingClientRect(), [w, h] = size(), u = unit(), mx = e.clientX - r.left, my = e.clientY - r.top;
    const x = mx + gap + tw > w ? mx - gap - tw : mx + gap, y = my - gap - th < 0 ? my + gap : my - gap - th;
    tip.setAttribute('transform', `translate(${mapV.cx + (x - w / 2) * u} ${mapV.cy + (y - h / 2) * u}) scale(${u})`);
  };
  // glisser : déplacer ; deux doigts : zoomer ; clic sans déplacement : choisir le pays
  const pts = new Map(); let moved = 0, downOn = null, pinch = 0;
  // preventDefault : pas de focus au clic (réservé au clavier), pas de sélection de texte
  svg.addEventListener('pointerdown', e => { e.preventDefault(); svg.setPointerCapture(e.pointerId); pts.set(e.pointerId, [e.clientX, e.clientY]); pinch = 0;
    // clic gauche seulement (un clic droit ou du milieu ne choisit pas le pays)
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
  // clavier : pays au focus mis en avant (bulle à son centre), Entrée ou Espace pour le choisir ou le retirer
  const center = n => { const r = n.getBoundingClientRect(); return { clientX: r.left + r.width / 2, clientY: r.top + r.height / 2 }; };
  let byFocus = false;  // bulle ouverte par le focus clavier (et non par la souris) : refermée quand il part
  svg.addEventListener('focusin', e => { const n = e.target.closest('[data-c]'); if (n) { byFocus = true; hover(n, center(n)); } });
  svg.addEventListener('focusout', () => { if (byFocus) { byFocus = false; hover(null); } });
  svg.addEventListener('keydown', e => { const n = e.target.closest('[data-c]');
    if (n && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); const c = n.dataset.c; mapPick(c, true);
      el.querySelector(`[data-c="${c}"]`)?.focus(); } });  // le rendu a replacé la carte : focus rendu au pays
  mapObs = new ResizeObserver(() => mapApply()); mapObs.observe(svg);
  return el;
}

// ---------- accueil ----------
// bandeau d'accueil : déplié (tout) ou replié (chiffres seulement) ; choix mémorisé (mi-hero, absent = déplié), par le triangle du
// bandeau ou dans les paramètres. Mobile : en descendant, seuls les chiffres restent sous l'en-tête, comme s'il était replié
let heroOn = store.get('mi-hero') !== 'off';
function heroState() {
  const b = $('#heroTgl'); if (!b) return;
  const stuck = getComputedStyle($('.figs')).position === 'sticky' && $('#heroT').getBoundingClientRect().bottom <= $('header').getBoundingClientRect().bottom + 1;
  const open = heroOn && !stuck, box = open ? $('#heroT') : $('.figs'); b.setAttribute('aria-expanded', open);
  // en haut à droite de ce qui est visible : le texte, sinon les chiffres (changer de place fait perdre le focus : rendu)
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
  if (open === heroOn) heroShow(!open);  // sinon : déplié, mais le texte est plus haut que l'écran
  if (window.scrollY) window.scrollTo({ top: 0, behavior: slideOpt() ? 'smooth' : 'auto' });  // le bandeau est en haut de la page
}

// ---------- rendu ----------
// colonne d'informations (fiches artiste et sous-genre) : hauteurs du bandeau et du pied de page mesurées, écrites
// en tokens de :root dans la feuille #dyn (jamais d'attribut style) ; le CSS en tire la hauteur du bloc collant.
// Mobile : hauteurs de l'en-tête et du titre (classement, carte), sous lesquels des bandeaux restent collés
const DYN = document.head.appendChild(Object.assign(document.createElement('style'), { id: 'dyn' }));
const pgSize = new ResizeObserver(() => { const ph = $('#main .ph'), ln = $('#main .ph-line'), ft = $('#main .foot'), sub = $('.art-s') && $('#main .ph > .sub-t');
  const h = e => e ? e.getBoundingClientRect().height : 0;  // hauteurs exactes (fractions de pixel) : pas de défilement d'un pixel
  DYN.textContent = `:root{--top-h:${h($('header'))}px;--title-h:${h($('.ph-t'))}px` + ($('#main .pg') && ph && ft
    ? `;--band-h:${h(ph) + h(ln)}px;--sub-h:${h(sub)}px;--foot-h:${h(ft) + parseFloat(getComputedStyle($('#main')).paddingBottom)}px}` : '}'); });

function render() {
  // page et identifiant de l'adresse ; un identifiant mal encodé (« % » isolé) devient introuvable
  const h = route(), [, word, id] = h.match(/^#\/(\w+)\/(.+)/) || [];
  const key = id === undefined ? null : (() => { try { return decodeURIComponent(id); } catch (e) { return ''; } })();
  const { html, title, fam, stay, roll, lost = false } = pageOf(h, word, key);
  document.body.classList.toggle('p404', lost);
  // recherche filtrée : pas de bandeau, son sous-titre dit déjà les filtres ; page introuvable : rien à filtrer
  const banner = anyFilter() && h !== '#/' && !lost ? `<div class="filt">${T('filters.active')} - ${filterTxt().join(' · ')} · <a href="#" id="clearf">${T('filters.clear')}</a></div>` : '';
  setFam($('#main'), fam);
  document.title = (title ? title + ' - ' : '') + 'Musica Incognita' + (isClassical ? ' ' + T('label') : '');
  // pied de page : signature, puis liens gris vers les pages annexes et le dépôt, séparés par des barres
  const footL = [['#/about', T('common.about')], isClassical ? ['#/composers', T('composers')] : ['#/ranking', T('common.album_ranking')], ['#/map', T('common.map')], ['#/api', 'API']]
    .map(([u, t]) => `<a href="${u}">${t}</a>`).concat(ext(REPO, 'GitHub'));
  // pied hors de .w : main est une colonne dont .w s'étire, le pied reste en bas d'une page courte
  $('#main').innerHTML = '<div class="w">' + banner + html + `</div>
  <button class="btn ic totop" id="toTop" type="button" title="${T('page.back_to_top')}" aria-label="${T('page.back_to_top')}">${ICO_UP}</button>
  <footer class="foot"><div>Made with <span class="heart" aria-label="love">♥</span> and Claude Code</div>
  <nav class="foot-nav" aria-label="${T('page.footer')}">${footL.join('<span aria-hidden="true">|</span>')}</nav></footer>`;
  // en-tête de page (fil d'Ariane, titre, sous-titre) dans un bandeau teinté ; tableaux dans un cadre défilant
  const w = $('#main .w'), h2 = $(':scope>h2', w);
  // bandeau aux couleurs de l'accueil, sauf familles, sous-genres et artistes : couleur de leur famille (.fam) ; sur ces pages,
  // la recherche filtrée, « À propos » et l'API, il reste collé sous l'en-tête sur mobile (.stay)
  if (h2) { const ph = document.createElement('div'); ph.className = `ph${fam ? ' fam' : ''}${fam || stay ? ' stay' : ''}`;
    const cr = $(':scope>.crumb', w); h2.before(ph); if (cr) ph.append(cr); ph.append(h2);
    while (ph.nextElementSibling?.matches('.by,.sub-t')) ph.append(ph.nextElementSibling);  // sous-titre ; compositeur d'une œuvre
    if (fam) ph.after(Object.assign(document.createElement('div'), { className: 'ph-line' }));
    // classement et carte : sur mobile, le titre reste en haut, le sous-titre défile dessous, puis le filet se colle sous le titre
    if (roll) { const t = document.createElement('div'); t.className = 'ph-t'; ph.classList.add('roll'); ph.prepend(t); t.append(...[cr, h2].filter(Boolean));
      ph.after(Object.assign(document.createElement('div'), { className: 'ph-line rainbow' })); }
    // filtres actifs en haut de la partie centrale, juste sous le bandeau : fiche artiste, en tête de la première section
    // (ils défilent avec elle) ; sous-genre, en tête de la grille .pg ; ailleurs, après le bandeau
    const fb = w.querySelector(':scope>.filt'), pg = w.querySelector(':scope>.pg'), sec = pg && pg.querySelector('.pg-main>.art-s');
    if (fb) sec ? sec.prepend(fb) : pg ? pg.prepend(fb) : (w.querySelector(':scope>.ph-line') || ph).after(fb); }
  $$('table.wt', w).forEach(t => { const d = document.createElement('div'); d.className = 'tbl'; t.before(d); d.append(t); });
  pgSize.disconnect(); DYN.textContent = '';
  pgSize.observe($('header')); const tl = $('.ph-t'); if (tl) pgSize.observe(tl);
  if ($('.pg', w)) ['.ph', '.foot'].forEach(x => pgSize.observe($('#main ' + x)));
  const ht = $('#heroTgl'); if (ht) { ht.onclick = heroClick; heroState(); }
  afterRender(h, w, word, key);
  if (h === '#/map') mountMap();
  fillSelects(); tree(); saveUrl(); fixLinks($('#main')); fixLinks($('#tree'));
  // page en cours : annoncée aux lecteurs d'écran, sans mise en valeur à l'écran
  for (const [b, on] of [isClassical ? ['#people', h === '#/composers'] : ['#rank', h === '#/ranking'], ['#mapbtn', h === '#/map']]) if (on) $(b).setAttribute('aria-current', 'page'); else $(b).removeAttribute('aria-current');
  // libellés des colonnes, affichés devant chaque cellule quand les tableaux passent en fiches (mobile)
  $$('#main table.wt').forEach(t => { if (t.rows[1]?.cells[0]?.dataset.l !== undefined) return; const hd = [...t.rows[0].cells].map(c => c.textContent);
    [...t.rows].slice(1).forEach(r => [...r.cells].forEach((c, i) => c.dataset.l = hd[i] || '')); });
  const nf = nFilters();
  $('#menu .badge').textContent = nf || '';
  $('#menu').setAttribute('aria-label', T('common.filters') + (nf ? ` (${nf})` : ''));
  toTopState(); $('#toTop').onclick = () => { const behavior = matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth';
    scrollers().forEach(e => e.scrollTo({ top: 0, behavior })); focusPage(); };
  const c = $('#clearf'); if (c) c.onclick = e => { e.preventDefault(); $('#reset').click(); };
}

// ---------- navigation et tiroirs ----------
$('#brand').onclick = e => { e.preventDefault(); resetFilters();
  if (route() !== '#/') go('#/'); else render(); };
$('#reset').onclick = () => { resetFilters(); render(); };
// au hasard : filtres réinitialisés, puis une page tirée dans toute la base (artiste ou œuvre)
$('#rnd').onclick = () => { resetFilters(); go(randomPage()); };
// tiroirs fermés d'abord : la page qu'ils rendent inerte ne pourrait pas recevoir le focus
// site classique : des filtres différents de ceux qu'on quitte oublient les listes et les bandeaux dépliés, comme un changement de filtre
window.addEventListener('popstate', () => { const was = JSON.stringify(st); drawer(false); settingsOpen(false); readFilters();
  if (isClassical && JSON.stringify(st) !== was) resetLimits(); render(); focusPage(); });
// un clic sur un lien interne change de page sans recharger (clic du milieu, Ctrl, Cmd : comportement normal)
document.addEventListener('click', e => {
  if (e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
  const a = e.target.closest('a[href^="/"]'); if (!a || a.target || a.hasAttribute('download')) return;
  const p = a.getAttribute('href').split('?')[0];
  if (p.startsWith('/classical/') !== isClassical) {  // l'autre site : chargé normalement, derrière un écran de passage depuis la tuile de l'accueil et le menu « Paramètres »
    if (a.closest('.other, #othersite')) { e.preventDefault(); passTo(p); } return; }
  if (/^\/(assets|docs)\//.test(p.slice(BOOT.base.length)) || /\.[a-z0-9]+$/i.test(p)) return;
  // recherche filtrée : la provenance est le sous-genre du bloc ; artistes proches : le genre annoncé
  if (toRoute(p) === '#/map') mapReset();
  e.preventDefault(); go(p, false, a.closest('[data-from]')?.dataset.from); });
// mobile : tiroir des filtres. Fermé, ses champs sont hors d'atteinte (inert) ; ouvert, c'est le reste de la page
const mobile = matchMedia('(max-width:800px)');
function drawer(open, focus) {
  const was = document.body.classList.contains('nav');
  document.body.classList.toggle('nav', open); $('#menu').setAttribute('aria-expanded', open);
  $('#side').inert = mobile.matches && !open;
  document.querySelectorAll('header, main, footer').forEach(x => x.inert = open);
  if (focus && open) $('#close').focus(); else if (focus && was && !open) $('#menu').focus();
}
mobile.addEventListener('change', () => drawer(false));
$('#menu').onclick = () => drawer(true, true);
document.addEventListener('keydown', e => { if (e.key === 'Escape' && document.body.classList.contains('nav')) drawer(false, true); });
// après une navigation : focus sur le titre de la nouvelle page (clavier, lecteur d'écran), sans cadre visible (style.css)
// bouton « Remonter en haut » en bas à droite de chaque page, visible une fois descendu d'un demi-écran. Défile : la page ou,
// sur la fiche artiste d'un ordinateur, sa partie centrale (capture : le défilement d'un élément ne remonte pas au document)
const scrollers = () => [document.documentElement, $('.pg-main')].filter(Boolean);
const toTopState = () => { const b = $('#toTop'); if (b) b.classList.toggle('show', scrollers().some(e => e.scrollTop > window.innerHeight / 2)); };
document.addEventListener('scroll', () => { toTopState(); heroState(); }, { passive: true, capture: true });
function focusPage() { const h = heroOn || !$('#heroT') ? $('#main h2') : $('.figs'); if (h) { h.setAttribute('tabindex', '-1'); h.focus({ preventScroll: true }); } }
// ordinateur : colonne des filtres repliable (menu burger), état mémorisé
// durée et courbe des ouvertures animées en JS ; null : l'utilisateur réduit les animations
function slideOpt() {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return null;
  const css = getComputedStyle(document.documentElement);
  return { duration: parseFloat(css.getPropertyValue('--dur-side')) * 1000, easing: css.getPropertyValue('--ease-side').trim() };
}
function sideState(off) { document.body.classList.toggle('side-off', off); const b = $('#burger'); b.setAttribute('aria-expanded', !off);
  b.dataset.i18nTitle = off ? 'side.show_filters' : 'side.hide_filters'; b.title = T(b.dataset.i18nTitle); }
// ouverture et fermeture animées : largeur de la colonne avant et après le changement, puis transition de l'une à l'autre
// (la colonne de la grille suit, le contenu de la page glisse) ; contenu des filtres en fondu à l'ouverture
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

// ---------- paramètres ----------
// changement de langue : son fichier chargé (une fois), puis la page retraduite sans rechargement ; langAsked : la dernière demandée, seule
// appliquée si un autre fichier arrive après elle
let langAsked = LANG;
$('#langsw').addEventListener('click', e => { const l = e.target.closest('button[data-l]')?.dataset.l;
  if (!l) return;
  langAsked = l; if (l === LANG) return;
  loadLang(l).then(() => { if (l !== langAsked) return; LANG = l; store.set('mi-lang', LANG); applyLang(); buildIdx(); render(); })
    .catch(() => { /* fichier de langue injoignable (hors ligne) : la langue actuelle reste */ }); });
// menu « Paramètres » (roue dentée de l'en-tête) : thème et langue, puis « À propos » et numéro de version ; reste ouvert après un choix (plusieurs réglages à
// la suite), fermé par Échap (focus rendu au bouton), un clic ou le focus ailleurs
const setBtn = $('#settings'), setMenu = $('#setmenu');
// tiroir venu de la droite, comme celui des filtres sur mobile : voile, reste de la page hors d'atteinte (inert)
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
setMenu.addEventListener('click', e => { if (e.target.closest('a')) settingsOpen(false); });  // « À propos » : la page change
// thème : automatique (suit le système), clair ou sombre ; le choix est mémorisé (mi-theme, absent = automatique)
const darkMq = matchMedia('(prefers-color-scheme: dark)');
const curTheme = () => document.documentElement.dataset.theme || (darkMq.matches ? 'dark' : 'light');
function paintTheme() {
  const t = document.documentElement.dataset.theme || 'auto';
  press('#themesw', t);
  // barre du navigateur (mobile) : les deux <meta name="theme-color"> suivent le système ; thème choisi :
  // tous deux prennent la couleur de ce thème (couleurs d'origine gardées dans data-c)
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

// ---------- recherche ----------
// ce qui a une page (pas les albums ni les enregistrements), en groupes toujours dans le même ordre, du plus large au plus précis :
// IDX (buildIdx() de chaque site) = [{ id, title, rows: [{ h: route, l: HTML, … }] }] ; findRows(saisie) : lignes trouvées, dans
// l'ordre, avec g (groupe) et exact (nom exact) ; null : saisie trop courte
let IDX = [];
let sel = 0, suggTodo = [], suggN = 0, suggTimer = 0;
// tous les résultats sont affichés (la liste défile), par paquets ajoutés à la suite, sans redessiner ceux déjà là (un clic en cours
// resterait sans effet) : le premier tout de suite, les autres dès que la frappe s'arrête ; plus de 1 000 d'un coup (deux lettres)
// bloqueraient la saisie sur un téléphone
const SUGG_STEP = 100, SUGG_WAIT = 200;
function suggAdd(max) {
  const box = $('#sugg'), rows = suggTodo.splice(0, max);
  IDX.forEach(g => {
    const l = rows.filter(x => x.g === g.id); if (!l.length) return;
    if (!box.querySelector('.sg-' + g.id)) box.insertAdjacentHTML('beforeend', `<div role="group" class="sg-${g.id}" aria-labelledby="sugg-t-${g.id}"><div class="gt" id="sugg-t-${g.id}">${g.title}</div></div>`);
    // tabindex -1 : on parcourt la liste aux flèches, Tab en sort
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
  // Entrée ouvre le nom exact s'il existe (« Can » : l'artiste, pas un sous-genre qui contient « can »), sinon le premier
  const n = suggTodo.length, exact = Math.max(0, suggTodo.findIndex(x => x.exact));
  $('#sugg').innerHTML = n ? '' : `<a class="meta">${T('common.no_results')}</a>`;
  suggAdd(Math.max(SUGG_STEP, exact + 1)); suggLater(SUGG_WAIT);
  $('#sugg').classList.add('open'); $('#q').setAttribute('aria-expanded', 'true');
  if (n) pickSugg(exact); else $('#q').removeAttribute('aria-activedescendant');
});
const suggItems = () => [...$('#sugg').querySelectorAll('a[href]')];
// suggestion courante, gardée visible dans la liste (tout en haut pour la première : le titre de son groupe se voit)
function pickSugg(i) {
  sel = i;
  suggItems().forEach((x, j) => { x.classList.toggle('on', j === i); x.setAttribute('aria-selected', j === i); });
  const box = $('#sugg'), x = $('#sugg-' + i);
  $('#q').setAttribute('aria-activedescendant', x.id);
  box.scrollTop = i ? Math.min(x.offsetTop, Math.max(box.scrollTop, x.offsetTop + x.offsetHeight - box.clientHeight)) : 0;
}
$('#q').addEventListener('keydown', e => {
  if (e.key === 'Escape') return close();
  // liste fermée (moins de 2 caractères, clic ailleurs) : ni flèches ni Entrée sur des suggestions périmées
  let items = $('#sugg').classList.contains('open') ? suggItems() : [];
  if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && items.length) { e.preventDefault();
    const to = sel + (e.key === 'ArrowDown' ? 1 : -1);
    // au-delà d'un bout de la liste : d'abord la compléter, pour passer au vrai dernier résultat
    if (suggTodo.length && !items[to]) { suggAdd(Infinity); items = suggItems(); }
    pickSugg((to + items.length) % items.length); }
  if (e.key === 'Enter' && items[sel]) { go(items[sel].getAttribute('href')); close(); }
});
function closeSugg() { clearTimeout(suggTimer); suggTodo = []; $('#sugg').classList.remove('open'); $('#sugg').innerHTML = ''; $('#q').setAttribute('aria-expanded', 'false'); $('#q').removeAttribute('aria-activedescendant'); }
function close() { closeSugg(); $('#q').value = ''; $('#q').blur(); }
// choisir un résultat ferme la liste ; un titre de groupe, non. Le curseur reste dans le champ (Échap et flèches y agissent)
$('#sugg').addEventListener('click', e => { if (e.target.closest('a[href]')) setTimeout(close, 0); });
$('#sugg').addEventListener('mousedown', e => { if (e.target.closest('a, .gt')) e.preventDefault(); });
// Tab (ou tout passage à un autre élément) : liste fermée, la saisie reste
$('.searchwrap').addEventListener('focusout', e => { if (e.relatedTarget && !e.relatedTarget.closest('.searchwrap')) closeSugg(); });
// clic ailleurs : liste fermée (aria-expanded, aria-activedescendant compris), la saisie reste
document.addEventListener('click', e => { if (!e.target.closest('.searchwrap')) closeSugg(); });
// « / » : aller à la recherche, sauf en tapant dans un champ
document.addEventListener('keydown', e => { if (e.key === '/' && !e.target.closest('input, textarea, select, [contenteditable]')) { e.preventDefault(); $('#q').focus(); } });

// dernière ligne du code de chaque site (common.py)
function start() {
  readFilters(); applyLang(); buildIdx(); sideState(store.get('mi-side') === 'off'); drawer(false); paintTheme(); paintHero();
  fixLinks(document);  // liens fixes de l'en-tête et de la colonne (une fois)
  render(); passEnd();
}
