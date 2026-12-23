/* Démonstration Last Track : on baisse l'écran d'un portable, trois agents travaillent encore, on les éteint un à un.
   Le menu et l'alerte reprennent ceux de l'app. Les images et la place de la dalle viennent de affiches/last-track/. */
import { CAPOT } from '../affiches/last-track/dalles.js';

const IMG = new URL('../affiches/last-track/', import.meta.url).href;
const AGENTS = [
  { nom: 'Refonte de l’accueil', passe: 38, reste: 48 },
  { nom: 'Tests de l’import', passe: 724, reste: 84 },
  { nom: 'Traduction de la doc', passe: 3846, reste: 125 },
];
const DECOMPTE = 8, NOMBRES = ['Aucun', 'Un', 'Deux', 'Trois'];
const RATIO = 955 / 674, DALLE = 1.547;

const svg = (d, v = '0 0 16 16') => `<svg viewBox="${v}" aria-hidden="true">${d}</svg>`;
const trait = 'fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"';
const PORTABLE = svg(`<path ${trait} d="M3.5 4.2c0-.7.5-1.2 1.2-1.2h6.6c.7 0 1.2.5 1.2 1.2V10h-9zM1.5 12.6h13"/>`);
const MARCHE = svg(`<path ${trait} d="M5 3.6a5.4 5.4 0 1 0 6 0M8 1.8v5.4"/>`);
const TERMINAL = svg(`<rect ${trait} x="1.5" y="2.5" width="13" height="11" rx="2.2"/><path ${trait} d="M4.3 5.6 6.4 7.3 4.3 9M8 10h3"/>`);
const GLYPHE = svg(`<rect ${trait} x="1.75" y="3.75" width="14.5" height="10" rx="2.2"/><path fill="currentColor" d="M4.6 9.5h2v2h-2zM8 8h2v3.5H8zM11.4 6.2h2v5.3h-2z"/>`, '0 0 18 18');

/* « 45 s », « 12 min », « 1 h 04 » : le format des durées de l'app */
const duree = t => {
  const s = Math.floor(t);
  return s < 60 ? `${s} s` : s < 3600 ? `${Math.floor(s / 60)} min` : `${Math.floor(s / 3600)} h ${String(Math.floor(s % 3600 / 60)).padStart(2, '0')}`;
};

/* Matrice qui pose un rectangle l × h sur quatre points (haut gauche, haut droit, bas droit, bas gauche) */
function poser(l, h, [[x0, y0], [x1, y1], [x2, y2], [x3, y3]]) {
  const dx1 = x1 - x2, dx2 = x3 - x2, dy1 = y1 - y2, dy2 = y3 - y2, sx = x0 - x1 + x2 - x3, sy = y0 - y1 + y2 - y3, d = dx1 * dy2 - dx2 * dy1;
  const g = (sx * dy2 - dx2 * sy) / d, k = (dx1 * sy - sx * dy1) / d;
  return `matrix3d(${[(x1 - x0 + g * x1) / l, (y1 - y0 + g * y1) / l, 0, g / l, (x3 - x0 + k * x3) / h, (y3 - y0 + k * y3) / h, 0, k / h, 0, 0, 1, 0, x0, y0, 0, 1].map(v => +v.toFixed(7)).join()})`;
}

