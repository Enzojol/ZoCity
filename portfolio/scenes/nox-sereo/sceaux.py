"""Les quatre sceaux : profil du dormeur, signe qui sort de sa bouche, légende autour. sceaux.py <taille>"""
import sys, numpy as np, cv2; from graver import *; from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt as edt, map_coordinates
from multiprocessing import Pool
F = 'polices/titre.ttf'
GALBE = (.07, .085, .12, .18, .32, .44, .53, .59, .62), (0, .07, .125, .16, .185, .215, .265, .325, .33)   # demi-largeur de la cloche selon la hauteur
def seg(X, Y, a, b): 
    a, b = np.array(a, float), np.array(b, float); d = b - a; t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / (d @ d), 0, 1); return np.hypot(X - a[0] - t * d[0], Y - a[1] - t * d[1]), t
def poly(X, Y, pts):
    S = X.shape[0]; m = Image.new('L', (S, S)); f = lambda p: ((p[0] + 1.06) / 2.12 * S, (1.06 - p[1]) / 2.12 * S); ImageDraw.Draw(m).polygon([f(p) for p in pts], fill=255); m = np.array(m) > 127
    return (edt(~m) - edt(m)) * 2.12 / S
def courbe(X, Y, pts, ep):
    d = np.full(X.shape, 9.); k = len(pts) - 1
    for i in range(k):
        e, t = seg(X, Y, pts[i], pts[i + 1]); u = (i + t) / k; d = np.minimum(d, e - ep(u))
    return d
def profil(S):
    from astres import rendre; return rendre('profil', S)
