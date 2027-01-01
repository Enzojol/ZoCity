/* Démonstration ZoCity : la maquette tourne dans la main, on soulève un bâtiment, sa section sort de dessous.
   Les modèles viennent de scenes/zocity/alleger.mjs, le plan de la ville de scenes/zocity/plan.json. */
import * as THREE from '../lib/three.module.min.js';
import { PLAN, SECTIONS } from './zocity/plan.js';
import { panne } from '../affiches/serie.js';

const ICI = new URL('./zocity/', import.meta.url).href;
const X0 = -19.25, X1 = 11.25, Z0 = -11.25, Z1 = 13, BAS = -2.6, MER = -.18, ECHELLE = .52;
const SOLEIL = new THREE.Vector3(-.66, .52, .54).normalize();
const lisse = THREE.MathUtils.smoothstep, borne = THREE.MathUtils.clamp;
const rive = (x, z) => { const t = x + z; return x - z + 16 + 1.2 * Math.sin(t * .35 + 1) + .6 * Math.sin(t * .9); };
const relief = (x, z) => { const d = rive(x, z); return d >= 4 ? 0 : d >= 0 ? -.24 * (1 - lisse(d, 0, 4)) : -.24 - 1.5 * lisse(-d, 0, 7); };

/* ---------- Matières : une seule lumière pour tout, l'ombre portée en direct ---------- */
const SOMMETS = `
#include <common>
#include <shadowmap_pars_vertex>
varying vec2 vUv; varying vec3 vM; varying vec3 vC;
#ifdef COULEURS
attribute vec3 color;
#endif
void main() {
  vUv = uv; vC = vec3(1.);
  #ifdef COULEURS
    vC = color;
  #endif
  #ifdef USE_INSTANCING_COLOR
    vC *= instanceColor;
  #endif
  vec3 objectNormal = vec3(0., 1., 0.);
  #include <defaultnormal_vertex>
  #include <begin_vertex>
  #include <project_vertex>
  #include <worldpos_vertex>
  #include <shadowmap_vertex>
  vec4 m = vec4(transformed, 1.);
  #ifdef USE_INSTANCING
    m = instanceMatrix * m;
  #endif
  vM = (modelMatrix * m).xyz;
}`;
const BRUIT = `
float h21(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h21(i), h21(i + vec2(1, 0)), f.x), mix(h21(i + vec2(0, 1)), h21(i + vec2(1, 1)), f.x), f.y); }
#define C(r, g, b) pow(vec3(r, g, b), vec3(2.2))
float rive(vec2 p) { float t = p.x + p.y; return p.x - p.y + 16. + 1.2 * sin(t * .35 + 1.) + .6 * sin(t * .9); }`;
const fragment = corps => `
#include <common>
#include <packing>
#include <lights_pars_begin>
#include <shadowmap_pars_fragment>
#include <shadowmask_pars_fragment>
uniform sampler2D carte; uniform vec3 soleil, teinte; uniform float temps, survol;
varying vec2 vUv; varying vec3 vM; varying vec3 vC;
${BRUIT}
vec3 normale() { return normalize(cross(dFdx(vM), dFdy(vM))); }
vec3 eclairer(vec3 c, vec3 n) {
  float s = max(dot(n, soleil), 0.) * getShadowMask();
  return c * (mix(C(.40, .27, .50), C(.62, .52, .86), n.y * .5 + .5) * 1.25 + C(1., .70, .47) * 2.3 * s);
}
void main() { vec3 c; ${corps} gl_FragColor = vec4(c, 1.);
  #include <colorspace_fragment>
}`;
const matiere = (corps, plus = {}, options = {}) => {
  const u = THREE.UniformsUtils.merge([THREE.UniformsLib.lights, { carte: { value: null }, soleil: { value: SOLEIL }, teinte: { value: new THREE.Color(1, 1, 1) }, temps: { value: 0 }, survol: { value: 0 } }]);
  for (const k in plus) u[k].value = plus[k];
  return new THREE.ShaderMaterial({ lights: true, uniforms: u, vertexShader: SOMMETS, fragmentShader: fragment(corps), side: THREE.DoubleSide, ...options });
};
/* La lumière est déjà dans l'image : seule l'ombre d'un voisin s'y ajoute, sur les faces au soleil */
const CUITE = `c = texture2D(carte, vUv).rgb * teinte;
  c *= mix(1., mix(.5, 1., getShadowMask()), smoothstep(0., .25, dot(normale(), soleil)));
  c *= 1.08 + survol * .35;`;
