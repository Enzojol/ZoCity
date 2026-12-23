# Table aux tirages : album ouvert, reflets de fenêtre, découpe de lumière nette.
# Blender -b -P scene.py -- --tex <dossier de tirages.py> --out <image.png> --w 640 --s 48
import bpy, math, os, sys, random
from mathutils import Vector, Matrix, noise

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def opt(n, d):
    return type(d)(args[args.index('--' + n) + 1]) if '--' + n in args else d
W = opt('w', 640); S = opt('s', 48); OUT = os.path.abspath(opt('out', 'a.png')); TEX = os.path.abspath(opt('tex', 'tex'))
random.seed(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------- couleurs ----------
def lin(h, a=1):
    h = h.lstrip('#')
    v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in v) + (a,)

# ---------- matières ----------
class Mat:
    # Petit assistant de nœuds.
    def __init__(s, nom):
        s.m = bpy.data.materials.new(nom)
        s.m.use_nodes = True
        s.t = s.m.node_tree
        s.t.nodes.clear()
        s.out = s.n('ShaderNodeOutputMaterial')
    def n(s, typ, **k):
        nd = s.t.nodes.new(typ)
        for a, v in k.items():
            if a.startswith('i_'):
                nd.inputs[a[2:].replace('_', ' ')].default_value = v
            else:
                setattr(nd, a, v)
        return nd
    def l(s, a, sa, b, sb):
        s.t.links.new(a.outputs[sa], b.inputs[sb])
    def bsdf(s, **k):
        b = s.n('ShaderNodeBsdfPrincipled')
        for a, v in k.items():
            b.inputs[a.replace('_', ' ')].default_value = v
        s.l(b, 0, s.out, 0)
        return b
    def rampe(s, src, so, a, b, pa=0., pb=1.):
        r = s.n('ShaderNodeValToRGB')
        r.color_ramp.elements[0].position = pa; r.color_ramp.elements[0].color = a
        r.color_ramp.elements[1].position = pb; r.color_ramp.elements[1].color = b
        s.l(src, so, r, 0)
        return r
    def map(s, coord, ech, rot=0):
        c = s.n('ShaderNodeTexCoord'); m = s.n('ShaderNodeMapping')
        m.inputs['Scale'].default_value = ech
        m.inputs['Rotation'].default_value = (0, 0, rot)
        s.l(c, coord, m, 0)
        return m

def g(v): return (v, v, v, 1)

def mat_tirage(nom, fichier, mat=False):
    # Papier brillant : image, couche lisse, traces de doigts et fines rayures.
    M = Mat(nom)
    b = M.bsdf(IOR=1.5, Specular_IOR_Level=.62)
    im = M.n('ShaderNodeTexImage'); im.image = bpy.data.images.load(os.path.join(TEX, fichier + '.png'))
    im.interpolation = 'Cubic'; im.extension = 'EXTEND'
    M.l(im, 0, b, 'Base Color')
    mp = M.map('Object', (1, 1, 1))
    n1 = M.n('ShaderNodeTexNoise', i_Scale=1.6, i_Detail=5., i_Roughness=.62); M.l(mp, 0, n1, 0)
    r1 = M.rampe(n1, 0, g(.045), g(.085), .45, .75)
    ray = M.map('Object', (1.2, 60, 1), .5)
    n2 = M.n('ShaderNodeTexNoise', i_Scale=2.2, i_Detail=2.); M.l(ray, 0, n2, 0)
    r2 = M.rampe(n2, 0, g(0), g(.05), .68, .80)
    ad = M.n('ShaderNodeMath', operation='ADD'); M.l(r1, 0, ad, 0); M.l(r2, 0, ad, 1)
    if mat: b.inputs['Roughness'].default_value = .6; b.inputs['Specular IOR Level'].default_value = .2
    else: M.l(ad, 0, b, 'Roughness')
    n3 = M.n('ShaderNodeTexNoise', i_Scale=.9, i_Detail=2.); M.l(mp, 0, n3, 0)
    bp = M.n('ShaderNodeBump', i_Strength=.008, i_Distance=.10); M.l(n3, 0, bp, 'Height')
    M.l(bp, 0, b, 'Normal')
    return M.m

