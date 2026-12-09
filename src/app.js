// la base (assets/db.js, window.MI_DB) est compacte (voir compact() dans scripts/build.py) : on rétablit les identifiants
const TYPES = { P: 'Person', G: 'Group', C: 'Choir', O: 'Orchestra', H: 'Character', X: 'Other' };
function unpack(d) {
  const ids = d.artists.map(a => a.id);
  d.artists.forEach(a => { if (a.type in TYPES) a.type = TYPES[a.type]; });
  d.artists.forEach(a => { a.sim = a.sim.map(x => typeof x === 'number' ? [ids[x], 's'] : [ids[x[0]], x[1]]); });
  d.subgenres.forEach(s => { s.artists = s.artists.map(i => ids[i]); });
  d.charts.albums.forEach(g => { if (typeof g.a === 'number') { g.ar = d.artists[g.a].name; g.a = ids[g.a]; } });
  return d;
}
const DB = unpack(window.MI_DB);
const $ = s => document.querySelector(s);
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
// tables par identifiant, sans prototype : un identifiant venu de l'adresse (« constructor », « __proto__ »…) ne
// tombe jamais sur une propriété héritée d'Object
const byId = l => Object.assign(Object.create(null), Object.fromEntries(l.map(x => [x.id, x])));
const A = byId(DB.artists), S = byId(DB.subgenres), F = byId(DB.families);
// ---------- langue : anglais par défaut, français si le navigateur le préfère ; choix mémorisé ----------
const LANGS = ['en', 'fr'];
const store = { get: k => { try { return localStorage.getItem(k); } catch (e) { return null; } },
  set: (k, v) => { try { localStorage.setItem(k, v); } catch (e) { /* stockage indisponible (cadre isolé) */ } } };
let LANG = (() => { const u = new URLSearchParams(location.search).get('lang'); if (LANGS.includes(u)) return u;
  const s = store.get('mi-lang'); if (LANGS.includes(s)) return s;
  const nav = navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language || ''];
  return nav.map(l => String(l).slice(0, 2).toLowerCase()).find(l => LANGS.includes(l)) || 'en'; })();
const T = (fr, en) => LANG === 'en' ? en : fr;
DB.subgenres.forEach(s => s.fr = [s.name, s.desc]); DB.families.forEach(f => f.fr = f.name); DB.charts.lists.forEach(l => l.fr = [l.name, l.short]);
function applyLang() {
  const E = (LANG === 'en' && DB.en) || {};
  DB.subgenres.forEach(s => { [s.name, s.desc] = (E.subgenres && E.subgenres[s.id]) || s.fr; });
  DB.families.forEach(f => { f.name = (E.families && E.families[f.id]) || f.fr; });
  DB.charts.lists.forEach(l => { [l.name, l.short] = (E.charts && E.charts[l.id]) || l.fr; });
  document.documentElement.lang = LANG;
  // textes fixes de la page : data-en (texte), data-en-placeholder, data-en-title ; le français est gardé dans data-fr…
  document.querySelectorAll('[data-en],[data-en-placeholder],[data-en-title]').forEach(e => {
    [['textContent', 'en'], ['placeholder', 'enPlaceholder'], ['title', 'enTitle']].forEach(([p, k]) => { if (!(k in e.dataset)) return;
      const fk = 'fr' + k.slice(2); if (!(fk in e.dataset)) e.dataset[fk] = e[p]; e[p] = LANG === 'en' ? e.dataset[k] : e.dataset[fk]; }); });
  // numéro de version (site_version() dans build.py) au survol du nom du site
  if (DB.stats.version) $('#brand').title = `Musica Incognita · ${T('Version', 'Version')} ${DB.stats.version}`;
  document.querySelectorAll('.lsw button').forEach(b => { b.classList.toggle('on', b.dataset.l === LANG); b.setAttribute('aria-pressed', b.dataset.l === LANG); });
}
applyLang();
// une couleur par famille (intercalaires du bac à disques), reprise sur ses pages, pensée colonne par colonne :
// 1re colonne, du rouge au violet : rock rouge, punk orange, metal noir, country & folk bordeaux, soul/funk violet,
//   jazz indigo, blues bleu ;
// 2e colonne, rose, jaune et marron : pop rose, chanson francophone magenta, électronique jaune, drum & bass jaune-vert,
//   bass music olive, hip-hop marron, rap francophone marron roux ;
// 3e colonne, du vert au turquoise : Afrique vert, Amérique latine émeraude, reggae turquoise, Europe bleu canard,
//   Moyen-Orient & Asie pétrole, classique moderne ardoise, musique classique blanc cassé (beige).
// tone : ton calculé (noir, marron, bordeaux, olive, pétrole, ardoise, beige) au lieu d'une couleur vive ; light : aplat clair imposé.
const FAM_COLOR = { rock: { h: 25 }, punk: { h: 50 }, metal: { h: 0, tone: 'black' }, 'country-folk': { h: 12, tone: 'wine' },
  'soul-r-b-funk': { h: 308 }, jazz: { h: 280 }, blues: { h: 264 },
  pop: { h: 352, light: true }, 'chanson-pop-francophone': { h: 328 }, electronique: { h: 95 }, 'drum-bass': { h: 112 },
  'bass-music': { h: 105, tone: 'olive' }, 'hip-hop': { h: 55, tone: 'brown' }, 'rap-francophone': { h: 35, tone: 'brown' },
  afrique: { h: 146 }, 'amerique-latine': { h: 165 }, 'reggae-caraibes': { h: 190 }, 'musiques-d-europe': { h: 212 },
  'moyen-orient-maghreb-asie': { h: 195, tone: 'petrol' }, 'classique-moderne-experimental-bo': { h: 235, tone: 'slate' },
  'musique-classique': { h: 80, tone: 'ivory' } };
const FAMC = Object.fromEntries(DB.families.map((f, i) => [f.id, FAM_COLOR[f.id] || { h: (i * 137) % 360 }]));
// chroma la plus forte que l'écran sRGB peut afficher pour cette clarté et cette teinte (couleurs vives sans écrêtage)
// OKLCH -> sRGB linéaire (r, g, b)
const toRGB = (l, c, h) => { const a = c * Math.cos(h * Math.PI / 180), b = c * Math.sin(h * Math.PI / 180);
  const L = (l + .3963377774 * a + .2158037573 * b) ** 3, M = (l - .1055613458 * a - .0638541728 * b) ** 3, S_ = (l - .0894841775 * a - 1.291485548 * b) ** 3;
  return [4.0767416621 * L - 3.3077115913 * M + .2309699292 * S_, -1.2684380046 * L + 2.6097574011 * M - .3413193965 * S_, -.0041960863 * L - .7034186147 * M + 1.707614701 * S_]; };
const inGamut = (l, c, h) => toRGB(l, c, h).every(v => v >= 0 && v <= 1);
const vivid = (l, cap, h) => `oklch(${l} ${Math.min(cap, cMax(l, h)).toFixed(3)} ${h})`;
// Aplat de famille (--fs) : la couleur la plus vive possible, soit foncée sous texte blanc (contraste 5:1), soit claire
// sous texte encre (7:1). La claire l'emporte dès qu'elle atteint 80 % de la chroma de la foncée, sauf pour les bleus
// et violets (240-300°), plus intenses foncés. Verts et cyans (120-235°) : clarté ≤ .80 et chroma ≤ .15, sinon fluo. --fcl / --fcd : couleur de texte et de filet (clair / sombre).
const lum = (l, c, h) => { const [r, g, b] = toRGB(l, c, h); return .2126 * r + .7152 * g + .0722 * b; };
const cMax = (l, h) => { let lo = 0, hi = .4; for (let k = 0; k < 24; k++) { const m = (lo + hi) / 2; inGamut(l, m, h) ? lo = m : hi = m; } return lo * .97; };
const bestSolid = (h, l0, l1, ok, cap = 1) => { let best = null; for (let l = l0; l <= l1 + 1e-9; l += .01) { const c = Math.min(cap, cMax(l, h));
  if (ok(lum(l, c, h)) && (!best || c > best.c)) best = { l: +l.toFixed(2), c }; } return best; };
const solid = (h, preferLight) => { const green = h >= 120 && h <= 235, dark = bestSolid(h, .40, .60, y => 1.05 / (y + .05) >= 5), light = green ? bestSolid(h, .66, .80, y => (y + .05) / .0587 >= 7, .15) : bestSolid(h, .66, .90, y => (y + .05) / .0587 >= 7);
  const useLight = light && (preferLight || ((!dark || light.c >= .8 * dark.c) && !(h >= 240 && h <= 300)));
  const p = useLight ? light : dark; return { css: `oklch(${p.l} ${p.c.toFixed(3)} ${h})`, ink: useLight }; };
// tons : noir (metal), marron (hip-hop, rap francophone), bordeaux (country), olive (bass music), pétrole (Moyen-Orient), ardoise (classique moderne), beige (musique classique : aplat blanc cassé sous texte foncé, texte et filets taupe) ; l'aplat noir s'éclaircit un peu en thème sombre pour rester visible
const TONES = { black: h => ({ fcl: 'oklch(.30 0 0)', fcd: 'oklch(.84 0 0)', fsl: 'oklch(.20 0 0)', fsd: 'oklch(.34 0 0)' }),
  slate: h => ({ fcl: `oklch(.45 .05 ${h})`, fcd: `oklch(.80 .04 ${h})`, fsl: `oklch(.46 .05 ${h})`, fsd: `oklch(.46 .05 ${h})` }),
  wine: h => ({ fcl: `oklch(.45 .15 ${h})`, fcd: `oklch(.76 .11 ${h})`, fsl: `oklch(.42 .14 ${h})`, fsd: `oklch(.42 .14 ${h})` }),
  olive: h => ({ fcl: `oklch(.45 .09 ${h})`, fcd: `oklch(.80 .10 ${h})`, fsl: `oklch(.45 .09 ${h})`, fsd: `oklch(.45 .09 ${h})` }),
  ivory: h => ({ fcl: `oklch(.50 .045 ${h})`, fcd: `oklch(.88 .035 ${h})`, fsl: `oklch(.93 .03 ${h})`, fsd: `oklch(.88 .035 ${h})`, ink: true }),
  petrol: h => ({ fcl: `oklch(.45 .08 ${h})`, fcd: `oklch(.80 .08 ${h})`, fsl: `oklch(.45 .085 ${h})`, fsd: `oklch(.45 .085 ${h})` }),
  brown: h => ({ fcl: `oklch(.44 .09 ${h})`, fcd: `oklch(.76 .08 ${h + 5})`, fsl: `oklch(.45 .095 ${h})`, fsd: `oklch(.45 .095 ${h})` }) };
const famVars = c => { const { h, tone, light } = typeof c === 'number' ? { h: c } : c;
  if (tone) { const t = TONES[tone](h); return `--fcl:${t.fcl};--fcd:${t.fcd};--fsl:${t.fsl};--fsd:${t.fsd};--tbl:${t.fsl};--on-fs:${t.ink ? 'var(--ink)' : 'var(--on-fc)'}`; }
  const fcl = vivid(.49, .21, h), so = solid(h, light);
  return `--fcl:${fcl};--fcd:${vivid(.75, .18, h)};--fsl:${so.css};--fsd:${so.css};--tbl:${so.css};--on-fs:${so.ink ? 'var(--ink)' : 'var(--on-fc)'}`; };
