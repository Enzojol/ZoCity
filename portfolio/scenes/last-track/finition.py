# Courbe, halo, grain : de la lumière brute à l'image du site.
# Usage : python3 finition.py decor brut.png sortie.webp [qualité] [vignette]      ou      python3 finition.py lumiere brut.png sortie.webp [qualité] [qualité de la transparence]      ou      python3 finition.py objet brut.png sortie.webp [qualité] [halo] [cadre] [qualité de la transparence]
# Capot fermé : python3 finition.py fente capot-15.webp capot-dort.webp capot-blanc.webp capot-orange.webp
import os, sys, cv2
import numpy as np
from PIL import Image

EXPO, NOIR = 1.0, .0
def lire(f):
    i = cv2.imread(f, cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535; i[..., :3] = i[..., :3] ** 2 * 8; return i
def halo(c, forts):
    'la lumière déborde de ce qui brille : somme de flous de plus en plus larges'
    h, w = c.shape[:2]; vif = np.maximum(c - .55, 0); vif = np.minimum(vif, 4); r = np.zeros_like(c)
    for part, k in forts: r += k * cv2.GaussianBlur(vif, (0, 0), w * part)
    return r
def courbe(x):
    'par canal, comme une pellicule : l’orange garde sa teinte, les blancs s’arrondissent'
    x = np.maximum(x * EXPO - NOIR, 0); x = x * (2.51 * x + .03) / (x * (2.43 * x + .59) + .14)      # ACES, forme courte
    x = np.clip(x, 0, 1); return np.where(x <= .0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4, where=x > 0, out=np.zeros_like(x)) - .055)
def reteinte(s, sature=1.0):
    g = s[..., 0] * .114 + s[..., 1] * .587 + s[..., 2] * .299; return np.clip(g[..., None] + (s - g[..., None]) * sature, 0, 1)

def decor(src, dst, qualite=88, vignette=.42):
    c = lire(src)[..., :3]; c = c + halo(c, ((.004, .10), (.016, .06), (.05, .04)))
    s = reteinte(courbe(c), 1.04); h, w = s.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); d = np.hypot((x / w - .5) * 1.15, (y / h - .46)); s *= (1 - float(vignette) * np.clip((d - .38) / .4, 0, 1) ** 1.6)[..., None]
    nuit = np.array([.105, .055, .042], np.float32); s = nuit * (1 - s) * .42 + s                     # les noirs restent bleu nuit
    g = cv2.GaussianBlur(np.random.default_rng(3).normal(0, 1, (h, w)).astype(np.float32), (0, 0), .75); s += (g / g.std() * .0085 * (1 - .5 * s.mean(2)))[..., None]
    im = Image.fromarray((np.clip(s, 0, 1)[..., ::-1] * 255 + .5).astype(np.uint8)); 
    for q in range(int(qualite), 40, -3):
        im.save(dst, quality=q, method=6)
        if os.path.getsize(dst) < 196e3: break
    print(dst, im.size, os.path.getsize(dst) // 1000, 'Ko, qualité', q)

def lumiere(src, dst, qualite=70, alpha=90):
    'la lumière d’un seul tube : ce qui est sombre devient transparent, elle se pose sur le fond dans la page'
    c = lire(src)[..., :3]; s = np.clip((courbe(c + halo(c, ((.004, .10), (.016, .06), (.05, .04)))) - .05) / .95, 0, 1)
    A = s.max(2, keepdims=True) ** .8; im = np.dstack([np.where(A > .004, s / np.maximum(A, .004), 0)[..., ::-1], A])
    Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8)).save(dst, quality=int(qualite), alpha_quality=int(alpha), method=6); print(dst, os.path.getsize(dst) // 1000, 'Ko')

def objet(src, dst, qualite=82, force=1.6, cadre=None, alpha=90):
    'image détourée : le halo déborde du contour, porté par la transparence. cadre : x0,y0,x1,y1 en fractions'
    i = lire(src); a = np.clip(i[..., 3:], 0, 1); c = i[..., :3] * a; h = halo(c, ((.005, .10), (.02, .07), (.06, .035))) * float(force)
    s = courbe(c + h); v = courbe(h).max(2, keepdims=True); A = np.clip(a + (1 - a) * v, 0, 1)
    s = np.where(A > .002, s / np.maximum(A, .002), 0); im = np.dstack([np.clip(s, 0, 1)[..., ::-1], A])
    if cadre:
        x0, y0, x1, y1 = (float(v) for v in cadre.split(',')); H, W = im.shape[:2]; im = im[round(y0 * H):round(y1 * H), round(x0 * W):round(x1 * W)]
    Image.fromarray((im * 255 + .5).astype(np.uint8)).save(dst, quality=int(qualite), alpha_quality=int(alpha), method=6); print(dst, im.shape[1::-1], os.path.getsize(dst) // 1000, 'Ko')

def fente(claire, eteinte, blanche, orange):
    'capot fermé : ce que la lumière ajoute à la vue éteinte, partagé en une part blanche et une part orange'
    c, e = (np.asarray(Image.open(f).convert('RGBA')).astype(np.float32) / 255 for f in (claire, eteinte)); p = lambda i: np.dstack([i[..., :3] * i[..., 3:], i[..., 3:]])
    plus = np.clip(p(c) - p(e), 0, 1); r, b = c[..., 0], c[..., 2]; m = cv2.GaussianBlur(np.clip((r - b) / np.maximum(r, .02) * 2.4 - .35, 0, 1), (0, 0), 2)[..., None]
    for part, dst in ((1 - m, blanche), (m, orange)):
        q = plus * part; a = np.maximum(q[..., 3:], q[..., :3].max(2, keepdims=True)); im = np.dstack([np.where(a > .004, q[..., :3] / np.maximum(a, .004), 0), a])
        Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8)).save(dst, quality=30, alpha_quality=85, method=6); print(dst, os.path.getsize(dst) // 1000, 'Ko')

if __name__ == '__main__':
    globals()[sys.argv[1]](*sys.argv[2:])
