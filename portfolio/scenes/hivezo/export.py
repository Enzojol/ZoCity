"""Finition des rendus : halo, courbe, webp. export.py source dest noms..."""

import warnings

warnings.filterwarnings('ignore')
import sys, os, numpy as np
from PIL import Image
from scipy import ndimage as nd

R, D, *Q = sys.argv[1:]
R += '/'
D += '/'


def halo(a, s=0.7, f=0.35):
    l = np.clip((a - s) / (1 - s), 0, 1) * a
    h, w, _ = a.shape
    g = sum(nd.gaussian_filter(l, (k * w / 1900, k * w / 1900, 0)) * p for k, p in ((6, 0.5), (22, 0.45), (70, 0.5)))
    return 1 - (1 - a) * (1 - np.clip(g * f * 2, 0, 1))


def ombre(a, rx, cy, ry):
    h, w, _ = a.shape
    Y, X = np.mgrid[0:h, 0:w]
    d = np.hypot((X / w - 0.5) / rx, (Y / h - cy) / ry)
    f = np.clip((1 - d) / 0.8, 0, 1)
    f = f * f * (3 - 2 * f)
    om = nd.gaussian_filter((a[..., :3].max(-1) < 0.03).astype(float), 1.3)
    a = a.copy()
    a[..., 3] = a[..., 3] * (1 - om) + om * np.clip((a[..., 3] - 0.22) * 1.5, 0, 1) * f
    return a


def ouvrir(n):
    return np.asarray(Image.open(R + n + '.png').convert('RGB')).astype(float) / 255


def sauver(a, n, q, t=None):
    i = Image.fromarray((a.clip(0, 1) * 255).astype('uint8'))
    if t and i.width > t[0]:
        i = i.resize(t, 1)
    i.save(D + n + '.webp', quality=q, method=6)


for q in Q:
    if q == 'couloir':
        for g in (1, 2):
            sauver(ouvrir(f'couloir{g}-nuit') ** 0.92, f'couloir{g}-nuit', 66, (1100, int(1100 * 511 / 1600)))
            sauver(ouvrir(f'couloir{g}-feu'), f'couloir{g}-feu', 78)
    elif q == 'betes':
        for n in ('reunion', 'repas', 'formation', 'sport'):
            a = np.asarray(Image.open(R + f'bete-{n}.png')).astype(float) / 255
            h, w, _ = a.shape
            a = ombre(a, 0.46, 0.70, 0.13)
            Image.fromarray((a * 255).astype('uint8')).resize((520, int(520 * h / w)), 1).save(
                D + f'bete-{n}.webp', quality=82, alpha_quality=80, method=6
            )
    elif q == 'heros':
        L, H = 280, 270
        S = Image.new('RGBA', (7 * L, 2 * H))
        k = 0
        for act, n in (('marche', 6), ('attaque', 8)):
            for i in range(n):
                a = np.asarray(Image.open(R + f'heros-{act}-{i}.png')).astype(float) / 255
                a = ombre(a, 0.36, 0.76, 0.10)
                S.paste(Image.fromarray((a * 255).astype('uint8')).resize((L, H), 1), ((k % 7) * L, (k // 7) * H))
                k += 1
        S.save(D + 'heros.webp', quality=80, alpha_quality=75, method=6)
    elif q == 'flamme':
        i = Image.open(os.path.dirname(R[:-1]) + '/flamme.png').convert('RGB')
        a = np.asarray(i).astype(float) / 255
        l = a @ [0.3, 0.5, 0.2]
        l = np.clip(l * 1.15, 0, 1)
        p = np.zeros((900, 900))
        l = l * np.clip((835 - np.arange(900)) / 45, 0, 1)[:, None]
        p[:, 220:680] = l[:900]
        Image.fromarray((p * 255).astype('uint8')).convert('RGB').resize((256, 256), 1).save(D + 'flamme.webp', quality=70, method=6)
    else:
        a = ouvrir(q)
        h, w, _ = a.shape
        if 'herse' in q:
            Y = np.linspace(0, 1, h)[:, None, None]
            a = halo(a, 0.72, 0.55)
            d = np.clip((Y - (0.80 if 'large' in q else 0.76)) / 0.14, 0, 1)
            a = a * (1 - 0.62 * d * d * (3 - 2 * d))
            a = np.clip(a * 1.04 - 0.008, 0, 1)
        else:
            a = halo(a, 0.75, 0.5)
            a = np.clip(a, 0, 1) ** 0.96
        r = np.random.default_rng(1)
        a = a + (r.normal(size=(h, w, 1)) * 0.005)
        sauver(a, q, 56 if 'herse' in q else 48)
