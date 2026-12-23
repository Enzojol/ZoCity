/* Le ticket (CV), tiré du haut de l'écran. Le contact est dans telephone.js. */
/* Répète un pas de 1/60 s quelle que soit la cadence de l'écran ; le pas rend vrai tant qu'il reste à bouger */
const horloge = pas => { let t0 = 0, reste = 0; const tour = t => { reste = Math.min(reste + (t0 ? t - t0 : 16.7), 50); t0 = t; let suite = true; while (reste >= 16.6 && suite) { suite = pas(); reste -= 16.6; } if (suite) requestAnimationFrame(tour); else t0 = reste = 0; }; return () => requestAnimationFrame(tour); };

/* Toucher une vitre pour refermer un panneau ne doit pas l'ouvrir en plus */
const avaler = e => { if (!e.target.closest?.('.card')) return; const non = c => { c.preventDefault(); c.stopPropagation(); }; addEventListener('click', non, { capture: true, once: true }); setTimeout(() => removeEventListener('click', non, true), 400); };

export function ticket(el, moi, calme) {
  el.innerHTML = `<button type="button" aria-expanded="false" aria-controls="papier">CV</button><div class="papier" id="papier" tabindex="-1"><p class="nom">${moi.nom}</p><p class="titre">${moi.role}</p><hr>
<ul>${moi.parcours.map(([d, t, l]) => `<li><span>${d}</span><b>${t}</b><em>${l}</em></li>`).join('')}</ul><hr>
<dl>${moi.divers.map(([a, b]) => `<div><dt>${a}</dt><dd>${b}</dd></div>`).join('')}</dl><hr>
<a href="${moi.cv}" target="_blank" rel="noopener"><span class="barres" aria-hidden="true"></span>Ouvrir le CV complet</a></div>`;
  const papier = el.querySelector('.papier'), b = el.querySelector('button'); let y = 0, but = 0, v = 0, haut = 1, prise = null, course = 0, anime = false, angle = 0;
  papier.inert = true;
  const poser = () => { papier.style.visibility = y > .5 ? 'visible' : 'hidden'; el.style.transform = `translateY(${y - haut}px) rotate(${angle}deg)`; };
  const mesurer = () => { haut = papier.offsetHeight; if (but) but = y = haut; poser(); }; mesurer(); document.fonts?.ready.then(mesurer); addEventListener('resize', mesurer);
  /* Un ressort : le papier tombe, dépasse un peu, se balance et se pose */
  const boucle = horloge(() => {
    if (!prise) { v += ((but - y) * .055 - v * .24); y += v; } angle += (Math.max(-3, Math.min(3, -v * .09)) - angle) * .2; poser();
    if (prise || Math.abs(v) > .05 || Math.abs(but - y) > .3 || Math.abs(angle) > .02) return true;
    y = but; v = angle = 0; poser(); return anime = false;
  });
  const lancer = () => { if (!anime) { anime = true; boucle(); } };
  const basculer = ouvert => { but = ouvert ? haut : 0; papier.inert = !ouvert; el.classList.toggle('sorti', ouvert); b.setAttribute('aria-expanded', ouvert); b.textContent = ouvert ? 'Ranger' : 'CV'; if (calme) { y = but; poser(); } else lancer(); };
  b.addEventListener('pointerdown', e => { if (e.button) return; prise = { y: e.clientY, d: y }; course = 0; b.setPointerCapture(e.pointerId); });
  b.addEventListener('pointermove', e => { if (!prise) return; const d = e.clientY - prise.y; course = Math.max(course, Math.abs(d)); if (course < 5) return; const n = Math.max(0, prise.d + d); const c = n > haut ? haut + (n - haut) * .25 : n; v = c - y; y = c; lancer(); });
  const lacher = () => { if (!prise) return; const d = y - prise.d; prise = null; if (course >= 5) basculer(but ? d > -60 : d > 46); }; b.addEventListener('pointerup', lacher); b.addEventListener('pointercancel', lacher);
  b.addEventListener('click', e => { if (course >= 5) { course = 0; return; } basculer(!but); });
  el.addEventListener('keydown', e => { if (e.key === 'Escape' && but) { e.preventDefault(); e.stopPropagation(); basculer(false); b.focus(); } });
  addEventListener('pointerdown', e => { if (but && !el.contains(e.target)) { basculer(false); avaler(e); } });
}
