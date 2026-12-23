# Assemble et allège les rendus de affiches.py. python3 finir.py <dossier des rendus> <dossier de sortie> [noms…]
import sys, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
R, OUT, *NOMS = sys.argv[1:]
lire = lambda n: Image.open(f'{R}/{n}.png').convert('RGBA')


def degrade(taille, *arrets):
    h = taille[1]; y = np.linspace(0, 1, h); t = [a for a, _ in arrets]
    c = np.stack([np.interp(y, t, [int(q[i:i + 2], 16) for _, q in arrets]) for i in (1, 3, 5)], 1)
    return Image.fromarray(np.repeat(c[:, None], taille[0], 1).astype(np.uint8)).convert('RGBA')


def ecrire(im, nom, large, q=80, alpha=88):
    im = im.resize((large, round(im.height * large / im.width)), Image.LANCZOS) if im.width != large else im
    im.save(f'{OUT}/{nom}.webp', quality=q, method=6, alpha_quality=alpha); print(nom, im.size)


def poste(): ecrire(lire('poste'), 'poste', 1900, 56, 45)


def quai():
    ecrire(lire('enseignes'), 'quai', 2700, 74); ecrire(lire('baie').convert('RGB'), 'baie', 2400, 76)


def essais():
    for f, l in (('l', 2300), ('p', 1400)): ecrire(lire(f'escalier-{f}').convert('RGB'), f'essais-{f}', l, 78)


def peinte():
    brut, cuit, pinceau = lire('platre'), lire('peinte'), lire('pinceau'); T = brut.size; k = T[0] / 2300
    r = random.Random(12)
    papier = np.full((T[1], T[0], 3), (236, 229, 219), np.float32) + np.random.default_rng(1).normal(0, 2.2, (T[1], T[0], 1))
    fond = Image.fromarray(np.clip(papier, 0, 255).astype(np.uint8)).convert('RGBA'); fond.alpha_composite(brut)
    soir = degrade(T, (0, '#5a2a8c'), (.3, '#c8478f'), (.6, '#ff8a6a'), (1, '#ffc48a')); soir.alpha_composite(cuit)
    # Une bande en S, faite d'un millier de traces de soies : départs inégaux, manques, bords secs
    P = COURBE; masque = Image.new('L', T); d = ImageDraw.Draw(masque)
    pt = lambda t: tuple((1 - t) ** 3 * P[0][i] + 3 * (1 - t) ** 2 * t * P[1][i] + 3 * (1 - t) * t * t * P[2][i] + t ** 3 * P[3][i] for i in (0, 1))
    N = 90; axe = [pt(i / N) for i in range(N + 1)]
    for j in range(1500):
        s = r.uniform(-1, 1); bord = abs(s) ** 6; a = r.uniform(0, .05 + .2 * bord) if r.random() < .8 else r.uniform(0, .1); b = 1 - r.uniform(0, .045) - .1 * max(0, s - .62) ** 1.4 * 2.6
        trous = [(r.uniform(.05, .9), r.uniform(.01, .09)) for _ in range(int(bord * 5 + (r.random() < .1)))]
        ligne = []
        for i, (x, y) in enumerate(axe):
            t = i / N; x1, y1 = axe[min(N, i + 1)]; x0, y0 = axe[max(0, i - 1)]; dx, dy = x1 - x0, y1 - y0; n = math.hypot(dx, dy)
            large = LARGE * (.86 + .14 * t) * (1 + .025 * math.sin(t * 9 + 1))
            if a <= t <= b and not any(u < t < u + v for u, v in trous): ligne.append(((x - dy / n * s * large) * k, (y + dx / n * s * large) * k))
            else:
                if len(ligne) > 1: d.line(ligne, fill=255, width=max(2, round(r.uniform(2, 7) * k)), joint='curve')
                ligne = []
        if len(ligne) > 1: d.line(ligne, fill=255, width=max(2, round(r.uniform(2, 7) * k)), joint='curve')
    # Le bord droit sèche : des soies échappées dehors, des griffures dedans
    for j in range(230):
        dehors = j < 90; s = 1 + abs(r.gauss(0, .055)) if dehors else 1 - abs(r.gauss(0, .075)); t0 = r.uniform(-.05, .93); t1 = min(1 - .1 * (s - .62) ** 1.4 * 2.6, t0 + r.uniform(.05, .3) * (1 if dehors else .7)); ligne = []
        for i, (x, y) in enumerate(axe):
            if not t0 <= i / N <= t1: continue
            x1, y1 = axe[min(N, i + 1)]; x0, y0 = axe[max(0, i - 1)]; dx, dy = x1 - x0, y1 - y0; n = math.hypot(dx, dy); q = s * LARGE * (.86 + .14 * i / N) * (1 + .025 * math.sin(i / N * 9 + 1)); ligne.append(((x - dy / n * q) * k, (y + dx / n * q) * k))
        if len(ligne) > 1: d.line(ligne, fill=255 if dehors else 0, width=max(2, round(r.uniform(1.5, 5) * k)), joint='curve')
    masque = masque.filter(ImageFilter.GaussianBlur(.8 * k))
    im = Image.composite(soir, fond, masque).convert('RGB')
    # L'épaisseur de la peinture : un bord clair en haut, une ombre fine dessous
    m = np.asarray(masque.filter(ImageFilter.GaussianBlur(2.2 * k)), np.float32) / 255; g = (np.roll(m, round(3 * k), 0) - np.roll(m, -round(3 * k), 0)) + (np.roll(m, round(3 * k), 1) - np.roll(m, -round(3 * k), 1))
    a = np.asarray(im, np.float32); a = a - np.clip(g, 0, 1)[..., None] * 70 + np.clip(-g, 0, 1)[..., None] * 60
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')
    ombre = Image.new('L', T); ombre.paste(pinceau.getchannel('A'), (round(46 * k), round(70 * k))); ombre = ombre.filter(ImageFilter.GaussianBlur(26 * k)).point(lambda v: v * .42)
    im = Image.composite(Image.new('RGBA', T, '#3a1238'), im, ombre); im.alpha_composite(pinceau)
    ecrire(im.convert('RGB'), 'peinte', 2200, 78)


COURBE, LARGE = ((-140, 1700), (640, 1960), (1080, 1420), (1522, 819)), 345
for n in NOMS or ['poste', 'quai', 'essais', 'peinte']: globals()[n]()
