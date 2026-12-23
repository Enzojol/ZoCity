# Les pièces des affiches Quizzo, sur le même plateau que le décor (matières et outils de quizzo.py).
# Blender -b -P affiches.py -- sortie.png largeur hauteur échantillons pièce police.ttf
# pièces : q-allume q-eteint buzzer buzzer-bas touche-eteinte touche-choisie touche-juste touche-fausse
#          mur antenne escalier-large escalier-carre escalier-haut escalier-story
import os, sys
ICI = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(ICI, 'quizzo.py')).read().split('# ---------- arc-en-ciel')[0])
import bpy
from math import atan, tan

PIECE, POLICE = a[4], a[5]
TRANSPARENT = not (PIECE == 'mur' or PIECE.startswith('escalier'))


# ---------- outils ----------
def vise(o, vers):
    o.rotation_euler = (Vector(vers) - o.location).to_track_quat('-Z', 'Y').to_euler()


def lampe(genre, loc, vers, w, c, taille=1., **k):
    l = bpy.data.lights.new(genre, genre)
    l.energy, l.color = w, c
    if genre == 'AREA':
        l.size = taille
    else:
        l.shadow_soft_size = taille
    for n, v in k.items():
        setattr(l, n, v)
    o = bpy.data.objects.new(genre, l)
    o.location = loc
    vise(o, vers)
    col.objects.link(o)
    o.visible_camera = False
    return o


def cadrer(x0, x1, z0, z1, cx, cz, dist, plan=0.):
    """Caméra d'aplomb qui cadre exactement ce rectangle du plan y = plan."""
    c = bpy.data.cameras.new('vue')
    o = bpy.data.objects.new('vue', c)
    col.objects.link(o)
    sc.camera = o
    o.location = (cx, plan - dist, cz)
    o.rotation_euler = (radians(90), 0, 0)
    grand = max(x1 - x0, z1 - z0)
    c.sensor_fit, c.sensor_width, c.sensor_height = 'AUTO', 36, 36
    c.lens = 36 * dist / grand
    c.shift_x = ((x0 + x1) / 2 - cx) / grand
    c.shift_y = ((z0 + z1) / 2 - cz) / grand
    return c


def monde(hexa, force):
    w = bpy.data.worlds.new('monde')
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = lin(hexa)
    w.node_tree.nodes['Background'].inputs[1].default_value = force


def lumineux(name, hexa, force, bord, rx=1., rz=1.):
    """Plastique éclairé de l'intérieur : plus vif au centre qu'aux bords."""
    m = mat(name, hexa, .18, .03, 4, coat=.6, tint=.02)
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n['Principled BSDF']
    tc, sx = n.new('ShaderNodeTexCoord'), n.new('ShaderNodeVectorMath')
    sx.operation = 'MULTIPLY'
    sx.inputs[1].default_value = (1 / rx, 0, 1 / rz)
    ln = n.new('ShaderNodeVectorMath')
    ln.operation = 'LENGTH'
    mr = n.new('ShaderNodeMapRange')
    mr.interpolation_type = 'SMOOTHSTEP'
    mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = .1, 1.15
    mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = force, force * bord
    l.new(tc.outputs['Object'], sx.inputs[0])
    l.new(sx.outputs[0], ln.inputs[0])
    l.new(ln.outputs['Value'], mr.inputs['Value'])
    l.new(mr.outputs['Result'], b.inputs['Emission Strength'])
    b.inputs['Emission Color'].default_value = lin(hexa)
    return m


def texte(mot, taille, loc, m, parent=None, ext=.03, biseau=.008, aligne='CENTER', esp=1.):
    c = bpy.data.curves.new(mot, 'FONT')
    c.body, c.size, c.extrude, c.bevel_depth, c.space_character = mot, taille, ext, biseau, esp
    c.font = bpy.data.fonts.load(POLICE, check_existing=True)
    c.align_x = aligne
    c.materials.append(m)
    o = bpy.data.objects.new(mot, c)
    o.location, o.rotation_euler, o.parent = loc, (radians(90), 0, 0), parent
    col.objects.link(o)
    return o


ambre_eteint = mat('ambre_eteint', '#a8713f', .08, .02, 4, coat=1, tint=.04)


