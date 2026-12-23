"""Prépare les images du corps pour le site.   python3 alleger.py <dossier des PNG> [nom ...]

Les PNG sont rendus par le moteur 3D de l'application ; ni eux ni le modèle ne sont fournis dans ce dépôt.
Le verre est translucide partout : une transparence sans perte pèserait trois fois le reste. Chaque image
devient donc deux WebP ordinaires, sa couleur (<nom>.webp) et sa transparence en gris (<nom>-m.webp),
que la feuille de style réunit avec un masque de luminance.
"""
import os, sys
import cv2, numpy as np
from PIL import Image
ICI = os.path.dirname(os.path.abspath(__file__)); SITE = os.path.join(ICI, '../../affiches/gymzo/')
source, *noms = sys.argv[1:]

def lire(nom):
    if nom != 'jours': return Image.open(os.path.join(source, nom + '.png')).convert('RGBA')
    # le corps nu, puis lundi à samedi, côte à côte
    bande = [lire(f'jour-{n}') for n in range(7)]; l, h = bande[0].size
    tout = Image.new('RGBA', (l * 7, h))
    for n, im in enumerate(bande): tout.paste(im, (l * n, 0))
    return tout

def prolonger(im):
    """Étend la couleur sous les zones vides, pour qu'aucun bord sombre ne passe à travers le masque."""
    a = np.asarray(im).astype(np.float32); A = a[..., 3:] / 255; c = a[..., :3] * A; C, W = c.copy(), A.copy()
    for s in (1, 3, 9, 27, 81):
        vide = W <= .03; C = np.where(vide, cv2.GaussianBlur(c, (0, 0), s), C); W = np.where(vide, cv2.GaussianBlur(A, (0, 0), s)[..., None], W)
    return Image.fromarray(np.uint8(np.clip(C / np.maximum(W, 1e-3), 0, 255)))

# nom : échelle, qualité de la couleur, sa réduction, qualité de la transparence
REGLAGES = {'jours': (.9, 30, .7, 32), 'dimanche': (.9, 34, 1, 36), 'lundi': (1, 34, 1, 34), 'note': (.92, 34, .62, 34),
            'fait': (.9, 34, .62, 34), 'fin': (.94, 34, .9, 32)}
for nom in noms or REGLAGES:
    im = lire(nom); e, qc, r, qm = REGLAGES[nom]; total = 0
    taille = lambda k: (round(im.width * k), round(im.height * k))
    for suffixe, x, k, q in (('', prolonger(im), e * r, qc), ('-m', im.getchannel('A'), e, qm)):
        f = f'{SITE}{nom}{suffixe}.webp'; x.resize(taille(k), Image.LANCZOS).save(f, quality=q, method=6); total += os.path.getsize(f)
    print(nom, taille(e), total // 1000, 'Ko')
