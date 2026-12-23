# Étalonnage et export des pièces des affiches : python3 finir.py <dossier des rendus> <affiches/quizzo>
# L'objet posé sur le décor (voir revision.py) : python3 finir.py revision <dossier> <affiches/quizzo/revision.webp>
import os, sys
import numpy as np
from PIL import Image, ImageFilter


def revision(dossier, sortie):
    """Même étalonnage que le décor, puis détourage par différence : objet et ombre, sans le fond."""
    ici = os.path.dirname(os.path.abspath(__file__))
    for n in ('avec', 'sans'):
        sys.argv = ['', os.path.join(dossier, n + '.png'), os.path.join(dossier, n + '-fini.png')]
        exec(open(os.path.join(ici, 'finition.py')).read(), {})
    # la fenêtre de revision.py, à l'échelle double
    cadre = tuple(2 * v for v in (1040, 440, 1300, 820))
    avec, sans = (Image.open(os.path.join(dossier, n + '-fini.png')).crop(cadre).filter(ImageFilter.GaussianBlur(.6)) for n in ('avec', 'sans'))
    ecart = np.abs(np.asarray(avec, np.float32) - np.asarray(sans, np.float32)).max(-1) / 255
    alpha = Image.fromarray((np.clip((ecart - .02) / .07, 0, 1) * 255).astype(np.uint8))
    alpha = alpha.filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.6))
    im = Image.open(os.path.join(dossier, 'avec-fini.png')).crop(cadre)
    x, y = np.meshgrid(np.arange(im.width), np.arange(im.height))
    bord = np.clip(np.minimum.reduce([x, y, im.width - 1 - x, im.height - 1 - y]) / 24, 0, 1)
    im.putalpha(Image.fromarray((np.asarray(alpha) * bord).astype(np.uint8)))
    im.save(sortie, quality=84, method=6, alpha_quality=90)


if sys.argv[1] == 'revision':
    revision(*sys.argv[2:4])
    sys.exit()

src, dst = sys.argv[1:3]
os.makedirs(dst, exist_ok=True)


def etalonne(im, sature, gain, grain):
    x = np.asarray(im.convert('RGB')).astype(np.float32) / 255
    g = (x * np.array([.2126, .7152, .0722], np.float32)).sum(-1, keepdims=True)
    x = (g + (x - g) * sature) * np.array(gain, np.float32)
    x += np.random.default_rng(3).normal(0, grain, x.shape[:2] + (1,)).astype(np.float32)
    return Image.fromarray((np.clip(x, 0, 1) * 255 + .5).astype(np.uint8))


for nom in sorted(os.listdir(src)):
    if not nom.endswith('.png'):
        continue
    n = nom[:-4]
    im = Image.open(os.path.join(src, nom))
    q = 80
    if n.startswith('escalier'):
        im, q = etalonne(im, 1.12, (1.05, 1.02, .96), .006), 82
    elif n == 'mur':
        im, q = etalonne(im, 1.08, (1.03, 1.0, .93), .007), 74
    im.save(os.path.join(dst, n + '.webp'), quality=q, method=6, alpha_quality=88)
