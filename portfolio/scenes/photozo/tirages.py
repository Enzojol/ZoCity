# Prépare les tirages du décor (recadrage, virage, bord crème) à partir des rendus de ce dépôt.
# python3 tirages.py <dossier de voile.png et midi.png, rendus de plage.py> <dossier des textures>
import os, sys
from PIL import Image, ImageEnhance
import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(ICI, '..', '..', 'img')
RENDUS, TEX = sys.argv[1:3]
os.makedirs(TEX, exist_ok=True)
rng = np.random.default_rng(4)
BORD = .05

def fane(im, force=1.0):
    # Tirage légèrement passé : noirs relevés, teinte chaude, saturation en retrait.
    im = ImageEnhance.Color(im).enhance(1 - .14 * force)
    a = np.asarray(im).astype(np.float32) / 255
    a = a * (1 - .10 * force) + np.array([.085, .06, .062]) * force
    a = a * np.array([1.03, 1.0, .95])
    a += rng.normal(0, .010, a.shape[:2])[..., None]
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))

def tirage(nom, im, larg=1100, papier=(243, 234, 214), virage=fane):
    # Ajoute la marge crème.
    b = int(larg * BORD); h = int((larg - 2 * b) * im.height / im.width) + 2 * b
    fond = np.ones((h, larg, 3), np.float32) * np.array(papier) + rng.normal(0, 1.2, (h, larg))[..., None]
    out = Image.fromarray(np.clip(fond, 0, 255).astype(np.uint8))
    out.paste(virage(im).resize((larg - 2 * b, h - 2 * b), Image.LANCZOS), (b, b))
    out.save(os.path.join(TEX, nom + '.png'))
    print(nom, out.size, round(h / larg, 4))

voile = Image.open(os.path.join(RENDUS, 'voile.png')).convert('RGB')
tirage('voile', voile, 1300)
# Même cadrage, sans virage : c'est l'image fusionnée.
tirage('net', voile, 1300, (250, 243, 226), lambda im: ImageEnhance.Color(im).enhance(1.6).point(lambda v: 255 * (v / 255) ** 1.35))
tirage('midi', Image.open(os.path.join(RENDUS, 'midi.png')).convert('RGB'))
# Le dernier nombre rend au bleu ce que la lampe chaude lui prend.
for nom, source, cadre, bleu in (
    ('ville', 'zocity', (560, 90, 1660, 830), 1),
    ('veille', 'last-track', (610, 60, 1310, 890), 1.8),
    ('plateau', 'quizzo', (388, 20, 1612, 882), 1),
    ('console', 'skills', (540, 60, 1580, 1040), 1),
):
    r, v, b = Image.open(os.path.join(IMG, source + '.webp')).convert('RGB').crop(cadre).split()
    tirage(nom, Image.merge('RGB', (r, v.point(lambda x: x * (1 + (bleu - 1) * .2)), b.point(lambda x: x * bleu))))
