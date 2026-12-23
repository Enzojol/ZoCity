# Téléphone de bureau à coque transparente, entièrement en code.
# Blender -b -P telephone.py -- telephone.glb [ombres.png]
# Unité : le décimètre. x à droite, y vers le fond, z en haut. Le GLB est écrit ici même, en entiers courts.
import bpy, bmesh, sys, json, struct
import numpy as np
from math import sin, cos, pi, radians, hypot
from mathutils import Vector, Matrix

ARGS = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
C = bpy.context
SC = C.scene
MATS = {n: bpy.data.materials.new(n) for n in ('coque', 'plastique', 'metal', 'glyphes')}
PIECES = {'socle': [], 'combine': []}

IVOIRE, NOIR, GRIS = '#f7f3e8', '#17171b', '#8b8f98'
BLEU, JAUNE, ROSE, VERT, ORANGE, ROUGE, CIEL = '#1a24d2', '#ffbe05', '#ff1a7c', '#05804f', '#ff6a08', '#f41c04', '#12a4ea'
LAITON, ACIER, CUIVRE = '#ffc23a', '#d9dde4', '#ff8a4a'


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c] + [1]


# ---------- Outils de modelage ----------
def poser(groupe, mesh, mat, coul=IVOIRE, M=None, bev=0, seg=3, sub=0):
    """Pose un maillage : congé (bev) puis subdivision (sub), matière et couleur."""
    o = bpy.data.objects.new(mat, mesh)
    C.collection.objects.link(o)
    if M is not None:
        mesh.transform(M)
    if bev:
        m = o.modifiers.new('conge', 'BEVEL')
        m.width, m.segments, m.limit_method, m.angle_limit = bev, seg, 'ANGLE', radians(32)
    if sub:
        m = o.modifiers.new('lisse', 'SUBSURF')
        m.levels = m.render_levels = sub
    for p in mesh.polygons:
        p.use_smooth = True
    if bev and not sub:
        m = o.modifiers.new('normales', 'WEIGHTED_NORMAL')
        m.keep_sharp = False
    C.view_layer.update()
    fini = bpy.data.meshes.new_from_object(o.evaluated_get(C.evaluated_depsgraph_get()))
    o.modifiers.clear()
    o.data = fini
    fini.materials.clear()
    fini.materials.append(MATS[mat])
    a = fini.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    a.data.foreach_set('color', np.tile(lin(coul), len(fini.vertices)))
    PIECES[groupe].append(o)
    return o


def maille(v, f):
    m = bpy.data.meshes.new('m')
    m.from_pydata([tuple(p) for p in v], [], f)
    b = bmesh.new()
    b.from_mesh(m)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(m)
    b.free()
    return m


def anneaux(R, bouts=True):
    """Relie des anneaux de même nombre de points ; les bouts sont fermés par une face."""
    n = len(R[0])
    v = [p for r in R for p in r]
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(R) - 1) for j in range(n)]
    if bouts:
        f += [tuple(range(n)), tuple(range(len(v) - n, len(v)))]
    return maille(v, f)


def coins(hx, y0, y1, r, z):
    """Rectangle à coins ronds, trois points de cage par coin."""
    P = []
    for sx, y, sy in ((1, y0, 1), (1, y1, -1), (-1, y1, -1), (-1, y0, 1)):
        a, b, c = (sx * (hx - r), y), (sx * hx, y), (sx * hx, y + sy * r)
        k = [a, (sx * (hx - r * .22), y + sy * r * .22), c]
        P += k if (sx, sy) in ((1, 1), (-1, -1)) else k[::-1]
    return [(x, y, z) for x, y in P]


