/* Le site : une salle blanche, neuf bas-reliefs sous verre qui avancent sur un pli. La couleur entre dans celui que l'on touche, puis il devient la page. */
import { P, MOI } from './projets.js';
import { CADRES } from './cadres.js';
import { LARGE, HAUT, RECUL, DALLE, tracer, point } from './pli.js';
import { creerRendu } from './rendu.js';
import { LUES } from './shaders.js';
import { eclairer, sculpter } from './salle.js';
import { graver, encres } from './gravure.js';
import { remplir, animer } from './page.js';
import { ticket } from './objets.js';
import { telephone } from './telephone.js';

const N = P.length, $ = i => document.getElementById(i), page = $('page'), anneau = $('anneau'), racine = document.documentElement, TITRE = document.title;
const calme = matchMedia('(prefers-reduced-motion:reduce)').matches, tactile = matchMedia('(hover:none)').matches;
const cl = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), sm = (a, b, x) => { x = cl((x - a) / (b - a)); return x * x * (3 - 2 * x); }, mix = (a, b, k) => a + (b - a) * k;
const lineaire = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255), fichier = p => `img/${p.id}.webp`, nomDessine = p => `img/noms/${p.id}.${p.nom || 'svg'}`;
const DEPART = P.findIndex(p => p.depart), K = P.map(p => CADRES[p.id]);

anneau.innerHTML = P.map(p => `<a class="card" href="#${p.id}" draggable="false" aria-label="${p.n}, ${p.k}. ${p.tech}"></a>`).join('') + '<svg id="cerne" aria-hidden="true"><polygon/><polygon/></svg>';
$('quai').innerHTML = `<button class="fl" id="prec" aria-label="Projet précédent">←</button>${P.map(p => `<button class="th${p.petit ? ' petit' : ''}" aria-label="${p.n}" data-nom="${p.n}"></button>`).join('')}<button class="fl" id="suiv" aria-label="Projet suivant">→</button>`;
const cartes = [...anneau.querySelectorAll('.card')], cernes = [...$('cerne').children], traits = [...document.querySelectorAll('.th')];

/* ---------- Le défilement : pos est une position continue, sans début ni fin ---------- */
let pos = DEPART - (calme ? 0 : 1.15), want = DEPART, vel = 0, mid = -1, hover = -1, hoverSuite = false;
let u = 0, goal = 0, sel = -1, suite = -1, origineOuverture = null;      /* u : 0 = dalle dans la salle, 1 = page */
let appel = false, jour = calme ? 1 : 0, eclairee = calme, montree = false;   /* appel : la dalle du centre se colore sans survol (clavier, doigt) ; jour : la salle s'éclaire, une fois ses images là (eclairee) */
let W = innerWidth, H = innerHeight, f = 1, cy = .46, CH = 1, rangPx = 400, phone = false, pli = tracer(LARGE);
/* uFerme : où en était l'ouverture quand on a refermé ; enAttente : un projet demandé avant la fin du retour ; enRoute : un projet hors de vue, que la rangée amène d'abord au centre */
let uFerme = 1, enAttente = false, enRoute = false;
const wrap = d => ((d + N / 2) % N + N) % N - N / 2, mod = i => ((i % N) + N) % N;
const go = (i, anime = true) => { want = Math.round(pos) + Math.round(wrap(i - Math.round(pos))); if (!anime || calme) { pos = want; vel = 0; } };

let attente, marque = NaN;
const suivre = () => { if (pos !== marque) { marque = pos; traits.forEach((b, i) => b.style.setProperty('--p', Math.max(0, 1 - Math.abs(wrap(i - pos)) * .8).toFixed(3))); } const m = mod(Math.round(pos)); if (m === mid) return; mid = m; traits.forEach((b, i) => b.setAttribute('aria-current', i === m)); };
/* Les lecteurs d'écran n'entendent que les déplacements de la rangée, une phrase à la fois ; un lien qui a le focus se présente déjà lui-même */
const annoncer = i => { clearTimeout(attente); attente = setTimeout(() => { if (!document.activeElement?.classList.contains('card')) $('annonce').textContent = `${P[i].n}, ${P[i].k}`; }, 350); };
const pousser = (n, montrer = false) => { eclairee = true; jour = Math.max(jour, .75); want = Math.round(want) + n; appel = montrer; aRendre = -1; annoncer(mod(want)); };
$('prec').onclick = () => pousser(-1); $('suiv').onclick = () => pousser(1); traits.forEach((b, i) => b.onclick = () => { go(i); appel = false; aRendre = -1; annoncer(i); });

let cumul = 0, pause = 0;
$('accueil').addEventListener('wheel', e => {
  if (e.ctrlKey) return;   /* pincer pour agrandir reste au navigateur */
  e.preventDefault(); if (goal) return; const n = performance.now(), d = Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY;
  if (n - pause > 220) cumul = 0; if (n < pause) return; cumul += d;
  if (Math.abs(cumul) > 34) { pousser(Math.sign(cumul)); cumul = 0; pause = n + 150; } else pause = Math.max(pause, n);
}, { passive: false });

