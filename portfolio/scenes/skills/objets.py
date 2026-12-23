# Console, téléviseur, cartouche, adaptateur et manette, entièrement en code. Module partagé par glb.py et decor.py.
# Unité : le décimètre. x à droite, y vers le fond, z en haut. Chaque nœud du GLB est une clé de PIECES.
import bpy, bmesh, json
import numpy as np
from math import sin, cos, pi, radians, hypot, ceil
from mathutils import Vector, Matrix

C = bpy.context
INDIGO, NUIT, VIOLET, LILAS = '#2c2150', '#140e26', '#43347a', '#6a58a8'
ROUGE, ORANGE, JAUNE, VERT, BLEU, ROSE = '#ef3b1c', '#ff7a12', '#ffc21a', '#12a87c', '#2743e0', '#ff6fa8'
BANDES = (ROUGE, ORANGE, JAUNE, VERT, BLEU, ROSE)
IVOIRE, NOIR, OR, ACIER = '#f3e6c8', '#0a0712', '#f7b733', '#c9ccd6'
COQUES = {'proxmox-ops': '#f0401f', 'tailscale-ops': '#ff6fa8', 'fandom-kb': '#12a87c', 'lasttrack': '#2743e0', 'homelab': '#ff8412'}
PIECES, MATS, ORIGINE = {}, {}, {}
T = lambda x, y, z: Matrix.Translation((x, y, z))
Rx, Ry, Rz = (lambda a, ax=ax: Matrix.Rotation(radians(a), 4, ax) for ax in 'XYZ')
# Repère d'une face avant : u à droite, v en haut, w vers le spectateur
FACE = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c] + [1]


# ---------- Outils de modelage ----------
def maille(v, f):
    m = bpy.data.meshes.new('m')
    m.from_pydata([tuple(p) for p in v], [], f)
    b = bmesh.new()
    b.from_mesh(m)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(m)
    b.free()
    return m


def anneaux(R, bouts=(True, True), ferme=False):
    n = len(R[0])
    v = [p for r in R for p in r]
    k = len(R) if ferme else len(R) - 1
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) % len(R) * n + (j + 1) % n, (i + 1) % len(R) * n + j) for i in range(k) for j in range(n)]
    if not ferme:
        f += [tuple(range(n))] * bouts[0] + [tuple(range(len(v) - n, len(v)))] * bouts[1]
    return maille(v, f)


def rond(x0, x1, y0, y1, r, z, k=5):
    """Rectangle à coins ronds, k segments par coin."""
    P = []
    for cx, cy, a in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        P += [(cx + r * cos(radians(a + 90 * i / k)), cy + r * sin(radians(a + 90 * i / k)), z) for i in range(k + 1)]
    return P


def pave(hx, hy, r, etages, k=5, bouts=(True, True)):
    """Pavé à coins ronds. etages : (retrait, z) ; le retrait resserre le contour."""
    return anneaux([rond(-hx + d, hx - d, -hy + d, hy - d, max(r - d, .004), z, k) for d, z in etages], bouts)


def conge(c, z, sens=1, n=4, d=0):
    """Quart de rond qui finit une paroi : du flanc vers le dessus (sens 1) ou du dessous vers le flanc (sens -1)."""
    q = [(d + c * (1 - cos(pi / 2 * i / n)), z - sens * c * (1 - sin(pi / 2 * i / n))) for i in range(n + 1)]
    return q if sens > 0 else q[::-1]


def strie(hx, hy, h, pied=-.004):
    """Petite nervure arrondie, sans dessous : il y en a des dizaines, elle doit rester légère."""
    return pave(hx, hy, hy * .95, [(0, pied), (h * .25, h * .72), (h, h)], 2, (False, True))


def boite(x, y, z):
    return maille([(sx * x / 2, sy * y / 2, sz * z / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)],
                  [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)])


def tour(profil, n=28):
    """Pièce de révolution autour de z ; profil = (rayon, hauteur)."""
    return anneaux([[(max(r, 1e-4) * cos(2 * pi * j / n), max(r, 1e-4) * sin(2 * pi * j / n), z) for j in range(n)] for r, z in profil])


def courbe(pts, k=6):
    P = [Vector(p) for p in pts]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    L = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for s in range(k):
            t = s / k
            L.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return L + [P[-2]]


