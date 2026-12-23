# L'ordinateur de Last Track, partagé par le décor et les images détourées. Dessin générique, sans logo.
# Une unité = 10 cm. Le capot est porté par la charnière : angle 0 = fermé, 90 = à l'équerre.
import bpy, bmesh, math
from mathutils import Vector

L, P, EP = 3.12, 2.18, .105      # largeur, profondeur, épaisseur de la base
CAPOT = .046                      # épaisseur du capot
CHARNIERE = (0, P / 2 - .06, EP + .012)
ECRAN = (2.94, 1.90)              # dalle allumée
MARGE = .075                      # du bord avant du capot à la dalle

def lin(h, a=1):
    v = [int(h.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v) + (a,)

class Mat:
    'Petit assistant de nœuds'
    def __init__(s, nom, **k):
        s.m = bpy.data.materials.new(nom); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear()
        s.out = s.n('ShaderNodeOutputMaterial')
        if k: s.bsdf(**k)
    def n(s, typ, _in=None, **k):
        nd = s.t.nodes.new(typ)
        for a, v in k.items(): setattr(nd, a, v)
        for a, v in (_in or {}).items(): nd.inputs[a].default_value = v
        return nd
    def l(s, a, b): s.t.links.new(a, b); return b.node
    def bsdf(s, **k):
        s.b = s.n('ShaderNodeBsdfPrincipled', {a.replace('_', ' '): v for a, v in k.items()})
        s.l(s.b.outputs[0], s.out.inputs[0]); return s.b
    def math(s, op, a, b=0.):
        n = s.n('ShaderNodeMath', operation=op)
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: s.l(v, n.inputs[i])
        return n.outputs[0]
    def bruit(s, ech, detail=4., coord='Object', etire=(1, 1, 1)):
        c = s.n('ShaderNodeTexCoord'); m = s.n('ShaderNodeMapping', {'Scale': etire}); b = s.n('ShaderNodeTexNoise', {'Scale': ech, 'Detail': detail})
        s.l(c.outputs[coord], m.inputs[0]); s.l(m.outputs[0], b.inputs[0]); return b.outputs[0]
    def relief(s, h, force, dist=.01):
        b = s.n('ShaderNodeBump', {'Strength': force, 'Distance': dist}); s.l(h, b.inputs['Height']); s.l(b.outputs[0], s.b.inputs['Normal'])
    def bornes(s, x, a, b):
        r = s.n('ShaderNodeMapRange', {'To Min': a, 'To Max': b}); s.l(x, r.inputs[0]); return r.outputs[0]

def arrondi(l, p, r, n=10):
    pts = []
    for i, (cx, cy) in enumerate(((l / 2 - r, p / 2 - r), (-l / 2 + r, p / 2 - r), (-l / 2 + r, -p / 2 + r), (l / 2 - r, -p / 2 + r))):
        for k in range(n + 1):
            a = (i + k / n) * math.pi / 2; pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def objet(nom, bm, mat, lisse=True):
    me = bpy.data.meshes.new(nom); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(nom, me); bpy.context.collection.objects.link(o); me.materials.append(mat)
    if lisse:
        for f in me.polygons: f.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(35))
    return o

def plaque(bm, l, p, r, z0, z1, x=0, y=0, n=10):
    pts = arrondi(l, p, r, n)
    b = [bm.verts.new((a + x, c + y, z0)) for a, c in pts]; h = [bm.verts.new((a + x, c + y, z1)) for a, c in pts]; N = len(pts)
    bm.faces.new(b[::-1]); bm.faces.new(h)
    for i in range(N): bm.faces.new((b[i], b[(i + 1) % N], h[(i + 1) % N], h[i]))

def biseau(o, w, seg=3):
    m = o.modifiers.new('b', 'BEVEL'); m.width = w; m.segments = seg; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(50); m.harden_normals = True

def creuse(o, *formes):
    'formes : (l, p, r, z0, z1, x, y), une opération chacune'
    for f in formes:
        bm = bmesh.new(); plaque(bm, *f); c = objet('creux', bm, o.data.materials[0], False); c.hide_render = c.hide_viewport = True
        m = o.modifiers.new('c', 'BOOLEAN'); m.object = c; m.operation = 'DIFFERENCE'; m.solver = 'EXACT'

