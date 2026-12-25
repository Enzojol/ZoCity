/* Six canettes couchées, six vrais enregistrements. Un clic joue le son et fait rouler sa canette.
   La frise imprimée sous chaque mot est la forme d'onde du fichier, relevée en 56 points. */
import * as T from '../lib/three.module.min.js';
import { maillage } from './canstack-canette.js';

const ici = n => new URL(`../affiches/canstack/${n}`, import.meta.url).href;
/* f fichier ; prises [début, durée, décalage] en secondes : un fichier contient plusieurs prises à la suite */
const SONS = [
  { mot: 'Pschitt', dit: 'l’ouverture', f: 'open-fizzy', prises: [[0, 1.43, 0]], c: ['#e3141f', '#8e0716', '#ffd23f', '#ffffff', '#74040f'], o: '09585100000019100000000228952110000000111011101110111110' },
  { mot: 'Clac', dit: 'le bouton', f: 'click-latch', prises: [[0, .4, 0]], c: ['#b6e62e', '#5f9408', '#12180a', '#12180a', '#dcff5c'], o: '00000212354228357898533332221111111111111000000000000000' },
  { mot: 'Vrrr', dit: 'la spirale du distributeur', f: 'motor-snack', prises: [[0, .56, 0], [.59, .54, .5]], c: ['#2450e0', '#0d1f74', '#fff4dd', '#ffffff', '#0d1f74'], o: '00034444777768779778888898877777778888878978998988888889' },
  { mot: 'Blonk', dit: 'la chute dans le bac', f: 'tray-vending', prises: [[0, .45, 0]], c: ['#fff1d8', '#e3b98a', '#e3141f', '#1b1016', '#ffffff'], o: '00001118988865563999775537878765445322649886744444333322' },
  { mot: 'Fffff', dit: 'les bulles', f: 'fizz', prises: [[0, 1.16, 0]], c: ['#d81a74', '#7d0c4b', '#fff4dd', '#ffffff', '#6d0840'], o: '04321339115111111111113111111111111111111111110000000000' },
  { mot: 'Ting', dit: 'une canette vide sur le tas', f: 'clink-alu', prises: [[0, .17, 0], [.18, .17, .17], [.36, .17, .29], [.54, .17, .385]], c: ['#1e7f86', '#0a3d46', '#ffc53d', '#ffffff', '#06323a'], o: '00000000000000009987554443333333333322222221222222222222' },
];
const R = .33, HM = .84, LONG = HM * 2, D = R * 2;
/* Rangement : les proportions de la feuille décident du nombre de rangs ; les voisines viennent du distributeur. */
const ranger = forme => forme > 1.3 ? { rangs: 3, sons: [[-.5, 0], [.5, 0], [-.68, 1], [.32, 1], [-.32, 2], [.68, 2]], voisines: [[-1.5, 0, 14], [1.5, 0, 3], [1.32, 1, 12], [-1.68, 1, 0], [-1.32, 2, 13], [1.68, 2, 8]] }
  : forme > .85 ? { rangs: 5, sons: [[-.5, 0], [.5, 0], [-.55, 2], [.45, 2], [-.45, 4], [.55, 4]], voisines: [[-.9, 1, 14], [.1, 1, 3], [1.1, 1, 12], [-1.1, 3, 0], [-.1, 3, 13], [.9, 3, 8]] }
    : { rangs: 6 }; // une canette par rang, une voisine à côté

