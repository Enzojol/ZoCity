// Le corps de verre de Gymzo, recomposé à partir de vues : le modèle reste dans l'application, le site n'en a que des images.
//
// Chaque vue (gymzo/<jeu>/<nom>.webp) est faite de deux WebP bout à bout :
//   une planche de poids en gris, qui dit combien chaque encre pèse dans chaque pixel ;
//   la carte des muscles, sans perte, à demi-taille (douze fois le numéro).
// Les encres se choisissent ici : la même vue sert de jour, de nuit et à tous les niveaux de travail.
// Un demi-tour est enregistré, l'autre est son miroir. gymzo/vues.json donne les cadres et les repères des étiquettes.
//
// const corps = creerCorps(canvas, { theme: 'jour' | 'nuit' | {…}, calme, cadre: { hauteur, x, y } });
// await corps.pret;
// corps.allumer('chest', 0.6);   // orange : entamé ; 1 : rose, objectif atteint
// corps.tourner(Math.PI, true);  // radians, 0 de face ; true : en douceur
// corps.viser('chest');          // tourne et s'approche ; viser(null) revient
// corps.taille();                // à rappeler quand le canvas change de taille
// apres : fonction appelée après chaque image, pour les étiquettes qui suivent le corps.
//
// Rien ne tourne en boucle : une image n'est dessinée que si quelque chose bouge.

export const NOMS = {
  neck: 'Cou', traps: 'Trapèzes', shoulders: 'Épaules', chest: 'Pectoraux', 'serratus anterior': 'Dentelé antérieur',
  'upper back': 'Haut du dos', lats: 'Grands dorsaux', biceps: 'Biceps', triceps: 'Triceps',
  forearms: 'Avant-bras', abdominals: 'Abdominaux', obliques: 'Obliques', 'lower back': 'Lombaires',
  glutes: 'Fessiers', abductors: 'Abducteurs', adductors: 'Adducteurs', quadriceps: 'Quadriceps',
  hamstrings: 'Ischio-jambiers', calves: 'Mollets',
};

const THEMES = {
  jour: { verre: '#857865', fil: '#6b5f4e', halo: .55, entame: '#ff5a1f', objectif: '#ff1f5a' },
  nuit: { verre: '#cfc6f2', fil: '#efe9dc', halo: 1, entame: '#ff5a1f', objectif: '#ff1f3d' },
};

const PLACES = 20, ADRESSE = new URL('./gymzo/', import.meta.url);
// Hauteur du corps dans les vues entières, en pixels, et pixels d'écran qu'un pixel de vue peut couvrir sans flou.
const CORPS = { petit: 640, grand: 1180 }, NET = 1.3;
// Vues gardées prêtes à dessiner ; les autres restent compressées.
const PRETES = { petit: 18, grand: 10 };
// Attentes avant de redemander un fichier, tant que rien n'est à l'écran.
const RELANCES = [600, 2000];

const VUE_V = /* glsl */ `#version 300 es
uniform vec4 uCadre;   // coin et taille sur l'écran, de -1 à 1
uniform float uMiroir;
out vec2 vLieu;
void main() {
  vec2 c = vec2(gl_VertexID & 1, gl_VertexID >> 1);
  vLieu = vec2(mix(c.x, 1.0 - c.x, uMiroir), c.y);
  gl_Position = vec4(uCadre.xy + c * uCadre.zw, 0.0, 1.0);
}`;

