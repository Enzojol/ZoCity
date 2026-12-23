# La ville en vrais matériaux, pour les images des affiches : les mêmes scripts que les modèles du site (dossier blender/),
# sans la cuisson. plan.json vient du registre des lieux. Une unité de modèle = 1 / 0,52 unité de la ville.
import json, math, os, sys
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector

ICI = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
RACINE = os.path.normpath(f'{ICI}/../../../blender')
sys.path[:0] = [RACINE, f'{RACINE}/models']
import lib

K = 1 / .52
PLAN = json.load(open(f'{ICI}/plan.json'))
MODELES = {'experience': 'tower', 'gymzo': 'gym', 'zocity': 'square', 'opensource': 'depot', 'formation': 'school', 'competences': 'workshop', 'interets': 'interests', 'contact': 'post'}
# texte, position et taille (repère du site), couleur
ENSEIGNES = {
    'gym': [('GYMZO', (0, 2.02, 1.942), .42, '#ff8a4a')], 'workshop': [('ATELIER', (0, 2.12, 1.54), .3, '#ffd79a')],
    'post': [('POSTE', (0, 3.27, 1.62), .7, '#ff4a6e')], 'depot': [('DÉPÔT', (0, 2.6, 1.43), .3, '#ffe0a0')],
    'interests': [('LIBRAIRIE', (-2.9, 3.32, 1.42), .32, '#ffdfa8'), ('HOMELAB', (2.9, 1.86, 1.47), .24, '#8effd8')],
}
lineaire = lambda c: lib.srgb(c)


def scene(ech=64, l=1600, h=1000, transparent=False, expo=0.0):
    lib.reset(ech)
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = l, h, 100
    s.render.film_transparent = transparent
    s.view_settings.view_transform = 'Khronos PBR Neutral'
    s.view_settings.exposure = expo
    s.cycles.use_denoising = True
    s.cycles.use_adaptive_sampling = True
    s.cycles.max_bounces = 6
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'
    return s


def matiere(nom, couleur, rug=.7, lum=None, force=0.0, vernis=0.0):
    m = bpy.data.materials.new(nom); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lineaire(couleur)
    b.inputs['Roughness'].default_value = rug
    b.inputs['Coat Weight'].default_value = vernis
    if lum:
        b.inputs['Emission Color'].default_value = lineaire(lum); b.inputs['Emission Strength'].default_value = force
    return m


def ranger(nom, objets):
    """Une collection par bâtiment, hors de la scène : on la pose autant de fois qu'on veut."""
    c = bpy.data.collections.new(nom)
    for o in objets:
        for u in list(o.users_collection): u.objects.unlink(o)
        c.objects.link(o)
    return c


def fusionner(objets):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objets:
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
    bpy.ops.object.convert(target='MESH')
    bpy.ops.object.join()
    return bpy.context.active_object


def texte(t, taille, m, police, epais=.03, biseau=.004):
    cu = bpy.data.curves.new(t, 'FONT')
    cu.body, cu.size, cu.extrude, cu.bevel_depth = t, taille, epais, biseau
    cu.align_x, cu.align_y = 'CENTER', 'CENTER'
    cu.font = bpy.data.fonts.load(police, check_existing=True)
    o = bpy.data.objects.new(t, cu); bpy.context.collection.objects.link(o)
    cu.materials.append(m)
    return o


