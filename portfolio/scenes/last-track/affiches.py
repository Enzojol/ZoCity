# Les images pleine feuille des affiches Last Track : le nombre en tubes, le bouton Annuler, la corbeille du lendemain, la porte entrouverte.
# Usage : Blender -b -P affiches.py -- nombre|veille|faisceau|bouton|lendemain|porte large|haut largeur echantillons brut.png [etat]
# lendemain attend en dernier l'image de la dalle, faite par ecran.py.
# FONTES : dossier qui contient Archivo-bouton.ttf (Archivo, wght 800, wdth 112), pour le mot du bouton.
# large : feuille 1,72:1. haut : feuille 4:5 dont le sujet tient dans les 55 % du milieu, pour servir aussi au téléphone et en 9:16.
import bpy, bmesh, sys, os, math, random, time
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ordinateur import *

A = sys.argv[sys.argv.index('--') + 1:]
VUE, FORMAT, LG, SPP, SORTIE, ETAT = A[0], A[1], int(A[2]), int(A[3]), A[4], (A[5] if len(A) > 5 else '')
HAUT = FORMAT == 'haut'; HT = LG if VUE == 'faisceau' else round(LG * 1.25) if HAUT else round(LG / 1.72)
random.seed(4); T0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
BLANC, ORANGE = (1., .94, .86), (1., .205, .004)

