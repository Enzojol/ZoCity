"""Les trois passes maîtresses sans Blender, sous la même lumière que platre.py.

Pour un monde dessiné à plat :      python3 relief.py hauteur <carte.png> <sortie> [hauteur en pixels, 40]
Pour des passes d'un autre moteur : python3 relief.py passes <normale.png> <profondeur.png> <sortie> [épaisseur en pixels, 400] [occlusion.png]

Dans un script, on compose d'abord la carte :
    from relief import *
    h = toile(); h = poser(h, masque, bomber(masque, 26, 90)); h += gaufrer(dessin, 1.6); eclairer(h, sortie)
Une hauteur se compte en pixels d'une image 1920 x 1080, vers le spectateur. Clair = près.
Les passes reçues ont la forme de celles de platre.py : normale R droite, V haut, B caméra ; profondeur 0 loin, 1 près, linéaire.
"""
import os, sys
import cv2
import numpy as np

np.seterr(all='ignore')     # fausses alertes de numpy sur Mac dans les produits de matrices

L, H = 1920, 1080
LUMIERE = np.array([-.55, .62, .56]); LUMIERE = LUMIERE / np.linalg.norm(LUMIERE)
REBOND = np.array([.55, -.35, .75]); REBOND = REBOND / np.linalg.norm(REBOND)
# Mêmes énergies que platre.py, en luminance renvoyée par un plâtre d'albédo .82
SOLEIL, CIEL, RETOUR, ANGLE = .82 * 3.95 / np.pi, .82 * .17, .82 * .40 / np.pi, np.radians(11 / 2)


def tirage(x):
    """Doit rester égale à platre.tirage."""
    x = np.maximum(x, 0); e = .55
    x = np.where(x < e, x, e + (1 - e) * (1 - np.exp(-np.maximum(x - e, 0) / (1 - e))))
    return np.where(x <= .0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)


def poser_blanc(x, pose):
    """Doit rester égale à platre.poser_blanc."""
    k = float(np.clip(.827 / max(np.percentile(x, 75), 1e-3), .62, 1.35)) if pose == 'auto' else float(pose)
    print(f'Pose : x {k:.2f}' + (', en butée : la lumière est bouchée, ou presque rien ne la reçoit' if k in (.62, 1.35) else '')); return x * k


# ─── Composer une carte de hauteur ───────────────────────────────────────────

toile = lambda: np.zeros((H, L), np.float32)
flou = lambda a, s: cv2.GaussianBlur(a.astype(np.float32), (0, 0), s, borderType=cv2.BORDER_REPLICATE) if s else a.astype(np.float32)


def lire(chemin, gris=True):
    a = cv2.imread(chemin, cv2.IMREAD_UNCHANGED)
    if a is None: raise SystemExit(f'Introuvable : {chemin}')
    a = a.astype(np.float32) / (65535 if a.dtype == np.uint16 else 255 if a.dtype == np.uint8 else 1)
    if a.ndim == 3: a = a[..., :3] @ np.float32([.0722, .7152, .2126]) if gris else a[..., 2::-1]
    return a


def bomber(masque, hauteur, rayon, profil=2.0, lisse=1.2):
    """Gonfle une forme plate comme un galet : la hauteur monte du bord jusqu'à `rayon` pixels à l'intérieur."""
    d = cv2.distanceTransform((masque > .5).astype(np.uint8), cv2.DIST_L2, 5) - .5
    t = np.clip(d / rayon, 0, 1); return flou(hauteur * (1 - (1 - t) ** profil) ** (1 / profil), lisse) * (masque > .02)


def poser(fond, masque, dessus, bord=1.0):
    """Pose une forme sur ce qui existe : elle garde sa propre hauteur au-dessus du point le plus haut qu'elle couvre en moyenne."""
    m = flou(masque.astype(np.float32), bord); assise = float(fond[masque > .5].mean()) if (masque > .5).any() else 0
    return fond * (1 - m) + (assise + dessus) * m


def gaufrer(gris, hauteur=1.6, adoucir=.8):
    """Un dessin imprimé devient un relief très bas : clair en bosse, sombre en creux."""
    return hauteur * (flou(gris, adoucir) - float(np.median(gris)))


def grain(hauteur=.10, taille=7, graine=3):
    r = np.random.default_rng(graine); a = sum(flou(r.standard_normal((H, L)), taille / 2 ** k) * taille / 2 ** k * .6 ** k for k in range(3)); return hauteur * a / a.std()


# ─── Éclairer ────────────────────────────────────────────────────────────────

def pente(h):
    """Normales d'une carte de hauteur. En image y descend, dans la normale il monte."""
    gx = cv2.Scharr(h, cv2.CV_32F, 1, 0, scale=1 / 32, borderType=cv2.BORDER_REPLICATE); gy = cv2.Scharr(h, cv2.CV_32F, 0, 1, scale=1 / 32, borderType=cv2.BORDER_REPLICATE)
    n = np.dstack([-gx, gy, np.ones_like(h)]); return n / np.linalg.norm(n, axis=-1, keepdims=True)


