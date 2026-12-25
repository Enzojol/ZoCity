/* Les textes gravés dans le verre : le nom et la phrase en haut, la technique en bas. Dessinés à la taille exacte de la dalle à l'écran. */
const VOIX = '"Instrument Sans",system-ui,sans-serif';

/* l : largeur de la dalle du centre en pixels de page ; ech : pixels de texture par pixel de page */
export function graver(p, l, ech) {
  const c = Object.assign(document.createElement('canvas'), { width: Math.round(l * ech / 4) * 4, height: Math.round(l * ech / 3) * 4 }), g = c.getContext('2d');
  g.fillStyle = '#000'; g.fillRect(0, 0, c.width, c.height); g.fillStyle = '#fff'; g.scale(c.width / l, c.width / l); g.textBaseline = 'alphabetic';
  const h = l / .75, m = Math.round(Math.max(l < 230 ? 11 : 14, l * .062)), petite = l < 230, gros = Math.max(petite ? 17 : 19, l * .064), corps = Math.max(petite ? 12.5 : 14.5, l * .041);
  /* Un dernier mot très court ne reste pas seul sur sa ligne */
  const lignes = (t, large) => { const r = ['']; for (const mot of t.replace(/ (?=\S{1,3}$)/, '\u00a0').split(' ')) { const e = (r.at(-1) + ' ' + mot).trim(); if (g.measureText(e).width > large && r.at(-1)) r.push(mot); else r[r.length - 1] = e; } return r; };
  g.font = `600 ${gros}px ${VOIX}`; g.letterSpacing = `${-gros * .025}px`; let y = m + gros * .76; g.fillText(p.n, m - gros * .04, y);
  g.font = `500 ${corps}px ${VOIX}`; g.letterSpacing = `${-corps * .005}px`; y += corps * 1.42; for (const t of lignes(p.k, l * (petite ? .86 : .82))) { g.fillText(t, m, y); y += corps * 1.28; }
  /* Une petite dalle ne porte que son nom et sa phrase ; la technique se lit dans la page */
  if (petite) return c;
  const bas = lignes(p.tech, l * .82); bas.reverse().forEach((t, i) => g.fillText(t, m, h - m - i * corps * 1.28));
  return c;
}

/* L'encre qui se lit sur le décor, en haut et en bas de la dalle : 1 sombre, 0 blanche */
export function encres(image, [x, y, z]) {
  const c = Object.assign(document.createElement('canvas'), { width: 96, height: 128 }), g = c.getContext('2d', { willReadFrequently: true }), H = z * image.height, L = H * .75;
  g.drawImage(image, x * image.width - L / 2, y * image.height - H / 2, L, H, 0, 0, 96, 128);
  const clair = (j, n) => { const d = g.getImageData(4, j, 68, n).data; let s = 0; for (let i = 0; i < d.length; i += 4) s += .2126 * (d[i] / 255) ** 2.2 + .7152 * (d[i + 1] / 255) ** 2.2 + .0722 * (d[i + 2] / 255) ** 2.2; return s / (d.length / 4); };
  return [clair(5, 19), clair(106, 18)].map(v => v > .28 ? 1 : 0);
}
