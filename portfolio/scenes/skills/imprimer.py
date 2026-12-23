# Compose scène, lettrage et pastille, puis vieillit l'impression. python3 imprimer.py <polices> <dossier des rendus> <affiches/skills>
import sys, random, os
import numpy as np
from math import cos, sin, pi
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
POL, SRC, OUT = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True)
# contour du lettrage, halo, mots lus par Claude, centre de la pastille, couleurs de la pastille
FICHES = {
    'proxmox-ops': ('#14030a', '#ff5a1c', '1 098', (.135, .52), ('#ffc21a', '#14030a')),
    'tailscale-ops': ('#1c0a3c', '#ff6fd0', '1 099', (.15, .50), ('#ffc21a', '#1c0a3c')),
    'fandom-kb': ('#2c0703', '#ffb040', '499', (.15, .50), ('#ef3b1c', '#fff0cc')),
    'lasttrack': ('#050829', '#4a7bff', '1 259', (.15, .56), ('#ff7a12', '#050829')),
    'homelab': ('#03130c', '#2bff9a', '450', (.13, .40), ('#ffc21a', '#03130c')),
    'garde-fou': ('#0c0912', None, None, None, None),
}


def bruit(l, h, ech, g):
    """Bruit de valeur à trois octaves, entre 0 et 1."""
    t = np.zeros((h, l))
    for o in range(3):
        n = max(2, int(l / ech * 2 ** o)), max(2, int(h / ech * 2 ** o))
        t += np.asarray(Image.fromarray((g.random(n[::-1]) * 255).astype(np.uint8)).resize((l, h), Image.BICUBIC), float) / 255 / 2 ** o
    return (t - t.min()) / (t.max() - t.min())


def pastille(im, mots, c, coul):
    r = 118
    x, y = int(c[0] * im.width), int(c[1] * im.height)
    t = Image.new('RGBA', (3 * r, 3 * r), (0, 0, 0, 0))
    d, m = ImageDraw.Draw(t), 1.5 * r
    for k, f in ((1.09, coul[1]), (1, coul[0])):
        d.polygon([(m + r * k * (1 if i % 2 else .84) * cos(i * pi / 18), m + r * k * (1 if i % 2 else .84) * sin(i * pi / 18)) for i in range(36)], fill=f)
    d.text((m, m - 18), mots, font=ImageFont.truetype(f'{POL}/PassionOne-Black.ttf', 78 if len(mots) > 3 else 104), fill=coul[1], anchor='mm')
    d.text((m, m + 42), 'MOTS', font=ImageFont.truetype(f'{POL}/PassionOne-Black.ttf', 48), fill=coul[1], anchor='mm')
    t = t.rotate(11, Image.BICUBIC)
    o = Image.new('RGBA', im.size, (0, 0, 0, 0))
    o.paste((0, 0, 0, 150), (int(x - m) + 8, int(y - m) + 12), t.getchannel('A'))
    im.alpha_composite(o.filter(ImageFilter.GaussianBlur(6)))
    im.alpha_composite(t, (max(0, int(x - m)), int(y - m)) if x >= m else (0, int(y - m)), (int(max(0, m - x)), 0))


for n, (nom, (contour, halo, mots, centre, coul)) in enumerate(FICHES.items()):
    g = np.random.default_rng(n + 3)
    random.seed(n)
    im = Image.open(f'{SRC}/scene-{nom}.png').convert('RGBA')
    l, h = im.size
    bandeau = nom == 'garde-fou'
    if not bandeau:  # le haut s'assombrit sous le titre
        v = Image.fromarray((np.clip(1 - np.linspace(0, 1, h) / .5, 0, 1) ** 1.2 * 120).astype(np.uint8)[:, None].repeat(l, 1))
        im.paste(Image.new('RGB', im.size, contour), (0, 0), v)
    L = Image.open(f'{SRC}/lettres-{nom}.png').convert('RGBA')
    a = L.getchannel('A')
    gros = a.filter(ImageFilter.GaussianBlur(7 if not bandeau else 6)).point(lambda x: min(255, max(0, (x - 14) * 9)))
    if halo:
        im.paste(Image.new('RGB', im.size, halo), (0, 0), gros.filter(ImageFilter.GaussianBlur(38)).point(lambda x: int(x * .62)))
    im.paste(Image.new('RGB', im.size, '#000000'), (0, 0), ImageChops.offset(gros, 10, 18).filter(ImageFilter.GaussianBlur(9)).point(lambda x: int(x * .7)))
    im.paste(Image.new('RGB', im.size, contour), (0, 0), gros)
    im.alpha_composite(L)
    if mots:
        pastille(im, mots, centre, coul)

    # Impression : noirs relevés, léger décalage des encres, papier jauni
    p = np.asarray(im.convert('RGB'), float) / 255
    p = np.stack([np.roll(p[..., 0], 1, 1), p[..., 1], np.roll(p[..., 2], -1, 0)], 2)
    p = .035 + .965 * p
    p *= np.array([1.0, .985, .945])
    p *= (.965 + .07 * bruit(l, h, 260, g))[..., None]
    # Usure : bords frottés, un pli, quelques rayures ; le papier blanc réapparaît
    y, x = np.mgrid[0:h, 0:l]
    bord = np.minimum(np.minimum(x, l - 1 - x), np.minimum(y, h - 1 - y)).astype(float)
    coin = np.minimum(np.hypot(np.minimum(x, l - x), np.minimum(y, h - y)), 400)
    b1 = bruit(l, h, 42, g)
    use = np.clip((b1 - .60) * 8 - bord / 3.2 + .7, 0, 1) + np.clip((b1 - .45) * 6 - coin / 15 + 1.1, 0, 1)
    R = Image.new('L', (l, h), 0)
    d = ImageDraw.Draw(R)
    for _ in range(9 if not bandeau else 5):
        q = random.random() * l, random.random() * h
        k = random.uniform(-.5, .5) + random.choice((0, pi / 2))
        t = random.uniform(30, 190)
        d.line((*q, q[0] + t * cos(k), q[1] + t * sin(k)), fill=random.randint(50, 130), width=random.choice((1, 1, 2)))
    if not bandeau:
        cx, cy = random.choice(((l, h), (0, h)))
        t = random.uniform(150, 230)
        e = 1 if cx == 0 else -1
        d.line([(cx + e * t * (1 - i / 12), cy - t * .85 * i / 12 + random.uniform(-3, 3)) for i in range(13)], fill=210, width=3)
    ray = np.asarray(R.filter(ImageFilter.GaussianBlur(.7)), float) / 255 * np.clip(bruit(l, h, 30, g) * 2.2 - .5, 0, 1)
    use = np.clip(use + ray, 0, 1)[..., None]
    p = p * (1 - use) + np.array([.93, .89, .80]) * use
    p += g.normal(0, .008, (h, l, 1))
    f = Image.fromarray((np.clip(p, 0, 1) * 255).astype(np.uint8))
    f.save(f'{SRC}/{nom}.png')
    f = f.resize((640, round(640 * h / l)), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.1, 0 if nom == 'fandom-kb' else 60, 2))
    for q in range(86, 40, -3):
        f.save(f'{OUT}/{nom}.webp', quality=q, method=6)
        if os.path.getsize(f'{OUT}/{nom}.webp') < 45000:
            break
    print(nom, q, os.path.getsize(f'{OUT}/{nom}.webp'))
