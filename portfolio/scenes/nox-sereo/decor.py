"""Le décor du site : ciel au burin, lune et constellations, dessinés au double puis réduits. decor.py <sortie.webp> [qualité]
Une vitre n'en montre que le milieu (x .33 à .67), un téléphone moins encore (x .37 à .63) : la lune et le nom y tiennent.
À l'ouverture l'image se reflète sous son bord bas : rien de géométrique n'y touche, sinon le reflet dessine des figures."""
import sys, numpy as np, cv2; from PIL import Image; from graver import *; from astres_app import peindre
W, H, E = 1920, 1080, 2; w, h = W * E, H * E; R = np.random.RandomState(19)
COTE, GAUCHE, HAUT = 464, 795, 196                                               # le halo de la lune, dont les étoiles s'écartent
LUNE, TAILLE = (1012, 374), 4.75                                                  # la lune : son centre, pixels par unité
NOM = (.355, .645, .625, .875)                                                   # place du nom, sans étoile ni taille forte
CHARIOT, REINE = [(0, 0), (62, 14), (104, 46), (146, 76), (150, 130), (222, 146), (232, 90), (146, 76)], [(0, 0), (46, 56), (88, 18), (134, 74), (180, 28)]
CROIX, LYRE, BAS, BAS2 = [(0, 0), (60, 36), (120, 72), (186, 112)], [(0, 0), (22, 66), (66, 84), (52, 20), (0, 0)], [(0, 0), (74, -26), (128, 6)], [(0, 0), (40, 30), (112, 22), (190, 44)]
FIGURES = [(.568, .052, 1.62, CHARIOT), (.045, .50, 1.4, REINE), (.255, .48, 1.0, CROIX), (.400, .125, .9, LYRE), (.576, .335, .95, LYRE), (.386, .925, 1, BAS), (.533, .902, 1, BAS2), (.80, .30, 1.5, REINE), (.22, .10, 1.2, CROIX[::-1])]

def etoile(im, x, y, z):
    """Huit branches ; chacune a une face claire et une face sombre"""
    r = int(32 * z * E) + 3; X, Y = int(x * E), int(y * E); x0, y0 = max(0, X - r), max(0, Y - r); coin = im[y0:Y + r, x0:X + r]
    if not coin.size: return
    S = 4; hh, ww = coin.shape[:2]; faces = []
    for angle, L, l in ((45, 17, 4.6), (0, 25, 5.6)):
        for k in range(4):
            a = np.radians(angle + k * 90); tour = lambda q: (np.array([(u * np.cos(a) - v * np.sin(a), u * np.sin(a) + v * np.cos(a)) for u, v in q]) * z * E + (x * E - x0, y * E - y0)) * S
            faces += [(tour([(0, 0), (-l, -l), (0, -L)]), 'ffdc84'), (tour([(0, 0), (l, -l), (0, -L)]), 'b57a26')]
    def masque(polys, trait=0):
        m = np.zeros((hh * S, ww * S), 'u1')
        for p in polys:
            q = np.round(p * 16).astype('i4'); cv2.fillConvexPoly(m, q, 255, cv2.LINE_AA, 4)
            if trait: cv2.polylines(m, [q], True, 255, trait, cv2.LINE_AA, 4)
        return cv2.resize(m, (ww, hh), interpolation=cv2.INTER_AREA).astype('f4') / 255
    coin[:] = pose(coin, ENCRE, masque([p for p, _ in faces], max(1, round(3.6 * z * E * S))))
    for lot in (faces[:8], faces[8:]):
        for c in ('b57a26', 'ffdc84'): coin[:] = pose(coin, hexa(c), masque([p for p, k in lot if k == c]))

