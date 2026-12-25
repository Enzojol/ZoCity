/* Console, téléviseur, cartouches, adaptateur et manette du monde Skills : lecture du GLB, matières et éclairage.
   Unité : le décimètre. y en haut, z vers le spectateur. T est le module three.js.
   const o = await charger(T, R); eclairer(T, R, scene); scene.add(o.console, o.tele, o.cartouche('lasttrack')); */
const ici = u => new URL(u, import.meta.url).href;

/* Couleur de la coque de chaque cartouche ; son étiquette est affiches/skills/<id>.webp */
const COQUES = { 'proxmox-ops': '#f0401f', 'tailscale-ops': '#ff6fa8', 'fandom-kb': '#12a87c', lasttrack: '#2743e0', homelab: '#ff8412' };

/* Poses utiles, dans le repère de la console. La trappe pivote sur x : 0 fermée, TRAPPE ouverte. */
export const BRANCHEE = [0, .80, -.12], TRAPPE = -1.5;

/* Maillages quantifiés, une primitive par matière, sans animation : le lecteur complet pèserait 150 Ko de plus */
function lire(T, brut, matiere) {
  const nj = new DataView(brut).getUint32(12, true), J = JSON.parse(new TextDecoder().decode(new Uint8Array(brut, 20, nj))), base = 28 + nj;
  const Type = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array }, N = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 };
  const nom = { POSITION: 'position', NORMAL: 'normal', COLOR_0: 'color', TEXCOORD_0: 'uv' };
  const attribut = i => {
    const a = J.accessors[i], v = J.bufferViews[a.bufferView], A = Type[a.componentType], t = new A(brut, base + v.byteOffset, v.byteLength / A.BYTES_PER_ELEMENT), n = N[a.type], pas = v.byteStride / A.BYTES_PER_ELEMENT;
    return pas && pas !== n ? new T.InterleavedBufferAttribute(new T.InterleavedBuffer(t, pas), n, 0, !!a.normalized) : new T.BufferAttribute(t, n, !!a.normalized);
  };
  const noeuds = J.nodes.map(n => {
    const o = new T.Group();
    if (n.mesh !== undefined) for (const p of J.meshes[n.mesh].primitives) {
      const g = new T.BufferGeometry(); for (const k in p.attributes) g.setAttribute(nom[k], attribut(p.attributes[k])); g.setIndex(attribut(p.indices));
      const m = new T.Mesh(g, matiere[J.materials[p.material].name]); m.castShadow = m.receiveShadow = true; o.add(m);
    }
    o.name = n.name; if (n.translation) o.position.fromArray(n.translation); if (n.scale) o.scale.fromArray(n.scale); return o;
  });
  J.nodes.forEach((n, i) => n.children?.forEach(c => noeuds[i].add(noeuds[c])));
  return Object.fromEntries(noeuds.map(o => [o.name, o]));
}

/* Le grain du plastique moulé */
function grain(T) {
  const c = document.createElement('canvas'), n = c.width = c.height = 128, x = c.getContext('2d'), im = x.createImageData(n, n);
  for (let i = 0; i < n * n; i++) { im.data.fill(110 + Math.random() * 70, i * 4, i * 4 + 3); im.data[i * 4 + 3] = 255; }
  x.putImageData(im, 0, 0);
  const t = new T.CanvasTexture(c); t.wrapS = t.wrapT = T.RepeatWrapping; t.repeat.set(9, 9); return t;
}

export async function charger(T, R) {
  const L = new T.TextureLoader(), finesse = Math.min(8, R.capabilities.getMaxAnisotropy()), liste = [];
  const image = async (u, retourner = false) => { const t = await L.loadAsync(ici(u)); t.colorSpace = T.SRGBColorSpace; t.flipY = retourner; t.anisotropy = finesse; liste.push(t); return t; };
  const [glb, tc, tt, tp, td] = await Promise.all([fetch(ici('../objets/skills.glb')).then(r => r.ok ? r.arrayBuffer() : Promise.reject(r.status)), ...['console', 'tele', 'petits', 'decalques'].map(n => image(`../objets/skills-${n}.webp`))]);
  const bosse = grain(T); liste.push(bosse);
  const plastique = (o, plus = {}) => new T.MeshPhysicalMaterial({ roughness: .34, clearcoat: .5, clearcoatRoughness: .2, bumpMap: bosse, bumpScale: .4, ...o, ...plus });
  const M = {
    'cuit-console': plastique({ map: tc }), 'cuit-tele': plastique({ map: tt }, { clearcoat: .7, clearcoatRoughness: .14 }), 'cuit-petits': plastique({ map: tp }),
    uni: new T.MeshPhysicalMaterial({ vertexColors: true, roughness: .28, clearcoat: .7, clearcoatRoughness: .12 }),
    metal: new T.MeshStandardMaterial({ vertexColors: true, metalness: .62, roughness: .28, envMapIntensity: 1.2 }),
    imprime: new T.MeshStandardMaterial({ map: td, transparent: true, roughness: .5, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }),
    etiquette: new T.MeshPhysicalMaterial({ color: '#d9d2c4', roughness: .42, clearcoat: .55, clearcoatRoughness: .16 }),
    dalle: new T.MeshPhysicalMaterial({ color: '#05050a', roughness: .09, clearcoat: 1, clearcoatRoughness: .04, emissive: '#fff', emissiveIntensity: 0 }),
    voyant: new T.MeshStandardMaterial({ color: '#7a0a04', roughness: .25, emissive: '#ff1c08', emissiveIntensity: 0 }),
  };
  const O = lire(T, glb, M), copies = [];
  const propre = m => { const c = m.clone(); copies.push(c); return c; };
  O['adaptateur-voyant'].traverse(m => { if (m.isMesh) m.material = propre(M.voyant); });
  const coller = (o, t) => o.traverse(m => { if (m.isMesh) { m.material = propre(M.etiquette); m.material.color.set('#fff'); m.material.map = t; } });
  image('../affiches/skills/garde-fou.webp').then(t => coller(O['adaptateur-etiquette'], t));
  const modele = O.cartouche;
  return {
    noeuds: O, matieres: M, console: O.console, tele: O.tele, adaptateur: O.adaptateur, manette: O.manette,
    /* La même géométrie pour toutes ; clé : un id de COQUES. dos : une texture 8:5 facultative pour l'étiquette arrière */
    async cartouche(id, dos = null) {
      const c = modele.clone(true), t = await image(`../affiches/skills/${id}.webp`), k = propre(M['cuit-petits']);
      k.color.set(COQUES[id]); c.name = `cartouche:${id}`;
      c.traverse(m => { if (m.isMesh && m.material === M['cuit-petits']) m.material = k; });
      coller(c.getObjectByName('cartouche-etiquette'), t);
      if (dos) coller(c.getObjectByName('cartouche-dos'), dos);
      return c;
    },
    /* Peint la dalle avec une texture (canvas 4:3). flipY doit valoir false. force : lumière émise */
    dalle(t, force = 1.15) { t.flipY = false; t.colorSpace = T.SRGBColorSpace; M.dalle.emissiveMap = t; M.dalle.emissiveIntensity = t ? force : 0; M.dalle.needsUpdate = true; },
    detruire() { modele.traverse(m => m.geometry?.dispose()); for (const o of Object.values(O)) o.traverse(m => m.geometry?.dispose()); [...Object.values(M), ...copies].forEach(m => m.dispose()); liste.forEach(t => t.dispose()); },
  };
}

