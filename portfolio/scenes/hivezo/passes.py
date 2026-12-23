import bpy, sys, os, math, mathutils, numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import figurine as F

A = sys.argv[sys.argv.index('--') + 1 :]
out = A[0]
noms = A[1:]
VUE = {
    'reunion': (12, 8),
    'repas': (-7, 7),
    'formation': (-20, 8),
    'sport': (16, 6),
    'appel': (-14, 4),
    'trajet': (-24, 6),
    'demarche': (18, 6),
    'medical': (-22, 5),
    'sortie': (8, 8),
    'important': (-26, 8),
    'concentration': (10, 2),
}
for n in noms:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'METAL'
    p.get_devices()
    [setattr(d, 'use', True) for d in p.devices]
    s.cycles.device = 'GPU'
    s.cycles.samples = 32
    s.cycles.use_denoising = True
    s.render.film_transparent = True
    s.render.resolution_x = s.render.resolution_y = 1500
    s.cycles.pixel_filter_type = 'BOX'
    s.cycles.filter_width = 0.01 if False else 1
    s.world = bpy.data.worlds.new('w')
    s.world.use_nodes = True
    s.world.node_tree.nodes['Background'].inputs[0].default_value = (0.12, 0.12, 0.12, 1)
    e, ms = F.charger(n, rond=0 if n in F.BRUT or n in ('demarche', 'concentration') else 0.01)
    az, el = VUE[n]
    e.rotation_euler = (0, 0, math.radians(az))
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    pts = np.array([o.matrix_world @ v.co for o in ms for v in o.data.vertices])
    c = (pts.min(0) + pts.max(0)) / 2
    cam = bpy.data.cameras.new('c')
    cam.type = 'PERSP'
    cam.lens = 90
    o = bpy.data.objects.new('c', cam)
    s.collection.objects.link(o)
    s.camera = o
    d = mathutils.Vector((0, -math.cos(math.radians(el)), math.sin(math.radians(el))))
    o.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    o.location = mathutils.Vector(c) + d * 5
    bpy.context.view_layer.update()
    loc, _ = o.camera_fit_coords(dg, [x for q in pts[:: 1 + len(pts) // 20000] for x in q])
    o.location = loc + d * 0.35 * np.linalg.norm(pts.max(0) - pts.min(0)) / 2
    H = np.linalg.norm(pts.max(0) - pts.min(0))

    def L(loc, en, sz):
        l = bpy.data.lights.new('l', 'AREA')
        l.energy = en * H * H
        l.size = sz * H
        q = bpy.data.objects.new('l', l)
        q.location = mathutils.Vector(c) + mathutils.Vector(loc) * H
        s.collection.objects.link(q)
        q.rotation_euler = (mathutils.Vector(c) - q.location).to_track_quat('-Z', 'Y').to_euler()

    L((-1.1, -1.7, 1.0), 42, 0.5)
    L((1.5, 0.2, 0.7), 9, 0.4)
    vl = bpy.context.view_layer
    vl.use_pass_normal = vl.use_pass_position = vl.use_pass_diffuse_color = vl.use_pass_z = True
    s.render.image_settings.media_type = 'MULTI_LAYER_IMAGE'
    s.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'
    s.render.filepath = f'{out}/{n}.exr'
    bpy.ops.render.render(write_still=True)
    import OpenImageIO as oi

    ch = []
    aa = []
    k0 = 0
    while True:
        b = oi.ImageBuf(f'{out}/{n}.exr', k0, 0)
        if k0 >= b.nsubimages:
            break
        ch += list(b.spec().channelnames)
        aa.append(b.get_pixels(oi.FLOAT))
        k0 += 1
    a = np.concatenate(aa, -1)
    print('CANAUX', n, a.shape, ch if n == noms[0] else '', flush=True)
    g = lambda k, cs: np.stack([a[..., [i for i, x in enumerate(ch) if k in x and x.endswith('.' + q)][0]] for q in cs], -1)
    np.savez_compressed(
        f'{out}/{n}.npz',
        rgba=g('Combined', 'RGBA'),
        nor=g('Normal', 'XYZ'),
        pos=g('Position', 'XYZ'),
        alb=g('Diffuse Color', 'RGB') if any('Diffuse Color' in x for x in ch) else g('DiffCol', 'RGB'),
        az=az,
        cam=np.array(o.matrix_world),
    )
    os.remove(f'{out}/{n}.exr')
