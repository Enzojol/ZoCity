"""La chambre : dormeur, drap simulé, table de chevet, téléphone. chambre.py -- <sortie> <largeur> <echantillons>"""
import bpy, sys, numpy as np; from math import *
from mathutils import Matrix, Vector, Euler
import os; sys.path.insert(0, os.path.dirname(__file__)); from passes import *
a = sys.argv[sys.argv.index('--') + 1:]; sortie, W, ech = a[0], int(a[1]), int(a[2]); LARGE = 'large' in a; ICI = os.path.dirname(os.path.abspath(__file__))
sc = vide(); lin, bois, mur, verre = matiere('lin', .85), matiere('bois', .6), matiere('mur', .5), matiere('ecran', .1, .3)
MUR, LIT, OREILLER, TETE, DRAP, TABLE, TEL, ECRAN, RIDEAU, SOL, COL = range(1, 12)

# le lit
boite('matelas', (1.0, .48, .42), (2.3, .98, .24), LIT, lin, .06); boite('cadre', (1.0, .48, .22), (2.36, 1.04, .2), COL, bois, .02)
boite('chevet', (-.27, .48, .62), (.07, 1.12, 1.25), COL, bois, .025); 
for y in (-.08, 1.04): tourne('montant', [(0, 0), (.05, 0), (.05, .5), (.035, .52), (.055, .58), (.035, .64), (.045, 1.0), (.045, 1.18), (.03, 1.2), (.03, 1.22), (.065, 1.27), (.075, 1.33), (.05, 1.4), (.018, 1.43), (0, 1.44)], (-.27, y, 0), COL, bois)

# la tête, couchée sur le dos et tournée vers la table
e = .172 if LARGE else .135; d = np.load(ICI + '/dormeur.npz')
base = Matrix(((0, -1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))          # y du modèle (sommet) vers -x, x du modèle vers y
R = Matrix.Rotation(radians(-3 if LARGE else -14), 4, 'Y') @ Matrix.Rotation(radians(16 if LARGE else 60), 4, 'X') @ base
T = Matrix.Translation((.075, .34, .795) if LARGE else (.09, .36, .705)) @ R @ Matrix.Scale(e, 4)
tete = objet('tete', d['v'], d['f'], TETE, lin, M=T)
bouche = T @ Vector((0, -.56, .85)); print('BOUCHE', bouche[:])

# l'oreiller, creusé par la tête
n = 220; u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n), indexing='ij'); V, F = [], []
bosse = (1 - np.abs(u) ** 3.2).clip(0) ** .48 * (1 - np.abs(v) ** 3.2).clip(0) ** .48
coin = np.exp(-((np.abs(u) - .95) ** 2 + (np.abs(v) - .95) ** 2) * 5); ang = np.arctan2(1 - np.abs(v), 1 - np.abs(u))
pli = .010 * coin * np.sin(ang * 16) + .006 * np.sin(9 * u + 5 * v * v) * bosse
ep_ = .19 if LARGE else .105
x = .06 + .27 * u * (1 - .10 * v * v); y = .44 + .44 * v * (1 - .10 * u * u); z = .60 + ep_ * bosse + pli
r2 = ((x - .06) / .17) ** 2 + ((y - .38) / .15) ** 2; z = z - (.10 if LARGE else .085) * np.exp(-r2 * 1.1) + .016 * np.exp(-(np.sqrt(r2) - 1.7) ** 2 * 6) + .006 * np.sin(np.arctan2(y - .38, x - .06) * 14) * np.exp(-(np.sqrt(r2) - 1.5) ** 2 * 4)
haut = np.stack([x, y, z], -1).reshape(-1, 3); bas = np.stack([x, y, .59 - .05 * bosse], -1).reshape(-1, 3); q = np.arange(n * n).reshape(n, n)
f = np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 4)
objet('oreiller', haut, f, OREILLER, lin); objet('dessous', bas, f[:, ::-1], OREILLER, lin)

if LARGE:                                                                        # l'épaule et la chemise de lin, entre le cou et la couverture
    b, c = np.meshgrid(np.linspace(0, 2 * np.pi, 97), np.linspace(-np.pi / 2, np.pi / 2, 49), indexing='ij'); r = 1 + .035 * np.sin(b * 14) * np.cos(c)
    v = np.stack([.375 + .125 * np.cos(c) * np.cos(b) * r, .40 + .25 * np.cos(c) * np.sin(b) * r, .715 + .135 * np.sin(c)], -1).reshape(-1, 3); q = np.arange(97 * 49).reshape(97, 49)
    objet('chemise', v, np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 4), OREILLER, lin)