def mat_dos():
    M = Mat('dos'); M.bsdf(Base_Color=lin('#ece2cc'), Roughness=.55); return M.m

def mat_carton():
    # Page d'album : carton prune à grain fin.
    M = Mat('carton'); b = M.bsdf(Roughness=.62, Specular_IOR_Level=.35)
    mp = M.map('Object', (1, 1, 1))
    n = M.n('ShaderNodeTexNoise', i_Scale=2.2, i_Detail=8., i_Roughness=.6); M.l(mp, 0, n, 0)
    r = M.rampe(n, 0, lin('#312262'), lin('#39296f'), .3, .72); M.l(r, 0, b, 'Base Color')
    f = M.n('ShaderNodeTexNoise', i_Scale=45., i_Detail=5.); M.l(mp, 0, f, 0)
    bp = M.n('ShaderNodeBump', i_Strength=.45, i_Distance=.015); M.l(f, 0, bp, 'Height'); M.l(bp, 0, b, 'Normal')
    return M.m

def mat_tranche():
    M = Mat('tranche'); M.bsdf(Base_Color=lin('#4a3270'), Roughness=.7); return M.m

def mat_cuir():
    M = Mat('cuir'); b = M.bsdf(Base_Color=lin('#2a1450'), Roughness=.4)
    v = M.n('ShaderNodeTexVoronoi', i_Scale=34.); mp = M.map('Object', (1, 1, 1)); M.l(mp, 0, v, 0)
    bp = M.n('ShaderNodeBump', i_Strength=.4, i_Distance=.02); M.l(v, 0, bp, 'Height'); M.l(bp, 0, b, 'Normal')
    return M.m

def mat_drap():
    # Toile violette : trame croisée, nuances larges, léger duvet.
    M = Mat('drap'); b = M.bsdf(Roughness=.88, Specular_IOR_Level=.2, Sheen_Weight=.55, Sheen_Roughness=.45)
    b.inputs['Sheen Tint'].default_value = lin('#c9a5dc')
    mp = M.map('Object', (1, 1, 1))
    n = M.n('ShaderNodeTexNoise', i_Scale=.5, i_Detail=6., i_Roughness=.6); M.l(mp, 0, n, 0)
    r = M.rampe(n, 0, lin('#45307a'), lin('#5c449c'), .3, .72)
    h = []
    for ech, rot in (((5, 90, 1), .0), ((90, 5, 1), .0)):
        q = M.map('Object', ech, .06); t = M.n('ShaderNodeTexNoise', i_Scale=.32, i_Detail=2.)
        M.l(q, 0, t, 0); h.append(t)
    ad = M.n('ShaderNodeMath', operation='ADD'); M.l(h[0], 0, ad, 0); M.l(h[1], 0, ad, 1)
    fil = M.rampe(ad, 0, g(.62), g(1.25), .7, 1.3)
    mx = M.n('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mx.inputs[0].default_value = .7
    M.t.links.new(r.outputs[0], mx.inputs[6]); M.t.links.new(fil.outputs[0], mx.inputs[7])
    M.t.links.new(mx.outputs[2], b.inputs['Base Color'])
    bp = M.n('ShaderNodeBump', i_Strength=.55, i_Distance=.03); M.l(ad, 0, bp, 'Height'); M.l(bp, 0, b, 'Normal')
    return M.m

def mat_coin():
    M = Mat('coin'); b = M.bsdf(Base_Color=lin('#d9b679'), Roughness=.38, Metallic=.35)
    n = M.n('ShaderNodeTexNoise', i_Scale=40.); bp = M.n('ShaderNodeBump', i_Strength=.12, i_Distance=.01)
    M.l(n, 0, bp, 'Height'); M.l(bp, 0, b, 'Normal'); return M.m

def mat_pochette():
    # Papier cristal : laisse deviner le tirage.
    M = Mat('pochette')
    b = M.n('ShaderNodeBsdfPrincipled', i_Base_Color=lin('#f6ead0'), i_Roughness=.36)
    t = M.n('ShaderNodeBsdfTranslucent', i_Color=lin('#f0dcb4'))
    tr = M.n('ShaderNodeBsdfTransparent', i_Color=lin('#f6e8cc'))
    a = M.n('ShaderNodeMixShader', i_Fac=.35); c = M.n('ShaderNodeMixShader')
    mp = M.map('Object', (1, 1, 1))
    n = M.n('ShaderNodeTexNoise', i_Scale=5., i_Detail=8., i_Roughness=.7); M.l(mp, 0, n, 0)
    r = M.rampe(n, 0, g(.12), g(.32), .3, .7); M.l(r, 0, c, 0)
    bp = M.n('ShaderNodeBump', i_Strength=.25, i_Distance=.03); M.l(n, 0, bp, 'Height'); M.l(bp, 0, b, 'Normal')
    M.l(b, 0, a, 1); M.l(t, 0, a, 2); M.l(a, 0, c, 1); M.l(tr, 0, c, 2); M.l(c, 0, M.out, 0)
    return M.m

def mat_lumiere(nom, coul, f):
    M = Mat(nom); e = M.n('ShaderNodeEmission', i_Color=coul, i_Strength=f); M.l(e, 0, M.out, 0); return M.m

# ---------- géométrie ----------
def maille(nom, vs, fs, mat, uv=None, lisse=True):
    me = bpy.data.meshes.new(nom); me.from_pydata(vs, [], fs); me.update()
    o = bpy.data.objects.new(nom, me); sc.collection.objects.link(o)
    for m in (mat if isinstance(mat, (list, tuple)) else [mat]): me.materials.append(m)
    if uv:
        lay = me.uv_layers.new()
        for lp in me.loops: lay.data[lp.index].uv = uv[lp.vertex_index]
    if lisse:
        for p in me.polygons: p.use_smooth = True
    return o

def epais(o, e, dec=-1, m=1, mb=1):
    md = o.modifiers.new('e', 'SOLIDIFY'); md.thickness = e; md.offset = dec
    md.material_offset = m; md.material_offset_rim = mb
    return o

def biseau(o, l, s=3):
    md = o.modifiers.new('b', 'BEVEL'); md.width = l; md.segments = s; md.limit_method = 'ANGLE'; return o

def pose(o, x, y, z, a=0, rx=0, ry=0):
    o.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(a), 4, 'Z') @ \
        Matrix.Rotation(math.radians(rx), 4, 'X') @ Matrix.Rotation(math.radians(ry), 4, 'Y')
    return o

