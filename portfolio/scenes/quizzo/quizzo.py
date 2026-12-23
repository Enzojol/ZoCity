# Plateau de jeu télévisé des années 70, vide. Géométrie entièrement en code.
# Blender -b -P quizzo.py -- sortie.png largeur hauteur échantillons
import bpy, sys, math, random
from math import sin, cos, pi, radians
from mathutils import Vector, Matrix

a = sys.argv[sys.argv.index('--') + 1:]
OUT, W, H, SPP = a[0], int(a[1]), int(a[2]), int(a[3])
random.seed(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
col = sc.collection


# ---------- matières ----------
def lin(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)


def mat(name, hexa, rough=.4, var=.1, scale=6., coat=0., metal=0., bump=0., bscale=60., sheen=0., tint=.12):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n['Principled BSDF']
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = .06
    b.inputs['Sheen Weight'].default_value = sheen
    b.inputs['Sheen Roughness'].default_value = .4
    tc = n.new('ShaderNodeTexCoord')
    ns = n.new('ShaderNodeTexNoise')
    ns.inputs['Scale'].default_value = scale
    ns.inputs['Detail'].default_value = 8
    ns.inputs['Roughness'].default_value = .65
    l.new(tc.outputs['Object'], ns.inputs['Vector'])
    mr = n.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = .3, .7
    mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = max(.02, rough - var), rough + var
    l.new(ns.outputs['Fac'], mr.inputs['Value'])
    l.new(mr.outputs['Result'], b.inputs['Roughness'])
    c = lin(hexa)
    mx = n.new('ShaderNodeMix')
    mx.data_type = 'RGBA'
    mx.inputs['A'].default_value = tuple(x * (1 - tint * 2) for x in c[:3]) + (1,)
    mx.inputs['B'].default_value = tuple(min(1, x * (1 + tint * .5)) for x in c[:3]) + (1,)
    l.new(ns.outputs['Fac'], mx.inputs['Factor'])
    l.new(mx.outputs['Result'], b.inputs['Base Color'])
    if bump:
        nb = n.new('ShaderNodeTexNoise')
        nb.inputs['Scale'].default_value = bscale
        nb.inputs['Detail'].default_value = 4
        l.new(tc.outputs['Object'], nb.inputs['Vector'])
        bp = n.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = bump
        bp.inputs['Distance'].default_value = .004
        l.new(nb.outputs['Fac'], bp.inputs['Height'])
        l.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def emis(name, hexa, force):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(hexa)
    b.inputs['Emission Color'].default_value = lin(hexa)
    b.inputs['Emission Strength'].default_value = force
    b.inputs['Roughness'].default_value = .2
    return m


TERRE, ORANGE, CREME, CHOCO = '#a83e1a', '#e06a14', '#f6d9b0', '#3a1509'
mur = {k: mat('mur_' + k, h, .4, .05, 1.6, bump=.2, bscale=90, tint=.03 if k == 'c' else .08) for k, h in
       dict(t=TERRE, o=ORANGE, c=CREME, k=CHOCO).items()}
sol = {k: mat('sol_' + k, h, .15, .07, 2.2, coat=.4, tint=.05) for k, h in
       dict(t=TERRE, o=ORANGE, c=CREME, k='#2c0f07').items()}
laque_creme = mat('laque_creme', '#f2dfc4', .26, .08, 5, coat=.5, tint=.06)
laque_terre = mat('laque_terre', TERRE, .28, .08, 5, coat=.5)
laque_orange = mat('laque_orange', ORANGE, .25, .08, 5, coat=.5)
laque_choco = mat('laque_choco', '#3a1509', .22, .08, 5, coat=.6)
auge = mat('auge', '#6e2208', .4, .1, 8)
laiton = mat('laiton', '#c98a3c', .24, .1, 20, metal=1)
velours = mat('velours', '#4a1a0d', .75, .12, 14, bump=.5, bscale=220, sheen=.6)
coque = mat('coque', '#2a0f08', .38, .12, 7, bump=.2, bscale=120)
noir = mat('noir', '#1a0d08', .42, .14, 10)
gris = mat('gris', '#6b4a38', .38, .14, 9, metal=.4)
ampoule = emis('ampoule', '#ffa04a', 11)
lentille = emis('lentille', '#ffc98a', 14)

# dôme du buzzer : plastique translucide éclairé de l'intérieur
dome_m = mat('dome', '#7d1000', .16, .04, 6, coat=.3, tint=.05)
_n, _l = dome_m.node_tree.nodes, dome_m.node_tree.links
_b = _n['Principled BSDF']
_b.inputs['Emission Color'].default_value = lin('#ff2a04')
_lw = _n.new('ShaderNodeLayerWeight')
_lw.inputs['Blend'].default_value = .35
_mr = _n.new('ShaderNodeMapRange')
_mr.inputs['To Min'].default_value, _mr.inputs['To Max'].default_value = .1, .02
_l.new(_lw.outputs['Facing'], _mr.inputs['Value'])
_l.new(_mr.outputs['Result'], _b.inputs['Emission Strength'])


# ---------- outils de maillage ----------
def obj(name, v, f, m, angle=35, parent=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in v], [], f)
    me.validate()
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    me.set_sharp_from_angle(angle=radians(angle))
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    o.parent = parent
    col.objects.link(o)
    return o


