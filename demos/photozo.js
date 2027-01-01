/* La page d'album de PhotoZo : un seul shader pour la démonstration et pour la dernière affiche.
   Le reflet est calculé comme un vrai miroir : rayon de l'appareil, normale du papier courbé, forme de la lampe. */

import { panne } from '../affiches/serie.js';

const RACINE = new URL('../affiches/photozo/', import.meta.url);
const IMAGES = ['plage', 'console', 'midi', 'plateau', 'toile'];
const COULEURS = ['#ffb23e', '#4fe3cf', '#ff6fa8', '#c3f25c', '#8fb4ff'];
const rgb = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16) / 255);
const BORD = .075; // marge blanche d'un tirage, en part de son petit côté

const SOMMET = `#version 300 es
in vec2 p; void main(){ gl_Position = vec4(p, 0., 1.); }`;

const FRAGMENT = `#version 300 es
precision highp float;
out vec4 sortie;
uniform vec2 uTaille, uCam, uLampe, uFen;
uniform float uPas, uHaut, uRayon, uFusion, uCarte, uFantome, uAlerte, uDroit, uCoupe, uMode;
uniform vec4 uP[4], uO[4], uC[4];
uniform vec2 uA[4];
uniform vec2 uPrise[5];
uniform vec3 uTeinte[5];
uniform int uNb;
uniform sampler2D uT0, uT1, uT2, uT3, uToile;

mat2 rot(float a){ float c = cos(a), s = sin(a); return mat2(c, s, -s, c); }
float hasard(vec2 p){ return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5453); }
float boite(vec2 q, vec2 d){ vec2 e = abs(q) - d; return length(max(e, 0.)) + min(max(e.x, e.y), 0.); }

/* Où le regard repart après avoir touché le papier : sur un plan lisse, c'est le point lui-même */
vec2 miroir(vec2 monde, vec3 n){
  vec3 P = vec3(monde, 0.), V = normalize(vec3(uCam, uHaut) - P), R = reflect(-V, n);
  vec2 Q = P.xy + R.xy * (uHaut / max(R.z, .05));
  return (Q + uCam) * .5;
}
/* La lampe : un carré de lumière aux angles ronds, barré de deux montants */
float forme(vec2 d){ d = rot(.3) * d; d /= vec2(1.18, .86); return pow(dot(d * d * d * d, vec2(1.)), .25) - uRayon; }
float lampe(vec2 d){
  float e = forme(d);
  vec2 m = rot(.3) * d;
  float montant = min(abs(m.x - uRayon * .16), abs(m.y + uRayon * .08));
  float corps = (1. - smoothstep(-uRayon * .34, uRayon * .1, e)) * mix(.72, 1., smoothstep(uRayon * .02, uRayon * .1, montant)) * (1. - .2 * clamp((m.x + m.y) / uRayon + .25, 0., 1.));
  return clamp(corps * 1.03 + .26 * exp(-max(e, 0.) / (uRayon * .24)), 0., 1.);
}
/* La fenêtre de la dernière affiche : trois carreaux sur quatre */
float fenetre(vec2 h){
  vec2 d = rot(-.2) * (h - uFen); d.x += .26 * d.y;
  vec2 dim = vec2(uRayon * 1.3, uRayon * 1.95);
  float e = boite(d, dim);
  vec2 carreau = dim * 2. / vec2(2., 3.);
  vec2 c = abs(fract((d + dim) / carreau) - .5) * carreau - carreau * .5 + uRayon * .075;
  float vitre = (1. - smoothstep(-2., 2., e)) * (1. - smoothstep(-5., 5., max(c.x, c.y)));
  float fondu = .93 - .2 * clamp((d.y + dim.y) / (2. * dim.y), 0., 1.);
  return clamp(vitre * fondu + .2 * exp(-max(e, 0.) / (uRayon * .22)), 0., 1.);
}
vec3 image(int i, vec2 uv, float large){
  float l = max(0., log2(float(i == 0 ? textureSize(uT0, 0).x : i == 1 ? textureSize(uT1, 0).x : i == 2 ? textureSize(uT2, 0).x : textureSize(uT3, 0).x) * uPas / large));
  if (i == 0) return textureLod(uT0, uv, l).rgb;
  if (i == 1) return textureLod(uT1, uv, l).rgb;
  if (i == 2) return textureLod(uT2, uv, l).rgb;
  return textureLod(uT3, uv, l).rgb;
}

void main(){
  vec2 p = vec2(gl_FragCoord.x * uPas, uTaille.y - gl_FragCoord.y * uPas);  /* px CSS, y vers le bas */
  float grain = hasard(gl_FragCoord.xy) - .5;

  /* Toile de l'album : lumière chaude en biais, deux bandes de fenêtre, coins sombres */
  float t = (texture(uToile, p / 560.).r - .5) * .8;
  vec3 col = vec3(.235, .150, .420) * (1. + t * .82);
  float biais = dot(p / uTaille.y, vec2(.82, .57));
  float bande = smoothstep(.20, .34, biais) * (1. - smoothstep(.60, .68, biais)) + .8 * smoothstep(.82, .90, biais) * (1. - smoothstep(1.22, 1.40, biais));
  vec3 lumiere = mix(vec3(.80, .76, .98), vec3(1.30, 1.10, .98), bande);
  lumiere *= 1.08 - .5 * pow(length((p / uTaille - .5) * vec2(1., 1.15)), 2.);
  col *= lumiere * (1. - .25 * uDroit);

  float surTirage = 0.;
  vec2 h = p;           /* point miroir du pixel */
  float voile = .22;    /* la toile mate ne renvoie qu'un peu de la lampe */

  bool fin = uMode > .5 && uMode < 1.5;
  for (int j = 0; j < 4; j++) {
    int i = fin ? 3 - j : j;  /* sur la dernière affiche, le grand tirage couvre ses voisins */
    vec2 c = uP[i].xy, d = uP[i].zw;
    vec2 q = rot(-uA[i].x) * (p - c);
    float u = min(d.x, d.y);
    /* ombre portée, plus floue là où le papier se soulève */
    vec2 qo = rot(-uA[i].x) * (p - c - vec2(.055, .085) * u * (1. - .55 * uDroit));
    float leve = max(0., dot(qo / d, uC[i].xy) - .7) * (1. - uDroit);
    float so = boite(qo, d * .995);
    col *= 1. - .5 * (1. - smoothstep(-u * .03, u * (.09 + .16 * leve), so));

    float bord = boite(q, d);
    float dedans = 1. - smoothstep(-uPas, uPas * .5, bord);
    if (dedans > 0.) {
      vec2 n = q / d;
      float m = max(0., dot(n, uC[i].xy) - 1.05);
      vec2 pente = vec2(2. * uC[i].z * n.x + 2. * uC[i].w * m * uC[i].x, .5 * uC[i].z * n.y + 2. * uC[i].w * m * uC[i].y) * vec2(d.y / d.x, 1.);
      float marge = u * ${(2 * BORD).toFixed(3)};
      vec2 uv = (q / (d - marge)) * .5 + .5;
      vec3 papier = vec3(.955, .925, .855) + t * .05;
      float photo = 1. - smoothstep(-uPas * .5, uPas * .5, boite(q, d - marge));
      vec3 face = mix(papier, image(i, clamp(uv, 0., 1.), 2. * (d.x - marge)), photo);
      face *= 1. - .16 * photo * smoothstep(-marge * .5, 0., boite(q, d - marge));
      /* modelé du papier courbé */
      float ombrage = dot(normalize(vec3(-pente * (1. - uDroit), 1.)), normalize(vec3(rot(-uA[i].x) * vec2(-.55, -.6), 1.)));
      face *= mix(1., .36 + ombrage * .92, .85 * (1. - .6 * uDroit)) * mix(vec3(1.), lumiere, .28 * (1. - uDroit));
      face *= 1. + .10 * (1. - smoothstep(0., uPas * 2.5, -bord));
      col = mix(col, face, dedans);
      /* le reflet se calcule à la place d'origine du tirage, même quand il a été redressé */
      vec2 d0 = uO[i].zw, q0 = n * d0;
      vec2 monde = uO[i].xy + rot(uA[i].y) * q0;
      vec2 ride = vec2(sin(n.y * 4.1 + n.x * 2.3 + float(i)), sin(n.x * 4.6 - n.y * 3.1)) * .006;
      vec3 N = normalize(vec3(rot(uA[i].y) * -(pente * (uMode > .5 ? .4 : .55) + ride), 1.));
      h = dedans > .5 ? miroir(monde, N) : h;
      if (dedans > .5) { surTirage = 1.; voile = 1.; }
    }

    /* coins de papier qui retiennent le tirage */
    float coin = (1. - smoothstep(0., .6, uDroit));
    if (coin > 0.) {
      vec2 k = d + u * .03 - abs(q);
      vec2 ko = d + u * .03 - abs(qo);
      float tri = max(k.x + k.y - u * .34, max(-k.x, -k.y));
      float trio = max(ko.x + ko.y - u * .34, max(-ko.x, -ko.y));
      col *= 1. - .22 * coin * (1. - smoothstep(0., u * .05, trio)) * smoothstep(0., uPas, tri);
      float a = coin * (1. - smoothstep(-uPas, uPas * .5, tri));
      if (a > 0.) {
        vec3 kraft = vec3(.86, .69, .44) * (1.08 - .28 * clamp((k.x + k.y) / (u * .34), 0., 1.) + t * .25);
        kraft *= 1. + .22 * (1. - smoothstep(0., uPas * 2.5, -tri)) - .12 * step(0., q.x * q.y);
        col = mix(col, kraft, a);
        if (a > .5) { surTirage = 0.; voile = .5; h = p; }
      }
    }

    /* la découpe trouvée */
    if (uCoupe > 0. && uMode < .5) {
      float tr = abs(boite(q, d + 7.));
      float pts = length(abs(q) - (d + 7.));
      float l = (1. - smoothstep(1., 2.2, tr)) * step(.38, fract((q.x + q.y) / 17.));
      l = max(l, 1. - smoothstep(6.5, 8., pts));
      col = mix(col, vec3(1., .91, .72), l * uCoupe);
    }
  }

  /* Reflet : en direct, ou pour chaque point la prise qui en a le moins */
  float g = 0., source = 0.;
  if (uMode > 1.5) {
    /* mesure : blanc là où un tirage reste sous le reflet dans toutes les prises */
    float mini = 2.;
    for (int i = 0; i < 5; i++) { if (i >= uNb) break; mini = min(mini, lampe(h - uPrise[i])); }
    sortie = vec4(vec3(surTirage * step(.48, mini)), 1.);
    return;
  }
  if (uMode > .5) {
    float x = p.x - uCoupe - (uTaille.y * .5 - p.y) * .16;
    g = fenetre(h) * (1. - smoothstep(-1., 1., x));
  } else {
    float direct = lampe(h - uLampe);
    float mini = 2.;
    for (int i = 0; i < 5; i++) {
      if (i >= uNb) break;
      float gi = lampe(h - uPrise[i]);
      if (gi < mini - .001) { mini = gi; source = float(i); }
    }
    float balai = uNb > 0 ? 1. - smoothstep(-2., 2., p.x + (p.y - uTaille.y * .5) * .2 - uFusion) : 0.;
    g = mix(direct, min(mini, 1.), balai);
    /* derrière le front de la fusion, la prise choisie pour chaque point */
    float front = uFusion - p.x - (p.y - uTaille.y * .5) * .2;
    if (balai > 0. && surTirage > .5) {
      float k = uCarte * (1. - smoothstep(0., uTaille.x * .3, front));
      vec3 teinte = uTeinte[int(source)];
      float gris = dot(col, vec3(.3, .6, .1));
      col = mix(col, teinte * (.28 + gris * .9), k * .78);
    }
    col += vec3(1., .93, .8) * uCarte * (1. - smoothstep(0., 3., abs(front))) * step(.5, float(uNb));
  }
  float eclat = g * voile;
  /* le bord du reflet garde la chaleur de l'ampoule */
  vec3 blanc = mix(vec3(1., .83, .6), vec3(1.04, .985, .915), smoothstep(.2, .85, g)) + t * .06 + grain * .03;
  col = mix(col, blanc, clamp(eclat * (surTirage > .5 ? 1. : .8), 0., 1.));

  if (uMode < .5) {
    /* contours des reflets déjà photographiés */
    for (int i = 0; i < 5; i++) {
      if (i >= uNb) break;
      vec2 d = h - uPrise[i];
      float l = (1. - smoothstep(.8, 2.4, abs(forme(d)))) * step(.34, fract(atan(d.y, d.x) * 7.));
      col = mix(col, uTeinte[i], l * uFantome * (surTirage > .5 ? 1. : .18));
    }
    /* ce qu'aucune prise ne montre */
    if (uAlerte > 0. && surTirage > .5 && uNb > 0) {
      float mini = 2.;
      for (int i = 0; i < 5; i++) { if (i >= uNb) break; mini = min(mini, lampe(h - uPrise[i])); }
      float z = smoothstep(.42, .5, mini);
      float raie = step(.5, fract((p.x + p.y) / 15.));
      col = mix(col, mix(vec3(1., .33, .08), vec3(.11, .05, .2), raie), z * uAlerte);
      col = mix(col, vec3(1., .33, .08), (1. - smoothstep(.0, .06, abs(mini - .46))) * uAlerte);
    }
  } else {
    /* la couture entre les deux moitiés */
    float x = p.x - uCoupe - (uTaille.y * .5 - p.y) * .16;
    col *= 1. - .35 * (1. - smoothstep(0., 26., x)) * step(0., x);
    col = mix(col, vec3(1., .93, .78), 1. - smoothstep(2., 3.2, abs(x)));
  }
  sortie = vec4(col + grain * .028, 1.);
}`;