// couleurs de famille : une feuille de style générée au chargement (règles [data-fam=<famille>]), sans attribut style ;
// la teinte par défaut (45°) est déclarée dans le :root de src/style.css
// filet arc-en-ciel de l'accueil : les couleurs vives des familles, rangées par teinte à partir du rouge
(() => { const st = document.createElement('style'); st.id = 'fam-colors';
  st.textContent = ':root{--rainbow:linear-gradient(90deg,' + DB.families.map(f => FAMC[f.id]).filter(c => !c.tone)
    .map(c => c.h).sort((a, b) => ((a - 20 + 360) % 360) - ((b - 20 + 360) % 360)).map(h => vivid(.66, .22, h)).join(',') + ')}\n'
    + DB.families.map(f => `[data-fam="${f.id}"]{${famVars(FAMC[f.id])}}`).join('\n');
  document.head.append(st); })();
const setFam = (el, id) => { if (id) el.dataset.fam = id; else delete el.dataset.fam; };
const norm = s => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
const flag = c => c && c.length === 2 && /^[A-Z]{2}$/.test(c) && c !== 'XW' ? String.fromCodePoint(...[...c].map(x => 127397 + x.charCodeAt(0))) : '';
const country = c => (LANG === 'en' && DB.en && DB.en.countries[c]) || DB.countries[c] || c;
// drapeaux : emoji dessinés par la police intégrée « Twemoji Country Flags » (variable --flag), pour qu'ils s'affichent
// aussi sous Windows et sous Linux sans police emoji. Renvoie du HTML.
const flagOf = c => flag(c) ? `<span class="flag" aria-hidden="true">${flag(c)}</span>` : '';
// nom du pays précédé de son drapeau (HTML)
const countryF = c => (flag(c) ? flagOf(c) + '\u00a0' : '') + esc(country(c));
DB.artists.forEach((a, i) => { a.order = i; a.fam = [...new Set(a.subs.map(s => S[s].family))]; });

