"""Recule la ville vers le bas du cadre pour laisser le ciel au titre. Le ciel ajouté prolonge celui des bords."""
import os
from PIL import Image, ImageFilter, ImageOps

ICI = os.path.dirname(os.path.abspath(__file__))
L, H, ECHELLE = 1920, 1080, .82
im = Image.open(os.path.join(ICI, 'original.webp')).convert('RGB').resize((round(L * ECHELLE), round(H * ECHELLE)), Image.LANCZOS)
w, h = im.size
x, y = (L - w) // 2, H - h
fond = Image.new('RGB', (L, H))
miroir, tete = ImageOps.mirror(im), ImageOps.flip(im)
coin = ImageOps.flip(miroir)
for i, (a, b) in enumerate(((miroir, coin), (im, tete), (miroir, coin))):
    px = x + (i - 1) * w
    fond.paste(a, (px, y))
    fond.paste(b, (px, y - h))
fond = fond.filter(ImageFilter.GaussianBlur(16))
# Raccord progressif sur les bords gauche, droit et haut
masque = Image.new('L', (w, h), 255)
f = 60
for k in range(f):
    v = round(255 * k / f)
    masque.paste(v, (k, k, k + 1, h)); masque.paste(v, (w - k - 1, k, w - k, h)); masque.paste(v, (k, k, w - k, k + 1))
fond.paste(im, (x, y), masque)
fond.save(os.path.join(ICI, '..', '..', 'img', 'zocity.webp'), quality=88, method=6)
