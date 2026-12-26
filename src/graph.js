// ---------- genealogy of the subgenres (#/graph, #/graph/<family or subgenre>), main site only ----------
// Trial of version 4.1, kept apart so that it can be removed easily. Links: data/lineage.txt (S[id].from and F[id].from: parents, the main one first).
// Three views, one drawing (drawGraph): the families; a family (its subgenres and where they come from); a subgenre
// (its ancestors above, its descendants below), as a family tree read from top to bottom. A click on a box makes it the centre;
// the one at the centre leads to the page of the subgenre, outside the graph, and says so (“Open the page →” instead of its dates).
// classical music: a starting point like the others, but its genres are on the other site (“classical” among the parents, data/lineage.txt)
const CLASSICAL = 'classical', G = { ...S, [CLASSICAL]: { id: CLASSICAL, get name() { return T('graph.classical'); }, get era() { return T('graph.other_site'); }, from: [], artists: [], other: true } };
const KIDS = {}; DB.subgenres.forEach(s => s.from.forEach(p => (KIDS[p] = KIDS[p] || []).push(s.id)));
const kidsOf = id => KIDS[id] || [];
// main line: first parent of each, back to a starting point (delta blues › … › death metal)
const mainLine = id => { const l = [id]; while (G[l[0]].from.length) l.unshift(G[l[0]].from[0]); return l; };
const GRAPH = { w: 140, h: 64, gx: 14, thin: 6, pad: 4, gap: 16, track: 7, r: 5, port: 10, tip: 4, edge: 24 };  // box, space between boxes, room of a line going through a row; space above and below the horizontal lines, between them, rounded corners, space between two lines arriving at a box, half-width of an arrowhead, distance kept between a line and the corners of a box
const GRAPH_UP = 3, GRAPH_DOWN = 2, GRAPH_COL = 12;  // generations shown around a subgenre; beyond the first one, only if it has at most GRAPH_COL boxes
const GRAPH_KIDS = 12;  // direct descendants shown before “Show all”
const GRAPH_WAIT = 100;  // ms without a change of width before the drawing is laid out again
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
// fit: boxes per row; if the lines between them make the drawing wider than the page, or push an only child to the side of its parent, one box fewer
function graphLayout(ids, links, top) {
  let best = null; GRAPH.w = graphW < 480 ? 132 : 140;  // phone: two boxes and the lines beside them
  for (let fit = Math.max(2, Math.floor((graphW - 2 * GRAPH.pad + GRAPH.gx) / (GRAPH.w + GRAPH.gx))), n = 0; fit > 1 && n < 3; fit--, n++) {
    const g = graphTry(ids, links, fit, top); g.over = Math.max(0, g.w - graphW);
    if (!best || g.over < best.over || g.over === best.over && g.bent < best.bent) best = g; if (!best.over && !best.bent) break; }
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
  const port = (p, q) => q.w === GRAPH.thin ? q.x : q.x + (q.slide || 0) + ([...q.near[0]].sort((a, b) => a.x - b.x).indexOf(p) - (q.near[0].length - 1) / 2) * GRAPH.port;
  // long line to a single box: straight down to its arrival, if nothing is in the way in the rows crossed (from the bottom up)
  [...rows].reverse().forEach(l => l.forEach((n, i) => { if (n.w !== GRAPH.thin || n.near[1].length !== 1) return;
    const x = port(n, n.near[1][0]), room = m => (m.w + n.w) / 2 + GRAPH.track, p = l[i - 1], q = l[i + 1];
    if ((!p || x - p.x >= room(p)) && (!q || q.x - x >= room(q)) && x > GRAPH.pad && x < right - left) n.x = x; }));
  graphStraighten(rows, port, right - left);
  // between two rows, each parent has its horizontal line; two of them share a height only if they do not meet
  let y = GRAPH.pad;
  rows.forEach(l => { const ends = [], bars = []; l.y = y;
    l.forEach(n => { const xs = [n.out, ...n.near[1].map(q => port(n, q))]; n.a = Math.min(...xs); n.b = Math.max(...xs); if (n.b > n.a) bars.push(n); });
    bars.sort((p, q) => p.a - q.a).forEach(n => { let t = ends.findIndex(e => e + GRAPH.gx < n.a); if (t < 0) t = ends.length; ends[t] = n.b; n.bar = y + GRAPH.h + GRAPH.gap + t * GRAPH.track; });
    y += GRAPH.h + 2 * GRAPH.gap + Math.max(0, ends.length - 1) * GRAPH.track; });
  all.forEach(n => { n.y = rows[n.r].y; });
  return { N, bent: all.filter(n => only(n) && port(n.near[0][0], n) !== n.near[0][0].out).length, paths: paths.map(p => ({ ...p, d: graphPath(p.pts, port) })), w: Math.ceil(right - left) + 2 * GRAPH.pad, h: rows.at(-1).y + GRAPH.h + GRAPH.pad };
}
// as many straight lines as possible: a line may leave a box (n.out) and arrive on it (n.slide, for all its arrivals together) elsewhere than in the
// middle, but not near its corners, and a line going through a row may move between its neighbours. Each bent link is straightened if the whole gains from it
function graphStraighten(rows, port, width) {
  const thin = n => n.w === GRAPH.thin, all = rows.flat(), clamp = (x, [a, b]) => Math.min(b, Math.max(a, x));
  all.forEach(n => { n.out = n.x; n.slide = 0; });
  // between two rows: bends (the main links first), small S, lines of two parents one over the other; then, as little as possible away from the middle
  const cost = l => { let c = 0; const ends = l.flatMap(p => p.near[1].map(q => [p, port(p, q)]));
    ends.forEach(([p, x]) => { const d = Math.abs(x - p.out); if (d) c += d < 2 * GRAPH.r ? 1.5 : 1; });
    l.forEach(p => { if (p.near[1].length) ends.forEach(([o, x]) => { if (o !== p && Math.abs(x - p.out) < GRAPH.track - 1) c += 2; }); c += Math.abs(p.out - p.x) / 1000; });
    return c; };
  // what a move of these nodes can change: the links that arrive on their rows and those that leave them
  const around = nodes => uniq(nodes.flatMap(n => [n.r - 1, n.r])).reduce((t, r) => t + (r < 0 ? 0 : cost(rows[r])), 0) + uniq(nodes).reduce((t, n) => t + Math.abs(n.slide), 0) / 1000;
  const reach = n => { if (!thin(n)) return [n.x - n.w / 2 + GRAPH.edge, n.x + n.w / 2 - GRAPH.edge];
    const l = rows[n.r], i = l.indexOf(n), room = m => (m.w + n.w) / 2 + GRAPH.track, a = i ? l[i - 1].x + room(l[i - 1]) : GRAPH.pad + 1, b = l[i + 1] ? l[i + 1].x - room(l[i + 1]) : width;
    return a <= n.x && n.x <= b ? [a, b] : [n.x, n.x]; };
  // the points of one long line that are exactly above one another move together
  const run = n => { const l = [n]; for (const side of [0, 1]) for (let m = n; (m = m.near[side].find(o => thin(o) && o.x === n.x && (side ? o.near[0][0] === m : m.near[0][0] === o)));) l.push(m); return l; };
  const meet = l => [Math.max(...l.map(x => x[0])), Math.min(...l.map(x => x[1]))];
  const attempt = (nodes, change) => { const old = nodes.map(n => [n.x, n.out, n.slide]), before = around(nodes); change(); if (around(nodes) < before - 1e-6) return true;
    nodes.forEach((n, i) => { [n.x, n.out, n.slide] = old[i]; }); return false; };
  const links = all.flatMap(p => p.near[1].map(q => [p, q]));
  for (let k = 0, better = true; better && k < 6; k++) { better = false;
    links.forEach(([p, q]) => { if (p.out === port(p, q)) return;
      for (const whole of [true, false]) { const up = thin(p) ? whole ? run(p) : [p] : [], down = thin(q) ? whole ? run(q) : [q] : [], moved = [...up, ...down];
        // arrivals on a box: all together, within its limits
        const gaps = thin(q) ? null : q.near[0].map(o => port(o, q) - q.x - q.slide), at = gaps && port(p, q) - q.slide, [a, b] = thin(q) ? [] : reach(q);
        const into = thin(q) ? meet(down.map(reach)) : [at + a - q.x - Math.min(...gaps), at + b - q.x - Math.max(...gaps)];
        const [lo, hi] = meet([thin(p) ? meet(up.map(reach)) : reach(p), into]); if (lo > hi) continue;
        for (const x of uniq([p.out, port(p, q), (p.x + q.x) / 2].map(v => Math.round(clamp(v, [lo, hi]))))) { if (x < lo || x > hi) continue;
          if (attempt([p, q, ...moved], () => { moved.forEach(n => { n.x = n.out = x; }); if (!thin(p)) p.out = x; if (!thin(q)) q.slide = x - at; })) { better = true; return; } } } });
    all.forEach(n => { if (!thin(n) && (n.out !== n.x || n.slide) && (attempt([n], () => { n.out = n.x; }) || attempt([n], () => { n.slide = 0; }))) better = true; }); }
}
// line from the bottom of a box to the top of the other: down, across, down, with rounded corners, then an arrowhead
const graphPath = (pts, port) => pts.slice(1).reduce((d, q, i) => { const p = pts[i], x = port(p, q), dx = x - p.out, r = Math.min(GRAPH.r, Math.abs(dx) / 2), s = Math.sign(dx);
  return d + (dx ? `V${p.bar - r}Q${p.out} ${p.bar} ${p.out + s * r} ${p.bar}H${x - s * r}Q${x} ${p.bar} ${x} ${p.bar + r}` : '') + `V${q.y}`; }, `M${pts[0].out} ${pts[0].y + GRAPH.h}`)
  + `m${-GRAPH.tip} ${-GRAPH.tip - 1}l${GRAPH.tip} ${GRAPH.tip}l${GRAPH.tip} ${-GRAPH.tip}`;
