# Une moquette à poils longs : un maillage de brins, coloré par une fonction (x, y) -> couleurs linéaires.
import bpy
import numpy as np
from math import pi
import objets as O


def moquette(n, zone, teinter, sol=0, long=1):
    g = np.random.default_rng(7)
    x0, x1, y0, y1 = zone
    x, y = g.uniform(x0, x1, n), y1 - g.uniform(0, 1, n) * (y1 - y0)
    col = teinter(x, y) * g.uniform(.62, 1.18, (n, 1))
    h, a = g.uniform(.10, .19, n) * long, g.uniform(0, 2 * pi, n)
    vague = np.stack([np.sin(x * 2.1 + y * 1.3) + .6 * np.sin(y * 3.7), np.cos(y * 1.9 - x * 1.1) + .6 * np.sin(x * 4.1)], 1) * .045
    pen = np.stack([np.cos(a), np.sin(a)], 1) * g.uniform(.01, .09, (n, 1)) + vague
    cote = np.stack([-np.sin(a), np.cos(a)], 1) * g.uniform(.005, .009, (n, 1))
    V = np.zeros((n, 7, 3), np.float32)
    for k, (f, l) in enumerate(((0, 1), (.4, 1), (.78, .8))):
        for s, e in ((0, -1), (1, 1)):
            V[:, 2 * k + s, :2] = np.stack([x, y], 1) + pen * f ** 1.8 + cote * l * e
            V[:, 2 * k + s, 2] = h * f * (1 - .12 * f)
    V[:, 6, :2], V[:, 6, 2] = np.stack([x, y], 1) + pen, h * .88
    V[..., 2] += sol
    q = np.array([0, 1, 3, 2, 2, 3, 5, 4, 4, 5, 6])
    m = bpy.data.meshes.new('poils')
    m.vertices.add(n * 7)
    m.vertices.foreach_set('co', V.ravel())
    m.loops.add(n * 11)
    m.loops.foreach_set('vertex_index', (np.arange(n)[:, None] * 7 + q).ravel().astype(np.int32))
    m.polygons.add(n * 3)
    m.polygons.foreach_set('loop_start', (np.arange(n)[:, None] * 11 + np.array([0, 4, 8])).ravel().astype(np.int32))
    m.update(calc_edges=True)
    k = np.ones((n, 7, 4), np.float32)
    k[..., :3] = np.clip(col, 0, 1)[:, None] * np.array([.45, .45, .9, .9, 1.15, 1.15, 1.25])[None, :, None]
    m.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', k.ravel())
    mo, t, p = O.arbre('moquette')
    v = t.nodes.new('ShaderNodeVertexColor')
    v.layer_name = 'Col'
    t.links.new(v.outputs[0], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = .55
    p.inputs['Sheen Weight'].default_value = .25
    o = bpy.data.objects.new('poils', m)
    bpy.context.collection.objects.link(o)
    m.materials.append(mo)
    return o
