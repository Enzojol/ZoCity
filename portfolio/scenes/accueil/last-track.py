"""Extinction des feux en plâtre : l'ordinateur presque fermé, et ses trois barres de lumière sculptées sur le mur.
Blender -b -P last-track.py -- <sortie> [apercu] [scenes=<dossier des scènes>] ['{"réglage": valeur}']

La pièce est celle du décor (../last-track/piece.py), construite telle quelle puis rendue autrement."""
import json, math, os, sys
sys.dont_write_bytecode = True
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
import bpy, numpy as np
import platre

sortie, *plus = sys.argv[sys.argv.index('--') + 1:]
SCENES = next((p[7:] for p in plus if p.startswith('scenes=')), os.path.dirname(ICI))
piece = f'{SCENES}/last-track/piece.py'
construction = open(piece).read().split('\ncycles(sc,')[0]              # tout sauf les réglages et le rendu d'origine
sys.argv = [piece, '--', '1920', '1080', '1', '']
exec(compile(construction, piece, 'exec'), P := {'__file__': piece, '__name__': 'piece'})
MUR, BARRES, B0, DEMI, SOURCE = (P[k] for k in ('MUR', 'BARRES', 'B0', 'DEMI', 'SOURCE'))
cam = bpy.context.scene.camera.location

# ─── Outils ──────────────────────────────────────────────────────────────────
doux = lambda t: (lambda t: t * t * (3 - 2 * t))(np.clip(t, 0, 1))


def bruit(h, l, px, etire=(1, 1), pente=3, graine=0):
    """Bruit doux d'écart type 1 ; px : taille des plus gros motifs, en mailles."""
    g = np.random.default_rng(graine).standard_normal((h, l)); q = np.hypot(np.fft.fftfreq(h)[:, None] * etire[0], np.fft.fftfreq(l)[None] * etire[1])
    a = np.fft.ifft2(np.fft.fft2(g) * (q * px + 1) ** -pente * (q < .25)).real; return (a - a.mean()) / a.std()


def grille(nom, S, garder=None):
    """Maille une surface S (lignes, colonnes, xyz). garder : les sommets à montrer."""
    h, l = S.shape[:2]; i = np.arange(h * l).reshape(h, l); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    if garder is not None: F = F[garder.ravel()[F].any(1)]
    me = bpy.data.meshes.new(nom); V = S.reshape(-1, 3).astype(np.float32)
    me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel().astype(np.int32))
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 4, dtype=np.int32)); me.update(calc_edges=True); me.shade_smooth()
    o = bpy.data.objects.new(nom, me); bpy.context.collection.objects.link(o); return o


def galet(d, epaisseur, rayon, p=2.0):
    """Profil bombé : d est la distance au bord, positive à l'intérieur. Plus p est grand, plus le dessus est plat."""
    t = np.clip(d / rayon, 0, 1); return epaisseur * (1 - (1 - t) ** p) ** (1 / p)


# ─── La lumière devient un relief du mur ─────────────────────────────────────
PAS = .0045
X, Z = np.meshgrid(np.arange(-2.3, 2.6, PAS), np.arange(0, 4.3, PAS))


def sur_le_mur(p):
    """Le mur est vu de face : le faisceau, qui court dans l'air, y est posé tel que la caméra le voit."""
    k = (MUR - cam.y) / (p.y - cam.y); return np.array([cam.x + (p.x - cam.x) * k, cam.z + (p.z - cam.z) * k])


source = sur_le_mur(SOURCE); H = np.zeros_like(X)
for cx, haut in BARRES:
    # Le faisceau : un cône tangent au pied de la barre, à trois pans qui filent vers la source
    v = np.array([cx, B0 + DEMI]) - source; long = np.linalg.norm(v); v /= long
    a = (X - source[0]) * v[0] + (Z - source[1]) * v[1]; e = (X - source[0]) * v[1] - (Z - source[1]) * v[0]
    k = DEMI / long; ouvre = k / math.sqrt(1 - k * k); t = np.clip(a / long, 0, 1); bord = (np.maximum(a, 0) * ouvre - np.abs(e)) * math.sqrt(1 - k * k)
    cote = e / np.maximum(np.maximum(a, 0) * ouvre, 1e-3)
    rayon = galet(bord, .035 + .055 * t, .035 + .05 * t) - .045 * t * doux((np.abs(cote) - .12) / .75)
    H = np.maximum(H, rayon * (a > 0) * (a < long * 1.02))
for cx, haut in BARRES:
    dz = np.maximum(np.abs(Z - B0 - haut / 2) - (haut / 2 - DEMI), 0)
    H = np.maximum(H, galet(DEMI - np.hypot(X - cx, dz), .27, DEMI, 2.3))
grille('lumiere', np.stack([X, MUR + .003 - H, Z], -1), H > 1e-4)            # le mur d'origine reste visible autour

# ─── La table : des veines creusées, plus franches là où la lumière s'y reflète ─
X, Y = np.meshgrid(np.arange(-8, 8, .016), np.arange(-8, MUR - .02, .0065)); h, l = X.shape
lent = bruit(h, l, 500, (.8, 2.2), 4, 1); phase = Y * 19 + 9 * lent + 1.8 * bruit(h, l, 160, (1, 2.0), 4, 2)
veine = np.abs(np.sin(phase / 2)) ** .75; fort = .3 + .7 * doux((2.3 - np.abs(X)) / 1.1) * doux((-1.0 - Y) / .8)
bpy.data.objects.remove(bpy.data.objects['table'])
grille('table', np.stack([X, Y, -.042 * fort * (1 - veine) - .0012], -1))

# Le clavier : un vrai puits sous les touches, sinon rien ne les sépare une fois blanches
creux = bpy.data.objects['creux'].data
for v in creux.vertices: v.co.z -= .035 if v.co.z < 1 else 0
bpy.data.objects['fond'].location.z -= .035

reglages = dict(exclure=['air', 'poussiere', 'ciel'], relief=.22, creux={'puits': .5})
reglages.update(json.loads(next((p for p in plus if p.startswith('{')), '{}')))
platre.convertir(**reglages)
platre.rendre(sortie, 'apercu' in plus)
