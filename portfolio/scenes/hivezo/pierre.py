"""Maçonnerie du donjon : blocs usés, voussoirs, dalles, fer forgé, laiton, flammes. Partagé par toutes les scènes Hivezo."""

import os, bpy, bmesh, math, random, mathutils
from mathutils import Vector as V, noise

_mats = {}
_blocs = {}
PIERRE = os.environ.get('PIERRE', '')


def scene(l, h, ech, exposition=0, brouillon=1.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear()
    _blocs.clear()
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'METAL'
    p.get_devices()
    [setattr(d, 'use', True) for d in p.devices]
    s.cycles.device = 'GPU'
    s.cycles.samples = ech
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 5
    s.cycles.sample_clamp_indirect = 4
    s.render.resolution_x = int(l * brouillon)
    s.render.resolution_y = int(h * brouillon)
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    s.view_settings.exposure = exposition
    s.world = bpy.data.worlds.new('w')
    s.world.use_nodes = True
    fond(0.004, 0.006, 0.012)
    return s


def fond(r, g, b):
    bpy.context.scene.world.node_tree.nodes['Background'].inputs[0].default_value = (r, g, b, 1)


def pierre(nom='pierre', a=(0.075, 0.088, 0.115), b=(0.17, 0.175, 0.185), brosse=(0.46, 0.47, 0.48), forte=1.0):
    if nom in _mats:
        return _mats[nom]
    m = _mats[nom] = bpy.data.materials.new(nom)
    m.use_nodes = True
    t = m.node_tree
    N = t.nodes
    L = t.links
    B = N['Principled BSDF']
    oi = N.new('ShaderNodeObjectInfo')
    x = N.new('ShaderNodeTexCoord')
    vm = N.new('ShaderNodeVectorMath')
    vm.operation = 'MULTIPLY_ADD'
    L.new(oi.outputs['Random'], vm.inputs[1])
    vm.inputs[1].default_value = (0, 0, 0)
    g = N.new('ShaderNodeNewGeometry')
    n = N.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 2.3
    n.inputs['Detail'].default_value = 9
    n.inputs['Roughness'].default_value = 0.66
    L.new(g.outputs['Position'], n.inputs['Vector'])
    s = N.new('ShaderNodeMath')
    s.operation = 'MULTIPLY_ADD'
    L.new(oi.outputs['Random'], s.inputs[0])
    s.inputs[1].default_value = 0.7
    L.new(n.outputs['Fac'], s.inputs[2])
    r = N.new('ShaderNodeMapRange')
    r.inputs[1].default_value = 0.35
    r.inputs[2].default_value = 1.2
    L.new(s.outputs[0], r.inputs[0])
    c = N.new('ShaderNodeMix')
    c.data_type = 'RGBA'
    L.new(r.outputs[0], c.inputs['Factor'])
    c.inputs[6].default_value = (*a, 1)
    c.inputs[7].default_value = (*b, 1)
    ao = N.new('ShaderNodeAmbientOcclusion')
    ao.inputs['Distance'].default_value = 0.12
    ao.samples = 6
    p = N.new('ShaderNodeMath')
    p.operation = 'POWER'
    p.inputs[1].default_value = 2.2
    L.new(ao.outputs['AO'], p.inputs[0])
    l = N.new('ShaderNodeMix')
    l.data_type = 'RGBA'
    L.new(p.outputs[0], l.inputs['Factor'])
    l.inputs[6].default_value = (0.006, 0.007, 0.010, 1)
    L.new(c.outputs[2], l.inputs[7])
    n2 = N.new('ShaderNodeTexNoise')
    n2.inputs['Scale'].default_value = 11
    n2.inputs['Detail'].default_value = 10
    n2.inputs['Roughness'].default_value = 0.7
    L.new(g.outputs['Position'], n2.inputs['Vector'])
    pt = N.new('ShaderNodeMath')
    pt.operation = 'MULTIPLY_ADD'
    L.new(n2.outputs['Fac'], pt.inputs[0])
    pt.inputs[1].default_value = 0.10
    L.new(g.outputs['Pointiness'], pt.inputs[2])
    q = N.new('ShaderNodeMapRange')
    q.inputs[1].default_value = 0.575
    q.inputs[2].default_value = 0.66
    q.inputs[4].default_value = 0.75 * forte
    L.new(pt.outputs[0], q.inputs[0])
    d = N.new('ShaderNodeMix')
    d.data_type = 'RGBA'
    L.new(q.outputs[0], d.inputs['Factor'])
    L.new(l.outputs[2], d.inputs[6])
    d.inputs[7].default_value = (*brosse, 1)
    L.new(d.outputs[2], B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.78
    B.inputs['Specular IOR Level'].default_value = 0.35
    n3 = N.new('ShaderNodeTexNoise')
    n3.inputs['Scale'].default_value = 38
    n3.inputs['Detail'].default_value = 8
    L.new(g.outputs['Position'], n3.inputs['Vector'])
    vo = N.new('ShaderNodeTexVoronoi')
    vo.inputs['Scale'].default_value = 3.1
    vo.feature = 'DISTANCE_TO_EDGE'
    L.new(g.outputs['Position'], vo.inputs['Vector'])
    vr = N.new('ShaderNodeMapRange')
    vr.inputs[2].default_value = 0.018
    L.new(vo.outputs[0], vr.inputs[0])
    ad = N.new('ShaderNodeMath')
    ad.operation = 'ADD'
    L.new(n2.outputs['Fac'], ad.inputs[0])
    k = N.new('ShaderNodeMath')
    k.operation = 'MULTIPLY_ADD'
    L.new(n3.outputs['Fac'], k.inputs[0])
    k.inputs[1].default_value = 0.35
    k3 = N.new('ShaderNodeMath')
    k3.operation = 'MULTIPLY'
    k3.inputs[1].default_value = 0.12
    L.new(vr.outputs[0], k3.inputs[0])
    L.new(k3.outputs[0], k.inputs[2])
    L.new(k.outputs[0], ad.inputs[1])
    # grain de la vraie pierre peinte, projeté sur les trois axes
    im = N.new('ShaderNodeTexImage')
    im.image = bpy.data.images.load(PIERRE, check_existing=True)
    im.projection = 'BOX'
    im.projection_blend = 0.3
    mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (0.42, 0.42, 0.42)
    L.new(g.outputs['Position'], mp.inputs[0])
    L.new(mp.outputs[0], im.inputs[0])
    gr = N.new('ShaderNodeRGBToBW')
    L.new(im.outputs[0], gr.inputs[0])
    gm = N.new('ShaderNodeMapRange')
    gm.inputs[1].default_value = 0.10
    gm.inputs[2].default_value = 0.42
    gm.inputs[3].default_value = 0.35
    gm.inputs[4].default_value = 1.75
    L.new(gr.outputs[0], gm.inputs[0])
    gx = N.new('ShaderNodeMix')
    gx.data_type = 'RGBA'
    gx.blend_type = 'MULTIPLY'
    gx.inputs['Factor'].default_value = 1
    L.new(c.outputs[2], gx.inputs[6])
    L.new(gm.outputs[0], gx.inputs[7])
    L.new(gx.outputs[2], l.inputs[7])
    gh = N.new('ShaderNodeMath')
    gh.operation = 'MULTIPLY_ADD'
    L.new(gm.outputs[0], gh.inputs[0])
    gh.inputs[1].default_value = 0.9
    L.new(ad.outputs[0], gh.inputs[2])
    ad = gh
    bu = N.new('ShaderNodeBump')
    bu.inputs['Strength'].default_value = 0.8
    bu.inputs['Distance'].default_value = 0.05
    L.new(ad.outputs[0], bu.inputs['Height'])
    L.new(bu.outputs[0], B.inputs['Normal'])
    return m


def metal(nom, coul, rug=0.42, brosse=(0.5, 0.47, 0.42), met=1.0):
    if nom in _mats:
        return _mats[nom]
    m = _mats[nom] = bpy.data.materials.new(nom)
    m.use_nodes = True
    t = m.node_tree
    N = t.nodes
    L = t.links
    B = N['Principled BSDF']
    g = N.new('ShaderNodeNewGeometry')
    n = N.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 9
    n.inputs['Detail'].default_value = 8
    L.new(g.outputs['Position'], n.inputs['Vector'])
    ao = N.new('ShaderNodeAmbientOcclusion')
    ao.inputs['Distance'].default_value = 0.05
    ao.samples = 6
    l = N.new('ShaderNodeMix')
    l.data_type = 'RGBA'
    L.new(ao.outputs['AO'], l.inputs['Factor'])
    l.inputs[6].default_value = (0.004, 0.003, 0.003, 1)
    l.inputs[7].default_value = (*coul, 1)
    q = N.new('ShaderNodeMapRange')
    q.inputs[1].default_value = 0.52
    q.inputs[2].default_value = 0.62
    q.inputs[4].default_value = 0.6
    L.new(g.outputs['Pointiness'], q.inputs[0])
    d = N.new('ShaderNodeMix')
    d.data_type = 'RGBA'
    L.new(q.outputs[0], d.inputs['Factor'])
    L.new(l.outputs[2], d.inputs[6])
    d.inputs[7].default_value = (*brosse, 1)
    L.new(d.outputs[2], B.inputs['Base Color'])
    r = N.new('ShaderNodeMapRange')
    r.inputs[3].default_value = rug - 0.15
    r.inputs[4].default_value = rug + 0.25
    L.new(n.outputs['Fac'], r.inputs[0])
    L.new(r.outputs[0], B.inputs['Roughness'])
    B.inputs['Metallic'].default_value = met
    v = N.new('ShaderNodeTexVoronoi')
    v.inputs['Scale'].default_value = 9
    L.new(g.outputs['Position'], v.inputs['Vector'])
    bu = N.new('ShaderNodeBump')
    bu.inputs['Strength'].default_value = 0.5
    bu.inputs['Distance'].default_value = 0.02
    L.new(v.outputs[0], bu.inputs['Height'])
    L.new(bu.outputs[0], B.inputs['Normal'])
    return m


def lien(me, mat, loc=(0, 0, 0), rot=(0, 0, 0), ech=(1, 1, 1)):
    o = bpy.data.objects.new('p', me)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    o.scale = ech
    if mat and not me.materials:
        me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    return o


def _use(co, h, r, g):
    q = V([max(-h[i] + r, min(h[i] - r, co[i])) for i in range(3)])
    d = co - q
    if d.length > 1e-6:
        co = q + d.normalized() * r * (1 if d.length > r * 0.2 else d.length / r)
    k = noise.noise(co * 2.2 + g) * 0.030 + noise.noise(co * 7 + g) * 0.014
    c = noise.noise(co * 1.7 + g * 1.7)
    n = (
        d.normalized()
        if d.length > 1e-6
        else V([1 if abs(abs(co[i]) - h[i]) < 1e-4 and co[i] > 0 else (-1 if abs(abs(co[i]) - h[i]) < 1e-4 else 0) for i in range(3)])
    )
    if d.length > r * 0.8 and c > 0.18:
        k -= (c - 0.18) * 0.22  # éclats aux arêtes
    return co + n * k


def bloc(dx, dy, dz, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), rnd=random, usure=0.045):
    k = (round(dx, 2), round(dy, 2), round(dz, 2), rnd.randrange(5), usure, mat.name if mat else '')
    if k not in _blocs:
        bm = bmesh.new()
        h = (dx / 2, dy / 2, dz / 2)
        g = V((rnd.random() * 50, rnd.random() * 50, rnd.random() * 50))

        # grille par face, plus serrée près des arêtes
        def axe(L):
            n = max(4, min(16, int(L / 0.09)))
            r = min(0.4, usure * 1.6 / L)
            return [0, r * 0.35, r * 0.7, r] + [r + (1 - 2 * r) * i / n for i in range(1, n)] + [1 - r, 1 - r * 0.7, 1 - r * 0.35, 1]

        A = [axe(2 * h[i]) for i in range(3)]
        vs = {}

        def vt(i, j, l):
            if (i, j, l) not in vs:
                vs[i, j, l] = bm.verts.new(
                    _use(
                        V((-h[0] + 2 * h[0] * A[0][i], -h[1] + 2 * h[1] * A[1][j], -h[2] + 2 * h[2] * A[2][l])),
                        h,
                        min(usure, min(h) * 0.9),
                        g,
                    )
                )
            return vs[i, j, l]

        a, b, c = [len(q) - 1 for q in A]
        for i in range(a):
            for j in range(b):
                bm.faces.new((vt(i, j, 0), vt(i, j + 1, 0), vt(i + 1, j + 1, 0), vt(i + 1, j, 0)))
                bm.faces.new((vt(i, j, c), vt(i + 1, j, c), vt(i + 1, j + 1, c), vt(i, j + 1, c)))
        for i in range(a):
            for l in range(c):
                bm.faces.new((vt(i, 0, l), vt(i + 1, 0, l), vt(i + 1, 0, l + 1), vt(i, 0, l + 1)))
                bm.faces.new((vt(i, b, l), vt(i, b, l + 1), vt(i + 1, b, l + 1), vt(i + 1, b, l)))
        for j in range(b):
            for l in range(c):
                bm.faces.new((vt(0, j, l), vt(0, j, l + 1), vt(0, j + 1, l + 1), vt(0, j + 1, l)))
                bm.faces.new((vt(a, j, l), vt(a, j + 1, l), vt(a, j + 1, l + 1), vt(a, j, l + 1)))
        me = bpy.data.meshes.new('bloc')
        bm.to_mesh(me)
        bm.free()
        _blocs[k] = me
    return lien(_blocs[k], mat, loc, rot)


def ogive(l, hd, n=60, k=1.0):
    """contour d'un arc brisé de largeur l, naissance à hd ; k=1 arc équilatéral. Rend les points (x,z) de gauche à droite"""
    R = l * k
    c = R - l / 2
    top = math.sqrt(R * R - c * c)
    pts = []
    a0 = math.pi
    a1 = math.pi - math.acos(c / R)
    for i in range(n // 2 + 1):
        a = a0 + (a1 - a0) * i / (n // 2)
        pts.append((c + R * math.cos(a), hd + R * math.sin(a)))
    return pts + [(-x, z) for x, z in pts[::-1][1:]], hd + top


def dans_ogive(x, z, l, hd, marge=0, k=1.0):
    if z < hd:
        return abs(x) < l / 2 + marge
    R = l * k + marge
    c = l * k - l / 2
    return (abs(x) + c) ** 2 + (z - hd) ** 2 < R * R


def voussoirs(l, hd, ep, prof, mat, place, rnd, k=1.0, n=12):
    """place(x,y,z,angle) pose un bloc dans le repère du mur"""
    pts, _ = ogive(l + ep, hd, 200, k=(l * k + ep / 2) / (l + ep))
    D = [0]
    for a, b in zip(pts, pts[1:]):
        D.append(D[-1] + math.dist(a, b))
    for i in range(n):
        s = (i + 0.5) / n * D[-1]
        j = max(1, next(q for q in range(len(D)) if D[q] >= s))
        a, b = pts[j - 1], pts[j]
        t = math.atan2(b[1] - a[1], b[0] - a[0])
        place(*[(a[q] + b[q]) / 2 for q in (0, 1)], t, bdim=(D[-1] / n * 1.0 - 0.015, prof, ep * 1))


def noirfond(y, l=40):
    me = bpy.data.meshes.new('n')
    me.from_pydata([(-l, y, -9), (l, y, -9), (l, y, 30), (-l, y, 30)], [], [(0, 1, 2, 3)])
    m = bpy.data.materials.new('n')
    m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.004, 0.005, 0.008, 1)
    return lien(me, m)


def lampe(loc, en, coul, rayon=0.08, typ='POINT', vers=None, taille=1):
    l = bpy.data.lights.new('l', typ)
    l.energy = en
    l.color = coul
    if typ == 'AREA':
        l.size = taille
    else:
        l.shadow_soft_size = rayon
    if typ == 'SPOT':
        l.spot_size = taille
        l.spot_blend = 0.8
    o = bpy.data.objects.new('l', l)
    o.location = loc
    bpy.context.scene.collection.objects.link(o)
    if vers is not None:
        o.rotation_euler = (V(vers) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def camera(loc, vers, mm=35, ortho=None, rx=0, ry=0):
    c = bpy.data.cameras.new('c')
    o = bpy.data.objects.new('c', c)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.scene.camera = o
    o.location = loc
    o.rotation_euler = (V(vers) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
    if ortho:
        c.type = 'ORTHO'
        c.ortho_scale = ortho
    else:
        c.lens = mm
    c.shift_x = rx
    c.shift_y = ry
    return o


def image_plan(fichier, l, h, loc, rot, emission=0, additif=False, courbe=0, ondes=0):
    im = bpy.data.images.load(fichier, check_existing=True)
    bm = bmesh.new()
    n = 24
    uv = bm.loops.layers.uv.new()
    G = [
        [
            bm.verts.new(
                (
                    (i / n - 0.5) * l,
                    -courbe * (4 * (j / n - 0.5) ** 2) * l - ondes * math.sin(i / n * 7 + j / n * 3) * 0.02,
                    (j / n - 0.5) * h,
                )
            )
            for j in range(n + 1)
        ]
        for i in range(n + 1)
    ]
    for i in range(n):
        for j in range(n):
            f = bm.faces.new((G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]))
            for lo, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                lo[uv].uv = (a / n, b / n)
    me = bpy.data.meshes.new('img')
    bm.to_mesh(me)
    bm.free()
    m = bpy.data.materials.new('img')
    m.use_nodes = True
    t = m.node_tree
    N = t.nodes
    L = t.links
    x = N.new('ShaderNodeTexImage')
    x.image = im
    x.extension = 'CLIP'
    if additif:
        N.remove(N['Principled BSDF'])
        e = N.new('ShaderNodeEmission')
        e.inputs[1].default_value = emission
        L.new(x.outputs[0], e.inputs[0])
        tr = N.new('ShaderNodeBsdfTransparent')
        a = N.new('ShaderNodeAddShader')
        L.new(e.outputs[0], a.inputs[0])
        L.new(tr.outputs[0], a.inputs[1])
        L.new(a.outputs[0], N['Material Output'].inputs[0])
    else:
        B = N['Principled BSDF']
        L.new(x.outputs[0], B.inputs['Base Color'])
        L.new(x.outputs[1], B.inputs['Alpha'])
        B.inputs['Roughness'].default_value = 0.85
    o = lien(me, m, loc, rot)
    if additif:
        o.visible_shadow = False
        o.visible_diffuse = False
        o.visible_glossy = False
    return o


def texte(t, police, taille, mat, loc, rot=(0, 0, 0), ep=0.03, biseau=0.008, ech=(1, 1, 1)):
    c = bpy.data.curves.new('t', 'FONT')
    c.font = bpy.data.fonts.load(police, check_existing=True)
    c.body = t
    c.size = taille
    c.extrude = ep
    c.bevel_depth = biseau
    c.bevel_resolution = 2
    c.align_x = 'CENTER'
    c.align_y = 'CENTER'
    c.materials.append(mat)
    o = bpy.data.objects.new('t', c)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (math.pi / 2 + rot[0], rot[1], rot[2])
    o.scale = ech
    return o


def rendre(f, **k):
    s = bpy.context.scene
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGBA' if k.get('alpha') else 'RGB'
    s.render.film_transparent = bool(k.get('alpha'))
    s.render.filepath = f
    bpy.ops.render.render(write_still=True)
