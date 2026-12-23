"""La chambre gravée. Nuit : tailles claires sur papier noir ; jour : encre et teintures, détourée.
graver_chambre.py <passes> <sortie> nuit|jour"""
import sys, os, numpy as np, cv2; from graver import *; from astres_app import peindre
MUR, LIT, OREILLER, TETE, DRAP, TABLE, TEL, ECRAN, RIDEAU, SOL, COL, L1, L2 = range(1, 14)
def lire(n):
    d = dict(np.load(n + '.npz')); e = np.load(n + '-ecran.npz'); d.update({k: e[k] for k in e.files}); ID = d['id']; q = d['P'] @ np.linalg.inv(d['T'])[:3, :3].T.astype('f4') + np.linalg.inv(d['T'])[:3, 3].astype('f4'); d['coiffe'] = (ID == TETE) & (q[..., 2] - .455 + .55 * np.clip(.42 - q[..., 1], 0, 3) - .10 * np.clip(q[..., 1] - .55, 0, 1) < 0) & (q[..., 1] > -.62); d.update({k: np.nan_to_num(d[k], nan=0, posinf=0, neginf=0).clip(-50, 50) for k in ('P', 'N', 'lune', 'tel')})
    for g in ('lune', 'tel'):                                                    # débruitage qui respecte les bords
        a = np.sqrt(np.clip(d[g], 0, None)); o = a.copy()
        for i in np.unique(ID): m = ID == i; o = np.where(m, flou_masque(cv2.medianBlur(a, 5), m, a.shape[1] / 700), o)
        d[g] = o
    return d
def ecran(d, couche=False):
    """dessin de l'écran : la lune de veille, en trait d'ambre, et les ondes reçues"""
    ID, P = d['id'], d['P']; M = np.linalg.inv(d['M']); q = P @ M[:3, :3].T.astype('f4') + M[:3, 3].astype('f4'); u, v = q[..., 0] / d['l'] * 2, q[..., 1] / d['l'] * 2; k = float(d['L'] / d['l']); m = ID == ECRAN
    px = max(np.abs(np.gradient(np.where(m, u, 0))[1][m]).mean() if m.any() else .01, 1e-4); im = np.zeros(ID.shape + (3,), 'f4') + hexa('0a0c18')
    f = lambda s: np.clip(-s / px + .5, 0, 1)
    """la lune est dessinée à plat puis reportée sur l'écran en perspective : 96 unités de dessin pour 1,5 demi-largeur"""
    T = 384; unite = 1.5 / 96; _, lune = peindre('veille', T, T, T / 96, T / 2, T / 2, ampli=.2, gras=1.9, grain=False)
    lune = cv2.GaussianBlur(lune, (0, 0), max(px / unite * T / 96 * .35, .1))
    x, y = (u + .06) / unite - 10.5, -(v - k * .28) / unite
    if couche: x, y = (v - k * .28) / unite - 10.5, (u + .06) / unite   # téléphone posé à plat : la lune reste droite à l'image
    X = (x + 48) * T / 96; Y = (y + 48) * T / 96
    im = pose(im, hexa('f0b04f'), cv2.remap(lune, X.astype('f4'), Y.astype('f4'), cv2.INTER_LINEAR) * m)
    for i in range(9): X_ = (i - 4) * .155; H = [.10, .22, .14, .38, .62, .34, .46, .18, .08][i] * .62; im = pose(im, hexa('f0b04f'), f(np.maximum(np.abs(u - X_) - .035, np.abs(v + k * .36) - H * .62)))
    return im, m, u, v
