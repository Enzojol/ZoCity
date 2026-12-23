"""Le plateau de Quizzo en plâtre : l'arche en gradins, le Q et ses ampoules, le buzzer sur son pupitre.

Blender -b -P quizzo.py -- <sortie> [apercu | grand] [scenes=<dossier des scènes>]
"""
import os, sys
sys.dont_write_bytecode = True
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
import bpy
import platre

sortie, *plus = sys.argv[sys.argv.index('--') + 1:]
SCENES = next((p[7:] for p in plus if p.startswith('scenes=')), os.path.join(ICI, '..'))

# Le plateau tel que le décor le montre, sans son rendu
code = open(os.path.join(SCENES, 'quizzo', 'quizzo.py')).read().split("sc.render.engine = 'CYCLES'")[0]
# Sans couleur, la forme porte tout : le motif du pupitre sort davantage et une gorge détache le buzzer de son collier
for avant, apres in (('rrect(ra, rb, .0, .014, .005)', 'rrect(ra, rb, .0, .034, .010)'),
                     ('(RB + .008, .028), (RB + .004, .0)', '(RB + .024, .026), (RB + .020, .0)')):
    assert avant in code; code = code.replace(avant, apres)
sys.argv = ['', '--', '', '1920', '1080', '1']
exec(compile(code, 'quizzo.py', 'exec'), globals())
# Le fond de l'auge de la queue est ouvert en son milieu : la fente, invisible sous les ampoules, ferait un trait dans le plâtre
box('t_fond', X0 - .02, X1 + .02, YT - .0156, YT, -.009, .009, auge, .0004, tq)

# « grand » : passes doublées, pour que la dalle ne montre pas de plâtre agrandi. Les réglages sont en pixels de l'image.
K = 2 if 'grand' in plus else 1
platre.L, platre.H = 1920 * K, 1080 * K
platre.convertir(creux={'auge': .6}, imprime=0, relief=0, arete=1.3 * K, grain=.10 * K)
platre.rendre(sortie, 'apercu' in plus)
