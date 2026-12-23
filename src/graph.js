// ---------- genealogy of the subgenres (#/graph, #/graph/<family or subgenre>), main site only ----------
// Trial of version 4.1, kept apart so that it can be removed easily. Links: data/lineage.txt (S[id].from and F[id].from: parents, the main one first).
// Three views, one drawing (drawGraph): the families; a family (its subgenres and where they come from); a subgenre
// (its ancestors above, its descendants below), as a family tree read from top to bottom. A click on a box makes it the centre.
const KIDS = {}; DB.subgenres.forEach(s => s.from.forEach(p => (KIDS[p] = KIDS[p] || []).push(s.id)));
const kidsOf = id => KIDS[id] || [];
// main line: first parent of each, back to a starting point (delta blues › … › death metal)
const mainLine = id => { const l = [id]; while (S[l[0]].from.length) l.unshift(S[l[0]].from[0]); return l; };
const GRAPH = { w: 140, h: 54, gx: 14, thin: 6, pad: 4, gap: 16, track: 7, r: 5, port: 10, tip: 4 };  // box, space between boxes, room of a line going through a row; space above and below the horizontal lines, between them, rounded corners, space between two lines arriving at a box, half-width of an arrowhead
const GRAPH_UP = 3, GRAPH_DOWN = 2, GRAPH_COL = 12;  // generations shown around a subgenre; beyond the first one, only if it has at most GRAPH_COL boxes
const GRAPH_KIDS = 12;  // direct descendants shown before “Show all”
let graphAll = null, graphW = 1000;  // subgenre whose direct descendants are all shown; width available for the drawing

