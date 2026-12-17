// Pages du site principal (familles, sous-genres, artistes, classement) ; le reste de l'application est dans app.js
// la base (assets/db.js, window.MI_DB) est compacte (voir compact() dans scripts/build.py) : on rétablit la structure
// de data/db.json (objets, identifiants)
const TYPES = { P: 'Person', G: 'Group', C: 'Choir', O: 'Orchestra', H: 'Character', X: 'Other' };
const ART_KEYS = ['id', 'name', 'country', 'comp', 'albums', 'subs', 'sim', 'begin', 'end', 'type'], ALB_KEYS = ['t', 'y', 'c', 'k', 'ch'];
// identifiant d'un artiste tiré de son nom : même calcul que slug() dans scripts/build.py
const slug = s => s.normalize('NFKD').replace(/[^\x00-\x7f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '')
  || 'a-' + [...s].map(c => c.codePointAt(0).toString(16)).join('');
// tableau de valeurs -> objet (null = champ absent)
const obj = (r, keys) => { const o = {}; keys.forEach((k, i) => { if (r[i] != null) o[k] = r[i]; }); return o; };
function unpack(d) {
  d.artists = d.artists.map(r => { const a = obj(r, ART_KEYS); a.id = a.id || slug(a.name);
    a.albums = a.albums.map(x => obj(x, ALB_KEYS)); a.subs = a.subs.map(i => d.subgenres[i].id); return a; });
  const ids = d.artists.map(a => a.id);
  d.artists.forEach(a => { if (a.type in TYPES) a.type = TYPES[a.type]; });
  d.artists.forEach(a => { a.sim = a.sim.map(x => typeof x === 'number' ? [ids[x], 's'] : [ids[x[0]], x[1]]); });
  d.subgenres.forEach(s => { s.artists = s.artists.map(i => ids[i]); });
  d.charts.albums.forEach(g => { if (typeof g.a === 'number') { g.ar = d.artists[g.a].name; g.a = ids[g.a]; } });
  return d;
}
const DB = unpack(window.MI_DB);
const A = byId(DB.artists), S = byId(DB.subgenres), F = byId(DB.families);
// la langue d'origine des données est conservée (.src) pour revenir à elle
DB.subgenres.forEach(s => s.src = [s.name, s.desc]); DB.families.forEach(f => f.src = f.name); DB.charts.lists.forEach(l => l.src = [l.name, l.short]);
function nameData(E) {
  DB.subgenres.forEach(s => { [s.name, s.desc] = E.subgenres[s.id] || s.src; });
  DB.families.forEach(f => { f.name = E.families[f.id] || f.src; });
  DB.charts.lists.forEach(l => { [l.name, l.short] = E.charts[l.id] || l.src; });
}
// une couleur par famille (intercalaires du bac à disques), reprise sur ses pages, pensée colonne par colonne :
// 1re colonne, du rouge à l'indigo : rock rouge, hard rock, heavy metal & grunge bordeaux (entre le
//   rouge et le noir), metal noir, punk orange, blues bleu, jazz indigo foncé (à mi-chemin du blues et de
//   la soul), country & folk bleu jean ;
// 2e colonne, marron, rose, violet et jaune : Hip-Hop, Rap, R&B marron, pop rose, pop asiatique rose corail, chanson francophone magenta, soul & funk violet, électronique jaune, drum & bass jaune-vert,
//   bass music olive ;
// 3e colonne, du vert au bleu azur : Afrique vert, Amérique latine émeraude, reggae turquoise, Europe de l'Ouest & du Nord bleu canard,
//   Europe de l'Est & Balkans bleu azur,
//   Moyen-Orient & Asie pétrole, classique moderne gris, musique classique beige.
// tone : ton calculé (noir, bordeaux, marron, bleu jean, olive, pétrole, gris, beige) au lieu d'une couleur vive ; light : aplat clair imposé ;
// l : clarté imposée (texte clair et aplat).
const FAM_COLOR = { rock: { h: 25 }, 'hard-rock-heavy-metal-grunge': { h: 20, tone: 'burgundy' }, metal: { h: 0, tone: 'black' }, punk: { h: 50 }, 'country-folk': { h: 250, tone: 'denim' },
  'soul-funk': { h: 308 }, jazz: { h: 286, l: .42 }, blues: { h: 264 },
  pop: { h: 352, light: true }, 'asian-pop': { h: 12, light: true }, 'french-chanson-pop': { h: 328 }, electronic: { h: 95 }, 'drum-bass': { h: 112 },
  'bass-music': { h: 105, tone: 'olive' }, 'hip-hop-rap-rnb': { h: 55, tone: 'brown' },
  africa: { h: 146 }, 'latin-america': { h: 165 }, 'reggae-caribbean': { h: 190 }, 'western-northern-europe': { h: 212 }, 'eastern-europe-balkans': { h: 234 },
  'middle-east-maghreb-asia': { h: 195, tone: 'petrol' }, 'modern-classical-experimental': { h: 0, tone: 'grey' },
  'classical-music': { h: 80, tone: 'ivory' } };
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
// tons : noir (metal), bordeaux (hard rock, heavy metal & grunge : fonds un peu moins teintés, k), marron (Hip-Hop, Rap, R&B), bleu jean (country), olive (bass music), pétrole (Moyen-Orient), gris (classique moderne), beige (musique classique : aplat beige sous texte foncé, assez soutenu en clair pour se détacher du fond --f-2, texte et filets taupe) ; l'aplat noir s'éclaircit un peu en thème sombre pour rester visible
const TONES = { black: h => ({ fcl: 'oklch(.30 0 0)', fcd: 'oklch(.84 0 0)', fsl: 'oklch(.20 0 0)', fsd: 'oklch(.34 0 0)' }),
  burgundy: h => ({ fcl: `oklch(.42 .155 ${h})`, fcd: `oklch(.75 .12 ${h})`, fsl: `oklch(.39 .148 ${h})`, fsd: `oklch(.41 .15 ${h})`, k: .75 }),
  grey: h => ({ fcl: 'oklch(.47 0 0)', fcd: 'oklch(.77 0 0)', fsl: 'oklch(.53 0 0)', fsd: 'oklch(.53 0 0)' }),
  denim: h => ({ fcl: `oklch(.46 .10 ${h})`, fcd: `oklch(.77 .09 ${h})`, fsl: `oklch(.53 .105 ${h})`, fsd: `oklch(.53 .105 ${h})` }),
  olive: h => ({ fcl: `oklch(.45 .09 ${h})`, fcd: `oklch(.80 .10 ${h})`, fsl: `oklch(.45 .09 ${h})`, fsd: `oklch(.45 .09 ${h})` }),
  ivory: h => ({ fcl: `oklch(.50 .045 ${h})`, fcd: `oklch(.88 .035 ${h})`, fsl: `oklch(.84 .06 ${h})`, fsd: `oklch(.88 .035 ${h})`, ink: true }),
  petrol: h => ({ fcl: `oklch(.45 .08 ${h})`, fcd: `oklch(.80 .08 ${h})`, fsl: `oklch(.45 .085 ${h})`, fsd: `oklch(.45 .085 ${h})` }),
  brown: h => ({ fcl: `oklch(.44 .09 ${h})`, fcd: `oklch(.76 .08 ${h + 5})`, fsl: `oklch(.45 .095 ${h})`, fsd: `oklch(.45 .095 ${h})` }) };
// échelle de la famille (--f-1 à --f-4) : même clarté que les gris --g-1 à --g-4 de src/style.css, teintée ; la règle des deux
// niveaux (un élément, deux niveaux au-dessus de son fond) vaut donc entre gris et couleurs. Tons peu colorés : teinte réduite d'autant
const SCALE = [[.968, .022, .228, .025], [.933, .045, .279, .04], [.897, .07, .328, .05], [.861, .095, .379, .06]];
const famScale = (h, k = 1) => { const c = (l, t) => `oklch(${l} ${Math.min(t * k, cMax(l, h)).toFixed(3)} ${h})`;
  return SCALE.map(([l, t, ld, td], i) => `--f-${i + 1}:light-dark(${c(l, t)},${c(ld, td)})`).join(';'); };
const famVars = c => { const { h, tone, light, l } = typeof c === 'number' ? { h: c } : c;
  if (tone) { const t = TONES[tone](h); return `--fcl:${t.fcl};--fcd:${t.fcd};--fsl:${t.fsl};--fsd:${t.fsd};--on-fs:${t.ink ? 'var(--ink)' : 'var(--on-fc)'};${famScale(h, t.k || Math.min(1, t.fcl.split(' ')[1] / .12))}`; }
  const fcl = vivid(l || .49, .21, h), so = l ? { css: vivid(l, 1, h) } : solid(h, light);
  return `--fcl:${fcl};--fcd:${vivid(.75, .18, h)};--fsl:${so.css};--fsd:${so.css};--on-fs:${so.ink ? 'var(--ink)' : 'var(--on-fc)'};${famScale(h)}`; };
// couleurs de famille : une feuille de style générée au chargement (règles [data-fam=<famille>]), sans attribut style ;
// la teinte par défaut (45°) est déclarée dans le :root de src/style.css
// filet multicolore : les couleurs vives des familles, rangées par teinte à partir du rouge (valeur recopiée dans le :root
// de src/style.css, pour l'affichage avant ce script et le catalogue : test_filet_multicolore_recopie)
(() => { const st = document.createElement('style'); st.id = 'fam-colors';
  st.textContent = ':root{--rainbow:linear-gradient(90deg,' + DB.families.map(f => FAMC[f.id]).filter(c => !c.tone)
    .map(c => c.h).sort((a, b) => ((a - 20 + 360) % 360) - ((b - 20 + 360) % 360)).map(h => vivid(.66, .22, h)).join(',') + ')}\n'
    + DB.families.map(f => `[data-fam="${f.id}"]{${famVars(FAMC[f.id])}}`).join('\n');
  document.head.append(st); })();
// clé de la recherche globale : sans accents, majuscules, espaces ni ponctuation (« dr dre » trouve « Dr. Dre »,
// « ac dc » « AC/DC », « clin d oeil » « Clin d'Œil ») ; « & » vaut « and » ; lettres de tous les alphabets gardées ;
// rien que de la ponctuation (« !!! ») : gardée telle quelle
const searchKey = s => norm(s).replace(/œ/g, 'oe').replace(/æ/g, 'ae').replace(/ß/g, 'ss').replace(/&/g, 'and')
  .replace(/[^\p{L}\p{N}]/gu, '') || norm(s).replace(/\s/g, '');
DB.artists.forEach((a, i) => { a.order = i; a.fam = [...new Set(a.subs.map(s => S[s].family))]; });

// provenance d'une fiche artiste (famille ou sous-genre, en route), gardée dans l'entrée d'historique (state.from : suit
// Précédent / Suivant et le rechargement, pas les liens partagés) : un artiste de plusieurs familles s'affiche dans la
// couleur et le fil d'Ariane de celle d'où l'on vient
const fromOf = r => /^#\/(subgenre|family)\//.test(r) ? r : null;
// sous-genre sous lequel la fiche s'affiche : celui d'où l'on vient, sinon son premier de la même famille, sinon son premier
function artSub(a) {
  const [, word, id] = (history.state?.from || '').match(/^#\/(subgenre|family)\/(.+)/) || [];
  if (word === 'subgenre' && a.subs.includes(id)) return id;
  const fam = word === 'subgenre' ? S[id]?.family : id;
  return a.subs.find(x => S[x].family === fam) || a.subs[0];
}
// sous-genre annoncé pour un artiste proche x de la fiche de a, affichée sous s, et sous lequel sa fiche s'ouvrira : s s'il
// en est, sinon un de la même famille (la couleur est gardée), sinon un sous-genre commun à a et x, sinon son premier
function simSub(a, s, x) {
  const pts = y => (y === s ? 4 : 0) + (S[y].family === S[s].family ? 2 : 0) + (a.subs.includes(y) ? 1 : 0);
  return x.subs.reduce((best, y) => pts(y) > pts(best) ? y : best);
}
// provenance donnée par la page affichée ; d'une fiche à l'autre (artistes proches), le sous-genre de la fiche quittée
function pageFrom() {
  const r = route(), a = A[(r.match(/^#\/artist\/(.+)/) || [])[1]];
  return a ? '#/subgenre/' + artSub(a) : fromOf(r);
}
// page ouverte dans un nouvel onglet : provenance lue dans l'adresse de la page d'origine
if (!history.state && document.referrer.startsWith(location.origin + '/'))
  history.replaceState({ from: fromOf(toRoute(new URL(document.referrer).pathname)) }, '');
// ---------- filtres ----------
// pays et décennies : sélection multiple, combinée en OU à l'intérieur du filtre
// composition : codes des seeds (f, fx, m, nb), u = non vérifiée (vide dans les seeds) ; mêmes codes dans l'adresse (comp=)
const COMPS = ['f', 'fx', 'm', 'nb', 'u'];
const st = { country: [], comp: [], decade: [], subgenre: [], ranked: '' };  // noms des paramètres de l'adresse
// page du classement agrégé, par centaines (0 : rangs 1 à 100), gardée dans l'adresse (?page=2 pour la deuxième)
let chartPage = 0;
const KNOWN = { country: c => Object.hasOwn(DB.countries, c), comp: k => COMPS.includes(k), decade: d => /^(0|1[0-9]{2}0|20[0-9]0)$/.test(d), subgenre: x => x in S };
// nombre d'artistes d'un sous-genre, d'une famille, avec les autres filtres (arbre de la colonne)
const subCounts = () => { const ok = DB.artists.filter(a => pass(a, 'subgenre'));
  return { sub: id => S[id].artists.filter(x => pass(A[x], 'subgenre')).length, fam: f => ok.filter(a => a.fam.includes(f.id)).length }; };
function pass(a, ignore) {
  if (st.country.length && ignore !== 'country' && !st.country.includes(a.country)) return false;
  if (st.subgenre.length && ignore !== 'subgenre' && !a.subs.some(x => st.subgenre.includes(x))) return false;
  if (st.comp.length && ignore !== 'comp' && !st.comp.includes(compOf(a))) return false;
  if ((st.ranked || st.decade.length) && !a.albums.some(x => albumOk(x, ignore))) return false;
  return true;
}
// critères qui portent sur les albums : album classé, décennie de sortie
// décennies ; les œuvres d'avant 1900 (musique classique) sont regroupées sous « 0 », affiché « Avant 1900 »
const decadeOf = x => !x.y ? '' : x.y < 1900 ? '0' : String(Math.floor(x.y / 10) * 10);
const decadeName = d => d === '0' ? T('filters.before_1900') : T('filters.decade', { d });
const albumOk = (x, ignore) => (!st.ranked || x.c) && (!st.decade.length || ignore === 'decade' || st.decade.includes(decadeOf(x)));
const albumFilter = () => st.ranked || st.decade.length;
const decadeTxt = () => T('filters.albums_from', { decades: orList(st.decade.map(decadeName)) });
// styles : familles et sous-genres cochés, combinés en OU ; une famille cochée = tous ses sous-genres
const subgenreTxt = () => { const fams = DB.families.filter(f => f.subs.every(x => st.subgenre.includes(x)));
  const rest = st.subgenre.filter(x => !fams.some(f => f.subs.includes(x)));
  return orList(fams.map(f => f.name).concat(rest.map(x => S[x].name))); };
function fillSelects() {
  const cnt = (key, fn) => { const m = {}; DB.artists.filter(a => pass(a, key)).forEach(a => fn(a).forEach(k => m[k] = (m[k] || 0) + 1)); return m; };
  const cc = cnt('country', a => [a.country]);
  multi('#msCountry', 'country', Object.keys(DB.countries).sort((x, y) => country(x).localeCompare(country(y), LANG)), cc, { label: country, pre: flagOf });
  const dc = cnt('decade', a => [...new Set(a.albums.filter(x => x.y && albumOk(x, 'decade')).map(decadeOf))]);
  multi('#msDecade', 'decade', Object.keys(dc).concat(st.decade).filter((v, i, l) => l.indexOf(v) === i).sort(), dc, { label: d => { const t = decadeName(d); return t[0].toUpperCase() + t.slice(1); } });
  const sc = cnt('comp', a => [compOf(a)]);
  document.querySelectorAll('#fComp input').forEach(i => { i.checked = st.comp.includes(i.value); i.parentNode.querySelector('.cnt').textContent = sc[i.value] || 0; });
  $('#fRanked').checked = !!st.ranked;
  // sections repliables : nombre de choix actifs à côté du titre, visible même repliée
  $('#foldComp .fold-n').textContent = st.comp.length || ''; $('#foldSubgenre .fold-n').textContent = st.subgenre.length || '';
}
// ---------- rendus ----------
// composition : f = femme ou groupe exclusivement féminin, x = groupe mixte, n = personne non binaire, m = homme ou groupe
// exclusivement masculin (vérifié), u = non vérifiée (composition vide dans la base : jamais « homme par défaut »)
const compOf = a => a.comp || 'u';
// nature de l'artiste d'après MusicBrainz (les six valeurs de TYPES)
const isGroup = a => a.type === 'Group' || a.type === 'Orchestra' || a.type === 'Choir' || (a.type !== 'Person' && compOf(a) === 'fx');
const compName = k => ({ f: T('comp.female'), fx: T('comp.mixed'), m: T('comp.male'), nb: T('comp.non_binary'), u: T('comp.unverified') })[k];
const compTitle = a => { const k = compOf(a), g = isGroup(a);
  return k === 'u' ? T('comp.title_unverified') : k === 'nb' ? T('comp.title_non_binary') : k === 'fx' ? T('comp.title_mixed_band') : k === 'f' ? (g ? T('comp.title_female_band') : T('comp.title_woman')) : (g ? T('comp.title_male_band') : T('comp.title_man')); };
// étoile des albums classés : même dessin au trait que les icônes des boutons (carte, dé), en --gold (.star)
const ICO_STAR = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3.2l2.7 5.5 6.1.9-4.4 4.3 1 6.1L12 17.1 6.6 20l1-6.1-4.4-4.3 6.1-.9z"/></svg>';
const compTip = a => compOf(a) === 'u' ? '' : compTitle(a);  // rien si la composition n'est pas vérifiée
const compSym = a => `<span class="inline-ico comp-${compOf(a)}" title="${compTitle(a)}">${ICO[compOf(a)]}</span>`;
const compMark = a => ' ' + compSym(a);
// from : sous-genre d'où l'on ouvrira la fiche (data-from, lu au clic), sinon la page affichée
const aLink = (a, from) => `<a href="#/artist/${a.id}"${from ? ` data-from="#/subgenre/${from}"` : ''}>${esc(a.name)}</a>${compMark(a)}`;
const sLink = id => `<a href="#/subgenre/${id}">${esc(S[id].name)}</a>`;
const pickOf = (a, sub) => { const p = a.albums[(S[sub] && S[sub].picks && S[sub].picks[a.id]) || 0];
  return p && albumFilter() && !albumOk(p) ? (a.albums.find(x => albumOk(x)) || p) : p; };
// étoile d'un album classé : noms des classements au survol ; sur la fiche artiste (id), bouton qui affiche ou masque
// la ligne des badges de classement (#id), masquée au départ pour alléger la liste
const star = (x, id) => !x || !x.c ? '' : id
  ? ` <button type="button" class="star" aria-expanded="false" aria-controls="${id}" title="${esc(x.c.map(chartName).join(' · '))}" aria-label="${T('artist.show_rankings')}">${ICO_STAR}</button>`
  : ` <span class="star" title="${esc(x.c.map(chartName).join(' · '))}">${ICO_STAR}</span>`;
const albumTxt = (x, id) => x ? `<i>${esc(x.t)}</i> (${x.y || '?'})${x.k ? `<span class="tag">${esc(({ compil: T('album.kind_compil'), BO: T('album.kind_soundtrack'), live: T('album.kind_live'), EP: T('album.kind_ep') })[x.k] || x.k)}</span>` : ''}${star(x, id)}` : '';
const listen = (a, x) => { if (!a || !x) return '';
  const q = encodeURIComponent(a.name.replace(/\s*\([^)]*\)$/, '') + ' ' + x.t.replace(/\s*\[[^\]]*\]/g, ''));
  return listenBtn(q); };
// étoile de la fiche artiste : affiche ou masque les classements de l'album (étoile pleine quand ils sont visibles)
document.addEventListener('click', e => { const b = e.target.closest('button.star[aria-controls]'); if (!b) return;
  const on = b.getAttribute('aria-expanded') !== 'true';
  b.setAttribute('aria-expanded', on); $('#' + b.getAttribute('aria-controls')).hidden = !on;
  b.setAttribute('aria-label', T(on ? 'artist.hide_rankings' : 'artist.show_rankings')); });
// badge de classement : « RS 21e #3 » -> « Rolling Stone XXIe #3 », nom complet au survol
// « rs-500 #5 » (identifiant interne) -> « Rolling Stone 500 #5 » (nom court traduit) ; nom complet en infobulle
const chartOf = c => { const m = c.match(/^(.*) #(\d+)$/), l = m && DB.charts.lists.find(x => x.id === m[1]); return l ? [l, m[2]] : null; };
const chartName = c => { const o = chartOf(c); return o ? o[0].short + ' #' + o[1] : c; };
const ctag = c => { const o = chartOf(c);
  return `<span class="tag c" title="${esc(o ? o[0].name : c)}">${esc(chartName(c))}</span>`; };
// pastilles ; fams : famille de chacune (ses liens en prennent la couleur), sinon celle de la page ; tips : infobulle de
// chacune (son lien couvre toute la pastille : les infobulles de ses éléments ne s'afficheraient pas)
const inl = (items, fams, tips) => items.length ? `<ul class="inl">${items.map((x, i) => `<li${fams ? ` data-fam="${fams[i]}"` : ''}${tips ? ` title="${esc(tips[i])}"` : ''}>${x}</li>`).join('')}</ul>` : '';
// tableau d'artistes ; sub : sous-genre du tableau, ou fonction qui donne celui de chaque artiste (colonne Sous-genre en
// plus) ; max : lignes affichées, les suivantes repliées (data-more)
function artistTable(list, sub, max = Infinity) {
  if (!list.length) return `<p class="empty">${T('table.none')}</p>`;
  // libellés des colonnes posés ici (cellules en fiches sur mobile) plutôt que par render() : tableaux volumineux
  const hd = [T('common.artist'), T('common.origin'), T('table.album_to_start'), T('common.subgenre')], col = typeof sub === 'function';
  const l = i => ` data-l="${esc(hd[i])}"`;
  return `<table class="wt tall"><tr>${hd.slice(0, col ? 4 : 3).map(h => `<th>${h}</th>`).join('')}<th class="lk"></th></tr>` +
    list.map((a, i) => { const s = col ? sub(a) : sub;
      return `<tr${i >= max ? ' data-more hidden' : ''}><td class="t"${l(0)}>${aLink(a)}</td><td class="nowrap"${l(1)}>${countryF(a.country)}</td><td${l(2)}>${albumTxt(pickOf(a, s))}</td>${col ? `<td${l(3)}>${sLink(s)}</td>` : ''}<td class="lk">${listen(a, pickOf(a, s))}</td></tr>`; }).join('') + '</table>';
}
// ---------- classement agrégé ----------
const CHART_PAGE = 100;  // albums par page du classement agrégé
function chartsPage() {
  const C = DB.charts, L = Object.fromEntries(C.lists.map(l => [l.id, l]));
  const short = id => (L[id] && L[id].short) || id;
  // filtres : seuls les albums de la base dont l'artiste et l'album passent les filtres restent affichés (rang global conservé)
  const ok = g => { if (!anyFilter()) return true; const a = g.a && A[g.a]; if (!a || !pass(a)) return false;
    const x = a.albums.find(y => y.t === g.t); return !albumFilter() || (x && albumOk(x)); };
  const list = C.albums.filter(ok);
  const cnt = {}; C.albums.forEach(g => cnt[g.r] = (cnt[g.r] || 0) + 1);
  const pages = Math.ceil(list.length / CHART_PAGE);
  chartPage = Math.min(chartPage, Math.max(0, pages - 1));
  const from = chartPage * CHART_PAGE;
  // manque de place pour toutes les centaines sur une ligne : le CSS montre « première, précédente » et « suivante, dernière » à chaque
  // bout, et les centaines défilent entre les deux
  const step = (d, to, label, d1) => `<button class="btn ic sz-sm nav" type="button" data-step="${d}" data-page="${to}" aria-label="${label}" title="${label}"${to === chartPage || to < 0 || to >= pages ? ' disabled' : ''}>${ic(`<path d="${d1}"/>`)}</button>`;
  // une page par centaine : « 101-200 » sans filtre ; avec des filtres, les rangs globaux qu'elle couvre (« 3-510 »)
  const pager = pages > 1 ? `<nav class="pager" aria-label="${T('charts.pages')}">${step('first', 0, T('charts.page_first'), 'M12 6l-6 6 6 6M19 6l-6 6 6 6')}${step('previous', chartPage - 1, T('charts.page_previous'), 'M15 6l-6 6 6 6')}<div class="pg-strip">${Array.from({ length: pages }, (_, i) => {
    const last = Math.min(list.length, (i + 1) * CHART_PAGE);
    const r = anyFilter() ? `${list[i * CHART_PAGE].r}-${list[last - 1].r}` : `${i * CHART_PAGE + 1}-${last}`;
    return `<button class="btn sz-sm${i === chartPage ? ' solid' : ''}" type="button" data-page="${i}"${i === chartPage ? ' aria-current="page"' : ''}>${r}</button>`; }).join('')}</div>${step('next', chartPage + 1, T('charts.page_next'), 'M9 6l6 6-6 6')}${step('last', pages - 1, T('charts.page_last'), 'M5 6l6 6-6 6M12 6l6 6-6 6')}</nav>` : '';
  const rows = list.slice(from, from + CHART_PAGE).map(g => { const a = g.a && A[g.a];
    return `<tr><td class="r">${g.r}${cnt[g.r] > 1 ? ` <span class="eq">${T('charts.tied')}</span>` : ''}</td>
      <td class="t"><i>${esc(g.t)}</i>${g.y ? ` (${g.y})` : ''}</td>
      <td${a ? ` data-fam="${S[a.subs[0]].family}"` : ''}>${a ? aLink(a) : esc(g.ar)}</td>
      <td class="p">${g.ranks.map(([l, p]) => `<span title="${esc(L[l].name)}">${esc(short(l))} #${p}</span>`).join(', ')}</td>
      <td class="lk">${listen(a || { name: g.ar }, { t: g.t })}</td></tr>`; }).join('');
  const big = [...C.lists].sort((x, y) => y.n - x.n);  // les plus longs d'abord : sur mobile, la suite est coupée
  return `<div class="crumb"><a href="#/">${T('common.home')}</a> › ${T('charts.aggregate_ranking')}</div>
  <h2>${T('charts.title')}</h2><div class="sub-t"><span class="intro">${T('charts.subtitle', { n: C.albums.length, k: C.lists.length })}</span> <span class="lists">${big.map((l, i) => `<span>${i ? ', ' : ''}<span title="${esc(l.name)}">${esc(l.short)}</span></span>`).join('')}</span>${anyFilter() ? `<span class="match"><span class="sep"> · </span>${T('charts.matching', { n: list.length })}</span>` : ''}</div>
  ${pager}
  ${list.length ? `<table class="wt rk"><tr><th class="r">${T('charts.rank')}</th><th>${T('common.album')}</th><th>${T('common.artist')}</th><th>${T('charts.positions')}</th><th class="lk"></th></tr>${rows}</table>` : `<p class="empty">${T('charts.none')}</p>`}
  ${pager}`;
}
// ---------- à propos : sources, licences ----------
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
// documentation de l'API statique (scripts/api.py, docs/api.md) ; les fichiers sont servis à côté de cette page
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
  <pre class="code"><code>curl ${base}artists/the-beatles.json</code></pre>
  <pre class="code"><code>${esc(js)}</code></pre>
  <h3>${T('api.rules')}</h3>
  <ul>
  <li>${T('api.rule_get')}</li>
  <li>${T('api.rule_cors')}</li>
  <li>${T('api.rule_updates')}</li>
  <li>${T('common.license')} ${ext(REPO + '/blob/main/LICENSE-DATA.md', 'CC BY 4.0')} : ${T('api.rule_license')}
  ${T('api.full_documentation')} : ${ext(REPO + '/blob/main/' + T('api.documentation_file'), T('api.documentation_file'))}.</li>
  </ul>`;
}
// cartes de familles : colonnes fixes, déplier une carte ne fait rien changer de colonne. Familles proches ensemble,
// les plus grandes en tête, chaque famille satellite juste sous sa grande famille : guitares, blues, jazz et country,
// puis rap, pop, soul et électronique, puis musiques du monde. La colonne du milieu est en deux groupes : sur trois colonnes, l'un sous
// l'autre ; sur deux, rap, pop et soul finissent la première, l'électronique commence la seconde. Une famille absente de la table va à la fin.
const FAM_COLS = [['rock', 'hard-rock-heavy-metal-grunge', 'metal', 'punk', 'blues', 'jazz', 'country-folk'],
  ['hip-hop-rap-rnb', 'pop', 'asian-pop', 'french-chanson-pop', 'soul-funk'], ['electronic', 'drum-bass', 'bass-music'],
  ['reggae-caribbean', 'latin-america', 'africa', 'middle-east-maghreb-asia', 'western-northern-europe', 'eastern-europe-balkans', 'modern-classical-experimental', 'classical-music']];
// ---------- carte du monde (#/map) ----------
// niveaux de couleur : seuils ronds, à peu près logarithmiques (1-4, 5-9, 10-24, 25-49, 50-99, 100-499, 500 et plus) ;
// le palier à 25 partage la tranche la plus peuplée (31 pays de 10 à 49 artistes, en décembre 2026)
const MAP_STEPS = [1, 5, 10, 25, 50, 100, 500];
const MAP_TITLE = () => T('common.artists');  // légende
const mapCounts = () => { const m = {}; DB.artists.filter(a => pass(a, 'country')).forEach(a => m[a.country] = (m[a.country] || 0) + 1); return m; };
const nArt = n => T('common.n_artists', { n });
function mapPage() {
  const cnt = mapCounts(), top = Object.keys(cnt).sort((x, y) => cnt[y] - cnt[x]).slice(0, 60);
  const list = c => DB.artists.filter(a => a.country === c && pass(a));
  return `<div class="crumb"><a href="#/">${T('common.home')}</a> › ${T('common.map')}</div>
  <h2>${T('common.world_map')}</h2><div class="sub-t">${T('map.help')}</div>
  <div id="mapbox"><p class="empty">${T('map.loading')}</p></div>
  ${st.country.length ? st.country.map(c => { const l = list(c);
    return `<h3>${countryF(c)} <small>· ${nArt(l.length)}</small></h3>${l.length
      ? `<div data-rows="3">${inl(l.map(a => `${aLink(a)} <small>${esc(S[a.subs[0]].name)}</small>`), null, l.map(compTip))}</div>`
      : `<p class="empty">${T('map.none')}</p>`}`; }).join('')
  : `<h3>${T('map.top_countries')}</h3>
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
  const b = document.createElement('button'), label = () => c.classList.contains('open') ? T('common.show_less')
    : T('common.show_others', { n: hid.length });
  b.className = 'all'; b.textContent = label(); b.onclick = () => { c.classList.toggle('open'); b.textContent = label(); }; c.after(b);
}
const rowsW = new WeakMap(), rowsObs = new ResizeObserver(es => es.forEach(({ target: c, contentRect: r }) => {
  if (rowsW.get(c) !== r.width) { rowsW.set(c, r.width); rowsClip(c); } }));  // largeur seule : masquer change la hauteur
// sous-titre du classement : sur mobile, trois lignes au plus (line-clamp) ; les noms qui n'y tiennent pas en entier sont masqués et
// « … » (classe cut) suit le dernier nom complet. Sur ordinateur, la liste est dans le fil du texte (clientHeight : 0) : rien à couper ;
// Firefox lui donne quand même un scrollHeight, Chromium non
function listsClip() {
  const c = $('.ph .lists'); if (!c) return;
  const it = [...c.children], over = () => c.clientHeight && c.scrollHeight > c.clientHeight + 1;
  it.forEach(x => x.hidden = false); c.classList.remove('cut');
  for (let i = it.length - 1; i > 0 && over(); i--) { it[i].hidden = true; c.classList.add('cut'); }
}
// centaine en cours au milieu de la bande qui défile ; from : position de départ, pour un glissement depuis la page précédente
function stripAt(from) {
  document.querySelectorAll('.pg-strip').forEach(s => { const c = s.querySelector('[aria-current]'), left = c.offsetLeft - s.offsetLeft - (s.clientWidth - c.offsetWidth) / 2;
    if (from === undefined || matchMedia('(prefers-reduced-motion: reduce)').matches) { s.scrollLeft = left; return; }
    s.scrollLeft = from; s.scrollTo({ left, behavior: 'smooth' }); });
}
const listsObs = new ResizeObserver(() => { listsClip(); stripAt(); });  // observe l'en-tête : la liste elle-même change de hauteur quand on la coupe
document.fonts.addEventListener('loadingdone', listsClip);
const famCols = () => { const F = Object.fromEntries(DB.families.map(f => [f.id, f])), placed = new Set(FAM_COLS.flat());
  const cols = FAM_COLS.map(c => c.filter(id => F[id]).map(id => F[id]));
  cols[cols.length - 1].push(...DB.families.filter(f => !placed.has(f.id))); return [cols.slice(0, 2), cols.slice(2)]; };  // deux moitiés
// sous-genres d'une tuile : du plus au moins fourni en artistes, par ordre alphabétique (langue affichée) à égalité
const bySize = ids => [...ids].sort((x, y) => S[y].artists.length - S[x].artists.length || S[x].name.localeCompare(S[y].name, LANG));
const famSize = f => new Set(f.subs.flatMap(id => S[id].artists)).size;  // artistes de la famille, chacun compté une fois
// tri des tuiles : par famille (colonnes fixes, FAM_COLS), ou de la plus à la moins fournie en artistes, alors
// ligne par ligne (.flat) ; à égalité, le nombre de sous-genres tranche, puis l'ordre alphabétique. Les cartes sont déplacées, pas refaites : celles dépliées le restent.
// Gardé pendant la visite
let homeSort = 'family';
function homeTiles() {
  const cols = $('.cols'), sort = $('#homeSort'); if (!sort) return;
  const tiles = [...cols.querySelectorAll('.portal')].map(el => ({ el, col: el.parentNode, f: F[el.dataset.fam] }));
  const paint = () => {
    const flat = homeSort === 'artists'; cols.classList.toggle('flat', flat);
    if (flat) cols.append(...[...tiles].sort((a, b) => famSize(b.f) - famSize(a.f) || b.f.subs.length - a.f.subs.length || a.f.name.localeCompare(b.f.name, LANG)).map(t => t.el));
    else tiles.forEach(t => t.col.append(t.el));
    sort.querySelectorAll('button').forEach(b => { const on = b.dataset.v === homeSort; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); }); };
  sort.onclick = e => { const v = e.target.closest('button')?.dataset.v; if (v) { homeSort = v; paint(); } };
  paint();
}
// icône de chaque famille (titres des tuiles de l'accueil) : un instrument, un objet ou un signe, au trait comme les autres icônes ; la clé de sol
// vient de la police Bravura (licence OFL, voir LICENSE-DATA.md)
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
  'modern-classical-experimental': '<path d="M11 21.5a9.5 9.5 0 1 1 9.5-9.5M11 21.5h11"/><circle cx="11" cy="7" r="2.3"/><circle cx="6.7" cy="14.5" r="2.3"/><circle cx="15.3" cy="14.5" r="2.3"/><path d="M20.5 12a9.5 9.5 0 0 1-9.5 9.5"/><circle cx="11" cy="12" r="1.1" fill="currentColor" stroke="none"/>',
  'classical-music': '<path d="M376 415C374 427 376 428 382 434C398 449 419 470 438 491C522 583 572 702 572 815C572 902 548 988 507 1048C492 1070 466 1098 455 1098C441 1098 410 1072 390 1050C316 968 292 843 292 739C292 681 299 616 306 575C308 563 309 561 297 551C233 498 164 437 112 373C43 287 0 194 0 87C0 -87 119 -252 364 -252C387 -252 413 -250 433 -246C444 -244 446 -243 448 -255C460 -322 475 -409 475 -456C475 -604 375 -622 316 -622C262 -622 236 -606 236 -593C236 -586 245 -583 268 -576C299 -567 335 -540 335 -482C335 -427 300 -380 239 -380C172 -380 132 -433 132 -495C132 -560 171 -658 322 -658C389 -658 519 -628 519 -458C519 -401 501 -306 490 -244C488 -232 489 -233 503 -227C604 -187 671 -102 671 11C671 139 577 252 430 252C404 252 404 252 401 270ZM470 943C503 943 530 916 530 861C530 792 497 728 419 650C403 634 379 611 356 591C349 585 345 586 343 599C339 625 337 659 337 691C337 847 409 943 470 943ZM361 262C364 243 364 244 346 238C258 208 201 129 201 44C201 -46 248 -110 316 -133C324 -136 336 -139 343 -139C351 -139 355 -134 355 -128C355 -121 347 -118 340 -115C298 -97 268 -54 268 -8C268 49 307 92 368 109C384 113 386 112 388 101L438 -197C440 -208 439 -208 424 -211C408 -214 388 -216 368 -216C193 -216 80 -119 80 20C80 79 90 158 173 252C233 319 279 356 326 394C336 402 338 401 340 390ZM430 103C428 115 429 118 441 117C522 110 589 42 589 -46C589 -109 551 -160 495 -188C483 -194 481 -194 479 -182Z" transform="translate(7.91 14.68) scale(0.0122 -0.0122)" fill="currentColor" stroke="none"/>' };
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
      .map(([v, n, t]) => `<button type="button" data-v="${v}" title="${t}">${n}</button>`).join('')}</div></div><div class="cols">${famCols().map(half => `<div class="half">${half.map(col => `<div class="col">${col.map(f => `<div class="portal" data-fam="${f.id}"><h4><a href="#/family/${f.id}">${famIco(f.id)}${esc(f.name)}<span>${T('common.n_subgenres', { n: f.subs.length })} - ${nArt(famSize(f))}</span></a></h4>
    <div class="clip">${inl(bySize(f.subs).map(id => `${sLink(id)} <small>${S[id].artists.length}</small>`))}</div></div>`).join('')}</div>`).join('')}</div>`).join('')}</div></div>`;
}
const RES_STEP = 300;  // artistes affichés par la recherche filtrée avant « Afficher la suite », et ajoutés à chaque clic
let resultLimit = RES_STEP;
const RES_TOP = 3;  // artistes affichés par sous-genre de la recherche filtrée, les autres derrière « Afficher plus »
const resOpen = new Set();  // sous-genres dont tous les artistes (« disc/… » : tous les albums de leur page) sont affichés : le restent après « Afficher la suite » ou au retour d'une fiche
// bandeaux repliables : au départ, familles dépliées et, dans chacune, le premier sous-genre seulement (les deux s'il n'y en a
// que deux) ; resFlip : adresses de ceux que l'on a changés, gardées de même
const resFlip = new Set();
const resBand = (cls, data, key, def, head, n, body) => `<details class="${cls}" ${data} data-key="${key}" data-def="${def}"${def !== resFlip.has(key) ? ' open' : ''}><summary>${head}<span>${nArt(n)}</span></summary>${body}</details>`;
// un filtre change la liste : « Afficher la suite » repart du début (recherche filtrée et classement agrégé), sous-genres
// et familles comme au départ
const resetLimits = () => { resultLimit = RES_STEP; chartPage = 0; resOpen.clear(); resFlip.clear(); };
function results() {
  const list = DB.artists.filter(a => pass(a));
  const parts = [];
  if (st.subgenre.length) parts.push(subgenreTxt());
  if (st.comp.length) parts.push(orList(st.comp.map(compName)));
  if (st.country.length) parts.push(orList(st.country.map(country)));
  if (st.decade.length) parts.push(decadeTxt());
  if (st.ranked) parts.push(T('results.ranked'));  // suivi de l'étoile (HTML) dans le sous-titre
  // familles de la plus représentée à la moins représentée, puis leurs sous-genres (ceux que le filtre garde) de même ; un
  // artiste n'apparaît qu'une fois par famille, dans le premier de ses sous-genres : chaque tour prend le sous-genre qui a le
  // plus d'artistes pas encore placés, les nombres affichés vont donc en décroissant (à égalité, ordre du site)
  const ok = new Set(list.map(a => a.id)), fams = new Map();
  DB.subgenres.forEach(s => { if (st.subgenre.length && !st.subgenre.includes(s.id)) return;
    const ids = s.artists.filter(id => ok.has(id)); if (!ids.length) return;
    if (!fams.has(s.family)) fams.set(s.family, []); fams.get(s.family).push({ s, ids }); });
  const groups = [...fams].map(([f, left]) => { const subs = [];
    while (left.length) { const top = left.reduce((m, b) => b.ids.length > m.ids.length ? b : m), put = new Set(top.ids); subs.push(top);
      left = left.filter(b => b !== top).map(b => ({ s: b.s, ids: b.ids.filter(id => !put.has(id)) })).filter(b => b.ids.length); }
    return { f, subs, n: subs.reduce((n, b) => n + b.ids.length, 0) }; }).sort((x, y) => y.n - x.n);
  // même règle que les albums d'une fiche : 3 artistes à partir de 5, tous jusqu'à 4 (le bouton n'en montrerait qu'un)
  const folds = b => b.ids.length > RES_TOP + 1, shown = b => folds(b) ? RES_TOP : b.ids.length;
  // familles entières jusqu'à environ resultLimit artistes affichés, puis bouton pour la suite : un filtre large reste rapide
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
const FAM_TOP = 10;  // artistes clés affichés d'abord, les autres derrière « Afficher tout »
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
  // en-tête : nombre de classements critiques, leurs éditeurs au survol (la liste complète serait trop longue)
  return `<div class="crumb"><a href="#/">${T('common.home')}</a> › ${esc(f.name)}</div><h2>${esc(f.name)}</h2>
   <div class="sub-t">${T('common.n_subgenres', { n: f.subs.length })} · ${nArt(Object.keys(pos).length)} · ${T('common.n_albums', { n: Object.keys(pos).reduce((n, x) => n + A[x].albums.length, 0) })}</div>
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
// discographie de base d'un sous-genre : les 10 premiers albums, puis « Afficher plus » (jamais pour un seul album caché,
// comme sur la fiche artiste) ; tri au choix : recommandés (ordre des seeds), du plus ancien au plus récent ou l'inverse,
// gardé d'un sous-genre à l'autre pendant la visite
const DISC_TOP = 10;
let discSort = 'rec';
function discList(id) {
  const ol = $('#discList'), more = $('#discMore'), sort = $('#discSort'), key = 'disc/' + id; if (!ol) return;
  const rec = [...ol.children], year = li => +li.dataset.y;
  const paint = () => {
    const way = discSort === 'old' ? 1 : -1, open = !more || resOpen.has(key);
    // à année égale, ordre recommandé ; sans année : à la fin, dans les deux sens
    const rows = discSort === 'rec' ? rec : [...rec].sort((a, b) => !year(a) - !year(b) || way * (year(a) - year(b)));
    rows.forEach((li, i) => li.hidden = !open && i >= DISC_TOP); ol.append(...rows);
    if (more) { more.setAttribute('aria-expanded', open); more.textContent = open ? T('common.show_less') : T('artist.show_more_albums', { n: rec.length - DISC_TOP }); }
    sort?.querySelectorAll('button').forEach(b => { const on = b.dataset.v === discSort; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); }); };
  if (sort) sort.onclick = e => { const v = e.target.closest('button')?.dataset.v; if (v) { discSort = v; paint(); } };
  if (more) more.onclick = () => { const o = !resOpen.has(key); resOpen[o ? 'add' : 'delete'](key); paint();
    if (!o) more.scrollIntoView({ block: 'center' }); };  // replié : le bouton reste sous les yeux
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
  const cc = {}; ar.forEach(a => cc[a.country] = (cc[a.country] || 0) + 1);
  const topC = Object.entries(cc).sort((a, b) => b[1] - a[1]).slice(0, 3).map(e => countryF(e[0]));
  const ns = Object.fromEntries(COMPS.map(k => [k, 0])); ar.forEach(a => ns[compOf(a)]++);
  return `<div class="crumb"><a href="#/">${T('common.home')}</a> › <a href="#/family/${f.id}">${esc(f.name)}</a> › ${esc(s.name)}</div>
  <h2>${esc(s.name)}</h2><div class="sub-t">${esc(s.desc)}</div>
  <div class="pg"><div class="pg-main">
  <h3 class="sec">${T('subgenre.core_discography')}${shown.length !== ar.length ? ` <small>· ${T('subgenre.shown_with_filters', { shown: shown.length, total: ar.length })}</small>` : ''}</h3>
  <div class="disc-h"><p class="hat">${T('subgenre.core_discography_note')}</p>${shown.length > 1 ? `<div class="lsw sz-sm" id="discSort" role="group" aria-label="${T('subgenre.sort_albums')}">
    ${[['rec', T('subgenre.sort_recommended')], ['old', T('subgenre.sort_oldest')], ['new', T('subgenre.sort_newest')]].map(([v, n]) => `<button type="button" data-v="${v}">${n}</button>`).join('')}</div>` : ''}</div>
  ${shown.length ? `<ol class="al plain" id="discList">${shown.filter(a => a.albums[0]).map(a => { const x = pickOf(a, id);
    return `<li data-y="${x.y || ''}"><span class="al-t">${albumTxt(x)}</span>${listen(a, x)}<div class="al-s"><div>${aLink(a)}</div><div>${countryF(a.country)}</div></div></li>`; }).join('')}</ol>${shown.length > DISC_TOP + 1 ? '<button class="all" id="discMore"></button>' : ''}` : `<p class="empty">${T('table.none')}</p>`}
  <h3 class="sec">${T('subgenre.other_in_family', { family: `<a href="#/family/${f.id}">${esc(f.name)}</a>` })}</h3>
  ${inl(f.subs.filter(x => x !== id).map(sLink)).replace('<ul ', '<ul id="famList" ')}</div>
  <div class="pg-info">
  <div class="pg-box"><table class="infobox"><caption>${T('common.general_information')}</caption>
    <tr><th>${T('common.family')}</th><td><a href="#/family/${f.id}">${esc(f.name)}</a></td></tr>
    <tr><th>${T('common.period')}</th><td>${esc(s.era)}</td></tr>
    <tr><th>${T('subgenre.origins')}</th><td>${topC.join(', ')}</td></tr>
    <tr><th>${T('common.artists')}</th><td>${ar.length}</td></tr>
    <tr><th>${T('common.composition')}</th><td>${COMPS.filter(k => ns[k]).map(k => `${ns[k]} <span class="inline-ico comp-${k}">${ICO[k]}</span>`).join(' · ')}</td></tr>
    ${related.length ? `<tr><td colspan="2"><div class="hd">${T('subgenre.neighbouring_subgenres')}</div>${related.map(sLink).join(' · ')}</td></tr>` : ''}
   </table></div>
  </div></div>`;
}
const WHY = () => ({ g: T('related.band_member'), b: T('related.band_member'), m: T('related.same_band'), p: T('related.family'), c: T('related.spouse'), e: T('related.editorial_link'), s: T('related.same_scene') });
function artistPage(id) {
  const a = A[id]; if (!a) return notFound();
  const sims = a.sim.map(([b, why]) => ({ a: A[b], why })).filter(x => pass(x.a));
  // artistes proches : groupe et membres, parents et conjoints, liens éditoriaux, puis même scène ; drapeau et genre de chacun
  const near = sims.filter(x => x.why !== 's');
  const scene = sims.filter(x => x.why === 's');
  const s0 = S[artSub(a)];
  // fiche affichée sous l'un de ses sous-genres : les artistes qui ne sont proches que par un autre passent à la fin,
  // sauf le groupe, puis ses autres membres, puis les parents et conjoints, toujours en tête
  const other = x => !/[gmpc]/.test(x.why) && !x.a.subs.includes(s0.id) && x.a.subs.some(y => a.subs.includes(y));
  const related = near.concat(scene).sort((x, y) => other(x) - other(y));
  const fams = a.fam;
  // albums : sélection éditoriale d'abord (« albums incontournables ») ; les albums repris des classements ensuite.
  // Pour un artiste venu des classements seulement, ses 3 albums les mieux classés servent de porte d'entrée.
  // album, puis lien d'écoute sur la même ligne ; classements sur une deuxième ligne, affichée par l'étoile
  // 5 albums ou plus : les 3 premiers, puis « Afficher plus » (4 albums ou moins : tous, le bouton n'en montrerait qu'un)
  const fold = a.albums.length >= 5;
  const albLi = (x, i) => `<li${fold && i >= 3 ? ' data-more hidden' : ''} class="${albumFilter() && !albumOk(x) ? 'dim' : ''}"><span class="al-t">${albumTxt(x, x.c?.length && 'alc-' + i)}</span>${listen(a, x)}${x.c?.length ? `<div class="al-c" id="alc-${i}" hidden>${x.c.map(ctag).join('')}</div>` : ''}</li>`;
  const ed = a.albums.filter(x => !x.ch), chA = a.albums.filter(x => x.ch);
  // album mis en avant dans le sous-genre affiché (picks, choix des seeds) : en tête
  const pick = a.albums[s0.picks?.[a.id]], albs = (ed.length ? ed.concat(chA) : chA).sort((x, y) => (y === pick) - (x === pick));
  return `<div class="crumb"><a href="#/">${T('common.home')}</a> › <a href="#/family/${s0.family}">${esc(F[s0.family].name)}</a> › ${sLink(s0.id)} › ${esc(a.name)}</div>
  <h2>${esc(a.name)}</h2>${bandLine(a)}
  <div class="pg"><div class="pg-main">
  <section class="art-s"><h3 class="sec">${T('artist.essential_albums', { n: a.albums.length })}</h3>
  <ol class="al">${albs.map(albLi).join('')}</ol>
  ${fold ? `<button class="all" id="albMore" aria-expanded="false">${T('artist.show_more_albums', { n: a.albums.length - 3 })}</button>` : ''}</section>
  ${sims.length ? `<section class="art-s"><h3 class="sec">${T('artist.related_artists')}</h3>${inl(related.map(x => ({ ...x, s: simSub(a, s0.id, x.a) })).map(x => `${aLink(x.a, x.s)} <span>${flagOf(x.a.country)}</span><small>${esc(S[x.s].name)}</small>`), related.map(x => S[simSub(a, s0.id, x.a)].family),
    related.map(x => [compTip(x.a), country(x.a.country), x.why.split('').map(w => WHY()[w]).join(' + ')].filter(Boolean).join(' · '))).replace('<ul class="inl">', '<ul class="inl" id="simList">')}</section>` : ''}</div>
  <div class="pg-info">
  <div class="pg-box"><table class="infobox"><caption>${T('common.general_information')}</caption>
    ${wikiRow(a)}
    ${infoRow(T('common.origin'), countryF(a.country), 2, country(a.country))}
    ${infoRow(T('common.composition'), `${compSym(a)} ${compTitle(a)}`, 1, compTitle(a))}
    ${lifeRow(a)}
    ${infoRow(T('artist.genres'), a.subs.map(sLink).join(', '), 2, a.subs.map(x => S[x].name).join(', '))}
    ${infoRow(fams.length > 1 ? T('artist.families') : T('common.family'), fams.map(x => `<a href="#/family/${x}">${esc(F[x].name)}</a>`).join(', '), 2, fams.map(x => F[x].name).join(', '))}
   </table></div>
  </div></div>`;
}

// sous-titre de la fiche : groupe(s) d'un artiste solo, ou tous les membres d'un groupe qui ont leur fiche (liens « g »
// des artistes proches, sans égard aux filtres) ; sans lien, ligne vide gardée : même bandeau pour tous les artistes
function bandLine(a) {
  // b : l'autre artiste est son groupe ; g : c'est un de ses membres. Le type de MusicBrainz ne suffit pas : King Diamond y est un groupe
  const part = (code, key) => { const l = a.sim.filter(([, why]) => why.includes(code)).map(([b]) => `<a href="#/artist/${b}">${esc(A[b].name)}</a>`);
    return l.length ? T(key, { n: l.length, v: l.join(', ') }) : ''; };
  return `<div class="sub-t">${[part('b', 'artist.bands'), part('g', 'artist.solo_members')].filter(Boolean).join(' · ')}</div>`;
}

// sous-domaines de Wikipédia qui ne sont pas des codes de langue valides (cantonais…) ; un autre inconnu s'affiche tel quel
const WIKI_TAGS = { 'zh-yue': 'yue', 'zh-min-nan': 'nan', 'zh-classical': 'lzh', 'bat-smg': 'sgs', 'fiu-vro': 'vro', 'roa-rup': 'rup' };
const wikiLang = l => { try { return new Intl.DisplayNames(LOCALE, { type: 'language' }).of(WIKI_TAGS[l] || l); } catch (e) { return l; } };
// article Wikipédia (Wikidata, par l'identifiant MusicBrainz ; build.py wiki_links()) : dans la langue choisie, sinon
// en anglais, sinon dans une autre langue, signalée après le titre ; un duo sans article commun a celui de chacun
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
// ligne de l'infobox de la fiche artiste : 6 lignes toujours présentes (pas de type : la composition dit groupe ou personne), de même hauteur pour tous les artistes ; valeur
// sur n lignes réservées (1 : composition, année ; 2 : Wikipédia, origine, genres, famille), coupée au-delà (texte entier en infobulle) ;
// valeur absente : mention grise
// naissance et décès d'une personne, formation et séparation d'un groupe : une seule ligne (nature inconnue : libellé neutre)
const lifeRow = a => {
  const [start, span] = a.type === 'Person' ? ['artist.born', 'artist.born_died'] : a.type ? ['artist.formed', 'artist.active_years'] : ['artist.born_or_formed', 'artist.active_years'];
  return infoRow(T(a.end ? span : start), a.end && a.end !== a.begin ? `${a.begin || '?'} – ${a.end}` : a.begin, 1);
};
const infoRow = (label, html, n, title = '', none = T('artist.not_available')) =>
  `<tr class="l${n}"><th>${label}</th><td><div class="v"${title ? ` title="${esc(title)}"` : ''}>${html || `<span class="na">${none}</span>`}</div></td></tr>`;

// liste en ligne repliée sur FOLD_ROWS lignes (une de moins s'il ne restait qu'un élément caché), suivie de « Afficher plus (n) » / « Réduire » ; repliée, elle se
// recalcule quand sa largeur change (lignes qui tiennent selon la largeur de l'écran)
const FOLD_ROWS = 3;
function foldRows(ul, label) {
  const b = Object.assign(document.createElement('button'), { className: 'all' }); b.setAttribute('aria-expanded', 'false'); ul.after(b);
  const fit = () => { if (b.getAttribute('aria-expanded') === 'true') return;
    const li = [...ul.children]; li.forEach(l => l.hidden = false);
    const tops = [...new Set(li.map(l => l.offsetTop))].sort((x, y) => x - y), from = k => tops[k] === undefined ? [] : li.filter(l => l.offsetTop >= tops[k]);
    // jamais « Afficher plus (1) » : un seul élément caché, on replie une ligne plus tôt (comme les albums : 3 sur 5 et plus)
    let hide = from(FOLD_ROWS); if (hide.length === 1) hide = from(FOLD_ROWS - 1);
    hide.forEach(l => l.hidden = true); b.hidden = !hide.length; b.textContent = label(hide.length); };
  b.onclick = () => { const o = b.getAttribute('aria-expanded') !== 'true'; b.setAttribute('aria-expanded', o);
    if (o) { [...ul.children].forEach(l => l.hidden = false); b.textContent = T('common.show_less'); } else fit(); };
  new ResizeObserver(fit).observe(ul);
  fit(); document.fonts.ready.then(fit);  // les polices du site (texte, drapeaux) changent la largeur des éléments : recalcul à leur arrivée
}

// filtres actifs, dits en tête de page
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
  if (h.startsWith('#/ranking')) return { html: chartsPage(), title: T('common.album_ranking'), roll: true };
  if (h.startsWith('#/about')) return { html: aboutPage(), title: T('common.about'), stay: h === '#/about' };
  if (h === '#/api') return { html: apiPage(), title: 'API', stay: true };
  if (h === '#/map') return { html: mapPage(), title: T('common.world_map'), roll: true };
  if (h === '#/') return { html: home(), title: anyFilter() ? T('common.filtered_search') : '', stay: true };
  return lost;
}
function afterRender(h, w, word, key) {
  document.querySelectorAll('.inline-ico:empty').forEach(e => e.innerHTML = ICO[e.className.match(/\bcomp-(f|fx|m|nb|u)\b/)[1]]);
  w.querySelectorAll('.clip').forEach(c => { const li = [...c.querySelectorAll('li')];
    if (li.length ? new Set(li.map(l => l.offsetTop)).size <= +getComputedStyle(c).getPropertyValue('--clip-lines') : c.scrollHeight <= c.clientHeight + 2) { c.classList.add('fits'); return; }
    const b = document.createElement('button'); b.className = 'all'; b.textContent = T('page.show_all');
    b.onclick = () => { const o = c.classList.toggle('open'); b.textContent = o ? T('common.show_less') : T('page.show_all'); }; c.after(b); });
  homeTiles();
  const sl = $('#simList'); if (sl) foldRows(sl, n => T('artist.show_more_artists', { n }));
  const famL = $('#famList'); if (famL) foldRows(famL, n => T('subgenre.show_more_subgenres', { n }));
  if (word === 'subgenre') discList(key);
  const fm = $('#famMore');  // artistes clés repliés d'une famille
  if (fm) fm.onclick = () => { const o = fm.getAttribute('aria-expanded') !== 'true';
    w.querySelectorAll('tr[data-more]').forEach(r => r.hidden = !o); fm.setAttribute('aria-expanded', o);
    fm.textContent = o ? T('common.show_less') : T('page.show_all');
    if (!o) fm.scrollIntoView({ block: 'center' }); };  // replié : le bouton reste sous les yeux
  w.querySelectorAll('details[data-key]').forEach(d => d.ontoggle = () => resFlip[d.open === (d.dataset.def === 'true') ? 'delete' : 'add'](d.dataset.key));
  w.querySelectorAll('.fres>.all').forEach(b => b.onclick = () => {  // artistes repliés d'un sous-genre de la recherche filtrée
    const o = b.getAttribute('aria-expanded') !== 'true'; resOpen[o ? 'add' : 'delete'](b.dataset.sub);
    [...b.parentNode.querySelectorAll('tr')].slice(1 + RES_TOP).forEach(r => r.hidden = !o); b.setAttribute('aria-expanded', o);
    b.textContent = o ? T('common.show_less') : T('artist.show_more_artists', { n: +b.dataset.n });
    if (!o) b.scrollIntoView({ block: 'center' }); });  // replié : le bouton reste sous les yeux
  const am = $('#albMore');  // albums repliés de la fiche artiste
  if (am) am.onclick = () => { const o = am.getAttribute('aria-expanded') !== 'true';
    w.querySelectorAll('ol.al li[data-more]').forEach(li => li.hidden = !o); am.setAttribute('aria-expanded', o);
    am.textContent = o ? T('common.show_less') : T('artist.show_more_albums', { n: A[key].albums.length - 3 }); };
  listsObs.disconnect(); if ($('.ph .lists')) { listsClip(); stripAt(); listsObs.observe($('header')); }
  rowsObs.disconnect(); w.querySelectorAll('[data-rows]').forEach(c => rowsObs.observe(c));  // premier appel immédiat : rowsClip
  const rm = $('#resMore'); if (rm) rm.onclick = () => { const y = window.scrollY; resultLimit = +rm.dataset.n + RES_STEP; render(); window.scrollTo(0, y); };
  // changement de page du classement : la page reste en place depuis la barre du haut ; depuis celle du bas, retour
  // à la barre du haut (sous l'en-tête fixe), pour lire la nouvelle page depuis son début
  document.querySelectorAll('.pager [data-page]').forEach(b => b.onclick = () => {
    const bar = b.closest('.pager'), bottom = bar !== $('.pager'), y = window.scrollY, d = b.dataset.step, x = bar.querySelector('.pg-strip').scrollLeft;
    chartPage = +b.dataset.page; render(); stripAt(x);
    const top = $('.pager');
    // le focus du clavier reste sur la flèche (la centaine en cours s'il n'y a plus de page de ce côté)
    if (d) ($(`.pager [data-step="${d}"]:enabled`) || top.querySelector('[aria-current]')).focus({ preventScroll: true });
    if (!bottom) { window.scrollTo(0, y); return; }
    // mobile : le titre et son filet restent collés sous l'en-tête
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

// ---------- recherche ----------
// ce qui a une page (pas les albums), en trois groupes toujours dans cet ordre : familles, sous-genres, artistes
function buildIdx() {
  const row = (kind, x, name, meta) => ({ k: searchKey(x.name), h: `#/${kind}/${x.id}`, l: name + (meta ? ` <span class="meta">· ${esc(meta)}</span>` : '') });
  IDX = [
    { id: 'family', title: T('search.families'), rows: DB.families.map(f => row('family', f, `<b>${esc(f.name)}</b>`)) },
    { id: 'subgenre', title: T('search.subgenres'), rows: DB.subgenres.map(s => row('subgenre', s, `<b>${esc(s.name)}</b>`, F[s.family].name)) },
    { id: 'artist', title: T('common.artists'), rows: DB.artists.map(a => row('artist', a, esc(a.name), S[a.subs[0]].name)) }];
}
function findRows(text) {
  const q = searchKey(text);
  // une seule lettre : le nom exact seulement (« X »), sinon rien
  const hit = q.length > 1 ? x => x.k.includes(q) : x => x.k === q;
  if (!q || (q.length < 2 && !IDX.some(g => g.rows.some(hit)))) return null;
  // dans un groupe : les noms qui commencent par la saisie d'abord, puis les plus courts
  return IDX.flatMap(g => g.rows.filter(hit)
    .sort((a, b) => !a.k.startsWith(q) - !b.k.startsWith(q) || a.k.length - b.k.length).map(x => ({ ...x, g: g.id, exact: x.k === q })));
}