def rrect(r0, r1, y0, y1, b=.015, n=4):
    # section rectangulaire à coins arrondis
    p = []
    for cx, cy, s in ((r1 - b, y1 - b, 0), (r0 + b, y1 - b, 1), (r0 + b, y0 + b, 2), (r1 - b, y0 + b, 3)):
        for i in range(n + 1):
            t = (s + i / n) * pi / 2
            p.append((cx + b * cos(t), cy + b * sin(t)))
    return p


def sweep(name, stations, m, closed=False, angle=35, parent=None):
    # relie des sections successives (listes de points de même taille)
    k, v, f = len(stations[0]), [], []
    for s in stations:
        v += s
    N = len(stations)
    for i in range(N if closed else N - 1):
        j = (i + 1) % N
        for q in range(k):
            r = (q + 1) % k
            f.append((i * k + q, i * k + r, j * k + r, j * k + q))
    if not closed:
        f += [tuple(range(k)), tuple((N - 1) * k + q for q in range(k))]
    return obj(name, v, f, m, angle, parent)


def box(name, x0, x1, y0, y1, z0, z1, m, b=.01, parent=None):
    sec = rrect(x0, x1, y0, y1, min(b, (x1 - x0) * .49, (y1 - y0) * .49))
    st = []
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    for z, k in ((z0, b), (z0 + b * .3, b * .3), (z0 + b, 0), (z1 - b, 0), (z1 - b * .3, b * .3), (z1, b)):
        kx, ky = 1 - 2 * k / (x1 - x0), 1 - 2 * k / (y1 - y0)
        st.append([(cx + (x - cx) * kx, cy + (y - cy) * ky, z) for x, y in sec])
    return sweep(name, st, m, parent=parent)


def lathe(name, prof, m, seg=64, parent=None, angle=35):
    # révolution autour de z, profil (r, z)
    st = [[(r * cos(t), r * sin(t), z) for r, z in prof] for t in [2 * pi * i / seg for i in range(seg)]]
    k, v, f = len(prof), [], []
    for s in st:
        v += s
    for i in range(seg):
        j = (i + 1) % seg
        for q in range(k - 1):
            f.append((i * k + q, i * k + q + 1, j * k + q + 1, j * k + q))
    o = obj(name, v, f, m, angle, parent)
    return o


def cyl(name, p0, p1, r, m, seg=20, r2=None, parent=None):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    L, r2 = d.length, r if r2 is None else r2
    b = min(.006, r * .3)
    o = lathe(name, [(0, 0), (r - b, 0), (r, b), (r2, L - b), (r2 - b, L), (0, L)], m, seg, parent)
    o.matrix_local = Matrix.Translation(p0) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    return o


def tube(name, pts, r, m, parent=None):
    c = bpy.data.curves.new(name, 'CURVE')
    c.dimensions, c.bevel_depth, c.bevel_resolution, c.resolution_u = '3D', r, 4, 16
    s = c.splines.new('BEZIER')
    s.bezier_points.add(len(pts) - 1)
    for bp, p in zip(s.bezier_points, pts):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    c.materials.append(m)
    o = bpy.data.objects.new(name, c)
    o.parent = parent
    col.objects.link(o)
    return o


