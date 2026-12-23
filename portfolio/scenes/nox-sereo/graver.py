"""Grave un rendu 3D : tailles qui suivent la forme (coupes du volume par des plans), épaisseur réglée par la lumière."""
import numpy as np, cv2
ENCRE, VELIN, GAUDE, OR, GARANCE, GUEDE, VERT = [np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], 'f4') / 255 for h in ('17100f', 'f1e4c8', 'd9a93a', 'e0b352', 'a8322d', '2b3f7a', '3f6b4e')]
def hexa(h): return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], 'f4') / 255
def flou(a, s): return cv2.GaussianBlur(a, (0, 0), s) if s > 0 else a
def bruit(h, w, taille, graine=0):
    r = np.random.RandomState(graine); n = cv2.resize(r.rand(int(h / taille) + 3, int(w / taille) + 3).astype('f4'), (w, h), interpolation=cv2.INTER_CUBIC); return n * 2 - 1
def rampe(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def flou_masque(a, m, s):
    m = m.astype('f4'); return flou(a * m, s) / np.maximum(flou(m, s), 1e-4)

def tailles(phi, ton, pas, masque=None, tremble=.35, graine=1, mini=.35, plein=.92):
    """phi : coordonnée continue ; ton 0..1 : part d'encre ; pas : écart des lignes en pixels. Rend la couverture 0..1."""
    h, w = phi.shape; gy, gx = np.gradient(phi); g = np.sqrt(gx * gx + gy * gy); g = np.minimum(g, np.percentile(g[masque] if masque is not None else g, 99.5))
    g = np.maximum(flou_masque(g, masque, pas * .6) if masque is not None else flou(g, pas * .6), 1e-7)
    lf = -np.log2(g * pas); k = np.floor(lf); fr = lf - k                       # octave : l'écart reste proche du pas, quelle que soit la pente
    u = phi * np.exp2(k + 1) + tremble * bruit(h, w, pas * 7, graine) * .5 + tremble * .25 * bruit(h, w, pas * 2.2, graine + 1)
    n = np.round(u); dist = np.abs(u - n) / (g * np.exp2(k + 1)); impair = (n.astype('i8') % 2) != 0
    ecart = pas * np.exp2(fr) ; e2 = rampe(.25, .9, fr)                                        # la ligne intercalaire naît dans les zones étirées
    demi = np.clip(ton, 0, plein) * ecart / 2 / (1 + e2) ; demi = np.where(impair, demi * e2, demi) * (1 + .18 * bruit(h, w, pas * 1.4, graine + 2))
    c = np.clip(demi - dist + .5, 0, 1); return np.where(demi < mini, c * np.clip(demi / mini, 0, 1) ** 2, c)

def contours(ID, N, P, cam, ep=2.2, pli=.55):
    """Bords d'objets, ruptures de profondeur et arêtes."""
    z = np.linalg.norm(P - cam[:3, 3], axis=-1); z = np.where(ID > 0, z, 12.)
    e = np.zeros(ID.shape, 'f4')
    for dx, dy in ((1, 0), (0, 1)):
        r = lambda a: np.roll(a, (-dy, -dx), (0, 1))
        e = np.maximum(e, (ID != r(ID)).astype('f4')); e = np.maximum(e, (np.abs(z - r(z)) > .012 * z).astype('f4'))
        e = np.maximum(e, pli and rampe(pli, pli + .3, 1 - (N * r(N)).sum(-1)) * (ID > 0))
    e[:, -1] = e[-1] = 0; h, w = ID.shape
    ep = ep * (1 + .35 * bruit(h, w, 60, 9)); d = cv2.distanceTransform((e < .5).astype('u1'), cv2.DIST_L2, 5)
    return np.clip(ep / 2 - d + .5, 0, 1)
def pose(im, couleur, a):
    return im + (np.asarray(couleur, 'f4') - im) * a[..., None]
def teinture(h, w, force=.10, graine=5):
    """Pigment inégal : bain de teinture, fil de la toile."""
    b = bruit(h, w, 180, graine) * .5 + bruit(h, w, 40, graine + 1) * .3; return 1 + force * b
def ecrire(nom, im, q=70, alpha=None):
    from PIL import Image
    a = (np.clip(im, 0, 1) * 255 + .5).astype('u1')
    if alpha is not None: a = np.dstack([a, (np.clip(alpha, 0, 1) * 255 + .5).astype('u1')])
    Image.fromarray(a).save(nom, quality=q, method=6)
