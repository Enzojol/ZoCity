# Les quatre tirages de la série (recadrés et passés) et la trame de la toile d'album.
# python3 affiches.py <dossier de plage.png et midi.png, rendus de plage.py> [noms…] : écrit dans affiches/photozo/
import os, sys
import numpy as np
from PIL import Image, ImageEnhance

ICI = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(ICI, '..', '..', 'img')
SORTIE = os.path.join(ICI, '..', '..', 'affiches', 'photozo')
rng = np.random.default_rng(4)
RENDUS, *NOMS = sys.argv[1:]

def fane(im):
    # Tirage légèrement passé : noirs relevés, teinte chaude, saturation en retrait.
    im = ImageEnhance.Color(im).enhance(.92)
    a = np.asarray(im).astype(np.float32) / 255
    a = a * .93 + np.array([.055, .038, .042])
    a = a * np.array([1.03, 1.0, .95]) + rng.normal(0, .007, a.shape[:2])[..., None]
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))

for nom, source, cadre, largeur, clair in (
    ('plage', None, (0, 110, 1800, 1260), 1700, 1.04),
    ('console', 'skills', (650, 94, 1430, 1080), 780, 1.0),
    ('midi', None, (0, 0, 1600, 1200), 1000, 1.0),
    ('plateau', 'quizzo', (388, 20, 1612, 882), 1000, 1.05),
):
    if NOMS and nom not in NOMS: continue
    im = Image.open(os.path.join(IMG, source + '.webp') if source else os.path.join(RENDUS, nom + '.png')).convert('RGB').crop(cadre)
    im = ImageEnhance.Brightness(im.resize((largeur, round(largeur * im.height / im.width)), Image.LANCZOS)).enhance(clair)
    fane(im).save(os.path.join(SORTIE, nom + '.webp'), quality=80, method=6)
    print(nom, im.size)

# Toile : fils croisés irréguliers, raccordable sur les quatre bords.
N = 512
def bruit(ex, ey):
    fx = np.fft.fftfreq(N)[None, :] * N; fy = np.fft.fftfreq(N)[:, None] * N
    f = np.fft.fft2(rng.normal(0, 1, (N, N))) * np.exp(-(fx / ex) ** 2 - (fy / ey) ** 2)
    b = np.real(np.fft.ifft2(f)); return b / b.std()

x = np.arange(N)
trame = np.sin(2 * np.pi * 128 * x / N)[None, :] * np.sin(2 * np.pi * 128 * x / N)[:, None]
if NOMS and 'toile' not in NOMS: sys.exit()
toile = .5 + .09 * trame + .085 * bruit(9, 140) + .085 * bruit(140, 9) + .045 * bruit(7, 7) + .035 * bruit(200, 200)
Image.fromarray((np.clip(toile, 0, 1) * 255).astype(np.uint8)).save(os.path.join(SORTIE, 'toile.webp'), quality=74, method=6)
