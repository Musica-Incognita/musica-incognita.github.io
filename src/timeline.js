// Timeline of the classical site (/classical/timeline/, trial of 4.3): one drawing from the Middle Ages to today, time from top to bottom.
// Each movement of data/classical/movements.txt is a block that runs from its first year to its last, with a thick line on its left; its notable
// composers are pills inside it. Movements of the same time stand side by side: the frame scrolls sideways if there are too many for the page.
const NOW = new Date().getFullYear();
// year: pixels per year at least (the scale stretches where the texts need room); block: least width, wide: greatest; era, years: columns of the axis; bar: thickness of a line
const TL = { year: .8, block: 130, wide: 340, gap: 10, era: 20, years: 34, bar: 8, tick: [[800, 50], [1800, 20]], tickGap: 30 };
const span = (a, b) => `${a}-${b ?? T('timeline.today')}`;
// first names as initials (scripts/classical.py), the whole name in the tooltip and for screen readers
const timePill = c => { const i = c.ini.lastIndexOf(' ') + 1;
  return `<a class="pill" href="#/composer/${c.id}" title="${esc(c.name)}" aria-label="${esc(c.name)}, ${life(c)}">${esc(c.ini.slice(0, i))}<span class="nb">${esc(c.ini.slice(i))}&nbsp;${compIco(c)}</span> <small>${life(c)}</small></a>`; };