def vide(name, loc=(0, 0, 0), rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, None)
    o.location, o.rotation_euler = loc, rot
    col.objects.link(o)
    return o


# ---------- arc-en-ciel en gradins, du sol au mur ----------
CZ = 1.98            # hauteur du centre du Q
PROF = .11           # avancée de chaque gradin
bandes = []
r = 1.24
for k, w in zip('ocktocktock', (.27, .27, .27, .31, .33, .33, .33, .38, .42, .42, .5)):
    bandes.append((r, r + w, k))
    r += w
R_EXT = r
AVANT = -9.2         # bord avant du plateau

for i, (r0, r1, k) in enumerate(bandes):
    y = -PROF * (i + 1)
    sec = rrect(r0 + .002, r1 - .002, y, .1, .014)
    st = [[(q, yy, .0) for q, yy in sec]]
    for j in range(97):
        t = pi * j / 96
        st.append([(q * cos(t), yy, CZ + q * sin(t)) for q, yy in sec])
    st.append([(-q, yy, 0) for q, yy in sec])
    sweep(f'arche{i}', st, mur[k])
    # raccord courbe entre le mur et le sol, puis bande au sol
    rc = .34
    for s in (-1, 1):
        x0, x1 = sorted((s * (r0 + .002), s * (r1 - .002)))
        v, f = [], []
        for j in range(17):
            t = pi / 2 * j / 16
            for x in (x0, x1):
                v.append((x, y - rc + rc * sin(t), .003 + rc - rc * cos(t)))
        for j in range(16):
            f.append((2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2))
        obj('raccord', v, f, sol[k])
        box('sol', x0, x1, AVANT, y - rc + .01, -.05, .0, sol[k], .004)

# fond du Q, sol central, panneaux latéraux cannelés
r0 = bandes[0][0]
box('fond', -r0 - .05, r0 + .05, .0, .1, -.1, CZ + r0 + .1, mur['k'])
box('sol_centre', -r0 + .002, r0 - .002, AVANT, .02, -.05, 0, sol['k'], .004)
for s in (-1, 1):
    x0, x1 = sorted((s * R_EXT, s * 14))
    box('sol_bord', x0, x1, AVANT, .2, -.05, 0, sol['k'], .004)
    yb = -PROF * (len(bandes) + 1.5)
    for j in range(36):
        xa = s * (R_EXT + .1 + j * .2)
        cyl('cannelure', (xa, yb + .02, 0), (xa, yb + .02, 9), .105, mur['k'], 20)

# ---------- la lettre lumineuse ----------
RQ = .94
q0 = vide('Q', (0, -.42, CZ))


def anneau(name, ra, rb, y0, y1, m, b=.014):
    sec = rrect(ra, rb, y0, y1, b)
    return sweep(name, [[(q * cos(t), yy, q * sin(t)) for q, yy in sec]
                        for t in [2 * pi * i / 160 for i in range(160)]], m, True, parent=q0)


LQ = .125
anneau('q_corps', RQ - LQ, RQ + LQ, .0, .2, laque_terre)
anneau('q_auge', RQ - LQ + .02, RQ + LQ - .02, -.015, .05, auge, .005)
anneau('q_levre_ext', RQ + LQ - .035, RQ + LQ + .012, -.1, .16, laque_creme)
anneau('q_levre_int', RQ - LQ - .012, RQ - LQ + .035, -.1, .16, laque_creme)

# lueur cachée derrière l'anneau
lueur = emis('lueur', '#ff8a3a', 26)
anneau('q_lueur', RQ - .06, RQ + .06, .205, .225, lueur, .004)

lampes = []


def pose_ampoule(p, r=.044):
    s = lathe('ampoule', [(0, -r)] + [(r * sin(pi * i / 14), -r * cos(pi * i / 14)) for i in range(1, 14)] + [(0, r)],
              ampoule, 24, q0)
    s.location = p
    lampes.append(s)
    cyl('douille', (p[0], .0, p[2]), (p[0], p[1] + r * .55, p[2]), r * .8, laiton, 20, parent=q0)


