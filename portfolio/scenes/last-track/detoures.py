# L'ordinateur seul, sur fond transparent, dans la lumière du décor.
# Usage : Blender -b -P detoures.py -- face|ouvert|capot largeur echantillons dossier
# capot : seize vues du capot qui se ferme, puis « dort » (fermé, lumière éteinte). Écrit aussi les coins de l'écran, en fractions de l'image.
import bpy, bmesh, sys, os, math, json, time
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ordinateur import *

A = sys.argv[sys.argv.index('--') + 1:]; VUE, LG, SPP, DOS = A[0], int(A[1]), int(A[2]), A[3]; T0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
BLANC, ORANGE = (1., .94, .86, 1), (.95, .125, 0., 1)

# Écran : de la nuit vide (ouvert) aux trois lumières du travail (presque fermé)
d = Mat('dalle'); uv = d.n('ShaderNodeUVMap'); s = d.n('ShaderNodeSeparateXYZ'); d.l(uv.outputs[0], s.inputs[0])
def rampe(src, *pts):
    r = d.n('ShaderNodeValToRGB'); d.l(src, r.inputs[0])
    for e, (p, c) in zip(r.color_ramp.elements, pts): e.position, e.color = p, c
    return r.outputs[0]
nuit = d.n('ShaderNodeEmission', {'Strength': 1.}); d.l(rampe(s.outputs[1], (0, (.0085, .0125, .036, 1)), (1, (.034, .052, .150, 1))), nuit.inputs[0])
feu = d.n('ShaderNodeEmission', {'Strength': 2.}); d.l(rampe(s.outputs[0], (.60, BLANC), (.69, ORANGE)), feu.inputs[0])
mel = d.n('ShaderNodeMixShader'); d.l(nuit.outputs[0], mel.inputs[1]); d.l(feu.outputs[0], mel.inputs[2]); d.l(mel.outputs[0], d.out.inputs[0])
piv, coins = ordinateur(100, d.m)

def aire(loc, vers, l, p, col, e, parent=None):
    li = bpy.data.lights.new('aire', 'AREA'); li.shape = 'RECTANGLE'; li.size, li.size_y = l, p; li.color = col; li.energy = e
    o = bpy.data.objects.new('aire', li); bpy.context.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(vers) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False
    o.parent = parent; return li
# Ce que l'écran donne au clavier, sans éclaircir l'écran lui-même
lueur = aire((0, -1.05, -.02), (0, -1.05, -1), 2.7, 1.7, (.62, .72, 1.), 0, piv); lueur.spread = math.radians(150)
aire((-7, 1.5, 5), (0, 0, .5), 2.5, 4, (.30, .42, 1.), 420)                  # la lune, à gauche
BARRES = [aire((1.6, 4.4, 2.6), (0, 0, .6), .8, 3.2, (1., .22, .006), 120),            # la barre orange, derrière
          aire((6.5, 2.2, 2.8), (0, 0, .3), 1.2, 3.5, (1., .26, .02), 170),             # son retour sur le flanc droit
          aire((-1.2, 4.4, 1.9), (0, 0, .6), 1.6, 2.2, (1., .94, .86), 24)]            # les barres blanches
aire((3, -7, 6), (0, 0, .3), 7, 3, (.38, .46, 1.), 170)
m = Mat('table', Base_Color=lin('#17131d'), Roughness=.4); bm = bmesh.new(); bmesh.ops.create_grid(bm, size=14); objet('table', bm, m.m).visible_camera = False
sc.world = bpy.data.worlds.new('nuit'); sc.world.use_nodes = True; f = sc.world.node_tree.nodes['Background']; f.inputs[0].default_value = lin('#3b4468'); f.inputs[1].default_value = .6

def camera(azimut, elevation, dist, vise, large, haut, focale):
    a, e = math.radians(azimut), math.radians(elevation); cam = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cam); bpy.context.collection.objects.link(co); sc.camera = co
    co.location = Vector(vise) + dist * Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))); co.rotation_euler = (Vector(vise) - co.location).to_track_quat('-Z', 'Y').to_euler(); cam.lens = focale
    cycles(sc, LG, round(LG * haut / large), SPP, True)
def pose(angle, travail, force=1.):
    'travail : 0 écran vide, 1 trois lumières ; force : 0 quand le Mac dort'
    piv.rotation_euler.x = -math.radians(angle); mel.inputs[0].default_value = travail; feu.inputs['Strength'].default_value = 2. * force
    lueur.energy = 26 * (1 - travail) * force * min(1, max(0, (angle - 12) / 40))
    return [[round(c.x, 4), round(1 - c.y, 4)] for c in (world_to_camera_view(sc, sc.camera, p) for p in coins())]
def rendre(nom): sc.render.filepath = f'{DOS}/{nom}.brut.png'; bpy.ops.render.render(write_still=True)

os.makedirs(DOS, exist_ok=True)
if VUE == 'face':
    camera(0, 7.5, 14, (0, 0, .28), 100, 34, 142); pose(11, 1); rendre('face')
elif VUE == 'ouvert':
    camera(-34, 20, 13, (.0, .15, .88), 100, 82, 100); c = pose(112, 0); rendre('ouvert'); json.dump(c, open(f'{DOS}/ouvert.json', 'w'))
else:
    camera(24, 9, 14, (.05, .22, .86), 100, 72, 114); r = {}
    for i, a in enumerate((110, 102, 94, 86, 78, 70, 62, 54, 46, 39, 32, 26, 20, 14, 8, 1.6)):
        t = min(1, max(0, (47 - a) / 20)); r[f'{i:02d}'] = {'angle': a, 'ecran': pose(a, t * t * (3 - 2 * t))}; rendre(f'capot-{i:02d}')
    pose(0, 1, 0)
    for b in BARRES: b.energy = 0          # la dernière lumière est partie, il ne reste que la lune
    rendre('capot-dort'); json.dump(r, open(f'{DOS}/capot.json', 'w'))
print('RENDU', round(time.time() - T0), 's')
