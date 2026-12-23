# Étalonnage et export : python3 finition.py rendu.png sortie.webp
import sys
import numpy as np
from PIL import Image

src, dst = sys.argv[1:3]
im = np.asarray(Image.open(src).convert('RGB')).astype(np.float32) / 255
h, w, _ = im.shape
# contraste en S, doux
s = im * im * (3 - 2 * im)
im = im * .55 + s * .45
# saturation et chaleur
g = (im * np.array([.2126, .7152, .0722], np.float32)).sum(-1, keepdims=True)
im = g + (im - g) * 1.1
im *= np.array([1.03, 1.0, .92], np.float32)
# ramène les rouges vers la terre cuite
ec = np.clip(im[..., 0] - im[..., 1], 0, 1)
im[..., 1] += .09 * ec
im[..., 2] += .03 * ec
# vignettage léger
y, x = np.mgrid[0:h, 0:w]
d = np.hypot((x / w - .5) * 1.0, (y / h - .42) * .7)
im *= (1 - .55 * np.clip(d - .2, 0, 1) ** 1.3)[..., None]
im = np.clip(im * 1.05, 0, 1)
# grain très fin, évite les aplats en escalier
im += np.random.default_rng(3).normal(0, .004, (h, w, 1)).astype(np.float32)
out = Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8))
if dst.endswith('.webp'):
    out.save(dst, quality=82, method=6)
else:
    out.save(dst)