def bombe(d, l, h): t = np.clip(-d / l, 0, 1); return h * np.sqrt(1 - (1 - t) ** 2)
def sceau(nom, S, V, seul=False):
    u = (np.arange(S) + .5) / S * 2.12 - 1.06; X, Y = np.meshgrid(u, -u); r = np.hypot(X, Y); a = np.arctan2(X, Y); px = 2.12 / S; g = dict(souffle=1, parole=2, eclat=3, dehors=4)[nom]
    bord = .985 + .018 * np.sin(3 * a + g) + .012 * np.sin(7 * a + 2 * g) + .007 * np.sin(13 * a + 5 * g)
    H = .16 * np.sqrt(np.clip(1 - ((r - .885) / (bord - .885)) ** 2, 0, 1)) * (r > .885) + .16 * (r <= .885) * rampe(.80, .885, r)
    H += .03 * np.exp(-((r - .79) / .012) ** 2) + .03 * np.exp(-((r - .60) / .010) ** 2)
    n = 84; k = np.round(a / (2 * np.pi / n)); p = np.hypot((a - k * 2 * np.pi / n) * .755, r - .755); H += .045 * np.sqrt(np.clip(1 - (p / .021) ** 2, 0, 1))
    # légende, lettres en relief posées en rond
    txt, coul = dict(souffle=('+ LE SOVFFLE · RONFLEMENT · LE SOVFFLE · RONFLEMENT ', '2f4a94'), parole=('+ LA PAROLE · QVELQVES MOTS · LA PAROLE · QVELQVES MOTS ', 'd99a22'), eclat=('+ L’ÉCLAT · TOVX · L’ÉCLAT · TOVX · L’ÉCLAT · TOVX ', 'b3302a'), dehors=('+ LE DEHORS · BRVIT DE RVE · LE DEHORS · BRVIT DE RVE ', '2f7048'))[nom]; coul = '6f8ae6' if seul and nom == 'souffle' else coul   # plus clair sur le ciel de nuit
    lh = 200; f = ImageFont.truetype(F, 150); L = int(2 * np.pi * .675 / .13 * lh); im = Image.new('L', (L, lh)); dr = ImageDraw.Draw(im); w = dr.textlength(txt, font=f); x = 0
    for c in txt: dr.text((x, lh * .52), c, font=f, fill=255, anchor='lm', stroke_width=3, stroke_fill=255); x += dr.textlength(c, font=f) + (L - w) / len(txt)
    t = np.array(im).astype('f4') / 255; t = cv2.GaussianBlur(t, (0, 0), 3); pol = map_coordinates(t, [np.clip((.74 - r) / .13, 0, 1) * (lh - 1), ((a + np.pi * 1.0) / (2 * np.pi) % 1) * (L - 1)], order=1) * (np.abs(r - .675) < .065)
    H += .035 * rampe(.2, .8, pol)
    dedans = r < (9 if seul else .585); signe = np.full(X.shape, 9.)
    if nom != 'dehors':
        e = .435; cx, cy = -.27, .0; ix = ((X - cx) / e / 1.7 + 1) / 2 * V['Z'].shape[1] - .5; iy = (1 - (Y - cy) / e / 1.7) / 2 * V['Z'].shape[0] - .5
        Z = map_coordinates(np.where(V['m'], V['Z'], -.1), [iy, ix], order=1, cval=-.1); M = map_coordinates(V['m'].astype('f4'), [iy, ix], order=1, cval=0) > .5
        H += dedans * M * (.10 + .20 * np.clip(Z, 0, 1.2))
    if nom == 'souffle':
        for i, (y0, l) in enumerate(((-.17, .44), (-.29, .42), (-.41, .32))):
            x0 = .12 - i * .035; pts = [(x0 + l * q, y0 + .035 * np.sin(q * 11 + i * .5) * min(1, 3 * q)) for q in np.linspace(0, 1, 60)]
            signe = np.minimum(signe, courbe(X, Y, pts, lambda u: .013 + .024 * np.sin(np.pi * min(1, .1 + .9 * u)) if np.isscalar(u) else .013 + .024 * np.sin(np.pi * np.minimum(1, .1 + .9 * u))))
    elif nom == 'parole':
        from scipy.interpolate import CubicSpline
        pt = np.array([(.10, -.33), (.22, -.235), (.36, -.31), (.485, -.24), (.45, -.06), (.36, .07), (.38, .21), (.455, .30)]); q = np.linspace(0, 1, 50); cx_, cy_ = CubicSpline(np.linspace(0, 1, 8), pt)(q).T; ep = .072 * np.minimum(1, q * 7 + .25)
        nx, ny = -np.gradient(cy_), np.gradient(cx_); l = np.hypot(nx, ny); haut = list(zip(cx_ + nx / l * ep, cy_ + ny / l * ep)); bas = list(zip(cx_ - nx / l * ep, cy_ - ny / l * ep)); signe = poly(X, Y, haut + bas[::-1]); lig = np.full(X.shape, 9.)
        for o in (-.35, .0, .35): lig = np.minimum(lig, courbe(X, Y, [(cx_[i] + nx[i] / l[i] * ep[i] * o, cy_[i] + ny[i] / l[i] * ep[i] * o) for i in range(10, 45)], lambda u: .006))
    elif nom == 'eclat':
        signe = poly(X, Y, [(.09, -.33), (.49, .03), (.50, -.28)]); lig = seg(X, Y, (.09, -.33), (.495, -.11))[0] - .004
        for p in ([(.20, -.12), (.36, .27), (.31, -.01)], [(.20, -.42), (.44, -.38), (.30, -.34)]): signe = np.minimum(signe, poly(X, Y, p))
    else:                                                                    # la cloche de la tour, en plein élan
        q = .30; x, y = X * np.cos(q) + (Y - .36) * np.sin(q), -X * np.sin(q) + (Y - .36) * np.cos(q)
        galbe = np.interp(-y, *GALBE); bord_ = [(k * np.interp(h, *GALBE), -h) for k, hs in ((1, np.linspace(.07, .62, 60)), (-1, np.linspace(.62, .07, 60))) for h in hs]; corps = poly(X, Y, [(u_ * np.cos(q) - v_ * np.sin(q), .36 + u_ * np.sin(q) + v_ * np.cos(q)) for u_, v_ in bord_])
        anse = np.abs(np.hypot(x, y + .05) - .05) - .018; battant = np.hypot(x + .09, y + .665) - .066; joug = np.maximum(np.abs(X) - .40, np.abs(Y - .385) - .042)
        ondes = np.full(X.shape, 9.)
        for sens in (-1, 1):
            for R, l in ((.37, .42), (.45, .30)): p = np.arctan2(y + .46, sens * x); ondes = np.minimum(ondes, np.where(np.abs(p + .12) < l, np.abs(np.hypot(x, y + .46) - R) - .016 * (1 - (np.abs(p + .12) / l) ** 4), 9.))
        signe = np.minimum(np.minimum(np.minimum(corps, anse), np.minimum(battant, joug)), ondes)
    rel = bombe(signe, .035, .13)
    if nom in ('parole', 'eclat'): rel -= .05 * np.clip(1 - np.abs(np.minimum(lig, 9)) / .008, 0, 1) * (signe < -.01)
    H = np.where(dedans & (signe < 0), np.maximum(H, .05) * 0 + .03 + rel, H)
    if nom == 'dehors':                                                      # panse ronde, cerclée de trois filets, devant le battant
        panse = .05 + .27 * np.sqrt(np.clip(1 - (x / np.maximum(galbe, .01)) ** 2, 0, 1)) + sum(.028 * np.exp(-((y + h) / .011) ** 2) for h in (.17, .46, .56)); H = np.where(dedans & (corps < 0), panse, H)
    m = r < bord; H = flou(np.where(m, H, 0).astype('f4'), S / 900); gy, gx = np.gradient(H / px); N = np.dstack([-gx, gy, np.ones_like(gx)]); N /= np.linalg.norm(N, axis=-1, keepdims=True)
    L3 = np.array([-.55, .55, .63]); L3 /= np.linalg.norm(L3); lum = np.clip((N * L3).sum(-1), 0, 1); lum = lum / L3[2] * .62; ao = np.clip(1 - 5.5 * (flou(H, S * .012) - H), .3, 1); lum = np.clip(lum * ao, 0, 1.15)
    signe_m = dedans & (signe < 0); base = np.where((r > .80)[..., None], hexa('dca94a'), VELIN); base = np.where(((r > .61) & (r < .79))[..., None], hexa('e9cf94'), base); base = np.where(signe_m[..., None], hexa(coul), base)
    im = base * (.80 + .20 * rampe(.40, .55, lum) + .22 * rampe(.72, .95, lum))[..., None]; pas = S / 150
    ton = np.clip(1.12 - 1.75 * flou(lum, 1.2), 0, 1) ** 1.1; im = pose(im, ENCRE, tailles(r - .55 * H + .02 * np.sin(5 * a), ton * (r > .60), pas, m, .25, graine=g)); im = pose(im, ENCRE, tailles(Y * .9 + X * .42 - .9 * H, ton * (r <= .60), pas, m, .25, graine=g + 9)); im = pose(im, ENCRE, tailles(X * .9 - Y * .5 + .5 * H, rampe(.55, .95, ton) * .75, pas, m, .25, graine=g + 20))
    creux = flou(cv2.Laplacian(flou(H, S / 700), cv2.CV_32F), .7) / px; im = pose(im, ENCRE, rampe(.75, 1.9, creux) * .95)
    im = pose(im, hexa('fff6dc'), rampe(.93, 1.08, lum) * .8 * (tailles(r, np.full(X.shape, .45), pas * .8, None, .2, graine=50)))
    d = edt(m); im = pose(im, ENCRE, np.clip(S / 330 - d, 0, 1)); al = np.clip(1 - edt(~m), 0, 1); im = np.where(m[..., None], im, ENCRE)
    if seul:                                                                 # le signe détouré, pour l'envol
        ds = signe / px; al = np.clip(S / 260 - ds + .5, 0, 1); im = pose(im, ENCRE, np.clip(ds + S / 700 + .5, 0, 1)); i, j = np.where(al > 0); c = slice(i.min(), i.max() + 1), slice(j.min(), j.max() + 1); ecrire(f'signe-{nom}.webp', im[c], 52, al[c]); return nom
    ecrire(f'sceau-{nom}.webp', im * teinture(S, S, .08, g)[..., None], 52, al); return nom
if __name__ == '__main__':
    S = int(sys.argv[1]); V = profil(900)
    for n in ('souffle', 'parole', 'eclat', 'dehors'): sceau(n, S, V); sceau(n, 1500, V, True)
    o = Image.new('RGB', (S * 2, S * 2), (130, 36, 32))
    for i, n in enumerate(('souffle', 'parole', 'eclat', 'dehors')): a = Image.open(f'sceau-{n}.webp'); o.paste(a, (S * (i % 2), S * (i // 2)), a)
    o.thumbnail((2000, 2000)); o.save('v.png')