let chargees = null;
const images = () => chargees ||= Promise.all(IMAGES.map(async n => {
  const i = new Image(); i.src = new URL(n + '.webp', RACINE); await i.decode(); return i;
})).catch(e => { chargees = null; throw e; });

/* Un canvas, son programme et ses textures */
function moteur(canvas, imgs) {
  const gl = canvas.getContext('webgl2', { antialias: false, powerPreference: 'low-power' });
  if (!gl) throw new Error('WebGL2 absent');
  const prog = gl.createProgram();
  for (const [type, src] of [[gl.VERTEX_SHADER, SOMMET], [gl.FRAGMENT_SHADER, FRAGMENT]]) {
    const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
    gl.attachShader(prog, s);
  }
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
  gl.useProgram(prog);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  imgs.forEach((img, i) => {
    gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, img);
    gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    const tour = i === 4 ? gl.REPEAT : gl.CLAMP_TO_EDGE;
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, tour); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, tour);
    gl.uniform1i(gl.getUniformLocation(prog, i === 4 ? 'uToile' : 'uT' + i), i);
  });
  const lieux = {}, lieu = n => lieux[n] ??= gl.getUniformLocation(prog, n);
  gl.uniform3fv(lieu('uTeinte'), COULEURS.flatMap(rgb));
  const ratios = imgs.slice(0, 4).map(i => i.width / i.height);
  let large = 0, haut = 0, dpr = 1;

  return {
    ratios,
    tailler(w, h) {
      large = w; haut = h; dpr = Math.min(devicePixelRatio || 1, 2, Math.sqrt(3.2e6 / (w * h || 1)));
      canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr);
    },
    /* etat : disposition des tirages et réglages ; petit : part de la définition, pour la mesure */
    peindre(e, petit = 1) {
      const vw = Math.round(canvas.width * petit), vh = Math.round(canvas.height * petit);
      gl.uniform2f(lieu('uTaille'), large, haut);
      gl.uniform1f(lieu('uPas'), large / vw);
      gl.viewport(0, 0, vw, vh);
      gl.uniform2f(lieu('uCam'), large / 2, haut / 2);
      gl.uniform1f(lieu('uHaut'), Math.min(large, haut) * .85);
      gl.uniform4fv(lieu('uP'), e.tirages.flatMap(t => [t.x, t.y, t.w / 2, t.h / 2]));
      gl.uniform4fv(lieu('uO'), e.origine.flatMap(t => [t.x, t.y, t.w / 2, t.h / 2]));
      gl.uniform2fv(lieu('uA'), e.tirages.flatMap((t, i) => [t.a, e.origine[i].a]));
      gl.uniform4fv(lieu('uC'), e.origine.flatMap(t => t.courbe));
      gl.uniform1f(lieu('uRayon'), e.rayon);
      gl.uniform2fv(lieu('uLampe'), e.lampe || [0, 0]);
      gl.uniform2fv(lieu('uFen'), e.fen || [0, 0]);
      const prises = e.prises || [];
      gl.uniform1i(lieu('uNb'), prises.length);
      if (prises.length) gl.uniform2fv(lieu('uPrise'), prises.flat());
      for (const [n, v] of [['uFusion', -1e5], ['uCarte', 0], ['uFantome', 0], ['uAlerte', 0], ['uDroit', 0], ['uCoupe', 0], ['uMode', 0]])
        gl.uniform1f(lieu(n), e[n.slice(1).toLowerCase()] ?? v);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    },
    /* Part des tirages que toutes les prises laissent sous le reflet, mesurée sur l'image calculée */
    perdu(e) {
      const petit = Math.min(1, 260 / canvas.width), vw = Math.round(canvas.width * petit), vh = Math.round(canvas.height * petit);
      this.peindre({ ...e, mode: 2 }, petit);
      const px = new Uint8Array(vw * vh * 4); gl.readPixels(0, 0, vw, vh, gl.RGBA, gl.UNSIGNED_BYTE, px);
      let n = 0;
      for (let i = 0; i < px.length; i += 4) if (px[i] > 128) n++;
      const surface = e.tirages.reduce((s, t) => s + t.w * t.h, 0) * (vw / large) ** 2;
      return n / surface;
    },
    detruire() { gl.getExtension('WEBGL_lose_context')?.loseContext(); },
  };
}

