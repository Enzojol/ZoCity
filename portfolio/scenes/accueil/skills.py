"""La chambre aux cartouches en plâtre : téléviseur, console, cartouches et arche de tubes.
Blender -b -P skills.py -- <sortie> travail=<dossier de travail de ../skills/rendre.sh> polices=<dossier des .ttf> [apercu] [scenes=<dossier des scènes>] ['{"réglage": valeur}']

Les objets sont ceux du décor (../skills/decor.py). Leurs étiquettes imprimées deviennent de vrais bas-reliefs, tirés de la
profondeur des petites scènes qu'elles illustrent (../skills/etiquettes.py). Ils sont gardés dans <travail>/reliefs."""
import json, math, os, sys
sys.dont_write_bytecode = True
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
import bpy, numpy as np
import platre

sortie, *plus = sys.argv[sys.argv.index('--') + 1:]
option = lambda nom, defaut=None: next((p.split('=', 1)[1] for p in plus if p.startswith(nom + '=')), defaut)
SCENES, TRAVAIL, POLICES = option('scenes', os.path.dirname(ICI)), option('travail'), option('polices')
sys.path.insert(0, f'{SCENES}/skills'); RELIEFS = f'{TRAVAIL}/reliefs'
lire = lambda nom: open(f'{SCENES}/skills/{nom}').read()
doux = lambda t: (lambda t: t * t * (3 - 2 * t))(np.clip(t, 0, 1))


def flou(a, s):
    """Flou gaussien séparable, bords prolongés."""
    n = int(3 * s) + 1; k = np.exp(-.5 * (np.arange(-n, n + 1) / s) ** 2); k /= k.sum()
    for axe in (0, 1):
        b = np.moveaxis(np.pad(a, [(n, n) if i == axe else (0, 0) for i in (0, 1)], 'edge'), axe, -1)
        m = b.shape[-1] + 2 * n; c = np.fft.irfft(np.fft.rfft(b, m) * np.fft.rfft(k, m), m); a = np.moveaxis(c[..., 2 * n:b.shape[-1]], -1, axe)
    return a


# ─── Étiquettes : la profondeur de leurs scènes ──────────────────────────────

def mesurer_etiquettes():
    import OpenImageIO as oiio
    os.makedirs(RELIEFS, exist_ok=True)
    source = lire('etiquettes.py'); tete, boucle = source[:source.index('\nSCENES = {')], source[source.index('\nSCENES = {'):]
    sys.argv = ['etiquettes.py', '--', POLICES, RELIEFS]
    G = {'__file__': f'{SCENES}/skills/etiquettes.py', '__name__': 'etiquettes'}; exec(compile(tete, 'etiquettes.py', 'exec'), G)

    def rendre(nom, vide=False):
        sc = bpy.context.scene; vl = bpy.context.view_layer; vl.use_pass_z = True
        for o in sc.objects:
            m = o.type == 'MESH' and o.data.materials and o.data.materials[0]
            if m and m.node_tree and any(n.type == 'VOLUME_SCATTER' for n in m.node_tree.nodes): o.hide_render = True
            if o.type == 'LIGHT': o.hide_render = True
        vl.material_override = bpy.data.materials.new('nu'); sc.camera.data.dof.use_dof = False; sc.camera.data.clip_end = 1000
        sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces, sc.render.film_transparent = 8, False, 0, vide
        i = sc.render.image_settings
        try: i.media_type = 'MULTI_LAYER_IMAGE'
        except AttributeError: pass
        i.file_format = 'OPEN_EXR_MULTILAYER'; i.color_depth = '32'; sc.render.filepath = f'{RELIEFS}/{nom}.exr'; bpy.ops.render.render(write_still=True)
        f = oiio.ImageInput.open(sc.render.filepath); Z = A = None; n = 0
        while f.seek_subimage(n, 0):
            sp = f.spec(); a = f.read_image(n, 0, 0, sp.nchannels, 'float').reshape(sp.height, sp.width, -1); n += 1
            for k, c in enumerate(sp.channelnames):
                c = f'{sp.getattribute("name")}.{c}'
                if c.endswith(('Depth.Z', 'Depth.V', 'Depth.X')): Z = a[..., k]
                if c.endswith('Combined.A'): A = a[..., k]
        f.close(); os.remove(sc.render.filepath); np.savez_compressed(f'{RELIEFS}/{nom}.npz', z=Z.astype('f4'), a=A.astype('f4')); print('Relief', nom, Z.min(), Z.max())
    G['rendre'] = rendre; exec(compile(boucle, 'etiquettes.py', 'exec'), G)
    sys.modules.pop('objets', None)


