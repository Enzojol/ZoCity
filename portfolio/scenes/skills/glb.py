# Écrit objets/skills.glb et ses textures cuites (couleur × lumière occultée).
# Blender -b -P glb.py -- <decalques.png> <cadres.json> <skills.glb> <préfixe des textures .png>
import bpy, sys, os, struct, json
import numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import objets as O

DEC, CADRES, GLB, PRE = sys.argv[sys.argv.index('--') + 1:][:4]
C, SC = bpy.context, bpy.context.scene
O.tout(DEC, CADRES)
SC.render.engine = 'CYCLES'
SC.cycles.samples = 64
p = C.preferences.addons['cycles'].preferences
p.compute_device_type = 'METAL'
p.get_devices()
for d in p.devices:
    d.use = True
SC.cycles.device = 'GPU'
SC.world = bpy.data.worlds.new('w')
SC.world.light_settings.distance = 1.1
SC.render.bake.margin = 6

FAMILLES = {'console': (['console', 'trappe', 'bouton-marche', 'bouton-ejecter', 'voyant'], 1024), 'tele': (['tele', 'dalle', 'antenne'], 1024),
            'petits': (['cartouche', 'cartouche-etiquette', 'cartouche-dos', 'cartouche-contacts', 'adaptateur', 'adaptateur-etiquette', 'adaptateur-contacts', 'adaptateur-voyant', 'manette', 'bouton-oui', 'bouton-non'], 1024)}
PARENTS = {'trappe': 'console', 'bouton-marche': 'console', 'bouton-ejecter': 'console', 'voyant': 'console', 'dalle': 'tele', 'antenne': 'tele', 'bouton-oui': 'manette', 'bouton-non': 'manette'}
F = O.fondre([n for L, _ in FAMILLES.values() for n in L])


def choisir(L):
    bpy.ops.object.select_all(action='DESELECT')
    for o in L:
        o.select_set(True)
    C.view_layer.objects.active = L[0]


def groupe(n):
    return n.split('-')[0] if n.split('-')[0] in ('cartouche', 'adaptateur') else 'manette' if n in ('manette', 'bouton-oui', 'bouton-non') else n


# ---------- Cuisson ----------
for fam, (noeuds, cote) in FAMILLES.items():
    L = [o for (n, m), o in F.items() if n in noeuds]
    cuits = [o for o in L if o['mat'] == 'cuit']
    for o in cuits:
        o.data.uv_layers.new(name='cuit').active = True
    choisir(cuits)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.1, island_margin=.004, area_weight=.2)
    bpy.ops.object.mode_set(mode='OBJECT')
    im = {k: bpy.data.images.new(f'{fam}-{k}', cote, cote, float_buffer=True) for k in ('ao', 'col')}
    t = O.MATS['cuit'].node_tree
    cible = t.nodes.get('cible') or t.nodes.new('ShaderNodeTexImage')
    cible.name = 'cible'
    t.nodes.active = cible
    for g in dict.fromkeys(groupe(n) if fam == 'petits' else fam for n in noeuds):
        ici = [o for (n, m), o in F.items() if n in noeuds and (fam != 'petits' or groupe(n) == g)]
        for o in F.values():
            o.hide_render = o not in ici or o['mat'] in ('imprime', 'etiquette')
        C.view_layer.update()
        tr = [o for o in ici if o['mat'] == 'cuit']
        SC.render.bake.use_clear = False
        cible.image = im['ao']
        choisir(tr)
        bpy.ops.object.bake(type='AO')
        cible.image = im['col']
        SC.cycles.samples = 16
        bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'})
        SC.cycles.samples = 64
        for o in ici:  # métal et petites pièces : lumière occultée par sommet
            if o['mat'] in ('uni', 'metal'):
                a = o.data.color_attributes.new('AO', 'FLOAT_COLOR', 'POINT')
                o.data.color_attributes.active_color = a
                choisir([o])
                bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
                n = len(o.data.vertices)
                ao, col = np.empty(n * 4), np.empty(n * 4)
                o.data.color_attributes['AO'].data.foreach_get('color', ao)
                o.data.color_attributes['Col'].data.foreach_get('color', col)
                col = col.reshape(-1, 4)
                occ = np.clip(ao.reshape(-1, 4)[:, :1], 0, 1)
                col[:, :3] = col[:, :3] ** (1 + .25 * (1 - occ)) * (.25 + .75 * occ)
                o.data.color_attributes['Col'].data.foreach_set('color', col.ravel())
    px = {}
    for k, i in im.items():
        a = np.empty(cote * cote * 4, np.float32)
        i.pixels.foreach_get(a)
        px[k] = a.reshape(cote, cote, 4)[::-1, :, :3]
    occ = np.clip(px['ao'].mean(2, keepdims=True), 0, 1)
    c = np.clip(px['col'] ** (1 + .25 * (1 - occ)) * (.18 + .82 * occ), 0, 1)
    s = np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055)
    np.save(f'{PRE}-{fam}.npy', (s * 255 + .5).astype(np.uint8))

# ---------- Écriture du GLB : positions en entiers courts, normales en octets, UV sur 16 bits ----------
PAS = 1 / 8192
binaire, vues, acc, meshes, noeuds, rang = bytearray(), [], [], [], [], {}
MAT = ['cuit-console', 'cuit-tele', 'cuit-petits', 'uni', 'metal', 'imprime', 'etiquette', 'dalle', 'voyant']