const souris = { x: innerWidth / 2, y: innerHeight / 2, la: false };
let prise = null, course = 0, doigt = false;
anneau.addEventListener('pointerdown', e => { doigt = e.pointerType === 'touch'; if (e.button || goal) return; prise = { x: e.clientX, p: pos, lx: e.clientX, lt: performance.now(), v: 0 }; course = 0; });
addEventListener('pointermove', e => {
  if (e.pointerType !== 'touch') { souris.x = e.clientX; souris.y = e.clientY; souris.la = !!e.target.closest?.('#anneau'); viser(); }
  if (!prise) return; const dx = e.clientX - prise.x, n = performance.now(); course = Math.max(course, Math.abs(dx)); if (course < 7) return;
  anneau.classList.add('tire'); survoler(-1); aRendre = -1; eclairee = true; jour = Math.max(jour, .75); prise.v = .7 * prise.v + .3 * (e.clientX - prise.lx) / Math.max(1, n - prise.lt); prise.lx = e.clientX; prise.lt = n;
  want = prise.p - dx / rangPx;
});
document.documentElement.addEventListener('pointerleave', () => { souris.la = false; survoler(-1); });
const lacher = () => {
  if (!prise) return;
  if (course >= 7) { const elan = performance.now() - prise.lt < 80 ? prise.v : 0; want = phone ? Math.round(cl(want - elan * 260 / rangPx, prise.p - 1, prise.p + 1)) : Math.round(want - elan * 260 / rangPx); }
  prise = null; anneau.classList.remove('tire');
};
addEventListener('pointerup', lacher); addEventListener('pointercancel', lacher);
anneau.addEventListener('click', e => {
  /* La fin d'un glisser n'est pas un clic ; Entrée, si (detail vaut alors 0) */
  if (course >= 7 && e.detail) { e.preventDefault(); e.stopPropagation(); course = 0; return; }
  /* La dalle se choisit par sa vraie silhouette. Au doigt, une dalle de côté vient d'abord au centre */
  const carte = e.target.closest('.card'), touche = R && (!carte || e.detail) ? toucher(e.clientX, e.clientY) : null, i = touche ? touche.i : carte && !(R && e.detail) ? cartes.indexOf(carte) : -1; if (i < 0) { e.preventDefault(); return; }
  if ((phone || doigt) && i !== mid) { e.preventDefault(); go(i); return; }
  if (touche && rv[i] < .02) origine[i] = [touche.a, touche.b];
  if (!carte) location.hash = P[i].id;
}, true);
anneau.addEventListener('dragstart', e => e.preventDefault());
cartes.forEach((c, i) => {
  c.addEventListener('focus', () => { if (c.matches(':focus-visible')) { go(i); appel = true; } });
  c.addEventListener('blur', () => { if (!goal && !phone) appel = false; });
});
addEventListener('keydown', e => {
  if (e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey) return;
  if (!goal && !e.target.closest?.('#ticket,#contact') && (e.key === 'ArrowRight' || e.key === 'ArrowLeft')) { e.preventDefault(); souris.la = false; survoler(-1); pousser(e.key === 'ArrowRight' ? 1 : -1, true); if (document.activeElement?.classList.contains('card')) cartes[mod(want)].focus({ preventScroll: true }); }
  else if (e.key === 'Escape' && goal) location.hash = 'accueil';
});

/* ---------- La scène : chaque dalle, sa place, sa couleur ---------- */
/* rv : 0 = plâtre, 1 = monde découvert ; leve : la dalle avance et se redresse */
/* Un projet ouvert garde ses couleurs dans la salle, le temps de la visite (le stockage peut être refusé : elles tiennent alors jusqu'au rechargement) */
const ouverts = new Set(); try { for (const id of (sessionStorage.getItem('ouverts') || '').split(' ')) { const i = P.findIndex(p => p.id === id); if (i >= 0) ouverts.add(i); } } catch { /* sans stockage */ }
const retenir = i => { ouverts.add(i); try { sessionStorage.setItem('ouverts', [...ouverts].map(k => P[k].id).join(' ')); } catch { /* sans stockage */ } };
const rv = new Float32Array(N), leve = new Float32Array(N), origine = P.map(() => [0, 0]), encre = P.map(() => [0, 0]);
const cam = [0, .05, RECUL], obj = [1, 1, 0, 0], scene = P.map((_, i) => ({ i, s: 0, x: 0, z: 0, t: 0, y: 0, plat: 0, l: DALLE.l, h: DALLE.h, d: 9 }));
const ecranX = (x, z) => (1 + obj[0] * (x - cam[0]) / (cam[2] - z) + obj[2]) * W / 2, ecranY = (y, z) => (1 - obj[1] * (y - cam[1]) / (cam[2] - z) - obj[3]) * H / 2;
/* Les suivantes reculent le long du pli pour laisser place à une dalle de côté que l'on découvre. Quand elle s'ouvre, elle part de sa place :
   elles l'attendent. pousse : rang d'où elle part ; retenue : leur retard, rendu si l'on referme en chemin */