def ampoule_en(p, r, allumee, parent=None, pied=True, m=None):
    s = lathe('ampoule', [(0, -r)] + [(r * sin(pi * i / 12), -r * cos(pi * i / 12)) for i in range(1, 12)] + [(0, r)],
              m or (ampoule if allumee else ambre_eteint), 20, parent)
    s.location = p
    if pied:
        cyl('douille', (p[0], p[1] + r * 1.3, p[2]), (p[0], p[1] + r * .5, p[2]), r * .85, laiton, 16, parent=parent)
    return s


# ---------- la lettre Q, seule, de face ----------
def lettre(allumee):
    RQ, LQ = .94, .125
    q0 = vide('Q')

    def anneau(name, ra, rb, y0, y1, m, b=.014):
        sec = rrect(ra, rb, y0, y1, b)
        sweep(name, [[(q * cos(t), yy, q * sin(t)) for q, yy in sec] for t in [2 * pi * i / 180 for i in range(180)]],
              m, True, parent=q0)

    anneau('corps', RQ - LQ, RQ + LQ, .0, .2, laque_terre)
    anneau('gorge', RQ - LQ + .02, RQ + LQ - .02, -.015, .05, auge, .005)
    anneau('levre_ext', RQ + LQ - .035, RQ + LQ + .012, -.1, .16, laque_creme)
    anneau('levre_int', RQ - LQ - .012, RQ - LQ + .035, -.1, .16, laque_creme)
    anneau('filet', RQ - LQ - .05, RQ - LQ - .012, .0, .1, laque_orange)
    # le fond du Q : une cuvette laquée qui reçoit la question
    R = RQ - LQ - .045
    creux = lathe('cuvette', [(R * i / 30, .09 - .09 * (i / 30) ** 4) for i in range(31)],
                  mat('cuvette', '#2b0e05', .34, .08, 3, coat=.3), 120, q0)
    creux.rotation_euler = (radians(-90), 0, 0)
    creux.location = (0, .03, 0)
    for i in range(26):
        t = 2 * pi * (i + .5) / 26
        if abs(math.degrees(t) - 318) < 10:
            continue
        ampoule_en((RQ * cos(t), -.075, RQ * sin(t)), .048, allumee, q0)
    ang = radians(-42)
    tq = vide('queue')
    tq.parent, tq.rotation_euler = q0, (0, -ang, 0)
    X0, X1, YT = .66, 1.28, -.13

    def stade(r, n=20):
        p = [(X1 + r * cos(t), r * sin(t)) for t in [-pi / 2 + pi * i / n for i in range(n + 1)]]
        return p + [(X0 + r * cos(t), r * sin(t)) for t in [pi / 2 + pi * i / n for i in range(n + 1)]]

    def caisson(name, ra, rb, y0, y1, m, b=.012):
        st = [[] for _ in stade(1)]
        for q, yy in rrect(ra, rb, y0, y1, b):
            for i, (x, z) in enumerate(stade(q)):
                st[i].append((x, yy, z))
        sweep(name, st, m, True, parent=tq)

    caisson('t_corps', .004, LQ, YT, .02, laque_terre)
    caisson('t_auge', .002, LQ - .02, YT - .015, YT + .02, auge, .003)
    caisson('t_levre', LQ - .035, LQ + .012, YT - .1, .0, laque_creme)
    for i in range(5):
        x = X0 - .03 + i * (X1 - X0 + .06) / 4
        ampoule_en((x * cos(ang), YT - .075, x * sin(ang)), .048, allumee, q0)
    cadrer(-1.2, 1.2, -1.2, 1.2, 0, 0, 14)
    monde('#3a1a0c', .5)
    lampe('AREA', (-2.6, -3.2, 2.6), (0, 0, 0), 120, (1, .84, .66), 2.2)
    lampe('AREA', (3, -2.4, -1.2), (0, 0, 0), 40, (1, .6, .35), 1.6)
    lampe('AREA', (1.4, -1.6, 2.2), (0, 0, .3), 25, (1, .9, .8), .5)


