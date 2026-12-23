"""Le « 100 » enluminé puis gratté au couteau : or en relief, rinceaux dans les vides, copeaux. cent.py <largeur>"""
# LL et HH ajoutent une marge à droite et en bas : aucun copeau ne touche le bord de l'image
import sys, numpy as np, cv2; from graver import *; from astres_app import peindre; from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import distance_transform_edt as edt, map_coordinates
S = int(sys.argv[1]); H = int(S * .56); LL, HH = int(S * 1.14), int(H * 1.20); F = 'polices/titre.ttf'; r = np.random.RandomState(4)
def texte(ep):
    im = Image.new('L', (LL, HH)); d = ImageDraw.Draw(im); c = S * .60; f = ImageFont.truetype(F, int(c)); y = H * .885
    for t, x in (("O", .412), ('O', .772)): d.text((S * x, y), t, font=f, fill=255, anchor='ms', stroke_width=int(ep * S), stroke_fill=255)
    from scipy.interpolate import splprep, splev
    x0 = S * .131; b = y; t = c * .705; w = c * .066                          # un « 1 » de lapicide : drapeau, fût galbé, empattement
    pts = [(-w * 2.5, 0), (-w * 2.45, -.035 * c), (-w * 1.35, -.06 * c), (-w * .98, -.13 * c), (-w * .92, -.36 * c), (-w * .96, -t * .80), (-w * 1.7, -t * .775), (-w * 2.75, -t * .73), (-w * 2.85, -t * .80), (-w * 1.2, -t * .92), (w * .62, -t * 1.03), (w * .95, -t * 1.0), (w * .90, -.36 * c), (w * .98, -.13 * c), (w * 1.35, -.06 * c), (w * 2.45, -.035 * c), (w * 2.5, 0)]
    d.polygon([(x0 + p, b + q) for p, q in pts], fill=255); im = im.filter(ImageFilter.GaussianBlur(.006 * S))
    return np.array(im) > 127
g = texte(.007); s = (edt(~g) - edt(g)).astype('f4'); u, v = np.meshgrid(np.arange(LL), np.arange(HH)); u = u.astype('f4'); v = v.astype('f4')
im = np.zeros((HH, LL, 3), 'f4') + VELIN; al = np.zeros((HH, LL), 'f4'); e = S / 1800
# vides des zéros : azur et garance, rinceaux au trait clair
pleins = cv2.floodFill((~g).astype('u1').copy(), None, (0, 0), 2)[1]; vide = pleins == 1; n, lab = cv2.connectedComponents(vide.astype('u1'))
for i in range(1, n):
    m = lab == i
    if m.sum() < 4000 * e * e: continue
    x0, x1, y0, y1 = u[m].min(), u[m].max(), v[m].min(), v[m].max(); cx, cy, w, h = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2; coul = hexa('2b4a9c') if cx < S * .6 else hexa('a8322d'); im = np.where(m[..., None], coul, im); al = np.maximum(al, m)
    tige = Image.new('L', (LL, HH)); d = ImageDraw.Draw(tige); fe = Image.new('L', (LL, HH)); df = ImageDraw.Draw(fe); fl = Image.new('L', (LL, HH)); dl = ImageDraw.Draw(fl)
    def spire(px, py, R, a0, sens, tours):
        q = np.linspace(0, 1, 90); a = a0 + sens * q * tours * 2 * np.pi; rr = R * (1 - q) ** .85 + 2; xs, ys = px + rr * np.cos(a), py + rr * np.sin(a); d.line(list(zip(xs, ys)), fill=255, width=int(7 * e), joint='curve')
        for k in range(8, 80, 9):
            b = a[k] + sens * .9; L = R * .34 * (1 - .4 * q[k]); X, Y = xs[k], ys[k]; c1 = (X + L * .6 * np.cos(b - .55), Y + L * .6 * np.sin(b - .55)); c2 = (X + L * .6 * np.cos(b + .55), Y + L * .6 * np.sin(b + .55)); df.polygon([(X, Y), c1, (X + L * np.cos(b), Y + L * np.sin(b)), c2], fill=255)
        for k in range(5): dl.ellipse([px + R * .17 * np.cos(k * 1.2566) - R * .13, py + R * .17 * np.sin(k * 1.2566) - R * .13, px + R * .17 * np.cos(k * 1.2566) + R * .13, py + R * .17 * np.sin(k * 1.2566) + R * .13], fill=255)
    if cx > S * .6:
        for sy, sn in ((-.46, 1), (.46, -1)): spire(cx, cy + sy * h, w * .66, np.pi / 2 * (-sn), sn, 1.35)
    for sx in (-1, 1):
        for sy in (-1, 0, 1): dl.ellipse([cx + sx * w * (.62 if sy else .74) - 7 * e, cy + sy * h * .06 - 7 * e, cx + sx * w * (.62 if sy else .74) + 7 * e, cy + sy * h * .06 + 7 * e], fill=255)
    for mk, col in ((tige, VELIN), (fe, hexa('8fb58a') if cx < S * .6 else hexa('e6c06a')), (fl, hexa('f0b3a0') if cx < S * .6 else VELIN)):
        a = np.array(mk) > 127; b = cv2.dilate(a.astype('u1'), np.ones((3, 3), 'u1'), iterations=max(1, int(2 * e))) > 0; im = np.where((b & m)[..., None], ENCRE, im); im = np.where((a & m)[..., None], col, im)
    im = pose(im, ENCRE, tailles((v + u * .5) / 100, rampe(26 * e, 0, s) * .7, 6.4 * e, m, .2, graine=4) * m)
