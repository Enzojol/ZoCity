"""Le pays du dehors, gravé puis teint. graver_pays.py <largeur>"""
import sys, numpy as np, cv2; from graver import *; from astres import rendre; from objets import pays
if __name__ == '__main__':
    S = int(sys.argv[1]); d = rendre('pays', S); N, Z, m, X, Y = d['N'].astype('f4'), d['Z'], d['m'], d['X'], d['Y']; h, w = Z.shape; px = X[0, 1] - X[0, 0]
    mat, haut, prof = pays(X, Y, Z, True); mat = np.where(m, mat, 0); Zf = np.where(m, Z, -6.5).astype('f4')
    L = np.array([.42, .55, .5], 'f4'); L /= np.linalg.norm(L); L2 = np.array([-.62, .52, .58]); lum = (np.clip((N * L).sum(-1), 0, 1) * .85 + .22 * d['ao']).astype('f4')
    im = np.zeros((h, w, 3), 'f4')
    for k, c in ((1, '6f8a5a'), (2, '3f6b4e'), (3, 'e6d3a8'), (4, 'a8322d'), (5, 'ffd670')): im[mat == k] = hexa(c)
    champ = .5 + .5 * np.sin(np.floor(X * 1.5 + prof * .7) * 2.4 + np.floor(prof * 2.1) * 1.7); im = np.where((mat == 1)[..., None], im + (hexa('b59a55') - im) * (.65 * (champ > .55))[..., None], im)
    loin = rampe(-1.5, -5.5, Zf)[..., None]; im = np.where((mat == 1)[..., None], im * (1 - .35 * loin) + hexa('6d86a8') * .35 * loin, im)
    im *= (.74 + .26 * rampe(.35, .5, lum))[..., None]; ton = np.clip(1.08 - 1.3 * flou(lum, 1), 0, 1) ** 1.2; pas = S / 330
    a = tailles((haut * 3 + prof * 1.2 + .15 * X).astype('f4'), np.maximum(ton, .16) * (mat == 1), pas, mat == 1, .3, graine=3); b = tailles((Y + .3 * X).astype('f4'), ton * (mat != 1), pas * .85, m & (mat != 1), .2, graine=5); c = tailles((X + .3 * Y).astype('f4'), rampe(.55, .95, ton) * .8, pas * .9, m, .2, graine=6)
    im = pose(im, ENCRE, np.maximum(np.maximum(a, b), c) * (mat != 5)); gy, gx = np.gradient(Zf); im = pose(im, ENCRE, flou(rampe(6., 14., np.hypot(gx, gy) / px), .6) * m)
    e = np.maximum((mat != np.roll(mat, 1, 0)), (mat != np.roll(mat, 1, 1))).astype('f4'); im = pose(im, ENCRE, np.clip(flou(e, .8) * 1.6, 0, 1))
    dh = cv2.distanceTransform((~m).astype('u1'), cv2.DIST_L2, 5); al = np.where(m, 1, np.clip(2.6 - dh, 0, 1)); im = np.where(m[..., None], im, ENCRE) * teinture(h, w, .10)[..., None]
    ecrire('pays.webp', im, 55, al); f = np.array([.17, .22, .45]); ecrire('v.png', im * al[..., None] + f * (1 - al[..., None]))
