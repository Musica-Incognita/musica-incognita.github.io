// World map (#/map), shared by both sites; added after app.js (common.SCRIPTS). Each site provides MAP_STEPS, MAP_TITLE(), nArt(), mapCounts() and
// its page, mapPage(), with the element #mapbox
// Background: assets/world.js (scripts/worldmap.py: Natural Earth, Equal Earth projection), loaded on the first visit.
// The map is built once (per language), then put back in each rendering: the zoom and the position stay,
// except when it is reached through a “Map” link (header, footer): it starts again from the whole world (mapReset).
// A click on a country adds it to the country filter (st.country), a second click removes it; a country added through the
// “Country” field of the filter column is framed by the map (microstates included).
let mapW = null, mapLang = '', mapLoading = false, mapPrev = null, mapClicked = false, mapCnt = {}, mapApply, mapZoomTo, mapRetip, mapObs;
// font loaded afterwards (flags): the tooltip shown is measured again (a single listener, for the current map)
document.fonts.addEventListener('loadingdone', () => { if (mapW?.isConnected) mapRetip(); });
const mapV = { cx: null, cy: null, k: 1 }, MAP_ZOOM = 16, MAP_SLIDE = 24;  // centre (units of the background; null: that of the world), zoom (1: the whole world) and maximum zoom (four clicks on +); pixels slid by one finger before the hint
const mapReset = () => { Object.assign(mapV, { cx: null, cy: null, k: 1 }); mapPrev = [...st.country]; };  // countries already chosen: no framing either
// instructions: clicks and wheel, or fingers on a screen without a mouse
const mapHelp = () => T(matchMedia('(hover:none) and (pointer:coarse)').matches ? 'map.help_touch' : 'map.help');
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
  const showHint = k => { hint.textContent = T(k); hint.classList.add('show'); clearTimeout(hintT); hintT = setTimeout(() => hint.classList.remove('show'), 1200); };
  svg.addEventListener('wheel', e => {
    if (!e.ctrlKey && !e.metaKey) { showHint('map.wheel_hint'); return; }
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
  // mouse: drag to move; fingers: one scrolls the page (touch-action of .map), two move and zoom the map, and the finger that slides sideways
  // is told so; click or touch without moving: choose the country
  const pts = new Map(); let moved = 0, downOn = null, pinch = 0, mid = null;
  const pair = () => { const [a, b] = [...pts.values()]; return [Math.hypot(a[0] - b[0], a[1] - b[1]), [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]]; };  // gap and middle of the two fingers
  svg.addEventListener('touchmove', e => { if (e.touches.length > 1 && e.cancelable) e.preventDefault(); }, { passive: false });  // otherwise two fingers would scroll the page as well
  // preventDefault: no focus on click (reserved for the keyboard), no text selection
  svg.addEventListener('pointerdown', e => { e.preventDefault(); svg.setPointerCapture(e.pointerId); pts.set(e.pointerId, [e.clientX, e.clientY]);
    [pinch, mid] = pts.size > 1 ? pair() : [0, null];  // measured from the start: otherwise the first move makes the map jump
    // left click only (a right or middle click does not choose the country)
    if (pts.size === 1) { moved = 0; downOn = e.button === 0 ? e.target.closest('[data-c]')?.dataset.c || null : null; } else downOn = null; });
  svg.addEventListener('pointermove', e => { const p = pts.get(e.pointerId);
    if (!p) { if (e.pointerType === 'mouse') { byFocus = false; hover(e.target.closest('[data-c]'), e); } return; }
    const dx = e.clientX - p[0], dy = e.clientY - p[1]; pts.set(e.pointerId, [e.clientX, e.clientY]);
    if (pts.size === 1) { moved += Math.abs(dx) + Math.abs(dy);
      if (e.pointerType !== 'mouse') { if (moved > MAP_SLIDE && moved < Infinity) showHint('map.touch_hint'); return; }
      if (moved > 4) { svg.classList.add('drag'); hover(null); }
      const u = unit(); mapV.cx -= dx * u; mapV.cy -= dy * u; mapApply(); return; }
    const [d, m] = pair(), r = svg.getBoundingClientRect();
    if (pinch) { const u = unit(); mapV.cx -= (m[0] - mid[0]) * u; mapV.cy -= (m[1] - mid[1]) * u; zoomAt(m[0] - r.left, m[1] - r.top, d / pinch); }
    hint.classList.remove('show'); pinch = d; mid = m; moved = Infinity; });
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
