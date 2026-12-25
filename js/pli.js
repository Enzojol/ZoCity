/* La trajectoire des dalles vue de dessus, paramétrée par sa longueur : plate au centre, elle plonge vers le fond,
   revient de face, puis tourne vers le spectateur. Une dalle garde sa longueur : elle se plie, elle ne s'étire pas.
   Unité : la hauteur d'une dalle. x à droite, z vers la caméra. */
export const DALLE = { l: .375, h: .5, e: .028, r: .012, b: .004 };
export const RECUL = 1.75;                                    /* distance de la caméra à la dalle du centre */
export const LARGE = { recul: .95, a: [.40, .72, .90, 1.24], tour: 1.6, b: [1.26, 1.74], rangs: [0, 1.36, 2.24, 3.12, 4.0, 4.88], foc: 1.02 };
export const HAUT = { recul: .95, a: [.39, .60, .72, .98], tour: 1.6, b: [1, 1.4], rangs: [0, .98, 1.83, 2.68, 3.53, 4.38], foc: .8 };

const doux = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * t * (t * (6 * t - 15) + 10); };
export const POINTS = 2048, LONG = 5.6;                       /* la table lue par le nuanceur : x, z, angle */

export function tracer(p) {
  const table = new Float32Array(POINTS * 4), pas = LONG / (POINTS - 1), F = 4; let x = 0, z = 0;
  const angle = s => p.tour * doux(...p.b, s) - p.recul * (doux(p.a[0], p.a[1], s) - doux(p.a[2], p.a[3], s));
  for (let i = 0; i < POINTS; i++) {
    table.set([x, z, angle(i * pas), 0], i * 4);
    for (let k = 0; k < F; k++) { const t = angle((i + (k + .5) / F) * pas); x += Math.cos(t) * pas / F; z += Math.sin(t) * pas / F; }
  }
  /* Rang (0 au centre, ±1, ±2…) vers longueur, sans rupture de vitesse ; symétrique autour du centre */
  const r = p.rangs, der = i => i ? i < r.length - 1 ? (r[i + 1] - r[i - 1]) / 2 : r[i] - r[i - 1] : r[1];
  const rang = d => { const a = Math.min(Math.abs(d), r.length - 1.001), i = Math.floor(a), t = a - i, t2 = t * t, t3 = t2 * t;
    return Math.sign(d) * ((2 * t3 - 3 * t2 + 1) * r[i] + (t3 - 2 * t2 + t) * der(i) + (3 * t2 - 2 * t3) * r[i + 1] + (t3 - t2) * der(i + 1)); };
  /* Place et angle au point s ; la moitié gauche est le miroir de la droite */
  const en = s => { const g = s < 0 ? -1 : 1, k = Math.min(Math.abs(s) / pas, POINTS - 1.001), i = Math.floor(k) * 4, f = k - Math.floor(k), v = n => table[i + n] + (table[i + 4 + n] - table[i + n]) * f; return [g * v(0), v(1), g * v(2)]; };
  return { table, rang, en };
}

/* Une dalle : sa place sur le pli (s), et le plan dans lequel elle se redresse (x, z, angle) selon plat, de 0 à 1.
   Le même calcul est fait dans le nuanceur de sommets. */
export function point(pli, d, a) {
  const [x, z, t] = pli.en(d.s + a), f = d.plat, c = Math.cos(d.t), n = Math.sin(d.t);
  return [x + (d.x + c * a - x) * f, z + (d.z + n * a - z) * f, Math.atan2(Math.sin(t) + (n - Math.sin(t)) * f, Math.cos(t) + (c - Math.cos(t)) * f)];
}