// every composer of a movement: those of the timeline, then the others
const moveWho = m => [...m.composers, ...m.more].map(id => C[id]);
const moveLink = m => link('movement', m, sup(m.name));
const moveOf = c => { const m = DB.movements.find(x => x.composers.includes(c.id) || x.more.includes(c.id)); return m && moveLink(m); };
// works of a movement: those that its composers wrote in its years (all of theirs if none is from then)
const moveWorks = m => moveWho(m).flatMap(c => { const l = DB.works.filter(w => w.composer === c.id), x = l.filter(w => w.y >= m.from && w.y <= (m.to ?? NOW)); return x.length ? x : l; });
// movements and repertoires that share works, those with the most first: { movement: [[repertoire, works]] }, computed once
let moveSubs = null;
const subsOf = m => { moveSubs ||= Object.fromEntries(DB.movements.map(x => { const n = {}; moveWorks(x).forEach(w => { n[w.sub] = (n[w.sub] || 0) + 1; }); return [x.id, Object.entries(n).sort((a, b) => b[1] - a[1])]; })); return moveSubs[m.id]; };
const movesOf = s => DB.movements.map(m => [m, subsOf(m).find(x => x[0] === s.id)?.[1]]).filter(x => x[1]).sort((a, b) => b[1] - a[1]);
const sharePills = (id, what, to, l) => pillRows(id, what, l.map(([x, n]) => `<li>${to(x)}<small>${T('n.works', { n })}</small></li>`));
// page of a movement
function movement(m) {
  const who = moveWho(m), all = moveWorks(m).sort((a, b) => !!b.start - !!a.start || a.y - b.y);
  const l = all.filter(w => pass(w)), near = DB.movements.filter(x => x.era === m.era && x !== m);
  return { title: m.name, fam: m.era, html: head({ crumb: [`<a href="#/timeline">${T('timeline')}</a>`, sup(m.name)], title: sup(m.name), sub: esc(m.desc) })
    + withInfo(`<h3 class="sec">${T('composers')}</h3>${composerPills('who', [...who].sort((a, b) => a.born - b.born))}${worksTitle(l, all)}${l.length ? rows(l) : none()}<h3 class="sec">${T('repertoires')}</h3>${sharePills('subs', 'repertoires', x => link('repertoire', x, sup(x.name)), subsOf(m).map(([id, n]) => [S[id], n]))}${near.length ? `<h3 class="sec">${T('same_era')}</h3>${pillRows('near', 'movements', near.map(x => `<li>${moveLink(x)}<small>${span(x.from, x.to)}</small></li>`))}` : ''}`,
      [[T('period'), span(m.from, m.to)], [T('era'), sup(T('era.' + m.era))], [T('subgenre.origins'), origins(all)], [T('composers'), who.length], [T('works'), all.length]],
      [span(m.from, m.to), sup(T('era.' + m.era)), T('n.composers', { n: who.length }), T('n.works', { n: all.length })]) };
}
let timeMoves = [], timeObs = null, timeWidth = 0;  // movements shown, width of the last drawing
// periods shown, with the dates they have on the whole site: a movement may go beyond those of its own
const timeEras = () => ERAS.map(e => { const [from, to] = ERA_YEARS[e].split('-').map(Number); return { e, first: timeMoves.find(m => m.era === e), from, to: to || NOW }; }).filter(x => x.first);
function timeline() {
  // the filters of the site apply: composers who have a work that passes
  const ok = new Set(DB.works.filter(w => pass(w)).map(w => w.composer)), all = DB.movements.flatMap(m => m.composers);
  timeMoves = DB.movements.map(m => ({ ...m, who: m.composers.filter(id => ok.has(id)).map(id => C[id]).sort((a, b) => a.born - b.born) })).filter(m => m.who.length).sort((a, b) => a.from - b.from);
  const blocks = timeMoves.map(m => `<g data-fam="${m.era}" data-m="${m.id}"><rect/><foreignObject width="${TL.block}" height="1"><section class="tl-m" tabindex="-1"><h3>${moveLink(m)} <small>${span(m.from, m.to)}</small></h3>
      <p>${esc(m.desc)}</p><div>${m.who.map(timePill).join('')}</div></section></foreignObject></g>`).join('');
  return { title: T('timeline.title'), html: head({ crumb: [T('timeline')], title: T('timeline.title'), sub: `${T('timeline.sub', { from: DB.movements[0].from })} ${count(timeMoves.flatMap(m => m.who), all, 'n.composers')}` })
    + (timeMoves.length ? `<div class="tl-nav" role="group" aria-label="${T('era')}">${timeEras().map(x => `<button type="button" class="btn" data-fam="${x.e}" data-era="${x.e}"><b>${sup(T('era.' + x.e))}</b> <small>${eraYears(x.e)}</small></button>`).join('')}</div>
      <p class="tl-note">${T('timeline.help')}</p><div class="tl" id="timeBox" tabindex="0" role="region" aria-label="${T('timeline.title')}"><svg class="tl-axis" aria-hidden="true"></svg><svg class="tl-b"><g class="tl-lines"></g>${blocks}</svg></div>` : none()) };
}
// the drawing starts one graduation before the first movement (750 for 800): its block is not stuck to the top
const timeStart = () => Math.ceil(timeMoves[0].from / 50) * 50 - 50;
// column of each block: the first one free at its first year (as few columns as possible); span: free columns to its right during its whole life
function timeColumns() {
  const cols = [], at = timeMoves.map(m => { let c = cols.findIndex(to => to <= m.from); if (c < 0) c = cols.length; cols[c] = m.to ?? NOW; return c; });
  const meet = (a, b) => a.from < (b.to ?? NOW) && b.from < (a.to ?? NOW);
  return { n: cols.length, at: timeMoves.map((m, i) => ({ col: at[i], span: Math.min(cols.length, ...timeMoves.map((o, k) => at[k] > at[i] && meet(m, o) ? at[k] : cols.length)) - at[i] })) };
}
// height of each year: TL.year pixels per year, then the room missing for the text of each movement, spread evenly over its years (the shortest
// movements first: they often make enough room for the others)
function timeHeights(high) {
  const years = uniq([timeStart(), NOW, ...timeMoves.flatMap(m => [m.from, m.to ?? NOW])]).sort((a, b) => a - b), size = years.slice(1).map((y, i) => (y - years[i]) * TL.year);
  timeMoves.map((m, k) => ({ a: years.indexOf(m.from), b: years.indexOf(m.to ?? NOW), h: high[k] + TL.gap })).sort((p, q) => years[p.b] - years[p.a] - years[q.b] + years[q.a]).forEach(({ a, b, h }) => {
    const miss = h - size.slice(a, b).reduce((x, y) => x + y, 0); if (miss > 0) for (let i = a; i < b; i++) size[i] += miss * (years[i + 1] - years[i]) / (years[b] - years[a]); });
  const at = [0]; size.forEach((x, i) => at.push(at[i] + x));
  return t => { const i = Math.max(1, years.findIndex(y => y >= t)), a = years[i - 1]; return Math.round(at[i - 1] + (at[i] - at[i - 1]) * (t - a) / (years[i] - a)); };
}
function drawTimeline() {
  const box = $('#timeBox'), g = $$('[data-m]', box), left = 2 * TL.era + TL.years, set = (e, o) => { for (const k in o) e.setAttribute(k, o[k]); };
  timeWidth = box.clientWidth;
  const { n, at } = timeColumns(), col = Math.max(TL.block + TL.gap, Math.floor((timeWidth - left) / n));
  const wide = at.map(c => Math.min(Math.max(TL.wide, col - TL.gap), c.span * col - TL.gap));
  g.forEach((e, i) => set($('foreignObject', e), { x: at[i].col * col + TL.bar, width: wide[i] - TL.bar }));
  const y = timeHeights(g.map(e => { const s = $('section', e); return [...s.children].at(-1).getBoundingClientRect().bottom - s.getBoundingClientRect().top + TL.gap; }));
  g.forEach((e, i) => { const m = timeMoves[i], top = y(m.from), height = y(m.to ?? NOW) - top - TL.gap;
    set($('rect', e), { x: at[i].col * col, y: top, width: TL.bar, height }); set($('foreignObject', e), { y: top, height }); });
  const ticks = [], height = y(NOW), width = Math.max(timeWidth - left, n * col);
  for (let t = timeStart(); t <= NOW; t += (TL.tick.findLast(k => k[0] <= t) || TL.tick[0])[1]) if (!ticks.length || y(t) - y(ticks.at(-1)) >= TL.tickGap) ticks.push(t);
  $('.tl-lines', box).innerHTML = ticks.map(t => `<line x1="0" x2="100%" y1="${y(t)}" y2="${y(t)}"/>`).join('');
  // the periods overlap: one column out of two
  $('.tl-axis', box).innerHTML = ticks.map(t => `<line x1="${2 * TL.era}" x2="100%" y1="${y(t)}" y2="${y(t)}"/><text x="${2 * TL.era + 2}" y="${y(t) + 12}">${t}</text>`).join('')
    + timeEras().map((x, i) => { const X = i % 2 * TL.era, a = y(Math.max(x.from, timeStart())), b = Math.max(y(x.to) - TL.gap, a + TL.gap);
      return `<g data-fam="${x.e}"><rect x="${X}" y="${a}" width="${TL.era - 2}" height="${b - a}" rx="3"/><text class="era" transform="translate(${X + 5} ${a + 8}) rotate(90)">${sup(T('era.' + x.e))}</text></g>`; }).join('');
  set($('.tl-axis', box), { width: left, height }); set($('.tl-b', box), { width, height });
}
function mountTimeline() {
  timeObs?.disconnect(); const box = $('#timeBox'); if (!box) return;
  drawTimeline(); const go = timeGo; timeGo = '';
  document.fonts.ready.then(() => { if (!box.isConnected) return; drawTimeline(); if (go) requestAnimationFrame(() => timeJump(go, 'instant')); });
  timeObs = new ResizeObserver(() => { if (box.isConnected && box.clientWidth !== timeWidth) drawTimeline(); }); timeObs.observe(box);
}
// a period: the page scrolls to its first movement, below what stays at the top of the screen (the header and the buttons of the periods)
function timeJump(e, behavior) {
  const id = timeEras().find(x => x.e === e)?.first.id; if (!id) return;
  const s = $(`[data-m="${id}"] section`), nav = $('.tl-nav'), css = getComputedStyle(nav), cover = css.position === 'sticky' ? parseFloat(css.top) + nav.offsetHeight : $('header').offsetHeight;
  $('#timeBox').scrollLeft = $(`[data-m="${id}"] rect`).x.baseVal.value;
  scrollBy({ top: s.getBoundingClientRect().top - cover - TL.gap, behavior }); s.focus({ preventScroll: true });
}
let timeGo = '';  // period clicked on the home page: the timeline opens on it
document.addEventListener('click', e => { const go = e.target.closest('[data-go]'), b = e.target.closest('.tl-nav [data-era]');
  timeGo = go && !e.ctrlKey && !e.metaKey && !e.shiftKey ? go.dataset.go : '';
  if (b) timeJump(b.dataset.era, matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth'); }, true);
