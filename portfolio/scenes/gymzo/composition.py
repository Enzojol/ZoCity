# Composition : ce qui est posé, où, et sous quelle lumière
REGARD = 'AgX - Punchy'; EXPO = 0.12

# mur de béton
gx, gz = np.meshgrid(np.linspace(-2.39, 2.39, 800), np.linspace(-.29, 2.69, 500))
murV = np.stack([gx, -commun(gx, gz), gz], -1).reshape(-1, 3)
objet('mur', murV, grille(800, 500), mat_beton())

# vieilles couches
pose('v2', -1.42, 1.58, 2.5); pose('v5', 1.50, .62, -3.); pose('v3', -1.45, .55, -2.); pose('v1', 1.52, 1.45, 2.2); pose('v4', -1.60, .95, 3.); pose('v5', -1.02, .52, 4.)
# affiches récentes
pose('k70', -1.62, 1.46, -1.6, [('gh', .13, .035)])
pose('push', -1.66, .53, 1.4)
pose('bras', 1.62, 1.52, 1.8)
pose('reps', 1.64, .58, -1.3, [('db', .12, .03)])
pose('nuit', -1.02, 1.52, .9, lueur=.10, sombre=.9)
pose('relief', -1.03, .57, -1.1)
pose('fait', 1.02, 1.48, -1.0)
pose('haltere', 1.06, .57, 1.2, [('db', .10, .03)])
pose('centre', 0, 1.045, .25, [('dh', .17, .038)], lueur=.16, pas=.0022)
pose('bandeau', 0, .236, -.5, [('db', .07, .025)], pas=.0025)

# coulures de colle
colle = mat_simple('colle', (.80, .76, .68), .16, grain=.1, Alpha=.6, Transmission_Weight=.0, Coat_Weight=.6)
for x, z, L in [(-.64, .046, .034), (-.38, .044, .03), (.43, .042, .034), (.58, .042, .03)] + \
    [(rng.uniform(-1.95, -.95), rng.uniform(.9, 1.1), rng.uniform(.06, .3)) for _ in range(9)] + \
    [(rng.uniform(.95, 1.95), rng.uniform(.95, 1.1), rng.uniform(.06, .3)) for _ in range(9)] + \
    [(rng.uniform(-1.9, -.75), rng.uniform(.07, .1), .05) for _ in range(6)]:
    coulure(x, z, L, rng.uniform(.004, .008), colle)

# trottoir
s = 200; gx, gy = np.meshgrid(np.linspace(-4, 4, s), np.linspace(-5, .05, s))
objet('sol', np.stack([gx, gy, 0 * gx], -1).reshape(-1, 3), grille(s, s), mat_sol())

# seau de colle
zinc = mat_simple('zinc', (.52, .54, .56), .34, 1., .35, 14)
pate = mat_simple('pate', (.86, .82, .74), .22, 0, .06, 30, Coat_Weight=.5)
SX, SY = 1.03, -.46
V, F = tour([(.0, .012), (.118, .012), (.120, .0), (.126, .0), (.129, .02), (.140, .12), (.143, .122), (.146, .128), (.143, .134), (.150, .20), (.153, .202), (.156, .208), (.153, .214), (.162, .292), (.168, .294), (.171, .300), (.168, .306), (.160, .306), (.157, .300), (.140, .08), (.128, .03)])
objet('seau', V + [SX, SY, 0], F, zinc)
V, F = tour([(.0001, .245), (.08, .246), (.14, .247), (.153, .252)]); objet('pate', V + [SX, SY, 0], F, pate)
a = np.linspace(0, np.pi, 40); inc = 1.15
tube([(SX + .172 * math.cos(q), SY - .172 * math.sin(q) * math.sin(inc), .285 - .172 * math.sin(q) * math.cos(inc) * -.2) for q in a], .0035, zinc, 'anse')
for ang, L in ((-1.9, .20), (-1.6, .12), (-1.25, .16), (-2.3, .09)):
    n = 40; t = np.linspace(0, 1, n); z = .304 - L * t; r = .126 + (.168 - .126) * z / .3 + .003
    larg = (.011 * (1 - .6 * t) + .009 * np.exp(-((t - .95) / .05) ** 2)) * np.minimum(1, (1 - t) / .03 + .05); g = np.linspace(-1, 1, 9)
    A = ang + larg[:, None] / r[:, None] * g; R = r[:, None] + .006 * np.sqrt(np.clip(1 - g ** 2, 0, 1)) - .001
    objet('bave', np.stack([SX + R * np.cos(A), SY + R * np.sin(A), np.repeat(z[:, None], 9, 1)], -1).reshape(-1, 3), grille(9, n), pate)