# ---------- le buzzer ----------
def buzzer(bas):
    bz = vide('buzzer')
    RB = .255
    lathe('socle', [(0, -.2), (.405, -.2), (.42, -.19), (.425, -.12), (.41, -.1), (0, -.1)], laque_terre, 128, bz)
    lathe('jonc', [(.41, -.105), (.425, -.095), (.418, -.082), (.4, -.082)], laiton, 128, bz)
    lathe('base', [(0, -.1), (RB + .12, -.1), (RB + .128, -.085), (RB + .118, -.02), (RB + .095, .0), (0, .0)], laque_choco, 128, bz)
    lathe('collier', [(RB + .075, -.002), (RB + .07, .025), (RB + .05, .042), (RB + .022, .046), (RB + .006, .032), (RB + .004, .0)],
          laque_creme, 128, bz)
    dz = -.055 if bas else .02
    d = lathe('dome', [(RB * cos(pi / 2 * i / 32), dz + .175 * sin(pi / 2 * i / 32)) for i in range(33)], dome_m, 128, bz)
    lathe('jupe', [(RB, -.01), (RB, dz)], dome_m, 128, bz)
    _b.inputs['Base Color'].default_value = lin('#b81200')
    if bas:
        _l.remove(_b.inputs['Emission Strength'].links[0])
        _b.inputs['Emission Strength'].default_value = 1.1
        _b.inputs['Emission Color'].default_value = lin('#ff3408')
        lampe('POINT', (0, -.0, .2), (0, 0, 0), 2.5, (1, .3, .1), .2)
    if not bas:
        _mr.inputs['To Min'].default_value, _mr.inputs['To Max'].default_value = .42, .06
    for i in range(20):
        t = 2 * pi * (i + .5) / 20
        ampoule_en((.372 * cos(t), .372 * sin(t), -.092), .017, True, bz, False,
                   emis('perle%d' % i, '#ffb260', 9 if bas else 4))
    c = bpy.data.cameras.new('vue')
    o = bpy.data.objects.new('vue', c)
    col.objects.link(o)
    sc.camera = o
    el = radians(33)
    o.location = (0, -6 * cos(el), 6 * sin(el) - .02)
    vise(o, (0, 0, -.04))
    c.lens = 36 * 6 / .99
    monde('#4a2210', .6)
    lampe('AREA', (-1.6, -1.2, 1.8), (0, 0, 0), 30, (1, .86, .7), 1.1)
    lampe('AREA', (1.8, -.6, .8), (0, 0, 0), 14, (1, .62, .36), .8)
    lampe('AREA', (.3, 1.4, 1.1), (0, 0, 0), 30, (1, .55, .25), .7)
    lampe('AREA', (-.5, -1.1, 1.3), (0, 0, .1), 5, (1, .95, .9), .25)


# ---------- une touche de pupitre ----------
def stadium(x, r, y, n=24, carre=.0):
    p = [(x + r * cos(t), y, r * sin(t)) for t in [-pi / 2 + pi * i / n for i in range(n + 1)]]
    return p + [(-x + r * cos(t), y, r * sin(t)) for t in [pi / 2 + pi * i / n for i in range(n + 1)]]


def touche(etat):
    X, R = 1.3, .5

    def coque(name, profil, m, ouvert=False):
        sweep(name, [stadium(X, r, y) for r, y in profil], m, angle=50)

    coque('boitier', [(R - .02, .2), (R, .17), (R, -.02), (R - .025, -.045), (R - .06, -.045)], laque_choco)
    coque('cercle', [(R - .055, -.03), (R - .06, -.085), (R - .085, -.1), (R - .11, -.085), (R - .11, -.03)], laiton)
    face = {
        'eteinte': mat('face', '#f3dcb4', .22, .04, 3, coat=.7, tint=.03),
        'choisie': lumineux('face', '#ff9a1f', 1.15, .34, 1.75, .5),
        'juste': lumineux('face', '#ffdf8a', 1.25, .55, 1.75, .5),
        'fausse': lumineux('face', '#b31404', 1.0, .32, 1.75, .5),
    }[etat]
    r0 = R - .108
    coque('lentille', [(r0 * (1 - .9 * (i / 14) ** 3), -.055 - .085 * sin(pi / 2 * i / 14) ** .6) for i in range(15)], face)
    cadrer(-1.87, 1.87, -.55, .55, 0, 0, 14)
    monde('#3a1c10', .6)
    lampe('AREA', (-1.5, -2.4, 2.2), (0, 0, 0), 110 if etat == 'eteinte' else 30, (1, .86, .68), 1.4)
    lampe('AREA', (2.4, -1.8, -.6), (0, 0, 0), 14, (1, .6, .35), 1.2)
    lampe('AREA', (.4, -1.2, 1.5), (0, 0, .2), 9, (1, .95, .88), .35)