// traditional music: said after the name, unless the name already says it (“Enka & traditional Japanese music”)
const tradNote = name => { const t = T('graph.traditional').toLowerCase(); return name.toLowerCase().includes(t) ? '' : ` <small>(${t})</small>`; };
// box: { id, fam, name, note, tip, href (none: not a link), on, trad (traditional music), other (classical site), top (at the very top if it has no parent) }; links: [parent, child, main link?]
function drawGraph(boxes, links) {
  const { N, paths, w, h } = graphLayout(boxes.map(b => b.id), links, new Set(boxes.filter(b => b.top).map(b => b.id))), from = Object.fromEntries(boxes.map(b => [b.id, b]));
  return `<div class="gr-frame" tabindex="0" role="group" aria-label="${T('graph.title')}"><svg class="gr" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">
  ${[...paths].sort((a, b) => !!a.main - !!b.main).map(p => `<path${graphFam(from[p.a])} data-a="${p.a}" data-b="${p.b}"${p.main || from[p.a].other ? ` class="${[p.main && 'main', from[p.a].other && 'other'].filter(Boolean).join(' ')}"` : ''} d="${p.d}"/>`).join('')}
  ${boxes.map(b => `<foreignObject x="${N[b.id].x - GRAPH.w / 2}" y="${N[b.id].y}" width="${GRAPH.w}" height="${GRAPH.h}"><${b.href ? 'a' : 'span'} class="gr-b${b.on ? ' on' : ''}${b.off ? ' off' : ''}${b.trad ? ' trad' : ''}${b.other ? ' other' : ''}"${graphFam(b)} data-id="${b.id}"${b.href ? ` href="${b.href}"` : ''}${b.on ? ' aria-current="true"' : ''} title="${esc(b.tip)}"><b>${esc(b.name)}${b.trad ? tradNote(b.name) : ''}</b><small>${esc(b.note)}</small></${b.href ? 'a' : 'span'}></foreignObject>`).join('')}</svg></div>`;
}
const graphTip = id => { const s = G[id], n = kidsOf(id).length;
  return [s.name, s.trad ? T('graph.traditional') : '', s.from.length ? T('graph.comes_from', { v: andList(s.from.map(p => G[p].name)) }) : T('graph.starting_point'), n ? T('graph.led_to', { n }) : ''].filter(Boolean).join(' · '); };
