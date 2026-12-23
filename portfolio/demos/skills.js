/* La console, le téléviseur et six objets à brancher. On les attrape, ils pendent, on les enfonce.
   Tout suit des ressorts ; la boucle s'arrête dès que plus rien ne bouge. */
import * as T from '../lib/three.module.min.js';
import { charger, eclairer, BRANCHEE, TRAPPE } from './skills-objets.js';
import { SKILLS, NOTE, score, nombre } from './skills-faits.js';
import { ecran } from './skills-tele.js';
import { panne } from '../affiches/serie.js';

const ici = u => new URL(u, import.meta.url).href;
const borne = (x, a, b) => Math.min(b, Math.max(a, x)), doux = (a, b, x) => { x = borne((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
const V = (x = 0, y = 0, z = 0) => new T.Vector3(x, y, z);
const FICHES = Object.fromEntries(SKILLS.map(s => [s.id, { ...s, score: s.avecSans && [0, 1].map(i => score(s, i)) }]));
const BANDES = ['#ef3b1c', '#ff7a12', '#ffc21a', '#12a87c', '#2743e0', '#ff6fa8'];
const GROS = '"Bowlby One","Arial Black",sans-serif', TEXTE = '"Chakra Petch","Trebuchet MS",sans-serif';

/* Deux mises en scène. Le décor est une image rendue d'avance avec la même caméra (scenes/skills/affiches.py, « plateau ») :
   champ est la tangente du demi-angle vertical, taille celle de l'image, cadre ce qui doit rester visible (gauche, haut, droite, bas, en part de l'image).
   places : où chaque objet se range, x, y, z de sa base, puis son angle. */
const LARGE = { image: 'plateau-l', taille: [2600, 1130], champ: .25, pente: .235, recul: 15.5, vise: [.22, 1.5, 0], cadre: [.215, .07, .785, .885], tele: [0, 1.06, -2.05, 1.25],
  places: { 'tailscale-ops': [-3.05, 1.22, -1.2, .3], 'fandom-kb': [-3.95, .42, .85, .34], 'proxmox-ops': [-2.75, .02, 2.95, .26], lasttrack: [3.95, 1.22, -1.2, -.32], homelab: [4.3, .42, .85, -.3], 'garde-fou': [3.35, .02, 2.95, -.22] } };
const HAUT = { image: 'plateau-p', taille: [1240, 1800], champ: .285, pente: .17, recul: 22, vise: [0, .98, 0], cadre: [.19, .19, .81, .87], tele: [-.28, 1.02, -2.05, 1.3],
  places: { 'proxmox-ops': [-1.45, -1.56, 1.8, .08], 'tailscale-ops': [0, -1.56, 1.8, -.05], 'fandom-kb': [1.45, -1.56, 1.8, -.1], lasttrack: [-1.5, -3.06, 1.8, .1], homelab: [-.14, -3.06, 1.8, .04], 'garde-fou': [1.4, -3.06, 1.8, -.08] } };

/* L'étiquette arrière, 8:5 : ce que la fiche apprend, sa mesure, son point faible */
function dos(f) {
  const c = document.createElement('canvas'), x = c.getContext('2d'); c.width = 1280; c.height = 800;
  x.fillStyle = '#f6ead0'; x.fillRect(0, 0, 1280, 800); BANDES.forEach((b, i) => { x.fillStyle = b; x.fillRect(0, 118 + i * 8, 1280, 8); });
  const ecrire = (s, X, y, t, police, coul, max, inter = 1.16) => { x.font = `${police === GROS ? 400 : 600} ${t}px ${police}`; x.fillStyle = coul; let l = ''; for (const m of s.split(' ')) { const e = l ? l + ' ' + m : m; if (x.measureText(e).width > max && l) { x.fillText(l, X, y); y += t * inter; l = m; } else l = e; } x.fillText(l, X, y); return y + t * inter; };
  ecrire(f.id, 48, 88, 74, GROS, '#1b1430', 1200); x.textAlign = 'right'; ecrire(nombre(f.mots) + ' mots', 1232, 86, 56, GROS, '#c52a10', 700); x.textAlign = 'left';
  let y = 224;
  if (f.score) { x.fillStyle = '#1b1430'; x.fillRect(48, y - 34, 1184, 92); x.font = `400 52px ${GROS}`; x.fillStyle = '#4be3b5'; x.fillText('Avec : ' + f.score[0], 76, y + 30); x.textAlign = 'right'; x.fillStyle = '#ffc21a'; x.fillText('Sans : ' + f.score[1], 1204, y + 30); x.textAlign = 'left'; y += 122; }
  /* Le plus gros corps qui tient dans l'étiquette : elle se lit aussi sur un téléphone */
  const fond = x.getImageData(0, 0, 1280, 800);
  for (let t = 58; t > 34; t -= 2) { x.putImageData(fond, 0, 0); if (ecrire(f.reserve, 48, ecrire(f.portee, 48, y, t, TEXTE, '#4b3f68', 1190, 1.12) + 12, t, TEXTE, '#a3200b', 1190, 1.12) - t * 1.12 < 780) break; }
  const t = new T.CanvasTexture(c); t.flipY = false; t.colorSpace = T.SRGBColorSpace; t.anisotropy = 8; return t;
}

/* Trois bruits de plastique et de tube, fabriqués à la demande. Rien ne sonne sans un geste. */
function sons() {
  let c = null;
  const souffle = (d, f, v, q = 1, t = 0) => { const n = c.createBuffer(1, c.sampleRate * d, c.sampleRate), x = n.getChannelData(0); for (let i = 0; i < x.length; i++) x[i] = (Math.random() * 2 - 1) * (1 - i / x.length) ** 2.4; const s = c.createBufferSource(), k = c.createBiquadFilter(), g = c.createGain(); s.buffer = n; k.type = 'bandpass'; k.frequency.value = f; k.Q.value = q; g.gain.value = v; s.connect(k).connect(g).connect(c.destination); s.start(c.currentTime + t); };
  const note = (f, a, d, v, type = 'square') => { const o = c.createOscillator(), g = c.createGain(), t = c.currentTime + a; o.type = type; o.frequency.value = f; g.gain.setValueAtTime(v, t); g.gain.exponentialRampToValueAtTime(.0001, t + d); o.connect(g).connect(c.destination); o.start(t); o.stop(t + d); };
  const J = { clac: () => { souffle(.05, 2300, .5, 1.2); souffle(.12, 340, .9, 1.4, .012); note(660, .16, .09, .025); note(990, .25, .16, .025); }, ejecter: () => { souffle(.05, 1500, .4); souffle(.09, 480, .5, 1.2, .05); }, taper: () => { souffle(.14, 190, 1.1, 1.6); souffle(.3, 5200, .06, .6); }, souffler: () => souffle(.5, 900, .28, .5), touche: () => souffle(.04, 1900, .35) };
  return { reveiller() { try { c ??= new AudioContext(); c.resume(); } catch { /* sans son */ } }, jouer(n) { if (c?.state === 'running') J[n](); }, fermer() { c?.close(); } };
}

const texte = f => `<b>${f.id}</b> ${f.apprend}`;

export function monter(el, { calme = false } = {}) {
  const fin = new AbortController(), ecoute = (c, n, f, o) => c.addEventListener(n, f, { signal: fin.signal, ...o });
  el.innerHTML = `<div class="sk-jeu"><img class="sk-decor" alt=""><canvas class="sk-toile" aria-hidden="true"></canvas>
<div class="sk-prises" role="group" aria-label="Cartouches à brancher">${SKILLS.map(f => `<button type="button" data-id="${f.id}" aria-pressed="false" aria-label="${f.id}. ${f.pour}"></button>`).join('')}</div>
<div class="sk-notice"><p class="sk-dit"></p><p class="sk-gestes"><button type="button" class="sk-lire"></button><button type="button" class="sk-ejecter">Éjecter</button><span class="sk-accord" hidden><button type="button" data-v="oui">Oui</button><button type="button" data-v="non">Non</button></span><a class="sk-code" target="_blank" rel="noopener">Le code</a><a class="sk-essais" target="_blank" rel="noopener">Les essais</a></p></div>
<p class="sr" aria-live="polite"></p></div>`;
  const jeu = el.firstElementChild, $ = s => jeu.querySelector(s), toile = $('canvas'), fond = $('.sk-decor'), prises = [...jeu.querySelectorAll('.sk-prises button')];
  let mort = false, S3 = null;
  const police = Promise.all([document.fonts.load('400 40px "Bowlby One"', 'Aé'), document.fonts.load('600 40px "Chakra Petch"', 'Aé'), document.fonts.load('700 40px "Chakra Petch"', 'Aé')]).catch(() => {});
  scene().then(s => { if (mort) s.detruire(); else S3 = s; }, e => { console.error(e); panne(el); });

  async function scene() {
    const R = new T.WebGLRenderer({ canvas: toile, antialias: true, alpha: true, powerPreference: 'high-performance' }); R.setClearColor(0, 0);
    const S = new T.Scene(), cam = new T.PerspectiveCamera(24, 1, 1, 60), lum = eclairer(T, R, S, { ombres: 2048, portee: 6.4 }), jet = [];
    const garder = o => { jet.push(o); return o; }, bruit = sons();
    const [o] = await Promise.all([charger(T, R), police]);
    const jaquette = {}; for (const f of SKILLS) if (f.id !== 'garde-fou') { const i = jaquette[f.id] = new Image(); i.src = ici(`../affiches/skills/${f.id}.webp`); }
    const tele = ecran(T, FICHES, new Proxy(jaquette, { get: (j, k) => j[k]?.complete && j[k].naturalWidth ? j[k] : null }));

    /* ---------- Le plateau : des volumes invisibles reçoivent les ombres et cachent ce qui passe derrière ---------- */
    const plateau = new T.Group(), large = new T.Group(), haut = new T.Group(); S.add(plateau); plateau.add(large, haut);
    const ombre = garder(new T.ShadowMaterial({ opacity: .5, color: '#3a0d00' }));
    const volume = (ou, g, x, y, z, a = 0) => { const m = new T.Mesh(garder(g), ombre); m.position.set(x, y, z); m.rotation.y = a; m.receiveShadow = true; ou.add(m); };
    const pave = (ou, l, h, p, x, y, z, a) => volume(ou, new T.BoxGeometry(l, h, p).translate(0, h / 2, 0), x, y, z, a);
    pave(large, 24, .1, 9.4, 0, -.12, .4); pave(large, 24, 9, .1, 0, 0, -4.3);
    pave(large, 5.9, 1.06, 2.2, .5, 0, -2); pave(large, 1.75, .4, 1, -3.95, 0, .8, .3); pave(large, 1.75, .4, 1, 4.3, 0, .8, -.3);
    for (const x of [-3.05, 3.95]) volume(large, new T.CylinderGeometry(.92, .92, 1.2, 40).translate(0, .6, 0), x, 0, -1.3);
    pave(haut, 14, .1, 9, 0, -4.03, .3); pave(haut, 14, 13, .1, 0, -4, -4); pave(haut, 4.72, .16, 5.6, 0, -.16, -.55); pave(haut, 4.72, 1.02, 2.2, 0, 0, -2.2);
    pave(haut, 4.6, 3.7, .1, 0, -3.8, .72); for (const y of [-1.72, -3.22]) pave(haut, 4.72, .16, 2, 0, y, 1.25); for (const x of [-2.29, 2.29]) pave(haut, .14, 2.9, 2.1, x, -3.1, 1.2);
    o.console.position.set(0, 0, .9); plateau.add(o.console); plateau.add(o.tele, o.manette);
    o.dalle(tele.tex, 1.15); S.traverse(m => { if (m.isMesh && m.material === o.matieres.imprime) m.castShadow = false; });

    /* ---------- Les objets à brancher. Le pivot est en haut : tenus, ils pendent. ---------- */
    const SLOT = V(0, BRANCHEE[1], .9 + BRANCHEE[2]);
    const pieces = await Promise.all(Object.values(FICHES).map(async f => {
      const garde = f.id === 'garde-fou', corps = garde ? o.adaptateur : await o.cartouche(f.id, garder(dos(f))), g = new T.Group(), h = garde ? .74 : 1.16;
      corps.position.set(0, -h, 0); g.add(corps); plateau.add(g);
      const cible = new T.Mesh(garder(new T.BoxGeometry(garde ? 1.66 : 1.36, garde ? .84 : 1.3, .5)).translate(0, garde ? .4 : .64, 0), new T.MeshBasicMaterial({ visible: false })); corps.add(cible);
      return { id: f.id, f, g, h, cible, garde, etat: 'range', p: V(), v: V(), r: V(), w: V(), but: V(), butR: V(), prise: 0, pas: 0 };
    }));
    pieces.forEach(q => { q.cible.userData.q = q; });
    const temoins = []; o.noeuds['adaptateur-voyant'].traverse(m => { if (m.isMesh) temoins.push(m.material); });
    /* Zones à toucher sur la console et le téléviseur */
    const zones = pieces.map(q => q.cible), zone = (nom, l, h, z, p, ou) => { const m = new T.Mesh(garder(new T.BoxGeometry(l, h, z)), pieces[0].cible.material); m.position.set(...p); m.userData.zone = nom; ou.add(m); zones.push(m); };
    zone('ejecter', .62, .34, .6, [1.32, .98, -.3], o.console); zone('marche', .62, .34, .6, [-1.32, .98, -.3], o.console); zone('souffler', 1, .3, .5, [-.55, .7, .72], o.console);
    zone('tele', 4.2, 2.95, 1.1, [.4, 1.5, -.35], o.tele); zone('oui', .5, .3, .5, [0, 0, 0], o.noeuds['bouton-oui']); zone('non', .5, .3, .5, [0, 0, 0], o.noeuds['bouton-non']); zone('mur', 3.7, .6, 2.2, [0, .3, 0], o.console);
    const boutons = Object.fromEntries([['ejecter', 'bouton-ejecter'], ['marche', 'bouton-marche'], ['oui', 'bouton-oui'], ['non', 'bouton-non']].map(([k, n]) => [k, { o: o.noeuds[n], y: o.noeuds[n].position.y, e: 0 }]));

    /* ---------- Poussière ---------- */
    const NP = 70, pg = garder(new T.BufferGeometry()), pp = new Float32Array(NP * 3), pv = new Float32Array(NP * 3); let poudre = 0;
    pg.setAttribute('position', new T.BufferAttribute(pp, 3)); const rondC = document.createElement('canvas'); rondC.width = rondC.height = 32; { const x = rondC.getContext('2d'), d = x.createRadialGradient(16, 16, 0, 16, 16, 16); d.addColorStop(0, '#fff'); d.addColorStop(1, '#fff0'); x.fillStyle = d; x.fillRect(0, 0, 32, 32); }
    const pm = garder(new T.PointsMaterial({ map: garder(new T.CanvasTexture(rondC)), size: .13, color: '#fff3dc', transparent: true, depthWrite: false, opacity: 0 })), nuage = new T.Points(pg, pm); nuage.frustumCulled = false; nuage.visible = false; S.add(nuage);
    const epousseter = (p, sx = 0) => { for (let i = 0; i < NP; i++) { pp[i * 3] = p.x + (Math.random() - .5); pp[i * 3 + 1] = p.y + Math.random() * .12; pp[i * 3 + 2] = p.z + .1 + Math.random() * .2; pv[i * 3] = (Math.random() - .5) * 1.6 + sx; pv[i * 3 + 1] = Math.random() * .9 - .2; pv[i * 3 + 2] = Math.random() * 1.6; } poudre = 1; nuage.visible = true; bruit.jouer('souffler'); };

    /* ---------- Cadre ---------- */
    let W = 1, H = 1, portrait = null, vue = LARGE, visible = false, image = 0, avant = 0, survol = null, ech = 1, demi = 1;
    const rayon = new T.Raycaster(), souris = new T.Vector2(), face = V(), monte = V(), titre = el.parentElement.querySelector('.sk-invite');
    const parUnite = z => ech * vue.taille[1] / (2 * vue.champ * (vue.recul - z)); /* pixels par décimètre, à la profondeur z */
    function cadrer() {
      W = jeu.clientWidth || 1; H = jeu.clientHeight || 1; const p = W / H < .86, change = p !== portrait; portrait = p; vue = p ? HAUT : LARGE;
      const [L, l] = vue.taille, [g, h, d, b] = vue.cadre, tete = p ? titre.offsetTop + titre.offsetHeight + 24 : 16, pied = 66;
      ech = Math.max(Math.min(W / (d - g) / L, (H - tete - pied) / (b - h) / l), W / L, H / l);
      const x = borne((g + d) / 2 * L - W / ech / 2, 0, L - W / ech), y = borne(b * l - (H - pied) / ech, 0, l - H / ech);
      if (change) fond.src = ici(`../affiches/skills/${vue.image}.webp`); fond.style.cssText = `width:${L * ech}px;height:${l * ech}px;translate:${-x * ech}px ${-y * ech}px`;
      R.setPixelRatio(Math.min(devicePixelRatio, 2)); R.setSize(W, H, false);
      large.visible = !p; haut.visible = p; o.tele.position.fromArray(vue.tele); o.tele.scale.setScalar(vue.tele[3]);
      o.manette.position.set(.95, .16, 3.0); o.manette.rotation.set(.42, -.1, 0); o.manette.visible = o.noeuds.antenne.visible = !p;
      const cible = V(...vue.vise); cam.fov = 2 * Math.atan(vue.champ) * 180 / Math.PI; cam.aspect = L / l;
      cam.position.set(0, Math.sin(vue.pente), Math.cos(vue.pente)).multiplyScalar(vue.recul).add(cible); cam.lookAt(cible); cam.setViewOffset(L, l, x, y, W / ech, H / ech); cam.updateMatrixWorld();
      demi = vue.champ * H / ech / l; monte.setFromMatrixColumn(cam.matrixWorld, 1); face.set(0, .1, .5).unproject(cam).sub(cam.position); face.divideScalar(face.dot(cam.getWorldDirection(V())));
      if (change) for (const q of pieces) if (q.etat !== 'tenue') { viser(q); q.p.copy(q.but); q.r.copy(q.butR); q.v.set(0, 0, 0); q.w.set(0, 0, 0); }
      placerPrises(); reveiller();
    }
    const versEcran = v => { const s = v.clone().project(cam); return [(s.x + 1) / 2 * W, (1 - s.y) / 2 * H]; };
    /* Les prises entourent ce qui se voit : une cartouche branchée disparaît à demi dans la console */
    function placerPrises() {
      for (const b of prises) {
        const q = pieces.find(q => q.id === b.dataset.id); viser(q); const c = q.but.clone(), cache = q.etat === 'dedans' && !q.garde ? .34 : 0, e = parUnite(c.z), l = (q.garde ? 1.7 : 1.42) * e, h = ((q.garde ? .9 : 1.36) - cache) * e;
        c.y -= q.h * .5 - cache / 2; const [x, y] = versEcran(c); b.style.cssText = `left:${x - l / 2}px;top:${y - h / 2}px;width:${l}px;height:${h}px`;
      }
    }

    /* ---------- États ---------- */
    let dedans = null, lue = null, tenue = null, allume = false, trappe = 0, voyant = 0, choc = 0, chocV = 0, tape = 0, tapeV = 0, geste = false, invite = 0;
    const sec = () => performance.now() / 1000;
    const slot = q => V(SLOT.x, SLOT.y + q.h, SLOT.z);
    function viser(q) {
      if (q.etat === 'dedans' || q.etat === 'enfonce') { q.but.copy(slot(q)); q.butR.set(0, 0, 0); }
      else if (q.etat === 'approche') { q.but.copy(slot(q)); q.but.y += q.garde ? .75 : 1.0; q.butR.set(0, 0, 0); }
      else if (q.etat === 'lue') { /* de dos, face au visiteur, assez grande pour se lire */
        const k = demi * 2, d = Math.max(.96 / (k * W / H) / (portrait ? 1 : .46), .6 / k / .62); q.but.copy(cam.position).addScaledVector(face, d).addScaledVector(monte, q.h - .875); q.butR.set(cam.rotation.x, Math.PI, 0);
      } else if (q.etat === 'range') { const m = vue.places[q.id]; q.but.set(m[0], m[1] + q.h, m[2]); q.butR.set(0, m[3], 0); if (survol === q) { q.but.y += .1; q.butR.y *= .3; q.butR.x = -.06; } if (q.saut) q.but.y += q.saut; }
    }
    const K = { range: [70, 13], approche: [95, 16], enfonce: [520, 26], dedans: [420, 22], tenue: [300, 26], lue: [62, 13.5] };

    function brancher(q) {
      if (dedans && dedans !== q) sortir(dedans);
      if (lue && lue !== q) lue.etat = 'range'; lue = null; dedans = q; q.etat = 'approche'; allume = true; annoncer(); reveiller();
      if (calme) { q.etat = 'dedans'; viser(q); q.p.copy(q.but); q.r.set(0, 0, 0); clac(q); }
    }
    function clac(q) { q.etat = 'dedans'; chocV -= 1.5; tapeV += .25; voyant = 1; bruit.jouer('clac'); tele.allumer(true, sec()); tele.jouer(q.id, sec() + (calme ? 0 : .08), calme); annoncer(); }
    function sortir(q, vers = 'range') { if (dedans === q) { dedans = null; voyant = 0; tele.jouer(null, sec()); q.v.y += 5; bruit.jouer('ejecter'); } q.etat = vers; if (vers === 'lue') lue = q; else if (lue === q) lue = null; annoncer(); reveiller(); }
    function lire(q) { if (lue === q) { const b = q.vient; q.vient = false; if (b) brancher(q); else { q.etat = 'range'; lue = null; annoncer(); reveiller(); } } else { if (lue) lue.etat = 'range'; q.vient = dedans === q; sortir(q, 'lue'); } }
    function repondre(v) { if (!dedans?.garde) return; tele.repondre(v, sec()); boutons[v].e = 1; bruit.jouer('touche'); annoncer(v === 'non' ? 'Rien n’a bougé.' : 'La commande part, avec votre accord.'); $('.sk-dit').innerHTML = v === 'non' ? '<b>Rien n’a bougé.</b> Et si vous répondez oui ?' : '<b>Accord donné.</b> Et si vous répondez non ?'; reveiller(); }
    function souffler() { const q = dedans; if (!q) return epousseter(V(0, SLOT.y + .1, SLOT.z)); q.v.y += 7; q.r.z += .05; q.w.z += 5; epousseter(V(0, SLOT.y + .25, SLOT.z), 1); tapeV += .2; tele.secouer(sec()); reveiller(); }
    function toucher(nom) {
      if (boutons[nom]) { boutons[nom].e = 1; bruit.jouer('touche'); }
      if (nom === 'ejecter') { if (dedans) sortir(dedans); } else if (nom === 'marche') tele.allumer(tele.eteint, sec());
      else if (nom === 'tele') { tapeV += 2.4; tele.secouer(sec()); bruit.jouer('taper'); } else if (nom === 'souffler') souffler(); else if (nom === 'oui' || nom === 'non') repondre(nom);
      reveiller();
    }
    function annoncer(dit) {
      const q = lue || dedans, f = q?.f, debut = !geste && f; jeu.classList.toggle('lecture', !!lue); jeu.classList.toggle('intact', !!debut); jeu.classList.toggle('vide', !f); placerPrises();
      prises.forEach(b => b.setAttribute('aria-pressed', dedans?.id === b.dataset.id));
      $('.sk-dit').innerHTML = debut ? '<b>Enfoncez-la dans la console.</b> Le téléviseur compare Claude sans la fiche, puis avec.' : f ? texte(f) + (f.score ? '' : ' ' + f.portee) : '<b>Fente vide.</b> Touchez une cartouche pour la brancher.';
      $('.sk-gestes').hidden = !f; if (!f) return;
      $('.sk-lire').hidden = q.garde; $('.sk-lire').textContent = lue ? 'Reposer' : 'Lire le dos'; $('.sk-ejecter').hidden = !!lue; $('.sk-accord').hidden = !q.garde;
      $('.sk-code').href = f.code; $('.sk-essais').hidden = !f.preuves; if (f.preuves) $('.sk-essais').href = f.preuves;
      jeu.querySelector('[aria-live]').textContent = dit || (lue ? `${f.id}, ${nombre(f.mots)} mots. ${f.portee} ${f.reserve}` : f.score ? `${f.id}. Demande : ${f.demande} Sans la fiche : ${f.sans.mot} ${f.sans.dit} Avec : ${f.avec.mot} ${f.avec.dit} ${NOTE}` : `${f.id}. ${f.apprend} ${f.portee}`);
    }

    /* ---------- Gestes ---------- */
    const viserSouris = e => { const b = jeu.getBoundingClientRect(); souris.set((e.clientX - b.left) / b.width * 2 - 1, 1 - (e.clientY - b.top) / b.height * 2); rayon.setFromCamera(souris, cam); };
    const sous = e => { viserSouris(e); const i = rayon.intersectObjects(zones.filter(z => z.parent.visible !== false), false).find(i => i.object.parent !== o.manette || o.manette.visible); return i ? { q: i.object.userData.q, zone: i.object.userData.zone } : {}; };
    const plan = new T.Plane(), point = V(), doigt = V();
    let d = null;
    const suivre = e => { viserSouris(e); const proche = q => { plan.setFromNormalAndCoplanarPoint(V(0, 0, 1), V(0, 0, q)); return rayon.ray.intersectPlane(plan, point); };
      const q = tenue, devant = portrait ? 3.1 : 2.5; proche(SLOT.z); const s = (1 - doux(1.5, 2.5, Math.abs(point.x))) * doux(-.2, .7, point.y - SLOT.y); proche(devant + (SLOT.z - devant) * s); doigt.copy(point); doigt.y += d.dy; doigt.x += d.dx; q.rail = s > .9 && Math.abs(doigt.x) < 1.35; q.dessus = Math.abs(doigt.x) < 2.4 && point.y > SLOT.y - .9; };
    const saisir = e => { const q = d.q; tenue = q; if (dedans === q) { dedans = null; voyant = 0; d.extrait = true; tele.jouer(null, sec()); } if (lue === q) lue = null; q.etat = 'tenue'; d.pris = true; d.dx = d.dy = 0; suivre(e); d.dx = borne(q.p.x - doigt.x, -.6, .6); d.dy = borne(q.p.y - doigt.y, 0, 1.1); d.tours = 0; jeu.classList.add('tient'); suivre(e); annoncer(); reveiller(); };
    const lacher = () => { clearTimeout(d?.appui); jeu.classList.remove('tient'); d = null; };
    ecoute(jeu, 'pointerdown', e => {
      if (e.button || !e.isPrimary || e.target.closest('a,.sk-notice button')) return; bruit.reveiller(); geste = true; const s = sous(e); if (!s.q && (!s.zone || s.zone === 'mur')) return;
      d = { ...s, x: e.clientX, y: e.clientY, id: e.pointerId, tactile: e.pointerType === 'touch', t: sec() };
      if (s.q && d.tactile) d.appui = setTimeout(() => { if (d && !d.pris) { d.long = true; saisir(e); } }, 170);
      if (s.q && !d.tactile) try { jeu.setPointerCapture(e.pointerId); } catch { /* pointeur déjà parti */ }
    });
    ecoute(jeu, 'touchmove', e => { if (d?.pris && e.cancelable) e.preventDefault(); }, { passive: false });
    ecoute(jeu, 'contextmenu', e => { if (d) e.preventDefault(); });
    ecoute(jeu, 'pointermove', e => {
      if (!d) { if (e.pointerType === 'touch') return; const s = e.target.closest('a,.sk-notice') ? {} : sous(e); jeu.style.cursor = s.q ? 'grab' : s.zone && s.zone !== 'mur' ? 'pointer' : ''; const n = s.q?.etat === 'range' ? s.q : null; if (n !== survol) { survol = n; reveiller(); } return; }
      if (d.id !== e.pointerId || !d.q) return; const x = e.clientX - d.x, y = e.clientY - d.y;
      if (!d.pris) { if (Math.hypot(x, y) < 7) return; if (d.tactile && Math.abs(x) < Math.abs(y) * 1.3) return lacher(); saisir(e); }
      if (tenue) { suivre(e); reveiller(); } /* sinon elle vient de s'enclencher sous la main */
    });
    const lever = e => {
      if (!d || d.id !== e.pointerId) return; const { q, zone, pris, long, t } = d, annule = e.type === 'pointercancel', extrait = d.extrait; lacher();
      if (!pris) { if (annule) return; if (q) { if (lue === q || dedans === q) { if (q.garde) sortir(q); else lire(q); } else brancher(q); } else toucher(zone); return; }
      if (q.etat !== 'tenue') { tenue = null; return; } tenue = null;
      if (!annule && (q.rail || q.dessus || (long && !extrait && sec() - t < .45))) brancher(q); else { q.etat = 'range'; annoncer(); } reveiller();
    };
    ecoute(window, 'pointerup', lever); ecoute(window, 'pointercancel', lever);
    ecoute(jeu, 'pointerleave', () => { if (survol) { survol = null; reveiller(); } });
    prises.forEach(b => { ecoute(b, 'click', () => { geste = true; bruit.reveiller(); const q = pieces.find(q => q.id === b.dataset.id); if (dedans === q) sortir(q); else brancher(q); }); ecoute(b, 'focus', () => { if (b.matches(':focus-visible')) { survol = pieces.find(q => q.id === b.dataset.id); reveiller(); } }); ecoute(b, 'blur', () => { survol = null; reveiller(); }); });
    ecoute($('.sk-lire'), 'click', () => { geste = true; bruit.reveiller(); const q = lue || dedans; if (q) lire(q); }); ecoute($('.sk-ejecter'), 'click', () => { geste = true; bruit.reveiller(); if (dedans) { boutons.ejecter.e = 1; sortir(dedans); } });
    jeu.querySelectorAll('.sk-accord button').forEach(b => ecoute(b, 'click', () => { bruit.reveiller(); repondre(b.dataset.v); }));
    ecoute(window, 'keydown', e => { if (e.key === 'Escape' && lue && visible) { e.preventDefault(); e.stopImmediatePropagation(); lire(lue); } }, { capture: true });

    /* ---------- Mouvement ---------- */
    const ressort = (q, dt) => {
      const e = q.etat; if (e === 'tenue') {
        q.but.copy(doigt); const fond = SLOT.y + q.h;
        if (q.rail) { if (dedans) sortir(dedans); q.but.x = q.but.x * .12; q.but.z = SLOT.z; const y = q.but.y - fond; if (y < .75) q.but.y = fond + Math.max(.2, y * .55 + .34); if (y < .02 && Math.abs(q.p.x) < .12 && q.p.y - fond < .5) { q.etat = 'enfonce'; tenue = null; dedans = q; annoncer(); } }
        else { /* au-dessus de la console, elle glisse sur le capot au lieu d'y entrer */
          const capot = Math.abs(q.p.x) < 3 && q.p.z < 2.7 && q.p.y > (portrait ? .4 : 0); q.but.y = Math.max(q.but.y, (capot ? 1.2 : portrait ? -3.4 : 0) + q.h + .05); if (portrait && q.but.y < 1.6) q.but.z = Math.max(q.but.z, 3.1); }
        /* suspendue : elle traîne derrière la main et se balance */
        q.butR.set(q.rail ? 0 : borne(q.v.y * .05 + .06, -.5, .5), q.rail ? 0 : borne(q.v.x * .10, -.9, .9), q.rail ? 0 : borne(-q.v.x * .11, -.8, .8));
        const s = Math.sign(q.v.x); if (Math.abs(q.v.x) > 5 && s !== q.sens) { q.sens = s; q.tours = (q.dernier && sec() - q.dernier < .45 ? q.tours : 0) + 1; q.dernier = sec(); if (q.tours >= 4) { q.tours = 0; epousseter(V(q.p.x, q.p.y - q.h, q.p.z)); } }
      } else viser(q);
      /* un détour par le haut pour ne traverser ni la console ni les autres */
      let by = q.but.y; if (e === 'range' || e === 'approche') { const l = portrait ? Math.abs(q.but.x - q.p.x) : Math.hypot(q.but.x - q.p.x, q.but.z - q.p.z); if (l > .25) by = Math.max(by, Math.min(q.but.y + 2.4, SLOT.y + q.h + .7) * doux(.2, 1.1, l) + by * (1 - doux(.2, 1.1, l))); }
      /* sur le meuble, on passe devant la console avant de monter ou de descendre */
      let bz = q.but.z; if (portrait && (e === 'range' || e === 'approche')) { if (Math.abs(q.but.y - q.p.y) > .7) bz = 3.3; if (e === 'range' && q.p.z < 2.7 && q.p.y > q.h - .2) by = Math.max(by, SLOT.y + q.h + .25); }
      const [k, c] = K[e], a = e === 'tenue' ? 64 : 80, b = e === 'tenue' ? 5.2 : 12;
      q.v.x += ((q.but.x - q.p.x) * k - q.v.x * c) * dt; q.v.y += ((by - q.p.y) * k - q.v.y * c) * dt; q.v.z += ((bz - q.p.z) * k - q.v.z * c) * dt; q.p.addScaledVector(q.v, dt);
      for (const x of ['x', 'y', 'z']) { q.w[x] += ((q.butR[x] - q.r[x]) * a - q.w[x] * b) * dt; q.r[x] += q.w[x] * dt; }
      if (e === 'approche' && Math.hypot(q.p.x, q.p.z - SLOT.z) < .05 && q.p.y - q.but.y < .12 && Math.abs(q.r.y) < .12) q.etat = 'enfonce';
      const bas = SLOT.y + q.h; if (q.etat === 'enfonce' && q.p.y < bas + .02) { q.v.y *= -.12; q.p.y = bas + .02; clac(q); } if (q.etat === 'dedans' && q.p.y < bas - .015) { q.p.y = bas - .015; q.v.y = Math.abs(q.v.y) * .3; }
      return q.v.lengthSq() + q.w.lengthSq() > 2e-4 || q.p.distanceToSquared(q.but) > 2e-5 || Math.abs(q.r.x - q.butR.x) + Math.abs(q.r.y - q.butR.y) + Math.abs(q.r.z - q.butR.z) > .004;
    };
    function pas(maintenant) {
      image = 0; if (!visible || mort) return; const dt = borne((maintenant - avant) / 1000, 0, .05); avant = maintenant; let bouge = false; const t = sec();
      if (invite) { const s = t - invite, q = pieces.find(q => q.id === 'fandom-kb'); if (s < 2.6 && !geste) { q.saut = Math.max(0, Math.sin(s * 7)) * .28 * (s < .9 || (s > 1.35 && s < 2.25) ? 1 : 0); bouge = true; } else { q.saut = 0; invite = 0; } }
      if (calme) for (const q of pieces) { viser(q); if (q.etat === 'tenue') { q.but.copy(doigt); q.butR.set(0, 0, 0); } q.p.copy(q.but); q.r.copy(q.butR); }
      else { const n = Math.max(1, Math.ceil(dt * 240)); for (let i = 0; i < n; i++) { for (const q of pieces) { const m = ressort(q, dt / n); if (i === n - 1 && m) bouge = true; }
        chocV += (-choc * 900 - chocV * 24) * dt / n; choc += chocV * dt / n; tapeV += (-tape * 700 - tapeV * 11) * dt / n; tape += tapeV * dt / n; } }
      if (Math.abs(chocV) + Math.abs(tapeV) > .004) bouge = true;
      let ouvre = 0; for (const q of pieces) { q.g.position.copy(q.p); q.g.rotation.set(q.r.x, q.r.y, q.r.z); if (Math.abs(q.p.x) < .5 && Math.abs(q.p.z - SLOT.z) < .3) ouvre = Math.max(ouvre, 1 - doux(.02, .42, q.p.y - q.h - SLOT.y)); }
      trappe += (ouvre - trappe) * Math.min(1, dt * (ouvre > trappe ? 40 : 14)); if (Math.abs(ouvre - trappe) > .002) bouge = true; else trappe = ouvre; o.noeuds.trappe.rotation.x = TRAPPE * trappe;
      o.console.position.y = choc * .6; o.console.rotation.x = choc * .1; o.tele.rotation.z = tape * .35; o.tele.rotation.y = tape * .12;
      for (const b of Object.values(boutons)) { if (b.e > 0) { b.e = Math.max(0, b.e - dt * 4.5); bouge = true; } const appel = !calme && tele.attend && (b === boutons.oui || b === boutons.non) ? .5 * Math.max(0, Math.sin(t * 5 + (b === boutons.oui ? 0 : Math.PI))) : 0; b.o.position.y = b.y - .045 * Math.max(appel, Math.min(1, b.e * 2)); }
      const m = o.matieres.voyant, vv = voyant * 1.5; m.emissiveIntensity += (vv - m.emissiveIntensity) * Math.min(1, dt * 12); if (Math.abs(vv - m.emissiveIntensity) > .01) bouge = true;
      for (const x of temoins) x.emissiveIntensity = dedans?.garde ? (tele.attend && Math.floor(t * 4) % 2 ? .1 : 1.8) : 0;
      if (poudre > 0) { bouge = true; poudre -= dt / 1.5; for (let i = 0; i < NP; i++) for (let j = 0; j < 3; j++) { pv[i * 3 + j] *= 1 - dt * 1.7; pp[i * 3 + j] += pv[i * 3 + j] * dt + (j === 1 ? -.12 * dt : 0); } pg.attributes.position.needsUpdate = true; pm.opacity = Math.max(0, poudre) * .8; nuage.visible = poudre > 0; }
      const tv = tele.dessiner(t), e = o.matieres.dalle, fort = tele.eteint && !tv ? 0 : 1.15; if (e.emissiveIntensity !== fort) e.emissiveIntensity = fort; lum.lueur.intensity = fort * 5; lum.lueur.position.set(0, o.tele.position.y + 1.5, -1.8);
      R.render(S, cam); if (bouge || tv || d || (tele.attend && !calme)) image = requestAnimationFrame(pas); el.dataset.repos = !image;
    }
    function reveiller() { if (!image && visible && !mort) { avant = performance.now(); image = requestAnimationFrame(pas); } }

    /* ---------- Départ : une cartouche déjà branchée, son bilan à l'écran ---------- */
    dedans = pieces.find(q => q.id === 'proxmox-ops'); dedans.etat = 'dedans'; voyant = 1; trappe = 1; tele.jouer('proxmox-ops', sec(), true); tele.allumer(true, sec() - 9); cadrer(); annoncer();
    await Promise.all([fond, ...Object.values(jaquette)].map(i => i.decode().catch(() => {})));
    R.compile(S, cam); visible = true; avant = performance.now(); pas(avant); visible = false; el.classList.add('pret');
    const taille = new ResizeObserver(cadrer); taille.observe(jeu); let venu = false;
    const guet = new IntersectionObserver(([x]) => { visible = x.isIntersecting; if (visible) { if (!venu && x.intersectionRatio > .6) { venu = true; if (!calme) { tele.allumer(false, sec() - 9); tele.allumer(true, sec()); setTimeout(() => { if (!mort && !geste) { invite = sec(); reveiller(); } }, 1600); } } reveiller(); } }, { threshold: [0, .1, .65] }); guet.observe(jeu);
    ecoute(toile, 'webglcontextlost', e => { e.preventDefault(); el.classList.add('en-panne'); });
    return { detruire() { visible = false; cancelAnimationFrame(image); taille.disconnect(); guet.disconnect(); bruit.fermer(); o.detruire(); lum.detruire(); tele.tex.dispose(); jet.forEach(j => j.dispose()); R.dispose(); R.forceContextLoss(); } };
  }
  return { detruire() { mort = true; fin.abort(); S3?.detruire(); el.innerHTML = ''; el.classList.remove('pret', 'en-panne'); } };
}