/* Studio photo : plafonnier doux à gauche, longue rampe à droite, mur et sol jaunes qui rebondissent, fenêtre à croisillon qui se reflète dans la dalle */
const STUDIO = `varying vec3 d;float boite(vec3 n,vec3 c,vec3 u,vec2 t,float b){float z=dot(n,c);if(z<=0.)return 0.;vec3 v=normalize(cross(c,u));vec2 p=abs(vec2(dot(n,v),dot(n,cross(v,c)))/z)-t;return 1.-smoothstep(-b,b,max(p.x,p.y));}
void main(){vec3 n=normalize(d);vec3 k=mix(vec3(.62,.34,.05),vec3(.26,.24,.28),smoothstep(-.35,.5,n.y));
k+=vec3(.75,.42,.04)*smoothstep(.2,-.9,n.z)*smoothstep(-.7,.3,n.y);
k+=vec3(7.,6.6,5.9)*boite(n,normalize(vec3(-.75,1.,.55)),vec3(0,0,1),vec2(.38,.3),.05);
k+=vec3(4.6,2.6,3.2)*boite(n,normalize(vec3(1.,.4,-.1)),vec3(0,1,0),vec2(.1,.8),.04);
k+=vec3(1.5,1.7,2.6)*boite(n,normalize(vec3(-1.,.25,-.2)),vec3(0,1,0),vec2(.1,.7),.05);
k+=vec3(1.4)*boite(n,normalize(vec3(0.,.42,1.)),vec3(0,1,0),vec2(1.1,.08),.05);
k+=vec3(3.4,3.,2.6)*boite(n,normalize(vec3(-.25,.62,-1.)),vec3(0,1,0),vec2(.8,.14),.16);
vec3 f=normalize(vec3(-.17,.02,1.));k+=vec3(2.4,2.5,2.9)*(boite(n,f+vec3(-.052,.045,0.),vec3(0,1,0),vec2(.045,.036),.006)+boite(n,f+vec3(.052,.045,0.),vec3(0,1,0),vec2(.045,.036),.006)+boite(n,f+vec3(-.052,-.04,0.),vec3(0,1,0),vec2(.045,.036),.006)+boite(n,f+vec3(.052,-.04,0.),vec3(0,1,0),vec2(.045,.036),.006));
gl_FragColor=vec4(k,1.);}`;

/* Pose l'environnement, la lampe principale (ombres) et la lueur bleue de la dalle. Rend de quoi les régler. */
export function eclairer(T, R, S, { ombres = 1024, portee = 4 } = {}) {
  R.toneMapping = T.NeutralToneMapping; R.toneMappingExposure = 1.05;
  const ciel = new T.Mesh(new T.SphereGeometry(10, 32, 16), new T.ShaderMaterial({ side: T.BackSide, toneMapped: false, vertexShader: 'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: STUDIO }));
  const p = new T.PMREMGenerator(R), cible = p.fromScene(new T.Scene().add(ciel), 0, .1, 50, { size: 512 }); p.dispose(); ciel.geometry.dispose(); ciel.material.dispose();
  S.environment = cible.texture; S.environmentIntensity = .85;
  const clef = new T.DirectionalLight('#fff1dc', 2.3); clef.position.set(-4.2, 7.5, 5.2); S.add(clef, clef.target);
  if (ombres) {
    R.shadowMap.enabled = true; R.shadowMap.type = T.PCFSoftShadowMap; clef.castShadow = true; clef.shadow.mapSize.set(ombres, ombres); clef.shadow.radius = 5; clef.shadow.bias = -.0006; clef.shadow.normalBias = .02;
    Object.assign(clef.shadow.camera, { left: -portee, right: portee, top: portee, bottom: -portee, near: 1, far: 22 });
  }
  const lueur = new T.PointLight('#5a63ff', 0, 7, 1.6); S.add(lueur);
  return { clef, lueur, detruire() { cible.dispose(); clef.shadow.map?.dispose(); S.environment = null; S.remove(clef, clef.target, lueur); } };
}
