"""La table aux tirages de PhotoZo en plâtre : la page d'album, les tirages empilés, et sur celui du dessus la baie, la tour et le voilier sculptés.

1. Blender -b ville.blend -P photozo.py -- relever <voile | midi> <travail>   distances et matières de la vue photographiée
2. python3 photozo.py <textures d'origine> <travail> [<id>=<dossier des passes de plâtre> ...]   taille les bas-reliefs
3. Blender -b -P photozo.py -- <travail> <sortie> [apercu | grand]
Partout : scenes=<dossier des scènes>. ville.blend sort de scenes/zocity/ville.py, les textures de scenes/photozo/tirages.py.
"""
import os, sys
sys.dont_write_bytecode = True
import numpy as np
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
try: import bpy
except ImportError: bpy = None
args = sys.argv[sys.argv.index('--') + 1:] if bpy else sys.argv[1:]
SCENES = next((a[7:] for a in args if a.startswith('scenes=')), os.path.join(ICI, '..')); args = [a for a in args if not a.startswith('scenes=')]
PX = 16 / 1920                                   # un pixel du décor, en unités de la table
SCULPTES = ('voile', 'midi', 'ville', 'plateau')  # tirages dont on connaît la profondeur ; les autres sont gaufrés d'après leur image


def relever(vue, travail):
    """Ce que voyait l'appareil : distance de chaque point, et où sont les vitres et l'eau."""
    import OpenImageIO as oiio
    code = open(os.path.join(SCENES, 'photozo', 'plage.py')).read().split('rendre(os.path.abspath(SORTIE))')[0]
    sys.argv = ['', '--', 'rien.png', vue, '1', '200']; g = {'__file__': os.path.join(SCENES, 'photozo', 'plage.py'), '__name__': 'plage'}
    exec(compile(code, 'plage.py', 'exec'), g)
    s = bpy.context.scene; v = bpy.context.view_layer; s.camera.data.dof.use_dof = False
    for m in bpy.data.materials: m.pass_index = 1 if m.name.startswith(('glass', 'screen')) and 'frame' not in m.name else 2 if m.name.startswith(('large', 'mer', 'eau')) else 3 if m.name.startswith(('voile', 'coque')) else 0
    v.use_pass_z = v.use_pass_material_index = True; s.cycles.use_denoising = False; s.render.use_compositing = False
    i = s.render.image_settings
    try: i.media_type = 'MULTI_LAYER_IMAGE'
    except AttributeError: pass
    i.file_format, i.color_depth = 'OPEN_EXR_MULTILAYER', '32'; s.render.filepath = f'{travail}/releve.exr'; bpy.ops.render.render(write_still=True)
    f, n, P = oiio.ImageInput.open(s.render.filepath), 0, {}
    while f.seek_subimage(n, 0):
        q = f.spec(); a = f.read_image(n, 0, 0, q.nchannels, 'float').reshape(q.height, q.width, -1); n += 1
        for k, nom in enumerate(q.channelnames): P[nom if '.' in nom else f'{q.getattribute("name")}.{nom}'] = a[..., k]
    f.close(); os.remove(s.render.filepath); print(sorted(P)); print(sorted({m.name for m in bpy.data.materials if m.pass_index}))
    fin = lambda *noms: next(v for q in noms for k, v in P.items() if k.endswith(q))
    np.savez_compressed(f'{travail}/{vue}_vue.npz', z=fin('Depth.Z', 'Depth.V', 'Z.V', 'Z.Z'), matiere=np.rint(fin('IndexMA.X', 'Index.X', 'IndexMA.V', 'Material Index.X', 'Material Index.V')).astype(np.uint8))


# ─── Tailler ─────────────────────────────────────────────────────────────────

def bas_relief(z, seuil, douceur=6.0):
    """Écrase les grands sauts de profondeur et garde les petits : chaque plan ressort d'à peu près la même épaisseur."""
    from scipy.fft import dctn, idctn
    d = -np.log(np.maximum(z, 1e-3)).astype(np.float64); H, W = d.shape
    def ecraser(g): a = np.abs(g); return np.sign(g) * seuil * np.log1p(a / seuil * douceur) / np.log1p(douceur) * np.minimum(1, a / 1e-7)
    gx = np.zeros_like(d); gy = np.zeros_like(d); gx[:, :-1] = np.diff(d, axis=1); gy[:-1] = np.diff(d, axis=0); gx, gy = ecraser(gx), ecraser(gy)
    f = gx.copy(); f[:, 1:] -= gx[:, :-1]; f += gy; f[1:] -= gy[:-1]
    c = dctn(f, norm='ortho'); q = (2 * np.cos(np.pi * np.arange(W) / W) - 2)[None] + (2 * np.cos(np.pi * np.arange(H) / H) - 2)[:, None]; q[0, 0] = 1; c /= q; c[0, 0] = 0
    return idctn(c, norm='ortho')


