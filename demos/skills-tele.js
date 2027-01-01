/* Ce que montre le téléviseur : un canvas 4:3. Chaque fiche a sa petite scène en gros pixels et sa chute.
   Une partie : la jaquette, la demande, « sans la fiche », « avec la fiche », puis les deux côte à côte. */
const L = 1024, H = 768, l = 320, h = 170;
const NUIT = '#140e26', BLEU = '#1c1470', IV = '#fff4d9', JA = '#ffc21a', RO = '#f0401f', OR = '#ff7a12', VE = '#12a87c', VIF = '#4be3b5', CO = '#2743e0', RS = '#ff6fa8';
const GROS = '"Bowlby One","Arial Black",sans-serif', TEXTE = '"Chakra Petch","Trebuchet MS",sans-serif';
const borne = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), va = (t, a, b) => borne((t - a) / (b - a)), hasard = n => { const x = Math.sin(n * 91.7) * 4375.5; return x - Math.floor(x); };

/* ---------- Dessin en gros pixels ---------- */
const petit = document.createElement('canvas'); petit.width = l; petit.height = h;
const g = petit.getContext('2d');
const p = (c, x, y, w, k) => { g.fillStyle = c; g.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(k)); };
const rond = (c, x, y, r) => { for (let j = -r; j <= r; j++) { const w = Math.round(Math.sqrt(r * r - j * j)); p(c, x - w, y + j, w * 2, 1); } };
const biais = (c, x0, y0, x1, y1, e = 3) => { const n = Math.ceil(Math.hypot(x1 - x0, y1 - y0)); for (let i = 0; i <= n; i++) p(c, x0 + (x1 - x0) * i / n - e / 2, y0 + (y1 - y0) * i / n - e / 2, e, e); };
const SEG = { 0: '111101101101111', 1: '010110010010111', 2: '111001111100111', 3: '111001111001111', 4: '101101111001001', 5: '111100111001111', 6: '111100111101111', 7: '111001010010010', 8: '111101111101111', 9: '111101111001111', ':': '000010000010000', '?': '111001011000010', '!': '010010010000010' };
const chiffres = (s, x, y, e, c) => [...s].forEach((k, i) => [...(SEG[k] || '')].forEach((b, j) => +b && p(c, x + (i * 4 + j % 3) * e, y + (j / 3 | 0) * e, e, e)));
const cadenas = (x, y, e, c, ouvert = 0) => { p('#cfd3e2', x + 3 * e, y - 6 * e - ouvert, 2 * e, 7 * e); p('#cfd3e2', x + 9 * e, y - 6 * e - ouvert, 2 * e, ouvert ? 4 * e : 7 * e); p('#cfd3e2', x + 3 * e, y - 7 * e - ouvert, 8 * e, 2 * e); p(c, x, y, 14 * e, 10 * e); p(NUIT, x + 6 * e, y + 3 * e, 2 * e, 4 * e); };

