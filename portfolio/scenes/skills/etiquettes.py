# Les illustrations des étiquettes : une petite scène par cartouche, et son lettrage chromé rendu à part.
# Blender -b -P etiquettes.py -- <dossier des polices> <dossier de sortie> [ids séparés par des virgules] [échantillons]
import bpy, sys, os, random
import numpy as np
from math import sin, cos, pi, radians
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import objets as O
from objets import T, Rx, Ry, Rz, FACE, pave, conge, tour, tube, boite, anneaux, maille, rond, courbe, lin

POLICES, OUT, *PLUS = sys.argv[sys.argv.index('--') + 1:]
IDS = PLUS[0].split(',') if PLUS else ['proxmox-ops', 'tailscale-ops', 'fandom-kb', 'lasttrack', 'homelab', 'garde-fou']
ECH = int(PLUS[1]) if len(PLUS) > 1 else 128
C = SC = None


def neuf(l, h):
    global C, SC
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C, SC = bpy.context, bpy.context.scene
    O.C = C
    SC.render.engine = 'CYCLES'
    p = C.preferences.addons['cycles'].preferences
    p.compute_device_type = 'METAL'
    p.get_devices()
    for d in p.devices:
        d.use = True
    SC.cycles.device = 'GPU'
    SC.cycles.samples, SC.cycles.use_denoising = ECH, True
    SC.cycles.volume_step_rate = 4
    SC.render.resolution_x, SC.render.resolution_y = l, h
    SC.view_settings.view_transform = 'Khronos PBR Neutral'
    SC.world = bpy.data.worlds.new('w')
    SC.world.use_nodes = True
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
    C.collection.objects.link(cam)
    SC.camera = cam


def oeil(p, q, f=35, net=None, ouv=2.8, roulis=0):
    c = SC.camera
    c.location = p
    c.rotation_euler = ((Vector(q) - Vector(p)).to_track_quat('-Z', 'Y').to_matrix().to_4x4() @ Rz(roulis)).to_euler()
    c.data.lens = f
    if net:
        c.data.dof.use_dof, c.data.dof.focus_distance, c.data.dof.aperture_fstop = True, net, ouv


def monde(c, f):
    b = SC.world.node_tree.nodes['Background']
    b.inputs[0].default_value, b.inputs[1].default_value = lin(c), f


def mat(c='#ffffff', rug=.4, metal=0, lum=0, vernis=0, grain=0, attribut=False):
    m = bpy.data.materials.new('m')
    m.use_nodes = True
    t = m.node_tree
    p = t.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = lin(c)
    p.inputs['Metallic'].default_value = metal
    p.inputs['Coat Weight'].default_value = vernis
    if attribut:
        a = t.nodes.new('ShaderNodeVertexColor')
        a.layer_name = 'Col'
        t.links.new(a.outputs[0], p.inputs['Base Color'])
    if lum:
        p.inputs['Emission Color'].default_value, p.inputs['Emission Strength'].default_value = lin(c), lum
    t.links.new(O.plage(t, O.bruit(t, 3, 6), .3, .75, max(rug - .1, .03), rug + .15), p.inputs['Roughness'])
    if grain:
        b = t.nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = grain
        t.links.new(O.bruit(t, 12, 8), b.inputs['Height'])
        t.links.new(b.outputs[0], p.inputs['Normal'])
    return m


def ajouter(mesh, m, M=None, bev=0, seg=2, vif=38):
    o = bpy.data.objects.new('o', mesh)
    C.collection.objects.link(o)
    if M is not None:
        o.matrix_world = M
    if bev:
        b = o.modifiers.new('b', 'BEVEL')
        b.width, b.segments = bev, seg
    for p in mesh.polygons:
        p.use_smooth = True
    mesh.set_sharp_from_angle(angle=radians(vif))
    mesh.materials.clear()
    mesh.materials.append(m)
    return o


