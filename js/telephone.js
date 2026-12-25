/* Le téléphone du contact. Un bouton « Contact » qui marche tout de suite, puis l'objet 3D quand la page est au repos.
   Le bouton reste le même dans les deux cas : en 3D il devient transparent et prend la silhouette du téléphone. */
const ici = u => new URL(u, import.meta.url).href;
const borne = (x, a, b) => Math.min(b, Math.max(a, x));
const doux = (a, b, x) => { x = borne((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };

/* Toucher une carte pour raccrocher ne doit pas l'ouvrir en plus */
const avaler = e => { if (!e.target.closest?.('.card')) return; const non = c => { c.preventDefault(); c.stopPropagation(); }; addEventListener('click', non, { capture: true, once: true }); setTimeout(() => removeEventListener('click', non, true), 400); };

export function telephone(el, moi, calme) {
  const contacts = [['Mail', `mailto:${moi.mail}`], ['LinkedIn', moi.linkedin], ['GitHub', moi.github]];
  el.classList.add('telephone');
  el.innerHTML = `<div class="socle"></div><button type="button" class="appel" aria-expanded="false" aria-controls="bulle-contact"><span>Contact</span></button><span class="mot" aria-hidden="true">Contact</span><svg class="cerne" aria-hidden="true"><path/><path/></svg>
<div class="bulle" id="bulle-contact" inert><div class="corps"><ul>${contacts.map(([t, u], i) => `<li><a href="${u}"${i ? ' target="_blank" rel="noopener"' : ''}><span>${t}</span> ${i ? '' : `<small>${moi.mail}</small>`}</a></li>`).join('')}</ul><p role="status"></p></div></div><svg class="queue" aria-hidden="true"><path/><path/></svg>`;
  const q = s => el.querySelector(s), bouton = q('.appel'), bulle = q('.bulle'), note = q('p');
  const fin = new AbortController(), ecoute = (cible, nom, f, o) => cible.addEventListener(nom, f, { signal: fin.signal, ...o });
  let decroche = false, objet = null, fini = false, neuve = 0;

  const basculer = v => {
    if (v === decroche) return; decroche = v; if (!v && bulle.contains(document.activeElement)) bouton.focus();
    el.classList.toggle('decroche', v); bulle.inert = !v; bouton.setAttribute('aria-expanded', v); note.textContent = '';
    /* La bulle naît sous le doigt : le toucher qui l'ouvre ne doit pas suivre un lien */
    clearTimeout(neuve); el.classList.toggle('neuve', v); if (v) neuve = setTimeout(() => el.classList.remove('neuve'), 400);
    objet?.suivre(v);
  };
  /* En 3D, le clic à la souris est jugé par le geste (tirer ou toucher) ; ici arrivent le clavier et le bouton simple */
  ecoute(bouton, 'click', e => { if (!objet || !e.detail) basculer(!decroche); });
  /* En capture : Échap raccroche avant que le site ne referme la page en dessous */
  ecoute(window, 'keydown', e => { if (e.key === 'Escape' && decroche) { e.preventDefault(); e.stopImmediatePropagation(); basculer(false); } }, { capture: true });
  ecoute(window, 'pointerdown', e => { if (decroche && !el.contains(e.target)) { basculer(false); avaler(e); } });
  ecoute(q('.mot'), 'click', () => basculer(!decroche));
  /* L'adresse est écrite dès l'ouverture : la bulle ne bouge pas quand on la copie. Copie refusée : l'adresse est sélectionnée. */
  ecoute(q('a'), 'click', async () => { let ok = false; try { await navigator.clipboard.writeText(moi.mail); ok = true; } catch { getSelection().selectAllChildren(q('small')); } note.textContent = ok ? 'Copiée' : 'À copier'; });
  const range = new MutationObserver(() => { if (el.classList.contains('range')) basculer(false); }); range.observe(el, { attributes: true, attributeFilter: ['class'] });

  const lacher = () => { objet?.detruire(); objet = null; el.classList.remove('en3d'); };
  const charger = async () => {
    try {
      const [T, glb] = await Promise.all([import('../lib/three.module.min.js'), fetch(ici('../objets/telephone.glb')).then(r => r.ok ? r.arrayBuffer() : Promise.reject(r.status))]);
      if (fini) return;
      const o = await scene(T, glb, { el, bouton, socle: q('.socle'), cerne: q('.cerne'), bulle, queue: q('.queue'), calme, basculer, ouvert: () => decroche, perdu: lacher });
      if (fini) return o.detruire();
      objet = o; el.classList.add('en3d'); o.suivre(decroche, true);
    } catch (e) { console.warn('Téléphone 3D indisponible', e); }
  };
  const libre = () => (window.requestIdleCallback || (f => setTimeout(f, 300)))(charger, { timeout: 4000 });
  if (document.readyState === 'complete') libre(); else ecoute(window, 'load', libre, { once: true });
  return { detruire() { fini = true; clearTimeout(neuve); fin.abort(); range.disconnect(); lacher(); el.innerHTML = ''; el.classList.remove('telephone', 'decroche', 'neuve'); } };
}

/* Lit le GLB du téléphone : maillages en entiers courts, ni texture ni animation. Trente lignes évitent les 150 Ko du lecteur complet. */
function lire(T, brut) {
  const vue = new DataView(brut), nj = vue.getUint32(12, true), J = JSON.parse(new TextDecoder().decode(new Uint8Array(brut, 20, nj))), base = 28 + nj;
  const Type = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5126: Float32Array }, N = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 };
  const attribut = i => {
    const a = J.accessors[i], v = J.bufferViews[a.bufferView], A = Type[a.componentType], t = new A(brut, base + v.byteOffset, v.byteLength / A.BYTES_PER_ELEMENT), n = N[a.type];
    return v.byteStride && v.byteStride !== n * A.BYTES_PER_ELEMENT ? new T.InterleavedBufferAttribute(new T.InterleavedBuffer(t, v.byteStride / A.BYTES_PER_ELEMENT), n, 0, !!a.normalized) : new T.BufferAttribute(t, n, !!a.normalized);
  };
  const nom = { POSITION: 'position', NORMAL: 'normal', COLOR_0: 'color', TEXCOORD_0: 'uv' };
  const noeuds = J.nodes.map(n => {
    let o = new T.Object3D();
    if (n.mesh !== undefined) { const p = J.meshes[n.mesh].primitives[0], g = new T.BufferGeometry(); for (const k in p.attributes) g.setAttribute(nom[k], attribut(p.attributes[k])); g.setIndex(attribut(p.indices)); o = new T.Mesh(g); }
    o.name = n.name; if (n.translation) o.position.fromArray(n.translation); if (n.scale) o.scale.fromArray(n.scale); return o;
  });
  J.nodes.forEach((n, i) => n.children?.forEach(c => noeuds[i].add(noeuds[c])));
  return Object.fromEntries(noeuds.map(o => [o.name, o]));
}

