# Les images des affiches 1 à 5, avec les mêmes objets que le GLB.
# « eclate » démonte la cartouche : le lancer à part des autres.
# Blender -b -P affiches.py -- <dossier de travail> <dossier des polices .ttf> <eclate-l|eclate-p|duel|etagere-l|etagere-p|plateau-l|plateau-p|papier-l|papier-p,…> [échantillons] [échelle %]
import bpy, sys, os, json
import numpy as np
from math import sin, cos, pi, radians
from mathutils import Vector, Matrix
bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import objets as O
from moquette import moquette
from objets import T, Rx, Ry, Rz, FACE, BANDES, COQUES, lin, pave, conge, tour, tube, maille, boite, carre, rond, anneaux
W, FONTES, QUOI, *PLUS = sys.argv[sys.argv.index('--') + 1:]
C, SC = bpy.context, bpy.context.scene
ECH, TAILLE = int(PLUS[0]) if PLUS else 160, int(PLUS[1]) if len(PLUS) > 1 else 100
O.tout(f'{W}/decalques.png', f'{W}/cadres.json')
lab = {n: O.etiquette(f'{W}/et/{n}.png') for n in (*COQUES, 'garde-fou')}


def laque(c, rug=.16, vernis=.8, lum=0):
    m, t, p = O.arbre(f'laque{c}{rug}{lum}')
    p.inputs['Base Color'].default_value = lin(c)
    t.links.new(O.plage(t, O.bruit(t, 2.2, 5), .3, .75, rug, rug + .14), p.inputs['Roughness'])
    p.inputs['Coat Weight'].default_value, p.inputs['Coat Roughness'].default_value = vernis, .06
    p.inputs['Emission Color'].default_value, p.inputs['Emission Strength'].default_value = lin(c), lum
    return m


def ajouter(mesh, m, M=None, vif=38):
    o = bpy.data.objects.new('o', mesh)
    C.collection.objects.link(o)
    if M is not None:
        o.matrix_world = M
    for p in mesh.polygons:
        p.use_smooth = True
    mesh.set_sharp_from_angle(angle=radians(vif))
    mesh.materials.append(m)
    return o


