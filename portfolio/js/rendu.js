/* Rendu WebGL 2 : ombres et lueurs sur la salle dépliée, reflet du sol, puis les dalles et la salle à l'écran. */
import { PLEIN, OMBRES, LUEURS, SALLE, DALLE_V, DALLE_F } from './shaders.js';
import { maillage } from './dalles.js';
import { DALLE, LONG, POINTS } from './pli.js';
import { CADRES, BLOC } from './cadres.js';

export function creerRendu(toile, P, { largeur, max }) {
  const gl = toile.getContext('webgl2', { alpha: false, antialias: true, powerPreference: 'high-performance' });
  if (!gl || !(gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float'))) return null;
  const aniso = gl.getExtension('EXT_texture_filter_anisotropic'), N = P.length, TL = largeur, TH = TL * 9 / 16, NL = 1024, NH = 704, RL = 836, RH = 1114;

  const shader = (type, source) => {
    const s = gl.createShader(type); gl.shaderSource(s, source); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(s));
    return s;
  };
  const programme = (v, f) => {
    const p = gl.createProgram(); gl.attachShader(p, shader(gl.VERTEX_SHADER, v)); gl.attachShader(p, shader(gl.FRAGMENT_SHADER, f)); gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(p));
    const m = {};
    for (let i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) { const a = gl.getActiveUniform(p, i); m[a.name.replace('[0]', '')] = [gl.getUniformLocation(p, a.name), a.type]; }
    return { p, m };
  };
  /* La vie d'un décor est écrite avec son projet, pas avec sa place */
  const vie = P.map((p, i) => p.vie ? `if(i==${i}){${p.vie}}` : '').join('\n');
  const ombres = programme(PLEIN, OMBRES(N)), lueurs = programme(PLEIN, LUEURS(N)), piece = programme(PLEIN, SALLE(N, true)), lointain = programme(PLEIN, SALLE(N, false));
  const dalle = programme(DALLE_V(N, 4, 5), DALLE_F(N, vie, true)), apercu = programme(DALLE_V(N, 3, 4), DALLE_F(N, vie, false));

  /* ---------- Textures ---------- */
  const regler = (cible, min, mag, bord) => { for (const [a, b] of [[gl.TEXTURE_MIN_FILTER, min], [gl.TEXTURE_MAG_FILTER, mag], [gl.TEXTURE_WRAP_S, bord], [gl.TEXTURE_WRAP_T, bord]]) gl.texParameteri(cible, a, b); };
  const pile = (l, h, format, bord = gl.CLAMP_TO_EDGE, finesse = 1) => {
    const t = gl.createTexture(), A = gl.TEXTURE_2D_ARRAY; gl.bindTexture(A, t); gl.texStorage3D(A, Math.floor(Math.log2(Math.max(l, h))) + 1, format, l, h, N);
    regler(A, gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR, bord); if (aniso && finesse > 1) gl.texParameterf(A, aniso.TEXTURE_MAX_ANISOTROPY_EXT, finesse); return t;
  };
  const art = pile(TL, TH, gl.RGBA8, gl.MIRRORED_REPEAT, 4), noms = pile(NL, NH, gl.R8), platre = pile(RL, RH, gl.R8, gl.CLAMP_TO_EDGE, 6), relief = pile(RL, RH, gl.RGBA8, gl.CLAMP_TO_EDGE, 4);
  let texte = null, tl = 0, tht = 0;
  const toile2d = (w, h) => Object.assign(document.createElement('canvas'), { width: w, height: h }).getContext('2d');
  const verser = (tex, i, source, format, mipmap = true) => {
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    gl.bindTexture(gl.TEXTURE_2D_ARRAY, tex); gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, i, source.width, source.height, 1, format, gl.UNSIGNED_BYTE, source); if (mipmap) gl.generateMipmap(gl.TEXTURE_2D_ARRAY);
  };
  const simple = (min, mag, bord) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); regler(gl.TEXTURE_2D, min, mag, bord); return t; };
  const pli = simple(gl.NEAREST, gl.NEAREST, gl.CLAMP_TO_EDGE);
  const salle = { lumiere: simple(gl.LINEAR, gl.LINEAR, gl.CLAMP_TO_EDGE), soleil: simple(gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR, gl.CLAMP_TO_EDGE), grain: simple(gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR, gl.REPEAT), ciel: simple(gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR, gl.CLAMP_TO_EDGE) };
  gl.bindTexture(gl.TEXTURE_2D, salle.ciel); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);
  if (aniso) { gl.bindTexture(gl.TEXTURE_2D, salle.grain); gl.texParameterf(gl.TEXTURE_2D, aniso.TEXTURE_MAX_ANISOTROPY_EXT, 8); }

  /* ---------- Cibles ---------- */
  const cible = (formats, profondeur, mipmap) => {
    const c = { tex: formats.map(() => simple(mipmap ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR, gl.LINEAR, gl.CLAMP_TO_EDGE)), l: 0, h: 0, fb: gl.createFramebuffer(), z: profondeur ? gl.createRenderbuffer() : null };
    c.taille = (l, h) => {
      if (l === c.l && h === c.h) return; c.l = l; c.h = h;
      c.tex.forEach((t, i) => { gl.bindTexture(gl.TEXTURE_2D, t); const [interne, format] = formats[i]; gl.texImage2D(gl.TEXTURE_2D, 0, interne, l, h, 0, format, gl.HALF_FLOAT, null); if (mipmap) gl.generateMipmap(gl.TEXTURE_2D); });
      gl.bindFramebuffer(gl.FRAMEBUFFER, c.fb); c.tex.forEach((t, i) => gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, gl.TEXTURE_2D, t, 0));
      if (c.z) { gl.bindRenderbuffer(gl.RENDERBUFFER, c.z); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, l, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, c.z); }
      gl.drawBuffers(formats.map((_, i) => gl.COLOR_ATTACHMENT0 + i));
    };
    c.ouvrir = () => { gl.bindFramebuffer(gl.FRAMEBUFFER, c.fb); gl.viewport(0, 0, c.l, c.h); };
    c.fermer = () => { if (mipmap) for (const t of c.tex) { gl.bindTexture(gl.TEXTURE_2D, t); gl.generateMipmap(gl.TEXTURE_2D); } };
    return c;
  };
  const F4 = [gl.RGBA16F, gl.RGBA], cOmbres = cible([F4], false, false), cLueurs = cible([F4], false, false), cMiroir = cible([F4, F4], true, true), cFond = cible([F4], true, true);
  cOmbres.taille(1024, 768); cLueurs.taille(192, 144); cLueurs.ouvrir(); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);

  /* Un monde dont l'image manque s'ouvre sur sa couleur */
  { const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); for (let i = 0; i < N; i++) { gl.clearColor(...[1, 3, 5].map(j => parseInt(P[i].c.slice(j, j + 2), 16) / 255), 1); for (let k = 0; k <= Math.log2(TL); k++) { gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, art, k, i); gl.clear(gl.COLOR_BUFFER_BIT); } } gl.deleteFramebuffer(f); }
  /* En attendant son relief, une dalle est un plâtre lisse */
  { const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); for (const [t, c] of [[platre, [.88, 0, 0, 1]], [relief, [.502, .502, .5, 1]]]) { gl.clearColor(...c); for (let i = 0; i < N; i++) { gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, t, 0, i); gl.clear(gl.COLOR_BUFFER_BIT); } gl.bindTexture(gl.TEXTURE_2D_ARRAY, t); gl.generateMipmap(gl.TEXTURE_2D_ARRAY); } gl.deleteFramebuffer(f); }

  /* ---------- Géométrie ---------- */
  const forme = maillage(), vide = gl.createVertexArray(), va = gl.createVertexArray(); gl.bindVertexArray(va);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, forme.sommets, gl.STATIC_DRAW);
  for (const [i, n, d] of [[0, 4, 0], [1, 4, 16], [2, 1, 32]]) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, gl.FLOAT, false, 36, d); }
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, forme.triangles, gl.STATIC_DRAW); gl.bindVertexArray(null);

  let actif = null, unite = 0;
  const utiliser = q => { if (actif !== q) { gl.useProgram(q.p); actif = q; } unite = 0; };
  const poser = (q, v) => {
    for (const k in v) {
      const l = q.m[k]; if (!l) continue; const x = v[k], y = l[1];
      if (y === gl.SAMPLER_2D || y === gl.SAMPLER_2D_ARRAY) { gl.activeTexture(gl.TEXTURE0 + unite); gl.bindTexture(y === gl.SAMPLER_2D ? gl.TEXTURE_2D : gl.TEXTURE_2D_ARRAY, x); gl.uniform1i(l[0], unite++); }
      else if (y === gl.INT) gl.uniform1i(l[0], x);
      else if (y === gl.FLOAT) gl.uniform1f(l[0], x);
      else gl[y === gl.FLOAT_VEC2 ? 'uniform2fv' : y === gl.FLOAT_VEC3 ? 'uniform3fv' : 'uniform4fv'](l[0], x);
    }
    gl.activeTexture(gl.TEXTURE0);
  };
  const plein = () => { gl.bindVertexArray(vide); gl.drawArrays(gl.TRIANGLES, 0, 3); };
  const ARR = [DALLE.r, LONG, POINTS], K = P.map(p => CADRES[p.id]), B = P.map(p => BLOC[p.id] || [0, 1, 0, 0]), prets = P.map(() => 0);
  const dalles = (q, commun, liste, miroir) => {
    utiliser(q); poser(q, { ...commun, miroir }); const u = unite; gl.bindVertexArray(va);
    for (const d of liste) { unite = u; poser(q, { i: d.i, dp: d.dp, pl: d.pl, cad: d.cad, K: K[d.i], bloc: B[d.i], org: d.org, ouv: d.ouv, encre: d.encre, force: d.force, taillee: d.taillee, prets: prets[d.i] * d.voile, nm: d.nm, tc: d.tc }); gl.drawElements(gl.TRIANGLES, forme.triangles.length, gl.UNSIGNED_SHORT, 0); }
  };

  return {
    relief: [RL, RH],
    taille(w, h, finesse) {
      const px = Math.min(devicePixelRatio || 1, max) * finesse; toile.width = Math.round(w * px); toile.height = Math.round(h * px);
      cMiroir.taille(Math.round(toile.width / 2), Math.round(toile.height / 2)); cFond.taille(Math.round(toile.width / 4), Math.round(toile.height / 4));
    },
    pli(table) { gl.bindTexture(gl.TEXTURE_2D, pli); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA32F, POINTS, 1, 0, gl.RGBA, gl.FLOAT, table); },
    decor(i, image) { const c = toile2d(TL, TH); c.fillStyle = P[i].c; c.fillRect(0, 0, TL, TH); c.drawImage(image, 0, 0, TL, TH); verser(art, i, c.canvas, gl.RGBA); prets[i] = 1; },
    /* Plâtre et relief : toiles déjà à la bonne taille */
    platre(i, gris, pentes) { verser(platre, i, gris, gl.RED); verser(relief, i, pentes, gl.RGBA); },
    /* Les images de la salle : une image, ou des demi-flottants { l, h, d } */
    salle(nom, x) {
      gl.bindTexture(gl.TEXTURE_2D, salle[nom]); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
      if (x.d) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, x.l, x.h, 0, gl.RGBA, gl.HALF_FLOAT, x.d); else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, x);
      if (nom !== 'lumiere') gl.generateMipmap(gl.TEXTURE_2D);
    },
    /* Les textes gravés, redessinés quand la dalle change de taille à l'écran */
    texte(toiles) {
      const { width: l, height: h } = toiles[0]; if (l !== tl || h !== tht) { if (texte) gl.deleteTexture(texte); texte = pile(l, h, gl.R8, gl.CLAMP_TO_EDGE, 8); tl = l; tht = h; }
      toiles.forEach((c, i) => verser(texte, i, c, gl.RED, i === N - 1));
    },
    /* Le nom dessiné du projet, un masque. Rend la taille du calque pour une encre large de 1 ; sans dessin, le nom en toutes lettres */
    nom(i, image) {
      const nx = toile2d(NL, NH); nx.fillStyle = '#000'; nx.fillRect(0, 0, NL, NH); nx.fillStyle = '#fff'; let e;
      if (image) { const k = Math.min((NL - 12) / image.width, (NH - 12) / image.height), l = image.width * k, h = image.height * k; nx.drawImage(image, (NL - l) / 2, (NH - h) / 2, l, h); e = l; }
      else { nx.font = '100px "Dela Gothic One","Arial Black",sans-serif'; const s = 100 * (NL - 20) / nx.measureText(P[i].n).width; nx.font = nx.font.replace('100px', s + 'px'); nx.textAlign = 'center'; nx.textBaseline = 'middle'; nx.fillText(P[i].n, NL / 2, NH / 2); e = NL - 20; }
      verser(noms, i, nx.canvas, gl.RED); return [NL / e, NH / e];
    },
    /* v : caméra, lumière, contours, dalles allumées ; liste : les dalles visibles, de la plus proche à la plus lointaine ;
       seule : une dalle couvre tout l'écran ; stable : ombres, lueurs et reflets de l'image précédente valent encore */
    dessiner(v, liste, seule, stable) {
      actif = null; const c = { ...v, art, pli, platre, relief, texte, noms, ...salle, arr: ARR, ombres: cOmbres.tex[0], lueurs: cLueurs.tex[0], miroir: 0 };
      gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST); gl.clearColor(0, 0, 0, 0);
      if (!seule && !stable) {
        cOmbres.ouvrir(); utiliser(ombres); poser(ombres, c); plein();
        cLueurs.ouvrir(); if (v.allu) { utiliser(lueurs); poser(lueurs, c); plein(); } else gl.clear(gl.COLOR_BUFFER_BIT);
        gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL);
        cMiroir.ouvrir(); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); dalles(apercu, c, liste, 1); cMiroir.fermer();
        cFond.ouvrir(); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); dalles(apercu, c, liste, 0); utiliser(lointain); poser(lointain, c); plein(); cFond.fermer();
      }
      gl.enable(gl.DEPTH_TEST); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, toile.width, toile.height); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      dalles(dalle, { ...c, fond: cFond.tex[0] }, liste, 0);
      if (!seule) { const q = { ...c, miroir: cMiroir.tex[0], hauteurs: cMiroir.tex[1] }; utiliser(piece); poser(piece, q); plein(); }
    },
  };
}
