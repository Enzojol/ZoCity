"""Transforme une scène Blender en bas-relief de plâtre blanc et rend ses trois passes maîtresses.

Sur un fichier :  Blender -b monde.blend -P platre.py -- <dossier de sortie> [reglages.json] [apercu]
Dans un script :  import platre; platre.convertir(**reglages); platre.rendre(sortie, apercu=True)

Les longueurs des réglages sont en pixels d'une image de 1080 de haut, mesurés à la distance du sujet :
un même réglage donne le même aspect dans une chambre ou dans une ville.
Un motif (`exclure`, `epaissir`…) se compare au nom de l'objet, de sa collection ou d'un de ses matériaux, avec * et ?.
"""
import fnmatch, json, math, os, sys
import bpy
import numpy as np
from mathutils import Matrix, Vector

L, H = 1920, 1080
VERS_LUMIERE = Vector((-.55, .62, .56)).normalized()   # repère de la caméra : la même lumière pour tous les mondes

REGLAGES = dict(
    exclure=[],          # motifs à retirer de l'image (volets de lumière, dôme de ciel, brume modelée, nom peint)
    garder=[],           # motifs à garder malgré le tri automatique (hors champ, volumes, objets cachés à la caméra)
    epaissir={},         # motif -> épaisseur en pixels, pour les objets sans épaisseur (feuilles, voiles, papier)
    sans_ombre=[],       # motifs qui laissent passer la lumière (plafond, murs entre la fenêtre et le sujet)
    imprime=1.6,         # hauteur du gaufrage tiré des couleurs peintes, en pixels ; 0 pour l'ignorer
    imprimes={},         # motif de matériau -> hauteur ; négatif pour creuser
    relief=1.0,          # part gardée des reliefs d'origine (bosses et normales) ; 0 pour repartir de la forme seule
    verre='plein',       # 'plein' : le verre devient du plâtre ; 'retire' : on voit ce qu'il contient
    verres={},           # motif de matériau -> 'plein' ou 'retire'
    creux={},            # motif de matériau -> teinte (.4 à .8) : l'ombre d'un creux trop petit pour être modelé, comme une fenêtre
    arete=1.3,           # rayon des arêtes adoucies, en pixels
    grain=.10,           # hauteur du grain, en pixels
    chair=.12,           # diffusion sous la surface ; 0 pour l'enlever
    fond='auto',         # 'auto' : une dalle derrière le sujet si le ciel est vide ; 'jamais' ; ou une distance
    recul=1.0,           # écart entre le sujet et la dalle de fond, en part de la profondeur du sujet x 10 %
    cadre=None,          # (échelle, x, y) : l'image d'origine réduite, son centre posé en x, y (0 à 1, y vers le bas)
    soleil=3.95, angle=11.0, ciel=.17, rebond=.40,
    pose='auto',         # ramène le blanc à la même valeur dans tous les mondes ; un nombre pour l'imposer
    echantillons=192,
)
R = dict(REGLAGES)
U = 1.0                  # taille d'un pixel au sujet, en unités de la scène


def suit(o, motifs):
    noms = [o.name, *(c.name for c in getattr(o, 'users_collection', ())), *(s.material.name for s in getattr(o, 'material_slots', ()) if s.material)]
    return next((m for m in motifs if any(fnmatch.fnmatchcase(n, m) for n in noms)), None)


# ─── Caméra ──────────────────────────────────────────────────────────────────

def recadrer(cam, echelle, x, y):
    """Refait dans l'objectif ce qu'un montage a fait à l'image : réduction et déplacement."""
    d = cam.data; r = bpy.context.scene.render
    fac = {'HORIZONTAL': r.resolution_x, 'VERTICAL': r.resolution_y}.get(d.sensor_fit, max(r.resolution_x, r.resolution_y))
    if d.type == 'ORTHO': d.ortho_scale /= echelle
    else: d.lens *= echelle
    d.shift_x = d.shift_x * echelle - (x - .5) * r.resolution_x / fac
    d.shift_y = d.shift_y * echelle + (y - .5) * r.resolution_y / fac


def rayons(cam, nx=96, ny=54):
    """Origines et directions des rayons d'une grille de l'image."""
    sc = bpy.context.scene; h, b, _, g = cam.data.view_frame(scene=sc)
    M = cam.matrix_world; q = M.to_quaternion()
    for j in range(ny):
        for i in range(nx):
            u, v = (i + .5) / nx, (j + .5) / ny
            p = g + (h - g) * u + (b - h) * v          # coin haut gauche, vers la droite, vers le bas
            if cam.data.type == 'ORTHO': yield M @ Vector((p.x, p.y, 0)), q @ Vector((0, 0, -1))
            else: yield M.translation, (q @ p).normalized()


