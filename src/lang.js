// Choix de la langue, commun aux pages (inséré tel quel par build.py dans leur gabarit, src/index.html, après
// window.MI_BOOT = { langs: { <code>: … }, def: <langue par défaut> }) : ?lang=, sinon le dernier choix (localStorage
// mi-lang), sinon une langue du navigateur (code complet, puis ses deux premières lettres : pt-BR, puis pt), sinon la
// langue par défaut. Résultat dans MI_BOOT.lang et l'attribut lang de la page.
(() => {
  const B = window.MI_BOOT, ok = l => typeof l === 'string' && Object.prototype.hasOwnProperty.call(B.langs, l);
  let saved = null;
  try { saved = localStorage.getItem('mi-lang'); } catch (e) { /* stockage indisponible (cadre isolé) */ }
  const nav = (navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language || ''])
    .flatMap(l => [String(l).toLowerCase(), String(l).slice(0, 2).toLowerCase()]);
  B.lang = [new URLSearchParams(location.search).get('lang'), saved, ...nav].find(ok) || B.def;
  document.documentElement.lang = B.lang;
})();
