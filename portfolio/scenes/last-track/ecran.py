# La dalle du portable de l'affiche 5 : un bureau de Mac, la barre de menus et la vraie capture du panneau.
# Usage : python3 ecran.py panneau.webp ecran.png [centre du panneau, en fraction de la largeur]
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC, DST, CX = sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else .5
W, H, BARRE = 2352, 1520, 50
SF = '/System/Library/Fonts/SFNS.ttf'
def police(t, graisse): f = ImageFont.truetype(SF, t); f.set_variation_by_axes([100, 28, 400, graisse]) if len(f.get_variation_axes()) == 4 else None; return f
hexa = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32)

y, x = np.mgrid[0:H, 0:W].astype(np.float32); t = np.clip((x / W * .4 + y / H * .9) / 1.1, 0, 1)[..., None]
ciel = np.where(t < .5, hexa('#6f86e8') + (hexa('#38459a') - hexa('#6f86e8')) * t * 2, hexa('#38459a') + (hexa('#1f2156') - hexa('#38459a')) * (t * 2 - 1))
b = np.clip(1 - np.hypot((x / W - 1) / .8, (y / H - 1.1) / .8), 0, 1)[..., None] ** 1.2; im = Image.fromarray((ciel + (hexa('#ff8a3c') - ciel) * b).clip(0, 255).astype(np.uint8)).convert('RGBA')

# Le panneau seul : la capture porte 65 pixels de fond autour de lui
p = Image.open(SRC).convert('RGBA').crop((65, 65, 743, 1156)); ph = H - BARRE - 34; pl = round(ph * p.width / p.height); p = p.resize((pl, ph), Image.LANCZOS)
r = round(pl * .062); masque = Image.new('L', (pl * 2, ph * 2)); ImageDraw.Draw(masque).rounded_rectangle((0, 0, pl * 2 - 1, ph * 2 - 1), r * 2, 255); masque = masque.resize((pl, ph), Image.LANCZOS)
px, py = round(W * CX - pl / 2), BARRE + 12
ombre = Image.new('RGBA', im.size); ombre.paste((4, 6, 24, 190), (px, py + 26), masque); im.alpha_composite(ombre.filter(ImageFilter.GaussianBlur(34))); im.paste(p, (px, py), masque)

# La barre de menus, avec l'icône de l'app sur sa pastille, au-dessus du panneau
v = Image.new('RGBA', im.size); d = ImageDraw.Draw(v); d.rectangle((0, 0, W, BARRE), fill=(10, 14, 44, 120)); im.alpha_composite(v); d = ImageDraw.Draw(im); g = px + pl - 150
d.text((40, BARRE / 2), 'Terminal', 'white', police(28, 700), 'lm'); d.text((W - 40, BARRE / 2), '08:12', 'white', police(28, 500), 'rm')
v = Image.new('RGBA', im.size); ImageDraw.Draw(v).rounded_rectangle((g, 6, g + 104, BARRE - 6), 11, fill=(255, 255, 255, 70)); im.alpha_composite(v); d = ImageDraw.Draw(im)
d.rounded_rectangle((g + 14, 13, g + 52, BARRE - 13), 6, outline='white', width=3)
for i, h in enumerate((6, 10, 15)): d.rectangle((g + 22 + i * 8, BARRE - 18 - h + 3, g + 26 + i * 8, BARRE - 18), fill='white')
d.text((g + 64, BARRE / 2), '12', 'white', police(28, 600), 'lm')
im.convert('RGB').save(DST)
