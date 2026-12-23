# Affiche 1 : les canettes qui tombent, éclairées comme la rue du décor (nuit bleue, distributeur chaud).
# Blender -b -P chute.py -- <étiquettes> <sortie> [échantillons] [taille]
import bpy, sys, os
from mathutils import Matrix, Euler
bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canette as K
ETIQ, SORTIE, *P = sys.argv[sys.argv.index('--') + 1:]
ECH, T = int(P[0]) if P else 96, int(P[1]) if len(P) > 1 else 760
s = K.regler(T, T, ECH, True, monde='#0f4a5c', force=.55)
st = K.Stock(ETIQ, perles=.55, taille=17)
K.camera((0, -7.2, 0), (0, 0, 0), 148)
K.lampe((-3, -2.2, -2.4), (0, 0, 0), 420, 1.6, 3, '#ffa24a')
K.lampe((3.4, -1, 3), (0, 0, 0), 190, 1, 4, '#7fe4ff')
K.lampe((-2.5, 2.4, 2.5), (0, 0, 0), 160, 3, 1, '#39b8d8')
K.lampe((.6, -5, 1.4), (0, 0, 0), 95, .7, 3.6, '#ffe9cf')
POSES = {'goblin-original': (.5, .62, .3), 'pow-cerise': (-.95, -.5, -.18), 'levier-dette-citron': (.35, 1.15, -.1), 'escargot-original': (-.55, .9, .25), 'lazy-tiger-original': (1.0, -.35, .15)}
for nom, (x, y, z) in POSES.items():
    o = st.canette(nom, Euler((x, y, z)).to_matrix().to_4x4())
    s.render.filepath = f'{SORTIE}/chute-{nom.split("-")[0]}.png'
    bpy.ops.render.render(write_still=True)
    for q in (*o.children, o):
        bpy.data.objects.remove(q)