NB = 26
for i in range(NB):
    t = 2 * pi * (i + .5) / NB
    if abs(math.degrees(t) - 318) < 10:      # place prise par la queue
        continue
    pose_ampoule((RQ * cos(t), -.075, RQ * sin(t)))

# queue du Q : caisson court, en biais, posé devant l'anneau
ang = radians(-42)
tq = vide('queue', (0, 0, 0))
tq.parent = q0
tq.rotation_euler = (0, -ang, 0)


def stade(x0, x1, r, n=20):
    p = [(x1 + r * cos(t), r * sin(t)) for t in [-pi / 2 + pi * i / n for i in range(n + 1)]]
    return p + [(x0 + r * cos(t), r * sin(t)) for t in [pi / 2 + pi * i / n for i in range(n + 1)]]


X0, X1, YT = .66, 1.28, -.13


def caisson(name, ra, rb, y0, y1, m, b=.012):
    sec = rrect(ra, rb, y0, y1, b)
    ns = len(stade(X0, X1, 1))
    st = [[] for _ in range(ns)]
    for q, yy in sec:
        for i, (x, z) in enumerate(stade(X0, X1, q)):
            st[i].append((x, yy, z))
    sweep(name, st, m, True, parent=tq)


caisson('t_corps', .004, LQ, YT, .02, laque_terre)
caisson('t_auge', .002, LQ - .02, YT - .015, YT + .02, auge, .003)
caisson('t_levre', LQ - .035, LQ + .012, YT - .1, .0, laque_creme)
for i in range(5):
    x = X0 - .03 + i * (X1 - X0 + .06) / 4
    pose_ampoule((x * cos(ang), YT - .075, x * sin(ang)))

# ---------- pupitre ----------
DY = -2.75
d = vide('pupitre', (0, DY, 0))
lathe('estrade', [(0, .09), (.94, .09), (.97, .084), (.98, .07), (.98, .0)], sol['t'], 128, d)
lathe('estrade_filet', [(.975, .072), (.995, .07), (1.0, .06), (1.0, .035), (.995, .025), (.975, .02)],
      laque_creme, 128, d)
Z0 = .09
NE = 3.2


def se(ax, by, t):
    c, s = cos(t), sin(t)
    return (ax * math.copysign(abs(c) ** (2 / NE), c), by * math.copysign(abs(s) ** (2 / NE), s))


def loft(name, prof, m, parent=d, seg=120):
    st = []
    for ax, by, z in prof:
        st.append([(*se(ax, by, 2 * pi * i / seg), z) for i in range(seg)])
    return sweep(name, st, m, parent=parent)


def gab(z):
    # évasement du corps du pupitre
    u = (z - Z0 - .07) / .80
    u = max(u, 0)
    return .39 + .12 * u ** 1.7, .26 + .10 * u ** 1.7


loft('socle', [(.34, .21, Z0), (.34, .21, Z0 + .08)], laque_choco)
pr = [(gab(Z0 + .07)[0] - .012, gab(Z0 + .07)[1] - .012, Z0 + .058)]
pr += [(*gab(Z0 + .07 + .80 * i / 24), Z0 + .07 + .80 * i / 24) for i in range(25)]
loft('corps', pr, laque_creme)
zt = Z0 + .87
loft('filet', [(.505, .355, zt), (.515, .365, zt + .004), (.515, .365, zt + .02), (.505, .355, zt + .024)], laque_orange)
loft('plateau', [(.55, .40, zt + .024), (.568, .418, zt + .03), (.575, .425, zt + .045), (.575, .425, zt + .065),
                 (.568, .418, zt + .08), (.55, .40, zt + .086)], laque_choco)
ZP = zt + .086

# motif d'arches incrusté sur la face avant
def face(x, z, e):
    ax, by = gab(z)
    return (x, -by * max(0, 1 - abs(x / ax) ** NE) ** (1 / NE) - e, z)