# brosse posée en travers du seau
bois = mat_simple('bois', (.42, .22, .09), .45, 0, .5, 18); noir = mat_simple('noir', (.02, .02, .022), .4, 0, .3)
soie = mat_simple('soie', (.50, .42, .30), .7, 0, .5, 200)
br = bpy.data.objects.new('brosse', None); col.objects.link(br); pieces = []
p = boite('manche', (.30, .026, .020), bois, .009); p.location = (.20, 0, 0); pieces.append(p)
p = boite('bloc', (.055, .19, .030), bois, .008); p.location = (.03, 0, 0); pieces.append(p)
p = boite('virole', (.030, .185, .026), zinc, .004); p.location = (-.005, 0, 0); pieces.append(p)
c = bpy.data.curves.new('soies', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = .0011; c.bevel_resolution = 1
for i in range(900):
    y0, z0 = rng.uniform(-.09, .09), rng.uniform(-.011, .011); q = c.splines.new('POLY'); q.points.add(3); l = rng.uniform(.075, .09)
    for k in range(4): t = k / 3; q.points[k].co = (-.018 - l * t, y0 * (1 + .10 * t) + rng.normal(0, .001) * k, z0 * (1 + .5 * t) - .012 * t * t, 1)
p = bpy.data.objects.new('soies', c); col.objects.link(p); c.materials.append(soie); pieces.append(p)
for p in pieces: p.parent = br
br.location = (SX - .10, SY - .02, .325); br.rotation_euler = (.25, .06, -.35)

# rouleaux d'affiches empilés au sol
def rouleau(x, y, z0, r, L, cap, nom):
    t = np.linspace(0, 6.4 * np.pi, 150); R = r - .0017 * t; n = 60; z = np.linspace(0, L, n)
    R = R + .010 * np.clip(1 - t / 1.2, 0, 1) ** 2   # bord extérieur qui bâille
    P = np.stack([np.repeat((R * np.cos(t))[None], n, 0), np.repeat((R * np.sin(t))[None], n, 0), np.repeat(z[:, None], 150, 1)], -1).reshape(-1, 3)
    UV = np.stack([np.repeat((t / t[-1])[None], n, 0), np.repeat((z / L)[:, None], 150, 1)], -1).reshape(-1, 2)
    o = objet('rouleau', P, grille(150, n), mat_affiche(nom), UV)
    o.matrix_world = Matrix.Translation((x, y, z0 + r + .004)) @ Matrix.Rotation(math.radians(cap), 4, 'Z') @ Matrix.Rotation(-math.pi / 2, 4, 'X') @ Matrix.Rotation(x * 7, 4, 'Z')
rouleau(-1.07, -.52, 0, .060, .62, 34, 'rouleau'); rouleau(-.925, -.56, 0, .058, .60, 31, 'bandeau'); rouleau(-1.21, -.49, 0, .056, .58, 38, 'rouleau')
rouleau(-1.005, -.55, .104, .054, .60, 36, 'fait')

# lambeaux tombés au sol
def boule(x, y, R, mat, g):
    # boulette froissée : facettes irrégulières, arêtes franches, plis fins par-dessus
    r = np.random.default_rng(g); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.)
    d = r.normal(size=(14, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; c_ = r.uniform(.72, .95, 14)
    for q in bm.verts:
        p = np.array(q.co); k = min(1.12, np.min(c_ / np.maximum(d @ p, .05))) * (1 + r.normal(0, .085)); q.co = Vector(p * k + r.normal(0, .045, 3))
    bmesh.ops.triangulate(bm, faces=bm.faces[:]); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=2, use_grid_fill=True)
    for q in bm.verts: q.co = q.co * (1 + r.normal(0, .010))
    P = np.array([q.co for q in bm.verts]) * R; F_ = [[q.index for q in f.verts] for f in bm.faces]; bm.free()
    P[:, 2] -= P[:, 2].min(); objet('boule', P + [x, y, 0], F_, mat, lisse=False)
papier = mat_simple('papier', (.74, .68, .56), .55, 0, .12, 30); imprime = mat_simple('imprime', (.90, .10, .008), .5, 0, .2, 30)
boule(-.36, -.36, .066, papier, 3); boule(.34, -.42, .054, imprime, 8); boule(.47, -.30, .046, papier, 12)

# lampe col de cygne
email = mat_simple('email', (.012, .013, .015), .25, 0, .2, 20, Coat_Weight=.6); interieur = mat_simple('interieur', (.85, .80, .70), .4)
LP = Vector((-1.29, -.50, 1.84)); VISE = Vector((.15, -.95, .85)); axe = (LP - VISE).normalized(); M = Matrix.Translation(LP) @ axe.to_track_quat('Z', 'Y').to_matrix().to_4x4()
V, F = tour([(.135, -.01), (.138, -.006), (.134, .004), (.110, .055), (.060, .095), (.036, .110), (.034, .150), (.028, .160), (.0005, .162)]); o = objet('abat', V, F, email); o.matrix_world = M
V, F = tour([(.133, -.009), (.129, .003), (.106, .052), (.057, .091), (.0005, .097)]); o = objet('abat_int', V, F[:, ::-1], interieur); o.matrix_world = M
amp = N('ampoule'); amp.set(Emission_Color=(1., .62, .30, 1), Emission_Strength=34.); V, F = tour([(.0005, -.004), (.018, .0), (.030, .014), (.034, .034), (.026, .056), (.014, .072), (.014, .095)]); o = objet('ampoule', V, F, amp.m); o.matrix_world = M
h = M @ Vector((0, 0, .155)); t = np.linspace(0, 1, 40); A, B, C, E_ = h, h + axe * .22, Vector((h.x - .30, h.y + .1, 2.35)), Vector((h.x - .30, .0, 2.6))
tube([tuple(A * (1 - q) ** 3 + B * 3 * q * (1 - q) ** 2 + C * 3 * q * q * (1 - q) + E_ * q ** 3) for q in t], .011, email, 'col')

for o in col.objects:
    if o.name.split('.')[0] in ('abat', 'abat_int', 'ampoule', 'col'): o.visible_shadow = False

# ---------- lumière ----------
def lampe(nom, typ, pos, vise, watts, coul, **k):
    d = bpy.data.lights.new(nom, typ); d.energy = watts; d.color = coul
    for a_, b_ in k.items(): setattr(d, a_, b_)
    o = bpy.data.objects.new(nom, d); col.objects.link(o); o.location = pos
    o.rotation_euler = (Vector(vise) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); return o
lampe('rasante', 'SPOT', (-2.35, -.95, 2.6), (.10, 0, 1.12), 1900, (1., .82, .60), spot_size=math.radians(41), spot_blend=1., shadow_soft_size=.05)
lampe('pratique', 'SPOT', LP - axe * .02, (-.95, 0, 1.25), 46, (1., .66, .36), spot_size=math.radians(120), spot_blend=.8, shadow_soft_size=.04)
lampe('nuit', 'AREA', (3.2, -3.2, 2.6), (.3, 0, .8), 46, (.48, .64, 1.), size=2.5)
lampe('face', 'AREA', (0, -4.2, 1.6), (0, 0, 1.1), 24, (.86, .90, 1.), size=2.)
w = bpy.data.worlds.new('nuit'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.05, .09, .17, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .35

# ---------- caméra ----------
cam = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cam); col.objects.link(co); sc.camera = co
cam.lens = 40; co.location = (0, -4.54, 1.25); co.rotation_euler = (math.pi / 2, 0, 0); cam.shift_y = -.083
cam.dof.use_dof = True; cam.dof.focus_distance = 4.5; cam.dof.aperture_fstop = 2.8