# ---------- les arches du plateau ----------
def arches(cx, cz, r0, bandes, yfond, pas_y, sol_=True, plancher=0.):
    r = r0
    for i, (w, m) in enumerate(bandes):
        y = yfond - pas_y * (i + 1)
        sec = rrect(r + .002, r + w - .002, y, yfond + .1, .014)
        st = [[(cx + q, yy, plancher) for q, yy in sec]]
        for j in range(121):
            t = pi * j / 120
            st.append([(cx + q * cos(t), yy, cz + q * sin(t)) for q, yy in sec])
        st.append([(cx - q, yy, plancher) for q, yy in sec])
        sweep(f'arche{i}', st, m)
        r += w
    return r


def mur_plateau():
    CZ = 1.98
    bandes = [(w, mur[k]) for k, w in zip('ocktocktock', (.27, .27, .27, .31, .33, .33, .33, .38, .42, .42, .5))]
    arches(0, CZ, 1.24, bandes, 0, .11)
    box('fond', -1.3, 1.3, .0, .1, -.1, CZ + 1.3, mur['k'])
    for i, (w, _) in enumerate(bandes):
        r = 1.24 + sum(b[0] for b in bandes[:i])
        for s in (-1, 1):
            x0, x1 = sorted((s * (r + .002), s * (r + w - .002)))
            box('bande_sol', x0, x1, -6, -.11 * (i + 1), -.05, .0, sol['octokctokct'[i % 11]] if False else sol['ocktocktock'[i]], .004)
    box('sol_centre', -1.238, 1.238, -6, .02, -.05, 0, sol['k'], .004)
    cadrer(-3.8, 3.8, -1.6, 5.2, 0, 2.1, 11, plan=-.3)
    monde('#1a0904', .6)
    lampe('AREA', (0, -.75, CZ), (0, 0, CZ), 26, (1, .55, .24), 1.5)
    lampe('AREA', (0, -4.5, 5.4), (0, -.5, 1.6), 150, (1, .72, .45), 2.6)
    for s in (-1, 1):
        lampe('SPOT', (s * 3.2, -3.2, 5.2), (s * 1.5, -.5, .6), 700, (1, .66, .34), .06,
              spot_size=radians(30), spot_blend=.6)
    lampe('AREA', (0, -3, .9), (0, 0, 0), 30, (1, .55, .28), 3)


# ---------- le caisson HORS LIGNE ----------
def antenne():
    W, H = 1.72, .46
    box('caisson', -W / 2, W / 2, -.02, .2, -H / 2, H / 2, laque_choco, .06)
    box('jonc', -W / 2 + .045, W / 2 - .045, -.045, .0, -H / 2 + .045, H / 2 - .045, laiton, .02)
    box('vitre', -W / 2 + .075, W / 2 - .075, -.062, -.02, -H / 2 + .075, H / 2 - .075,
        lumineux('vitre', '#8e1a06', .75, .6, .9, .3), .02)
    t = texte('HORS LIGNE', .33, (0, -.085, -.118), emis('lettres', '#fff3d8', 1.5), ext=.012, biseau=.004)
    bpy.context.view_layer.update()
    t.scale.x = 1.46 / t.dimensions.x
    for s in (-1, 1):
        lathe('patte', [(0, .05), (.03, .045), (.045, .02), (.045, 0)], laiton, 24).location = (s * .62, .08, H / 2)
        cyl('tige', (s * .62, .08, H / 2), (s * .62, .08, 2.6), .014, laiton, 16)
    cadrer(-.96, .96, -.36, 2.04, .5, .0, 8)
    monde('#4a2414', .7)
    lampe('AREA', (-2, -2.4, 1.6), (0, 0, 0), 50, (1, .86, .68), 1.6)
    lampe('AREA', (2.2, -1.2, -.8), (0, 0, 0), 18, (1, .6, .35), 1.)


# ---------- l'escalier des cinq niveaux ----------
def carte(loc, rot, taille=1., marque='Q', allumee=False):
    e = vide('carte', loc, rot)
    e.scale = (taille,) * 3
    box('plaque', -.36, .36, -.035, .035, -.48, .48, mat('carte', '#fbeed3', .3, .05, 5, coat=.5, tint=.03), .033, e)
    for x0, x1, z0, z1 in ((-.3, .3, .39, .405), (-.3, .3, -.405, -.39), (-.3, -.285, -.39, .39), (.285, .3, -.39, .39)):
        box('cadre', x0, x1, -.045, -.03, z0, z1, laque_terre, .003, e)
    texte(marque, .55, (0, -.05, -.19), laque_terre, e, .008, .004)
    return e