function etiquette({ mot, dit, c: [fond, ombre, encre, filet, bande], o }, corpsDit) {
  // Dessinée couchée (x le long de la canette), puis tournée d'un quart pour épouser le cylindre
  const L = 1280, C = 1500, a = document.createElement('canvas'), x = a.getContext('2d'); a.width = L; a.height = C / 2;
  const g = x.createLinearGradient(0, 0, 0, C / 2); g.addColorStop(0, ombre); g.addColorStop(.2, fond); g.addColorStop(.9, fond); g.addColorStop(1, ombre); x.fillStyle = g; x.fillRect(0, 0, L, C / 2);
  x.fillStyle = ombre; x.globalAlpha = .5; for (let i = -6; i < 30; i++) { x.beginPath(); x.moveTo(i * 60, C / 2); x.lineTo(i * 60 + 22, C / 2); x.lineTo(i * 60 + 262, 0); x.lineTo(i * 60 + 240, 0); x.fill(); } x.globalAlpha = 1;
  // Une bande imprimée sous la légende : elle garde son contraste dans l'ombre du bas
  x.fillStyle = bande; x.fillRect(0, 462, L, C / 2 - 462);
  x.textAlign = 'center'; x.textBaseline = 'alphabetic'; const M = mot.toUpperCase();
  x.font = '800 100px "Saira Extra Condensed"'; const t = Math.min(350, 100 * (L * .86) / x.measureText(M).width); x.font = `800 ${t}px "Saira Extra Condensed"`;
  const base = 366, large = Math.min(1.9, (L * .84) / x.measureText(M).width);
  x.save(); x.translate(L / 2 - 14, base); x.transform(large, 0, -.12, 1, 0, 0); x.lineJoin = 'round';
  x.fillStyle = x.strokeStyle = ombre; x.lineWidth = 26; for (let i = 16; i > 0; i -= 4) { x.strokeText(M, i * .8, i * 1.3); }
  x.fillStyle = encre; x.fillText(M, 0, 0); x.restore();
  x.fillStyle = filet; const n = o.length, pas = (L * .82) / n;
  for (let i = 0; i < n; i++) { const h = 8 + o[i] * 7.5; x.fillRect(L * .09 + i * pas, 424 - h / 2, pas * .55, h); }
  const police = c => `700 ${c}px "Saira Semi Condensed"`; x.font = police(100); x.font = police(Math.min(corpsDit, 100 * (L * .84) / x.measureText(dit).width));
  x.fillText(dit, L / 2, 552);
  const e = document.createElement('canvas'); e.width = C; e.height = L; const y = e.getContext('2d');
  for (const k of [0, 1]) { y.save(); y.translate(k * C / 2, L); y.rotate(-Math.PI / 2); y.drawImage(a, 0, 0); y.restore(); }
  const tx = new T.CanvasTexture(e); tx.colorSpace = T.SRGBColorSpace; tx.anisotropy = 8; tx.wrapS = T.RepeatWrapping; return tx;
}

/* Condensation : une nappe de perles en carte de relief */
function perles() {
  const n = 512, h = new Float32Array(n * n); let s = 9; const a = () => (s = s * 16807 % 2147483647) / 2147483647;
  for (let k = 0; k < 620; k++) {
    const r = 1.6 + a() ** 5 * 9, cx = a() * n, cy = a() * n;
    for (let j = -r | 0; j <= r; j++) for (let i = -r | 0; i <= r; i++) { const d = (i * i + j * j) / (r * r); if (d < 1) { const q = ((cy + j + n) % n | 0) * n + ((cx + i + n) % n | 0); h[q] = Math.max(h[q], Math.sqrt(1 - d) * r); } }
  }
  const c = document.createElement('canvas'); c.width = c.height = n; const x = c.getContext('2d'), im = x.createImageData(n, n);
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
    const q = j * n + i, dx = h[q] - h[j * n + (i + 1) % n], dy = h[((j + 1) % n) * n + i] - h[q], l = Math.hypot(dx, dy, 1.4);
    im.data.set([127 + dx / l * 127, 127 + dy / l * 127, 127 + 1.4 / l * 127, 255], q * 4);
  }
  x.putImageData(im, 0, 0); const t = new T.CanvasTexture(c); t.wrapS = t.wrapT = T.RepeatWrapping; t.repeat.set(3, 2.4); return t;
}