const VUE_F = /* glsl */ `#version 300 es
precision highp float;
precision highp int;
uniform sampler2D uPlanche;
uniform highp usampler2D uNumeros;
uniform vec4 uMuscles[${PLACES}];   // couleur, niveau
uniform vec2 uReste[${PLACES}];     // mis en retrait, éclat d'une série ajoutée
uniform vec2 uVue;                  // taille de la vue en pixels
uniform float uPas;                 // pixels de vue par pixel d'écran
uniform vec3 uVerre, uFil;
uniform float uHalo, uVise;
in vec2 vLieu;
out vec4 sortie;
// Une case de la planche : son coin et sa réduction, en largeurs et hauteurs de vue.
float case_(vec2 coin, float part) {
  vec2 p = clamp(vLieu * uVue * part, vec2(0.5), uVue * part - 0.5);
  return textureLod(uPlanche, (coin * uVue + p) / (uVue * vec2(3.75, 1.0)), 0.0).r;
}
float point(float rang, vec2 p) {
  p = clamp(p, vec2(0.5), uVue - 0.5);
  return textureLod(uPlanche, vec2(rang * uVue.x + p.x, p.y) / (uVue * vec2(3.75, 1.0)), 0.0).r;
}
// Les traits fins, sans flou : quatre points quand la vue est réduite, une courbe de Catmull-Rom quand elle est agrandie.
float trait(float rang) {
  vec2 p = vLieu * uVue;
  if (uPas > 1.1) {
    float e = uPas * 0.25;
    return (point(rang, p + e) + point(rang, p - e) + point(rang, p + vec2(e, -e)) + point(rang, p + vec2(-e, e))) * 0.25;
  }
  vec2 c = floor(p - 0.5) + 0.5, f = p - c;
  vec2 w0 = f * (-0.5 + f * (1.0 - 0.5 * f)), w1 = 1.0 + f * f * (-2.5 + 1.5 * f);
  vec2 w2 = f * (0.5 + f * (2.0 - 1.5 * f)), w3 = f * f * (-0.5 + 0.5 * f), w12 = w1 + w2, m = c + w2 / w12;
  vec4 v = vec4(point(rang, vec2(m.x, c.y - 1.0)) * w12.x * w0.y, point(rang, vec2(c.x - 1.0, m.y)) * w0.x * w12.y,
    point(rang, vec2(c.x + 2.0, m.y)) * w3.x * w12.y, point(rang, vec2(m.x, c.y + 2.0)) * w12.x * w3.y);
  float ici = w12.x * w12.y, tout = ici + w12.x * w0.y + w0.x * w12.y + w3.x * w12.y + w12.x * w3.y;
  return clamp((point(rang, m) * ici + v.x + v.y + v.z + v.w) / tout, 0.0, 1.0);
}
float propre(float x) { return max(x - 0.012, 0.0) * 1.012; }
void main() {
  float verre = propre(trait(0.0)) * 0.75, fil = propre(trait(1.0)), fibres = propre(trait(2.0)) * 0.6;
  float dense = propre(case_(vec2(3.0, 0.0), 0.5)) * 0.8;
  float blanc = propre(case_(vec2(3.0, 0.5), 0.5)) * 0.5;
  float coeur = case_(vec2(3.5, 0.0), 0.25), epais = case_(vec2(3.5, 0.25), 0.25);
  float nu = case_(vec2(3.5, 0.5), 0.25);   // fils de la tête, des mains et des pieds : ils ne se teintent pas

  // Les quatre numéros voisins se partagent le pixel : pas de marches entre deux muscles.
  ivec2 fin = ivec2(uVue * 0.5) - 1;
  vec2 q = vLieu * uVue * 0.5 - 0.5, f = fract(q);
  vec3 teinte = vec3(0.0); vec2 reste = vec2(0.0); float niveau = 0.0, somme = 1e-4;
  for (int i = 0; i < 4; i++) {
    ivec2 d = ivec2(i & 1, i >> 1);
    int m = int(texelFetch(uNumeros, clamp(ivec2(floor(q)) + d, ivec2(0), fin), 0).r);
    float part = (d.x == 1 ? f.x : 1.0 - f.x) * (d.y == 1 ? f.y : 1.0 - f.y), force = part * (uMuscles[m].a + uReste[m].y + 1e-3);
    niveau += part * uMuscles[m].a; reste += part * uReste[m];
    teinte += force * uMuscles[m].rgb; somme += force;
  }
  teinte /= somme;

  // La couleur part du cœur du muscle et le remplit avec le travail.
  float bord = 0.78 + 0.22 * smoothstep(0.05, 0.75, coeur);
  float plein = niveau * mix(0.15 + 1.1 * smoothstep(0.2, 0.8, coeur), bord, niveau) / bord;
  // L'encre est rangée à demi-taille : les fibres, qui sont plus denses, lui rendent son grain.
  float socle = 0.45 + 0.26 * epais, ventre = smoothstep(0.08, 0.3, epais), brin = 0.28, grain = dense;
  for (int i = 0; i < 3; i++) {
    grain = dense * (socle + 0.28 * brin) / (socle + 0.078);
    brin = mix(0.28, clamp((fibres / max(grain * epais, 0.02) - 0.1) / 1.1, 0.0, 1.2), ventre);
  }
  dense = grain;
  float clair = min(fibres / max(dense, 0.02), 1.0);
  dense = min(dense * plein, 1.0);
  vec3 chaud = teinte + (1.0 - teinte) * vec3(0.0, 0.5, 0.4 * (0.45 + teinte.b));
  vec3 encre = mix(teinte, chaud, clair * niveau * (0.55 + 0.45 * uHalo));
  encre = mix(encre, vec3(1.0), 0.34 * smoothstep(0.93, 1.0, niveau) * epais * uHalo * uHalo);

  // Ce qui reste de verre et de fil : la couleur les recouvre, et le fil prend la teinte de son muscle.
  float choisi = uVise * (1.0 - reste.x);
  verre *= (1.0 - 0.8 * niveau) * (1.0 - 0.35 * dense) * (1.0 - 0.42 * reste.x) * (1.0 - 0.06 * uVise);
  verre += choisi * (1.0 - niveau) * (0.34 * brin * epais + 0.12 * verre);
  fil *= 1.0 - 0.3 * uVise;
  blanc *= (1.0 - 0.3 * niveau) * (1.0 - 0.5 * reste.x);
  vec4 c = vec4(mix(uVerre, uFil, 0.6 * choisi), 1.0) * verre + vec4(encre, 1.0) * dense + vec4(blanc);
  c = c * (1.0 - fil) + vec4(mix(uFil, mix(teinte, vec3(1.0), 0.55), 0.75 * niveau * (1.0 - nu)), 1.0) * fil;
  // Une série ajoutée : la lumière court dans les fibres avant que la couleur s'installe.
  c = mix(c, vec4(chaud, 1.0), min(reste.y * epais * (0.45 + 0.7 * brin), 1.0) * smoothstep(0.0, 0.3, coeur) * (1.0 - fil));
  c.rgb += teinte * epais * min(dense / (0.41 + 0.26 * epais + 0.28 * brin), 1.0) * uHalo * (0.3 + 0.5 * reste.y);
  sortie = min(c, 1.0);
}`;