export function monter(el, { calme = false } = {}) {
  el.innerHTML = `
<div class="lt${calme ? ' calme' : ''}">
 <div class="lt-mur" aria-hidden="true">${[2, 1, 0].map(i => `<i class="lt-feu lt-feu${i}"></i>`).join('')}</div>
 <div class="lt-dit"><h2></h2><p></p></div>
 <div class="lt-agents" role="group" aria-label="Agents au travail">${AGENTS.map((a, i) => `<button type="button" class="lt-agent lt-agent${i}"><span class="lt-nom">${a.nom}</span><span class="lt-temps"></span></button>`).join('')}</div>
 <div class="lt-projection" aria-hidden="true">${AGENTS.map((_, i) => `<i class="lt-faisceau lt-faisceau${i}"></i>`).join('')}<b></b></div>
 <div class="lt-mac"><canvas aria-hidden="true"></canvas>
  <div class="lt-dalle"><div class="lt-ecran">
   <div class="lt-barre" aria-hidden="true"><b>Terminal</b><span class="lt-pastille">${GLYPHE}<span class="lt-n"></span></span><span>23:41</span></div>
   <div class="lt-menu">
    <div class="lt-tete"><b></b><span class="lt-niveaux" aria-hidden="true">${'<i></i>'.repeat(5)}</span></div>
    <div class="lt-badges" aria-hidden="true"><span class="lt-b-capot">${PORTABLE}Capot fermé</span><span class="lt-b-fin">${MARCHE}Extinction</span></div>
    <ul>${AGENTS.map(a => `<li><i></i><span>${a.nom}</span><time></time></li>`).join('')}</ul>
    <p class="lt-vide">${TERMINAL}Lancez un agent de code et il apparaîtra ici.</p>
    <div class="lt-reglage"><label id="lt-l1">Éteindre le Mac quand tout est fini</label><button type="button" role="switch" class="lt-i-fin" aria-labelledby="lt-l1"><span></span></button><p></p></div>
    <div class="lt-reglage"><label id="lt-l2">Rester éveillé capot fermé</label><button type="button" role="switch" class="lt-i-capot" aria-labelledby="lt-l2"><span></span></button><p></p></div>
   </div>
   <div class="lt-alerte" role="group" aria-label="Extinction du Mac" hidden>
    <p class="lt-objet">${MARCHE}Extinction du Mac</p><p class="lt-chiffre" aria-hidden="true"></p><div class="lt-fuite" aria-hidden="true"><i></i></div>
    <p class="lt-motif">Tous les agents ont fini.</p><button type="button" class="lt-annuler">Annuler</button>
   </div>
  </div></div>
 </div>
 <div class="lt-gestes"><button type="button" class="lt-stop" hidden>Annuler</button><button type="button" class="lt-baisser"></button><button type="button" class="lt-relancer" hidden>Tout rallumer</button></div>
 <p class="lt-annonce" role="status"></p>
</div>`;

  const $ = s => el.querySelector(s), $$ = s => [...el.querySelectorAll(s)];
  const racine = $('.lt'), mac = $('.lt-mac'), toile = $('canvas'), ctx = toile.getContext('2d'), dalle = $('.lt-dalle'), ecran = $('.lt-ecran');
  const feux = $$('.lt-feu').reverse(), faisceaux = $$('.lt-faisceau'), boutons = $$('.lt-agent'), lignes = $$('.lt-menu li'), niveaux = $$('.lt-niveaux i');
  const baisser = $('.lt-baisser'), relancer = $('.lt-relancer'), stop = $('.lt-stop'), alerte = $('.lt-alerte'), menu = $('.lt-menu');
  const fin = new AbortController(), sur = (e, t, f, o) => e.addEventListener(t, f, { signal: fin.signal, ...o });

  let agents, phase, arme = true, garde = true, attente = 0, reste = 0, visible = false, horloge = 0, avant = 0, niv = [3, 5, 4, 7, 3];
  let pos = 0, but = 0, elan = 0, image = 0, tire = null, repere = '', invite = false, mort = false;

  const LUEUR = [1, 1];     // ce qui passe par la fente du capot fermé : part blanche, part orange
  const actifs = () => agents.filter(a => !a.fini).length;
  const ferme = () => but === 1 && pos > .9;
  const dort = () => ferme() && !garde && phase !== 'eteint';
  const debut = () => { agents = AGENTS.map(a => ({ ...a, fini: false })); phase = 'travail'; };

  /* ---------- L'ordinateur : seize vues du capot, puis la vue fermée sans lumière et ce que chaque lumière y ajoute ---------- */
  const vues = [...CAPOT.map((_, i) => String(i).padStart(2, '0')), 'dort', 'blanc', 'orange'].map(n => { const i = new Image(); i.src = `${IMG}capot-${n}.webp`; i.decode().then(() => { repere = ''; dessiner(); }, () => {}); return i; });
  const FERME = CAPOT.length - 1, [ETEINT, ...PARTS] = vues.slice(-3);
  const angle = p => 102 * (1 - p) + 1.6 * p;
  let L = 0;
  function dessiner() {
    racine.style.setProperty('--p', Math.max(0, pos).toFixed(4));
    if (mort || !L) return;
    const a = angle(pos), [blanc, orange] = LUEUR; let v = 0;
    CAPOT.forEach((c, i) => { if (Math.abs(c.angle - a) < Math.abs(CAPOT[v].angle - a)) v = i; });
    const cle = v < 10 ? `${v}` : `${v} ${blanc.toFixed(2)} ${orange.toFixed(2)}`; if (cle === repere) return;
    const reduit = v === FERME && (blanc < 1 || orange < 1); if (![vues[v], ...reduit ? [ETEINT, ...PARTS] : []].every(i => i.naturalWidth)) return;
    repere = cle; const { width: w, height: h } = toile;
    ctx.clearRect(0, 0, w, h); ctx.drawImage(reduit ? ETEINT : vues[v], 0, 0, w, h);
    if (reduit) {
      ctx.globalCompositeOperation = 'lighter'; PARTS.forEach((p, i) => { ctx.globalAlpha = LUEUR[i]; ctx.drawImage(p, 0, 0, w, h); }); ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
    } else if (v >= 10 && v < FERME) {
      ctx.globalCompositeOperation = 'source-atop'; ctx.fillStyle = `rgb(9 13 36 / ${.85 * (1 - Math.max(blanc, orange))})`; ctx.fillRect(0, 0, w, h); ctx.globalCompositeOperation = 'source-over';
    }
    const H = L / RATIO; dalle.style.transform = poser(ecran.offsetWidth, ecran.offsetHeight, CAPOT[v].dalle.map(([x, y]) => [x * L, y * H]));
    const o = Math.max(0, Math.min(1, (CAPOT[v].angle - 46) / 16)); dalle.style.opacity = o; dalle.style.visibility = o ? '' : 'hidden';
  }
  /* La fente suit le travail : blanche pour les deux premiers agents, orange pour le dernier, puis le compte à rebours la vide */
  function lueurs() {
    if (dort() || phase === 'eteint' || phase === 'delai') return [0, 0];
    if (phase === 'travail') return [(!agents[0].fini + !agents[1].fini) / 2, +!agents[2].fini];
    return phase === 'decompte' ? [0, Math.max(0, reste) / DECOMPTE] : [.5, 0];
  }
  const tailles = new ResizeObserver(() => {
    L = mac.clientWidth; if (!L) return;
    const d = Math.min(devicePixelRatio || 1, 2); toile.width = Math.min(1250, Math.round(L * d)); toile.height = Math.round(toile.width / RATIO);
    const [a, b] = CAPOT[1].dalle, l = Math.hypot((b[0] - a[0]) * L, (b[1] - a[1]) * L / RATIO), petit = l < 430, z = petit ? 1 : 1.2;
    racine.classList.toggle('lt-petit', petit); ecran.style.width = `${l / z}px`; ecran.style.height = `${l / z / DALLE}px`;
    repere = ''; dessiner();
  });
  tailles.observe(mac);

  /* Ressort amorti : le capot suit la main, puis tombe ouvert ou fermé */
  function bouger(t) {
    image = 0; const dt = Math.min(.032, (t - (avant || t - 16)) / 1000); avant = t;
    if (!tire) {
      elan += ((but - pos) * 90 - elan * 17) * dt; pos += elan * dt;
      if (pos > 1) { pos = 1; elan *= -.18; } else if (pos < -.06) pos = -.06;
      if (Math.abs(but - pos) < .002 && Math.abs(elan) < .02) { pos = but; elan = 0; }
    }
    const cible = lueurs(); cible.forEach((c, i) => { const e = c - LUEUR[i], pas = calme ? 1 : dt * 2.4; LUEUR[i] = Math.abs(e) <= pas ? c : LUEUR[i] + Math.sign(e) * pas; });
    dessiner(); if (pos !== but || tire || cible.some((c, i) => c !== LUEUR[i])) animer(); else { avant = 0; peindre(); }
  }
  const animer = () => { if (!image && !mort) image = requestAnimationFrame(bouger); };
  function aller(p) { but = p; if (calme) { pos = p; elan = 0; } peindre(); animer(); regler(); }

  /* ---------- Textes et états ---------- */
  function mots() {
    const n = actifs(), agts = `${NOMBRES[n]} agent${n > 1 ? 's' : ''}`;
    if (dort()) return ['Il s’est endormi', n ? `L’interrupteur était coupé : ${n > 1 ? `${NOMBRES[n].toLowerCase()} agents arrêtés` : 'un agent arrêté'} en plein travail.` : 'Interrupteur coupé, capot baissé : la veille ordinaire du Mac.'];
    if (phase === 'travail' && but === 1) return ['Il reste éveillé', `Capot fermé, ${agts.toLowerCase()} travaille${n > 1 ? 'nt' : ''} encore. Éteignez ${n > 1 ? 'les tubes un à un' : 'le dernier tube'}, ou laissez finir.`];
    if (phase === 'travail') return [`${agts} travaille${n > 1 ? 'nt' : ''}`, n === 3 ? 'Baissez l’écran pour voir si le Mac s’endort.' : arme ? 'Après le dernier, le Mac s’éteint.' : 'L’extinction est désarmée, le Mac restera allumé.'];
    if (phase === 'delai') return ['Tout est fini', 'Le compte à rebours arrive.'];
    if (phase === 'decompte') return ['Tout est fini', `Extinction dans ${Math.max(1, Math.ceil(reste))} s. Dans l’app, il part après deux minutes de calme et dure une minute.`];
    if (phase === 'eteint') return ['Extinction des feux', 'Le dernier agent a fini, le Mac s’est éteint.'];
    return phase === 'annule' ? ['Annulé, il reste allumé', 'L’interrupteur d’extinction est coupé.'] : ['Tout est fini', 'L’extinction n’était pas armée, le Mac reste allumé.'];
  }
  let dit = '';
  function peindre() {
    const n = actifs(), [h, p] = mots(), sommeil = dort();
    if (lueurs().some((c, i) => c !== LUEUR[i])) animer();
    racine.dataset.phase = sommeil ? 'dort' : phase; racine.classList.toggle('lt-ferme', but === 1);
    if ($('h2').textContent !== h) $('h2').textContent = h;
    $('.lt-dit p').textContent = p;
    const annonce = phase === 'decompte' ? 'Tous les agents ont fini. Extinction dans quelques secondes, touche Échap ou bouton Annuler.' : `${h}. ${p}`; if (annonce !== dit) { if (dit) $('.lt-annonce').textContent = annonce; dit = annonce; }
    agents.forEach((a, i) => {
      feux[i].style.opacity = faisceaux[i].style.opacity = a.fini || sommeil ? 0 : ''; boutons[i].classList.toggle('fini', a.fini); boutons[i].setAttribute('aria-disabled', a.fini || phase !== 'travail');
      const t = a.fini ? 'terminé' : sommeil ? 'arrêté' : duree(a.passe); boutons[i].lastElementChild.textContent = t; boutons[i].setAttribute('aria-label', a.fini ? `${a.nom}, terminé` : `Terminer ${a.nom}, au travail depuis ${t}`);
      lignes[i].hidden = a.fini; lignes[i].lastElementChild.textContent = duree(a.passe);
    });
    $('.lt-tete b').textContent = n ? `${n} agent${n > 1 ? 's' : ''} au travail` : 'Personne au travail'; $('.lt-n').textContent = n || '';
    $('.lt-vide').hidden = n > 0; $('.lt-b-capot').hidden = !garde || !n; $('.lt-b-fin').hidden = !arme;
    const [r1, r2] = $$('.lt-reglage'); r1.children[1].setAttribute('aria-checked', arme); r2.children[1].setAttribute('aria-checked', garde);
    r1.lastElementChild.textContent = arme ? n ? 'armé, extinction après le dernier agent' : 'armé, attend un agent' : 'désarmé'; r1.lastElementChild.className = arme ? 'orange' : '';
    r2.lastElementChild.textContent = !garde ? 'inactif' : n ? 'actif' : 'prêt, aucun agent'; r2.lastElementChild.className = garde && n ? 'vert' : '';
    const compte = phase === 'decompte'; alerte.hidden = !compte; menu.inert = compte;
    if (compte) { const s = Math.max(1, Math.ceil(reste)); $('.lt-chiffre').textContent = $('.lt-projection b').textContent = s; $('.lt-fuite i').style.transform = `scaleX(${(calme ? s : s - 1) / DECOMPTE})`; }
    stop.hidden = !compte || !but; racine.classList.toggle('lt-seul', compte && but === 1);
    ecran.inert = but === 1 || phase === 'eteint';
    baisser.textContent = but === 1 ? 'Relever l’écran' : 'Baisser l’écran'; relancer.hidden = phase === 'travail' || compte || phase === 'delai';
    niveaux.forEach((b, i) => { b.style.transform = `scaleY(${n ? niv[i] / 8 : .2})`; });
  }

  /* ---------- Le temps ne passe que lorsque l'affiche est à l'écran ---------- */
  let hier = 0;
  const scene = el.closest('.affiche'), couvert = new MutationObserver(() => regler()); couvert.observe(scene, { attributes: true, attributeFilter: ['class'] });
  function regler() {
    const court = visible && scene.classList.contains('en-scene') && !document.hidden && !mort && !dort() && (phase === 'travail' || phase === 'delai' || phase === 'decompte');
    if (court && !horloge) { hier = performance.now(); horloge = setInterval(battre, 170); } else if (!court && horloge) { clearInterval(horloge); horloge = 0; }
  }
  function battre() {
    const t = performance.now(), dt = Math.min(.5, (t - hier) / 1000); hier = t;
    if (phase === 'travail') {
      agents.forEach((a, i) => { if (a.fini) return; a.passe += dt; if (!calme && !tire && (a.reste -= dt) <= 0) finir(i); });
      if (!calme) niv = niv.map(v => Math.max(1, Math.min(8, v + Math.round(Math.random() * 6 - 3))));
    } else if (phase === 'delai') { if ((attente -= dt) <= 0) { phase = 'decompte'; reste = DECOMPTE; $('.lt-fuite i').style.transition = 'none'; $('.lt-fuite i').style.transform = ''; alerte.hidden = false; void alerte.offsetWidth; $('.lt-fuite i').style.transition = ''; } }
    else if ((reste -= dt) <= 0) { phase = 'eteint'; if (el.contains(document.activeElement)) setTimeout(() => relancer.focus({ preventScroll: true }), 0); }
    peindre(); regler();
  }
  function finir(i) {
    if (phase !== 'travail' || agents[i].fini || dort()) return;
    agents[i].fini = true;
    if (!actifs()) { if (arme) { phase = 'delai'; attente = 1.4; } else phase = 'libre'; }
    peindre(); regler();
  }
  function annuler() { if (phase !== 'decompte') return; const dedans = alerte.contains(document.activeElement) || stop === document.activeElement; phase = 'annule'; arme = false; peindre(); regler(); if (dedans) relancer.focus({ preventScroll: true }); }

  /* ---------- Gestes ---------- */
  boutons.forEach((b, i) => sur(b, 'click', () => finir(i)));
  sur($('.lt-i-fin'), 'click', () => { arme = !arme; if (!arme && phase === 'delai') phase = 'libre'; peindre(); regler(); });
  sur($('.lt-i-capot'), 'click', () => { garde = !garde; peindre(); });
  sur($('.lt-annuler'), 'click', annuler); sur(stop, 'click', annuler);
  sur(baisser, 'click', () => aller(but ? 0 : 1));
  sur(relancer, 'click', () => { debut(); arme = garde = true; aller(0); baisser.focus({ preventScroll: true }); });
  sur(el, 'keydown', e => { if (e.key === 'Escape' && phase === 'decompte') { e.stopPropagation(); annuler(); } });
  sur(document, 'visibilitychange', regler);

  /* On attrape le capot : vers le bas ou vers la gauche il se ferme. Au doigt, le glissement vertical reste au défilement. */
  sur(mac, 'pointerdown', e => {
    if (e.button || e.target.closest('button')) return;
    tire = { id: e.pointerId, x: e.clientX, y: e.clientY, p: pos, v: 0, t: e.timeStamp, d: 0 }; mac.setPointerCapture(e.pointerId); racine.classList.add('lt-tire');
  });
  sur(mac, 'pointermove', e => {
    if (tire?.id !== e.pointerId) return;
    const d = (e.clientY - tire.y) / (L * .42) + (tire.x - e.clientX) / (L * .5), p = Math.max(-.06, Math.min(1, tire.p + d));
    tire.v = (p - pos) / Math.max(1, e.timeStamp - tire.t) * 1000; tire.t = e.timeStamp; tire.d = Math.max(tire.d, Math.hypot(e.clientX - tire.x, e.clientY - tire.y)); pos = p; animer();
  });
  const lacher = e => {
    if (tire?.id !== e.pointerId) return;
    const { v, d, p } = tire, clic = d < 6 && e.type === 'pointerup'; tire = null; racine.classList.remove('lt-tire'); elan = clic ? 0 : Math.max(-6, Math.min(6, v));
    aller(e.type === 'pointercancel' ? Math.round(p) : clic ? 1 - but : pos + v * .18 > .5 ? 1 : 0);
  };
  sur(mac, 'pointerup', lacher); sur(mac, 'pointercancel', lacher);

  const guet = new IntersectionObserver(v => {
    visible = v.at(-1).intersectionRatio > .45; regler();
    /* Le capot s'incline une fois, pour dire qu'il bouge */
    if (visible && !invite && !calme) { invite = true; setTimeout(() => { if (!tire && !but && !mort) { elan = 2.6; animer(); } }, 900); }
  }, { threshold: [0, .3, .46, .6, .8, 1] });
  guet.observe(el);

  debut(); peindre();
  return { detruire() { mort = true; fin.abort(); clearInterval(horloge); cancelAnimationFrame(image); guet.disconnect(); couvert.disconnect(); tailles.disconnect(); el.innerHTML = ''; } };
}