const PEINTE = 'c = eclairer(vC, normale());';
const SOL = `
  float d = rive(vM.xz), lum = 0.;
  if (d < 4.9) {
    c = mix(C(.86, .68, .52), C(.96, .82, .66), .35 + .4 * vn(vM.xz * 2.) + .25 * h21(floor(vM.xz * 40.)));
    c = mix(C(.60, .44, .42), c, smoothstep(.4, 1.5, d));
    c = mix(c, C(.93, .86, .84), smoothstep(4.55, 4.6, d));
  } else {
    vec2 q = mod(vM.xz, 8.) - 4., a = abs(q); vec2 e = fwidth(vM.xz);
    bool h = a.y < .75, v = a.x < .75, k = h && v;
    c = C(.50, .44, .60) * (.95 + .1 * vn(vM.xz * 3.));
    vec2 j = abs(fract(vM.xz * 2.5) - .5); c *= 1. - .12 * step(.47, max(j.x, j.y));
    if (h || v) {
      c = C(.23, .20, .33) * (.9 + .25 * vn(vM.xz * 7.));
      float t = 0.;
      if (h && !k && a.x > 1.3) t = (1. - smoothstep(.025, .025 + e.y, a.y)) * step(.5, fract(vM.x * 1.1));
      if (v && !k && a.y > 1.3) t = (1. - smoothstep(.025, .025 + e.x, a.x)) * step(.5, fract(vM.z * 1.1));
      c = mix(c, C(.95, .78, .4), t * .9);
      float z = (h && a.x > .78 && a.x < 1.15) ? step(abs(fract(vM.z * 5.) - .5), .26) : (v && a.y > .78 && a.y < 1.15) ? step(abs(fract(vM.x * 5.) - .5), .26) : 0.;
      c = mix(c, C(.82, .79, .9), z * .85);
      vec2 q1 = vec2(mod(vM.x + 4., 8.) - 4., q.y), q2 = vec2(q.x, mod(vM.z + 4., 8.) - 4.);
      lum = (h ? exp(-dot(q1, q1) * 2.2) : 0.) + (v ? exp(-dot(q2, q2) * 2.2) : 0.);
    } else c = mix(c, C(.72, .64, .80), 1. - smoothstep(.77, .80, min(a.x, a.y)));
  }
  c = eclairer(c, vec3(0., 1., 0.)) + C(1., .62, .34) * lum * .38;`;
const EAU = `
  float d = rive(vM.xz), t = vM.x + vM.z, f = smoothstep(0., -13., d);
  c = mix(C(.42, .90, .84), C(.16, .46, .72), smoothstep(0., .55, f)); c = mix(c, C(.19, .18, .50), smoothstep(.5, 1., f));
  float o = vn(vM.xz * 1.1 + vec2(temps * .22, temps * .09)) * .6 + vn(vM.xz * 2.7 - vec2(temps * .28, -temps * .13)) * .3 + vn(vM.xz * 6. + vec2(temps * .6, 0.)) * .1;
  c *= .86 + .28 * o; c += C(1., .60, .62) * smoothstep(.60, .86, o) * .3;
  float e = 1. - smoothstep(0., .34, abs(d - .55 - sin(temps * .5 + t * .3) * .18 - vn(vec2(t * 1.6, temps * .25)) * .3));
  c = mix(c, C(1., .95, .93), e * .9) * mix(.72, 1., getShadowMask());`;
const COUPE = `
  float d = clamp((${MER.toFixed(2)} - vM.y) / 1.5, 0., 1.), l = vM.x - vM.z;
  c = mix(C(.45, .90, .88), C(.10, .22, .56), pow(d, .75));
  c += C(.6, .95, .95) * pow(vn(vec2(l * 1.3, vM.y * 3.2 + temps * .2)), 3.) * .5 * (1. - d);
  c = mix(c, C(.95, 1., .98), (1. - smoothstep(0., .05, ${MER.toFixed(2)} - vM.y)) * .7);`;

