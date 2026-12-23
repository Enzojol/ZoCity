# Encode les textures cuites et les sérigraphies. python3 textures.py <préfixe des .npy> <decalques.png> <dossier objets>
import sys, os
import numpy as np
from PIL import Image
PRE, DEC, OUT = sys.argv[1:4]
for f, q in (('console', 80), ('tele', 76), ('petits', 82)):
    a = np.load(f'{PRE}-{f}.npy')
    Image.fromarray(a).save(f'{OUT}/skills-{f}.webp', quality=q, method=6)
    print(f, os.path.getsize(f'{OUT}/skills-{f}.webp'))
Image.open(DEC).save(f'{OUT}/skills-decalques.webp', quality=84, alpha_quality=80, method=6)
print('decalques', os.path.getsize(f'{OUT}/skills-decalques.webp'))
