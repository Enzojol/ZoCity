/* La lumière de la salle, d'abord calculée sur place puis lue dans ses images, et les bas-reliefs.
   La salle est un profil extrudé (sol, gorge arrondie, mur) ; u suit la largeur, v la longueur du profil. */

const image = src => new Promise((ok, non) => { const m = new Image(); m.onload = () => ok(m); m.onerror = non; m.src = src; });
const demis = async (src, l, h) => { const r = await fetch(src); if (!r.ok) throw Error(src); const d = new Uint16Array(await r.arrayBuffer()); if (d.length !== l * h * 4) throw Error(src); return { l, h, d }; };

/* ---------- En attendant les images de la salle, ou si elles manquent ---------- */
const demi = x => { if (x < 6.1e-5) return Math.round(x * 16777216); const e = Math.floor(Math.log2(x)); return ((e + 15) << 10) + Math.min(1023, Math.round((x / 2 ** e - 1) * 1024)); };
const champ = (l, h, f) => { const d = new Uint16Array(l * h * 4); for (let j = 0; j < h; j++) for (let i = 0; i < l; i++) f((i + .5) / l, (j + .5) / h).forEach((x, k) => d[(j * l + i) * 4 + k] = demi(Math.max(0, x))); return { l, h, d }; };
const toile = (l, h, f) => { const c = Object.assign(document.createElement('canvas'), { width: l, height: h }), x = c.getContext('2d'), m = x.createImageData(l, h); for (let j = 0; j < h; j++) for (let i = 0; i < l; i++) { m.data.set(f(i / l, j / h), (j * l + i) * 4); m.data[(j * l + i) * 4 + 3] = 255; } x.putImageData(m, 0, 0); return c; };
const pas = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
const lieu = (u, v) => { const x = u * 6.4 - 3.2, s = v * 5.855; if (s < 2.6) return [x, -.57, 1.6 - s, 0, 1]; if (s < 3.3854) { const a = (s - 2.6) * 2; return [x, -.07 - .5 * Math.cos(a), -1 - .5 * Math.sin(a), Math.sin(a), Math.cos(a)]; } return [x, s - 3.4554, -1.5, 1, 0]; };
const secours = {
  lumiere: () => champ(128, 96, (u, v) => { const [x, y, z, nz, ny] = lieu(u, v), c = .92 - .08 * Math.abs(x + .6) / 3 + .04 * ny * pas(-1.4, 1.5, z) - .05 * nz * pas(.2, 2.2, y), d = Math.max(0, .62 * ny + .56 * nz) * (.95 - .15 * (x + 1) / 3); return [c * .985, c * .995, c * 1.02, d]; }),
  soleil: () => toile(256, 192, (u, v) => { const [x, y, z] = lieu(u, v), k = (3 - z) / .56, a = x - .55 * k, b = y + .62 * k, m = Math.max(...[-4.1, -3.2, -2.3].map(c => pas(c - .5, c - .34, a) * pas(c + .5, c + .34, a))) * pas(1.2, 1.5, b) * pas(6, 5.6, b) * (1 - .8 * pas(.16, .02, Math.abs(b - 3.4))); const g = 60 + 180 * m; return [g, g, g]; }),
  grain: () => { let g = 7; const r = () => (g = g * 16807 % 2147483647) / 2147483647; return toile(256, 256, () => [118 + r() * 20, 118 + r() * 20, 120 + r() * 16]); },
  ciel: () => champ(64, 32, (u, v) => { const y = Math.sin((v - .5) * Math.PI), c = .55 + .2 * pas(-.3, .8, y); return [c, c, c * 1.02, 1]; }),
};

export async function eclairer(rendu, fait) {
  const poser = (nom, x) => { rendu.salle(nom, x); fait(); };
  for (const nom of Object.keys(secours)) rendu.salle(nom, secours[nom]());
  await Promise.allSettled([
    demis('img/salle/lumiere.bin', 256, 192).then(x => poser('lumiere', x)), demis('img/salle/ciel.bin', 128, 64).then(x => poser('ciel', x)),
    image('img/salle/soleil.webp').then(x => poser('soleil', x)), image('img/salle/grain.webp').then(x => poser('grain', x)),
  ]);
}

/* ---------- Bas-reliefs. Une dalle dont l'image manque reste un bloc de plâtre lisse ---------- */
export async function sculpter(rendu, i, p) {
  const [l, h] = rendu.relief, peindre = m => { const c = Object.assign(document.createElement('canvas'), { width: l, height: h }); c.getContext('2d').drawImage(m, 0, 0, l, h); return c; };
  const [a, b] = await Promise.all([image(`img/platre/${p.id}.webp`), image(`img/relief/${p.id}.webp`)]); rendu.platre(i, peindre(a), peindre(b));
}