def ordinateur(angle, dalle, metal='#5b6078', rugosite=.34):
    'dalle : matière de l’écran (coordonnées UV, 0..1 depuis le coin bas gauche). Rend le pivot du capot et la fonction des coins de la dalle.'
    alu = Mat('alu', Base_Color=lin(metal), Metallic=1., Roughness=rugosite)
    alu.relief(alu.bruit(900, 2), .05, .002)
    noir = Mat('puits', Base_Color=lin('#08090d'), Roughness=.55).m
    touche = Mat('touche', Base_Color=lin('#101219'), Roughness=.42, Specular_IOR_Level=.5).m
    pave = Mat('pave', Base_Color=lin(metal), Metallic=1., Roughness=rugosite + .1).m
    verre = Mat('verre', Base_Color=lin('#050609'), Roughness=.12, Coat_Weight=1., Coat_Roughness=.04).m
    gomme = Mat('gomme', Base_Color=lin('#0a0a0c'), Roughness=.8).m

    bm = bmesh.new(); plaque(bm, L, P, .13, .012, EP, n=14); base = objet('base', bm, alu.m)
    kl, kp, ky = 2.72, 1.06, .30
    creuse(base, (kl, kp, .05, EP - .016, 1, 0, ky), (1.26, .74, .05, EP - .006, 1, 0, -.63), (.62, .5, .06, EP - .02, 1, 0, -P / 2 - .22))
    biseau(base, .012)
    bm = bmesh.new(); plaque(bm, 1.245, .725, .045, EP - .02, EP - .0015, 0, -.63); biseau(objet('pave', bm, pave), .003, 2)
    bm = bmesh.new(); plaque(bm, kl - .002, kp - .002, .05, EP - .03, EP - .0145, 0, ky); objet('fond', bm, noir)

    # Clavier : six rangées, la barre d'espace au milieu de la dernière
    bm = bmesh.new(); j = .026; pas = (kp - .03) / 6; y = ky + kp / 2 - .015
    for r in [[1] * 14, [1] * 13 + [1.55], [1.55] + [1] * 13, [1.85] + [1] * 11 + [1.85], [2.4] + [1] * 10 + [2.4], [1, 1, 1, 1.25, 5.4, 1.25, 1, 1, 1, 1]]:
        u = (kl - .03 - j) / sum(r); x = -kl / 2 + .015 + j / 2
        for w in r:
            plaque(bm, w * u - j, pas - j, .024, EP - .02, EP - .001, x + w * u / 2, y - pas / 2, 4); x += w * u
        y -= pas
    biseau(objet('touches', bm, touche), .0035, 2)
    bm = bmesh.new()
    for x in (-1.2, 1.2):
        for y in (-.85, .85): plaque(bm, .3, .07, .034, 0, .02, x, y, 6)
    objet('patins', bm, gomme)

    piv = bpy.data.objects.new('charniere', None); bpy.context.collection.objects.link(piv); piv.location = CHARNIERE
    av = P / 2 + CHARNIERE[1]        # de l'axe au bord avant
    bm = bmesh.new(); plaque(bm, L, av - .035, .13, .004, CAPOT, 0, -(av + .035) / 2, 14); capot = objet('capot', bm, alu.m); biseau(capot, .010)
    bm = bmesh.new(); plaque(bm, L - .035, av - .07, .11, .0015, .02, 0, -(av + .035) / 2, 14); vitre = objet('vitre', bm, verre)
    y1 = -(av - MARGE - .02); y0 = y1 + ECRAN[1]
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('uv'); pts = arrondi(*ECRAN, .045, 6)
    f = bm.faces.new([bm.verts.new((a, b + (y0 + y1) / 2, 0)) for a, b in pts])
    for lo in f.loops: lo[uv].uv = (lo.vert.co.x / ECRAN[0] + .5, (y0 - lo.vert.co.y) / ECRAN[1])
    ec = objet('dalle', bm, dalle, False)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, segments=32, radius1=.05, radius2=.05, depth=2.5, cap_ends=True); axe = objet('axe', bm, gomme)
    axe.rotation_euler = (0, math.pi / 2, 0); axe.location = (0, .012, .0)
    for o in (capot, vitre, ec, axe): o.parent = piv
    piv.rotation_euler.x = -math.radians(angle)
    def coins():
        'haut gauche, haut droit, bas droit, bas gauche de la dalle, dans la scène'
        bpy.context.view_layer.update(); h = ECRAN[0] / 2
        return [piv.matrix_world @ Vector(q) for q in ((-h, y1, 0), (h, y1, 0), (h, y0, 0), (-h, y0, 0))]
    return piv, coins

def cycles(sc, w, h, spp, transparent=False):
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
    for d in pr.devices: d.use = d.type == 'METAL'
    sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'GPU'; cy.samples = spp; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
    cy.sample_clamp_indirect = 8; cy.max_bounces = 8
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    # Lumière brute en 16 bits : trois crans de réserve pour les hautes lumières, racine carrée pour les ombres. La courbe se fait dans finition.py
    sc.render.film_transparent = transparent; sc.view_settings.view_transform = 'Raw'; sc.view_settings.exposure = -3; sc.view_settings.gamma = 2
    r = sc.render.image_settings; r.file_format = 'PNG'; r.color_mode = 'RGBA' if transparent else 'RGB'; r.color_depth = '16'