# le corps, caché sous le drap
boules = []
def os_(a, b, ra, rb, k=14):
    for i in range(k + 1): t = i / k; boules.append((Vector(a).lerp(Vector(b), t), ra + (rb - ra) * t))
os_((.40, .30, .68), (.40, .62, .68), .10, .10); os_((.45, .44, .66), (.95, .46, .64), .15, .14); os_((.95, .40, .63), (1.42, .30, .70), .095, .07); os_((1.42, .30, .70), (1.90, .38, .60), .07, .05)
os_((.95, .54, .63), (1.45, .58, .63), .095, .068); os_((1.45, .58, .63), (1.95, .56, .60), .065, .05); os_((1.93, .37, .62), (1.98, .33, .74), .045, .035); os_((1.96, .56, .62), (2.0, .60, .73), .045, .035)
os_((.42, .22, .68), (.72, .10, .66), .06, .05); os_((.72, .10, .66), (.86, .32, .82), .048, .04)
mb = bpy.data.metaballs.new('corps'); mb.resolution = .025; mb.render_resolution = .025; mb.threshold = .3; corps = bpy.data.objects.new('corps', mb); bpy.context.collection.objects.link(corps)
for c, r in boules: el = mb.elements.new(); el.co = c; el.radius = r * 1.45
bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(corps.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(corps)
corps = bpy.data.objects.new('corps', me); bpy.context.collection.objects.link(corps); corps.hide_render = True
leger = objet('leger', [v for v in np.load(ICI + '/leger.npz')['v']], np.load(ICI + '/leger.npz')['f'], 0, lin, M=T); leger.hide_render = True
def copie(o, r):
    c = o.copy(); c.data = o.data.copy(); bpy.context.collection.objects.link(c); c.hide_render = True; m = c.modifiers.new('d', 'DECIMATE'); m.ratio = r; return c
for o in ([] if os.path.exists(ICI + '/drap.npz') else [corps, bpy.data.objects['matelas'], leger, copie(bpy.data.objects['oreiller'], .06), bpy.data.objects['cadre']]):
    bpy.context.view_layer.objects.active = o; m = o.modifiers.new('c', 'COLLISION'); o.collision.thickness_outer = .012; o.collision.cloth_friction = 22

# le drap : une vraie simulation d'étoffe, assez ample pour plisser
nx, ny = 150, 112; gx, gy = np.meshgrid(np.linspace(.27, 2.45, nx), np.linspace(-.42, 1.4, ny), indexing='ij')
gz = .96 + .02 * np.sin(gx * 7 + gy * 3) + .02 * np.sin(gy * 9 - gx * 2); q = np.arange(nx * ny).reshape(nx, ny)
drap = objet('drap', np.stack([gx, gy, gz], -1).reshape(-1, 3), np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 4), DRAP, lin)
if not os.path.exists(ICI + '/drap.npz'):
    m = drap.modifiers.new('etoffe', 'CLOTH'); s = m.settings; s.quality = 5; s.mass = .35; s.tension_stiffness = 18; s.compression_stiffness = 14; s.shear_stiffness = 6; s.bending_stiffness = .12; s.air_damping = 1.2; s.shrink_min = s.shrink_max = -.10
    m.collision_settings.distance_min = .010; m.collision_settings.use_self_collision = True; m.collision_settings.self_distance_min = .009; m.collision_settings.collision_quality = 2
    for i in range(1, 60): sc.frame_set(i); print('image', i, flush=True)
    me = drap.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); co = np.zeros(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', co); np.savez(ICI + '/drap.npz', v=co); drap.modifiers.clear()
me = drap.data; uv = me.uv_layers.new(name='tissu'); ix = np.zeros(len(me.loops), 'i4'); me.loops.foreach_get('vertex_index', ix); uv.data.foreach_set('uv', np.stack([gx.ravel()[ix], gy.ravel()[ix]], -1).astype('f4').ravel()); me.vertices.foreach_set('co', np.load(ICI + '/drap.npz')['v']); me.update()
m = drap.modifiers.new('e', 'SOLIDIFY'); m.thickness = .012; m = drap.modifiers.new('s', 'SUBSURF'); m.levels = m.render_levels = 2
me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))

# la table de chevet et le téléphone, plus grand que nature comme dans une miniature
TX, TY = (-.80, -.10) if LARGE else (.0, -.50); e2 = (.56, .50) if LARGE else (.76, .56)
boite('plateau', (TX, TY, .50), (*e2, .045), TABLE, bois, .012); boite('ceinture', (TX, TY, .43), (e2[0] - .08, e2[1] - .08, .11), TABLE, bois, .008)
for x in (-1, 1):
    for y in (-1, 1): tourne('pied', [(.028, 0), (.03, .06), (.02, .08), (.036, .17), (.02, .26), (.032, .28), (.032, .42)], (TX + x * (e2[0] / 2 - .07), TY + y * (e2[1] / 2 - .07), 0), TABLE, bois, 32)