def lampe(p, q, w, sx, sy, c='#ffffff'):
    l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA'))
    C.collection.objects.link(l)
    l.data.energy, l.data.color, l.data.shape, l.data.size, l.data.size_y = w, lin(c)[:3], 'RECTANGLE', sx, sy
    l.location, l.visible_camera = p, False
    l.rotation_euler = (Vector(q) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    LAMPES.append(l)
    return l


def vider():
    for l in LAMPES:
        bpy.data.objects.remove(l)
    LAMPES.clear()


LAMPES = []
SC.world = bpy.data.worlds.new('w')
SC.world.use_nodes = True
CIEL = SC.world.node_tree.nodes['Background'].inputs
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
C.collection.objects.link(cam)
SC.camera = cam
SC.render.engine = 'CYCLES'
pr = C.preferences.addons['cycles'].preferences
pr.compute_device_type = 'METAL'
pr.get_devices()
for d in pr.devices:
    d.use = True
SC.cycles.device, SC.cycles.use_denoising, SC.cycles.samples = 'GPU', True, ECH
SC.view_settings.view_transform = 'Khronos PBR Neutral'
SC.render.image_settings.file_format, SC.render.image_settings.color_mode = 'PNG', 'RGBA'


def viser(p, q, lx, ly, ortho=None, focale=70, nettete=None):
    cam.location = p
    cam.rotation_euler = (Vector(q) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'ORTHO' if ortho else 'PERSP'
    if ortho:
        cam.data.ortho_scale = ortho
    cam.data.lens = focale
    cam.data.dof.use_dof = bool(nettete)
    if nettete:
        cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = nettete
    SC.render.resolution_x, SC.render.resolution_y, SC.render.resolution_percentage = lx, ly, TAILLE


def rendre(nom, transparent=True):
    SC.render.film_transparent = transparent
    SC.render.filepath = f'{W}/aff/{nom}.png'
    bpy.ops.render.render(write_still=True)


# ---------- 3. La cartouche ouverte : chaque couche est rendue seule, les ombres des autres restent ----------
def ouvrir():
    """Les cinq couches, dans le repère de la cartouche : (nom, objets, écart vers l'avant)."""
    ROUGE = COQUES['proxmox-ops']
    P = O.PIECES['cartouche']
    face, dos, col, reste = P[0], P[1], P[2], P[3:]
    C1, C2 = [face], []
    for o in reste:
        y = sum(v.co.y for v in o.data.vertices) / len(o.data.vertices)
        if y < .02:
            for v in o.data.vertices:  # les stries de tranche couvrent les deux coques : on garde la moitié avant
                v.co.y = min(v.co.y, -.004)
            C1.append(o)
    for o in C1 + [col]:
        o.color = lin(ROUGE)
    # Coque arrière creuse, vue de l'intérieur : paroi, fond, nervures et deux puits de vis
    A = T(0, 0, .755) @ FACE
    hx, hy, e = .66, .515, .135
    m = O.MATS['cuit']
    r = lambda d, z: rond(-hx + d, hx - d, -hy + d, hy - d, max(.09 - d, .02), z, 6)
    creux = [r(.032, -e), r(.012, -e + .01), r(0, -e + .032), r(0, -.012), r(.014, 0), r(.034, 0), r(.04, -.006), r(.042, -e + .04), r(.06, -e + .025)]

    def teint(mesh, M, c=ROUGE, mat='cuit', vif=50):
        o = O.poser('neuf', mesh, mat, '#ffffff', M, vif=vif)
        o.color = lin(c)
        return o
    C2 = [teint(anneaux(creux), A)]
    for x in (-.3, 0, .3):
        C2.append(teint(boite(.022, .86, .05), A @ T(x, 0, -e + .045)))
    for y in (-.22, .16):
        C2.append(teint(boite(1.2, .022, .04), A @ T(0, y, -e + .04)))
    for x in (-.535, .535):
        C2.append(teint(tour([(.07, -.11), (.07, .05), (.06, .058), (.036, .058), (.036, -.05), (.0, -.05)], 24), A @ T(x, -.33, 0)))
    # Carte
    J = json.load(open(f'{W}/circuit.json'))
    KC, KP = O.etiquette(f'{W}/circuit.png', .3), O.etiquette(f'{W}/circuit-puces.png', .42)
    B = T(0, -.0, .72) @ FACE
    CARTE = [teint(boite(1.20, 1.03, .03), B @ T(0, 0, -.017), '#0b6b49', 'uni')]
    c = ajouter(carre(.6, .515), KC, B)
    CARTE.append(c)
    CARTE += [o for o in O.PIECES['cartouche-contacts'] if max(v.co.z for v in o.data.vertices) < .35]
    HAUT = lambda z: B @ T(0, 0, z)

    def puce(n, x, y, lx, ly, h, pattes=0, clair=False):
        CARTE.append(teint(pave(lx, ly, .01, [(0, .012), (0, h - .012), (.008, h)], 3), B @ T(x, y, 0), '#c9ccd6' if clair else '#15151a', 'metal' if clair else 'uni'))
        k = .97
        mesh = carre(lx * k, ly * k, J['cadres'][n])
        CARTE.append(ajouter(mesh, KP, B @ T(x, y, h + .001)))
        for s in (-1, 1):
            for i in range(pattes):
                CARTE.append(teint(boite(.022, .05, .022), B @ T(x - lx + (i + .5) * 2 * lx / pattes, y + s * (ly + .012), .018), '#d9dbe2', 'metal'))
    puce('SKILL.md', -.26, .19, .27, .225, .075, 11)
    for i, n in enumerate(J['noms'][1:11]):
        puce(n, .155 + .255 * (i % 2) + .045, .37 - (i // 2) * .098 - .0, .115, .031, .036, 5)
    for i, n in enumerate(J['noms'][11:]):
        puce(n, -.36 + i * .36, -.315, .155, .05, .07, 0, True)
    ET = [ajouter(carre(O.ETIQUETTE[0] / 2, O.ETIQUETTE[1] / 2, grille=(20, 20)), lab['proxmox-ops'], A @ T(0, 0, e))]
    me = ET[0].data  # une feuille décollée, un coin relevé
    for v in me.vertices:
        u, w = v.co.x / O.ETIQUETTE[0] + .5, v.co.y / O.ETIQUETTE[1] + .5
        v.co.z += .035 * (2 * u - 1) ** 2 + .16 * max(0, u + w - 1.35) ** 1.6 + .05 * max(0, .55 - u - w)
    s = ET[0].modifiers.new('e', 'SOLIDIFY')
    s.thickness = .006
    VIS = []
    for x in (-.535, .535):
        M = A @ T(x, -.33, -e - .1) @ Ry(180)
        VIS.append(teint(tour([(.0, -.30), (.022, -.27), (.026, -.02), (.05, -.012), (.06, 0), (.055, .016), (.0, .024)], 20), M, '#d4d7e0', 'metal'))
        for a in (0, 90):
            VIS.append(teint(boite(.07, .014, .01), M @ T(0, 0, .022) @ Rz(a + 20), '#20202a', 'metal'))
    # Le col suit la coque avant
    return [('etiquette', ET), ('face', C1 + [col]), ('carte', CARTE), ('dos', C2), ('vis', VIS)]


COUCHES = None


def eclater(nom):
    global COUCHES
    paysage = nom.endswith('l')
    COUCHES = COUCHES or ouvrir()
    ecarts = (2.05, 1.12, 0, -.98, -1.55) if paysage else (1.95, 1.22, 0, -.80, -1.12)
    G = Matrix.Identity(4) if paysage else Rz(-32) @ Rx(-90) @ T(0, 0, -.7)
    tous = {id(o) for _, L in COUCHES for o in L}
    for o in SC.objects:
        if o.type == 'MESH':
            o.hide_render = id(o) not in tous and o.as_pointer() not in {q.as_pointer() for _, L in COUCHES for q in L}
    for (n, L), e in zip(COUCHES, ecarts):
        for o in L:
            if 'base' not in o:
                o['base'] = [x for l in o.matrix_world for x in l]
            b = o['base']
            o.matrix_world = G @ T(0, -e, 0) @ Matrix([b[i:i + 4] for i in range(0, 16, 4)])
    if paysage:
        az, el, cible, etendue, taille = 47, 20, Vector((0, -.22, .66)), 4.05, (3000, 1695)
    else:
        az, el, cible, etendue, taille = 0, 36, Vector((0, 0, .42)), 4.1, (1000, 1900)
    dirc = Vector((sin(radians(az)) * cos(radians(el)) * (1 if paysage else 0), -cos(radians(az)) * cos(radians(el)), sin(radians(el))))
    viser(cible + dirc * 14, cible, *taille, ortho=etendue)
    vider()
    lampe((-5, -7, 7), (0, 0, .6), 620, 1.5, 1.5, '#fff6ea')
    lampe((7, -1, 3), (0, 0, .6), 210, .7, 4, '#ffd0de')
    lampe((-2, 5, 5), (0, 0, .6), 300, 4, .8, '#ffffff')
    lampe((1, -8, .5), (0, 0, .6), 90, 7, 1.2, '#ffe6ee')
    CIEL[0].default_value, CIEL[1].default_value = lin('#ffb4cf'), .55
    droite, haut = cam.matrix_world.to_3x3().col[0], cam.matrix_world.to_3x3().col[1]
    C.view_layer.update()
    droite, haut = cam.matrix_world.to_3x3().col[0], cam.matrix_world.to_3x3().col[1]
    axe = G.to_3x3() @ Vector((0, -1, 0))
    k = taille[0] / etendue if taille[0] > taille[1] else taille[1] / etendue
    print('AXE', nom, 'px par dm', axe.dot(droite) * k / taille[0], -axe.dot(haut) * k / taille[1], ecarts)
    for n, L in COUCHES:
        dans = {o.as_pointer() for o in L}
        for _, M in COUCHES:
            for o in M:
                o.visible_camera = o.as_pointer() in dans
        rendre(f'{nom}-{n}')


# ---------- 4 et 5 : objets entiers ----------
def pose(F, noeuds, M, teinte=None, mats=None):
    return O.exemplaire(F, noeuds, M, teinte, mats)


def cartouche(F, n, M):
    return pose(F, ['cartouche', 'cartouche-etiquette', 'cartouche-contacts'], M, COQUES[n], {'cartouche-etiquette': lab[n]})


def fondre():
    global FONDU
    if FONDU is None:
        FONDU = O.fondre([n for n in O.PIECES if n != 'neuf'])
    for o in SC.objects:
        if o.type == 'MESH':
            o.hide_render = True
    return FONDU


FONDU = None


def duel():
    F = fondre()
    eteint, _, p = O.arbre('voyant-eteint')
    p.inputs['Base Color'].default_value, p.inputs['Roughness'].default_value = (.12, .01, .01, 1), .2
    commun = ['console', 'bouton-marche', 'bouton-ejecter']
    viser((0, -13, 4.3), (0, 0, .92), 2000, 1200, focale=94)
    CIEL[0].default_value = lin('#ffb090')
    # Avec : lumière chaude, cartouche branchée, voyant allumé
    A = pose(F, commun + ['voyant'], T(0, 0, 0)) + cartouche(F, 'proxmox-ops', T(0, .12, .80))
    vider()
    CIEL[1].default_value = .35
    lampe((-5, -6, 7), (0, 0, 1), 760, 1.4, 1.4, '#fff2de')
    lampe((7, 1, 3), (0, 0, 1), 260, .6, 4, '#ffb070')
    lampe((-6, 3, 3), (0, 0, 1), 300, .6, 4, '#ff8a6a')
    lampe((0, 5, 4), (0, 0, 1.4), 260, 5, .6, '#fff0dc')
    lampe((0, -9, 1), (0, 0, .7), 60, 7, .8, '#ffd8c8')
    rendre('avec')
    for o in A:
        o.hide_render = True
    # Sans : la même console, trappe fermée, voyant éteint, lumière froide
    pose(F, commun + ['trappe'], T(0, 0, 0))
    pose(F, ['voyant'], T(0, 0, 0), None, {'voyant': eteint})
    vider()
    CIEL[0].default_value, CIEL[1].default_value = lin('#8fa4ff'), .55
    lampe((-5, -6, 7), (0, 0, 1), 560, 1.4, 1.4, '#d4deff')
    lampe((7, 1, 3), (0, 0, 1), 560, .6, 4, '#9fb4ff')
    lampe((0, 5, 4), (0, 0, 1.4), 220, 5, .6, '#a8b8ff')
    lampe((0, -9, 1), (0, 0, .7), 45, 7, .8, '#aab8ff')
    rendre('sans')


def lettres(texte, corps, prof=.10):
    c = bpy.data.curves.new('t', 'FONT')
    c.font = bpy.data.fonts.load(f'{FONTES}/BowlbyOne-Regular.ttf')
    c.body, c.size, c.extrude, c.bevel_depth, c.bevel_resolution = texte, corps, prof / 2, .004, 1
    c.space_character = .98
    c.align_x = 'CENTER'
    o = bpy.data.objects.new('t', c)
    C.collection.objects.link(o)
    C.view_layer.update()
    m = bpy.data.meshes.new_from_object(o.evaluated_get(C.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    return m


def etagere(nom):
    """Cadre plus large que l'écran : la hauteur commande, les côtés se recadrent."""
    F = fondre()
    paysage = nom.endswith('l')
    MUR, IV = laque('#0f9a72', .3, .4), laque('#fbeed0', .24, .5)
    # Le mur s'assombrit vers le coin haut gauche, où se lit l'en-tête du site
    a = MUR.node_tree
    n, d, r, c = (a.nodes.new(f'ShaderNode{t}') for t in ('NewGeometry', 'VectorMath', 'MapRange', 'MixRGB'))
    d.operation, d.inputs[1].default_value = 'DISTANCE', (-4.2, .62, 5.3) if paysage else (-1.8, .62, 7.5)
    r.inputs[1].default_value, r.inputs[2].default_value = 1.1, 3.9 if paysage else 3.2
    c.inputs[1].default_value, c.inputs[2].default_value = lin('#00301f'), lin('#0f9a72')
    a.links.new(n.outputs['Position'], d.inputs[0])
    a.links.new(d.outputs['Value'], r.inputs[0])
    a.links.new(r.outputs[0], c.inputs[0])
    a.links.new(c.outputs[0], a.nodes['Principled BSDF'].inputs['Base Color'])
    ajouter(maille([(-14, .62, -6), (14, .62, -6), (14, .62, 14), (-14, .62, 14)], [(0, 1, 2, 3)]), MUR)

    def planche(z, h, texte, corps, larg=9, c='#2c2150'):
        ajouter(pave(larg, h / 2, .1, conge(.05, -.62, -1) + conge(.05, .55), 6), laque(c, .2), T(0, 0, z - h / 2) @ FACE)
        ajouter(lettres(texte, corps), IV, T(0, -.57, z - h / 2 - corps * .37 + .035) @ FACE, 30)

    def bandes(x):
        for i, c in enumerate(BANDES):
            ajouter(tube([(x + i * .2, .56, -4), (x + i * .2, .56, 12)], .092, 16, 2), laque(c, .14, .8, .05))

    def garde_fou(x, z, a):
        pose(F, ['adaptateur', 'adaptateur-etiquette', 'adaptateur-contacts', 'adaptateur-voyant'], T(x, -.2, z + .02) @ Rz(a), None, {'adaptateur-etiquette': lab['garde-fou']})

    def manette(x, z, a):
        pose(F, ['manette', 'bouton-oui', 'bouton-non'], T(x, -.02, z + .40) @ Ry(a) @ Rx(62))
    vider()
    CIEL[0].default_value, CIEL[1].default_value = lin('#c8f7e6'), .42
    if paysage:
        viser((0, -17, 3.6), (0, 0, 2.38), 2000, 1000, focale=59, nettete=(17, 1.4))
        bandes(4.15)
        planche(3.06, .76, 'CINQ CARTOUCHES', .88)
        for i, (n, a) in enumerate((('proxmox-ops', 9), ('tailscale-ops', -5), ('fandom-kb', 4), ('lasttrack', -7), ('homelab', 6))):
            cartouche(F, n, T(-3.0 + i * 1.5, -.18, 3.06) @ Rz(a))
        planche(.74, .72, 'ET UN GARDE-FOU', .82)
        garde_fou(-3.1, .74, 7)
        manette(-1.02, .74, 5)
        lampe((-6, -7, 9), (0, 0, 2), 1250, 1.4, 1.4, '#fff4e2')
        lampe((7, -3, 4), (0, 0, 2), 300, .6, 4, '#ffd0c0')
        lampe((0, -9, .6), (0, 0, 1), 230, 6, 1, '#fff0e0').visible_glossy = False
    else:
        viser((0, -17, 4.48), (0, 0, 3.2), 1560, 1950, focale=76, nettete=(17, 1.4))
        bandes(2.15)
        bandes(-3.15)
        for z, texte, corps, rang in ((5.08, 'CINQ', .47, (('proxmox-ops', -.76, 7), ('tailscale-ops', .76, -5))), (3.34, 'CARTOUCHES', .45, (('fandom-kb', -.78, 5), ('lasttrack', .76, -6))), (1.60, 'ET UN GARDE-FOU', .38, (('homelab', 1.0, -6),))):
            planche(z, .44, texte, corps, 1.9)
            for n, x, a in rang:
                cartouche(F, n, T(x, -.2, z) @ Rz(a))
        garde_fou(-.72, 1.60, 6)
        for x in (-1.96, 1.96):
            ajouter(boite(.14, 1.2, 24), laque('#2c2150', .2), T(x, 0, 3))
        lampe((-6, -8, 9), (0, 0, 2.6), 1500, 1.4, 1.4, '#fff4e2')
        lampe((7, -4, 5), (0, 0, 2.6), 330, .6, 4, '#ffd0c0')
        lampe((0, -10, 2), (0, 0, 2), 330, 4, 2, '#fff0e0').visible_glossy = False
    rendre(nom, False)
    for o in [o for o in SC.objects if o.type == 'MESH']:
        o.hide_render = True


# ---------- 2. Le plateau vide de la démonstration : elle pose ses objets par-dessus, avec la même caméra ----------
def plateau(nom):
    """Repère du navigateur : y en haut, z vers le visiteur. La console et le téléviseur assombrissent le décor
    et s'y reflètent sans être vus ; l'ombre nette de la lampe principale est laissée au temps réel."""
    F = fondre()
    paysage = nom.endswith('l')
    P = lambda x, y, z, a=0: T(x, -z, y) @ Rz(a)
    vider()

    def bloc(l, h, z, ou, c, rug=.12, r=.1):
        ajouter(pave(l / 2, z / 2, r, conge(.04, 0, -1) + conge(.04, h), 7), laque(c, rug, 1), ou)

    def pot(r, h, ou, c):
        ajouter(tour([(r, 0), (r, h - .08), (r - .02, h - .02), (r - .08, h)], 72), laque(c, .12, 1), ou)

    def arche(cx, r0, pas, z, pied, y=0):
        for i, c in enumerate(BANDES[::-1]):
            r = r0 + i * pas
            p = [(cx - r, -z, y - .3), (cx - r, -z, y + pied * .5)] + [(cx - r * cos(pi * k / 40), -z, y + pied + r * sin(pi * k / 40)) for k in range(41)] + [(cx + r, -z, y + pied * .5), (cx + r, -z, y - .3)]
            ajouter(tube(p, pas * .47, 20, 2), laque(c, .12, 1, .1))

    def mur(z, y):
        ajouter(maille([(-16, -z, y), (16, -z, y), (16, -z, 14), (-16, -z, 14)], [(0, 1, 2, 3)]), laque('#ffd034', .5, 0))

    def tapis(cx, r0, pas, fond):
        def f(x, y):
            b = np.floor((np.abs(x - cx) - (fond - y) * .16 - r0 + pas / 2) / pas).astype(int)
            col = np.tile(lin('#ffcf2e')[:3], (len(x), 1))
            for i, c in enumerate(BANDES[::-1]):
                col[b == i] = lin(c)[:3]
            return col
        return f
    if paysage:
        mur(-4.3, -1)
        arche(.5, 2.55, .33, -3.9, 1.0)
        moquette(1350000, (-12.6, 13, -5.6, 4.3), tapis(.5, 2.55, .33, 3.9), -.09, .8)
        ajouter(maille([(-16, -9, -.09), (16, -9, -.09), (16, 4.3, -.09), (-16, 4.3, -.09)], [(0, 1, 2, 3)]), laque('#a85f00', .8, 0))
        bloc(5.9, 1.06, 2.2, P(.5, 0, -2.0), '#ef3b1c')
        pot(.92, 1.2, P(-3.05, 0, -1.3), '#ff6fa8')
        pot(.92, 1.2, P(3.95, 0, -1.3), '#12a87c')
        bloc(1.75, .4, 1.0, P(-3.95, 0, .8, 17), '#2743e0')
        bloc(1.75, .4, 1.0, P(4.3, 0, .8, -17), '#ff7a12')
        tv, pente, recul, vise, champ, taille = P(0, 1.06, -2.05), .235, 15.5, (.22, 1.5, 0), .25, (2600, 1130)
    else:
        sol = -3.95
        mur(-4.0, sol - 1)
        arche(0, 2.75, .33, -3.7, 4.75, sol)
        moquette(420000, (-6, 6, -4.6, 4.0), tapis(0, 2.75, .33, 3.7), sol, .8)
        ajouter(maille([(-16, -9, sol), (16, -9, sol), (16, 4.3, sol), (-16, 4.3, sol)], [(0, 1, 2, 3)]), laque('#a85f00', .8, 0))
        ROUGE, l = '#ef3b1c', 4.72
        bloc(l, .16, 5.6, P(0, -.16, -.55), ROUGE)
        bloc(l, 1.02, 2.2, P(0, 0, -2.2), '#ff7a12')
        ajouter(boite(l - .1, .1, 3.7), laque('#8f1c0a', .3, .5), P(0, -1.95, .72))
        for y in (-1.72, -3.22):
            bloc(l, .16, 2.0, P(0, y, 1.25), ROUGE)
        bloc(l - .3, .62, 1.7, P(0, sol, 1.2), '#2c2150')
        for x in (-l / 2 + .07, l / 2 - .07):
            ajouter(boite(.14, 5.5, 3.2), laque(ROUGE, .12, 1), P(x, -1.66, -.55))
        for y in (-.2, -1.76):  # une réglette sous chaque étage
            lampe((0, -1.9, y), (0, -1.0, y - 1.2), 26, 4, .12, '#ffd9a8')
        tv, pente, recul, vise, champ, taille = P(-.28, 1.02, -2.05), .17, 22, (0, .98, 0), .285, (1240, 1800)
    k = 1.25 if paysage else 1.3
    fixes = pose(F, ['console', 'bouton-marche', 'bouton-ejecter'], P(0, 0, .9)) + pose(F, ['tele'], tv @ Matrix.Scale(k, 4))
    libres = bpy.data.collections.new('libres')
    for o in fixes:
        o.visible_camera = False
        libres.objects.link(o)
    d = Vector((-4.2, -5.2, 7.5))
    soleil = bpy.data.objects.new('l', bpy.data.lights.new('l', 'SUN'))
    C.collection.objects.link(soleil)
    LAMPES.append(soleil)
    soleil.data.energy, soleil.data.angle, soleil.data.color = 2.1, radians(5), lin('#fff1dc')[:3]
    soleil.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    soleil.light_linking.blocker_collection = libres
    for o in libres.collection_objects:
        o.light_linking.link_state = 'EXCLUDE'
    lampe((8.5, 1.5, 4.5), (.5, .6, 1.2), 130, .6, 3.5, '#ffb0c8')
    lampe((-8, 3, 4), (0, 1, 1.5), 150, .6, 3, '#9ab0ff')
    lampe((-4.5, 1.5, 7.5), (.3, 5.5, 2.2), 240, 2.5, .5, '#fffaf0')
    CIEL[0].default_value, CIEL[1].default_value = lin('#fff0c8'), .3
    b = Vector((vise[0], -vise[2], vise[1]))
    viser(b + Vector((0, -cos(pente), sin(pente))) * recul, b, *taille)
    cam.data.sensor_fit = 'VERTICAL'
    cam.data.lens = cam.data.sensor_height / 2 / champ
    rendre(nom, False)
    cam.data.sensor_fit = 'AUTO'
    for o in [o for o in SC.objects if o.type == 'MESH']:
        o.hide_render = True


# ---------- 1 et 5. Une feuille de listing, vue de face pour que le texte de la page s'y pose ----------
def papier(nom):
    fondre()
    l, h, pas = (10.4, 3.4, 10.4 / 64) if nom.endswith('l') else (5.2, 5.2, 5.2 / 44)
    vider()
    nx, ny = 160, 100
    relief = lambda u, v: .10 * sin(v * h * 2.1 + u * l * .5 + .6 * sin(u * l * .8)) + 4 * max(0, .2 - v) ** 1.6 * (1.2 + sin(u * l * .9)) + 14 * max(0, u - .93 + (.2 - v) * .35) ** 1.5
    V = [((i / nx - .5) * l, -relief(i / nx, 1 - j / ny), (j / ny - 1) * h) for j in range(ny + 1) for i in range(nx + 1)]
    m = maille(V, [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)])
    uv = m.uv_layers.new(name='uv')
    for p in m.polygons:
        for a in p.loop_indices:
            v = m.vertices[m.loops[a].vertex_index].co
            uv.data[a].uv = v.x / l + .5, 1 + v.z / h
    # Bandes d'un pas sur deux, trous d'entraînement et dentelure du haut, peints dans une image
    e = 40
    H, L = round(h / pas * e), round(l / pas * e)
    y, x = np.mgrid[0:H, 0:L] / e
    im = np.ones((H, L, 4), np.float32)
    im[..., :3] = lin('#fffaf0')[:3]
    marge = 1.5
    im[(y.astype(int) % 2 == 0) & (x > marge) & (x < L / e - marge), :3] = lin('#d6efd6')[:3]
    for bord in (marge, L / e - marge):
        im[(np.abs(x - bord) < .035) & (y * 4 % 1 < .6), :3] = lin('#b9ad93')[:3]
    for cx in (.75, L / e - .75):
        im[np.hypot(x - cx, y % 1 - .5) < .27, 3] = 0
    im[y < .13 * (x * 2.6 % 1 < .42), 3] = 0
    t = bpy.data.images.new('listing', L, H, alpha=True, float_buffer=True)
    t.colorspace_settings.name = 'Linear Rec.709'
    t.pixels.foreach_set(im[::-1].ravel())
    t.pack()
    mat, ar, p = O.arbre('listing')
    n = ar.nodes.new('ShaderNodeTexImage')
    n.image = t
    ar.links.new(n.outputs[0], p.inputs['Base Color'])
    ar.links.new(n.outputs[1], p.inputs['Alpha'])
    p.inputs['Roughness'].default_value = .7
    o = ajouter(m, mat, vif=180)
    CIEL[0].default_value, CIEL[1].default_value = lin('#ffffff'), .5
    lampe((-6, -3, 7), (0, 0, -h / 2), 1750, 1, 1, '#fff6ea')
    lampe((5, -9, 0), (0, 0, -h / 2), 330, 5, 3, '#fff6f0')
    viser((0, -20, -h / 2 + .15), (0, 0, -h / 2 + .15), 2200 if l > 6 else 1180, round((2200 if l > 6 else 1180) * (h + .3) / (l + .2)), ortho=max(l + .2, h + .3))
    rendre(nom)
    o.hide_render = True


os.makedirs(f'{W}/aff', exist_ok=True)
for q in QUOI.split(','):
    {'eclate': eclater, 'etagere': etagere, 'plateau': plateau, 'papier': papier}.get(q.split('-')[0], lambda n: duel())(q)
