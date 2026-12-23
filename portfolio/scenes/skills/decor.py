# Le décor du monde Skills, avec les mêmes objets que le GLB : murs laqués, arche de tubes, moquette à poils longs.
# Blender -b -P decor.py -- <decalques.png> <cadres.json> <dossier des étiquettes .png> <sortie.png> [échantillons] [échelle %]
import bpy, sys, os
import numpy as np
from math import sin, cos, pi, radians
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import objets as O
from objets import T, Rx, Rz, BANDES, COQUES, lin, pave, conge, tour, tube, maille
from moquette import moquette

DEC, CADRES, ET, OUT, *PLUS = sys.argv[sys.argv.index('--') + 1:]
C, SC = bpy.context, bpy.context.scene
O.tout(DEC, CADRES)
F = O.fondre(list(O.PIECES))
for o in F.values():
    o.hide_render = True
lab = {n: O.etiquette(f'{ET}/{n}.png') for n in (*COQUES, 'garde-fou')}


def laque(c, rug=.12, vernis=1, lum=0):
    m, t, p = O.arbre(f'laque{c}{lum}')
    p.inputs['Emission Color'].default_value, p.inputs['Emission Strength'].default_value = lin(c), lum
    p.inputs['Base Color'].default_value = lin(c)
    t.links.new(O.plage(t, O.bruit(t, 2.2, 5), .3, .75, rug, rug + .14), p.inputs['Roughness'])
    p.inputs['Coat Weight'].default_value, p.inputs['Coat Roughness'].default_value = vernis, .05
    return m


def ajouter(mesh, m, M=None):
    o = bpy.data.objects.new('o', mesh)
    C.collection.objects.link(o)
    if M is not None:
        o.matrix_world = M
    for p in mesh.polygons:
        p.use_smooth = True
    mesh.set_sharp_from_angle(angle=radians(38))
    mesh.materials.append(m)
    return o


# ---------- Mur, arche, moquette ----------
MUR, CX, R0, PAS, RT = 5.6, .35, 3.0, .365, .172
ajouter(maille([(-14, MUR, -1), (14, MUR, -1), (14, MUR, 12), (-14, MUR, 12)], [(0, 1, 2, 3)]), laque('#ffc400', .22, .4))
for i, c in enumerate(BANDES[::-1]):
    r = R0 + i * PAS
    p = [(CX - r, MUR - .2, -.3), (CX - r, MUR - .2, .3)] + [(CX - r * cos(pi * k / 40), MUR - .2, .7 + r * sin(pi * k / 40)) for k in range(41)] + [(CX + r, MUR - .2, .3), (CX + r, MUR - .2, -.3)]
    ajouter(tube(p, RT, 20, 2), laque(c, lum=.16))


def tapis(x, y):
    """Au pied du mur, chaque tube continue en bande de moquette."""
    b = np.floor((np.abs(x - CX) - (MUR - y) * .13 - R0 + PAS / 2) / PAS).astype(int)
    col = np.tile(lin('#ffc21a')[:3], (len(x), 1))
    for i, c in enumerate(BANDES[::-1]):
        col[b == i] = lin(c)[:3]
    return col


moquette(620000, (-7.2, 7.4, -2, MUR), tapis)
ajouter(maille([(-14, -9, 0), (14, -9, 0), (14, MUR, 0), (-14, MUR, 0)], [(0, 1, 2, 3)]), laque('#a85f00', .8, 0))


# ---------- Mise en place ----------
def pose(noeuds, M, teinte=None, mats=None):
    return O.exemplaire(F, noeuds, M, teinte, mats)


def cartouche(n, M):
    return pose(['cartouche', 'cartouche-etiquette', 'cartouche-contacts'], M, COQUES[n], {'cartouche-etiquette': lab[n]})


SOL = .06
CONSOLE = T(0, -.62, SOL)
pose(['console', 'bouton-marche', 'bouton-ejecter', 'voyant'], CONSOLE)
cartouche('proxmox-ops', CONSOLE @ T(0, .12, .80))
TELE = T(0, 2.3, .86)
pose(['tele', 'dalle', 'antenne'], TELE)
ajouter(pave(2.35, 1.15, .16, [(0, -.1)] + conge(.06, .86), 7), laque('#ef3b1c', .1), T(.45, 3.05, 0))
ajouter(tour([(.95, -.1), (.95, 1.62), (.93, 1.68), (.87, 1.70)], 72), laque('#ff6fa8', .1), T(-3.35, 1.9, 0))
cartouche('tailscale-ops', T(-3.32, 1.75, 1.70) @ Rz(17) @ Rx(-3))
ajouter(tour([(.95, -.1), (.95, 1.22), (.93, 1.28), (.87, 1.30)], 72), laque('#12a87c', .1), T(3.95, 1.75, 0))
cartouche('lasttrack', T(3.92, 1.6, 1.30) @ Rz(-17) @ Rx(-3))
for x, a, c in ((-2.85, 22, '#2743e0'), (2.8, -18, '#ff7a12')):
    ajouter(pave(.86, .42, .1, [(0, -.1)] + conge(.05, .52), 7), laque(c, .1), T(x, .1, 0) @ Rz(a))