def tube(pts, r, n=8, k=6, lisse=True):
    L = courbe(pts, k) if lisse else [Vector(p) for p in pts]
    u, R = Vector((.13, .31, .94)), []
    for i, p in enumerate(L):
        d = (L[min(i + 1, len(L) - 1)] - L[max(i - 1, 0)]).normalized()
        u = (u - d * u.dot(d)).normalized()
        w = d.cross(u)
        q = r(i / (len(L) - 1)) if callable(r) else r
        R.append([p + q * (u * cos(2 * pi * j / n) + w * sin(2 * pi * j / n)) for j in range(n)])
    return anneaux(R)


def carre(hx, hy, uv=(0, 0, 1, 1), grille=(1, 1), bombe=0, z=0):
    """Rectangle à UV propres, bombé au besoin. uv : u0, v0, u1, v1."""
    nx, ny = grille
    v = [(hx * (2 * i / nx - 1), hy * (2 * j / ny - 1), z + bombe * (1 - (2 * i / nx - 1) ** 2) * (1 - (2 * j / ny - 1) ** 2)) for j in range(ny + 1) for i in range(nx + 1)]
    m = bpy.data.meshes.new('m')
    m.from_pydata(v, [], [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)])
    c = m.uv_layers.new(name='uv')
    for b in m.loops:
        i, j = b.vertex_index % (nx + 1), b.vertex_index // (nx + 1)
        c.data[b.index].uv = (uv[0] + (uv[2] - uv[0]) * i / nx, uv[1] + (uv[3] - uv[1]) * j / ny)
    return m


def poser(noeud, mesh, mat, coul=IVOIRE, M=None, bev=0, seg=2, vif=38):
    """Ajoute une pièce au nœud. mat : cuit, uni, metal, imprime, etiquette, dalle, voyant."""
    o = bpy.data.objects.new(noeud, mesh)
    C.collection.objects.link(o)
    if M is not None:
        mesh.transform(M)
    if bev:
        m = o.modifiers.new('conge', 'BEVEL')
        m.width, m.segments, m.limit_method, m.angle_limit = bev, seg, 'ANGLE', radians(32)
        C.view_layer.update()
        o.data = bpy.data.meshes.new_from_object(o.evaluated_get(C.evaluated_depsgraph_get()))
        o.modifiers.clear()
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.set_sharp_from_angle(angle=radians(vif))
    m = o.modifiers.new('normales', 'WEIGHTED_NORMAL')
    m.keep_sharp = True
    C.view_layer.update()
    fini = bpy.data.meshes.new_from_object(o.evaluated_get(C.evaluated_depsgraph_get()))
    o.modifiers.clear()
    o.data = fini
    fini.materials.clear()
    fini.materials.append(MATS[mat])
    a = fini.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    a.data.foreach_set('color', np.tile(lin(coul), len(fini.vertices)))
    o['mat'] = mat
    PIECES.setdefault(noeud, []).append(o)
    return o


def vis(noeud, M, r=.045):
    poser(noeud, tour([(r, -.03), (r, .004), (r * .8, .014), (.0, .018)], 14), 'metal', ACIER, M)
    for a in (0, 90):
        poser(noeud, boite(r * 1.25, r * .24, .006), 'metal', '#20202a', M @ T(0, 0, .0165) @ Rz(a + 20))


# ---------- Matières pour les rendus ----------
def arbre(nom):
    m = MATS.get(nom) or bpy.data.materials.new(nom)
    MATS[nom] = m
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    s, p = t.nodes.new('ShaderNodeOutputMaterial'), t.nodes.new('ShaderNodeBsdfPrincipled')
    t.links.new(p.outputs[0], s.inputs[0])
    return m, t, p


def bruit(t, ech, detail=2, co=None):
    n = t.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value, n.inputs['Detail'].default_value = ech, detail
    c = t.nodes.new('ShaderNodeTexCoord')
    t.links.new(c.outputs['Object'], n.inputs['Vector'])
    return n.outputs[0]


def plage(t, x, a, b, c, d):
    n = t.nodes.new('ShaderNodeMapRange')
    for i, v in enumerate((a, b, c, d)):
        n.inputs[i + 1].default_value = v
    t.links.new(x, n.inputs[0])
    return n.outputs[0]


def melange(t, mode, f, a, b):
    n = t.nodes.new('ShaderNodeMix')
    n.data_type, n.blend_type = 'RGBA', mode
    for i, v in ((0, f), (6, a), (7, b)):
        if hasattr(v, 'links'):
            t.links.new(v, n.inputs[i])
        else:
            n.inputs[i].default_value = v
    return n.outputs[2]


