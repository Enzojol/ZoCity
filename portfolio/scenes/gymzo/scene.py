# Mur d'affiches collées, la nuit, sous une lampe rasante. Blender 5.2, Cycles.
# blender -b -P scene.py -- largeur hauteur echantillons sortie.png
import bpy, bmesh, numpy as np, os, sys, math
from mathutils import Vector, Matrix
ICI = os.path.dirname(os.path.abspath(__file__)); T = ICI + '/tex/'
LX, LY, ECH, SORTIE = (sys.argv[sys.argv.index('--') + 1:] + ['640', '360', '48', ICI + '/apercus/p.png'][len(sys.argv[sys.argv.index('--') + 1:]):])[:4]
rng = np.random.default_rng(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; col = sc.collection

# ---------- outils ----------
def objet(nom, v, f, mat, uv=None, lisse=True):
    me = bpy.data.meshes.new(nom); v = np.asarray(v, np.float32); f = np.asarray(f, np.int32)
    me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel())
    me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, f.shape[1], dtype=np.int32))
    me.update(calc_edges=True)
    if uv is not None:
        l = me.uv_layers.new(name='UV'); l.data.foreach_set('uv', np.asarray(uv, np.float32)[f.ravel()].ravel())
    me.polygons.foreach_set('use_smooth', np.full(len(f), lisse))
    o = bpy.data.objects.new(nom, me); col.objects.link(o)
    if mat: me.materials.append(mat)
    return o

def grille(nx, ny):
    i = np.arange(nx * ny).reshape(ny, nx)
    return np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)

def bilin(z, x, y):
    h, w = z.shape; x = np.clip(x, 0, w - 1.001); y = np.clip(y, 0, h - 1.001)
    i = x.astype(int); j = y.astype(int); a = x - i; b = y - j
    return (z[j, i] * (1 - a) + z[j, i + 1] * a) * (1 - b) + (z[j + 1, i] * (1 - a) + z[j + 1, i + 1] * a) * b

def flou(z, n):
    for _ in range(n):
        p = np.pad(z, 1, mode='edge'); z = (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] + 2 * z) / 6
    return z

class N:
    """petit assistant de noeuds"""
    def __init__(s, nom):
        s.m = bpy.data.materials.new(nom); s.m.use_nodes = True; s.t = s.m.node_tree; s.p = s.t.nodes['Principled BSDF']
    def n(s, typ, ent={}, **k):
        x = s.t.nodes.new(typ)
        for a, b in k.items(): setattr(x, a, b)
        for a, b in ent.items(): s.l(b, x.inputs[a])
        return x
    def l(s, a, b):
        if hasattr(a, 'is_output'): s.t.links.new(a, b)
        else: b.default_value = a
    def rampe(s, f, pts):
        r = s.n('ShaderNodeValToRGB', {'Fac': f}); e = r.color_ramp.elements
        while len(e) < len(pts): e.new(.5)
        for q, (p, c) in zip(e, pts): q.position = p; q.color = (c, c, c, 1) if np.isscalar(c) else (*c, 1)
        return r.outputs[0]
    def bruit(s, ech, det=5, vec=None, rug=.55): return s.n('ShaderNodeTexNoise', {'Scale': ech, 'Detail': det, 'Roughness': rug, **({'Vector': vec} if vec else {})}).outputs[0]
    def mel(s, f, a, b, mode='MIX'):
        x = s.n('ShaderNodeMix', data_type='RGBA', blend_type=mode); s.l(f, x.inputs[0]); s.l(a, x.inputs[6]); s.l(b, x.inputs[7]); return x.outputs[2]
    def calc(s, op, a, b=0.): return s.n('ShaderNodeMath', {0: a, 1: b}, operation=op).outputs[0]
    def pos(s, ex=1, ey=1, ez=1):
        g = s.n('ShaderNodeNewGeometry').outputs['Position']; return s.n('ShaderNodeVectorMath', {0: g, 1: (ex, ey, ez)}, operation='MULTIPLY').outputs[0]
    def relief(s, h, d, f=1.): s.l(s.n('ShaderNodeBump', {'Height': h, 'Distance': d, 'Strength': f}).outputs[0], s.p.inputs['Normal'])
    def set(s, **k):
        for a, b in k.items(): s.l(b, s.p.inputs[a.replace('_', ' ')])
        return s.m

