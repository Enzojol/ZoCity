# Étalonne et encode les images des affiches 1 à 5. python3 finir-affiches.py <dossier de travail>/aff <affiches/skills>
import sys, os
import numpy as np
from PIL import Image, ImageFilter
E, S = sys.argv[1:3]


def etalonner(im):
    p = np.asarray(im.convert('RGBA'), float) / 255
    c = p[..., :3]
    g = (c @ [.2126, .7152, .0722])[..., None]
    c = np.clip(g + (c - g) * 1.10, 0, 1)
    c = c * .74 + (c * c * (3 - 2 * c)) * .26
    return Image.fromarray((np.dstack([c, p[..., 3]]) * 255 + .5).astype(np.uint8))


def ecrire(im, nom, poids):
    for q in range(88, 30, -3):
        im.save(f'{S}/{nom}.webp', quality=q, alpha_quality=80, method=6)
        if os.path.getsize(f'{S}/{nom}.webp') < poids * 1000:
            break
    print(nom, im.size, q, os.path.getsize(f'{S}/{nom}.webp') // 1000)


for n, ko in (('etagere-l', 112), ('etagere-p', 112)):
    ecrire(etalonner(Image.open(f'{E}/{n}.png')).convert('RGB').filter(ImageFilter.UnsharpMask(.8, 40, 2)), n, ko)
for n, ko in (('plateau-l', 170), ('plateau-p', 130)):
    ecrire(etalonner(Image.open(f'{E}/{n}.png')).convert('RGB'), n, ko)
for n, ko in (('papier-l', 40), ('papier-p', 40)):
    ecrire(Image.open(f'{E}/{n}.png'), n, ko)
# Avec et sans : même cadrage, rogné sur ce qui se voit
A, B = (Image.open(f'{E}/{n}.png').convert('RGBA') for n in ('avec', 'sans'))
b = [f(x) for f, x in zip((min, min, max, max), zip(A.getbbox(), B.getbbox()))]
m = min(b[0], A.width - b[2])  # la couture reste au milieu
for n, i in (('avec', A), ('sans', B)):
    i = etalonner(i.crop((m, b[1], A.width - m, b[3])))
    ecrire(i.resize((1500, round(1500 * i.height / i.width)), Image.LANCZOS), n, 62)
for f in 'lp':
    for n in ('etiquette', 'face', 'carte', 'dos', 'vis'):
        i = etalonner(Image.open(f'{E}/eclate-{f}-{n}.png'))
        x0, y0, x1, y1 = i.getbbox()
        W, H = i.size
        print(f'{f} {n}: left:{x0 / W:.2%};top:{y0 / H:.2%};width:{(x1 - x0) / W:.2%}')
        ecrire(i.crop((x0, y0, x1, y1)), f'{f}-{n}', {'carte': 66, 'vis': 8}.get(n, 36))