zc = Z0 + .47
for ra, rb, m in ((.265, .325, laque_terre), (.198, .258, laque_orange), (.131, .191, laque_choco)):
    st = []
    sec = rrect(ra, rb, .0, .014, .005)
    path = [(1, z) for z in (Z0 + .075, Z0 + .2, Z0 + .35)] + [(None, pi * j / 40) for j in range(41)] + \
           [(-1, z) for z in (Z0 + .35, Z0 + .2, Z0 + .075)]
    for s, z in path:
        if s is None:
            st.append([face(q * cos(z), zc + q * sin(z), e) for q, e in sec])
        else:
            st.append([face(s * q, z, e) for q, e in sec])
    sweep('motif', st, m, parent=d)

# buzzer, incliné vers la salle
bz = vide('buzzer', (0, -.10, ZP + .125), (radians(38), 0, 0))
bz.parent = d
RB = .255
lathe('b_base', [(0, -.16), (RB + .075, -.16), (RB + .085, -.15), (RB + .085, -.02), (RB + .07, .0), (0, .0)], laque_choco, 96, bz)
lathe('b_collier', [(RB + .068, -.002), (RB + .066, .018), (RB + .05, .032), (RB + .025, .036), (RB + .008, .028), (RB + .004, .0)],
      laque_creme, 96, bz)
lathe('b_dome', [(RB * cos(pi / 2 * i / 24), .012 + .15 * sin(pi / 2 * i / 24)) for i in range(25)], dome_m, 96, bz)

# micro col de cygne
mx = -.43
lathe('m_pied', [(0, .03), (.03, .03), (.05, .02), (.055, .0)], laiton, 32, d).location = (mx, .02, ZP)
tube('m_col', [(mx, .02, ZP + .02), (mx - .03, .04, ZP + .16), (mx - .01, .0, ZP + .30), (mx + .06, -.08, ZP + .345)], .009, laiton, d)
cyl('m_tete', (mx + .05, -.07, ZP + .342), (mx + .12, -.16, ZP + .352), .026, noir, 24, .034, d)

# ---------- caméra de plateau, à gauche ----------
k = vide('camera_plateau', (-2.72, -3.7, 0), (0, 0, radians(62)))
for t in (90, 210, 330):
    c, s = cos(radians(t)), sin(radians(t))
    cyl('pied', (.0, .0, .16), (.42 * c, .42 * s, .1), .035, gris, 16, parent=k)
    cyl('roue', (.42 * c - .02 * s, .42 * s + .02 * c, .07), (.42 * c + .02 * s, .42 * s - .02 * c, .07), .07, noir, 28, parent=k)
cyl('colonne', (0, 0, .1), (0, 0, .75), .085, gris, 32, parent=k)
cyl('colonne2', (0, 0, .7), (0, 0, 1.12), .055, laiton, 32, parent=k)
lathe('volant', [(.27 + .017 * cos(t), .017 * sin(t)) for t in [2 * pi * i / 12 for i in range(13)]], noir, 48, k).location = (0, 0, .82)
for t in range(4):
    cyl('rayon', (0, 0, .82), (.27 * cos(t * pi / 2), .27 * sin(t * pi / 2), .82), .009, gris, 10, parent=k)
box('tete', -.12, .12, -.16, .16, 1.1, 1.18, gris, .015, k)
box('corps_cam', -.17, .17, -.42, .42, 1.18, 1.58, laque_creme, .035, k)
box('bande_cam', -.174, .174, -.424, .424, 1.33, 1.41, laque_terre, .03, k)
box('viseur', -.12, .12, -.05, .47, 1.575, 1.78, noir, .03, k)
box('oeilleton', -.09, .09, .46, .56, 1.6, 1.76, noir, .02, k)
box('poignee_haut', -.02, .02, -.32, -.08, 1.64, 1.67, gris, .01, k)
for yy in (-.30, -.10):
    box('montant', -.015, .015, yy - .015, yy + .015, 1.57, 1.65, gris, .005, k)
for s in (-1, 1):
    for i in range(6):
        box('ouie', *sorted((s * .165, s * .18)), .12 + i * .04, .14 + i * .04, 1.44, 1.53, noir, .003, k)
    for i in range(3):
        cyl('bouton', (s * .165, -.3 + i * .09, 1.485), (s * .2, -.3 + i * .09, 1.485), .026, laiton, 24, parent=k)
