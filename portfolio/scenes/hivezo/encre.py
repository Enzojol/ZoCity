"""Passe de gravure : contour, tailles qui suivent le volume, aplats d'encre, lavis de couleur. encre.py dossier noms..."""

import warnings

warnings.filterwarnings('ignore')
import sys, numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as nd

D = sys.argv[1]
rng = np.random.default_rng(3)
LAVIS = {
    'reunion': (38, 116, 66),
    'repas': (196, 142, 34),
    'formation': (176, 40, 78),
    'sport': (186, 38, 28),
    'appel': (120, 150, 165),
    'trajet': (206, 98, 30),
    'demarche': (112, 106, 98),
    'medical': (188, 172, 138),
    'sortie': (128, 150, 30),
    'important': (20, 122, 122),
    'concentration': (52, 62, 160),
}


def bruit(h, w, e, s=0):
    r = np.random.default_rng(s).normal(size=(h // e + 3, w // e + 3))
    z = nd.zoom(r, e, order=3)[:h, :w]
    return z / z.std()


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


for n in sys.argv[2:]:
    z = np.load(f'{D}/{n}.npz')
    A = z['rgba'][..., 3]
    m = A > 0.5
    N = z['nor']
    P = z['pos']
    alb = np.clip(z['alb'], 0, 1)
    h, w = m.shape
    lum = z['rgba'][..., :3] @ [0.3, 0.5, 0.2]
    la = alb @ [0.3, 0.5, 0.2]
    ton = lum / (la + 0.02)
    ton = nd.gaussian_filter(ton, 1.5)
    v = np.percentile(ton[m], [3, 97])
    ton = np.clip((ton - v[0]) / (v[1] - v[0]), 0, 1) ** 0.8
    # valeur propre : une zone de couleur sombre reste sombre
    hf = n in ('reunion', 'repas', 'formation')
    lr = la / np.percentile(la[m], 80)
    ton = np.clip(ton ** (0.62 if hf and n != 'repas' else 1) * (0.6 + 0.42 * np.clip(lr, 0, 1) ** 0.5), 0, 1)
    g1, g2 = bruit(h, w, 60, 1), bruit(h, w, 14, 2)
    M = z['cam']
    X, Y, Z = [M[:3, i] for i in range(3)]
    ech = np.ptp(P[m] @ Y) / (np.ptp(np.nonzero(m)[0]))  # unités par pixel

    def taille(dirv, pas, seuil, plein, dec=0):
        ph = (P @ dirv) / (ech * pas) + g1 * 0.35 + g2 * 0.06 + dec
        # la densité se double quand le plan fuit : on garde un pas constant à l'écran
        gy, gx = np.gradient(nd.gaussian_filter(np.where(m, P @ dirv, 0), 1.2))
        f = np.hypot(gx, gy) / ech
        niv = np.clip(np.round(np.log2(np.clip(f, 0.12, 4))), -3, 2)
        ph = ((P @ dirv) / (ech * pas)) * 2.0 ** (-niv) + g1 * 0.3 + g2 * 0.05 + dec
        tri = np.abs((ph % 1) - 0.5) * 2  # 0 au centre du trait
        ep = np.clip((seuil - ton - 0.035 * g2) / (seuil - plein), 0, 1) * 0.92
        loc = np.clip(f * 2.0 ** (-niv) / pas * 2, 0.02, 1)
        return ss(-0.0, 1, (ep - tri) / (loc * 1.6) + 0.5) * (ep > 0.04)

    t1 = taille(Y * 0.8 + Z * 0.75 + X * 0.25, 9.5, 0.60, 0.10)
    t2 = taille(X * 0.8 - Y * 0.45 + Z * 0.3, 10, 0.30, 0.0, 0.3)
    plein = ss(0.17, 0.12, ton + 0.02 * g2) if False else 1 - ss(0.05, 0.10, ton + 0.02 * g2)
    # contours
    prof = P @ Z
    prof = np.where(m, prof, prof[m].min() - ech * 400)
    dz = nd.maximum_filter(prof, 5) - nd.minimum_filter(prof, 5)
    pente = 1 - np.clip(np.abs((N @ Z)), 0, 1)
    c1 = ss(9, 16, dz / ech - pente * 14)
    dn = np.sqrt(sum(nd.gaussian_gradient_magnitude(np.where(m, N[..., i], 0), 1.1) ** 2 for i in range(3)))
    c2 = ss(0.17, 0.30, dn)
    da = np.sqrt(sum(nd.gaussian_gradient_magnitude(np.where(m, alb[..., i], 0) ** 0.45, 1.2) ** 2 for i in range(3)))
    c3 = ss(0.05, 0.10, da)
    bord = nd.distance_transform_edt(~m)
    bi = nd.distance_transform_edt(m)
    ep = 4.2 + 1.6 * g1.clip(-1.5, 1.5)
    sil = 1 - ss(ep, ep + 1.6, np.where(m, 0, bord) + 0 * bi)
    sil = np.where(m, 1 - ss(1.5, 3.5, bi), sil)
    gros = lambda c, r: np.clip(nd.gaussian_filter(nd.maximum_filter(c, r), 0.7), 0, 1)
    enc = np.maximum.reduce([t1 * m, t2 * m, plein * m, gros(c1, 4) * m, gros(c2, 2) * m, gros(c3, 2) * 0.9 * m, sil])
    enc = np.clip(nd.gaussian_filter(enc, 0.6), 0, 1)
    enc = ss(0.3, 0.7, enc + 0.04 * bruit(h, w, 3, 5))
    # lavis : teinte du kit, deux valeurs, léger débord
    base = np.array(LAVIS[n]) / 255
    al = alb ** (1 / 2.2)
    al = nd.gaussian_filter(al, (2, 2, 0))
    sat = al / (al.max(-1, keepdims=True) + 1e-3)
    col = (
        al * 0.55 + base * (al.max(-1, keepdims=True) / np.percentile(al.max(-1)[m], 85)) ** 0.6 * 0.75
        if n not in ('appel', 'medical', 'demarche')
        else al * 0.8 + base * 0.2
    )
    val = np.where(ton > 0.5, 1.08, 0.74) + 0.05 * g1
    col = np.clip(col * val[..., None], 0, 1)
    lum2 = ss(0.86, 0.97, ton)  # réserve de papier dans les lumières
    dx = 5
    mm = nd.shift(m.astype(float), (3, dx), order=1)
    mm = np.minimum(mm, 1)
    cc = nd.shift(col, (3, dx, 0), order=1, mode='nearest')
    a2 = mm * (0.90 - 0.55 * lum2 + 0.05 * g1).clip(0, 1) * (m | (bord < 5))
    a = enc + a2 * (1 - enc)
    rgb = (np.array([0.055, 0.04, 0.045]) * enc[..., None] + cc * (a2 * (1 - enc))[..., None]) / np.maximum(a, 1e-4)[..., None]
    im = Image.fromarray((np.dstack([rgb, a]).clip(0, 1) * 255).astype('uint8'), 'RGBA')
    im = im.crop(im.getchannel('A').point(lambda v: 255 * (v > 8)).getbbox())
    im.save(f'{D}/{n}.png')