export function monter(el, { calme = false } = {}) {
  el.innerHTML = `<canvas aria-hidden="true"></canvas><div class="cs-mots">${SONS.map((s, i) => `<button type="button" data-i="${i}" aria-label="Écouter ${s.mot} : ${s.dit}"></button>`).join('')}</div>`;
  const toile = el.querySelector('canvas'), boutons = [...el.querySelectorAll('button')], ecouteurs = new AbortController();
  const rendu = new T.WebGLRenderer({ canvas: toile, alpha: true, antialias: true }); rendu.toneMapping = T.NeutralToneMapping; rendu.toneMappingExposure = 1.05; rendu.shadowMap.enabled = true; rendu.shadowMap.type = T.PCFSoftShadowMap;
  const scene = new T.Scene(), oeil = new T.OrthographicCamera(-1, 1, 1, -1, .1, 20); oeil.position.z = 6;
  const studio = new T.Scene(), pan = (c, f, s, p) => { const m = new T.Mesh(new T.BoxGeometry(...s), new T.MeshBasicMaterial({ color: new T.Color(c).multiplyScalar(f), side: T.DoubleSide })); m.position.set(...p); studio.add(m); };
  pan('#5b4a55', .5, [40, 40, 40], [0, 0, 0]); pan('#fff3df', 9, [34, .3, 2.6], [0, 13, 9]); pan('#ffd2a0', 3, [34, 5, .3], [0, 3, 18]); pan('#ff9d66', .7, [34, .3, 8], [0, -15, 6]);
  const pmrem = new T.PMREMGenerator(rendu), ciel = pmrem.fromScene(studio, .01); scene.environment = ciel.texture; scene.environmentIntensity = .8; pmrem.dispose();
  scene.add(new T.HemisphereLight('#fff2de', '#8a4a5a', 1.5));
  const spot = new T.DirectionalLight('#fff0da', 2.1); spot.position.set(-2.4, 5, 4.4); spot.castShadow = true; spot.shadow.mapSize.set(2048, 2048); spot.shadow.radius = 4; spot.shadow.bias = -.0006;
  Object.assign(spot.shadow.camera, { left: -4, right: 4, top: 4, bottom: -4, near: 1, far: 14 }); scene.add(spot);
  const mur = new T.Mesh(new T.PlaneGeometry(20, 20), new T.MeshStandardMaterial({ color: '#2a0d1c', roughness: .9 })); mur.position.z = -.42; mur.receiveShadow = true; scene.add(mur);

  let mort = false; const reveil = () => { if (!boucle && !mort) boucle = requestAnimationFrame(tic); };
  const planche = new T.TextureLoader().load(ici('etiquettes.webp'), () => { voisines.forEach(g => { g.axe.children[0].material.map.needsUpdate = true; }); reveil(); }); planche.colorSpace = T.SRGBColorSpace; planche.anisotropy = 8;
  const eau = perles(), corps = maillage(R, HM, .85, false, 96), bouts = maillage(R, HM, .85, true, 96);
  const alu = new T.MeshStandardMaterial({ map: planche, metalness: .95, roughness: .22 });
  const vernis = map => new T.MeshPhysicalMaterial({ map, metalness: .16, roughness: .34, clearcoat: 1, clearcoatRoughness: .06, normalMap: eau, normalScale: new T.Vector2(.5, .5), clearcoatNormalMap: eau, clearcoatNormalScale: new T.Vector2(.55, .55) });
  const canette = mat => { const g = new T.Group(), axe = new T.Group(); for (const [geo, m] of [[corps, mat], [bouts, alu]]) { const o = new T.Mesh(geo, m); o.castShadow = o.receiveShadow = true; axe.add(o); } axe.rotation.z = -Math.PI / 2; g.add(axe); g.axe = axe; scene.add(g); return g; };
  const canettes = SONS.map(() => canette(vernis(null))), voisines = Array.from({ length: 8 }, () => { const t = planche.clone(); t.version = 0; t.wrapS = T.RepeatWrapping; return canette(vernis(t)); });
  // L'étiquette est posée tournée : le haut du mot suit le tour de la canette
  const aplomb = Math.PI * .5;
  Promise.all(['800 100px "Saira Extra Condensed"', '700 92px "Saira Semi Condensed"'].map(f => document.fonts.load(f, 'Écoutez'))).catch(() => {}).then(() => { if (mort) return; SONS.forEach((s, i) => { const m = canettes[i].axe.children[0].material; m.map = etiquette(s, el.clientWidth < 720 ? 124 : 100); m.needsUpdate = true; }); el.classList.add('prete'); reveil(); });

  const tours = SONS.map(() => ({ de: 0, a: 0, t: 1, duree: 1 }));
  let boucle = 0, avant = 0, larg = 0;
  function cadrer() {
    const w = el.clientWidth, h = el.clientHeight; if (!w || !h) return;
    const bas = parseFloat(getComputedStyle(el).getPropertyValue('--bas')); // format 9:16 : un rang sans mot tout en bas
    const pasX = LONG * 1.012, pasY = D, m = ranger(w / h), H = (m.rangs + (bas ? 1 : 0)) * pasY + .012, u = H / h; larg = w * u;
    rendu.setPixelRatio(Math.min(devicePixelRatio, 2)); rendu.setSize(w, h, false);
    Object.assign(oeil, { left: 0, right: larg, top: 0, bottom: -H }); oeil.updateProjectionMatrix();
    const jeu = Math.max(0, larg / pasX - 1) / 2 - .05, place = (g, x, y) => g.position.set(larg / 2 + x * pasX, -(y + .5) * pasY - .006, 0);
    const sons = m.sons ?? SONS.map((_, i) => [i % 2 ? jeu : -jeu, i]), voisins = m.voisines ?? SONS.map((_, i) => [i % 2 ? jeu - 1 : 1 - jeu, i, [14, 0, 8, 12, 2, 7][i]]).concat([[-jeu, 6, 15], [1 - jeu, 6, 4]]);
    canettes.forEach((g, i) => {
      place(g, ...sons[i]);
      const b = boutons[i].style, X = Math.max(0, g.position.x - LONG / 2), X2 = Math.min(larg, g.position.x + LONG / 2); b.left = `${X / u}px`; b.width = `${(X2 - X) / u}px`; b.top = `${(-g.position.y - D / 2) / u}px`; b.height = `${D / u}px`;
    });
    voisines.forEach((g, i) => { g.visible = i < voisins.length; if (!g.visible) return; place(g, ...voisins[i]); const t = g.axe.children[0].material.map, q = voisins[i][2]; t.repeat.set(352 / 2368, 1 / 3); t.offset.set((q % 6) * 352 / 2368, (2 - Math.floor(q / 6)) / 3); });
    reveil();
  }
  function tic(t) {
    boucle = 0; if (mort) return; const dt = avant ? Math.min(.05, (t - avant) / 1000) : 0; let bouge = false;
    tours.forEach((r, i) => {
      if (r.t < 1) { r.t = Math.min(1, r.t + dt / r.duree); bouge = true; }
      const e = 1 - (1 - r.t) ** 3, ax = canettes[i].axe, vif = (1 - r.t) * +SONS[i].o[Math.min(55, r.t * 56 | 0)] / 9;
      ax.children[0].rotation.y = ax.children[1].rotation.y = aplomb + r.de + (r.a - r.de) * e; ax.position.set(vif * .012 * Math.sin(t * .09), 0, vif * .05);
    });
    voisines.forEach((g, i) => { g.axe.children[0].rotation.y = -.5 + i * .35; });
    rendu.render(scene, oeil); avant = bouge ? t : 0; if (bouge) reveil();
  }

  // Le son n'est chargé et joué que sur un geste
  let ctx, enCours = []; const pistes = {};
  async function jouer(i) {
    const s = SONS[i], r = tours[i];
    ctx ??= new (window.AudioContext || window.webkitAudioContext)(); ctx.resume();
    const but = Math.round(r.a / Math.PI) * Math.PI - Math.PI * (calme ? 0 : 2); r.de = r.de + (r.a - r.de) * (1 - (1 - r.t) ** 3); r.a = but; r.t = 0; r.duree = calme ? .01 : 1.1; reveil();
    boutons.forEach((b, k) => b.classList.toggle('joue', k === i));
    // Un échec ne reste pas en mémoire : le clic suivant redemande le son
    const piste = await (pistes[s.f] ??= fetch(ici(`${s.f}.m4a`)).then(x => x.arrayBuffer()).then(x => ctx.decodeAudioData(x)).catch(e => { delete pistes[s.f]; throw e; }));
    if (mort) return; enCours.forEach(n => { try { n.stop(); } catch {} }); enCours = [];
    for (const [debut, duree, quand] of s.prises) { const n = ctx.createBufferSource(); n.buffer = piste; n.connect(ctx.destination); n.start(ctx.currentTime + quand, debut, duree); enCours.push(n); }
  }
  boutons.forEach((b, i) => { b.addEventListener('click', () => jouer(i).catch(() => {}), { signal: ecouteurs.signal }); b.addEventListener('pointerenter', () => fetch(ici(`${SONS[i].f}.m4a`)).catch(() => {}), { signal: ecouteurs.signal, once: true }); });
  const mesure = new ResizeObserver(cadrer); mesure.observe(el);
  return { detruire() {
    mort = true; cancelAnimationFrame(boucle); ecouteurs.abort(); mesure.disconnect(); ctx?.close();
    scene.traverse(o => { o.geometry?.dispose(); if (o.material) { o.material.map?.dispose(); o.material.dispose(); } }); eau.dispose(); ciel.dispose(); rendu.dispose(); rendu.forceContextLoss(); el.innerHTML = '';
  } };
}