def sonder(cam):
    """Distances (selon l'axe) de ce que voit la caméra. Les rayons perdus comptent pour du ciel."""
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    axe = cam.matrix_world.to_quaternion() @ Vector((0, 0, -1)); o0 = cam.matrix_world.translation
    touches, vide = [], 0
    for o, d in rayons(cam):
        ok, p, n, _, ob, _ = bpy.context.scene.ray_cast(dg, o, d)
        if ok: touches.append(((p - o0).dot(axe), p.copy(), n.copy(), ob.name))
        else: vide += 1
    return touches, vide / (len(touches) + vide), dg


def dans_le_champ(o, cam):
    """Faux si la boîte de l'objet est tout entière d'un même côté hors de l'image."""
    from bpy_extras.object_utils import world_to_camera_view
    c = [world_to_camera_view(bpy.context.scene, cam, o.matrix_world @ Vector(b)) for b in o.bound_box]
    if all(p.z < 0 for p in c): return False
    if any(p.z < 0 for p in c): return True
    return not (all(p.x < -.05 for p in c) or all(p.x > 1.05 for p in c) or all(p.y < -.05 for p in c) or all(p.y > 1.05 for p in c))


# ─── Matière ─────────────────────────────────────────────────────────────────

SURFACES = {'BSDF_PRINCIPLED', 'BSDF_DIFFUSE', 'EMISSION', 'BSDF_GLOSSY', 'BSDF_TOON', 'BSDF_SHEEN', 'BSDF_ANISOTROPIC', 'SUBSURFACE_SCATTERING'}
VERRES = {'BSDF_GLASS', 'BSDF_REFRACTION', 'BSDF_TRANSPARENT', 'BSDF_TRANSLUCENT'}


def amont(n):
    """Les nœuds qui alimentent n, du plus proche au plus lointain."""
    vus, file = [], [n]
    while file:
        a = file.pop(0)
        for e in a.inputs:
            for l in e.links:
                if l.from_node not in vus: vus.append(l.from_node); file.append(l.from_node)
    return vus


def source(n, *noms):
    for k in noms:
        e = n.inputs.get(k) if n else None
        if e and e.is_linked: return e.links[0].from_socket
    return None


def valeur(n, nom, defaut=0.0):
    e = n.inputs.get(nom) if n else None
    return e.default_value if e and not e.is_linked else (1.0 if e else defaut)


def lire_materiau(m):
    """Ce que la matière d'origine a d'utile : sa nature, sa couleur peinte, sa découpe, son relief."""
    nt = m.node_tree; s = nt.get_output_node('CYCLES') if nt else None
    if not s: return dict(genre='plein')
    if not s.inputs['Surface'].is_linked:
        return dict(genre='volume' if s.inputs['Volume'].is_linked else 'plein')
    n = amont(s); surf = [a for a in n if a.type in SURFACES]; verre = [a for a in n if a.type in VERRES]
    p = next((a for a in surf if a.type == 'BSDF_PRINCIPLED'), surf[0] if surf else None)
    decoupe, creuse = source(p, 'Alpha'), False      # creuse : la découpe dit où c'est vide, pas où c'est plein
    if not decoupe and any(a.type == 'BSDF_TRANSPARENT' for a in verre) and surf:
        for x in (a for a in n if a.type == 'MIX_SHADER' and a.inputs[0].is_linked):
            cotes = [e.links[0].from_node.type if e.is_linked else '' for e in x.inputs[1:3]]
            if 'BSDF_TRANSPARENT' in cotes: decoupe = x.inputs[0].links[0].from_socket; creuse = cotes[0] != 'BSDF_TRANSPARENT'; break
    vitreux = (not surf and verre) or (p and p.type == 'BSDF_PRINCIPLED' and (valeur(p, 'Transmission Weight') > .3 or (not decoupe and valeur(p, 'Alpha', 1) < .9)))
    emis = p and valeur(p, 'Emission Strength') > 0
    couleur = source(p, 'Base Color', 'Color') or (source(p, 'Emission Color') if emis else None)
    return dict(genre='verre' if vitreux else 'plein', couleur=couleur, decoupe=decoupe, creuse=creuse, normale=source(p, 'Normal'))