def batiments(noms, polices, neon=6.0):
    """Construit les modèles demandés et rend {nom: collection}. « filler » en donne dix, filler_0 à filler_9."""
    import importlib
    rend = {}
    lib.bake_export = lib.bake_export_split = lambda *a, **k: None
    for nom in noms:
        lib._MATS.clear(); lib._OBJECTS.clear(); lib._PANES.clear()
        avant = set(bpy.data.objects)
        mod = importlib.import_module(nom)
        mod.bake_export = mod.bake_export_split = lambda *a, **k: None
        mod.build('', 0)
        lib._flush_panes()
        for m in lib._MATS.values():  # du verre qui accroche le ciel, des enduits qui ne sont pas lisses
            b = m.node_tree.nodes['Principled BSDF']
            if m.name.startswith('glass_dark'):
                b.inputs['Roughness'].default_value = .07
            elif b.inputs['Emission Strength'].default_value == 0:
                n = m.node_tree.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 9; n.inputs['Detail'].default_value = 8
                r = m.node_tree.nodes.new('ShaderNodeBump'); r.inputs['Strength'].default_value = .16; r.inputs['Distance'].default_value = .02
                m.node_tree.links.new(n.outputs[0], r.inputs['Height']); m.node_tree.links.new(r.outputs[0], b.inputs['Normal'])
        lampes = [o for o in set(bpy.data.objects) - avant if o.type == 'LIGHT']
        # Une dalle sans épaisseur a deux faces confondues, qui rendent noir : on n'en garde qu'une
        for o in lib._OBJECTS:
            if min(o.dimensions) > 1e-5 or o.name.startswith('panes'): continue
            bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update(); o.modifiers.clear()
            garde = max(bm.faces, key=lambda f: (round(f.calc_area(), 6), sum(f.normal)))
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f is not garde], context='FACES'); bm.to_mesh(o.data); bm.free()
        corps = fusionner(list(lib._OBJECTS)); lib._OBJECTS.clear()
        if nom == 'filler':
            for i in range(10):
                o = corps.copy(); o.data = corps.data.copy(); bpy.context.collection.objects.link(o)
                bm = bmesh.new(); bm.from_mesh(o.data)
                bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.calc_center_median().x - i * 12) > 6], context='FACES')
                bmesh.ops.translate(bm, vec=(-i * 12, 0, 0), verts=bm.verts)
                bm.to_mesh(o.data); bm.free()
                rend[f'filler_{i}'] = ranger(f'filler_{i}', [o])
            bpy.data.objects.remove(corps)
            continue
        plus = []
        for t, (x, y, z), taille, c in ENSEIGNES.get(nom, []):
            o = texte(t, taille, matiere(f'neon{t}', '#000000', lum=c, force=neon), f'{polices}/Unbounded.ttf')
            o.matrix_world = Matrix.Translation((x, -z - .02, y)) @ Matrix.Rotation(math.pi / 2, 4, 'X'); plus.append(o)
        rend[nom] = ranger(nom, [corps, *lampes, *plus])
    return rend


