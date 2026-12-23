# La canette commune à toutes les scènes : profil tourné, couvercle embouti, languette, étiquette et condensation.
# Unité : 1 = 10 cm. L'axe est Z, l'origine au centre, la face de l'étiquette regarde -Y.
import bpy
from math import sin, cos, pi, hypot

FORMATS = {'tall500': (.33, 1.68, .85), 'sleek330': (.29, 1.46, .88), 'slim250': (.265, 1.34, .90)}
COURTES = ('escargot', 'fahrenheit', 'levier', 'lazy')
format_de = lambda nom: 'sleek330' if nom.startswith(COURTES) else 'slim250' if nom.startswith('energie') else 'tall500'


def lin(h, a=1):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return (*[c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v], a)


def profil(R, H, col):
    """(rayon, hauteur, matière) du centre du fond au centre du couvercle ; matière 0 = imprimé, 1 = métal."""
    b, h, n = -H / 2, H / 2, R * col
    p = [(0, b + R * .30, 1), (R * .45, b + R * .24, 1), (R * .68, b + R * .08, 1), (R * .74, b, 1), (R * .79, b, 1), (R * .83, b + R * .05, 1)]
    p += [(R * .83 + R * .17 * sin(t * pi / 2), b + R * (.05 + .23 * t), 1) for t in (.25, .5, .75)]
    p += [(R, b + R * .30, 1), (R, b + R * .32, 0)]
    corps = h - R * .60
    p += [(R, b + R * .32 + (corps - b - R * .32) * t / 4, 0) for t in range(1, 5)]
    for i in range(1, 9):
        t = i / 8; s = t * t * (3 - 2 * t)
        p.append((R + (n - R) * s, corps + R * .42 * t, 0))
    r = n + R * .05
    p += [(n, h - R * .15, 1), (n + R * .012, h - R * .125, 1), (r, h - R * .115, 1), (r + R * .012, h - R * .06, 1), (r, h - R * .012, 1), (r - R * .03, h, 1), (r - R * .06, h - R * .02, 1),
          (r - R * .085, h - R * .19, 1), (r - R * .12, h - R * .215, 1), (r - R * .155, h - R * .19, 1), (r - R * .18, h - R * .135, 1), (r - R * .26, h - R * .13, 1), (0, h - R * .13, 1)]
    return p


def maille(nom, faces, sommets, uvs=None, mats=None):
    me = bpy.data.meshes.new(nom)
    me.from_pydata(sommets, [], faces)
    if uvs:
        c = me.uv_layers.new(name='uv')
        for i, uv in enumerate(uvs):
            c.data[i].uv = uv
    for i, p in enumerate(me.polygons):
        p.use_smooth = True
        if mats:
            p.material_index = mats[i]
    return me


def corps(fmt, N=96):
    R, H, col = FORMATS[fmt]
    p = profil(R, H, col)
    V = [(r * -sin(2 * pi * j / N), r * cos(2 * pi * j / N), z) for r, z, _ in p for j in range(N)]
    imp = [i for i, q in enumerate(p) if q[2] == 0]
    long = [0]
    for a, b in zip(imp, imp[1:]):
        long.append(long[-1] + hypot(p[b][0] - p[a][0], p[b][1] - p[a][1]))
    v = {i: l / long[-1] for i, l in zip(imp, long)}
    F, U, M = [], [], []
    for i in range(len(p) - 1):
        etiq = i in v and i + 1 in v
        for j in range(N):
            k = (j + 1) % N
            F.append((i * N + j, i * N + k, (i + 1) * N + k, (i + 1) * N + j)[::-1])
            a, b = j / N, (j + 1) / N
            va, vb = (v[i], v[i + 1]) if etiq else (0, 0)
            U += [(a, va), (b, va), (b, vb), (a, vb)][::-1]
            M.append(0 if etiq else 1)
    return maille('corps' + fmt, F, V, U, M)