/* ---------- Géométries ---------- */
function deplier(octets) {
  const n = new DataView(octets).getUint32(0, true), B = new Uint8Array(octets), liste = JSON.parse(new TextDecoder().decode(B.subarray(4, 4 + n)));
  let o = 4 + n;
  const lire = (nb, pas) => {
    const t = new Float32Array(nb * pas), N = nb * pas;
    for (let c = 0, k = 0; c < pas; c++) for (let i = c, p = 0; i < N; i += pas, k++) { const z = B[o + k] | B[o + N + k] << 8; p += z >> 1 ^ -(z & 1); t[i] = p; }
    o += N * 2; return t;
  };
  const faire = m => {
    const p = lire(m.p, 3), u = lire(m.p, 2), idx = new Uint16Array(m.i);
    for (let i = 0, max = 0; i < m.i; i++) { const d = B[o + i] | B[o + m.i + i] << 8; idx[i] = max - d; if (!d) max++; }
    o += m.i * 2;
    for (let i = 0; i < p.length; i++) p[i] = p[i] * m.e + m.o[i % 3];
    for (let i = 0; i < u.length; i++) u[i] /= 4095;
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('uv', new THREE.BufferAttribute(u, 2)); g.setIndex(new THREE.BufferAttribute(idx, 1));
    return g;
  };
  return Object.fromEntries(liste.map(m => [m.n, faire(m)]));
}
const teinter = (g, c) => {
  const k = new THREE.Color(c), n = g.attributes.position.count, a = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) k.toArray(a, i * 3);
  g = g.index ? g.toNonIndexed() : g; const m = g.attributes.position.count, b = new Float32Array(m * 3); for (let i = 0; i < m; i++) k.toArray(b, i * 3);
  g.setAttribute('color', new THREE.BufferAttribute(b, 3)); return g;
};
const souder = parts => {
  const g = new THREE.BufferGeometry();
  for (const [k, n] of [['position', 3], ['color', 3]]) {
    const a = new Float32Array(parts.reduce((s, p) => s + p.attributes[k].array.length, 0)); let o = 0;
    for (const p of parts) { a.set(p.attributes[k].array, o); o += p.attributes[k].array.length; }
    g.setAttribute(k, new THREE.BufferAttribute(a, n));
  }
  g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count * 2), 2)); return g;
};
const boite = (l, h, p, x, y, z, c) => teinter(new THREE.BoxGeometry(l, h, p).translate(x, y, z), c);
function palmier() {
  const parts = [], tronc = new THREE.CylinderGeometry(.032, .06, 1.25, 7, 6), p = tronc.attributes.position;
  for (let i = 0; i < p.count; i++) { const y = p.getY(i) + .625; p.setX(i, p.getX(i) + .07 * y * y); p.setY(i, y); }
  parts.push(teinter(tronc, '#8a5648'));
  for (let k = 0; k < 11; k++) {                                         // une palme = une nervure et ses folioles en dents
    const v = [], L = .68 + (k % 3) * .06, chute = .55 + (k % 4) * .28, pt = u => [0, .34 * u - chute * u * u, L * u];
    for (let i = 1; i < 13; i++) for (const s of [-1, 1]) {
      const u = i / 13, w = .19 * Math.sin(Math.PI * Math.min(1, u * .85 + .14)), [, y, z] = pt(u), [, y1, z1] = pt(u + .075);
      v.push(0, y, z, 0, y1, z1, s * w, y1 - w * .5, z1 + w * .55);
    }
    const g = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
    parts.push(teinter(g.rotateY(k * 2.399).translate(.11, 1.25, 0), k % 2 ? '#2f9a78' : '#1f7f69'));
  }
  return souder(parts);
}
const arbre = () => souder([teinter(new THREE.CylinderGeometry(.03, .045, .3, 6).translate(0, .15, 0), '#5e4450'), ...[[0, .5, 0, .27, '#3f9b80'], [.14, .4, .08, .17, '#37897a'], [-.12, .42, -.08, .18, '#4aab85'], [.02, .66, .03, .16, '#6cbd8c']].map(([x, y, z, r, c]) => teinter(new THREE.IcosahedronGeometry(r, 2).translate(x, y, z), c))]);
function grille(n, y) {
  const g = new THREE.PlaneGeometry(X1 - X0, Z1 - Z0, n, n).rotateX(-Math.PI / 2).translate((X0 + X1) / 2, 0, (Z0 + Z1) / 2), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) p.setY(i, y ?? relief(p.getX(i), p.getZ(i)));
  return g;
}
const BORDS = [[X0, Z0, X0, Z1], [X0, Z1, X1, Z1], [X1, Z1, X1, Z0], [X1, Z0, X0, Z0]];
function ruban([xa, za, xb, zb], haut, bas, couleur, n = 140) {
  const v = [];
  const pt = i => { const k = i / n, x = xa + (xb - xa) * k, z = za + (zb - za) * k; return [x, haut(x, z), z, x, bas(x, z), z]; };
  for (let i = 0; i < n; i++) { const [a, b, c, d, e, f] = pt(i), [g, h, j, k, l, m] = pt(i + 1); v.push(a, b, c, d, e, f, g, h, j, d, e, f, k, l, m, g, h, j); }
  return teinter(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(v, 3)), couleur);
}

