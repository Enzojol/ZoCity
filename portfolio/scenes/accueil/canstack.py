"""Le distributeur dans la rue, en plâtre. La géométrie, la pose et les images viennent d'un relevé de la rue, gardé hors du dépôt.
python3 canstack.py preparer <relevé>                     # atlas -> hauteurs de gravure, une fois
Blender -b -P canstack.py -- <sortie> releve=<relevé> [apercu] ['{"réglage": valeur}']"""
import base64, json, math, os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

np.seterr(all='ignore')
FOV = 30


# ─── Atlas : ce qui est peint devient une hauteur, sans les mouchetures ni le nom du projet ─

def preparer(releve):
    import cv2, glob
    os.makedirs(f'{releve}/hauteur', exist_ok=True)
    for f in glob.glob(f'{releve}/img/*.png'):
        i = cv2.imread(f, cv2.IMREAD_UNCHANGED)
        if i is None or i.ndim < 3 or min(i.shape[:2]) < 8: continue
        a = i[..., 3].astype('f4') / 255 if i.shape[2] == 4 else np.ones(i.shape[:2], 'f4'); c = i[..., :3]
        h, l = a.shape
        g = (c.astype('f4') / 255) @ np.float32([.0722, .7152, .2126])
        for _ in range(3): g = cv2.bilateralFilter(g, 9, .13, 3)
        # Le nom du projet : l'enseigne redevient un panneau nu dans son filet, la canette du flanc perd ses lettres
        def effacer(points, teinte, bord):
            m = np.zeros((h, l), np.float32); cv2.fillPoly(m, [(np.array(points) * (l, h)).astype(np.int32)], 1); m = cv2.GaussianBlur(m, (0, 0), bord); return g * (1 - m) + teinte * m
        if os.path.basename(f).startswith(ENSEIGNE(releve)):
            g = effacer([(0, .381), (1, .381), (1, .633), (0, .633)], .55, .6); g = effacer([(.022, .403), (.978, .403), (.978, .612), (.022, .612)], .95, .8)
        if os.path.basename(f).startswith(CARROSSERIE(releve)):
            g = effacer([(.592, .335), (.632, .326), (.662, .448), (.622, .458)], .17, 1.2); g = effacer([(.880, .326), (.922, .335), (.890, .458), (.848, .448)], .17, 1.2)
        if os.path.basename(f).startswith(ENSEIGNE(releve)):                 # reste le trait de plume sous le nom
            u = np.linspace(0, 1, 60); x, y = .08 + .84 * u, .592 - .050 * u ** 2; e = .015 * u ** .8 * np.minimum(1, (1 - u) * 30)
            g = effacer([*zip(x, y - e), *zip(x[::-1], (y + e)[::-1])], .55, .8)
        # Clair en bosse, sombre en creux, de part et d'autre du fond qui entoure le dessin ; les faibles écarts restent faibles
        m = cv2.GaussianBlur(g * a, (0, 0), min(h, l) / 24) / np.maximum(cv2.GaussianBlur(a, (0, 0), min(h, l) / 24), .02)
        g = .5 + .5 * np.tanh(4.5 * (g - m)) * np.clip(np.abs(g - m) / .05, 0, 1); g = cv2.GaussianBlur(g, (0, 0), .8)
        cv2.imwrite(f'{releve}/hauteur/{os.path.basename(f)}', (np.dstack([g, g, g, a]).clip(0, 1) * 65535).astype(np.uint16))


def lire_releve(releve): return json.load(open(f'{releve}/rue.json'))
def ENSEIGNE(releve): return next(o['mats'][0]['map']['id'] for o in lire_releve(releve)['objets'] if role(o) == 'plaques')
def CARROSSERIE(releve): return next(o['mats'][0]['map']['id'] for o in lire_releve(releve)['objets'] if role(o) == 'caisse')