cyl('verre_cam', (0, -.86, 1.38), (0, -.90, 1.38), .1, laque_choco, 40, parent=k)
lathe('temoin', [(0, .05), (.02, .045), (.03, .025), (.03, 0)], dome_m, 24, k).location = (0, -.36, 1.58)
cyl('fut', (0, -.4, 1.38), (0, -.52, 1.38), .15, noir, 40, parent=k)
cyl('objectif', (0, -.5, 1.38), (0, -.86, 1.38), .085, gris, 40, .11, k)
cyl('pare_soleil', (0, -.84, 1.38), (0, -.95, 1.38), .115, noir, 40, .14, k)
for s in (-1, 1):
    cyl('manche', (s * .1, .15, 1.15), (s * .24, .72, 1.02), .014, gris, 12, parent=k)
    cyl('poignee', (s * .22, .64, 1.04), (s * .25, .78, 1.0), .022, noir, 12, parent=k)
tube('cable', [(-2.75, -3.6, .3), (-3.2, -3.4, .02), (-4.3, -3.9, .02), (-4.9, -3.2, .02), (-5.9, -3.4, .02), (-7.5, -3.0, .02)], .018, noir)

# ---------- projecteur sur pied, à droite ----------
p = vide('projecteur', (2.95, -3.5, 0))
for t in (80, 200, 320):
    c, s = cos(radians(t)), sin(radians(t))
    cyl('jambe', (0, 0, .5), (.45 * c, .45 * s, .02), .014, gris, 12, parent=p)
cyl('mat', (0, 0, .3), (0, 0, 1.2), .022, gris, 16, parent=p)
cyl('mat2', (0, 0, 1.15), (0, 0, 1.62), .015, laiton, 16, parent=p)
ph = vide('tete_proj', (0, 0, 1.86))
ph.parent = p
ph.rotation_euler = (Vector((0, DY, 1.2)) - Vector((2.95, -3.5, 1.86)) + Vector((-.2, -1.6, 0))).to_track_quat('-Y', 'Z').to_euler()
cyl('corps_p', (0, -.16, 0), (0, .2, 0), .2, laque_terre, 48, .17, ph)
cyl('dos_p', (0, .19, 0), (0, .27, 0), .15, noir, 40, .1, ph)
cyl('bague_p', (0, -.15, 0), (0, -.19, 0), .212, noir, 48, parent=ph)
cyl('verre_p', (0, -.18, 0), (0, -.196, 0), .17, lentille, 48, parent=ph)
for i in range(3):
    cyl('ailette', (0, .02 + i * .05, 0), (0, .035 + i * .05, 0), .208, noir, 48, parent=ph)
for s in (-1, 1):
    box('volet', -.2, .2, -.36, -.35, -.09, .09, noir, .004, ph).matrix_local = \
        Matrix.Translation((0, -.27, s * .24)) @ Matrix.Rotation(s * radians(62), 4, 'X') @ Matrix.Translation((0, .355, 0))
    cyl('lyre', (s * .235, 0, 0), (s * .235, 0, -.2), .012, gris, 12, parent=ph)
cyl('lyre_b', (-.235, 0, -.2), (.235, 0, -.2), .012, gris, 12, parent=ph)

# ---------- fauteuils vides, au premier plan ----------
def coussin(name, ax, by, cz, e1, e2, creux, m):
    sp = lambda c, e: math.copysign(abs(c) ** e, c)
    v, f, nu, nv = [], [], 72, 36
    for j in range(nv + 1):
        ph_ = -pi / 2 + pi * j / nv
        for i in range(nu):
            t = 2 * pi * i / nu
            x = ax * sp(cos(ph_), e1) * sp(cos(t), e2)
            y = by * sp(cos(ph_), e1) * sp(sin(t), e2)
            z = cz * sp(sin(ph_), e1)
            v.append((x, y - creux * (x / ax) ** 2, z))
    for j in range(nv):
        for i in range(nu):
            q = (i + 1) % nu
            f.append((j * nu + i, j * nu + q, (j + 1) * nu + q, (j + 1) * nu + i))
    o = obj(name, v, f, m, 80)
    col.objects.unlink(o)
    return o.data


