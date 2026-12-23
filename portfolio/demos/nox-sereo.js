// Une nuit que l'on traverse en faisant glisser la lune. Ce que le dormeur ou la rue fait entendre
// vole jusqu'au téléphone, puis se scelle sur le parchemin. Au matin, la nuit a sa note.

import { astre, charger } from '../affiches/nox-sereo/planches.js';

/* Le soleil et la lune sont là avant la nuit : rien n'apparaît après coup */
await charger('soleil', 'lune');

const ENCRE = '#17100f', VELIN = '#f1e4c8';
const image = n => new URL(`../affiches/nox-sereo/${n}`, import.meta.url).href;

/* ---------- La nuit d'exemple, en minutes depuis le coucher ---------- */
const COUCHER = 23 * 60 + 10, DUREE = 475;   // de 23 h 10 à 7 h 05
const DEPART = 200;                          // ce que l'affiche montre avant tout geste
const SIGNES = [
  { g: 'dehors', t: 14, nom: 'Le dehors', dit: 'un bruit de la rue, une minute' },
  { g: 'souffle', t: 92, nom: 'Le souffle', dit: 'des ronflements, quatorze minutes' },
  { g: 'parole', t: 187, nom: 'La parole', dit: 'quelques mots, une minute' },
  { g: 'eclat', t: 262, nom: 'L’éclat', dit: 'une toux, une seule' },
  { g: 'souffle', t: 338, nom: 'Le souffle', dit: 'les ronflements reviennent, vingt\u2011deux minutes' },
  { g: 'dehors', t: 430, nom: 'Le dehors', dit: 'la rue s’éveille, deux minutes' },
];
const heure = m => { const x = (COUCHER + Math.round(m)) % 1440; return `${Math.floor(x / 60)}\u00a0h\u00a0${String(x % 60).padStart(2, '0')}`; };

const FIXE = matchMedia('(min-width: 720px) and (max-aspect-ratio: 3/5), (min-width: 720px) and (aspect-ratio: 4/5)');   // images fixes, en 9:16 et 4:5

/* ---------- La note de cette nuit : durée, régularité, calme, puis ce que chaque réveil y change ---------- */
const PARTS = [35, 17, 25], SANS = 91;
const REVEILS = { serein: { sur15: 15, total: 92 }, lourd: { sur15: 7, total: 84 }, agité: { sur15: 3, total: 80 } };

/* ---------- Outils ---------- */
const borne = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const doux = (a, b, v) => { const x = borne((v - a) / (b - a)); return x * x * (3 - 2 * x); };
const mele = (a, b, k) => { const n = (c, i) => parseInt(c.slice(1 + i * 2, 3 + i * 2), 16); return `#${[0, 1, 2].map(i => Math.round(n(a, i) + (n(b, i) - n(a, i)) * k).toString(16).padStart(2, '0')).join('')}`; };
const hasard = g => () => (g = (g * 16807) % 2147483647) / 2147483647;
const CONSTELLATIONS = [
  [.30, .16, [[0, 0], [24, 6], [40, 19], [56, 31], [58, 52], [86, 58], [90, 36], [56, 31]]], [.52, .30, [[0, 0], [18, 22], [34, 7], [52, 29], [70, 11]]],
  [.72, .12, [[0, 0], [24, 14], [48, 28], [74, 44], [48, 28], [66, 6], [48, 28], [34, 52]]], [.10, .34, [[0, 0], [14, 30], [24, 36], [34, 42], [52, 68]]], [.90, .30, [[0, 0], [22, -16], [44, -10], [66, -34]]],
];
/* Étoile à huit branches, chaque branche moitié claire moitié sombre */
function etoile(R) {
  const e = document.createElement('canvas'), S = e.width = e.height = Math.ceil(R * 2 + 6), c = e.getContext('2d'); c.translate(S / 2, S / 2); c.lineJoin = 'round';
  for (const [long, large, dec] of [[R * .72, R * .2, Math.PI / 4], [R, R * .24, 0]]) for (let i = 0; i < 4; i++) {
    c.save(); c.rotate(dec + i * Math.PI / 2);
    for (const s of [-1, 1]) { c.beginPath(); c.moveTo(0, 0); c.lineTo(s * large, -large); c.lineTo(0, -long); c.closePath(); c.lineWidth = Math.max(1.4, R * .1); c.strokeStyle = ENCRE; c.stroke(); c.fillStyle = s < 0 ? '#ffdc84' : '#b57a26'; c.fill(); }
    c.restore();
  }
  return e;
}