def boite(x, y, z):
    v = [(sx * x / 2, sy * y / 2, sz * z / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    return maille(v, [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)])


def tour(profil, n=28):
    """Pièce de révolution autour de z ; profil = (rayon, hauteur)."""
    R = [[(r * cos(2 * pi * j / n), r * sin(2 * pi * j / n), z) for j in range(n)] for r, z in profil]
    return anneaux(R)


def tube(pts, r, n=8, k=6):
    """Fil : courbe de Catmull-Rom passant par les points."""
    P = [Vector(p) for p in pts]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    L = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for s in range(k):
            t = s / k
            L.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    L.append(P[-2])
    u = Vector((.13, .31, .94))
    R = []
    for i, p in enumerate(L):
        d = (L[min(i + 1, len(L) - 1)] - L[max(i - 1, 0)]).normalized()
        u = (u - d * u.dot(d)).normalized()
        w = d.cross(u)
        R.append([p + r * (u * cos(2 * pi * j / n) + w * sin(2 * pi * j / n)) for j in range(n)])
    return anneaux(R)


T = lambda x, y, z: Matrix.Translation((x, y, z))
Rx, Ry, Rz = (lambda a, ax=ax: Matrix.Rotation(radians(a), 4, ax) for ax in 'XYZ')

# ---------- Socle ----------
S = 'socle'
CORPS = [  # z, demi-largeur, avant, arrière, rayon des coins
    (.05, .88, -.86, .80, .20), (.08, .965, -.945, .88, .24), (.17, 1.0, -.98, .91, .25), (.28, 1.0, -.98, .91, .25),
    (.35, .965, -.915, .90, .25), (.385, .94, -.843, .89, .25), (.54, .845, -.617, .86, .23), (.72, .76, -.355, .83, .21),
    (.92, .69, -.064, .79, .19), (1.0, .655, .06, .76, .18), (1.04, .60, .12, .70, .15)]
poser(S, anneaux([coins(hx, a, b, r, z) for z, hx, a, b, r in CORPS] + [coins(.4, .25, .57, .1, 1.045)]), 'coque', sub=2)
# Joint entre les deux moitiés de la coque
poser(S, anneaux([coins(1.0 + e, -.98 - e, .91 + e, .25, z) for e, z in ((-.012, .196), (.012, .2), (.012, .214), (-.012, .218))], False), 'plastique', '#5c6270', sub=2)

# Berceau : deux fourches qui tiennent la poignée
U = [(-.315, .98), (-.315, 1.18), (-.285, 1.245), (-.235, 1.245), (-.205, 1.19), (-.175, 1.10), (-.12, 1.06), (.12, 1.06), (.175, 1.10), (.205, 1.19), (.235, 1.245), (.285, 1.245), (.315, 1.18), (.315, .98)]
for sx in (-1, 1):
    poser(S, anneaux([[(sx * .47 + dx, .41 + y, z) for y, z in U] for dx in (-.085, .085)]), 'coque', bev=.028)
    poser(S, tour([(.045, .9), (.045, 1.08), (.03, 1.095)], 16), 'plastique', ROUGE, T(sx * .47, .41, 0))

# Clavier : repère incliné de la face avant
th = .602
FACE = T(0, -.4535, .6525) @ Matrix.Rotation(th, 4, 'X')
GLY = []
for i in range(12):
    c, l = i % 3, i // 3
    x, y = (c - 1) * .315, (1.5 - l) * .222
    k = [[(sx * a, sy * b, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for a, b, z in ((.13, .093, -.05), (.13, .093, .03), (.118, .081, .075))]
    poser(S, anneaux(k), 'plastique', ROUGE if i == 11 else IVOIRE, FACE @ T(x, y, 0), bev=.022, seg=3)
    GLY.append((x, y, i))
g = maille([FACE @ Vector((x + sx * .1, y + sy * .1, .0765)) for x, y, i in GLY for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [tuple(range(4 * n, 4 * n + 4)) for n in range(12)])
uv = g.uv_layers.new(name='uv')
for p in g.polygons:
    for li in p.loop_indices:
        vi = g.loops[li].vertex_index
        i, q = vi // 4, vi % 4
        uv.data[li].uv = ((i % 4 + (q in (1, 2))) / 4, 1 - (i // 4 + (q in (0, 1))) / 4)
poser(S, g, 'glyphes')
# Cadre du clavier
poser(S, anneaux([coins(hx, -hy, hy, .07, z) for hx, hy, z in ((.50, .462, -.02), (.50, .462, .016), (.488, .45, .024), (.478, .44, .016), (.478, .44, -.02))], False), 'plastique', IVOIRE, FACE, sub=2)

# Carte du clavier, sous la face
CARTE = FACE @ T(0, 0, -.12)
poser(S, boite(1.06, .93, .025), 'plastique', BLEU, CARTE, bev=.006, seg=1)
for x, y, a in ((-.44, .2, 0), (.45, -.1, 90), (.44, .3, 90), (-.45, -.25, 90)):
    poser(S, boite(.1, .05, .04), 'plastique', NOIR, CARTE @ T(x, y, .03) @ Rz(a), bev=.006, seg=1)
for x, y, c in ((-.47, -.02, ORANGE), (.47, .08, ROSE), (-.47, .38, JAUNE), (.46, -.36, VERT)):
    poser(S, tour([(.03, 0), (.034, .01), (.034, .06), (.026, .075)], 14), 'plastique', c, CARTE @ T(x, y, .01))

# Carte principale, à plat
poser(S, boite(1.72, 1.0, .03), 'plastique', VERT, T(0, .33, .11), bev=.006, seg=1)
poser(S, boite(1.5, .46, .03), 'plastique', VERT, T(0, -.6, .11), bev=.006, seg=1)
for x, y, lx, ly in ((-.52, -.68, .3, .13), (.62, -.6, .13, .3), (.02, -.72, .4, .14)):
    poser(S, boite(lx, ly, .07), 'plastique', NOIR, T(x, y, .165), bev=.012, seg=2)
for x, y, h, r, c in ((-.80, .02, .20, .07, ORANGE), (-.80, .2, .16, .06, CIEL), (.80, .05, .22, .075, ROSE), (.80, .26, .15, .06, JAUNE), (-.26, -.62, .12, .05, ROSE), (.40, -.66, .13, .055, JAUNE), (.8, -.44, .13, .05, CIEL), (-.82, -.42, .13, .055, JAUNE), (-.8, -.6, .1, .045, ROSE)):
    poser(S, tour([(r * .8, 0), (r, .015), (r, h - .015), (r * .85, h)], 18), 'plastique', c, T(x, y, .125))
    poser(S, tour([(r * .82, h), (r * .78, h + .006)], 18), 'metal', ACIER, T(x, y, .125))
for i, c in enumerate((JAUNE, ROUGE, CIEL, ORANGE)):
    poser(S, tour([(.012, -.09), (.024, -.075), (.02, 0), (.024, .075), (.012, .09)], 10), 'plastique', c, T(.18 + i * .09, -.52, .15) @ Rx(90))

# Pistes et pastilles des deux cartes
rng = np.random.default_rng(11)
for bx, by, dx, dy in ((0, .33, .82, .46), (0, -.6, .71, .2)):
    for _ in range(17 if dy > .3 else 12):
        x, y = rng.uniform(-dx, dx), rng.uniform(-dy, dy)
        lx, ly = (rng.uniform(.12, .5), .014)[::rng.choice((1, -1))]
        x0, x1, y0, y1 = max(x - lx / 2, -dx), min(x + lx / 2, dx), max(y - ly / 2, -dy), min(y + ly / 2, dy)
        z = .1265
        poser(S, maille([(bx + a, by + b, z) for a, b in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], [(0, 1, 2, 3)]), 'plastique', '#2fc98a')
        poser(S, tour([(.02, 0), (.02, .004)], 8), 'metal', LAITON, T(bx + x0, by + y0, .125))
# Entretoises
for x in (-.86, .86):
    for y in (-.36, .72):
        poser(S, tour([(.045, .06), (.045, .27), (.02, .272)], 14), 'plastique', IVOIRE, T(x, y, 0))

# Sonnerie : deux cloches, une bobine, un battant
for sx in (-1, 1):
    B = T(sx * .345, .42, .47) @ Ry(sx * 9) @ Matrix.Scale(1.12, 4)
    poser(S, tour([(.262, -.06), (.27, -.05), (.268, .0), (.245, .07), (.19, .13), (.11, .16), (.045, .165)], 36), 'metal', LAITON, B)
    poser(S, tour([(.25, -.055), (.24, 0), (.18, .1)], 28), 'metal', '#b06a10', B)
    poser(S, tour([(.05, .16), (.05, .19), (.035, .2)], 6), 'metal', ACIER, B)
    poser(S, tour([(.03, -.3), (.03, .16)], 10), 'plastique', IVOIRE, B)
poser(S, tour([(.105, -.16), (.115, -.15), (.115, -.13), (.09, -.13), (.09, .13), (.115, .13), (.115, .15), (.105, .16)], 24), 'plastique', IVOIRE, T(0, .03, .33) @ Ry(90))
poser(S, tour([(.09, -.125)] + [(.103 + .006 * (i % 2), -.12 + i * .012) for i in range(21)] + [(.09, .125)], 24), 'metal', CUIVRE, T(0, .03, .33) @ Ry(90))
poser(S, boite(.42, .06, .06), 'metal', ACIER, T(0, .03, .33), bev=.008, seg=1)
poser(S, tube([(0, .08, .35), (0, .24, .46), (0, .42, .56)], .012), 'metal', ACIER)
poser(S, tour([(.0, -.05), (.03, -.04), (.05, 0), (.03, .04), (.0, .05)], 14), 'plastique', ROUGE, T(0, .43, .57))

# Fils
for c, p in ((ROUGE, [(-.42, -.06, .7), (-.6, .06, .62), (-.74, .06, .34), (-.62, .06, .14)]), (JAUNE, [(-.38, -.04, .72), (-.62, .22, .68), (-.76, .3, .36), (-.66, .34, .14)]),
             (CIEL, [(.42, -.06, .7), (.62, .1, .62), (.74, .14, .34), (.6, .16, .14)]), (ROSE, [(.36, -.04, .72), (.6, .3, .74), (.76, .42, .38), (.62, .5, .14)]),
             (ROUGE, [(-1.0, .3, .15), (-.86, .34, .2), (-.78, .5, .2), (-.6, .6, .14)]), (VERT, [(-1.0, .3, .15), (-.86, .4, .24), (-.74, .64, .24), (-.5, .7, .14)]),
             (ORANGE, [(.47, .41, .92), (.52, .58, .7), (.6, .72, .4), (.5, .72, .14)]), (IVOIRE, [(-.47, .41, .92), (-.52, .58, .7), (-.58, .74, .4), (-.4, .76, .14)])):
    poser(S, tube(p, .017), 'plastique', c)
# Prise du cordon, patins
poser(S, tour([(.075, 0), (.078, .03), (.05, .05), (.045, .14), (.036, .15)], 16), 'plastique', ROUGE, T(-1.0, .3, .15) @ Ry(-90))
for x in (-.72, .72):
    for y in (-.68, .64):
        poser(S, tour([(.085, 0), (.095, .015), (.095, .055)], 18), 'plastique', '#33363e', T(x, y, 0))
# Fente à papier, au dos
FENTE = T(0, .842, .66) @ Rx(-9.5)
poser(S, anneaux([[(sx * a, y, sz * b) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for a, b, y in ((.56, .055, -.04), (.56, .055, .02), (.52, .018, .02), (.52, .018, -.04))], False), 'plastique', IVOIRE, FENTE, bev=.01, seg=2)
poser(S, boite(1.05, .008, .034), 'plastique', '#6d717c', FENTE @ T(0, -.03, 0))

# ---------- Combiné : la cage est donnée anneau par anneau (bord intérieur, bord extérieur, demi-largeur) ----------
H = 'combine'
CAGE = [(-.80, .015, -1.24, .015, .225), (-.755, .0, -1.285, .0, .262), (-.735, .04, -1.31, .04, .285), (-.73, .13, -1.325, .14, .29),
        (-.715, .205, -1.285, .285, .277), (-.655, .262, -1.12, .435, .245), (-.55, .292, -.90, .505, .208), (-.38, .308, -.56, .532, .182), (-.13, .312, -.17, .537, .176)]
CAGE += [(-a, b, -c, d, w) for a, b, c, d, w in CAGE[::-1]]


def coupe(x0, z0, x1, z1, w, n=12):
    a, b = Vector((x0, 0, z0)), Vector((x1, 0, z1))
    m, e = (a + b) / 2, (b - a) / 2
    P = []
    for j in range(n):
        t = 2 * pi * j / n
        c, s = cos(t), sin(t)
        f = 1 / (abs(c) ** 2.6 + abs(s) ** 2.6) ** (1 / 2.6)
        P.append(m + e * c * f * 1.04 + Vector((0, w * s * f * 1.04, 0)))
    return P


poser(H, anneaux([coupe(*r) for r in CAGE]), 'coque', sub=2)
for sx, c, c2 in ((-1, ROSE, JAUNE), (1, JAUNE, ROSE)):
    cx = sx * 1.02
    # pastille percée, capsule, bague
    poser(H, tour([(.0, -.022), (.13, -.022), (.2, -.016), (.226, .004), (.226, .03)], 36), 'plastique', c, T(cx, 0, 0))
    for rayon, n in ((0, 1), (.055, 6), (.11, 12)):
        for j in range(n):
            poser(H, tour([(.0145, -.0235), (.0145, -.0225)], 8), 'plastique', '#0c0c0e', T(cx + rayon * cos(2 * pi * j / n), rayon * sin(2 * pi * j / n), 0))
    poser(H, tour([(.2, .035), (.21, .045), (.21, .1), (.2, .11)], 32), 'metal', ACIER, T(cx, 0, 0))
    poser(H, tour([(.17, .11), (.18, .12), (.17, .19), (.09, .21), (.08, .26), (.0, .265)], 28), 'plastique', c, T(cx, 0, 0))
    poser(H, boite(.09, .05, .03), 'metal', CUIVRE, T(cx, .03, .272), bev=.006, seg=1)
# Lest, fils torsadés
poser(H, boite(.74, .15, .07), 'metal', ACIER, T(0, 0, .385), bev=.018, seg=3)
for i, c in enumerate((ROUGE, CIEL, JAUNE, VERT)):
    ph = i * pi / 2
    axe = [(-1.0, .28), (-.94, .37), (-.8, .43), (-.6, .465), (-.4, .475), (-.2, .478), (0, .48), (.2, .478), (.4, .475), (.6, .465), (.8, .43), (.94, .37), (1.0, .28)]
    poser(H, tube([(x, .032 * cos(ph + x * 9), z + .032 * sin(ph + x * 9)) for x, z in axe], .017, k=4), 'plastique', c)
poser(H, tour([(.06, 0), (.062, .02), (.045, .04), (.04, .13), (.03, .14)], 16), 'plastique', ROUGE, T(-1.3, 0, .15) @ Ry(-84))

POSE = Vector((0, .41, .782))
for o in PIECES[H]:
    o.location = POSE
C.view_layer.update()

# ---------- Lumière occultée, cuite dans les couleurs ----------
SC.render.engine = 'CYCLES'
SC.cycles.samples = 48
SC.cycles.device = 'CPU'
SC.world = bpy.data.worlds.new('w')
SC.world.light_settings.distance = .5


def fondre(groupe, mat, L):
    bpy.ops.object.select_all(action='DESELECT')
    for o in L:
        o.select_set(True)
    C.view_layer.objects.active = L[0]
    bpy.ops.object.join()
    L[0].name = f'{groupe}-{mat}'
    return L[0]


LOTS = {(g, m): [o for o in PIECES[g] if o.data.materials[0] == MATS[m]] for g in PIECES for m in MATS}
OBJ = {k: fondre(*k, L) for k, L in LOTS.items() if L}
for (g, m), o in OBJ.items():
    o.hide_render = m in ('coque', 'glyphes')
for (g, m), o in OBJ.items():
    if o.hide_render:
        continue
    a = o.data.color_attributes.new('AO', 'FLOAT_COLOR', 'POINT')
    o.data.color_attributes.active_color = a
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    C.view_layer.objects.active = o
    bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
    n = len(o.data.vertices)
    ao, col = np.empty(n * 4), np.empty(n * 4)
    o.data.color_attributes['AO'].data.foreach_get('color', ao)
    o.data.color_attributes['Col'].data.foreach_get('color', col)
    col = col.reshape(-1, 4)
    occ = np.clip(ao.reshape(-1, 4)[:, :1], 0, 1)
    # L'ombre garde la couleur de la pièce : les creux restent vifs
    col[:, :3] = col[:, :3] ** (1 + .35 * (1 - occ)) * (.3 + .7 * occ)
    o.data.color_attributes['Col'].data.foreach_set('color', col.ravel())

# ---------- Écriture du GLB ----------
PAS = 1 / 8192
binaire, vues, acc, meshes, noeuds = bytearray(), [], [], [], []


def tampon(a, cible, pas=None):
    while len(binaire) % 4:
        binaire.append(0)
    v = {'buffer': 0, 'byteOffset': len(binaire), 'byteLength': a.nbytes, 'target': cible}
    if pas:
        v['byteStride'] = pas
    binaire.extend(a.tobytes())
    vues.append(v)
    return len(vues) - 1


def acces(a, typ, comp, norm=False, pas=None, cible=34962, bornes=None):
    e = {'bufferView': tampon(a, cible, pas), 'componentType': comp, 'count': len(a), 'type': typ}
    if norm:
        e['normalized'] = True
    if bornes:
        e['min'], e['max'] = bornes
    acc.append(e)
    return len(acc) - 1


yup = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1)
enfants = {'socle': [], 'combine': []}
for (g, m), o in OBJ.items():
    me = o.data
    me.calc_loop_triangles()
    nl = len(me.loops)
    vi, no, tri = np.empty(nl, int), np.empty(nl * 3), np.empty(len(me.loop_triangles) * 3, int)
    me.loops.foreach_get('vertex_index', vi)
    me.corner_normals.foreach_get('vector', no)
    me.loop_triangles.foreach_get('loops', tri)
    co, col = np.empty(len(me.vertices) * 3), np.empty(len(me.vertices) * 4)
    me.vertices.foreach_get('co', co)
    me.color_attributes['Col'].data.foreach_get('color', col)
    p = np.round(yup(co.reshape(-1, 3)[vi]) / PAS).astype(np.int16)
    n = np.round(yup(no.reshape(-1, 3)) * 127).astype(np.int8)
    k = np.round(np.clip(col.reshape(-1, 4)[vi], 0, 1) * 255).astype(np.uint8)
    t = np.zeros((nl, 2), np.float32)
    if m == 'glyphes':
        f = np.empty(nl * 2)
        me.uv_layers['uv'].data.foreach_get('uv', f)
        t = f.reshape(-1, 2).astype(np.float32)
        t[:, 1] = 1 - t[:, 1]
    _, un, inv = np.unique(np.hstack([p, n, k, t * 512]), axis=0, return_index=True, return_inverse=True)
    p, n, k, t, idx = p[un], n[un], k[un], t[un], inv.ravel()[tri]
    at = {'POSITION': acces(np.pad(p, ((0, 0), (0, 1))), 'VEC3', 5122, pas=8, bornes=(p.min(0).tolist(), p.max(0).tolist())), 'NORMAL': acces(np.pad(n, ((0, 0), (0, 1))), 'VEC3', 5120, True, 4)}
    if m in ('plastique', 'metal'):
        at['COLOR_0'] = acces(k, 'VEC4', 5121, True, 4)
    if m == 'glyphes':
        at['TEXCOORD_0'] = acces(t, 'VEC2', 5126, pas=8)
    meshes.append({'name': f'{g}-{m}', 'primitives': [{'attributes': at, 'indices': acces(idx.astype(np.uint16), 'SCALAR', 5123, cible=34963), 'material': list(MATS).index(m)}]})
    assert len(p) < 65536
    noeuds.append({'name': f'{g}-{m}', 'mesh': len(meshes) - 1, 'scale': [PAS] * 3})
    enfants[g].append(len(noeuds) - 1)
    print('PIECE', g, m, len(p), 'sommets', len(idx) // 3, 'triangles')
for g, nom, q in ((S, 'accroche-socle', (-1.14, .3, .15)), (S, 'fente', (0, .86, .66)), (H, 'accroche-combine', (-1.435, 0, .165))):
    noeuds.append({'name': nom, 'translation': [q[0], q[2], -q[1]]})
    enfants[g].append(len(noeuds) - 1)
noeuds.append({'name': 'socle', 'children': enfants[S]})
noeuds.append({'name': 'combine', 'children': enfants[H], 'translation': [POSE.x, POSE.z, -POSE.y]})
while len(binaire) % 4:
    binaire.append(0)
doc = {'asset': {'version': '2.0'}, 'extensionsUsed': ['KHR_mesh_quantization'], 'extensionsRequired': ['KHR_mesh_quantization'], 'scene': 0, 'scenes': [{'nodes': [len(noeuds) - 2, len(noeuds) - 1]}],
       'nodes': noeuds, 'meshes': meshes, 'materials': [{'name': n} for n in MATS], 'accessors': acc, 'bufferViews': vues, 'buffers': [{'byteLength': len(binaire)}]}
j = json.dumps(doc, separators=(',', ':')).encode()
j += b' ' * (-len(j) % 4)
with open(ARGS[0], 'wb') as f:
    f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(binaire)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(binaire), 0x004E4942) + binaire)
print('GLB', 28 + len(j) + len(binaire), 'octets')

# ---------- Ombres portées sur la page, vues de dessus ----------
if len(ARGS) > 1:
    for o in OBJ.values():
        o.hide_render = False
        o.visible_camera = False
    def matiere(m, teinte, passe):
        m.use_nodes = True
        t = m.node_tree
        t.nodes.clear()
        out, mix, d, tr = (t.nodes.new(x) for x in ('ShaderNodeOutputMaterial', 'ShaderNodeMixShader', 'ShaderNodeBsdfDiffuse', 'ShaderNodeBsdfTransparent'))
        if teinte is None:
            a = t.nodes.new('ShaderNodeVertexColor')
            a.layer_name = 'Col'
            t.links.new(a.outputs[0], d.inputs[0])
            t.links.new(a.outputs[0], tr.inputs[0])
        else:
            d.inputs[0].default_value = tr.inputs[0].default_value = teinte
        mix.inputs[0].default_value = passe
        t.links.new(d.outputs[0], mix.inputs[1])
        t.links.new(tr.outputs[0], mix.inputs[2])
        t.links.new(mix.outputs[0], out.inputs[0])
    # Les pièces laissent passer leur couleur, comme un vitrail
    matiere(MATS['coque'], (.95, .955, .97, 1), 1)
    matiere(MATS['plastique'], None, .8)
    matiere(MATS['metal'], None, .8)
    matiere(MATS['glyphes'], (1, 1, 1, 1), 1)
    sol = bpy.data.objects.new('sol', maille([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [(0, 1, 2, 3)]))
    C.collection.objects.link(sol)
    b = bpy.data.materials.new('blanc')
    b.use_nodes = True
    b.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0
    sol.data.materials.append(b)
    SC.world.use_nodes = True
    SC.world.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1)
    SC.world.node_tree.nodes['Background'].inputs[1].default_value = .55
    lum = bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA'))
    C.collection.objects.link(lum)
    lum.data.energy, lum.data.size = 520, 1.5
    lum.location = (-1.25, 1.05, 5.8)
    lum.rotation_euler = (Vector((0, 0, 0)) - lum.location).to_track_quat('-Z', 'Y').to_euler()
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
    C.collection.objects.link(cam)
    cam.data.type, cam.data.ortho_scale = 'ORTHO', 4.8
    cam.location = (0, 0, 8)
    SC.camera = cam
    SC.render.resolution_x = SC.render.resolution_y = 512
    SC.cycles.samples = 512
    SC.cycles.transparent_max_bounces = 40
    SC.view_settings.view_transform = 'Raw'
    SC.render.image_settings.file_format = 'OPEN_EXR'
    for nom, cache in (('vide', ('socle', 'combine')), ('socle', ('combine',)), ('combine', ('socle',))):
        for (g, m), o in OBJ.items():
            o.hide_render = g in cache
            if g == 'combine':
                o.location = POSE
        SC.render.filepath = f'{ARGS[1]}-{nom}.exr'
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(SC.render.filepath)
        a = np.empty(512 * 512 * 4, np.float32)
        im.pixels.foreach_get(a)
        np.save(f'{ARGS[1]}-{nom}.npy', a.reshape(512, 512, 4)[::-1, :, :3])