def en_platre(m, defaut=False):
    if not m.node_tree: m.use_nodes = True
    f = {} if defaut else lire_materiau(m); nt = m.node_tree
    s = nt.get_output_node('CYCLES') or nt.nodes.new('ShaderNodeOutputMaterial')
    neuf, lien = nt.nodes.new, nt.links.new
    for l in list(s.inputs['Surface'].links) + list(s.inputs['Volume'].links): nt.links.remove(l)
    choix = next((v for k, v in R['verres'].items() if fnmatch.fnmatchcase(m.name, k)), R['verre'])
    if f.get('genre') == 'volume' or (f.get('genre') == 'verre' and choix == 'retire'):
        lien(neuf('ShaderNodeBsdfTransparent').outputs[0], s.inputs['Surface']); return f['genre']
    b = neuf('ShaderNodeBsdfPrincipled')
    a = .82 * next((v for k, v in R['creux'].items() if fnmatch.fnmatchcase(m.name, k)), 1)
    b.inputs['Base Color'].default_value = (a, a, a, 1)
    b.inputs['Roughness'].default_value = .85
    b.inputs['Specular IOR Level'].default_value = .18
    if R['chair']:
        b.inputs['Subsurface Weight'].default_value = R['chair']
        b.inputs['Subsurface Radius'].default_value = (1, 1, 1); b.inputs['Subsurface Scale'].default_value = 3 * U
    geo = neuf('ShaderNodeNewGeometry')

    def op(quoi, a, c=None, k=None, s=0):
        v = neuf('ShaderNodeVectorMath'); v.operation = quoi; lien(a, v.inputs[0])
        if c: lien(c, v.inputs[1])
        if k is not None: v.inputs[3].default_value = k
        return v.outputs[s]
    # Arêtes adoucies : un plâtre moulé n'a pas d'angle vif, et c'est l'arête qui accroche la lumière.
    # Sur une feuille plus mince que le rayon, le nœud mélange les deux faces et rend gris : au-delà de 45° on garde la vraie normale.
    n = None
    if R['arete']:
        v = neuf('ShaderNodeBevel'); v.samples = 6; v.inputs['Radius'].default_value = R['arete'] * U; v = v.outputs[0]
        d, x = neuf('ShaderNodeMapRange'), neuf('ShaderNodeMix'); x.data_type = 'VECTOR'
        lien(op('DOT_PRODUCT', v, geo.outputs['Normal'], s=1), d.inputs[0]); d.inputs[1].default_value, d.inputs[2].default_value = .60, .72
        lien(d.outputs[0], x.inputs[0]); lien(geo.outputs['Normal'], x.inputs[4]); lien(v, x.inputs[5]); n = x.outputs[1]
    if f.get('normale') and R['relief']:
        ecart = op('SCALE', op('SUBTRACT', f['normale'], geo.outputs['Normal']), k=R['relief'])
        n = op('NORMALIZE', op('ADD', n or geo.outputs['Normal'], ecart))

    def bosse(hauteur, taille, inverse=False):
        nonlocal n
        q = neuf('ShaderNodeBump'); q.inputs['Strength'].default_value = 1; q.inputs['Distance'].default_value = taille * U; q.invert = inverse
        lien(hauteur, q.inputs['Height'])
        if n: lien(n, q.inputs['Normal'])
        n = q.outputs[0]
    k = next((v for q, v in R['imprimes'].items() if fnmatch.fnmatchcase(m.name, q)), R['imprime'])
    if f.get('couleur') and k:
        g = neuf('ShaderNodeRGBToBW'); lien(f['couleur'], g.inputs[0]); bosse(g.outputs[0], abs(k), k < 0)
    if R['grain']:
        t, c = neuf('ShaderNodeTexNoise'), neuf('ShaderNodeNewGeometry')
        t.inputs['Scale'].default_value = 1 / (7 * U); t.inputs['Detail'].default_value = 4; t.inputs['Roughness'].default_value = .6
        lien(c.outputs['Position'], t.inputs['Vector']); bosse(t.outputs[0], R['grain'] * 4)
    if n: lien(n, b.inputs['Normal'])
    fin = b.outputs[0]
    if f.get('decoupe'):
        x, vide = neuf('ShaderNodeMixShader'), neuf('ShaderNodeBsdfTransparent').outputs[0]
        lien(f['decoupe'], x.inputs[0]); lien(fin if f['creuse'] else vide, x.inputs[1]); lien(vide if f['creuse'] else fin, x.inputs[2])
        fin = x.outputs[0]
    lien(fin, s.inputs['Surface']); return f.get('genre', 'plein')


