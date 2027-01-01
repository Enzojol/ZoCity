/* La chambre jouable. La pièce est une photo de l'application, prise vide à 19 h 30 ; les canettes, elles,
   sont en volume, vues du même point, éclairées par le même soleil et soumises à une vraie physique. */
import * as T from '../lib/three.module.min.js';
import { Physique } from './canstack-physique.js';
import { VUE, SOLEIL, OMBRES, BOITES } from './canstack-lieu.js';
import { TAS } from './canstack-tas.js';
import { maillage } from './canstack-canette.js';

const image = n => new URL(`../affiches/canstack/${n}.webp`, import.meta.url).href;
/* [case du distributeur, marque, goût, grande canette] dans l'ordre de la planche d'étiquettes */
const BOISSONS = [
  ['A1', 'Goblin', 'Original', 1], ['A2', 'Goblin', 'Pâle Mine', 1], ['A3', 'Goblin', 'Mangue Mutante', 1], ['A4', 'Goblin', 'Coup de Poing', 1],
  ['B1', 'Escargot Pressé', 'Original'], ['B2', 'Escargot Pressé', 'Sans Sucre'], ['B3', 'Escargot Pressé', 'Abricot'], ['B4', 'Roadie', 'Original', 1],
  ['C1', 'Roadie', 'Zéro Rappel', 1], ['C2', 'Fahrenheit', 'Framboise Burpee'], ['C3', 'Fahrenheit', 'Pêche Gainage'], ['C4', 'Levier', 'Krach Orange'],
  ['D1', 'Levier', 'Bulle Bleue'], ['D2', 'Levier', 'Dette Citron'], ['D3', 'Pow!', 'Cerise Bam', 1], ['D4', 'Pow!', 'Myrtille Zbing', 1],
  ['', 'Lazy Tiger', 'Original'], ['', 'Lazy Tiger', 'Sieste Coco'],
];
const TAILLES = [[.29, .73, .88], [.33, .84, .85]], MAX = 130, ORDRE = [14, 4, 12, 3, 13, 0, 11, 7, 15, 2, 9, 5, 8, 1, 6, 10];