// generations: each box one below its last parent; a box without a parent goes right above its first child, or at the very top if it is in “top”
function graphRanks(ids, links, fit, top) {
  const up = {}, down = {}, rank = {}; ids.forEach(x => { up[x] = []; down[x] = []; });
  links.forEach(([a, b]) => { up[b].push(a); down[a].push(b); });
  const depth = x => rank[x] ?? (rank[x] = up[x].length ? Math.max(...up[x].map(depth)) + 1 : 0);
  ids.forEach(depth);
  ids.forEach(x => { if (!top.has(x) && !up[x].length && down[x].length) rank[x] = Math.min(...down[x].map(y => rank[y])) - 1; });
  // a generation wider than the page takes several rows, the boxes without a descendant first (the others stay close to theirs)
  const row = {}; let r = 0;
  uniq(ids.map(x => rank[x])).sort((a, b) => a - b).forEach(k => {
    const l = ids.filter(x => rank[x] === k).sort((a, b) => !!down[a].length - !!down[b].length), n = Math.ceil(l.length / fit), per = Math.ceil(l.length / n);
    l.forEach((x, i) => { row[x] = r + Math.floor(i / per); }); r += n; });
  return row;
}
// positions: a link longer than one row goes through a point in each row crossed, between the boxes; the links of one parent share it, like a trunk
// fit: boxes per row; if the lines between them make the drawing wider than the page, one box fewer
function graphLayout(ids, links, top) {
  let best = null; GRAPH.w = graphW < 480 ? 132 : 140;  // phone: two boxes and the lines beside them
  for (let fit = Math.max(2, Math.floor((graphW - 2 * GRAPH.pad + GRAPH.gx) / (GRAPH.w + GRAPH.gx))), n = 0; fit > 1 && n < 3; fit--, n++) {
    const g = graphTry(ids, links, fit, top); if (!best || g.w < best.w) best = g; if (best.w <= graphW) break; }
  return best;
}
function graphTry(ids, links, fit, top) {
  const row = graphRanks(ids, links, fit, top), rows = [], N = {}, mean = l => l.reduce((t, x) => t + x, 0) / l.length;
  const add = (id, r, w) => { N[id] = { id, r, w, x: 0, near: [[], []] }; (rows[r] = rows[r] || []).push(N[id]); return N[id]; };
  ids.forEach(x => add(x, row[x], GRAPH.w));
  const tie = (p, q) => { if (!p.near[1].includes(q)) { p.near[1].push(q); q.near[0].push(p); } };
  const paths = links.map(([a, b, main]) => { const pts = [N[a]];
    for (let r = row[a] + 1; r < row[b]; r++) pts.push(N[`${a}>${r}`] || add(`${a}>${r}`, r, GRAPH.thin));
    pts.push(N[b]); pts.slice(1).forEach((p, i) => tie(pts[i], p)); return { a, b, main, pts }; });
  // order in each row: average position of the neighbours, back and forth
  const place = l => l.forEach((n, i) => { n.o = (i + .5) / l.length; });
  rows.forEach(place);
  for (let k = 0; k < 16; k++) { const side = k % 2;
    (side ? [...rows].reverse() : rows).forEach(l => { l.forEach(n => { n.m = n.near[side].length ? mean(n.near[side].map(x => x.o)) : n.o; }); l.sort((a, b) => a.m - b.m); place(l); }); }
  // as close as possible to the neighbours, without overlapping (boxes that would overlap move together, around their average) or leaving the drawing
  rows.forEach(l => { let x = l[0].w / 2; l.forEach((n, i) => { x += i ? (l[i - 1].w + n.w) / 2 + GRAPH.gx : 0; n.off = x; }); l.w = x + l.at(-1).w / 2; });
  const wide = Math.max(...rows.map(l => l.w)), W = Math.max(wide, graphW - 2 * GRAPH.pad);
  // an only child of an only parent goes exactly below it (straight line): it follows it on the way down, its parent follows it
  // on the way up (otherwise the whole tree drifts), and the neighbours give way (last pass: down)
  const only = n => n.near[0].length === 1 && n.near[0][0].near[1].length === 1;
  const span = () => { const l = rows.flat(); return [Math.min(...l.map(n => n.x - n.w / 2)), Math.max(...l.map(n => n.x + n.w / 2))]; };
  for (const free of [true, false]) {  // held within the width of the page only if the drawing goes beyond it when left free
    rows.forEach(l => l.forEach(n => { n.x = n.off + (W - l.w) / 2; }));
    for (let k = 0; k < 25; k++) (k % 2 ? [...rows].reverse() : rows).forEach(l => { const groups = [];
      l.forEach(n => { const up = k % 2, stick = up ? n.near[1].length === 1 && only(n.near[1][0]) : only(n), v = stick ? n.near[up] : n.near.flat(); let g = { l: [n], z: stick ? 1e4 : 1, t: (v.length ? mean(v.map(x => x.x)) : n.x) - n.off };
        while (groups.length && groups.at(-1).t > g.t) { const p = groups.pop(), z = p.z + g.z; g = { z, t: (p.t * p.z + g.t * g.z) / z, l: [...p.l, ...g.l] }; }
        groups.push(g); });
      groups.forEach(g => { const t = free ? g.t : Math.min(W - l.w, Math.max(0, g.t)); g.l.forEach(n => { n.x = t + n.off; }); }); });
    const [a, b] = span(); if (b - a <= W) break;
  }
  const all = rows.flat(), [left, right] = span();
  all.forEach(n => { n.x = Math.round(n.x - left) + GRAPH.pad; if (only(n) && Math.abs(n.x - n.near[0][0].x) < 2) n.x = n.near[0][0].x; });
  // arrival of a link on a box: side by side when there are several, in the order of where they come from
  const port = (p, q) => q.w === GRAPH.thin ? q.x : q.x + ([...q.near[0]].sort((a, b) => a.x - b.x).indexOf(p) - (q.near[0].length - 1) / 2) * GRAPH.port;
  // long line to a single box: straight down to its arrival, if nothing is in the way in the rows crossed (from the bottom up)
  [...rows].reverse().forEach(l => l.forEach((n, i) => { if (n.w !== GRAPH.thin || n.near[1].length !== 1) return;
    const x = port(n, n.near[1][0]), room = m => (m.w + n.w) / 2 + GRAPH.track, p = l[i - 1], q = l[i + 1];
    if ((!p || x - p.x >= room(p)) && (!q || q.x - x >= room(q)) && x > GRAPH.pad && x < right - left) n.x = x; }));
  // departure: the middle of the box, or right above the arrival when there is only one, hardly to the side (no small S)
  all.forEach(n => { const q = n.near[1], x = q.length === 1 ? port(n, q[0]) : n.x; n.out = n.w > GRAPH.thin && Math.abs(x - n.x) <= 2 * GRAPH.port ? x : n.x; });
  // between two rows, each parent has its horizontal line; two of them share a height only if they do not meet
  let y = GRAPH.pad;
  rows.forEach(l => { const ends = [], bars = []; l.y = y;
    l.forEach(n => { const xs = [n.out, ...n.near[1].map(q => port(n, q))]; n.a = Math.min(...xs); n.b = Math.max(...xs); if (n.b > n.a) bars.push(n); });
    bars.sort((p, q) => p.a - q.a).forEach(n => { let t = ends.findIndex(e => e + GRAPH.gx < n.a); if (t < 0) t = ends.length; ends[t] = n.b; n.bar = y + GRAPH.h + GRAPH.gap + t * GRAPH.track; });
    y += GRAPH.h + 2 * GRAPH.gap + Math.max(0, ends.length - 1) * GRAPH.track; });
  all.forEach(n => { n.y = rows[n.r].y; });
  return { N, paths: paths.map(p => ({ ...p, d: graphPath(p.pts, port) })), w: Math.ceil(right - left) + 2 * GRAPH.pad, h: rows.at(-1).y + GRAPH.h + GRAPH.pad };
}
// line from the bottom of a box to the top of the other: down, across, down, with rounded corners, then an arrowhead
const graphPath = (pts, port) => pts.slice(1).reduce((d, q, i) => { const p = pts[i], x = port(p, q), dx = x - p.out, r = Math.min(GRAPH.r, Math.abs(dx) / 2), s = Math.sign(dx);
  return d + (dx ? `V${p.bar - r}Q${p.out} ${p.bar} ${p.out + s * r} ${p.bar}H${x - s * r}Q${x} ${p.bar} ${x} ${p.bar + r}` : '') + `V${q.y}`; }, `M${pts[0].out} ${pts[0].y + GRAPH.h}`)
  + `m${-GRAPH.tip} ${-GRAPH.tip - 1}l${GRAPH.tip} ${GRAPH.tip}l${GRAPH.tip} ${-GRAPH.tip}`;
