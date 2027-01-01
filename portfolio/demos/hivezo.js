/* Une journée en couloir de donjon. Huit cases, une toutes les deux heures : on y pose des rendez-vous,
   la torche s'allume, la créature apparaît ; on avance, elle tombe en cendre, sa torche passe à l'or
   et son portrait reste sur le mur, à la feuille d'or.
   Les images (couloir de nuit, couloir éclairé, figurines) sont rendues d'avance, la carte graphique les mélange. */
const img = n => new URL(`../affiches/hivezo/${n}.webp`, import.meta.url).href;
const HEURES = [8, 10, 12, 14, 16, 18, 20, 22];
const TYPES = { reunion: 'Réunion', repas: 'Repas', formation: 'Formation', sport: 'Sport' };
/* La journée d'exemple a déjà commencé : le sport de 8 h est fait */
const DEPART = { 0: 'sport', 1: 'reunion', 2: 'repas', 5: 'formation' };
/* Mesures du couloir, en unités de la scène : largeur d'une case, haut de l'image, place de la créature et de la flamme */
const CASE = 3.6, HAUT = 4.6, DECALE = .55, BETE = [3.24, 3.24 * 620 / 720], HEROS = [3.3, 3.3 * 540 / 560], POSE = 1.8, FLAMME = 2.08, PIEDS = .57;
/* Portraits à l'or : largeur, hauteur, seuil de lumière sous lequel l'encre reste noire */
const PORTRAITS = { reunion: [1.62, 1.95, .11], repas: [1.95, 1.21, .16], formation: [1.27, 1.93, .09], sport: [1.95, 1.48, .12] };
const POSES = { marche: [0, 6], frappe: [6, 14] };