def role(o):
    """Ce qu'est un objet du relevé, d'après sa matière. None : une lueur, une vitre, une poussière, une fausse ombre."""
    m = o['mats'][0]; rue = '<street' in o['chemin']; n = o['chemin'].split('<')[0]
    if o['n'] == 0 or m['blend'] == 2: return None
    if n.startswith('rack-'): return 'canette'
    if rue:
        if m['op'] < .5 or 'street-windows' in o['chemin']: return None
        if m['tr'] and m['at'] == .02: return None                            # taches et ombres collées au sol
        if m['couleur'] == '000000': return 'vitrine' if m['map'] else None
        return 'feuilles' if m['side'] == 2 else 'rue'
    if not m['map']: return 'support' if o['n'] > 1 else 'metal'
    if m['tr'] and m['type'] == 'MeshPhongMaterial': return 'vitre' if o['monde'] and o['geo'] and hauteur_de(o) > 6 else 'trappe'
    if m['prog'] and m['couleur'] == '000000': return 'ecran'
    if m['tr']: return 'plaques' if TAILLES[o['geo']][3] > 1000 else 'bouton'
    if m['prog']: return 'caisse' if TAILLES[o['geo']][3] > 1000 else 'volet'
    return 'interieur'


TAILLES = {}
hauteur_de = lambda o: TAILLES[o['geo']][1]
decoder = lambda t, d: np.frombuffer(base64.b64decode(t), d)


def mesurer(d):
    for k, g in d['G'].items(): P = decoder(g['P'], '<f4').reshape(-1, 3); TAILLES[k] = (*(P.max(0) - P.min(0)), len(P))


if sys.argv[1:2] == ['preparer']:
    mesurer(lire_releve(sys.argv[2])); preparer(sys.argv[2]); sys.exit()

# ─── Dans Blender ────────────────────────────────────────────────────────────
import bpy
from mathutils import Matrix
import platre

sortie, *plus = sys.argv[sys.argv.index('--') + 1:]
RELEVE = next(p[7:] for p in plus if p.startswith('releve='))
AXES = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1.]])  # x, y, z de la page -> x, -z, y
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; r = sc.render; r.resolution_x, r.resolution_y = 1920, 1080
D = lire_releve(RELEVE); mesurer(D)
VUE = np.array(D['cam']['monde']).reshape(4, 4).T
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
cam.matrix_world = Matrix((AXES @ VUE).tolist()); cam.data.sensor_fit = 'VERTICAL'; cam.data.angle_y = math.radians(FOV); cam.data.clip_end = 2000


def matiere(nom, m, seuil=None):
    """Une matière dont platre.py lira la gravure et, au besoin, la découpe."""
    q = bpy.data.materials.new(nom); q.use_nodes = True; t = q.node_tree; p = t.nodes['Principled BSDF']; f = m['map'] and f"{RELEVE}/hauteur/{m['map']['id']}.png"
    if f and os.path.exists(f):
        i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(f, check_existing=True); i.image.colorspace_settings.name = 'Non-Color'; i.image.alpha_mode = 'CHANNEL_PACKED'
        t.links.new(i.outputs[0], p.inputs['Base Color'])
        if seuil: s = t.nodes.new('ShaderNodeMath'); s.operation = 'GREATER_THAN'; s.inputs[1].default_value = seuil; t.links.new(i.outputs[1], s.inputs[0]); t.links.new(s.outputs[0], p.inputs['Alpha'])
    return q


IMAGES = {}


def lire_hauteur(ident, uv):
    """La gravure de l'atlas aux points uv, entre -1 et 1."""
    if ident not in IMAGES:
        i = bpy.data.images.load(f'{RELEVE}/hauteur/{ident}.png', check_existing=True); i.colorspace_settings.name = 'Non-Color'; i.alpha_mode = 'CHANNEL_PACKED'
        a = np.empty(i.size[0] * i.size[1] * 4, 'f4'); i.pixels.foreach_get(a); IMAGES[ident] = a.reshape(i.size[1], i.size[0], 4)
    a = IMAGES[ident]; h, l = a.shape[:2]; x, y = np.clip(uv[:, 0] * l - .5, 0, l - 1.01), np.clip(uv[:, 1] * h - .5, 0, h - 1.01); i, j = x.astype(int), y.astype(int); x, y = x - i, y - j
    return (a[j, i, 0] * (1 - x) * (1 - y) + a[j, i + 1, 0] * x * (1 - y) + a[j + 1, i, 0] * (1 - x) * y + a[j + 1, i + 1, 0] * x * y) * 2 - 1