def poser(col, x=0, y=0, z=0, ech=1, tour=0, miroir=False, teinte=None):
    o = bpy.data.objects.new(col.name, None); o.instance_type = 'COLLECTION'; o.instance_collection = col
    bpy.context.scene.collection.objects.link(o)
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(tour, 4, 'Z') @ Matrix.Diagonal((ech, ech, ech, 1))
    if miroir: M = M @ Matrix(((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
    o.matrix_world = M
    if teinte: o.color = lineaire(teinte)
    return o


def maillage(nom, verts, faces, mats, idx=None, lisse=False):
    me = bpy.data.meshes.new(nom); me.from_pydata(verts, [], faces)
    for m in mats: me.materials.append(m)
    if idx is not None: me.polygons.foreach_set('material_index', idx)
    if lisse: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.update()
    o = bpy.data.objects.new(nom, me); bpy.context.collection.objects.link(o)
    return o


def palmier(graine=0, h=2.4, palmes=15):
    """Tronc annelé, palmes à folioles : tient la vue de près."""
    r = np.random.default_rng(graine)
    tronc, vert, sec = matiere('tronc', '#8a5a4a', .9), matiere('palme', '#1f8a68', .45), matiere('palme2', '#3fae7c', .45)
    V, F, I = [], [], []
    pli = .16 * h
    axe = lambda t: Vector((pli * t * t, 0, h * t))
    n, c = 34, 10
    for i in range(n + 1):
        t = i / n; ray = (.075 - .035 * t + (.012 if i % 2 else 0) + .05 * max(0, .08 - t) * 8) * h / 2.4
        for j in range(c):
            a = j / c * 2 * math.pi; p = axe(t); V.append((p.x + ray * math.cos(a), ray * math.sin(a), p.z))
    for i in range(n):
        for j in range(c):
            a, b = i * c + j, i * c + (j + 1) % c
            F.append((a, b, b + c, a + c)); I.append(0)
    tete = axe(1)
    for k in range(palmes):
        a = k * 2.399 + r.uniform(-.2, .2); monte = .95 - 1.15 * (k / palmes) + r.uniform(-.1, .1); L = h * r.uniform(.36, .46)
        d, cote = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        pt = lambda u: tete + d * (L * (u * math.cos(monte * .7) )) + Vector((0, 0, L * (monte * u - 1.0 * u * u)))
        m = 26
        for i in range(1, m):
            u = i / m; p, q = pt(u), pt(min(1, u + .05)); av = (q - p).normalized()
            larg = L * .34 * math.sin(math.pi * min(1, u * .82 + .16)) ** .8 * r.uniform(.85, 1.1)
            for s in (-1, 1):
                bout = p + cote * s * larg * .8 + av * larg * .55 - Vector((0, 0, larg * .45))
                b = len(V); w = av * L * .021
                V += [tuple(p - w), tuple(p + w), tuple(bout)]; F.append((b, b + 1, b + 2)); I.append(1 + (k + i // 9) % 2)
    o = maillage(f'palmier{graine}', V, F, [tronc, vert, sec], I)
    return ranger(f'palmier{graine}', [o])


def arbre():
    tronc, f1, f2 = matiere('ecorce', '#5e4450', .9), matiere('feuille', '#3f9b80', .8), matiere('feuille2', '#6cbd8c', .8)
    obs = []
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=.07, depth=.6, location=(0, 0, .3)); o = bpy.context.active_object; o.data.materials.append(tronc); obs.append(o)
    for x, y, z, r, m in ((0, 0, .95, .5, f1), (.27, -.15, .78, .33, f1), (-.23, .15, .8, .35, f2), (.04, -.06, 1.26, .31, f2)):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=(x, y, z)); o = bpy.context.active_object
        t = bpy.data.textures.new('b', 'CLOUDS'); t.noise_scale = .16
        d = o.modifiers.new('d', 'DISPLACE'); d.texture = t; d.strength = .13; o.data.materials.append(m); obs.append(o)
    return ranger('arbre', [fusionner(obs)])


def rivage(x, z):
    t = x + z
    return x - z + 16 + 1.2 * np.sin(t * .35 + 1) + .6 * np.sin(t * .9)


SOCLE = dict(x0=-19.25, x1=11.25, z0=-11.25, z1=13, bas=-3.4)


def peindre_sol(n=4096):
    """Rues, passages piétons, sable et écume, vus de dessus. Rend (couleur, lumière des lampadaires)."""
    e = SOCLE; X, Z = np.meshgrid(np.linspace(e['x0'], e['x1'], n), np.linspace(e['z1'], e['z0'], n))
    hexa = lambda c: np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)
    sd = rivage(X, Z); mx, mz = np.mod(X, 8) - 4, np.mod(Z, 8) - 4; ax, az = abs(mx), abs(mz)
    bruit = np.random.default_rng(3).random((n, n), np.float32)
    img = np.broadcast_to(hexa('#7d6d92'), (n, n, 3)).copy()                       # trottoirs
    rue = (ax < .75) | (az < .75); img[rue] = hexa('#3a3452')
    carre = (ax < .75) & (az < .75); mask = lambda m, c: img.__setitem__(m, hexa(c))
    h, v = (az < .75) & ~carre, (ax < .75) & ~carre
    mask((h & (ax > 1.3) & (az < .03) & (np.mod(X * 1.1, 1) > .5)) | (v & (az > 1.3) & (ax < .03) & (np.mod(Z * 1.1, 1) > .5)), '#f3c766')
    mask((h & (ax > .78) & (ax < 1.15) & (abs(np.mod(Z * 5, 1) - .5) < .25)) | (v & (az > .78) & (az < 1.15) & (abs(np.mod(X * 5, 1) - .5) < .25)), '#d9d3e6')
    mask(((abs(ax - .77) < .02) & (az > .75)) | ((abs(az - .77) < .02) & (ax > .75)), '#a99bbd')   # bordures
    joint = (~rue) & ((np.mod(X * 2.5, 1) < .035) | (np.mod(Z * 2.5, 1) < .035)); img[joint] *= .86
    sable = sd < 4.9; img[sable] = hexa('#f3cfa4'); mask((sd > 4.6) & (sd < 4.9), '#efe0d6')
    mouille = np.clip((1.5 - sd) / 1.1, 0, 1)[..., None] * sable[..., None]; img = img * (1 - mouille) + hexa('#b98a78') * mouille
    img *= (1 + (bruit - .5) * np.where(sable, .16, .07))[..., None]
    q = lambda a, b: np.exp(-2.2 * (a * a + b * b))
    lum = (np.where(az < .75, q(np.mod(X + 4, 8) - 4, mz), 0) + np.where(ax < .75, q(mx, np.mod(Z + 4, 8) - 4), 0)) * (sd > 4.9)
    return np.clip(img, 0, 1), lum


def image(nom, rgb, donnees=False):
    h, l = rgb.shape[:2]; px = np.ones((h, l, 4), np.float32); px[..., :3] = rgb if rgb.ndim == 3 else rgb[..., None]
    i = bpy.data.images.new(nom, l, h); i.colorspace_settings.name = 'Non-Color' if donnees else 'sRGB'
    i.pixels.foreach_set(px.ravel()); i.pack(); return i


def ville(polices, lieux=True, n=4096, neon=6.0, plate=False):
    """Toute la ville sur son socle, dans l'unité des modèles (multiplier le plan par K). plate : sans les bâtiments."""
    e = SOCLE; obs = {}
    B = {} if plate else batiments([*MODELES.values(), 'filler'], polices, neon)
    # Relief : la plage plonge sous l'eau
    N = 200; xs, zs = np.linspace(e['x0'], e['x1'], N), np.linspace(e['z0'], e['z1'], N)
    def haut(x, z):
        s = rivage(x, z); k = np.clip(s / 4, 0, 1); g = np.clip(-s / 7, 0, 1)
        return np.where(s >= 4, 0, np.where(s >= 0, -.24 * (1 - k * k * (3 - 2 * k)), -.24 - 1.5 * g * g * (3 - 2 * g)))
    V = [(x * K, -z * K, float(haut(x, z)) * K) for z in zs for x in xs]
    F = [(j * N + i, (j + 1) * N + i, (j + 1) * N + i + 1, j * N + i + 1) for j in range(N - 1) for i in range(N - 1)]
    sol = matiere('sol', '#ffffff', .55); nt = sol.node_tree; b = nt.nodes['Principled BSDF']
    rgb, lum = peindre_sol(n)
    for img, entree in ((image('sol', rgb), 'Base Color'), (image('halos', np.clip(lum, 0, 1), True), None)):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img
        if entree: nt.links.new(t.outputs[0], b.inputs[entree])
        else:
            m = nt.nodes.new('ShaderNodeMath'); m.operation = 'MULTIPLY'; m.inputs[1].default_value = .55
            nt.links.new(t.outputs[0], m.inputs[0]); nt.links.new(m.outputs[0], b.inputs['Emission Strength'])
            b.inputs['Emission Color'].default_value = lineaire('#ff9a4a')
    o = maillage('sol', V, F, [sol], lisse=True); uv = o.data.uv_layers.new()
    co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    li = np.empty(len(o.data.loops), int); o.data.loops.foreach_get('vertex_index', li)
    u = np.stack([(co[li, 0] / K - e['x0']) / (e['x1'] - e['x0']), 1 - (-co[li, 1] / K - e['z0']) / (e['z1'] - e['z0'])], 1)
    u[:, 1] = 1 - u[:, 1]; u[:, 1] = 1 - u[:, 1]
    uv.data.foreach_set('uv', u.ravel().astype(np.float32)); obs['sol'] = o
    # Tranche du socle, mer en volume
    terre, roche, lisere = matiere('terre', '#8d5f6c', .9), matiere('roche', '#34204f', .8), matiere('lisere', '#d9c9d6', .7)
    coins = [(e['x0'], e['z0']), (e['x0'], e['z1']), (e['x1'], e['z1']), (e['x1'], e['z0']), (e['x0'], e['z0'])]
    for (x0, z0), (x1, z1) in zip(coins, coins[1:]):
        t = np.linspace(0, 1, 120); x, z = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t; h = haut(x, z)
        for m, a, c in ((terre, h, h - .32), (roche, h - .32, h * 0 + e['bas'] + .28), (lisere, h * 0 + e['bas'] + .28, h * 0 + e['bas'])):
            VV = [(xx * K, -zz * K, yy * K) for xx, zz, yy in zip(x, z, a)] + [(xx * K, -zz * K, yy * K) for xx, zz, yy in zip(x, z, c)]
            maillage('tranche', VV, [(i, i + 120, i + 121, i + 1) for i in range(119)], [m])
    mer = matiere('mer', '#45c8c2', .12); bm_ = mer.node_tree.nodes['Principled BSDF']; nt = mer.node_tree
    geo, rampe = nt.nodes.new('ShaderNodeVertexColor'), nt.nodes.new('ShaderNodeTexNoise'); geo.layer_name = 'teinte'
    rampe.inputs['Scale'].default_value = 1.6; rampe.inputs['Detail'].default_value = 5
    bo = nt.nodes.new('ShaderNodeBump'); bo.inputs['Strength'].default_value = .35; bo.inputs['Distance'].default_value = .12
    tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'], rampe.inputs['Vector'])
    nt.links.new(rampe.outputs[0], bo.inputs['Height']); nt.links.new(bo.outputs[0], bm_.inputs['Normal']); nt.links.new(geo.outputs[0], bm_.inputs['Base Color'])
    M = 420; xs, zs = np.linspace(e['x0'], e['x1'], M), np.linspace(e['z0'], e['z1'], M); XX, ZZ = np.meshgrid(xs, zs); s = rivage(XX, ZZ)
    a, c, d = (np.array(lineaire(q)[:3]) for q in ('#6fe0d2', '#2f8fb4', '#33387f'))
    p = np.clip(-s / 13, 0, 1)[..., None]; teinte = np.where(p < .45, a + (c - a) * p / .45, c + (d - c) * (p - .45) / .55)
    tt = XX + ZZ; ec = np.clip(1 - abs(s - .55 - np.sin(tt * .3) * .18 - .12 * np.sin(tt * 2.3)) / .3, 0, 1)[..., None] ** .6
    teinte = teinte * (1 - ec) + np.array([1, .93, .9]) * ec
    o = maillage('mer', [(x * K, -z * K, -.18 * K) for z in zs for x in xs], [(j * M + i, (j + 1) * M + i, (j + 1) * M + i + 1, j * M + i + 1) for j in range(M - 1) for i in range(M - 1) if s[j, i] < 2.4], [mer], lisse=True)
    at = o.data.color_attributes.new('teinte', 'FLOAT_COLOR', 'POINT'); cc = np.ones((M * M, 4), np.float32); cc[:, :3] = teinte.reshape(-1, 3); at.data.foreach_set('color', cc.ravel())
    for (x0, z0), (x1, z1) in zip(coins[:2], coins[1:3]):                            # l'eau vue en coupe
        t = np.linspace(0, 1, 160); x, z = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t; h = haut(x, z); g = h < -.19
        n0 = Vector((-1, 0, 0)) if x0 == x1 else Vector((0, -1, 0))
        VV = [(xx * K + n0.x * .02, -zz * K + n0.y * .02, -.18 * K) for xx, zz in zip(x, z)] + [(xx * K + n0.x * .02, -zz * K + n0.y * .02, min(-.18, yy) * K) for xx, zz, yy in zip(x, z, h)]
        maillage('coupe', VV, [(i, i + 160, i + 161, i + 1) for i in range(159) if g[i] or g[i + 1]], [matiere('coupe', '#37b5c4', .15, '#2a9fc0', .35)])
    if plate: return B, obs
    for l in PLAN['lieux']:
        if lieux is True or l['id'] in (lieux or []):
            x, _, z = l['center']; obs[l['id']] = poser(B[MODELES[l['id']]], x * K, -z * K, .02, tour=0)
    # Une copie de matériau de mur par teinte : les immeubles de fond sont neutres dans leur modèle
    for v, x, z, c in PLAN['fond']:
        src = B[f'filler_{v % 10}'].objects[0]; o = src.copy(); o.data = src.data.copy(); bpy.context.scene.collection.objects.link(o)
        for i, m in enumerate(o.data.materials):
            if m.name.split('.')[0] in ('wall', 'base', 'slab', 'roof', 'tiles'):
                mm = m.copy(); bb = mm.node_tree.nodes['Principled BSDF'].inputs['Base Color']; bb.default_value = [p * q for p, q in zip(bb.default_value, lineaire(c))]; o.data.materials[i] = mm
        T = Matrix.Translation((x * K, -z * K, .02))
        o.matrix_world = T @ (Matrix(((0, -1, 0, 0), (-1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))) if v >= 10 else Matrix())
    pal = [palmier(i) for i in range(3)]; arb = arbre()
    for i, (x, z, s, r) in enumerate(PLAN['palmiers']): poser(pal[i % 3], x * K, -z * K, -.05, s * 1.12, r)
    for x, z, s, r in PLAN['arbres']: poser(arb, x * K, -z * K, 0, s * 1.05, r)
    mat_, tampon = matiere('mat', '#cfc6de', .4), matiere('ampoule', '#000000', lum='#ffc487', force=14)
    for x, z in PLAN['lampes']:
        lib._OBJECTS.clear(); lib.cyl('l', .02, .85, (x * K, -z * K, .42), mat_, verts=6); bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=.055, location=(x * K, -z * K, .87)); bpy.context.active_object.data.materials.append(tampon)
    for x, z, c, r in PLAN['parasols']:
        bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=.62, depth=.26, location=(x * K, -z * K, .62), rotation=(.14, 0, r)); bpy.context.active_object.data.materials.append(matiere('toile', c, .8))
        lib.cyl('p', .018, .95, (x * K, -z * K, .2), mat_, verts=6)
    lib._OBJECTS.clear()
    bois = matiere('bois', '#a5624a', .8)                                             # ponton
    g = Matrix.Translation((-7.6 * K, -7.6 * K, .03)) @ Matrix.Rotation(math.pi / 4, 4, 'Z')
    for i in range(30):
        o = lib.box('planche', (.31, 1.05, .07), (0, 0, 0), bois, .01); o.matrix_world = g @ Matrix.Translation(((-5.3 + i * .185) * K, 0, 0))
    for i in range(6):
        for s in (-.25, .25): o = lib.cyl('pieu', .05, 1.2, (0, 0, 0), bois, verts=8); o.matrix_world = g @ Matrix.Translation(((-.4 - i * .92) * K, s * K, -.4))
    voile, coque = matiere('voile', '#fff3e6', .7), matiere('coque', '#ff7a59', .4)
    for x, z, s, r in ((-15.2, 7.0, 2.6, .5), (-12.4, 10.2, 2.1, 2.2)):
        g = Matrix.Translation((x * K, -z * K, -.3)) @ Matrix.Rotation(r, 4, 'Z') @ Matrix.Diagonal((s, s, s, 1))
        o = maillage('coque', [(-.5, 0, .16), (.62, 0, .18), (0, .17, .16), (0, -.17, .16), (-.4, 0, -.05), (.4, 0, -.05), (-.5, .12, .16), (-.5, -.12, .16)], [(6, 2, 1, 5, 4), (7, 4, 5, 1, 3), (6, 4, 7), (6, 7, 3, 1, 2)], [coque]); o.matrix_world = g
        o = maillage('voile', [(-.08, 0, .24), (-.55, .1, .26), (-.08, 0, 1.6), (0, 0, .24), (.55, .08, .26), (0, 0, 1.4)], [(0, 1, 2), (3, 4, 5)], [voile]); o.matrix_world = g
    lib._OBJECTS.clear()
    m = matiere('lettres', '#ffd7c9', .6)                                             # le nom sur le socle
    o = texte('ENZO JOLIVET', 1.75, m, f'{polices}/Unbounded.ttf', .02, 0); o.matrix_world = Matrix.Translation((-4 * K, -13.02 * K, -2.05 * K)) @ Matrix.Rotation(math.pi / 2, 4, 'X'); o.data.space_character = 1.18
    o = texte('ZOCITY', 1.75, m, f'{polices}/Unbounded.ttf', .02, 0); o.matrix_world = Matrix.Translation((-19.27 * K, 4.7 * K, -2.05 * K)) @ Matrix.Rotation(-math.pi / 2, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'X'); o.data.space_character = 1.18
    return B, obs