def aplatir(z):
    """Tasse une scène profonde en bas-relief : les pentes sont gardées, les sauts d'un plan à l'autre ramenés à une marche, puis on réintègre."""
    z = np.log(np.minimum(z, 40)); z = flou(z, 1.0); q = lambda g, m: g / m * .012 * np.tanh(m / .012) * (1 + 1.5 * np.exp(-m / .004))
    z = np.pad(z, ((0, z.shape[0]), (0, z.shape[1])), 'symmetric'); gx, gy = np.diff(z, axis=1, append=z[:, :1]), np.diff(z, axis=0, append=z[:1]); m = np.hypot(gx, gy) + 1e-6
    gx, gy = q(gx, m), q(gy, m); div = gx - np.roll(gx, 1, 1) + gy - np.roll(gy, 1, 0); H, L = z.shape
    k = 2 * np.cos(2 * np.pi * np.fft.fftfreq(H))[:, None] + 2 * np.cos(2 * np.pi * np.fft.fftfreq(L))[None] - 4 - 2e-5; h = -np.fft.ifft2(np.fft.fft2(div) / k).real[:H // 2, :L // 2]
    lo, hi = np.percentile(h, [1, 99.5]); return np.clip((h - lo) / max(hi - lo, .02), 0, 1.1)


def hauteur(nom):
    """Hauteur d'une étiquette, 0 à 1 : la scène en bas-relief, le lettrage par-dessus."""
    s, l = np.load(f'{RELIEFS}/scene-{nom}.npz'), np.load(f'{RELIEFS}/lettres-{nom}.npz')
    d = aplatir(s['z']) * .85
    a = l['a']; z = np.where(a > .5, l['z'], np.nan); lo, hi = np.nanpercentile(z, [1, 99]); f = np.where(a > .5, 1 - (np.nan_to_num(z, nan=hi) - lo) / max(hi - lo, 1e-4), 0)
    autour = flou((a > .5).astype(float), 9)                                  # la scène s'efface au bord des lettres, qui se lisent d'autant mieux
    m = flou((a > .5).astype(float), 1.3); d = d * (1 - .7 * np.clip(autour * 1.6, 0, 1))
    return d * (1 - m) + (.70 + .28 * np.clip(f, 0, 1)) * m


def rayons():
    """L'écran allumé : ses rayons, taillés en éventail."""
    y, x = np.mgrid[0:784, 0:1040].astype(float); u, v = x / 1040 * 2 - 1, (y / 784 * 2 - 1) * 784 / 1040
    r, a = np.hypot(u, v + .05), np.arctan2(v + .05, u); return (.5 + .5 * np.tanh(2.6 * np.sin(a * 14 + .3))) * doux((r - .10) / .5)


def coins(o, f):
    """Les coins d'un rectangle texturé, dans l'ordre bas gauche, bas droit, haut gauche, haut droit, et son cadre dans l'image."""
    me = o.data; uv = me.uv_layers['uv'].data; c = sorted((round(uv[i].uv[1], 4), round(uv[i].uv[0], 4), me.loops[i].vertex_index) for i in f); P = [np.array(me.vertices[k].co) for _, _, k in c]
    return P, (c[0][1], c[0][0], c[3][1], c[3][0])


def tailler(o, h, taille, bombe=0, pas=2, P=None, vide=False):
    """Remplace un rectangle texturé par une surface sculptée : h (0 à 1) fois `taille`, posée le long de sa normale."""
    if P is None:
        me = o.data; uv = me.uv_layers['uv'].data; bouts = [i for i in range(len(uv)) if min(uv[i].uv) < 1e-4 or max(uv[i].uv) > .9999]
        P, _ = coins(o, [next(i for i in bouts if abs(uv[i].uv[0] - u) < 1e-4 and abs(uv[i].uv[1] - v) < 1e-4) for v in (0, 1) for u in (0, 1)])
    A, B, D, C_ = P; n = np.cross(B - A, D - A); n /= np.linalg.norm(n)
    h = h[::-1][::pas, ::pas]; H, L = h.shape; u, v = np.meshgrid(np.linspace(0, 1, L), np.linspace(0, 1, H)); u, v = u[..., None], v[..., None]
    bord = np.minimum(np.minimum(u, 1 - u) * L, np.minimum(v, 1 - v) * H) * pas; h = h[..., None] * (1 if vide else doux(bord / 10))
    S = A * (1 - u) * (1 - v) + B * u * (1 - v) + D * (1 - u) * v + C_ * u * v + n * (h * taille + bombe * (1 - (2 * u - 1) ** 2) * (1 - (2 * v - 1) ** 2))
    i = np.arange(H * L).reshape(H, L); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    if vide: F = F[h.ravel()[F].max(1) > .03]                                   # un décalque n'est que son dessin
    q = bpy.data.meshes.new('taille'); q.from_pydata(S.reshape(-1, 3).tolist(), [], F.tolist()); q.shade_smooth()
    p = bpy.data.objects.new('taille', q); bpy.context.collection.objects.link(p); p.matrix_world = o.matrix_world


# ─── Moquette : des mèches épaisses, peignées dans un sens par bande de couleur ─

def meches(n, zone, teinter, sol=0, long=1):
    g = np.random.default_rng(7); n = 120000; x0, x1, y0, y1 = zone; y0 = -4; x, y = g.uniform(x0, x1, n), g.uniform(y0, y1, n)
    _, bande = np.unique(teinter(x, y).round(3), axis=0, return_inverse=True); sens = np.array([-90, -52, -128, -60, -120, -48, -132])[bande.ravel() % 7]
    a = np.radians(sens + g.normal(0, 9, n) + 24 * np.sin(x * 1.7 + 1.1 * y) + 14 * np.sin(y * 3.1 - x)); h, l = g.uniform(.09, .16, n), g.uniform(.22, .38, n); e = g.uniform(.016, .027, n)
    K, T = 6, (0, .3, .62, .88, 1); d, c = np.stack([np.cos(a), np.sin(a), 0 * a], 1), np.stack([-np.sin(a), np.cos(a), 0 * a], 1); z = np.array([0, 0, 1.]); V = np.zeros((n, K * len(T), 3), 'f4')
    for k, t in enumerate(T):
        p = np.stack([x, y, 0 * x], 1) + d * (l * t ** 1.5)[:, None] + z * (h * math.sin(t * 2.0) / .93)[:, None]; r = e * (1.05 - .55 * t ** 2 if t < 1 else .12)
        for j in range(K): w = 2 * math.pi * j / K; V[:, k * K + j] = p + (c * math.cos(w) + (z * .8 + d * -.45) * math.sin(w)) * r[:, None]
    q = np.array([(k * K + j, k * K + (j + 1) % K, (k + 1) * K + (j + 1) % K, (k + 1) * K + j) for k in range(len(T) - 1) for j in range(K)]); F = (np.arange(n)[:, None, None] * K * len(T) + q).reshape(-1).astype(np.int32)
    m = bpy.data.meshes.new('meches'); m.vertices.add(V.shape[0] * V.shape[1]); m.vertices.foreach_set('co', V.ravel()); m.loops.add(len(F)); m.loops.foreach_set('vertex_index', F)
    m.polygons.add(len(F) // 4); m.polygons.foreach_set('loop_start', np.arange(0, len(F), 4, dtype=np.int32)); m.update(calc_edges=True); m.shade_smooth()
    o = bpy.data.objects.new('meches', m); bpy.context.collection.objects.link(o); return o


# ─── La scène ────────────────────────────────────────────────────────────────
if not os.path.exists(f'{RELIEFS}/lettres-garde-fou.npz'): mesurer_etiquettes()
bpy.ops.wm.read_factory_settings(use_empty=True)
import moquette, objets
moquette.moquette = meches
d_origine = objets.poser


def poser(noeud, mesh, mat, coul=objets.IVOIRE, M=None, *a, **k):
    """Les bandes arc-en-ciel de la console, sérigraphiées, deviennent des filets en relief."""
    o = d_origine(noeud, mesh, mat, coul, M, *a, **k)
    if noeud in ('console', 'manette') and mat == 'uni' and coul in objets.BANDES and len(o.data.polygons) < 40:
        m = o.modifiers.new('e', 'SOLIDIFY'); m.thickness, m.offset = .034, 0; bpy.context.view_layer.update()
        o.data = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear()
    return o


objets.poser = poser
decor = lire('decor.py')                                                     # objets, puis caméra : ni les lampes ni le rendu
decor = decor[:decor.index('\n\n# ---------- Lumière et cadre')] + decor[decor.index('\ncam = bpy'):decor.index('\nSC.render.resolution_percentage')]
sys.argv = ['decor.py', '--', f'{TRAVAIL}/decalques.png', f'{TRAVAIL}/cadres.json', f'{TRAVAIL}/et', '']
exec(compile(decor, 'decor.py', 'exec'), {'__file__': f'{SCENES}/skills/decor.py', '__name__': 'decor'})

im = bpy.data.images.load(f'{TRAVAIL}/decalques.png', check_existing=True); lx, ly = im.size; dessin = np.empty(lx * ly * 4, 'f4'); im.pixels.foreach_get(dessin)
dessin = dessin.reshape(ly, lx, 4)[::-1]; dessin = flou((dessin[..., :3] @ [.2126, .7152, .0722]) ** .5 * dessin[..., 3], .8)      # les décalques n'ont plus de couleur, leur dessin passe en relief
for o in list(bpy.context.scene.objects):
    m = o.type == 'MESH' and not o.hide_render and o.material_slots and o.material_slots[0].material
    if m and (m.name in ('imprime', 'dalle') or m.name.startswith('etiquette-')): o.hide_render = True
    if m and m.name.startswith('etiquette-'):
        nom = os.path.basename(next(n.image.filepath for n in m.node_tree.nodes if n.type == 'TEX_IMAGE'))[:-4]; tailler(o, hauteur(nom), .08 if nom != 'garde-fou' else .035)
    elif m and m.name == 'dalle': tailler(o, rayons(), .035, .12)
    elif m and m.name == 'imprime':
        for f in o.data.polygons:
            P, (u0, v0, u1, v1) = coins(o, f.loop_indices); tailler(o, dessin[round((1 - v1) * ly):round((1 - v0) * ly), round(u0 * lx):round(u1 * lx)], .015, 0, 1, P, True)

reglages = dict(imprime=0, relief=0)
reglages.update(json.loads(next((p for p in plus if p.startswith('{')), '{}')))
platre.convertir(**reglages)
platre.rendre(sortie, 'apercu' in plus)
