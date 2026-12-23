"""La ville en plâtre. Blender -b ville.blend -P zocity.py -- <releve.json> <Unbounded.ttf> <sortie> [apercu]
Bâtiments : ville.blend, qui sort de scenes/zocity/ville.py (vitres et enseignes modelées). Le reste (palmiers, arbres, voiliers, grue,
mobilier) et la caméra viennent de la ville en ligne, dont le décor du site est une capture. releve.json, non fourni : pour chaque
objet de la page, sommets et triangles en base64, matrice, couleur, instances."""
import base64, json, math, os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Matrix, Vector
import platre

AXES = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)   # x, y, z de three.js -> x, -z, y
lire = lambda t, d: np.frombuffer(base64.b64decode(t), d)
CAMERA = np.array([[.9044952036545897, .1951314016030178, -.3792257410491598, -28.997474801651638],
                   [-.426483770249032, .4141353959164464, -.8041165758540857, -56.15031249366575],
                   [.00014240791247441495, .8890532098573012, .45780385511965327, 33.73862519244321], [0, 0, 0, 1]])
CHAMP = 22

releve, police, sortie, *plus = sys.argv[sys.argv.index('--') + 1:]
K = 1 / .52; X0, X1, Z0, Z1, BAS = -19.25, 11.25, -11.25, 13, -3.4
sc = bpy.context.scene; r = sc.render; r.resolution_x, r.resolution_y = 1920, 1080
M = CAMERA.copy(); M[:3, 3] *= K
cam = sc.camera; cam.matrix_world = Matrix(M.tolist()); cam.data.sensor_fit = 'VERTICAL'; cam.data.angle_y = math.radians(CHAMP); cam.data.shift_x = cam.data.shift_y = 0

f = bpy.data.fonts.load(police)
for o in bpy.data.objects:
    if o.type == 'FONT':
        o.data.font = f; o.data.extrude = .11 if 'LIVET' in o.name or 'ZOCITY' in o.name else .05

for o in list(sc.objects):
    b = o.name.split('.')[0]
    if b in ('sol', 'mer', 'tranche', 'coupe', 'coque', 'voile', 'l', 'Sphere', 'Cone', 'p', 'arbre') or b.startswith('palmier'): bpy.data.objects.remove(o)


def maillage(nom, V, F, angle=35):
    me = bpy.data.meshes.new(nom); V, F = np.asarray(V, np.float32), np.asarray(F, np.int32); n, k = F.shape
    me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(n * k); me.loops.foreach_set('vertex_index', F.ravel())
    me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, n * k, k)); me.update(calc_edges=True); me.validate()
    m = bpy.data.materials.new(nom); m.use_nodes = True; me.materials.append(m)
    o = bpy.data.objects.new(nom, me); sc.collection.objects.link(o)
    if angle: me.shade_smooth() if hasattr(me, 'shade_smooth') else None; me.set_sharp_from_angle(angle=math.radians(angle))
    return o


# ─── Relevé de la page ───────────────────────────────────────────────────────
for q in json.load(open(releve))['objets']:
    P = lire(q['P'], '<f4').reshape(-1, 3).astype(float); I = lire(q['I'], '<u4').reshape(-1, 3).astype(int); n = len(P)
    voilier = q.get('couleur') in ('fff4e8', 'fff6ec'); teinte = q.get('couleur')
    if q['transparent'] or q['mat'] == 'ShaderMaterial' or n > 3000 or teinte == '2c2546' or (q['mobile'] and not voilier): continue
    if q['mat'] == 'MeshBasicMaterial' and not q['n']: continue               # lueurs et néons
    W = np.array(q['monde']).reshape(4, 4).T
    # Sommets confondus soudés, pour que le lissage passe d'une facette à l'autre
    U, inv = np.unique(P.round(5), axis=0, return_inverse=True); I = inv.ravel()[I]; I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2])]
    if teinte in ('a57a5e', '5b3f3e'): continue                                  # le ponton : ses planches sont modelées dans ville.blend
    if teinte in ('f2b632', '4c4a66', '57618f') or (teinte == '2c2940' and not q['n']):          # la flèche de la grue tourne : on la remet comme sur le décor
        if W[0, 1] == 0 and abs(W[0, 0] - 1) > 1e-6:
            a = 1.6755 - math.atan2(W[0, 2], W[0, 0]); ca, sa = math.cos(a), math.sin(a); mat = np.array([-1.05, 0, -6.95])
            T = np.eye(4); T[:3, :3] = [[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]]; T[:3, 3] = mat - T[:3, :3] @ mat; W = T @ W
    G = [W] if not q['n'] else [W @ g.reshape(4, 4).T for g in lire(q['inst'], '<f4').reshape(-1, 16).astype(float)]
    A = np.diag([K, K, K, 1]) @ AXES; H = np.c_[U, np.ones(len(U))].T
    V = np.concatenate([(A @ g @ H).T[:, :3] for g in G]); F = np.concatenate([I + k * len(U) for k in range(len(G))])
    nom = 'voile' if n == 3 else 'coque' if voilier else 'palmes' if n == 792 else f"releve_{q['mat'][4:9]}_{teinte}_{n}_{q['n']}"
    maillage(nom, V, F, 75 if nom == 'palmes' else 40)