def camera(oeil, vise, focale=50, ortho=None, decale=(0, 0)):
    c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); bpy.context.scene.collection.objects.link(o)
    o.location = oeil; o.rotation_euler = (Vector(vise) - Vector(oeil)).to_track_quat('-Z', 'Y').to_euler()
    c.lens, c.clip_end, c.shift_x, c.shift_y = focale, 2000, *decale
    if ortho: c.type, c.ortho_scale = 'ORTHO', ortho
    bpy.context.scene.camera = o; return o


def soleil(vers, couleur='#ffa86e', force=3.4, angle=1.2):
    l = bpy.data.lights.new('soleil', 'SUN'); l.color, l.energy, l.angle = lineaire(couleur)[:3], force, math.radians(angle)
    o = bpy.data.objects.new('soleil', l); bpy.context.scene.collection.objects.link(o); o.rotation_euler = Vector(vers).to_track_quat('Z', 'Y').to_euler(); return o


def ciel(bas='#6f4a8c', haut='#6d6fc4', force=.85, sommet=.6):
    w = bpy.data.worlds.new('ciel'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; fond = nt.nodes['Background']
    tc, sep, r = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeSeparateXYZ'), nt.nodes.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = lineaire(bas), lineaire(haut); r.color_ramp.elements[1].position = sommet
    nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], r.inputs[0]); nt.links.new(r.outputs[0], fond.inputs[0]); fond.inputs[1].default_value = force


def rendre(chemin):
    bpy.context.scene.render.filepath = chemin; bpy.ops.render.render(write_still=True)