def arc_perles(p0, p1, haut, m, n, r=.042):
    """Une traînée qui grossit vers l'arrivée et s'y termine en pointe de flèche."""
    p0, p1 = Vector(p0), Vector(p1)
    for i in range(1, n + 1):
        t = i / n
        p = p0.lerp(p1, t) + Vector((0, 0, 4 * haut * t * (1 - t)))
        ampoule_en(p, r * (.45 + .75 * t), True, pied=False, m=m)
    sens = (p1 - p0 - Vector((0, 0, 4 * haut))).normalized()
    for cote in (-1, 1):
        aile = Matrix.Rotation(radians(36 * cote), 3, 'Y') @ sens
        for j in range(1, 4):
            ampoule_en(p1 - aile * (r * 2.3 * j), r * 1.15, True, pied=False, m=m)


def escalier(genre):
    # largeur d'une marche, hauteur de la première, contremarche, cadre
    debout = genre in ('haut', 'story')
    x0, sw, h0, dh, z0, z1 = {
        'large': (2.6, 1.47, 1.22, .66, -.82, 5.15),
        'carre': (.42, 1.84, 1.7, .98, -2.6, 9.9),
        'haut': (.95, 1.62, 1.5, 1.0, -3.65, 14.13),
        # 9:16 publié : l'escalier remonte pour laisser sa place au cartel
        'story': (.95, 1.62, 1.5, 1.0, -5.05, 12.73),
    }[genre]
    k = sw / 1.47
    fonds = [laque_terre, laque_orange, laque_terre, laque_orange, laque_terre]
    mur_c = mat('paroi', '#f1d2a2', .5, .05, 1.2, bump=.15, bscale=80, tint=.02)
    rouge = mat('perle_rouge', '#a3250a', .22, .03, 4, coat=.8, tint=.02)
    montee = mat('perle_montee', '#d95a04', .2, .03, 4, coat=.8, tint=.02)
    hauts = [h0 + dh * i for i in range(5)]
    for i, h in enumerate(hauts):
        xa, xb = x0 + sw * i, x0 + sw * (i + 1)
        xm = (xa + xb) / 2
        box('marche', xa + .015, xb - .015, 0, 1.0, -.1, h, fonds[i], .035)
        box('nez', xa + .005, xb - .005, -.07, 1.0, h - .02, h + .07, laque_creme, .03)
        box('gorge', xa + .06, xb - .06, -.03, .0, h - .19 * k, h - .045, auge, .01)
        nb = 7
        for j in range(nb):
            ampoule_en((xa + .15 * k + j * (sw - .3 * k) / (nb - 1), -.06, h - .115 * k), .052 * k, True, pied=False)
        t = .86 * k * (1.0 if i < 3 else .93)
        texte(('1', '3', '7', '14', '30')[i], t, (xm, -.04, h - .28 * k - t * .68), laque_creme, ext=.04, biseau=.012 * k)
        texte('jour' if i == 0 else 'jours', .25 * k, (xm, -.03, h - .28 * k - t * .68 - .28 * k), laque_creme, ext=.012, biseau=.003)
    large_ = genre == 'large'
    haut_ = lambda i: (x0 + sw * (i + .5), .3, hauts[i] + .07)
    # une carte monte d'une marche, une autre retombe à la première, la dernière est arrivée
    ex, ey, ez = haut_(4)
    carte((ex, ey, ez + .55 * k), (0, radians(-6), radians(-10)), 1.12 * k)
    bx, by, bz = haut_(2)
    carte((bx - .06 * k, by, bz + .56 * k), (0, radians(9), radians(8)), .9 * k)
    arc_perles((haut_(1)[0], -.02, haut_(1)[2] + .2), (bx - .55 * k, -.02, bz + .7 * k), .62 * k, montee, 8, .046 * k)
    ux, uy, uz = haut_(0)
    carte((ux + .02, uy, uz + .5 * k), (0, radians(-13), radians(-6)), .9 * k)
    chute = {'large': .75, 'carre': .35}.get(genre, .7)
    arc_perles((haut_(3)[0], .0, haut_(3)[2] + .28), (ux + (.45 if large_ else .12) * k, .0, uz + 1.12 * k), chute, rouge, 18, .062 * k)
    etoile = [(haut_(4)[0] + r * cos(t), .75, hauts[4] + .55 * k + r * sin(t))
              for t, r in ((pi * j / 9, (.98 + .0 * j) * k) for j in range(19))]
    for p in etoile:
        ampoule_en(p, .045 * k, True, pied=False)

    # le mur, les arches derrière la dernière marche, le sol ciré
    box('paroi', -30, 40, 2.0, 2.1, -.2, 40, mur_c, .01)
    cx = x0 + sw * 4.5
    bandes = [(w * k * (1 if large_ else .96), m) for w, m in ((.34, mur['o']), (.3, mur['c']), (.36, mur['t']), (.3, mur['o']), (.4, mur['k']))][:5 if large_ else 2 if debout else 4]
    ca = hauts[4] + (.5 * k if large_ else -.7)
    arches(cx, ca, .98 * k + .12, bandes, 1.96, .09, plancher=-.1)
    box('dedans', cx - 1.1 * k - .14, cx + 1.1 * k + .14, 1.93, 2.0, -.1, ca, mur['o'], .01)
    disque = lathe('dedans_haut', [(0, 0), (.98 * k + .13, 0), (.98 * k + .13, .07), (0, .07)], mur['o'], 96)
    disque.rotation_euler, disque.location = (radians(90), 0, 0), (cx, 2.0, ca)
    box('sol', -30, 40, -12, 2.0, -.2, -.1, mat('cire', '#8a3413', .42 if debout else .12, .05, 1.5, coat=.5, tint=.06), .004)
    for i, m in enumerate((sol['c'], sol['o'], sol['k'])):
        box('lisere', -30, 40, -.34 - i * .17, -.22 - i * .17, -.11, -.098, m, .004)

    cam_z = {'large': 2.9, 'carre': 4.6}.get(genre, 6.0)
    cadrer(0, 10, z0, z1, 3.6 if large_ else 4.2, cam_z, 17)
    monde('#e9b98a', .42)
    s = z1 - z0
    lampe('AREA', (-1, -7, z1 + 2), (4.5, 1, z1 * .35), 520 * (s / 6) ** 1.3, (1, .9, .76), 5)
    lampe('AREA', (11, -5, z1 * .5), (6, 0, 1.5), 130 * (s / 6), (1, .72, .46), 3)
    lampe('SPOT', (cx - 2.5, -4.5, hauts[4] + 3.5), (cx, 1.0, hauts[4]), 800 * k, (1, .78, .5), .15,
          spot_size=radians(34), spot_blend=.7)
    lampe('POINT', (cx, 1.4, hauts[4] + .55 * k), (cx, 2, 0), 30 * k, (1, .55, .2), .4)