# ─── Sol : chaussées en creux, marquages en bosse, plage qui descend sous l'eau ─
rng = np.random.default_rng(4)
from numpy.fft import fft2, ifft2, fftfreq


def bruit(h, l, px, etire=(1, 1), pente=2.2, graine=0):
    """Bruit doux, d'écart type 1 ; px : taille du plus gros motif, en mailles."""
    g = np.random.default_rng(graine).standard_normal((h, l)); q = np.hypot(fftfreq(h)[:, None] * etire[0], fftfreq(l)[None] * etire[1])
    a = ifft2(fft2(g) * (q * px + 1) ** -pente * (q < .25)).real; return (a - a.mean()) / a.std()


def flou(a, s):
    h, l = a.shape; q = fftfreq(h)[:, None] ** 2 + fftfreq(l)[None] ** 2; p = 16
    b = np.pad(a, p, 'edge'); h, l = b.shape; q = fftfreq(h)[:, None] ** 2 + fftfreq(l)[None] ** 2
    return ifft2(fft2(b) * np.exp(-2 * (math.pi * s) ** 2 * q)).real[p:-p, p:-p]


grille = lambda l, h: (lambda i: np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4))(np.arange(l * h).reshape(h, l))
pas = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
rivage = lambda x, z: x - z + 16 + 1.2 * np.sin((x + z) * .35 + 1) + .6 * np.sin((x + z) * .9)


def haut(x, z):
    s = rivage(x, z); k = np.clip(s / 4, 0, 1); g = np.clip(-s / 7, 0, 1)
    return np.where(s >= 4, 0, np.where(s >= 0, -.24 * (1 - k * k * (3 - 2 * k)), -.24 - 1.5 * g * g * (3 - 2 * g)))


NX, NZ = 2200, 1750
X, Z = np.meshgrid(np.linspace(X0, X1, NX), np.linspace(Z0, Z1, NZ)); s = rivage(X, Z)
mx, mz = np.mod(X, 8) - 4, np.mod(Z, 8) - 4; ax, az = abs(mx), abs(mz)
rue = (ax < .75) | (az < .75); h, v = (az < .75) & (ax >= .75), (ax < .75) & (az >= .75); y = np.where(rue, -.05, .062)
tirets = (h & (ax > 1.3) & (az < .045) & (np.mod(X * 1.1, 1) > .5)) | (v & (az > 1.3) & (ax < .045) & (np.mod(Z * 1.1, 1) > .5))
passage = (h & (ax > .78) & (ax < 1.15) & (abs(np.mod(Z * 3.4, 1) - .5) < .27)) | (v & (az > .78) & (az < 1.15) & (abs(np.mod(X * 3.4, 1) - .5) < .27))
y[tirets | passage] += .035
y += np.where(rue, bruit(NZ, NX, 14, pente=1.2, graine=1) * .0016, 0)
joint = ~rue & ((np.mod(X * 1.25, 1) < .03) | (np.mod(Z * 1.25, 1) < .03)); y[joint] -= .02      # dallage des trottoirs
sable = s < 4.9
rides = np.sin((s + .22 * bruit(NZ, NX, 260, pente=4, graine=2)) * 15 + 1.2 * np.sin((X + Z) * 1.1)) * .014 * pas(.9, 1.8, s) * pas(4.8, 3.6, s)
y = np.where(sable, haut(X, Z) - .02 + bruit(NZ, NX, 120, pente=3, graine=3) * .018 + rides, y)
y = flou(y, .75)
o = maillage('sol', np.stack([X * K, -Z * K, y * K], -1).reshape(-1, 3), grille(NX, NZ), 0)
m = bpy.data.materials.new('chaussee'); m.use_nodes = True; o.data.materials.append(m)              # une teinte de creux : le plan des rues se lit de loin
o.data.polygons.foreach_set('material_index', (rue & ~sable & ~tirets & ~passage)[:-1, :-1].ravel().astype(np.int32))