def projeter(V):
    q = (V - VUE[:3, 3]) @ VUE[:3, :3]; k = 540 / math.tan(math.radians(FOV / 2)) / np.maximum(-q[:, 2], .1); return np.stack([960 + q[:, 0] * k, 540 - q[:, 1] * k], 1), -q[:, 2]


def aretes(V, F, N):
    """Pour chaque triangle, ses trois côtés opposés aux sommets 0, 1, 2 : vrai si c'est un pli ou un bord, où la gravure doit s'éteindre."""
    _, inv = np.unique(np.round(V, 3), axis=0, return_inverse=True); G = inv.ravel()[F]; E = np.sort(np.stack([G[:, [1, 2]], G[:, [2, 0]], G[:, [0, 1]]], 1), -1).reshape(-1, 2)
    _, k, c = np.unique(E[:, 0].astype(np.int64) * (G.max() + 1) + E[:, 1], return_inverse=True, return_counts=True); k = k.ravel(); M = np.repeat(N, 3, 0); S = np.zeros((len(c), 3)); np.add.at(S, k, M)
    return ((c[k] < 2) | ((S[k] / c[k][:, None] * M).sum(1) < .985)).reshape(-1, 3)


def graver(V, F, uv, ident, taille, pas=1.8, face=False):
    """Ce qui était peint devient de la matière : les triangles vus sont redécoupés à `pas` pixels et poussés selon l'atlas, de `taille` pixels. `face` : les chanfreins d'une touche restent nets, seul son dessus est gravé."""
    e, z = projeter(V); T = e[F]; cote = np.stack([np.linalg.norm(T[:, i] - T[:, (i + 1) % 3], axis=1) for i in range(3)], 1).max(1)
    vu = (T[..., 0].max(1) > -60) & (T[..., 0].min(1) < 1980) & (T[..., 1].max(1) > -60) & (T[..., 1].min(1) < 1140) & (z[F].min(1) > 5) & (cote > 5)
    b = np.array([(i, j, 14 - i - j) for i in range(15) for j in range(15 - i)]) / 14; q = np.flatnonzero(vu); h = lire_hauteur(ident, np.einsum('kb,tbx->tkx', b, uv[F[q]]).reshape(-1, 2)).reshape(len(q), -1)
    vu[q[np.ptp(h, 1) < .22]] = False                                        # rien de peint : la forme d'origine suffit, et reste lisse
    N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    if face: vu &= N[:, 2] > .97
    pli = aretes(V, F, N); aire = np.abs(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])); haut = aire[:, None] / np.maximum(np.stack([np.linalg.norm(T[:, (i + 1) % 3] - T[:, (i + 2) % 3], axis=1) for i in range(3)], 1), 1e-3)
    PV, PU, PF, base = [], [], [], 0; n = np.clip(np.ceil(np.minimum(cote, 3000) / pas), 1, 1100).astype(int); n = np.where(n > 8, np.ceil(n / 8) * 8, n).astype(int)
    for c in np.unique(n[vu]):
        q = np.flatnonzero(vu & (n == c)); i, j = np.meshgrid(np.arange(c + 1), np.arange(c + 1), indexing='ij'); ok = i + j <= c; num = -np.ones((c + 2, c + 2), int); num[:c + 1, :c + 1][ok] = np.arange(ok.sum())
        b = np.stack([1 - (i + j)[ok] / c, i[ok] / c, j[ok] / c], 1); u = np.stack([num[:c, :c], num[1:c + 1, :c], num[:c, 1:c + 1]], -1)[(i + j)[:c, :c] < c]; w = np.stack([num[1:c + 1, :c], num[1:c + 1, 1:c + 1], num[:c, 1:c + 1]], -1)[(i + j)[:c, :c] < c - 1]; f = np.concatenate([u, w])
        P = np.einsum('kb,tbx->tkx', b, V[F[q]]); U = np.einsum('kb,tbx->tkx', b, uv[F[q]]).reshape(-1, 2); prof = np.einsum('kb,tb->tk', b, z[F[q]]).ravel()
        h = lire_hauteur(ident, U) * taille * np.minimum(prof, 110) / 2015 * np.repeat(np.where(N[q, 1] > .9, 2.2, 1), len(b))                            # un pixel, à cette distance
        bord = np.where(pli[q][:, None], b[None] * haut[q][:, None], 9).min(-1).ravel(); h = h * np.clip(bord / 2.2, 0, 1)                    # en pixels
        PV.append((P + N[q][:, None] * h.reshape(len(q), -1, 1)).reshape(-1, 3)); PU.append(U); PF.append((f[None] + base + np.arange(len(q))[:, None, None] * len(b)).reshape(-1, 3)); base += len(PV[-1])
    fond = V[F[vu]] - N[vu][:, None] * (taille * 1.3 * np.minimum(z[F[vu]].mean(1), 110) / 2015)[:, None, None]; PV.append(fond.reshape(-1, 3)); PU.append(uv[F[vu]].reshape(-1, 2)); PF.append(np.arange(base, base + fond.size // 3).reshape(-1, 3))   # bouche les fentes entre deux pièces
    G = F[~vu]; return np.concatenate([V, *PV]), np.concatenate([G, *[f + len(V) for f in PF]]), np.concatenate([uv, *PU])


def maillage(nom, V, F, uv=None, mat=None, angle=38):
    """F en triangles. Les sommets confondus sont soudés, pour que le lissage et l'arête adoucie passent d'une facette à l'autre."""
    U, inv = np.unique(np.round(V, 4), axis=0, return_inverse=True); G = inv.ravel()[F]; bon = (G[:, 0] != G[:, 1]) & (G[:, 1] != G[:, 2]) & (G[:, 0] != G[:, 2]); G, F = G[bon], F[bon]
    me = bpy.data.meshes.new(nom); me.vertices.add(len(U)); me.vertices.foreach_set('co', U.astype('f4').ravel()); me.loops.add(G.size); me.loops.foreach_set('vertex_index', G.astype('i4').ravel())
    me.polygons.add(len(G)); me.polygons.foreach_set('loop_start', np.arange(0, G.size, 3, dtype='i4'))
    if uv is not None: me.uv_layers.new(name='uv').data.foreach_set('uv', uv[F].astype('f4').ravel())
    me.update(calc_edges=True); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(angle))
    if mat: me.materials.append(mat)
    o = bpy.data.objects.new(nom, me); sc.collection.objects.link(o); return o


def canette(R, bas, haut, n=48):
    """Fond rentré, ceinture d'étiquette, col serré, ourlet : sans sa couleur, une canette ne se reconnaît qu'à ce profil."""
    e = haut - bas; p = [(0, bas + .03), (R * .70, bas + .03), (R * .74, bas), (R * .80, bas), (R * .97, bas + .09), (R * .97, bas + e * .16), (R, bas + e * .175), (R, bas + e * .74), (R * .97, bas + e * .755), (R * .97, haut - .19), (R * .80, haut - .075), (R * .80, haut - .05), (R * .90, haut - .04), (R * .90, haut), (R * .82, haut), (R * .80, haut - .035), (0, haut - .035)]
    a = np.linspace(0, 2 * math.pi, n, False); P = np.array([(r * math.cos(x), y, r * math.sin(x)) for r, y in p for x in a]); i = np.arange(len(p) * n).reshape(-1, n); j = np.roll(i, -1, 1)
    return P, np.concatenate([np.stack([i[:-1], i[1:], j[1:]], -1).reshape(-1, 3), np.stack([i[:-1], j[1:], j[:-1]], -1).reshape(-1, 3)])


GRAVURE = dict(rue=2.2, vitrine=5, caisse=2.6, plaques=2.6, volet=2, interieur=0, bouton=4, vitre=2.5, trappe=2)      # en pixels du décor
for k, o in enumerate(D['objets']):
    quoi = role(o)
    if not quoi: continue
    g = D['G'][o['geo']]; P = decoder(g['P'], '<f4').reshape(-1, 3).astype(float); uv = decoder(g['UV'], '<f4').reshape(-1, 2) if g['UV'] else None
    I = decoder(g['I'], '<u4').reshape(-1, 3).astype(int) if g['I'] else np.arange(len(P)).reshape(-1, 3)
    if quoi == 'canette': P, I = canette(np.hypot(P[:, 0], P[:, 2]).max(), P[:, 1].min(), P[:, 1].max()); uv = None; g = dict(g, plage=dict(start=0, count=None))
    a, n = g['plage']['start'] // 3, g['plage']['count']; I = I[a:a + n // 3] if n else I
    W = np.array(o['monde']).reshape(4, 4).T; T = [W] if not o['inst'] else [W @ q.reshape(4, 4).T for q in decoder(o['inst'], '<f4').reshape(-1, 16).astype(float)]
    V = np.concatenate([(q @ np.c_[P, np.ones(len(P))].T).T[:, :3] for q in T]); F = np.concatenate([I + j * len(P) for j in range(len(T))]); uv = np.tile(uv, (len(T), 1)) if uv is not None else None
    if '<street' in o['chemin']:                                             # l'autre trottoir, derrière l'œil, boucherait la fenêtre
        z = (V - VUE[:3, 3]) @ VUE[:3, 2]; F = F[(z[F] < -4).any(1)]
    taille = GRAVURE.get(quoi, 0)
    if taille: V, F, uv = graver(V, F, uv, o['mats'][0]['map']['id'], taille, 1.8 if quoi in ('rue', 'vitrine') else 1.0, quoi in ('plaques', 'bouton'))
    m = matiere(f'{quoi}_{k}', o['mats'][0], {'vitre': .93, 'plaques': .5, 'bouton': .5, 'feuilles': .5}.get(quoi))
    maillage(f'{quoi}_{k}', (AXES[:3, :3] @ V.T).T, F, uv, m, 50 if quoi == 'canette' else 38)


def boite(nom, x0, x1, y0, y1, z0, z1):
    V = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float); F = np.array([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)])
    maillage(nom, (AXES[:3, :3] @ V.T).T, F)


