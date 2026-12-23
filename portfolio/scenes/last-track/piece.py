# Extinction des feux : la lumière d'un ordinateur presque fermé dessine trois barres sur le mur.
# Usage : Blender -b -P piece.py -- largeur hauteur echantillons brut.png
import bpy, bmesh, sys, os, math, random, time
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ordinateur import *

A = sys.argv[sys.argv.index('--') + 1:]
LG, HT, SPP, SORTIE = int(A[0]), int(A[1]), int(A[2]), A[3]
random.seed(4); T0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
BLANC, ORANGE = (1., .94, .86), (1., .205, .004)
MUR = 4.6                                   # distance du mur
SOURCE = Vector((0, 1.02, .30))             # derrière le capot
# Barres de la marque : x, bas, hauteur, demi-largeur
u = 2.45 / 655; B0 = .60
BARRES = [(-201 * u, 307 * u), (0, 471 * u), (201 * u, 655 * u)]; DEMI = 67 * u

# ---------------------------------------------------------------- pièce
def boite(nom, mat, x0, x1, y0, y1, z0, z1, b=0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = ((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0), (z0 + z1) / 2 + v.co.z * (z1 - z0))
    o = objet(nom, bm, mat)
    if b: biseau(o, b)
    return o
def tour(nom, mat, profil, x, y, z, n=64):
    'solide de révolution : profil en (rayon, hauteur)'
    bm = bmesh.new(); an = []
    for r, h in profil: an.append([bm.verts.new((x + r * math.cos(i / n * math.tau), y + r * math.sin(i / n * math.tau), z + h)) for i in range(n)])
    for a, b in zip(an, an[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    return objet(nom, bm, mat)
def tube(nom, mat, pts, r, lisse=True):
    c = bpy.data.curves.new(nom, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 6; c.resolution_u = 24
    s = c.splines.new('BEZIER' if lisse else 'POLY')
    q = s.bezier_points if lisse else s.points; q.add(len(pts) - 1)
    for p, v in zip(q, pts):
        p.co = v if lisse else (*v, 1)
        if lisse: p.handle_left_type = p.handle_right_type = 'AUTO'
    o = bpy.data.objects.new(nom, c); bpy.context.collection.objects.link(o); c.materials.append(mat); return o

enduit = Mat('enduit', Base_Color=lin('#8d92aa'), Roughness=.85)
h = enduit.math('ADD', enduit.math('MULTIPLY', enduit.bruit(1.3, 7), 3.2), enduit.math('MULTIPLY', enduit.bruit(9, 6, etire=(1, 1, .4)), .5)); enduit.relief(h, .9, .11)
boite('mur', enduit.m, -14, 14, MUR, MUR + .3, -3, 12)
bois = Mat('bois', Base_Color=lin('#2a2230'), Roughness=.4, Specular_IOR_Level=.3)
veine = bois.bruit(2.2, 8, etire=(.35, 6, 1)); m = bois.n('ShaderNodeMix', data_type='RGBA'); m.inputs[6].default_value = lin('#17131d'); m.inputs[7].default_value = lin('#3d2f38')
bois.l(bois.bornes(veine, -.4, 1.4), m.inputs[0]); bois.l(m.outputs[2], bois.b.inputs['Base Color'])
bois.l(bois.bornes(bois.bruit(3, 6), .30, .52), bois.b.inputs['Roughness']); bois.relief(veine, .10, .01)
boite('table', bois.m, -14, 14, -14, MUR - .02, -.4, 0)

# ---------------------------------------------------------------- écran : trois lumières, comme les trois barres
d = Mat('dalle'); uv = d.n('ShaderNodeUVMap'); s = d.n('ShaderNodeSeparateXYZ'); d.l(uv.outputs[0], s.inputs[0])
r = d.n('ShaderNodeValToRGB'); d.l(s.outputs[0], r.inputs[0]); e = r.color_ramp.elements
e[0].position, e[0].color = .60, (*BLANC, 1); e[1].position, e[1].color = .69, (.95, .15, 0, 1)
em = d.n('ShaderNodeEmission', {'Strength': 1.9}); d.l(r.outputs[0], em.inputs[0]); d.l(em.outputs[0], d.out.inputs[0])
ordinateur(13, d.m)

# ---------------------------------------------------------------- la projection : une source ponctuelle dont chaque rayon sait où il touche le mur
la = bpy.data.lights.new('projection', 'POINT'); la.energy = 2600; la.shadow_soft_size = .004; la.use_nodes = True
o = bpy.data.objects.new('projection', la); bpy.context.collection.objects.link(o); o.location = SOURCE
class Nl(Mat):
    def __init__(s, t): s.t = t
n = Nl(la.node_tree); em = next(q for q in la.node_tree.nodes if q.type == 'EMISSION')
g = n.n('ShaderNodeNewGeometry'); s = n.n('ShaderNodeSeparateXYZ'); n.l(g.outputs['Normal'], s.inputs[0]); X, Y, Z = s.outputs
D = MUR - SOURCE.y; hx = n.math('MULTIPLY', n.math('DIVIDE', X, Y), D); hz = n.math('ADD', n.math('MULTIPLY', n.math('DIVIDE', Z, Y), D), SOURCE.z)
total = []
for i, (cx, ha) in enumerate(BARRES):
    dx = n.math('ABSOLUTE', n.math('SUBTRACT', hx, cx)); c = B0 + ha / 2; dz = n.math('MAXIMUM', n.math('SUBTRACT', n.math('ABSOLUTE', n.math('SUBTRACT', hz, c)), ha / 2 - DEMI), 0.)
    di = n.math('SQRT', n.math('ADD', n.math('MULTIPLY', dx, dx), n.math('MULTIPLY', dz, dz)))
    k = n.n('ShaderNodeMapRange', {'From Min': DEMI + .035, 'From Max': DEMI - .05}); k.interpolation_type = 'SMOOTHSTEP'; n.l(di, k.inputs[0])
    v = n.n('ShaderNodeVectorMath', {1: (0, 0, 0)}, operation='SCALE'); v.inputs[0].default_value = ORANGE if i == 2 else BLANC; n.l(k.outputs[0], v.inputs['Scale']); total.append(v.outputs[0])
a = n.n('ShaderNodeVectorMath', operation='ADD'); n.l(total[0], a.inputs[0]); n.l(total[1], a.inputs[1])
b = n.n('ShaderNodeVectorMath', operation='ADD'); n.l(a.outputs[0], b.inputs[0]); n.l(total[2], b.inputs[1]); n.l(b.outputs[0], em.inputs['Color'])
# Éclairement égal du bas au haut du mur : on compense la distance et l'incidence (cos puissance 3), un peu plus chaud près de la source
n.l(n.math('MULTIPLY', n.math('MULTIPLY', n.math('POWER', n.math('MAXIMUM', Y, .05), -3.0), n.math('GREATER_THAN', Y, .05)), n.math('POWER', .74, n.math('SUBTRACT', hz, B0 + .8))), em.inputs['Strength'])

# ---------------------------------------------------------------- air : brume légère et poussière
air = Mat('air'); vs = air.n('ShaderNodeVolumeScatter', {'Density': .16, 'Anisotropy': .1, 'Color': (.85, .9, 1, 1)}); air.l(vs.outputs[0], air.out.inputs['Volume'])
c = air.n('ShaderNodeTexCoord'); s = air.n('ShaderNodeSeparateXYZ'); air.l(c.outputs['Object'], s.inputs[0]); r = air.n('ShaderNodeMapRange', {'From Min': 1.3, 'From Max': 4., 'To Min': .14, 'To Max': 0.}); r.interpolation_type = 'SMOOTHERSTEP'
air.l(air.math('ABSOLUTE', s.outputs[0]), r.inputs[0]); air.l(r.outputs[0], vs.inputs['Density'])
boite('air', air.m, -4, 4, .98, MUR - .02, .005, 6)

# ---------------------------------------------------------------- autour : la fenêtre, la lampe éteinte, l'interrupteur, une tasse
laque = Mat('laque', Base_Color=lin('#4a5070'), Metallic=.5, Roughness=.34).m
cadre = Mat('cadre', Base_Color=lin('#2a2f45'), Roughness=.5).m
FX0, FX1, FZ0 = -8.6, -4.35, 1.5
ville = Mat('ville'); c = ville.n('ShaderNodeTexCoord'); s = ville.n('ShaderNodeSeparateXYZ'); ville.l(c.outputs['Object'], s.inputs[0])
r = ville.n('ShaderNodeValToRGB'); ville.l(ville.bornes(s.outputs[2], 0, 1), r.inputs[0]); r.color_ramp.elements[0].color = lin('#33457f'); r.color_ramp.elements[1].color = lin('#121a3a')
q = r.inputs[0].links[0].from_node; q.inputs['From Min'].default_value = 1; q.inputs['From Max'].default_value = 7
em = ville.n('ShaderNodeEmission', {'Strength': .55}); ville.l(r.outputs[0], em.inputs[0]); ville.l(em.outputs[0], ville.out.inputs[0])
boite('ciel', ville.m, FX0, FX1, MUR - .012, MUR - .011, FZ0, 9)
# La ville au loin, floue : des colonnes de fenêtres allumées
tours_ = [(random.uniform(FX0 + .1, FX1 - .1), random.uniform(.3, 2.3)) for _ in range(17)]
for i in range(90):
    x, ht = random.choice(tours_); x += random.choice((-.09, 0, .09)); z = FZ0 + .06 + .115 * round(ht * random.random() / .115); t = random.uniform(.028, .062)
    f = Mat(f'loin{i}'); e = f.n('ShaderNodeEmission', {'Color': random.choice([(1, .50, .18, 1), (1, .70, .42, 1), (.55, .7, 1, 1)]), 'Strength': random.uniform(.03, .34)}); tr = f.n('ShaderNodeBsdfTransparent'); ad = f.n('ShaderNodeAddShader')
    f.l(e.outputs[0], ad.inputs[0]); f.l(tr.outputs[0], ad.inputs[1]); f.l(ad.outputs[0], f.out.inputs[0])
    bm = bmesh.new(); bm.faces.new([bm.verts.new((x + t * math.cos(k / 24 * math.tau), MUR - .014 - i * .0002, z + t * math.sin(k / 24 * math.tau))) for k in range(24)]); objet('loin', bm, f.m, False)
for x0, x1, z0, z1 in ((FX0 - .3, FX1 + .16, FZ0 - .16, FZ0), (FX1, FX1 + .16, FZ0, 9), (-6.42, -6.32, FZ0, 9), (FX0, FX1, 4.6, 4.68)): boite('cadre', cadre, x0, x1, MUR - .16, MUR, z0, z1, .012)
boite('appui', cadre, FX0 - .3, FX1 + .3, MUR - .34, MUR, FZ0 - .24, FZ0 - .16, .012)

plaquette = Mat('plaquette', Base_Color=lin('#a9adc0'), Roughness=.35).m
boite('plaquette', plaquette, 3.02, 3.86, MUR - .07, MUR, 1.95, 2.79, .03)
o = boite('bascule', plaquette, 3.19, 3.69, MUR - .12, MUR - .05, 2.10, 2.64, .02); o.rotation_euler.x = 0

# Lampe d'architecte, tête basse, éteinte
bx, by = 5.15, 2.1
tour('socle', laque, [(0, 0), (.62, 0), (.64, .03), (.62, .07), (.08, .10), (.05, .16), (.05, .34)], bx, by, 0)
a, b, c = (bx, by, .3), (6.0, by + .1, 2.45), (4.55, by - .25, 3.75)
for p0, p1 in ((a, b), (b, c)):
    for dy in (-.05, .05): tube('bras', laque, [(p0[0], p0[1] + dy, p0[2]), (p1[0], p1[1] + dy, p1[2])], .022, False)
for p0 in (a, b, c):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=.085); objet('rotule', bm, laque).location = p0
t = tour('abat', laque, [(.10, .42), (.16, .40), (.19, .22), (.30, .05), (.62, -.42), (.60, -.42), (.28, .03), (.12, .2)], 0, 0, 0); t.location = (c[0] - .12, c[1], c[2] - .18); t.rotation_euler = (.25, .42, 0)

gres = Mat('gres', Base_Color=lin('#39406a'), Roughness=.38).m
tour('tasse', gres, [(0, .02), (.30, .0), (.34, .03), (.36, .2), (.365, .88), (.35, .90), (.335, .88), (.33, .2), (.28, .08), (0, .07)], -2.62, 1.35, 0)
tube('anse', gres, [(-2.96, 1.3, .72), (-3.2, 1.25, .70), (-3.28, 1.23, .48), (-3.17, 1.25, .26), (-2.95, 1.3, .20)], .045)
papier = Mat('papier', Base_Color=lin('#b9b4a8'), Roughness=.8).m; toile = Mat('toile', Base_Color=lin('#2b3566'), Roughness=.7).m; toile2 = Mat('toile2', Base_Color=lin('#15182a'), Roughness=.6).m
z = 0
for l, p, h, m, a in ((2.3, 1.6, .24, toile2, .10), (2.1, 1.5, .17, toile, -.06), (1.7, 1.2, .12, toile2, .16)):
    for q in (boite('carnet', m, -l / 2, l / 2, -p / 2, p / 2, 0, .022, .006), boite('carnet', m, -l / 2, l / 2, -p / 2, p / 2, h - .022, h, .006), boite('tranche', papier, -l / 2 + .03, l / 2 - .04, -p / 2 + .04, p / 2 - .04, .02, h - .02)):
        q.location = (-4.9, 1.6, z); q.rotation_euler.z = a
    z += h
# Le fil du secteur et son témoin vert : au travail
fil = Mat('fil', Base_Color=lin('#c9ccd8'), Roughness=.5).m
boite('prise', fil, -L / 2 - .30, -L / 2 - .002, .70, .84, .035, .085, .012)
tube('fil', fil, [(-L / 2 - .29, .77, .06), (-2.1, .72, .025), (-2.7, .25, .022), (-3.6, .1, .022), (-4.6, .75, .022), (-6.2, .3, .022), (-9, 1.2, .022)], .021)
vert = Mat('temoin'); em = vert.n('ShaderNodeEmission', {'Color': lin('#30D158'), 'Strength': 14}); vert.l(em.outputs[0], vert.out.inputs[0])
boite('temoin', vert.m, -L / 2 - .17, -L / 2 - .11, .690, .70, .048, .072)

# Poussière prise dans les faisceaux
grain = Mat('grain', Base_Color=(1, 1, 1, 1), Roughness=1.).m; bm = bmesh.new()
for i in range(420):
    b = random.choice(BARRES); t = random.random() ** .7; x = (b[0] + random.uniform(-DEMI, DEMI)) * t; z = SOURCE.z + (random.uniform(B0, B0 + b[1]) - SOURCE.z) * t; y = SOURCE.y + (MUR - SOURCE.y) * t
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=random.choice((.0018, .002, .0025, .003, .005)), matrix=__import__('mathutils').Matrix.Translation((x, y, z)))
objet('poussiere', bm, grain).visible_shadow = False

# ---------------------------------------------------------------- lumières de la pièce : la nuit, presque rien
def aire(nom, loc, vers, l, p, col, e):
    li = bpy.data.lights.new(nom, 'AREA'); li.shape = 'RECTANGLE'; li.size, li.size_y = l, p; li.color = col; li.energy = e
    o = bpy.data.objects.new(nom, li); bpy.context.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(vers) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = o.visible_volume_scatter = False; return o
aire('lune', (-10, 3.2, 6.5), (1, 1, 0), 2, 4, (.30, .42, 1.), 260)
aire('fond', (3, -9, 9), (0, 4, 2), 8, 4, (.30, .38, 1.), 130)
# Ce que le mur éclairé renvoie dans la pièce
aire('retour', (.8, MUR - .1, 1.55), (1.5, 0, .9), .5, 1.5, ORANGE, 46).visible_volume_scatter = True; aire('retour', (-.6, MUR - .1, 1.8), (-1.8, 0, 1.2), 1, 2, BLANC, 22)
sc.world = bpy.data.worlds.new('nuit'); sc.world.use_nodes = True; f = sc.world.node_tree.nodes['Background']; f.inputs[0].default_value = lin('#2a3872'); f.inputs[1].default_value = .22

# ---------------------------------------------------------------- caméra droite, décentrée : les verticales restent verticales
cam = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cam); bpy.context.collection.objects.link(co); sc.camera = co
co.location = (0, -15.5, 2.4); co.rotation_euler = (math.pi / 2, 0, 0); cam.lens = 48; cam.dof.use_dof = True; cam.dof.focus_distance = 14.6; cam.dof.aperture_fstop = .36; cam.shift_y = -.285 * 9 / 16
cycles(sc, LG, HT, SPP)
sc.cycles.volume_bounces = 0
sc.render.filepath = SORTIE; bpy.ops.render.render(write_still=True); print('RENDU', round(time.time() - T0), 's')