def cp(P, a): return (P @ np.array(a, 'f4')).astype('f4')
PLANS = {LIT: (1, .1, .3), OREILLER: (.9, .35, .8), TETE: (1, .15, .25), DRAP: (1, .10, .25), TABLE: (.15, 1, .6), TEL: (.3, .6, 1), ECRAN: (0, 0, 1), RIDEAU: (.12, .1, 1), SOL: (.05, 1, 0), COL: (.2, .3, 1), MUR: (.10, 0, 1), L1: (1, .1, .8), L2: (1, .2, 1)}
CROIX = {i: (-.5, .8, .6) for i in range(1, 14)}
def ondes(P, bouche, pas=.062, ep=.16):
    r = np.linalg.norm(P - bouche.astype('f4'), axis=-1); g = np.maximum(flou(np.hypot(*np.gradient(r)), 1.5), 1e-5); k = np.round(r / pas); return np.clip((np.maximum(pas * ep * .5 / g, .9) - np.abs(r - k * pas) / g + .5), 0, 1), r
def hach(d, ton, pas, plans, gr=1, tr=.3):
    ID, P = d['id'], d['P']; o = np.zeros(ID.shape, 'f4')
    for i in np.unique(ID[ID > 0]):
        m = ID == i
        if m.sum() < 50: continue
        pi = pas * (.62 if i == TETE else 1); c = tailles(np.where(m, cp(P, plans[i]), cp(P, plans[i])[m].mean()), ton, pi, m, tr, graine=gr + int(i)); o = np.where(m, c, o)
    return o
def nuit(d, pas):
    ID, N, P = d['id'], d['N'], d['P']; h, w = ID.shape; lu, te = d['lune'], d['tel']; lu = lu / np.percentile(lu[ID == DRAP], 92); te = np.clip(te / np.percentile(te[(ID == TETE) | (ID == OREILLER)], 96), 0, 1.2)
    for i in np.unique(ID): m = ID == i; lu = np.where(m, lu + 1.3 * (lu - flou_masque(lu, m, w / 60)), lu); te = np.where(m, te + .8 * (te - flou_masque(te, m, w / 60)), te)
    lu, te = np.clip(lu, 0, 1.3).astype('f4'), np.clip(te, 0, 1.2).astype('f4')
    corps = {MUR: '141a38', SOL: '0c0f22', LIT: '3d4470', OREILLER: '4a5486', TETE: 'b98a68', DRAP: '7c2422', TABLE: '4a2e20', TEL: '15151c', RIDEAU: '1f4a3c', COL: '3a261c', L1: '2b3f7a', L2: '8a6a20'}
    im = np.zeros((h, w, 3), 'f4') + hexa('0b0e20')
    for k, c in corps.items(): im[ID == k] = hexa(c)
    im[d['coiffe']] = hexa('7f88bd')
    te = np.where(ID == TETE, te * .62, te).astype('f4'); val = np.clip(np.maximum(lu * np.where(ID == TETE, .8, 1), te * .9), 0, 1.2).astype('f4'); im *= (.34 + .66 * rampe(.18, .62, val))[..., None]
    if (ID == DRAP).any():                                                       # semis de fleurs tissé dans la couverture
        a, b = d['uv'][..., 0] / .105, d['uv'][..., 1] / .105; ca, cb = np.round(a), np.round(b); fl = (np.hypot(a - ca, b - cb) - .20 - .09 * np.cos(5 * np.arctan2(b - cb, a - ca))) ; im = pose(im, hexa('d9a93a'), np.clip(-fl * 12, 0, 1) * (ID == DRAP) * ((ca + cb) % 2 == 0) * (.35 + .5 * np.clip(val, 0, 1)))
    ombre = np.clip(1.0 - 1.15 * val, 0, 1); im = pose(im, hexa('05060e'), hach(d, np.where(ID == TETE, np.clip(ombre * 1.25, 0, .9), ombre ** 1.2).astype('f4'), pas, PLANS, 1) * .92)
    mu = np.isin(ID, (MUR, SOL)); im = pose(im, hexa('8fa0dc'), hach(d, np.clip(lu * 1.0 - .30, 0, .5) * np.where(mu, .55, 1), pas, CROIX if False else PLANS, 40) * np.where(mu, .30, .0))
    clair = np.clip((lu - .52) * 1.1, 0, .72) * (~mu); c2 = np.where((ID == DRAP)[..., None], hexa('f0b9a0'), hexa('e8e4ee')); im = im + (c2 - im) * (hach(d, clair, pas, PLANS, 60) * .92)[..., None]
    dore = np.clip(te ** 1.5 * .80, 0, .78) * (~mu); im = pose(im, hexa('ffc65c'), hach(d, dore, pas, PLANS, 80, .22))
    c = np.maximum(contours(ID, N, P, d['cam'], pas * .42), contours(ID * (ID == TETE), N, P, d['cam'], pas * .34, .16) * (ID == TETE)); im = pose(im, hexa('05060e'), c)
    return im