def acces(a, typ, comp, norm=False, pas=None, cible=34962, bornes=None):
    while len(binaire) % 4:
        binaire.append(0)
    vues.append({'buffer': 0, 'byteOffset': len(binaire), 'byteLength': a.nbytes, 'target': cible, **({'byteStride': pas} if pas else {})})
    binaire.extend(a.tobytes())
    acc.append({'bufferView': len(vues) - 1, 'componentType': comp, 'count': len(a), 'type': typ, **({'normalized': True} if norm else {}), **({'min': bornes[0], 'max': bornes[1]} if bornes else {})})
    return len(acc) - 1


yup = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1)
total = [0, 0]
for fam, (noms, _) in FAMILLES.items():
    for n in noms:
        prim, org = [], np.array(O.ORIGINE[n])
        par = PARENTS.get(n)
        for (nn, m), o in F.items():
            if nn != n:
                continue
            me = o.data
            me.calc_loop_triangles()
            nl = len(me.loops)
            vi, no, tri = np.empty(nl, int), np.empty(nl * 3), np.empty(len(me.loop_triangles) * 3, int)
            me.loops.foreach_get('vertex_index', vi)
            me.corner_normals.foreach_get('vector', no)
            me.loop_triangles.foreach_get('loops', tri)
            co, col = np.empty(len(me.vertices) * 3), np.empty(len(me.vertices) * 4)
            me.vertices.foreach_get('co', co)
            me.color_attributes['Col'].data.foreach_get('color', col)
            p = np.round(yup(co.reshape(-1, 3)[vi] - org) / PAS).astype(np.int16)
            nr = np.round(yup(no.reshape(-1, 3)) * 127).astype(np.int8)
            k = np.round(np.clip(col.reshape(-1, 4)[vi], 0, 1) * 255).astype(np.uint8)
            t = np.zeros((nl, 2), np.uint16)
            avec = {'cuit': 'cuit', 'imprime': 'uv', 'etiquette': 'uv', 'dalle': 'uv'}.get(m)
            if avec:
                f = np.empty(nl * 2)
                me.uv_layers[avec].data.foreach_get('uv', f)
                f = f.reshape(-1, 2)
                f[:, 1] = 1 - f[:, 1]
                t = np.round(np.clip(f, 0, 1) * 65535).astype(np.uint16)
            if m not in ('uni', 'metal'):
                k[:] = 255
            _, un, inv = np.unique(np.hstack([p, nr, k, t.astype(int)]), axis=0, return_index=True, return_inverse=True)
            p, nr, k, t, idx = p[un], nr[un], k[un], t[un], inv.ravel()[tri]
            assert len(p) < 65536
            at = {'POSITION': acces(np.pad(p, ((0, 0), (0, 1))), 'VEC3', 5122, pas=8, bornes=(p.min(0).tolist(), p.max(0).tolist())), 'NORMAL': acces(np.pad(nr, ((0, 0), (0, 1))), 'VEC3', 5120, True, 4)}
            if m in ('uni', 'metal'):
                at['COLOR_0'] = acces(k, 'VEC4', 5121, True, 4)
            if avec:
                at['TEXCOORD_0'] = acces(t, 'VEC2', 5123, True, 4)
            prim.append({'attributes': at, 'indices': acces(idx.astype(np.uint16), 'SCALAR', 5123, cible=34963), 'material': MAT.index(f'cuit-{fam}' if m == 'cuit' else m)})
            total[0] += len(p)
            total[1] += len(idx) // 3
        meshes.append({'name': n, 'primitives': prim})
        ref = np.array(O.ORIGINE[par]) if par else org * 0
        d = org - ref
        # L'échelle est portée par un enfant : la translation du nœud reste en décimètres
        noeuds.append({'name': n + '~m', 'mesh': len(meshes) - 1, 'scale': [PAS] * 3})
        rang[n] = len(noeuds)
        noeuds.append({'name': n, 'children': [len(noeuds) - 1], 'translation': [round(float(x), 4) for x in (d[0], d[2], -d[1])]})
        if par:
            noeuds[rang[par]]['children'].append(rang[n])
        elif groupe(n) != n:
            noeuds[rang[groupe(n)]]['children'].append(rang[n])
racines = [rang[n] for n in rang if n not in PARENTS and groupe(n) == n]
while len(binaire) % 4:
    binaire.append(0)
doc = {'asset': {'version': '2.0'}, 'extensionsUsed': ['KHR_mesh_quantization'], 'extensionsRequired': ['KHR_mesh_quantization'], 'scene': 0, 'scenes': [{'nodes': racines}], 'nodes': noeuds, 'meshes': meshes,
       'materials': [{'name': n} for n in MAT], 'accessors': acc, 'bufferViews': vues, 'buffers': [{'byteLength': len(binaire)}]}
j = json.dumps(doc, separators=(',', ':')).encode()
j += b' ' * (-len(j) % 4)
with open(GLB, 'wb') as f:
    f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(binaire)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(binaire), 0x004E4942) + binaire)
print('GLB', 28 + len(j) + len(binaire), 'octets', total, 'sommets, triangles')
