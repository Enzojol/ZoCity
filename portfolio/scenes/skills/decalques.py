# Planche des sérigraphies et autocollants. python3 decalques.py <dossier des polices> <sortie.png> <cadres.json>
import sys, json, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
from math import cos, sin, pi
F, OUT, JS = sys.argv[1:4]
W, H, E = 1024, 512, 3
P = Image.new('RGBA', (W * E, H * E), (0, 0, 0, 0))
cadres = {}
pol = lambda n, t: ImageFont.truetype(f'{F}/{n}.ttf', int(t * E))
IV, NU, JA, RO = '#f3e6c8', '#140e26', '#ffc21a', '#ef3b1c'
random.seed(15)


def poser(nom, x, y, w, h, f):
    t = Image.new('RGBA', (w * E, h * E), (0, 0, 0, 0))
    f(t, ImageDraw.Draw(t), w * E, h * E)
    P.paste(t, (x * E, y * E))
    cadres[nom] = (x / W, 1 - (y + h) / H, (x + w) / W, 1 - y / H)


def texte(s, police, taille, coul=IV):
    return lambda t, d, w, h: d.text((w / 2, h / 2), s, font=pol(police, taille), fill=coul, anchor='mm')


def user(t, n, clair=False):
    """Écailles et rayures : l'encre manque par endroits."""
    a = t.getchannel('A')
    m = Image.new('L', t.size, 255)
    d = ImageDraw.Draw(m)
    for _ in range(n):
        x, y = random.random() * t.width, random.choice((random.random() ** 3, 1 - random.random() ** 3)) * t.height
        r = random.expovariate(1) * 3 * E
        d.polygon([(x + r * random.uniform(.4, 1.2) * cos(k), y + r * random.uniform(.3, .9) * sin(k)) for k in [i * pi / 4 for i in range(8)]], fill=0)
    for _ in range(n // 8):
        x, y = random.random() * t.width, random.random() * t.height
        d.line((x, y, x + random.uniform(-60, 60) * E, y + random.uniform(-9, 9) * E), fill=70, width=E // 2 + 1)
    t.putalpha(ImageChops.multiply(a, m.filter(ImageFilter.GaussianBlur(.8))))


def souffler(t, d, w, h):
    d.rounded_rectangle((4 * E, 4 * E, w - 4 * E, h - 4 * E), 16 * E, fill=IV)
    d.rounded_rectangle((12 * E, 12 * E, w - 12 * E, h - 12 * E), 10 * E, outline=RO, width=5 * E)
    cx, cy, r = 78 * E, h / 2, 46 * E
    for k, l in ((-22, 44), (0, 56), (22, 44)):  # le souffle
        d.line((cx - 26 * E, cy + k * E * .8, cx + (l - 26) * E, cy + k * E * .8), fill=NU, width=8 * E)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=RO, width=11 * E)
    d.line((cx - r * .7, cy - r * .7, cx + r * .7, cy + r * .7), fill=RO, width=11 * E)
    d.text((142 * E, 36 * E), 'NE PAS SOUFFLER', font=pol('RubikMonoOne-Regular', 18.5), fill=NU, anchor='lm')
    d.text((142 * E, 72 * E), 'DANS LA CARTOUCHE', font=pol('RubikMonoOne-Regular', 16), fill=NU, anchor='lm')
    d.text((142 * E, 106 * E), 'il suffit de la brancher', font=pol('KaushanScript-Regular', 27), fill=RO, anchor='lm')
    user(t, 55)


def cadran(t, d, w, h):
    for i in range(11):
        a = (-225 + i * 27) * pi / 180
        r0, r1 = .355 * w, (.40 if i % 5 else .42) * w
        d.line((w / 2 + r0 * cos(a), h / 2 + r0 * sin(a), w / 2 + r1 * cos(a), h / 2 + r1 * sin(a)), fill=IV, width=4 * E)
        d.text((w / 2 + .465 * w * cos(a), h / 2 + .465 * w * sin(a)), str(i), font=pol('Michroma-Regular', 10), fill=IV, anchor='mm')


def bandes(t, d, w, h):
    for i, c in enumerate((RO, '#ff7a12', JA, '#12a87c', '#2743e0', '#ff6fa8')):
        a = i * w * .13
        d.polygon([(a + h * .5, 0), (a + h * .5 + w * .115, 0), (a + w * .115, h), (a, h)], fill=c)


poser('souffler', 0, 0, 420, 140, souffler)
poser('cadran', 0, 150, 256, 256, cadran)
poser('marche', 430, 0, 200, 50, lambda t, d, w, h: (texte('marche', 'Michroma-Regular', 24)(t, d, w, h), user(t, 14)))
poser('ejecter', 430, 60, 200, 50, lambda t, d, w, h: (texte('éjecter', 'Michroma-Regular', 24)(t, d, w, h), user(t, 14)))
poser('un', 640, 0, 60, 60, texte('1', 'Michroma-Regular', 34))
poser('deux', 710, 0, 60, 60, texte('2', 'Michroma-Regular', 34))
poser('oui', 430, 150, 220, 120, texte('OUI', 'BowlbyOne-Regular', 74))
poser('non', 430, 280, 220, 120, texte('NON', 'BowlbyOne-Regular', 74))
poser('fleche', 660, 150, 140, 140, lambda t, d, w, h: (d.polygon([(w / 2, h * .16), (w * .88, h * .6), (w * .12, h * .6)], fill=IV), d.rectangle((w * .12, h * .7, w * .88, h * .84), fill=IV)))
poser('bandes', 660, 300, 252, 70, bandes)
P.resize((W, H), Image.LANCZOS).save(OUT)
json.dump(cadres, open(JS, 'w'))