def anneau(ext, trou, z, e, N=40):
    """Plaque percée extrudée ; ext et trou rendent (x, y) pour un angle."""
    V = [(*f(2 * pi * j / N), z + dz) for dz in (0, e) for f in (ext, trou) for j in range(N)]
    F = []
    for j in range(N):
        k = (j + 1) % N
        F += [(2 * N + j, 2 * N + k, 3 * N + k, 3 * N + j)[::-1], (j, k, 2 * N + k, 2 * N + j), (N + j, N + k, 3 * N + k, 3 * N + j)[::-1]]
    return V, F


def languette(fmt):
    R, H, col = FORMATS[fmt]
    z, a, b, d = H / 2 - R * .115, R * .235, R * .36, R * .10
    ov = lambda sx, sy, cy: lambda t: (sx * abs(cos(t)) ** .8 * (1 if cos(t) > 0 else -1), cy + sy * abs(sin(t)) ** .8 * (1 if sin(t) > 0 else -1))
    V, F = anneau(ov(a, b, d), ov(a * .56, b * .36, d + b * .42), z, R * .045)
    n = len(V)  # le rivet, puis l'empreinte de l'ouverture
    for r, h in ((R * .085, 0), (R * .085, R * .075), (0, R * .085)):
        V += [(r * cos(2 * pi * j / 20), r * sin(2 * pi * j / 20) - R * .05, z + h) for j in range(20)]
    F += [(n + i * 20 + j, n + i * 20 + (j + 1) % 20, n + (i + 1) * 20 + (j + 1) % 20, n + (i + 1) * 20 + j) for i in range(2) for j in range(20)]
    n = len(V)
    for k in range(41):
        for q in range(8):
            t, u = 2 * pi * k / 40, 2 * pi * q / 8
            rr = 1 + .055 * cos(u)
            V.append((R * .30 * cos(t) * rr, -R * .36 + R * .235 * sin(t) * rr, H / 2 - R * .13 + R * .014 * sin(u)))
    F += [(n + k * 8 + q, n + k * 8 + (q + 1) % 8, n + (k + 1) * 8 + (q + 1) % 8, n + (k + 1) * 8 + q) for k in range(40) for q in range(8)]
    me = maille('languette' + fmt, F, V)
    me.set_sharp_from_angle(angle=.7)
    return me


def gouttes(t, force, taille):
    """Condensation : deux semis de perles de tailles différentes, en relief."""
    co = t.nodes.new('ShaderNodeTexCoord')
    somme = None
    for ech, seuil in ((taille, .36), (taille * 2.3, .40)):
        v = t.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = ech; v.inputs['Randomness'].default_value = 1
        t.links.new(co.outputs['Object'], v.inputs['Vector'])
        rgb = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(v.outputs['Color'], rgb.inputs[0])
        r = t.nodes.new('ShaderNodeMath'); r.operation = 'MULTIPLY'; r.inputs[1].default_value = seuil
        t.links.new(rgb.outputs[0], r.inputs[0])
        m = t.nodes.new('ShaderNodeMapRange'); m.interpolation_type = 'SMOOTHERSTEP'
        t.links.new(v.outputs['Distance'], m.inputs['Value']); t.links.new(r.outputs[0], m.inputs['From Max'])
        m.inputs['To Min'].default_value, m.inputs['To Max'].default_value = 1, 0
        if somme:
            a = t.nodes.new('ShaderNodeMath'); a.operation = 'MAXIMUM'
            t.links.new(somme, a.inputs[0]); t.links.new(m.outputs[0], a.inputs[1]); somme = a.outputs[0]
        else:
            somme = m.outputs[0]
    b = t.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = force; b.inputs['Distance'].default_value = .012
    t.links.new(somme, b.inputs['Height'])
    return b.outputs[0]


