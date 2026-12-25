/* Base commune des séries d'affiches. Une affiche recouvre la précédente au défilement.
   serie({ '.ma-demo': () => import('../demos/x.js') }) rend la fonction monter d'une série.
   Classes posées : anime sur la série (sauf animations réduites), vue sur une affiche déjà vue une fois,
   en-scene tant qu'elle est à l'écran et pas recouverte par la suivante (y lier toute animation continue),
   monte dès qu'elle commence à entrer. */
/* Une démonstration qui ne peut pas tourner le dit, au lieu de laisser un aplat et des boutons sans effet. WebGL 2 n'est mis en cause que s'il manque */
const sansWebgl2 = () => !document.createElement('canvas').getContext('webgl2');
export const panne = (place, absent = sansWebgl2()) => { place.classList.add('en-panne'); if (!place.querySelector('.panne')) place.insertAdjacentHTML('beforeend', `<p class="panne">${absent ? 'Cette démonstration a besoin de WebGL 2, absent de ce navigateur.' : 'Cette démonstration n’a pas pu se charger. Rechargez la page.'}</p>`); };

export const serie = (jeux = {}) => (el, { calme = false, conteneur = null } = {}) => {
  el.classList.toggle('anime', !calme);
  const affiches = [...el.querySelectorAll('.affiche')], guets = [], montes = [];
  let mort = false;
  /* Le décor met 1,15 s à s'ouvrir : une démonstration se télécharge pendant ce temps, mais ne se construit qu'après */
  const ouverte = new Promise(ok => setTimeout(ok, calme ? 0 : 1200));

  /* Une affiche plus haute que l'écran défile jusqu'en bas avant d'être recouverte */
  const caler = () => {
    const h = conteneur ? conteneur.clientHeight : innerHeight;
    for (const a of affiches) a.style.top = `${Math.min(0, h - a.offsetHeight)}px`;
  };
  const tailles = new ResizeObserver(caler);
  for (const e of conteneur ? [...affiches, conteneur] : affiches) tailles.observe(e);

  const guetter = (cibles, options, suite) => {
    const g = new IntersectionObserver(v => v.forEach(e => suite(e, g)), { root: conteneur, ...options });
    cibles.forEach(c => g.observe(c)); guets.push(g);
  };
  guetter(affiches, { threshold: .3 }, (e, g) => { if (e.isIntersecting) { e.target.classList.add('vue'); g.unobserve(e.target); } });
  /* Une affiche recouverte reste collée en haut de l'écran : elle quitte la scène quand la suivante atteint le bord haut */
  const visibles = new Set(), arrivees = new Set();
  const noter = (liste, e) => {
    liste[e.isIntersecting ? 'add' : 'delete'](e.target);
    affiches.forEach((a, i) => a.classList.toggle('en-scene', visibles.has(a) && !arrivees.has(affiches[i + 1])));
  };
  guetter(affiches, { rootMargin: '0px 0px -2px' }, e => { e.target.classList.toggle('monte', e.isIntersecting); noter(visibles, e); });
  guetter(affiches, { rootMargin: '0px 0px -99%' }, e => noter(arrivees, e));

  /* Ce qui se joue n'est chargé qu'à l'approche : le module exporte monter(place, { calme }) et rend { detruire } */
  for (const [ou, charger] of Object.entries(jeux)) {
    const place = el.querySelector(ou); if (!place) continue;
    guetter([place], { rootMargin: '120% 0px' }, async (e, g) => {
      if (!e.isIntersecting) return; g.disconnect();
      let m;
      try { [m] = await Promise.all([charger(), ouverte]); } catch (err) { console.error(err); return panne(place, false); }
      try { if (!mort) montes.push(m.monter(place, { calme })); } catch (err) { console.error(err); panne(place); }
    });
  }
  return { detruire() { mort = true; tailles.disconnect(); guets.forEach(g => g.disconnect()); montes.forEach(m => m?.detruire?.()); el.innerHTML = ''; el.classList.remove('anime'); } };
};