def tailler(source, travail, passes):
    import cv2
    tex = f'{travail}/tex'; os.makedirs(tex, exist_ok=True); flou = lambda a, s: cv2.GaussianBlur(a.astype(np.float32), (0, 0), s, borderType=cv2.BORDER_REPLICATE)
    for f in sorted(os.listdir(source)):
        nom = f[:-4]; im = cv2.imread(f'{source}/{f}')
        if nom not in SCULPTES + ('net', 'console', 'veille'): continue
        H, L = im.shape[:2]; b = int(L * .05); h, l = H - 2 * b, L - 2 * b
        gris = cv2.bilateralFilter(im, 11, 40, 6).astype(np.float32) @ np.float32([.0722, .7152, .2126]); gris = flou(cv2.medianBlur(np.uint8(gris), 7), 1.4)
        cv2.imwrite(f'{tex}/{f}', np.uint8(gris))
        if nom not in SCULPTES: continue
        if nom in ('voile', 'midi'):
            d = np.load(f'{travail}/{nom}_vue.npz'); z, mat = d['z'], d['matiere']; k = z.shape[1] // l + 1
            vide = z > 95                         # le ciel et le large derrière la ville : un seul plan
            z = np.where(vide, 105., z); r = bas_relief(z, .030)
            # Vitres en creux, houle taillée : la houle suit la distance, donc la perspective
            eau = mat == 2; y, x = np.mgrid[0:z.shape[0], 0:z.shape[1]]; hasard = lambda g, h, l: cv2.resize(np.random.default_rng(g).standard_normal((h, l)).astype(np.float32), z.shape[::-1], interpolation=cv2.INTER_CUBIC)
            pas = np.abs(np.gradient(z, axis=0)); ph = z * 1.7 + .55 * hasard(2, 30, 6) + .22 * np.sin(x / z.shape[1] * 26 + z * 2); large = np.clip(3.14 / np.maximum(pas * 1.5, 1e-4) / 16 - .35, 0, 1)
            r = r + np.where(eau, (1 - np.abs(np.sin(ph))) ** 1.5 * .034 * large * np.clip(.65 + .5 * hasard(5, 24, 9), .1, 1.2), 0) - .050 * flou(mat == 1, .8)
            # Le voilier est le sujet : il se détache de l'eau et ses toiles se gonflent
            bateau = (mat == 3).astype(np.uint8); e = cv2.distanceTransform(bateau, cv2.DIST_L2, 5);
            bombe = bateau * (.045 + .085 * np.sin(np.clip(e / 150, 0, 1) * 1.57)); r = r + .3 * flou(bombe, 1.2) + .7 * flou(flou(bombe, 9) * bateau, 1.2)
        else:
            ident, cadre = {'ville': ('zocity', (560, 90, 1660, 830)), 'plateau': ('quizzo', (388, 20, 1612, 882))}[nom]      # recadrages de tirages.py
            p = cv2.resize(cv2.imread(f'{passes[ident]}/profondeur.png', -1).astype(np.float32) / 65535, (1920, 1080)); z = cv2.resize(p[cadre[1]:cadre[3], cadre[0]:cadre[2]], None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
            r = bas_relief(flou(1.6 - z, 1), .012); vide = z < .02
        r = cv2.resize(r.astype(np.float32), (l, h), interpolation=cv2.INTER_AREA); ciel = cv2.resize(vide.astype(np.float32), (l, h), interpolation=cv2.INTER_AREA); terre = 1 - ciel
        # On retire la fuite du sol vers l'horizon, rangée par rangée, puis la pente d'ensemble : la mer, la plage et la ville reposent sur un même fond
        rang = flou((r * terre).sum(1, keepdims=True).repeat(2, 1), h * .03) / np.maximum(flou(terre.sum(1, keepdims=True).repeat(2, 1), h * .03), 1); r = r - rang[:, :1]
        r = r - .8 * flou(r * terre, l * .16) / np.maximum(flou(terre, l * .16), .02)
        lo, hi = np.percentile(r[ciel < .1], [1.5, 99.8]); r = np.clip(.12 + .9 * (r - lo) / (hi - lo), .07, 1.1) * terre
        x, y = np.meshgrid(np.arange(l), np.arange(h)); e = np.minimum.reduce([x, y, l - 1 - x, h - 1 - y]); r = np.minimum(r, .15 + e / 60)     # rien ne dépasse au ras de la marge
        t = np.zeros((H, L), np.float32); t[b:b + h, b:b + l] = r - .12; t = flou(t, .7)
        np.save(f'{tex}/{nom}_h.npy', t); cv2.imwrite(f'{tex}/{nom}_h.png', np.uint16(np.clip(t * .5 + .25, 0, 1) * 65535)); print(nom, t.shape)


if not bpy:
    np.seterr(all='ignore'); tailler(args[0], args[1], dict(a.split('=') for a in args[2:])); sys.exit()
if args[0] == 'relever': relever(*args[1:3]); sys.exit()

# ─── Mouler ──────────────────────────────────────────────────────────────────
import platre
travail, sortie, *plus = args; tex = f'{travail}/tex'
code = open(os.path.join(SCENES, 'photozo', 'scene.py')).read().split('# ---------- rendu ----------')[0]
sys.argv = ['', '--', '--tex', tex]; exec(compile(code, 'scene.py', 'exec'), globals())

HAUTEUR = dict(voile=11, midi=20, ville=18, plateau=8); NET = 36        # en pixels du décor
for nom, haut in HAUTEUR.items():
    o = bpy.data.objects[nom]; im = bpy.data.images.load(f'{tex}/{nom}_h.png'); im.colorspace_settings.name = 'Non-Color'
    t = bpy.data.textures.new(nom, 'IMAGE'); t.image = im; t.extension = 'EXTEND'
    s = o.modifiers.new('fin', 'SUBSURF'); s.subdivision_type = 'SIMPLE'; s.levels = s.render_levels = 2
    d = o.modifiers.new('relief', 'DISPLACE'); d.texture = t; d.texture_coords = 'UV'; d.mid_level = .25; d.strength = 2 * haut * PX
    for q in (d, s): o.modifiers.move(o.modifiers.find(q.name), 0)

# Le détail découpé : une vraie plaque sculptée, à la place de l'image lumineuse
bpy.data.objects.remove(bpy.data.objects['net']); r = np.load(f'{tex}/voile_h.npy'); H, L = r.shape; nx, ny = 1000, 1374
a, b, c, d = (np.array(p) for p in monde); (ua, ub, uc, ud) = (np.array(uv_net(p)) for p in monde)          # haut droite, haut gauche, bas gauche, bas droite
s, t = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, ny)); s, t = s[..., None], t[..., None]
coins = lambda hd, hg, bg, bd: (hg * (1 - s) + hd * s) * (1 - t) + (bg * (1 - s) + bd * s) * t
P, Q = coins(a, b, c, d), coins(ua, ub, uc, ud); x, y = np.clip(Q[..., 0] * L - .5, 0, L - 1.001), np.clip((1 - Q[..., 1]) * H - .5, 0, H - 1.001)
i, j = x.astype(int), y.astype(int); f, g_ = x - i, y - j
h = ((r[j, i] * (1 - f) + r[j, i + 1] * f) * (1 - g_) + (r[j + 1, i] * (1 - f) + r[j + 1, i + 1] * f) * g_ + .12) * NET * PX
e = np.minimum(np.minimum(s, 1 - s)[..., 0] * PW, np.minimum(t, 1 - t)[..., 0] * PH); h = np.minimum(h, 2 * PX + e * 2.5)     # chanfrein jusqu'au cadre
# Ce qui avance grossit à l'image : on garde chaque point sur son rayon
P[..., 2] += h; P[..., :2] = np.array(C)[:2] + (P[..., :2] - np.array(C)[:2]) * ((C.z - P[..., 2]) / (C.z - PZ))[..., None]
# Le chant de la plaque descend d'un trait ; un modificateur d'épaisseur ferait ressortir les creux à travers les murs
P = np.pad(P, ((1, 1), (1, 1), (0, 0)), mode='edge'); bord = np.ones(P.shape[:2], bool); bord[1:-1, 1:-1] = False; P[bord, 2] = PZ - .05; ny, nx = P.shape[:2]
k = np.arange(nx * ny).reshape(ny, nx); F = np.stack([k[:-1, :-1], k[1:, :-1], k[1:, 1:], k[:-1, 1:]], -1).reshape(-1, 4)
me = bpy.data.meshes.new('plaque'); me.vertices.add(nx * ny); me.vertices.foreach_set('co', P.astype(np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel().astype(np.int32))
me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 4, dtype=np.int32)); me.update(calc_edges=True); me.shade_smooth()
o = bpy.data.objects.new('plaque', me); sc.collection.objects.link(o)

# La pochette de cristal devient une feuille pleine
n = POCH.node_tree; n.links.new(n.nodes.new('ShaderNodeBsdfDiffuse').outputs[0], n.get_output_node('CYCLES').inputs[0])

K = 2 if 'grand' in plus else 1
platre.L, platre.H = 1920 * K, 1080 * K
platre.convertir(imprime=0, imprimes={'console': 3 * K, 'veille': 3 * K}, relief=.5, arete=1.3 * K, grain=.10 * K)
platre.rendre(sortie, 'apercu' in plus)