/* Le studio photo que reflète la coque : une grande boîte à lumière, deux rampes, un horizon sombre qui dessine les bords */
const STUDIO = `varying vec3 d;float boite(vec3 n,vec3 c,vec3 u,vec2 t,float b){float z=dot(n,c);if(z<=0.)return 0.;vec3 v=normalize(cross(c,u));vec2 p=abs(vec2(dot(n,v),dot(n,cross(v,c)))/z)-t;return 1.-smoothstep(-b,b,max(p.x,p.y));}
void main(){vec3 n=normalize(d);float h=n.y;vec3 k=mix(vec3(.30,.32,.38),vec3(.95,.97,1.),smoothstep(-.05,.9,h));k=mix(k,vec3(.95,.94,.92),smoothstep(.12,.6,-h));
k+=5.5*boite(n,normalize(vec3(-.55,.95,.35)),vec3(0,0,1),vec2(.42,.3),.03);
k+=3.2*boite(n,normalize(vec3(1.,.35,.25)),vec3(0,1,0),vec2(.12,.75),.03);
k+=6.*boite(n,normalize(vec3(-.35,.72,-1.)),vec3(0,1,0),vec2(.46,.15),.02);
k+=1.6*boite(n,normalize(vec3(-.9,.25,1.)),vec3(0,1,0),vec2(.09,.7),.03);
gl_FragColor=vec4(k,1.);}`;