X, Y = np.meshgrid(np.arange(w, dtype='f4'), np.arange(h, dtype='f4')); x, y = X / w, Y / h
cx, cy = (GAUCHE + COTE * .40) / W, (HAUT + COTE * .5) / H; loin = np.hypot((x - cx) * W / H, y - cy)
halo = np.exp(-(loin / .34) ** 2)
fond = hexa('121947') + (hexa('2a3c95') - hexa('121947')) * rampe(-.05, 1.05, y)[..., None]; fond = fond + (hexa('4a5cb4') - fond) * (.42 * halo)[..., None]
fond *= teinture(h, w, .10)[..., None]
# tailles : elles s'épaississent vers le zénith, s'effilent près de la lune et derrière le nom
nx = np.maximum(np.maximum(NOM[0] - x, x - NOM[1]) * W / H, 0); ny = np.maximum(np.maximum(NOM[2] - y, y - NOM[3]), 0); pres = np.exp(-((nx ** 2 + ny ** 2) / .0035))
nues = bruit(h, w, 620, 3) * .5 + bruit(h, w, 230, 4) * .3
ton = np.clip(.50 - .27 * y + .17 * nues * (1 - pres) - .30 * halo - .10 * pres, .07, .62)
houle = 16 * np.sin(X / 760 + 1.3 * np.sin(Y / 520)) + 9 * np.sin(X / 290 + Y / 410)
im = pose(fond, hexa('080c28'), tailles((Y + houle) * (8 / 11.4) * .99, ton, 11.4, tremble=.22, graine=7) * .9)

hors = lambda a, b: not (NOM[0] < a < NOM[1] and NOM[2] < b < NOM[3]) and not (a < .20 and b < .115) and not (.36 < a < .53 and b < .115) and np.hypot((a - cx) * W / H, b - cy) > .27
def ligne(pts, r, couleur, a):
    m = np.zeros((h, w), 'u1')
    for p in pts: cv2.circle(m, tuple(int(v * E * 16) for v in p), int(r * E * 16), 255, -1, cv2.LINE_AA, 4)
    global im; im = pose(im, couleur, m.astype('f4') / 255 * a)
sable = [(a, b, k) for a, b, k in R.rand(300, 3) if hors(a, b)]
for bas, haut, r, a in ((0, .4, 1.1, .5), (.4, .7, 1.6, .7), (.7, .86, 2.2, .92)): ligne([(a_ * W, b * H) for a_, b, k in sable if bas <= k < haut], r, VELIN, a)
grandes = []
for fx, fy, z, p in FIGURES:
    q = [(fx * W + a * z, fy * H + b * z) for a, b in p]; pas_ = []
    for (a, b), (c, d) in zip(q, q[1:]): L = np.hypot(c - a, d - b); pas_ += [(a + (c - a) * t / L, b + (d - b) * t / L) for t in np.arange(0, L, 10)]
    ligne(pas_, 1.25, VELIN, .72); grandes += [(a, b, (1.15, .70, .9)[i % 3]) for i, (a, b) in enumerate(dict.fromkeys(q))]
for a, b, k in sable:
    if k >= .86 and .04 < b < .95 and all(np.hypot(a * W - u, b * H - v) > 46 for u, v, _ in grandes): etoile(im, a * W, b * H, .48)
for g in grandes: etoile(im, *g)
print('éclats :', ' '.join(f'{a / H:.3f},{b / H:.3f}' for a, b, z in grandes if z > 1))

C = int(96 * TAILLE * E); l, al = peindre('lune', C, C, TAILLE * E, C / 2, C / 2, sur=2, ampli=.35, gras=.86)
l *= teinture(C, C, .07)[..., None]; X0, Y0 = int(LUNE[0] * E - C / 2), int(LUNE[1] * E - C / 2); s, t = slice(Y0, Y0 + C), slice(X0, X0 + C)
im[s, t] += (l - im[s, t]) * al[..., None]
im = cv2.resize(np.clip(im, 0, 1).astype('f4'), (W, H), interpolation=cv2.INTER_AREA)
Image.fromarray((im * 255 + .5).astype('u1')).save(sys.argv[1], quality=int((sys.argv + ['60'])[2]), method=6)