dos = coussin('dos', .28, .05, .42, .62, .5, -.06, coque)
rem = coussin('rembourrage', .262, .08, .41, .66, .55, -.06, velours)
def passepoil():
    # liseré le long du bord du dossier, côté salle
    sp = lambda c, e: math.copysign(abs(c) ** e, c)
    st = []
    for i in range(96):
        t = 2 * pi * i / 96
        x, z = .255 * sp(cos(t), .56), .397 * sp(sin(t), .56)
        y = -.036 + .06 * (x / .28) ** 2
        st.append([(x + .0065 * cos(u) * cos(t), y + .0065 * sin(u), z + .0065 * cos(u) * sin(t)) for u in [2 * pi * j / 8 for j in range(8)]])
    o = sweep('passepoil', st, laque_terre, True, 80)
    col.objects.unlink(o)
    return o.data


pas_ = passepoil()
acc = coussin('accoudoir', .035, .22, .03, .4, .4, 0, coque)


def rang(y, haut, pas, decal):
    n = int(7 / pas) + 1
    for i in range(-n, n + 1):
        x = (i + decal) * pas
        e = vide('fauteuil', (x, y, haut - .42), (radians(random.uniform(-9, -6)), 0, radians(random.uniform(-1.5, 1.5) - x * 1.2)))
        for me, dy in ((dos, 0), (rem, .055), (pas_, 0)):
            o = bpy.data.objects.new(me.name, me)
            o.parent, o.location = e, (0, dy, 0 if me is not rem else .004)
            col.objects.link(o)
        o = bpy.data.objects.new('accoudoir', acc)
        o.location = (x + pas / 2, y + .2, haut - .60)
        col.objects.link(o)


CAM_Y, CAM_Z = -12.3, 1.95
rang(CAM_Y + 3.3, 1.145, .62, 0)
rang(CAM_Y + 4.25, .92, .62, .5)
rang(CAM_Y + 5.2, .70, .62, 0)
box('fosse', -14, 14, -14, AVANT + 2.2, -2.2, -2.1, noir)