// ---------- adresses ----------
// Le code raisonne sur des routes « #/a/<id> » ; l'adresse visible est un vrai chemin (/a/<id>/, une page HTML générée
// par build.py pour l'aperçu des liens partagés) et la navigation interne passe par l'historique, sans rechargement.
// Le site est toujours servi en http (GitHub Pages, ou python3 scripts/make.py serve en local), jamais en file://.
const toPath = r => { const p = r.replace(/^#/, '') || '/'; return p === '/' ? '/' : p.replace(/\/?$/, '/'); };  // #/a/x -> /a/x/
const toRoute = p => '#' + (p.replace(/index\.html$/, '').replace(/\/+$/, '') || '/');                             // /a/x/ -> #/a/x
const route = () => toRoute(location.pathname);
// ouvre une route (#/a/x ou /a/x/) ; replace : remplace l'entrée d'historique au lieu d'en ajouter une
function go(r, replace) {
  r = r.startsWith('#') ? r : toRoute(r);
  const u = toPath(r) + location.search;
  if (replace) history.replaceState(null, '', u); else if (location.pathname + location.search !== u) history.pushState(null, '', u);
  drawer(false); render(); if (!replace) { window.scrollTo(0, 0); focusPage(); }
}
// liens internes écrits #/… dans le code : vrais chemins (copier le lien, nouvel onglet, robots)
const fixLinks = root => root.querySelectorAll('a[href^="#/"]').forEach(a => a.setAttribute('href', toPath(a.getAttribute('href'))));
// ancien lien en #/… (adresses d'avant le passage aux vrais chemins) : remplacé par le chemin correspondant
if (location.hash.startsWith('#/')) history.replaceState(null, '', toPath(location.hash) + location.search);

// ---------- filtres ----------
// pays et décennies : sélection multiple, combinée en OU à l'intérieur du filtre
const st = { country: [], sex: [], dec: [], sty: [], canon: '' };
// lus dans l'URL au chargement et à chaque Précédent / Suivant (chaque entrée d'historique garde ses filtres)
function readFilters() {
  const u = new URLSearchParams(location.search);
  for (const k in st) { const v = u.get(k) || ''; st[k] = Array.isArray(st[k]) ? (v ? v.split(',') : []) : v; }
  if (u.get('fem') && !st.sex.length) st.sex = ['f', 'x'];
  // seules les valeurs connues sont gardées (lien ancien, faute de frappe, lien forgé)
  st.country = st.country.filter(c => Object.hasOwn(DB.countries, c));
  st.sex = st.sex.filter(k => ['f', 'x', 'm', 'n', 'u'].includes(k));
  st.dec = st.dec.filter(d => /^(0|1[0-9]{2}0|20[0-9]0)$/.test(d));
  st.sty = st.sty.filter(x => x in S);
  st.canon = st.canon ? '1' : '';
}
readFilters();
// ?lang= reste dans l'adresse s'il y était (lien partagé dans une langue), à jour si l'on change de langue
function saveUrl() {
  const u = new URLSearchParams(); if (new URLSearchParams(location.search).has('lang')) u.set('lang', LANG);
  for (const k in st) { const v = Array.isArray(st[k]) ? st[k].join(',') : st[k]; if (v) u.set(k, v); }
  // virgules gardées telles quelles (sex=f,x plutôt que sex=f%2Cx) : liens partagés lisibles
  const q = u.toString().replace(/%2C/g, ','); try { history.replaceState(null, '', location.pathname + (q ? '?' + q : '') + location.hash); } catch (e) { /* cadre isolé : l'URL ne peut pas être modifiée */ }
}
function pass(a, ignore) {
  if (st.country.length && ignore !== 'country' && !st.country.includes(a.country)) return false;
  if (st.sty.length && ignore !== 'sty' && !a.subs.some(x => st.sty.includes(x))) return false;
  if (st.sex.length && ignore !== 'sex' && !st.sex.includes(sexOf(a))) return false;
  if ((st.canon || st.dec.length) && !a.albums.some(x => albumOk(x, ignore))) return false;
  return true;
}
const anyFilter = () => st.country.length || st.sex.length || st.dec.length || st.sty.length || st.canon;
// critères qui portent sur les albums : album classé, décennie de sortie
// décennies ; les œuvres d'avant 1900 (musique classique) sont regroupées sous « 0 », affiché « Avant 1900 »
const decOf = x => !x.y ? '' : x.y < 1900 ? '0' : String(Math.floor(x.y / 10) * 10);
const decName = d => d === '0' ? T('avant 1900', 'before 1900') : T('années ' + d, 'the ' + d + 's');
const albumOk = (x, ignore) => (!st.canon || x.c) && (!st.dec.length || ignore === 'dec' || st.dec.includes(decOf(x)));
const albumFilter = () => st.canon || st.dec.length;
const decTxt = () => T('albums ', 'albums from ') + st.dec.map(decName).join(T(' ou ', ' or '));
// styles : familles et sous-genres cochés, combinés en OU ; une famille cochée = tous ses sous-genres
const styTxt = () => { const fams = DB.families.filter(f => f.subs.every(x => st.sty.includes(x)));
  const rest = st.sty.filter(x => !fams.some(f => f.subs.includes(x)));
  return fams.map(f => f.name).concat(rest.map(x => S[x].name)).join(T(' ou ', ' or ')); };
function tree() {
  const cur = route().match(/^#\/g\/(.+)/)?.[1];
  const curFam = cur ? S[cur]?.family : (route().match(/^#\/f\/(.+)/)?.[1]);
  const open = new Set([...document.querySelectorAll('#tree details[open]')].map(d => d.dataset.f));
  const ok = DB.artists.filter(a => pass(a, 'sty'));
  $('#tree').innerHTML = DB.families.map(f => {
    const n = id => S[id].artists.filter(x => pass(A[x], 'sty')).length;
    const tot = ok.filter(a => a.fam.includes(f.id)).length;
    const sel = f.subs.filter(x => st.sty.includes(x)).length;
    return `<details data-f="${f.id}" ${f.id === curFam || open.has(f.id) || (sel && sel < f.subs.length) ? 'open' : ''} class="${tot ? '' : 'dim'}"><summary><input type="checkbox" data-fam="${f.id}" ${sel === f.subs.length ? 'checked' : ''} ${sel && sel < f.subs.length ? 'data-mixed="1"' : ''} aria-label="${esc(f.name)}"> <a href="#/f/${f.id}">${esc(f.name)}</a> <span>${tot}</span></summary>` +
      f.subs.map(id => { const k = n(id); return `<label class="s ${id === cur ? 'cur' : ''} ${k ? '' : 'dim'}"><input type="checkbox" data-sub="${id}" ${st.sty.includes(id) ? 'checked' : ''}> <a href="#/g/${id}">${esc(S[id].name)}</a><span>${k}</span></label>`; }).join('') + '</details>';
  }).join('');
  $('#tree').querySelectorAll('input[data-mixed]').forEach(i => i.indeterminate = true);
}
$('#tree').addEventListener('change', e => { const i = e.target;
  if (i.dataset.sub) st.sty = i.checked ? st.sty.concat(i.dataset.sub) : st.sty.filter(x => x !== i.dataset.sub);
  if (i.dataset.fam) { const subs = F[i.dataset.fam].subs; st.sty = st.sty.filter(x => !subs.includes(x)); if (i.checked) st.sty = st.sty.concat(subs); }
  resetLimits(); render(); });
function fillSelects() {
  const cnt = (key, fn) => { const m = {}; DB.artists.filter(a => pass(a, key)).forEach(a => fn(a).forEach(k => m[k] = (m[k] || 0) + 1)); return m; };
  const cc = cnt('country', a => [a.country]);
  multi('#msCountry', 'country', Object.keys(DB.countries).sort((x, y) => country(x).localeCompare(country(y), LANG)), cc, country, flagOf);
  const dc = cnt('dec', a => [...new Set(a.albums.filter(x => x.y && albumOk(x, 'dec')).map(decOf))]);
  multi('#msDec', 'dec', Object.keys(dc).concat(st.dec).filter((v, i, l) => l.indexOf(v) === i).sort(), dc, d => { const t = decName(d); return t[0].toUpperCase() + t.slice(1); });
  const sc = cnt('sex', a => [sexOf(a)]);
  document.querySelectorAll('#fSex input').forEach(i => { i.checked = st.sex.includes(i.value); i.parentNode.querySelector('.cnt').textContent = sc[i.value] || 0; });
  $('#fCanon').checked = !!st.canon;
  // sections repliables : nombre de choix actifs à côté du titre, visible même repliée
  $('#foldSex .fold-n').textContent = st.sex.length || ''; $('#foldSty .fold-n').textContent = st.sty.length || '';
}
// liste déroulante avec recherche et cases à cocher
function multi(sel, key, values, counts, label, pre = () => '') {
  const box = $(sel), inp = box.querySelector('input'), dd = box.querySelector('.dd');
  const q = norm(inp.value.trim());
  const shown = values.filter(v => !q || norm(label(v)).split(/[\s'’-]+/).some(w => w.startsWith(q)) || norm(label(v)).startsWith(q));
  dd.innerHTML = shown.map(v => `<label><input type="checkbox" data-v="${esc(v)}" ${st[key].includes(v) ? 'checked' : ''}> ${pre(v) ? pre(v) + '\u00a0' : ''}${esc(label(v))}<span>${counts[v] || 0}</span></label>`).join('') || `<div class="none">${T('Aucun résultat', 'No results')}</div>`;
  box.querySelector('.sel').innerHTML = st[key].map(v => `<span>${pre(v) ? pre(v) + '\u00a0' : ''}${esc(label(v))}<b data-v="${esc(v)}" title="${T('Retirer', 'Remove')}">×</b></span>`).join('');
  if (box.dataset.init) return;
  box.dataset.init = 1;
  // render() reconstruit la liste : la case cochée au clavier retrouve le focus, la liste reste ouverte
  const toggle = v => { const kb = dd.contains(document.activeElement);
    st[key] = st[key].includes(v) ? st[key].filter(x => x !== v) : st[key].concat(v); resetLimits(); render();
    if (kb) (dd.querySelector(`input[data-v="${CSS.escape(v)}"]`) || inp).focus(); };
  const show = b => { box.classList.toggle('open', b); inp.setAttribute('aria-expanded', b); };
  inp.addEventListener('focus', () => show(true));
  inp.addEventListener('click', () => show(true));
  inp.addEventListener('input', () => { show(true); fillSelects(); });
  inp.addEventListener('keydown', e => { if (e.key === 'Escape' && box.classList.contains('open')) { e.stopPropagation(); show(false); }
    // Entrée coche le premier élément trouvé par la saisie ; liste fermée ou champ vide : ouvre seulement la liste
    if (e.key === 'Enter') { const f = dd.querySelector('input');
      if (f && box.classList.contains('open') && inp.value.trim()) { toggle(f.dataset.v); inp.value = ''; fillSelects(); } else show(true); } });
  dd.addEventListener('mousedown', e => e.preventDefault());
  dd.addEventListener('click', e => { const c = e.target.closest('label'); if (!c) return; e.preventDefault(); e.stopPropagation();
    if (inp.value) inp.value = ''; toggle(c.querySelector('input').dataset.v); });
  dd.addEventListener('keydown', e => { if (e.key === 'Escape') { e.stopPropagation(); inp.focus(); show(false); } });
  box.querySelector('.sel').addEventListener('click', e => { if (e.target.dataset.v) { e.stopPropagation(); toggle(e.target.dataset.v); } });
  // élément retiré du document par render() : ce n'est pas un clic à l'extérieur
  document.addEventListener('click', e => { if (e.target.isConnected && !box.contains(e.target)) { show(false); if (inp.value) { inp.value = ''; fillSelects(); } } });
}

// ---------- rendus ----------
// composition : f = femme ou groupe exclusivement féminin, x = groupe mixte, n = personne non binaire, m = homme ou groupe
// exclusivement masculin (vérifié), u = non vérifiée (composition vide dans la base : jamais « homme par défaut »)
const sexOf = a => a.g === 'f' ? 'f' : a.g === 'fx' ? 'x' : a.g === 'nb' ? 'n' : a.g === 'm' ? 'm' : 'u';
// nature de l'artiste d'après MusicBrainz (les six valeurs de TYPES)
const typeName = t => ({ Person: T('Artiste solo', 'Solo artist'), Group: T('Groupe', 'Band'), Choir: T('Chœur', 'Choir'),
  Orchestra: T('Orchestre', 'Orchestra'), Character: T('Personnage', 'Character'), Other: T('Autre', 'Other') })[t] || esc(t);
const isGroup = a => a.type === 'Group' || a.type === 'Orchestra' || a.type === 'Choir' || (a.type !== 'Person' && sexOf(a) === 'x');
const sexName = k => ({ f: T('féminin', 'female'), x: T('mixte', 'mixed'), m: T('masculin', 'male'), n: T('non binaire', 'non-binary'), u: T('non vérifiée', 'unverified') })[k];
const sexTitle = a => { const k = sexOf(a), g = isGroup(a);
  return k === 'u' ? T('Composition non vérifiée', 'Composition not verified') : k === 'n' ? T('Personne non binaire', 'Non-binary person') : k === 'x' ? T('Groupe mixte', 'Mixed band') : k === 'f' ? (g ? T('Groupe exclusivement féminin', 'All-female band') : T('Femme', 'Woman')) : (g ? T('Groupe exclusivement masculin', 'All-male band') : T('Homme', 'Man')); };
// symboles de composition dessinés en SVG (les glyphes ♀ ♂ ⚲ s'alignent différemment selon les polices)
const ICO = (() => { const F = (x, c) => `<g stroke="${c}"><circle cx="${x + 6}" cy="6" r="4"/><path d="M${x + 6} 10v5.2M${x + 3.4} 12.7h5.2"/></g>`,
    M = (x, c) => `<g stroke="${c}"><circle cx="${x + 5.5}" cy="10" r="4"/><path d="M${x + 8.4} 7.1l4.6-4.6M${x + 9} 2.5h4v4"/></g>`,
    svg = (w, b) => `<svg viewBox="0 0 ${w} 16" width="${w / 16}em" height="1em" fill="none" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${b}</svg>`;
  return { f: svg(12, F(0, 'var(--f-f)')), m: svg(14, M(0, 'var(--f-m)')), x: svg(29, F(0, 'var(--f-f)') + M(14.5, 'var(--f-m)')),
    n: svg(12, `<g stroke="var(--f-n)"><circle cx="6" cy="6" r="4"/><path d="M6 10v5.2"/></g>`),
    u: svg(12, `<g stroke="var(--f-u)"><path d="M3 5.2a3 3 0 1 1 4.2 2.7C6.4 8.3 6 8.9 6 9.8v1"/><path d="M6 14.2v.1"/></g>`) }; })();
const sexSym = a => `<span class="sx s-${sexOf(a)}" title="${sexTitle(a)}">${ICO[sexOf(a)]}</span>`;
const femMark = a => ' ' + sexSym(a);
const aLink = a => `<a href="#/a/${a.id}">${esc(a.name)}</a>${femMark(a)}`;
const sLink = id => `<a href="#/g/${id}">${esc(S[id].name)}</a>`;
const pickOf = (a, sub) => { const p = a.albums[(S[sub] && S[sub].picks && S[sub].picks[a.id]) || 0];
  return p && albumFilter() && !albumOk(p) ? (a.albums.find(x => albumOk(x)) || p) : p; };
const star = x => x && x.c ? ` <span class="star" title="${esc(x.c.map(chartName).join(' · '))}">★</span>` : '';
const albumTxt = x => x ? `<i>${esc(x.t)}</i> (${x.y || '?'})${x.k ? `<span class="tag">${esc(LANG === 'en' ? ({ compil: 'compilation', BO: 'soundtrack' })[x.k] || x.k : x.k)}</span>` : ''}${star(x)}` : '';
// liens de recherche (pas de lecture ni d'identifiant de plateforme : la recherche est pré-remplie avec artiste + album)
// icônes du bouton « Copier » : deux feuilles superposées ; coche après copie ; croix en cas d'échec
const ICO_SVG = p => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${p}</svg>`;
const ICO_COPY = ICO_SVG('<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1"/>');
const ICO_OK = ICO_SVG('<path d="M5 12.5 10 17.5 19 7"/>'), ICO_FAIL = ICO_SVG('<path d="M6 6l12 12M18 6 6 18"/>');
const listen = (a, x) => { if (!a || !x) return '';
  const q = encodeURIComponent(a.name.replace(/\s*\([^)]*\)$/, '') + ' ' + x.t.replace(/\s*\[[^\]]*\]/g, ''));
  return `<span class="ls"><a href="https://open.spotify.com/search/${q}" target="_blank" rel="noopener" title="${T('Chercher sur', 'Search on')} Spotify">Spotify</a><a href="https://listen.tidal.com/search?q=${q}" target="_blank" rel="noopener" title="${T('Chercher sur', 'Search on')} Tidal">Tidal</a><button type="button" data-copy="${esc(decodeURIComponent(q))}" title="${T('Copier l’artiste et l’album pour chercher ailleurs', 'Copy artist and album to search elsewhere')}" aria-label="${T('Copier l’artiste et l’album', 'Copy artist and album')}">${ICO_COPY}</button></span>`; };
// bouton « Copier » : presse-papiers (avec repli execCommand si l'API est bloquée, par exemple dans un iframe)
async function copyText(t) {
  try { await navigator.clipboard.writeText(t); return true; } catch (e) {}
  const ta = document.createElement('textarea'); ta.value = t; ta.setAttribute('readonly', ''); ta.className = 'offscreen';
  document.body.appendChild(ta); ta.select(); let ok = false; try { ok = document.execCommand('copy'); } catch (e) {} ta.remove(); return ok;
}
document.addEventListener('click', async e => { const b = e.target.closest('.ls button[data-copy]'); if (!b) return;
  const ok = await copyText(b.dataset.copy); b.innerHTML = ok ? ICO_OK : ICO_FAIL; b.classList.toggle('ok', ok);
  b.title = ok ? T('Copié', 'Copied') : T('Copie impossible', 'Copy failed');
  clearTimeout(b._t); b._t = setTimeout(() => { b.innerHTML = ICO_COPY; b.classList.remove('ok'); b.title = T('Copier l’artiste et l’album pour chercher ailleurs', 'Copy artist and album to search elsewhere'); }, 1500); });
// badge de classement : « RS 21e #3 » -> « Rolling Stone XXIe #3 », nom complet au survol
// « RS500 #5 » (identifiant interne) -> « Rolling Stone 500 #5 » (nom court traduit) ; nom complet en infobulle
const chartOf = c => { const m = c.match(/^(.*) #(\d+)$/), l = m && DB.charts.lists.find(x => x.id === m[1]); return l ? [l, m[2]] : null; };
const chartName = c => { const o = chartOf(c); return o ? o[0].short + ' #' + o[1] : c; };
const ctag = c => { const o = chartOf(c);
  return `<span class="tag c" title="${esc(o ? o[0].name : c)}">${esc(chartName(c))}</span>`; };
const inl = items => items.length ? `<ul class="inl">${items.map(x => `<li>${x}</li>`).join('')}</ul>` : '';
const notFound = () => `<p class="empty">${T('Page introuvable.', 'Page not found.')} <a href="#/">${T('Retour à l’accueil', 'Back to home')}</a></p>`;
const kind = a => isGroup(a) ? T('un groupe', 'a band') : (a.g === 'f' ? T('une artiste', 'an artist') : T('un artiste', 'an artist'));
const listFr = l => l.length < 2 ? l.join('') : l.slice(0, -1).join(', ') + T(' et ', ' and ') + l[l.length - 1];

// tableau d'artistes ; col = 'sub' pour afficher le sous-genre au lieu des « aussi »
function artistTable(list, sub, col) {
  if (!list.length) return `<p class="empty">${T('Aucun artiste ne correspond aux filtres.', 'No artist matches the filters.')}</p>`;
  // libellés des colonnes posés ici (cellules en fiches sur mobile) plutôt que par render() : tableaux volumineux
  const hd = ['#', T('Artiste', 'Artist'), T('Origine', 'Origin'), T('Album pour commencer', 'Album to start with'), col === 'sub' ? T('Sous-genre', 'Subgenre') : T('Aussi dans', 'Also in')];
  const l = i => ` data-l="${esc(hd[i])}"`;
  return `<table class="wt"><tr>${hd.map(h => `<th>${h}</th>`).join('')}</tr>` +
    list.map((a, i) => { const s = col === 'sub' ? sub(a) : sub;
      const other = col === 'sub' ? sLink(s) : a.subs.filter(x => x !== s).slice(0, 2).map(sLink).join(', ');
      return `<tr><td class="n"${l(0)}>${i + 1}</td><td class="t"${l(1)}>${aLink(a)}</td><td${l(2)}>${countryF(a.country)}</td><td${l(3)}>${albumTxt(pickOf(a, s))}${listen(a, pickOf(a, s))}</td><td${l(4)}>${other}</td></tr>`; }).join('') + '</table>';
}
// ---------- classement agrégé ----------
let chartLimit = 100;
function chartsPage() {
  const C = DB.charts, L = Object.fromEntries(C.lists.map(l => [l.id, l]));
  const short = id => (L[id] && L[id].short) || id;
  // filtres : seuls les albums de la base dont l'artiste et l'album passent les filtres restent affichés (rang global conservé)
  const ok = g => { if (!anyFilter()) return true; const a = g.a && A[g.a]; if (!a || !pass(a)) return false;
    const x = a.albums.find(y => y.t === g.t); return !albumFilter() || (x && albumOk(x)); };
  const list = C.albums.filter(ok);
  const cnt = {}; C.albums.forEach(g => cnt[g.r] = (cnt[g.r] || 0) + 1);
  const rows = list.slice(0, chartLimit).map(g => { const a = g.a && A[g.a];
    return `<tr><td class="r">${g.r}${cnt[g.r] > 1 ? ` <span class="eq">${T('ex æquo', 'tied')}</span>` : ''}</td>
      <td class="t"><i>${esc(g.t)}</i>${g.y ? ` (${g.y})` : ''}${listen(a || { name: g.ar }, { t: g.t })}</td>
      <td>${a ? aLink(a) : esc(g.ar)}</td>
      <td class="p">${g.ranks.map(([l, p]) => `<span title="${esc(L[l].name)}">${esc(short(l))} #${p}</span>`).join(' · ')}</td></tr>`; }).join('');
  return `<div class="crumb"><a href="#/">${T('Accueil', 'Home')}</a> › ${T('Classement agrégé', 'Aggregate ranking')}</div>
  <h2>${T('Classement agrégé des albums', 'Aggregate album ranking')}</h2><div class="sub-t">${C.albums.length} ${T(`albums cités dans au moins deux des ${C.lists.length} classements : `, `albums cited in at least two of the ${C.lists.length} rankings: `)}${C.lists.map(l => `<span title="${esc(l.name)}">${esc(l.short)}</span>`).join(', ')}${anyFilter() ? ` · ${list.length} ${T('correspondent aux filtres', 'match the filters')}` : ''}</div>
  ${list.length ? `<table class="wt rk"><tr><th>${T('Rang', 'Rank')}</th><th>Album</th><th>${T('Artiste', 'Artist')}</th><th>${T('Positions dans les classements', 'Positions in the rankings')}</th></tr>${rows}</table>` : `<p class="empty">${T('Aucun album ne correspond aux filtres.', 'No album matches the filters.')}</p>`}
  ${list.length > chartLimit ? `<div class="more"><button class="btn" id="chartMore">${T(`Afficher les ${Math.min(100, list.length - chartLimit)} suivants`, `Show the next ${Math.min(100, list.length - chartLimit)}`)}</button> <span class="meta">${chartLimit} ${T('sur', 'of')} ${list.length}</span></div>` : ''}`;
}
// ---------- à propos : sources, licences ----------
const REPO = 'https://github.com/Musica-Incognita/musica-incognita.github.io';
const ext = (u, t) => `<a href="${u}" target="_blank" rel="noopener">${t}</a>`;
function aboutPage() {
  const s = DB.stats;
  const src = [
    [ext('https://musicbrainz.org/', 'MusicBrainz'), T('Pays, dates, identifiants et discographies des artistes et des albums', 'Countries, dates, identifiers and discographies of artists and albums'), 'CC0'],
    [ext('https://en.wikipedia.org/wiki/List_of_best-selling_albums', 'Wikipedia'), T('Liste des albums les plus vendus ; catégories pour repérer les artistes non binaires', 'List of best-selling albums; categories to identify non-binary artists'), 'CC BY-SA 4.0'],
    [ext('https://gueuleuses.com/', 'gueuleuses.com'), T('Groupes metal et punk à chanteuses au chant saturé', 'Metal and punk bands with female harsh vocalists'), '—'],
    [T('Spotify, Tidal', 'Spotify, Tidal'), T('Liens de recherche pour écouter (aucune donnée reprise)', 'Search links to listen (no data reused)'), '—']];
  const lic = [
    [ext(REPO + '/blob/main/LICENSE', T('Code du site', 'Site code')), 'MIT'],
    [ext(REPO + '/blob/main/LICENSE-DATA.md', T('Sélection, descriptions et traductions', 'Selection, descriptions and translations')), 'CC BY 4.0'],
    [ext('https://github.com/twitter/twemoji', T('Drapeaux (Twemoji)', 'Flags (Twemoji)')), 'CC BY 4.0'],
    [T('Polices Archivo, Inter et Righteous', 'Archivo, Inter and Righteous fonts'), 'SIL OFL 1.1']];
  return `<div class="crumb"><a href="#/">${T('Accueil', 'Home')}</a> › ${T('À propos', 'About')}</div>
  <h2>${T('À propos', 'About')}</h2><div class="sub-t">${T('Sources et licences', 'Sources and licenses')}</div>
  <p class="lead">${T(`Musica Incognita est un projet personnel pour découvrir des styles musicaux : une sélection de
  ${s.subgenres} sous‑genres et ${s.artists.toLocaleString('fr-FR')} artistes, avec pour chacun les albums par lesquels commencer.
  Ce n’est pas un catalogue exhaustif.`, `Musica Incognita is a personal project for discovering music styles: a selection of
  ${s.subgenres} subgenres and ${s.artists.toLocaleString('en-US')} artists, each with the albums to start with. It is not an
  exhaustive catalogue.`)}</p>
  <h3>Sources</h3>
  <table class="wt"><tr><th>Source</th><th>${T('Utilisée pour', 'Used for')}</th><th>${T('Licence', 'License')}</th></tr>
  ${src.map(([a, b, c]) => `<tr><td class="t">${a}</td><td>${b}</td><td>${c}</td></tr>`).join('')}</table>
  <h3>${T('Classements d’albums', 'Album rankings')} <small>· ${DB.charts.lists.length}</small></h3>
  <table class="wt"><tr><th>${T('Classement', 'Ranking')}</th><th>${T('Albums retenus', 'Albums used')}</th></tr>
  ${DB.charts.lists.map(l => `<tr><td class="t">${ext(l.u, esc(l.name))}</td><td>${l.n}</td></tr>`).join('')}</table>
  <h3>${T('Licences', 'Licenses')}</h3>
  <table class="wt"><tr><th>${T('Contenu', 'Content')}</th><th>${T('Licence', 'License')}</th></tr>
  ${lic.map(([a, b]) => `<tr><td class="t">${a}</td><td>${b}</td></tr>`).join('')}</table>`;
}
// documentation de l'API statique (scripts/api.py, docs/api.md) ; les fichiers sont servis à côté de cette page
function apiPage() {
  const base = 'https://musica-incognita.github.io/api/', href = p => '/api/' + p;
  const u = (p, label) => `<a href="${href(p)}"><code>${esc(label || '/api/' + p)}</code></a>`;
  const ends = [
    ['index.json', T('Version, licence, chiffres ; listes des familles, sous-genres, artistes et pays ; anciennes adresses (<code>aliases</code>)', 'Version, license, figures; lists of families, subgenres, artists and countries; former addresses (<code>aliases</code>)')],
    ['families/rock.json', T('Une famille et ses sous-genres', 'A family and its subgenres'), '/api/families/<id>.json'],
    ['subgenres/hard-rock.json', T('Un sous-genre : époque, description, artistes (avec l’album mis en avant)', 'A subgenre: period, description, artists (with the featured album)'), '/api/subgenres/<id>.json'],
    ['artists/the-beatles.json', T('Un artiste : pays, type, composition, identifiant MusicBrainz, albums et classements, sous-genres, artistes proches', 'An artist: country, type, composition, MusicBrainz identifier, albums and rankings, subgenres, related artists'), '/api/artists/<id>.json'],
    ['charts.json', T('Les classements d’albums et le classement agrégé', 'The album rankings and the aggregate ranking')]];
  const fields = [
    ['name', T('nom ; pour les familles et sous-genres <code>{"fr": …, "en": …}</code>', 'name; for families and subgenres <code>{"fr": …, "en": …}</code>')],
    ['url', T('page de l’entrée sur le site', 'page of the entry on the site')],
    ['api', T('lien vers une autre ressource, relatif à <code>/api/</code>', 'link to another resource, relative to <code>/api/</code>')],
    ['composition', '<code>male</code>, <code>female</code>, <code>mixed</code>, <code>non-binary</code>, <code>unknown</code>'],
    ['albums', T('<code>title</code>, <code>year</code>, <code>kind</code> (<code>live</code>, <code>compil</code>, <code>EP</code>… ; <code>null</code> : album studio), <code>musicbrainz</code>, <code>aggregateRank</code>, <code>charts</code> (liste, position)', '<code>title</code>, <code>year</code>, <code>kind</code> (<code>live</code>, <code>compil</code>, <code>EP</code>…; <code>null</code>: studio album), <code>musicbrainz</code>, <code>aggregateRank</code>, <code>charts</code> (list, position)')],
    ['related', T('artistes proches ; <code>why</code> : <code>same-scene</code>, <code>editorial</code>', 'related artists; <code>why</code>: <code>same-scene</code>, <code>editorial</code>')]];
  const js = `const r = await fetch('${base}artists/the-beatles.json');\nconst artist = await r.json();\nconsole.log(artist.albums.map(a => a.title));`;
  return `<div class="crumb"><a href="#/">${T('Accueil', 'Home')}</a> › API</div>
  <h2>API</h2><div class="sub-t">${T('Les données du site en JSON, en lecture seule', 'The site’s data as JSON, read-only')}</div>
  <p class="lead">${T(`Toutes les données de Musica Incognita sont publiées en fichiers JSON sous <code>${base}</code> :
  ${DB.stats.subgenres} sous‑genres et ${DB.stats.artists.toLocaleString('fr-FR')} artistes, avec leurs albums.`,
  `All of Musica Incognita’s data is published as JSON files under <code>${base}</code>:
  ${DB.stats.subgenres} subgenres and ${DB.stats.artists.toLocaleString('en-US')} artists, with their albums.`)}</p>
  <h3>${T('Adresses', 'Endpoints')}</h3>
  <table class="wt"><tr><th>${T('Adresse', 'Endpoint')}</th><th>${T('Contenu', 'Content')}</th></tr>
  ${ends.map(([p, d, label]) => `<tr><td class="t">${u(p, label)}</td><td>${d}</td></tr>`).join('')}</table>
  <h3>${T('Champs principaux', 'Main fields')}</h3>
  <table class="wt"><tr><th>${T('Champ', 'Field')}</th><th>Description</th></tr>
  ${fields.map(([k, d]) => `<tr><td class="t"><code>${k}</code></td><td>${d}</td></tr>`).join('')}</table>
  <h3>${T('Exemples', 'Examples')}</h3>
  <pre class="code"><code>curl ${base}artists/the-beatles.json</code></pre>
  <pre class="code"><code>${esc(js)}</code></pre>
  <h3>${T('Règles', 'Rules')}</h3>
  <ul>
  <li>${T('Requêtes GET seulement, sans authentification ; les paramètres d’adresse (<code>?…</code>) sont ignorés.', 'GET requests only, no authentication; query parameters (<code>?…</code>) are ignored.')}</li>
  <li>${T('Appel possible depuis n’importe quel site (<code>Access-Control-Allow-Origin: *</code>) ; cache de 10 minutes.', 'Callable from any website (<code>Access-Control-Allow-Origin: *</code>); 10-minute cache.')}</li>
  <li>${T('Mise à jour avec le site ; un changement de format incrémente <code>version</code> dans <code>index.json</code>.', 'Updated with the site; a format change increments <code>version</code> in <code>index.json</code>.')}</li>
  <li>${T('Licence', 'License')} ${ext(REPO + '/blob/main/LICENSE-DATA.md', 'CC BY 4.0')} : ${T('citer Musica Incognita.', 'credit Musica Incognita.')}
  ${T('Documentation complète', 'Full documentation')} : ${ext(REPO + '/blob/main/docs/api.md', 'docs/api.md')}.</li>
  </ul>`;
}
// cartes de familles : colonnes fixes, déplier une carte ne fait rien changer de colonne. Familles proches ensemble,
// les plus grandes en tête, chaque famille satellite juste sous sa grande famille : guitares et musiques afro-américaines,
// puis pop, électronique et rap, puis musiques du monde. Une famille absente de la table va dans la dernière colonne.
const FAM_COLS = [['rock', 'metal', 'punk', 'country-folk', 'soul-r-b-funk', 'jazz', 'blues'],
  ['pop', 'chanson-pop-francophone', 'electronique', 'drum-bass', 'bass-music', 'hip-hop', 'rap-francophone'],
  ['reggae-caraibes', 'amerique-latine', 'afrique', 'moyen-orient-maghreb-asie', 'musiques-d-europe', 'classique-moderne-experimental-bo', 'musique-classique']];
// ---------- carte du monde (#/map) ----------
// Fond : assets/world.js (scripts/worldmap.py : Natural Earth, projection Equal Earth), chargé à la première visite.
// La carte est construite une fois (par langue), puis replacée dans chaque rendu : le zoom et la position restent.
// Un clic sur un pays l'ajoute au filtre des pays (st.country), un second clic l'en retire ; un pays ajouté par le
// champ « Pays » de la colonne des filtres est cadré par la carte (micro-États compris).
let mapW = null, mapLang = '', mapLoading = false, mapPrev = null, mapClicked = false, mapCnt = {}, mapApply, mapZoomTo, mapRetip, mapObs;
// police chargée après coup (drapeaux) : la bulle affichée est remesurée (un seul écouteur, pour la carte en cours)
document.fonts.addEventListener('loadingdone', () => { if (mapW?.isConnected) mapRetip(); });
const mapV = { cx: null, cy: null, k: 1 };  // centre (unités du fond) et zoom (1 : le monde entier)
// niveaux de couleur : seuils ronds, à peu près logarithmiques (1-4, 5-9, 10-24, 25-49, 50-99, 100-499, 500 et plus) ;
// le palier à 25 partage la tranche la plus peuplée (31 pays de 10 à 49 artistes, en décembre 2026)
const MAP_STEPS = [1, 5, 10, 25, 50, 100, 500];
const mapLevel = n => MAP_STEPS.filter(x => n >= x).length;
const mapCounts = () => { const m = {}; DB.artists.filter(a => pass(a, 'country')).forEach(a => m[a.country] = (m[a.country] || 0) + 1); return m; };
const nArt = n => `${n.toLocaleString(T('fr-FR', 'en-US'))} ${T(n > 1 ? 'artistes' : 'artiste', n === 1 ? 'artist' : 'artists')}`;
function mapPage() {
  const cnt = mapCounts(), top = Object.keys(cnt).sort((x, y) => cnt[y] - cnt[x]).slice(0, 60);
  const list = c => DB.artists.filter(a => a.country === c && pass(a));
  return `<div class="crumb"><a href="#/">${T('Accueil', 'Home')}</a> › ${T('Carte', 'Map')}</div>
  <h2>${T('Carte du monde', 'World map')}</h2><div class="sub-t">${T('Un clic sur un pays l’ajoute au filtre, un second clic l’en retire · Ctrl + molette ou pincement pour zoomer, glisser pour se déplacer · un petit pays se trouve aussi par le champ « Pays » des filtres', 'Click a country to add it to the filter, click it again to remove it · Ctrl + scroll or pinch to zoom, drag to move · small countries can also be found with the “Country” filter')}</div>
  <div id="mapbox"><p class="empty">${T('Chargement de la carte…', 'Loading the map…')}</p></div>
  ${st.country.length ? st.country.map(c => { const l = list(c);
    return `<h3>${countryF(c)} <small>· ${nArt(l.length)}</small></h3>${l.length
      ? `<div data-rows="3">${inl(l.map(a => `${aLink(a)} <small>${esc(S[a.subs[0]].name)}</small>`))}</div>`
      : `<p class="empty">${T('Aucun artiste avec les autres filtres.', 'No artist with the other filters.')}</p>`}`; }).join('')
  : `<h3>${T('Pays les plus représentés', 'Best represented countries')}</h3>
  <div data-rows="2" data-fit>${inl(top.map(c => `<a href="#" data-pick="${c}">${countryF(c)}</a> <small>${cnt[c]}</small>`))}</div>`}`;
}
// liste en pastilles limitée à n rangées entières (data-rows="n") : les suivantes sont masquées jusqu'au clic ;
// avec data-fit, elles le restent (pas de bouton). Recalculé quand la largeur de la liste change (fenêtre, colonne des
// filtres repliée ou dépliée)
function rowsClip(c) {
  const li = [...c.querySelectorAll('li')], n = +c.dataset.rows;
  li.forEach(l => l.classList.remove('x'));
  if (c.nextElementSibling?.classList.contains('all')) c.nextElementSibling.remove();
  const tops = [...new Set(li.map(l => l.offsetTop))];
  const hid = tops.length > n ? li.filter(l => l.offsetTop >= tops[n]) : [];
  hid.forEach(l => l.classList.add('x'));
  if (!hid.length || 'fit' in c.dataset) return;
  const b = document.createElement('button'), label = () => c.classList.contains('open') ? T('Réduire', 'Show less')
    : T(`Afficher les ${hid.length} autres`, `Show the other ${hid.length}`);
  b.className = 'all'; b.textContent = label(); b.onclick = () => { c.classList.toggle('open'); b.textContent = label(); }; c.after(b);
}
const rowsW = new WeakMap(), rowsObs = new ResizeObserver(es => es.forEach(({ target: c, contentRect: r }) => {
  if (rowsW.get(c) !== r.width) { rowsW.set(c, r.width); rowsClip(c); } }));  // largeur seule : masquer change la hauteur
// pays ajouté au filtre ou retiré ; sans artiste (avec les autres filtres) : rien à filtrer
function mapPick(c, fromMap) {
  if (!mapCnt[c] && !st.country.includes(c)) return;
  mapClicked = fromMap;
  st.country = st.country.includes(c) ? st.country.filter(x => x !== c) : st.country.concat(c);
  resetLimits(); render();
}
// pays au hasard : tiré parmi les pays qui ont des artistes avec les autres filtres, il remplace les pays choisis
function mapRandom() {
  const cnt = mapCounts(), l = Object.keys(cnt).filter(c => !st.country.includes(c));
  if (!l.length) return;
  mapClicked = false; st.country = [l[Math.floor(Math.random() * l.length)]]; resetLimits(); render();
}
document.addEventListener('click', e => { const b = e.target.closest('[data-pick]'); if (b) { e.preventDefault(); mapPick(b.dataset.pick, false); }
  if (e.target.closest('[data-rnd-country]')) mapRandom(); });
function mountMap() {
  const box = $('#mapbox');
  if (!window.MI_WORLD) {
    if (!mapLoading) { mapLoading = true; const s = document.createElement('script'); s.src = '/*__WORLDJS__*/';  // /assets/world.js?v=<empreinte> (build.py)
      s.onload = () => { if (route() === '#/map') render(); };
      s.onerror = () => { mapLoading = false; const b = $('#mapbox'); if (b) b.innerHTML = `<p class="empty">${T('Carte indisponible.', 'Map unavailable.')}</p>`; };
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
  const W = window.MI_WORLD, el = document.createElement('div'), ic = p => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${p}</svg>`;
  const num = n => n.toLocaleString(T('fr-FR', 'en-US')), last = MAP_STEPS.length - 1;
  const range = i => i === last ? num(MAP_STEPS[i]) + '+' : MAP_STEPS[i + 1] - 1 === MAP_STEPS[i] ? num(MAP_STEPS[i]) : `${num(MAP_STEPS[i])}–${num(MAP_STEPS[i + 1] - 1)}`;
  el.className = 'mapw';
  const rnd = `<button type="button" class="btn" data-rnd-country title="${T('Un pays au hasard parmi ceux qui ont des artistes (avec les autres filtres)', 'A random country among those with artists (with the other filters)')}"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><rect x="3.5" y="3.5" width="17" height="17" rx="4"/><circle cx="8.5" cy="8.5" r="1.3" fill="currentColor" stroke="none"/><circle cx="15.5" cy="15.5" r="1.3" fill="currentColor" stroke="none"/><circle cx="12" cy="12" r="1.3" fill="currentColor" stroke="none"/></svg>${T('Pays au hasard', 'Random country')}</button>`;
  el.innerHTML = `<div class="map-bar">${rnd}<div class="map-z"><button type="button" class="btn ic" data-z="2" aria-label="${T('Zoomer', 'Zoom in')}" title="${T('Zoomer', 'Zoom in')}">${ic('<path d="M12 6v12M6 12h12"/>')}</button><button type="button" class="btn ic" data-z=".5" aria-label="${T('Dézoomer', 'Zoom out')}" title="${T('Dézoomer', 'Zoom out')}">${ic('<path d="M6 12h12"/>')}</button><button type="button" class="btn ic" data-z="0" aria-label="${T('Voir le monde entier', 'Show the whole world')}" title="${T('Voir le monde entier', 'Show the whole world')}">${ic('<circle cx="12" cy="12" r="7.5"/><path d="M4.5 12h15M12 4.5c3.2 3.6 3.2 11.4 0 15M12 4.5c-3.2 3.6-3.2 11.4 0 15"/>')}</button></div></div>
   <div class="map-frame"><svg class="map" role="group" aria-label="${T('Carte du monde', 'World map')}"><path class="land" d="${W.land}"/>${Object.entries(W.p).map(([c, d]) => `<path data-c="${c}" d="${d}"/>`).join('')}${Object.entries(W.dots).map(([c, [x, y]]) => `<circle data-c="${c}" cx="${x}" cy="${y}"/>`).join('')}<g class="tip"><rect/><text><tspan class="flag"></tspan><tspan></tspan></text></g></svg><p class="map-hint" aria-hidden="true">${T('Ctrl + molette pour zoomer', 'Ctrl + scroll to zoom')}</p>
</div>
   <div class="map-leg"><b>${T('Artistes', 'Artists')}</b>${MAP_STEPS.map((x, i) => `<span class="l${i + 1}" title="${range(i)}"><i></i><small>${num(x)}${i === last ? '+' : ''}</small></span>`).join('')}</div>`;
  const svg = el.querySelector('svg.map'), tip = svg.querySelector('.tip'), [tFlag, tName] = tip.querySelectorAll('tspan');
  if (mapV.cx === null) Object.assign(mapV, { cx: W.w / 2, cy: W.h / 2, k: 1 });
  const size = () => { const r = svg.getBoundingClientRect(); return [r.width || 1, r.height || 1]; };
  // unités du fond par pixel : au zoom 1, le monde entier avec une marge (hors du fondu des bords)
  const base = () => { const [w, h] = size(); return Math.max(W.w / w, W.h / h) * 1.06; }, unit = () => base() / mapV.k;
  mapApply = () => { const [w, h] = size(), u = unit();
    mapV.cx = Math.min(W.w, Math.max(0, mapV.cx)); mapV.cy = Math.min(W.h, Math.max(0, mapV.cy));
    svg.setAttribute('viewBox', `${mapV.cx - w * u / 2} ${mapV.cy - h * u / 2} ${w * u} ${h * u}`);
    svg.querySelectorAll('circle').forEach(d => d.setAttribute('r', 5 * u)); };  // points des micro-États : 5 px à tout zoom
  // zoom de facteur f autour d'un point de l'écran (px, py), qui reste sous le curseur
  const zoomAt = (px, py, f) => { const [w, h] = size(), u = unit(), wx = mapV.cx + (px - w / 2) * u, wy = mapV.cy + (py - h / 2) * u;
    mapV.k = Math.min(64, Math.max(1, mapV.k * f)); const u2 = unit();
    mapV.cx = wx - (px - w / 2) * u2; mapV.cy = wy - (py - h / 2) * u2; mapApply(); };
  // cadrage sur des pays : territoire principal (boîte calculée par worldmap.py), marge autour
  mapZoomTo = codes => { const b = codes.map(c => W.box[c]).filter(Boolean); if (!b.length) return;
    const x0 = Math.min(...b.map(r => r[0])), y0 = Math.min(...b.map(r => r[1])), x1 = Math.max(...b.map(r => r[0] + r[2])), y1 = Math.max(...b.map(r => r[1] + r[3]));
    const [w, h] = size(), b0 = base();
    mapV.k = Math.min(24, Math.max(1, Math.min(w * b0 / ((x1 - x0) * 1.8 || 1), h * b0 / ((y1 - y0) * 1.8 || 1))));
    mapV.cx = (x0 + x1) / 2; mapV.cy = (y0 + y1) / 2; mapApply(); };
  el.querySelectorAll('[data-z]').forEach(b => b.onclick = () => { const f = +b.dataset.z, [w, h] = size();
    if (f) zoomAt(w / 2, h / 2, f); else { Object.assign(mapV, { cx: W.w / 2, cy: W.h / 2, k: 1 }); mapApply(); } });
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
    tName.textContent = `${country(c)} · ${nArt(mapCnt[c] || 0)}${st.country.includes(c) ? ' · ' + T('dans le filtre', 'in the filter') : ''}`;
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
const famCols = () => { const F = Object.fromEntries(DB.families.map(f => [f.id, f])), placed = new Set(FAM_COLS.flat());
  const cols = FAM_COLS.map(c => c.filter(id => F[id]).map(id => F[id]));
  cols[cols.length - 1].push(...DB.families.filter(f => !placed.has(f.id))); return cols; };
function home() {
  if (anyFilter()) return results();
  const s = DB.stats;
  return `<section class="hero"><h2>${T('Écoute ce que tu ne connais pas encore.', 'Listen to what you don’t know yet.')}</h2>
  <div><p>${T(`Une base de données pour appréhender des styles et des artistes nouveaux pour toi : pour chaque sous‑genre, les
  incontournables et l’album par lequel commencer, puis des artistes proches et des scènes voisines.`, `A database to get to grips
  with styles and artists that are new to you: for each subgenre, the essentials and the album to start with, then related artists
  and neighbouring scenes.`)}</p>
  <p class="note">${T(`<b>Une sélection, pas un catalogue :</b> la base n’est pas exhaustive. Les grands classiques sont dans le
  <a href="#/classements">classement agrégé des albums</a>.`, `<b>A selection, not a catalogue:</b> the database is not exhaustive.
  The great classics are in the <a href="#/classements">aggregate album ranking</a>.`)} <a href="#/a-propos">${T('Sources et licences', 'Sources and licenses')}</a>.</p></div>
  <div class="figs">${[[s.subgenres, 'styles'], [s.artists, T('artistes', 'artists')], [s.albums, 'albums'], [s.countries, T('pays', 'countries')]].map(([n, l]) => `<div><b>${n.toLocaleString(T('fr-FR', 'en-US'))}</b>${l}</div>`).join('')}</div></section>
  <div class="cols">${famCols().map(col => `<div class="col">${col.map(f => `<div class="portal" data-fam="${f.id}"><h4><a href="#/f/${f.id}">${esc(f.name)}<span>${f.subs.length} style${f.subs.length > 1 ? 's' : ''}</span></a></h4>
    <div class="clip">${inl(f.subs.map(id => `${sLink(id)} <small>${S[id].artists.length}</small>`))}</div></div>`).join('')}</div>`).join('')}</div>`;
}
let resultLimit = 300;  // artistes affichés par la recherche filtrée avant « Afficher la suite »
// un filtre change la liste : « Afficher la suite » repart du début (recherche filtrée et classement agrégé)
const resetLimits = () => { resultLimit = 300; chartLimit = 100; };
function results() {
  const list = DB.artists.filter(a => pass(a));
  const parts = [];
  if (st.sty.length) parts.push(styTxt());
  if (st.sex.length) parts.push(st.sex.map(sexName).join(T(' ou ', ' or ')));
  if (st.country.length) parts.push(st.country.map(country).join(T(' ou ', ' or ')));
  if (st.dec.length) parts.push(decTxt());
  if (st.canon) parts.push(T('avec un album classé ★', 'with a ranked album ★'));
  const bySub = {};
  list.forEach(a => a.subs.forEach(s => (bySub[s] = bySub[s] || new Set()).add(a.id)));
  // sous-genres affichés jusqu'à environ resultLimit artistes, puis bouton pour la suite : un filtre large reste rapide
  const subs = DB.subgenres.filter(s => bySub[s.id]); let n = 0, k = 0;
  while (k < subs.length && n < resultLimit) n += bySub[subs[k++].id].size;
  const rest = subs.slice(k).reduce((m, s) => m + bySub[s.id].size, 0);
  return `<h2>${T('Recherche filtrée', 'Filtered search')}</h2><div class="sub-t">${esc(parts.join(' · '))} — ${list.length} ${T(list.length > 1 ? 'artistes' : 'artiste', list.length === 1 ? 'artist' : 'artists')}</div>
   ${list.length ? '' : `<p class="empty">${T('Aucun artiste ne correspond à ces filtres.', 'No artist matches these filters.')}</p>`}
   ${subs.slice(0, k).map(s => `<h3>${sLink(s.id)} <small>· ${esc(F[s.family].name)}</small></h3>
     ${artistTable(s.artists.filter(id => bySub[s.id].has(id)).map(id => A[id]), s.id)}`).join('')}
   ${rest ? `<div class="more"><button class="btn" id="resMore">${T(`Afficher la suite (${subs.length - k} sous-genres)`, `Show more (${subs.length - k} subgenres)`)}</button></div>` : ''}`;
}
function famPage(id) {
  const f = F[id]; if (!f) return notFound();
  const pos = {};
  f.subs.forEach(sid => S[sid].artists.forEach((x, i) => { if (!(x in pos) || i < pos[x].i) pos[x] = { i, sid }; }));
  Object.keys(pos).forEach(x => { pos[x].sid = A[x].subs.find(sid => S[sid].family === id) || pos[x].sid; });
  const all = Object.keys(pos).map(x => A[x]).filter(a => pass(a));
  const top = all.slice().sort((a, b) => pos[a.id].i - pos[b.id].i || a.order - b.order).slice(0, 25);
  const albs = [];
  // critique seulement : les classements de ventes ne comptent pas dans les citations
  const sales = new Set(DB.charts.lists.filter(l => l.sales).map(l => l.id)), crit = x => (x.c || []).filter(c => !sales.has(c.replace(/ #\d+$/, '')));
  all.forEach(a => a.albums.forEach(x => { const c = crit(x); if (c.length) albs.push({ a, x, n: c.length, best: Math.min(...c.map(c => +c.split('#')[1] || 999)) }); }));
  albs.sort((p, q) => q.n - p.n || p.best - q.best);
  return `<div class="crumb"><a href="#/">${T('Accueil', 'Home')}</a> › ${esc(f.name)}</div><h2>${esc(f.name)}</h2>
   <div class="sub-t">${T('Portail', 'Portal')} · ${f.subs.length} ${T('sous-genres', 'subgenres')} · ${Object.keys(pos).length} ${T('artistes', 'artists')}</div>
   <div class="clip"><p class="lead">${T('Sous-genres : ', 'Subgenres: ')}${f.subs.map(sLink).join(' · ')}.</p></div>
   <h3>${T('Artistes clés', 'Key artists')} <small>· ${T('tous sous-genres confondus', 'all subgenres')}</small></h3>
   ${artistTable(top, a => pos[a.id].sid, 'sub')}
   ${albs.length ? `<h3>${T('Albums les plus cités par la critique', 'Albums most cited by critics')} <small>· ${esc(DB.charts.publishers.join(', '))}</small></h3>
   <ol class="al">${albs.slice(0, 10).map(o => `<li><i>${esc(o.x.t)}</i> (${o.x.y}) — ${aLink(o.a)}${o.x.c.map(ctag).join(' ')}${listen(o.a, o.x)}</li>`).join('')}</ol>` : ''}
   <h3>${T('Sous-genres', 'Subgenres')}</h3>
   <table class="wt"><tr><th>${T('Sous-genre', 'Subgenre')}</th><th>${T('Période', 'Period')}</th><th>Description</th><th>${T('Artistes clés', 'Key artists')}</th></tr>${f.subs.map(sid => { const s = S[sid]; const ar = s.artists.map(x => A[x]).filter(a => pass(a));
     return `<tr><td class="t">${sLink(sid)}</td><td class="nowrap">${esc(s.era)}</td><td>${esc(s.desc)}</td><td>${ar.slice(0, 4).map(aLink).join(', ') || '<span class="meta">—</span>'}</td></tr>`; }).join('')}</table>`;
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
  const cc = {}; ar.forEach(a => cc[a.country] = (cc[a.country] || 0) + 1);
  const topC = Object.entries(cc).sort((a, b) => b[1] - a[1]).slice(0, 3).map(e => countryF(e[0]));
  const ns = { f: 0, x: 0, m: 0, n: 0, u: 0 }; ar.forEach(a => ns[sexOf(a)]++);
  return `<div class="crumb"><a href="#/">${T('Accueil', 'Home')}</a> › <a href="#/f/${f.id}">${esc(f.name)}</a> › ${esc(s.name)}</div>
  <h2>${esc(s.name)}</h2><div class="sub-t">${T('Sous-genre', 'Subgenre')} · ${esc(f.name)}</div>
  <table class="infobox"><caption>${esc(s.name)}</caption>
   <tr><th>${T('Famille', 'Family')}</th><td><a href="#/f/${f.id}">${esc(f.name)}</a></td></tr>
   <tr><th>${T('Période', 'Period')}</th><td>${esc(s.era)}</td></tr>
   <tr><th>${T('Origines', 'Origins')}</th><td>${topC.join(', ')}</td></tr>
   <tr><th>${T('Artistes', 'Artists')}</th><td>${ar.length}</td></tr>
   <tr><th>Composition</th><td>${['f', 'x', 'm', 'n', 'u'].filter(k => ns[k]).map(k => `${ns[k]} <span class="sx s-${k}">${ICO[k]}</span>`).join(' · ')}</td></tr>
   ${related.length ? `<tr><td colspan="2" class="hd">${T('Sous-genres voisins', 'Neighbouring subgenres')}</td></tr><tr><td colspan="2">${related.map(sLink).join(' · ')}</td></tr>` : ''}
  </table>
  <p class="lead"><b>${esc(s.name)}</b> (${esc(s.era)}) — ${esc(s.desc)}</p>
  <h3>${T('Discographie de base', 'Core discography')}</h3>
  <p class="hat">${T('Un album par artiste, pour entrer dans la scène.', 'One album per artist, to get into the scene.')}</p>
  <ol class="al">${shown.slice(0, 8).filter(a => a.albums[0]).map(a => `<li>${albumTxt(pickOf(a, id))} — ${aLink(a)}${listen(a, pickOf(a, id))}</li>`).join('')}</ol>
  <h3>${T('Artistes incontournables', 'Essential artists')}${shown.length !== ar.length ? ` <small>· ${shown.length}/${ar.length} ${T('avec les filtres', 'with the filters')}</small>` : ''}</h3>
  ${artistTable(shown, id)}
  <h3>${T('Voir aussi', 'See also')}</h3>
  <p>${T('Dans la famille', 'In the')} <a href="#/f/${f.id}">${esc(f.name)}</a>${T(' : ', ' family: ')}${f.subs.filter(x => x !== id).map(sLink).join(' · ')}</p>`;
}
const WHY = () => ({ e: T('lien éditorial', 'editorial link'), s: T('même scène', 'same scene') });
function artistPage(id) {
  const a = A[id]; if (!a) return notFound();
  const sims = a.sim.map(([b, why]) => ({ a: A[b], why })).filter(x => pass(x.a));
  const near = sims.filter(x => x.why !== 's');
  const scene = sims.filter(x => x.why === 's');
  const s0 = S[a.subs[0]];
  const fams = a.fam;
  // albums : sélection éditoriale d'abord (« par où commencer ») ; les albums repris des classements ensuite.
  // Pour un artiste venu des classements seulement, ses 3 albums les mieux classés servent de porte d'entrée.
  const albLi = x => `<li class="${albumFilter() && !albumOk(x) ? 'dim' : ''}">${albumTxt(x)}${(x.c || []).map(ctag).join(' ')}${listen(a, x)}</li>`;
  const ed = a.albums.filter(x => !x.ch), chA = a.albums.filter(x => x.ch);
  const start = ed.length ? ed : chA.slice(0, 3), more = ed.length ? chA : chA.slice(3);
  return `<div class="crumb"><a href="#/">${T('Accueil', 'Home')}</a> › <a href="#/f/${s0.family}">${esc(F[s0.family].name)}</a> › ${sLink(s0.id)} › ${esc(a.name)}</div>
  <h2>${esc(a.name)}</h2><div class="sub-t">${T('Fiche artiste', 'Artist page')}</div>
  <table class="infobox"><caption>${esc(a.name)}</caption>
   <tr><td colspan="2" class="hd">${T('Informations générales', 'General information')}</td></tr>
   <tr><th>${T('Origine', 'Origin')}</th><td>${countryF(a.country)}</td></tr>
   ${a.type ? `<tr><th>Type</th><td>${typeName(a.type)}</td></tr>` : ''}
   <tr><th>Composition</th><td>${sexSym(a)} ${sexTitle(a)}</td></tr>
   ${a.begin ? `<tr><th>${a.type === 'Person' ? T('Naissance', 'Born') : T('Actif depuis', 'Active since')}</th><td>${a.begin}</td></tr>` : ''}
   <tr><th>Genres</th><td>${a.subs.map(sLink).join('<br>')}</td></tr>
   <tr><th>${fams.length > 1 ? T('Familles', 'Families') : T('Famille', 'Family')}</th><td>${fams.map(x => `<a href="#/f/${x}">${esc(F[x].name)}</a>`).join(', ')}</td></tr>
  </table>
  <p class="lead"><b>${esc(a.name)}</b> ${T(`est ${kind(a)} (${esc(country(a.country))}), figure ${a.subs.length > 1 ? 'des scènes' : 'de la scène'} ${listFr(a.subs.map(sLink))}.`, `is ${kind(a)} (${esc(country(a.country))}), a key name in the ${listFr(a.subs.map(sLink))} scene${a.subs.length > 1 ? 's' : ''}.`)}</p>
  <h3>${T('Par où commencer', 'Where to start')}</h3>
  <ol class="al">${start.concat(more).map(albLi).join('')}</ol>
  ${near.length ? `<h3>${T('Artistes proches', 'Related artists')}</h3>${inl(near.map(x => `${aLink(x.a)} <small title="${esc(x.why.split('').map(w => WHY()[w]).join(' + '))}">(${esc(S[x.a.subs[0]].name)})</small>`))}` : ''}
  ${scene.length ? `<h3>${T('Même scène', 'Same scene')}</h3>${inl(scene.map(x => `${aLink(x.a)} <small>(${esc(country(x.a.country))})</small>`))}` : ''}`;
}

function render() {
  // ancienne adresse (identifiant renommé ou fiche fusionnée, ROUTE_ALIASES dans build.py ; #/r, recherche filtrée
  // jusqu'au 2026-12-05) : remplacée par la nouvelle, filtres gardés
  const old = route() === '#/r' ? '#/' : DB.alias[route()];
  if (old) { go(old, true); return; }
  const h = route();
  // page et identifiant de l'adresse ; un identifiant mal encodé (« % » isolé) devient introuvable
  const [, kind, id] = h.match(/^#\/([agf])\/(.+)/) || [];
  const key = id === undefined ? null : (() => { try { return decodeURIComponent(id); } catch (e) { return ''; } })();
  let m, html;
  if (kind === 'a') html = artistPage(key);
  else if (kind === 'g') html = subPage(key);
  else if (kind === 'f') html = famPage(key);
  else if (h.startsWith('#/classements')) html = chartsPage();
  else if (h.startsWith('#/a-propos')) html = aboutPage();
  else if (h === '#/api') html = apiPage();
  else if (h === '#/map') html = mapPage();
  else if (h === '#/') html = home();
  else html = notFound();  // route inconnue (en ligne, une adresse inconnue n'a pas de page : 404.html)
  const fl = [];
  const or = T(' ou ', ' or ');
  if (st.sty.length) fl.push(T('styles : ', 'styles: ') + esc(styTxt()));
  if (st.country.length) fl.push(T('pays : ', 'country: ') + esc(st.country.map(country).join(or)));
  if (st.sex.length) fl.push(T('composition : ', 'composition: ') + st.sex.map(k => sexName(k) + ' ' + `<span class="sx">${ICO[k]}</span>`).join(or));
  if (st.dec.length) fl.push(esc(decTxt()));
  if (st.canon) fl.push(T('album classé ★', 'ranked album ★'));
  const banner = fl.length ? `<div class="filt">${T('Filtres actifs', 'Active filters')} — ${fl.join(' · ')} · <a href="#" id="clearf">${T('effacer', 'clear')}</a></div>` : '';
  const fam = kind === 'a' && A[key] ? S[A[key].subs[0]].family : kind === 'g' && S[key] ? S[key].family
    : kind === 'f' && F[key] ? key : null;
  setFam($('#main'), fam);
  // titre de l'onglet : nom de la page affichée
  const ttl = kind ? ({ a: A, g: S, f: F }[kind][key]?.name || T('Page introuvable', 'Page not found'))
    : h.startsWith('#/classements') ? T('Classement des albums', 'Album ranking')
    : h.startsWith('#/a-propos') ? T('À propos', 'About') : h === '#/api' ? 'API' : h === '#/map' ? T('Carte du monde', 'World map')
    : h !== '#/' ? T('Page introuvable', 'Page not found')
    : anyFilter() ? T('Recherche filtrée', 'Filtered search') : null;
  document.title = (ttl ? ttl + ' — ' : '') + 'Musica Incognita';
  // pied de page : signature, puis liens gris vers les pages annexes et le dépôt, séparés par des barres
  const footL = [['#/a-propos', T('À propos', 'About')], ['#/classements', T('Classement des albums', 'Album ranking')], ['#/map', T('Carte', 'Map')], ['#/api', 'API']]
    .map(([u, t]) => `<a href="${u}">${t}</a>`).concat(ext(REPO, 'GitHub'));
  $('#main').innerHTML = '<div class="w">' + banner + html + `<footer class="foot"><div>Made with <span class="heart" aria-label="love">♥</span> and Claude Code</div>
  <nav class="foot-nav" aria-label="${T('Pied de page', 'Footer')}">${footL.join('<span aria-hidden="true">|</span>')}</nav></footer></div>`;
  // en-tête de page (fil d'Ariane, titre, sous-titre) dans un bandeau teinté ; tableaux dans un cadre défilant
  const w = $('#main .w'), h2 = w.querySelector(':scope>h2');
  if (h2) { const ph = document.createElement('div'); ph.className = 'ph'; const cr = w.querySelector(':scope>.crumb'), su = h2.nextElementSibling;
    h2.before(ph); [cr, h2, su && su.classList.contains('sub-t') ? su : null].filter(Boolean).forEach(e => ph.append(e)); }
  w.querySelectorAll('table.wt').forEach(t => { const d = document.createElement('div'); d.className = 'tbl'; t.before(d); d.append(t); });
  document.querySelectorAll('.sx:empty').forEach(e => e.innerHTML = ICO[e.className.match(/s-(\w)/)[1]]);
  w.querySelectorAll('.clip').forEach(c => { const li = [...c.querySelectorAll('li')];
    if (li.length ? new Set(li.map(l => l.offsetTop)).size <= 2 : c.scrollHeight <= c.clientHeight + 2) { c.classList.add('fits'); return; }
    const b = document.createElement('button'); b.className = 'all'; b.textContent = T('Afficher tout', 'Show all');
    b.onclick = () => { const o = c.classList.toggle('open'); b.textContent = o ? T('Réduire', 'Show less') : T('Afficher tout', 'Show all'); }; c.after(b); });
  if (h === '#/map') mountMap();
  rowsObs.disconnect(); w.querySelectorAll('[data-rows]').forEach(c => rowsObs.observe(c));  // premier appel immédiat : rowsClip
  fillSelects(); tree(); saveUrl(); fixLinks($('#main')); fixLinks($('#tree'));
  $('#rank').classList.toggle('on', h.startsWith('#/classements'));
  $('#mapbtn').classList.toggle('on', h === '#/map');
  // libellés des colonnes, affichés devant chaque cellule quand les tableaux passent en fiches (mobile)
  document.querySelectorAll('#main table.wt').forEach(t => { if (t.rows[1]?.cells[0]?.dataset.l !== undefined) return; const hd = [...t.rows[0].cells].map(c => c.textContent);
    [...t.rows].slice(1).forEach(r => [...r.cells].forEach((c, i) => c.dataset.l = hd[i] || '')); });
  const nf = st.country.length + st.dec.length + st.sex.length + st.sty.length + (st.canon ? 1 : 0);
  $('#menu .badge').textContent = nf || '';
  $('#menu').setAttribute('aria-label', T('Filtres', 'Filters') + (nf ? ` (${nf})` : ''));
  const rm = $('#resMore'); if (rm) rm.onclick = () => { const y = window.scrollY; resultLimit += 300; render(); window.scrollTo(0, y); };
  const cm = $('#chartMore'); if (cm) cm.onclick = () => { const y = window.scrollY; chartLimit += 100; render(); window.scrollTo(0, y); };
  const c = $('#clearf'); if (c) c.onclick = e => { e.preventDefault(); $('#reset').click(); };
}
function onFilter() {
  st.sex = [...document.querySelectorAll('#fSex input:checked')].map(i => i.value); st.canon = $('#fCanon').checked ? '1' : '';
  resetLimits(); render();
}
['#fCanon'].forEach(s => $(s).addEventListener('change', onFilter));
document.querySelectorAll('#fSex input').forEach(i => i.addEventListener('change', onFilter));
const resetFilters = () => { st.country = []; st.dec = []; st.sex = []; st.sty = []; st.canon = ''; resetLimits(); };
$('#brand').onclick = e => { e.preventDefault(); resetFilters();
  if (route() !== '#/') go('#/'); else render(); };
$('#reset').onclick = () => { resetFilters(); render(); };
// au hasard : filtres réinitialisés, puis un artiste tiré dans toute la base
$('#rnd').onclick = () => { resetFilters();
  const l = DB.artists, h = '#/a/' + l[Math.floor(Math.random() * l.length)].id;
  go(h); };
// ancien lien en #/… saisi dans la barre d'adresse : converti en chemin
window.addEventListener('hashchange', () => { if (location.hash.startsWith('#/')) go(location.hash, true); });
window.addEventListener('popstate', () => { drawer(false); readFilters(); render(); focusPage(); });
// un clic sur un lien interne change de page sans recharger (clic du milieu, Ctrl, Cmd : comportement normal)
document.addEventListener('click', e => {
  if (e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
  const a = e.target.closest('a[href^="/"]'); if (!a || a.target || a.hasAttribute('download')) return;
  const p = a.getAttribute('href').split('?')[0];
  if (/^\/(assets|docs)\//.test(p) || /\.[a-z0-9]+$/i.test(p)) return;
  e.preventDefault(); go(p); });
// mobile : tiroir des filtres. Fermé, ses champs sont hors d'atteinte (inert) ; ouvert, c'est le reste de la page
const mobile = matchMedia('(max-width:800px)');
function drawer(open, focus) {
  const was = document.body.classList.contains('nav');
  document.body.classList.toggle('nav', open); $('#menu').setAttribute('aria-expanded', open);
  $('#side').inert = mobile.matches && !open;
  document.querySelectorAll('header, main, footer').forEach(x => x.inert = open);
  if (focus && open) $('#close').focus(); else if (focus && was && !open) $('#menu').focus();
}
drawer(false);
mobile.addEventListener('change', () => drawer(false));
$('#menu').onclick = () => drawer(true, true);
document.addEventListener('keydown', e => { if (e.key === 'Escape' && document.body.classList.contains('nav')) drawer(false, true); });
// après une navigation : focus sur le titre de la nouvelle page (clavier, lecteur d'écran)
function focusPage() { const h = $('#main h2'); if (h) { h.setAttribute('tabindex', '-1'); h.focus({ preventScroll: true }); } }
// ordinateur : colonne des filtres repliable (menu burger), état mémorisé
function sideState(off) { document.body.classList.toggle('side-off', off); const b = $('#burger'); b.setAttribute('aria-expanded', !off);
  b.dataset.frTitle = off ? 'Afficher les filtres' : 'Masquer les filtres'; b.dataset.enTitle = off ? 'Show filters' : 'Hide filters'; b.title = T(b.dataset.frTitle, b.dataset.enTitle); }
sideState(store.get('mi-side') === 'off');
// ouverture et fermeture animées : largeur de la colonne avant et après le changement, puis transition de l'une à l'autre
// (la colonne de la grille suit, le contenu de la page glisse) ; contenu des filtres en fondu à l'ouverture
$('#burger').onclick = () => {
  const a = $('#side'), off = !document.body.classList.contains('side-off'), w0 = a.getBoundingClientRect().width;
  a.getAnimations().forEach(x => x.cancel());
  sideState(off); store.set('mi-side', off ? 'off' : 'on');
  const w1 = a.getBoundingClientRect().width, css = getComputedStyle(document.documentElement);
  if (w0 === w1 || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const opt = { duration: parseFloat(css.getPropertyValue('--dur-side')) * 1000, easing: css.getPropertyValue('--ease-side').trim() };
  a.classList.add('anim');
  a.animate([{ width: `${w0}px` }, { width: `${w1}px` }], opt).finished.then(() => a.classList.remove('anim'), () => {});
  if (!off) a.querySelectorAll('.side-main,.side-foot').forEach(x => x.animate([{ opacity: 0 }, { opacity: 1 }], opt));
};
$('#close').onclick = $('#ov').onclick = () => drawer(false, true);

// ---------- recherche ----------
const IDX = [];
function buildIdx() { IDX.length = 0;
DB.artists.forEach(a => { IDX.push({ k: norm(a.name), h: '#/a/' + a.id, l: `${esc(a.name)} <span class="meta">· ${esc(S[a.subs[0]].name)}</span>` });
  a.albums.forEach(x => IDX.push({ k: norm(x.t), h: '#/a/' + a.id, l: `${esc(x.t)} <span class="meta">· ${T('album de', 'album by')} ${esc(a.name)}</span>`, w: 1 })); });
DB.subgenres.forEach(s => IDX.push({ k: norm(s.name), h: '#/g/' + s.id, l: `<b>${esc(s.name)}</b> <span class="meta">· ${T('sous-genre', 'subgenre')} (${esc(F[s.family].name)})</span>`, w: -1 }));
DB.families.forEach(f => IDX.push({ k: norm(f.name), h: '#/f/' + f.id, l: `<b>${esc(f.name)}</b> <span class="meta">· ${T('famille', 'family')}</span>`, w: -2 })); }
buildIdx();
// changement de langue : pas de rechargement, la page est recalculée
document.querySelectorAll('.lsw button').forEach(b => b.onclick = () => { if (b.dataset.l === LANG) return;
  LANG = b.dataset.l; store.set('mi-lang', LANG); applyLang(); buildIdx(); render(); paintTheme(); });
// mode jour / nuit : suit le système tant qu'on n'a pas choisi ; le choix est mémorisé (mi-theme)
const darkMq = matchMedia('(prefers-color-scheme: dark)');
const curTheme = () => document.documentElement.dataset.theme || (darkMq.matches ? 'dark' : 'light');
function paintTheme() {
  const dark = curTheme() === 'dark', b = $('#theme'),
    svg = p => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${p}</svg>`;
  b.innerHTML = dark ? svg('<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4"/>')
    : svg('<path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/>');
  b.title = dark ? T('Passer en mode jour', 'Switch to light mode') : T('Passer en mode nuit', 'Switch to dark mode');
  b.setAttribute('aria-label', b.title);
  // barre du navigateur (mobile) : les deux <meta name="theme-color"> suivent le système ; thème choisi au bouton :
  // tous deux prennent la couleur de ce thème (couleurs d'origine gardées dans data-c)
  const metas = [...document.querySelectorAll('meta[name="theme-color"]')];
  metas.forEach(m => { m.dataset.c ??= m.content; });
  const col = metas.find(m => m.media.includes(dark ? 'dark' : 'light'))?.dataset.c;
  metas.forEach(m => { m.content = document.documentElement.dataset.theme && col ? col : m.dataset.c; });
}
$('#theme').onclick = () => { const t = curTheme() === 'dark' ? 'light' : 'dark';
  document.documentElement.dataset.theme = t; store.set('mi-theme', t); paintTheme(); };
darkMq.addEventListener('change', paintTheme);
paintTheme();
let sel = 0;
$('#q').addEventListener('input', e => {
  const q = norm(e.target.value.trim());
  if (q.length < 2) { closeSugg(); return; }
  const r = IDX.map(x => ({ x, i: x.k.indexOf(q) })).filter(o => o.i >= 0)
    .sort((a, b) => (a.i === 0 ? 0 : 1) - (b.i === 0 ? 0 : 1) || (a.x.w || 0) - (b.x.w || 0) || a.x.k.length - b.x.k.length).slice(0, 12);
  sel = 0;
  $('#sugg').innerHTML = r.map((o, i) => `<a href="${o.x.h}" id="sugg-${i}" role="option" aria-selected="${!i}" class="${i ? '' : 'on'}">${o.x.l}</a>`).join('') || `<a class="meta">${T('Aucun résultat', 'No results')}</a>`;
  fixLinks($('#sugg')); $('#sugg').classList.add('open'); $('#q').setAttribute('aria-expanded', 'true');
  if (r.length) $('#q').setAttribute('aria-activedescendant', 'sugg-0'); else $('#q').removeAttribute('aria-activedescendant');
});
$('#q').addEventListener('keydown', e => {
  if (e.key === 'Escape') return close();
  // liste fermée (moins de 2 caractères, clic ailleurs) : ni flèches ni Entrée sur des suggestions périmées
  const items = $('#sugg').classList.contains('open') ? [...$('#sugg').querySelectorAll('a[href]')] : [];
  if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && items.length) { e.preventDefault(); sel = (sel + (e.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length;
    items.forEach((x, i) => { x.classList.toggle('on', i === sel); x.setAttribute('aria-selected', i === sel); }); $('#q').setAttribute('aria-activedescendant', items[sel].id); }
  if (e.key === 'Enter' && items[sel]) { go(items[sel].getAttribute('href')); close(); }
});
function closeSugg() { $('#sugg').classList.remove('open'); $('#sugg').innerHTML = ''; $('#q').setAttribute('aria-expanded', 'false'); $('#q').removeAttribute('aria-activedescendant'); }
function close() { closeSugg(); $('#q').value = ''; $('#q').blur(); }
$('#sugg').addEventListener('click', () => setTimeout(close, 0));
// clic ailleurs : liste fermée (aria-expanded, aria-activedescendant compris), la saisie reste
document.addEventListener('click', e => { if (!e.target.closest('.searchwrap')) closeSugg(); });
// « / » : aller à la recherche, sauf en tapant dans un champ
document.addEventListener('keydown', e => { if (e.key === '/' && !e.target.closest('input, textarea, select, [contenteditable]')) { e.preventDefault(); $('#q').focus(); } });
fixLinks(document);  // liens fixes de l'en-tête et de la colonne (une fois)
render();