# ─── Conversion ──────────────────────────────────────────────────────────────

def convertir(**reglages):
    global U
    inconnus = set(reglages) - set(REGLAGES)
    if inconnus: raise SystemExit(f'Réglages inconnus : {inconnus}')
    R.update(reglages); sc = bpy.context.scene; cam = sc.camera; r = sc.render
    r.engine = 'CYCLES'
    if abs(r.resolution_x / r.resolution_y - L / H) > .002: print(f'ATTENTION format d’origine {r.resolution_x}x{r.resolution_y}, le décor est en 16:9')
    r.resolution_x, r.resolution_y, r.resolution_percentage, r.use_border = L, H, 100, False
    r.pixel_aspect_x = r.pixel_aspect_y = 1
    cam.data.dof.use_dof = False; r.use_motion_blur = False
    if R['cadre']: recadrer(cam, *R['cadre'])
    bpy.context.view_layer.update()

    for l in bpy.data.lights: l.energy = 0
    cadavres = []
    for o in bpy.data.objects:
        if suit(o, R['garder']): o.hide_render = False; continue
        if o.type == 'LIGHT': o.hide_render = True; continue
        if o.hide_render: continue
        fr = lire_materiau(o.material_slots[0].material)['genre'] if o.type == 'MESH' and o.material_slots and o.material_slots[0].material else ''
        motif = 'exclu' if suit(o, R['exclure']) else 'caché à la caméra' if not o.visible_camera else 'volume' if o.type == 'VOLUME' or fr == 'volume' else ''
        if not motif and o.type == 'MESH' and o.name in sc.objects and len(o.data.vertices) and not dans_le_champ(o, cam): motif = 'hors champ'
        if motif: o.hide_render = o.hide_viewport = True; cadavres.append(f'{o.name} ({motif})')
    if cadavres: print('Retirés :', ', '.join(cadavres[:40]), '…' if len(cadavres) > 40 else '')

    touches, vide, dg = sonder(cam)
    if not touches: raise SystemExit('La caméra ne voit rien')
    z = np.array([t[0] for t in touches]); pres, milieu, loin = np.percentile(z, [.3, 50, 99.7])
    vf = cam.data.view_frame(scene=sc); haut = (vf[0] - vf[1]).length
    U = haut / H * (1 if cam.data.type == 'ORTHO' else milieu / -vf[0].z)
    print(f'Sujet : de {pres:.2f} à {loin:.2f}, milieu {milieu:.2f}, un pixel = {U:.5f}, ciel vide {vide:.0%}')

    vus = {}
    for m in bpy.data.materials:
        if m.users: g = en_platre(m); vus[g] = vus.get(g, 0) + 1
    nu = bpy.data.materials.new('platre'); en_platre(nu, True)
    for o in bpy.data.objects:
        if o.type not in ('MESH', 'CURVE', 'FONT', 'SURFACE', 'META'): continue
        if not o.data.materials: o.data.materials.append(nu)
        k = suit(o, R['epaissir'])
        if k: d = o.modifiers.new('epaisseur', 'SOLIDIFY'); d.thickness = R['epaissir'][k] * U; d.offset = 0
        if suit(o, R['sans_ombre']): o.visible_shadow = False
    print('Matières :', vus)

    # La dalle de fond : le ciel devient le mur dont le monde sort
    q = cam.matrix_world.to_quaternion(); axe = q @ Vector((0, 0, -1)); fin = loin
    if R['fond'] != 'jamais' and (R['fond'] != 'auto' or vide > .002):
        fin = R['fond'] if isinstance(R['fond'], (int, float)) else loin + (loin - pres) * .1 * R['recul']
        me = bpy.data.meshes.new('fond'); c = haut * (1 if cam.data.type == 'ORTHO' else fin / -vf[0].z) * 6
        me.from_pydata([(-c, -c, -fin), (c, -c, -fin), (c, c, -fin), (-c, c, -fin)], [], [(0, 1, 2, 3)]); me.materials.append(nu)
        o = bpy.data.objects.new('fond', me); o.matrix_world = cam.matrix_world.normalized(); sc.collection.objects.link(o)
    sc['platre_profondeur'] = (float(pres), float(fin))

    # Ce qui bouche la lumière : à relire si l'image sort grise
    v = (q @ VERS_LUMIERE).normalized(); gene = {}
    for _, p, n, nom in touches[::3]:
        if n.dot(v) < .1: continue
        ok, p2, _, _, ob, _ = sc.ray_cast(dg, p + n * U * 2, v)
        if ok and ob.visible_shadow and (p2 - p).length > (loin - pres) * .15: gene[ob.name] = gene.get(ob.name, 0) + 1
    for nom, k in sorted(gene.items(), key=lambda a: -a[1])[:5]:
        if k * 3 / len(touches) > .08: print(f'Bouche la lumière : {nom} ({k * 3 / len(touches):.0%} de l’image), voir sans_ombre')
    lumiere(q)