# ---------------------------------------------------------------- petites formes
def boite(nom, mat, x0, x1, y0, y1, z0, z1, b=0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = ((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0), (z0 + z1) / 2 + v.co.z * (z1 - z0))
    o = objet(nom, bm, mat)
    if b: biseau(o, b)
    return o
def bloc(nom, mat, l, p, r, z0, z1, x=0, y=0, b=0, n=16):
    bm = bmesh.new(); plaque(bm, l, p, r, z0, z1, x, y, n); o = objet(nom, bm, mat)
    if b: biseau(o, b, 4)
    return o
def tour(nom, mat, profil, loc=(0, 0, 0), n=96):
    'solide de révolution : profil en (rayon, hauteur)'
    bm = bmesh.new(); an = [[bm.verts.new((r * math.cos(i / n * math.tau), r * math.sin(i / n * math.tau), h)) for i in range(n)] for r, h in profil]
    for a, b in zip(an, an[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); o = objet(nom, bm, mat); o.location = loc; return o
def lettres(mot, fonte, corps, mat, loc, relief=.02, biais=.006, rot=(0, 0, 0)):
    c = bpy.data.curves.new(mot, 'FONT'); c.body = mot; c.font = bpy.data.fonts.load(os.path.join(os.environ.get('FONTES', '.'), fonte)); c.size = corps
    c.extrude = relief; c.bevel_depth = biais; c.bevel_resolution = 3; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.resolution_u = 24
    o = bpy.data.objects.new(mot, c); bpy.context.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; c.materials.append(mat); return o
def lampe(nom, couleur, force):
    m = Mat(nom); e = m.n('ShaderNodeEmission', {'Color': (*couleur, 1), 'Strength': force}); m.l(e.outputs[0], m.out.inputs[0]); return m.m
def lampe_orange(force):
    'le tube du dernier agent : vu de face il garde sa couleur, plus clair au centre ; sur le mur sa lumière est plus chaude'
    m = Mat('orange'); lw = m.n('ShaderNodeLayerWeight', {'Blend': .5}); r = m.n('ShaderNodeValToRGB'); m.l(lw.outputs['Facing'], r.inputs[0])
    r.color_ramp.elements[0].color = (1., .150, .004, 1); r.color_ramp.elements[1].color = (.62, .055, .001, 1); r.color_ramp.elements[1].position = .75
    vu = m.n('ShaderNodeEmission', {'Strength': 2.6}); m.l(r.outputs[0], vu.inputs[0]); rend = m.n('ShaderNodeEmission', {'Color': (1., .27, .02, 1), 'Strength': force})
    c = m.n('ShaderNodeLightPath'); x = m.n('ShaderNodeMixShader'); m.l(c.outputs['Is Camera Ray'], x.inputs[0]); m.l(rend.outputs[0], x.inputs[1]); m.l(vu.outputs[0], x.inputs[2]); m.l(x.outputs[0], m.out.inputs[0]); return m.m
def aire(loc, vers, l, p, col, e, ouverture=180):
    li = bpy.data.lights.new('aire', 'AREA'); li.shape = 'RECTANGLE'; li.size, li.size_y = l, p; li.color = col; li.energy = e; li.spread = math.radians(ouverture)
    o = bpy.data.objects.new('aire', li); bpy.context.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(vers) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; return o
def monde(col, f):
    sc.world = bpy.data.worlds.new('nuit'); sc.world.use_nodes = True; n = sc.world.node_tree.nodes['Background']; n.inputs[0].default_value = lin(col); n.inputs[1].default_value = f
def objectif(large, dist):
    cam = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cam); bpy.context.collection.objects.link(co); sc.camera = co
    cam.sensor_fit = 'HORIZONTAL'; cam.lens = 36 * dist / large; return cam, co
def camera_droite(large, haut_z, y, dist, z=2.4):
    'camera frontale décentrée : les verticales restent verticales. haut_z : hauteur du bord haut de la feuille, dans le plan y'
    cam, co = objectif(large, dist); co.location = (0, y - dist, z); co.rotation_euler = (math.pi / 2, 0, 0)
    cam.shift_y = (haut_z - large * HT / LG / 2 - z) / large; return cam
def camera_visee(large, dist, vise, azimut, elevation, roulis=0):
    cam, co = objectif(large, dist); a, e = math.radians(azimut), math.radians(elevation)
    co.location = Vector(vise) + dist * Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    co.rotation_euler = ((Vector(vise) - co.location).to_track_quat('-Z', 'Y').to_matrix() @ Matrix.Rotation(math.radians(roulis), 3, 'Z')).to_euler(); return cam
def enduit(col='#8d92aa', force=.9):
    m = Mat('enduit', Base_Color=lin(col), Roughness=.85)
    m.relief(m.math('ADD', m.math('MULTIPLY', m.bruit(.8, 7), 3.2), m.math('MULTIPLY', m.bruit(6, 6, etire=(1, 1, .4)), .5)), force, .13); return m.m
def bois():
    b = Mat('bois', Base_Color=lin('#2a2230'), Roughness=.4, Specular_IOR_Level=.3); v = b.bruit(2.2, 8, etire=(.35, 6, 1))
    m = b.n('ShaderNodeMix', data_type='RGBA'); m.inputs[6].default_value = lin('#17131d'); m.inputs[7].default_value = lin('#3d2f38')
    b.l(b.bornes(v, -.4, 1.4), m.inputs[0]); b.l(m.outputs[2], b.b.inputs['Base Color']); b.l(b.bornes(b.bruit(3, 6), .30, .52), b.b.inputs['Roughness']); b.relief(v, .10, .01); return b.m
def brosse(col, rug, sens=(1, 160, 1), force=.05):
    'métal brossé : bruit très étiré dans un sens'
    m = Mat('brosse', Base_Color=lin(col), Metallic=1., Roughness=rug); r = m.bruit(3.2, 5, etire=sens); m.l(m.bornes(r, rug - .1, rug + .16), m.b.inputs['Roughness']); m.relief(r, force, .004); return m.m

def pose_ordinateur(dalle, loc, tourne, angle=0):
    'ordinateur entier, posé et tourné sur la table'
    avant = set(bpy.data.objects); ordinateur(angle, dalle); tout = bpy.data.objects.new('ordinateur', None); bpy.context.collection.objects.link(tout)
    for o in set(bpy.data.objects) - avant - {tout}:
        if o.parent is None: o.parent = tout
    tout.location = loc; tout.rotation_euler.z = math.radians(tourne)

def tubes(mur):
    'rend la fonction qui pose un tube de lumière sur le mur, et le verre opale des tubes éteints'
    alu = brosse('#9aa0b8', .3, (120, 1, 1)); verre = Mat('opale', Base_Color=(.62, .64, .72, 1), Roughness=.22, Coat_Weight=1., Coat_Roughness=.05).m; braise = lampe('braise', (1., .16, .004), 5.)
    def tube(a, b, r, couleur, force, meurt=False):
        p, q = Vector((a[0], 0, a[1])), Vector((b[0], 0, b[1])); d = (q - p).normalized(); p += d * r * .86; q -= d * r * .86; lo = (q - p).length; cap, dy = r * .71, -r * 1.75
        def pose(o, dy): o.matrix_world = Matrix.Translation(p + Vector((0, mur + dy, 0))) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4(); return o
        arr = [(0, 0), (r * .80, 0)] + [(r * (.80 + .2 * math.sin(k / 6 * math.pi / 2)), r * .2 * (1 - math.cos(k / 6 * math.pi / 2))) for k in range(1, 7)]
        pose(tour('verre', (lampe('allume', couleur, 9. * force) if couleur is BLANC else lampe_orange(9. * force)) if force > .02 else verre, [(r * .93, cap), (r * .93, lo - cap)], n=48), dy)
        pose(tour('culot', alu, arr + [(r, cap), (r * .9, cap + r * .11)], n=48), dy); pose(tour('culot', alu, [(r * .9, lo - cap - r * .11), (r, lo - cap)] + [(a, lo - b) for a, b in arr[::-1]], n=48), dy)
        pose(boite('rail', alu, -r * .5, r * .5, -r * .3, r * .3, .05, lo - .05, .01), -r * .3)
        if meurt:
            for z in (cap + r * .28, lo - cap - r * .95): pose(tour('braise', braise, [(r * .945, z), (r * .945, z + r * .67)], n=48), dy)
    return tube, verre

# ---------------------------------------------------------------- 4 h 48 : des tubes de lumière montés comme les chiffres d'un réveil
def nombre():
    MUR = 4.6; boite('mur', enduit(), -30, 30, MUR, MUR + .3, -3, 24); boite('table', bois(), -30, 30, -30, MUR - .02, -.4, 0)
    tube, verre = tubes(MUR)
    E = 1.15; SEG = {'a': (0, 2, 1, 2), 'b': (1, 1, 1, 2), 'c': (1, 0, 1, 1), 'd': (0, 0, 1, 0), 'e': (0, 0, 0, 1), 'f': (0, 1, 0, 2), 'g': (0, 1, 1, 1)}
    CH = {'4': 'fgbc', 'h': 'fegc', '8': 'abcdefg'}
    if HAUT: s = 2.5; bas = .55; poses = [('4', -E * s - .24 * s, bas + (2 * E + .42) * s, s), ('h', .20 * s, bas + (2 * E + .42) * s, s * .72), ('4', -E * s - .24 * s, bas, s), ('8', .24 * s, bas, s)]
    else:
        s = 2.3; lh = .72; g = (.34, .40, .42); t = E * (3 + lh) + sum(g); x = -t / 2 * s; bas = .85; poses = []
        for (c, k), e in zip((('4', 1), ('h', lh), ('4', 1), ('8', 1)), (*g, 0)): poses.append((c, x, bas, s * k)); x += (E * k + e) * s
    FORCE = [1, 1, 1, 1] if ETAT == 'allume' else [1, .13, 0, 0]
    BRAISES = {(poses[3][1], 'c'), (poses[3][1], 'd')}
    for (c, x, z, k), f in zip(poses, FORCE):
        for seg in CH[c]:
            x0, z0, x1, z1 = (v * E * k for v in SEG[seg]); tube((x + x0, z + z0), (x + x1, z + z1), .105 * k, BLANC, f, ETAT == 'mort' and (x, seg) in BRAISES)
    pose_ordinateur(verre, (2.1, 2.7, 0) if HAUT else (4.3, .9, 0), -24)
    aire((-12, -4, 9), (0, 4, 3), 3, 5, (.30, .42, 1.), 420); aire((9, 4.2, 5), (4, .5, 0), 2, 3, (.42, .52, 1.), 330, 80)
    monde('#2a3872', .18)
    if HAUT: camera_droite(16, 15.35, MUR, 27, 8.); aire((2.1, 2.2, 9), (2.1, 2.7, 0), 1.2, 1.2, (.55, .66, 1.), 130, 24)
    else: camera_droite(16.2, 7.35, MUR, 20, 3.4)

# ---------------------------------------------------------------- Trois tubes, un par agent. fond : tout est éteint. 0, 1, 2 : un seul tube allumé dans le noir, à ajouter au fond
def veille():
    MUR = 4.6; boite('mur', enduit(), -30, 30, MUR, MUR + .3, -3, 24); boite('table', bois(), -30, 30, -30, MUR - .02, -.4, 0); tube, _ = tubes(MUR)
    X, Z, H_, R = ((-2.85, 0, 2.85), 6.9, (1.9, 2.9, 3.9), .30) if HAUT else ((-6.55, -4.85, -3.15), 1.35, (2.0, 3.1, 4.3), .27)
    for i in range(3): tube((X[i], Z), (X[i], Z + H_[i]), R, ORANGE if i == 2 else BLANC, .5 if ETAT == str(i) else 0)
    if ETAT == 'fond': aire((-12, -4, 9), (0, 4, 3), 3, 5, (.30, .42, 1.), 330); aire((9, -6, 8), (3, 3, 0), 4, 3, (.36, .46, 1.), 330); monde('#2a3872', .16)
    else: monde('#000000', 0)
    if HAUT: camera_droite(16, 15.2, MUR, 27, 3.2)
    else: camera_droite(16.2, 7.35, MUR, 20, 3.4)

# ---------------------------------------------------------------- Capot fermé, la lumière qui passe encore : une barre projetée sur le mur par agent (0, 1, 2), à ajouter au fond
def faisceau():
    MUR = 4.6; boite('mur', enduit(force=.45), -30, 30, MUR, MUR + .3, -3, 24); n = int(ETAT); S = Vector((0, MUR - 1.6, .02))
    X, Z, H_, DEMI = (-1.75, 0, 1.75)[n], 1.75, (1.7, 2.75, 3.8)[n], .56; vers = Vector((X, 1.6, Z + H_ / 2)).normalized()
    # Une source ponctuelle dont chaque rayon sait où il touche le mur
    la = bpy.data.lights.new('projection', 'POINT'); la.energy = (190, 210, 230)[n]; la.shadow_soft_size = .004; la.use_nodes = True; o = bpy.data.objects.new('projection', la); bpy.context.collection.objects.link(o); o.location = S
    m = Mat.__new__(Mat); m.t = la.node_tree; em = next(q for q in m.t.nodes if q.type == 'EMISSION'); g = m.n('ShaderNodeNewGeometry'); s = m.n('ShaderNodeSeparateXYZ'); m.l(g.outputs['Normal'], s.inputs[0]); x, y, z = s.outputs
    hx = m.math('MULTIPLY', m.math('DIVIDE', x, y), 1.6); hz = m.math('ADD', m.math('MULTIPLY', m.math('DIVIDE', z, y), 1.6), S.z)
    dx = m.math('ABSOLUTE', m.math('SUBTRACT', hx, X)); dz = m.math('MAXIMUM', m.math('SUBTRACT', m.math('ABSOLUTE', m.math('SUBTRACT', hz, Z + H_ / 2)), H_ / 2 - DEMI), 0.); d = m.math('SQRT', m.math('ADD', m.math('MULTIPLY', dx, dx), m.math('MULTIPLY', dz, dz)))
    k = m.n('ShaderNodeMapRange', {'From Min': DEMI + .17, 'From Max': DEMI - .20}); k.interpolation_type = 'SMOOTHSTEP'; m.l(d, k.inputs[0]); h = m.n('ShaderNodeMapRange', {'From Min': DEMI + 1.3, 'From Max': DEMI - .1, 'To Max': .13}); h.interpolation_type = 'SMOOTHERSTEP'; m.l(d, h.inputs[0]); em.inputs['Color'].default_value = (*(ORANGE if n == 2 else (.94, .96, 1.)), 1)
    # Éclairement égal du bas au haut : on compense la distance et l'incidence
    m.l(m.math('MULTIPLY', m.math('MULTIPLY', m.math('POWER', m.math('MAXIMUM', y, .05), -3.), m.math('GREATER_THAN', y, .05)), m.math('ADD', k.outputs[0], h.outputs[0])), em.inputs['Strength'])
    air = Mat('air'); v = air.n('ShaderNodeVolumeScatter', {'Density': .09, 'Anisotropy': .1}); air.l(v.outputs[0], air.out.inputs['Volume']); boite('air', air.m, -4, 4, MUR - 1.58, MUR - .02, .03, 7)
    grain = Mat('grain', Base_Color=(1, 1, 1, 1), Roughness=1.).m; bm = bmesh.new(); random.seed(n)
    for i in range(150):
        t = random.random() ** .7; p = S + (Vector((X + random.uniform(-DEMI, DEMI), MUR, random.uniform(Z, Z + H_))) - S) * t; bmesh.ops.create_icosphere(bm, subdivisions=1, radius=random.choice((.004, .005, .006, .008, .012)), matrix=Matrix.Translation(p))
    objet('poussiere', bm, grain).visible_shadow = False
    monde('#000000', 0); camera_droite(6., 6., MUR, 27, 3.); sc.cycles.volume_bounces = 0

# ---------------------------------------------------------------- Annuler : le bouton de l'alerte, en vrai
def bouton():
    plaque_ = brosse('#2c3768', .36, (90, 1, 1), .06); bord = brosse('#c3c8da', .22, (1, 1, 60), .02); creux = Mat('creux', Base_Color=lin('#05060c'), Roughness=.5).m
    LB, PB = 8.6, 3.3
    fond = bloc('plaque', plaque_, 90, 70, .1, -.5, 0); creuse(fond, (LB + .34, PB + .34, PB / 2 + .17, -.4, 1, 0, 0), (LB, .26, .13, -.12, 1, 0, 2.72))
    boite('noir', creux, -8, 8, -4, 4, -.45, -.38)
    anneau = bloc('anneau', bord, LB + .62, PB + .62, PB / 2 + .31, -.05, .09, n=40); creuse(anneau, (LB + .20, PB + .20, PB / 2 + .10, -1, 1, 0, 0, 40)); biseau(anneau, .035, 4)
    # Résine orange, éclairée par-dessous : plus vive au centre, plus rouge sur les flancs
    res = Mat('resine', Base_Color=(1., .16, .004, 1), Roughness=.16, Coat_Weight=1., Coat_Roughness=.03, IOR=1.5); c = res.n('ShaderNodeTexCoord'); m = res.n('ShaderNodeMapping', {'Scale': (.20, .50, 1)}); res.l(c.outputs['Object'], m.inputs[0])
    g = res.n('ShaderNodeTexGradient', gradient_type='SPHERICAL'); res.l(m.outputs[0], g.inputs[0]); r = res.n('ShaderNodeValToRGB'); res.l(g.outputs[1], r.inputs[0]); r.color_ramp.elements[0].color = (.62, .035, 0, 1); r.color_ramp.elements[1].color = (1., .22, .004, 1); r.color_ramp.elements[1].position = .7
    res.l(r.outputs[0], res.b.inputs['Emission Color']); res.b.inputs['Emission Strength'].default_value = .85
    b = bloc('bouton', res.m, LB, PB, PB / 2, -.38, .42, n=48); biseau(b, .20, 10)
    lettres('Annuler', 'Archivo-bouton.ttf', 2.62, lampe('blanc', BLANC, 1.7), (0, 0, .425), .012, .004)
    # La réserve de temps qui se vide
    fuite = .70 * LB; boite('fuite', lampe('fuite', (1., .16, .003), 3.4), -LB / 2 + .04, -LB / 2 + fuite, 2.72 - .085, 2.72 + .085, -.10, -.02, .02)
    vis = brosse('#8f96b4', .3); fente = creux
    for x in (-6.9, 6.9): tour('vis', vis, [(0, .07), (.20, .07), (.24, .03), (.24, 0)], (x, 2.72, 0)); boite('fente', fente, x - .17, x + .17, 2.525, 2.575, .05, .073)
    aire((-7, 9, 9), (0, 1, 0), 9, 1.2, (.80, .88, 1.), 1500); aire((9, 5, 5), (2, 2, 0), 2, 6, (.36, .46, 1.), 700); aire((-4, -9, 6), (0, 0, 0), 8, 1, (1., .5, .2), 260)
    monde('#2a3872', .5)
    if HAUT: camera_visee(14.6, 22, (0, 1.2, 0), 0, 54)
    else: camera_visee(10.6, 17, (0, 1.75, 0), -6, 47, -2)

# ---------------------------------------------------------------- Le lendemain matin : la façade de chaîne hi-fi est à la corbeille, le panneau actuel est à l'écran
def facade_jetee():
    'façade morte, couchée dans son repère : 12,4 de large, 4,7 de haut, z vers l’avant. Rend son parent'
    avant = set(bpy.data.objects); L_, H_, Z = 12.4, 4.7, .5
    alu = brosse('#a9adbb', .27, (.6, 90, 90), .16); poli = brosse('#d6d9e2', .16, (1, 1, 40), .01); noir = Mat('noir', Base_Color=lin('#07080c'), Roughness=.35).m
    verre = Mat('verre', Base_Color=lin('#050b0c'), Roughness=.06, Coat_Weight=1., Coat_Roughness=.02).m; eclat = Mat('eclat', Base_Color=lin('#dfe9f2'), Roughness=.25).m
    f = bloc('facade', alu, L_, H_, .10, 0, Z); fx, fy = -2.72, .72
    creuse(f, (6.3, 2.3, .16, Z - .12, 2, fx, fy), *[(.09, 1.5, .04, Z - .2, 2, 5.55 - i * .24, -1.25) for i in range(5)]); biseau(f, .03, 4)
    bloc('vitre', verre, 6.28, 2.28, .15, Z - .12, Z - .07, fx, fy)
    # L'afficheur ne montre plus rien : ses points éteints, et la vitre fendue depuis un choc
    bm = bmesh.new()
    for i in range(60):
        for j in range(18):
            if i % 4 != 3: plaque(bm, .072, .072, .012, Z - .069, Z - .064, fx - 2.9 + i * .098, fy - .84 + j * .098, 2)
    objet('points', bm, Mat('eteint', Base_Color=lin('#14312d'), Roughness=.5).m, False)
    def trait(x0, y0, x1, y1, e):
        o = boite('fente', eclat, 0, math.hypot(x1 - x0, y1 - y0), -e / 2, e / 2, 0, .012); o.location = (x0, y0, Z - .062); o.rotation_euler.z = math.atan2(y1 - y0, x1 - x0)
    hasard = random.Random(11); cx, cy = fx - 1.2, fy + .15; rayons = []
    for k in range(13):
        a = k / 13 * math.tau + hasard.uniform(-.16, .16); x, y, pts = cx, cy, [(cx, cy)]
        for n in range(14):
            a += hasard.uniform(-.16, .16); nx, ny = x + .34 * math.cos(a), y + .34 * math.sin(a)
            if abs(nx - fx) > 3.08 or abs(ny - fy) > 1.08: break
            trait(x, y, nx, ny, .020 - .0011 * n); x, y = nx, ny; pts.append((x, y))
        rayons.append(pts)
    for r in (1, 2, 4):
        for p, q in zip(rayons, rayons[1:] + rayons[:1]):
            if len(p) > r and len(q) > r and hasard.random() < .55: trait(*p[r], *q[r], .012)
    # Bouton rotatif strié, interrupteurs, touches, vis
    N = 180; bm = bmesh.new(); an = []
    for k, (r, h) in enumerate(((1.02, 0), (1.02, .62), (.96, .70), (.90, .70), (.86, .66), (0, .66))): an.append([bm.verts.new(((r - (.028 if k < 2 and i % 4 < 2 else 0)) * math.cos(i / N * math.tau), (r - (.028 if k < 2 and i % 4 < 2 else 0)) * math.sin(i / N * math.tau), h)) for i in range(N)])
    for a, b in zip(an, an[1:]):
        for i in range(N): bm.faces.new((a[i], a[(i + 1) % N], b[(i + 1) % N], b[i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); o = objet('volume', bm, poli); o.location = (3.7, .95, Z)
    for x in (-4.9, -3.3): bloc('puits', noir, 1.15, .42, .06, Z, Z + .02, x, -1.35); bloc('levier', poli, .44, .56, .07, Z + .02, Z + .42, x + .30, -1.35, .05)
    for i in range(5): bloc('touche', poli if i else noir, .62, .34, .05, Z, Z + .16, -1.35 + i * .74, -1.35, .03)
    for x in (-5.85, 5.85):
        for y in (-2.0, 2.0): tour('vis', poli, [(0, .05), (.12, .05), (.15, .02), (.15, 0)], (x, y, Z)); boite('fente', noir, x - .11, x + .11, y - .018, y + .018, Z + .04, Z + .054)
    tout = bpy.data.objects.new('facade', None); bpy.context.collection.objects.link(tout)
    for o in set(bpy.data.objects) - avant - {tout}: o.parent = tout
    return tout
def fil(points, col, r=.045):
    'un fil arraché, le cuivre à nu au bout'
    for pts, mat, e in ((points, Mat('gaine', Base_Color=lin(col), Roughness=.4).m, r), (points[-2:], None, r * .5)):
        if mat is None: p, q = Vector(pts[0]), Vector(pts[1]); pts = [q, q + (q - p).normalized() * .22]; mat = Mat('cuivre', Base_Color=lin('#d98a4e'), Metallic=1., Roughness=.3).m
        cu = bpy.data.curves.new('fil', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = e; cu.bevel_resolution = 6; cu.resolution_u = 32; cu.use_fill_caps = True; s = cu.splines.new('BEZIER'); s.bezier_points.add(len(pts) - 1)
        for b, v in zip(s.bezier_points, pts): b.co = v; b.handle_left_type = b.handle_right_type = 'AUTO'
        cu.materials.append(mat); o = bpy.data.objects.new('fil', cu); bpy.context.collection.objects.link(o)
def boule(loc, r, graine):
    'une feuille froissée'
    from mathutils import noise
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1)
    for v in bm.verts:
        p = v.co * 1.15 + Vector((graine * 7.3, graine, 0)); d = noise.voronoi(p)[0]; v.co *= r * (1.02 - .62 * min(.7, d[1] - d[0]) + .05 * noise.noise(p * 2))
    o = objet('feuille', bm, Mat('papier', Base_Color=lin('#eceef6'), Roughness=.8).m, False); o.location = loc; o.rotation_euler = (graine, graine * 2, 0)
def corbeille(x, y):
    'corbeille à papier en fil de métal : trois cercles et des tiges croisées'
    m = Mat('laque', Base_Color=lin('#161a30'), Metallic=.3, Roughness=.35).m; H, R0, R1 = 3.5, 1.35, 1.85; R = lambda z: R0 + (R1 - R0) * z / H
    def tige(p, q, e):
        o = tour('tige', m, [(e, 0), (e, (q - p).length)], n=8); o.matrix_world = Matrix.Translation(p) @ (q - p).to_track_quat('Z', 'Y').to_matrix().to_4x4()
    N = 44
    for k in range(N):
        a = k / N * math.tau
        for s in (-1, 1):
            pts = [Vector((x + R(H * i / 5) * math.cos(a + s * .22 * i / 5), y + R(H * i / 5) * math.sin(a + s * .22 * i / 5), H * i / 5 + .05)) for i in range(6)]
            for p, q in zip(pts, pts[1:]): tige(p, q, .017)
    for z, e in ((.05, .07), (H * .5, .03), (H + .05, .085)):
        bm = bmesh.new(); n = 96; an = [[bm.verts.new((x + (R(z) + e * math.cos(j / 12 * math.tau)) * math.cos(i / n * math.tau), y + (R(z) + e * math.cos(j / 12 * math.tau)) * math.sin(i / n * math.tau), z + e * math.sin(j / 12 * math.tau))) for j in range(12)] for i in range(n)]
        for i in range(n):
            for j in range(12): bm.faces.new((an[i][j], an[(i + 1) % n][j], an[(i + 1) % n][(j + 1) % 12], an[i][(j + 1) % 12]))
        objet('cercle', bm, m)
    tour('fond', m, [(0, .06), (R0, .06), (R0, .02)], (x, y, 0))
def lendemain():
    # Le portable est cadré de près, la corbeille est loin derrière : la hauteur du bureau (T) la place dans la feuille
    T, BX, BY = (9.5, 0., 34.) if HAUT else (16.2, -10.8, 28.3)
    p = Mat('parquet', Base_Color=lin('#c9cfe2'), Roughness=.42); c = p.n('ShaderNodeTexCoord'); m = p.n('ShaderNodeMapping', {'Rotation': (0, 0, math.radians(64))}); p.l(c.outputs['Object'], m.inputs[0])
    k = p.n('ShaderNodeTexBrick', {'Color1': lin('#b9c0d8'), 'Color2': lin('#d3d8e8'), 'Mortar': lin('#6b7394'), 'Scale': 1., 'Mortar Size': .018, 'Brick Width': 11., 'Row Height': 1.25}, offset=.37); p.l(m.outputs[0], k.inputs[0])
    v = p.n('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); v.inputs[0].default_value = .5; p.l(k.outputs[0], v.inputs[6]); g = p.n('ShaderNodeTexNoise', {'Scale': 1.6, 'Detail': 7}); e = p.n('ShaderNodeMapping', {'Scale': (.18, 4, 1)}); p.l(m.outputs[0], e.inputs[0]); p.l(e.outputs[0], g.inputs[0])
    r = p.n('ShaderNodeValToRGB'); p.l(g.outputs[0], r.inputs[0]); r.color_ramp.elements[0].color = lin('#8f97b8'); r.color_ramp.elements[0].position = .3; r.color_ramp.elements[1].position = .62; p.l(r.outputs[0], v.inputs[7]); p.l(v.outputs[2], p.b.inputs['Base Color'])
    p.relief(p.math('ADD', k.outputs[1], p.math('MULTIPLY', g.outputs[0], -.25)), -.3, .03); boite('sol', p.m, -90, 90, -40, 300, -1, 0)
    corbeille(BX, BY); f = facade_jetee()
    # Debout sur la tranche : un bout au fond, l'afficheur dehors, appuyée au bord
    f.matrix_world = Matrix.Translation((BX - .5, BY - .1, 3.2)) @ Matrix.Rotation(math.radians(-10), 4, 'Z') @ Matrix.Rotation(math.radians(66), 4, 'Y') @ Matrix.Rotation(math.radians(82), 4, 'X') @ Matrix.Scale(.45, 4)
    for q, r, g in (((-.75, -.7, .75), .75, 1), ((.65, -.8, .8), .72, 2), ((.1, .8, .8), .8, 3), ((-.8, .35, 1.9), .7, 4), ((.95, .3, 2.0), .74, 5), ((.7, -.75, 2.2), .62, 6), ((2.9, -1.6, .55), .62, 7), ((-2.7, 1.9, .5), .55, 8)): boule((BX + q[0], BY + q[1], q[2]), r, g)
    ht = Vector((BX - 1.75, BY + .1, 5.0))
    for k, (col, q) in enumerate((('#e9ecf6', ((-.9, -.5, .1), (-1.5, -1.1, -1.6), (-1.35, -1.5, -3.4), (-2.3, -2.0, -4.9))), ('#7f88a8', ((-.6, -.7, .35), (-1.1, -1.5, -1.2), (-.75, -1.9, -2.6))), ('#1a1c26', ((-1.1, -.2, .3), (-2.0, -.5, -1.4), (-1.9, -.6, -2.9))))): fil([ht] + [ht + Vector(v) for v in q], col, .055)
    # Le bureau et le portable d'aujourd'hui
    b = Mat('bureau', Base_Color=lin('#dfe3ee'), Roughness=.5).m; bloc('bureau', b, 40 if HAUT else 24, 5.2, .12, T - .22, T, 0 if HAUT else 10.1, -.75, .03)
    d = Mat('dalle'); t = d.n('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.abspath(ETAT)); uv = d.n('ShaderNodeUVMap'); d.l(uv.outputs[0], t.inputs[0]); em = d.n('ShaderNodeEmission', {'Strength': 1.15}); d.l(t.outputs[0], em.inputs[0]); d.l(em.outputs[0], d.out.inputs[0])
    avant = set(bpy.data.objects); ordinateur(104, d.m, '#c2c7d6', .3); tout = bpy.data.objects.new('ordinateur', None); bpy.context.collection.objects.link(tout)
    for o in set(bpy.data.objects) - avant - {tout}:
        if o.parent is None: o.parent = tout
    tout.location.z = T
    # Le soleil du matin, bas, à travers une fenêtre à carreaux
    s = bpy.data.lights.new('soleil', 'SUN'); s.energy = 9; s.angle = math.radians(.5); s.color = (1., .90, .76); o = bpy.data.objects.new('soleil', s); bpy.context.collection.objects.link(o)
    dr = Vector((.80, .34, -.50)).normalized(); o.rotation_euler = dr.to_track_quat('-Z', 'Y').to_euler(); u, w = dr.to_track_quat('-Z', 'Y').to_matrix().col[0], dr.to_track_quat('-Z', 'Y').to_matrix().col[1]
    noir = Mat('cadre', Base_Color=(0, 0, 0, 1)).m; C = Vector((BX, BY, 2.2)) - dr * 40; L2, H2 = 11., 7.
    def montant(a0, a1, b0, b1):
        bm = bmesh.new(); bm.faces.new([bm.verts.new(C + u * a + w * b) for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1))]); q = objet('montant', bm, noir, False); q.visible_camera = q.visible_diffuse = q.visible_glossy = False
    for a0, a1, b0, b1 in ((-90, -L2, -90, 90), (L2, 90, -90, 90), (-L2, L2, -90, -H2), (-L2, L2, H2, 90), (-.22, .22, -H2, H2), (-L2, L2, 1.6, 2.0)): montant(a0, a1, b0, b1)
    monde('#93a5e6', .75); aire((14, -10, 26), (BX, BY, 0), 14, 14, (.62, .72, 1.), 5200)
    large, dist, sx, sy = (3.45, 10., 0, .488) if HAUT else (4.1, 7., -.325, .045)
    cam, co = objectif(large, dist); a = math.radians(24); vise = Vector((0, .85, T + 1.03)); co.location = vise + dist * Vector((0, -math.cos(a), math.sin(a))); co.rotation_euler = (math.pi / 2 - a, 0, 0); cam.shift_x = sx; cam.shift_y = sy

# ---------------------------------------------------------------- La porte entrouverte
def porte():
    MUR = 4.6; X, FENTE = (-3.3, .05) if HAUT else (-2.7, .104); LP, HP = 4.4, (11.5 if HAUT else 7.6)
    mur = enduit('#7f86a6'); laque = Mat('laque', Base_Color=lin('#5c668f'), Roughness=.32); laque.relief(laque.bruit(40, 3), .06, .01)
    # Le mur, percé ; le battant est tenu à gauche et la fente s'ouvre à sa droite
    boite('mur', mur, -40, X - LP, MUR, MUR + .5, 0, 30); boite('mur', mur, X + FENTE, 40, MUR, MUR + .5, 0, 30); boite('mur', mur, X - LP, X + FENTE, MUR, MUR + .5, HP, 30)
    boite('battant', laque.m, X - LP, X, MUR + .10, MUR + .34, 0, HP, .02)
    for z0, z1 in ((.7, HP * .40), (HP * .46, HP - .7)): boite('panneau', laque.m, X - LP + .6, X - .7, MUR + .05, MUR + .12, z0, z1, .035)
    for q in ((X - LP - .42, X - LP, 0, HP + .42), (X + FENTE, X + FENTE + .42, 0, HP + .42), (X - LP - .42, X + FENTE + .42, HP, HP + .42)): boite('chambranle', laque.m, q[0], q[1], MUR - .10, MUR + .02, q[2], q[3], .03)
    o = tour('poignee', brosse('#c3c8da', .2), [(0, .30), (.16, .29), (.21, .22), (.19, .12), (.08, .06), (.08, 0)], (X - .36, MUR + .10, HP * .43)); o.rotation_euler.x = math.pi / 2
    p = Mat('parquet', Base_Color=lin('#3a3044'), Roughness=.34); c = p.n('ShaderNodeTexCoord'); m = p.n('ShaderNodeMapping', {'Rotation': (0, 0, math.pi / 2)}); p.l(c.outputs['Object'], m.inputs[0])
    k = p.n('ShaderNodeTexBrick', {'Color1': lin('#2c2436'), 'Color2': lin('#43364a'), 'Mortar': lin('#0a080e'), 'Scale': 1., 'Mortar Size': .012, 'Brick Width': 5., 'Row Height': .62}, offset=.37); p.l(m.outputs[0], k.inputs[0]); p.l(k.outputs[0], p.b.inputs['Base Color'])
    p.l(p.bornes(p.bruit(2.5, 7, etire=(6, .5, 1)), .22, .55), p.b.inputs['Roughness']); p.relief(p.math('ADD', k.outputs[1], p.math('MULTIPLY', p.bruit(3, 6, etire=(8, .4, 1)), -.3)), -.25, .02); boite('sol', p.m, -40, 40, -40, MUR + .5, -.4, 0)
    pose_ordinateur(Mat('dort', Base_Color=lin('#050609')).m, (X + .5, -.2, 0), -18)
    # La pièce d'à côté : une seule lampe, haute, dans l'axe de la fente
    boite('clarte', lampe('clarte', BLANC, 7.), X - 6, X + 6, MUR + 9, MUR + 9.1, -14, 14)
    li = bpy.data.lights.new('lampe', 'SPOT'); li.energy = 90000; li.color = BLANC; li.shadow_soft_size = .10; li.spot_size = math.radians(80); o = bpy.data.objects.new('lampe', li); bpy.context.collection.objects.link(o); o.location = (X + FENTE / 2 - .1, MUR + 6, 7.4); o.rotation_euler = (Vector((X, 0, 0)) - o.location).to_track_quat('-Z', 'Y').to_euler()
    aire((-12, -8, 9), (0, 4, 3), 4, 5, (.30, .42, 1.), 600); aire((8, -6, 9), (0, 0, 0), 5, 5, (.34, .46, 1.), 260, 90); monde('#2a3872', .14)
    if HAUT: camera_droite(16, 14.4, MUR, 26, 7.5)
    else: camera_droite(16.2, 6.6, MUR, 20, 6.2)

globals()[VUE]()
cycles(sc, LG, HT, SPP)
sc.render.filepath = SORTIE; bpy.ops.render.render(write_still=True); print('RENDU', round(time.time() - T0), 's')
