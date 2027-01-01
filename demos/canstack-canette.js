/* Le volume d'une canette, tourné autour de Y : soit l'étiquette (u en face à +Z), soit le métal, couvercle et fond,
   qui prennent leur image dans la dernière colonne de la planche d'étiquettes. R rayon, h demi-hauteur, col rétreint. */
import * as T from '../lib/three.module.min.js';

export function maillage(R, h, col, metal, tours = 28) {
  const n = R * col, b = -h, c = h - R * .6, imprime = [[R, b + R * .32], [R, c]];
  for (let i = 1; i <= 6; i++) { const t = i / 6, s = t * t * (3 - 2 * t); imprime.push([R + (n - R) * s, c + R * .42 * t]); }
  const formes = metal
    ? [[[0, b + R * .26], [R * .6, b + R * .16], [R * .76, b], [R * .84, b + R * .03], [R * .95, b + R * .16], [R, b + R * .32]],
      [[n, h - R * .18], [n + R * .06, h - R * .12], [n + R * .06, h - R * .02], [n + R * .02, h], [n - R * .04, h - R * .02], [n - R * .08, h - R * .2], [n - R * .14, h - R * .14], [0, h - R * .13]]]
    : [imprime];
  const g = formes.map((f, k) => {
    const l = new T.LatheGeometry(f.map(p => new T.Vector2(...p)), tours, Math.PI), uv = l.attributes.uv, p = l.attributes.position;
    let long = 0; const v = f.map((q, i) => long += i ? Math.hypot(q[0] - f[i - 1][0], q[1] - f[i - 1][1]) : 0);
    for (let i = 0; i < uv.count; i++) {
      if (metal) { const r = (k ? n + R * .06 : R) * 2.12; uv.setXY(i, (2112 + 256 * (.5 + p.getX(i) / r)) / 2368, (k ? 2 : 1) / 3 + (.5 - p.getZ(i) / r) / 3); }
      else uv.setY(i, v[i % f.length] / long);
    }
    return l;
  });
  if (g.length < 2) return g[0];
  const [a, d] = g, u = new T.BufferGeometry(), N = a.attributes.position.count;
  for (const k of ['position', 'normal', 'uv']) { const x = a.attributes[k], y = d.attributes[k], t = new Float32Array(x.array.length + y.array.length); t.set(x.array); t.set(y.array, x.array.length); u.setAttribute(k, new T.BufferAttribute(t, x.itemSize)); }
  u.setIndex([...a.index.array, ...[...d.index.array].map(i => i + N)]);
  return u;
}