def pastille(x, y, rayon, hauteur=5, bombe=.5):
    """Un astre en très bas relief posé sur la dalle de fond. Position et tailles en pixels du décor 1920 x 1080. À appeler après convertir."""
    sc = bpy.context.scene; cam = sc.camera; vf = cam.data.view_frame(scene=sc); fin = sc['platre_profondeur'][1]
    k = 1 if cam.data.type == 'ORTHO' else fin / -vf[0].z; g, d, b = vf[3], vf[0], vf[2]
    px = (vf[0] - vf[1]).length * k / H
    c = Vector((g.x + (d.x - g.x) * x / L, g.y + (b.y - g.y) * y / H, 0)) * k; c.z = -fin
    pas = [(1.0, 0.0), (.997, .30), (.985, .55), (.96, .62)] + [(r, .62 + .38 * bombe * (1 - r * r)) for r in np.linspace(.92, 0.02, 14)]
    n = 256; V = [(c.x + rayon * px * r * math.cos(a), c.y + rayon * px * r * math.sin(a), c.z + hauteur * px * h) for r, h in pas for a in np.linspace(0, 2 * math.pi, n, False)]
    F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(pas) - 1) for i in range(n)] + [tuple((len(pas) - 1) * n + i for i in range(n))]
    me = bpy.data.meshes.new('pastille'); me.from_pydata(V, [], F); me.materials.append(bpy.data.objects['fond'].data.materials[0])
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    o = bpy.data.objects.new('pastille', me); o.matrix_world = cam.matrix_world.normalized(); sc.collection.objects.link(o); return o


def lumiere(q):
    """Fenêtre large en haut à gauche, ciel doux plus clair de ce côté. Tout est tourné avec la caméra."""
    sc = bpy.context.scene
    l = bpy.data.lights.new('fenetre', 'SUN'); l.energy = R['soleil']; l.angle = math.radians(R['angle'])
    o = bpy.data.objects.new('fenetre', l); sc.collection.objects.link(o)
    v = q @ VERS_LUMIERE; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = v.to_track_quat('Z', 'Y')
    # Le rebond du sol et du mur d'en face : sans lui les faces à l'ombre sont grises et plates
    l = bpy.data.lights.new('rebond', 'SUN'); l.energy = R['rebond']; l.angle = math.radians(100)
    o = bpy.data.objects.new('rebond', l); sc.collection.objects.link(o)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (q @ Vector((.55, -.35, .75))).to_track_quat('Z', 'Y')
    w = bpy.data.worlds.new('ciel'); w.use_nodes = True; sc.world = w; nt = w.node_tree; f = nt.nodes['Background']
    tc, dot, rampe = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeVectorMath'), nt.nodes.new('ShaderNodeMapRange')
    dot.operation = 'DOT_PRODUCT'; dot.inputs[1].default_value = v
    nt.links.new(tc.outputs['Generated'], dot.inputs[0]); nt.links.new(dot.outputs['Value'], rampe.inputs[0])
    for i, x in enumerate((-1, 1, .35, 1.25)): rampe.inputs[i + 1].default_value = x
    nt.links.new(rampe.outputs[0], f.inputs['Color']); f.inputs['Strength'].default_value = R['ciel']


# ─── Rendu ───────────────────────────────────────────────────────────────────

def tirage(x):
    """Du linéaire à l'image : la même courbe pour tous les mondes, sans blanc bouché. Doit rester égale à relief.tirage."""
    x = np.maximum(x, 0); e = .55
    x = np.where(x < e, x, e + (1 - e) * (1 - np.exp(-np.maximum(x - e, 0) / (1 - e))))
    return np.where(x <= .0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)


def poser_blanc(x, pose):
    """Le même blanc partout : une chambre close renvoie bien plus de lumière qu'une ville sous le ciel."""
    k = float(np.clip(.827 / max(np.percentile(x, 75), 1e-3), .62, 1.35)) if pose == 'auto' else float(pose)
    print(f'Pose : x {k:.2f}' + (', en butée : la lumière est bouchée, ou presque rien ne la reçoit' if k in (.62, 1.35) else '')); return x * k