DOS = None
def tirage(nom, fichier, w, ratio, coins, bombe=.03, n=180, axe=0, mat=False):
    # coins : (sx, sy, longueur relevée, rayon).
    h = w * ratio; nx, ny = n, int(n * ratio); vs = []; uv = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx, j / ny; x, y, z = (u - .5) * w, (v - .5) * h, 0.
            t = (u if axe == 0 else v)
            z += bombe * math.sin(math.pi * t) + .0035 * noise.noise(Vector((x * .8, y * .8, len(nom))))
            for sx, sy, lg, R in coins:
                d = Vector((sx * .72, sy * .69)).normalized()
                cx, cy = sx * w / 2, sy * h / 2
                s = (x - cx) * d.x + (y - cy) * d.y + lg
                if s > 0:
                    # courbure progressive : le reflet se brise sans arête
                    A = 1.25 * lg / R; pas = 24; X = H = 0.
                    for q in range(pas):
                        th = A * (s / lg * (q + .5) / pas) ** 2
                        X += math.cos(th) * s / pas; H += math.sin(th) * s / pas
                    x += d.x * (X - s); y += d.y * (X - s); z += H
            vs.append((x, y, z)); uv.append((u, v))
    fs = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i)
          for j in range(ny) for i in range(nx)]
    o = maille(nom, vs, fs, [mat_tirage(nom, fichier, mat), DOS], uv)
    return epais(o, .018)

def boite(nom, x0, x1, y0, y1, z0, z1, mat, b=.03):
    v = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    f = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return biseau(maille(nom, v, f, mat, lisse=False), b)

def coin_photo(sx, sy, w, h, M, t=.62):
    # Triangle de papier qui retient l'angle d'un tirage ; coordonnées locales du tirage.
    m = .05
    x, y = sx * (w / 2 + m), sy * (h / 2 + m)
    p = [(x, y, .0), (x - sx * t, y, .0), (x, y - sy * t, .0)]
    q = [(a, b, .055) for a, b, _ in p]
    f = [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]
    o = biseau(maille('coin', p + q, f, COIN, lisse=False), .012, 2)
    o.matrix_world = M
    return o