const VS = `attribute vec2 a;uniform vec4 r;uniform vec2 v;varying vec2 u;void main(){u=a;vec2 p=(r.xy+a*r.zw)/v*2.-1.;gl_Position=vec4(p.x,-p.y,0.,1.);}`;
const TETE = `precision highp float;varying vec2 u;uniform float t;
float h(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){return n(p)*.55+n(p*2.1+7.)*.3+n(p*4.3+3.)*.15;}
vec3 lin(vec3 c){return pow(max(c,0.),vec3(2.2));}
vec3 ecran(vec3 c){c=c*(1.+c*.12)/(1.+c*.42);return pow(max(c,0.),vec3(1./2.2));}
const vec3 BLEU=vec3(.30,.66,1.55),OR=vec3(1.75,.78,.24);`;
const FS = {
  /* Le mur : l'image de nuit, plus l'image éclairée case par case */
  mur: `uniform sampler2D nuit,feu;uniform vec4 cadre;uniform vec2 I[6];
void main(){vec2 q=cadre.xy+u*cadre.zw;if(q.y<0.){gl_FragColor=vec4(0,0,0,1);return;}
vec3 f=lin(texture2D(feu,q).rgb);float x=q.x*${(4 * CASE).toFixed(1)}-${DECALE};vec3 l=vec3(0);
for(int b=0;b<6;b++){float d=x-(float(b)-1.)*${CASE};float w=smoothstep(-1.6,-.3,d)*(1.-smoothstep(2.,3.3,d));l+=w*(BLEU*I[b].x+OR*I[b].y);}
vec3 c=lin(texture2D(nuit,q).rgb)*vec3(.95,1.1,1.5)+f*l*2.6;c*=smoothstep(0.,.32,q.y);gl_FragColor=vec4(ecran(c),1.);}`,
  /* Une figurine, avec sa mise en cendre : k va de 0 (entière) à 1 (partie) */
  bete: `uniform sampler2D s;uniform vec4 cadre;uniform vec3 l;uniform float k,a,bleu;
void main(){float g=fbm(u*vec2(13.,12.)+3.)*.62+(1.-u.y)*.38*(1.-bleu)+u.y*.38*bleu;float K=k*1.12-.06;
vec2 d=vec2(.10,-.05)*smoothstep(.0,.35,K-g+.2)*k*(n(u*30.+t)-.2);vec4 c=texture2D(s,cadre.xy+clamp(u-d,0.,1.)*cadre.zw);
float r=g-K,ouvert=step(0.,r);vec3 rgb=c.a>0.?c.rgb/c.a:vec3(0);rgb=lin(rgb)*l*1.35;
float br=(1.-smoothstep(0.,.055,r))*step(.001,k);vec3 feu=mix(vec3(3.4,.75,.10),vec3(.35,1.3,3.2),bleu);rgb=mix(rgb,vec3(.02),(1.-smoothstep(.03,.14,r))*step(.001,k)*.85);
rgb+=feu*br;float al=c.a*ouvert*a;gl_FragColor=vec4(ecran(rgb)*al,al);}`,
  /* Le portrait doré : les lumières de la gravure, posées sur le relief du mur ; k le fait monter du sol */
  portrait: `uniform sampler2D s,feu;uniform vec4 m;uniform float k,o,bas;
void main(){vec4 c=texture2D(s,u,-.9);float l=c.a>0.?dot(c.rgb/c.a,vec3(.3,.5,.2)):0.;float t=(.09+.91*clamp((l-bas)*3.3,0.,1.))*c.a;
float g=(1.-u.y)*.7+fbm(u*vec2(7.,8.))*.3,r=k*1.15-g,vu=smoothstep(0.,.05,r),vif=vu*(1.-smoothstep(.03,.30,r))*step(k,.999);
float pierre=texture2D(feu,m.xy+u*m.zw).g;float f=clamp(.38+pierre*2.1,0.,1.25)*(.82+.3*n(u*vec2(38.,44.)));
vec3 d=vec3(2.7,1.12,.17)*t*(.2+.8*t)*f*o+vec3(1.5,1.,.42)*t*t*t*f*o*.6+vec3(3.,1.,.2)*t*vif;float al=c.a*vu*.88;gl_FragColor=vec4(ecran(d)*vu,al);}`,
  /* La petite cendre laissée sur la dalle, avec quelques braises et son ombre */
  cendre: `uniform vec3 l;uniform float k,g;void main(){vec2 p=vec2(u.x*2.-1.,1.-u.y);float x=p.x-.05,y=p.y-.15;
float H=(.20*exp(-x*x*16.)+.09*exp(-(x-.30)*(x-.30)*50.)+.07*exp(-(x+.34)*(x+.34)*40.)+(fbm(vec2(x*9.+g,g))-.35)*.10*exp(-x*x*5.))*k;
float e=.05*sqrt(max(0.,1.-x*x*2.6));float m=(1.-smoothstep(H-.025,H+.02,y))*smoothstep(-.03,.02,y+e)*(1.-smoothstep(.38,.62,abs(x)+n(p*vec2(26.,12.))*.2));
float s=n(p*vec2(64.,28.)+g)*.5+n(p*vec2(150.,66.))*.3+.1,q=smoothstep(.55,.78,n(p*vec2(30.,14.)+g*3.));
vec3 c=vec3(.070,.055,.046)*(.2+1.5*s)*(1.-.5*q)*(.6+.6*smoothstep(-.6,.5,y*3.-x))*l;
vec2 b=p*vec2(44.,19.),i=floor(b),f=fract(b)-.5;c+=vec3(3.2,.75,.10)*step(.90,h(i+g))*(1.-smoothstep(.05,.38,length(f)))*(.45+.55*sin(t*2.6+h(i)*40.));
float o=.62*k*exp(-x*x*4.-(y+.02)*(y+.02)*190.);gl_FragColor=vec4(ecran(c)*m,m+o*(1.-m));}`,
  /* La flamme peinte ondule, plus fort vers la pointe */
  flamme: `uniform sampler2D s;uniform vec2 I;void main(){float y=1.-u.y;vec2 q=u;q.x+=(fbm(vec2(u.x*2.,y*2.6-t*1.5))-.5)*.34*y*y;q.y+=(n(vec2(t*2.2,3.))-.5)*.10*y;
q=(q-.5)*1.5+vec2(.5,.62);float f=(q.x<0.||q.x>1.||q.y<0.||q.y>1.)?0.:texture2D(s,q).r;vec2 d=(u-vec2(.5,.62))*vec2(.9,1.);vec2 z=min(u,1.-u);float halo=exp(-dot(d,d)*17.)*.20*smoothstep(0.,.2,min(z.x,z.y));
vec3 b=vec3(.16,.62,1.5)*f*1.4+vec3(1.1,1.1,1.)*pow(f,3.)*2.,o=vec3(1.7,.55,.06)*f*1.5+vec3(1.2,1.,.5)*pow(f,3.)*2.;
vec3 c=(b+halo*BLEU)*I.x+(o+halo*OR)*I.y;gl_FragColor=vec4(ecran(c)*smoothstep(0.,.05,max(c.r,max(c.g,c.b))),0.);}`,
};