# ---------- rendu ----------
if PIECE.startswith('q-'):
    lettre(PIECE == 'q-allume')
elif PIECE.startswith('buzzer'):
    buzzer(PIECE == 'buzzer-bas')
elif PIECE.startswith('touche-'):
    touche(PIECE.split('-')[1])
elif PIECE == 'mur':
    mur_plateau()
elif PIECE == 'antenne':
    antenne()
else:
    escalier(PIECE.split('-')[1])

sc.render.engine = 'CYCLES'
pf = bpy.context.preferences.addons['cycles'].preferences
pf.compute_device_type = 'METAL'
pf.get_devices()
for dv in pf.devices:
    dv.use = dv.type == 'METAL'
cy = sc.cycles
cy.device = 'GPU'
cy.samples, cy.use_denoising, cy.denoiser = SPP, True, 'OPENIMAGEDENOISE'
cy.use_adaptive_sampling, cy.adaptive_threshold = True, .015
cy.max_bounces, cy.sample_clamp_indirect = 8, 6
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
sc.render.film_transparent = TRANSPARENT
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast' if PIECE.startswith('escalier') else 'AgX - Punchy'
sc.view_settings.exposure = {'escalier': .65, 'mur': .35, 'touche': .25}.get(PIECE.split('-')[0], .55)

if not TRANSPARENT:
    ng = bpy.data.node_groups.new('compo', 'CompositorNodeTree')
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    rl, gl, go = ng.nodes.new('CompositorNodeRLayers'), ng.nodes.new('CompositorNodeGlare'), ng.nodes.new('NodeGroupOutput')
    for nom, val in (('Type', 'Bloom'), ('Quality', 'High'), ('Threshold', 1.6), ('Strength', .35), ('Size', .5)):
        gl.inputs[nom].default_value = val
    ng.links.new(rl.outputs['Image'], gl.inputs['Image'])
    ng.links.new(gl.outputs['Image'], go.inputs[0])
    sc.compositing_node_group = ng
    sc.render.use_compositing = True

sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA' if TRANSPARENT else 'RGB'
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
