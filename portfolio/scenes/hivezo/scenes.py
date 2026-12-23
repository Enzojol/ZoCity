# ATELIER : dossier de travail avec polices/GG800.ttf, flamme.png, gravures et proposition.png, non fourni.
import bpy, sys, os, math, random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pierre as M, figurine as F
from mathutils import Vector as V

A = sys.argv[sys.argv.index('--') + 1 :]
SORTIE = A[0]
Q = 1
QUOI = A[1:]
B = os.environ['ATELIER'] + '/'
POL = B + 'polices/GG800.ttf'
E = lambda n: max(12, int(n * (0.6 if Q == 1 else 0.6)))
BLEU = (0.16, 0.48, 1.0)
OR = (1.0, 0.50, 0.16)
BLANC = (1, 0.95, 0.88)


def flamme(loc, h, or_=False, f=5.0, rot=0):
    return M.image_plan(B + ('flamme-or.png' if or_ else 'flamme.png'), h * 0.51, h, loc, (0, 0, rot), emission=f, additif=True)


def bete(n, loc, ech, az=0, rond=0.011):
    e, ms = F.charger(n, rond=0 if n in F.BRUT or n == 'demarche' else rond)
    e.location = loc
    e.scale = (ech,) * 3
    e.rotation_euler = (0, 0, math.radians(az))
    return e, ms