/* ---------- dispositions : des cases dessinées dans un cadre, puis mises à l'échelle ---------- */
const COURBES = [[1, 1, .05, .30], [1, -1, -.04, .22], [-1, 1, .06, .26], [-1, -1, -.035, .34]];
const ALBUM = {
  large: { w: 1190, h: 660, r: 150, cases: [[244, 182, 474, -.066], [642, 336, 402, .032], [958, 352, 476, .062], [262, 500, 404, .05]] },
  carree: { w: 990, h: 820, r: 172, cases: [[275, 212, 505, -.068], [760, 296, 372, .052], [270, 602, 462, .045], [720, 648, 480, -.045]] },
  haute: { w: 800, h: 1010, r: 146, cases: [[268, 192, 470, -.068], [606, 462, 340, .062], [222, 565, 390, -.05], [515, 838, 465, .045]] },
};
/* Hauteur d'un tirage de largeur w : la marge blanche est prise sur le petit côté */
const hauteur = (w, r) => { const b = 2 * BORD; return r >= 1 ? w / (r + 2 * b * (1 - r)) : w * (1 - 2 * b) / r + 2 * b * w; };

function album(ratios, zone, forme) {
  const f = ALBUM[forme], k = Math.min(zone.w / f.w, zone.h / f.h);
  /* place en trop sur les côtés : les tirages s'écartent au lieu de se serrer au centre */
  const large = Math.min(zone.w, f.w * k * 1.25), ecart = large / f.w;
  const dx = zone.x + (zone.w - large) / 2, dy = zone.y + (zone.h - f.h * k) / 2;
  const tirages = f.cases.map(([x, y, w, a], i) => ({ x: dx + x * ecart, y: dy + y * k, w: w * k, h: hauteur(w * k, ratios[i]), a, courbe: COURBES[i] }));
  return { forme, tirages, rayon: f.r * k, cadre: { x: dx, y: dy, w: large, h: f.h * k } };
}

