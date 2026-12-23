# Affiche 2 : l'intérieur du distributeur, de face. Les lettres du titre sont rangées dans les cases, comme les canettes.
# Blender -b -P mur.py -- <étiquettes> <polices .ttf> <sortie.png> <large|haut> [échantillons] [échelle %]
import bpy, sys, os, random
from math import sin, cos, pi, radians
from mathutils import Matrix, Euler
bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canette as K
ETIQ, FONTES, SORTIE, FORME, *P = sys.argv[sys.argv.index('--') + 1:]
ECH, PCT = int(P[0]) if P else 96, int(P[1]) if len(P) > 1 else 100
LARGE = FORME == 'large'
s = K.regler(2400 if LARGE else 1170, 1434 if LARGE else 2532, ECH, monde='#fff3dc', force=.10, vue='Khronos PBR Neutral', aspect='None')
s.render.resolution_percentage, s.view_settings.exposure = PCT, .55
random.seed(5)
CASE, PROF = (1.8, 3.0) if LARGE else (1.06, 3.0)
# De haut en bas : (contenu, hauteur libre, hauteur de la réglette du dessous) ; la réglette haute reçoit le texte
RANGS = [('canettes', 2.2, .34), ('FAUSSES', 2.02, .34), ('MARQUES', 2.02, .86), ('canettes', 2.1, .34)] if LARGE else \
    [('vide', 1.9, .34), ('canettes', 2.05, .34), ('FAUSSES', 2.3, .34), ('MARQUES', 2.3, 2.35), ('canettes', 2.05, .34), ('canettes', 2.05, .34)]
st = K.Stock(ETIQ, perles=.25, taille=22)
TOUT = 'goblin-original pow-myrtille levier-krach-orange escargot-original goblin-coup-de-poing roadie-zero-rappel lazy-tiger-original levier-bulle-bleue fahrenheit-framboise-burpee pow-cerise escargot-abricot goblin-pale-mine levier-dette-citron roadie-original lazy-tiger-sieste-coco goblin-mangue-mutante fahrenheit-peche-gainage escargot-sans-sucre'.split()

def matiere(nom, c, rug=.35, metal=0, vernis=0, lum=0):
    m = K.matiere(nom, couleur=c, metal=metal, rug=rug); p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Coat Weight'].default_value, p.inputs['Coat Roughness'].default_value = vernis, .05
    p.inputs['Emission Color'].default_value, p.inputs['Emission Strength'].default_value = K.lin(c), lum
    return m

def boite(x0, x1, y0, y1, z0, z1, m, biseau=0):
    me = bpy.data.meshes.new('b')
    me.from_pydata([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    me.materials.append(m); o = bpy.data.objects.new('b', me); s.collection.objects.link(o)
    if biseau:
        b = o.modifiers.new('b', 'BEVEL'); b.width, b.segments = biseau, 3
        for p in me.polygons: p.use_smooth = True
    return o

fond, tole, rail = matiere('fond', '#f3e3c4', .55), matiere('tole', '#e9d3ae', .4, vernis=.3), matiere('rail', '#3a1c22', .7)
papier, encre, rouge, chrome = matiere('papier', '#fff4dd', .55), matiere('encre', '#1b1016', .5), matiere('rouge', '#c40812', .3, vernis=1), matiere('chrome', '#d9dee2', .12, 1)
nuit, or_ = matiere('nuit', '#12183a', .3, vernis=.8), matiere('or', '#ffc53d', .4, lum=.5)
L = CASE * 7; X0 = -L / 2; HT = sum(a + b for _, a, b in RANGS)
boite(X0 - 4, -X0 + 4, PROF, PROF + .1, -2, HT + 3, fond)

helice = bpy.data.curves.new('h', 'CURVE'); helice.dimensions = '3D'; helice.bevel_depth = .022
sp = helice.splines.new('POLY'); sp.points.add(119)
for i, p in enumerate(sp.points):
    t = i / 119; a = t * 4 * 2 * pi - pi / 2
    p.co = (.40 * cos(a), -.05 + t * (PROF - .3), .47 + .40 * sin(a), 1)
helice.materials.append(chrome)

n = 0
z = HT
for r, (quoi, libre, regle) in enumerate(RANGS):
    z -= libre
    boite(X0 - 3, -X0 + 3, -.1, PROF, z - .07, z, tole)
    boite(X0 - 3, -X0 + 3, -.22, -.1, z - regle, z + .03, rail, .03)
    boite(X0 - 3, -X0 + 3, -.1, 1.2, z - regle, z, tole)
    K.lampe((0, .05, z - regle - .05), (0, 1.3, z - regle - 2), 150 * L / 10, L + 3, .22, '#fff4e0')
    K.lampe((-L * .3, -3.4, z + libre * 1.1), (0, .8, z + .6), 60 * L / 10, L * .6, .5, '#ffdcae')
    for c in range(7):
        x = X0 + CASE * (c + .5)
        if regle < .5:
            boite(x - CASE * .46, x + CASE * .46, -.25, -.2, z - .31, z - .02, papier, .025)
            code = K.texte(f'{"ABCDEF"[r]}{c + 1}', f'{FONTES}/SairaExtraCondensed-Black.ttf', .27, .004, encre, 0); code.data.align_x = 'LEFT'
            code.location = (x - CASE * .41, -.256, z - .26); code.rotation_euler = (pi / 2, 0, 0)
        if quoi == 'vide' or (LARGE and r == 0 and c < 2):
            continue
        if quoi != 'canettes':
            t = K.texte(quoi[c], f'{FONTES}/Saira{"Semi" if LARGE else "Extra"}Condensed-Black.ttf', 4.05 if LARGE else 3.5, .17, rouge, .045)
            t.location = (x, .8, z + .05); t.rotation_euler = (pi / 2, 0, radians(random.uniform(-5, 5)))
            bpy.context.view_layer.update(); t.scale.x = min(1, CASE * .97 / t.dimensions.x)
            continue
        k = 2 if LARGE else 1
        for i in range(k):
            xx = x + (i - (k - 1) / 2) * CASE / k; nom = TOUT[n % len(TOUT)]; n += 1
            hc = K.FORMATS[K.format_de(nom)][1]
            for d in range(3):
                st.canette(nom, Matrix.Translation((xx, .42 + d * .86, z + hc / 2 + .01)) @ Euler((0, 0, random.uniform(-.22, .22))).to_matrix().to_4x4())
            h = bpy.data.objects.new('h', helice); s.collection.objects.link(h); h.location = (xx, .1, z)
    z -= regle
W = L + .5 if LARGE else L + .06
H = W * s.render.resolution_y / s.render.resolution_x
haut_vue = HT - .95 if LARGE else HT - .1
bas_vue = haut_vue - H
print('VUE', W, H, 'total', HT)
cam = K.camera((0, -30, (haut_vue + bas_vue) / 2 + .9), (0, 0, (haut_vue + bas_vue) / 2 + .02), 35)
cam.data.sensor_fit = 'VERTICAL' if not LARGE else 'HORIZONTAL'
cam.data.lens = cam.data.sensor_width * 29.4 / W if LARGE else cam.data.sensor_height * 29.4 / H
K.lampe((-9, -14, haut_vue + 6), (0, 0, HT / 2), 700, 5, 5, '#ffcf8e')
s.render.filepath = SORTIE
bpy.ops.render.render(write_still=True)