let pousse = 0, retenue = 1;
const ecart = d => {
  let e = 0; for (const o of scene) { const v = Math.abs(o.d); if (leve[o.i] > 0 && o.d * d > 0 && Math.abs(d) > v + .5) e = Math.max(e, leve[o.i] * sm(.3, .7, v) * (1 - sm(1.3, 1.9, v))); }
  return Math.sign(d) * Math.max(e * .42, pousse && (d - scene[sel].d) * pousse > 0 ? retenue * sm(.2, .8, d * Math.sign(pousse)) * (Math.abs(pli.rang(pousse) - pli.rang(scene[sel].d)) + .25 * sm(0, .3, u)) : 0);
};
/* Place d'une dalle de rang d ; levée, elle quitte le pli pour son propre plan, tournée vers le spectateur */
const placer = (o, d, l) => {
  o.d = d; o.s = pli.rang(d) + ecart(d); const [x, z, t] = pli.en(o.s), n = Math.abs(t); o.plat = l; o.t = t * mix(1, .42, l);
  o.x = x - Math.sin(o.t) * .075 * l - Math.sign(x) * .13 * l * cl(n); o.z = z + Math.cos(o.t) * .075 * l; o.y = .012 * l; o.l = DALLE.l; o.h = DALLE.h; return o;
};
/* La dalle sous un point de l'écran et l'endroit touché. Les verticales restent verticales à l'écran : il suffit de chercher la bonne colonne */
const essai = {};
function dedans(o, X, Y) {
  let a0 = -o.l, q = point(pli, o, a0), x0 = ecranX(q[0], q[1]), z0 = q[1], bon = null;
  for (let k = 1; k <= 20; k++) {
    const a = o.l * (k / 10 - 1), p = point(pli, o, a), x = ecranX(p[0], p[1]);
    if (cam[2] - p[1] > .12 && cam[2] - z0 > .12 && (X - x0) * (X - x) <= 0 && x !== x0) { const m = (X - x0) / (x - x0), z = mix(z0, p[1], m), b = cam[1] + ((1 - 2 * Y / H - obj[3]) * (cam[2] - z)) / obj[1] - o.y; if (Math.abs(b) <= o.h && (!bon || z > bon.z)) bon = { i: o.i, a: mix(a0, a, m), b, z }; }
    a0 = a; x0 = x; z0 = p[1];
  }
  return bon;
}
function toucher(X, Y) {
  /* La dalle déjà levée garde le survol tant que l'on reste sur elle ou sur sa place d'origine */
  if (hover >= 0) { const o = scene[hover], r = dedans(o, X, Y) || dedans(placer(Object.assign(essai, { i: hover }), o.d, 0), X, Y); if (r) return r; }
  let bon = null; for (const o of scene) if (Math.abs(o.d) < 3.3) { const r = dedans(o, X, Y); if (r && (!bon || r.z > bon.z)) bon = r; } return bon;
}
/* Un seul lien reçoit le pointeur : celui de la dalle survolée */
function survoler(i) { if (i === hover) return; cartes[hover]?.classList.remove('vise'); cartes[i]?.classList.add('vise'); hover = i; }
function viser() {
  if (!R) return; const r = !goal && u === 0 && souris.la && !prise && Math.abs(vel) < 1.4 ? toucher(souris.x, souris.y) : null, i = r ? r.i : -1;
  if (i !== hover && i >= 0) { charger(i); if (rv[i] < .02) origine[i] = [r.a, r.b]; } survoler(i);
}

/* ---------- Adresses : #accueil, #projet. Le retour du navigateur suit le même chemin ---------- */
let demonter = null, aRendre = -1, patiente = 0;   /* aRendre : la dalle qui reprendra le focus une fois la page refermée, si la rangée n'a pas bougé entre-temps ; patiente : temps passé à attendre l'image du monde */
const rendreFocus = i => { cartes[i].focus({ preventScroll: true }); appel = cartes[i].matches(':focus-visible'); };
const OUVRE = 1.1, FERME = .85;
function remplirPage(i) {
  const p = P[i]; demonter?.(); suite = mod(i + 1);
  for (const [k, v] of [['--c', p.c], ['--ink', p.ink], ['--vif', p.vif]]) racine.style.setProperty(k, v);
  page.style.transition = 'none'; page.classList.remove('in'); page.offsetWidth; page.style.transition = '';
  page.setAttribute('aria-label', p.n); page.innerHTML = remplir(p, P[suite]); page.scrollTop = 0; demonter = animer(page, p, calme);
  const a = page.querySelector('.suite'); a.onpointerenter = () => hoverSuite = true; a.onpointerleave = () => hoverSuite = false; a.onfocus = () => hoverSuite = true; a.onblur = () => hoverSuite = false;
  hoverSuite = false;
}
function route() {
  const h = location.hash.slice(1), i = P.findIndex(p => p.id === h);
  if (enAttente = i >= 0 && i !== sel && !goal && u > 0 && !calme && !!R) return;
  if (i >= 0) {
    if (i !== sel || !goal) {
      /* Depuis la fin d'une page, la dalle suivante est déjà au centre de la salle : elle s'ouvre de là */
      if (u > 0 && i !== sel) { const o = scene[i]; u = 0; go(i, false); pousse = 0; origineOuverture = Math.abs(o.d) < .01 ? [o.x, o.z, o.t, o.y] : [0, 0, 0, 0]; }
      /* Rouverte pendant qu'elle se referme, elle repart d'où elle est */
      else if (!u) { const o = scene[i]; go(i); enRoute = Math.abs(o.d) > 2.4 && !calme && !!R; pousse = !enRoute && Math.abs(o.d) > .5 ? o.d : 0; retenue = 1; origineOuverture = [o.x, o.z, o.t, o.y]; }
      eclairee = true; jour = 1; sel = i; goal = 1; patiente = 0; survoler(aRendre = -1); retenir(i); charger(i); nommer(i); remplirPage(i); if (calme || !R) u = 1; if (!R) plat();
    }
    $('accueil').inert = true; document.title = `${P[i].n}, ${MOI.nom}`;
  } else {
    if (goal) {
      goal = 0; enRoute = false; uFerme = u; const d = demonter; demonter = null; setTimeout(() => d?.(), 230); page.classList.remove('in');
      /* En fin de page, on est déjà revenu dans la salle, devant la dalle suivante : on y reste */
      if (enFin) { sel = suite; go(sel, false); u = 0; } else go(sel, u < 1);
      souris.la = false; if (calme || !R) u = 0; $('accueil').inert = false; if (R) aRendre = sel; else { plat(); rendreFocus(sel); }
    }
    $('accueil').inert = false; document.title = TITRE;
  }
}
addEventListener('hashchange', route);

