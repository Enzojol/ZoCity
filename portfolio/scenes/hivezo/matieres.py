# ATELIER : dossier de travail (encre/*.png, polices/). MAQUETTES : images de départ (camp.png, page, parchemin).
# SORTIE : affiches/hivezo/. Les sources ne sont pas fournies ici.
import warnings

warnings.filterwarnings('ignore')
import numpy as np, sys
from PIL import Image, ImageFilter, ImageEnhance
from scipy import ndimage as nd
import os

B = os.environ['ATELIER'] + '/'
D = os.environ['SORTIE'] + '/'
K = os.environ['MAQUETTES'] + '/'
q = sys.argv[1:]


def S(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


if 'bord' in q:
    W, H = 1600, 72
    r = np.random.default_rng(4)

    def br(p, s):
        n = np.random.default_rng(s).normal(size=W)
        f = np.fft.rfft(n)
        k = np.fft.rfftfreq(W) * W
        z = np.fft.irfft(f * np.exp(-((k / p) ** 2)), W)
        return z / z.std()

    y0 = 34 + 7 * br(9, 1) + 4 * br(30, 2) + 2.2 * br(90, 3) + 1.1 * br(260, 4)
    y0 += 9 * np.maximum(0, br(14, 5) - 1.1)
    Y = np.arange(H)[:, None]
    d = Y - y0[None]
    m = S(-0.8, 0.8, d)
    fin = nd.gaussian_filter(r.normal(size=(H, W)), 1.6, mode='wrap')
    fin /= fin.std()
    braise = S(0, 1.5, d) * (1 - S(2.5, 6.5 + 1.5 * fin, d))
    char = S(1, 4, d) * (1 - S(16, 34, d + 4 * fin))
    halo = np.exp(-np.maximum(0, -d) / 7) * (1 - m) * 0.55
    ac = 0.35 + 0.65 * S(-1.2, 0.8, br(22, 7))[None]
    a = np.maximum(np.maximum(char * 0.96, braise), halo * ac)
    c = np.array([20, 12, 9]) / 255 * np.ones((H, W, 3))
    f = np.array([1.0, 0.46, 0.08])
    cl = np.array([1.0, 0.86, 0.45])
    e = (braise * ac)[..., None]
    c = c * (1 - e) + (f * (1 - braise[..., None] ** 4 * 0.6) + cl * braise[..., None] ** 4 * 0.6) * e
    c = np.where((m < 0.5)[..., None], f, c)
    Image.fromarray((np.dstack([c, a]).clip(0, 1) * 255).astype('uint8'), 'RGBA').save(
        D + 'braise.webp', quality=55, alpha_quality=60, method=6
    )
    Image.fromarray((np.dstack([m * 0 + 1] * 3 + [S(2, 5, d)]) * 255).astype('uint8'), 'RGBA').save(D + 'bord.webp', quality=60, method=6)
if 'papier' in q:
    p = Image.open(K + 'maquette-figurines/page/decors/page.jpg').convert('RGB')
    w, h = p.size
    p = p.transpose(Image.ROTATE_90).resize((1500, 900), 3)
    a = np.asarray(p).astype(float) / 255
    Y, X = np.mgrid[0:900, 0:1500]
    r = np.random.default_rng(2)

    def br(e, s):
        z = nd.zoom(np.random.default_rng(s).normal(size=(900 // e + 3, 1500 // e + 3)), e, order=3)[:900, :1500]
        return z / z.std()

    d = np.minimum(np.minimum(X, 1499 - X) / 1.0, np.minimum(Y, 899 - Y) * 1.25) + 22 * br(90, 3) + 9 * br(24, 4)
    v = S(-45, 75, d)[..., None]
    a = np.minimum(a * np.array([0.93, 0.80, 0.58]) * 1.17, 1) * (1 + 0.045 * br(120, 5)[..., None])
    a = a * (v * 1 + (1 - v) * np.array([0.62, 0.46, 0.30]))
    for k in range(9):
        x, y, R = r.uniform(0, 1500), r.uniform(0, 900), r.uniform(30, 130)
        dd = np.hypot(X - x, Y - y) + 10 * br(40, 20 + k)
        t = np.exp(-(((dd - R) / 7) ** 2)) * 0.10 + (dd < R) * 0.035
        a *= 1 - t[..., None] * np.array([0.6, 0.9, 1.3])
    Image.fromarray((a.clip(0, 1) * 255).astype('uint8')).save(D + 'velin.webp', quality=62, method=6)
if 'encre' in q:
    T = dict(
        reunion=800,
        important=480,
        repas=480,
        sport=460,
        trajet=440,
        demarche=400,
        appel=370,
        formation=400,
        medical=380,
        sortie=370,
        concentration=350,
    )
    for n, t in T.items():
        i = Image.open(B + f'encre/{n}.png')
        a = np.asarray(i).astype(float) / 255
        c = a[..., :3]
        l = c @ [0.3, 0.55, 0.15]
        c = l[..., None] + (c - l[..., None]) * 0.80
        c = c * np.array([0.90, 0.84, 0.70]) + np.array([0.025, 0.012, 0])
        k = a[..., 3:]
        sil = nd.binary_closing(np.pad(k[..., 0] > 0.3, 30), iterations=9)[30:-30, 30:-30]
        sil = np.maximum(k[..., 0], nd.gaussian_filter(sil.astype(float), 1))
        c = c * k + np.array([0.90, 0.78, 0.56]) * (1 - k)
        a = np.dstack([c, sil])
        i = Image.fromarray((a.clip(0, 1) * 255).astype('uint8'), 'RGBA').convert('RGBa')
        i.thumbnail((t, t), 1)
        i.convert('RGBA').save(D + f'encre-{n}.webp', quality=52, alpha_quality=60, method=6)
if 'gravure' in q:
    # créature d'un jour passé : les lumières de la gravure à la feuille d'or, sur fond noir
    for n in ('reunion', 'sport'):
        a = np.asarray(Image.open(B + f'encre/{n}.png').convert('RGBA').resize((900, int(900 * (1.205 if n == 'reunion' else 0.76))), 1))
        a = a.astype(float) / 255
        l = a[..., :3] @ [0.3, 0.5, 0.2]
        t = np.clip((l - {'reunion': 0.09, 'sport': 0.11}[n]) / 0.24, 0, 1)
        contour = np.clip(nd.gaussian_gradient_magnitude(a[..., 3], 2.2) * 5, 0, 1)
        t = np.maximum(0.10 + 0.90 * t, contour) * a[..., 3]
        Image.fromarray((t[..., None] * np.array([255, 158, 48])).astype('uint8')).save(B + f'gravure-{n}.png')
if 'camp' in q:
    i = Image.open(K + 'camp.png').convert('RGB')
    i.crop((0, 960, 1536, 2060)).save(D + 'camp-large.webp', quality=70, method=6)
    i.crop((0, 420, 1536, 2720)).resize((1080, 1617), 1).save(D + 'camp-haut.webp', quality=68, method=6)
if 'flamme' in q:
    # la flamme peinte du décor, sans son fond, bleue puis dorée ; à ajouter par-dessus l'image
    a = (
        np.asarray(Image.open(D + '../../img/hivezo.webp').convert('RGB').crop((1480, 10, 1640, 270)).resize((640, 1040))).astype(float)
        / 255
    )
    Y, X = np.mgrid[0:1040, 0:640]
    f = np.clip((a - np.array([0.20, 0.25, 0.33])) / np.array([0.8, 0.75, 0.67]), 0, 1)
    b = np.clip((900 - Y) / 70, 0, 1)
    f *= ((b * b * (3 - 2 * b)) * np.clip((X - 120) / 60, 0, 1) * np.clip((560 - X) / 50, 0, 1) * np.clip((Y - 20) / 20, 0, 1))[..., None]
    l = f @ [0.3, 0.5, 0.2]
    o = np.dstack([np.clip(l * 2.6, 0, 1), np.clip(l * 1.45 - 0.05, 0, 1) ** 1.2, np.clip(l * 1.5 - 0.55, 0, 1)])
    for n, z in (('flamme', f), ('flamme-or', o)):
        Image.fromarray((z * 255).astype('uint8')).crop((110, 20, 570, 920)).save(B + n + '.png')
if 'proposition' in q:
    from PIL import ImageDraw, ImageFont

    p = Image.open(K + 'maquette-figurines/page/decors/parchemin.webp').convert('RGBA')
    p = p.resize((p.width * 2, p.height * 2), 3)
    W, H = p.size
    c = Image.new('RGBA', p.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    for t, y, s, k in (
        ('Proposition', 0.335, 190, (38, 20, 14, 255)),
        ('Jeudi', 0.47, 250, (150, 22, 20, 255)),
        ('14 h', 0.62, 440, (150, 22, 20, 255)),
        ('Appel', 0.765, 250, (38, 20, 14, 255)),
    ):
        d.text((W * 0.49, H * y), t, font=ImageFont.truetype(B + 'polices/GG800.ttf', s), fill=k, anchor='mm')
    p.alpha_composite(c.filter(ImageFilter.GaussianBlur(0.8)))
    p.save(B + 'proposition.png')
