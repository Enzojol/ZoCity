# Dessine la carte électronique de l'affiche 3 : pistes, sérigraphie et vrais noms de fichiers de la skill proxmox-ops.
# python3 circuit.py <dossier des polices .ttf> <circuit.png> <cadres-circuit.json>
import sys, json, random
from PIL import Image, ImageDraw, ImageFont
F, OUT, CADRES = sys.argv[1:4]
W, H = 2048, 1760  # 1,20 × 1,03 dm
im = Image.new('RGB', (W, H), '#0b6b49')
d = ImageDraw.Draw(im)
police = lambda n, t: ImageFont.truetype(f'{F}/{n}', t)
random.seed(4)
# Pistes à 45°, du gros circuit vers les petits puis vers le connecteur
def piste(pts, l=9, c='#1c9a6a'):
    d.line(pts, fill=c, width=l, joint='curve')
    for x, y in (pts[0], pts[-1]):
        d.ellipse((x - 13, y - 13, x + 13, y + 13), fill='#d9a441')
        d.ellipse((x - 5, y - 5, x + 5, y + 5), fill='#0a3d2b')
for i in range(26):
    x = 150 + i * 70
    y = 900 + random.randint(0, 60)
    k = random.choice((-70, 0, 70, 140))
    piste([(x, y), (x, y + 180), (x + k, y + 180 + abs(k)), (x + k, 1700)])
for i in range(16):
    y = 130 + i * 44
    piste([(1030, y), (1100 + i * 9, y), (1100 + i * 9 + 60, y + 60 if i % 2 else y - 40), (1960, y + 60 if i % 2 else y - 40)], 8)
for i in range(9):
    x = 190 + i * 92
    piste([(x, 830), (x, 770), (x + 40, 730)], 8)
blanc = '#eafff4'
g = police('Goldman-Bold.ttf', 58)
d.text((130, 34), 'proxmox-ops', font=g, fill=blanc)
d.text((1130, 34), 'references/', font=g, fill=blanc)
d.text((130, 1330), 'scripts/', font=g, fill=blanc)
im.save(OUT)

# Dessus des puces : une planche de textes blancs sur époxy noir
noms = ['SKILL.md', 'host-operations', 'cli-cheatsheet', 'guest-patterns', 'backup-restore', 'storage-full', 'vm-wont-start', 'create-lxc', 'lxc-privileged', 'cluster-config', 'passthrough', 'guard.sh', 'health-check.sh', 'setup.sh']
P = Image.new('RGB', (2048, 2048), '#17171c')
d = ImageDraw.Draw(P)
cadres = {}
def cadre(n, x, y, w, h):
    cadres[n] = (x / 2048, 1 - (y + h) / 2048, (x + w) / 2048, 1 - y / 2048)
f = police('Goldman-Bold.ttf', 190)
d.text((512, 330), 'SKILL.md', font=f, fill='#f2ead6', anchor='mm')
d.text((512, 560), '1 098 mots', font=police('Goldman-Bold.ttf', 124), fill='#ffc21a', anchor='mm')
d.ellipse((60, 60, 120, 120), fill='#0c0c10')
cadre('SKILL.md', 0, 0, 1024, 860)
for i, n in enumerate(noms[1:]):
    x, y = (1024 if i < 5 else 0 if i < 9 else 1024), 0
    y = i * 200 if i < 5 else 900 + (i - 5) * 200 if i < 9 else 1040 + (i - 9) * 200
    t = 118
    while police('Goldman-Bold.ttf', t).getlength(n) > 900:
        t -= 4
    clair = n.endswith('.sh')
    if clair:
        d.rectangle((x, y, x + 1024, y + 200), fill='#c9ccd6')
    d.text((x + 512, y + 98), n, font=police('Goldman-Bold.ttf', t), fill='#16131f' if clair else '#f2ead6', anchor='mm')
    cadre(n, x, y, 1024, 200)
P.save(OUT.replace('.png', '-puces.png'))
json.dump({'noms': noms, 'cadres': cadres}, open(CADRES, 'w'))