const graphHref = id => G[id].other ? '' : `#/graph/${id}`, graphFam = x => x.other ? '' : ` data-fam="${x.fam}"`;
// off: without an artist that passes the active filters, dimmed
const graphBox = (id, on) => ({ id, fam: G[id].family, name: G[id].name, note: on ? `${T('graph.open_page')} →` : G[id].era, tip: graphTip(id), on, trad: G[id].trad, other: G[id].other, off: !G[id].other && !G[id].artists.some(x => pass(A[x])),
  href: on ? `#/subgenre/${id}` : graphHref(id) });
const graphLinks = ids => { const has = new Set(ids); return ids.flatMap(x => G[x].from.map((p, i) => [p, x, !i]).filter(([p]) => has.has(p))); };

// families: the strongest influences from one to the other (data/lineage.txt), all with the same line. A family with traditional music
// has two boxes, of the same colour and to the same page: “family:trad”, at the top, and its modern scenes
function graphFamilies() {
  const name = k => { const [id, trad] = k.split(':'); return G[k]?.other ? G[k].name : F[id].name + (F[id].trad ? ` (${T(trad ? 'graph.traditional' : 'graph.modern')})` : ''); };
  const box = (f, trad) => { const id = f.id + (trad ? ':trad' : ''), from = trad ? f.trad : f.from, subs = f.trad ? f.subs.filter(x => !!S[x].trad === trad) : f.subs;
    return { id, fam: f.id, name: f.name, trad, top: true, href: `#/graph/${f.id}`, from,
      note: f.trad && !trad ? `${T('graph.modern')} · ${subs.length}` : T('common.n_subgenres', { n: subs.length }),
      tip: [name(id), T('common.n_subgenres', { n: subs.length }), from.length ? T('graph.marked_by', { v: andList(from.map(name)) }) : ''].filter(Boolean).join(' · '),
      off: !subs.some(x => S[x].artists.some(y => pass(A[y]))) }; };
  const l = [{ ...graphBox(CLASSICAL), top: true, from: [] }, ...DB.families.flatMap(f => f.trad ? [box(f, true), box(f, false)] : [box(f, false)])];
  return drawGraph(l, l.flatMap(b => b.from.map(p => [p, b.id, true])));
}
// a family: its subgenres (traditional music at the top), and those of other families from which they come directly
function graphFamily(f) {
  const ids = uniq([...f.subs, ...f.subs.flatMap(x => S[x].from)]), own = new Set(f.subs);
  return drawGraph(ids.map(x => ({ ...graphBox(x), top: G[x].trad || G[x].other })), graphLinks(ids).filter(([, b]) => own.has(b)));
}
// a subgenre: generation by generation on each side; its descendants, those of which it is the main parent first
function graphSub(id) {
  const kids = [...kidsOf(id)].sort((a, b) => (S[a].from[0] !== id) - (S[b].from[0] !== id)), cut = graphAll !== id && kids.length > GRAPH_KIDS + 1;
  const walk = (first, next, max) => { const seen = new Set([id, ...first]); let gen = first;
    for (let k = 1; k < max; k++) { gen = uniq(gen.flatMap(next)).filter(x => !seen.has(x)); if (!gen.length || gen.length > GRAPH_COL) break; gen.forEach(x => seen.add(x)); }
    seen.delete(id); return [...seen]; };
  const up = walk(S[id].from, x => G[x].from, GRAPH_UP), down = walk(cut ? kids.slice(0, GRAPH_KIDS) : kids, kidsOf, GRAPH_DOWN);
  // links towards the subgenre above, from it below: a link between the two sides that avoids it is left out
  const L = new Set([id, ...up]), R = new Set([id, ...down]), ids = uniq([id, ...up, ...down]);
  return drawGraph(ids.map(x => graphBox(x, x === id)), graphLinks(ids).filter(([a, b]) => L.has(a) && L.has(b) || R.has(a) && R.has(b)))
    + (cut ? `<button type="button" class="btn sz-sm" id="graphMore">${T('graph.show_all', { n: kids.length })}</button>` : '');
}
// main line in a strip at the bottom of the band: from the starting point to the subgenre. Nothing for a starting point
function lineStrip(id) {
  const l = mainLine(id); if (l.length < 2) return '';
  return `<div class="gr-line"><ol id="graphLine" aria-label="${T('graph.main_line')}">${l.map(x => `<li>${x === id ? `<span aria-current="true">${esc(G[x].name)}</span>` : G[x].other ? `<span>${esc(G[x].name)}</span>` : `<a href="${graphHref(x)}">${esc(G[x].name)}</a>`}</li>`).join('')}</ol>
  <button type="button" id="graphFold" aria-expanded="false" aria-controls="graphLine" hidden></button></div>`;
}
// too long for the width: “…” in place of the genres of the middle, as few as possible; the button on the right shows them all
// (the line then scrolls sideways), then folds the line again
let lineObs;
function lineMount() {
  lineObs?.disconnect(); const ol = $('#graphLine'), fold = $('#graphFold'); if (!ol) return;
  const li = [...ol.children], dots = document.createElement('li'); dots.textContent = '…'; let open = false;
  const long = () => ol.scrollWidth > ol.clientWidth;
  const paint = () => { dots.remove(); ol.classList.remove('cut'); li.forEach(x => { x.hidden = false; }); fold.hidden = true; if (!long()) return;
    fold.hidden = false; fold.setAttribute('aria-expanded', open); fold.textContent = T(open ? 'graph.fold' : 'graph.unfold'); if (open) return;
    // hidden: from a to b - 1, around the middle; the first and the last always stay
    let a = li.length >> 1, b = a; if (li.length > 2) li[a].before(dots);  // only two genres: nothing between them
    while (long() && (a > 1 || b < li.length - 1)) { if (b < li.length - 1 && (b - (li.length >> 1) <= (li.length >> 1) - a || a === 1)) li[b++].hidden = true; else li[--a].hidden = true; }
    dots.title = li.slice(a, b).map(x => x.textContent).join(' → '); ol.scrollLeft = 0;
    ol.classList.toggle('cut', long()); };  // phone: the name of the subgenre, already in the title, is cut
  fold.onclick = () => { open = !open; paint(); };
  lineObs = new ResizeObserver(paint); lineObs.observe(ol.parentNode); document.fonts?.ready.then(paint); paint();
}
// legend: on the right of the drawing, right below the band, always in view; below the drawing when there is no room (mobile). Families: a single kind of line
function graphLegend(x) {
  const row = (k, text) => `<li><span class="gr-k ${k}" aria-hidden="true"></span>${text}</li>`;
  return `<section class="gr-leg" aria-labelledby="graphLegT"><div class="gr-leg-in card"><h3 class="card-h" id="graphLegT">${T('graph.legend')}</h3><div class="card-b"><ul>
  ${x ? row('main', T('graph.legend_main')) + row('thin', T('graph.legend_other')) : row('main', T('graph.legend_strong'))}
  ${row('trad', T('graph.legend_traditional'))}${x ? '' : row('box', T('graph.legend_modern'))}</ul>
  <p>${x ? T('graph.legend_click') : T('graph.legend_click_family')}</p></div></div></section>`;
}
function graphPage(key) {
  const f = key && F[key], s = key && S[key], x = s || f;
  return `<div class="crumb"><a href="#/">${T('common.home')}</a> › ${x ? `<a href="#/graph">${T('graph.graph')}</a> › ${s ? `<a href="#/graph/${s.family}">${esc(F[s.family].name)}</a> › ` : ''}${esc(x.name)}` : T('graph.graph')}</div>
  <h2>${x ? esc(x.name) : T('graph.title')}</h2><div class="sub-t">${s ? esc(s.desc) : f ? `${T('graph.family_help')} <a href="#/family/${key}">${T('graph.open_page')}</a>` : T('graph.help')}</div>${s ? lineStrip(key) : ''}
  <div class="gr-pg"><div class="gr-main"><div id="graphBox"></div>
  </div>${graphLegend(x)}</div>`;
}
const graphDraw = key => S[key] ? graphSub(key) : F[key] ? graphFamily(F[key]) : graphFamilies();
let graphObs, graphWait;
function mountGraph(key) {
  const box = $('#graphBox');
  const draw = () => { graphW = box.clientWidth; box.innerHTML = graphDraw(key); fixLinks(box);
    const fr = $('.gr-frame', box), on = $('.gr-b.on', box), more = $('#graphMore');
    if (more) more.onclick = () => { graphAll = key; draw(); $('.gr-frame', box).focus({ preventScroll: true }); };
    if (on) { const b = on.getBoundingClientRect(), r = fr.getBoundingClientRect(); fr.scrollLeft += b.left + b.width / 2 - r.left - r.width / 2; }
    // hovered or focused box: its links stand out, the others fade
    const show = id => { fr.classList.toggle('hot', !!id); $$('path', fr).forEach(p => p.classList.toggle('hov', p.dataset.a === id || p.dataset.b === id)); };
    const at = e => e.target.closest?.('.gr-b')?.dataset.id;
    fr.onpointerover = e => { if (e.pointerType === 'mouse') show(at(e)); }; fr.onpointerleave = () => show();
    fr.addEventListener('focusin', e => show(at(e))); fr.addEventListener('focusout', () => show()); };
  draw(); lineMount();
  // width of the page changed (window, filter column): the rows are laid out again, once it no longer moves (the column slides)
  graphObs?.disconnect(); clearTimeout(graphWait);
  graphObs = new ResizeObserver(() => { clearTimeout(graphWait); graphWait = setTimeout(() => { if (box.isConnected && box.clientWidth !== graphW) draw(); }, GRAPH_WAIT); }); graphObs.observe(box);
}