/* Le nom et le lien de retour prennent la couleur prévue par l'affiche qu'ils recouvrent */
let affiche = null, cache = false, defil = 0, enFin = false;
function lireAffiche(actif) {
  let a = null; if (actif) for (const x of page.querySelectorAll('.affiche')) if (x.getBoundingClientRect().top <= 44) a = x;
  if (a && page.querySelector('.suite').getBoundingClientRect().top <= 60) a = null;
  /* Quand l'affiche elle-même défile, l'en-tête s'efface plutôt que de passer sur son texte */
  document.body.classList.toggle('passe', !!a && a.getBoundingClientRect().top < -6);
  if (a === affiche) return; affiche = a; document.body.classList.toggle('affiche-en-vue', !!a); if (a) document.body.style.setProperty('--tete', a.dataset.tete);
}

/* ---------- Une image ---------- */
const NOM = P.map(p => lineaire(p.t)), calque = P.map(() => [1, .5]), op = new Float32Array(N * 14), oh = new Float32Array(N * 4), [la, lb, lc, ld] = Array.from({ length: 4 }, () => new Float32Array(LUES * 4));
let dernier = 0, trace = 0, reflets = 0, clock = 0, lx = 0, ly = 0, vu = '', plein = false;
const rafraichir = () => { vu = ''; };
/* Si la machine peine, on calcule moins de pixels. Si cela ne change rien (navigateur bridé à 30 images), on rend sa netteté à l'image ;
   si elle retrouve son aisance, on remonte d'un cran, en attendant deux fois plus longtemps à chaque essai manqué */