// box: { id, fam, name, note, tip, href, on, trad (traditional music), top (at the very top if it has no parent) }; links: [parent, child, main link?]
function drawGraph(boxes, links) {
  const { N, paths, w, h } = graphLayout(boxes.map(b => b.id), links, new Set(boxes.filter(b => b.top).map(b => b.id))), fam = Object.fromEntries(boxes.map(b => [b.id, b.fam]));
  return `<div class="gr-frame" tabindex="0" role="group" aria-label="${T('graph.title')}"><svg class="gr" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">
  ${[...paths].sort((a, b) => !!a.main - !!b.main).map(p => `<path data-fam="${fam[p.a]}" data-a="${p.a}" data-b="${p.b}"${p.main ? ' class="main"' : ''} d="${p.d}"/>`).join('')}
  ${boxes.map(b => `<foreignObject x="${N[b.id].x - GRAPH.w / 2}" y="${N[b.id].y}" width="${GRAPH.w}" height="${GRAPH.h}"><a class="gr-b${b.on ? ' on' : ''}${b.off ? ' off' : ''}${b.trad ? ' trad' : ''}" data-fam="${b.fam}" data-id="${b.id}" href="${b.href}" title="${esc(b.tip)}"${b.on ? ' aria-current="true"' : ''}><b>${esc(b.name)}</b><small>${esc(b.note)}</small></a></foreignObject>`).join('')}</svg></div>`;
}
const graphTip = id => { const s = S[id], n = kidsOf(id).length;
  return [s.name, s.trad ? T('graph.traditional') : '', s.from.length ? T('graph.comes_from', { v: andList(s.from.map(p => S[p].name)) }) : T('graph.starting_point'), n ? T('graph.led_to', { n }) : ''].filter(Boolean).join(' · '); };
// without an artist that passes the active filters: dimmed
const graphBox = (id, on) => ({ id, fam: S[id].family, name: S[id].name, note: S[id].era, tip: graphTip(id), on, trad: S[id].trad, off: !S[id].artists.some(x => pass(A[x])),
  href: on ? `#/subgenre/${id}` : `#/graph/${id}` });
const graphLinks = ids => { const has = new Set(ids); return ids.flatMap(x => S[x].from.map((p, i) => [p, x, !i]).filter(([p]) => has.has(p))); };