/* Les tirages redressés : rangs et piles emboîtés, on garde le pavage qui montre les photos le plus en grand */
const rang = (...enfants) => ({ enfants }), pile = (...enfants) => ({ enfants, pile: true });
const PAVAGES = [rang(pile(0, rang(2, 3)), 1), rang(pile(0, 3), 1, 2), rang(pile(0, 2), pile(1, 3)), pile(0, rang(1, pile(2, 3))), rang(0, 1, 2, 3)];
function paver(tirages, zone) {
  const e = 22, somme = (l, f) => l.reduce((t, v) => t + f(v), 0);
  /* largeur d'un bloc de hauteur h : a × h + b, l'écart entre les photos compris */
  const loi = n => {
    if (typeof n === 'number') return [tirages[n].w / tirages[n].h, 0];
    const lois = n.enfants.map(loi), vide = e * (lois.length - 1);
    if (!n.pile) return [somme(lois, l => l[0]), somme(lois, l => l[1]) + vide];
    const s = somme(lois, l => 1 / l[0]);
    return [1 / s, (somme(lois, l => l[1] / l[0]) - vide) / s];
  };
  const essais = PAVAGES.map(n => {
    const [a, b] = loi(n), h = Math.min(zone.h, (zone.w - b) / a), w = a * h + b, out = [];
    const poser = (n, x, y, w, h) => {
      if (typeof n === 'number') { out[n] = { ...tirages[n], x: x + w / 2, y: y + h / 2, w, h, a: 0 }; return; }
      for (const c of n.enfants) {
        const [a, b] = loi(c), l = n.pile ? w : a * h + b, k = n.pile ? (w - b) / a : h;
        poser(c, x, y, l, k);
        if (n.pile) y += k + e; else x += l + e;
      }
    };
    poser(n, zone.x + (zone.w - w) / 2, zone.y + (zone.h - h) / 2, w, h);
    return { out, aire: somme(out, t => t.w * t.h) };
  });
  return essais.sort((x, y) => y.aire - x.aire)[0].out;
}

