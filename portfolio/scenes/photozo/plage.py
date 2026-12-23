# Les tirages de vacances : la ville de ZoCity vue de l'eau.
# Blender -b ville.blend -P plage.py -- sortie.png <plage|voile|midi> [échantillons] [échelle %]
# ville.blend est la scène montée par ../zocity/ville.py ; tirages.py et affiches.py en font ensuite des tirages.
import os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'zocity'))
from ville import *

SORTIE, VUE, *PLUS = sys.argv[sys.argv.index('--') + 1:]
SOIR = dict(ciel=('#ff9f86', '#5a6fc8', .9), soleil=((-.75, -.1, .28), '#ffb27a', 4.5, .8), nuages='#ffd9b4', eau='#2f7fa8', expo=.2)
JOUR = dict(ciel=('#a9e2f2', '#0f5fc4', .95, .5), soleil=((-.45, -.62, .62), '#fff1d6', 5.2, .5), nuages='#ffffff', eau='#12a5b8', expo=.05)
# taille, œil, point visé, focale, lumière, palmiers en plus (x, y, échelle, tour)
VUES = {
    'plage': ((1800, 1260), (-17.5, -15, 1.5), (-2.7, -.2, 1.5), 40, SOIR, ()),
    'voile': ((1240, 1500), (-17.5, -15, 1.4), (-8.05, -6.1, 1.95), 56, SOIR, ((-9.9, -4.9, 1.75, 2.9),)),
    'midi': ((1600, 1200), (-11.4, -14.6, 1.0), (-4.6, -4.6, 1.75), 34, JOUR, ()),
}
taille, oeil, vise, focale, L, palmiers = VUES[VUE]
s = bpy.context.scene
for o in list(s.objects):
    if o.type == 'CAMERA' or o.type == 'LIGHT' and o.data.type == 'SUN' or o.name.startswith('coupe'): bpy.data.objects.remove(o)
s.render.engine = 'CYCLES'
pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
for d in pr.devices: d.use = d.type == 'METAL'
s.cycles.device = 'GPU'
s.cycles.samples, s.cycles.use_denoising = int(PLUS[0]) if PLUS else 72, True
(s.render.resolution_x, s.render.resolution_y), s.render.resolution_percentage = taille, int(PLUS[1]) if len(PLUS) > 1 else 100
s.render.film_transparent, s.view_settings.exposure = False, L['expo']
s.render.image_settings.file_format, s.render.image_settings.color_mode = 'PNG', 'RGB'

z = -.21 * K
maillage('large', [(-900, -900, z), (900, -900, z), (900, 900, z), (-900, 900, z)], [(0, 1, 2, 3)], [matiere('large', L['eau'], .1)])
for i, (x, y, e, r) in enumerate(palmiers): poser(bpy.data.collections[f'palmier{i % 3}'], x * K, y * K, -.1, e, r)
ciel(*L['ciel']); soleil(*L['soleil'])
if L is SOIR:  # la voile prend le soleil à travers sa toile
    for m in bpy.data.materials:
        if m.name.startswith('voile'): b = m.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = lineaire('#fff2de'); b.inputs['Emission Strength'].default_value = .42
# Des nuages étirés, éclairés par en dessous
nt = s.world.node_tree; fond = nt.nodes['Background']; degrade = fond.inputs[0].links[0].from_socket
tc, etire, bruit, seuil, m = (nt.nodes.new('ShaderNode' + n) for n in ('TexCoord', 'Mapping', 'TexNoise', 'MapRange', 'Mix'))
etire.inputs['Scale'].default_value = (2.2, 2.2, 13); bruit.inputs['Scale'].default_value, bruit.inputs['Detail'].default_value = 1.7, 7
seuil.inputs['From Min'].default_value, seuil.inputs['From Max'].default_value, seuil.inputs['To Max'].default_value = .5, .72, .8
m.data_type = 'RGBA'; m.inputs[7].default_value = lineaire(L['nuages'])
nt.links.new(tc.outputs['Generated'], etire.inputs[0]); nt.links.new(etire.outputs[0], bruit.inputs['Vector']); nt.links.new(bruit.outputs[0], seuil.inputs['Value'])
nt.links.new(seuil.outputs[0], m.inputs[0]); nt.links.new(degrade, m.inputs[6]); nt.links.new(m.outputs[2], fond.inputs[0])

camera(tuple(v * K for v in oeil), tuple(v * K for v in vise), focale)
rendre(os.path.abspath(SORTIE))
