"""Hivezo en plâtre : le couloir du donjon, l'hydre, le crapaud, le sphinx, le chevalier, les torches.

Blender -b -P hivezo.py -- <pièces> <dossier des passes> [apercu]

Le décor en couleurs est une image, pas un rendu. La scène est donc rebâtie dessous : la caméra vient des joints du sol,
l'architecture est relevée au point près, et les créatures arrivent déjà posées et pliées sur l'image par `hivezo_calage.py`,
qui remplit le dossier des pièces.
Unités : la caméra est à 3,2 du sol. x à droite, y vers le fond, z en haut.
"""
import math, os, random, sys
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import platre

PIECES, SORTIE, *PLUS = sys.argv[sys.argv.index('--') + 1:]
FOCALE, CX, CY, HORIZON, HAUTEUR = 3853.3, 960., 437.6, -645.9, 3.2
PENTE = math.atan((CY - HORIZON) / FOCALE)
R = random.Random(4)


# ─── De l'image à la scène ───────────────────────────────────────────────────

OEIL = V((0, 0, HAUTEUR)); TOUR = Matrix.Rotation(math.pi / 2 - PENTE, 3, 'X')
rayon = lambda u, v: TOUR @ V(((u - CX) / FOCALE, (CY - v) / FOCALE, -1))


def a_hauteur(u, v, z=0):
    d = rayon(u, v); return OEIL + d * ((z - HAUTEUR) / d.z)


def a_fond(u, v, y):
    d = rayon(u, v); return OEIL + d * (y / d.y)


# ─── Pierres ─────────────────────────────────────────────────────────────────

def pierre(nom, taille=3.0, force=.012, image=None):
    """Pierre usée : un relief de bruit, et au besoin les sillons lus sur l'image, projetés depuis la caméra."""
    m = bpy.data.materials.new(nom); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; neuf, lien = nt.nodes.new, nt.links.new
    if force:
        c, n, r = neuf('ShaderNodeNewGeometry'), neuf('ShaderNodeTexNoise'), neuf('ShaderNodeBump')
        n.inputs['Scale'].default_value = taille; n.inputs['Detail'].default_value = 5; n.inputs['Roughness'].default_value = .55
        r.inputs['Strength'].default_value = 1; r.inputs['Distance'].default_value = force
        lien(c.outputs['Position'], n.inputs['Vector']); lien(n.outputs[0], r.inputs['Height']); lien(r.outputs[0], b.inputs['Normal'])
    if image:
        i, c = neuf('ShaderNodeTexImage'), neuf('ShaderNodeTexCoord'); i.image = bpy.data.images.load(f'{PIECES}/{image}.png'); i.image.colorspace_settings.name = 'Non-Color'
        i.extension = 'EXTEND'; i.interpolation = 'Cubic'; lien(c.outputs['Window'], i.inputs['Vector']); lien(i.outputs['Color'], b.inputs['Base Color'])
    return m


def objet(nom, bm, mat, chanfrein=0, lisse=False, segments=3):
    me = bpy.data.meshes.new(nom); bm.normal_update(); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    o = bpy.data.objects.new(nom, me); bpy.context.scene.collection.objects.link(o)
    if chanfrein:
        b = o.modifiers.new('usure', 'BEVEL'); b.width = chanfrein; b.segments = segments; b.limit_method = 'ANGLE'; b.angle_limit = .5
    if lisse or chanfrein:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        if not lisse: b.harden_normals = True
    return o


def bloc(nom, mat, x0, x1, y0, y1, z0, z1, chanfrein=.012, bouge=0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = V(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0), (z0 + z1) / 2 + v.co.z * (z1 - z0) + R.uniform(-bouge, bouge)))
    return objet(nom, bm, mat, min(chanfrein, abs(x1 - x0) / 3, abs(y1 - y0) / 3, abs(z1 - z0) / 3))


