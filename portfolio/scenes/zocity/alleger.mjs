// Allège les neuf modèles de public/city pour la maquette de l'affiche 3 : points soudés, triangles simplifiés,
// normales retirées (la lumière est dans la texture), tout en entiers dans un seul fichier compressé.
// node alleger.mjs <dossier de sortie> [erreur de simplification] [taille des textures]
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import fs from 'node:fs';
import zlib from 'node:zlib';
const racine = fileURLToPath(new URL('../../../', import.meta.url)), require = createRequire(racine + 'package.json');
const { NodeIO } = require('@gltf-transform/core'), { ALL_EXTENSIONS } = require('@gltf-transform/extensions');
const { MeshoptDecoder, MeshoptSimplifier } = require('meshoptimizer'), sharp = require('sharp');
const [, , sortie, erreur = '.0015', cote = '1024'] = process.argv;
const NOMS = ['tower', 'gym', 'square', 'depot', 'school', 'workshop', 'interests', 'post', 'filler'];
// Les deux plus grandes images du lot : façades en aplats, qui supportent une compression plus forte
const QUALITE = { tower: 46, filler: 46 };
await MeshoptDecoder.ready; await MeshoptSimplifier.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const mailles = [], corps = [];

/* Écarts entre valeurs voisines, puis octets faibles et octets forts séparés : gzip y trouve beaucoup plus de répétitions */
const ecarts = (t, pas) => {
  const n = t.length, bas = new Uint8Array(n), haut = new Uint8Array(n);
  for (let c = 0, k = 0; c < pas; c++) for (let i = c, p = 0; i < n; i += pas, k++) { const d = (t[i] - p) << 16 >> 16, z = (d << 1 ^ d >> 31) & 65535; p = t[i]; bas[k] = z & 255; haut[k] = z >> 8; }
  return [bas, haut];
};

for (const nom of NOMS) {
  const doc = await io.read(`${racine}public/city/${nom}.glb`);
  const tex = doc.getRoot().listTextures()[0];
  await sharp(Buffer.from(tex.getImage())).resize(+cote).webp({ quality: QUALITE[nom] ?? 74, effort: 6, smartSubsample: true }).toFile(`${sortie}/${nom}.webp`);
  const noeuds = doc.getRoot().listNodes().filter(n => n.getMesh());
  for (const n of noeuds) {
    const num = /filler_(\d+)/.exec(n.getName() || '')?.[1];
    if (num > 9) continue;                                     // les copies symétriques se refont en posant la maquette
    const p = n.getMesh().listPrimitives()[0], M = n.getWorldMatrix(), P = p.getAttribute('POSITION'), T = p.getAttribute('TEXCOORD_0'), I = p.getIndices();
    const nb = P.getCount(), pos = new Float32Array(nb * 3), uv = new Float32Array(nb * 2), v = [], w = [];
    for (let i = 0; i < nb; i++) {
      P.getElement(i, v); T.getElement(i, w);
      for (let k = 0; k < 3; k++) pos[i * 3 + k] = M[k] * v[0] + M[4 + k] * v[1] + M[8 + k] * v[2] + M[12 + k];
      uv.set(w, i * 2);
    }
    // 1. souder : même place au 2/1000 d'unité et même point d'atlas
    const cle = new Map(), vers = new Uint32Array(nb), sp = [], su = [];
    for (let i = 0; i < nb; i++) {
      const c = [...pos.subarray(i * 3, i * 3 + 3)].map(x => Math.round(x * 500)).join() + ',' + [...uv.subarray(i * 2, i * 2 + 2)].map(x => Math.round(x * 2047)).join();
      if (!cle.has(c)) { cle.set(c, sp.length / 3); sp.push(...pos.subarray(i * 3, i * 3 + 3)); su.push(...uv.subarray(i * 2, i * 2 + 2)); }
      vers[i] = cle.get(c);
    }
    let idx = Uint32Array.from(I.getArray(), i => vers[i]); const avant = idx.length / 3;
    // 2. simplifier, puis renuméroter les points dans l'ordre des triangles
    [idx] = MeshoptSimplifier.simplifyWithAttributes(idx, new Float32Array(sp), 3, new Float32Array(su), 2, [1.5, 1.5], null, 0, +erreur, ['Permissive', 'Prune']);
    const ordre = new Map(), ip = [], iu = [], ii = [];
    let mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9];
    for (const i of idx) for (let k = 0; k < 3; k++) { mn[k] = Math.min(mn[k], sp[i * 3 + k]); mx[k] = Math.max(mx[k], sp[i * 3 + k]); }
    const ech = Math.max(...mx.map((x, k) => x - mn[k])) / 4095;
    for (const i of idx) {
      if (!ordre.has(i)) { ordre.set(i, ordre.size); for (let k = 0; k < 3; k++) ip.push(Math.round((sp[i * 3 + k] - mn[k]) / ech)); iu.push(Math.round(su[i * 2] * 4095), Math.round(su[i * 2 + 1] * 4095)); }
      ii.push(ordre.get(i));
    }
    // un indice s'écrit comme la distance au plus grand déjà vu : presque toujours un petit nombre
    let max = 0; const di = ii.map(i => { const d = max - i; if (i === max) max++; return d; });
    const b = Buffer.concat([...ecarts(ip, 3), ...ecarts(iu, 2), ...[0, 8].map(s => Uint8Array.from(di, d => d >> s & 255))]);
    mailles.push({ n: nom + (num ?? ''), p: ordre.size, i: ii.length, e: +ech.toPrecision(6), o: mn.map(x => +x.toFixed(4)) }); corps.push(b);
    console.log(nom, num ?? '', `${avant} → ${ii.length / 3} triangles, ${ordre.size} points`);
  }
}
const tete = Buffer.from(JSON.stringify(mailles)), t4 = Buffer.alloc(4); t4.writeUInt32LE(tete.length);
fs.writeFileSync(`${sortie}/maquette.bin`, zlib.gzipSync(Buffer.concat([t4, tete, ...corps]), { level: 9 }));
let total = 0; for (const f of [...NOMS.map(n => n + '.webp'), 'maquette.bin']) { const o = fs.statSync(`${sortie}/${f}`).size; total += o; console.log(f, o); }
console.log('total', total);