// Pose le corps sur la page, avec la lumière que les muscles jettent autour d'eux.
const PAGE_V = `#version 300 es
void main() { gl_Position = vec4(vec2(gl_VertexID & 1, gl_VertexID >> 1) * 4.0 - 1.0, 0.0, 1.0); }`;
const PAGE_F = /* glsl */ `#version 300 es
precision highp float;
uniform sampler2D uImage;
uniform vec2 uEcran;
uniform float uHaut, uHalo;
out vec4 sortie;
vec3 flou(vec2 uv, float n) {
  vec2 r = exp2(n) / uEcran, s = vec2(-r.x, r.y);
  return (textureLod(uImage, uv, n).rgb * 2.0
    + textureLod(uImage, uv + r * vec2(1.0, 0.41), n).rgb + textureLod(uImage, uv - r * vec2(1.0, 0.41), n).rgb
    + textureLod(uImage, uv + s * vec2(0.41, 1.0), n).rgb + textureLod(uImage, uv - s * vec2(0.41, 1.0), n).rgb) / 6.0;
}
float chaleur(vec3 c) { return c.r - max(c.b, c.g * 0.6); }
void main() {
  vec2 uv = gl_FragCoord.xy / uEcran;
  vec4 p = textureLod(uImage, uv, 0.0);
  float n = log2(max(uHaut * 0.008, 1.0));
  vec3 halo = flou(uv, n) * 0.40 + flou(uv, n + 1.5) * 0.34 + flou(uv, n + 3.0) * 0.26;
  halo *= smoothstep(0.02, 0.30, chaleur(halo)) * uHalo;
  vec3 c = p.rgb + halo * (1.0 - 0.75 * smoothstep(0.05, 0.30, chaleur(p.rgb))) * (1.0 - p.rgb);
  sortie = vec4(c, max(p.a, max(c.r, max(c.g, c.b))));
}`;

/** Ressort sans rebond, stable quel que soit l'intervalle entre deux images. */
class Ressort {
  constructor(x, duree = .42, jeu = 1e-3) { Object.assign(this, { x, but: x, v: 0, duree, jeu }); }
  avancer(dt) {
    const w = 2 / this.duree, e = Math.exp(-w * dt), d = this.x - this.but, t = (this.v + w * d) * dt;
    this.v = (this.v - w * t) * e;
    this.x = this.but + (d + t) * e;
    if (Math.abs(this.x - this.but) < this.jeu && Math.abs(this.v) < this.jeu * 10) this.poser(this.but);
    return this.x !== this.but;
  }
  poser(x) { this.x = this.but = x; this.v = 0; }
}

/** Décode un WebP sans laisser le navigateur retoucher ses valeurs. */
async function decoder(blob) {
  try { return await createImageBitmap(blob, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }); }
  catch {
    const image = new Image(), url = URL.createObjectURL(blob);
    image.src = url;
    try { await image.decode(); } finally { URL.revokeObjectURL(url); }
    return image;
  }
}