const CRANS = [1, .7, .5]; let cran = 0, finesse = 1, moy = 16, lent = 0, aise = 0, patience = 480, essaiCran = null, bride = false;
const nettete = n => { cran = n; finesse = CRANS[n]; lent = aise = 0; R.taille(W, H, finesse); };
function tenir(duree, immobile) {
  moy += (duree - moy) * .06; lent = duree > 24 ? lent + 1 : Math.max(0, lent - .5); aise = moy < 18.5 ? aise + 1 : 0;
  if (essaiCran) { if (--essaiCran.n) return; const vain = moy > essaiCran.moy * .88; essaiCran = null; if (vain) { bride = true; nettete(cran - 1); return; } }
  if (!bride && lent > 45 && cran < 2) { essaiCran = { moy, n: 70 }; nettete(cran + 1); }
  else if (cran && immobile && aise > patience) { patience *= 2; nettete(cran - 1); }
}
function image(now) {
  if (!R) return; requestAnimationFrame(image); const vrai = now - dernier, dt = Math.min(vrai / 1000 || .016, .05); dernier = now; if (!calme) clock += dt;
  if (plein && vrai < 200) tenir(vrai, !vel && (!goal || u === 1));

  /* L'ouverture attend l'image du monde, pas plus d'un instant */
  if (goal && enRoute) enRoute = Math.abs(want - pos) > .03; else if (goal) { if (u < .12 || pretes[sel] || (patiente += dt) > 1.2) u = Math.min(1, u + dt / OUVRE); } else if (u > 0) { u = Math.max(0, u - dt / FERME); if (!goal) retenue *= u / uFerme; if (!u) { pousse = 0; if (enAttente) route(); } }
  if (goal && u > .66 && !page.classList.contains('in')) { page.classList.add('in'); page.focus({ preventScroll: true }); }
  if (u === 1 && goal) { pousse = 0; origineOuverture.fill(0); if (mod(Math.round(want)) !== sel) go(sel, false); want = pos = Math.round(pos); vel = 0; }
  if (eclairee) { if (!montree) { montree = true; document.body.classList.add('eclairee'); } jour = Math.min(1, jour + dt / 1.6); }

  /* Un ressort amorti au plus juste : la rangée part doucement et se pose sans rebond */
  const w = anneau.classList.contains('tire') ? 34 : jour < .75 ? 5.2 : 10.5; if (calme) { pos = want; vel = 0; } else if (eclairee) { const n = 4, h = dt / n; for (let i = 0; i < n; i++) { vel += (w * w * (want - pos) - 2 * w * vel) * h; pos += vel * h; } if (Math.abs(want - pos) < 2e-4 && Math.abs(vel) < 2e-3) { pos = want; vel = 0; } }
  suivre();

  const ouvert = goal || u > 0; if (ouvert) defil = page.scrollTop;
  const couvert = ouvert && goal && u === 1 && defil >= H * .97, e0 = cl(u / .94), e = e0 < .5 ? 8 * e0 ** 4 : 1 - 8 * (1 - e0) ** 4, fin = ouvert ? sm(.80, .97, u) : 0;
  if (ouvert || affiche) lireAffiche(u > (goal ? .6 : .7));
  document.body.classList.toggle('ouvert', !!goal); document.body.classList.toggle('plein', ouvert && u > (goal ? 0 : .3));
  /* Le téléphone laisse la page seule en scène et revient à la fin */
  const reste = ouvert ? page.scrollHeight - H - defil : 0, range = ouvert && !(reste < H * .35 && u === 1); if (range !== cache) $('contact').classList.toggle('range', cache = range);
  /* Sous la dernière affiche, on retrouve la salle, la dalle suivante au centre */
  const rs = couvert ? page.querySelector('.suite')?.getBoundingClientRect() : null, suiteVue = !!rs && rs.top < H && rs.bottom > 0; enFin = suiteVue && rs.top < H * .3;

  if (!ouvert) viser();
  const pose = Math.abs(vel) < .5 && Math.abs(want - pos) < .12;
  const act = suiteVue ? (hoverSuite || (phone || tactile) && rs.top < H * .3 ? suite : -1) : couvert ? -1 : goal ? sel : u > .25 ? sel : hover >= 0 ? hover : (appel || (phone || tactile) && jour === 1) && pose ? mid : -1;

  const suis = 1 - Math.exp(-dt * 3.2); if (!calme) { const dx = (phone ? Math.sin(clock * .23) * .16 : souris.x / W - .5) - lx, dy = (phone ? 0 : souris.y / H - .5) - ly; if (Math.abs(dx) + Math.abs(dy) > .002) { lx += dx * suis; ly += dy * suis; } }

  /* Caméra. À l'ouverture elle avance jusqu'à toucher la dalle, qui remplit alors l'écran */
  const q1 = Math.min(f / (H * 1.06), f * .75 / (W * 1.06)), k = ouvert && !couvert ? e : 0, D = mix(RECUL, q1 + DALLE.e / 2, k), Cy = mix(cy, .5, k);
  cam[0] = lx * .10 * (1 - k); cam[1] = (.05 - ly * .05) * (1 - k); cam[2] = D; obj[0] = 2 * f / W; obj[1] = 2 * f / H; obj[2] = obj[0] * cam[0] / D; obj[3] = 1 - 2 * Cy + obj[1] * cam[1] / D;

  const p0 = suiteVue ? suite : pos, liste = [], lampes = []; let vivant = false, bouge = false; oh.fill(0);
  for (const o of scene) {
    const i = o.i, allume = (i === act || ouverts.has(i)) && pretes[i]; if (rv[i] !== +allume) { if (allume && rv[i] === 0 && i !== hover && !(i === sel && ouvert)) origine[i] = [0, 0]; rv[i] = calme ? cl(rv[i] + (allume ? dt : -dt) / .16) : cl(rv[i] + (allume ? dt / .55 : -dt / .5)); bouge = true; }
    if (allume && i === act && !calme) vivant = true;
    /* Un bas-relief arrivé après les autres sort peu à peu du bloc lisse */
    if (taillees[i] && emerge[i] < 1) { emerge[i] = eclairee ? cl(emerge[i] + dt / .8) : 1; bouge = true; }
    const but = +(i === act); if (Math.abs(but - leve[i]) > .001) { leve[i] += (but - leve[i]) * (calme ? 1 : 1 - Math.exp(-dt * 8.5)); bouge = true; } else leve[i] = but;
    const d = wrap(i - p0), ici = i === sel && ouvert && !couvert ? 1 : 0; placer(o, d, leve[i]);
    let cad = [K[i][0] + lx * .006, K[i][1] + ly * .006, 0, K[i][2] / (1 + .03 * leve[i])], F = 0;
    if (ici) {
      /* La dalle quitte sa place, s'aplatit et grandit ; sa fenêtre s'ouvre du cadrage de la dalle au décor entier */
      /* Au retour, elle rejoint la place qu'elle a maintenant dans la rangée */
      const v = sm(0, .8, e); if (enRoute) origineOuverture = [o.x, o.z, o.t, o.y]; else if (!goal) { const m = u / uFerme; uFerme = u; origineOuverture = [o.x, o.z, o.t, o.y].map((a, j) => mix(a, origineOuverture[j], m)); }
      const [x, z, t, y] = origineOuverture.map(a => mix(a, 0, v)); o.plat = Math.max(o.plat, sm(0, .22, u)); o.x = x; o.z = z; o.t = t; o.y = y;
      o.l = Math.max(DALLE.l, mix(DALLE.l, W * .53 * q1 / f, k)); o.h = mix(DALLE.h, Math.max(DALLE.h, H * .53 * q1 / f), k);
      const z1 = f / q1 / CH; cad = [mix(cad[0], .5, k), mix(cad[1], .5, k), 0, cad[3] * (z1 / cad[3]) ** k]; F = fin;
    }
    /* La fenêtre ne sort jamais du décor, où l'image se répéterait en miroir : ce que l'écran montre de la dalle y tient toujours en entier */
    if (ici) {
      const loin = (D - o.z - DALLE.e / 2) / f, l = Math.min(o.l, W / 2 * loin), h = Math.min(o.h, H * Math.max(Cy, 1 - Cy) * loin); cad[3] = Math.min(cad[3], .5 / h, 8 / 9 / l);
      const mx = l * cad[3] * 9 / 16, my = h * cad[3]; cad[0] = cl(cad[0], mx, 1 - mx); cad[1] = cl(cad[1], my, 1 - my);
    }
    cad[2] = cad[3] * 9 / 16;
    const rang = Math.abs(d), la0 = 1 - sm(3.2, 4, rang); for (let j = 0; j < 7; j++) { const q = point(pli, o, o.l * (j / 3 - 1)); op[(i * 7 + j) * 2] = q[0]; op[(i * 7 + j) * 2 + 1] = q[1]; }
    oh.set([o.y, o.h, la0 * (1 - sm(.3, .7, ici ? e : 0)), 0], i * 4);
    const org = origine[i], R1 = Math.hypot(Math.abs(org[0]) + DALLE.l, Math.abs(org[1]) + DALLE.h) + .16, rayon = rv[i] <= 0 ? -1 : calme ? 9 : ici && rv[i] === 1 ? 9 : .03 + (1 - (1 - rv[i]) ** 1.7) * R1 * (rv[i] === 1 ? 1.4 : 1), force = (rv[i] > 0 ? 1 : 0) * (calme ? rv[i] : 1) * (1 - .6 * k * ici);
    /* Une dalle qui a gardé ses couleurs éclaire moins la salle que celle que l'on regarde, et s'éteint avant de quitter la vue */
    const lampe = force * (ouverts.has(i) ? mix(.45, 1, leve[i]) : 1) * (ici ? 1 : 1 - sm(2.1, 2.7, rang)); if (rv[i] > 0 && lampe > 0) lampes.push({ rang: i === act ? -1 : rang, v: [[o.x, o.y, o.z, o.t], [o.l, o.h, i, lampe * 6.5], cad, [...org, rayon, 0]] });
    if (rang < 3.4 && surEcran(o)) liste.push({ i, z: o.z, dp: [o.s, o.y, o.l, o.h], pl: [o.x, o.z, o.t, o.plat], cad, org: [...org, rayon], voile: calme ? rv[i] : 1, taillee: sm(0, 1, emerge[i]), ouv: [ici ? e : 0, F, (1 - cl((ici ? e : 0) * 7)) * (1 - sm(1.2, 1.75, Math.max(rang, ici * Math.abs(pousse)))) * (ouvert && !couvert ? 1 - sm(0, .2, u) : 1) * +!!graves], encre: encre[i], force: force * +(rv[i] > 0), nm: [P[i].demi * calque[i][0], P[i].demi * calque[i][1] * 16 / 9, P[i].typ, ici ? sm(.42, .9, u) : 0], tc: NOM[i] });
  }
  const nl = Math.min(lampes.length, LUES); lampes.sort((a, b) => a.rang - b.rang).slice(0, nl).forEach(({ v }, j) => [la, lb, lc, ld].forEach((t, k) => t.set(v[k], j * 4)));
  if (!ouvert) { situer(); if (aRendre >= 0) { rendreFocus(aRendre); aRendre = -1; } }

  /* Rien à refaire sous une page qui couvre tout, ni quand rien n'a bougé ; la seule dérive de la lumière se contente de 30 images par seconde */
  if (couvert && !suiteVue) { plein = false; return; }
  const cle = [pos, lx, ly, jour, u, W, H, finesse, suiteVue, ...rv].map(v => (+v).toFixed(4)).join(); bouge ||= cle !== vu; plein = bouge || vivant;
  if (!plein && (calme || now - trace < 31)) return; vu = cle; trace = now;
  /* Une dalle posée ne vit que par son décor : ombres, lueurs et reflets attendent alors la lente dérive de la lumière */
  const stable = !bouge && now - reflets < 240; if (!stable) reflets = now;
  /* La pièce s'assombrit à peine quand un monde se découvre : c'est ce qui fait paraître sa couleur allumée */
  const baisse = 1 - .1 * Math.max(...rv.map((v, i) => v * leve[i])) * (suiteVue ? .5 : 1);
  liste.sort((a, b) => b.z - a.z); const seule = u === 1 && goal && !couvert;
  R.dessiner({ t: clock, cam, obj, op, oh, allu: nl, la, lb, lc, ld, souris: [lx * 2.6, .1 - ly * 1.8, 1.05, .5], reglage: [mix(.74, 1, sm(0, .8, jour)) * baisse, sm(.1, 1, jour) * baisse, Math.sin(clock * .045) * .010, Math.sin(clock * .031 + 1) * .005] }, seule ? liste.filter(d => d.i === sel) : liste, seule, stable);
}
function surEcran(o) {
  let a = 1e9, b = -1e9; for (let k = -4; k <= 4; k++) { const p = point(pli, o, o.l * k / 4); if (cam[2] - p[1] < .06) { a = Math.min(a, p[0] < 0 ? -1e6 : W); b = Math.max(b, p[0] < 0 ? 0 : 1e6); continue; } const x = ecranX(p[0], p[1]); a = Math.min(a, x); b = Math.max(b, x); }
  return b > -20 && a < W + 20;
}
/* Les liens suivent les dalles, pour le clavier et les lecteurs d'écran ; le cerne dessine la vraie silhouette */
const cadre = P.map(() => null);   /* hors de vue, un lien reste atteignable au clavier : un point au bord de l'écran */
function situer() {
  let cerne = '';
  for (const o of scene) {
    const c = cartes[o.i], dehors = Math.abs(o.d) > 2.6; const haut = [], bas = [];
    if (!dehors) for (let k = -6; k <= 6; k++) { const p = point(pli, o, (o.l + .012) * k / 6); if (cam[2] - p[1] < .12) continue; const x = ecranX(p[0], p[1]); haut.push([x, ecranY(o.y + o.h + .012, p[1])]); bas.unshift([x, ecranY(o.y - o.h - .012, p[1])]); }
    const t = [...haut, ...bas], x = t.map(p => cl(p[0], 0, W)), y = t.map(p => p[1]), a = Math.min(...x), b = Math.max(...x), g = Math.min(...y), l = Math.max(...y);
    const n = !t.length || b - a < 2 ? '' : `${Math.round(a)},${Math.round(g)},${Math.round(b - a)},${Math.round(l - g)}`;
    if (n !== cadre[o.i]) { cadre[o.i] = n; const s = c.style, [X, Y, L, Ha] = n.split(','); s.transform = n ? `translate(${X}px,${Y}px)` : `translate(${o.d < 0 ? 0 : W - 1}px,${Math.round(H / 2)}px)`; s.width = n ? L + 'px' : '1px'; s.height = n ? Ha + 'px' : '1px'; }
    if (n && document.activeElement === c && c.matches(':focus-visible')) cerne = t.map(p => p.map(v => v.toFixed(1)).join()).join(' ');
  }
  if (cernes[0].getAttribute('points') !== cerne) cernes.forEach(c => c.setAttribute('points', cerne));
}