// families: the strongest influences from one to the other (data/lineage.txt), all with the same line. A family with traditional music
// has two boxes, of the same colour and to the same page: “family:trad”, at the top, and its modern scenes
function graphFamilies() {
  const name = k => { const [id, trad] = k.split(':'); return F[id].name + (F[id].trad ? ` (${T(trad ? 'graph.traditional' : 'graph.modern')})` : ''); };
  const box = (f, trad) => { const id = f.id + (trad ? ':trad' : ''), from = trad ? f.trad : f.from, subs = f.trad ? f.subs.filter(x => !!S[x].trad === trad) : f.subs;
    return { id, fam: f.id, name: f.name, trad, top: true, href: `#/graph/${f.id}`, from,
      note: f.trad ? `${T(trad ? 'graph.traditional' : 'graph.modern')} · ${subs.length}` : T('common.n_subgenres', { n: subs.length }),
      tip: [name(id), T('common.n_subgenres', { n: subs.length }), from.length ? T('graph.marked_by', { v: andList(from.map(name)) }) : ''].filter(Boolean).join(' · '),
      off: !subs.some(x => S[x].artists.some(y => pass(A[y]))) }; };
  const l = DB.families.flatMap(f => f.trad ? [box(f, true), box(f, false)] : [box(f, false)]);
  return drawGraph(l, l.flatMap(b => b.from.map(p => [p, b.id, true])));
}
// a family: its subgenres (traditional music at the top), and those of other families from which they come directly
function graphFamily(f) {
  const ids = uniq([...f.subs, ...f.subs.flatMap(x => S[x].from)]), own = new Set(f.subs);
  return drawGraph(ids.map(x => ({ ...graphBox(x), top: S[x].trad })), graphLinks(ids).filter(([, b]) => own.has(b)));
}
// a subgenre: generation by generation on each side; its descendants, those of which it is the main parent first
function graphSub(id) {
  const kids = [...kidsOf(id)].sort((a, b) => (S[a].from[0] !== id) - (S[b].from[0] !== id)), cut = graphAll !== id && kids.length > GRAPH_KIDS + 1;
  const walk = (first, next, max) => { const seen = new Set([id, ...first]); let gen = first;
    for (let k = 1; k < max; k++) { gen = uniq(gen.flatMap(next)).filter(x => !seen.has(x)); if (!gen.length || gen.length > GRAPH_COL) break; gen.forEach(x => seen.add(x)); }
    seen.delete(id); return [...seen]; };
  const up = walk(S[id].from, x => S[x].from, GRAPH_UP), down = walk(cut ? kids.slice(0, GRAPH_KIDS) : kids, kidsOf, GRAPH_DOWN);
  // links towards the subgenre above, from it below: a link between the two sides that avoids it is left out
  const L = new Set([id, ...up]), R = new Set([id, ...down]), ids = uniq([id, ...up, ...down]);
  return drawGraph(ids.map(x => graphBox(x, x === id)), graphLinks(ids).filter(([a, b]) => L.has(a) && L.has(b) || R.has(a) && R.has(b)))
    + (cut ? `<button type="button" class="btn sz-sm" id="graphMore">${T('graph.show_all', { n: kids.length })}</button>` : '');
}
// main line on a single line, for what the tree does not show: the oldest genres, “…” from the first one that the tree shows,
// then the last three, up to the subgenre itself. Nothing if the tree already shows the starting point. “…” unfolds the whole line
function lineStrip(id, inTree) {
  const l = mainLine(id), a = l.findIndex(x => inTree.has(x)), b = l.length - 3; if (a < 1) return '';
  const li = (x, i) => `<li${i >= a && i < b ? ' hidden' : ''}><a class="pill" data-fam="${S[x].family}" href="#/graph/${x}"${x === id ? ' aria-current="true"' : ''}>${esc(S[x].name)}</a></li>`, items = l.map(li);
  if (a < b) items.splice(a, 0, `<li><button type="button" class="pill" title="${esc(l.slice(a, b).map(x => S[x].name).join(' → '))}" aria-label="${T('page.show_all')}">…</button></li>`);
  return `<h3 id="graphLineT">${T('graph.main_line')}</h3><ol class="gr-line" id="graphLine" aria-labelledby="graphLineT">${items.join('')}</ol>`;
}
function lineMount(key) {
  const box = $('#graphLineBox'); if (!box) return;
  box.innerHTML = lineStrip(key, new Set($$('#graphBox .gr-b').map(e => e.dataset.id))); fixLinks(box);
  $$('button', box).forEach(b => b.onclick = () => { const li = b.parentNode, next = $('a', li.nextElementSibling);
    $$('li', box).forEach(x => { x.hidden = !!$('button', x); }); next.focus(); });
}
function graphPage(key) {
  const f = key && F[key], s = key && S[key], x = s || f;
  return `<div class="crumb"><a href="#/">${T('common.home')}</a> › ${x ? `<a href="#/graph">${T('graph.graph')}</a> › ${s ? `<a href="#/graph/${s.family}">${esc(F[s.family].name)}</a> › ` : ''}${esc(x.name)}` : T('graph.graph')}</div>
  <h2>${x ? esc(x.name) : T('graph.title')}</h2><div class="sub-t">${s ? esc(s.desc) : f ? T('graph.family_help') : T('graph.help')}</div>
  <div class="gr-bar"><div class="ms" id="graphFind"><input id="graphQ" role="combobox" aria-expanded="false" aria-controls="graphList" aria-autocomplete="list" aria-label="${T('graph.search')}" placeholder="${T('graph.search')}" autocomplete="off"><div class="dd" id="graphList" role="listbox" tabindex="-1"></div></div>
  ${x ? `<a class="btn" href="#/${s ? 'subgenre' : 'family'}/${key}">${s ? T('graph.open_subgenre') : T('graph.open_family')}</a>` : ''}</div>
  ${s ? '<div id="graphLineBox"></div>' : ''}
  ${x ? `<h3>${s ? T('graph.lineage') : T('graph.in_family')}</h3>` : ''}
  <div id="graphBox"></div>
  <p class="gr-note">${x ? T('graph.legend') : T('graph.families_note')}</p>`;
}
const graphDraw = key => S[key] ? graphSub(key) : F[key] ? graphFamily(F[key]) : graphFamilies();
// search field: families and subgenres only, with the rows of the global search; empty, the families
function graphSearch() {
  const box = $('#graphFind'), q = $('#graphQ'), dd = $('#graphList'); let at = -1;
  const items = () => $$('a[href]', dd), shut = () => { box.classList.remove('open'); q.setAttribute('aria-expanded', 'false'); q.removeAttribute('aria-activedescendant'); at = -1; };
  const pick = i => { at = i; items().forEach((a, j) => { a.classList.toggle('on', j === i); a.setAttribute('aria-selected', j === i); });
    const a = items()[i]; q.setAttribute('aria-activedescendant', a.id); a.scrollIntoView({ block: 'nearest' }); };
  const list = () => { const groups = IDX.filter(g => g.id !== 'artist'), text = q.value.trim();
    const found = text ? findRows(text)?.filter(x => x.g !== 'artist') : groups[0].rows.map(x => ({ ...x, g: groups[0].id }));
    if (!found) { shut(); return; }
    let n = 0;
    dd.innerHTML = groups.map(g => { const l = found.filter(x => x.g === g.id);
      return l.length ? `<div role="group" aria-labelledby="gq-${g.id}"><div class="gt" id="gq-${g.id}">${g.title}</div>${l.map(x => `<a href="${x.h.replace(/^#\/\w+/, '#/graph')}" id="gq-${n++}" role="option" tabindex="-1" aria-selected="false">${x.l}</a>`).join('')}</div>` : ''; }).join('') || `<div class="none">${T('common.no_results')}</div>`;
    fixLinks(dd); dd.scrollTop = 0; box.classList.add('open'); q.setAttribute('aria-expanded', 'true'); at = -1; q.removeAttribute('aria-activedescendant');
    if (text && n) pick(Math.max(0, items().findIndex(a => a.getAttribute('href') === toPath((found.find(x => x.exact) || {}).h?.replace(/^#\/\w+/, '#/graph') || '')))); };
  q.oninput = list; q.onclick = () => { if (!box.classList.contains('open')) list(); };
  q.onkeydown = e => { const n = items().length, open = box.classList.contains('open');
    if (e.key === 'Escape') shut();
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); if (!open) list(); else if (n) pick(e.key === 'ArrowDown' ? (at + 1) % n : (at <= 0 ? n : at) - 1); }
    if (e.key === 'Enter' && open && items()[at]) go(items()[at].getAttribute('href')); };
  dd.onmousedown = e => e.preventDefault();  // the cursor stays in the field
  box.addEventListener('focusout', shut);
}
let graphObs;
function mountGraph(key) {
  const box = $('#graphBox'); graphSearch();
  const draw = () => { graphW = box.clientWidth; box.innerHTML = graphDraw(key); fixLinks(box);
    const fr = $('.gr-frame', box), on = $('.gr-b.on', box), more = $('#graphMore');
    if (more) more.onclick = () => { graphAll = key; draw(); $('.gr-frame', box).focus({ preventScroll: true }); };
    if (on) { const b = on.getBoundingClientRect(), r = fr.getBoundingClientRect(); fr.scrollLeft += b.left + b.width / 2 - r.left - r.width / 2; }
    // hovered or focused box: its links stand out, the others fade
    const show = id => { fr.classList.toggle('hot', !!id); $$('path', fr).forEach(p => p.classList.toggle('hov', p.dataset.a === id || p.dataset.b === id)); };
    const at = e => e.target.closest?.('.gr-b')?.dataset.id;
    fr.onpointerover = e => { if (e.pointerType === 'mouse') show(at(e)); }; fr.onpointerleave = () => show();
    fr.addEventListener('focusin', e => show(at(e))); fr.addEventListener('focusout', () => show()); };
  draw(); lineMount(key);
  // width of the page changed (window, filter column): the rows are laid out again
  graphObs?.disconnect(); graphObs = new ResizeObserver(() => { if (box.isConnected && box.clientWidth !== graphW) draw(); }); graphObs.observe(box);
}
