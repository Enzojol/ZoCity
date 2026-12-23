/* Le maillage d'une dalle, commun à toutes : face avant, dos, tranches et biseaux. Il est écrit dans un repère replié sur lui-même
   (fraction de la demi-taille, plus un décalage), pour changer de taille à l'ouverture sans déformer les angles.
   Sommet : ka, kb, da, db, c, puis la normale dans la dalle, puis la sorte (0 face, 1 tranche, 2 dos). */
import { DALLE } from './pli.js';

export function maillage(colonnes = 48, rangees = 8, coin = 4) {
  const { r, b, e } = DALLE, v = [], tri = []; let n = 0;
  const sommet = (...x) => { v.push(...x); return n++; };
  const mur = (A, B) => { for (let i = 0; i + 1 < A.length; i++) tri.push(A[i], A[i + 1], B[i], B[i], A[i + 1], B[i + 1]); };

  /* Colonnes d'une face : les arrondis de gauche, le plat, les arrondis de droite */
  const col = []; const q = Math.PI / 2;
  for (let i = 0; i <= coin; i++) col.push([-1, -Math.cos(i / coin * q), Math.sin(i / coin * q)]);
  for (let i = 1; i < colonnes; i++) col.push([-1 + 2 * i / colonnes, 0, 1]);
  for (let i = coin; i >= 0; i--) col.push([1, Math.cos(i / coin * q), Math.sin(i / coin * q)]);
  for (const [c, nz, sorte] of [[e / 2, 1, 0], [-e / 2, -1, 2]]) {
    let avant = null;
    for (const [ka, x, y] of col) {
      const ligne = []; for (let j = 0; j <= rangees; j++) { const t = -1 + 2 * j / rangees; ligne.push(sommet(ka, t, x * (r - b), t * y * (r - b), c, 0, 0, nz, sorte)); }
      if (avant) mur(avant, ligne); avant = ligne;
    }
  }

  /* Le tour : chaque point du contour porte un profil biseau, tranche, biseau, aux arêtes polies */
  const tour = [];
  for (let i = 0; i <= colonnes; i++) tour.push([-1 + 2 * i / colonnes, 1, 0, 1]);
  for (let i = 1; i < coin; i++) tour.push([1, 1, Math.sin(i / coin * q), Math.cos(i / coin * q)]);
  for (let i = 0; i <= rangees; i++) tour.push([1, 1 - 2 * i / rangees, 1, 0]);
  for (let i = 1; i < coin; i++) tour.push([1, -1, Math.cos(i / coin * q), -Math.sin(i / coin * q)]);
  for (let i = 0; i <= colonnes; i++) tour.push([1 - 2 * i / colonnes, -1, 0, -1]);
  for (let i = 1; i < coin; i++) tour.push([-1, -1, -Math.sin(i / coin * q), -Math.cos(i / coin * q)]);
  for (let i = 0; i <= rangees; i++) tour.push([-1, -1 + 2 * i / rangees, -1, 0]);
  for (let i = 1; i < coin; i++) tour.push([-1, 1, -Math.cos(i / coin * q), Math.sin(i / coin * q)]);
  tour.push(tour[0]);
  const profil = [[r - b, e / 2, .38, .925], [r, e / 2 - b, .925, .38], [r, e / 2 - b, 1, 0], [r, -e / 2 + b, 1, 0], [r, -e / 2 + b, .925, -.38], [r - b, -e / 2, .38, -.925]];
  const anneaux = profil.map(([p, c, nr, nz]) => tour.map(([ka, kb, x, y]) => sommet(ka, kb, x * p, y * p, c, x * nr, y * nr, nz, 1)));
  for (const i of [0, 2, 4]) mur(anneaux[i], anneaux[i + 1]);
  return { sommets: new Float32Array(v), triangles: new Uint16Array(tri), pas: 9 };
}