/* ---------- Toiles : enseignes, nom sur le socle, cartes des sections ---------- */
const toile = (l, h, peindre) => {
  const c = Object.assign(document.createElement('canvas'), { width: l, height: h }); peindre(c.getContext('2d'), l, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
};
const panneau = (texture, l, h, plus = {}) => new THREE.Mesh(new THREE.PlaneGeometry(l, h), new THREE.MeshBasicMaterial({ map: texture, transparent: true, depthWrite: false, side: THREE.DoubleSide, ...plus }));
const GROS = '"Dela Gothic One",sans-serif', TITRE = '"Shrikhand",serif', TEXTE = '"Jost",sans-serif';
const enseigne = (texte, [x, y, z], l, h, couleur) => {
  const p = panneau(toile(512, 128, (c, w, g) => {
    c.font = `400 74px ${GROS}`; c.textAlign = 'center'; c.textBaseline = 'middle';
    const s = Math.min(1, 430 / c.measureText(texte).width); c.translate(w / 2, g / 2 + 4); c.scale(s, s);
    c.shadowColor = couleur; c.shadowBlur = 26; c.fillStyle = couleur; c.fillText(texte, 0, 0); c.shadowBlur = 8; c.fillStyle = '#fffaf0'; c.fillText(texte, 0, 0);
  }), l * 1.25, h * 1.7);
  p.position.set(x, y, z + .03); return p;
};
const lettres = (texte, l) => panneau(toile(2048, 256, (c, w, h) => { c.font = `400 132px ${GROS}`; c.letterSpacing = '30px'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillStyle = '#ffd7c9'; c.fillText(texte, w / 2, h / 2); }), l, l / 8);

const CH = 1000, large = s => s.l > 4 ? 1480 : 1024; // une carte plus large sous les deux bâtiments longs
/* Une carte postale au bord dentelé : la section, puis ce que le bâtiment en raconte */
const carte = s => toile(large(s), CH, (c, l, h) => {
  const m = 40, r = 13;
  c.fillStyle = '#fff4e2'; c.fillRect(r, r, l - 2 * r, h - 2 * r);
  c.globalCompositeOperation = 'destination-out';
  for (const [n, f] of [[Math.round(l / 40), i => [[i, r], [i, h - r]]], [Math.round(h / 40), i => [[r, i], [l - r, i]]]]) for (let i = 0; i <= n; i++) for (const [x, y] of f(r + i * ((n === Math.round(l / 40) ? l : h) - 2 * r) / n)) { c.beginPath(); c.arc(x, y, r * .82, 0, 7); c.fill(); }
  c.globalCompositeOperation = 'source-over';
  c.save(); c.beginPath(); c.rect(m, m, l - 2 * m, h - 2 * m); c.clip();
  const g = c.createLinearGradient(0, 0, 0, h); s.ciel.forEach((q, i) => g.addColorStop(i / (s.ciel.length - 1), q)); c.fillStyle = g; c.fillRect(0, 0, l, h);
  c.fillStyle = s.soleil; c.beginPath(); c.arc(l * .72, h * .44, 250, 0, 7); c.fill();
  // la mer, en bandes
  c.fillStyle = s.mer; c.fillRect(0, h * .58, l, h); c.fillStyle = s.soleil; for (let i = 0; i < 6; i++) { const w = 430 - i * 38; c.fillRect(l * .72 - w / 2, h * (.595 + i * .021), w, 7 - i * .6); }
  c.restore();
  c.textBaseline = 'alphabetic'; c.fillStyle = '#2b0f3a';
  const lignes = s.titre; let t = 230; c.font = `${t}px ${TITRE}`;
  t = Math.min(lignes.length > 1 ? 244 : 300, t * (l - 2 * m - 90) / Math.max(...lignes.map(q => c.measureText(q).width))); c.font = `${t}px ${TITRE}`;
  lignes.forEach((q, i) => c.fillText(q, m + 40, (lignes.length > 1 ? 248 : 320) + i * t * .98));
  const corps = s.l > 4 ? 86 : 65; c.font = `600 ${corps}px ${TEXTE}`; c.fillStyle = s.texte;
  const mots = s.dit.split(' '), rangs = ['']; for (const q of mots) { const e = `${rangs.at(-1)} ${q}`.trim(); if (c.measureText(e).width > l - 2 * m - 88) rangs.push(q); else rangs[rangs.length - 1] = e; }
  rangs.forEach((q, i) => c.fillText(q, m + 44, h - m - 44 - (rangs.length - 1 - i) * corps * 1.14));
});

/* ---------- Ce qui vit sur un bâtiment, comme dans le site : chaque entrée rend son animation ---------- */
const uni = (c, plus = {}) => new THREE.MeshBasicMaterial({ color: c, side: THREE.DoubleSide, ...plus });
const poserA = (dans, g, m, x = 0, y = 0, z = 0) => { const k = new THREE.Mesh(g, m); k.position.set(x, y, z); dans.add(k); return k; };
const VIES = {
  formation(corps) {
    const encre = uni('#2a2445'), aiguilles = [[0, 5, -.555, 0], [-.545, 5, -1.1, -Math.PI / 2]].map(([x, y, z, r]) => {
      const g = new THREE.Group(); g.position.set(x, y, z); g.rotation.y = r; corps.add(g);
      poserA(g, new THREE.CircleGeometry(.4, 40), encre); poserA(g, new THREE.CircleGeometry(.35, 40), uni('#fff0c8'), 0, 0, .006);
      return [[.05, .2, .08], [.034, .3, .12]].map(([l, h, y0], i) => poserA(g, new THREE.PlaneGeometry(l, h).translate(0, y0, 0), encre, 0, 0, .012 + i * .004));
    });
    return () => { const d = new Date(), m = d.getMinutes() / 60, h = (d.getHours() % 12 + m) / 12; for (const [a, b] of aiguilles) { a.rotation.z = -h * 2 * Math.PI; b.rotation.z = -m * 2 * Math.PI; } };
  },
  competences(corps) {
    const N = 26, gerbe = new THREE.InstancedMesh(new THREE.BoxGeometry(.075, .075, .075), uni('#ffd27a'), N), o = new THREE.Object3D(); gerbe.position.set(.15, .98, -1.2); gerbe.frustumCulled = false; corps.add(gerbe);
    return (t, haut) => {
      for (let i = 0; i < N; i++) { const u = (t * 1.3 + i * .137) % 1, a = i * 2.399; o.position.set(Math.cos(a) * u * .75, u * 1.5 - u * u * 1.7, Math.sin(a) * u * .75); o.scale.setScalar(haut * 1.3 * (1 - u)); o.updateMatrix(); gerbe.setMatrixAt(i, o.matrix); }
      gerbe.instanceMatrix.needsUpdate = true;
    };
  },
  opensource(corps) {
    const voyants = ['#ff8a3d', '#5f9dff', '#4fd39a'].map((c, i) => { const k = poserA(corps, new THREE.SphereGeometry(.075, 14, 10), uni(c), (i - 1) * .36, 2.24, 1.46); k.userData.c = new THREE.Color(c); return k; });
    return t => voyants.forEach((v, i) => v.material.color.copy(v.userData.c).multiplyScalar(1.1 + .45 * Math.sin(t * 2.4 + i * 2.09)));
  },
  contact(corps) {
    const ondes = [0, 1, 2].map(() => poserA(corps, new THREE.RingGeometry(.94, 1, 48), uni('#fff0b0', { transparent: true, depthWrite: false }), 1.3, 6.6, -1.05));
    return (t, haut, face) => ondes.forEach((k, i) => { const u = (t * .45 + i / 3) % 1; k.scale.setScalar(.15 + u * 1.5); k.rotation.y = face; k.material.opacity = haut * (1 - u) * .9; });
  },
};

/* ---------- Montage ---------- */
export function monter(el, { calme = false } = {}) {
  el.innerHTML = `<div class="zd"><canvas tabindex="0" aria-label="Maquette de la ville. Flèches gauche et droite pour la tourner."></canvas>
  <nav class="zd-plan" aria-label="Sections du portfolio">${SECTIONS.map(s => `<button type="button" aria-pressed="false">${s.nom}</button>`).join('')}</nav><p class="zd-dit" role="status"></p></div>`;
  const boiteEl = el.querySelector('.zd'), cv = el.querySelector('canvas'), dit = el.querySelector('.zd-dit'), boutons = [...el.querySelectorAll('button')], affiche = el.closest('.affiche');
  const fin = new AbortController(), ecoute = (c, t, f, o) => c.addEventListener(t, f, { signal: fin.signal, ...o });
  let mort = false, moteur = null, boucle = 0;

  (async () => {
    const charge = new THREE.TextureLoader(), noms = ['tower', 'gym', 'square', 'depot', 'school', 'workshop', 'interests', 'post', 'filler'];
    const [bin, ...images] = await Promise.all([
      fetch(ICI + 'maquette.bin').then(r => new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()),
      ...noms.map(n => charge.loadAsync(`${ICI}${n}.webp`)),
      ...[`400 74px ${GROS}`, `80px ${TITRE}`, `600 60px ${TEXTE}`].map(f => document.fonts.load(f, 'Aé').catch(() => 0)),
    ]);
    if (!mort) scene(deplier(bin), Object.fromEntries(noms.map((n, i) => [n, images[i]])));
  })().catch(e => { console.error(e); panne(el); });

  function scene(geos, images) {
    const rendu = moteur = new THREE.WebGLRenderer({ canvas: cv, antialias: true, alpha: true, powerPreference: 'high-performance' });
    rendu.shadowMap.enabled = true; rendu.shadowMap.type = THREE.PCFSoftShadowMap; rendu.shadowMap.autoUpdate = false;
    const S = new THREE.Scene(), vue = new THREE.PerspectiveCamera(24, 1, 1, 300);
    const lampe = new THREE.DirectionalLight('#fff', 1); lampe.castShadow = true; lampe.shadow.mapSize.set(3072, 3072); lampe.shadow.bias = -.0004; lampe.shadow.normalBias = .03; lampe.shadow.radius = 2;
    lampe.target.position.set(-4, 0, .9); lampe.position.copy(SOLEIL).multiplyScalar(60).add(lampe.target.position);
    Object.assign(lampe.shadow.camera, { left: -24, right: 24, top: 20, bottom: -20, near: 10, far: 110 }); S.add(lampe, lampe.target);

    const temps = [], maille = (g, m, o = {}) => { const k = new THREE.Mesh(g, m); k.castShadow = o.ombre !== false; k.receiveShadow = true; (o.dans || S).add(k); return k; };
    for (const n in images) { images[n].colorSpace = THREE.SRGBColorSpace; images[n].flipY = false; images[n].anisotropy = 8; }
    const peinte = matiere(PEINTE, {}, { defines: { COULEURS: 1 } });

    // Terrain, mer, socle
    maille(grille(150), matiere(SOL), { ombre: false });
    for (const [g, c] of [[grille(1, MER), EAU], ...BORDS.slice(0, 2).map((b, i) => [ruban(b, () => MER, (x, z) => Math.min(MER, relief(x, z)), '#fff', 200).translate(i ? 0 : -.01, 0, i ? .01 : 0), COUPE])]) { const m = matiere(c); temps.push(m); maille(g, m, { ombre: false }); }
    maille(souder(BORDS.flatMap(b => [ruban(b, relief, (x, z) => relief(x, z) - .32, '#a86a78'), ruban(b, (x, z) => relief(x, z) - .32, () => BAS + .2, '#4a2f6e'), ruban(b, () => BAS + .2, () => BAS, '#ffd7c9')])), peinte);
    const devant = lettres('ENZO JOLIVET', 13), cote = lettres('ZOCITY', 13);
    devant.position.set(-3, -1.5, Z1 + .02); cote.position.set(X0 - .02, -1.5, -4.7); cote.rotation.y = -Math.PI / 2; S.add(devant, cote);

    // Immeubles de fond : les variantes 10 à 19 sont les symétriques des dix premières
    const miroir = new THREE.Matrix4().set(0, 0, -1, 0, 0, 1, 0, 0, -1, 0, 0, 0, 0, 0, 0, 1);
    for (const [v, x, z, c] of PLAN.fond) {
      const k = maille(geos[`filler${v % 10}`], matiere(CUITE, { carte: images.filler, teinte: new THREE.Color(c) }));
      k.matrixAutoUpdate = false; k.matrix.makeTranslation(x, .01, z).scale(new THREE.Vector3(ECHELLE, ECHELLE, ECHELLE)); if (v > 9) k.matrix.multiply(miroir);
    }
    // Mobilier
    const semer = (g, liste, poser, couleur) => { const k = new THREE.InstancedMesh(g, peinte, liste.length), o = new THREE.Object3D(); liste.forEach((e, i) => { poser(o, e); o.updateMatrix(); k.setMatrixAt(i, o.matrix); if (couleur) k.setColorAt(i, new THREE.Color(couleur(e))); }); k.castShadow = k.receiveShadow = true; k.frustumCulled = false; S.add(k); };
    const plante = (o, [x, z, s, r]) => { o.position.set(x, relief(x, z), z); o.scale.setScalar(s); o.rotation.y = r; };
    semer(palmier(), PLAN.palmiers, plante); semer(arbre(), PLAN.arbres, plante);
    semer(souder([teinter(new THREE.ConeGeometry(.32, .14, 9).translate(0, .32, 0), '#fff'), teinter(new THREE.CylinderGeometry(.01, .01, .4, 4).translate(0, .15, 0), '#fff')]), PLAN.parasols, (o, [x, z, , r]) => { o.position.set(x, relief(x, z), z); o.rotation.set(.14, r, 0); }, e => e[2]);
    semer(souder([teinter(new THREE.CylinderGeometry(.009, .013, .44, 5).translate(0, .22, 0), '#d8cfe6'), teinter(new THREE.SphereGeometry(.032, 6, 5).translate(0, .45, 0), new THREE.Color(6, 4.4, 2.6))]), PLAN.lampes, (o, [x, z]) => o.position.set(x, 0, z));
    const ponton = maille(souder([...Array.from({ length: 28 }, (_, i) => boite(.17, .04, .55, -5.2 + i * .197, 0, 0, i % 3 ? '#b5694e' : '#a05a45')), ...Array.from({ length: 12 }, (_, i) => boite(.05, .6, .05, -.4 - (i >> 1) * .92, -.3, i % 2 ? .24 : -.24, '#6b4038'))]), peinte);
    ponton.position.set(-7.6, .03, 7.6); ponton.rotation.y = Math.PI / 4;
    const tri = (...p) => teinter(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(p, 3)), '#fff3e6');
    const voilier = souder([teinter(new THREE.ConeGeometry(.2, .95, 4, 1).rotateZ(-Math.PI / 2).scale(1, .55, 1).translate(.1, .05, 0), '#ff7a59'), tri(-.04, .14, 0, -.5, .15, .1, -.04, 1.35, 0), tri(.03, .14, 0, .5, .15, .08, .03, 1.15, 0)]);
    const voiliers = [[-15.4, 7.2, 1.35, .5], [-12.3, 10.3, 1.1, 2.3]].map(([x, z, s, r]) => { const k = maille(voilier, peinte, { ombre: false }); k.position.set(x, MER + .03, z); k.scale.setScalar(s); k.rotation.y = r; return k; });
    // La grue du terrain à construire
    maille(souder([boite(2.8, .04, 2.8, 0, .02, 0, '#8a6a5c'), boite(.1, 2.7, .1, .5, 1.35, -.5, '#f2b632'), boite(2.5, .07, .07, -.05, 2.7, -.5, '#f2b632'), boite(.24, .16, .14, 1.12, 2.62, -.5, '#4c4a66'), boite(.012, 1, .012, -1.15, 2.2, -.5, '#2a2445')]), peinte).position.set(-1.55, .02, -6.45);

    // Les huit lieux
    const lueur = toile(256, 256, (c, l) => { c.shadowColor = '#ffb45c'; c.shadowBlur = 44; c.fillStyle = '#ffb45c'; for (let i = 0; i < 2; i++) c.fillRect(64, 64, l - 128, l - 128); c.shadowBlur = 0;
      const g = c.createRadialGradient(l / 2, l / 2, 4, l / 2, l / 2, 84); g.addColorStop(0, '#fff0c0'); g.addColorStop(.3, '#ff9a5a'); g.addColorStop(.75, '#a02a68'); g.addColorStop(1, '#4a1450'); c.fillStyle = g; c.fillRect(66, 66, l - 132, l - 132); });
    const lieux = SECTIONS.map(s => {
      const g = new THREE.Group(), corps = new THREE.Group(), k = maille(geos[s.modele], matiere(CUITE, { carte: images[s.modele] }), { dans: corps });
      corps.scale.setScalar(ECHELLE); g.position.set(s.x, .015, s.z); if (s.modele === 'gym') k.position.z = -.21;
      for (const e of s.enseignes || []) corps.add(enseigne(...e));
      const trappe = panneau(lueur, s.l * 2, s.p * 2, { opacity: 0 }); trappe.rotation.x = -Math.PI / 2; trappe.position.y = .012;
      const papier = new THREE.Mesh(new THREE.PlaneGeometry(large(s) / CH, 1).translate(0, .5, 0), new THREE.MeshBasicMaterial({ map: carte(s), alphaTest: .5, side: THREE.DoubleSide })); papier.scale.setScalar(3.16); papier.visible = false;
      g.add(corps, trappe, papier); S.add(g);
      return { ...s, g, corps, k, trappe, papier, vivre: VIES[s.id]?.(corps), haut: 0, cible: 0, elan: 0, vif: 0 };
    });

    /* --- Caméra : la maquette entière, ou un lieu soulevé --- */
    let L = 1, H = 1, bas = 0, debout = false, tour = -.5, tourVu = tour, vitesse = 0, choisi = null, axe = 0, publie = false, sale = true, avant = 0, tire = null, survole = null, indice = !calme;
    const vise = new THREE.Vector3(-4, -.6, .6), but = new THREE.Vector3(), rayon = new THREE.Raycaster(), souris = new THREE.Vector2();
    let recul = 80, plongee = .5;
    const tailler = () => {
      L = boiteEl.clientWidth; H = boiteEl.clientHeight; debout = L < H; publie = debout && L >= 900; bas = publie ? 0 : el.querySelector('.zd-plan').offsetHeight; if (!L || !H) return;
      rendu.setPixelRatio(Math.min(devicePixelRatio, 2)); rendu.setSize(L, H, false); vue.aspect = L / H; sale = true;
      reperer(1);
    };
    const HAUT = 3.3, TOUR = .5;
    /* Où regarder : distance pour que l'objet tienne dans la partie libre de la feuille, sous le titre et au-dessus du plan */
    function reperer(k) {
      const libre = H - bas, c = choisi, demi = Math.tan(vue.fov * Math.PI / 360);
      let hv, lv, y;
      if (c) { const h = Math.min(c.h, 3.9); hv = (HAUT + h + 1.6) * (publie ? 1.3 : 1); lv = debout ? Math.max(4.25, c.l + .6) : 4.25; y = (HAUT + h) / 2 + .1; but.set(c.x, y, c.z); }
      else { hv = debout ? 23 : 20.5; lv = debout ? 23.5 : 38; but.set(debout ? -3.4 : -4, debout ? -1 : -.4, .9); }
      const prise = c ? .97 : debout ? .84 : .9, d = Math.max(hv / (2 * demi) * H / (libre * prise), lv / (2 * demi * vue.aspect));
      const p = c ? .2 : debout ? .74 : .48;
      recul += (d - recul) * k; plongee += (p - plongee) * k; vise.lerp(but, k);
      // le centre de l'image descend sous le titre : la mise au point suit la zone libre
      const dy = bas / 2 - (c ? publie ? libre * .1 : 0 : libre * (debout ? .115 : .09)); vue.setViewOffset(L, H, 0, dy, L, H);
      return Math.abs(d - recul) + vise.distanceTo(but) * 5;
    }
    const placer = () => { vue.position.set(vise.x + Math.sin(tourVu) * Math.cos(plongee) * recul, vise.y + Math.sin(plongee) * recul, vise.z + Math.cos(tourVu) * Math.cos(plongee) * recul); vue.lookAt(vise); vue.updateMatrixWorld(); };

    function choisir(c, rapide) {
      indice = false;
      if (choisi === c) c = null;
      choisi = c; for (const l of lieux) l.cible = l === c ? 1 : 0;
      boutons.forEach((b, i) => b.setAttribute('aria-pressed', lieux[i] === c));
      affiche?.classList.toggle('zd-ouvert', !!c);
      dit.textContent = c ? `${c.nom}. ${c.dit}` : '';
      if (c) { const face = Math.atan2(vue.position.x - vise.x, vue.position.z - vise.z), a = c.azimut; tour = face + THREE.MathUtils.euclideanModulo(a - face + Math.PI, 2 * Math.PI) - Math.PI; tourVu = face; axe = tour; }
      if (rapide || calme) { for (const l of lieux) l.haut = l.cible; tourVu = tour; reperer(1); }
      sale = true; relancer();
    }

    function image(t) {
      boucle = 0; if (mort || !L) return;
      const dt = Math.min(.05, (t - avant) / 1000 || .016); avant = t;
      let bouge = false, ombres = sale;
      const ressort = Math.min(1, dt * 5.2);
      if (!tire) { if (Math.abs(vitesse) > .0004) { tour += vitesse; vitesse *= Math.exp(-dt * 4.2); bouge = true; } }
      // un lieu ouvert se regarde de face : au-delà, ses voisins cacheraient la carte
      if (choisi && !tire) { const e = borne(tour, axe - TOUR, axe + TOUR) - tour; if (e) { tour += e * Math.min(1, dt * 9); vitesse = 0; if (Math.abs(e) > .0004) bouge = true; } }
      const da = tour - tourVu; tourVu += da * Math.min(1, dt * 14); if (Math.abs(da) > .0004) bouge = true;
      if (reperer(calme ? 1 : ressort) > .02) bouge = true;
      placer();
      lieux.forEach((l, i) => {
        const vers = l.tenu ?? (l.cible || (indice && l.id === (debout ? 'gymzo' : 'contact') ? debout ? .3 : .16 : l === survole && !choisi ? .05 : 0));
        if (calme) l.haut = vers; else { l.elan += ((vers - l.haut) * 95 - l.elan * 13) * dt; l.haut += l.elan * dt; }
        if (Math.abs(vers - l.haut) + Math.abs(l.elan) > .0008) { bouge = ombres = true; }
        const h = Math.max(0, l.haut), flotte = l.cible && !calme ? Math.sin(t / 900) * .035 * Math.min(1, h) : 0;
        l.corps.position.y = h * (HAUT + .12) + flotte; l.corps.rotation.z = -l.elan * .012;
        const vif = l === survole && !tire ? 1 : 0; if (Math.abs(vif - l.vif) > .01) { l.vif += (vif - l.vif) * Math.min(1, dt * 12); bouge = true; } l.k.material.uniforms.survol.value = l.vif;
        l.trappe.material.opacity = lisse(h, .01, .12); l.papier.visible = h > .1;
        if (l.papier.visible) { l.papier.position.y = Math.min(1, h) * HAUT - 3.24; l.papier.rotation.y = tourVu; }
        l.vivre?.(calme ? .4 : t / 1000, Math.min(1, h), tourVu);
      });
      if (!calme) { for (const m of temps) m.uniforms.temps.value = t / 1000; voiliers.forEach((v, i) => { v.rotation.z = Math.sin(t / 900 + i * 2) * .05; v.rotation.x = Math.sin(t / 1300 + i) * .04; }); }
      if (ombres) rendu.shadowMap.needsUpdate = true;
      rendu.render(S, vue); sale = false;
      const visible = affiche?.classList.contains('en-scene') ?? true;
      if (visible && (bouge || tire || !calme)) relancer();
    }
    const relancer = () => { if (!boucle && !mort) boucle = requestAnimationFrame(image); };

    /* --- Gestes --- */
    const sous = e => { const r = cv.getBoundingClientRect(); souris.set((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2); rayon.setFromCamera(souris, vue); const t = rayon.intersectObjects(lieux.flatMap(l => l.papier.visible ? [l.k, l.papier] : [l.k]), false)[0]; return t ? lieux.find(l => l.k === t.object || l.papier === t.object) : null; };
    ecoute(cv, 'pointerdown', e => { if (e.button) return; vitesse = 0; tire = { id: e.pointerId, x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, lieu: sous(e), sens: null, souris: e.pointerType === 'mouse' }; relancer(); });
    ecoute(window, 'pointermove', e => {
      if (!tire) { if (e.pointerType === 'mouse' && e.target === cv) { const l = sous(e); if (l !== survole) { survole = l; cv.style.cursor = l ? 'pointer' : ''; relancer(); } } else if (survole) { survole = null; relancer(); } return; }
      if (e.pointerId !== tire.id) return;
      const dx = e.clientX - tire.x0, dy = tire.y0 - e.clientY;
      if (!tire.sens && Math.hypot(dx, dy) > 7) { tire.sens = tire.lieu && tire.souris && Math.abs(dy) > Math.abs(dx) ? 'lever' : 'tourner'; if (tire.sens === 'lever') { indice = false; cv.style.cursor = 'grabbing'; } try { cv.setPointerCapture(e.pointerId); } catch {} }
      if (tire.sens === 'tourner') { const libre = choisi ? Math.max(.12, 1 - Math.max(0, Math.abs(tour - axe) - TOUR * .6) / (TOUR * .8)) : 1, p = (e.clientX - tire.x) * (choisi ? .004 * libre : 4.4 / Math.max(L, 700)); tour -= p; vitesse = -p * .7; }
      if (tire.sens === 'lever') tire.lieu.tenu = borne(tire.lieu.cible + dy / (H * .3), 0, 1.05);
      tire.x = e.clientX; relancer();
    });
    const lacher = e => {
      if (!tire || e.pointerId !== tire.id) return; const { lieu, sens } = tire; tire = null; cv.style.cursor = '';
      if (e.type === 'pointercancel') { if (lieu) lieu.tenu = undefined; return; }
      if (sens === 'lever') { const ouvre = lieu.tenu > (lieu.cible ? .7 : .22); lieu.tenu = undefined; if (ouvre !== !!lieu.cible) choisir(lieu); else relancer(); }
      else if (!sens) { if (lieu) choisir(lieu); else if (choisi) choisir(null); }
    };
    ecoute(window, 'pointerup', lacher); ecoute(window, 'pointercancel', lacher);
    ecoute(cv, 'keydown', e => { const p = { ArrowLeft: -.35, ArrowRight: .35 }[e.key]; if (p) { e.preventDefault(); tour += p; relancer(); } });
    ecoute(boiteEl, 'keydown', e => { if (e.key === 'Escape' && choisi) { e.stopPropagation(); choisir(null); } });
    boutons.forEach((b, i) => { ecoute(b, 'click', () => choisir(lieux[i])); ecoute(b, 'pointerenter', () => { survole = lieux[i]; relancer(); }); ecoute(b, 'pointerleave', () => { survole = null; relancer(); }); });

    const taille = new ResizeObserver(() => { tailler(); relancer(); }); taille.observe(boiteEl);
    const vu = new MutationObserver(relancer); if (affiche) vu.observe(affiche, { attributes: true, attributeFilter: ['class'] });
    tailler(); if (publie) choisir(lieux[1], true); placer(); rendu.shadowMap.needsUpdate = true; rendu.render(S, vue); el.classList.add('pret'); relancer();
    ecoute(fin.signal, 'abort', () => { taille.disconnect(); vu.disconnect(); S.traverse(o => { o.geometry?.dispose(); const m = o.material; if (m) { m.map?.dispose(); m.dispose(); } }); for (const n in images) images[n].dispose(); lampe.shadow.map?.dispose(); }, { signal: undefined });
  }
  return { detruire() { mort = true; cancelAnimationFrame(boucle); fin.abort(); moteur?.dispose(); moteur?.forceContextLoss(); el.innerHTML = ''; } };
}