# Le visage de l'afficheur : deux yeux, une bouche, tels que le décor les fige
for k, (x, y, l, h) in enumerate(((602.76, 15.13, .24, .34), (603.40, 15.13, .24, .34), (603.08, 14.52, .34, .10))): boite(f'visage_{k}', x - l / 2, x + l / 2, y - h / 2, y + h / 2, 4.05, 4.165)

# Les ronds de pluie : le même tirage que dans ../canstack/decor.py, en bourrelets sur le trottoir et la chaussée
ronds = []; g = np.random.default_rng(12); a = np.linspace(0, 2 * math.pi, 73); c = np.linspace(0, math.pi, 7)
for _ in range(230):
    x, z, rayon = g.uniform(-34, 34) + 600, g.uniform(4.6, 40), g.uniform(.15, 1.0); y = -1.3 if z > 13 else 0
    for q, gros in ((rayon, .075), (rayon * .62, .05)):
        gros *= min(1, rayon * 2.2); R = q - gros * np.cos(c)[:, None]; V = np.stack([x + R * np.cos(a), y - .01 + np.broadcast_to(gros * .9 * np.sin(c)[:, None], (7, 73)), z + R * np.sin(a)], -1).reshape(-1, 3)
        i = np.arange(7 * 73).reshape(7, 73); F = np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 3)])
        ronds.append((V, F + 511 * len(ronds)))
maillage('ronds', (AXES[:3, :3] @ np.concatenate([V for V, _ in ronds]).T).T, np.concatenate([F for _, F in ronds]), angle=80)

reglages = dict(imprime=0, epaissir={'feuilles*': 1.2})
reglages.update(json.loads(next((p for p in plus if p.startswith('{')), '{}')))
platre.convertir(**reglages)
platre.rendre(sortie, 'apercu' in plus)