# Mer : une houle taillée, parallèle au rivage, qui s'allonge et s'apaise vers le large
ond = bruit(NZ, NX, 420, pente=4, graine=5); large = np.clip(-s / 14, 0, 1)
ph = s * (3.1 - 1.0 * large) + 1.0 * ond + .5 * np.sin((X + Z) * .55)
crete = 1 - np.abs(np.sin(ph)); houle = crete ** 1.7 * (.17 - .06 * large) * (.55 + .45 * np.clip(bruit(NZ, NX, 200, pente=4, graine=6) + .4, -1, 1)) * pas(.1, -2.2, s)
ecume = np.exp(-((s - .55 - np.sin((X + Z) * .3) * .18 - .1 * np.sin((X + Z) * 2.3)) / .15) ** 2) * .08     # le bourrelet blanc du bord
eau = -.18 + houle + ecume + .006 * bruit(NZ, NX, 60, graine=7) * pas(1, -1, s)
eau = np.where(s < 2.2, eau, -1)
maillage('mer', np.stack([X * K, -Z * K, eau * K], -1).reshape(-1, 3), grille(NX, NZ)[(s < 2.4)[:-1, :-1].ravel()], 0)

# Tranches du socle : terre lisse, roche taillée en lits, filet au pied
for axe, a, b, bord in (('x', X0, X1, Z1), ('z', Z0, Z1, X0)):
    nu, nv = int((b - a) * 60), 300; u = np.linspace(a, b, nu)
    sol = np.interp(u, X[0], y[-1]) if axe == 'x' else np.interp(u, Z[:, 0], y[:, 0]); surface = np.interp(u, X[0], eau[-1]) if axe == 'x' else np.interp(u, Z[:, 0], eau[:, 0]); T = np.linspace(0, 1, nv)[:, None]; W = sol + (BAS - sol) * T
    lits = W * 6 + .5 * bruit(nv, nu, 500, etire=(1, .5), graine=8)
    roche = -.035 + .028 * np.abs(np.sin(lits * 1.1)) ** .6 + .006 * bruit(nv, nu, 60, etire=(1, .25), pente=3, graine=9)
    nom = (-2.62 < W) & (W < -1.48) & (np.abs(u - (-4 if axe == 'x' else -4.7)) < (5.2 if axe == 'x' else 3.0))        # la place des lettres reste lisse
    calme = flou(nom.astype(float), 7); roche = roche * (1 - calme) - .02 * calme
    d = np.where(W > sol - .32, .015, np.where(W < BAS + .28, .03, np.minimum(roche, 0))); d = flou(d, .8); d[0] = 0
    P = np.stack([np.broadcast_to(u, W.shape) * K, -(bord + d) * K, W * K], -1) if axe == 'x' else np.stack([(bord - d) * K, -np.broadcast_to(u, W.shape) * K, W * K], -1)
    maillage(f'tranche_{axe}', P.reshape(-1, 3), grille(nu, nv), 0)
    # L'eau vue en coupe, bombée comme un bloc de verre
    g = sol < surface - .01; w = surface + (sol - surface) * T; e = np.minimum(1, T * 40) * .03 + .01 * bruit(nv, nu, 200, etire=(1, 1), graine=10)
    P = np.stack([np.broadcast_to(u, w.shape) * K, -(bord + e) * K, w * K], -1) if axe == 'x' else np.stack([(bord - e) * K, -np.broadcast_to(u, w.shape) * K, w * K], -1)
    maillage(f'coupe_{axe}', P.reshape(-1, 3), grille(nu, nv)[np.broadcast_to(g[:-1] & g[1:], (nv - 1, nu - 1)).ravel()], 0)
