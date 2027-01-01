// Affiche jouable de Gymzo : chaque série ajoutée remplit ses muscles dans le corps de verre.
// Le mot derrière lui dit la région travaillée. Le corps se tourne au doigt, à la souris ou aux flèches.
import { creerCorps, NOMS } from './gymzo-corps.js';
import { panne } from '../affiches/serie.js';

// Muscles directs puis aidés, d'après le catalogue de l'application ; angle qui montre le mieux le travail.
const EXOS = [
  ['Développé couché', 'Pecs', -18, ['chest'], ['triceps', 'shoulders', 'serratus anterior']],
  ['Tirage vertical', 'Dos', 158, ['lats'], ['biceps', 'forearms']],
  ['Rowing barre', 'Dos', 192, ['upper back'], ['biceps', 'lower back', 'traps']],
  ['Développé militaire', 'Épaules', 38, ['shoulders'], ['triceps', 'traps', 'neck']],
  ['Curl marteau', 'Bras', -32, ['biceps'], ['forearms']],
  ['Gainage latéral', 'Abdos', 14, ['abdominals'], ['obliques', 'glutes']],
  ['Squat', 'Jambes', -24, ['quadriceps', 'glutes'], ['adductors', 'abductors', 'calves']],
  ['Soulevé de terre', 'Jambes', 200, ['hamstrings', 'glutes'], ['lower back', 'calves']],
].map(([nom, mot, angle, directs, aides], i) => ({ i, nom, mot, angle: angle * Math.PI / 180, directs, aides }));

// Réglage de la démonstration : trois séries font l'objectif. Un muscle qui aide s'éclaire sans jamais l'atteindre.
const OBJECTIF = 3;
const DIRECTS = [...new Set(EXOS.flatMap(e => e.directs))];
const TOUR = Math.PI * 2;

// Quand le corps ne peut pas s'afficher, l'affiche garde sa composition : un corps en image, le mot derrière lui,
// et dans le panneau la raison (WebGL 2 absent, ou le message donné).
function sansVerre(el, message) {
  el.querySelector('.gz').classList.add('fixe');
  el.querySelector('.gz-champ').innerHTML = '<span class="gz-mot gm-geant" aria-hidden="true">Corps</span><i class="gm-corps gz-image" role="img" aria-label="Corps de verre de face, muscles allumés"></i>';
  el.querySelector('.gz-panneau').replaceChildren();
  panne(el.querySelector('.gz-panneau'));
  if (message) el.querySelector('.panne').textContent = message;
  return { detruire() { el.innerHTML = ''; } };
}