def matieres(decalques):
    """Plastique moulé (grain, poussière, arêtes blanchies), métal, sérigraphie, verre de dalle."""
    for nom, rug, grain in (('cuit', .36, .10), ('uni', .3, .03)):
        m, t, p = arbre(nom)
        a = t.nodes.new('ShaderNodeVertexColor')
        a.layer_name = 'Col'
        i = t.nodes.new('ShaderNodeObjectInfo')
        k = melange(t, 'MULTIPLY', 1., a.outputs[0], i.outputs['Color'])
        g = t.nodes.new('ShaderNodeNewGeometry')
        k = melange(t, 'SCREEN', plage(t, g.outputs['Pointiness'], .52, .62, 0, .16), k, (.8, .75, .7, 1))
        k = melange(t, 'SCREEN', plage(t, bruit(t, 2.3, 6), .5, .8, 0, .05), k, (.9, .8, .65, 1))
        t.links.new(k, p.inputs['Base Color'])
        t.links.new(plage(t, bruit(t, 5, 8), .3, .75, rug - .08, rug + .16), p.inputs['Roughness'])
        b = t.nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = grain, .01
        t.links.new(bruit(t, 95, 2), b.inputs['Height'])
        t.links.new(b.outputs[0], p.inputs['Normal'])
        p.inputs['Coat Weight'].default_value = .12
        p.inputs['Coat Roughness'].default_value = .2
    m, t, p = arbre('metal')
    a = t.nodes.new('ShaderNodeVertexColor')
    a.layer_name = 'Col'
    t.links.new(a.outputs[0], p.inputs['Base Color'])
    p.inputs['Metallic'].default_value = 1
    t.links.new(plage(t, bruit(t, 14, 6), .3, .75, .16, .36), p.inputs['Roughness'])
    m, t, p = arbre('imprime')
    im = t.nodes.new('ShaderNodeTexImage')
    im.image = bpy.data.images.load(decalques)
    t.links.new(im.outputs[0], p.inputs['Base Color'])
    t.links.new(im.outputs[1], p.inputs['Alpha'])
    p.inputs['Roughness'].default_value = .45
    for nom in ('etiquette', 'dalle', 'voyant'):
        m, t, p = arbre(nom)
        p.inputs['Base Color'].default_value = (.7, .7, .7, 1) if nom == 'etiquette' else (.01, .01, .02, 1)
        p.inputs['Roughness'].default_value = .4 if nom == 'etiquette' else .06
    p.inputs['Emission Color'].default_value, p.inputs['Emission Strength'].default_value = (1, .02, .005, 1), 1.6