let graves = false;
function graverTout() { if (!R) return; const l = DALLE.l * 2 * f / RECUL, ech = Math.min(Math.min(devicePixelRatio || 1, 2) * 1.25, 1000 / l); R.texte(P.map(p => graver(p, l, ech))); graves = true; rafraichir(); }
function placerNoms() {
  /* Taille et hauteur du nom dessiné dans la page ouverte : les affiches sont composées autour, elles ne dépendent pas des dalles */
  const couche = !phone && H <= 560, large = Math.min(W / H < 1 ? .32 : .41, .84 * .75 * 9 / 16), ref = phone ? Math.min(W * .7, H * .37, 420) : Math.min(W * .24, H * (couche ? .5 : .45), 470), ech = ref / (large * CH * 16 / 9);
  for (const p of P) {
    p.demi = (p.tl || .76) * .5 * large; const hn = p.demi * 16 / 9 / (p.rapport || 3); p.typ = Math.min(p.ty, .84 - hn * ech);
    /* Dans une fenêtre basse, le nom reste au-dessus de ce qui est écrit en bas de l'affiche */
    if (!phone) p.typ = Math.min(p.typ, .5 + (H / 2 - (H <= 480 ? 40 : 66)) / CH - hn);
  }
  rafraichir();
}
function taille() {
  W = innerWidth; H = innerHeight; phone = W < 720 || W / H < .8; const couche = !phone && H <= 560, forme = phone ? HAUT : LARGE;
  /* Sur un écran étroit, la dalle laisse deviner ses voisines de chaque côté ; sur un téléphone couché, elle dégage l'en-tête */
  pli = tracer(forme); f = Math.min(forme.foc * H * (couche ? .92 : 1), (phone ? .66 : .74) * W / .75 * RECUL); CH = Math.max(W / 16, H / 9) * 9; cy = couche ? .49 : .46;
  rangPx = Math.max(140, (phone ? .34 : .57) * f / forme.foc);
  placerNoms(); if (R) { R.taille(W, H, finesse); R.pli(pli.table); if (graves) graverTout(); }
}