export function monter(el, { calme = false } = {}) {
  el.innerHTML = `<canvas aria-hidden="true"></canvas>
    <div class="cs-tableau">
      <button type="button" class="cs-plus" aria-label="Noter une canette"><img src="${image('bouton-repos')}" alt="" draggable="false"><img src="${image('bouton-enfonce')}" alt="" draggable="false"></button>
      <p class="cs-plaque" aria-live="polite"><b></b><span></span></p>
      <button type="button" class="cs-touche cs-secouer">Secouer</button><button type="button" class="cs-touche cs-ranger">Recommencer</button>
    </div>`;
  const toile = el.querySelector('canvas'), ecouteurs = new AbortController(), sur = (n, t, f, o) => n.addEventListener(t, f, { signal: ecouteurs.signal, ...o });
  const rendu = new T.WebGLRenderer({ canvas: toile, alpha: true, antialias: true, powerPreference: 'high-performance' });
  rendu.toneMapping = T.NeutralToneMapping; rendu.toneMappingExposure = 1; rendu.shadowMap.enabled = true; rendu.shadowMap.type = T.PCFSoftShadowMap;
  const scene = new T.Scene(), oeil = new T.PerspectiveCamera(VUE.angle, 1, 1, 60);
  oeil.position.set(...VUE.position); oeil.lookAt(...VUE.cible);

  // Reflets : la fenêtre au fond, le plafond mauve, le mur chaud
  const studio = new T.Scene(), pan = (c, f, s, p) => { const m = new T.Mesh(new T.BoxGeometry(...s), new T.MeshBasicMaterial({ color: new T.Color(c).multiplyScalar(f), side: T.DoubleSide })); m.position.set(...p); studio.add(m); };
  pan('#6a4a7c', .55, [40, 40, 40], [0, 0, 0]); pan('#ffb469', 7, [7, 12, .4], [0, 7, -14]); pan('#ff9a5a', 1.6, [.4, 14, 26], [15, 4, 0]); pan('#ffd9b0', 2.4, [14, .4, 3], [0, 15, 6]);
  const pmrem = new T.PMREMGenerator(rendu), ciel = pmrem.fromScene(studio, .03); scene.environment = ciel.texture; scene.environmentIntensity = .55; pmrem.dispose();
  scene.add(new T.HemisphereLight('#b79ac0', '#e08a5c', 2.1));

  const charge = new T.TextureLoader(); let pret = 0;
  const tex = (n, lin) => { const t = charge.load(image(n), () => { pret++; reveil(); }); if (!lin) t.colorSpace = T.SRGBColorSpace; return t; };
  const planche = tex('etiquettes'); planche.anisotropy = 8;
  const soleil = new T.SpotLight(SOLEIL.couleur, 15, 0, SOLEIL.angle, .04, 0);
  soleil.position.set(...SOLEIL.position); soleil.target.position.set(...SOLEIL.cible); soleil.castShadow = true; soleil.map = tex('stores', true);
  soleil.shadow.mapSize.set(2048, 2048); soleil.shadow.camera.near = 40; soleil.shadow.camera.far = 110; soleil.shadow.bias = -.0004; soleil.shadow.normalBias = .03; soleil.shadow.radius = 2.5;
  scene.add(soleil, soleil.target);
  // Une seconde lumière, douce, donne du relief à l'ombre
  const lampe = new T.DirectionalLight('#ffc9a0', .75); lampe.position.set(-6, 14, 12); scene.add(lampe);

  // Meubles invisibles : ils cachent les canettes et portent leur ombre
  const cache = new T.MeshBasicMaterial({ colorWrite: false });
  for (const [a, b, c, d, e, f] of OMBRES) { const m = new T.Mesh(new T.BoxGeometry(d - a, e - b, f - c), cache); m.position.set((a + d) / 2, (b + e) / 2, (c + f) / 2); m.castShadow = c > -12.5 || e > 1; m.renderOrder = -1; scene.add(m); }

  // Le sol ne reçoit d'ombre que là où le soleil passe entre les lames du store
  const ombre = new T.ShadowMaterial({ color: '#241042', opacity: .74, depthWrite: false });
  ombre.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <tonemapping_fragment>', `#if NUM_SPOT_LIGHT_MAPS > 0
    vec3 rayon = vSpotLightCoord[0].xyz / vSpotLightCoord[0].w; gl_FragColor.a *= texture2D(spotLightMap[0], rayon.xy).r;
    #endif
    #include <tonemapping_fragment>`); };
  const sol = new T.Mesh(new T.PlaneGeometry(40, 30).rotateX(-Math.PI / 2), ombre); sol.position.y = .01; sol.receiveShadow = true; scene.add(sol);
  const flou = document.createElement('canvas'); flou.width = flou.height = 64; { const x = flou.getContext('2d'), d = x.createRadialGradient(32, 32, 4, 32, 32, 32); d.addColorStop(0, '#fff'); d.addColorStop(.45, '#999'); d.addColorStop(1, '#000'); x.fillStyle = d; x.fillRect(0, 0, 64, 64); }
  const pied = new T.InstancedMesh(new T.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), new T.MeshBasicMaterial({ color: '#120726', alphaMap: new T.CanvasTexture(flou), transparent: true, opacity: .8, depthWrite: false }), MAX);
  pied.frustumCulled = false; scene.add(pied);

  const formats = TAILLES.map(([R, h, col], k) => {
    const place = new T.InstancedBufferAttribute(new Float32Array(MAX * 3), 3), meshes = [false, true].map(metal => {
      const m = new T.MeshStandardMaterial(metal ? { map: planche, metalness: .75, roughness: .28, color: '#fff' } : { map: planche, metalness: .12, roughness: .3 });
      m.onBeforeCompile = s => {
        s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 place; varying float vFond;').replace('#include <uv_vertex>', `#include <uv_vertex>\nvFond = place.z;${metal ? '' : ' vMapUv = vec2((place.x + uv.x) * 352. / 2368., (place.y + uv.y) / 3.);'}`);
        s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vFond;').replace('#include <opaque_fragment>', 'outgoingLight *= vFond;\n#include <opaque_fragment>');
      };
      m.customProgramCacheKey = () => `canette${metal}`;
      const i = new T.InstancedMesh(maillage(R, h, col, metal), m, MAX); i.geometry.setAttribute('place', place);
      i.castShadow = i.receiveShadow = true; i.frustumCulled = false; i.count = 0; scene.add(i); return i;
    });
    return { place, meshes, grand: k };
  });

  const phys = new Physique(MAX, BOITES), quoi = new Uint8Array(MAX), jour = new Float32Array(MAX).fill(1), vus = new Uint8Array(MAX);
  const ajouter = (b, p, q, dort) => { const [r, h] = TAILLES[BOISSONS[b][3] ? 1 : 0], i = phys.poser(p, q, r, h, dort); quoi[i] = b; return i; };
  const depart = () => { phys.n = 0; vus.fill(0); phys.tour = -1; phys.pris = -1; for (const [b, x, y, z, ...q] of TAS) ajouter(b, [x, y, z], q, true); };
  depart();

  const M = new T.Matrix4(), P = new T.Vector3(), Q = new T.Quaternion(), U = new T.Vector3(1, 1, 1);
  function dresser() {
    for (const f of formats) f.n = 0;
    for (let i = 0; i < phys.n; i++) {
      const k = i * 3, f = formats[BOISSONS[quoi[i]][3] ? 1 : 0], y = phys.p[k + 1];
      // Au fond du tas, moins de ciel : on compte ce qui recouvre chaque canette
      let dessus = 0; if (!phys.dort[i] || !vus[i]) for (let j = 0; j < phys.n; j++) { const d = phys.p[j * 3 + 1] - y; if (d > .2 && d < 2 && Math.abs(phys.p[j * 3] - phys.p[k]) < .8 && Math.abs(phys.p[j * 3 + 2] - phys.p[k + 2]) < .8) dessus++; }
      if (!phys.dort[i] || !vus[i]) jour[i] += (Math.max(.34, 1 - dessus * .2) - jour[i]) * (phys.dort[i] ? 1 : .2);
      vus[i] = phys.dort[i];
      P.fromArray(phys.p, k); Q.fromArray(phys.q, i * 4); M.compose(P, Q, U);
      for (const m of f.meshes) m.setMatrixAt(f.n, M);
      f.place.setXYZ(f.n, quoi[i] % 6, 2 - Math.floor(quoi[i] / 6), jour[i]); f.n++;
      const ax = phys.a[k], az = phys.a[k + 2], a = Math.atan2(-az, ax), couche = Math.hypot(ax, az), s = Math.max(0, 1 - (y - .3) / 1.6), r = phys.r[i];
      P.y = .02; Q.setFromAxisAngle(HAUT, a); M.compose(P, Q, E.set((phys.h[i] * 2 * couche + r * 2) * 1.12 * s, 1, r * 3.3 * s)); pied.setMatrixAt(i, M);
    }
    for (const f of formats) { f.place.needsUpdate = true; for (const m of f.meshes) { m.count = f.n; m.instanceMatrix.needsUpdate = true; } }
    pied.count = phys.n; pied.instanceMatrix.needsUpdate = true;
  }
  const HAUT = new T.Vector3(0, 1, 0), E = new T.Vector3();

  // Même recadrage que la photo posée derrière : voir --cx, --cy et --loupe dans la feuille de style
  let W = 0, H = 0;
  function cadrer() {
    const w = el.clientWidth, h = el.clientHeight; if (!w || !h) return; W = w; H = h;
    const st = getComputedStyle(el), cx = st.getPropertyValue('--cx') / 100, cy = st.getPropertyValue('--cy') / 100, c = Math.max(w, h) * st.getPropertyValue('--loupe');
    rendu.setPixelRatio(Math.min(devicePixelRatio, 2)); rendu.setSize(w, h, false);
    oeil.setViewOffset(c, c, (c - w) * cx, (c - h) * cy, w, h); reveil();
  }

  let boucle = 0, avant = 0, visible = true, mort = false;
  const reveil = () => { if (!boucle && visible && !mort) { avant = 0; boucle = requestAnimationFrame(tic); } };
  function tic(t) {
    boucle = 0; if (mort) return;
    const dt = avant ? Math.min(.04, (t - avant) / 1000) : 1 / 60; avant = t;
    if (phys.eveil) phys.avancer(dt);
    dresser(); if (pret >= 2) { rendu.render(scene, oeil); el.classList.add('prete'); }
    if ((phys.eveil || phys.pris >= 0) && visible) boucle = requestAnimationFrame(tic);
  }
  const finir = () => { for (let i = 0; i < 900 && phys.eveil; i++) phys.avancer(1 / 60); reveil(); }; // mouvement réduit : l'état final, tout de suite

  let rang = 0; const plaque = el.querySelector('.cs-plaque');
  const afficher = b => { const [c, m, g] = BOISSONS[b]; plaque.firstChild.textContent = c; plaque.lastChild.innerHTML = `<strong>${m}</strong> ${g}`; };
  afficher(ORDRE.at(-1));
  function noter() {
    const b = ORDRE[rang++ % ORDRE.length], a = Math.random() * 1.4 - .7, u = Math.random() * 6.28;
    const i = ajouter(b, [2 + (Math.random() - .5) * 2.4, 11.5, -4.6 + (Math.random() - .5) * 1.8], [Math.sin(a) * Math.cos(u), 0, Math.sin(a) * Math.sin(u), Math.cos(a)]);
    phys.v[i * 3 + 1] = -9; for (let c = 0; c < 3; c++) phys.w[i * 3 + c] = (Math.random() - .5) * 14;
    jour[i] = 1; afficher(b); calme ? finir() : reveil();
  }
  const plus = el.querySelector('.cs-plus');
  sur(plus, 'click', () => { noter(); plus.classList.add('enfonce'); setTimeout(() => plus.classList.remove('enfonce'), 170); });
  sur(el.querySelector('.cs-secouer'), 'click', () => { phys.secouer(); calme ? finir() : reveil(); });
  sur(el.querySelector('.cs-ranger'), 'click', () => { depart(); rang = 0; afficher(ORDRE.at(-1)); reveil(); });

  // Attraper une canette : elle suit le doigt dans un plan face à l'œil et bouscule les autres
  const rayon = new T.Raycaster(), souris = new T.Vector2(), plan = new T.Plane(), point = new T.Vector3(), dir = new T.Vector3();
  const viser = e => { const r = toile.getBoundingClientRect(); souris.set((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2); rayon.setFromCamera(souris, oeil); };
  const sous = e => {
    viser(e); const o = rayon.ray.origin, d = rayon.ray.direction; let mieux = -1, court = 1e9;
    for (let i = 0; i < phys.n; i++) { // distance du rayon à l'axe de la canette, avec un peu de marge pour le doigt
      P.fromArray(phys.p, i * 3); const t = P.clone().sub(o).dot(d); if (t > court + .6) continue;
      point.copy(d).multiplyScalar(t).add(o); const k = i * 3, a = dir.fromArray(phys.a, k), s = Math.max(-phys.h[i], Math.min(phys.h[i], point.clone().sub(P).dot(a)));
      if (point.distanceTo(P.addScaledVector(a, s)) < phys.r[i] * (e.pointerType === 'touch' ? 1.3 : 1.15) && t < court) { court = t; mieux = i; }
    }
    return mieux;
  };
  const suivre = e => { viser(e); if (rayon.ray.intersectPlane(plan, point)) phys.cible = [Math.max(-6, Math.min(11, point.x)), Math.max(.35, Math.min(9, point.y)), Math.max(-12, Math.min(4, point.z))]; };
  sur(toile, 'pointerdown', e => {
    const i = sous(e); if (i < 0) return;
    phys.pris = i; phys.reveiller(i, 1.6); P.fromArray(phys.p, i * 3); plan.setFromNormalAndCoplanarPoint(oeil.getWorldDirection(dir).negate().setY(.25).normalize(), P);
    toile.setPointerCapture(e.pointerId); el.classList.add('tient'); suivre(e); reveil();
  });
  sur(toile, 'touchstart', e => { if (phys.pris >= 0) e.preventDefault(); }, { passive: false }); // une canette tenue ne fait pas défiler la page
  sur(toile, 'pointermove', e => { if (phys.pris >= 0) { suivre(e); reveil(); } else if (e.pointerType === 'mouse') toile.style.cursor = sous(e) >= 0 ? 'grab' : ''; });
  const lacher = () => { if (phys.pris < 0) return; phys.reveiller(phys.pris, 1.5); phys.pris = -1; el.classList.remove('tient'); calme ? finir() : reveil(); };
  sur(toile, 'pointerup', lacher); sur(toile, 'pointercancel', lacher);

  const mesure = new ResizeObserver(cadrer); mesure.observe(el);
  const guet = new IntersectionObserver(([e]) => { visible = e.isIntersecting; if (visible) reveil(); }); guet.observe(el);
  return { detruire() {
    mort = true; cancelAnimationFrame(boucle); ecouteurs.abort(); mesure.disconnect(); guet.disconnect();
    scene.traverse(o => { o.geometry?.dispose(); o.material?.map?.dispose(); o.material?.dispose?.(); o.dispose?.(); }); ciel.dispose(); soleil.map.dispose(); rendu.dispose(); rendu.forceContextLoss(); el.innerHTML = '';
  } };
}