L, l, ep = .42, .205, .018; place = Matrix.Translation((TX + .02, TY, .5225 + ep / 2)) @ Matrix.Rotation(radians(-28), 4, 'Z')
if LARGE:
    L, l = .40, .195; place = Matrix.Translation((TX, TY - .03, .5225 + L / 2 * .955)) @ Matrix.Rotation(radians(16), 4, 'Z') @ Matrix.Rotation(radians(73), 4, 'X')
    for k, (h, d, t) in enumerate(((.05, .17, .02), (.042, .15, -.03), (.05, .16, .01))): boite('livre', (TX + .02 + t, TY + .12, .5225 + [.025, .071, .117][k]), (.30 - .02 * k, d, h), 12 + k % 2, bois, .008, (0, 0, .1 + t * 4))
def pave(nom, l, L, r, ep, z, idx, mat):
    p = [(cx * (l / 2 - r) + r * cos(t), cy * (L / 2 - r) + r * sin(t)) for cx, cy, t0 in ((1, 1, 0), (-1, 1, pi / 2), (-1, -1, pi), (1, -1, 3 * pi / 2)) for t in np.linspace(t0, t0 + pi / 2, 16)]
    k = len(p); v = [(x, y, z) for x, y in p] + [(x, y, z + ep) for x, y in p]
    o = objet(nom, v, [tuple(range(k))[::-1], tuple(range(k, 2 * k))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)], idx, mat, False, place)
    b = o.modifiers.new('b', 'BEVEL'); b.width = min(.003, ep * .3); b.segments = 3; b.limit_method = 'ANGLE'; return o
pave('telephone', l, L, .026, ep, -ep / 2, TEL, bois); pave('ecran', l - .012, L - .012, .021, .0008, ep / 2, ECRAN, verre)
np.savez(sortie + '-ecran.npz', M=np.array(place), l=l - .012, L=L - .012, ep=ep, T=np.array(T), bouche=np.array(bouche)); print('ECRAN', [list((place @ Vector((x * (l - .012) / 2, y * (L - .012) / 2, ep / 2 + .001)))) for x, y in ((-1, 1), (1, 1), (1, -1), (-1, -1))])

# mur, sol, rideau du ciel de lit
if not LARGE: objet('mur', [(-4, 1.35, -.2), (6, 1.35, -.2), (6, 1.35, 4), (-4, 1.35, 4)], [(0, 1, 2, 3)], MUR, mur, False)
if not LARGE: objet('sol', [(-4, -4, 0), (6, -4, 0), (6, 4, 0), (-4, 4, 0)], [(0, 1, 2, 3)], SOL, mur, False)
if not LARGE:
    nx, nz = 500, 60; t, h = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, nz), indexing='ij')
    amp = .035 + .035 * h; x = -1.75 + 1.42 * t + .02 * np.sin(t * 60); y = 1.02 - .10 * t + amp * np.sin(t * 74 + 1.4 * np.sin(t * 9) + .5 * h) + .015 * np.sin(t * 160); z = .0 + 3.0 * (1 - h)
    q = np.arange(nx * nz).reshape(nx, nz); objet('rideau', np.stack([x, y, z], -1).reshape(-1, 3), np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 4), RIDEAU, lin)

# deux lumières séparées : la lune, et l'écran
lampe('lune', 'AREA', (3.6, -.6, 3.0), (.5, .4, .6), 95, .5, 'lune'); lampe('ciel', 'AREA', (1, -3, 3.5), (.6, .4, .6), 12, 3, 'lune')
lampe('tel', 'AREA', place @ Vector((0, 0, .02)), place @ Vector((0, 0, 1)), 5.5, (l * .8, L * .8), 'tel'); lampe('halo', 'POINT', place @ Vector((0, 0, .10)), (0, 0, 0), .5, .05, 'tel')
P = [.52, -5.6, 1.62, .52, .2, .715, 55] if LARGE else [.98, -1.72, 1.50, .13, -.06, .60, 35]
if len(a) > 3 and ',' in a[3]: P = [float(v) for v in a[3].split(',')]
camera(P[:3], P[3:6], P[6], decal=(0, 0) if LARGE else (.01, .085)); rendre(sortie, W, int(W * (.46 if LARGE else .80)), ['lune', 'tel'], ech)