def cadre(w, h):
    return [(w / 2, h / 2), (-w / 2, h / 2), (-w / 2, -h / 2), (w / 2, -h / 2)]

DOS = mat_dos(); COIN = mat_coin()
CARTON = mat_carton(); TRANCHE = mat_tranche(); CUIR = mat_cuir(); DRAP = mat_drap(); POCH = mat_pochette()

# drap : grands plis doux, plus marqués à droite
N = 220; vs = []
for j in range(N + 1):
    for i in range(N + 1):
        x, y = (i / N - .5) * 30, (j / N - .5) * 22
        z = .10 * noise.noise(Vector((x * .22, y * .22, 1)))
        for a, c, l, hh in ((.95, 5.9, .34, .20), (.75, 7.6, .5, .26), (1.15, 3.9, .22, .07), (2.0, -8.6, .5, .2)):
            d = x * math.sin(a) - y * math.cos(a) * .6 - c + .55 * noise.noise(Vector((x * .3, y * .3, c)))
            z += hh * math.exp(-(d / l) ** 2) * (.55 + .45 * noise.noise(Vector((x * .25, y * .25, 9 + c))))
        vs.append((x, y, z - .12))
maille('drap', vs, [(j*(N+1)+i, j*(N+1)+i+1, (j+1)*(N+1)+i+1, (j+1)*(N+1)+i) for j in range(N) for i in range(N)], DRAP)

