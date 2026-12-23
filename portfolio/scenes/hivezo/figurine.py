"""Transforme une pièce du kit en figurine peinte : maillage resculpté, lavis dans les creux, brossage à sec sur les arêtes."""

import bpy, math, mathutils
import os

# Dossiers des modèles : KIT (créatures en facettes) et MODELES (figurines texturées)
KIT = os.environ['KIT'] + '/'
MODELES = os.environ['MODELES'] + '/'
BRUT = {
    'reunion': MODELES + 'figurines/reunion-brut.glb',
    'repas': MODELES + 'figurines/repas-brut.glb',
    'formation': MODELES + 'figurines/formation-brut.glb',
    'heros': MODELES + 'heros/heros-brut.glb',
}


def _importer(f):
    av = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f)
    n = [o for o in bpy.data.objects if o not in av]
    return n


def matiere(nom, luisant=None, coul=None):
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    t = m.node_tree
    N = t.nodes
    L = t.links
    b = N['Principled BSDF']
    a = N.new('ShaderNodeAttribute')
    a.attribute_name = 'Color'
    # grain du pinceau
    x = N.new('ShaderNodeTexCoord')
    n1 = N.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = 9
    n1.inputs['Detail'].default_value = 8
    L.new(x.outputs['Object'], n1.inputs['Vector'])
    hv = N.new('ShaderNodeHueSaturation')
    L.new(a.outputs['Color'], hv.inputs['Color'])
    hv.inputs['Saturation'].default_value = 0.92
    r = N.new('ShaderNodeMapRange')
    r.inputs['From Min'].default_value = 0.3
    r.inputs['From Max'].default_value = 0.7
    r.inputs['To Min'].default_value = 0.6
    r.inputs['To Max'].default_value = 1.3
    L.new(n1.outputs['Fac'], r.inputs['Value'])
    L.new(r.outputs[0], hv.inputs['Value'])
    ao = N.new('ShaderNodeAmbientOcclusion')
    ao.inputs['Distance'].default_value = 0.16
    ao.samples = 8
    p = N.new('ShaderNodeMath')
    p.operation = 'POWER'
    p.inputs[1].default_value = 1.9
    L.new(ao.outputs['AO'], p.inputs[0])
    lav = N.new('ShaderNodeMix')
    lav.data_type = 'RGBA'
    L.new(p.outputs[0], lav.inputs['Factor'])
    lav.inputs[6].default_value = (0.008, 0.006, 0.008, 1)
    L.new(hv.outputs[0], lav.inputs[7])
    g = N.new('ShaderNodeNewGeometry')
    c = N.new('ShaderNodeMapRange')
    c.inputs['From Min'].default_value = 0.52
    c.inputs['From Max'].default_value = 0.62
    L.new(g.outputs['Pointiness'], c.inputs['Value'])
    cl = N.new('ShaderNodeMix')
    cl.data_type = 'RGBA'
    cl.blend_type = 'MIX'
    L.new(hv.outputs[0], cl.inputs[6])
    cl.inputs[7].default_value = (0.95, 0.85, 0.62, 1)
    cl.inputs['Factor'].default_value = 0.42
    bro = N.new('ShaderNodeMix')
    bro.data_type = 'RGBA'
    L.new(c.outputs[0], bro.inputs['Factor'])
    L.new(lav.outputs[2], bro.inputs[6])
    L.new(cl.outputs[2], bro.inputs[7])
    L.new(bro.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.42
    b.inputs['Specular IOR Level'].default_value = 0.45
    n2 = N.new('ShaderNodeTexNoise')
    n2.inputs['Scale'].default_value = 55
    n2.inputs['Detail'].default_value = 6
    L.new(x.outputs['Object'], n2.inputs['Vector'])
    v = N.new('ShaderNodeTexVoronoi')
    v.inputs['Scale'].default_value = 26
    v.feature = 'DISTANCE_TO_EDGE'
    L.new(x.outputs['Object'], v.inputs['Vector'])
    ad = N.new('ShaderNodeMath')
    ad.operation = 'MULTIPLY_ADD'
    L.new(v.outputs[0], ad.inputs[0])
    ad.inputs[1].default_value = 1.2
    L.new(n2.outputs['Fac'], ad.inputs[2])
    bu = N.new('ShaderNodeBump')
    bu.inputs['Strength'].default_value = 0.45
    bu.inputs['Distance'].default_value = 0.02
    L.new(ad.outputs[0], bu.inputs['Height'])
    L.new(bu.outputs[0], b.inputs['Normal'])
    if luisant:
        b.inputs['Emission Strength'].default_value = luisant
        L.new(a.outputs['Color'], b.inputs['Emission Color'])
    return m


def charger(nom, lissage=2, brut=True, rond=0):
    """rend un objet vide parent, pieds à z=0, face vers -Y, hauteur d'origine du kit"""
    f = BRUT.get(nom) if brut else None
    objs = _importer(f or KIT + nom + '.glb')
    ms = [o for o in objs if o.type == 'MESH' and not o.name.startswith('Icosphere')]
    for o in objs:
        if o.type == 'MESH' and o not in ms:
            bpy.data.objects.remove(o)
    objs = [o for o in bpy.data.objects if o in objs]
    if not f:
        for o in list(objs):
            if o.type == 'ARMATURE':
                o.data.pose_position = 'POSE'
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        res = []
        for o in ms:
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
            me.transform(o.matrix_world)
            q = bpy.data.objects.new(nom + '_' + o.name, me)
            bpy.context.collection.objects.link(q)
            res.append(q)
        for o in list(objs):
            bpy.data.objects.remove(o)
        M = {}
        for q in res:
            for i, mt in enumerate(q.data.materials):
                acc = mt.name.startswith('accent')
                k = nom + ('A' if acc else 'P')
                if k not in M:
                    M[k] = matiere(k, luisant=0.6 if acc else None)
                q.data.materials[i] = M[k]
            for p in q.data.polygons:
                p.use_smooth = True
            bpy.context.view_layer.objects.active = q
            if rond:
                from mathutils.bvhtree import BVHTree
                import numpy as np

                me = q.data
                me.calc_loop_triangles()
                bv = BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices for p in me.polygons])
                ca = me.color_attributes[0]
                nc = np.zeros(len(ca.data) * 4, 'f')
                ca.data.foreach_get('color', nc)
                nc = nc.reshape(-1, 4)
                pc = [nc[list(p.loop_indices) if ca.domain == 'CORNER' else list(p.vertices)].mean(0) for p in me.polygons]
                pm = [p.material_index for p in me.polygons]
                if nom in ('important', 'appel', 'medical', 'sortie'):
                    so = q.modifiers.new('so', 'SOLIDIFY')
                    so.thickness = 0.028
                    so.offset = 0
                r = q.modifiers.new('r', 'REMESH')
                r.mode = 'VOXEL'
                r.voxel_size = rond
                r.use_smooth_shade = True
                z = q.modifiers.new('z', 'SMOOTH')
                z.factor = 0.5
                z.iterations = 3
                t = bpy.data.textures.new('b', 'CLOUDS')
                t.noise_scale = 0.05
                t.noise_depth = 3
                d = q.modifiers.new('d', 'DISPLACE')
                d.texture = t
                d.strength = rond * 0.7
                d.mid_level = 0.5
                d.texture_coords = 'GLOBAL'
                bpy.context.view_layer.update()
                dg = bpy.context.evaluated_depsgraph_get()
                neuf = bpy.data.meshes.new_from_object(q.evaluated_get(dg))
                q.modifiers.clear()
                at = neuf.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT')
                res2 = [bv.find_nearest(v.co)[2] for v in neuf.vertices]
                at.data.foreach_set('color', np.array([pc[k] for k in res2], 'f').ravel())
                mats = list(me.materials)
                neuf.materials.clear()
                [neuf.materials.append(x) for x in mats]
                neuf.polygons.foreach_set('material_index', [pm[res2[p.vertices[0]]] for p in neuf.polygons])
                q.data = neuf
                continue
            w = q.modifiers.new('w', 'WELD')
            w.merge_threshold = 0.0005
            bv = q.modifiers.new('b', 'BEVEL')
            bv.width = 0.012
            bv.segments = 2
            bv.limit_method = 'ANGLE'
            bv.angle_limit = 0.5
            bv.harden_normals = False
            s = q.modifiers.new('s', 'SUBSURF')
            s.subdivision_type = 'SIMPLE'
            s.levels = s.render_levels = lissage
            t = bpy.data.textures.new('b', 'CLOUDS')
            t.noise_scale = 0.13
            t.noise_depth = 4
            d = q.modifiers.new('d', 'DISPLACE')
            d.texture = t
            d.strength = 0.035
            d.mid_level = 0.5
            d.texture_coords = 'GLOBAL'
            sm = q.modifiers.new('l', 'CORRECTIVE_SMOOTH')
            sm.iterations = 4
            sm.use_only_smooth = True
            sm.factor = 0.4
        ms = res
    if f:
        for o in ms:
            for mt in o.data.materials:
                B = mt.node_tree.nodes.get('Principled BSDF')
                if B and B.inputs['Roughness'].is_linked:
                    k = B.inputs['Roughness'].links[0].from_socket
                    a = mt.node_tree.nodes.new('ShaderNodeMath')
                    a.operation = 'MULTIPLY_ADD'
                    a.inputs[1].default_value = 0.7
                    a.inputs[2].default_value = 0.30
                    mt.node_tree.links.new(k, a.inputs[0])
                    mt.node_tree.links.new(a.outputs[0], B.inputs['Roughness'])
    e = bpy.data.objects.new(nom, None)
    bpy.context.collection.objects.link(e)
    for o in [q for q in ms] if not f else [o for o in objs if o.parent is None]:
        o.parent = e
    return e, ms
