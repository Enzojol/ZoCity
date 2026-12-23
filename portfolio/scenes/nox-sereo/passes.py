"""Outils Blender communs : maillages lus en npz, rendu en passes, passes rangées en npz."""
import bpy, os, numpy as np
from mathutils import Matrix, Vector, Euler

def vide():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.use_denoising = True
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
        for d in pr.devices: d.use = True
        sc.cycles.device = 'GPU'
    except Exception as e: print('CPU', e)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 0
    return sc
def matiere(nom, gris=.8, rough=.9, emission=None):
    m = bpy.data.materials.new(nom); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (gris,) * 3 + (1,); b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = .2
    if emission: b.inputs['Emission Color'].default_value = (1, 1, 1, 1); b.inputs['Emission Strength'].default_value = emission
    return m
def objet(nom, v, f, idx, mat, lisse=True, M=None):
    me = bpy.data.meshes.new(nom); me.from_pydata([tuple(map(float, p)) for p in v] if len(v) < 5000 else [], [], [list(map(int, q)) for q in f] if len(v) < 5000 else [])
    if len(v) >= 5000:
        me.vertices.add(len(v)); me.vertices.foreach_set('co', np.asarray(v, 'f4').ravel())
        n = len(f); k = np.asarray(f).shape[1]; me.loops.add(n * k); me.loops.foreach_set('vertex_index', np.asarray(f, 'i4').ravel())
        me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, n * k, k)); me.update(calc_edges=True)
    o = bpy.data.objects.new(nom, me); bpy.context.collection.objects.link(o); me.materials.append(mat); o.pass_index = idx
    if lisse: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if M is not None: o.matrix_world = M
    return o
def boite(nom, c, t, idx, mat, bord=.01, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c, rotation=rot); o = bpy.context.object; o.name = nom; o.scale = t
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bord: m = o.modifiers.new('b', 'BEVEL'); m.width = bord; m.segments = 4
    o.data.materials.append(mat); o.pass_index = idx; bpy.ops.object.shade_smooth_by_angle(angle=.7); return o
def tourne(nom, profil, c, idx, mat, n=64):
    v, f = [], []
    for r, z in profil: v += [(c[0] + r * np.cos(a), c[1] + r * np.sin(a), c[2] + z) for a in np.linspace(0, 2 * np.pi, n, endpoint=False)]
    for i in range(len(profil) - 1): f += [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for j in range(n)]
    return objet(nom, v, f, idx, mat)
def lampe(nom, type, loc, vers, energie, taille, groupe):
    l = bpy.data.lights.new(nom, type); l.energy = energie
    if type == 'AREA': l.shape = 'RECTANGLE'; l.size, l.size_y = taille if hasattr(taille, '__len__') else (taille, taille)
    elif type == 'SUN': l.angle = taille
    else: l.shadow_soft_size = taille
    o = bpy.data.objects.new(nom, l); bpy.context.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(vers) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.lightgroup = groupe; return o
def camera(loc, vers, focale=50, ortho=None, decal=(0, 0)):
    c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); bpy.context.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(vers) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); c.lens = focale; c.shift_x, c.shift_y = decal
    if ortho: c.type = 'ORTHO'; c.ortho_scale = ortho
    bpy.context.scene.camera = o; return o
def rendre(sortie, w, h, groupes, ech=64):
    sc = bpy.context.scene; vl = bpy.context.view_layer; r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; sc.cycles.samples = ech; r.film_transparent = True
    for p in ('position', 'normal', 'object_index', 'z', 'uv'): setattr(vl, 'use_pass_' + p, True)
    for g in groupes: vl.lightgroups.add(name=g)
    s = r.image_settings
    try: s.media_type = 'MULTI_LAYER_IMAGE'
    except Exception: pass
    s.file_format = 'OPEN_EXR_MULTILAYER'; s.color_depth = '32'
    exr = sortie + '.exr'; r.filepath = exr; bpy.ops.render.render(write_still=True)
    import OpenImageIO as oiio
    f = oiio.ImageInput.open(exr); noms, a = [], []
    while True:
        sp = f.spec(); noms += list(sp.channelnames); a.append(np.asarray(f.read_image(format='float')).reshape(sp.height, sp.width, sp.nchannels))
        if not f.seek_subimage(f.current_subimage() + 1, 0): break
    a = np.concatenate(a, -1); print('CANAUX', noms); d = {}
    def prend(cle, *suff):
        i = [next(k for k, n in enumerate(noms) if cle in n and n.lower().endswith('.' + s)) for s in suff]; return a[..., i]
    d['P'] = prend('Position', 'x', 'y', 'z'); d['N'] = prend('Normal', 'x', 'y', 'z'); d['uv'] = prend('UV', 'u', 'v'); d['id'] = prend('Object Index', 'x')[..., 0].round().astype('u1')
    for g in groupes: d[g] = prend('Combined_' + g, 'r')[..., 0]
    d['cam'] = np.array(bpy.context.scene.camera.matrix_world)
    print({k: v.shape for k, v in d.items()}); np.savez(sortie + '.npz', **{k: v.astype('f4') if v.dtype.kind == 'f' else v for k, v in d.items()}); os.remove(exr)