# Les immeubles en miroir le sont par la diagonale x = y, comme dans les modèles du site ; ville.blend les pose sur l'autre
for o in sc.objects:
    if o.type == 'MESH' and o.matrix_world.determinant() < 0:
        o.matrix_world = Matrix.Translation(o.matrix_world.translation) @ Matrix(((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
# Les bâtiments posent sur des trottoirs plus hauts que dans ville.blend
for o in sc.objects:
    if (o.instance_type == 'COLLECTION' or o.name.startswith('panes_')) and o.parent is None: o.matrix_world = Matrix.Translation((0, 0, .05 * K - .02)) @ o.matrix_world

# Les noms du socle, calés sur ceux du décor : extrémités lues en pixels dans la capture d'origine
def sur_le_plan(px, py, axe, valeur):
    A = CAMERA; t = math.tan(math.radians(11)); v = A[:3, :3] @ np.array([(px / 960 - 1) * t * 16 / 9, (1 - py / 540) * t, -1])
    return (A[:3, 3] + v * ((valeur - A[axe, 3]) / v[axe])) * K


for nom, axe, valeur, a, b in (('ENZO JOLIVET', 1, -13, (941, 1012), (1338, 906)), ('ZOCITY', 0, -19.25, (247, 684), (293, 763))):
    o = bpy.data.objects[nom]; bpy.context.view_layer.update(); P, Q = sur_le_plan(*a, axe, valeur), sur_le_plan(*b, axe, valeur)
    large = o.dimensions.x; k = np.linalg.norm(Q - P) / large; m = (P + Q) / 2
    print(nom, 'x', round(float(k), 3)); o.matrix_world = o.matrix_world @ Matrix.Diagonal((k, k, 1, 1)); T = o.matrix_world.copy(); T.translation[1 - axe] = m[1 - axe]; T.translation[2] = -2.05 * K; o.matrix_world = T

# ─── Voitures, là où le décor les montre (pixels de la capture d'origine) ────
def caisse(L, l, h, bas, x=0, haut_l=1.0, pince=1.0):
    a, b = L / 2, l / 2
    return [(x + i * a * (pince if k else 1), j * b * (haut_l if k else 1), bas + k * h) for k in (0, 1) for j in (-1, 1) for i in (-1, 1)]


FACES = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
MODELES = {'auto': [caisse(.42, .19, .075, .035), caisse(.25, .17, .075, .11, -.02, .82, .72)], 'camion': [caisse(.46, .2, .15, .04)], 'bus': [caisse(.82, .22, .2, .04)]}
Mr = CAMERA; t = math.tan(math.radians(11))
for px, py, quoi in ((1077, 466, 'camion'), (1160, 474, 'auto'), (867, 578, 'bus'), (884, 572, 'auto'), (766, 552, 'bus'), (1200, 636, 'bus'), (1347, 702, 'auto'), (1366, 692, 'camion'), (982, 707, 'auto')):
    v = Mr[:3, :3] @ np.array([(px / 960 - 1) * t * 16 / 9, (1 - py / 540) * t, -1]); p = Mr[:3, 3] + v * ((.08 - Mr[2, 3]) / v[2]); x, z = p[0], -p[1]
    le_long_z = abs(np.mod(x, 8) - 4) < .75
    for k, S in enumerate(MODELES[quoi]):
        V = [(x + (q[1] if le_long_z else q[0]), -z + (q[0] if le_long_z else q[1]), q[2] - .055) for q in S]
        o = maillage(f'voiture_{px}_{k}', np.array(V) * K, FACES, 0); m = o.modifiers.new('b', 'BEVEL'); m.width = .03 * K if k else .025 * K; m.segments = 3; o.data.shade_smooth()

regl = dict(cadre=(.82, .5, .59), epaissir={'palmes': .9, 'voile': 1.2}, creux={'chaussee': .78, 'glass_*': .42, 'screen*': .6, 'solar*': .75}, imprime=0)
regl.update(json.loads(next((p for p in plus if p.startswith('{')), '{}')))
platre.convertir(**regl)
platre.pastille(1188, 483, 70, 5)
zone = next((json.loads(p[5:]) for p in plus if p.startswith('zone=')), None)
if zone: r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_min_y, r.border_max_x, r.border_max_y = zone[0] / 1920, 1 - zone[3] / 1080, zone[2] / 1920, 1 - zone[1] / 1080
platre.rendre(sortie, 'apercu' in plus)
