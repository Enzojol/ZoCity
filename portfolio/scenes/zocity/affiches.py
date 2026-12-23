# Les images des affiches 2, 4, 5 et 6.
# Blender -b -P affiches.py -- <dossier de travail, avec polices/> <poste,platre,peinte,pinceau,escalier-l,escalier-p,enseignes,baie : un ou plusieurs> [échantillons] [échelle %]
import os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ville import *

W, QUOI, *PLUS = sys.argv[sys.argv.index('--') + 1:]
ECH, TAILLE = int(PLUS[0]) if PLUS else 160, int(PLUS[1]) if len(PLUS) > 1 else 100
FONTES = f'{W}/polices'


def finir():
    bpy.context.scene.render.resolution_percentage = TAILLE
    rendre(f'{W}/r/{QUOI}.png')


def plan(x0, x1, y0, y1, z, m):
    return maillage('plan', [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], [m])


def grain(m, ech=30, force=.25, dist=.01, taches=0):
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    n, c = nt.nodes.new('ShaderNodeTexNoise'), nt.nodes.new('ShaderNodeTexCoord'); n.inputs['Scale'].default_value = ech; n.inputs['Detail'].default_value = 8
    r = nt.nodes.new('ShaderNodeBump'); r.inputs['Strength'].default_value, r.inputs['Distance'].default_value = force, dist
    nt.links.new(c.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs[0], r.inputs['Height']); nt.links.new(r.outputs[0], b.inputs['Normal'])
    if taches:
        base = b.inputs['Base Color'].default_value[:]
        t, mx = nt.nodes.new('ShaderNodeTexNoise'), nt.nodes.new('ShaderNodeMix'); t.inputs['Scale'].default_value = ech / 12; t.inputs['Detail'].default_value = 6; mx.data_type = 'RGBA'
        mx.inputs[6].default_value, mx.inputs[7].default_value = [q * (1 - taches) for q in base[:3]] + [1], [min(1, q * (1 + taches)) for q in base[:3]] + [1]
        nt.links.new(c.outputs['Object'], t.inputs['Vector']); nt.links.new(t.outputs[0], mx.inputs[0]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    return m


def poste():
    """Affiche 2 : le bureau de poste à hauteur de trottoir, soleil bas, ombres longues. Le ciel et le mot sont en CSS."""
    scene(ECH, 2300, 1500, True, .25)
    B = batiments(['post'], FONTES, 1.6)
    poser(B['post'])
    trottoir, rue, bord, bande, sable = grain(matiere('trottoir', '#c98a92', .8), 14, .3, .02, .1), grain(matiere('rue', '#4a3358', .5), 40, .5, .015, .12), matiere('bord', '#f1cdb8', .7), matiere('bande', '#ffd166', .6), grain(matiere('sable', '#f2b98c', .9), 20, .4, .03, .08)
    plan(-60, 60, -4.2, 9, 0, trottoir); plan(-60, 60, -11, -4.2, -.12, rue); plan(-60, 60, -40, -11, -.05, trottoir); plan(-90, 90, 9, 26, -.03, sable)
    lib.box('bordure', (120, .16, .16), (0, -4.2, -.05), bord, .02); lib.box('bordure2', (120, .16, .16), (0, -11, -.05), bord, .02)
    joint = matiere('joint', '#a56d7c', .9)
    for i in range(-24, 25): plan(i * 1.4 - .012, i * 1.4 + .012, -4.1, 9, .004, joint)
    for i in range(5): plan(-60, 60, -2.9 + i * 1.4 - .012, -2.9 + i * 1.4 + .012, .004, joint)
    for i in range(-14, 15): plan(i * 2.2 - .55, i * 2.2 + .55, -7.65, -7.5, -.115, bande)
    mer = matiere('mer', '#1fa7b8', .1); grain(mer, 3, .5, .05); plan(-500, 500, 26, 900, -.2, mer)
    P = [palmier(i + 4, h, 19) for i, h in enumerate((5.35, 6.3, 4.6))]
    for i, (x, y, r) in enumerate(((-4.1, -2.0, 2.6), (5.7, .6, .3), (-6.4, 3.6, 3.4))): poser(P[i], x, y, 0, 1, r)
    for i, (x, y, r) in enumerate(((-13, 6, 0), (18, 8, 1), (-20, 7, 4))): poser(P[i % 3], x, y, 0, .8, r)
    ciel('#ff9a86', '#7a5cc0', .75); soleil((-.8, -.62, .33), '#ffb070', 5.2, .8)
    camera((-7.2, -20, 1.45), (-.1, 0, 3.15), 57, decale=(0, .055))
    finir()


def enseignes():
    """Affiche 6 : les neuf modèles sur le quai, chacun porte une lettre sur le toit. Vue sans fuite : neuf cases égales, à couper."""
    PAS, L = 6.6, 9 * 6.6
    scene(ECH, 3600, 1260, True, .25)
    B = batiments(['gym', 'post', 'school', 'tower', 'filler', 'square', 'depot', 'workshop', 'interests'], FONTES, 5)
    # modèle, échelle, lettre, hauteur du toit, décalage de la lettre
    rue = [('gym', 1, 'P', 2.75, 0), ('post', 1, 'O', 3.75, 0), ('school', .57, 'R', 3.5, 0), ('tower', .6, 'T', 7.6, 0), ('filler_9', .95, 'F', 4.75, 0), ('square', .59, 'O', 2.55, 0), ('depot', 1, 'L', 3.4, 0), ('workshop', 1, 'I', 3.2, 0), ('interests', .57, 'O', 2.3, 0)]
    face, flanc, tube, fer = matiere('face', '#fff1dc', .4, '#ffd9a0', 1.0), matiere('flanc', '#c22a5e', .4, vernis=.6), matiere('tube', '#000000', lum='#ff2f74', force=7), matiere('fer', '#4a3a6a', .5)
    pal = [palmier(i, h, 17) for i, h in enumerate((4.2, 3.6))]
    for i, (n, e, l, toit, dx) in enumerate(rue):
        x = (i - 4) * PAS; t = 7.3
        poser(B[n], x, 0, 0, e)
        for m, ep, creux, bis in ((flanc, .34, 0, .03), (face, .02, .36, 0), (tube, .001, .42, .05)):
            o = texte(l, t, m, f'{FONTES}/Shrikhand.ttf', ep, bis)
            o.data.align_y = 'BOTTOM_BASELINE'
            if m is tube: o.data.fill_mode = 'NONE'
            o.matrix_world = Matrix.Translation((x - .15, .3 - creux, toit + .3)) @ Matrix.Rotation(math.pi / 2, 4, 'X')
        for k in (-1.5, -.5, .5, 1.5): lib.box('pied', (.07, .07, 1.0), (x + k, 1.1, toit - .1), fer, 0)
        lib.box('traverse', (3.6, .08, .1), (x, .75, toit + .2), fer, 0); lib.box('traverse', (3.6, .08, .1), (x, .75, toit + 1.6), fer, 0)
        lib.area_light((x, -5, toit + 1.5), 4, 3, 90, '#ff7aa0')
        poser(pal[i % 2], x + (2.5 if i % 2 else -2.55), -2.5, 0, .9 if n in ('tower', 'filler_9') else .74, i * 2.1)
    asphalte = matiere('eau', '#1d1133', .13); grain(asphalte, 1.2, .3, .05, .2)
    quai = grain(matiere('quai', '#9a6a92', .5), 12, .3, .02, .1)
    plan(-60, 60, -3.4, 9, -.01, quai); plan(-60, 60, -80, -3.4, -.4, asphalte); lib.box('bordure', (120, .3, .5), (0, -3.4, -.2), matiere('bord', '#e8b3ae', .6), .03)
    ciel('#a43c86', '#3540a0', .8); soleil((-.5, -.75, .5), '#9a8cff', 1.5, 3)
    camera((0, -60, 14), (0, 0, 3.9), ortho=L)
    finir()


def baie():
    """Affiche 6 en largeur : les neuf modèles autour d'une baie, la nuit, une lettre par toit. Le mot tient toute la feuille."""
    scene(ECH, 2400, 1500, False, .25)
    B = batiments(['gym', 'post', 'school', 'tower', 'filler', 'square', 'depot', 'workshop', 'interests'], FONTES, 5)
    rue = [('gym', 1, 'P', 2.75), ('post', 1, 'O', 3.75), ('school', .57, 'R', 3.5), ('tower', .6, 'T', 7.6), ('filler_9', .95, 'F', 4.75), ('square', .59, 'O', 1.9), ('depot', 1, 'L', 3.4), ('workshop', 1, 'I', 3.2), ('interests', .57, 'O', 2.3)]
    face, flanc, tube, fer = matiere('face', '#fff1dc', .4, '#ffd9a0', 1.1), matiere('flanc', '#c22a5e', .4, vernis=.6), matiere('tube', '#000000', lum='#ff2f74', force=9), matiere('fer', '#4a3a6a', .5)
    PAS, CREUX = 6.75, 11
    bord = lambda x: -CREUX * (x / (4 * PAS)) ** 2
    pal = [palmier(i, h, 17) for i, h in enumerate((4.2, 3.6))]
    for i, (n, e, l, toit) in enumerate(rue):
        x = (i - 4) * PAS; y = bord(x); t = 9.6
        tour = -math.atan2(2 * CREUX * x, (4 * PAS) ** 2) * .8
        G = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(tour, 4, 'Z')
        poser(B[n]).matrix_world = G @ Matrix.Scale(e, 4)
        for m, ep, creux, bis in ((flanc, .4, 0, .03), (face, .02, .42, 0), (tube, .001, .48, .06)):
            o = texte(l, t, m, f'{FONTES}/Shrikhand.ttf', ep, bis); o.data.align_y = 'BOTTOM_BASELINE'
            if m is tube: o.data.fill_mode = 'NONE'
            o.matrix_world = Matrix.Translation((x - .15, y + .3 - creux, toit + .35)) @ Matrix.Rotation(math.pi / 2, 4, 'X')
        for k in (-1.5, -.5, .5, 1.5): lib.box('pied', (.08, .08, 1.0), (x + k, y + 1.1, toit - .05), fer, 0)
        lib.box('traverse', (3.8, .08, .1), (x, y + .8, toit + .25), fer, 0)
        lib.area_light((x, y - 5, toit + 1.5), 4, 3, 90, '#ff7aa0')
        o = poser(pal[i % 2]); o.matrix_world = G @ Matrix.Translation((3.3 if i % 2 else -3.3, -2.4, 0)) @ Matrix.Rotation(i * 2.1, 4, 'Z') @ Matrix.Scale(.85, 4)
    # La ville derrière, dans la brume
    r = np.random.default_rng(4)
    for i, x in enumerate(np.linspace(-46, 46, 17)): poser(B[f'filler_{i * 7 % 10}'], x + r.uniform(-1, 1), 17 + r.uniform(0, 9), 0, r.uniform(1.1, 1.75), r.integers(4) * math.pi / 2)
    N = 60; xs = np.linspace(-60, 60, N); quai = grain(matiere('quai', '#9a6a92', .5), 12, .3, .02, .1); rive = [(x, max(bord(x), -26) - 3.9) for x in xs]
    maillage('quai', [(x, y, 0) for x, y in rive] + [(x, 60, 0) for x, _ in rive], [(i, i + 1, i + 1 + N, i + N) for i in range(N - 1)], [quai])
    pierre = matiere('bord', '#e8b3ae', .6); maillage('mur', [(x, y, z) for z in (.12, -.5) for x, y in rive] + [(x, y + .4, .12) for x, y in rive], [q for i in range(N - 1) for q in ((i, i + N, i + N + 1, i + 1), (i, i + 1, i + 2 * N + 1, i + 2 * N))], [pierre])
    eau = matiere('eau', '#120a2a', .1); grain(eau, .9, .22, .05); plan(-90, 90, -90, 20, -.42, eau)
    disque = matiere('astre', '#000000', lum='#ff4a5e', force=.95); teinte = disque.node_tree; rampe, coord = teinte.nodes.new('ShaderNodeValToRGB'), teinte.nodes.new('ShaderNodeTexCoord'); axe = teinte.nodes.new('ShaderNodeSeparateXYZ')
    rampe.color_ramp.elements[0].color, rampe.color_ramp.elements[1].color = lineaire('#c2267a'), lineaire('#ff7a4a'); teinte.links.new(coord.outputs['Generated'], axe.inputs[0]); teinte.links.new(axe.outputs[1], rampe.inputs[0]); teinte.links.new(rampe.outputs[0], teinte.nodes['Principled BSDF'].inputs['Emission Color'])
    bpy.ops.mesh.primitive_circle_add(vertices=160, radius=84, fill_type='NGON', location=(-6, 330, 56), rotation=(math.pi / 2, 0, 0)); bpy.context.active_object.data.materials.append(disque)
    ciel('#a5398c', '#150f50', .8, .4); soleil((-.5, -.75, .5), '#9a8cff', 1.3, 3)
    camera((0, -58, 7.5), (0, 0, 7.5), 27.6, decale=(0, -.055))
    finir()


def lumiere():
    """Affiche 4 : la même ville en plâtre nu, puis au crépuscule, et le pinceau à part. finir.py les assemble."""
    scene(ECH, 2300, 2300, True, .15)
    B = {} if QUOI == 'pinceau' else ville(FONTES)[0]
    camera((-46, -76, 50), (-3, -2.5, 0), 62)
    if QUOI == 'platre':
        for l in bpy.data.lights: l.energy = 0
        bpy.context.view_layer.material_override = grain(matiere('platre', '#d3cabf', .95), 14, .25, .02)
        ciel('#a79c9e', '#ffffff', .74); soleil((.6, -.35, .6), '#fff6ea', 1.25, 14)
    else:
        ciel(); soleil((-.66, -.54, .46), force=4.4)
    if QUOI == 'pinceau':
        # Une queue-de-morue : manche verni, virole, soies chargées de lumière
        import random
        r = random.Random(5); manche, virole = matiere('manche', '#2fa39b', .25, vernis=1), matiere('virole', '#d9d2dc', .22); virole.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = .55
        soie = [matiere(f's{i}', c, .35, vernis=.5) for i, c in enumerate(('#ff8a4a', '#ff6a5a', '#ffb45c', '#e84a78'))]
        V, F, I = [], [], []
        for k in range(5200):
            x, y = r.uniform(-4.1, 4.1), r.uniform(-.75, .75); e = r.uniform(.03, .06); long = 5.6 - abs(x) * .1 + r.uniform(-.5, .2)
            pts = [(x + (r.uniform(-.1, .1) + x * .05) * u, y * (1 - .5 * u) - 1.5 * u * u, -long * u * (1 - .08 * u)) for u in (0, .35, .7, 1)]
            b = len(V); V += [(px + s * e * (1 - .6 * i / 3), py, pz) for i, (px, py, pz) in enumerate(pts) for s in (-1, 1)]
            c = min(3, int(abs(math.sin(x * 1.7) * 2 + r.uniform(0, 1.6)))); F += [(b + 2 * i, b + 2 * i + 1, b + 2 * i + 3, b + 2 * i + 2) for i in range(3)]; I += [c] * 3
        obs = [maillage('soies', V, F, soie, I), lib.box('virole', (8.7, 1.9, 3.2), (0, 0, 1.4), virole, .12)]
        for z in (.5, 2.3): obs.append(lib.box('sertissage', (8.8, 2.0, .16), (0, 0, z), virole, .07))
        profil = [(-3.9, 3), (3.9, 3), (3.7, 5), (1.5, 8), (1.15, 13), (1.5, 20), (1.1, 23), (0, 24), (-1.1, 23), (-1.5, 20), (-1.15, 13), (-1.5, 8), (-3.7, 5)]
        obs.append(lib.prism_y('manche', profil, -.6, .6, manche, .5))
        t = texte('ZoCity', 2.1, matiere('dorure', '#ffe6b0', .4), f'{FONTES}/Shrikhand.ttf', .01, 0); t.matrix_world = Matrix.Translation((0, -.63, 16.4)) @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Rotation(math.pi / 2, 4, 'Z'); obs.append(t)
        G = Matrix.Translation((13, 3, 13.5)) @ Matrix.Rotation(math.radians(-28), 4, 'Z') @ Matrix.Rotation(math.radians(38), 4, 'Y') @ Matrix.Rotation(math.radians(-16), 4, 'X') @ Matrix.Scale(1.95, 4)
        for o in obs: o.matrix_world = G @ o.matrix_world
    finir()


def theatre():
    """Premier essai : une scène en couches de papier, dessinée ici, pour ne pas reprendre l'illustration d'origine."""
    M = lambda c, l=0: matiere('papier', c, .85, c if l else None, l)
    obs = []; L = 7.2; H = 8.4
    def feuille(pts, y, m, ep=.07): obs.append(lib.prism_y('feuille', pts, y, y + ep, m, 0))
    r = np.random.default_rng(8)
    for i, c in enumerate(('#2a1c86', '#4a2a9c', '#7a3bb0', '#b04fb4', '#e06cae', '#ff93a4')): feuille([(-L / 2, H - 1.35 * i), (L / 2, H - 1.35 * i), (L / 2, H - 1.35 * (i + 1.05)), (-L / 2, H - 1.35 * (i + 1.05))], 2.6 - i * .012, M(c))
    nuit, jaune, x = M('#17366e'), M('#ffd84a', 1.3), -3.5
    for w, h in ((.9, 4.6), (.75, 5.3), (1.05, 3.9), (.8, 4.9), (.9, 3.6), (1.0, 5.6), (.85, 4.3), (.75, 5.0)):
        feuille([(x, .4), (x + w, .4), (x + w, h), (x, h)], 1.7, nuit)
        for a in np.arange(x + .12, x + w - .1, .17):
            for b in np.arange(1.2, h - .15, .22):
                if r.random() < .62: obs.append(lib.box('f', (.1, .02, .13), (a + .03, 1.69, b), jaune, 0))
        x += w + .02
    for px, h in ((-1.9, 7.2), (1.6, 6.7)):
        feuille([(px - .07, .4), (px + .07, .4), (px + .16, h), (px + .06, h)], .95, M('#38205e'))
        for k in range(11):
            a = k / 11 * 2 * math.pi; q = [(px + .11, h), (px + .11 + math.cos(a - .16) * .7, h + math.sin(a - .16) * .55), (px + .11 + math.cos(a) * 1.15, h + math.sin(a) * .85 - .25), (px + .11 + math.cos(a + .16) * .7, h + math.sin(a + .16) * .55)]; feuille(q, .93 - k * .004, M('#12715c' if k % 2 else '#1c8f6c'), .03)
    buisson = [(-L / 2, .3)] + [(-L / 2 + i * L / 40, 1.75 + .28 * abs(math.sin(i * 1.3)) + r.uniform(-.08, .1)) for i in range(41)] + [(L / 2, .3)]; feuille(buisson, .2, M('#0f4f45'))
    x = -L / 2
    for w, h, c in ((1.7, 1.55, '#1fa39b'), (1.3, 1.75, '#2f62b8'), (1.6, 1.85, '#ff9aa0'), (1.3, 1.5, '#a5483e'), (1.3, 1.65, '#3a4fc0')):
        feuille([(x, 0), (x + w, 0), (x + w, h), (x, h)], -.7, M(c)); obs.append(lib.box('v', (w * .72, .03, .62), (x + w / 2, -.73, .5), jaune if c == '#ff9aa0' else M('#10244e'), 0)); obs.append(lib.box('b', (w * .8, .16, .07), (x + w / 2, -.78, .95), M('#fff1dc'), 0)); x += w
    feuille([(-L / 2, 0), (L / 2, 0), (L / 2, .1), (-L / 2, .1)], -1.7, M('#ff9aa0')); obs.append(lib.box('sol', (L, 4.6, .12), (0, .6, -.02), M('#2a1a55'), 0))
    cadre = matiere('cadre', '#ffb52e', .5)
    for sx in (-1, 1): obs.append(lib.box('m', (.5, 4.8, H + .5), (sx * (L / 2 + .22), .6, H / 2), cadre, .05))
    obs.append(lib.box('m', (L + .94, 4.8, .5), (0, .6, H + .2), cadre, .05)); obs.append(lib.box('m', (L + .94, 4.8, .45), (0, .6, -.25), cadre, .05))
    lib.area_light((0, -2.0, H - .4), 5, .4, 60, '#ffd9b0')
    lampe = bpy.context.active_object
    return ranger('theatre', [*obs, lampe])


def bureau():
    """Deuxième essai : le bureau en 3D, avec sa lampe, ses deux écrans, sa bibliothèque et sa fenêtre."""
    m = lambda c, r=.7, l=None, f=0: matiere('b', c, r, l, f); obs = []; b = lambda *a, **k: obs.append(lib.box('o', *a, **k))
    mur, sol, bois, noir, alu = m('#4a4f86', .9), m('#6b3a34', .5), m('#c47a4a', .45), m('#1b1833', .35), m('#cfd2e6', .3)
    b((11, .3, 8), (0, 4.6, 4), mur, .02); b((.3, 9, 8), (-5.35, .2, 4), mur, .02); b((11, 9.1, .4), (0, .15, -.2), sol, .02)
    for i in range(8): b((11, .03, .02), (0, -4 + i * 1.12, .01), m('#4a2430'), 0)
    b((6.6, 2.5, .2), (.6, 2.6, 2.6), bois, .03)
    for x in (-2.5, 3.7):
        for y in (1.6, 3.6): b((.16, .16, 2.5), (x, y, 1.25), noir, 0)
    ecran = m('#000000', .4, '#5b7cff', 1.6); b((2.7, .16, 1.65), (.9, 3.3, 4.1), noir, .04); b((2.5, .02, 1.45), (.9, 3.2, 4.1), ecran, 0); b((.2, .2, .7), (.9, 3.4, 3), noir, 0); b((1, .6, .06), (.9, 3.3, 2.73), noir, .01)
    for i, (w, c) in enumerate(((1.2, '#ffffff'), (.8, '#ff9ac0'), (1.0, '#ffd166'))): b((w, .02, .13), (.35 + w / 2 - .5, 3.18, 4.5 - i * .28), m('#000000', .5, c, 2), 0)
    o = lib.box('p', (1.5, 1, .07), (-1.3, 2.4, 2.75), alu, .02); obs.append(o)
    o = lib.box('p', (1.5, .06, 1), (-1.3, 2.95, 3.25), alu, .02); obs.append(o); b((1.36, .02, .86), (-1.3, 2.9, 3.25), m('#000000', .4, '#ffb070', 1.5), 0)
    b((1.5, .5, .06), (.9, 2.1, 2.74), noir, .01); b((.22, .34, .1), (2.1, 2.1, 2.75), noir, .03)
    obs.append(lib.cyl('t', .17, .34, (2.8, 2.5, 2.88), m('#ff7a4a', .4))); obs.append(lib.cyl('s', .38, .08, (-2.4, 3.2, 2.74), noir))
    for (x0, z0), (x1, z1) in (((-2.4, 2.75), (-2.75, 4.2)), ((-2.75, 4.2), (-1.9, 5.0))):
        d = Vector((x1 - x0, 0, z1 - z0)); o = lib.cyl('l', .05, d.length, (0, 0, 0), noir, verts=8); o.matrix_world = Matrix.Translation(((x0 + x1) / 2, 3.2, (z0 + z1) / 2)) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4(); obs.append(o)
    o = lib.cyl('abat', .5, .55, (0, 0, 0), noir, radius2=.16); o.matrix_world = Matrix.Translation((-1.75, 3.2, 4.85)) @ Matrix.Rotation(-.5, 4, 'Y'); obs.append(o)
    lib.point_light((-1.65, 3.1, 4.4), 160, '#ffb070', .15); la = bpy.context.active_object
    lib.area_light((.9, 2.6, 4.1), 2.4, 1.4, 25, '#7c96ff'); lb = bpy.context.active_object; lb.rotation_euler = (math.radians(-90), 0, 0)
    b((2.3, .9, 6.4), (-3.9, 3.9, 3.2), m('#8a4f34', .6), .03); r = np.random.default_rng(2)
    for e in range(4):
        b((2.0, .1, 1.25), (-3.9, 3.42, .95 + e * 1.5), m('#3a2030'), 0); x = -4.8
        while x < -3.05:
            w = r.uniform(.13, .24); h = r.uniform(.8, 1.12); b((w - .02, .5, h), (x + w / 2, 3.35, .36 + e * 1.5 + h / 2), m(('#ff7a59', '#2fa39b', '#ffd166', '#8a78e0', '#f2769a', '#4f7fd0')[int(r.integers(6))]), 0); x += w
    b((2.6, .12, 3.2), (3.7, 4.42, 5.2), m('#e8e2f2', .5), .02); b((2.3, .1, 2.9), (3.7, 4.36, 5.2), m('#1c2a6a', .15), 0); b((.1, .16, 3), (3.7, 4.32, 5.2), m('#e8e2f2', .5), 0); b((2.4, .16, .1), (3.7, 4.32, 5.2), m('#e8e2f2', .5), 0)
    obs.append(lib.cyl('pot', .4, .8, (4.6, 2.6, .4), m('#ff7a59', .6), radius2=.52))
    for i in range(9):
        a = i * 2.4; o = lib.box('feuille', (.16, .05, 1.7), (0, 0, .8), m('#2f9a78', .5), .02); o.matrix_world = Matrix.Translation((4.6, 2.6, .8)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(.2 + .05 * i, 4, 'Y') @ Matrix.Translation((0, 0, .7)); obs.append(o)
    obs.append(lib.cyl('tapis', 3.4, .04, (.4, -.6, .02), m('#c2487e', .95), verts=48)); b((1.5, 1.5, .25), (.8, .2, 1.5), m('#ffb52e', .8), .1); b((1.5, .25, 1.7), (.8, -.55, 2.4), m('#ffb52e', .8), .1); obs.append(lib.cyl('pied', .1, 1.4, (.8, .2, .7), noir))
    return ranger('bureau', [*obs, la, lb])


def escalier():
    """Affiche 5 : trois maquettes sur un escalier rose. La ville est la plus grande et vient en dernier dans le sens de lecture."""
    P = QUOI.endswith('p')
    scene(ECH, 1680 if P else 2400, 2300 if P else 1500, True, .1)
    avant = set(bpy.data.objects); ville(FONTES, n=3072)
    racine = bpy.data.objects.new('cite', None); bpy.context.scene.collection.objects.link(racine)
    for o in bpy.context.scene.objects:
        if o not in avant and o is not racine and not o.parent: o.parent = racine
    T, D = theatre(), bureau()
    rose, clair, encre = grain(matiere('crepi', '#f0808a', .95), 18, .5, .04, .06), grain(matiere('crepi2', '#ff9d96', .95), 18, .5, .04, .06), matiere('date', '#2b0f3a', .6)
    d, c = Vector((-.42, -.78, .52)).normalized(), Vector((0, 0, 6))
    droite = Vector((-d.y, d.x, 0)).normalized(); haut = d.cross(droite); fond = Vector((-d.x, -d.y, 0)).normalized()
    # maquette, place dans l'image (unités, depuis le centre), hauteur de la marche, échelle, socle, tour, distance du bord, décalage de la date
    marches = [(T, -20, -2.6, 0, 1.12, .55, -.4, 6.6, 0), (D, -7.6, 3.4, 3, .98, .45, -.8, 6.8, 0), (racine, 12.9, 3.2, 6, .35, 2.4, 0, 9.4, 0)]
    if P: marches = [(T, 8.2, 18.4, 9, 1.2, .55, -.4, 6, 0), (D, -5.4, 5.6, 4.5, 1.0, .45, -.8, 6.6, 0), (racine, 0, -10.4, 0, .385, 2.6, 0, 10.2, 0)]
    for i, (quoi, sx, sy, z, e, dz, tour, bord, dx) in enumerate(marches):
        p = droite * sx + fond * ((sy - (z - c.z) * haut.z) / haut.dot(fond)); x, y = p.x, p.y
        x1 = 70; x0 = -70 if P or not i else x - (6.9 if i == 1 else 11)
        lib.box('marche', (x1 - x0, 70, 60), ((x0 + x1) / 2, y - bord + 35, z - 30), clair if i == 1 else rose, .06)
        M = Matrix.Translation((x, y, z + dz)) @ Matrix.Rotation(tour, 4, 'Z') @ Matrix.Scale(e, 4)
        if quoi is racine: racine.matrix_world = M @ Matrix.Translation((4 * K, .9 * K, 0))
        else: poser(quoi).matrix_world = M
        o = texte(('4 juillet', '8 juillet', '8 novembre')[i], 3.1, encre, f'{FONTES}/Shrikhand.ttf', .012, 0); o.matrix_world = Matrix.Translation((x - .54 * bord + dx, y - bord - .06, z - 2.2)) @ Matrix.Rotation(math.pi / 2, 4, 'X')
    ciel('#ffd0b0', '#58c4d8', 1.0); soleil((-.62, -.6, .62), '#fff0d8', 4.6, .5)
    camera(c + d * 110, c, ortho=62 if P else 54)
    finir()


QUELLES = {'platre': lumiere, 'peinte': lumiere, 'pinceau': lumiere, 'escalier-l': escalier, 'escalier-p': escalier, 'poste': poste, 'enseignes': enseignes, 'baie': baie}
for QUOI in QUOI.split(','):
    QUELLES[QUOI]()