def carte_graphique():
    p = bpy.context.preferences.addons['cycles'].preferences
    for t in ('METAL', 'OPTIX', 'CUDA'):
        try: p.compute_device_type = t
        except TypeError: continue
        p.get_devices()
        for d in p.devices: d.use = d.type != 'CPU'
        bpy.context.scene.cycles.device = 'GPU'; return


def ecrire(chemin, a, bits):
    import OpenImageIO as oiio
    a = a if a.ndim == 3 else a[..., None]; t, k = (np.uint16, 65535) if bits == 16 else (np.uint8, 255)
    im = oiio.ImageOutput.create(chemin); im.open(chemin, oiio.ImageSpec(a.shape[1], a.shape[0], a.shape[2], 'uint16' if bits == 16 else 'uint8'))
    im.write_image(np.ascontiguousarray(np.clip(a * k + .5, 0, k).astype(t))); im.close()


def rendre(sortie, apercu=False):
    import OpenImageIO as oiio
    sc = bpy.context.scene; r = sc.render; vl = bpy.context.view_layer; cam = sc.camera; os.makedirs(sortie, exist_ok=True)
    for v in sc.view_layers: v.use = v == vl
    vl.material_override = None; vl.use_pass_normal = vl.use_pass_mist = vl.use_pass_combined = True
    m = sc.world.mist_settings; pres, loin = sc['platre_profondeur']
    m.start, m.depth, m.falloff = pres * .995, loin - pres * .995, 'LINEAR'
    c = sc.cycles; c.samples = 40 if apercu else R['echantillons']; c.use_adaptive_sampling = True; c.adaptive_threshold = .02 if apercu else .008
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    c.max_bounces, c.diffuse_bounces, c.transparent_max_bounces = 6, 4, 16; c.use_light_tree = False; c.film_exposure = 1
    r.resolution_percentage = 50 if apercu else 100
    r.use_compositing = r.use_sequencer = False; r.film_transparent = False; r.use_persistent_data = False
    carte_graphique()
    i = r.image_settings
    try: i.media_type = 'MULTI_LAYER_IMAGE'
    except AttributeError: pass
    i.file_format = 'OPEN_EXR_MULTILAYER'; i.color_depth = '32'; r.filepath = f'{sortie}/passes.exr'
    bpy.ops.render.render(write_still=True)

    passes, n = {}, 0
    f = oiio.ImageInput.open(r.filepath)
    while f.seek_subimage(n, 0):
        sp = f.spec(); a = f.read_image(n, 0, 0, sp.nchannels, 'float').reshape(sp.height, sp.width, -1)
        for k, nom in enumerate(sp.channelnames): passes[nom if '.' in nom else f'{sp.getattribute("name")}.{nom}'] = a[..., k]
        n += 1
    f.close()
    prendre = lambda *fins: next(v for q in fins for k, v in passes.items() if k.endswith(q))
    platre = tirage(poser_blanc(prendre('Combined.G'), R['pose']))
    N = np.stack([prendre(f'Normal.{a}') for a in 'XYZ'], -1); C = np.array(cam.matrix_world.to_3x3().normalized())
    N = N @ C; long = np.linalg.norm(N, axis=-1, keepdims=True); N = np.where(long > .2, N / np.maximum(long, 1e-6), [0, 0, 1])
    # Une facette vue de dos par le lissage pointerait vers le fond : on la ramène de profil
    N[..., 2] = np.maximum(N[..., 2], .02); N /= np.linalg.norm(N, axis=-1, keepdims=True)
    P = 1 - prendre('Mist.Z', 'Mist.V', 'Mist.X')
    ecrire(f'{sortie}/platre.png', platre, 8 if apercu else 16); ecrire(f'{sortie}/normale.png', N * .5 + .5, 8 if apercu else 16); ecrire(f'{sortie}/profondeur.png', P, 16)
    os.remove(r.filepath)
    print('Plâtre, centiles 1 5 25 50 75 95 99 :', np.percentile(platre, [1, 5, 25, 50, 75, 95, 99]).round(3))


if __name__ == '__main__':
    sortie, *plus = sys.argv[sys.argv.index('--') + 1:]
    reglages = next((json.load(open(p)) for p in plus if p.endswith('.json')), {})
    convertir(**reglages); rendre(sortie, 'apercu' in plus)