export function monter(el, { calme = false } = {}) {
  const fin = new AbortController(), on = (cible, type, f) => cible.addEventListener(type, f, { signal: fin.signal });
  const calque = (cls, src) => `<div class="nx-calque ${cls}" style="--image:url('${image(src)}')"><img src="${image(src)}" alt=""><i class="nx-nuit"></i><i class="nx-feu"></i></div>`;
  el.classList.add('nx');
  el.innerHTML = `
  <canvas class="nx-ciel" aria-hidden="true"></canvas>
  <div class="nx-scene" aria-hidden="true">
    <div class="nx-soleil">${astre('soleil')}</div>
    ${calque('nx-pays', 'pays.webp')}
  </div>
  <svg class="nx-course" aria-hidden="true"><path/><g></g><g></g></svg>
  <div class="nx-lune" role="slider" tabindex="0" aria-label="Heure de la nuit" aria-valuemin="0" aria-valuemax="${DUREE}">${astre('lune')}<span><b></b><small>Faites glisser la&nbsp;lune</small></span></div>
  <div class="nx-scene nx-devant" aria-hidden="true">${calque('nx-lit', 'lit.webp')}<div class="nx-lueur"></div><div class="nx-vol"></div></div>
  <div class="nx-parchemin">
    <div class="nx-rinceau" aria-hidden="true"><i></i></div>
    <div class="nx-lettrine" aria-hidden="true"></div>
    <p class="nx-phrase" aria-live="polite"></p>
    <div class="nx-actions"></div>
    <div class="nx-frise"><i class="nx-fil"></i><div class="nx-heures" aria-hidden="true"></div>${SIGNES.map((s, i) => `<button type="button" class="nx-sceau" data-i="${i}" aria-label="${s.nom}, ${heure(s.t)}"><img src="${image(`sceau-${s.g}.webp`)}" alt="" draggable="false"></button>`).join('')}</div>
  </div>`;
  const q = s => el.querySelector(s), canvas = q('canvas'), c = canvas.getContext('2d');
  const lune = q('.nx-lune'), cadran = lune.lastElementChild, course = q('.nx-course'), soleil = q('.nx-soleil'), lit = q('.nx-lit'), pays = q('.nx-pays'), vol = q('.nx-vol'), lueur = q('.nx-lueur');
  const phrase = q('.nx-phrase'), actions = q('.nx-actions'), lettrine = q('.nx-lettrine'), frise = q('.nx-frise'), fil = q('.nx-fil'), rinceau = q('.nx-rinceau i'), sceaux = [...el.querySelectorAll('.nx-sceau')];

  const titre = el.parentElement?.querySelector('h2');
  let W = 0, H = 0, dpr = 1, ciel = null, m = calme || FIXE.matches ? DEPART : 0, cible = DEPART, vitesse = 0, raideur = 6.8, attendu = null;
  let raf = 0, avant = 0, visible = false, anime = !calme, touche = false, invite = !calme && !FIXE.matches, dernier = null, ressenti = null, debout = false, mort = false;

  /* ---------- Le ciel ---------- */
  function composer() {
    const r = hasard(41), pole = [W * .5, H * .06], R = Math.hypot(W * .6, H * .8), n = Math.round(Math.PI * R * R / (W * H) * (W < 600 ? 90 : 190)), astres = [], z = Math.max(1.1, Math.min(W, H) / 420);
    for (let i = 0; i < n; i++) { const a = r() * 6.2832, d = Math.sqrt(r()) * R, k = r(); astres.push([Math.cos(a) * d, Math.sin(a) * d, k > .86 ? 2 + (k > .955) : k > .5 ? 1 : 0, .35 + r() * .6]); }
    const tour = -(DEPART / 60) * Math.PI / 12, figures = CONSTELLATIONS.map(([fx, fy, p]) => p.map(([x, y]) => { const X = fx * W + (x - 40) * z - pole[0], Y = fy * H + y * z - pole[1]; return [X * Math.cos(tour) - Y * Math.sin(tour), X * Math.sin(tour) + Y * Math.cos(tour)]; }));
    ciel = { pole, astres, figures, grande: etoile(z * 11 * dpr), petite: etoile(z * 6 * dpr) };
  }
  function peindre(soir, aube) {
    const { pole, astres, figures, grande, petite } = ciel; c.setTransform(dpr, 0, 0, dpr, 0, 0);
    const g = c.createLinearGradient(0, 0, 0, H * .7);
    [[0, '#0e1540', '#7e2320', '#3d5096'], [.55, '#20307c', '#c25a35', '#e0a183'], [1, '#3c55a4', '#e9b04a', '#f6d28c']].forEach(([k, n, s, a]) => g.addColorStop(k, mele(mele(n, s, soir), a, aube)));
    c.fillStyle = g; c.fillRect(0, 0, W, H);
    /* tailles horizontales du graveur, plus serrées vers le zénith */
    c.strokeStyle = '#0a0f2e'; for (let y = 3, i = 0; y < H * .6; y += 5 + y / H * 12, i++) { c.globalAlpha = .30 * (1 - y / (H * .6)); c.lineWidth = 1.6; c.beginPath(); c.moveTo(0, y); for (let x = 0; x < W + 40; x += 40) c.lineTo(x, y + Math.sin(x * .011 + i * 1.7) * 1.8); c.stroke(); }
    const nuit = (1 - Math.max(soir * .75, aube)) ** 2; if (nuit < .01) { c.globalAlpha = 1; return; }
    c.save(); c.translate(...pole); c.rotate(m / 60 * Math.PI / 12); const angle = -m / 60 * Math.PI / 12;
    /* Pas d'étoile sous le nom du site, le titre et l'heure */
    const C = Math.cos(-angle), S = Math.sin(-angle), t = titre, L = lune.offsetWidth, hx = xLune(m) - L * .06, hy = yLune(m) - L * .2, cache = (x, y) => { const X = pole[0] + x * C - y * S, Y = pole[1] + x * S + y * C; return X < 270 && Y < 105 || X > hx && X < hx + cadran.offsetWidth + (touche ? 24 : L * .5) && Y > hy && Y < hy + cadran.offsetHeight + L * .28 || t && X > t.offsetLeft - 14 && X < t.offsetLeft + t.offsetWidth + 14 && Y > t.offsetTop - 4 && Y < t.offsetTop + t.offsetHeight + 10; };
    c.globalAlpha = nuit * .7; c.strokeStyle = VELIN; c.lineWidth = 1.6; c.setLineDash([2, 7]); c.lineCap = 'round';
    for (const f of figures) { c.beginPath(); f.forEach(([x, y], i) => i && !cache(x, y) && !cache(...f[i - 1]) ? c.lineTo(x, y) : c.moveTo(x, y)); c.stroke(); } c.setLineDash([]);
    const poser = (s, x, y) => { if (cache(x, y)) return; c.save(); c.translate(x, y); c.rotate(angle); c.drawImage(s, -s.width / 2 / dpr, -s.height / 2 / dpr, s.width / dpr, s.height / dpr); c.restore(); };
    c.fillStyle = VELIN; for (const [x, y, k, o] of astres) if (k < 2 && !cache(x, y)) { c.globalAlpha = nuit * o; c.beginPath(); c.arc(x, y, .8 + k * .7, 0, 7); c.fill(); }
    c.globalAlpha = nuit; for (const [x, y, k] of astres) if (k > 1) poser(k > 2 ? grande : petite, x, y);
    for (const f of figures) f.forEach(([x, y], i) => poser(i % 3 ? petite : grande, x, y));
    c.restore(); c.globalAlpha = 1;
  }

  /* ---------- Les places ---------- */
  const etroit = () => W < 720 || W / H <= .801;
  const xLune = k => W * (etroit() ? .14 : .08) + k / DUREE * W * (etroit() ? .72 : .84);
  /* Au téléphone, la course de la lune commence juste sous le titre */
  const yLune = k => { const s = Math.sin(Math.PI * k / DUREE); return etroit() && titre ? titre.offsetTop + titre.offsetHeight + lune.offsetWidth * .54 + (1 - s) * H * .05 : H * (.35 - s * .05); };
  /* La course en pointillé et ses deux flèches : le geste se lit autour de la lune */
  function tracer() {
    const L = lune.offsetWidth, x = xLune(DEPART), ga = x - L * .62, dr = x + L * .06 + cadran.offsetWidth + 26, P = [];
    for (let k = 0; k <= DUREE; k += 5) { const X = xLune(k); P.push(X < ga - 8 || X > dr + 8 ? `${P.at(-1) ? 'L' : 'M'}${X.toFixed(1)} ${yLune(k).toFixed(1)}` : ''); }
    course.firstElementChild.setAttribute('d', P.join(''));
    [[ga, -1], [dr, 1]].forEach(([X, s], i) => { const g = course.children[i + 1], z = Math.max(1, L / 170); g.setAttribute('transform', `translate(${X} ${yLune(minute(X))}) scale(${s * z} ${z})`); g.innerHTML = '<path fill="#ffdc84" d="M20 0L-6-15L1 0Z"/><path fill="#b57a26" d="M20 0L-6 15L1 0Z"/>'; });
  }
  const point = (e, fx, fy) => [e.offsetLeft + e.offsetWidth * fx, e.offsetTop + e.offsetHeight * fy];
  const minute = x => { const a = xLune(0), b = xLune(DUREE); return borne((x - a) / (b - a)) * DUREE; };
  const telephone = () => point(lit, .136, .52), bouche = () => point(lit, .425, .37);

  function voler(s) {
    if (calme) return; vol.replaceChildren();
    const [x1, y1] = telephone(), [x0, y0] = s.g === 'dehors' ? point(pays, .745, .22) : bouche(), T = Math.min(H * .24, W * .38), e = new Image(), mx = (x0 + x1) / 2;
    e.src = image(`signe-${s.g}.webp`); e.alt = ''; e.style.width = e.style.height = `${T}px`; vol.append(e);
    /* Le sommet de la courbe reste sous le titre */
    const haut = Math.max(Math.min(y0, y1) - H * .13, titre ? titre.offsetTop + titre.offsetHeight + T * .5 + 6 : 0), a = (x, y, k, r) => `translate(${x - T / 2}px, ${y - T / 2}px) scale(${k}) rotate(${r}deg)`;
    e.animate([{ transform: a(x0, y0, .12, 0), opacity: 0 }, { transform: a(x0 * .75 + mx * .25, haut + H * .04, .8, -7), opacity: 1, offset: .22 }, { transform: a(mx, haut, 1, 0), opacity: 1, offset: .52, easing: 'cubic-bezier(.6,0,.8,.5)' }, { transform: a(x1, y1, .16, 10), opacity: 1 }], { duration: 1150, easing: 'cubic-bezier(.2,.7,.3,1)', fill: 'forwards' }).finished.then(() => { e.remove(); lueur.animate([{ scale: 1 }, { scale: 1.8 }, { scale: 1 }], { duration: 500, easing: 'ease-out' }); }, () => {});
  }

  /* ---------- Le parchemin ---------- */
  /* Un signe demandé par un bouton répond un peu avant que la lune soit tout à fait arrivée */
  const atteint = s => m >= s.t - (s.t === attendu ? 8 : .5), rang = () => SIGNES.reduce((a, s, i) => atteint(s) ? i : a, -1);
  const bouton = (cls, texte, plus = '') => `<button type="button" class="${cls}" ${plus}>${texte}</button>`;
  function raconter(force) {
    const i = debout ? SIGNES.length : rang(); if (i === dernier && !force) return;
    const avance = dernier !== null && i > dernier, tenu = actions.contains(document.activeElement); dernier = i;
    if (debout) {
      const reveil = REVEILS[ressenti], total = reveil?.total ?? SANS, detail = [`Durée ${PARTS[0]} sur 35`, `régularité ${PARTS[1]} sur 20`, `calme ${PARTS[2]} sur 30`, ...reveil ? [`réveil ${ressenti} ${reveil.sur15} sur 15`] : []];
      phrase.innerHTML = `<b>${heure(DUREE)}</b><span class="nx-gros">Cette nuit d’exemple vaut <strong>${total}</strong> <em>sur 100</em></span><small>${detail.map((d, k) => `<i>${d}${k < detail.length - 1 ? ',' : '.'}</i>`).join(' ')}</small>`;
      actions.innerHTML = `<span>Au réveil&nbsp;:</span>${Object.keys(REVEILS).map(r => bouton('nx-ressenti', r, `aria-pressed="${r === ressenti}" data-r="${r}"`)).join('')}${bouton('nx-suite', 'Revoir la nuit')}`;
    } else {
      const s = SIGNES[i];
      phrase.innerHTML = s ? `<b>${heure(s.t)}</b><span class="nx-gros">${s.nom}</span><small>${s.dit[0].toUpperCase() + s.dit.slice(1)}.</small>` : `<b>${heure(0)}</b><span class="nx-gros">Il écoute</span><small>Le téléphone est posé sur la table de chevet.</small>`;
      if (!actions.querySelector('.nx-suite') || actions.querySelector('.nx-ressenti')) actions.innerHTML = `<small>Nuit d’exemple.</small>${bouton('nx-suite', 'Signe suivant')}`;
      actions.querySelector('.nx-suite').textContent = i === SIGNES.length - 1 ? 'Voir le matin' : 'Signe suivant';
      if (s && avance && touche) voler(s);
    }
    if (tenu && !actions.contains(document.activeElement)) actions.querySelector('.nx-suite').focus({ preventScroll: true });
    lettrine.innerHTML = debout || i < 0 ? astre(debout ? 'soleil' : 'lune', { etats: 1 }) : `<img src="${image(`sceau-${SIGNES[i].g}.webp`)}" alt="">`;
    if (!calme && !force) { const elan = { duration: 280, easing: 'cubic-bezier(.2,.8,.2,1)' }; phrase.animate([{ translate: '0 8px' }, { translate: '0 0' }], elan); lettrine.firstElementChild.animate([{ scale: 1.18, rotate: '-8deg' }, { scale: 1, rotate: '0deg' }], elan); }
  }

  function placer() {
    const u = m / DUREE, soir = 1 - doux(0, .07, u), aube = doux(.86, .99, u), nuit = 1 - Math.max(soir * .75, aube), D = lune.offsetWidth;
    peindre(soir, aube);
    lune.style.transform = `translate(${xLune(m) - D / 2}px, ${yLune(m) - D / 2 + aube * H * .10}px) rotate(${borne(vitesse / 60, -12, 12)}deg)`;
    lune.style.setProperty('--pale', 1 - aube * .82);
    cadran.firstElementChild.textContent = heure(m); lune.setAttribute('aria-valuenow', Math.round(m)); const i = rang(); lune.setAttribute('aria-valuetext', heure(m) + (i < 0 ? '' : `, dernier signe : ${SIGNES[i].nom.toLowerCase()}`));
    /* Le même soleil se couche au début et se lève à la fin */
    const leve = u < .5 ? 1 - doux(0, .085, u) * .8 - .62 : doux(.84, 1, u);
    soleil.style.transform = `translate(-50%, -50%) translateY(${(1 - leve) * H * .62}px)`; soleil.style.visibility = u > .1 && u < .82 ? 'hidden' : ''; soleil.style.setProperty('--as-o', (u < .5 ? 1 - doux(0, .05, u) : doux(.94, .985, u)).toFixed(3));
    el.style.setProperty('--nuit', nuit.toFixed(3)); el.style.setProperty('--feu', Math.max(soir * .8, aube * .45).toFixed(3)); el.style.setProperty('--fait', `${100 - u * 100}%`);
    el.classList.toggle('nx-matin', aube > .5); fil.style.scale = `${u} 1`;
    SIGNES.forEach((s, k) => sceaux[k].classList.toggle('nx-pose', atteint(s)));
    debout = m >= DUREE - 4; raconter();
  }

  /* ---------- Mouvement : un ressort amorti, qui s'arrête ---------- */
  function pas(t1) {
    raf = 0; const dt = borne((t1 - (avant || t1 - 16)) / 1000, .001, .034); avant = t1;
    if (anime) {
      for (let n = 0; n < 2; n++) { vitesse += (raideur * raideur * (cible - m) - 1.92 * raideur * vitesse) * dt / 2; m += vitesse * dt / 2; }
      if (Math.abs(cible - m) < .25 && Math.abs(vitesse) < 2) {
        m = cible; vitesse = 0; anime = false;
        /* À l'arrivée, un seul balancement montre que la lune se tire */
        if (invite) { invite = false; if (!touche) { vitesse = 300; anime = true; } }
      } m = borne(m, 0, DUREE);
    } else { vitesse *= .002 ** dt; if (Math.abs(vitesse) < 2) vitesse = 0; }
    placer(); if (anime || vitesse) demander(); else avant = 0;
  }
  const demander = () => { if (!raf && visible && ciel && !mort) raf = requestAnimationFrame(pas); };
  const toucher = () => { touche = true; el.classList.add('nx-touche'); };
  function aller(min, signe = false) {
    toucher(); cible = borne(min, 0, DUREE); attendu = signe ? cible : null; raideur = signe ? 11.5 : 6.8;
    if (calme) { m = cible; anime = false; vitesse = 0; } else anime = true; demander();
  }

  /* ---------- Gestes : la lune se prend partout dans le ciel ; au doigt, le défilement vertical reste libre ---------- */
  let id = null, x0 = 0, y0 = 0, tire = false, ecart = 0, traces = [];
  on(el, 'pointerdown', e => {
    if (e.button || id !== null || e.target.closest('.nx-parchemin')) return;
    id = e.pointerId; x0 = e.clientX; y0 = e.clientY; traces = []; tire = !!e.target.closest('.nx-lune') || e.pointerType === 'mouse';
    ecart = xLune(m) - (e.clientX - el.getBoundingClientRect().left); if (tire) { el.setPointerCapture(id); lune.focus({ preventScroll: true, focusVisible: false }); if (e.pointerType === 'mouse') e.preventDefault(); }
  });
  on(el, 'pointermove', e => {
    if (e.pointerId !== id) return; const dx = e.clientX - x0;
    if (Math.abs(dx) < 5 && !traces.length) return;
    if (!tire) { if (Math.abs(dx) < Math.abs(e.clientY - y0)) return; tire = true; el.setPointerCapture(id); }
    if (!traces.length) x0 = e.clientX; el.classList.add('nx-pris'); toucher(); attendu = null; anime = false;
    const n = minute(e.clientX - el.getBoundingClientRect().left + ecart); vitesse = borne((n - m) * 30, -900, 900); m = cible = n; traces.push([e.timeStamp, n]); if (traces.length > 5) traces.shift(); demander();
  });
  const lacher = e => {
    if (e.pointerId !== id) return; id = null; el.classList.remove('nx-pris'); if (e.type === 'pointercancel') return;
    if (!traces.length) { if (tire && !e.target.closest('.nx-lune') || Math.hypot(e.clientX - x0, e.clientY - y0) < 8 && !e.target.closest('.nx-lune')) aller(minute(e.clientX - el.getBoundingClientRect().left)); return; }
    const [ta, a] = traces[0], [tb, b] = traces.at(-1), v = e.timeStamp - tb < 60 ? (b - a) / Math.max(16, tb - ta) : 0;
    /* Lâchée tout près du matin, la lune finit sa course */
    if (m > DUREE * .93) aller(DUREE); else if (Math.abs(v) > .12) aller(m + borne(v * 110, -70, 70));
  };
  on(el, 'pointerup', lacher); on(el, 'pointercancel', lacher);
  const ici = () => anime ? cible : m, apres = () => SIGNES.find(s => s.t > ici() + .6)?.t ?? DUREE, avantLui = () => SIGNES.findLast(s => s.t < ici() - .6)?.t ?? 0;
  on(lune, 'keydown', e => {
    const f = { ArrowRight: () => ici() + 10, ArrowUp: () => ici() + 10, ArrowLeft: () => ici() - 10, ArrowDown: () => ici() - 10, PageUp: apres, PageDown: avantLui, Home: () => 0, End: () => DUREE }[e.key];
    if (f) { e.preventDefault(); aller(f(), e.key.startsWith('Page')); }
  });
  on(q('.nx-parchemin'), 'click', e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.i) aller(SIGNES[b.dataset.i].t, true);
    else if (b.dataset.r) { ressenti = ressenti === b.dataset.r ? null : b.dataset.r; const r = b.dataset.r; raconter(true); actions.querySelector(`[data-r="${r}"]`).focus({ preventScroll: true }); if (!calme) phrase.querySelector('strong').animate([{ scale: 1.5 }, { scale: 1 }], { duration: 380, easing: 'cubic-bezier(.2,.8,.2,1)' }); }
    else { if (debout) ressenti = null; aller(debout ? 0 : apres(), !debout); }
  });

  /* ---------- Taille et présence ---------- */
  const mesurer = () => {
    const w = el.clientWidth, h = el.clientHeight, d = Math.min(2, devicePixelRatio || 1); if (!w || !h || w === W && h === H && d === dpr && ciel) return;
    W = w; H = h; dpr = d; canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr); el.classList.toggle('nx-etroit', etroit()); composer();
    const heures = []; for (let k = 50; k <= DUREE; k += etroit() ? 120 : 60) heures.push(`<span style="left:${k / DUREE * 100}%">${Math.floor((COUCHER + k) % 1440 / 60)}\u00a0h</span>`); q('.nx-heures').innerHTML = heures.join('');
    SIGNES.forEach((s, i) => sceaux[i].style.left = `${s.t / DUREE * 100}%`); placer(); tracer(); demander();
  };
  const taille = new ResizeObserver(mesurer); taille.observe(el);
  let vu = false;
  const presence = new IntersectionObserver(([e]) => {
    visible = e.isIntersecting; if (!visible) { cancelAnimationFrame(raf); raf = 0; avant = 0; return; }
    if (!vu) { vu = true; if (!calme && !touche) anime = true; } demander();
  }, { threshold: .25 });
  presence.observe(el); mesurer();

  return { detruire() { mort = true; cancelAnimationFrame(raf); fin.abort(); taille.disconnect(); presence.disconnect(); el.getAnimations({ subtree: true }).forEach(a => a.cancel()); el.innerHTML = ''; el.classList.remove('nx', 'nx-matin', 'nx-etroit', 'nx-pris', 'nx-touche'); } };
}