def decaler(h, dx, dy):
    return cv2.warpAffine(h, np.float32([[1, 0, dx], [0, 1, dy]]), h.shape[::-1], flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)


def ombre(h, longueur=700):
    """Part de la fenêtre que voit chaque point : on marche vers elle, la pénombre s'élargit avec la distance.
    Une carte de hauteur ignore ce qu'il y a derrière un objet mince : l'ombre s'efface donc à l'approche de `longueur`."""
    plan = np.hypot(*LUMIERE[:2]); ux, uy, monte = LUMIERE[0] / plan, -LUMIERE[1] / plan, LUMIERE[2] / plan
    alt = np.arctan(monte); vu = np.ones_like(h); d = 1.5; bout = min(longueur, float(h.max() - h.min()) / monte + 2)
    while d < bout:
        e = decaler(h, ux * d, uy * d) - h; v = np.clip((alt + ANGLE - np.arctan2(e, d)) / (2 * ANGLE), 0, 1)
        v = 1 - (1 - v) * min(1, 2 * (1 - d / longueur))
        vu = np.minimum(vu, v); d = d * 1.045 + .5
    return vu * vu * (3 - 2 * vu)


def horizon(h, n, portee=260, directions=16):
    """Ciel reçu : pour chaque direction, la hauteur de l'horizon. Rend (éclairement du ciel, part ouverte)."""
    ciel, ouvert = np.zeros_like(h), np.zeros_like(h)
    for k in range(directions):
        a = 2 * np.pi * (k + .5) / directions; ux, uy = np.cos(a), -np.sin(a); s = np.zeros_like(h); d = 2.0
        while d < portee:
            e = decaler(h, ux * d, uy * d) - h; s = np.maximum(s, e / np.hypot(e, d)); d = d * 1.5 + 1
        clair = .8 + .45 * (np.cos(a) * LUMIERE[0] + np.sin(a) * LUMIERE[1]) * .7 + .45 * LUMIERE[2] * .6
        penche = np.clip(1 + .9 * (n[..., 0] * np.cos(a) + n[..., 1] * np.sin(a)), 0, 2)
        ciel += (1 - s * s) * clair * penche; ouvert += 1 - s * s
    return ciel / directions, ouvert / directions


def eclairer(h, sortie, n=None, occlusion=None, avec_grain=True, longueur=700, pose='auto'):
    """Écrit platre.png, normale.png et profondeur.png."""
    h = h.astype(np.float32); fait_main = n is None
    if avec_grain and fait_main: h = h + grain()
    if fait_main: n = pente(h)
    vu, (ciel, ouvert) = ombre(h, longueur), horizon(flou(h, .7), n)
    if occlusion is not None: ciel, ouvert = ciel * occlusion, ouvert * occlusion
    direct = SOLEIL * np.clip(n @ LUMIERE.astype(np.float32), 0, 1) * vu; rebond = RETOUR * np.clip(n @ REBOND.astype(np.float32), 0, 1) * (.35 + .65 * ouvert)
    e = direct + CIEL * ciel + rebond
    # Un rebond entre voisins : un creux blanc n'est jamais noir
    e = e + .82 * (1 - ouvert) * (.6 * flou(e, 14) + .4 * flou(e, 60)); e = .88 * e + .12 * flou(e, 1.6)
    p = tirage(poser_blanc(e, pose)); lo, hi = float(h.min()), float(h.max()); prof = (h - lo) / max(hi - lo, 1e-6)
    os.makedirs(sortie, exist_ok=True); seize = lambda a: np.clip(a * 65535 + .5, 0, 65535).astype(np.uint16)
    n = n.copy(); n[..., 2] = np.maximum(n[..., 2], .02); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    for nom, a in (('platre', p), ('normale', (n * .5 + .5)[..., ::-1]), ('profondeur', prof)): cv2.imwrite(f'{sortie}/{nom}.png', seize(a))
    print('Plâtre, centiles 1 5 25 50 75 95 99 :', np.percentile(p, [1, 5, 25, 50, 75, 95, 99]).round(3)); return p


def depuis_passes(normale, profondeur, sortie, epaisseur=400, occlusion=None, longueur=180):
    n = lire(normale, False) * 2 - 1; n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-4); h = lire(profondeur) * epaisseur
    if n.shape[:2] != (H, L) or h.shape != (H, L): raise SystemExit('Les passes doivent faire 1920 x 1080')
    return eclairer(h, sortie, n, occlusion=lire(occlusion) if occlusion else None, longueur=longueur)


if __name__ == '__main__':
    quoi, *a = sys.argv[1:]
    if quoi == 'hauteur':
        h = lire(a[0]); h = cv2.resize(h, (L, H), interpolation=cv2.INTER_AREA) if h.shape != (H, L) else h; eclairer(h * float(a[2] if len(a) > 2 else 40), a[1])
    elif quoi == 'passes': depuis_passes(a[0], a[1], a[2], float(a[3]) if len(a) > 3 else 400, a[4] if len(a) > 4 else None)