/* ---------- Sans WebGL 2 : les mêmes dalles en images, à plat ---------- */
const adresse = f => `url(${new URL(f, document.baseURI)})`;
const plat = () => { const p = P[sel]; for (const [k, v] of [['--decor', adresse(fichier(p))], ['--nom', adresse(nomDessine(p))], ['--teinte-nom', p.t], ['--ty', p.typ * 100 + '%'], ['--suivant', adresse(fichier(P[suite < 0 ? sel : suite]))], ...['--kx', '--ky', '--kz'].map((k, j) => [k, K[suite < 0 ? sel : suite][j]])]) page.style.setProperty(k, v); page.classList.toggle('in', !!goal); document.body.classList.toggle('ouvert', !!goal); document.body.classList.toggle('plein', !!goal); if (goal) page.focus({ preventScroll: true }); };
function secours() {
  document.body.classList.add('sans-verre'); document.body.classList.remove('affiche-en-vue', 'passe');
  cartes.forEach((c, i) => { c.style.cssText = `--platre:${adresse(`img/platre/${P[i].id}.webp`)};--decor:${adresse(fichier(P[i]))};`; c.innerHTML = `<i class="clair"></i><span><b>${P[i].n}</b>${P[i].k}</span><span class="bas">${P[i].tech}</span>`; c.onpointerenter = () => survoler(i); c.onpointerleave = () => survoler(-1); });
  const poser = () => {
    taille(); pos = want; suivre();
    const h = f / RECUL, l = h * .75;
    cartes.forEach((c, i) => {
      const d = wrap(i - pos), m = d ? .8 : 1, x = cl(W / 2 + d * l * 1.12, -l, W + l), hi = h / K[i][2], net = i === hover || ouverts.has(i) || hover < 0 && (phone || appel) && i === mid; traits[i].style.setProperty('--p', +(i === mid));
      for (const [k, v] of [['width', l], ['height', h], ['--fh', hi], ['--fx', l / 2 - K[i][0] * hi * 16 / 9], ['--fy', h / 2 - K[i][1] * hi]]) c.style.setProperty(k, v + 'px');
      c.style.transform = `translate(${x - l / 2}px,${H * cy - h / 2}px) scale(${m})`; c.style.opacity = +(Math.abs(d) <= 2.5); c.classList.toggle('net', net);
    });
  };
  poser(); setInterval(poser, 100);
  const ranger = () => { const loin = goal && page.scrollHeight - H - page.scrollTop > H * .35; $('contact').classList.toggle('range', loin); $('ticket').classList.toggle('range', loin); };
  page.addEventListener('scroll', ranger); setInterval(ranger, 150);
}

