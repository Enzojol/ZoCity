# L'objet d'étude posé sur le plateau du décor : un téléphone dressé qui montre une carte à quatre
# réponses, et les cartes « Q » à son pied. Rendu avec la scène entière (mêmes lumières, même caméra),
# deux fois, avec et sans l'objet : la différence donne le détourage et l'ombre.
# Blender -b -P revision.py -- dossier échantillons police.ttf
# puis : python3 finir.py revision <dossier> ../../affiches/quizzo/revision.webp
import os, sys
ICI = os.path.dirname(os.path.abspath(__file__))
DOSSIER, ECH, POLICE = sys.argv[sys.argv.index('--') + 1:]
sys.argv = ['', '--', '', '3840', '2160', ECH]
exec(open(os.path.join(ICI, 'quizzo.py')).read().replace('bpy.ops.render.render(write_still=True)', ''))

# fenêtre rendue, en pixels du décor 1920 x 1080 : reprise par finir.py et par affiches/quizzo.css
CADRE = (1040, 440, 1300, 820)

creme = mat('ecran', '#fbeed3', .3, .03, 5, coat=.4, tint=.02)
encre = mat('encre', '#3a1509', .4, .05, 5)
terre = mat('terre', '#a83e1a', .25, .05, 4, coat=.6, tint=.03)
pleine = emis('reponse', '#ffab1a', 1.1)
lueur = emis('fond_ecran', '#ffe6bd', .42)
objet = []


def texte(mot, taille, loc, m, parent, ext=.006):
    c = bpy.data.curves.new(mot, 'FONT')
    c.body, c.size, c.extrude, c.align_x = mot, taille, ext, 'CENTER'
    c.font = bpy.data.fonts.load(POLICE, check_existing=True)
    c.materials.append(m)
    o = bpy.data.objects.new(mot, c)
    o.location, o.rotation_euler, o.parent = loc, (radians(90), 0, 0), parent
    col.objects.link(o)
    objet.append(o)
    return o


def plaque(nom, w, h, r, y0, y1, m, parent, z=0.):
    """Rectangle aux coins ronds, dressé dans le plan xz."""
    def contour(e):
        pts = []
        for cx, cz, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
            for i in range(9):
                t = radians(a0 + i * 90 / 8)
                pts.append((cx + max(r - e, .001) * cos(t), z + cz + max(r - e, .001) * sin(t)))
        return pts
    b = min(.012, r * .5, (y1 - y0) / 3)
    profil = [(y1, b), (y1 - b, 0), (y0 + b, 0), (y0, b)]
    st = [[(x, y, zz) for x, zz in contour(e)] for y, e in profil]
    st.append([(x * .02, y0, z + (zz - z) * .02) for x, zz in contour(b)])
    o = sweep(nom, st, m, parent=parent)
    objet.append(o)
    return o


# ---------- le téléphone ----------
L, H_ = .56, 1.12
tel = vide('telephone', (.73, DY - .2, .095 + H_ / 2), (radians(-7), 0, radians(-17)))
objet.append(tel)
plaque('coque', L, H_, .09, -.035, .035, laque_choco, tel)
plaque('jonc', L - .012, H_ - .012, .085, -.045, -.02, laiton, tel)
plaque('dalle', L - .05, H_ - .05, .07, -.05, -.03, lueur, tel)
texte('Q', .25, (0, -.056, .245), terre, tel)
for z, w in ((.175, .36), (.125, .26)):
    plaque('ligne', w, .022, .01, -.056, -.045, encre, tel, z)
for i in range(4):
    z = .03 - i * .132
    juste = i == 2
    plaque('reponse', .43, .098, .048, -.062, -.045, pleine if juste else terre, tel, z)
    if not juste:
        plaque('creux', .4, .07, .034, -.066, -.05, creme, tel, z)
        plaque('mot', .2, .018, .008, -.07, -.06, encre, tel, z)
    else:
        for x, ang, lg in ((-.031, -42, .046), (.014, 38, .088)):
            o = vide('coche', (x, -.07, z + (.004 if lg > .05 else -.011)), (0, radians(ang), 0))
            o.parent = tel
            box('trait', -.011, .011, -.006, .006, -lg / 2, lg / 2, encre, .004, o)
            objet.append(o)
            objet.extend(o.children)


# ---------- les cartes à son pied ----------
def carte(loc, rot, taille):
    e = vide('carte', loc, rot)
    e.scale = (taille,) * 3
    objet.append(e)
    plaque('fiche', .46, .62, .035, -.012, .012, creme, e)
    for w, h, m, y in ((.39, .55, terre, -.016), (.365, .525, creme, -.019)):
        plaque('cadre', w, h, .02, y, -.008, m, e)
    texte('Q', .34, (0, -.024, -.12), terre, e)


carte((.5, DY - .6, .215), (radians(-20), radians(-14), radians(4)), .42)
for i, ang in enumerate((-24, 9, -6)):
    carte((.9 - i * .012, DY - .48 - i * .02, .105 + i * .022), (radians(-90), 0, radians(ang)), .5)

# ---------- rendu ----------
from bpy_extras.object_utils import world_to_camera_view
r = sc.render
r.use_border, r.use_crop_to_border = True, False
x0, y0, x1, y1 = CADRE
r.border_min_x, r.border_max_x = x0 / 1920, x1 / 1920
r.border_min_y, r.border_max_y = 1 - y1 / 1080, 1 - y0 / 1080
bpy.context.view_layer.update()
pts = [world_to_camera_view(sc, co, o.matrix_world @ Vector(v)) for o in objet if o.type in ('MESH', 'FONT') for v in o.bound_box]
print('OBJET', round(min(p.x for p in pts) * 1920), round((1 - max(p.y for p in pts)) * 1080),
      round(max(p.x for p in pts) * 1920), round((1 - min(p.y for p in pts)) * 1080))
for nom in ('avec', 'sans'):
    for o in objet:
        o.hide_render = nom == 'sans'
    r.filepath = os.path.join(DOSSIER, nom + '.png')
    bpy.ops.render.render(write_still=True)
