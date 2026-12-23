# Ramène les planches gravées à leur taille d'usage : alleger.py <source> <sortie>
import os, sys
from PIL import Image
src, dst = sys.argv[1:3]
TAILLES = {'chambre': (1640, 33), 'ondes': (1100, 40), 'lit': (1800, 50), 'cent': (1560, 22),
           'pays': (0, 34), 'plat-a': (620, 36), 'plat-b': (620, 36), 'sceau-souffle': (620, 36), 'sceau-parole': (620, 36), 'sceau-eclat': (620, 36), 'sceau-dehors': (620, 36), 
           'signe-souffle': (0, 45), 'signe-parole': (0, 45), 'signe-eclat': (0, 45), 'signe-dehors': (440, 45), 'fleau': (0, 50), 'grattoir': (0, 50)}
somme = 0
for nom, (l, q) in TAILLES.items():
    im = Image.open(f'{src}/{nom}.webp'); avant = im.size
    if l and l < im.width: im = im.resize((l, round(im.height * l / im.width)), Image.LANCZOS)
    f = f'{dst}/{nom}.webp'; im.save(f, quality=q, method=6, alpha_quality=70); somme += os.path.getsize(f); print(nom, avant, im.size, os.path.getsize(f) // 1024)
print('total', somme // 1024)
