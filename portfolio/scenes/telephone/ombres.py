# Réunit les deux ombres rendues par telephone.py : python3 ombres.py <préfixe> <sortie.webp>
# À gauche le socle, à droite le combiné ; couleur de l'ombre et opacité, prêtes à poser sur n'importe quel fond.
import sys
import numpy as np
from PIL import Image

pre, dst = sys.argv[1:3]
vide = np.load(f'{pre}-vide.npy')
cases = []


def flouter(p, r):
    n = np.arange(-int(3 * r), int(3 * r) + 1)
    g = np.exp(-n * n / (2 * r * r))
    for axe in (0, 1):
        p = np.apply_along_axis(np.convolve, axe, p, g / g.sum(), 'same')
    return p


y, x = np.mgrid[-1:1:512j, -1:1:512j].astype(np.float32)
# La coque teinte sa lumière en bleu ; les capsules du combiné, en rose à gauche et en jaune à droite
k = np.clip(x * 1.4 + .5, 0, 1)[..., None]
capsules = (1 - k) * np.array([1, .22, .5]) + k * np.array([1, .68, .1])
fumee = np.array([.24, .34, .86])
# net au contact, puis un halo ; force de chacun
for nom, couleur, teinte, net, halo in (('socle', fumee, .4, (4, .62), (17, .5)), ('combine', capsules, .62, (13, .2), (24, .34))):
    t = np.clip(np.load(f'{pre}-{nom}.npy') / vide, 0, 1)
    t = t ** (1 / 2.2)
    gris = t.mean(-1, keepdims=True)
    t = np.clip(gris + (t - gris) * 3.4, 0, 1)
    a = np.clip((1 - t.min(-1) - .03) / .97, 0, 1)
    a *= np.clip((1 - np.hypot(x, y)) * 5, 0, 1)
    c = np.clip((t - (1 - a[..., None])) / np.maximum(a[..., None], .02), 0, 1)
    c = c * (1 - teinte) + couleur * teinte
    # flou en couleur prémultipliée, pour ne pas salir les bords
    p = np.dstack([c * a[..., None], a])
    p = flouter(p, net[0]) * net[1] + flouter(p, halo[0]) * halo[1]
    p[..., :3] /= np.maximum(p[..., 3:], .004)
    cases.append(Image.fromarray((np.clip(p, 0, 1) * 255 + .5).astype(np.uint8)).resize((256, 256), Image.LANCZOS))
out = Image.new('RGBA', (512, 256))
for i, c in enumerate(cases):
    out.paste(c, (i * 256, 0))
out.save(dst, quality=80, method=6)
fond = Image.new('RGBA', out.size, 'white')
fond.alpha_composite(out)
fond.convert('RGB').save(f'{pre}-apercu.png')