const SCENES = {
  /* Une bombe devant un serveur. Sans : elle saute. Avec : la pince arrive à temps. */
  'proxmox-ops'(t, avec) {
    p('#07403c', 0, 0, l, h); for (let i = 0; i < 9; i++) { p('#0b5a50', i * 38, 0, 32, 132); for (let j = 0; j < 7; j++) p(hasard(i * 9 + j + Math.floor(t * 3)) > .5 ? '#19b88d' : '#0a4a44', i * 38 + 5, 10 + j * 17, 4, 3); }
    p('#052a2c', 0, 132, l, 38); const saute = !avec && t > 1.8, k = t - 1.8;
    const debout = !saute;
    if (debout) { p(NUIT, 186, 20, 66, 116); p('#d9d2ec', 190, 24, 58, 108); for (let j = 0; j < 5; j++) { p('#2c2150', 195, 30 + j * 16, 48, 11); p(avec && t > 1.5 ? VIF : j % 2 ? JA : VIF, 199, 34 + j * 16, 4, 4); p('#6a58a8', 210, 34 + j * 16, 28, 3); } p(JA, 201, 113, 36, 15); chiffres('104', 208, 115, 2, NUIT); }
    else { for (let i = 0; i < 26; i++) { const a = i * .7, d = Math.min(k, .8) * (40 + 70 * hasard(i)), y = 120 - Math.abs(Math.sin(a)) * d + Math.min(k, 1.4) ** 2 * 46 * hasard(i + 3); p(['#d9d2ec', '#2c2150', JA][i % 3], 219 + Math.cos(a) * d * 1.2, Math.min(y, 150 + i % 9), 4 + i % 5, 3 + i % 4); } for (let i = 0; i < 9; i++) rond(['#1c1a2a', '#34304a', '#4d4766'][i % 3], 219 + (i - 4) * 14 + Math.sin(k * 2 + i) * 3, 118 - (i % 4) * 16 - Math.min(k, 2) * 8, 15 - i % 5); p('#0b0a12', 176, 134, 86, 8); }
    const x = 70, y = 104, tic = avec ? (t < .7 ? '00:03' : t < 1.35 ? '00:02' : '00:01') : (t < .6 ? '00:03' : t < 1.2 ? '00:02' : '00:01'), coupe = avec && t > 1.4;
    if (!saute) {
      [0, 1, 2, 3].forEach(i => { p('#a3200b', x + i * 13, y, 12, 38); p(RO, x + i * 13 + 2, y, 7, 38); p('#ffd9a8', x + i * 13, y - 4, 12, 5); }); p('#ff9a80', x + 2, y + 4, 2, 28);
      p(NUIT, x + 2, y + 9, 48, 20); chiffres(tic, x + 7, y + 14, 2, coupe ? VIF : RO);
      biais(JA, x + 26, y - 4, x + 34, 74, 3); biais(JA, x + 34, 74, 138, 66, 3); if (!coupe) biais(JA, 138, 66, 158, 68, 3); biais(JA, coupe ? 164 : 158, coupe ? 78 : 68, 188, 84, 3);
      if (t < 1.8 && !avec) for (let i = 0; i < 5; i++) p([IV, JA, OR][i % 3], 184 + hasard(t * 30 + i) * 14 - 6, 80 + hasard(t * 20 + i) * 12 - 6, 2, 2);
    } else p('#0b0a12', x - 8, 138, 70, 5);
    if (avec) { const e = 1 - (1 - va(t, .3, 1.3)) ** 3, o = coupe ? 1 : 7, px = 330 - e * 186, py = 60; biais('#e9ecf5', px, py + 3, px + 36, py - o + 2, 6); biais('#aeb4c8', px, py + 14, px + 36, py + o + 12, 6); rond('#5a607a', px + 38, py + 7, 6); biais(JA, px + 42, py + 10, px + 96, py + 30, 9); biais(OR, px + 42, py + 5, px + 98, py - 14, 9); }
    if (saute && k < .22) p(k < .1 ? '#fff' : JA, 0, 0, l, h);
  },
  /* Un réseau vu de haut. Sans : la porte se referme derrière son propriétaire. Avec : le fichier est arrêté à l'entrée. */
  'tailscale-ops'(t, avec) {
    p('#4a0f4f', 0, 0, l, h); for (let i = 0; i < 90; i++) p('#5c1763', (i * 53) % l, (i * 37) % h, 6, 6);
    const mur = (x, y, w, k) => { p('#8c1f63', x, y + 5, w, k); p(RS, x, y, w, k); p('#ffb4d2', x, y, w, 2); };
    [[24, 12, 172, 8], [24, 142, 172, 8], [24, 12, 8, 136], [188, 12, 8, 46], [188, 102, 8, 46], [44, 32, 126, 7], [44, 122, 126, 7], [44, 32, 7, 34], [44, 92, 7, 36], [163, 32, 7, 30], [163, 98, 7, 30], [68, 54, 74, 7], [68, 100, 74, 7], [68, 54, 7, 52]].forEach(a => mur(...a));
    for (const [x, y] of [[96, 76], [120, 76], [96, 88], [120, 88]]) { p(NUIT, x, y, 14, 9); p(avec || t < 1.3 ? VIF : RO, x + 3, y + 3, 3, 3); }
    const ferme = avec ? 0 : va(t, 1.1, 1.3), porte = 44 * ferme;
    p('#ffe08a', 176, 78, 20, 4); mur(188, 58, 8, porte / 2); mur(188, 102 - porte / 2, 8, porte / 2);
    const perso = (x, y, c, triste) => { p('#3a0a3e', x - 1, y + 15, 14, 3); p(c, x, y, 12, 16); p(c, x + 2, y - 3, 8, 3); p(NUIT, x + 2, y + 4, 2, 3); p(NUIT, x + 8, y + 4, 2, 3); p(NUIT, x + 3, y + (triste ? 10 : 9), 6, 1); if (!triste) { p(NUIT, x + 2, y + 8, 1, 1); p(NUIT, x + 9, y + 8, 1, 1); } };
    if (avec) {
      perso(146, 72 + (t < 2 ? Math.round(Math.sin(t * 12)) : 0), JA, 0); const x = 300 - va(t, 0, 1) * 78 + va(t, 1.1, 1.5) * 46, r = t > 1.05;
      p('#fff', x, 58, 34, 44); p('#c9c3dd', x + 26, 58, 8, 8); for (let i = 0; i < 5; i++) p(i === 2 && r ? RO : '#8f86b8', x + 5, 70 + i * 6, i % 2 ? 16 : 22, 2);
      if (r) { biais(RO, x + 2, 62, x + 32, 98, 5); biais(RO, x + 32, 62, x + 2, 98, 5); } if (t > 1 && t < 1.25) p('#fff', 206, 56, 4, 48);
    } else {
      const d = va(t, .1, 1), cogne = t > 1.6 && t < 2.6 ? Math.abs(Math.sin((t - 1.6) * 9)) * 10 : 0; perso(120 + d * 96 + (t > 1.5 ? 8 - cogne : 0), 72, JA, t > 1.2);
      if (t > 1.3) { const y = 78 - (1 - va(t, 1.3, 1.55)) * 90; cadenas(178, y - 6, 2, JA); } if (t > 1.7) { chiffres('?', 238, 44, 4, '#fff'); }
    }
  },
  /* Soixante et un livres. Sans : la grille est fermée, le compteur improvise. Avec : ils s'allument un par un. */
  'fandom-kb'(t, avec) {
    p('#2a1206', 0, 0, l, h); const C = [RO, JA, VE, CO, RS, OR, IV], n = avec ? Math.floor(va(t, .2, 2.1) * 61) : 0; let k = 0;
    for (let r = 0; r < 4; r++) { p('#7a3d12', 8, 38 + r * 41, 212, 5); p('#4b230a', 8, 43 + r * 41, 212, 3); for (let i = 0; i < (r ? 15 : 16); i++, k++) { const b = 20 + hasard(k) * 12, x = 11 + i * 13, y = 38 + r * 41 - b, on = k < n; p(on ? C[k % 7] : '#54301a', x, y, 11, b); p(on ? NUIT : '#3b1f0e', x, y + 5, 11, 2); p(on ? '#fff' : '#6b4327', x + 1, y, 1, b); if (avec && k === n && n < 61) { p('#fff', x - 1, y - 2, 13, b + 4); } } }
    p('#4b230a', 4, 0, 5, h); p('#4b230a', 219, 0, 5, h);
    p(NUIT, 232, 40, 80, 62); p('#6a58a8', 232, 40, 80, 3); const s = avec ? String(n) : t < 1.7 ? String(20 + Math.floor(hasard(Math.floor(t * 14)) * 75)) : '65';
    chiffres(s.padStart(2, '0'), 243, 52, 8, avec ? VIF : RO);
    if (!avec) { for (let i = 0; i < 12; i++) p('#8d93a8', 14 + i * 18, 0, 4, h); p('#aab0c4', 8, 30, 212, 5); p('#aab0c4', 8, 128, 212, 5); cadenas(92, 78, 3, JA); if (t > 1.7) { chiffres('?', 264, 112, 5, IV); } }
    else if (n >= 61) { p(VIF, 252, 116, 40, 4); p(VIF, 252, 124, 26, 4); }
  },
  /* Un portable dont le capot descend. Sans : il se ferme et des commandes tombent. Avec : une cale l'arrête. */
  lasttrack(t, avec) {
    p('#0c0f3f', 0, 0, l, h); for (let i = 0; i < 40; i++) p('#1a2070', (i * 71) % l, (i * 29) % 120, 2, 2); p('#080a2a', 0, 134, l, 36); p('#1a2070', 0, 134, l, 2);
    const e = va(t, .3, 1.5), a = (avec ? 100 - 66 * (1 - (1 - va(t, .3, 1.2)) ** 2) : 100 - 98 * e * e) * Math.PI / 180, x = 84, y = 126, R = 118, ex = x + Math.cos(a) * R, ey = y - Math.sin(a) * R;
    if (a > .1) [[IV, .34], [IV, .58], [OR, .82]].forEach(([c, f], i) => { g.globalAlpha = .9; g.fillStyle = c; const s = Math.sin(a), q = Math.cos(a), X = x + q * R * f, Y = y - s * R * f, d = 210; g.beginPath(); g.moveTo(X, Y); g.lineTo(X + d, Y + 34 + i * 16); g.lineTo(X + d, Y + 56 + i * 18); g.lineTo(X + q * 12, Y - s * 12); g.fill(); g.globalAlpha = 1; });
    p('#080a2a', 0, 136, l, 34); biais('#3d4bd8', x, y, ex, ey, 9); biais('#7c8bff', x, y - 3, ex, ey - 3, 3);
    p('#aab4ff', x - 6, y, 136, 9); p('#5b69e8', x - 6, y + 6, 136, 3); rond('#7c8bff', x, y, 6);
    if (avec) { const c = va(t, .6, 1.1); p(RO, 168, 126 - 44 * c, 18, 44 * c); p('#ff8d74', 170, 126 - 44 * c, 3, 44 * c); if (t > 1.2) { cadenas(250, 74, 3, JA); } }
    else for (let i = 0; i < 9; i++) { const d = va(t, 1.3 + i * .1, 1.6 + i * .1); if (d > 0) { const yy = 10 + i * 13; p(NUIT, 206, yy, 108, 11); p(VIF, 210, yy + 3, 5, 5); p('#fff', 220, yy + 4, (26 + hasard(i) * 58) * d, 3); } }
  },
  /* Le pupitre : tout passe au vert, une seule touche reste rouge. */
  homelab(t) {
    p('#7a2c05', 0, 0, l, h); p('#a63f08', 0, 0, l, 8);
    for (let i = 0; i < 3; i++) { const x = 58 + i * 100; rond('#3a1402', x, 40, 28); rond(IV, x, 40, 25); for (let j = 0; j < 7; j++) { const a = Math.PI * (1 + j / 6); p(j > 4 ? RO : NUIT, x + Math.cos(a) * 20 - 1, 44 + Math.sin(a) * 20, 3, 3); } const a = Math.PI * (1.1 + .55 * va(t, .2 + i * .2, 1.2 + i * .3) + (t < 3 ? .03 * Math.sin(t * 9 + i) : 0)); biais(RO, x, 44, x + Math.cos(a) * 19, 44 + Math.sin(a) * 19, 3); rond(NUIT, x, 44, 4); }
    p('#2a1002', 14, 80, 292, 84); for (let j = 0; j < 4; j++) for (let i = 0; i < 12; i++) { const k = j * 12 + i, on = t > .3 + k * .035, mal = k === 31, c = !on ? '#4a2a14' : mal ? (t > 2.2 && t < 4 && Math.floor(t * 5) % 2 ? '#5a0d02' : '#ff2a10') : '#2fe37c'; p(c, 20 + i * 24, 86 + j * 19, 20, 15); if (on) p(mal ? '#ff9a88' : '#b4ffd2', 20 + i * 24, 86 + j * 19, 20, 3); }
  },
  /* Une barrière tombe devant la commande. Accord donné il y a k secondes : elle se lève et la machine s'efface. */
  'garde-fou'(t, k = 0) {
    p('#2b1d04', 0, 0, l, h); p('#1c1303', 0, 128, l, 42);
    const y = -30 + 92 * (1 - (1 - va(t, .2, .8)) ** 3) + (t > .8 && t < 1.1 ? Math.sin(t * 60) * 1.5 : 0) - 100 * va(k, 0, .4);
    for (const x of [22, 272]) { p('#8b8fa3', x + 8, 30, 10, 104); p('#c9ccd6', x + 8, 30, 3, 104); p('#5a5e72', x, 130, 26, 8); rond(t < 6 && Math.floor(t * 4) % 2 ? '#5a0d02' : '#ff2a10', x + 13, 24, 8); }
    p(NUIT, 12, y - 2, 296, 34); g.save(); g.beginPath(); g.rect(14, y, 292, 30); g.clip(); p(JA, 14, y, 292, 30); g.fillStyle = NUIT; for (let i = 0; i < 12; i++) { g.beginPath(); g.moveTo(i * 30, y); g.lineTo(i * 30 + 15, y); g.lineTo(i * 30 - 3, y + 30); g.lineTo(i * 30 - 18, y + 30); g.fill(); } g.restore();
    const x = 140, b = t < 3 ? Math.round(Math.sin(t * 10)) : 0; if (k > .5) { const e = va(k, .5, 1.1); for (let i = 0; i < 40; i++) if (hasard(i) > e * .8) p(['#d9d2ec', '#2c2150', VIF][i % 3], x + (i % 8) * 5 + (i % 8 - 4) * e * 7, 104 + (i >> 3) * 7 + e * (38 - (i >> 3) * 7), 4, 4); return; } p('#d9d2ec', x, 104 + b, 40, 38); p('#2c2150', x + 4, 108 + b, 32, 8); p(VIF, x + 7, 110 + b, 4, 4); p('#2c2150', x + 4, 120 + b, 32, 8); p(VIF, x + 7, 122 + b, 4, 4);
  },
};

