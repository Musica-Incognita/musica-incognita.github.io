// Choice of the language, shared by the pages (inserted as is by build.py into their template, src/index.html, after
// window.MI_BOOT = { langs: { <code>: … }, def: <default language> }): ?lang=, otherwise the last choice (localStorage
// mi-lang), otherwise a language of the browser (full code, then its first two letters: pt-BR, then pt), otherwise the
// default language. Result in MI_BOOT.lang and the lang attribute of the page.
(() => {
  const B = window.MI_BOOT, ok = l => typeof l === 'string' && Object.prototype.hasOwnProperty.call(B.langs, l);
  let saved = null;
  try { saved = localStorage.getItem('mi-lang'); } catch (e) { /* storage not available (isolated frame) */ }
  const nav = (navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language || ''])
    .flatMap(l => [String(l).toLowerCase(), String(l).slice(0, 2).toLowerCase()]);
  B.lang = [new URLSearchParams(location.search).get('lang'), saved, ...nav].find(ok) || B.def;
  document.documentElement.lang = B.lang;
})();
