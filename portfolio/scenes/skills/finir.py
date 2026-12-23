# Étalonne le rendu et l'encode. python3 finir.py <decor.png> <img/skills.webp>
import sys, os
import numpy as np
from PIL import Image, ImageFilter
im = Image.open(sys.argv[1]).convert('RGB')
p = np.asarray(im, float) / 255
halo = np.asarray(Image.fromarray((np.clip(p - .72, 0, 1) * 255 / .28).astype(np.uint8)).filter(ImageFilter.GaussianBlur(26)), float) / 255
p = 1 - (1 - p) * (1 - halo * .10)
g = p[..., 0] * .2126 + p[..., 1] * .7152 + p[..., 2] * .0722
p = g[..., None] + (p - g[..., None]) * 1.10
p = np.clip(p, 0, 1)
p = p * .72 + (p * p * (3 - 2 * p)) * .28
p[..., 2] *= 1 - .22 * np.clip((p[..., 0] - .75) / .25, 0, 1) * np.clip((p[..., 0] - p[..., 2] - .3) / .3, 0, 1)  # le mur reste jaune, il ne tire pas vers la pêche
h, l = g.shape
y, x = np.mgrid[0:h, 0:l]
p *= (1 - .30 * np.clip(np.hypot((x / l - .5) * 1.7, (y / h - .46) * 1.5) - .5, 0, 1) ** 1.4)[..., None]
f = Image.fromarray((np.clip(p, 0, 1) * 255 + .5).astype(np.uint8)).filter(ImageFilter.UnsharpMask(.8, 45, 2))
for q in range(90, 40, -2):
    f.save(sys.argv[2], quality=q, method=6)
    if os.path.getsize(sys.argv[2]) < 228000:
        break
print(q, os.path.getsize(sys.argv[2]))