const adoucir = k => k < .5 ? 4 * k ** 3 : 1 - (-2 * k + 2) ** 3 / 2;
const borne = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const entre = (a, b, k) => a + (b - a) * k;

/* ---------- la démonstration ---------- */
export function monter(el, { calme = false } = {}) {
  el.insertAdjacentHTML('beforeend', `<canvas class="ph-gl" aria-hidden="true"></canvas>
    <button type="button" class="ph-lampe" aria-label="Lampe. Les flèches la déplacent, Entrée photographie."></button>
    <ol class="ph-film" aria-label="Prises"></ol>
    <div class="ph-bas">
      <p class="ph-dit" aria-live="polite"></p>
      <div class="ph-gestes">
        <button type="button" class="ph-prendre">Photographier</button>
        <button type="button" class="ph-auto">Faire les trois prises</button>
        <button type="button" class="ph-plus" hidden>Ajouter une prise</button>
        <button type="button" class="ph-garder" hidden>Découper quand même</button>
        <button type="button" class="ph-encore" hidden>Recommencer</button>
      </div>
    </div>
    <i class="ph-eclair" aria-hidden="true"></i>`);
  const $ = s => el.querySelector(s);
  const toile = $('.ph-gl'), bouton = $('.ph-lampe'), titre = $('.ph-titre'), dit = $('.ph-dit'), film = $('.ph-film'), bas = $('.ph-bas');
  const gestes = Object.fromEntries(['prendre', 'auto', 'plus', 'garder', 'encore'].map(n => [n, $('.ph-' + n)]));
  const feuille = el.closest('.affiche');

  let m, mort = false, etat, prises, attendues, plan, L = 0, H = 0, image = 0, minuteries = [], suite = [], taille;
  /* la lampe vit dans le cadre de l'album, de 0 à 1, pour survivre au changement de taille */
  const vise = { u: .52, v: .46 }, vraie = { ...vise };
  let touchee = false; /* tant qu'on n'y a pas touché, la lampe part posée sur un tirage */
  let enSerie = false; /* pendant les trois prises d'un coup, la lampe n'obéit qu'à la série */
  /* Grand portrait à la souris : c'est le format d'une image fixe. Les prises y sont déjà faites, le premier geste les efface. */
  const pose = matchMedia('(min-width: 900px) and (max-aspect-ratio: 4/5) and (hover: hover)').matches;
  const reglages = { fusion: -1e5, carte: 0, fantome: 0, alerte: 0, coupe: 0, droit: 0 };

  const point = ({ u, v }) => [plan.cadre.x + u * plan.cadre.w, plan.cadre.y + v * plan.cadre.h];
  const scene = () => {
    const k = adoucir(reglages.droit);
    const tirages = k ? plan.tirages.map((t, i) => { const c = plan.droits[i]; return { ...t, x: entre(t.x, c.x, k), y: entre(t.y, c.y, k), w: entre(t.w, c.w, k), h: entre(t.h, c.h, k), a: entre(t.a, 0, k) }; }) : plan.tirages;
    return { ...reglages, droit: k, tirages, origine: plan.tirages, rayon: plan.rayon, lampe: point(vraie), prises: prises.map(point) };
  };

  const peindre = () => {
    if (!m || !plan) return;
    m.peindre(scene());
    const [x, y] = point(vraie); bouton.style.translate = `${x}px ${y}px`;
    /* la case suivante du film sert de viseur */
    if (etat === 'jeu' && prises.length < attendues) copier(film.children[prises.length]);
  };
  /* Une seule boucle, arrêtée dès que plus rien ne bouge */
  const boucle = t => {
    image = 0;
    let encore = false;
    const du = vise.u - vraie.u, dv = vise.v - vraie.v;
    if (Math.abs(du) + Math.abs(dv) > .001) { vraie.u += du * .35; vraie.v += dv * .35; encore = true; } else Object.assign(vraie, vise);
    /* une fin de mouvement peut en lancer d'autres : la liste se relit à chaque tour */
    for (const a of [...suite]) {
      if (!suite.includes(a)) continue;
      a.debut ??= t;
      const k = borne((t - a.debut) / a.duree);
      reglages[a.nom] = entre(a.de, a.a, k);
      if (k === 1) { suite.splice(suite.indexOf(a), 1); a.fin?.(); }
    }
    peindre();
    if (encore || suite.length) relancer();
  };
  const relancer = () => { if (!image && !mort) image = requestAnimationFrame(boucle); };
  const mener = (nom, a, duree, fin) => {
    suite = suite.filter(s => s.nom !== nom);
    if (calme || !duree) { reglages[nom] = a; fin?.(); } else suite.push({ nom, de: reglages[nom], a, duree, fin });
    relancer();
  };
  const plusTard = (ms, f) => minuteries.push(setTimeout(f, calme ? 0 : ms));

  const dire = (texte, montre) => {
    const actif = document.activeElement;
    dit.textContent = texte;
    for (const [n, b] of Object.entries(gestes)) b.hidden = !montre.includes(n);
    /* au clavier, le geste qui disparaît passe la main au suivant */
    if (el.contains(actif) && (actif.hidden || actif === bouton && !montre.includes('prendre') || etat === 'alerte' && actif === gestes.encore)) gestes[montre[0]].focus({ preventScroll: true });
  };
  const cases = () => {
    film.style.setProperty('--n', attendues);
    film.innerHTML = Array.from({ length: 7 }, (_, i) => `<li ${i < attendues ? `style="--c:${COULEURS[i]}"` : 'aria-hidden="true"'}><canvas width="288"></canvas>${i < attendues ? `<b>${i + 1}</b>` : ''}</li>`).join('');
  };
  /* Une case du film montre la page entière, reflet compris */
  const copier = li => {
    const c = li.firstElementChild, x = c.getContext('2d'), k = toile.width / L, { cadre } = plan;
    const haut = Math.round(c.width * c.clientHeight / c.clientWidth) || 150; if (c.height !== haut) c.height = haut;
    const pas = Math.max(cadre.w / c.width, cadre.h / c.height), w = c.width * pas, h = c.height * pas;
    x.fillStyle = '#3a2363'; x.fillRect(0, 0, c.width, c.height);
    x.drawImage(toile, (cadre.x + (cadre.w - w) / 2) * k, (cadre.y + (cadre.h - h) / 2) * k, w * k, h * k, 0, 0, c.width, c.height);
  };
  const vignette = i => {
    m.peindre({ tirages: plan.tirages, origine: plan.tirages, rayon: plan.rayon, lampe: point(prises[i]) });
    copier(film.children[i]); film.children[i].classList.add('prise');
  };

  function prendre() {
    if (etat !== 'jeu' || !plan || prises.length >= attendues) return;
    touchee = true;
    Object.assign(vraie, vise);
    prises.push({ ...vise });
    vignette(prises.length - 1);
    reglages.fantome = 1;
    feuille.classList.remove('ph-flash'); void el.offsetWidth; if (!calme) feuille.classList.add('ph-flash');
    peindre();
    const n = prises.length;
    if (n < attendues) dire(n === 1 ? 'Le pointillé garde la place du reflet. Déplacez la lampe, puis reprenez.' : 'Encore une prise, avec le reflet ailleurs.', enSerie ? ['encore'] : ['prendre', 'encore']);
    else fusionner();
  }

  function fusionner() {
    etat = 'fusion';
    const manque = m.perdu(scene()) > .006;
    dire('Pour chaque point, la prise sans reflet.', ['encore']);
    titre.textContent = 'Une seule image.';
    reglages.carte = 1;
    reglages.fusion = -L * .2;
    plusTard(250, () => mener('fusion', L * 1.45, 1500, () => {
      mener('carte', 0, 400);
      if (manque) {
        etat = 'alerte';
        titre.textContent = 'Il manque une vue.';
        mener('fantome', .35, 300); mener('alerte', 1, 300);
        dire('Sous les rayures, aucune prise ne montre l’image. Rien n’y est inventé.', attendues < 5 ? ['plus', 'garder', 'encore'] : ['garder', 'encore']);
      } else plusTard(350, decouper);
    }));
  }

  function decouper() {
    etat = 'decoupe';
    dire('Découpe et redressement.', ['encore']);
    mener('fantome', 0, 250);
    mener('coupe', 1, 450, () => plusTard(150, () => mener('droit', 1, 950, () => {
      etat = 'fini';
      mener('coupe', .0, 700);
      titre.textContent = reglages.alerte ? 'Une zone reste signalée.' : 'Sans reflet.';
      dire(reglages.alerte ? 'La partie rayée n’a été vue par aucune prise.' : 'Les prises se complètent. Chaque photo est découpée et redressée.', ['encore']);
    })));
  }

  function recommencer() {
    minuteries.forEach(clearTimeout); minuteries = []; suite = [];
    etat = 'jeu'; prises = []; attendues = 3; enSerie = false; el.classList.remove('pose');
    Object.assign(reglages, { fusion: -1e5, carte: 0, fantome: 0, alerte: 0, coupe: 0, droit: 0 });
    titre.textContent = 'Une prise ne suffit pas.';
    cases();
    dire('Déplacez la lampe : le reflet glisse et cache ce qu’il couvre.', ['prendre', 'auto']);
    relancer();
  }

  /* Trois places où les reflets ne se recouvrent pas */
  const places = () => ({ large: [[.14, .22], [.85, .34], [.47, .87]], carree: [[.14, .12], [.88, .34], [.3, .9]], haute: [[.1, .08], [.92, .44], [.1, .92]] })[plan.forme];

  function poser() {
    cases();
    etat = 'pose'; prises = places().map(([u, v]) => ({ u, v }));
    Object.assign(vraie, Object.assign(vise, prises[1]));
    reglages.fantome = 1; el.classList.add('pose');
    dire('Trois prises, le reflet à trois places. Pour chaque point, PhotoZo garde une prise qui n’en a pas.', []);
  }

  function auto() {
    recommencer(); touchee = true; enSerie = true;
    dire('Trois prises, le reflet à trois places.', ['encore']);
    places().forEach(([u, v], i) => {
      plusTard(120 + i * 540, () => { Object.assign(vise, { u, v }); relancer(); });
      plusTard(520 + i * 540, () => { prendre(); enSerie = i < 2; });
    });
    if (calme) peindre();
  }

  const placer = (x, y) => {
    if (enSerie) return;
    if (etat === 'pose') recommencer();
    if (etat !== 'jeu') return;
    touchee = true;
    vise.u = borne((x - plan.cadre.x) / plan.cadre.w, .04, .96);
    vise.v = borne((y - plan.cadre.y) / plan.cadre.h, .06, .94);
    if (calme) Object.assign(vraie, vise);
    relancer();
  };
  const ici = ev => { const r = toile.getBoundingClientRect(); return [ev.clientX - r.left, ev.clientY - r.top]; };
  const dansLeCadre = ([x, y]) => plan && y > plan.cadre.y - 30 && y < plan.cadre.y + plan.cadre.h + 30;

  let appui = null;
  toile.addEventListener('pointermove', ev => { if (ev.pointerType === 'mouse') { if (dansLeCadre(ici(ev))) placer(...ici(ev)); } else if (appui) placer(...ici(ev)); });
  toile.addEventListener('pointerdown', ev => { appui = [ev.clientX, ev.clientY]; });
  toile.addEventListener('pointercancel', () => { appui = null; });
  toile.addEventListener('pointerup', ev => {
    if (!appui) return;
    const court = Math.hypot(ev.clientX - appui[0], ev.clientY - appui[1]) < 10; appui = null;
    if (!court || enSerie || !dansLeCadre(ici(ev))) return;
    placer(...ici(ev));
    if (ev.pointerType === 'mouse') prendre();
  });
  let tenue = null, glisse = false;
  bouton.addEventListener('pointerdown', ev => { tenue = [ev.clientX, ev.clientY]; glisse = false; bouton.setPointerCapture(ev.pointerId); });
  bouton.addEventListener('pointermove', ev => {
    if (!tenue) return;
    if (Math.hypot(ev.clientX - tenue[0], ev.clientY - tenue[1]) > 5) glisse = true;
    if (glisse) placer(...ici(ev));
  });
  for (const n of ['pointerup', 'pointercancel']) bouton.addEventListener(n, () => { tenue = null; });
  bouton.addEventListener('click', () => { if (!glisse && !enSerie) prendre(); glisse = false; });
  bouton.addEventListener('keydown', ev => {
    const d = { ArrowLeft: [-.07, 0], ArrowRight: [.07, 0], ArrowUp: [0, -.09], ArrowDown: [0, .09] }[ev.key];
    if (!d) return;
    ev.preventDefault();
    placer(...point({ u: vise.u + d[0], v: vise.v + d[1] }));
  });
  gestes.prendre.addEventListener('click', () => { if (!enSerie) prendre(); });
  gestes.auto.addEventListener('click', auto);
  gestes.encore.addEventListener('click', () => { recommencer(); bouton.focus({ preventScroll: true }); });
  gestes.garder.addEventListener('click', decouper);
  gestes.plus.addEventListener('click', () => {
    /* la lampe part d'elle-même là où une prise de plus révèle le mieux ce qui manque */
    const reste = ([u, v]) => m.perdu({ ...scene(), prises: [...prises, { u, v }].map(point) });
    const [u, v] = [[.12, .15], [.88, .15], [.12, .85], [.88, .85], [.5, .1], [.5, .9]].map(p => [...p, reste(p)]).sort((a, b) => a[2] - b[2])[0];
    etat = 'jeu'; attendues++; touchee = true;
    reglages.fusion = -1e5; reglages.alerte = 0; reglages.fantome = 1;
    cases(); prises.forEach((_, i) => vignette(i));
    titre.textContent = 'Encore une vue.';
    dire('La lampe s’est écartée des rayures. Photographiez.', ['prendre', 'encore']);
    Object.assign(vise, { u, v });
    relancer(); bouton.focus({ preventScroll: true });
  });

  const caler = () => {
    if (!m || mort) return;
    const r = el.getBoundingClientRect(); if (!r.width || !r.height) return;
    const cle = `${el.clientWidth}x${el.clientHeight}`;
    L = el.clientWidth; H = el.clientHeight;
    if (cle !== taille) { taille = cle; m.tailler(L, H); }
    /* la page occupe ce que laissent le titre, le film (debout ou couché) et la phrase ; elle déborde un peu des côtés */
    const haut = titre.offsetTop + titre.offsetHeight, debout = film.offsetHeight > film.offsetWidth;
    const zone = { x: -L * .025, y: haut + H * .008 };
    zone.w = (debout ? film.offsetLeft : L * 1.025) - zone.x;
    zone.h = Math.min(bas.offsetTop, debout ? H : film.offsetTop) - H * .014 - zone.y;
    /* la disposition suit la place qui reste, et non la forme de l'écran */
    const allure = zone.w / zone.h, forme = debout || allure > 1.45 ? 'large' : allure > .95 ? 'carree' : 'haute';
    plan = album(m.ratios, zone, forme);
    if (!touchee) Object.assign(vraie, Object.assign(vise, { large: { u: .52, v: .46 }, carree: { u: .72, v: .36 }, haute: { u: .7, v: .42 } }[forme]));
    const marge = L * .03;
    const dessus = Math.max(zone.y + 10, 102); /* sous l'en-tête du site */
    plan.droits = paver(plan.tirages, { x: marge, y: dessus, w: (debout ? film.offsetLeft : L) - 2 * marge, h: zone.y + zone.h - 10 - dessus });
    if (pose && !touchee) poser();
    prises.forEach((_, i) => vignette(i));
    peindre();
  };
  const guet = new ResizeObserver(caler);

  images().then(imgs => {
    if (mort) return;
    m = moteur(toile, imgs);
    recommencer();
    el.classList.add('prete');
    guet.observe(el); guet.observe(bas); guet.observe(film);
    document.fonts?.ready.then(caler);
  }).catch(err => { console.error(err); panne(el); });

  return {
    detruire() {
      mort = true; guet.disconnect(); cancelAnimationFrame(image); minuteries.forEach(clearTimeout); m?.detruire();
    },
  };
}