# ---------- album ----------
PX0, PX1, PY0, PY1 = -3.05, 3.02, -4.02, 5.6
def page(nom, x0, x1, z, dy=0, creux=.16):
    # Feuille qui plonge vers la reliure.
    nx = 60; ny = 24; v = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u = i / nx; x = x0 + (x1 - x0) * u
            dist = abs(x - PX0)
            zz = z - creux * math.exp(-(dist / .42) ** 1.4) + .012 * noise.noise(Vector((x * .5, j * .3, z * 9)))
            v.append((x, PY0 + dy + (PY1 - PY0) * j / ny, zz))
    fs = [(j*(nx+1)+i, j*(nx+1)+i+1, (j+1)*(nx+1)+i+1, (j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]
    if x1 < x0: fs = [f[::-1] for f in fs]
    o = maille(nom, v, fs, [CARTON, TRANCHE])
    return biseau(epais(o, .035), .008, 2)
boite('plat', PX0 - 8, PX1 + .17, PY0 - .17, PY1 + 1, -.05, .06, CUIR, .04)
for k in range(5):
    page('pd%d' % k, PX0 + .01, PX1 - .018 * (4 - k) + random.uniform(-.02, .02), .12 + .045 * k, random.uniform(-.015, .015), .03 * k)
    page('pg%d' % k, PX0 - .01, PX0 - 8, .12 + .045 * k, random.uniform(-.015, .015), .03 * k)
Z = .31

# ---------- tirage central ----------
CW = 4.45
CX, CY, CA = .02, 1.28, 6.
def ratio(fich):
    im = bpy.data.images.load(os.path.join(TEX, fich + '.png'), check_existing=True); return im.size[1] / im.size[0]
def tir(fich, w, x, y, z, a, plis, coins=(), **k):
    # plis : angles qui se relèvent ; coins : angles tenus par un coin de papier.
    r = ratio(fich); o = pose(tirage(fich, fich, w, r, plis, **k), x, y, z, a)
    for sx, sy in coins: coin_photo(sx, sy, w, w * r, o.matrix_world.copy(), .5 if w < 4 else .6)
    return o
CR = ratio('voile'); CH = CW * CR
tir('console', 5.0, -.08, 1.5, Z + .01, -8, [], ((-1, 1), (1, 1), (1, -1), (-1, -1)), mat=True)  # mat : le reflet reste au tirage du dessus
c = tir('voile', CW, CX, CY, Z + .08, CA, [(-1, 1, 1.9, 1.15), (1, -1, 1.7, 1.5)], ((1, 1), (-1, -1)), bombe=.03, n=260)

# ---------- autres tirages ----------
tir('ville', 3.9, -5.5, 2.45, Z + .02, 5, [(-1, 1, .8, 1.1), (1, -1, .9, 1.)], ((1, 1), (-1, -1)))
tir('veille', 2.45, -4.85, -.95, Z + .10, -9, [(1, 1, 1., 1.), (-1, -1, .7, 1.2)])
tir('midi', 3.8, 4.55, 2.3, .46, -13, [(-1, -1, 1.5, 1.05), (1, 1, 1., 1.)], bombe=.10)
# tirage à moitié sorti de sa pochette
PM = Matrix.Translation((5.72, -2.2, .12)) @ Matrix.Rotation(math.radians(11), 4, 'Z')
sorti = tirage('plateau', 'plateau', 3.0, ratio('plateau'), [(-1, 1, .9, 1.)], .05)
sorti.matrix_world = PM @ Matrix.Translation((-1.25, .02, .07))
def feuille(z, enc):
    w, h = 2.8, 2.5; p = [(w/2, h/2), (-w/2, h/2)]
    if enc:
        for k in range(13):
            a = math.pi / 2 - math.pi * k / 12; p.append((-w/2 + .42 * math.cos(a), .42 * math.sin(a)))
    p += [(-w/2, -h/2), (w/2, -h/2)]
    o = maille('poch', [(x, y, z) for x, y in p], [tuple(range(len(p)))], POCH, lisse=False)
    o.matrix_world = PM @ Matrix.Translation((.27, 0, 0)); return o
feuille(.03, False); feuille(.16, True)

# ---------- caméra ----------
cam = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co)
C = Vector((0, -2.6, 22.0)); V = Vector((0, .0, 0))
co.location = C; co.rotation_euler = (V - C).to_track_quat('-Z', 'Y').to_euler()
cam.sensor_width = 36; cam.lens = 36 * (V - C).length / 16.0
sc.camera = co

# ---------- le détail découpé : net, sans reflet, redressé ----------
PW, PH, PZ = 2.62, 3.6, .62
PCX, PCY = .0, .87
inv = c.matrix_world.inverted()
def vers_tirage(p):
    # Point du papier vu par la caméra derrière la découpe.
    d = p - C; return C + d * ((Z + .055 - C.z) / d.z)
M = Matrix.Translation((PCX, PCY, PZ)); pivot = vers_tirage(M.translation); ancre = inv @ pivot
def uv_net(p):
    # Le détail pivote autour de son centre : son horizon devient droit, celui du tirage reste penché.
    l = ancre + (vers_tirage(p) - pivot); return (l.x / CW + .5, l.y / CH + .5)
monde = [M @ Vector((x, y, 0)) for x, y in cadre(PW, PH)]
E = Mat('net'); im = E.n('ShaderNodeTexImage'); im.image = bpy.data.images.load(os.path.join(TEX, 'net.png'))
em = E.n('ShaderNodeEmission', i_Strength=opt('net', 1.2)); E.l(im, 0, em, 0); E.l(em, 0, E.out, 0)
maille('net', [tuple(p) for p in monde], [(0, 1, 2, 3)], E.m, [uv_net(p) for p in monde], lisse=False)
def lisere(M, pts, rayon, mat, ferme=True):
    cu = bpy.data.curves.new('lisere', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = rayon; cu.bevel_resolution = 4
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1); sp.use_cyclic_u = ferme
    for a, (x, y) in zip(sp.points, pts): a.co = (x, y, 0, 1)
    o = bpy.data.objects.new('lisere', cu); sc.collection.objects.link(o); cu.materials.append(mat); o.matrix_world = M; o.visible_shadow = False
    return o
TRAIT = mat_lumiere('trait', lin('#ffe2b0'), 9.)
lisere(M, cadre(PW + .02, PH + .02), .011, TRAIT)
# équerres de recadrage
for x, y in cadre(PW + .2, PH + .2):
    dx, dy = math.copysign(.42, x), math.copysign(.42, y); lisere(M, [(x - dx, y), (x, y), (x, y - dy)], .024, TRAIT, False)
# le même cadre dans les prises précédentes, à peine visible
for a, dx, dy, f in ((CA, .03, .02, 1.6), (-4., -.12, -.06, .9)):
    lisere(Matrix.Translation((PCX + dx, PCY + dy, PZ - .15)) @ Matrix.Rotation(math.radians(a), 4, 'Z'), cadre(PW + .03, PH + .03), .0085, mat_lumiere('prise', lin('#ffe2b0'), f))
# halo : la découpe éclaire le papier autour d'elle
hal = maille('halo', [tuple(M @ Vector((x, y, -.05))) for x, y in cadre(PW + .1, PH + .1)], [(3, 2, 1, 0)], mat_lumiere('halo', lin('#ffc987'), opt('halo', 5.)), lisse=False)
hal.visible_camera = hal.visible_glossy = False

# ---------- fenêtre réfléchie ----------
def fenetre(nom, cx, cy, z, colonnes, lignes, lw, lh, jour, cis, rot, coul, f):
    # Carreaux émissifs vus seulement par les reflets ; le miroir du papier dessine la fenêtre.
    vs = []; fs = []
    for i in range(colonnes):
        for j in range(lignes):
            x0 = (i - colonnes / 2) * (lw + jour) + jour / 2; y0 = (j - lignes / 2) * (lh + jour) + jour / 2
            b = len(vs)
            for x, y in ((x0, y0), (x0 + lw, y0), (x0 + lw, y0 + lh), (x0, y0 + lh)):
                x += cis * y; a = math.radians(rot)
                vs.append((cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a), z))
            fs.append((b, b + 3, b + 2, b + 1))
    o = maille(nom, vs, fs, mat_lumiere(nom, coul, f), lisse=False)
    o.visible_camera = o.visible_diffuse = o.visible_transmission = o.visible_shadow = False
    return o
