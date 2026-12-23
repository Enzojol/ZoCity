# Affiche 6 : un téléphone debout, la chambre dans son écran, les canettes qui en débordent. Fond transparent, ombre comprise.
# Blender -b -P fin.py -- <étiquettes> <écran.png> <poses.json> <sortie.png> [échantillons] [échelle %]
import bpy, sys, os, json
from math import pi, radians
from mathutils import Matrix, Quaternion
bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canette as K
ETIQ, ECRAN, POSES, SORTIE, *P = sys.argv[sys.argv.index('--') + 1:]
ECH, PCT = int(P[0]) if P else 128, int(P[1]) if len(P) > 1 else 100
s = K.regler(2700, 1700, ECH, True, monde='#ffc9ae', force=.45, vue='Khronos PBR Neutral', aspect='None')
s.render.resolution_percentage = PCT
st = K.Stock(ETIQ)
C = Matrix.Rotation(pi / 2, 4, 'X')
for nom, x, y, z, a, b, c, d in json.load(open(POSES)):
    st.canette(nom, C @ Matrix.Translation((x, y, z)) @ Quaternion((d, a, b, c)).to_matrix().to_4x4() @ C.inverted())

def plaque(l, h, e, r, m, y, biseau=.12):
    import math
    pts = []
    for cx, cz, a0 in ((l / 2 - r, h / 2 - r, 0), (-l / 2 + r, h / 2 - r, 90), (-l / 2 + r, -h / 2 + r, 180), (l / 2 - r, -h / 2 + r, 270)):
        pts += [(cx + r * math.cos(radians(a0 + t * 90 / 16)), cz + r * math.sin(radians(a0 + t * 90 / 16))) for t in range(17)]
    n = len(pts); V = [(x, yy, z + h / 2) for yy in (y, y + e) for x, z in pts]
    F = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    me = bpy.data.meshes.new('p'); me.from_pydata(V, [], F); me.update()
    uv = me.uv_layers.new(name='uv')
    for f in me.polygons:
        for k in f.loop_indices:
            v = me.vertices[me.loops[k].vertex_index].co; uv.data[k].uv = (v.x / l + .5, v.z / h)
    me.materials.append(m); o = bpy.data.objects.new('p', me); s.collection.objects.link(o)
    if biseau:
        b = o.modifiers.new('b', 'BEVEL'); b.width, b.segments, b.limit_method, b.angle_limit = biseau, 5, 'ANGLE', 1
        for p in me.polygons: p.use_smooth = True
        me.set_sharp_from_angle(angle=radians(50))
    return o
L, H = 8.2, 17.2
coque = K.matiere('coque', couleur='#d8dade', metal=1, rug=.24)
verre = K.matiere('verre', couleur='#05060a', metal=0, rug=.05)
plaque(L, H, 1.0, 1.25, coque, 0, .16)
plaque(L - .28, H - .28, .1, 1.12, verre, -.02, .03).location.z = .14
ecr = bpy.data.materials.new('ecran'); ecr.use_nodes = True; t = ecr.node_tree; p = t.nodes['Principled BSDF']
i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(ECRAN)
t.links.new(i.outputs[0], p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = 1.05
p.inputs['Base Color'].default_value, p.inputs['Roughness'].default_value = (0, 0, 0, 1), .08
plaque(L - .62, H - .62, .02, .95, ecr, -.035, 0).location.z = .31
for z, h in ((11.6, 1.3), (9.6, .8)):  # touches de côté
    b = plaque(.12, h, .3, .05, coque, .35, .02); b.location = (L / 2 + .04, 0, z)
sol = bpy.data.meshes.new('sol'); sol.from_pydata([(-60, -40, 0), (60, -40, 0), (60, 40, 0), (-60, 40, 0)], [], [(0, 1, 2, 3)])
o = bpy.data.objects.new('sol', sol); s.collection.objects.link(o); o.is_shadow_catcher = True
K.lampe((-9, -15, 25), (0, 0, 4), 7200, 4, 4, '#fff0da'); K.lampe((13, -8, 9), (0, 0, 5), 1100, 2, 9, '#ff8f7a'); K.lampe((0, -4, 7), (0, -4, 0), 420, 6, 3, '#ffe0c0')
cam = K.camera((-5.4, -34, 9.5), (-.1, -1.5, 7.35), 55)
cam.data.sensor_fit, cam.data.sensor_height, cam.data.shift_x, cam.data.shift_y = 'VERTICAL', 36, -.4, -.035  # le téléphone à droite, la coulée part vers la gauche
s.render.filepath = SORTIE; bpy.ops.render.render(write_still=True)