# ---------- matières ----------
def mat_affiche(nom, lueur=0., arriere=(.62, .56, .46), sombre=1.):
    a = N('aff_' + nom); uv = a.n('ShaderNodeUVMap', uv_map='UV').outputs[0]
    c = a.n('ShaderNodeTexImage', {'Vector': uv}, image=bpy.data.images.load(T + nom + '.png'), extension='EXTEND', interpolation='Cubic')
    im = bpy.data.images.load(T + nom + '_m.png'); im.colorspace_settings.name = 'Non-Color'
    m = a.n('ShaderNodeSeparateColor', {'Color': a.n('ShaderNodeTexImage', {'Vector': uv}, image=im, extension='EXTEND').outputs[0]})
    dos = a.n('ShaderNodeNewGeometry').outputs['Backfacing']
    coul = a.mel(1., a.n('ShaderNodeHueSaturation', {'Color': c.outputs[0], 'Saturation': 1.12}).outputs[0], (sombre, sombre, sombre, 1), 'MULTIPLY')
    a.l(a.mel(dos, coul, (*arriere, 1)), a.p.inputs['Base Color']); a.l(c.outputs[1], a.p.inputs['Alpha'])
    g = a.bruit(90, 4); colle = a.calc('ADD', m.outputs[0], a.calc('MULTIPLY', a.calc('SUBTRACT', g, .5), .5))
    a.l(a.rampe(colle, [(.25, .62), (.62, .40), (.9, .24)]), a.p.inputs['Roughness'])
    a.relief(a.bruit(420, 3), .0006, .5); a.set(Specular_IOR_Level=.42)
    if lueur:
        sat = a.n('ShaderNodeGamma', {'Color': c.outputs[0], 'Gamma': 1.7}).outputs[0]; a.l(sat, a.p.inputs['Emission Color'])
        a.l(a.calc('MULTIPLY', a.calc('MULTIPLY', m.outputs[1], lueur), a.calc('SUBTRACT', 1., dos)), a.p.inputs['Emission Strength'])
    return a.m

def mat_beton():
    a = N('beton'); p = a.pos(); g = a.bruit(1.7, 6, p); f = a.bruit(38, 6, p, .65); coul = a.bruit(3.2, 5, a.pos(3.4, 1, .28))
    v = a.n('ShaderNodeTexVoronoi', {'Vector': p, 'Scale': 26.}).outputs[0]
    trous = a.rampe(a.calc('ADD', v, a.calc('MULTIPLY', a.bruit(5, 3, p), .22)), [(.13, 0.), (.19, 1.)])
    c = a.mel(a.rampe(g, [(.3, 0.), (.7, 1.)]), (.105, .112, .12, 1), (.235, .235, .235, 1))
    c = a.mel(.55, c, a.rampe(coul, [(.32, .28), (.6, .75)]), 'MULTIPLY'); c = a.mel(.8, c, a.rampe(f, [(.3, .5), (.65, 1.)]), 'MULTIPLY')
    c = a.mel(.7, c, trous, 'MULTIPLY')
    a.l(c, a.p.inputs['Base Color']); a.l(a.rampe(coul, [(.3, .5), (.7, .88)]), a.p.inputs['Roughness'])
    a.relief(a.calc('ADD', a.calc('MULTIPLY', f, .6), a.calc('MULTIPLY', trous, .7)), .006, .9); return a.m

def mat_sol():
    a = N('sol'); p = a.pos(); g = a.bruit(1.15, 3, a.pos(1, 2.2, 1)); f = a.bruit(120, 4, p, .7)
    eau = a.rampe(g, [(.34, 0.), (.47, 1.)])
    a.l(a.mel(eau, a.mel(f, (.075, .077, .08, 1), (.18, .18, .18, 1)), (.030, .034, .042, 1)), a.p.inputs['Base Color'])
    a.l(a.mel(eau, a.rampe(f, [(.3, .42), (.7, .62)]), (.085, .085, .085, 1)), a.p.inputs['Roughness'])
    h = a.mel(eau, f, (.5, .5, .5, 1)); a.relief(h, .004, .8); return a.m

def mat_simple(nom, c, rug=.5, metal=0., grain=0., ech=60, **k):
    a = N(nom); n = a.bruit(ech, 5)
    a.l(a.mel(a.rampe(n, [(.3, 0.), (.7, 1.)]), (*[x * (1 - grain) for x in c], 1), (*c, 1)), a.p.inputs['Base Color'])
    a.l(a.rampe(n, [(.25, max(rug - .13, .04)), (.75, min(rug + .13, 1))]), a.p.inputs['Roughness']); a.relief(n, .0008, .35)
    return a.set(Metallic=metal, **k)

# ---------- affiches ----------
mur = np.load(T + 'mur.npz')['z'].astype(np.float64); PX = .004; X0, Z0 = -2.4, -.3
def commun(x, z): return bilin(mur, (x - X0) / PX, (z - Z0) / PX)