export function creerCorps(toile, { theme = 'jour', calme = false, cadre = {}, ratio, apres } = {}) {
  const gl = toile.getContext('webgl2', { alpha: true, antialias: false, depth: false, powerPreference: 'high-performance' });
  if (!gl) throw new Error('WebGL 2 absent');
  const coupure = new AbortController();
  const rgb = hex => [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255);
  const places = Array.from({ length: PLACES }, () => ({
    niveau: new Ressort(0, .5), retrait: new Ressort(0, .3), eclat: new Ressort(0, .55), teinte: [0, 0, 0],
  }));
  const uMuscles = new Float32Array(PLACES * 4), uReste = new Float32Array(PLACES * 2);

  let theme_, carnet = null, vise = null, base = 0, detruit = false;
  let image = 0, avant = 0, large = 1, haut = 1, pixel = 1, sens = 1;
  let place = { hauteur: .92, x: .5, y: .5, ...cadre };
  const angle = new Ressort(0, .42), zoom = new Ressort(1, .42), regard = new Ressort(0, .42, 1e-4), fondu = new Ressort(0, .12, 5e-3);

  // ---------- les vues : téléchargées une fois, décodées à la demande ----------
  // Une vue : { cle, cadre, octets (promesse), arrivee, pret (promesse), planche, numeros, lus, usage }
  const vues = new Map();
  let compte = 0, vue = null, proche = null, telechargements = 0, decodages = 0, premiere, echec;
  const pret = new Promise((ok, non) => { premiere = ok; echec = non; });

  const pasDe = () => carnet.pas * Math.PI / 180;
  /** L'angle de la vue la plus proche : visé tel quel, la dernière vue arrive pendant le mouvement et non après. */
  const cran = a => Math.round(a / pasDe()) * pasDe();
  const jeuBase = () => haut * place.hauteur > 430 || haut * place.hauteur * pixel > CORPS.petit * NET ? 'grand' : 'petit';
  /** Rapprochement au-delà duquel un jeu de vues entières devient flou. */
  const limite = jeu => CORPS[jeu] * NET / (haut * place.hauteur * pixel);
  const tour = a => a - Math.round(a / (2 * Math.PI)) * 2 * Math.PI;
  /** Vue du tour pour un angle : son rang, et le miroir quand le corps se tourne de l'autre côté. */
  const rangDe = a => { const t = tour(a); return { rang: Math.round(Math.abs(t) / pasDe()), miroir: t > 0 }; };
  const cleTour = (jeu, rang) => `${jeu}/${String(rang * carnet.pas).padStart(3, '0')}`;

  function fiche(cle) {
    let v = vues.get(cle);
    if (!v) {
      const [jeu, nom] = cle.split('/');
      const cadre_ = jeu === 'pres' ? carnet.pres[nom.replace('-', ' ')].slice(3) : carnet[jeu][+nom / carnet.pas];
      vues.set(cle, v = { cle, jeu, rang: jeu === 'pres' ? -1 : +nom / carnet.pas, l: cadre_[0], h: cadre_[1], boite: cadre_.slice(2).map(x => x / 1e4), usage: 0 });
    }
    return v;
  }
  async function chercher(nom, lire) {
    for (let essai = 0; ; essai++) {
      try {
        const reponse = await fetch(new URL(nom, ADRESSE), { signal: coupure.signal });
        if (!reponse.ok) throw new Error(`${nom} : ${reponse.status}`);
        return await lire(reponse);
      } catch (e) {
        if (vue || essai === RELANCES.length || coupure.signal.aborted) throw e;
        await new Promise(ok => setTimeout(ok, RELANCES[essai]));
      }
    }
  }
  function telecharger(cle) {
    const v = fiche(cle);
    return v.octets ??= (async () => {
      telechargements++;
      try {
        const tout = await chercher(`${cle}.webp`, r => r.arrayBuffer()), n = new DataView(tout).getUint32(4, true) + 8;
        v.arrivee = [tout.slice(0, n), tout.slice(n)].map(o => new Blob([o], { type: 'image/webp' }));
        return v.arrivee;
      } catch (e) { v.octets = null; v.manque = performance.now() + 5000; throw e; }
      finally { telechargements--; }
    })();
  }
  const lecture = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
  function preparer(cle) {
    const v = fiche(cle);
    if (v.planche) return Promise.resolve(v);
    return v.pret ??= (async () => {
      const blobs = v.arrivee ?? await telecharger(cle);
      decodages++;
      try {
        const [planche, carte] = await Promise.all(blobs.map(decoder));
        if (detruit || gl.isContextLost()) return null;
        // Les numéros sont relus un à un : ils servent aussi à savoir quel muscle est sous le doigt.
        const [l, h] = [v.l / 2, v.h / 2];
        lecture.canvas.width = l; lecture.canvas.height = h;
        lecture.drawImage(carte, 0, 0);
        const lus = lecture.getImageData(0, 0, l, h).data, numeros = new Uint8Array(l * h);
        for (let i = 0; i < numeros.length; i++) numeros[i] = Math.min(Math.max(Math.round(lus[i * 4] / 12) - 1, 0), PLACES - 1);
        v.lus = numeros;
        v.numeros = texture(gl.NEAREST);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8UI, l, h, 0, gl.RED_INTEGER, gl.UNSIGNED_BYTE, numeros);
        v.planche = texture(gl.LINEAR);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, gl.RED, gl.UNSIGNED_BYTE, planche);
        planche.close?.(); carte.close?.();
        v.usage = ++compte;
        return v;
      } finally { decodages--; v.pret = null; }
    })();
  }
  function texture(filtre) {
    const t = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    for (const [quoi, x] of [[gl.TEXTURE_MIN_FILTER, filtre], [gl.TEXTURE_MAG_FILTER, filtre], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]])
      gl.texParameteri(gl.TEXTURE_2D, quoi, x);
    return t;
  }
  const oublier = v => { gl.deleteTexture(v.planche); gl.deleteTexture(v.numeros); v.planche = v.numeros = v.lus = null; };

  /** La vue de repos la plus nette : de près, un muscle a la sienne, ou celle du grand jeu sur un petit écran. */
  function cleProche() {
    if (!vise || !carnet) return null;
    const [degres, pres] = carnet.pres[vise], jeu = jeuBase();
    if (limite(jeu) >= pres) return null;
    return jeu === 'petit' && limite('grand') >= pres ? cleTour('grand', degres / carnet.pas) : `pres/${vise.replace(' ', '-')}`;
  }

  /** Décode ce qui va servir, puis télécharge le reste du tour : l'angle visé d'abord, ensuite du plus espacé au plus fin. */
  function prevoir() {
    if (!carnet || detruit || gl.isContextLost()) return;
    const jeu = jeuBase(), nombre = carnet[jeu].length, ici = rangDe(angle.x), la = rangDe(angle.but), bouge = angle.x !== angle.but || prevoir.vite;
    const suivre = (p, suite) => p.catch(e => { if (!detruit && !vue) echec(e); }).then(() => { if (!detruit) suite(); });
    const absente = v => v.manque > performance.now();
    const cles = [cleTour(jeu, ici.rang)];
    for (let i = 1; i <= (bouge ? 4 : 1); i++) cles.push(cleTour(jeu, rangDe(angle.x + sens * i * pasDe()).rang));
    if (bouge) cles.push(cleTour(jeu, la.rang)); else cles.push(cleTour(jeu, rangDe(angle.x - sens * pasDe()).rang));
    const p = cleProche();
    if (p) cles.splice(1, 0, p);
    const utiles = new Set(cles);
    cles.forEach((cle, i) => {
      const v = fiche(cle);
      if (v.planche || v.pret || decodages >= 3 || absente(v)) return;
      // Sans la première vue, rien d'autre ne part ; en route, une vue absente ne se demande que si elle sera vue.
      if (!v.arrivee && !((i === 0 && !(vue && bouge)) || cle === p || (vue && cle === cleTour(jeu, la.rang)))) return;
      suivre(preparer(cle), demander);
    });
    const gardees = [...vues.values()].filter(v => v.planche && v !== vue && v !== proche && !utiles.has(v.cle)).sort((a, b) => a.usage - b.usage);
    for (let trop = gardees.length + utiles.size - PRETES[jeu]; trop > 0 && gardees.length; trop--) oublier(gardees.shift());

    if (!vue) return;
    const centre = la.rang;
    for (let ecart = 8; ecart >= 1 && telechargements < 4; ecart /= 2) {
      const manquent = [];
      for (let r = 0; r < nombre; r += ecart) { const v = fiche(cleTour(jeu, r)); if (!v.octets && !absente(v)) manquent.push(r); }
      manquent.sort((a, b) => Math.abs(a - centre) - Math.abs(b - centre));
      while (manquent.length && telechargements < 4) suivre(telecharger(cleTour(jeu, manquent.shift())), prevoir);
      if (telechargements) break;
    }
  }

  /** La vue prête la plus proche de l'angle voulu, et de quel côté la montrer. */
  function choisir() {
    const t = tour(angle.x), jeu = jeuBase();
    let mieux = null, ecart = Infinity;
    for (const v of vues.values()) {
      if (!v.planche || v.rang < 0) continue;
      for (const miroir of [false, true]) {
        const a = v.rang * pasDe() * (miroir ? 1 : -1), d = Math.abs(tour(a - t)) + (v.jeu === jeu ? 0 : pasDe());
        if (d < ecart - 1e-6) { ecart = d; mieux = { v, miroir }; }
      }
    }
    return mieux;
  }

  // ---------- le dessin ----------
  let cible, tampon, vueP, pageP;
  function programme(sommets, points) {
    const p = gl.createProgram();
    for (const [type, source] of [[gl.VERTEX_SHADER, sommets], [gl.FRAGMENT_SHADER, points]]) {
      const s = gl.createShader(type);
      gl.shaderSource(s, source); gl.compileShader(s); gl.attachShader(p, s); gl.deleteShader(s);
    }
    gl.linkProgram(p);
    const lieux = {};
    return { p, lieu: nom => lieux[nom] ??= gl.getUniformLocation(p, nom), sain: () => gl.getProgramParameter(p, gl.LINK_STATUS) || gl.isContextLost() };
  }
  function installer() {
    vueP = programme(VUE_V, VUE_F); pageP = programme(PAGE_V, PAGE_F);
    if (!vueP.sain() || !pageP.sain()) throw new Error('Nuanceurs refusés');
    tampon = gl.createFramebuffer();
    cible = null;
    gl.bindVertexArray(gl.createVertexArray());
    gl.disable(gl.DEPTH_TEST);
  }
  function tailler() {
    if (cible) gl.deleteTexture(cible);
    const [l, h] = [toile.width, toile.height];
    cible = texture(gl.LINEAR);
    gl.texStorage2D(gl.TEXTURE_2D, Math.floor(Math.log2(Math.max(l, h))) + 1, gl.RGBA8, l, h);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    gl.bindFramebuffer(gl.FRAMEBUFFER, tampon);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, cible, 0);
  }

  /** Où tombe un point du corps (parts de sa hauteur, depuis le milieu) dans le canvas, en pixels CSS. */
  const taille_ = () => haut * place.hauteur * zoom.x;
  const versEcran = (x, y) => [large * place.x + x * taille_(), haut * place.y + (y - regard.x) * taille_()];
  const boiteDe = (v, miroir) => miroir ? [-v.boite[2], v.boite[1], -v.boite[0], v.boite[3]] : v.boite;

  function peindre(v, miroir, part) {
    const b = boiteDe(v, miroir), [x0, y0] = versEcran(b[0], b[1]), [x1, y1] = versEcran(b[2], b[3]);
    gl.uniform4f(vueP.lieu('uCadre'), x0 / large * 2 - 1, 1 - y0 / haut * 2, (x1 - x0) / large * 2, (y0 - y1) / haut * 2);
    gl.uniform1f(vueP.lieu('uMiroir'), miroir ? 1 : 0);
    gl.uniform2f(vueP.lieu('uVue'), v.l, v.h);
    gl.uniform1f(vueP.lieu('uPas'), v.h / ((y1 - y0) * pixel));
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, v.numeros);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, v.planche);
    gl.blendColor(0, 0, 0, part);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    v.usage = ++compte;
  }

  let montree = null;
  function dessiner() {
    if (!carnet || detruit || gl.isContextLost()) return;
    const choix = choisir();
    if (!choix) return;
    montree = choix; vue = choix.v;
    places.forEach((p, i) => {
      uMuscles[i * 4 + 3] = Math.min(Math.max(p.niveau.x, 0), 1) * (1 - p.retrait.x);
      uReste[i * 2] = p.retrait.x; uReste[i * 2 + 1] = p.eclat.x;
    });
    if (!cible) tailler();
    gl.bindFramebuffer(gl.FRAMEBUFFER, tampon);
    gl.viewport(0, 0, toile.width, toile.height);
    gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
    gl.useProgram(vueP.p);
    gl.uniform1i(vueP.lieu('uPlanche'), 0); gl.uniform1i(vueP.lieu('uNumeros'), 1);
    gl.uniform4fv(vueP.lieu('uMuscles'), uMuscles); gl.uniform2fv(vueP.lieu('uReste'), uReste);
    gl.uniform3fv(vueP.lieu('uVerre'), rgb(theme_.verre)); gl.uniform3fv(vueP.lieu('uFil'), rgb(theme_.fil));
    gl.uniform1f(vueP.lieu('uHalo'), theme_.halo);
    gl.uniform1f(vueP.lieu('uVise'), Math.max(...places.map(p => p.retrait.x)));
    // La vue rapprochée remplace la vue du tour en fondu, une fois le corps arrivé.
    gl.enable(gl.BLEND);
    const part = proche?.planche ? fondu.x : 0;
    gl.blendFunc(gl.CONSTANT_ALPHA, gl.ZERO);
    if (part < 1) peindre(choix.v, choix.miroir, 1 - part);
    gl.blendFunc(gl.CONSTANT_ALPHA, gl.ONE);
    if (part > 0) peindre(proche, tour(angle.x) > 0, part);
    gl.disable(gl.BLEND);

    gl.bindTexture(gl.TEXTURE_2D, cible);
    gl.generateMipmap(gl.TEXTURE_2D);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.useProgram(pageP.p);
    gl.uniform1i(pageP.lieu('uImage'), 0);
    gl.uniform2f(pageP.lieu('uEcran'), toile.width, toile.height);
    gl.uniform1f(pageP.lieu('uHaut'), taille_() * pixel);
    gl.uniform1f(pageP.lieu('uHalo'), theme_.halo);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    apres?.();
    premiere();
  }

  function battre(maintenant) {
    image = 0;
    const dt = Math.min(Math.max((maintenant - avant) / 1000, 0), .05), glisse = 1 - Math.exp(-dt * 8), venait = angle.x;
    avant = maintenant;
    // On ne s'approche que de ce qui sera net : le rapprochement attend sa vue.
    const cle = cleProche(), fine = cle && vues.get(cle);
    if (vise) vers(zoom, cle && !fine?.planche ? Math.max(1, Math.min(carnet.pres[vise][1], limite(jeuBase()))) : carnet.pres[vise][1]);
    let bouge = false;
    for (const r of [angle, zoom, regard]) bouge = r.avancer(dt) || bouge;
    if (angle.x !== venait) sens = Math.sign(angle.x - venait);
    const arrive = fine?.planche && zoom.x > carnet.pres[vise][1] * .985 && Math.abs(angle.x - angle.but) < pasDe() / 2;
    if (arrive) proche = fine;
    vers(fondu, arrive ? 1 : 0);
    bouge = fondu.avancer(dt) || bouge;
    if (!arrive && !fondu.x) proche = null;
    places.forEach((p, i) => {
      for (const r of [p.niveau, p.retrait, p.eclat]) bouge = r.avancer(dt) || bouge;
      const reste = p.teinte.reduce((s, x, k) => s + Math.abs(uMuscles[i * 4 + k] - x), 0);
      const part = calme || uMuscles[i * 4 + 3] < .01 || reste < .01 ? 1 : glisse;
      p.teinte.forEach((x, k) => { uMuscles[i * 4 + k] += (x - uMuscles[i * 4 + k]) * part; });
      bouge ||= part < 1;
    });
    dessiner();
    prevoir();
    if (bouge) image = requestAnimationFrame(battre);
  }
  function demander() {
    if (image || !carnet || detruit) return;
    avant = performance.now();
    image = requestAnimationFrame(battre);
  }
  const vers = (r, but, vite = calme) => { if (vite) r.poser(but); else r.but = but; };
  const demiTour = a => angle.x + tour(a - angle.x);

  function habiller(nom) {
    theme_ = THEMES[nom] ?? nom;
    places.forEach(teindre);
    demander();
  }
  function teindre(p) {
    if (p.niveau.but > 0) p.teinte = rgb(p.niveau.but >= 1 ? theme_.objectif : theme_.entame);
  }

  function mesurer(nouveau) {
    if (nouveau) place = { ...place, ...nouveau };
    const l = Math.max(1, toile.clientWidth), h = Math.max(1, toile.clientHeight);
    const r = ratio ?? Math.min(devicePixelRatio || 1, 2);
    if (l !== large || h !== haut || r !== pixel) {
      [large, haut, pixel] = [l, h, r];
      toile.width = Math.floor(l * r); toile.height = Math.floor(h * r);
      if (cible) { gl.deleteTexture(cible); cible = null; }
    }
    dessiner();
    demander();
  }

  function viser(nom) {
    vise = carnet?.pres[nom] ? nom : null;
    if (!carnet) { vise = nom; return; }
    const [degres, pres, ou] = carnet.pres[vise] ?? [0, 1, 0], cote = Math.sin(angle.x) > 0 ? 1 : -1;
    vers(angle, cran(demiTour(vise ? cote * degres * Math.PI / 180 : base)));
    if (!vise) vers(zoom, pres);
    vers(regard, ou / 1e4);
    places.forEach((p, i) => vers(p.retrait, vise && carnet.muscles[i] !== vise ? 1 : 0));
    demander();
  }

  const perdu = e => e.preventDefault();
  const rendu = () => {
    installer();
    vue = proche = null;
    for (const v of vues.values()) v.planche = v.numeros = v.lus = null;
    demander();
  };
  installer();
  toile.addEventListener('webglcontextlost', perdu);
  toile.addEventListener('webglcontextrestored', rendu);
  habiller(theme);
  mesurer();
  chercher('vues.json', r => r.json()).then(c => {
    if (detruit) return;
    carnet = c;
    if (angle.but !== angle.x) base = angle.but = cran(angle.but);
    if (vise) viser(vise);
    prevoir();
  }).catch(e => { if (!detruit) echec(e); });

  /** Le point du canvas dans le repère de la vue montrée, puis le numéro qui s'y trouve. */
  function numero(x, y) {
    const v = proche?.planche && fondu.x > .5 ? proche : montree?.v;
    if (!v?.lus) return -1;
    const miroir = v === proche ? tour(angle.x) > 0 : montree.miroir, b = boiteDe(v, miroir);
    const [x0, y0] = versEcran(b[0], b[1]), [x1, y1] = versEcran(b[2], b[3]);
    const px = (x - x0) / (x1 - x0), py = (y - y0) / (y1 - y0);
    if (px < 0 || px >= 1 || py < 0 || py >= 1) return -1;
    return v.lus[Math.floor(py * v.h / 2) * v.l / 2 + Math.floor((miroir ? 1 - px : px) * v.l / 2)];
  }

  /** Les deux centres d'un muscle dans une vue, rangés par côté du corps : le miroir les échange. */
  function centres(i, rang, miroir) {
    const c = carnet.centres[rang].slice(i * 4, i * 4 + 4).map(x => x / 1e3), s = miroir ? -1 : 1;
    const cotes = [[s * c[0], c[1]], [s * c[2], c[3]]];
    return miroir ? cotes.reverse() : cotes;
  }

  /** Un centre tombe parfois à côté de ce qu'on voit du muscle : le repère glisse alors au milieu de sa couleur, autour. */
  function poser(i, x, y) {
    const sur = (a, b) => a > 5 && b > 5 && a < large - 5 && b < haut - 5 && numero(a, b) === i;
    const entier = (a, b) => [[0, 0], [-5, 0], [5, 0], [0, -5], [0, 5]].every(([dx, dy]) => sur(a + dx, b + dy));
    if (entier(x, y)) return { x, y, vu: 2 };
    const loin = taille_() * .045;
    for (const [tient, plein] of [[entier, true], [sur, false]]) {
      const vus = [];
      for (let dy = -loin; dy <= loin; dy += 4) {
        for (let dx = -loin; dx <= loin; dx += 4) if (Math.hypot(dx, dy) <= loin && tient(x + dx, y + dy)) vus.push([dx, dy]);
      }
      if (!vus.length) continue;
      // Le milieu d'une surface bouge sans à-coups quand le corps tourne ; on y prend le point le plus proche.
      const [mx, my] = vus.reduce(([a, b], [dx, dy]) => [a + dx / vus.length, b + dy / vus.length], [0, 0]);
      const [dx, dy] = vus.reduce((a, b) => Math.hypot(b[0] - mx, b[1] - my) < Math.hypot(a[0] - mx, a[1] - my) ? b : a);
      return { x: x + dx, y: y + dy, vu: plein && vus.some(v => Math.hypot(...v) <= taille_() * .015) ? 2 : 1 };
    }
    return { x, y, vu: 0 };
  }

  return {
    pret,
    get muscles() { return carnet ? [...carnet.muscles] : Object.keys(NOMS); },
    get angle() { return angle.x; },
    /** Vrai tant qu'une image reste à dessiner ou que le corps n'est pas arrivé. */
    get enRoute() { return image !== 0 || [angle, zoom, regard].some(r => r.x !== r.but); },
    /** Niveau 0 à 1 : la part de l'objectif de la semaine. */
    allumer(muscle, niveau) {
      const p = places[carnet?.muscles.indexOf(muscle)];
      if (!p) return;
      if (niveau > p.niveau.but && !calme) p.eclat.x = 1;
      vers(p.niveau, Math.min(Math.max(niveau, 0), 1));
      teindre(p);
      demander();
    },
    tourner(a, doux = false) {
      if (doux && carnet) a = cran(a);
      base = a;
      prevoir.vite = !doux;
      if (a !== angle.x) sens = Math.sign(a - angle.x);
      vers(angle, a, calme || !doux);
      demander();
    },
    viser,
    /** Remesure le canvas ; cadre facultatif : hauteur du corps, centre x et y, en parts du canvas. */
    taille: mesurer,
    habiller,
    /** Muscle sous un point du canvas (pixels CSS), ou null. */
    toucher(x, y) { return carnet?.muscles[numero(x, y)] ?? null; },
    /** Où marquer un muscle dans le canvas (pixels CSS), un point par côté du corps : vu 2 bien en vue, 1 en partie caché, 0 caché. */
    reperer(muscle) {
      const i = carnet?.muscles.indexOf(muscle) ?? -1;
      if (i < 0 || !montree) return null;
      return centres(i, montree.v.rang, montree.miroir).map(p => poser(i, ...versEcran(...p)));
    },
    /** Le côté du corps qui montrera ce muscle le plus à gauche, une fois le mouvement fini. */
    aGauche(muscle) {
      const i = carnet?.muscles.indexOf(muscle) ?? -1;
      if (i < 0) return 0;
      const { rang, miroir } = rangDe(angle.but), [a, b] = centres(i, rang, miroir);
      return a[0] <= b[0] ? 0 : 1;
    },
    dessiner,
    detruire() {
      detruit = true;
      coupure.abort();
      cancelAnimationFrame(image);
      toile.removeEventListener('webglcontextlost', perdu);
      toile.removeEventListener('webglcontextrestored', rendu);
      vues.clear();
      gl.getExtension('WEBGL_lose_context')?.loseContext();
    },
  };
}