/* ---------- la dernière affiche : la page à moitié avec reflet, à moitié propre ---------- */
export function monterFin(el, { calme = false } = {}) {
  el.insertAdjacentHTML('beforeend', '<canvas class="ph-gl" aria-hidden="true"></canvas>');
  const toile = el.firstElementChild, feuille = el.closest('.affiche');
  const avec = feuille.querySelector('.ph-avec');
  let m, mort = false, image = 0, plan, L = 0, H = 0, part = calme ? .5 : .03, vise = .5, vu = calme;

  const peindre = () => {
    if (!m || !plan) return;
    m.peindre({ ...plan, origine: plan.tirages, mode: 1, coupe: L * part });
  };
  const boucle = () => {
    image = 0;
    part += (vise - part) * .09;
    if (Math.abs(vise - part) < .002) part = vise;
    peindre();
    if (part !== vise) relancer();
  };
  const relancer = () => { if (!image && !mort && vu) image = requestAnimationFrame(boucle); };

  const caler = () => {
    if (!m || mort || !el.clientWidth) return;
    L = el.clientWidth; H = el.clientHeight;
    m.tailler(L, H);
    /* un seul tirage, plus grand que la feuille, et le bord de ses voisins ; largeurs et places en part de la feuille */
    const r = L / H;
    const f = r >= 1.05 ? { w: .93, haut: -.035, rayon: .11, fen: [.285, .265], a: -.045, voisins: [[-.02, .86, .3, .09], [1.03, .3, .34, -.08], [.98, .92, .36, .07]] }
      : r > .65 ? { w: 1.16, haut: -.01, rayon: .16, fen: [.24, .215], a: -.05, voisins: [[.02, .8, .5, .06], [.98, .02, .4, .08], [.9, .82, .6, -.06]] }
        : { w: 1.2, haut: .13, rayon: .17, fen: [.23, .265], a: -.055, voisins: [[.1, .64, .6, .07], [.95, .1, .55, .1], [.95, .62, .62, -.05]] };
    const w = f.w * L, h = hauteur(w, m.ratios[0]);
    const grand = { x: L / 2, y: H * f.haut + h / 2, w, h, a: f.a, courbe: COURBES[0] };
    const voisins = f.voisins.map(([x, y, l, a], i) => ({ x: x * L, y: y * H, w: l * L, h: hauteur(l * L, m.ratios[i + 1]), a, courbe: COURBES[i + 1] }));
    plan = { tirages: [grand, ...voisins], rayon: f.rayon * L, fen: [f.fen[0] * L, f.fen[1] * H] };
    peindre();
  };
  const guet = new ResizeObserver(caler);
  const entree = new IntersectionObserver(([e]) => { if (e.isIntersecting) { vu = true; relancer(); } }, { threshold: .55 });

  const suivre = ev => {
    if (ev.pointerType !== 'mouse' && !ev.buttons) return;
    const r = toile.getBoundingClientRect();
    vise = borne((ev.clientX - r.left) / r.width - (r.height / 2 - (ev.clientY - r.top)) * .16 / r.width, .03, .97);
    avec.style.opacity = vise < .2 ? 0 : '';
    relancer();
  };
  feuille.addEventListener('pointermove', suivre);

  images().then(imgs => {
    if (mort) return;
    m = moteur(toile, imgs);
    guet.observe(el); entree.observe(el);
  }).catch(err => { console.error(err); el.classList.add('en-panne'); });

  return { detruire() { mort = true; guet.disconnect(); entree.disconnect(); cancelAnimationFrame(image); feuille.removeEventListener('pointermove', suivre); m?.detruire(); } };
}