# dans le premier zéro, le ressenti serein : tout ce que la note savait
D = int(S * .325); rgb, a_ = peindre('serein', D, D, D / 164, D / 2, D / 2, ampli=.35); sol = np.dstack([rgb * teinture(D, D, .07)[..., None], a_]); X, Y = int(S * .412 - D / 2), int(H * .885 - S * .60 * .345 - D / 2); a = np.zeros((HH, LL), 'f4'); a[Y:Y + D, X:X + D] = sol[..., 3]; b = np.zeros((HH, LL, 3), 'f4'); b[Y:Y + D, X:X + D] = sol[..., :3]; a *= vide; im = im * (1 - a[..., None]) + b * a[..., None]
# or en relief
l = np.clip(-s / (20 * e), 0, 1); Ht = 16 * e * np.sqrt(1 - (1 - l) ** 2); Ht = flou(Ht.astype('f4'), 1.2 * e) + flou(bruit(HH, LL, 40 * e, 2), 3) * 1.2 * e; gy, gx = np.gradient(Ht); N = np.dstack([-gx, gy, np.ones_like(gx)]); N /= np.linalg.norm(N, axis=-1, keepdims=True)
L3 = np.array([-.55, .6, .58]); lum = np.clip((N * L3).sum(-1), 0, 1.2) / .58 * .6; base = hexa('e0ab42') * (.70 + .36 * rampe(.35, .75, lum))[..., None]; reflet = np.exp(-((np.sin((u * .8 + v * .5) / (170 * e) + bruit(HH, LL, 90 * e, 6))) / .28) ** 2); base = pose(base, hexa('fff2c4'), np.clip(rampe(.8, 1.0, lum) * .9 + reflet * .55 * (l > .9), 0, 1))
base = pose(base, ENCRE, tailles(((u * .4 + v) / 100 - Ht * .02 / e).astype('f4'), np.clip(1.05 - 1.5 * lum, 0, .9), 6.4 * e, g, .2, graine=7)); im = np.where(g[..., None], base, im); al = np.maximum(al, g)
trait = np.clip(3.4 * e - np.abs(s), 0, 1); im = pose(im, ENCRE, trait); al = np.maximum(al, trait); filet = np.clip(1.6 * e - np.abs(s - 13 * e), 0, 1) * (~vide); im = pose(im, hexa('a8322d'), filet); al = np.maximum(al, filet)
# le grattage : coups de lame en biais, de plus en plus serrés vers la droite
an = -.50; p = (u * np.cos(an) + v * np.sin(an)) / S; q = (-u * np.sin(an) + v * np.cos(an)) / S
front = (u / S - .47) * 2.6 + .30 * bruit(HH, LL, 260 * e, 11) + .10 * np.sin(q * 60 + 3 * p); stries = bruit(1, 4000, 7, 12)[0]; st = np.interp((q * 2600) % 4000, np.arange(4000), stries) + .6 * np.interp((q * 6100 + 40) % 4000, np.arange(4000), stries)
lon = bruit(HH, LL, 120 * e, 14) * .5; ote_ = rampe(-.12, .16, front + .34 * st + lon * .5); reste = 1 - ote_; fant = .15 + .10 * rampe(.2, .9, st)
second = (u > S * .60) * (.45 + .55 * rampe(-.9, .5, st)); al0 = al.copy(); al = al * (reste + ote_ * fant); im = np.where((ote_ > .5)[..., None], im * .55 + hexa('8a6a4a') * .45, im)
griffe = rampe(.72, .95, st) * ote_ * (cv2.GaussianBlur(al0, (0, 0), 14 * e) > .15) * .30; im = pose(im, hexa('6a4a30'), griffe * (1 - al)); al = np.maximum(al, griffe)
# la pointe sèche du second zéro reste dans la peau : on lit encore 100
for d_, e_, o_ in ((0, 5.2, .95), (13, 2.0, .7)): k = np.clip(e_ * e - np.abs(s - d_ * e) + .5, 0, 1) * second * o_ * (~vide if d_ else 1); im = pose(im, hexa('5e3019'), k * (1 - al * reste)); al = np.maximum(al, k)
# copeaux d'or tombés
co = Image.new('L', (LL, HH)); d = ImageDraw.Draw(co)
for _ in range(300):
    x = S * (.44 + .67 * r.beta(1.5, 2.1)); y = H * (.25 + .92 * r.beta(3.4, 1.7))
    if y > H * .93 and x < S * .60 or y > H * 1.03 and x > S * .72: continue  # rien sous le titre ni sous le texte de l'affiche
    t = r.uniform(1.5, 8.5) * e; a = r.uniform(0, 6.3); d.polygon([(x + t * k * np.cos(a + b), y + t * k * np.sin(a + b)) for b, k in ((0, 1.7), (1.8, .7), (3.3, 1.3), (4.7, .6))], fill=int(r.choice([120, 180, 255])))
co = np.array(co); m = co > 0; b = cv2.dilate(m.astype('u1'), np.ones((3, 3), 'u1')) > 0; im = np.where(b[..., None], ENCRE, im); im = np.where(m[..., None], hexa('e0ab42') * (.6 + .5 * co / 255.)[..., None], im); al = np.maximum(al, b)
ecrire('cent.webp', im * teinture(HH, LL, .08)[..., None], 40, al); f = hexa('eadcbc'); ecrire('v.png', im * al[..., None] + f * (1 - al[..., None]))