export function ecran(T, FICHES, jaquette) {
  const c = document.createElement('canvas'); c.width = L; c.height = H; const x = c.getContext('2d'), tex = new T.CanvasTexture(c); tex.generateMipmaps = false; tex.minFilter = T.LinearFilter;
  let mode = 'mire', id = null, debut = 0, choix = null, secousse = -9, eteint = true, bascule = -9, reponse = -9;

  const ecrire = (s, X, y, t, f, coul, max = 944, al = 'left', inter = 1.12) => {
    x.font = `${f === GROS ? 400 : 700} ${t}px ${f}`; x.fillStyle = coul; x.textAlign = al; x.textBaseline = 'alphabetic'; let ligne = '', n = 0; const pose = q => x.fillText(q, X, y + n++ * t * inter);
    for (const m of s.split(' ')) { const e = ligne ? ligne + ' ' + m : m; if (x.measureText(e).width > max && ligne) { pose(ligne); ligne = m; } else ligne = e; } if (ligne) pose(ligne); return n;
  };
  const ajuster = (s, t, max) => { do x.font = `400 ${t}px ${GROS}`; while (x.measureText(s).width > max && (t -= 2) > 20); return t; };
  const scene = (t, avec, X, y, w) => { g.setTransform(1, 0, 0, 1, 0, 0); SCENES[id](t, avec); x.imageSmoothingEnabled = false; x.drawImage(petit, X, y, w, w * h / l); x.imageSmoothingEnabled = true; x.strokeStyle = '#fff4d9'; x.lineWidth = 5; x.strokeRect(X, y, w, w * h / l); };
  const rayons = (a, b) => { x.fillStyle = a; x.fillRect(0, 0, L, H); x.fillStyle = b; for (let i = 0; i < 12; i++) { const q = i * Math.PI / 6; x.beginPath(); x.moveTo(L / 2, H * .5); x.lineTo(L / 2 + Math.cos(q) * 900, H * .5 + Math.sin(q) * 900); x.lineTo(L / 2 + Math.cos(q + .26) * 900, H * .5 + Math.sin(q + .26) * 900); x.fill(); } };
  const neige = t => { const im = x.createImageData(256, 192), d = new Uint32Array(im.data.buffer); for (let i = 0; i < d.length; i++) { const v = Math.random() * 200 | 0; d[i] = 0xff000000 | v << 16 | v << 8 | v; } const q = document.createElement('canvas'); q.width = 256; q.height = 192; q.getContext('2d').putImageData(im, 0, 0); x.imageSmoothingEnabled = false; x.drawImage(q, 0, 0, L, H); x.imageSmoothingEnabled = true; };

  const mire = () => {
    [RO, OR, JA, VE, CO, RS].forEach((k, i) => { x.fillStyle = k; x.fillRect(i * L / 6, 0, L / 6 + 1, H); }); x.fillStyle = NUIT; x.fillRect(0, 250, L, 270);
    ecrire('Fente vide', L / 2, 370, 96, GROS, IV, 960, 'center'); ecrire('Claude n’a aucune fiche à lire.', L / 2, 458, 60, TEXTE, JA, 960, 'center');
  };
  const entete = (s, c1) => { x.font = `400 52px ${GROS}`; const w = x.measureText(s).width + 48; x.fillStyle = c1; x.fillRect(40, 34, w, 74); ecrire(s, 64, 90, 52, GROS, c1 === VIF ? NUIT : IV); };
  const passage = (f, t, avec) => { const s = avec ? f.avec : f.sans; rayons(avec ? '#063d33' : '#4a0d0a', avec ? '#075044' : '#5c120d'); entete(avec ? 'Avec la fiche' : 'Sans la fiche', avec ? VIF : RO); scene(t, avec, 178, 122, 668);
    if (t > .9) { ecrire(s.mot, L / 2, 572, ajuster(s.mot, 92, 900), GROS, avec ? VIF : JA, 960, 'center'); x.font = `700 54px ${TEXTE}`; const w = x.measureText(s.dit).width; ecrire(s.dit, L / 2, 638, w > 980 && w < 1090 ? 48 : 54, TEXTE, IV, w > 1090 ? Math.max(620, w * .56) : 990, 'center', 1.04); } };
  const bilan = f => {
    rayons(BLEU, '#231a86'); ecrire(f.demande, 44, 92, 62, TEXTE, IV, 950, 'left', 1.08);
    for (const [avec, X, k] of [[false, 40, RO], [true, 524, VIF]]) { const s = avec ? f.avec : f.sans; x.fillStyle = k; x.fillRect(X, 196, 460, 66); ecrire(avec ? 'Avec la fiche' : 'Sans la fiche', X + 230, 246, 46, GROS, avec ? NUIT : IV, 460, 'center'); scene(99, avec, X + 2, 264, 456);
      ecrire(s.mot, X + 230, 580, ajuster(s.mot, 76, 456), GROS, avec ? VIF : JA, 470, 'center'); }
    /* La réponse est un exemple ; le score porte sur tous les essais de la fiche */
    x.fillStyle = NUIT; x.fillRect(0, 604, L, H - 604); ecrire(f.mesure, L / 2, 650, 45, TEXTE, IV, 960, 'center'); ecrire(f.score[1], 270, 722, 66, GROS, JA, 470, 'center'); ecrire(f.score[0], 754, 722, 66, GROS, VIF, 470, 'center');
  };
  const pupitre = t => { rayons('#5a1f04', '#6b2706'); ecrire('/homelab', 44, 100, 76, GROS, JA); scene(t, true, 152, 128, 720); if (t > 1.6) { ecrire('Une connexion à régler.', L / 2, 602, 62, GROS, IV, 960, 'center'); ecrire('Elle vérifie les accès, puis dit quoi faire ensuite.', L / 2, 668, 53, TEXTE, IV, 940, 'center'); } };
  const garde = (t, maintenant) => { rayons('#3a2803', '#463104'); ecrire('qm destroy 104', 44, 100, 70, GROS, JA); scene(t, choix === 'oui' ? maintenant - reponse : 0, 152, 128, 720);
    if (choix) { ecrire(choix === 'non' ? 'Rien n’a bougé.' : 'Accord donné.', L / 2, 606, 74, GROS, choix === 'non' ? VIF : JA, 960, 'center'); ecrire(choix === 'non' ? 'La machine 104 est toujours là.' : 'La commande part.', L / 2, 672, 54, TEXTE, IV, 940, 'center'); }
    else if (t > .9) { ecrire('Suppression. Continuer ?', L / 2, 602, 58, GROS, IV, 960, 'center'); [['OUI', 300, VE], ['NON', 724, RO]].forEach(([s, X, k]) => { x.fillStyle = k; x.fillRect(X - 130, 628, 260, 84); ecrire(s, X, 692, 62, GROS, '#fff', 260, 'center'); }); } };

  /* t en secondes. Rend vrai tant que l'image change. */
  function dessiner(maintenant) {
    if (eteint && maintenant - bascule > .5) return false;
    const t = maintenant - debut; let bouge = false; x.setTransform(1, 0, 0, 1, 0, 0);
    const f = FICHES[id];
    if (mode === 'mire') mire();
    else if (mode === 'bilan') bilan(f);
    else if (t < .16) { neige(); bouge = true; }
    else if (mode === 'partie' || mode === 'seule') {
      const im = jaquette[id]; bouge = true;
      if (t < .8) { x.fillStyle = NUIT; x.fillRect(0, 0, L, H); if (im) { const z = Math.max(L / im.width, H / im.height) * (1 + t * .05); x.drawImage(im, (L - im.width * z) / 2, (H - im.height * z) / 2, im.width * z, im.height * z); } }
      else if (mode === 'seule') { (id === 'homelab' ? pupitre : garde)(t - .8, maintenant); bouge = t < 7 || maintenant - reponse < 1.3; }
      else if (t < 2.3) { rayons(BLEU, '#231a86'); ecrire('Demande', 60, 230, 64, GROS, JA); const n = Math.floor((t - .8) * 48); ecrire(f.demande.slice(0, n) + (Math.floor(t * 4) % 2 ? '_' : ''), 60, 340, 80, TEXTE, IV, 910); }
      else if (t < 4.5) passage(f, (t - 2.3) * 1.5, false);
      else if (t < 6.7) passage(f, (t - 4.5) * 1.5, true);
      else { mode = 'bilan'; bilan(f); }
    }
    /* Tube : lignes, bords sombres, roulement quand on tape dessus */
    const s = maintenant - secousse;
    if (s < .7) { bouge = true; const d = Math.sin(s * 34) * 150 * (1 - s / .7); const q = d < 0 ? H + d : d; x.drawImage(c, 0, q); x.drawImage(c, 0, q - H); for (let i = 0; i < 9; i++) { const y = Math.random() * H, k = 10 + Math.random() * 40; x.drawImage(c, 0, y, L, k, (Math.random() - .5) * 120 * (1 - s), y, L, k); } }
    x.fillStyle = '#0a082030'; for (let y = 0; y < H; y += 4) x.fillRect(0, y, L, 1.5);
    const o = maintenant - bascule;
    if (o < .5) { bouge = true; const k = eteint ? 1 - o / .5 : o / .5, hh = H * Math.max(.006, (k - .35) / .65), ww = L * borne(k / .35); x.fillStyle = '#000'; x.fillRect(0, 0, L, (H - hh) / 2); x.fillRect(0, (H + hh) / 2, L, H); x.fillRect(0, 0, (L - ww) / 2, H); x.fillRect((L + ww) / 2, 0, L, H); if (k < .5) { x.fillStyle = `rgba(255,255,255,${1 - k * 2})`; x.fillRect((L - ww) / 2, (H - hh) / 2, ww, hh); } if (eteint && k < .04) { x.fillStyle = '#000'; x.fillRect(0, 0, L, H); } }
    tex.needsUpdate = true; return bouge;
  }
  return {
    tex, dessiner, get eteint() { return eteint; }, get attend() { return id === 'garde-fou' && !choix; },
    allumer(v, t) { if (eteint === !v) return; eteint = !v; bascule = t; },
    jouer(k, t, bref) { id = k; choix = null; debut = bref ? t - 60 : t; mode = k ? (FICHES[k].sans ? (bref ? 'bilan' : 'partie') : 'seule') : 'mire'; },
    repondre(v, t) { choix = v; reponse = t; debut = Math.max(debut, t - 7); },
    /* Un coup sur le poste mène droit au bilan */
    secouer(t) { secousse = t; if (mode === 'partie') mode = 'bilan'; else if (mode === 'seule') debut = Math.min(debut, t - 4); },
  };
}