def prisme(nom, mat, plan, z0, z1, chanfrein=.012, evase=0):
    """Un plan au sol extrudé ; `evase` élargit le pied."""
    bm = bmesh.new(); c = sum((V(p) for p in plan), V((0, 0))) / len(plan)
    bas = [bm.verts.new(((V(p) - c) * (1 + evase) + c).to_3d() + V((0, 0, z0))) for p in plan]; haut = [bm.verts.new((p[0], p[1], z1)) for p in plan]; n = len(plan)
    bm.faces.new(haut); bm.faces.new(bas[::-1])
    for i in range(n): bm.faces.new((bas[i], bas[(i + 1) % n], haut[(i + 1) % n], haut[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return objet(nom, bm, mat, chanfrein)


def tour(nom, mat, centre, profil, n=96, bosse=0):
    """Une pièce tournée : profil (rayon, hauteur) de bas en haut."""
    bm = bmesh.new(); an = []
    for r, z in profil: an.append([bm.verts.new((centre.x + (r + bosse * r * math.sin(3 * a + z * 40)) * math.cos(a), centre.y + r * math.sin(a), centre.z + z)) for a in (2 * math.pi * i / n for i in range(n))])
    for a, b in zip(an, an[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(an[0][::-1]); bm.faces.new(an[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return objet(nom, bm, mat, .004, segments=2)


# ─── Le couloir ──────────────────────────────────────────────────────────────

def sol(m):
    """Les dalles du décor, rang par rang : les joints sont relevés sur l'image redressée, puis le rythme continue."""
    rangs = [6.4, 7.18, 7.90, 8.605, 9.325, 9.985, 10.67, 11.36, 12.05, 12.74, 13.43, 14.12, 14.81, 15.5]
    pair, impair = (-.76, .09, .75), (-.40, .50)
    for k, (a, b) in enumerate(zip(rangs, rangs[1:])):
        x = [-1.30, *(impair if k % 2 == 0 else pair), 1.275]
        for g, d in [(-2.3, -1.30), *zip(x, x[1:]), (1.275, 2.3)]:
            u = R.uniform(-.006, .006); bloc('dalle', m, g + .011, d - .011, a + .011, b - .011, -.3, u, .016, .003)
    me = bmesh.new(); bmesh.ops.create_grid(me, x_segments=1, y_segments=1, size=12); o = objet('lit', me, m); o.location = (0, 12, -.035)


def pique(nom, m, pied, pointe, r=.062):
    """Une pointe de fer forgé à quatre pans, un peu ventrue."""
    bm = bmesh.new(); axe = pointe - pied; an = []; t0 = R.uniform(-.12, .12)
    for t, k in ((0, 1), (.22, .95), (.5, .66), (.8, .30), (.985, .075), (1, .02)):
        c = pied + axe * t; an.append([bm.verts.new(c + V((math.cos(a) * r * k * 1.25, math.sin(a) * r * k, 0))) for a in (math.pi / 4 + t0 + math.pi / 2 * i for i in range(4))])
    for a, b in zip(an, an[1:]):
        for i in range(4): bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))
    bm.faces.new(an[0][::-1]); bm.faces.new(an[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return objet(nom, bm, m, .007)


def pilier(nom, s, m, y=7.40, x=1.39, joints=(1.30, 2.02), haut=3.4):
    """Un pilier à pans coupés sur son socle. s = 1 à droite, -1 à gauche ; x est le bord du socle, y son avant."""
    p = lambda *q: [(s * (x + a), y + b) for a, b in q]
    prisme(f'{nom} socle', m, p((0, 0), (.72, 0), (.72, 1.1), (0, .54)), -.02, .236, .022)
    base = p((.085, .56), (.085, .43), (.195, .335), (.58, .335), (.58, 1.1), (.085, 1.1)); prisme(f'{nom} tore', m, base, .23, .315, .034)
    fut = p((.115, .66), (.115, .49), (.215, .42), (.50, .42), (.50, 1.0), (.115, 1.0)); z = .30
    for a in (*joints, haut):
        prisme(f'{nom} assise', m, fut, z, a - .008, .016); z = a + .004
    prisme(f'{nom} coeur', m, [(V(q) - V(fut[3])) * .97 + V(fut[3]) for q in fut], .25, haut - .05, 0)


def torche(nom, s, m, cu, cv, demi, y, plaque, fl):
    """La coupe, sa plaque, son bras et la flamme. (cu, cv) : centre de l'ouverture dans l'image, demi : sa demi-largeur."""
    c = a_fond(cu, cv, y); r = demi / FOCALE * (c - OEIL).dot(TOUR @ V((0, 0, -1)))
    tour(f'{nom} coupe', m, c, [(.02, -.98 * r), (.20 * r, -.96 * r), (.30 * r, -.86 * r), (.34 * r, -.74 * r), (.62 * r, -.60 * r), (.72 * r, -.46 * r), (.90 * r, -.36 * r), (.985 * r, -.06 * r), (.99 * r, 0), (.93 * r, .015 * r), (.80 * r, -.05 * r), (.62 * r, -.13 * r), (.30 * r, -.15 * r), (.02, -.15 * r)])
    u0, v0, u1, v1 = plaque; a, b = a_fond(u0, v0, y + .02), a_fond(u1, v1, y + .02)
    bloc(f'{nom} plaque', m, min(a.x, b.x), max(a.x, b.x), y + .02, y + .19, min(a.z, b.z), max(a.z, b.z), .012)
    # le bras part du pied de la plaque et porte la coupe
    p, q = V(((a.x + b.x) / 2, y + .09, b.z + .20 * abs(a.z - b.z))), c + V((0, .02, -.80 * r)); d = q - p; bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    o = objet(f'{nom} bras', bm, m, .01); o.scale = (.075, .075, d.length); o.location = (p + q) / 2; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    flamme(f'{nom} flamme', m, *fl, y - .01)


def gonfler(g, tours=2600):
    """La forme d'une toile tendue sur le contour puis gonflée : ronde partout, sans arête au milieu."""
    u = np.zeros(g.shape, np.float32)
    for _ in range(tours): u[1:-1, 1:-1] = (u[:-2, 1:-1] + u[2:, 1:-1] + u[1:-1, :-2] + u[1:-1, 2:] + .02) / 4; u *= g
    return np.sqrt(u / u.max())


def langues(g, f):
    """Trois flammes l'une sur l'autre : la silhouette de l'image, puis deux fois la même, plus petite, qui penche autrement."""
    h, l = g.shape; Y, X = np.mgrid[:h, :l].astype(np.float32); bas = np.nonzero(g.any(1))[0].max(); cx = np.nonzero(g[bas - 30 * f:bas].any(0))[0].mean(); ht = 17 * gonfler(g)
    for k, haut, penche, monte in ((.66, 11, 9, 5), (.38, 8, -5, 10)):
        t = np.clip((bas - Y) / (h * k), 0, 1); y = bas - (bas - monte * f - Y) / k; x = cx + (X - cx - penche * f * np.sin(3 * t) * t) / k
        i, j = np.clip(y.round().astype(int), 0, h - 1), np.clip(x.round().astype(int), 0, l - 1); q = g[i, j] & (y < h) & (y >= 0) & (x >= 0) & (x < l) & g; ht += haut * gonfler(q) * np.clip((bas + 2 - Y) / (14 * f), 0, 1)
    for _ in range(5): ht = (ht + np.roll(ht, 1, 0) + np.roll(ht, -1, 0) + np.roll(ht, 1, 1) + np.roll(ht, -1, 1)) / 5
    return ht * g


def flamme(nom, m, fichier, x0, y0, y):
    """Une flamme de plâtre à la silhouette exacte de l'image."""
    im = bpy.data.images.load(f'{PIECES}/{fichier}.png'); l, h = im.size; g = np.array(im.pixels[:], np.float32).reshape(h, l, -1)[::-1, :, 0]
    f = 2; g = np.pad(np.repeat(np.repeat(g, f, 0), f, 1), 6)
    for _ in range(6): g = (g + np.roll(g, 1, 0) + np.roll(g, -1, 0) + np.roll(g, 1, 1) + np.roll(g, -1, 1)) / 5
    g = g > .5; ht = langues(g, f) * f; ech = (a_fond(x0 + 1, y0, y) - a_fond(x0, y0, y)).length / f; bm = bmesh.new(); S = {}
    for cote in (1, -1):
        for a, b in zip(*np.nonzero(g)): S[cote, a, b] = bm.verts.new(a_fond(x0 + (b - 6) / f, y0 + (a - 6) / f, y) - V((0, cote * ht[a, b] * ech, 0)))
        for a, b in zip(*np.nonzero(g[:-1, :-1] & g[1:, :-1] & g[:-1, 1:] & g[1:, 1:])):
            q = [S[cote, a, b], S[cote, a + 1, b], S[cote, a + 1, b + 1], S[cote, a, b + 1]]; bm.faces.new(q if cote > 0 else q[::-1])
    objet(nom, bm, m, lisse=True)


def mur(nom, s, m, x, y0, y1, assises, longueurs=(.9, 1.3), ep=.5):
    """Une paroi d'assises irrégulières, face au couloir en x."""
    for k, (a, b) in enumerate(zip(assises, assises[1:])):
        y = y0 - (R.random() * .6 if k % 2 else 0)
        while y < y1:
            d = R.uniform(*longueurs); q = sorted((s * (x + R.uniform(-.008, .008)), s * (x + ep))); bloc(nom, m, *q, max(y, y0) + .008, min(y + d, y1) - .008, a + .008, b - .008, .016); y += d


def couloir(m, lisse):
    sol(m)
    for s, c in ((1, 'droite'), (-1, 'gauche')):
        pilier(f'{c} pilier', s, m, joints=(1.32, 2.6) if s > 0 else (1.27, 1.92))
        pilier(f'{c} pilier loin', s, m, y=11.05, x=1.27, joints=(1.1,))
        # paroi proche, qui s'évase, puis paroi du couloir et son soubassement
        mur(f'{c} mur proche', s, m, 1.90, 5.4, 7.95, (.20, .62, 1.18, 1.86, 2.6, 3.4)); bloc(f'{c} plinthe', m, *sorted((s * 1.715, s * 2.4)), 5.2, 7.42, -.05, .22, .02)
        mur(f'{c} mur', s, m, 1.66, 8.45, 11.2, (.0, .62, 1.2, 1.9, 2.6)); bloc(f'{c} soubassement', m, *sorted((s * 1.60, s * 2.2)), 8.4, 11.2, -.05, .50, .02)
        mur(f'{c} mur loin', s, m, 1.50, 11.6, 16, (.0, .7, 1.4, 2.1, 2.9))
    for u, v, tu, tv, r in ((1669, 985, 1682, 692, .062), (1728, 995, 1745, 694, .060), (1778, 1000, 1810, 703, .060), (1833, 900, 1862, 758, .044)):
        p = a_hauteur(u, v, 0 if v > 930 else .22) + V((0, .06, 0)); pique('droite pique', lisse, p, a_fond(tu, tv, p.y + .03), r)
    for u, v, tu, tv, r in ((132, 985, 107, 696, .055), (185, 985, 173, 700, .055), (248, 982, 240, 706, .064), (142, 1040, 155, 813, .036), (168, 1028, 163, 803, .034), (78, 895, 62, 787, .034), (100, 1052, 144, 976, .045)):
        p = a_hauteur(u, v, 0 if v > 930 else .22) + V((0, .06, 0)); pique('gauche pique', lisse, p, a_fond(tu, tv, p.y + .03), r)
    # Les pointes du deuxième pilier, floues dans le décor
    for s in (1, -1):
        for k in range(4): x = s * (1.34 + .085 * k); pique('pique loin', lisse, V((x, 11.0, 0)), V((x + s * .01, 11.03, .47 - .05 * (k % 2))), .05)
    # Les losanges au front des piliers
    for s, u, v in ((1, 1812, 75), (-1, 107, 72)):
        y = 7.81; p = a_fond(u, v, y); bm = bmesh.new(); f = [(0, 0), (.115, .26), (0, .52), (-.115, .26)]
        for y_, dedans in ((y - .045, 0),):
            ext, inn = [bm.verts.new((p.x + a, y_, p.z + b)) for a, b in f], [bm.verts.new((p.x + a * .62, y_, p.z + .26 + (b - .26) * .62)) for a, b in f]
            fe, fi = [bm.verts.new((v_.co.x, y + .02, v_.co.z)) for v_ in ext], [bm.verts.new((v_.co.x, y + .02, v_.co.z)) for v_ in inn]
            for i in range(4):
                j = (i + 1) % 4
                for q in ((ext[i], ext[j], inn[j], inn[i]), (ext[i], fe[i], fe[j], ext[j]), (inn[i], inn[j], fi[j], fi[i])): bm.faces.new(q)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); objet('droite losange' if s > 0 else 'gauche losange', bm, m, .008)
    torche('droite', 1, lisse, 1559, 237, 89, 7.90, (1647, 262, 1692, 455), ('flamme-droite', 1500, 10))
    torche('gauche', -1, lisse, 352, 232, 87, 7.90, (221, 255, 266, 450), ('flamme-gauche', 290, 10))
    # L'escalier du fond, puis la nuit : une paroi calme
    for k in range(9): bloc('marche', m, -1.5, 1.5, 15.6 + .34 * k, 19, .165 * k - .05, .165 * (k + 1), .014)


# ─── Les créatures ───────────────────────────────────────────────────────────

def creature(nom, normales, image=None, ou=None):
    """`normales` : force du grain du modèle ; `ou` : image qui dit à quel endroit du décor il compte."""
    q = np.load(f'{PIECES}/{nom}.npz'); me = bpy.data.meshes.new(nom); me.from_pydata(q['V'].tolist(), [], q['t'].tolist())
    me.uv_layers.new(name='uv').data.foreach_set('uv', (q['uv'] * [1, -1] + [0, 1]).astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    m = pierre(nom, force=0, image=image); nt = m.node_tree
    if normales:
        i, n = nt.nodes.new('ShaderNodeTexImage'), nt.nodes.new('ShaderNodeNormalMap'); i.image = bpy.data.images.load(f'{PIECES}/{nom}-normale.png'); i.image.colorspace_settings.name = 'Non-Color'
        n.inputs['Strength'].default_value = normales
        if ou:
            c, k, f = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeTexImage'), nt.nodes.new('ShaderNodeMath'); k.image = bpy.data.images.load(f'{PIECES}/{ou}.png'); k.image.colorspace_settings.name = 'Non-Color'
            f.operation = 'MULTIPLY'; f.inputs[1].default_value = normales; nt.links.new(c.outputs['Window'], k.inputs['Vector']); nt.links.new(k.outputs[0], f.inputs[0]); nt.links.new(f.outputs[0], n.inputs['Strength'])
        nt.links.new(i.outputs[0], n.inputs['Color']); nt.links.new(n.outputs[0], nt.nodes['Principled BSDF'].inputs['Normal'])
    me.materials.append(m); o = bpy.data.objects.new(nom, me); bpy.context.scene.collection.objects.link(o); return o


def epines(o, m):
    """La crête du cou arrière : le modèle ne l'a pas, le décor si. (pied, pointe) dans l'image."""
    bpy.context.view_layer.update()
    for u, v, tu, tv in ((1219, 815, 1240, 804), (1228, 852, 1251, 836), (1249, 884, 1271, 866), (1270, 912, 1290, 893), (1290, 943, 1313, 923), (1312, 968, 1334, 954)):
        d = rayon(u - 6, v + 3).normalized(); ok, p, n, _ = o.ray_cast(OEIL, d)
        if not ok: continue
        y = p.y + .015; a, b = a_fond(u - 5, v + 3, y), a_fond(tu, tv, y); bm = bmesh.new(); axe = b - a; c = axe.normalized().cross(V((0, 1, 0))).normalized(); an = []
        for t, k in ((-.15, 1), (.25, .74), (.6, .42), (.9, .14), (1, .03)): an.append([bm.verts.new(a + axe * t + (c * math.cos(w) * .021 + V((0, 1, 0)) * math.sin(w) * .012) * k) for w in (2 * math.pi * i / 10 for i in range(10))])
        for p_, q_ in zip(an, an[1:]):
            for i in range(10): bm.faces.new((p_[i], p_[(i + 1) % 10], q_[(i + 1) % 10], q_[i]))
        bm.faces.new(an[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); objet('hydre épine', bm, m, lisse=True)


def oeil(o, u, v, r, sourcil, pupille, m, sombre):
    """L'œil n'est que peint sur le modèle : une orbite creuse, un globe taillé par la ligne du sourcil, une pupille en amande."""
    def touche(a, b):
        ok, p, _, _ = o.ray_cast(OEIL, rayon(a, b).normalized()); return p.y if ok else None
    (ua, va), (ub, vb) = sourcil; sous = lambda a, b, k: max(b, va + (vb - va) * (a - ua) / (ub - ua) - k)
    q = [(a, b, y) for a in np.linspace(u - r, u + r, 9) for b in np.linspace(v - r, v + r, 9) if (y := touche(a, b))]; g = np.array(q); y0 = np.median(g[:, 2]); g = g[abs(g[:, 2] - y0) < 30 * y0 / FOCALE]
    plan = np.linalg.lstsq(np.c_[g[:, 0] - u, g[:, 1] - v, np.ones(len(g))], g[:, 2], rcond=None)[0]; px = y0 / FOCALE
    def piece(nom, mat, cu, cv, rx, ry, saillie, k, colle=False):
        bm = bmesh.new(); n = 40; an = []
        for t in np.linspace(.02, 1, 14):
            l = []
            for i in range(n):
                a, b = cu + rx * t * math.cos(2 * math.pi * i / n), cv + ry * t * math.sin(2 * math.pi * i / n); b = sous(a, b, k); y = (touche(a, b) if colle else None) or plan @ (a - u, b - v, 1); l.append(bm.verts.new(a_fond(a, b, y - saillie(math.hypot(a - u, b - v) / r) * px)))
            an.append(l)
        for a, b in zip(an, an[1:]):
            for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
        bm.faces.new(an[0]); objet(nom, bm, mat, lisse=True)
    globe = lambda t: 1.5 + 5.5 * math.sqrt(max(0, 1 - min(t, 1) ** 2))
    piece('hydre orbite', sombre, u, v, r + 2.6, r + 2.4, lambda t: .5, 2.2, True); piece('hydre globe', m, u, v, r, r, globe, 0); piece('hydre pupille', sombre, *pupille, lambda t: globe(t) + .5, -1)


def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.resolution_x, s.render.resolution_y = 1920, 1080; s.render.engine = 'CYCLES'
    s.world = bpy.data.worlds.new('w'); d = bpy.data.cameras.new('camera'); d.sensor_width = 36; d.lens = FOCALE / 1920 * 36; d.shift_y = -(540 - CY) / 1920; d.clip_end = 200
    c = bpy.data.objects.new('camera', d); c.matrix_world = Matrix.Translation(OEIL) @ TOUR.to_4x4(); s.collection.objects.link(c); s.camera = c
    m = pierre('pierre', 5.5, .024, 'creux-salle'); lisse = pierre('plâtre lisse', 9, .008)
    couloir(m, lisse); h = creature('hydre', 1.4, 'creux-hydre', 'tetes'); epines(h, lisse); creux = pierre('creux', force=0)
    for q in ((1198.5, 617, 10.8, ((1187, 606), (1211, 613)), (1200, 616.5, 3.2, 6.2)), (1069.5, 766, 11.2, ((1058, 757), (1083, 768)), (1070, 766, 3.2, 6.4)), (1374, 766.5, 11.4, ((1360, 763), (1390, 753)), (1373.5, 766, 3.2, 6.6))): oeil(h, *q, lisse, creux)
    creature('crapaud', .7); creature('sphinx', .7); creature('chevalier', .7)
    # L'épée au dos du chevalier : seul son pommeau entre dans l'image
    p, q = a_fond(449, 1058, 3.72), a_fond(497, 1160, 3.70); tour('pommeau', lisse, p, [(.004, -.036), (.022, -.028), (.034, -.010), (.034, .010), (.022, .028), (.004, .036)], 24); bm = bmesh.new(); bmesh.ops.create_cone(bm, segments=32, radius1=.018, radius2=.018, depth=1, cap_ends=True)
    o = objet('fusée', bm, lisse, lisse=True); o.scale = (1, 1, (q - p).length); o.location = (p + q) / 2; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (q - p).to_track_quat('Z', 'Y')


scene()
# La fenêtre est en haut à gauche : le pilier et les parois de ce côté la laissent passer
platre.convertir(sans_ombre=['gauche*'], garder=['gauche*'], imprimes={'hydre': 5.0, 'pierre': 2.4}, creux={'creux': .56}, fond=19.2)
# Un couloir blanc se renvoie sa propre lumière jusqu'à effacer tout modelé : les parois se voient mais n'éclairent plus
for o in bpy.data.objects:
    if any(k in o.name for k in (' mur', ' pilier', 'marche', 'fond', 'soubassement', 'plinthe')): o.visible_diffuse = False
platre.rendre(SORTIE, 'apercu' in PLUS)
