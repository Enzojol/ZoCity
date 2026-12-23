"""Le mur d'affiches de Gymzo en plâtre. Les corps y sont de vrais bas-reliefs, dans un papier qui garde ses plis.

Blender -b -P gymzo.py -- <travail> <sortie> [apercu | grand] [scenes=<dossier des scènes>]

<travail>/tex contient les textures des affiches, les corps déjà sculptés dans leur relief : le dessin en gris, la colle
(_m.png) et, pour chaque affiche, un NPZ avec son relief (z), sa taille et, là où il y a un corps, l'avancée de celui-ci
(corps). Ces textures ne sont pas fournies dans ce dépôt : le corps vient de l'application.
"""
import os, sys
sys.dont_write_bytecode = True
import bpy
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
import platre
args = sys.argv[sys.argv.index('--') + 1:]
SCENES = next((a[7:] for a in args if a.startswith('scenes=')), os.path.join(ICI, '..'))
travail, sortie, *plus = [a for a in args if not a.startswith('scenes=')]


def rester(d, u, v, x, z):
    """Un corps qui avance grossit à l'image : on le ramène sur le rayon de la caméra pour qu'il reste sur son dessin."""
    if 'corps' not in d: return x, z
    k = 1 - bilin(d['corps'], u * (d['corps'].shape[1] - 1), v * (d['corps'].shape[0] - 1)) / 4.54; return x * k, 1.25 + (z - 1.25) * k


scene, composition = (open(os.path.join(SCENES, 'gymzo', f)).read() for f in ('scene.py', 'composition.py'))
for avant, apres in (("ICI + '/tex/'", repr(travail + '/tex/')), ("exec(open(ICI + '/composition.py').read())", composition),
                     ("V = np.stack([wx, -(base + h), wz], -1)", "wx, wz = rester(d, u, v, wx, wz); V = np.stack([wx, -(base + h), wz], -1)"),
                     ("pas=.0022", "pas=.001"), ("pas=.0028", "pas=.0014")):
    assert avant in scene + composition, avant; scene = scene.replace(avant, apres)
sys.argv = ['', '--', '1920', '1080', '1', '']; __file__ = os.path.join(SCENES, 'gymzo', 'scene.py')
exec(compile(scene.split('# ---------- rendu')[0], 'scene.py', 'exec'), globals())

K = 2 if 'grand' in plus else 1
platre.L, platre.H = 1920 * K, 1080 * K
platre.convertir(imprime=0, imprimes={'aff_*': 3 * K}, relief=0, sans_ombre=['abat*', 'ampoule', 'col'], arete=1.3 * K, grain=.10 * K)
# Une feuille sans épaisseur trompe le nœud d'arête, qui noircit son bord
for m in bpy.data.materials:
    if m.name.startswith('aff_'):
        for n in m.node_tree.nodes:
            if n.type == 'BEVEL': n.inputs['Radius'].default_value = 0
platre.rendre(sortie, 'apercu' in plus)