# Un point (x, y) du tirage renvoie vers (2x, 2y + 2.6) à la hauteur de la caméra.
fenetre('reflet', .3, 4.6, 22, 3, 3, 2.75, 3.1, .66, .42, -8, lin('#ffedd0'), opt('ref', 32.))

# ---------- lumières ----------
def zone(nom, p, cible, taille, w, coul, forme='RECTANGLE', ty=None):
    l = bpy.data.lights.new(nom, 'AREA'); l.energy = w; l.color = lin(coul)[:3]; l.shape = forme; l.size = taille; l.size_y = ty or taille
    o = bpy.data.objects.new(nom, l); sc.collection.objects.link(o); o.location = p
    o.rotation_euler = (Vector(cible) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); return o
L = Vector((-15., 12.8, 13.5))
k = zone('cle', L, (0, .5, 0), 1., opt('cle', 13500.), '#ffd2a0'); k.visible_glossy = False
# châssis de fenêtre : des caches, décrits sur la table puis remontés vers la lampe
def cache(p):
    v = [tuple(L + (Vector((x, y, 0)) - L) * .5) for x, y in p]
    o = maille('cache', v, [tuple(range(len(v)))], CUIR, lisse=False)
    o.visible_camera = o.visible_glossy = o.visible_diffuse = o.visible_transmission = False
def bande(x0, x1, y0, y1, cis=.30):
    cache([(x + cis * y, y) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])
bande(-60, -8.6, -60, 60); bande(7.4, 60, -60, 60); bande(-60, 60, -60, -3.95); bande(-60, 60, 7, 60)
bande(-2.95, -2.35, -60, 60); bande(-60, 60, .0, .55)
r = zone('appoint', (8, -7, 11), (0, 0, 0), 9, opt('app', 900.), '#dcb8e6'); r.visible_glossy = False
w = bpy.data.worlds.new('m'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = lin('#7a5688'); w.node_tree.nodes['Background'].inputs[1].default_value = .5

# ---------- rendu ----------
sc.render.engine = 'CYCLES'
pr = bpy.context.preferences.addons['cycles'].preferences
pr.compute_device_type = 'METAL'; pr.get_devices()
for d in pr.devices: d.use = d.type == 'METAL'
sc.cycles.device = 'GPU'; sc.cycles.samples = S; sc.cycles.use_denoising = True
sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.max_bounces = 8; sc.cycles.sample_clamp_indirect = 6
sc.render.resolution_x = W; sc.render.resolution_y = W * 9 // 16
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = opt('ev', .45)
sc.render.image_settings.file_format = 'PNG'
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