def jour(d, pas):
    ID, N, P = d['id'], d['N'], d['P']; h, w = ID.shape; lu, te = d['lune'], d['tel']; lu = np.clip(lu / np.percentile(lu[ID == DRAP], 94), 0, 1.2); te = np.clip(te / max(np.percentile(te[ID == TETE], 90), .02), 0, 1.2)
    for i in np.unique(ID): m = ID == i; lu = np.where(m, lu + 1.0 * (lu - flou_masque(lu, m, w / 60)), lu)
    val = np.clip(np.maximum(lu, te * .85), 0, 1.2).astype('f4')
    corps = {LIT: 'e6d6b4', OREILLER: 'f4ead2', TETE: 'ecc9a2', DRAP: 'b0362e', TABLE: '9a5f34', TEL: '26222c', COL: '8a5230', L1: '35509a', L2: 'd9a93a'}; im = np.zeros((h, w, 3), 'f4') + ENCRE
    for k, c in corps.items(): im[ID == k] = hexa(c)
    coiffe = (ID == TETE) & (d['coiffe'] if 'coiffe' in d else False); im[coiffe] = hexa('f4ead2'); im *= (.70 + .34 * rampe(.38, .60, val))[..., None]
    a, b = d['uv'][..., 0] / .115, d['uv'][..., 1] / .115; ca, cb = np.round(a), np.round(b); fl = np.hypot(a - ca, b - cb) - .20 - .09 * np.cos(5 * np.arctan2(b - cb, a - ca)); im = pose(im, hexa('e9bf55'), np.clip(-fl * 12, 0, 1) * (ID == DRAP) * ((ca + cb) % 2 == 0))
    ton = np.clip(1.06 - 1.12 * val, 0, 1) ** 1.25; im = pose(im, ENCRE, hach(d, ton, pas, PLANS, 1)); im = pose(im, ENCRE, hach(d, rampe(.5, .95, ton) * .7, pas, CROIX, 20)); im = pose(im, ENCRE, np.maximum(contours(ID, N, P, d['cam'], pas * .5), contours(ID * (ID == TETE), N, P, d['cam'], pas * .4, .16) * (ID == TETE))); return im
if __name__ == '__main__':
    n, sortie, mode = sys.argv[1:4]; d = lire(n); h, w = d['id'].shape; pas = w / (330 if mode == 'nuit' else 360)
    im = (nuit if mode == 'nuit' else jour)(d, pas); e, m, u, v = ecran(d, mode == 'nuit'); im = np.where(m[..., None], e, im)
    if mode == 'nuit':
        o, r = ondes(d['P'], d['bouche']); f = np.clip(1.05 - r / .95, 0, 1) * (~m) * (r > .05); f = np.where(np.isin(d['id'], (MUR, RIDEAU, SOL, TETE, COL)), 0, f); ecrire(os.path.join(os.path.dirname(sortie), 'ondes.webp'), np.zeros_like(im) + hexa('ffe2a0'), 60, o * np.clip(f * 1.6, 0, 1)); im = pose(im, hexa('ffd27a'), o * f ** .8 * .55); ecrire(sortie, im * teinture(h, w, .10)[..., None], 48)
    else: 
        k = (d['id'] > 0).astype('u1'); dh = cv2.distanceTransform(1 - k, cv2.DIST_L2, 5); al = np.where(k > 0, 1, np.clip(pas * .4 - dh, 0, 1)); im = np.where(k[..., None] > 0, im, ENCRE); ecrire(sortie, im * teinture(h, w, .10)[..., None], 55, al)
