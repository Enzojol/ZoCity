"""Encre et dorure de la balance et du grattoir. graver_objets.py <nom> <largeur>"""
import sys, numpy as np, cv2; from graver import *; from astres import rendre; from objets import lettres
def objet_grave(nom, S, or_=True, pas=6.6, q=62):
    d = rendre(nom, S); N, Z, m, X, Y = d['N'].astype('f4'), d['Z'].astype('f4'), d['m'], d['X'], d['Y']; h, w = Z.shape; px = X[0, 1] - X[0, 0]; Z = np.where(m, Z, -2.5).astype('f4')
    L = np.array([-.62, .52, .58], 'f4'); L /= np.linalg.norm(L); lum = np.clip((N * L).sum(-1), 0, 1) * (.35 + .65 * d['om']) * .85 + .22 * d['ao']; lum = lum.astype('f4')
    # or : la lumière glisse sur le métal selon la normale
    refl = 2 * N[..., 2] * N[..., 1]; ecl = rampe(.72, .95, lum) + .5 * rampe(.55, .75, refl)
    if nom == 'grattoir': base = np.where((X > .06)[..., None], hexa('b9c0cc'), hexa('e7d2a0')); base = np.where((np.abs(X + .04) < .09)[..., None], hexa('dca94a'), base)
    else: base = np.broadcast_to(hexa('dba23a'), (h, w, 3))
    if nom.startswith('plat'):
        lett = m & (lettres(X, Y + 1.25, Z - .82, '0,76' if nom == 'plat-a' else '0,64', .98, .10) < .012) & (Y > -1.62); base = np.where(lett[..., None], hexa('f2dfae') if nom == 'plat-b' else hexa('f3cf63'), base)
    im = base * (.72 + .28 * rampe(.35, .5, lum))[..., None]; im = pose(im, hexa('fff0bd'), np.clip(ecl, 0, 1) * .75)
    ton = np.clip(1.06 - 1.3 * flou(lum, 1.1), 0, 1) ** 1.2
    im = pose(im, ENCRE, tailles((X * .55 + Y - .6 * Z).astype('f4'), ton, pas, m, .2, graine=3)); im = pose(im, ENCRE, tailles((X * .9 - Y * .4 + .4 * Z).astype('f4'), rampe(.5, .95, ton) * .8, pas, m, .2, graine=8))
    gy, gx = np.gradient(Z); saut = np.hypot(gx, gy) / px; im = pose(im, ENCRE, flou(rampe(4., 9., saut), .6) * m); creux = flou(cv2.Laplacian(flou(Z, 1.4), cv2.CV_32F), .8) / px; im = pose(im, ENCRE, rampe(.25, .6, creux) * m)
    dehors = cv2.distanceTransform((~m).astype('u1'), cv2.DIST_L2, 5); al = np.where(m, 1, np.clip(3.2 - dehors, 0, 1)); im = np.where(m[..., None], im, ENCRE) * teinture(h, w, .08)[..., None]
    ecrire(nom + '.webp', im, q, al); return im, al
if __name__ == '__main__':
    for a in sys.argv[1:]:
        n, s = a.split(':'); objet_grave(n, int(s))