/* ---------- Départ ---------- */
let R = null; const pretes = P.map(() => false), taillees = P.map(() => false), emerge = new Float32Array(N), demandes = [], nommes = [];
/* Le monde en couleurs d'une dalle, demandé une seule fois */
function charger(i) { return demandes[i] ||= new Promise(ok => { if (!R) return ok(); const m = new Image(); m.onload = () => { R?.decor(i, m); encre[i] = encres(m, K[i]); pretes[i] = true; rafraichir(); ok(); }; m.onerror = () => { demandes[i] = undefined; ok(); }; m.src = fichier(P[i]); }); }
/* Les noms dessinés ne servent qu'aux pages : ils arrivent après la salle, sauf si l'on ouvre tout de suite */
function nommer(i) { if (!R || nommes[i]) return; nommes[i] = true; const p = P[i], m = new Image(); m.onload = () => { if (R) calque[i] = R.nom(i, m); p.rapport = m.width / m.height; placerNoms(); }; m.onerror = () => { if (R) calque[i] = R.nom(i); }; m.src = nomDessine(p); }
try { R = creerRendu($('gl'), P, { largeur: innerWidth < 720 ? 1600 : 1920, max: 2 }); } catch (err) { console.error(err); }
taille(); suivre();
telephone($('contact'), MOI, calme); ticket($('ticket'), MOI, calme);
/* CV et téléphone partagent le même coin : ouvrir l'un range l'autre */
for (const [a, x, b, y, z] of [['ticket', 'sorti', 'contact', 'decroche', '.appel'], ['contact', 'decroche', 'ticket', 'sorti', 'button']]) {
  let etait = false; new MutationObserver(() => { const est = $(a).classList.contains(x); if (est && !etait && $(b).classList.contains(y)) $(b).querySelector(z).click(); etait = est; }).observe($(a), { attributes: true, attributeFilter: ['class'] });
}
if (R) {
  document.fonts.load('600 20px "Instrument Sans"').catch(() => {}).then(graverTout);
  const premier = P.findIndex(p => '#' + p.id === location.hash), milieu = premier < 0 ? DEPART : premier; if (premier >= 0) pos = want = premier;
  const ordre = P.map((_, i) => i).sort((a, b) => Math.abs(wrap(a - milieu)) - Math.abs(wrap(b - milieu))), relief = i => sculpter(R, i, P[i]).then(() => { taillees[i] = true; rafraichir(); }, () => {});
  /* La salle et les trois dalles que l'on voit d'abord, leurs couleurs ensuite, puis le reste, une à une */
  if (premier >= 0) charger(premier);
  const allumer = () => { eclairee = true; P.forEach((_, i) => nommer(i)); }; setTimeout(allumer, 2500);
  Promise.all([eclairer(R, rafraichir), ...ordre.slice(0, 3).map(relief)]).then(allumer).then(() => Promise.all([charger(ordre[0]), ...ordre.slice(3, 5).map(relief)])).then(() => Promise.all(ordre.slice(1, 3).map(charger)))
    .then(() => ordre.slice(3).reduce((q, i, n) => q.then(() => Promise.all([n > 1 && relief(i), charger(i)])), Promise.resolve()));
  let z; addEventListener('resize', () => { clearTimeout(z); z = setTimeout(taille, 80); });
  requestAnimationFrame(image);
  /* Contexte repris par le système (mémoire, veille) : décors en images, puis on repart quand il revient */
  $('gl').addEventListener('webglcontextlost', e => { e.preventDefault(); R = null; if (goal) u = 1; secours(); if (goal) plat(); });
  $('gl').addEventListener('webglcontextrestored', () => location.reload());
} else secours();
route();