async function scene(T, glb, { el, bouton, socle: zone, cerne, bulle, queue, calme, basculer, ouvert, perdu }) {
  const fin = new AbortController(), ecoute = (cible, nom, f, o) => cible.addEventListener(nom, f, { signal: fin.signal, ...o });  const V = (x = 0, y = 0, z = 0) => new T.Vector3(x, y, z);
  const toile = document.createElement('canvas'); toile.setAttribute('aria-hidden', 'true');
  const R = new T.WebGLRenderer({ canvas: toile, alpha: true, antialias: true, powerPreference: 'low-power' });
  R.setClearColor(0, 0);
  const S = new T.Scene();
  {
    const ciel = new T.Mesh(new T.SphereGeometry(10, 32, 16), new T.ShaderMaterial({ side: T.BackSide, toneMapped: false, vertexShader: 'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: STUDIO }));
    const s = new T.Scene().add(ciel), p = new T.PMREMGenerator(R); S.environment = p.fromScene(s, 0, .1, 50).texture; p.dispose(); ciel.geometry.dispose(); ciel.material.dispose();
  }
  const clef = new T.DirectionalLight(0xffffff, 1.1); clef.position.set(-3, 5, 2.4); S.add(clef);

  /* ---------- Matières ---------- */
  const plastique = new T.MeshPhysicalMaterial({ vertexColors: true, roughness: .34, envMapIntensity: .5, specularIntensity: .45 });
  const metal = new T.MeshStandardMaterial({ vertexColors: true, roughness: .24, metalness: 1, envMapIntensity: 1 });
  /* Paroi mince : elle s'assombrit là où on la traverse de biais, et ses reflets s'ajoutent à ce qu'on voit derrière */
  const coque = side => {
    const m = new T.MeshStandardMaterial({ color: 0x000000, roughness: .07, side, transparent: true, premultipliedAlpha: true, depthWrite: false });
    const fond = side === T.BackSide;
    m.onBeforeCompile = s => {
      /* La face intérieure est en retrait : le double contour donne son épaisseur au plastique */
      if (fond) s.vertexShader = s.vertexShader.replace('#include <begin_vertex>', 'vec3 transformed = position - normal * 290.;');
      s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', `
      float nv = min(abs(dot(normalize(normal), normalize(vViewPosition))), 1.), bord = pow(1. - nv, ${fond ? '3.2' : '2.4'});
      vec3 spec = (reflectedLight.directSpecular + reflectedLight.indirectSpecular) * ${fond ? '.5' : '1.1'};
      float a = 1. - exp(-${fond ? '.06' : '.12'} / max(nv, .1)) + bord * ${fond ? '.34' : '.75'};
      vec3 teinte = mix(vec3(.10,.15,.25), vec3(.015,.03,.09), bord);
a = min(a, .74); spec = max(spec - .045, 0.) * (1.25 - .85 * bord); vec3 c = teinte * a + spec; float A = clamp(max(a, max(spec.r, max(spec.g, spec.b))), .001, 1.);
      gl_FragColor = vec4(c / A, A);`);
    };
    m.customProgramCacheKey = () => 'coque' + side; return m;
  };
  const dedans = coque(T.BackSide), dehors = coque(T.FrontSide);
  const glyphes = new T.MeshBasicMaterial({ side: T.DoubleSide, transparent: true, polygonOffset: true, polygonOffsetFactor: -2 });
  {
    await document.fonts?.load('700 80px "Instrument Sans"').catch(() => {});
    const c = document.createElement('canvas'); c.width = c.height = 512; const x = c.getContext('2d'); x.textAlign = 'center'; x.font = '700 92px "Instrument Sans",Helvetica,Arial,sans-serif';
    [...'123456789*0#'].forEach((g, i) => { x.fillStyle = i === 11 ? '#fff' : '#17171b'; const m = x.measureText(g); x.fillText(g, i % 4 * 128 + 64, (i >> 2) * 128 + 64 + (m.actualBoundingBoxAscent - m.actualBoundingBoxDescent) / 2); });
    glyphes.map = new T.CanvasTexture(c); glyphes.map.flipY = false; glyphes.map.colorSpace = T.SRGBColorSpace; glyphes.map.anisotropy = 8;
  }

  /* ---------- Objets ---------- */
  const O = lire(T, glb), tout = new T.Group(), socle = O.socle, combine = O.combine; tout.add(socle); S.add(tout, combine);
  [socle, combine].forEach((g, i) => { for (const m of [...g.children]) { const k = m.name.split('-')[1];
    if (k === 'coque') { m.material = dehors; m.renderOrder = 4 + i * 3; const f = m.clone(); f.material = dedans; f.renderOrder = 3 + i * 3; g.add(f); }
    else if (m.isMesh) { m.material = { plastique, metal, glyphes }[k]; if (k === 'glyphes') m.renderOrder = 5; } } });
  const POSE = combine.position.clone(), PRISE = O['accroche-socle'].position, BOUT = O['accroche-combine'].position, OUIE = V(1.02, -.03, 0);
  const image = await new T.TextureLoader().loadAsync(ici('../objets/telephone-ombres.webp')); image.colorSpace = T.SRGBColorSpace;
  const ombre = i => { const t = image.clone(); t.repeat.set(.5, 1); t.offset.x = i * .5; const m = new T.Mesh(new T.PlaneGeometry(4.8, 4.8).rotateX(-Math.PI / 2), new T.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false })); m.renderOrder = i; return m; };
  const ombreS = ombre(0), ombreC = ombre(1); tout.add(ombreS, ombreC);

  /* ---------- Cordon : une chaîne de points, puis une hélice autour ---------- */
  const NN = 28, SPIRES = 54, PAS = 14, COTES = 7, NT = SPIRES * PAS + 1, RAYON = .08, FIL = .0245, ECART = 2.3 * (RAYON + FIL);
  /* La pose au repos, dans le repère du socle : il sort du combiné, tombe en boucle, touche la page et revient à la prise */
  const BOUCLE = new T.CatmullRomCurve3([PRISE.clone(), V(-1.27, .12, -.28), V(-1.29, .1, .02), V(-1.38, .1, .34), V(-1.59, .1, .52), V(-1.82, .15, .42), V(-1.94, .36, .14), V(-1.88, .74, -.24), V(-1.7, .94, -.38), BOUT.clone().add(POSE)], false, 'centripetal');
  const REPOS = BOUCLE.getLength(), pli = BOUCLE.getSpacedPoints(NN - 1); let range = 1;
  const noeud = Array.from({ length: NN }, () => V()), avant = noeud.map(() => V());
  const cg = new T.BufferGeometry(), cp = new Float32Array(NT * COTES * 3), cn = new Float32Array(NT * COTES * 3);
  { const f = []; for (let i = 0; i < NT - 1; i++) for (let j = 0; j < COTES; j++) { const a = i * COTES + j, b = i * COTES + (j + 1) % COTES; f.push(a, b, a + COTES, b, b + COTES, a + COTES); } cg.setIndex(f); }
  cg.setAttribute('position', new T.BufferAttribute(cp, 3).setUsage(T.DynamicDrawUsage)); cg.setAttribute('normal', new T.BufferAttribute(cn, 3).setUsage(T.DynamicDrawUsage));
  const cordon = new T.Mesh(cg, new T.MeshStandardMaterial({ color: 0xf21a04, roughness: .34, envMapIntensity: .5 })); cordon.frustumCulled = false; S.add(cordon);
  /* Son ombre : un ruban flou au sol, qui ne se cumule pas avec lui-même */
  const og = new T.BufferGeometry(), op = new Float32Array(NN * 6), oa = new Float32Array(NN * 4);
  { const f = []; for (let i = 0; i < NN - 1; i++) f.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2); og.setIndex(f); }
  og.setAttribute('position', new T.BufferAttribute(op, 3).setUsage(T.DynamicDrawUsage)); og.setAttribute('ob', new T.BufferAttribute(oa, 2).setUsage(T.DynamicDrawUsage));
  const ombreF = new T.Mesh(og, new T.ShaderMaterial({ transparent: true, depthWrite: false, side: T.DoubleSide, premultipliedAlpha: true, blending: T.CustomBlending, blendEquation: T.MaxEquation, blendSrc: T.OneFactor, blendDst: T.OneFactor,
    vertexShader: 'attribute vec2 ob;varying vec2 v;void main(){v=ob;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}', fragmentShader: 'varying vec2 v;void main(){float a=exp(-v.x*v.x*3.2)*(1.-smoothstep(.6,1.,abs(v.x)))*v.y;gl_FragColor=vec4(vec3(.62,.16,.12)*a,a);}' })); ombreF.frustumCulled = false; ombreF.renderOrder = 2; S.add(ombreF);

  /* ---------- Cadre : une vue virtuelle centrée sur le socle, dont la toile ne montre qu'une fenêtre ---------- */
  const HAUT = 1000, DIST = 13, cam = new T.PerspectiveCamera(50, 1, 1, 40), LACET = -.52; /* tourné vers le centre de la page */
  const visee = V(0, .58, 0), site = .5; cam.position.set(0, Math.sin(site), Math.cos(site)).multiplyScalar(DIST).add(visee); cam.lookAt(visee); cam.updateMatrixWorld();
  const droite = V().setFromMatrixColumn(cam.matrixWorld, 0), haut = V().setFromMatrixColumn(cam.matrixWorld, 1), face = V().setFromMatrixColumn(cam.matrixWorld, 2);
  let ech = 72, cx = 0, cy = 0, W = 0, H = 0, grande = null, VW = 0, VH = 0;
  const cadrer = g => {
    if (g === grande) return; grande = g;
    W = Math.round(Math.min(VW, cx + ech * (g ? 7.4 : 3))); H = Math.round(Math.min(VH, cy + ech * (g ? 7.2 : 2.5)));
    R.setPixelRatio(2) /* lisse aussi les écrans ordinaires */; R.setSize(W, H); cam.fov = 2 * Math.atan(HAUT / ech / 2 / DIST) * 180 / Math.PI; cam.aspect = 1;
    cam.setViewOffset(HAUT, HAUT, HAUT / 2 - W + cx, HAUT / 2 - H + cy, W, H);
  };
  const mesurer = () => { const s = getComputedStyle(el); VW = document.documentElement.clientWidth; VH = innerHeight; ech = parseFloat(s.getPropertyValue('--objet')) / 2.8; cx = parseFloat(s.paddingRight) + ech * 1.42; cy = parseFloat(s.paddingBottom) + ech * .98; const g = grande; grande = null; cadrer(!!g); };
  /* Un point de l'espace en pixels CSS depuis le coin bas droit de la fenêtre (x vers la gauche, y vers le haut) */
  const pt = V(), ecran = (p, o = {}) => { pt.copy(p).sub(visee); const k = ech * DIST / (DIST - pt.dot(face)); o.x = cx - pt.dot(droite) * k; o.y = cy + pt.dot(haut) * k; return o; };

  /* ---------- Mouvement ---------- */
  const Q = () => new T.Quaternion(), qPose = Q(), qAir = Q(), qa = Q();
  { const a = 1.12, x = V().addScaledVector(droite, Math.cos(a)).addScaledVector(haut, Math.sin(a)).addScaledVector(face, .22).normalize();
    const y = V().addScaledVector(droite, Math.sin(a) * .8).addScaledVector(haut, -Math.cos(a) * .8).addScaledVector(face, -.62); y.addScaledVector(x, -y.dot(x)).normalize(); qAir.setFromRotationMatrix(new T.Matrix4().makeBasis(x, y, V().crossVectors(x, y))); }
  const p = V(), v = V(), but = V(), repos = V(), prisePt = V(), boutPt = V(), t1 = V(), t2 = V(), t3 = V(), t4 = V();
  let accroche = true, tenu = null, leve = 0, vl = 0, rz = 0, vz = 0, rx = 0, vx = 0, lac = 0, vlac = 0, blac = 0, tan = 0, vtan = 0, btan = 0, temps = 0, calmeDepuis = 0;
  const suspendu = V(), airPos = () => suspendu.copy(visee).addScaledVector(droite, -.62).addScaledVector(haut, VH < 700 ? 1.95 : 2.35).addScaledVector(face, .9);
  const poserTout = () => { tout.rotation.set(tan, LACET + lac, 0, 'YXZ'); tout.updateMatrixWorld(); repos.copy(POSE).applyMatrix4(tout.matrixWorld); qPose.setFromRotationMatrix(tout.matrixWorld); prisePt.copy(PRISE).applyMatrix4(tout.matrixWorld); };
  const poserCombine = () => { combine.quaternion.copy(qPose).slerp(qAir, leve); combine.quaternion.premultiply(qa.setFromAxisAngle(face, rz)).premultiply(qa.setFromAxisAngle(droite, rx)); combine.position.copy(p); combine.updateMatrixWorld(); boutPt.copy(BOUT).applyMatrix4(combine.matrixWorld); };

  const PORTEE = 3;
  const pas = () => {
    temps += 1 / 60;
    vlac += (blac - lac) * .05 - vlac * .3; lac += vlac; vtan += (btan - tan) * .05 - vtan * .3; tan += vtan; poserTout();
    let k = .1, f = .24;
    if (tenu) {
      but.copy(tenu.depart).addScaledVector(droite, tenu.dx / ech).addScaledVector(haut, -tenu.dy / ech);
      const d = t1.copy(but).sub(repos).length();
      if (accroche) { if (d < .3) { but.copy(repos).addScaledVector(t1, .16); k = .3; f = .5; } else { accroche = false; v.addScaledVector(haut, .035); vz += .02; } }
      if (!accroche) { but.addScaledVector(face, .95 * doux(.1, 1.5, d) - (tenu.avance || 0)); k = .17; f = .42;
        /* au bout du cordon, la main continue mais le combiné résiste */
        t1.copy(but).sub(prisePt); const L = t1.length(); if (L > PORTEE) but.copy(prisePt).addScaledVector(t1, (PORTEE + 1.5 * (1 - Math.exp(-(L - PORTEE) / 2.4))) / L); }
      if (!ouvert() && d > 1.05) basculer(true);
    } else if (ouvert()) {
      accroche = false; airPos(); const amorti = Math.max(0, 1 - calmeDepuis / 420); but.copy(suspendu).addScaledVector(haut, Math.sin(temps * 1.9) * .05 * amorti).addScaledVector(droite, Math.sin(temps * 1.25) * .025 * amorti); k = .045; f = .17;
    } else {
      but.copy(repos); t1.copy(p).sub(repos); const loin = Math.hypot(t1.x, t1.z); if (loin > .1) but.y += Math.min(.75, loin * .8); k = .085; f = .23;
    }
    v.addScaledVector(t1.copy(but).sub(p), k).addScaledVector(v, -f); p.add(v);
    /* Il ne traverse pas son berceau : il y rebondit */
    if (!ouvert() && !tenu) { t1.copy(p).sub(repos); if (Math.hypot(t1.x, t1.z) < .25 && t1.y < 0) { p.y = repos.y; if (v.y < -.012) { v.y *= -.42; vz += (Math.random() - .5) * .03; vtan += .004; } else v.y = 0; accroche = true; } }
    const lb = accroche ? 0 : ouvert() ? 1 : doux(.3, 2, t1.copy(p).sub(repos).length());
    /* Le cordon garde la mémoire de sa boucle : entière au repos, faible en l'air, nulle quand on l'étire */
    const vers = accroche ? 1 : .3 * (1 - doux(1.7, 2.8, prisePt.distanceTo(boutPt))); range += borne(vers - range, -.08, .02);
    vl += (lb - leve) * (lb > leve ? .06 : .11) - vl * .32; leve = borne(leve + vl, -.06, 1.12);
    vz += (borne(-v.dot(droite) * 1.7, -.7, .7) - rz) * .075 - vz * .2; rz += vz; vx += (borne(-v.dot(haut) * 1.1, -.5, .5) - rx) * .075 - vx * .22; rx += vx;
    poserCombine(); chaine();
    return Math.abs(v.x) + Math.abs(v.y) + Math.abs(v.z) + Math.abs(vl) + Math.abs(vz) + Math.abs(vx) + Math.abs(vlac) + Math.abs(vtan);
  };
  let agite = 1;
  const chaine = () => {
    const seg = Math.max(REPOS, prisePt.distanceTo(boutPt) * 1.03) / (NN - 1); agite = 0;
    t3.copy(pli[NN - 1]).applyMatrix4(tout.matrixWorld).sub(boutPt).negate();
    for (let s = 0; s < 2; s++) {
      for (let i = 1; i < NN - 1; i++) { const n = noeud[i], a = avant[i]; t1.copy(n).sub(a).multiplyScalar(n.y < RAYON + .01 ? .8 : .965); a.copy(n); n.add(t1); n.y -= .005 * (1 - range); if (range) n.lerp(t2.copy(pli[i]).applyMatrix4(tout.matrixWorld).addScaledVector(t3, i / (NN - 1)), range * .12); }
      for (let r = 0; r < 14; r++) {
        noeud[0].copy(prisePt); noeud[NN - 1].copy(boutPt);
        /* Les bouts sortent droit de leur embout */
        t2.set(-1, 0, 0).transformDirection(tout.matrixWorld); noeud[1].copy(prisePt).addScaledVector(t2, seg); t2.set(-1, -.1, 0).transformDirection(combine.matrixWorld); noeud[NN - 2].copy(boutPt).addScaledVector(t2, seg);
        for (let i = 0; i < NN - 1; i++) { const a = noeud[i], b = noeud[i + 1]; t1.copy(b).sub(a); const L = t1.length() || 1e-5; t1.multiplyScalar((L - seg) / L * .5); a.add(t1); b.sub(t1); }
        for (let i = 0; i < NN - 2; i++) { const a = noeud[i], b = noeud[i + 2]; t1.copy(b).sub(a); const L = t1.length() || 1e-5, m = seg * 1.86; if (L < m) { t1.multiplyScalar((L - m) / L * .3); a.add(t1); b.sub(t1); } }
        /* Deux spires ne se traversent pas */
        if (r % 4 === 0) for (let i = 1; i < NN - 6; i++) for (let j = i + 5; j < NN - 1; j++) { t1.copy(noeud[j]).sub(noeud[i]); const L = t1.length() || 1e-5; if (L < ECART) { t1.multiplyScalar((L - ECART) / L * .4); noeud[i].add(t1); noeud[j].sub(t1); } }
        for (let i = 1; i < NN - 1; i++) { const n = noeud[i]; if (n.y < RAYON) n.y = RAYON;
          /* hors du socle : on repousse par la gauche */
          t2.copy(n); tout.worldToLocal(t2); const paroi = -1.13 + Math.max(0, t2.y - .3) * .7; if (t2.y < .9 && t2.x > paroi && t2.x < 0 && Math.abs(t2.z) < 1.1) { t2.x += (paroi - t2.x) * .5; n.copy(tout.localToWorld(t2)); } }
      }
    }
    noeud[0].copy(prisePt); noeud[NN - 1].copy(boutPt);
    for (let i = 1; i < NN - 1; i++) agite = Math.max(agite, noeud[i].distanceTo(avant[i]));
  };
  const enrouler = () => { for (let i = 0; i < NN; i++) { noeud[i].copy(pli[i]).applyMatrix4(tout.matrixWorld); avant[i].copy(noeud[i]); } };

  const courbe = (u, o) => { const x = borne(u, 0, .99999) * (NN - 1), i = Math.floor(x), t = x - i, a = noeud[Math.max(0, i - 1)], b = noeud[i], c = noeud[i + 1], d = noeud[Math.min(NN - 1, i + 2)], tt = t * t, ttt = tt * t;
    for (const k of ['x', 'y', 'z']) o[k] = .5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * tt + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * ttt); return o; };
  const ax = V(), ay = V(), tg = V(), c0 = V(), c1 = V(), centre = V(), prec = V(), dir = V(), nn1 = V(), bb = V(), suivant = V();
  const dessinerCordon = () => {
    let L = 0; for (let i = 0; i < NN - 1; i++) L += noeud[i].distanceTo(noeud[i + 1]);
    /* Longueur de fil constante : plus on étire, plus les spires se resserrent */
    const file = Math.hypot(SPIRES * 2 * Math.PI * RAYON, REPOS), r0 = Math.sqrt(Math.max(.0004, file * file - L * L)) / (SPIRES * 2 * Math.PI);
    ax.set(.31, .2, .93); const pts = [];
    for (let i = 0; i <= NT; i++) {
      const u = i / (NT - 1), bout = doux(0, .04, u) * doux(0, .06, 1 - u);
      courbe(u, c0); courbe(u + .004, c1); if (u > .995) { courbe(u - .004, c1); tg.copy(c0).sub(c1); } else tg.copy(c1).sub(c0); tg.normalize();
      ax.addScaledVector(tg, -ax.dot(tg)).normalize(); ay.crossVectors(tg, ax); const a = i / PAS * Math.PI * 2, r = r0 * bout;
      suivant.copy(c0).addScaledVector(ax, Math.cos(a) * r).addScaledVector(ay, Math.sin(a) * r);
      if (i) { dir.copy(suivant).sub(centre); if (i > 1) dir.add(t4.copy(centre).sub(prec)); dir.normalize(); nn1.copy(centre).sub(c1.copy(pts[0] || c0)); if (nn1.lengthSq() < 1e-6) nn1.set(0, 1, 0); nn1.addScaledVector(dir, -nn1.dot(dir)).normalize(); bb.crossVectors(dir, nn1);
        const o = (i - 1) * COTES * 3; for (let j = 0; j < COTES; j++) { const w = j / COTES * Math.PI * 2, co = Math.cos(w), si = Math.sin(w), q = o + j * 3; for (let m = 0; m < 3; m++) { const e = co * nn1.getComponent(m) + si * bb.getComponent(m); cn[q + m] = e; cp[q + m] = centre.getComponent(m) + e * FIL; } } }
      prec.copy(centre); centre.copy(suivant); (pts[0] ||= V()).copy(c0);
    }
    cg.attributes.position.needsUpdate = cg.attributes.normal.needsUpdate = true;
    for (let i = 0; i < NN; i++) { const n = noeud[i]; t1.copy(noeud[Math.min(NN - 1, i + 1)]).sub(noeud[Math.max(0, i - 1)]); t1.y = 0; if (t1.lengthSq() < 1e-6) t1.set(1, 0, 0); t1.normalize(); const l = .13 + n.y * .22, dx = n.y * .3, dz = n.y * .16, f = .34 * Math.exp(-n.y * 1.5);
      for (let c = 0; c < 2; c++) { const s = c ? 1 : -1, q = i * 6 + c * 3; op[q] = n.x + dx - t1.z * l * s; op[q + 1] = .004; op[q + 2] = n.z + dz + t1.x * l * s; oa[i * 4 + c * 2] = s; oa[i * 4 + c * 2 + 1] = f; } }
    og.attributes.position.needsUpdate = og.attributes.ob.needsUpdate = true;
  };

  /* ---------- Silhouettes cliquables et bulle ---------- */
  const extremes = g => { const L = []; for (const m of g.children) if (m.isMesh && m.material === dehors || m.name.endsWith('plastique')) { const a = m.geometry.attributes.position; for (let i = 0; i < 60; i++) { const h = 1 - 2 * (i + .5) / 60, r = Math.sqrt(1 - h * h), an = i * 2.4; let mx = -1e9, id = 0; for (let j = 0; j < a.count; j++) { const s = a.getX(j) * Math.cos(an) * r + a.getY(j) * h + a.getZ(j) * Math.sin(an) * r; if (s > mx) { mx = s; id = j; } } L.push(V().fromBufferAttribute(a, id).multiply(m.scale)); } } return L; };
  const enveloppe = P => { P.sort((a, b) => a[0] - b[0] || a[1] - b[1]); const tour = L => { const h = []; for (const q of L) { while (h.length > 1 && (h.at(-1)[0] - h.at(-2)[0]) * (q[1] - h.at(-2)[1]) - (h.at(-1)[1] - h.at(-2)[1]) * (q[0] - h.at(-2)[0]) <= 0) h.pop(); h.push(q); } h.pop(); return h; }; return [...tour(P), ...tour([...P].reverse())]; };
  const exS = extremes(socle), exC = extremes(combine), e2 = {};
  const forme = (L, g) => L.map(q => { ecran(t1.copy(q).applyMatrix4(g.matrixWorld), e2); return [e2.x, e2.y]; });
/* Le bouton est découpé à la silhouette, agrandie de quelques pixels pour le doigt ; le même tracé sert de contour au clavier */
  const contour = (P, plus) => { const h = enveloppe(P), mx = h.reduce((s, q) => s + q[0], 0) / h.length, my = h.reduce((s, q) => s + q[1], 0) / h.length; return h.map(([x, y]) => { const d = Math.hypot(x - mx, y - my) || 1, k = 1 + plus / d; return [VW - mx - (x - mx) * k, VH - my - (y - my) * k].map(q => q.toFixed(1)); }); };
  /* Coins arrondis : courbes entre les milieux des côtés */
  const lisse = h => h.flatMap((b, i) => { const a = h.at(i - 1), c = h[(i + 1) % h.length]; return [0, .25, .5, .75].map(t => [0, 1].map(k => ((+a[k] + +b[k]) / 2 * (1 - t) ** 2 + 2 * t * (1 - t) * b[k] + (+b[k] + +c[k]) / 2 * t * t).toFixed(1))); });
  const decoupe = P => `polygon(${P.map(([x, y]) => `${x}px ${y}px`).join()})`;
  const corps = bulle.firstElementChild; let bx = 0, by = 0, bulleVue = false, retard = 0;
  const placer = () => {
    const S2 = forme(exS, socle), C2 = forme(exC, combine); zone.style.clipPath = decoupe(contour(S2, 2));
    const trace = contour(accroche && !ouvert() ? [...S2, ...C2] : C2, 7); bouton.style.clipPath = decoupe(trace);
    if (document.activeElement === bouton) { const F = noeud.map(q => { ecran(q, e2); return [[-1, 0], [1, 0], [0, -1], [0, 1]].map(([a, b]) => [e2.x + a * ech * RAYON, e2.y + b * ech * RAYON]); }).flat(), d = `M${lisse(contour(accroche && !ouvert() ? [...S2, ...C2, ...F] : C2, 16)).map(([x, y]) => `${Math.min(x, VW - 3)} ${Math.min(y, VH - 3)}`).join('L')}Z`; for (const c of cerne.children) c.setAttribute('d', d); }
    if (!ouvert()) { bulleVue = false; retard = 0; return; }
    ecran(t1.copy(OUIE).applyMatrix4(combine.matrixWorld), e2); const lw = bulle.offsetWidth, lh = bulle.offsetHeight, ex = e2.x, ey = e2.y;
    /* Lâché, le combiné monte vers une place connue : la bulle s'y tient déjà et seule sa pointe le suit */
    if (!tenu) ecran(t1.copy(OUIE).applyQuaternion(qAir).add(airPos()), e2);
    const vx = e2.x, vy = e2.y;
    /* À gauche de l'écouteur s'il y a la place, sinon au-dessus */
    const cote = vx + ech * .5 + lw + 14 < VW, cibleX = borne(vx + ech * .62, 14, VW - lw - 14), cibleY = borne(cote ? vy - lh * .32 : vy + ech * .9, 14, VH - lh - 14);
    if (!bulleVue || calme) { bx = cibleX; by = cibleY; bulleVue = true; } else { bx += (cibleX - bx) * .16; by += (cibleY - by) * .16; if (tenu && cote) bx = Math.min(Math.max(bx, ex + ech * .4), VW - lw - 14); }
retard = Math.abs(cibleX - bx) + Math.abs(cibleY - by);
    bulle.style.transform = `translate(${-bx}px,${-by}px)`;
    /* La pointe part du bord de la bulle et vise l'écouteur */
    const X = q => VW - q, Y = q => VH - q, m = borne(ey, by + 48, by + lh - 48), gx = ex + ech * .2, n = X(borne(ex, bx + 60, bx + lw - 40));
    /* Bulle et pointe grandissent depuis l'écouteur */
    const ox = cote ? X(gx) : X(ex), oy = cote ? Y(ey) : Y(ey + ech * .34); queue.style.transformOrigin = `${ox}px ${oy}px`; corps.style.transformOrigin = `${ox - (VW - bx - lw)}px ${oy - (VH - by - lh)}px`;
    [4, 1.5].forEach((r, i) => queue.children[i].setAttribute('d', cote ? `M${X(bx) - r} ${Y(m + 15)}L${X(gx)} ${Y(ey)}L${X(bx) - r} ${Y(m - 15)}` : `M${n - 15} ${Y(by) - r}L${X(ex)} ${Y(ey + ech * .34)}L${n + 15} ${Y(by) - r}`));
  };

  const rendre = () => {
    dessinerCordon(); placer();
    t1.copy(p).sub(repos); const h = Math.max(0, p.y - repos.y); ombreC.position.set(0, .002, 0); t2.set(t1.x + h * .3, 0, t1.z + h * .16).applyAxisAngle(V(0, 1, 0), -tout.rotation.y); ombreC.position.x = t2.x; ombreC.position.z = t2.z; ombreC.scale.setScalar(1 + h * .18); ombreC.material.opacity = Math.exp(-h * .8);
    ombreS.visible = ombreC.visible = true; R.render(S, cam);
  };

  /* ---------- Horloge : pas fixes de 1/60 s, arrêt complet au repos ---------- */
  let tourne = 0, der = 0, reste = 0, tranquille = 0;
  const boucle = t => {
    reste = Math.min(reste + (der ? t - der : 16.7), 50); der = t; let bouge = -1;
    while (reste >= 16.6) { bouge = pas(); reste -= 16.6; calmeDepuis++; }
    /* Écran plus rapide que 60 Hz : cette image n'a rien calculé, elle ne compte ni comme mouvement ni comme repos */
    if (bouge < 0) { tourne = requestAnimationFrame(boucle); return; }
    tranquille = bouge < .0012 && agite < .0007 && retard < .5 && !tenu ? tranquille + 1 : 0;
    const vagabonde = ouvert() && !tenu && calmeDepuis < 420;
    if (tranquille > 12 && !vagabonde) { v.set(0, 0, 0); if (accroche && !ouvert()) cadrer(false); rendre(); tourne = der = reste = 0; return; }
    rendre(); tourne = requestAnimationFrame(boucle);
  };
  const lancer = () => { if (calme) return figer(); tranquille = 0; if (!tourne) tourne = requestAnimationFrame(boucle); };
  /* Mouvement réduit : on calcule la fin sans la montrer */
  const figer = () => { calmeDepuis = 420; for (let i = 0; i < 420; i++) pas(); cadrer(ouvert() || !!tenu); rendre(); };

  /* ---------- Gestes ---------- */
  const saisir = e => {
    if (e.button || tenu) return; const cote = e.currentTarget;
    tenu = { x: e.clientX, y: e.clientY, dx: 0, dy: 0, course: 0, cote, id: e.pointerId, etait: ouvert(), depart: p.clone(), t: e.timeStamp };
    if (ouvert()) { const d = t1.copy(p).sub(repos).length(); tenu.avance = .95 * doux(.1, 1.5, d); }
    cote.setPointerCapture(e.pointerId); el.classList.add('tenu'); cadrer(true); lancer();
  };
  const tirer = e => { if (!tenu || e.pointerId !== tenu.id) return; const s = tenu.cote === zone && tenu.etait ? 0 : 1; tenu.course = Math.max(tenu.course, Math.hypot(e.clientX - tenu.x, e.clientY - tenu.y)); tenu.dx = (e.clientX - tenu.x) * s; tenu.dy = (e.clientY - tenu.y) * s; if (!calme) lancer(); };
  const relacher = e => {
    if (!tenu || e.pointerId !== tenu.id) return; const { course, etait, t, depart, dx, dy } = tenu, souris = e.pointerType === 'mouse'; tenu = null; el.classList.remove('tenu'); calmeDepuis = 0; temps = 0;
    /* Un pouce dérive : le toucher est jugé plus large que le clic */
    const touche = course < (souris ? 5 : 14) || (!souris && course < 20 && e.timeStamp - t < 250);
    if (e.type === 'pointerup' && (touche || calme)) basculer(!etait);
    /* Un geste sec se termine avant que le combiné ait eu le temps de suivre : il décroche quand même */
    else if (e.type === 'pointerup' && !ouvert() && !etait && course > ech * 1.05) basculer(true);
    /* Reposé si la main le ramène au berceau ; on juge la main, car le combiné la suit avec retard */
    else if (ouvert() && t1.copy(depart).addScaledVector(droite, dx / ech).addScaledVector(haut, -dy / ech).sub(repos).projectOnPlane(face).length() < .8) basculer(false);
    lancer();
  };
  for (const c of [bouton, zone]) { ecoute(c, 'pointerdown', saisir); ecoute(c, 'pointermove', tirer); ecoute(c, 'pointerup', relacher); ecoute(c, 'pointercancel', relacher); }
  /* À l'approche du curseur, il se tourne un peu vers lui et le combiné frémit */
  let pres = false;
  if (!calme && matchMedia('(hover:hover)').matches) ecoute(window, 'pointermove', e => {
    if (e.pointerType === 'touch' || el.classList.contains('range')) return;
    const dx = e.clientX - (VW - cx), dy = e.clientY - (VH - cy), n = Math.hypot(dx, dy) < ech * 4.2;
    if (!n && !pres) return;
    if (n && !pres && accroche && !tenu) { vz += .016; v.y += .022; vlac += .004; } pres = n;
    blac = n ? borne(dx / ech / 4, -1, 1) * .17 : 0; btan = n ? borne(dy / ech / 4, -1, 1) * .07 : 0; lancer();
  }, { passive: true });
  ecoute(bouton, 'focus', () => { if (!tourne) placer(); });
  ecoute(window, 'resize', () => { mesurer(); lancer(); if (!tourne) rendre(); });
  ecoute(toile, 'webglcontextlost', e => { e.preventDefault(); cancelAnimationFrame(tourne); perdu(); });

  mesurer(); poserTout(); p.copy(repos); poserCombine(); enrouler(); for (let i = 0; i < 260; i++) pas(); v.set(0, 0, 0);
  await R.compileAsync(S, cam); el.prepend(toile); rendre();

  return {
    lancer,
    suivre(o, vite) { calmeDepuis = 0; temps = 0; if (o || tenu) cadrer(true); if (o && !tenu && !calme && !vite) { v.addScaledVector(haut, .07); vz += .03; } if (o) placer(); lancer(); },
detruire() { fin.abort(); cancelAnimationFrame(tourne); tourne = 1; tenu = null; el.classList.remove('tenu'); S.traverse(o => { o.geometry?.dispose(); if (o.material) { o.material.map?.dispose(); o.material.dispose(); } }); S.environment.dispose(); R.dispose(); R.forceContextLoss(); toile.remove(); zone.style.clipPath = bouton.style.clipPath = ''; bulle.style.transform = ''; },
  };
}
