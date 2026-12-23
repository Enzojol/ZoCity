# Le bord des affiches (une rangée de canettes vue de face, qui se répète) et le bouton du distributeur.
# Blender -b -P bord.py -- <étiquettes> <polices .ttf> <sortie> [échantillons]
import bpy, bmesh, sys, os
from math import pi, sin, cos
from mathutils import Matrix, Euler
bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canette as K
ETIQ, FONTES, SORTIE, *P = sys.argv[sys.argv.index('--') + 1:]
ECH = int(P[0]) if P else 96
s = K.regler(1600, 60, ECH, True, monde='#ffe3bd', force=.5, aspect='AgX - Punchy')
st = K.Stock(ETIQ)
RANGEE = 'goblin-original pow-myrtille escargot-original goblin-coup-de-poing roadie-zero-rappel levier-krach-orange lazy-tiger-original levier-bulle-bleue goblin-pale-mine pow-cerise'.split()
pas = .68
for i in range(-1, 11):
    nom = RANGEE[i % 10]; h = K.FORMATS[K.format_de(nom)][1]
    st.canette(nom, Matrix.Translation(((i - 4.5) * pas, 0, -h / 2)))
cam = K.camera((0, -20, -.12), (0, 0, -.12), 50); cam.data.type = 'ORTHO'; cam.data.ortho_scale = pas * 10
K.lampe((-4, -6, 5), (0, 0, 0), 500, 4, 2, '#ffd9a6'); K.lampe((5, -4, 3), (0, 0, 0), 250, 1, 4, '#9fe6ff')
s.render.filepath = f'{SORTIE}/bord.png'; bpy.ops.render.render(write_still=True)
for o in list(s.collection.objects): bpy.data.objects.remove(o)

def tourne(pts, m, N=128):
    V = [(r * cos(2 * pi * j / N), r * sin(2 * pi * j / N), z) for r, z in pts for j in range(N)]
    F = [(i * N + j, i * N + (j + 1) % N, (i + 1) * N + (j + 1) % N, (i + 1) * N + j) for i in range(len(pts) - 1) for j in range(N)]
    me = K.maille('t', F, V); me.materials.append(m); me.set_sharp_from_angle(angle=.6)
    o = bpy.data.objects.new('t', me); s.collection.objects.link(o); return o
alu = K.matiere('bague', metal=1, rug=.13, couleur='#f4f2ee')
noir = K.matiere('fond', metal=0, rug=.4, couleur='#140d12')
encre = K.matiere('encre', metal=0, rug=.4, couleur='#0f1408')
s = K.regler(720, 720, ECH, True, monde='#ffe2c4', force=.75, vue='Khronos PBR Neutral', aspect='None')
tourne([(1.30, -.2), (1.34, .05), (1.30, .2), (1.22, .27), (1.13, .24), (1.08, .1), (1.07, -.2)], alu); tourne([(1.08, -.15), (0, -.15)], noir)
K.lampe((-3, 4, 6), (0, 0, 0), 420, 2.4, 2.4, '#fff0dc').data.shape = 'DISK'; K.lampe((4, -1, 3), (0, 0, 0), 160, 1, 4, '#ff9a4a')
K.camera((0, -3.6, 8.6), (0, -.02, .1), 112)
for nom, z, lum in (('repos', 0, .05), ('enfonce', -.24, .4)):
    lime = K.matiere('lime', metal=0, rug=.16, couleur='#8fd400'); q = lime.node_tree.nodes['Principled BSDF']
    q.inputs['Coat Weight'].default_value = 1; q.inputs['Coat Roughness'].default_value = .03
    q.inputs['Emission Color'].default_value, q.inputs['Emission Strength'].default_value = K.lin('#b8ff10'), lum
    dome = tourne([(1.03, -.2 + z)] + [(1.03 * cos(a * pi / 40), z + .05 + .42 * sin(a * pi / 40)) for a in range(0, 21)], lime)
    t = K.texte('+1', f'{FONTES}/SairaExtraCondensed-Black.ttf', 2.15, .0, encre, 0)
    t.data.align_y = 'CENTER'; t.data.resolution_u = 24
    t.location = (0, 0, z + .5); t.scale = (1, 1, 1)
    # Le chiffre épouse le dôme
    bpy.context.view_layer.update()
    r = bpy.data.objects.new('chiffre', bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get()))); s.collection.objects.link(r); r.location = t.location
    bpy.data.objects.remove(t)
    bm = bmesh.new(); bm.from_mesh(r.data)
    for axe in ((1, 0, 0), (0, 1, 0)):
        for i in range(-20, 21):
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=[a * i * .05 for a in axe], plane_no=axe)
    bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(r.data); bm.free()
    for v in r.data.vertices:
        d = (v.co.x ** 2 + v.co.y ** 2) ** .5; v.co.z = z + .05 + .42 * max(0, 1 - (d / 1.03) ** 2) ** .5 - r.location.z + .012
    s.render.filepath = f'{SORTIE}/bouton-{nom}.png'; bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(dome); bpy.data.objects.remove(r)