# ---------- lumière ----------
def zone(loc, vers, taille, w, c, spread=180, sy=None):
    l = bpy.data.lights.new('zone', 'AREA')
    l.energy, l.color, l.spread = w, c, radians(spread)
    l.shape = 'RECTANGLE'
    l.size, l.size_y = taille, sy or taille
    o = bpy.data.objects.new('zone', l)
    o.location = loc
    o.rotation_euler = (Vector(vers) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    col.objects.link(o)
    o.visible_camera = False
    return o


def spot(loc, vers, angle, w, c, rayon=.08, flou=.35):
    l = bpy.data.lights.new('spot', 'SPOT')
    l.energy, l.color, l.spot_size, l.spot_blend, l.shadow_soft_size = w, c, radians(angle), flou, rayon
    o = bpy.data.objects.new('spot', l)
    o.location = loc
    o.rotation_euler = (Vector(vers) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    col.objects.link(o)
    return o


CH, CH2 = (1, .76, .50), (1, .58, .30)
spot((-2.8, -7.4, 5.6), (0, DY, .95), 22, 2300, CH)                  # clé sur le pupitre
for s in (-1, 1):                                                    # contres croisés, faisceaux visibles
    spot((s * 3.0, -1.75, 5.6), (s * .12, DY - .25, .3), 17, 3200, (1, .70, .42), .05, .25)
spot((0, -7.6, 5.2), (0, -.4, CZ - .1), 30, 1500, (1, .72, .44), .1, 1)  # halo du décor autour du Q
spot((-3.4, -5.6, 6.6), (.3, -.4, 1.5), 46, 900, CH, .12, 1)        # décor, en biais
zone((0, -5.2, 6.6), (0, -.6, 1.2), 4, 30, CH, 120, 1.0)            # débouchage
zone((0, -4.6, 6.8), (0, -4.6, 0), 4.6, 170, CH, 80, 2.2)            # sol
zone((0, -5.6, 3.6), (0, -9.2, .9), 7, 150, CH2, 120, .3)             # liseré sur les fauteuils

zone((0, -13.5, 3.5), (0, -9, .8), 4, 12, CH2, 180, 2)                # relève les noirs de la salle

# brume légère
bm_ = box('brume', -9, 9, -11.8, .3, -.0, 7, noir)
mv = bpy.data.materials.new('brume')
mv.use_nodes = True
nt = mv.node_tree
nt.nodes.clear()
vs = nt.nodes.new('ShaderNodeVolumeScatter')
vs.inputs['Color'].default_value = (1, .64, .40, 1)
vs.inputs['Density'].default_value = .013
vs.inputs['Anisotropy'].default_value = .45
mo = nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(vs.outputs[0], mo.inputs['Volume'])
bm_.data.materials.clear()
bm_.data.materials.append(mv)

# faisceaux : brume plus dense dans le cône des deux contres
mf = mv.copy()
fn, fl = mf.node_tree.nodes, mf.node_tree.links
ge = fn.new('ShaderNodeNewGeometry')
sx = fn.new('ShaderNodeSeparateXYZ')
fd = fn.new('ShaderNodeMapRange')          # le faisceau se dissout en descendant
fd.interpolation_type = 'SMOOTHSTEP'
fd.inputs['From Min'].default_value, fd.inputs['From Max'].default_value = 1.4, 4.0
fd.inputs['To Min'].default_value, fd.inputs['To Max'].default_value = 0, .19
fl.new(ge.outputs['Position'], sx.inputs[0])
fl.new(sx.outputs['Z'], fd.inputs['Value'])
fl.new(fd.outputs['Result'], fn['Volume Scatter'].inputs['Density'])
mf.node_tree.nodes['Volume Scatter'].inputs['Anisotropy'].default_value = .3
for s in (-1, 1):
    p0, p1 = Vector((s * 3.0, -1.75, 5.6)), Vector((s * .12, DY - .25, .02))
    L = (p1 - p0).length
    cf = cyl('faisceau', p0 + (p1 - p0) * .02, p1, .03, noir, 48, L * math.tan(radians(7.2)))
    cf.data.materials.clear()
    cf.data.materials.append(mf)

w = bpy.data.worlds.new('monde')
sc.world = w
w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (.05, .016, .007, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = .5

# ---------- prise de vue ----------
c = bpy.data.cameras.new('vue')
co = bpy.data.objects.new('vue', c)
col.objects.link(co)
sc.camera = co
co.location = (0, CAM_Y, CAM_Z)
co.rotation_euler = (radians(90), 0, 0)
c.sensor_width = 36
c.lens = 36 / (2 * (5.33 / 12.3))
c.shift_y = -.125
c.dof.use_dof = True
c.dof.focus_distance = abs(CAM_Y - DY) - .3
c.dof.aperture_fstop = 1.6

sc.render.engine = 'CYCLES'
pf = bpy.context.preferences.addons['cycles'].preferences
pf.compute_device_type = 'METAL'
pf.get_devices()
for dv in pf.devices:
    dv.use = dv.type == 'METAL'
cy = sc.cycles
cy.device = 'GPU'
cy.samples, cy.use_denoising, cy.denoiser = SPP, True, 'OPENIMAGEDENOISE'
cy.use_adaptive_sampling, cy.adaptive_threshold = True, .015
cy.max_bounces, cy.volume_bounces, cy.sample_clamp_indirect = 8, 1, 6
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Punchy'
sc.view_settings.exposure = .7

# halo des ampoules
try:
    ng = bpy.data.node_groups.new('compo', 'CompositorNodeTree')
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    rl, gl, go = ng.nodes.new('CompositorNodeRLayers'), ng.nodes.new('CompositorNodeGlare'), ng.nodes.new('NodeGroupOutput')
    for nom, val in (('Type', 'Bloom'), ('Quality', 'High'), ('Threshold', 2.0), ('Strength', .3), ('Size', .55), ('Saturation', 1.)):
        try:
            gl.inputs[nom].default_value = val
        except Exception as ex:
            print('GLARE', nom, ex)
    ng.links.new(rl.outputs['Image'], gl.inputs['Image'])
    ng.links.new(gl.outputs['Image'], go.inputs[0])
    sc.compositing_node_group = ng
    sc.render.use_compositing = True
except Exception as ex:
    print('COMPO', ex)

sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_depth = '16' if W > 1000 else '8'
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