export function monter(el, { calme = false } = {}) {
  const series = EXOS.map(() => 0);
  let vise = null, etat = null, cote = null, pose = false, arrive = false, attente = 0, detruit = false;

  el.innerHTML = `<div class="gz">
    <div class="gz-panneau">
      <ul class="gz-exos">${EXOS.map(e => `<li><button type="button"><span class="gz-nom">${e.nom}</span><span class="gz-muscles">${e.directs.map(m => NOMS[m]).join(', ')}</span><span class="gz-series" aria-hidden="true">${'<i></i>'.repeat(OBJECTIF)}</span></button></li>`).join('')}</ul>
      <div class="gz-pied"><button type="button" class="gz-semaine">Toute la semaine</button><button type="button" class="gz-vider">Effacer</button></div>
    </div>
    <div class="gz-champ">
      <span class="gz-mot gm-geant" aria-hidden="true">Pecs</span>
      <canvas class="gz-toile" tabindex="0" role="slider" aria-label="Corps de verre, à tourner" aria-valuemin="0" aria-valuemax="360" aria-valuenow="0"></canvas>
      <div class="gz-fiche"><b></b><span></span></div><svg class="gz-fil" aria-hidden="true"><path/><rect width="9" height="9"/></svg>
      <p class="gz-aide">Tourner le corps, toucher un muscle</p>
      <button type="button" class="gz-theme" aria-pressed="false">Nuit</button>
    </div>
    <div class="gz-tranche" aria-hidden="true"><svg viewBox="0 0 8 5"><path d="M0 0h2v2H0zM6 0h2v2H6zM3 3h2v2H3zM6 3h2v2H6z"/></svg><span>Gymzo</span><div class="gz-jauge"><i></i></div><b></b></div>
    <p class="sr" aria-live="polite"></p>
  </div>`;
  const q = s => el.querySelector(s);
  const champ = q('.gz-champ'), toile = q('.gz-toile'), mot = q('.gz-mot'), fiche = q('.gz-fiche'), fil = q('.gz-fil'), annonce = q('.sr');
  const boutons = [...el.querySelectorAll('.gz-exos button')], semaine = q('.gz-semaine'), vider = q('.gz-vider'), theme = q('.gz-theme');

  let corps;
  try { corps = creerCorps(toile, { calme, cadre: { hauteur: .82, y: .475 }, apres: suivre }); }
  catch { return sansVerre(el); }

  // ---------- ce que valent les séries ----------
  const faites = m => EXOS.reduce((n, e) => n + (e.directs.includes(m) ? series[e.i] : 0), 0);
  const aidees = m => EXOS.reduce((n, e) => n + (e.aides.includes(m) ? series[e.i] : 0), 0);
  const niveau = m => { const n = faites(m); return n >= OBJECTIF ? 1 : n ? .3 + .4 * n / OBJECTIF : Math.min(aidees(m) * .13, .6); };
  const parole = m => !DIRECTS.includes(m) ? (aidees(m) ? 'Aide, entamé' : 'À faire') : faites(m) >= OBJECTIF ? 'Objectif ✓' : `${faites(m)}/${OBJECTIF} ${faites(m) ? 'entamé' : 'à faire'}`;
  const atteints = () => DIRECTS.filter(m => niveau(m) === 1).length;
  const fini = () => atteints() === DIRECTS.length;

  function ecrire() {
    corps.muscles.forEach(m => corps.allumer(m, niveau(m)));
    boutons.forEach((b, i) => {
      b.querySelectorAll('i').forEach((c, k) => c.classList.toggle('fait', k < series[i]));
      b.classList.toggle('plein', series[i] >= OBJECTIF);
      b.setAttribute('aria-label', `${EXOS[i].nom}, ${series[i]} série${series[i] > 1 ? 's' : ''} sur ${OBJECTIF}. ${series[i] < OBJECTIF ? 'Ajouter une série' : 'Montrer ses muscles'}`);
    });
    q('.gz-jauge i').style.height = `${atteints() / DIRECTS.length * 100}%`;
    q('.gz-tranche > b').innerHTML = `${atteints()}/${DIRECTS.length}<br>faits`;
    semaine.textContent = fini() ? 'Recommencer' : 'Toute la semaine';
    vider.disabled = !series.some(Boolean);
    champ.classList.toggle('complet', fini());
  }

  // ---------- le mot derrière le verre ----------
  function ajuster() {
    // Il prend toute la largeur du champ, sans jamais monter plus haut que la taille du corps.
    mot.style.fontSize = '100px';
    mot.style.fontSize = `${Math.min(100 * champ.clientWidth * .95 / mot.scrollWidth, champ.clientHeight * .42)}px`;
  }
  function dire(texte) {
    if (mot.textContent === texte) return;
    mot.textContent = texte; ajuster();
    if (!calme) mot.animate([{ clipPath: 'inset(100% 0 0)', translate: '0 30%' }, { clipPath: 'inset(0)', translate: '0 0' }], { duration: 320, easing: 'cubic-bezier(.2,.8,.2,1)' });
  }

  // ---------- la fiche épinglée au muscle ----------
  function epingler(m) {
    // Rien ne s'affiche tant que le corps n'est pas là.
    etat = m; cote = null; fiche.hidden = !(arrive && m); fil.style.display = 'none';
    if (m) { fiche.dataset.n = niveau(m) === 1 ? 2 : niveau(m) ? 1 : 0; fiche.children[0].textContent = NOMS[m]; fiche.children[1].textContent = parole(m); }
    suivre();
  }
  function suivre() {
    if (corps) toile.setAttribute('aria-valuenow', Math.round(((corps.angle % TOUR + TOUR) % TOUR) * 180 / Math.PI) % 360);
    const points = arrive && etat && corps.reperer(etat); if (!points) return;
    // La fiche est à gauche : le fil choisit le côté qui finira de ce côté-là, et ne change jamais en route.
    // Corps arrêté, l'autre côté ne le remplace que s'il est mieux vu.
    if (cote === null) { cote = corps.aGauche(etat); pose = false; }
    if (!corps.enRoute) {
      if (points[1 - cote].vu > points[cote].vu) cote = 1 - cote;
      pose = true;
    }
    const p = points[cote], montre = pose ? p.vu > 0 : p.vu === 2;
    fil.style.display = montre ? '' : 'none';
    if (!montre) return;
    const x = fiche.offsetLeft + 14, y = fiche.offsetTop + fiche.offsetHeight, coude = Math.max(y + 8, p.y - Math.max(p.x - x, 0) * .8);
    fil.children[0].setAttribute('d', `M${x} ${y}V${Math.min(coude, p.y)}L${p.x} ${p.y}`);
    fil.children[1].setAttribute('x', p.x - 4.5); fil.children[1].setAttribute('y', p.y - 4.5);
  }

  // Tourne par le chemin le plus court
  const montrer = a => corps.tourner(corps.angle + Math.atan2(Math.sin(a - corps.angle), Math.cos(a - corps.angle)), true);
  const lacher = () => { if (vise) { vise = null; corps.viser(null); } };

  function ajouter(i) {
    const e = EXOS[i];
    arreter(); lacher();
    if (series[i] < OBJECTIF) series[i]++;
    ecrire(); montrer(e.angle); dire(fini() ? 'Fait' : e.mot); epingler(e.directs[0]);
    annonce.textContent = `${e.nom}. ${e.directs.map(m => `${NOMS[m]} : ${parole(m)}`).join(', ')}. ${atteints()} muscles faits sur ${DIRECTS.length}.`;
  }

  // Les séries qui restent, une à une, pendant que le corps fait un tour complet
  function toutFaire() {
    if (fini()) series.fill(0);
    lacher(); epingler(null); ecrire();
    const reste = EXOS.flatMap(e => Array(OBJECTIF - series[e.i]).fill(e)), depart = corps.angle, arrivee = Math.ceil((depart + .3) / TOUR) * TOUR + TOUR - .3;
    const total = reste.length;
    const suite = () => {
      const e = reste.shift();
      if (!e) { annonce.textContent = 'Semaine complète.'; return; }
      series[e.i] = Math.min(OBJECTIF, series[e.i] + 1); ecrire(); dire(reste.length ? e.mot : 'Fait');
      corps.tourner(depart + (arrivee - depart) * (1 - reste.length / total), true);
      if (calme) suite(); else attente = setTimeout(suite, reste.length ? 150 : 0);
    };
    arreter(); suite();
  }
  const arreter = () => clearTimeout(attente);

  function effacer() {
    arreter(); lacher(); series.fill(0); ecrire(); epingler(null); dire('À faire'); montrer(-.3);
    annonce.textContent = 'Séries effacées.';
  }

  // ---------- tourner, toucher ----------
  let prise = null;
  // Seuls le bouton principal et le premier doigt prennent le corps.
  toile.addEventListener('pointerdown', e => {
    if (e.button || !e.isPrimary) return;
    prise = { id: e.pointerId, x: e.clientX, y: e.clientY, a: corps.angle, avant: e.clientX, v: 0, bouge: false };
  });
  toile.addEventListener('pointermove', e => {
    if (prise && e.pointerId !== prise.id) return;
    if (!prise) { if (e.pointerType === 'mouse') toile.classList.toggle('muscle', !!corps.toucher(...lieu(e))); return; }
    const d = e.clientX - prise.x;
    if (!prise.bouge && Math.abs(d) > 5) { prise.bouge = true; prise.x = e.clientX; arreter(); lacher(); prise.a = corps.angle; corps.tourner(prise.a); toile.setPointerCapture(e.pointerId); toile.classList.add('tire'); return; }
    if (!prise.bouge) return;
    prise.v = .6 * prise.v + .4 * (e.clientX - prise.avant); prise.avant = e.clientX;
    corps.tourner(prise.a + d / 130);
  });
  const relacher = e => {
    if (e.pointerId !== prise?.id) return;
    const { bouge, v } = prise; prise = null; toile.classList.remove('tire');
    if (bouge) { if (!calme && Math.abs(v) > 1.5) corps.tourner(corps.angle + v / 14, true); return; }
    if (e.type !== 'pointerup') return;
    const m = corps.toucher(...lieu(e));
    arreter();
    if (!m || m === vise) { lacher(); if (m) epingler(m); return; }
    vise = m; corps.viser(m); epingler(m);
    const qui = EXOS.find(x => x.directs.includes(m)) ?? EXOS.find(x => x.aides.includes(m));
    if (qui) dire(qui.mot);
    annonce.textContent = `${NOMS[m]} : ${parole(m)}.`;
  };
  const lieu = e => { const r = toile.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  toile.addEventListener('pointerup', relacher);
  toile.addEventListener('pointercancel', relacher);
  toile.addEventListener('keydown', e => {
    const pas = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
    // Échap rend d'abord le corps entier, et ne quitte la page qu'à l'appui suivant
    if (e.key === 'Escape' && vise) { e.preventDefault(); e.stopPropagation(); lacher(); }
    if (!pas) return;
    e.preventDefault(); arreter(); lacher(); corps.tourner(corps.angle + pas * Math.PI / 8, true);
  });

  boutons.forEach((b, i) => b.addEventListener('click', () => ajouter(i)));
  semaine.addEventListener('click', toutFaire);
  vider.addEventListener('click', effacer);
  theme.addEventListener('click', () => {
    const nuit = champ.classList.toggle('nuit');
    corps.habiller(nuit ? 'nuit' : 'jour'); theme.textContent = nuit ? 'Jour' : 'Nuit'; theme.setAttribute('aria-pressed', nuit);
  });

  const tailles = new ResizeObserver(() => { ajuster(); corps.taille(champ.clientWidth < 460 ? { hauteur: .84 } : { hauteur: .82 }); suivre(); });
  tailles.observe(champ);
  document.fonts?.load('900 100px Unbounded').then(ajuster, () => {});

  // L'affiche arrive déjà à moitié allumée : elle est composée avant le premier geste.
  series[0] = 3; series[4] = 3; series[5] = 1; series[6] = 2;
  ecrire(); epingler('chest');
  corps.tourner(-.31);
  corps.pret.then(() => {
    if (detruit) return;
    arrive = true;
    ecrire(); epingler(etat);
  }).catch(err => {
    console.error(err);
    if (detruit) return;
    arreter(); tailles.disconnect(); corps.detruire();
    sansVerre(el, 'Le corps n’a pas pu se charger. Rechargez la page.');
  });

  return { detruire() { detruit = true; arreter(); tailles.disconnect(); corps.detruire(); el.innerHTML = ''; } };
}