def matiere(nom, image=None, couleur='#d5d9dd', metal=.42, rug=.27, perles=0, taille=26):
    m = bpy.data.materials.new(nom); m.use_nodes = True
    t = m.node_tree; p = t.nodes['Principled BSDF']
    p.inputs['Metallic'].default_value, p.inputs['Roughness'].default_value = metal, rug
    if image:
        i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(image, check_existing=True); i.interpolation = 'Cubic'
        t.links.new(i.outputs[0], p.inputs['Base Color'])
        p.inputs['Coat Weight'].default_value, p.inputs['Coat Roughness'].default_value = .7, .07
    else:
        p.inputs['Base Color'].default_value = lin(couleur)
    if perles:
        n = gouttes(t, perles, taille)
        t.links.new(n, p.inputs['Normal']); t.links.new(n, p.inputs['Coat Normal'])
    return m


class Stock:
    """Mailles et matières partagées : une scène peut poser des centaines de canettes."""

    def __init__(self, dossier, perles=0, taille=26):
        self.d, self.perles, self.taille = dossier, perles, taille
        self.alu = matiere('alu', metal=1, rug=.2)
        self.mailles = {}

    def canette(self, nom, matrice=None):
        fmt = format_de(nom)
        if nom not in self.mailles:
            me = corps(fmt)
            me.materials.append(matiere(nom, f'{self.d}/{nom}.png', perles=self.perles, taille=self.taille)); me.materials.append(self.alu)
            la = bpy.data.meshes.get('languette' + fmt)
            if not la:
                la = languette(fmt); la.materials.append(self.alu)
            self.mailles[nom] = me, la
        me, la = self.mailles[nom]
        o, l = bpy.data.objects.new(nom, me), bpy.data.objects.new('l', la)
        l.parent = o
        for x in (o, l):
            bpy.context.scene.collection.objects.link(x)
        if matrice is not None:
            o.matrix_world = matrice
        return o


def lampe(p, vers, puissance, sx, sy=None, c='#ffffff', visible=False):
    from mathutils import Vector
    l = bpy.data.objects.new('lampe', bpy.data.lights.new('lampe', 'AREA'))
    bpy.context.scene.collection.objects.link(l)
    l.data.energy, l.data.color, l.data.shape, l.data.size, l.data.size_y = puissance, lin(c)[:3], 'RECTANGLE', sx, sy or sx
    l.location, l.visible_camera = p, visible
    l.rotation_euler = (Vector(vers) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    return l


def regler(larg, haut, ech, transparent=False, vue='AgX', aspect='AgX - Medium High Contrast', monde='#000000', force=1):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    pref = bpy.context.preferences.addons['cycles'].preferences
    pref.compute_device_type = 'METAL'; pref.get_devices()
    for d in pref.devices:
        d.use = d.type == 'METAL'
    s.cycles.device, s.cycles.samples, s.cycles.use_denoising = 'GPU', ech, True
    s.render.resolution_x, s.render.resolution_y = larg, haut
    s.render.film_transparent = transparent
    s.render.image_settings.file_format, s.render.image_settings.color_mode = 'PNG', 'RGBA'
    s.view_settings.view_transform = vue
    if aspect:
        s.view_settings.look = aspect
    s.world = s.world or bpy.data.worlds.new('monde'); s.world.use_nodes = True
    f = s.world.node_tree.nodes['Background'].inputs
    f[0].default_value, f[1].default_value = lin(monde), force
    return s


def camera(p, vers, focale=50, haut=None):
    from mathutils import Vector
    s = bpy.context.scene
    o = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s.collection.objects.link(o)
    o.location = p; o.rotation_euler = (Vector(vers) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    o.data.lens = focale; s.camera = o
    return o


def texte(chaine, police, taille, epaisseur, matiere_, biseau=.02, decal=0):
    c = bpy.data.curves.new('t', 'FONT'); c.body, c.size, c.extrude = chaine, taille, epaisseur
    c.font = bpy.data.fonts.load(police, check_existing=True)
    c.bevel_depth, c.bevel_resolution, c.offset = biseau, 4, decal
    c.align_x = 'CENTER'; c.materials.append(matiere_)
    o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o)
    return o
