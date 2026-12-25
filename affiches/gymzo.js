// Gymzo : sept affiches d'une même campagne, collées l'une sur l'autre au défilement.
// L'affiche 1 est transparente : le site peint le décor et le nom derrière elle.
import { serie } from './serie.js';

const JOURS = ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche'];
const coche = '<svg class="gm-coche" viewBox="0 0 24 20" aria-hidden="true"><path d="M2 11 9 18 22 2"/></svg>';
const corps = (nom, dit) => `<i class="gm-corps gm-${nom}" role="img" aria-label="${dit}"></i>`;

// Le relief : une ligne par semaine, la plus ancienne au fond, un pic par série. Semaines d'exemple.
const SEMAINES = [5, 6, 3, 7, 8, 6, 9, 8, 10, 7, 11, 9];
const L = 1200, PAS = 34, ECART = 26, HAUT = 150;
const hasard = n => { const x = Math.sin(n * 91.7) * 4375.5; return x - Math.floor(x); };
const relief = () => SEMAINES.map((series, s) => {
  const base = HAUT + s * ECART, milieu = L * .64, points = [[-10, 0]];
  for (let i = -6; i < series + 6; i++) {
    const x = milieu + (i - (series - 1) / 2) * PAS, ecart = Math.max(-i, i - series + 1, 0), h = hasard(s * 31 + i + 7);
    // Les séries lourdes sont au milieu de la séance, les charges montent avec les semaines.
    const haut = ecart ? 40 * Math.exp(-ecart * .75) * (.7 + .6 * h) : HAUT * (.5 + .5 * Math.cos((i / Math.max(series - 1, 1) - .5) * 2.2)) * (.72 + .28 * h) * (.5 + .042 * s);
    points.push([x, haut]);
    if (!ecart || i < 0) points.push([x + PAS * (.4 + .2 * h), haut * (ecart ? .8 : .55 + .2 * h)]);
  }
  points.push([L + 10, 0]);
  const trait = points.map(([x, y], i) => `${i ? 'L' : 'M'}${x.toFixed(1)} ${(base - y).toFixed(1)}`).join('');
  return `<g style="--s:${s};--b:${base}px"><path class="gm-plein" d="${trait}V${base + 260}H-10Z"/><path class="gm-crete" d="${trait}"/></g>`;
}).join('');

export const html = `
<section class="affiche gm-arrivee" data-tete="#f9efdb"><div class="feuille">
  <h2 class="gm-bande"><span>Un corps s’allume,</span> <span>muscle par muscle</span></h2>
  <p class="gm-generique"><span>carnet de <b>musculation</b></span> <span>application <b>Android</b> en <b>React Native</b></span> <span>serveur <b>FastAPI</b></span></p>
</div></section>

<section class="affiche gm-semaine" data-tete="#0b0a08"><div class="feuille">
  <div class="gm-lames" aria-hidden="true">${JOURS.map((j, i) => `<div style="--i:${i}"><b class="gm-geant">${j[0]}</b>${i < 6 ? '<i class="gm-corps gm-nu"></i>' : ''}<i class="gm-corps gm-encre"></i></div>`).join('')}</div>
  <div class="gm-papier"></div>
  <div class="gm-dit">
    <h2 class="gm-t">Le corps se remplit au fil de la semaine.</h2>
    <p class="gm-texte">Chaque séance allume les muscles travaillés. Orange, c’est entamé. Rose, l’objectif de la semaine est atteint.</p>
  </div>
</div></section>

<section class="affiche gm-jour1" data-tete="#efe9dc"><div class="feuille">
  <div class="gm-disque" aria-hidden="true"></div>
  <h2><span class="gm-geant">Lundi</span> <span class="gm-tampon">c’est fait ${coche}</span></h2>
  ${corps('lundi', 'Corps de verre de trois quarts, pectoraux et triceps allumés')}
  <div class="gm-papier"></div>
  <p class="gm-texte">Un muscle travaillé lundi est déjà fait. Son niveau se lit par rapport à l’objectif de la semaine.</p>
</div></section>

<section class="affiche gm-jouer" data-tete="#e9e2d2"><div class="feuille">
  <h2 class="gm-t">Allumer tout le corps</h2>
  <div class="demo-gymzo"></div>
</div></section>

<section class="affiche gm-note" data-tete="#0b0a08"><div class="feuille">
  <div class="gm-nombre" aria-hidden="true"><span class="gm-fantome">70</span><span class="gm-pose">70</span></div>
  ${corps('bras', 'Corps de verre de trois quarts, pectoraux et triceps allumés, devant le nombre 70')}
  <div class="gm-papier"></div>
  <p class="gm-unite" aria-hidden="true"><b>kg</b> <b>8 reps</b></p>
  <div class="gm-dit">
    <h2 class="gm-t">Noté tout de suite.</h2>
    <p class="gm-texte">La série s’écrit d’abord dans le téléphone, la synchronisation suit. Les poids de la dernière fois restent en gris, à valider.</p>
  </div>
</div></section>

<section class="affiche gm-retour" data-tete="#0b0a08"><div class="feuille">
  <h2 class="gm-geant">Fait</h2>
  ${corps('fait', 'Corps de verre de face, les muscles de la séance allumés')}
  <div class="gm-papier"></div>
  <div class="gm-record"><p><b>27 kg</b><span>Extension triceps</span><span>avant 25</span></p><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path d="M100 0H72L0 100"/></svg><i></i></div>
  <div class="gm-dit">
    <p class="gm-sous">Retour de séance</p>
    <p class="gm-texte">Les muscles travaillés s’allument un par un. Un record s’épingle sur le bras qui l’a battu.</p>
  </div>
</div></section>

<section class="affiche gm-fin" data-tete="#efe9dc"><div class="feuille">
  ${corps('dos', 'Corps de verre vu de dos, grands dorsaux et haut du dos allumés')}
  <svg class="gm-relief" viewBox="0 0 ${L} ${HAUT + ECART * 11 + 20}" preserveAspectRatio="none" role="img" aria-label="Relief de douze semaines d’exemple : une ligne par semaine, un pic par série">${relief()}</svg>
  <div class="gm-papier"></div>
  <div class="gm-dit">
    <h2 class="gm-t">Douze semaines</h2>
    <p class="gm-texte">Une ligne par semaine, un pic par série. Chacun des 19 groupes musculaires a son relief. Poids et séances de cette page sont des exemples.</p>
  </div>
  <div class="gm-bas">
    <div class="cartel"></div>
    <dl><div><dt>1 156</dt><dd>exercices, à chercher par nom ou par muscle</dd></div><div><dt>1 263</dt><dd>tests automatiques, application et serveur</dd></div></dl>
  </div>
</div></section>`;

const jouer = serie({ '.demo-gymzo': () => import('../demos/gymzo.js') });

export function monter(el, options = {}) {
  const monte = jouer(el, options);
  // Les corps sont des fonds masqués : le navigateur ne sait pas les retenir jusqu'à l'approche de leur affiche.
  const approche = new IntersectionObserver(entrees => {
    for (const e of entrees) if (e.isIntersecting) { e.target.classList.add('proche'); approche.unobserve(e.target); }
  }, { root: options.conteneur ?? null, rootMargin: '150% 0px' });
  el.querySelectorAll('.affiche').forEach(a => approche.observe(a));
  return { detruire() { approche.disconnect(); monte.detruire(); } };
}