def coupe(loc, rot, ech=1):
    fer = M.metal('fer', (0.05, 0.052, 0.06), 0.5, (0.42, 0.43, 0.46), 0.7)
    import bmesh

    bm = bmesh.new()
    prof = [(0, 0), (0.10, 0.01), (0.17, 0.05), (0.20, 0.11), (0.215, 0.115), (0.20, 0.135), (0.17, 0.12), (0.12, 0.075), (0, 0.06)]
    n = 28
    R = []
    for r, z in prof:
        R.append([bm.verts.new((r * math.cos(6.2832 * i / n), r * math.sin(6.2832 * i / n), z)) for i in range(n)])
    for a, b in zip(R, R[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    me = bpy.data.meshes.new('coupe')
    bm.to_mesh(me)
    bm.free()
    o = M.lien(me, fer, loc, rot, (ech,) * 3)
    M.bloc(0.07, 0.34, 0.07, fer, V(loc) + V((0, 0.13, -0.04)), (math.radians(-24), 0, 0), usure=0.012)
    M.bloc(0.13, 0.05, 0.34, fer, V(loc) + V((0, 0.30, -0.10)), usure=0.012)


# ---------------------------------------------------------------- corridor de la journée
LB = 3.6


def cam_couloir(cx, largeur, H, s):
    p = math.radians(13)
    d = V((0, -math.cos(p), math.sin(p)))
    bas = -0.62
    # le bas de l'image coupe la tranche de la dalle, le haut finit dans le noir
    z = V((cx, -1.75, bas)) + V((0, math.sin(p), math.cos(p))) * H / 2
    M.camera(z + d * 20, z, ortho=max(largeur, H))


def bande(g):
    s = M.scene((1600), int(1600 * 4.6 / (4 * LB)), E(140), 0, Q)
    r = random.Random(g)
    P = M.pierre()
    P2 = M.pierre('dalle', (0.085, 0.095, 0.12), (0.20, 0.20, 0.205))
    # mur : assises irrégulières, un arc aveugle par travée
    h = 0
    for a in range(13):
        dz = r.uniform(0.34, 0.46)
        x = -LB * 0.6 - r.random()
        while x < 4 * LB + 1:
            dx = r.uniform(0.55, 1.05)
            cx = x + dx / 2
            z = h + dz / 2
            t = (cx % LB) - 2.05
            creux = M.dans_ogive(t, z, 2.0, 1.25, 0.02)
            M.bloc(
                dx - 0.02,
                0.5,
                dz - 0.02,
                P,
                (cx, (0.62 if creux else 0.2) + r.uniform(-0.02, 0.03), z),
                (r.uniform(-0.01, 0.01), r.uniform(-0.008, 0.008), r.uniform(-0.012, 0.012)),
                r,
            )
            x += dx
        h += dz
    for b in range(-1, 5):
        X = b * LB
        M.voussoirs(2.0, 1.25, 0.30, 0.62, P, lambda x, z, t, bdim: M.bloc(*bdim, P, (X + 2.05 + x, 0.06, z), (0, -t, 0), r), r)
        for c in (-1, 1):
            z = 0
            while z < 1.2:
                dz = r.uniform(0.36, 0.44)
                M.bloc(0.30, 0.62, dz - 0.015, P, (X + 2.05 + c * 1.15, 0.06, z + dz / 2), (0, 0, 0), r)
                z += dz
        # pilier et torche
        M.bloc(0.78, 0.62, 0.30, P, (X, -0.22, 0.15), (0, 0, 0), r)
        z = 0.30
        while z < 5:
            dz = r.uniform(0.42, 0.6)
            M.bloc(0.52, 0.46, dz - 0.012, P, (X + r.uniform(-0.012, 0.012), -0.16, z + dz / 2), (0, 0, 0), r)
            z += dz
        coupe((X, -0.72, 1.18), (0, 0, 0), 1.05)
        for q in range(3):
            c = bpy.data.meshes.new('pic')
            import bmesh

            bm = bmesh.new()
            bmesh.ops.create_cone(bm, segments=5, radius1=0.075, radius2=0.0, depth=r.uniform(0.35, 0.6))
            bm.to_mesh(c)
            bm.free()
            M.lien(c, P, (X + (q - 1) * 0.17 + 0.02, -0.62 - 0.05 * r.random(), 0.2), (r.uniform(0.0, 0.12), r.uniform(-0.12, 0.12), 0))
    M.noirfond(0.95)
    # dalles
    y = 0.1
    while y > -1.75:
        dy = 0.62
        x = -1 - r.random()
        while x < 4 * LB + 1:
            dx = r.uniform(0.6, 1.15)
            M.bloc(
                dx - 0.025,
                dy - 0.02,
                0.3,
                P2,
                (x + dx / 2, y - dy / 2, -0.15 + r.uniform(-0.012, 0.012)),
                (r.uniform(-0.012, 0.012), r.uniform(-0.01, 0.01), 0),
                r,
            )
            x += dx
        y -= dy
    x = -1
    while x < 4 * LB + 1:
        dx = r.uniform(1.0, 1.9)
        M.bloc(dx - 0.02, 0.5, 0.62, P, (x + dx / 2, -1.60, -0.62), (0, 0, 0), r)
        x += dx
    cam_couloir(2 * LB - 0.55, 4 * LB, 4.6, s)
    return s


def torche_neutre(X, f=1):
    M.lampe((X + 0.12, -1.0, 1.66), 95 * f, (1, 0.97, 0.93), 0.10)


def couloir():
    for g in (1, 2):
        bande(g)
        M.fond(0.05, 0.062, 0.09)
        l = M.lampe((2 * LB, -14, 16), 900, (0.62, 0.75, 1), typ='AREA', vers=(2 * LB, 0, 1), taille=9)
        M.rendre(f'{SORTIE}/couloir{g}-nuit.png')
        M.fond(0.0, 0.0, 0.0)
        l.data.energy = 0
        for b in range(-1, 5):
            torche_neutre(b * LB)
        M.rendre(f'{SORTIE}/couloir{g}-feu.png')


BETES = {'reunion': (2.15, 10), 'repas': (2.25, 4), 'formation': (2.7, -24), 'sport': (1.24, 16)}


def eclairage_bete():
    torche_neutre(-2.05, 1.7)
    torche_neutre(1.55, 1.1)
    M.lampe((-1.2, -5, 3.4), 150, (1, 0.97, 0.94), typ='AREA', vers=(0, 0, 0.7), taille=1.4)
    M.fond(0.05, 0.055, 0.07)


def ombre_sol():
    me = bpy.data.meshes.new('sol')
    me.from_pydata([(-6, -5, 0), (6, -5, 0), (6, 0.0, 0), (-6, 0.0, 0)], [], [(0, 1, 2, 3)])
    o = M.lien(me, M.pierre())
    o.is_shadow_catcher = True


def betes():
    for n, (e, az) in BETES.items():
        s = M.scene(720, 620, E(160), 0, Q)
        ombre_sol()
        bete(n, (0, -0.85, 0), e, az)
        eclairage_bete()
        cam_couloir(0, 3.24, 3.24 * 620 / 720, s)
        M.rendre(f'{SORTIE}/bete-{n}.png', alpha=True)


def heros():
    GUET = F.MODELES + 'heros/guet.glb'
    MARCHE = F.MODELES + 'heros/marche.glb'
    for f, act, t in [(MARCHE, 'marche', [0, 0.17, 0.34, 0.5, 0.67, 0.84]), (GUET, 'attaque', [0, 0.12, 0.24, 0.34, 0.42, 0.5, 0.62, 0.8])]:
        s = M.scene(560, 540, E(110), 0, Q)
        ombre_sol()
        av = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=f)
        n = [o for o in bpy.data.objects if o not in av]
        for o in list(n):
            if o.name.startswith('Icosphere'):
                bpy.data.objects.remove(o)
                n.remove(o)
        e = bpy.data.objects.new('h', None)
        s.collection.objects.link(e)
        for o in n:
            if o.parent is None:
                o.parent = e
        e.location = (0, -0.95, 0)
        e.scale = (0.90,) * 3
        e.rotation_euler = (0, 0, math.radians(62))
        eclairage_bete()
        M.lampe((-2, -5, 2), 30, (1, 0.97, 0.94), typ='AREA', vers=(0, 0, 0.9), taille=1)
        ac = next(a for a in bpy.data.actions if a.name.startswith(act))
        for o in n:
            if o.type == 'ARMATURE':
                o.animation_data_create()
                [setattr(tr, 'mute', True) for tr in o.animation_data.nla_tracks]
                o.animation_data.action = ac
                if hasattr(o.animation_data, 'action_slot') and ac.slots:
                    o.animation_data.action_slot = ac.slots[0]
        cam_couloir(0, 3.3, 3.3 * 540 / 560, s)
        for i, u in enumerate(t):
            fr = ac.frame_range[0] + u * (ac.frame_range[1] - ac.frame_range[0])
            s.frame_set(int(fr), subframe=fr % 1)
            M.rendre(f'{SORTIE}/heros-{act}-{i}.png', alpha=True)


# ---------------------------------------------------------------- la semaine, une rotonde de sept niches
def semaine(forme):
    haut = forme != 'large'
    s = M.scene(*{'large': (1920, 1146), 'haut': (1080, 2100), 'post': (1080, 1350)}[forme], E(150), 1.15, Q)
    r = random.Random(7)
    P = M.pierre()
    P2 = M.pierre('dalle', (0.085, 0.095, 0.12), (0.20, 0.20, 0.205))
    tranche = M.pierre('tranche', (0.016, 0.019, 0.026), (0.045, 0.047, 0.052), (0.20, 0.21, 0.23))
    os_ = M.metal('os', (0.92, 0.80, 0.58), 0.7, (1, 0.93, 0.76), 0)
    os_.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1, 0.80, 0.52, 1)
    os_.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0.30
    AK = 0.75 if haut else 1.0
    J = [
        ('Lundi', 'reunion', '9 h', 1.85),
        ('Mardi', 'sport', '19 h', 0.90),
        ('Mercredi', 'formation', '14 h', 2.25),
        ('Jeudi', 'important', '10 h', 0.80),
        ('Vendredi', 'repas', '12 h', 2.0),
        ('Samedi', 'sortie', '18 h', 1.06),
        ('Dimanche', None, '', 1),
    ]
    R = 8.4
    LN = 1.66
    HD = 1.12
    soc = {'large': 1.8, 'haut': 0.95, 'post': 1.5}[forme]
    if forme == 'post':
        places = [((i % 4 - 1.5) * 0.262, 2.8 - 2.8 * (i // 4), i) for i in range(7)]
    elif haut:
        places = [((-0.131 if i % 2 == 0 else 0.131), 7.6 - 2.5 * (i // 2), i) for i in range(7)]
    else:
        places = [((i - 3) * 0.262, 0.0, i) for i in range(7)]
    pol = lambda a, rr, z: (rr * math.sin(a), rr * math.cos(a) - R, z)
    ht = 13.2 if haut else 6.2
    AM = {'large': 1.25, 'haut': 0.62, 'post': 0.80}[forme]
    h = 0
    while h < ht:
        dz = r.uniform(0.30, 0.40)
        a = -AM - r.random() * 0.05
        while a < AM:
            da = r.uniform(0.055, 0.115)
            ac = a + da / 2
            z = h + dz / 2
            if not any(
                (z - pz - soc > -0.1 and M.dans_ogive((ac - pa) * R, z - pz - soc, LN, HD, 0.10 + da * R * 0.12, AK))
                or (abs((ac - pa) * R) < LN / 2 + 0.3 and pz + soc - 0.34 < z < pz + soc)
                for pa, pz, _ in places
            ):
                M.bloc(
                    da * R - 0.02, 0.6, dz - 0.02, P, pol(ac, R + r.uniform(-0.03, 0.03) + 0.2, z), (r.uniform(-0.012, 0.012), 0, -ac), r
                )
            a += da
        h += dz
    for pa, pz, i in places:
        n, b, hr, ec = J[i]
        rot = -pa
        base = pz + soc
        c, sn = math.cos(pa), math.sin(pa)
        loc = lambda x, y, z: V(pol(pa, R, 0)) + V((x * c + y * sn, -x * sn + y * c, z))  # y vers le fond
        M.voussoirs(LN, HD, 0.30, 0.72, P, lambda x, z, t, bdim: M.bloc(*bdim, P, loc(x, 0.06, z + base), (0, -t, rot), r), r, n=10, k=AK)
        for q in (-1, 1):
            z = 0
            while z < HD - 0.05:
                dz = HD / 3
                M.bloc(0.28, 0.72, dz - 0.015, P, loc(q * (LN / 2 + 0.15), 0.06, base + z + dz / 2), (0, 0, rot), r)
                z += dz
        M.bloc(LN + 0.75, 0.95, 0.30, tranche, loc(0, -0.10, base - 0.15), (0, 0, rot), r)
        # fond de la niche
        z = 0
        while z < 3:
            M.bloc(1.0, 0.3, 0.42, P, loc(-0.5, 1.12, base + z + 0.2), (0, 0, rot), r)
            M.bloc(1.0, 0.3, 0.42, P, loc(0.5, 1.12, base + z + 0.2), (0, 0, rot), r)
            for q in (-1, 1):
                M.bloc(0.3, 0.9, 0.42, P, loc(q * (LN / 2 + 0.12), 0.7, base + z + 0.2), (0, 0, rot), r)
            z += 0.44
        passe = i < 2
        auj = i == 2
        teinte = OR if auj or passe else BLEU
        M.texte(
            n if not (haut and hr) else f'{n}, {hr}', POL, {'large': 0.72, 'haut': 0.49, 'post': 0.45}[forme], os_, loc(0, -0.60, base - 0.16), (0, 0, rot), 0.008, 0.006
        )
        if hr and not haut:
            M.texte(hr, POL, 0.80, os_, loc(0, -0.46, base + HD + 1.42), (0, 0, rot), 0.008, 0.006)
        fx = -LN / 2 + 0.16 if i % 2 == 0 else LN / 2 - 0.16
        coupe(loc(fx, -0.36, base), (0, 0, rot), 0.62)
        # jour passé : la créature reste au mur, à la feuille d'or, et sa flamme n'est plus qu'une braise
        flamme(loc(fx, -0.38, base + (0.21 if passe else 0.30)), 0.24 if passe else 0.66 if auj else 0.55, teinte is OR, 1.5, rot)
        M.lampe(loc(fx * 0.86, -0.62, base + 0.52), 5 if passe else 42 if auj else 30, teinte, 0.06)
        M.lampe(loc(fx * 0.5, 0.55, base + 1.5), 5 if passe else 22 if auj else 15, teinte, 0.1)
        if passe:
            l, hb = {'reunion': (1.28, 1.54), 'sport': (1.56, 1.19)}[b]
            M.image_plan(B + f'gravure-{b}.png', l, hb, loc(0, 0.93, base + 0.14 + hb / 2), (0, 0, rot), emission=0.95, additif=True)
            continue
        M.lampe(
            loc(-fx * 1.1, -2.3, base + 1.9),
            30 if b != 'formation' else 40,
            (1, 0.93, 0.84),
            typ='SPOT',
            vers=loc(0, 0.2, base + 0.55),
            rayon=0.12,
            taille=0.62,
        )
        if b:
            bete(b, loc(0, 0.20, base), ec, -math.degrees(pa) * 0.8 + (-16 if b == 'formation' else 0))
    # sol et chevalier
    for q in range(26):
        x = -9 + q * 0.72
        for w in range(18):
            y = -R - 3 + w * 0.72 - 1.0
            d = math.hypot(x, y + R)
            if d < R + 0.2:
                M.bloc(
                    0.70,
                    0.70,
                    0.25,
                    P2,
                    (x + (0.36 if w % 2 else 0), y, -0.125 + r.uniform(-0.015, 0.015)),
                    (r.uniform(-0.012, 0.012), r.uniform(-0.012, 0.012), 0),
                    r,
                )
    if forme == 'post':
        bete('heros', (3.0, -2.6, 0), 1.7, 150)
        M.lampe((1.2, -4.2, 2.2), 70, OR, 0.2)
        M.lampe((4.4, -3.2, 2.4), 60, BLEU, 0.2)
        M.camera((0, -20, 4.9), (0, 0, 4.6), 62)
        M.lampe((0, -9, 11), 260, (0.35, 0.55, 1), typ='AREA', vers=(0, 0, 4), taille=4)
    elif haut:
        bete('heros', (1.35, -1.75, 0), 1.5, 150)
        M.lampe((-0.6, -3.4, 2.2), 70, OR, 0.2)
        M.lampe((2.9, -2.4, 2.4), 60, BLEU, 0.2)
        M.camera((0, -20, 5.6), (0, 0, 5.55), 55)
        M.lampe((0, -9, 13), 260, (0.35, 0.55, 1), typ='AREA', vers=(0, 0, 5), taille=4)
    else:
        bete('heros', (-1.7, -3.5, 0), 1.55, 194)
        M.lampe((-3.4, -5, 2.2), 60, OR, 0.25)
        M.lampe((0.2, -3.6, 2.4), 50, BLEU, 0.25)
        M.lampe((0, -9, 8), 230, (0.35, 0.55, 1), typ='AREA', vers=(0, 0, 2.5), taille=4)
        M.camera((0, -12.9, 3.5), (0, 0, 2.92), 25.6)
    M.fond(0.0025, 0.004, 0.009)
    M.rendre(f'{SORTIE}/semaine-{forme}.png')


# ---------------------------------------------------------------- la herse et ses huit clés
def cle(loc, rot, ech, k, r):
    m = M.metal('laiton', (0.52, 0.33, 0.10), 0.34, (1, 0.80, 0.42), 0.95)
    e = bpy.data.objects.new('cle', None)
    bpy.context.scene.collection.objects.link(e)
    e.location = loc
    e.rotation_euler = rot
    e.scale = (ech,) * 3

    def anneau(x, z, R, rr):
        bpy.ops.mesh.primitive_torus_add(
            major_radius=R, minor_radius=rr, major_segments=40, minor_segments=12, location=(x, 0, z), rotation=(math.pi / 2, 0, 0)
        )
        o = bpy.context.object
        o.data.materials.append(m)
        o.parent = e
        [setattr(p, 'use_smooth', True) for p in o.data.polygons]

    def cyl(z0, z1, rr, seg=20):
        bpy.ops.mesh.primitive_cylinder_add(radius=rr, depth=abs(z1 - z0), vertices=seg, location=(0, 0, (z0 + z1) / 2))
        o = bpy.context.object
        o.data.materials.append(m)
        o.parent = e
        b = o.modifiers.new('b', 'BEVEL')
        b.width = 0.008
        b.segments = 2
        [setattr(p, 'use_smooth', True) for p in o.data.polygons]

    if k % 4 == 0:
        anneau(0, -0.11, 0.10, 0.026)
    elif k % 4 == 1:
        for x, z in ((-0.075, -0.13), (0.075, -0.13), (0, -0.045)):
            anneau(x, z, 0.062, 0.022)
    elif k % 4 == 2:
        anneau(0, -0.08, 0.072, 0.024)
        anneau(0, -0.185, 0.040, 0.02)
    else:
        for x, z in ((-0.06, -0.07), (0.06, -0.07), (-0.06, -0.18), (0.06, -0.18)):
            anneau(x, z, 0.052, 0.02)
    cyl(-0.22, -0.26, 0.052)
    cyl(-0.24, -0.80, 0.026)
    cyl(-0.30, -0.325, 0.042)
    cyl(-0.78, -0.81, 0.036)

    def dent(x, z, l, h):
        o = M.bloc(l, 0.036, h, m, (x, 0, z), usure=0.006, rnd=r)
        o.parent = e

    for q in range(3):
        l = [0.10, 0.15, 0.12, 0.17][(k * 3 + q * 5) % 4]
        dent(0.02 + l / 2, -0.60 - 0.07 * q, l, 0.046)
    dent(0.05, -0.67, 0.05, 0.2)
    return e


def herse(haut):
    s = M.scene(1080 if haut else 1920, 1920 if haut else 1146, E(170), 0.1, Q)
    r = random.Random(5)
    P = M.pierre()
    P2 = M.pierre('dalle', (0.085, 0.095, 0.12), (0.20, 0.20, 0.205))
    fer = M.metal('fer', (0.060, 0.060, 0.066), 0.46, (0.50, 0.50, 0.52), 0.75)
    L, HT = (6.2, 9.6) if haut else (11.0, 6.6)
    pas = 0.86 if haut else 0.92
    hd = 5.6 if haut else 2.2
    lo = 5.5 if haut else 9.4
    kk = 0.75 if haut else 0.62
    # mur et arc
    z = 0
    while z < HT + 1:
        dz = r.uniform(0.42, 0.56)
        x = -L
        while x < L:
            dx = r.uniform(0.7, 1.3)
            if not M.dans_ogive(x + dx / 2, z + dz / 2, lo, hd, 0.30, kk):
                M.bloc(dx - 0.025, 0.8, dz - 0.025, P, (x + dx / 2, -0.35 + r.uniform(-0.03, 0.03), z + dz / 2), (0, 0, 0), r)
            x += dx
        z += dz
    M.voussoirs(lo, hd, 0.55, 1.1, P, lambda x, z, t, bdim: M.bloc(*bdim, P, (x, -0.45, z), (0, -t, 0), r), r, k=kk, n=18)
    # barreaux : verticaux carrés posés d'angle, traverses rivetées, pointes en bas
    n = int(lo / 2 / pas) + 1
    for i in range(-n, n + 1):
        x = i * pas
        o = M.bloc(0.125, 0.125, HT + 2 - 0.75, fer, (x, 0, (HT + 2 + 0.75) / 2), (0, 0, math.pi / 4), r, usure=0.012)
        import bmesh

        c = bpy.data.meshes.new('pt')
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, segments=4, radius1=0.02, radius2=0.13, depth=0.5)
        bm.to_mesh(c)
        bm.free()
        M.lien(c, fer, (x, 0, 0.5), (0, 0, 0))
    zs = [1.02, 2.35, 3.72, 5.42, 7.12, 8.3, 9.5] if haut else [1.02, 2.16, 3.02, 4.72, 5.9, 7.0]
    for z in zs:
        if z < HT + 1.5:
            for a in range(-6, 6):
                M.bloc(1.0, 0.10, 0.15, fer, (a * 1.0 + 0.5, -0.05, z), (0, 0, 0), r, usure=0.012)
            for i in range(-n, n + 1):
                bpy.ops.mesh.primitive_uv_sphere_add(radius=0.055, segments=14, ring_count=8, location=(i * pas, -0.12, z))
                o = bpy.context.object
                o.scale = (1, 0.6, 1)
                o.data.materials.append(fer)
                [setattr(p, 'use_smooth', True) for p in o.data.polygons]
    # sol
    for q in range(30):
        for w in range(16):
            M.bloc(
                0.84,
                0.84,
                0.3,
                P2,
                (-12 + q * 0.86 + (0.43 if w % 2 else 0), -7 + w * 0.86, -0.15 + r.uniform(-0.02, 0.02)),
                (r.uniform(-0.012, 0.012), r.uniform(-0.012, 0.012), 0),
                r,
            )
    # les mots, derrière la herse, éclairés de l'intérieur
    lum = bpy.data.materials.new('mots')
    lum.use_nodes = True
    b = lum.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.9, 0.95, 1, 1)
    b.inputs['Emission Color'].default_value = (0.34, 0.68, 1, 1)
    b.inputs['Emission Strength'].default_value = 1.5
    if haut:
        M.texte('Garder', POL, 2.35, lum, (0, 1.0, 6.42), ep=0.10, biseau=0)
        M.texte('la main', POL, 2.35, lum, (0, 1.0, 4.70), ep=0.10, biseau=0)
    else:
        M.texte('Garder la main', POL, 2.3, lum, (0, 1.0, 4.02), ep=0.10, biseau=0)
    me = bpy.data.meshes.new('fond')
    me.from_pydata([(-14, 0, -1), (14, 0, -1), (14, 0, 26), (-14, 0, 26)], [], [(0, 1, 2, 3)])
    nuit = bpy.data.materials.new('nuit')
    nuit.use_nodes = True
    N = nuit.node_tree.nodes
    K = nuit.node_tree.links
    e = N.new('ShaderNodeEmission')
    g = N.new('ShaderNodeTexCoord')
    n1 = N.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = 0.42
    n1.inputs['Detail'].default_value = 5
    K.new(g.outputs['Object'], n1.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB')
    cr.color_ramp.elements[0].position = 0.3
    cr.color_ramp.elements[0].color = (0.004, 0.010, 0.03, 1)
    cr.color_ramp.elements[1].position = 0.75
    cr.color_ramp.elements[1].color = (0.03, 0.11, 0.30, 1)
    K.new(n1.outputs[0], cr.inputs[0])
    K.new(cr.outputs[0], e.inputs[0])
    K.new(e.outputs[0], N['Material Output'].inputs[0])
    M.lien(me, nuit, (0, 7, 0))
    M.lampe((0, 3.2, 4.5), 900, BLEU, typ='AREA', vers=(0, -3, 0), taille=5)
    M.lampe((-3.5, 2.6, 0.6), 160, BLEU, 0.4)
    M.lampe((3.5, 2.6, 0.6), 160, BLEU, 0.4)
    # la proposition, prise dans les barreaux
    zp = 2.28 if haut else 1.66
    hp = 2.75 if haut else 2.7
    M.image_plan(B + 'proposition.png', hp * 0.749, hp, (0.03, -0.24, zp), (math.radians(-3), math.radians(2.5), 0), ondes=1, courbe=-0.02)
    # huit clés, quatre de chaque côté
    for k in range(8):
        cote = -1 if k < 4 else 1
        if haut:
            x = cote * (1.44 + (k % 2) * 0.62)
            z = [3.42, 1.98][(k % 4) // 2]
        else:
            x = cote * (1.72 + (k % 4) * 0.84)
            z = 2.1
        cle(
            (x, -0.24, z + 0.0),
            (math.radians(-4), math.radians(r.uniform(-7, 7)), math.radians(r.uniform(-24, 24))),
            1.5 if haut else 1.42,
            k,
            r,
        )
        fc = M.bloc(0.03, 0.2, 0.03, fer, (x, -0.15, z + 0.03), (0, 0, 0), r, usure=0.006)
    x0 = 2.5 if haut else 4.4
    M.lampe((-x0, -3.6, 3.6), 420, OR, 0.25)
    M.lampe((x0 * 0.7, -4.6, 2.6), 190, (1, 0.62, 0.30), 0.4)
    M.lampe((0, -4.2, 2.6), 60, (1, 0.80, 0.55), typ='SPOT', vers=(0, 0, zp), rayon=0.3, taille=0.7)
    M.fond(0.004, 0.007, 0.016)
    if haut:
        M.camera((0, -13.0, 2.5), (0, 0, 4.35), 34)
    else:
        M.camera((0, -11.4, 2.0), (0, 0, 2.72), 35)
    M.rendre(f'{SORTIE}/herse-{"haut" if haut else "large"}.png')


F_ = {
    'couloir': couloir,
    'betes': betes,
    'heros': heros,
    'semaine-large': lambda: semaine('large'),
    'semaine-haut': lambda: semaine('haut'),
    'semaine-post': lambda: semaine('post'),
    'herse-large': lambda: herse(False),
    'herse-haut': lambda: herse(True),
}
import traceback, time

for q in QUOI:
    q, _, v = q.partition(':')
    Q = float(v or 1)
    SORTIE = A[0] + ('' if Q == 1 else '-essai')
    os.makedirs(SORTIE, exist_ok=True)
    t = time.time()
    try:
        F_[q]()
        print('FAIT', q, round(time.time() - t), flush=True)
    except Exception:
        traceback.print_exc()