def lampe(p, q, w, t=1, c='#ffffff', genre='AREA', angle=40):
    l = bpy.data.objects.new('l', bpy.data.lights.new('l', genre))
    C.collection.objects.link(l)
    l.data.energy, l.data.color = w, lin(c)[:3]
    if genre == 'AREA':
        l.data.size = t
    else:
        l.data.shadow_soft_size = t
    if genre == 'SPOT':
        l.data.spot_size, l.data.spot_blend = radians(angle), .4
    l.location, l.visible_camera = p, False
    l.rotation_euler = (Vector(q) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    return l


def brume(densite, a, b, c='#ffffff', aniso=.3):
    m = bpy.data.materials.new('v')
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    s, v = t.nodes.new('ShaderNodeOutputMaterial'), t.nodes.new('ShaderNodeVolumeScatter')
    v.inputs['Density'].default_value, v.inputs['Color'].default_value, v.inputs['Anisotropy'].default_value = densite, lin(c), aniso
    t.links.new(v.outputs[0], s.inputs['Volume'])
    o = ajouter(boite(*[y - x for x, y in zip(a, b)]), m, T(*[(x + y) / 2 for x, y in zip(a, b)]))
    return o


def boites(L):
    """Un seul maillage pour beaucoup de boîtes colorées : (centre, taille, couleur)."""
    v, f, col = [], [], []
    base = [(sx, sy, sz) for sx in (-.5, .5) for sy in (-.5, .5) for sz in (-.5, .5)]
    for (x, y, z), (a, b, c), k in L:
        n = len(v)
        v += [(x + i * a, y + j * b, z + l * c) for i, j, l in base]
        f += [tuple(n + q for q in g) for g in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
        col += [lin(k)] * 8
    m = bpy.data.meshes.new('m')
    m.from_pydata(v, [], f)
    a = m.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    a.data.foreach_set('color', np.array(col, float).ravel())
    return m


def rendre(nom, vide=False):
    SC.render.film_transparent = vide
    SC.render.image_settings.color_mode = 'RGBA'
    SC.render.filepath = os.path.join(OUT, nom + '.png')
    bpy.ops.render.render(write_still=True)


R7 = {'0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgedc', '7': 'abc', '8': 'abcdefg', '9': 'abcdfg'}


def chiffres(s, M, h, m, eteint):
    x = 0
    for ch in s:
        if ch == ':':
            for z in (.3, .7):
                ajouter(boite(h * .1, h * .1, .01), m, M @ T(x + h * .1, h * z, 0))
            x += h * .3
            continue
        for k, (cx, cy, v) in {'a': (.25, 1, 0), 'b': (.5, .75, 1), 'c': (.5, .25, 1), 'd': (.25, 0, 0), 'e': (0, .25, 1), 'f': (0, .75, 1), 'g': (.25, .5, 0)}.items():
            a, b = (.1, .4) if v else (.4, .1)
            ajouter(boite(h * a, h * b, .01), m if k in R7[ch] else eteint, M @ T(x + h * cx, h * cy, 0))
        x += h * .78


# ---------- proxmox-ops : la bombe au pied de la baie ----------
def proxmox():
    monde('#062a2c', .35)
    noir, tole, chrome = mat('#0d1016', .45, .6), mat('#1c2530', .38, .7, grain=.05), mat('#c8ccd4', .22, 1)
    vert, orange, rouge = mat('#2bffa0', lum=4), mat('#ff9a1c', lum=4), mat('#ff1c08', lum=1.5)
    ajouter(boite(60, 60, .1), mat('#10262b', .22, .1, grain=.08), T(0, 0, -.05))
    random.seed(3)
    for bx, by, r in ((1.35, 2.6, -14), (-3.1, 5.4, 10), (5.6, 5.0, -24)):
        B = T(bx, by, 0) @ Rz(r)
        for sx in (-1, 1):
            ajouter(boite(.16, 2.0, 8.2), tole, B @ T(sx * 1.45, 1, 4.1), .02)
        ajouter(boite(2.9, .1, 8.2), noir, B @ T(0, 1.9, 4.1))
        for i in range(15):
            z = .32 + i * .54
            ajouter(boite(2.66, 1.7, .47), noir if i % 4 == 3 else tole, B @ T(0, .92, z), .015)
            for sx in (-1, 1):
                ajouter(tube([(sx * 1.2, .08, z - .14), (sx * 1.2, -.08, z - .12), (sx * 1.2, -.08, z + .12), (sx * 1.2, .08, z + .14)], .022, 8, 4), chrome, B)
            for k in range(13):
                ajouter(boite(.05, .03, .3), noir, B @ T(-.95 + k * .085, .065, z))
            for k in range(4):
                ajouter(boite(.075, .03, .075), random.choice((vert, vert, vert, orange, noir)), B @ T(.42 + k * .17, .06, z + .07))
            ajouter(boite(.55, .03, .035), random.choice((vert, noir)), B @ T(.66, .06, z - .1))
        for i in range(7):  # câbles de façade
            z = 1 + random.random() * 5
            ajouter(tube([(1.0, .0, z), (1.35, -.22, z - .3), (1.38, -.2, z - 1.0), (1.0, .0, z - 1.4)], .03, 8, 6), mat(random.choice(O.BANDES), .4), B)
    # Bombe : six bâtons, deux sangles, un minuteur, des fils
    B = T(-1.25, -1.15, .02) @ Rz(16)
    baton, bout, scotch = mat('#e0200c', .38, vernis=.4, grain=.12), mat('#f1d9a0', .6), mat('#0b0a0e', .3)
    for i, (x, z) in enumerate(((-.62, .32), (0, .32), (.62, .32), (-.31, .86), (.31, .86))):
        ajouter(tour([(.27, -1.35), (.31, -1.32), (.31, 1.32), (.27, 1.35)], 30), baton, B @ T(x, 0, z) @ Rx(90))
        for sy in (-1, 1):
            ajouter(tour([(.25, 0), (.25, .02), (.0, .03)], 24), bout, B @ T(x, sy * 1.34, z) @ Rx(-sy * 90))
    for y in (-.75, .75):
        ajouter(anneaux([rond(-1.0 + d, 1.0 - d, -.02 + d, 1.22 - d, .34, w, 8) for d, w in ((0, -.13), (0, .13), (.05, .13), (.05, -.13))], ferme=True), scotch, B @ T(0, y, 0) @ FACE)
    M = B @ T(0, -.62, 1.22) @ Rx(28)
    ajouter(pave(.98, .56, .08, conge(.05, 0, -1) + conge(.05, .34)), mat('#17181f', .35, .2, grain=.05), M, vif=50)
    ajouter(pave(.80, .33, .05, [(0, .335), (0, .36), (.03, .365), (.05, .345)]), chrome, M @ T(0, .08, 0))
    ajouter(boite(1.5, .56, .01), mat('#1a0202', .1), M @ T(0, .08, .347))
    chiffres('00:03', M @ T(-.62, -.13, .356), .42, rouge, mat('#2a0402', .4))
    for sx in (-1, 1):
        ajouter(tour([(.05, .34), (.05, .37), (.0, .38)], 12), chrome, M @ T(sx * .86, -.44, 0))
    fil = lambda c, p: ajouter(tube(p, .045, 10, 8), mat(c, .32, vernis=.5), B)
    fil('#ffc21a', [(-.9, -.4, 1.3), (-1.5, -.8, 1.5), (-1.7, -1.4, .9), (-1.0, -1.75, .5), (-.62, -1.36, .32)])
    fil('#2743e0', [(-.7, -.2, 1.5), (-1.3, .1, 2.0), (-1.7, .4, 1.3), (-1.3, 1.0, .6)])
    # Le fil rouge, tendu entre les mâchoires de la pince
    fil('#ff2a12', [(.75, -.75, 1.35), (1.25, -1.2, 1.62), (1.85, -1.55, 1.55), (2.1, -1.75, .9), (1.4, -1.9, .3), (.62, -1.4, .32)])
    K = B @ T(2.95, -2.0, .98) @ Rz(-16) @ FACE @ Rz(78) @ Matrix.Scale(1.55, 4)
    acier, gaine = mat('#d4d9e2', .3, .7, grain=.05), mat('#ffc21a', .35, vernis=.6)
    for s in (-1, 1):
        G = K @ Rz(-s * 15)
        ajouter(maille([(x * s, y, z) for z in (-.07, .07) for x, y in ((.0, -.12), (.2, -.16), (.27, .1), (.24, .4), (.1, .74), (.0, .78))],
                       [tuple(range(6)), tuple(range(6, 12))] + [(j, (j + 1) % 6, (j + 1) % 6 + 6, j + 6) for j in range(6)]), acier, G, .025)
        ajouter(tube([(s * .1, .0, 0), (-s * .1, -.3, 0), (-s * .34, -.8, 0), (-s * .42, -1.4, 0), (-s * .36, -2.2, 0), (-s * .3, -3.0, 0)], .1, 14, 6), gaine, G)
    ajouter(tour([(.17, -.1), (.17, .1), (.1, .13), (.0, .13)], 24), chrome, K)
    lampe((3.5, -5.5, 3.5), (2.4, -2, 1), 160, 1.2, '#fff0e0')
    lampe((-1.5, -5, 6.5), (1.6, 2.6, 3.2), 420, 1.6, '#6ffff0')
    lampe((-6, 3.5, 5), (-1, 0, 1), 1500, 1.5, '#19d6c0')
    lampe((5.5, -4, 4.6), (-.6, -1, 1), 620, .8, '#ffb072')
    lampe((-3.6, -5.5, 2.2), (-1, -1, 1), 90, .8, '#ffd9b0')
    lampe((-1.5, -2.6, 1.9), (-1.2, -1.2, 1), 22, .3, '#ff3010')
    lampe((0, 9, 6), (0, 0, 3), 2500, 3, '#1fae9a')
    brume(.035, (-12, -4, 0), (12, 13, 11), '#9fe8dd')
    oeil((.35, -8.3, 1.5), (.3, 0, 2.75), 37, 6.6, 1.6, -4)


# ---------- tailscale-ops : le labyrinthe et sa serrure ----------
def tailscale():
    monde('#3a0f5c', .5)
    random.seed(12)
    n, m = 17, 15
    vu, mur = {(0, 0)}, set()
    pile, ouvert = [(0, 0)], set()
    while pile:
        x, y = pile[-1]
        V = [(x + a, y + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= x + a < n and 0 <= y + b < m and (x + a, y + b) not in vu]
        if not V:
            pile.pop()
            continue
        q = random.choice(V)
        vu.add(q)
        ouvert.add(frozenset(((x, y), q)))
        pile.append(q)
    L, haut, e = [], .95, .2
    cx, cy = n // 2, 9
    place = lambda x, y: abs(x - cx) <= 2 and abs(y - cy) <= 1
    for x in range(-1, n):
        for y in range(-1, m):
            for a, b in ((1, 0), (0, 1)):
                p, q = (x, y), (x + a, y + b)
                if (place(*p) and place(*q)) or frozenset((p, q)) in ouvert or (x == cx and y < cy and b == 1) or not (0 <= x < n or a) or not (0 <= y < m or b):
                    continue
                if (a and not 0 <= y < m) or (b and not 0 <= x < n):
                    continue
                L.append(((x + a / 2, y + b / 2, haut / 2), (e if a else 1 + e, e if b else 1 + e, haut), O.ROSE))
    ajouter(boites(L), mat('#ff5fa2', .32, vernis=.5, grain=.03), T(-cx, -cy, 0), .035, 2)
    ajouter(boite(90, 90, .1), mat('#3b1470', .3, grain=.05), T(0, 0, -.05))
    # Cadenas monumental
    or_, clair = mat('#ffc030', .26, .72, grain=.04), mat('#ffe9a8', lum=26)
    G = T(0, .2, 0)
    ajouter(pave(1.75, 1.35, .42, conge(.16, -.55, -1, 5) + conge(.16, .55, 1, 5), 8), or_, G @ T(0, 0, 1.36) @ FACE, vif=50)
    ajouter(pave(1.42, 1.04, .3, [(0, .54), (0, .60), (.05, .63), (.10, .60), (.12, .555)], 8), mat('#ff9a1c', .3, .7), G @ T(0, 0, 1.36) @ FACE)
    ajouter(tube([(-1.08, 0, 2.5), (-1.08, 0, 3.4), (-.98, 0, 3.95), (-.55, 0, 4.42), (0, 0, 4.55), (.55, 0, 4.42), (.98, 0, 3.95), (1.08, 0, 3.4), (1.08, 0, 2.5)], .25, 20, 8), mat('#e8ecf6', .14, 1), G)
    for sx in (-1, 1):
        ajouter(tour([(.36, 0), (.36, .1), (.3, .14)], 24), or_, G @ T(sx * 1.08, 0, 2.68))
        for sz in (-1, 1):
            ajouter(tour([(.09, 0), (.09, .04), (.0, .07)], 14), or_, G @ T(sx * 1.56, -.55, 1.36 + sz * 1.16) @ Rx(90))
    ajouter(tour([(.40, .0), (.40, .07), (.34, .09), (.32, .06)], 32), mat('#e8ecf6', .2, 1), G @ T(0, -.56, 1.62) @ Rx(90))
    ajouter(tour([(.31, 0), (.31, .075), (.0, .076)], 28), clair, G @ T(0, -.56, 1.62) @ Rx(90))
    ajouter(maille([(-.15, -.645, 1.5), (.15, -.645, 1.5), (.27, -.645, .62), (-.27, -.645, .62), (-.15, -.55, 1.5), (.15, -.55, 1.5), (.27, -.55, .62), (-.27, -.55, .62)], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]), clair, G)
    lampe((0, -1.1, 1.45), (0, -8, -.3), 1500, .22, '#ffc85a', 'SPOT', 58)
    lampe((-7, 6, 8), (0, 0, 1), 2600, 2, '#6a3cff')
    lampe((9, 2, 6.5), (0, 0, 1.5), 1500, 1.5, '#ff4fa0')
    lampe((-4, -8, 7), (0, 0, 2), 900, 2, '#ffe0c0')
    lampe((0, 11, 3), (0, 0, 4), 2600, 3, '#ff7a50')
    brume(.03, (-14, -11, 0), (14, 15, 9), '#ffc0e0')
    oeil((0, -9.0, 5.3), (0, .4, 3.0), 30, None, roulis=5)


# ---------- fandom-kb : la bibliothèque sans fin ----------
def fandom():
    monde('#2b0a05', .3)
    random.seed(8)
    bois, laiton = mat('#5a1d0c', .3, vernis=.4, grain=.06), mat('#ffb53a', .22, 1)
    livres, planches = [], []
    rangs, larg = 11, 2.7
    for s in (-1, 1):
        for t in range(30):
            y0 = -5 + t * 2.4
            planches += [((s * (larg + .45), y0, 5.2), (1.0, .14, 11), '#ffffff')]
            for r in range(rangs):
                z = .12 + r * .95
                planches += [((s * (larg + .5), y0 + 1.2, z - .04), (.95, 2.4, .08), '#ffffff')]
                y = y0 + .1
                while y < y0 + 2.2:
                    e = random.uniform(.07, .19)
                    if random.random() < .04:
                        y += .2
                    h, p = random.uniform(.55, .84), random.uniform(.0, .1)
                    c = random.choice((O.ROUGE, O.ROUGE, O.ORANGE, O.JAUNE, O.VERT, O.BLEU, O.ROSE, O.IVOIRE, '#2c2150', '#8c1a0c'))
                    x = s * (larg + .36 + p)
                    livres.append(((x, y + e / 2, z + h / 2), (.6, e * .93, h), c))
                    if t < 12:
                        k = O.JAUNE if c != O.JAUNE else O.ROUGE
                        for q in (.14, .8):
                            livres.append(((x - s * .003, y + e / 2, z + h * q), (.6, e * .95, .04), k))
                    y += e
    ajouter(boites(planches), bois, None, .012, 1)
    ajouter(boites(livres), mat(rug=.4, vernis=.25, attribut=True), None, .008, 1)
    ajouter(boite(5.8, 90, .1), mat('#6a2210', .1, vernis=1, grain=.02), T(0, 35, -.05))
    for t in range(16):  # arcs
        y = -2.6 + t * 4.8
        ajouter(tube([(-2.75, y, 8.6), (-2.5, y, 9.9), (-1.5, y, 10.9), (0, y, 11.3), (1.5, y, 10.9), (2.5, y, 9.9), (2.75, y, 8.6)], .13, 10, 6), laiton)
        ajouter(tour([(.0, -.3), (.24, -.2), (.3, 0), (.24, .2), (.0, .3)], 20), mat('#ffd98a', lum=14), T(0, y, 9.8))
        ajouter(tube([(0, y, 11.3), (0, y, 10.6), (0, y, 10.1)], .025, 6, 2), laiton)
    # Échelle
    E = T(2.0, 1.6, 0) @ Ry(8.5)
    for dy in (-.33, .33):
        ajouter(tube([(0, dy, 0), (0, dy, 3), (0, dy, 7.4)], .055, 10, 2), laiton, E)
    for i in range(15):
        ajouter(tube([(0, -.33, .4 + i * .46), (0, 0, .4 + i * .46), (0, .33, .4 + i * .46)], .038, 8, 2), laiton, E)
    # Livre ouvert, en l'air, d'où sort la lumière
    G = T(-.3, -1.7, 2.1) @ Rz(-10) @ Rx(42) @ Ry(-6)
    page = mat('#fff2d0', .6)
    for s in (-1, 1):
        for k in range(5):
            f = lambda u: (s * u * 1.25, .34 * sin(min(u * 2.1, 1.57)) * (1 - .55 * u) + k * .035 + .05)
            p = [f(i / 14) for i in range(15)]
            ajouter(maille([(x, y, z) for x, z in p for y in (-.82, .82)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(14)]), page, G)
        ajouter(boite(1.36, 1.8, .05), mat(O.ROUGE, .3, vernis=.5), G @ T(s * .69, 0, .0) @ Ry(-s * 7), .02)
        for i in range(9):
            x = [s * (.28 + .8 * j / 5) for j in range(6)]
            z = [.34 * sin(min(abs(q) / 1.25 * 2.1, 1.57)) * (1 - .55 * abs(q) / 1.25) + .205 for q in x]
            y = .62 - i * .15
            ajouter(maille([(a, y + d, b) for a, b in zip(x, z) for d in (0, .045)], [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(5 if i % 3 != 2 else 3)]), mat('#3a1a30', .7), G)
    lampe((-.35, -1.9, 3.1), (-.3, -1.6, 2), 60, .25, '#ffdf9a', 'POINT')
    lampe((0, 62, 5), (0, 0, 4), 60000, 7, '#ffd890')
    lampe((0, 20, 10.5), (0, 20, 0), 1500, 3, '#ffb050')
    lampe((0, 4, 10.5), (0, 4, 0), 700, 3, '#ffb050')
    lampe((-1.5, -7.5, 5.5), (-.3, 0, 2.6), 420, 1.2, '#ffc890')
    brume(.018, (-2.6, -6, 0), (2.6, 66, 11), '#ffdca8', .5)
    oeil((.25, -7.2, 1.5), (-.05, 2, 3.75), 27, None, roulis=-4)


# ---------- lasttrack : trois barres de lumière sortent d'un portable presque fermé ----------
def lasttrack():
    monde('#0a1466', .35)
    alu, bord = mat('#b9c2ee', .36, .55, grain=.02), mat('#8f98c4', .16, 1)
    ajouter(boite(60, 60, .1), mat('#0a1146', .13, vernis=.7, grain=.015), T(0, 0, -.05))
    P = T(0, 0, 0)
    ajouter(pave(3.1, 2.15, .3, conge(.05, .06, -1) + conge(.05, .24), 8), alu, P @ T(0, 2.15, 0), vif=50)
    ajouter(pave(2.7, 1.2, .1, [(0, .235), (0, .246)], 5), mat('#0c0f24', .4), P @ T(0, 2.75, 0))
    touche = mat('#2a3166', .3, vernis=.6)
    for i in range(14):  # clavier et pavé tactile
        for j in range(5):
            ajouter(pave(.165, .165, .04, [(0, .24)] + conge(.02, .30, n=2), 3), touche, P @ T(-2.6 + i * .4, 1.05 + j * .4, 0))
    ajouter(pave(.8, .30, .05, [(0, .238), (.01, .247)], 4), mat('#d7ddff', .2, .3), P @ T(0, .44, 0))
    H = P @ T(0, 4.26, .27) @ Rx(-13)
    ajouter(pave(3.1, 2.15, .3, conge(.045, .0, -1) + conge(.045, .13), 8), alu, H @ T(0, -2.15, 0), vif=50)
    ajouter(pave(2.98, 2.03, .24, [(0, -.012), (0, .0)], 8), mat('#05060f', .1), H @ T(0, -2.15, 0))
    ajouter(tour([(.09, -2.4), (.09, 2.4)], 16), bord, P @ T(0, 4.28, .27) @ Ry(90))
    # Les trois barres, et leur lumière qui coule sur la table
    for i, c in enumerate(('#ffffff', '#ffffff', '#ff6a08')):
        x = -1.75 + i * 1.75
        ajouter(pave(.52, 1.75, .1, [(0, 0), (0, .10), (.03, .13)], 4), mat(c, lum=6 if i < 2 else 5), P @ T(x, 2.55, .24))
        m = bpy.data.materials.new('faisceau')
        m.use_nodes = True
        t = m.node_tree
        t.nodes.clear()
        s, e, tr, ad, a = (t.nodes.new('ShaderNode' + k) for k in ('OutputMaterial', 'Emission', 'BsdfTransparent', 'AddShader', 'VertexColor'))
        a.layer_name = 'Col'
        e.inputs[0].default_value = lin(c)
        t.links.new(a.outputs[0], e.inputs[1])
        t.links.new(e.outputs[0], ad.inputs[0])
        t.links.new(tr.outputs[0], ad.inputs[1])
        t.links.new(ad.outputs[0], s.inputs[0])
        q = O.carre(1, 1, grille=(24, 30))
        k = []
        for v in q.vertices:
            u, b = v.co.x, (1 - v.co.y) / 2  # b : 0 à la fente, 1 vers nous
            k += [2.2 * (1 - b) ** 2.2 * max(0, 1 - abs(u) ** (9 - 7 * b)) * (1 if i < 2 else 1.25)] * 3 + [1]
            v.co = (x * (1 + b * .28) + u * .56 * (1 + b * .5), .1 - b * 5.4, .245 * (1 - min(1, b * 14)) + .012)
        q.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', k)
        ajouter(q, m)
        lampe((x, -.1, .6), (x * 1.3, -5, 0), 60 if i < 2 else 90, .4, c, 'SPOT', 50)
    lampe((-6, 6, 5), (0, 2, 1), 900, 1.2, '#3a5cff')
    lampe((6, 7, 4), (0, 2, 1), 700, 1.2, '#ff5a9a')
    lampe((-4, 5, 9), (0, 2.4, 1), 900, 2, '#8ea2ff')
    lampe((5, 1, 6), (1, 2.4, 1), 200, 1.5, '#ff7ab8')
    for o in SC.objects:  # la table ne reflète que le portable
        if o.type == 'LIGHT':
            o.visible_glossy = False
    brume(.02, (-9, -5.5, 0), (9, 14, 8), '#a8b8ff')
    oeil((-3.9, -7.6, 7.2), (-.05, 1.0, 1.55), 37, None, roulis=-7)


# ---------- homelab : le pupitre ----------
def homelab():
    monde('#0a1c14', .4)
    random.seed(21)
    tole, cadre, chrome = mat('#ff5a1c', .34, .1, vernis=.3, grain=.06), mat('#14121a', .35, .3), mat('#cfd3da', .2, 1)
    vert, rouge, gris = mat('#12c95c', .2, lum=1.5, vernis=.8), mat('#ff1606', .2, lum=1.6, vernis=.8), mat('#0f3a22', .15, vernis=.8)
    P = Rx(24)
    ajouter(boite(26, 9, .3), tole, P @ T(0, 3.2, -.15), .05)
    MUR = P @ T(0, 6.4, 0) @ Rx(48)
    ajouter(boite(26, 9, .3), tole, MUR @ T(0, 4.3, -.15), .05)
    # Voyants carrés : un seul rouge
    nx, ny, pas = 9, 6, .66
    ajouter(pave(nx * pas / 2 + .12, ny * pas / 2 + .12, .12, [(0, -.02), (0, .05), (.03, .07), (.09, .07), (.1, .02)], 5, (False, False)), chrome, P @ T(0, 3.1, 0))
    ajouter(boite(nx * pas + .05, ny * pas + .05, .02), cadre, P @ T(0, 3.1, .01))
    for i in range(nx):
        for j in range(ny):
            m = rouge if (i, j) == (6, 2) else gris if random.random() < .2 else vert
            ajouter(pave(.25, .25, .05, [(0, 0)] + conge(.05, .16 if m is not rouge else .24)), m, P @ T((i - (nx - 1) / 2) * pas, 3.1 + (j - (ny - 1) / 2) * pas, .02))
    # Cadrans à aiguille, sur le mur du pupitre
    for i, a in enumerate((40, 5, -48)):
        D = MUR @ T(-2.65 + i * 2.65, 1.5, 0)
        ajouter(tour([(1.12, 0), (1.12, .16), (1.05, .22), (.95, .2), (.93, .05)], 48), chrome, D)
        ajouter(tour([(.94, .056), (.0, .06)], 48), mat('#fff1cf', .5, lum=.5), D)
        for k in range(21):
            b = -130 + k * 13
            ajouter(boite(.035 if k % 5 else .06, .13 if k % 5 else .2, .01), mat(O.ROUGE if k > 15 else '#14121a', .5), D @ Rz(-b) @ T(0, .78, .068))
        ajouter(boite(.045, .86, .02), mat(O.ROUGE, .3), D @ Rz(a) @ T(0, .32, .09))
        ajouter(tour([(.11, .06), (.11, .13), (.0, .15)], 20), cadre, D)
    # Gros poussoirs de part et d'autre
    for sx, c in ((-1, O.JAUNE), (1, O.VERT)):
        for j in range(3):
            K = P @ T(sx * 3.85, 1.7 + j * 1.15, 0)
            ajouter(tour([(.42, 0), (.42, .06), (.36, .1)], 32), cadre, K)
            ajouter(tour([(.3, .05), (.3, .3), (.26, .36), (.0, .37)], 32), mat((c, O.IVOIRE, O.BLEU)[j], .25, vernis=.6), K)
    lampe((-5.5, -2.5, 6), (0, 3, 2), 420, 1, '#ffd0a0')
    lampe((6, 2.5, 7), (0, 4, 2), 420, 1.2, '#3cffb0')
    lampe((1.35, 1.9, 2.9), (1.3, 3, 1), 60, .2, '#ff2412', 'POINT')
    lampe((-4, 3, 9.5), (-2.6, 7, 3), 200, 1, '#ff9a5a')
    brume(.018, (-9, -5, -2), (9, 12, 12), '#c8ffd8')
    oeil((-1.2, -4.4, 4.2), (.1, 4.0, 3.0), 30, 8.0, 1.4, 6)


# ---------- garde-fou : une barrière baissée ----------
def garde():
    monde('#ffffff', .3)
    m = mat('#ffc21a', .32, vernis=.35, grain=.08)
    t = m.node_tree
    co, se = t.nodes.new('ShaderNodeTexCoord'), t.nodes.new('ShaderNodeSeparateXYZ')
    t.links.new(co.outputs['Object'], se.inputs[0])
    so, mo, gt = (t.nodes.new('ShaderNodeMath') for _ in range(3))
    so.operation, mo.operation, gt.operation = 'ADD', 'PINGPONG', 'GREATER_THAN'
    t.links.new(se.outputs[0], so.inputs[0])
    t.links.new(se.outputs[2], so.inputs[1])
    t.links.new(so.outputs[0], mo.inputs[0])
    mo.inputs[1].default_value, gt.inputs[1].default_value = .62, .31
    t.links.new(mo.outputs[0], gt.inputs[0])
    k = O.melange(t, 'MIX', gt.outputs[0], tuple(lin('#ffc21a')), tuple(lin('#0c0912')))
    k = O.melange(t, 'MIX', O.plage(t, O.bruit(t, 5, 9), .62, .66, 0, .85), k, tuple(lin('#8d7f70')))
    t.links.new(k, t.nodes['Principled BSDF'].inputs['Base Color'])
    ajouter(boite(12, .5, 2.6), m, None, .12, 3)
    for sx in (-1, 1):
        for sz in (-1, 1):
            ajouter(tour([(.1, 0), (.1, .06), (.0, .1)], 6), mat('#c8ccd4', .25, 1), T(sx * 4.72, -.25, sz * .98) @ Rx(90))
    lampe((-5, -5, 5), (0, 0, 0), 620, .8, '#fff6e6')
    lampe((5, -3, -3), (1, 0, 0), 260, 1, '#ff5020')
    oeil((0, -10, 0), (0, 0, 0), 37.5)


# ---------- Lettrages : relief, chrome d'époque et contour, sur fond vide ----------
CIELS = {  # reflets du chrome, du bas vers le haut
    'feu': (('#1a0408', 0), ('#c8200a', .40), ('#ffb21c', .492), ('#fffbe0', .5), ('#3a0a10', .515), ('#ff7a12', .64), ('#ffe9a0', .85), ('#ffffff', 1)),
    'rose': (('#1c0840', 0), ('#8a2be0', .40), ('#ff9cd0', .492), ('#ffffff', .5), ('#3a1470', .515), ('#ff5fa8', .66), ('#ffe0f0', .88), ('#ffffff', 1)),
    'or': (('#2a0a02', 0), ('#a8480a', .38), ('#ffd060', .492), ('#fffbe8', .5), ('#5a2404', .515), ('#ffae20', .66), ('#fff0b0', .88), ('#ffffff', 1)),
    'bleu': (('#050a30', 0), ('#2743e0', .38), ('#a8d8ff', .492), ('#ffffff', .5), ('#0a1460', .515), ('#5a9cff', .66), ('#e8f4ff', .88), ('#ffffff', 1)),
    'vert': (('#02180e', 0), ('#0a7a50', .38), ('#a8ffd0', .492), ('#ffffff', .5), ('#04301e', .515), ('#2be08a', .66), ('#e8fff0', .88), ('#ffffff', 1)),
}
# id : ciel, [(texte, police, largeur, x, y, inclinaison du caractère)], tangage, roulis
LETTRES = {
    'proxmox-ops': ('feu', [('PROXMOX', 'BlackOpsOne-Regular', 7.3, 0, 2.22, 0), ('-OPS', 'BlackOpsOne-Regular', 3.5, 1.85, .8, 0)], -14, 4),
    'tailscale-ops': ('rose', [('tailscale', 'Audiowide-Regular', 7.2, 0, 2.3, 0), ('-ops', 'Audiowide-Regular', 3.1, 2.0, 1.02, 0)], -12, -4),
    'fandom-kb': ('or', [('FANDOM', 'Bevan-Regular', 7.2, 0, 2.2, 0), ('-KB', 'Bevan-Regular', 2.6, 2.2, .72, 0)], -16, 4),
    'lasttrack': ('bleu', [('lasttrack', 'Michroma-Regular', 7.2, 0, 2.3, .28)], -12, 5),
    'homelab': ('vert', [('HOMELAB', 'Goldman-Bold', 7.2, 0, 2.15, .12)], -14, -5),
    'garde-fou': (None, [('GARDE-FOU', 'BlackOpsOne-Regular', 6.7, 0, 0, 0)], 0, 0),
}


def lettrage(i):
    ciel, L, tangage, roulis = LETTRES[i]
    haut = 2 if i == 'garde-fou' else 7
    neuf(1280, 320 if haut == 2 else 1120)
    SC.view_settings.view_transform = 'Standard'
    SC.cycles.samples = 64
    G = Rz(roulis)
    def rampe(t, x):
        r = t.nodes.new('ShaderNodeValToRGB')
        t.links.new(x, r.inputs[0])
        e = r.color_ramp.elements
        while len(e) < len(CIELS[ciel]):
            e.new(.5)
        for q, (c, p) in zip(e, CIELS[ciel]):
            q.position, q.color = p, lin(c)
        return r.outputs[0]
    if ciel:
        t = SC.world.node_tree
        co, se = t.nodes.new('ShaderNodeTexCoord'), t.nodes.new('ShaderNodeSeparateXYZ')
        t.links.new(co.outputs['Generated'], se.inputs[0])
        t.links.new(rampe(t, O.plage(t, se.outputs[1], -.75, .75, 0, 1)), t.nodes['Background'].inputs[0])
        metal = bpy.data.materials.new('chrome')
        metal.use_nodes = True
        t = metal.node_tree
        t.nodes.clear()
        s, g, e, mx, co, sp, sn = (t.nodes.new('ShaderNode' + k) for k in ('OutputMaterial', 'BsdfGlossy', 'Emission', 'MixShader', 'TexCoord', 'SeparateXYZ', 'SeparateXYZ'))
        g.inputs['Roughness'].default_value = .06
        t.links.new(co.outputs['Generated'], sp.inputs[0])
        t.links.new(co.outputs['Normal'], sn.inputs[0])
        ondule = t.nodes.new('ShaderNodeMath')
        ondule.operation = 'ADD'
        t.links.new(sp.outputs[1], ondule.inputs[0])
        t.links.new(O.plage(t, O.bruit(t, 1.3, 1), .3, .7, -.05, .05), ondule.inputs[1])
        t.links.new(rampe(t, O.plage(t, ondule.outputs[0], .04, .96, .1, .97)), e.inputs[0])
        t.links.new(O.plage(t, sn.outputs[2], .97, .995, 0, .9), mx.inputs[0])
        t.links.new(g.outputs[0], mx.inputs[1])
        t.links.new(e.outputs[0], mx.inputs[2])
        t.links.new(mx.outputs[0], s.inputs[0])
    else:
        monde('#ffffff', .7)
        metal = mat('#fff4dc', .3, vernis=.5)
        lampe((-4, 5, 8), (0, 0, 0), 900, .8)
    for s, police, large, x, y, pente in L:
        c = bpy.data.curves.new('t', 'FONT')
        c.body, c.size, c.align_x, c.align_y, c.shear = s, 2, 'CENTER', 'CENTER', pente
        c.font = bpy.data.fonts.load(f'{POLICES}/{police}.ttf')
        c.resolution_u, c.space_character = 10, 1.02
        c.extrude, c.bevel_depth, c.bevel_resolution, c.offset = .2, .05, 4, -.03
        c.materials.append(metal)
        o = bpy.data.objects.new('t', c)
        C.collection.objects.link(o)
        C.view_layer.update()
        e = large / o.dimensions.x
        o.matrix_world = G @ T(x, y, 0) @ Rx(tangage)
        o.scale = (e, e * (1.15 if haut == 7 else 1), 1)
    oeil((0, 0, 16), (0, 0, 0), 72)
    SC.camera.rotation_euler = (0, 0, 0)
    rendre('lettres-' + i, True)


SCENES = {'proxmox-ops': proxmox, 'tailscale-ops': tailscale, 'fandom-kb': fandom, 'lasttrack': lasttrack, 'homelab': homelab, 'garde-fou': garde}
for i in IDS:
    neuf(1280, 320 if i == 'garde-fou' else 1120)
    SCENES[i]()
    rendre('scene-' + i)
    lettrage(i)