def coin(x, y, h, w, H, qui, dist, ray):
    """enroule un coin : dist = longueur décollée, ray = rayon"""
    cx, cy = (0 if 'g' in qui else w), (0 if 'h' in qui else H); n = np.array([cx - w / 2, cy - H / 2]); n /= np.linalg.norm(n)
    if len(qui) == 3: n = np.array([np.sign(n[0]) * .82, np.sign(n[1]) * .57]); n /= np.linalg.norm(n)
    s = (x - cx) * n[0] + (y - cy) * n[1] + dist; q = np.maximum(s, 0); t = q / ray
    R = ray * (1 + .12 * t); d = R * np.sin(np.minimum(t, 4.2)) - q
    return x + d * n[0], y + d * n[1], h + R * (1 - np.cos(np.minimum(t, 4.2)))

def pose(nom, cx, cz, rot=0., coins=(), lueur=0., pas=.0028, sombre=1.):
    global mur
    d = np.load(T + nom + '.npz'); z = d['z']; w, H = [float(q) for q in d['taille']]
    nx, ny = int(w / pas), int(H / pas); u, v = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, ny))
    x, y = u * w, v * H; h = bilin(z, u * (z.shape[1] - 1), v * (z.shape[0] - 1)) + .0014
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def monde(x, y): a, b = x - w / 2, H / 2 - y; return cx + a * c - b * s, cz + a * s + b * c
    wx, wz = monde(x, y); base = commun(wx, wz)
    for k in coins: x, y, h = coin(x, y, h, w, H, *k)
    wx, wz = monde(x, y)
    V = np.stack([wx, -(base + h), wz], -1).reshape(-1, 3); UV = np.stack([u, 1 - v], -1).reshape(-1, 2)
    o = objet(nom, V, grille(nx, ny)[:, ::-1], mat_affiche(nom, lueur, sombre=sombre), UV)
    # épaisseur transmise aux affiches collées par-dessus
    gx, gz = np.meshgrid(X0 + np.arange(mur.shape[1]) * PX, Z0 + np.arange(mur.shape[0]) * PX)
    a, b = gx - cx, gz - cz; lx, ly = a * c + b * s + w / 2, H / 2 - (-a * s + b * c)
    dedans = ((lx > 0) & (lx < w) & (ly > 0) & (ly < H)).astype(np.float64)
    hh = dedans * (bilin(z, lx / w * (z.shape[1] - 1), ly / H * (z.shape[0] - 1)) * .75 + .0034)
    mur = mur + flou(hh, 5); return o

def coulure(x, z, L, l, mat):
    n, m = max(int(L / .004), 8), 7; t = np.linspace(0, 1, n); g = np.linspace(-1, 1, m)
    larg = l * (.55 + .25 * np.sin(t * 9 + x * 40) * .5 + .75 * np.exp(-((t - .96) / .035) ** 2)) * np.minimum(1, (1 - t) / .012 + .05)
    xx = x + .004 * np.sin(t * 7 + x * 90)[:, None] + larg[:, None] * g[None]; zz = np.repeat((z - L * t)[:, None], m, 1)
    e = (larg[:, None] * .55) * np.sqrt(np.clip(1 - g[None] ** 2, 0, 1)); y = -(commun(xx, zz) + .0010 + e)
    objet('coulure', np.stack([xx, y, zz], -1).reshape(-1, 3), grille(m, n)[:, ::-1], mat)

def tour(profil, n=72, dents=None):
    p = np.asarray(profil, float); a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = np.stack([p[:, None, 0] * np.cos(a)[None], p[:, None, 0] * np.sin(a)[None], np.repeat(p[:, 1:2], n, 1)], -1).reshape(-1, 3)
    i = np.arange(len(p) * n).reshape(len(p), n); j = np.roll(i, -1, 1)
    return V, np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4)

def tube(pts, r, mat, nom='tube', res=5):
    c = bpy.data.curves.new(nom, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = res
    s = c.splines.new('POLY'); s.points.add(len(pts) - 1)
    for q, p in zip(s.points, pts): q.co = (*p, 1)
    s.use_smooth = True; o = bpy.data.objects.new(nom, c); col.objects.link(o); c.materials.append(mat); return o

def boite(nom, dim, mat, bis=.004):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=dim, verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bis, segments=3, affect='EDGES'); me = bpy.data.meshes.new(nom); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(nom, me); col.objects.link(o); me.materials.append(mat); return o

exec(open(ICI + '/composition.py').read())

# ---------- rendu ----------
sc.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences
pr.compute_device_type = 'METAL'; pr.get_devices()
for d in pr.devices: d.use = d.type == 'METAL'
cy = sc.cycles; cy.device = 'GPU'; cy.samples = int(ECH); cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
cy.adaptive_threshold = .012; cy.max_bounces = 7; cy.transparent_max_bounces = 24; cy.sample_clamp_indirect = 6; cy.caustics_reflective = False
sc.render.resolution_x, sc.render.resolution_y = int(LX), int(LY); sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = REGARD; sc.view_settings.exposure = EXPO
sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = SORTIE; sc.render.film_transparent = False
bpy.ops.render.render(write_still=True)