def etiquette(chemin, rug=.34):
    m, t, p = arbre('etiquette-' + chemin)
    im = t.nodes.new('ShaderNodeTexImage')
    im.image = bpy.data.images.load(chemin)
    t.links.new(im.outputs[0], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = rug
    p.inputs['Coat Weight'].default_value = .5
    p.inputs['Coat Roughness'].default_value = .18
    return m


# ---------- Console ----------
def console():
    S = 'console'
    ORIGINE[S] = (0, 0, 0)

    def coque(L, coul):
        return poser(S, anneaux([rond(-hx, hx, a, b, r, z, 6) for z, hx, a, b, r in L]), 'cuit', coul, vif=50)
    coque([(.10, 1.70, -1.06, .98, .14), (.115, 1.755, -1.115, 1.03, .17), (.15, 1.78, -1.14, 1.05, .18), (.46, 1.80, -1.16, 1.06, .18), (.472, 1.795, -1.155, 1.055, .18), (.478, 1.78, -1.14, 1.04, .17)], NUIT)
    coque([(.44, 1.765, -1.125, 1.03, .16), (.52, 1.765, -1.125, 1.03, .16)], NOIR)
    H = [(.50, 1.78, -1.14, 1.04, .17), (.506, 1.795, -1.155, 1.055, .18), (.52, 1.80, -1.16, 1.06, .18), (.60, 1.795, -1.155, 1.058, .18),
         (.625, 1.792, -1.135, 1.055, .18), (.645, 1.788, -1.09, 1.053, .18), (.86, 1.74, -.44, 1.03, .17), (.882, 1.725, -.38, 1.015, .16), (.895, 1.70, -.33, .99, .14), (.90, 1.665, -.28, .955, .11)]
    coque(H, INDIGO)
    for x in (-1.4, 1.4):
        for y in (-.85, .78):
            poser(S, tour([(.12, 0), (.13, .02), (.13, .11)], 18), 'uni', NOIR, T(x, y, 0))
    # Puits à cartouche : un col épais, une lèvre jaune, un fond noir
    poser(S, pave(1.0, .40, .13, [(0, .89)] + [(d, z) for d, z in conge(.045, 1.09)] + [(.20, 1.09)], 6, (False, False)), 'cuit', VIOLET, T(0, .12, 0))
    poser(S, anneaux([rond(-hx, hx, -hy, hy, r, z, 6) for hx, hy, r, z in ((.80, .20, .06, 1.088), (.80, .20, .06, 1.102), (.785, .185, .05, 1.112), (.755, .172, .04, 1.112), (.742, .165, .04, 1.10), (.742, .165, .04, .99))], (False, False)), 'uni', JAUNE, T(0, .12, 0))
    poser(S, anneaux([rond(-hx, hx, -hy, hy, .04, z, 6) for hx, hy, z in ((.745, .167, .995), (.745, .167, .905))], (False, True)), 'uni', '#030206', T(0, .12, 0))
    for sx in (-1, 1):
        poser(S, tour([(.0, 0), (.055, 0), (.055, .012), (.0, .016)], 14), 'uni', NUIT, T(sx * .905, .12, 1.088))
        vis(S, T(sx * .905, .12, 1.09), .036)
    # Ouïes d'aération : un bac noir et des lames
    poser(S, pave(1.60, .155, .05, [(0, .895), (0, .915), (.015, .922), (.03, .915), (.03, .90)], 4), 'cuit', NOIR, T(0, .765, 0))
    for i in range(5):
        poser(S, strie(1.55, .0165, .014, -.045), 'cuit', INDIGO, T(0, .645 + i * .06, .941))
    for sx in (-1, 1):  # ouïes de côté
        for i in range(7):
            poser(S, strie(.15, .026, .020), 'cuit', '#2c2150', T(sx * 1.782, .0 + i * .11, .30) @ Ry(sx * 90))
    # Prises des manettes
    for x in (-1.22, -.52):
        M = T(x, -1.155, .295) @ FACE
        poser(S, pave(.27, .115, .10, [(-.03, -.01), (-.03, .008)] + [(-.03 + d, z) for d, z in conge(.014, .022, n=2)] + [(-.004, .022), (.004, .014), (.006, -.0)], 6, (False, False)), 'cuit', VIOLET, M)
        poser(S, pave(.27, .115, .10, [(.0, .0), (.0, .001)], 6), 'uni', '#030206', M)
        poser(S, pave(.20, .055, .05, [(0, 0), (0, .012), (.008, .016)], 4), 'uni', '#1d1732', M)
        for i in range(7):
            poser(S, tour([(.013, .0), (.013, .021), (.004, .026)], 6), 'metal', OR, M @ T(-.13 + (i % 4) * .087 + (.043 if i > 3 else 0), .022 if i < 4 else -.022, 0))
    # Bande arc-en-ciel sérigraphiée : elle monte la façade, tourne sur la pente et file au bord droit
    prof = [(-1.1405, .15), (-1.1605, .46), None, (-1.1605, .52), (-1.1555, .60), (-1.1355, .625), (-1.0905, .645), (-.4405, .86), (-.3805, .882), (-.3305, .895), (-.2805, .9)]
    seg, s = [], 0
    for a, b in zip(prof, prof[1:]):
        if a and b:
            l = hypot(b[0] - a[0], b[1] - a[1])
            seg.append((s, s + l, a, b))
            s += l
        else:
            s += .03

    def sur(x, s, h=.0022):
        for s0, s1, a, b in seg:
            if s0 - 1e-3 <= s <= s1 + 1e-3:
                f = (s - s0) / (s1 - s0)
                n = Vector((0, a[1] - b[1], b[0] - a[0])).normalized()  # vers le dehors
                return Vector((x, a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)) + n * h
    larg, x0, sv = .082, .28, .98
    for i, c in enumerate(BANDES):
        P = []
        for d in (i * larg + .004, (i + 1) * larg - .004):  # deux bords de la bande
            x, coude = x0 + d, sv - d * .5
            fin = 1.745
            pas = sorted({round(q, 4) for s0, s1, _, _ in seg for q in np.linspace(s0, s1, 2) if q < coude} | {coude})
            P.append([(x, q) for q in pas] + [(x + (fin - x) * f, coude) for f in (.5, 1)])
        n = min(map(len, P))
        A, B = P[0], P[1]
        # Les deux bords partagent les mêmes hauteurs sous le coude le plus bas
        bas = [q for _, q in B if q < B[-1][1] - 1e-6]
        A = [(A[0][0], q) for q in bas] + [(A[0][0], A[-1][1]), ((A[0][0] + 1.745) / 2, A[-1][1]), (1.745, A[-1][1])]
        B = [(B[0][0], q) for q in bas] + [(B[0][0], B[-1][1]), ((B[0][0] + 1.745) / 2, B[-1][1]), (1.745, B[-1][1])]
        v, f = [], []
        for (xa, sa), (xb, sb) in zip(A, B):
            v += [sur(xa, sa), sur(xb, sb)]
        for j in range(len(A) - 1):
            if abs(A[j][1] - A[j + 1][1]) < 1e-6 or not (seg[0][1] - 1e-3 < A[j][1] < seg[1][0] - 1e-3):
                f.append((2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2))
        m = bpy.data.meshes.new('m')
        m.from_pydata([tuple(p) for p in v], [], f)
        m.validate()
        poser(S, m, 'uni', c)
    # Sérigraphie et autocollant
    pente = T(0, -.765, .7535) @ Rx(18.27)
    poser(S, carre(.42, .14, D('souffler')), 'imprime', M=pente @ T(-.55, .02, .0025) @ Rz(-4))
    poser(S, carre(.2, .05, D('marche')), 'imprime', M=T(-1.35, -.235, .9025))
    poser(S, carre(.2, .05, D('ejecter')), 'imprime', M=T(1.35, -.235, .9025))
    for x, k in ((-1.22, 'un'), (-.52, 'deux')):
        poser(S, carre(.05, .05, D(k)), 'imprime', M=T(x + .36, -1.1535, .33) @ FACE)
    # Logements des boutons
    for x in (-1.35, 1.35):
        poser(S, pave(.25, .31, .07, [(0, .89), (0, .912), (.012, .918), (.03, .918), (.034, .905)], 5), 'cuit', NOIR, T(x, .14, 0))
    vis(S, T(-1.62, .5, .898)), vis(S, T(1.62, .5, .898))
    ORIGINE['bouton-marche'] = (-1.35, .14, .93)
    M = T(-1.35, .14, .93)
    poser('bouton-marche', pave(.205, .265, .05, [(0, -.03)] + conge(.03, .075), 5), 'uni', JAUNE, M)
    for i in range(5):
        poser('bouton-marche', strie(.15, .012, .017), 'uni', '#e8a600', M @ T(0, -.1 + i * .05, .075))
    ORIGINE['bouton-ejecter'] = (1.35, .14, .93)
    M = T(1.35, .14, .93)
    poser('bouton-ejecter', pave(.205, .265, .05, [(0, -.03)] + conge(.03, .075), 5), 'uni', ROUGE, M)
    poser('bouton-ejecter', carre(.12, .12, D('fleche')), 'imprime', M=M @ T(0, 0, .0765))
    # Voyant, sur la pente
    M = pente @ T(-1.35, .0, 0)
    poser(S, tour([(.085, -.01), (.085, .012), (.076, .022), (.058, .022), (.052, .008)], 22), 'metal', ACIER, M)
    ORIGINE['voyant'] = tuple(M.translation)
    poser('voyant', tour([(.052, -.005), (.052, .012), (.044, .032), (.026, .045), (.0, .05)], 20), 'voyant', ROUGE, M)
    # Trappe : un volet articulé à l'arrière du puits
    ORIGINE['trappe'] = (0, .282, 1.082)
    poser('trappe', pave(.735, .158, .03, [(0, -.018), (0, -.006), (.006, 0)], 4), 'cuit', '#241a45', T(0, .12, 1.082))
    for i in range(3):
        poser('trappe', strie(.62, .008, .008), 'cuit', '#241a45', T(0, .06 + i * .06, 1.082))
    # Câble : la gaine sort au dos
    poser(S, tour([(.09, 0), (.09, .06), (.06, .09), (.055, .3), (.045, .32)], 14), 'uni', NOIR, T(-1.0, 1.05, .28) @ Rx(-90))
    poser(S, tube([(-1.0, 1.3, .28), (-1.0, 1.55, .2), (-1.1, 1.85, .05), (-1.4, 2.1, .04)], .04, 8, 5), 'uni', NOIR)


# ---------- Téléviseur : l'origine est au sol, sous le centre de la dalle ----------
DALLE = (0, -.12, 1.52)


def tele():
    S = 'tele'
    ORIGINE[S] = (0, 0, 0)
    M = T(.45, 0, 1.50) @ FACE
    r = lambda hx, hy, rr, w: rond(-hx, hx, -hy, hy, rr, w, 7)
    poser(S, anneaux([r(*a) for a in ((1.0, .72, .2, -2.10), (1.06, .78, .24, -2.09), (1.1, .82, .26, -2.04), (1.18, .88, .28, -1.7), (1.58, 1.06, .34, -1.22), (1.70, 1.12, .34, -1.10), (1.93, 1.27, .26, -.95), (1.97, 1.30, .24, -.88), (2.0, 1.325, .22, -.05), (1.985, 1.31, .21, -.035))]), 'cuit', INDIGO, M, vif=60)
    # Cadre avant, vernis, avec sa rigole
    poser(S, anneaux([r(*a) for a in ((1.97, 1.295, .2, -.05), (1.97, 1.295, .2, -.012), (2.02, 1.345, .24, -.01), (2.045, 1.37, .25, .015), (2.05, 1.375, .25, .05), (2.05, 1.375, .25, .10), (2.035, 1.36, .24, .135), (2.0, 1.325, .22, .15), (1.95, 1.275, .19, .15), (1.93, 1.255, .175, .143), (1.92, 1.245, .17, .10))], (False, True)), 'cuit', VIOLET, M, vif=50)
    # Masque noir autour de la dalle
    E = T(0, 0, 1.52) @ FACE
    poser(S, anneaux([r(*a) for a in ((1.44, 1.13, .2, .095), (1.44, 1.13, .2, .135), (1.425, 1.115, .19, .15), (1.40, 1.09, .18, .152), (1.36, 1.05, .2, .14), (1.295, .975, .2, .075), (1.285, .965, .2, .04))], (False, False)), 'uni', '#0b0815', E, vif=50)
    ORIGINE['dalle'] = DALLE
    poser('dalle', carre(1.30, .98, grille=(20, 16), bombe=.12, z=.104), 'dalle', NOIR, E)
    # Colonne de réglages
    K = T(1.92, 0, 0) @ FACE
    for v, a in ((2.36, 35), (1.70, -50)):
        poser(S, carre(.36, .36, D('cadran')), 'imprime', M=K @ T(0, v, .102))
        B = K @ T(0, v, .10) @ Rz(a)
        poser(S, tour([(.235, 0), (.235, .02), (.225, .03), (.2, .034)], 32), 'uni', NOIR, B)
        poser(S, anneaux([[((.185 + (.012 if j % 2 else 0) - d) * cos(2 * pi * j / 40), (.185 + (.012 if j % 2 else 0) - d) * sin(2 * pi * j / 40), z) for j in range(40)] for d, z in ((0, .03), (0, .13), (.012, .145), (.03, .15))]), 'uni', IVOIRE, B, vif=25)
        poser(S, tour([(.15, .15), (.14, .158), (.0, .158)], 28), 'metal', ACIER, B)
        poser(S, boite(.028, .15, .03), 'uni', ROUGE, B @ T(0, .1, .152), bev=.005, seg=1)
    poser(S, pave(.33, .36, .06, [(0, .098), (0, .112), (.012, .118), (.026, .112), (.03, .102)], 5), 'cuit', NOIR, K @ T(0, .80, 0))
    for i in range(9):
        poser(S, strie(.295, .0195, .014, -.02), 'cuit', INDIGO, K @ T(0, .515 + i * .071, .121))
    poser(S, tour([(.034, .1), (.034, .115), (.024, .13), (.0, .134)], 14), 'uni', VERT, K @ T(-.24, 1.27, 0))
    poser(S, carre(.27, .075, D('bandes')), 'imprime', M=K @ T(.09, 1.27, .102))
    # Pieds, poignée, antenne
    for x in (-1.1, 2.0):
        for y in (.2, 1.0):
            poser(S, tour([(.10, 0), (.12, .02), (.14, .2)], 16), 'uni', NOIR, T(x, y, 0))
    poser('antenne', pave(.34, .22, .16, [(0, 0)] + conge(.05, .13, n=4) + [(.13, .16)], 6), 'uni', NOIR, T(.35, .45, 2.82))
    ORIGINE['antenne'] = (.35, .45, 2.82)
    for sx, a in ((-1, -34), (1, 27)):
        B = T(.35 + sx * .15, .45, 2.95) @ Ry(a)
        poser('antenne', tour([(.0, -.05), (.055, -.03), (.06, .02), (.04, .06)], 14), 'metal', ACIER, B)
        poser('antenne', tour([(.026, 0), (.026, .62), (.02, .625), (.02, 1.2), (.014, 1.205), (.014, 1.75), (.034, 1.76), (.036, 1.79), (.0, 1.82)], 12), 'metal', ACIER, B)


# ---------- Cartouche : l'origine est au bas des contacts, au milieu ----------
ETIQUETTE = (1.008, .882)  # 8:7


def contacts(noeud, hx, n):
    poser(noeud, boite(hx * 2, .034, .30), 'uni', '#0c6b4c', T(0, 0, .15), bev=.004, seg=1)
    for sy in (-1, 1):
        for i in range(n):
            poser(noeud, boite(hx * 2 / n * .62, .004, .135), 'metal', OR, T(-hx + (i + .5) * hx * 2 / n, sy * .0185, .078))


def cartouche():
    S = 'cartouche'
    B = '#ffffff'
    for n in (S, 'cartouche-etiquette', 'cartouche-dos', 'cartouche-contacts'):
        ORIGINE[n] = (0, 0, 0)
    ev, eh = ETIQUETTE[1] / 2 + .012, ETIQUETTE[0] / 2 + .012
    A = T(0, 0, .755) @ FACE
    hx, hy, e = .66, .515, .135
    flanc = lambda s, a, b: [(d, s * z) for d, z in [(.014, 0), (.014, .004), (0, .012)] + conge(.032, e, n=4)]
    L = [rond(-hx + d, hx - d, -hy + d, hy - d, .09 - d, z, 6) for d, z in flanc(1, 0, 0)]
    poser(S, anneaux(L + [rond(-a, a, -b, b, rr, z, 6) for a, b, rr, z in ((eh + .006, ev + .006, .035, e), (eh, ev, .03, e - .004), (eh, ev, .03, e - .014))]), 'cuit', B, A, vif=50)
    dh, dv = .44, .275  # étiquette du dos, 8:5
    L = [rond(-hx + d, hx - d, -hy + d, hy - d, .09 - d, z, 6) for d, z in flanc(-1, 0, 0)]
    poser(S, anneaux(L), 'cuit', B, A, vif=50)
    # Col, plus étroit
    poser(S, pave(.565, .108, .03, [(.008, .115), (0, .125), (0, .28)], 4), 'cuit', B)
    # Prises de doigts : stries de face, dos et tranche
    for sx in (-1, 1):
        for i in range(9):
            z = .40 + i * .088
            poser(S, strie(.040, .016, .016), 'cuit', B, T(sx * (hx - .072), -e, z) @ FACE)
            poser(S, strie(.09, .018, .014, -.01), 'cuit', B, T(sx * hx, 0, z) @ Ry(sx * 90) @ Rz(90))
    for i in range(3):
        poser(S, strie(.26, .010, .012), 'cuit', B, T(0, -.05 + i * .05, 1.27))
    # Dos : deux vis, et des nervures
    N = T(0, 0, .755) @ Rz(180) @ FACE
    for sx in (-1, 1):
        poser(S, tour([(.075, -.004), (.075, .006), (.066, .01), (.056, .006), (.054, .0)], 18), 'cuit', B, N @ T(sx * .535, -.33, e))
        vis('cartouche-contacts', N @ T(sx * .535, -.33, e - .008), .046)
    for i in range(3):
        poser(S, strie(.36, .012, .012), 'cuit', B, N @ T(0, -.44 + i * .04, e))
    poser('cartouche-etiquette', carre(ETIQUETTE[0] / 2, ETIQUETTE[1] / 2, z=e - .009), 'etiquette', M=A)
    poser('cartouche-dos', carre(dh, dv, z=e + .002), 'etiquette', M=N @ T(0, .12, 0))
    contacts('cartouche-contacts', .5, 13)


# ---------- Adaptateur « garde-fou » : se branche comme une cartouche, en reçoit une ----------
BANDEAU, SIEGE = (1.12, .28), .565  # étiquette 4:1 ; hauteur où la cartouche s'assoit


def adaptateur():
    S = 'adaptateur'
    for n in (S, 'adaptateur-etiquette', 'adaptateur-contacts', 'adaptateur-voyant'):
        ORIGINE[n] = (0, 0, 0)
    hx, hy, h = .82, .24, .80
    poser(S, pave(.565, .108, .03, [(.008, .115), (0, .125), (0, .28)], 4), 'cuit', NOIR)
    poser(S, pave(hx, hy, .09, conge(.03, .255, -1, 3) + [(0, .30), (0, .315), (.008, .318), (.008, .328), (0, .331)] + conge(.04, h) + [(.075, h)], 6, (True, False)), 'cuit', JAUNE, vif=50)
    poser(S, anneaux([rond(-a, a, -b, b, .05, z, 6) for a, b, z in ((.752, .172, h - .002), (.752, .172, h + .012), (.735, .155, h + .016), (.70, .148, h + .01), (.695, .145, h - .06), (.695, .145, h - .18))], (False, True)), 'uni', NOIR)
    M = T(0, -hy, .535) @ FACE
    poser(S, pave(BANDEAU[0] / 2 + .03, BANDEAU[1] / 2 + .03, .04, [(0, -.004), (0, .006), (.008, .012), (.02, .012), (.026, .004)], 4, (False, False)), 'cuit', NOIR, M)
    poser('adaptateur-etiquette', carre(BANDEAU[0] / 2, BANDEAU[1] / 2, z=.004), 'etiquette', M=M)
    for sx in (-1, 1):
        vis('adaptateur-contacts', M @ T(sx * .68, -.11, -.004), .034)
        poser('adaptateur-contacts', tour([(.056, -.01), (.056, .012), (.05, .02), (.04, .02), (.036, .01)], 18), 'metal', ACIER, M @ T(sx * .68, .08, 0))
        poser('adaptateur-voyant', tour([(.037, 0), (.037, .014), (.028, .03), (.0, .038)], 16), 'voyant', ROUGE, M @ T(sx * .68, .08, 0))
        for i in range(5):
            poser(S, strie(.12, .017, .015), 'cuit', NOIR, T(sx * hx, 0, .40 + i * .07) @ Ry(sx * 90) @ Rz(90))
    contacts('adaptateur-contacts', .5, 13)


# ---------- Manette à deux touches : l'accord ou le refus, rien d'autre ----------
def manette():
    S = 'manette'
    ORIGINE[S] = (0, 0, 0)
    poser(S, pave(.92, .44, .20, conge(.05, 0, -1, 3) + [(0, .115), (.008, .118), (.008, .128), (0, .131)] + conge(.06, .24), 7), 'cuit', INDIGO, vif=50)
    poser(S, pave(.80, .33, .13, [(0, .238), (0, .246), (.008, .25)], 6), 'cuit', NUIT)
    for i, c in enumerate(BANDES):
        poser(S, carre(.0155, .33), 'uni', c, T(-.0775 + i * .031, 0, .2515))
    for sx, n, c, k in ((-1, 'bouton-oui', VERT, 'oui'), (1, 'bouton-non', ROUGE, 'non')):
        M = T(sx * .44, .0, .25)
        ORIGINE[n] = tuple(M.translation)
        poser(S, tour([(.265, 0), (.265, .012), (.25, .022), (.232, .022), (.226, .004)], 32), 'uni', NOIR, M)
        poser(n, tour([(.215, -.02), (.215, .06), (.205, .082), (.18, .092), (.10, .087), (.0, .085)], 32), 'uni', c, M)
        poser(n, carre(.165, .09, D(k)), 'imprime', M=M @ T(0, 0, .0945))
    poser(S, tour([(.06, 0), (.062, .04), (.045, .06), (.04, .2), (.032, .21)], 14), 'uni', NOIR, T(0, .43, .125) @ Rx(-90))


def D(nom):
    """Cadre d'un décalque dans la planche, en UV Blender."""
    return CADRES[nom]


CADRES = {}


def tout(decalques, cadres):
    CADRES.update({k: tuple(v) for k, v in json.load(open(cadres)).items()})
    matieres(decalques)
    console(), tele(), cartouche(), adaptateur(), manette()


# ---------- Exemplaires pour les décors ----------
def fondre(noeuds):
    """Une seule pièce par nœud et par matière. Rend {(nœud, matière): objet}."""
    F = {}
    for n in noeuds:
        lots = {}
        for o in PIECES[n]:
            lots.setdefault(o['mat'], []).append(o)
        for m, L in sorted(lots.items()):
            bpy.ops.object.select_all(action='DESELECT')
            for o in L:
                o.select_set(True)
            C.view_layer.objects.active = L[0]
            if len(L) > 1:
                bpy.ops.object.join()
            L[0].name = f'{n}-{m}'
            F[n, m] = L[0]
    return F


def exemplaire(F, noeuds, M, teinte=None, matieres=None):
    """Copie liée d'un groupe de nœuds, posée par la matrice M. matieres : {matière: autre matière}."""
    L = []
    for (n, m), o in F.items():
        if n in noeuds:
            c = o.copy()
            c['mat'] = m
            C.collection.objects.link(c)
            c.matrix_world = M
            c.hide_render = False
            if teinte and n == 'cartouche':
                c.color = lin(teinte)
            r = (matieres or {}).get(n)
            if r:
                c.material_slots[0].link = 'OBJECT'
                c.material_slots[0].material = r
            L.append(c)
    return L
