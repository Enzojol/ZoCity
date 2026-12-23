"""Objets sculptés par champ de distance, vus de face, rendus en ton, normale et coordonnées de taille.
Le soleil et la lune ne passent pas par là : voir astres_app.py.  astres.py <objet> <taille>"""
import sys, numpy as np
from multiprocessing import Pool
from visage import *

def rot(p, yaw, pit=0., rol=0.):
    x, y, z = p; c, s = np.cos(rol), np.sin(rol); x, y = c * x + s * y, -s * x + c * y
    c, s = np.cos(pit), np.sin(pit); y, z = c * y + s * z, -s * y + c * z
    c, s = np.cos(yaw), np.sin(yaw); return c * x - s * z, y, s * x + c * z
def f_profil(x, y, z, _):
    """le profil du dormeur, pour les sceaux"""
    q = rot((x + .02, y + .05, z), 1.30, 0, 0); return tete(q[0], q[1], q[2], 0., True)
from objets import *
SC = {'pays': (f_pays, 0., (0, 1.62, 3.6, 1.30), 1.5, -6.5), 'fleau': (f_fleau, 0., (0, .05, 2.75, .62)), 'plat-a': (f_plat, '0,76', (0, -.75, 1.0, 1.30)), 'plat-b': (f_plat, '0,64', (0, -.75, 1.0, 1.30)), 'grattoir': (f_grattoir, 0., (0, 0, 2.2, .55)), 'profil': (f_profil, 0., 1.7)}

def bande(a):
    nom, X, Y = a; f, ouvert = SC[nom][:2]; t0, fin = SC[nom][3:5] if len(SC[nom]) > 3 else (1.7, -1.); n = X.size; t = np.full(n, t0, 'f8'); vif = np.arange(n); touche = np.zeros(n, bool)
    for _ in range(150):
        d = f(X[vif], Y[vif], t[vif], ouvert); t[vif] -= np.clip(d, -.05, .25) * .62
        touche[vif] = np.abs(d) < .0012; vif = vif[(np.abs(d) >= .0012) & (t[vif] > fin)]
        if not len(vif): break
    touche |= (t > fin) & (np.abs(f(X, Y, t, ouvert)) < .01); e = .0035; N = np.zeros((n, 3)); m = touche
    for i in range(3):
        p = [X[m].copy(), Y[m].copy(), t[m].copy()]; p[i] = p[i] + e; a1 = f(*p, ouvert); p[i] = p[i] - 2 * e; N[m, i] = a1 - f(*p, ouvert)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    # occultation : ce que le relief cache autour de lui
    ao = np.ones(n); 
    for h in (.05, .12, .24): p = [X[m] + N[m, 0] * h, Y[m] + N[m, 1] * h, t[m] + N[m, 2] * h]; ao[m] -= .8 * np.clip(h - f(*p, ouvert), 0, 1)
    # ombre portée
    L = np.array([-.62, .52, .58]); L /= np.linalg.norm(L); om = np.ones(n); s = np.full(m.sum(), .04)
    for _ in range(40): p = [X[m] + N[m, 0] * .01 + L[0] * s, Y[m] + N[m, 1] * .01 + L[1] * s, t[m] + N[m, 2] * .01 + L[2] * s]; d = f(*p, ouvert); om[m] = np.minimum(om[m], np.clip(9 * d / s, 0, 1)); s += np.clip(d, .015, .2)
    return t, N, touche, np.clip(ao, 0, 1), om
def rendre(nom, S):
    """S pixels de large ; le cadre vaut c, ou (centre x, centre y, demi-largeur, demi-hauteur)"""
    c = SC[nom][2]; cx, cy, w, h = c if hasattr(c, '__len__') else (0, 0, c, c); H = int(round(S * h / w))
    X, Y = np.meshgrid(cx + ((np.arange(S) + .5) / S * 2 - 1) * w, cy + (1 - (np.arange(H) + .5) / H * 2) * h); n = 48
    with Pool(12) as p: r = p.map(bande, [(nom, x.ravel(), y.ravel()) for x, y in zip(np.array_split(X, n), np.array_split(Y, n))], chunksize=1)
    t, N, m, ao, om = [np.concatenate([a[i] for a in r]) for i in range(5)]
    return dict(X=X, Y=Y, Z=t.reshape(H, S), N=N.reshape(H, S, 3), m=m.reshape(H, S), ao=ao.reshape(H, S), om=om.reshape(H, S))
if __name__ == '__main__':
    d = rendre(sys.argv[1], int(sys.argv[2])); np.savez(f'{sys.argv[1]}.npz', **{k: v.astype('f4') if v.dtype.kind == 'f' else v for k, v in d.items()})