export function monter(el, { calme = false } = {}) {
  const fin = new AbortController(), ecoute = (c, e, f, o = {}) => c.addEventListener(e, f, { ...o, signal: fin.signal });
  el.insertAdjacentHTML('beforeend', `
  <div class="hv-jour"><canvas aria-hidden="true"></canvas>
    <ol class="hv-cases">${HEURES.map((h, i) => `<li><button type="button" data-i="${i}"><b>${h} h</b> <span></span></button></li>`).join('')}</ol></div>
  <div class="hv-reserve"><div class="hv-choix" role="group" aria-label="Rendez-vous à poser">${Object.entries(TYPES).map(([k, n]) => `<button type="button" data-t="${k}"><img src="${img(`bete-${k}`)}" alt="" draggable="false"><b>${n}</b></button>`).join('')}</div>
    <button type="button" class="hv-avancer"><span></span></button></div>
  <p class="hv-dit" aria-live="polite"></p>`);
  const $ = s => el.querySelector(s), jour = $('.hv-jour'), toile = $('canvas'), avancer = $('.hv-avancer'), dit = $('.hv-dit');
  const boutons = [...el.querySelectorAll('.hv-cases button')], choix = [...el.querySelectorAll('.hv-choix button')];
  let cases, ou, type = 'sport', file = 0, occupe = false, apercu = -1, fini = false, cible = -1, fixe = false;
  const heros = { x: 0, rang: 0, pose: 'marche', f: 0, a: 1 }, anims = new Set();

  /* ---- État de la journée ---- */
  const suivant = () => cases.findIndex((c, i) => i > ou && c.t && !c.fait);
  const maj = () => {
    boutons.forEach((b, i) => {
      const c = cases[i], h = `${HEURES[i]} h`;
      b.lastElementChild.textContent = c.t ? TYPES[c.t] : ''; b.dataset.etat = c.fait ? 'fait' : c.t ? 'pose' : i <= ou ? 'passe' : 'libre';
      b.disabled = i <= Math.max(ou, cible); b.setAttribute('aria-label', c.fait ? `${h}, ${TYPES[c.t]}, c’est fait` : c.t ? `${h}, ${TYPES[c.t]}. Retirer` : `${h}, libre. Poser : ${TYPES[type]}`);
    });
    choix.forEach(b => b.setAttribute('aria-pressed', b.dataset.t === type));
    const s = suivant(); fini = s < 0 && cases.some(c => c.fait);
    avancer.firstElementChild.textContent = s >= 0 ? `Avancer jusqu’à ${HEURES[s]} h` : 'Recommencer la journée';
  };
  const anime = (ms, pas, suite) => new Promise(ok => {
    if (calme || fixe) { pas(1); ok(); return veille(); }
    const d = performance.now(), f = now => { const u = Math.min(1, (now - d) / ms); pas(u); if (u === 1) { anims.delete(f); ok(); } };
    anims.add(f); veille();
  });
  /* Une seule animation à la fois par case : la dernière demandée l'emporte */
  const mener = (c, ms, pas) => { const n = ++c.n; return anime(ms, u => c.n === n && pas(u)); };
  const poser = (i, t) => {
    const c = cases[i], vieux = c.t; Object.assign(c, { t, reste: vieux, fait: false, cendre: 0 }); if (!vieux) c.k = 1;
    const part = vieux ? .32 : 0; /* une case déjà prise : l'ancienne créature part d'abord en cendre bleue */
    mener(c, vieux ? 900 : 620, u => { if (u < part) { c.k = u / part; return; } const v = (u - part) / (1 - part); c.reste = null; c.k = 1 - v; c.bleu = vieux ? 1 + .5 * Math.sin(v * Math.PI) : Math.min(1.35, v * 3) - Math.max(0, v - .45) * .64; }); maj();
    dit.textContent = `${TYPES[t]} à ${HEURES[i]} h${vieux && vieux !== t ? `, à la place de ${TYPES[vieux]}` : ''}.`;
  };
  const retirer = i => { if (boutons[i].disabled) return; const c = cases[i]; c.reste = c.t; c.t = null; mener(c, 260, u => { c.bleu = 1 - u; c.k = u; if (u === 1) c.reste = null; }); maj(); dit.textContent = `${HEURES[i]} h est libre.`; };
  const neuf = () => { ou = -1; fini = false; heros.rang = 0; heros.x = .62; heros.pose = 'marche'; heros.f = 0; heros.a = 1; cases = HEURES.map((_, i) => ({ t: null, k: 0, bleu: 0, or: 0, cendre: 0, g: i * 1.7, n: 0 })); };
  const debut = () => { neuf(); for (const [i, t] of Object.entries(DEPART)) Object.assign(cases[i], { t, bleu: 1 }); Object.assign(cases[0], { fait: true, k: 1, bleu: 0, or: 1, cendre: 1 }); ou = 0; type = 'sport'; maj(); };
  const recommencer = () => { debut(); for (const c of cases) if (c.t && !c.fait) mener(c, 700, u => { c.k = 1 - u; c.bleu = u; }); dit.textContent = 'La journée recommence.'; };

  /* Le chevalier marche jusqu'à la case, frappe, la créature devient cendre */
  const cols = () => G.cols, place = i => ({ rang: Math.floor(i / cols()), x: (i % cols()) * CASE });
  async function avance() {
    if (occupe) { file = Math.min(file + 1, 3); return; }
    const but = suivant(); if (but < 0) return recommencer();
    occupe = true; const c = cases[but], p = place(but);
    cible = but; maj(); /* la case visée et celles du chemin restent telles quelles jusqu'au coup */
    const marcher = async (x, v = 7.5) => { const x0 = heros.x, l = Math.abs(x - x0); if (l < .02) return; await anime(Math.min(900, l / v * 1000), u => { const e = u < .5 ? 2 * u * u : 1 - 2 * (1 - u) ** 2; heros.x = x0 + (x - x0) * e; heros.pose = 'marche'; heros.f = Math.floor(Math.abs(heros.x - x0) * 3.4) % 6; if (u === 1) heros.f = 0; }); };
    while (heros.rang < p.rang) { await marcher(cols() * CASE + .4, 11); heros.rang++; heros.x = -1.6; }
    await marcher(p.x + .42); ou = but - 1;
    let touche = false;
    const coup = u => { if (u < .5 || touche) return; touche = true; cible = -1; c.fait = true; c.bleu = 0; ou = but; maj(); mener(c, 950, v => { c.k = v; c.cendre = Math.min(1, v * 1.5); c.or = Math.min(1.5, v * 5) - Math.max(0, v - .4) * .83; }); };
    await anime(560, u => { heros.pose = 'frappe'; heros.f = Math.min(7, Math.floor(u * 8)); coup(u); });
    heros.pose = 'marche'; heros.f = 0; occupe = false; veille();
    dit.textContent = `${HEURES[but]} h, ${TYPES[c.t]}, c’est fait.${suivant() < 0 ? ' La journée est finie.' : ''}`;
    /* Journée finie : tout le couloir passe à l'or */
    if (suivant() < 0 && !calme) anime(900, u => cases.forEach((v, i) => { if (!v.fait) v.or = Math.max(v.or, .8 * Math.max(0, Math.min(1, u * 2 - Math.abs(i - but) * .13))); })); else if (suivant() < 0) { cases.forEach(v => { v.or ||= .8; }); veille(); }
    if (file) { file--; if (suivant() >= 0) avance(); else file = 0; }
  }

  /* ---- Gestes : toucher une figurine puis une heure, ou la faire glisser jusqu'à l'heure ---- */
  const prendre = t => { type = t; if (fini) { neuf(); veille(); } maj(); };
  const viser = (x, y) => boutons.findIndex(b => { const r = b.getBoundingClientRect(); return x >= r.left && x < r.right && y >= r.top && y < r.bottom && !b.disabled; });
  let geste = null, muet = 0;
  const lever = () => { if (geste.leve) return; geste.leve = true; if (fini) neuf(); type = geste.t; if (geste.de >= 0) retirer(geste.de); maj(); geste.ombre = Object.assign(new Image(), { src: img(`bete-${geste.t}`), className: 'hv-prise', alt: '' }); el.append(geste.ombre); el.classList.add('hv-tient'); bouger(geste.x, geste.y); };
  const bouger = (x, y) => { const r = el.getBoundingClientRect(); geste.ombre.style.transform = `translate(${x - r.left}px,${y - r.top}px)`; const v = viser(x, y); if (v !== apercu) { apercu = v; veille(); } };
  const lacher = annule => { if (!geste) return; clearTimeout(geste.attente); if (geste.leve) { muet = performance.now(); if (!annule && apercu >= 0 && !boutons[apercu].disabled) poser(apercu, geste.t); geste.ombre.remove(); el.classList.remove('hv-tient'); apercu = -1; veille(); } geste = null; };
  ecoute(el, 'pointerdown', e => {
    if (e.button || geste) return; const b = e.target.closest('.hv-choix button, .hv-cases button'); if (!b) return;
    const i = b.dataset.i === undefined ? -1 : +b.dataset.i, t = i < 0 ? b.dataset.t : cases[i].t; if (!t || (i >= 0 && b.disabled)) return;
    geste = { t, de: i, id: e.pointerId, x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, doigt: e.pointerType !== 'mouse' };
    /* Au doigt, un appui un peu tenu soulève la figurine ; un geste vif laisse la page défiler */
    if (geste.doigt) geste.attente = setTimeout(() => geste && lever(), 170);
  });
  ecoute(window, 'pointermove', e => { if (!geste || e.pointerId !== geste.id) return; geste.x = e.clientX; geste.y = e.clientY; const d = Math.hypot(e.clientX - geste.x0, e.clientY - geste.y0); if (!geste.leve) { if (geste.doigt) { if (d > 12) { const lateral = Math.abs(e.clientX - geste.x0) > d * .8; if (lateral) lever(); else lacher(true); } return; } if (d < 6) return; lever(); } bouger(e.clientX, e.clientY); });
  ecoute(window, 'pointerup', e => { if (geste && e.pointerId === geste.id) lacher(false); }); ecoute(window, 'pointercancel', () => lacher(true));
  ecoute(el, 'touchmove', e => { if (geste?.leve) e.preventDefault(); }, { passive: false });
  ecoute(el, 'contextmenu', e => { if (geste?.leve) e.preventDefault(); });
  ecoute(el, 'click', e => {
    if (performance.now() - muet < 60) return; const b = e.target.closest('button'); if (!b) return;
    if (b === avancer) return void avance();
    if (b.dataset.t) return prendre(b.dataset.t);
    const i = +b.dataset.i, c = cases[i]; if (c.t) { type = c.t; retirer(i); } else poser(i, type);
  });
  ecoute(el, 'pointerover', e => { if (e.pointerType !== 'mouse' || geste) return; const b = e.target.closest('.hv-cases button'); const v = b && !b.disabled && !cases[+b.dataset.i].t ? +b.dataset.i : -1; if (v !== apercu) { apercu = v; veille(); } });

  /* ---- Rendu ---- */
  const gl = toile.getContext('webgl', { alpha: false, antialias: false, powerPreference: 'low-power' });
  const G = { cols: 4 }, T = {}; let L = 0, H = 0, D = 1, prets = false, boucle = 0, dernier = 0;
  const P = {};
  /* Plus rien ne se redessine : l'image fixe prend le relais et chaque mouvement aboutit aussitôt, celui en cours aussi */
  const figer = () => { fixe = true; prets = false; el.classList.add('hv-fixe'); for (const f of [...anims]) f(Infinity); };
  function atelier() {
    const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); return o; };
    for (const [k, f] of Object.entries(FS)) {
      const p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, TETE + f)); gl.bindAttribLocation(p, 0, 'a'); gl.linkProgram(p);
      P[k] = { p, u: new Proxy({}, { get: (m, n) => m[n] ??= gl.getUniformLocation(p, n) }) };
    }
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    gl.enable(gl.BLEND); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
  }
  const charger = async n => {
    let i = new Image(); i.src = img(n); await i.decode(); if (fin.signal.aborted) return;
    /* Les tailles fines d'un portrait scintillent une fois réduites : image carrée et niveaux de détail */
    const portrait = n.startsWith('encre'); if (portrait) { const c = Object.assign(document.createElement('canvas'), { width: 512, height: 512 }); c.getContext('2d').drawImage(i, 0, 0, 512, 512); i = c; }
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, i);
    for (const [k, v] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, portrait ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR]]) gl.texParameteri(gl.TEXTURE_2D, k, v); if (portrait) gl.generateMipmap(gl.TEXTURE_2D); T[n] = t;
  };
  const lampe = i => { const c = cases[i]; if (!c) return [0, 0]; const v = calme ? 1 : 1 + .10 * Math.sin(G.t * 9 + i * 5) + .07 * Math.sin(G.t * 21 + i * 11); return [(Math.max(c.bleu, 0) + (apercu === i ? .5 : 0)) * v, Math.max(c.or, 0) * v]; };
  const lueur = i => { const [b, o] = lampe(i); return [.10 + b * .72 + o * 1.05, .12 + b * .85 + o * .80, .17 + b * 1.12 + o * .55]; };
  function dessiner() {
    const C = G.cols, R = HEURES.length / C, w = L / C, U = w / CASE, h = H / R; gl.viewport(0, 0, toile.width, toile.height); gl.disable(gl.SCISSOR_TEST); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT); gl.enable(gl.SCISSOR_TEST);
    const outil = (k, x, y, a, b) => { const o = P[k]; gl.useProgram(o.p); gl.uniform4f(o.u.r, x, y, a, b); gl.uniform2f(o.u.v, L, H); gl.uniform1f(o.u.t, G.t); return o.u; };
    const petit = C === 2 || h / U < 2.6, e = petit ? .84 : 1, sol = bas => bas - (petit ? .12 : 0) * U; /* case basse : tout est un peu réduit et relevé pour tenir au-dessus de l'heure */
    const trace = () => gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    const tex = (u, n, k) => { gl.activeTexture(gl.TEXTURE0 + k); gl.bindTexture(gl.TEXTURE_2D, T[n]); gl.uniform1i(u, k); };
    for (let r = 0; r < R; r++) {
      /* Étage bas de plafond : on rogne la tranche de la dalle plutôt que les têtes */
      const y = r * h, coupe = Math.max(0, Math.min(.32, 2.95 - h / U)), bas = y + h + coupe * U; gl.scissor(0, Math.round((H - y - h) * D), toile.width, Math.round(h * D));
      const g = Math.floor(r * C / 4) + 1, b0 = (r * C) % 4;
      gl.blendFunc(gl.ONE, gl.ZERO); let u = outil('mur', 0, y, L, h); tex(u.nuit, `couloir${g}-nuit`, 0); tex(u.feu, `couloir${g}-feu`, 1);
      const cadre = [b0 / 4, 1 - (h / U + coupe) / HAUT, C / 4, h / (U * HAUT)]; gl.uniform4f(u.cadre, ...cadre); const I = []; for (let b = -1; b < 5; b++) { const c = b - b0; I.push(...(c < 0 || c >= C ? [0, 0] : lampe(r * C + c))); } gl.uniform2fv(u['I[0]'], I); trace();
      const X = x => (x + DECALE) * U;
      for (let c = 0; c < C; c++) { const [a, o] = lampe(r * C + c); if (a + o < .02) continue; const s = (petit ? .95 : 1.25) * U; gl.blendFunc(gl.ONE, gl.ONE); u = outil('flamme', X(c * CASE) - s / 2, bas - FLAMME * U - s * .78, s, s); tex(u.s, 'flamme', 0); gl.uniform2f(u.I, Math.min(a, 1.4), Math.min(o, 1.4)); trace(); }
      gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      const sprite = (n, x, [a, b], cadre, lum, { k = 0, al = 1, bleu = 0, e = 1 } = {}) => { const u = outil('bete', X(x) - a * e * U / 2, sol(bas) - (b * e + PIEDS * (1 - e)) * U, a * e * U, b * e * U); tex(u.s, n, 0); gl.uniform4f(u.cadre, ...cadre); gl.uniform3f(u.l, ...lum); gl.uniform1f(u.k, k); gl.uniform1f(u.a, al); gl.uniform1f(u.bleu, bleu); trace(); };
      for (let c = 0; c < C; c++) {
        const i = r * C + c, k = cases[i], n = k.reste || k.t, x = c * CASE + (C === 2 ? 1.74 : POSE);
        if (k.fait && k.cendre > .01) {
          const [a, b, seuil] = PORTRAITS[k.t].map((v, q) => q < 2 ? v * e : v), px = X(x) - a * U / 2, py = bas - (b + 1.02) * U; u = outil('portrait', px, py, a * U, b * U); tex(u.s, `encre-${k.t}`, 0); tex(u.feu, `couloir${g}-feu`, 1);
          gl.uniform4f(u.m, b0 / 4 + px / L * C / 4, cadre[1] + (py - y) / h * cadre[3], a * U / L * C / 4, b * U / h * cadre[3]); gl.uniform1f(u.k, k.cendre); gl.uniform1f(u.o, .55 + .6 * lampe(i)[1]); gl.uniform1f(u.bas, seuil); trace();
          u = outil('cendre', X(x) - 1.15 * U, sol(bas) - 1.42 * U, 2.3 * U, .86 * U); gl.uniform3f(u.l, ...lueur(i)); gl.uniform1f(u.k, k.cendre); gl.uniform1f(u.g, k.g); trace();
        }
        if (n && k.k < 1) sprite(`bete-${n}`, x, BETE, [0, 0, 1, 1], lueur(i), { k: k.k, bleu: k.fait ? 0 : 1, e });
        else if (apercu === i && !n) sprite(`bete-${geste?.t || type}`, x, BETE, [0, 0, 1, 1], lueur(i), { al: .42, e });
      }
      if (heros.rang === r) { const f = POSES[heros.pose][0] + heros.f, i = Math.max(0, Math.min(C - 1, Math.round((heros.x - .6) / CASE))), j = Math.min(C - 1, i + 1), a = lueur(r * C + i), b = lueur(r * C + j); sprite('heros', heros.x, HEROS, [(f % 7) / 7, Math.floor(f / 7) / 2, 1 / 7, 1 / 2], a.map((v, q) => Math.min(1.1, Math.max(.36, v * .95, b[q] * .75)))); }
    }
  }
  const visible = () => el.closest('.affiche')?.classList.contains('en-scene') ?? true;
  const vivant = () => !calme && cases.some(c => c.bleu > .02 || c.or > .02);
  function tour(now) {
    boucle = 0; if (!prets || fin.signal.aborted || !visible()) return;
    if (calme || anims.size || now - dernier > 30) { dernier = now; G.t = calme ? 2 : now / 1000 % 600; for (const f of [...anims]) f(now); dessiner(); }
    if (anims.size || vivant()) veille();
  }
  function veille() { if (!boucle && prets) boucle = requestAnimationFrame(tour); }
  const mesurer = () => { const r = jour.getBoundingClientRect(); if (!r.width) return; const s = getComputedStyle(jour).getPropertyValue('--cols'); const avant = G.cols; G.cols = +s || 4; L = r.width; H = r.height; D = Math.min(2, devicePixelRatio || 1); toile.width = Math.round(L * D); toile.height = Math.round(H * D); if (avant !== G.cols && !occupe) { const i = Math.max(ou, 0), p = place(i); heros.rang = p.rang; heros.x = p.x + (ou < 0 ? .62 : .42); } if (prets) { G.t ??= 0; dessiner(); veille(); } };
  debut();
  const tailles = new ResizeObserver(mesurer); tailles.observe(jour);
  const reveil = new MutationObserver(veille); reveil.observe(el.closest('.affiche') || el, { attributes: true, attributeFilter: ['class'] });
  if (gl) try {
    atelier(); ecoute(toile, 'webglcontextlost', e => { e.preventDefault(); figer(); });
    Promise.all(['couloir1-nuit', 'couloir1-feu', 'couloir2-nuit', 'couloir2-feu', 'heros', 'flamme', ...Object.keys(TYPES).flatMap(k => [`bete-${k}`, `encre-${k}`])].map(charger)).then(() => { if (fin.signal.aborted || fixe) return; prets = true; G.t = 0; mesurer(); el.classList.add('hv-pret'); }, e => { if (fin.signal.aborted) return; console.error(e); figer(); });
  } catch (e) { console.error(e); figer(); } else figer();

  return { detruire() { fin.abort(); cancelAnimationFrame(boucle); tailles.disconnect(); reveil.disconnect(); anims.clear(); gl?.getExtension('WEBGL_lose_context')?.loseContext(); el.replaceChildren(); } };
}