cartouche('fandom-kb', T(-2.85, .1, .52) @ Rz(22) @ Rx(-6))
cartouche('homelab', T(2.8, .1, .52) @ Rz(-18) @ Rx(-6))
pose(['manette', 'bouton-oui', 'bouton-non'], T(-3.0, -1.2, SOL + .06) @ Rz(17) @ Rx(9))
pose(['adaptateur', 'adaptateur-etiquette', 'adaptateur-contacts', 'adaptateur-voyant'], T(3.05, -1.05, SOL + .02) @ Rz(-11) @ Rx(-8), None, {'adaptateur-etiquette': lab['garde-fou']})
noir = laque('#0d0a18', .3, .4)
ajouter(tube([(-3.18, -.58, .3), (-3.4, -.35, .2), (-4.1, -.3, .15), (-4.5, -.9, .15), (-3.9, -1.75, .15), (-2.5, -1.95, .16), (-1.7, -2.05, .16), (-1.25, -2.0, .32), (-1.22, -1.85, .36)], .045, 10, 10), noir)
ajouter(tour([(.07, 0), (.075, .22), (.12, .24), (.13, .34)], 16), noir, T(-1.22, -2.12, .36) @ Rx(-90))
ajouter(tube([(1.2, .75, .4), (1.7, 1.1, .2), (2.4, 1.1, .16), (2.95, 1.7, .18), (2.95, 2.6, .5), (2.4, 4.0, .9)], .045, 10, 10), noir)

# Dalle allumée
m, t, p = O.arbre('dalle')
co = t.nodes.new('ShaderNodeUVMap')
co.uv_map = 'uv'
im = t.nodes.new('ShaderNodeTexImage')
im.image = bpy.data.images.load(f'{ET}/dalle.png')
t.links.new(co.outputs[0], im.inputs[0])
t.links.new(im.outputs[0], p.inputs['Emission Color'])
p.inputs['Emission Strength'].default_value = 1.25
p.inputs['Base Color'].default_value = (.004, .004, .01, 1)
p.inputs['Roughness'].default_value = .08
p.inputs['Specular IOR Level'].default_value = .35


# ---------- Lumière et cadre ----------
def lampe(p, q, w, sx, sy, c='#ffffff'):
    l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA'))
    C.collection.objects.link(l)
    l.data.energy, l.data.color, l.data.shape, l.data.size, l.data.size_y = w, lin(c)[:3], 'RECTANGLE', sx, sy
    l.location, l.visible_camera = p, False
    l.rotation_euler = (Vector(q) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    return l


lampe((-6.5, -5, 8.5), (0, .3, 1), 980, 1.6, 1.6, '#fff4e4')
lampe((8.5, 1.5, 4.5), (.5, .6, 1.2), 380, .6, 3.5, '#ffb0c8')
lampe((-8, 3, 4), (0, 1, 1.5), 260, .6, 3, '#9ab0ff')
lampe((0, -9, 1.6), (0, 0, 1), 70, 8, .8, '#e6e2ff').visible_glossy = False
lampe((-4.5, 1.5, 7.5), (.3, 5.5, 2.2), 330, 2.5, .5, '#fffaf0')
lampe((0, 1.5, 2.6), (0, -1.6, .9), 60, 2.4, 1.2, '#4a5cff')
SC.world = bpy.data.worlds.new('w')
SC.world.use_nodes = True
f = SC.world.node_tree.nodes['Background'].inputs
f[0].default_value, f[1].default_value = lin('#ffcf90'), .16
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
C.collection.objects.link(cam)
SC.camera = cam
cam.location = (0, -17.2, 4.5)
cam.rotation_euler = Vector((0, 1, -.1455)).to_track_quat('-Z', 'Y').to_euler()
cam.data.lens = 70
cam.data.dof.use_dof, cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = True, 17.3, .8
SC.render.resolution_x, SC.render.resolution_y = 1920, 1080
SC.render.resolution_percentage = int(PLUS[1]) if len(PLUS) > 1 else 100
SC.render.engine = 'CYCLES'
p = C.preferences.addons['cycles'].preferences
p.compute_device_type = 'METAL'
p.get_devices()
for d in p.devices:
    d.use = True
SC.cycles.device, SC.cycles.use_denoising = 'GPU', True
SC.cycles.samples = int(PLUS[0]) if PLUS else 256
SC.view_settings.view_transform = 'Khronos PBR Neutral'
SC.render.filepath = OUT
bpy.ops.render.render(write_still=True)
