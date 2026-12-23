"""La salle de l'accueil : une pièce de plâtre, un sol poli, neuf dalles de verre pliées sur leur trajectoire.
  blender -b -P salle.py -- vues <dossier> [repos ouverte…|essais.json] [ech=128] [taille=1] [réglage=valeur…]   rendus linéaires (.npy)
  blender -b -P salle.py -- cuire <dossier> [ech=512]                                  lumière de la pièce vide
  python3 salle.py grain <dossier>                 le plâtre taloché, à faire avant tout le reste
  python3 salle.py matieres <dossier> [police]     les images que porteront les dalles, avec leurs textes si une police est donnée
  python3 salle.py tirer <dossier> [nom…]          courbe de tons, en PNG
  python3 salle.py ranger <dossier>                les quatre fichiers de img/salle/
  python3 salle.py controle <dossier>              relit ces fichiers, recompose la pièce vide et la compare au rendu
Repère : x à droite, y en haut, z vers la caméra ; unité, la hauteur d'une dalle. Blender a son z en haut : voir b()."""
import sys, os, json, math, numpy as np
ICI = os.path.dirname(os.path.abspath(__file__)); IMG = os.path.join(ICI, '..', '..', 'img'); SALLE = os.path.join(IMG, 'salle')
try: import bpy
except ImportError: bpy = None

ORDRE = ['gymzo', 'hivezo', 'nox-sereo', 'zocity', 'last-track', 'quizzo', 'photozo', 'skills', 'canstack']
CADRES = {'gymzo': (.5, .27, .49), 'hivezo': (.642, .615, .68), 'nox-sereo': (.5, .37, .66), 'zocity': (.565, .462, .745), 'last-track': (.5, .39, .66),
          'quizzo': (.502, .42, .76), 'photozo': (.505, .4, .76), 'skills': (.53, .45, .88), 'canstack': (.502, .425, .68)}
MARGE = 1.16                                          # les images de plâtre débordent de 8 % de chaque côté

# ---------- La pièce : un profil extrudé selon x ----------
SOL, MUR, AVANT, GORGE, HAUT, DEMI = -.57, -1.5, 1.6, .5, 2.4, 3.2
LONG = (AVANT - MUR - GORGE) + math.pi / 2 * GORGE + (HAUT - SOL - GORGE)      # 5,855
def profil(v):
    """v déroulé (0 devant, 1 en haut du mur) -> z, y, normale z, normale y"""
    d = np.asarray(v, 'f8') * LONG; a = AVANT - MUR - GORGE; q = math.pi / 2 * GORGE; t = np.clip((d - a) / GORGE, 0, math.pi / 2)
    z = np.where(d < a, AVANT - d, MUR + GORGE - GORGE * np.sin(t)); y = np.where(d < a + q, SOL + GORGE - GORGE * np.cos(t), SOL + GORGE + d - a - q)
    return z, y, np.sin(t), np.cos(t)
VERS_SOLEIL = np.array([-.55, .62, .56]); VERS_SOLEIL /= np.linalg.norm(VERS_SOLEIL)

# ---------- La trajectoire, la même que js/pli.js ----------
L = dict(recul=.95, a0=.40, a1=.72, a2=.90, a3=1.24, tour=1.60, b0=1.26, b1=1.74, S=[0, 1.36, 2.24, 3.12, 4.0], D=1.75, foc=1.02, cy=.46)
M = dict(L, foc=.80, a0=.39, a1=.60, a2=.72, a3=.98, b0=1.0, b1=1.4, S=[0, .98, 1.83, 2.68, 3.53])
def chemin(p):
    q = lambda a, b, s: (lambda t: t * t * t * (t * (6 * t - 15) + 10))(np.clip((s - a) / (b - a), 0, 1))
    s = np.linspace(0, 9, 9001); th = -p['recul'] * (q(p['a0'], p['a1'], s) - q(p['a2'], p['a3'], s)) + p['tour'] * q(p['b0'], p['b1'], s); ds = s[1]
    return s, np.cumsum(np.cos(th)) * ds, np.cumsum(np.sin(th)) * ds, th
def rang(p, d):
    """Rang -> longueur d'arc, en Hermite : la vitesse reste continue d'une dalle à l'autre"""
    S = p['S']; S = [-v for v in S[:0:-1]] + S; d = min(max(d + 4, 0), 7.999); k = int(d); t = d - k; pente = lambda i: (S[min(i + 1, 8)] - S[max(i - 1, 0)]) / (min(i + 1, 8) - max(i - 1, 0))
    return S[k] * (1 + 2 * t) * (1 - t) ** 2 + pente(k) * t * (1 - t) ** 2 + S[k + 1] * t * t * (3 - 2 * t) + pente(k + 1) * t * t * (t - 1)
def plier(c, s0, u, y, w):
    """(u le long de la dalle, y, w vers l'avant) -> x, y, z"""
    s = s0 + np.asarray(u); a = np.abs(s); g = np.where(s < 0, -1, 1); x, z, th = np.interp(a, c[0], c[1]) * g, np.interp(a, c[0], c[2]), np.interp(a, c[0], c[3]) * g
    return np.stack([x - np.sin(th) * w, np.broadcast_to(y, x.shape), z + np.cos(th) * w], -1)

# ---------- Réglages ----------
REGLES = dict(
    soleil=3.3, soleil_c=(1., .93, .825), angle=1.3,            # irradiance, teinte, diamètre apparent en degrés
    ciel=2.9, ciel_c=(.93, .972, 1.), zenith=.50, face=.34, droite=3.1, fente=3.,
    albedo=.80, grain=1.7, pas=2.5,
    sol_ior=4., sol_rug=.075, sol_albedo=.46,
    ior=(1.45, 1.50, 1.56), teinte=(.78, .885, .91),
    relief=.36, creux=.010, platre=.78, gamma=1.1,
    couleur=1.0, lueur=3.4, halo=3.2, tranche=.5, baisse=.90,
)
# Montants : la fenêtre est dans le mur de gauche (x = -3,6) ; vitres en (z, y)
FENETRE_X = -3.6
VITRES_Z, VITRES_Y = [(.95, 1.55), (2.75, 3.42), (3.52, 4.19), (4.29, 4.96)], [(-.30, 1.62), (1.72, 3.64), (3.74, 5.66)]
PLAFOND, FOND, COTE = 6.2, 5.8, 3.6

# ======================================================================= hors de Blender
def lire_image(f, mode='RGB'):
    from PIL import Image
    return np.asarray(Image.open(f).convert(mode), 'f4') / 255
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def srgb(c): c = np.clip(c, 0, 1); return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
EPAULE = .60
def tons(x):
    """Droite jusqu'à EPAULE, puis une épaule qui tend vers 1 sans l'atteindre : le blanc garde sa matière"""
    x = np.maximum(x, 0); return np.where(x < EPAULE, x, EPAULE + (1 - EPAULE) * (1 - np.exp(-(x - EPAULE) / (1 - EPAULE))))
def flou(a, r, cycle=False):
    from scipy.ndimage import gaussian_filter
    return gaussian_filter(a, [r, r] + [0] * (a.ndim - 2), mode='wrap' if cycle else 'nearest')

PASSAGE = (2.25 / LONG, 3.15 / LONG); TOUR, GROS = .9, .37      # du poli au plâtre, en v ; deuxième lecture du grain : angle, échelle
PENTE = .10                                           # pente pour R ou V à fond d'échelle
def grain(dossier):
    """Un enduit de chaux monté geste par geste : des passes de taloche en arcs qui se recouvrent, leurs crans, leurs arêtes et leurs manques, puis le sable.
    grain.webp couvre 2 unités : sa luminance est la pente vers la fenêtre (.502 = à plat) ; rouge et bleu s'en écartent du ton de la passe et de son ondulation."""
    from PIL import Image
    n, f, cote = 1024, 2, 2.; M = n * f; pas = cote / M; R = np.random.RandomState(31)
    lisse = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); bord_net = lambda x: 1 / (1 + np.exp(-np.clip(x, -30, 30)))
    def main(x, maille, ampleur=1.):
        """L'irrégularité d'une main le long d'une ligne"""
        k = R.randn(64); x = x / maille + 32; i = np.clip(np.floor(x).astype(int), 0, 62); t = x - i; t = t * t * (3 - 2 * t); return (k[i] * (1 - t) + k[i + 1] * t) * ampleur
    h = flou(R.randn(M, M).astype('f4'), .05 / pas, True); h *= .0009 / h.std(); poli = np.zeros((M, M), 'f4')
    for _ in range(230):
        # Le bras tourne autour de l'épaule : deux familles d'arcs qui se croisent
        lo, la, r = R.uniform(.17, .40), R.uniform(.07, .15), R.uniform(.38, .85); sens = R.choice([-1, 1], p=[.3, .7]); a = (R.normal(.55, .33) if R.rand() < .62 else R.normal(2.25, .35)) + (R.rand() < .5) * math.pi
        c, s = math.cos(a), math.sin(a); d = int((lo + la + .02) / pas); J, I = np.mgrid[-d:d, -d:d].astype('f4') * pas; x0, y0 = R.randint(0, M, 2); ij = np.ix_((np.arange(-d, d) + y0) % M, (np.arange(-d, d) + x0) % M)
        x, y = I * c + J * s, (-I * s + J * c) * sens; p = r * np.arctan2(x, r - y); q = r - np.hypot(x, r - y) + main(p, .12, .0028) + main(p, .02, .0003)
        # Distance au bord de la lame : le long côté et la fin du geste, de biais, se rejoignent en arrondi
        cote_, fin = la - q, lo - p + q * R.normal(0, .5) - q * q * R.uniform(1, 5) + main(q, .03, .0010); ar = R.uniform(.02, .06); bord = np.minimum(cote_, fin) - np.maximum(ar - np.abs(cote_ - fin), 0) ** 2 / (4 * ar)
        # Peu de passes gardent une arête vive : la plupart se fondent dans la suivante
        leve, net = R.rand() < .6, R.rand() ** 1.6; attaque = lisse(-lo, -lo * R.uniform(.0, .5), p) * (lisse(lo, lo * R.uniform(-.1, .5), p) if leve else 1.)
        m = attaque * bord_net((bord - .004 * (1 - net)) / (.0010 + .0045 * (1 - net))) * lisse(-la * 1.05, -la * R.uniform(.1, .7), q); v = h[ij]
        plan = (v * m).sum() / m.sum() + R.normal(.0001, .00030) + 1.6 * (q * R.normal(0, .008) + p * R.normal(0, .0018))
        # La lame laisse ses crans : un profil qui dérive lentement le long du geste
        z = lisse(-lo, lo, p); plan = plan + .85 * (main(q, .0045, .00007) * (1 - z) + main(q, .0045, .00007) * z + main(q, .016, .00012))
        # Là où le dessous est trop creux, la matière ne prend pas : un manque aux bords déchirés
        m *= 1 - bord_net((plan - v - R.uniform(.0022, .0052)) / .00009); h[ij] = v = v + m * (plan - v); poli[ij] = poli[ij] * (1 - m) + m * R.normal(0, 1)
        # Le bourrelet que la lame pousse devant son bord, rompu là où la main allège
        w = R.uniform(.0015, .0032); b = np.clip(main(p + q, .06) * .6 + .5, 0, 1.5) * net * attaque * bord_net((q + la * .5) / .012); h[ij] += .00030 * b * np.where(bord < 0, np.exp(-(bord / w) ** 2), np.exp(-(bord / (w * 3.5)) ** 2))
        # Quelques grains traînés sous la lame : un sillon qui finit sur son grain
        for _ in range(R.poisson(2.5)):
            pg, qg, rg, lg = R.uniform(-lo * .5, lo * .95), R.uniform(-la * .7, la * .95), R.uniform(.0012, .0030), R.uniform(.02, .16)
            h[ij] += (np.exp(-((q - qg) / rg) ** 2) * -.00016 * lisse(pg - lg, pg, p) * (p < pg) + .18 * rg * np.exp(-((q - qg) ** 2 + (p - pg) ** 2) / rg ** 2)) * m
    # Le sable de la chaux affleure, moins là où la lame a serré ; quelques bulles crevées
    def semis(densite, rayon, force):
        g = np.zeros((M, M), 'f4'); k = R.poisson(densite * cote ** 2); np.add.at(g, (R.randint(0, M, k), R.randint(0, M, k)), R.exponential(1, k).astype('f4')); s = rayon / pas; return flou(g, s, True) * 2 * math.pi * s * s * force
    ouvert = np.clip(.75 - .32 * flou(poli, 2, True), .15, 1.6)
    h += .5 * ouvert * (semis(26000, .0017, .00012) + semis(5200, .0032, .00016) + semis(700, .0052, .00030)) - .5 * (semis(260, .0030, .00050) + semis(1500, .0016, .00030))
    pente = lambda z: ((np.roll(z, -1, 1) - np.roll(z, 1, 1)) / 2 / pas, (np.roll(z, -1, 0) - np.roll(z, 1, 0)) / 2 / pas); moyenne = lambda z: z.reshape(n, f, n, f).mean((1, 3))
    gx, gy = pente(flou(h, .7, True)); ox, oy = pente(flou(h, .035 / pas, True)); onde = moyenne(ox * .62 + oy * .55); onde /= onde.std() * 3; ton = moyenne(flou(poli, 1.5, True)) / 3
    # La tangente hyperbolique retient les arêtes : elles restent des arêtes sans devenir des traits
    y = .502 + .5 * np.tanh(moyenne(gx * .55 - gy * .62) / .56 / .15); cr, cb = .10 * np.clip(ton, -1, 1), .10 * np.clip(onde, -1, 1)
    octets = lambda *c: Image.fromarray((np.dstack(c).clip(0, 1) * 255 + .5).astype('u1'))
    os.makedirs(SALLE, exist_ok=True); octets(y + cr, y - (.299 * cr + .114 * cb) / .587, y + cb).save(os.path.join(SALLE, 'grain.webp'), quality=int(os.environ.get('Q', 54)), method=6)
    # Pour Blender : les deux pentes et le ton, dans l'ordre que lit platre_mur, image retournée car il lit par le bas
    octets(*(c[::-1] for c in (.5 + moyenne(gx) / PENTE / 2, .5 + moyenne(gy) / PENTE / 2, .5 + ton / 2))).save(os.path.join(dossier, 'grain.png'))
    print('grain', os.path.getsize(os.path.join(SALLE, 'grain.webp')))

def textes():
    """Nom, phrase et technique, lus dans les fiches du site"""
    import re; D = {}
    for i in ORDRE: s = open(os.path.join(ICI, '..', '..', 'js', 'projets', i + '.js'), encoding='utf-8').read(); D[i] = [re.search(r"\b%s: '([^']+)'" % c, s)[1] for c in ('n', 'k', 'tech')]
    return D
def graver(im, mots, police, clair):
    """Pose les trois textes sur une image de dalle ; l'encre est claire ou sombre selon ce qu'il y a dessous"""
    from PIL import Image, ImageDraw, ImageFont
    if not clair:                                                      # en couleur, le bas s'assombrit doucement sous la technique
        k = np.clip((np.arange(1114) - 830) / 210, 0, 1)[:, None, None]; im = Image.fromarray((np.asarray(im, 'f4') * (1 - .5 * k * k * (3 - 2 * k))).astype('u1'))
    h = 1114 / MARGE; x, y0, y1 = 835 / 2 - .375 * h + .043 * h, 557 - .5 * h, 557 + .5 * h; a = np.asarray(im.convert('L'), 'f4') / 255
    lignes = []
    for mot, corps, gras, y in ((mots[0], .044, 600, y0 + .068 * h), (mots[1], .0315, 500, y0 + .112 * h), (mots[2], .0285, 500, y1 - .046 * h)):
        f = ImageFont.truetype(police, round(corps * h)); f.set_variation_by_axes([gras]); m = Image.new('L', im.size); ImageDraw.Draw(m).text((x, y), mot, font=f, fill=255, anchor='ls'); lignes.append(np.asarray(m, 'f4') / 255)
    im = np.asarray(im, 'f4'); doux = flou(im, 26)
    for bloc, haut, bas in ((lignes[0] + lignes[1], y0, y0 + .12 * h), (lignes[2], y1 - .08 * h, y1)):
        # Sous la gravure le verre est à peine dépoli : l'image s'y calme, et le contraste tient partout
        fond = lin(a[int(haut):int(bas), int(x):int(x + 260)]).mean(); sombre = clair or fond > .33; voile = np.clip(flou(bloc, 20) * 3.2, 0, 1)[..., None] * (.72 if clair else .62)
        calme = doux * .35 + 222 * .65 if clair else doux * .7 + 255 * .3 if sombre else doux * .5; im = im * (1 - voile) + calme * voile; g = bloc[..., None].clip(0, 1); im = im * (1 - g) + 255 * (.10 if sombre else .98) * g
    im = Image.fromarray(im.clip(0, 255).round().astype('u1'))
    return im
def matieres(dossier, police=None):
    """Pour chaque monde, ce que Blender lira : <id>-p.png (plâtre), -n.png (relief), -c.png (couleur), au cadrage de la dalle"""
    from PIL import Image
    fait, T = [], textes(); 
    def rendre(im, i, g): im.save(f'{dossier}/{i}-{g}0.png'); (graver(im, T[i], police, g == 'p') if police else im).save(f'{dossier}/{i}-{g}.png')
    for i in ORDRE:
        x, y, z = CADRES[i]; im = Image.open(os.path.join(IMG, i + '.webp')).convert('RGB'); W, H = im.size; h = z * H * MARGE; w = h * .75 * (835 / 1114) / .75; boite = (x * W - w / 2, y * H - h / 2, x * W + w / 2, y * H + h / 2)
        a = np.asarray(im); cx = np.clip(np.linspace(boite[0], boite[2], 835), 0, W - 1); cy = np.clip(np.linspace(boite[1], boite[3], 1114), 0, H - 1)
        from scipy.ndimage import map_coordinates
        cy, cx = np.meshgrid(cy, cx, indexing='ij'); coul = np.dstack([map_coordinates(a[..., k].astype('f4'), [cy, cx], order=1) for k in range(3)]); rendre(Image.fromarray(coul.clip(0, 255).astype('u1')), i, 'c')
        fp, fn = os.path.join(IMG, 'platre', i + '.webp'), os.path.join(IMG, 'relief', i + '.webp')
        if os.path.exists(fp) and os.path.exists(fn): rendre(Image.open(fp).convert('RGB'), i, 'p'); Image.open(fn).convert('RGB').save(f'{dossier}/{i}-n.png'); fait.append(i); continue
        g = coul.mean(-1) / 255; b = flou(g, 1.5) * .5 + flou(g, 6) * .5; b = (b - b.min()) / (np.ptp(b) + 1e-6); gx, gy = np.gradient(b, axis=1) * 26, -np.gradient(b, axis=0) * 26; f = np.sqrt(1 + gx * gx + gy * gy)
        p = .74 + .20 * (.45 * b + .55 * np.clip(.5 + (g - flou(g, 14)) * 2.2, 0, 1)); rendre(Image.fromarray((p * 255).astype('u1')).convert('RGB'), i, 'p')
        Image.fromarray((np.dstack([.5 - gx / f / 2, .5 - gy / f / 2, b]) * 255).clip(0, 255).astype('u1')).save(f'{dossier}/{i}-n.png')
    print('plâtres définitifs :', fait or 'aucun')

def tirer(dossier, noms):
    from PIL import Image
    R = np.random.RandomState(1)
    for f in sorted(os.listdir(dossier)):
        if f.endswith('.npy') and f.startswith('vue-') and (not noms or f[4:-4] in noms):
            a = np.load(os.path.join(dossier, f)).astype('f4'); im = srgb(tons(a)) * 255 + R.rand(*a.shape) - .5
            Image.fromarray(im.clip(0, 255).round().astype('u1')).save(os.path.join(dossier, f[4:-4] + '.png'))

DIRECT = lambda ny, nz: REGLES['soleil'] / math.pi * np.maximum(0, VERS_SOLEIL[1] * ny + VERS_SOLEIL[2] * nz)     # sans fenêtre, le soleil est exact
def ranger(dossier):
    from PIL import Image
    lire = lambda n: np.load(f'{dossier}/cuit-{n}.npy').astype('f4'); amb = flou(lire('rebonds'), 2.2) + flou(lire('ciel'), 1.2); H, W = amb.shape[:2]
    _, _, nz, ny = profil((np.arange(H) + .5) / H); A = np.repeat(DIRECT(ny, nz)[:, None], W, 1); np.dstack([amb, A]).astype('<f2').tofile(os.path.join(SALLE, 'lumiere.bin'))
    s = lire('soleil') / np.array(REGLES['soleil_c']); h, w = s.shape[:2]; _, _, nz, ny = profil((np.arange(h) + .5) / h); s = flou(s.mean(-1) / DIRECT(ny, nz)[:, None], .7)
    Image.fromarray((s.clip(0, 1) * 255 + .5).astype('u1')).save(os.path.join(SALLE, 'soleil.webp'), quality=72, method=6)
    p = np.minimum(lire('panorama'), 4).reshape(64, 8, 128, 8, 3).mean((1, 3))[::-1]; np.dstack([p, np.ones((64, 128), 'f4')]).astype('<f2').tofile(os.path.join(SALLE, 'ciel.bin'))
    poids = {f: os.path.getsize(os.path.join(SALLE, f)) for f in ('lumiere.bin', 'soleil.webp', 'grain.webp', 'ciel.bin')}; print(poids, 'total', sum(poids.values()))

def prendre(a, u, v, cycle=False):
    """Lecture bilinéaire, comme une texture : u, v de 0 à 1, première ligne v = 0"""
    h, w = a.shape[:2]; x, y = u * w - .5, v * h - .5; i, j = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = (x - i)[..., None], (y - j)[..., None]
    q = (lambda k, n: k % n) if cycle else (lambda k, n: np.clip(k, 0, n - 1)); g = lambda dj, di: a[q(j + dj, h), q(i + di, w)]
    return (g(0, 0) * (1 - fx) + g(0, 1) * fx) * (1 - fy) + (g(1, 0) * (1 - fx) + g(1, 1) * fx) * fy
def viser(O, D):
    """Rayon -> u, v dans la pièce ; hors de la pièce (vers l'avant), nan"""
    with np.errstate(all='ignore'):
        ox, oy, oz = np.moveaxis(O, -1, 0); dx, dy, dz = np.moveaxis(D, -1, 0); d = np.full(ox.shape, np.nan); T = np.full(ox.shape, np.inf); c = 2.6 + math.pi / 2 * GORGE
        def garde(t, bon, val): m = bon & (t > 1e-4) & (t < T); T[m] = t[m]; d[m] = val[m]
        t = (SOL - oy) / dy; z = oz + t * dz; garde(t, (z >= -1) & (z <= AVANT), AVANT - z); t = (MUR - oz) / dz; y = oy + t * dy; garde(t, (y >= SOL + GORGE) & (y <= HAUT), c + y - SOL - GORGE)
        a, b_ = oz + 1, oy - SOL - GORGE; A = dz * dz + dy * dy; B = a * dz + b_ * dy; t = (-B + np.sqrt(B * B - A * (a * a + b_ * b_ - GORGE ** 2))) / A; zz, yy = a + t * dz, b_ + t * dy; garde(t, (zz <= 0) & (yy <= 0), 2.6 + GORGE * np.arctan2(-zz, -yy))
        return (ox + T * dx + DEMI) / 2 / DEMI, d / LONG
def controle(dossier):
    """Le même calcul qu'un moteur en temps réel, à partir des seuls fichiers livrés"""
    from PIL import Image
    ref = np.load(f'{dossier}/vue-vide.npy').astype('f4'); H, W = ref.shape[:2]; f4 = lambda n, h, w: np.fromfile(os.path.join(SALLE, n), '<f2').reshape(h, w, 4).astype('f4')
    lum, ciel, sol, gr = f4('lumiere.bin', 192, 256), f4('ciel.bin', 64, 128)[..., :3], lire_image(os.path.join(SALLE, 'soleil.webp')), lire_image(f'{dossier}/grain.png'); R = REGLES; rng = np.random.RandomState(0)
    j, i = np.mgrid[:H, :W] + .5; D = np.stack([(i - W / 2) / H / L['foc'], (L['cy'] - j / H) / L['foc'], -np.ones((H, W))], -1); D /= np.linalg.norm(D, axis=-1, keepdims=True); O = np.zeros_like(D) + (0, 0, L['D'])
    pas = lambda a, b_, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b_ - a), 0, 1))
    def surface(u, v):
        _, _, nz, ny = profil(v); mur = pas(*PASSAGE, v); U, V = u * 2 * DEMI / R['pas'], v * LONG / R['pas']; c, s = math.cos(TOUR), math.sin(TOUR); g1, g2 = prendre(gr, U, V, True) - .5, prendre(gr, (U * c - V * s) * GROS, (U * s + V * c) * GROS, True) - .5
        k = (.06 + .94 * mur) * 2 * PENTE * R['grain']; gx = (g1[..., 0] + c * g2[..., 0] + s * g2[..., 1]) * k; gy = (g1[..., 1] - s * g2[..., 0] + c * g2[..., 1]) * k
        N = np.stack([-gx, ny - gy * nz, nz + gy * ny], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True); tache = g1[..., 2] + g2[..., 2]
        return N, mur, R['sol_albedo'] + (R['albedo'] - R['sol_albedo']) * mur + tache * (.02 + .015 * mur), ny * VERS_SOLEIL[1] + nz * VERS_SOLEIL[2]
    def mat(u, v):
        N, mur, alb, nl = surface(u, v); l = prendre(lum, u, v); s = prendre(sol, u, v)[..., :1]; return N, mur, alb[..., None] * (l[..., :3] + l[..., 3:] * s * np.array(R['soleil_c']) * (np.maximum(N @ VERS_SOLEIL, 0) / np.maximum(nl, 1e-3))[..., None])
    def loin(D): return prendre(ciel, .5 + np.arctan2(D[..., 0], -D[..., 2]) / 2 / math.pi, .5 + np.arcsin(np.clip(D[..., 1], -1, 1)) / math.pi)
    u, v = viser(O, D); N, mur, dif = mat(u, np.nan_to_num(v)); z, y, _, _ = profil(np.nan_to_num(v)); P = np.stack([u * 2 * DEMI - DEMI, y, z], -1); cos = np.clip(-(D * N).sum(-1), 0, 1); f0 = ((R['sol_ior'] - 1) / (R['sol_ior'] + 1)) ** 2
    F = (f0 + (1 - f0) * (1 - cos) ** 5) * (1 - .93 * mur); spec = np.zeros_like(D); n = 24
    for _ in range(n):
        M_ = N + rng.randn(*N.shape) * ((R['sol_rug'] + (.42 - R['sol_rug']) * mur) ** 2 * .75)[..., None]; M_ /= np.linalg.norm(M_, axis=-1, keepdims=True); Q = D - 2 * (D * M_).sum(-1, keepdims=True) * M_; u2, v2 = viser(P + Q * 1e-3, Q); ok = np.isfinite(v2); spec += np.where(ok[..., None], mat(np.clip(np.nan_to_num(u2, posinf=0, neginf=0), 0, 1), np.nan_to_num(v2))[2], loin(Q)) / n
    im = dif * (1 - F)[..., None] + spec * F[..., None]; a, b_ = srgb(tons(im)), srgb(tons(ref)); e = np.abs(a - b_) * 255
    print('écart moyen %.2f, 95e centile %.2f, maximum %.0f sur 255 ; biais %s' % (e.mean(), np.percentile(e, 95), e.max(), ((a - b_).mean((0, 1)) * 255).round(2)))
    Image.fromarray((np.concatenate([a, b_, .5 + (a - b_) * 4]).clip(0, 1) * 255).astype('u1')).save(f'{dossier}/controle.png')

# ======================================================================= dans Blender
def b(p): p = np.asarray(p, 'f8'); return np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)
class Noeuds:
    """Écriture courte des matières"""
    def __init__(s, nom): s.m = bpy.data.materials.new(nom); s.m.use_nodes = True; s.a = s.m.node_tree; s.a.nodes.clear()
    def __call__(s, genre, sortie=0, op=None, **e):
        n = s.a.nodes.new('ShaderNode' + genre)
        if op: setattr(n, 'operation' if hasattr(n, 'operation') else 'blend_type', op)
        for k, v in e.items():
            if k[0] == '_': setattr(n, k[1:], v); continue
            i = n.inputs[int(k[1:])] if k[0] == 'i' and k[1:].isdigit() else n.inputs[k.replace('_', ' ')]
            if isinstance(v, bpy.types.NodeSocket): s.a.links.new(v, i)
            else: i.default_value = (*v, 1.) if isinstance(v, tuple) and len(v) == 3 and i.type == 'RGBA' else v
        return n if sortie is None else n.outputs[sortie]
    def fin(s, surface): s.a.links.new(surface, s.a.nodes.new('ShaderNodeOutputMaterial').inputs[0]); return s.m
    def image(s, f, brut=False, **k):
        im = bpy.data.images.load(f, check_existing=True); im.colorspace_settings.name = 'Non-Color' if brut else 'sRGB'
        return s('TexImage', _image=im, _interpolation='Cubic', **k)
    def fois(s, a, k): return s('Math', op='MULTIPLY', i0=a, i1=k)
    def plus(s, a, k): return s('Math', op='ADD', i0=a, i1=k)

def maille(nom, sommets, faces, matiere=None, uv=None, lisse=False):
    me = bpy.data.meshes.new(nom); me.from_pydata([tuple(v) for v in b(sommets)], [], [tuple(int(i) for i in f) for f in faces]); me.update()
    if uv is not None:
        c = me.uv_layers.new(name='uv'); idx = np.empty(len(me.loops), 'i4'); me.loops.foreach_get('vertex_index', idx); c.data.foreach_set('uv', np.asarray(uv, 'f4')[idx].ravel())
    if lisse: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    o = bpy.data.objects.new(nom, me); bpy.context.scene.collection.objects.link(o)
    if matiere: me.materials.append(matiere)
    return o
def nappe(P, nom, matiere=None, uv=None, lisse=True, envers=False):
    """Une grille de points (n, m, 3)"""
    n, m = P.shape[:2]; i = np.arange(n * m).reshape(n, m); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    return maille(nom, P.reshape(-1, 3), f[:, ::-1] if envers else f, matiere, None if uv is None else uv.reshape(-1, 2), lisse)

def platre_mur(r, dossier):
    """Le sol poli devient mur de plâtre dans la gorge, sans ligne de raccord"""
    n = Noeuds('piece'); uv = n('UVMap'); sep = n('SeparateXYZ', None, i0=uv); mur = n('MapRange', _interpolation_type='SMOOTHSTEP', i0=sep.outputs[1], i1=PASSAGE[0], i2=PASSAGE[1])
    entre = lambda a, c: n.plus(n.fois(mur, c - a), a); alb = entre(r['sol_albedo'], r['albedo'])
    # Le grain se lit deux fois, à deux échelles et deux angles : le motif ne se répète plus à l'œil
    U, V = n.fois(sep.outputs[0], 2 * DEMI / r['pas']), n.fois(sep.outputs[1], LONG / r['pas']); c, s = math.cos(TOUR), math.sin(TOUR)
    P1 = n('CombineXYZ', i0=U, i1=V); P2 = n('CombineXYZ', i0=n.fois(n.plus(n.fois(U, c), n.fois(V, -s)), GROS), i1=n.fois(n.plus(n.fois(U, s), n.fois(V, c)), GROS))
    g1, g2 = (n('SeparateColor', None, Color=n.image(dossier + '/grain.png', True, Vector=p)) for p in (P1, P2)); fort = n.fois(entre(.06, 1.), 2 * PENTE * r['grain'])
    pente = [n.fois(n.plus(g.outputs[j], -.5), fort) for g in (g1, g2) for j in (0, 1)]
    gx = n.plus(pente[0], n.plus(n.fois(pente[2], c), n.fois(pente[3], s))); gy = n.plus(pente[1], n.plus(n.fois(pente[2], -s), n.fois(pente[3], c)))
    # Pente -> normale : u suit x, v suit le profil (tangente = N × x dans ce repère)
    N = n('NewGeometry', 'Normal'); bit = n('VectorMath', op='CROSS_PRODUCT', i0=N, i1=(1., 0., 0.))
    dec = n('VectorMath', op='ADD', i0=n('CombineXYZ', i0=n.fois(gx, -1)), i1=n('VectorMath', 'Vector', op='SCALE', i0=bit, Scale=n.fois(gy, -1))); Nn = n('VectorMath', op='NORMALIZE', i0=n('VectorMath', op='ADD', i0=N, i1=dec))
    tache = n.plus(g1.outputs[2], n.plus(g2.outputs[2], -1.)); t = n.plus(n.fois(tache, entre(.02, .035)), alb)
    F = n('Fresnel', IOR=r['sol_ior'], Normal=Nn); F = n('Math', op='MULTIPLY', i0=F, i1=n('Math', op='SUBTRACT', i0=1., i1=n.fois(mur, .93)))
    return n.fin(n('MixShader', i0=F, i1=n('BsdfDiffuse', Color=n('CombineColor', i0=t, i1=t, i2=t), Normal=Nn),
                   i2=n('BsdfAnisotropic', Roughness=n.plus(n.fois(tache, .02), entre(r['sol_rug'], .42)), Normal=Nn, Color=(1., 1., 1.))))

def verre(r, chant, couleur=None):
    """Trois verres superposés, un par couleur : la dispersion n'apparaît que là où la lumière traverse de biais.
    Les rayons d'ombre et de lumière diffuse passent droit, sinon il faudrait des caustiques."""
    n = Noeuds('chant' if chant else 'verre'); tr = [n('BsdfGlass', Color=tuple(r['teinte'][k] * (j == k) for j in range(3)), IOR=r['ior'][k], Roughness=0.) for k in range(3)]
    v = n('AddShader', i0=n('AddShader', i0=tr[0], i1=tr[1]), i1=tr[2]) if chant else n('BsdfGlass', Color=(1., 1., 1.), IOR=r['ior'][1], Roughness=0.); lp = n('LightPath', None)
    if couleur: v = n('MixShader', i0=r['tranche'], i1=v, i2=n('Emission', Color=n.image(couleur)))       # la couleur du monde file dans l'épaisseur du verre
    droit = n('BsdfTransparent', Color=(.985, .99, .992)); passe = n('Math', op='MAXIMUM', i0=lp.outputs['Is Shadow Ray'], i1=lp.outputs['Is Diffuse Ray'])
    return n.fin(n('MixShader', i0=passe, i1=v, i2=droit))

def monde(r, dossier, i, ouvert, dos=False):
    """Le bas-relief d'un monde ; découvert, il prend sa couleur et rayonne"""
    n = Noeuds('monde-' + i); lp = n('LightPath', None)
    # Une dalle courbe se reflète dans elle-même : ces reflets-là perdent les textes du haut, qui y seraient en miroir
    haut = n('Math', op='MULTIPLY', i0=n('Math', op='GREATER_THAN', i0=lp.outputs['Glossy Depth'], i1=.5), i1=n('Math', op='GREATER_THAN', i0=n('SeparateXYZ', 2, i0=n('NewGeometry', 'Position')), i1=-.3))
    lue = lambda g: n('Mix', 2, _data_type='RGBA', i0=haut if g == 'p' else lp.outputs['Glossy Depth'], _clamp_factor=True, i6=n.image(f'{dossier}/{i}-{g}.png'), i7=n.image(f'{dossier}/{i}-{g}0.png'))
    p = n('SeparateColor', None, Color=lue('p')); nm = n.image(f'{dossier}/{i}-n.png', True)
    v = n.fois(n('Math', op='POWER', i0=p.outputs[0], i1=r['gamma']), r['platre'] / .787)                  # .787 : le blanc .9 des images, en linéaire
    rel = n('SeparateColor', None, Color=nm); T = n('Tangent', _direction_type='UV_MAP', _uv_map='uv')
    x, y = (n.fois(n.plus(rel.outputs[j], -.5), 2 * r['relief']) for j in (0, 1)); N = n('NewGeometry', 'Normal')
    N = n('VectorMath', op='ADD', i0=N, i1=n('VectorMath', 'Vector', op='SCALE', i0=T, Scale=x)); N = n('VectorMath', op='NORMALIZE', i0=n('VectorMath', op='ADD', i0=N, i1=n('CombineXYZ', i2=y)))
    dif = n('BsdfDiffuse', Color=n('CombineColor', i0=v, i1=v, i2=n.fois(v, .99)), Normal=N); s = dif
    if ouvert:
        c = lue('c'); cam = lp.outputs['Is Diffuse Ray']
        k = r['lueur'] * (r['halo'] if dos else 1)                         # l'œil voit la couleur juste, la pièce en reçoit davantage
        force = n.plus(n.fois(cam, r['couleur'] * (k - 1)), r['couleur'])
        s = n('AddShader', i0=n('BsdfDiffuse', Color=n('VectorMath', 'Vector', op='SCALE', i0=c, Scale=.07), Normal=N), i1=n('Emission', Color=c, Strength=force))
    return n.fin(s)

def dalle(c, s0, i, mat_v, mat_m, mat_dos, r, dossier):
    """Une vraie plaque : deux faces, un chant, deux biseaux ; dedans, la feuille de plâtre sculptée"""
    lx, ly, e, ray, bi = .375, .5, .014, .012, .004
    haut = np.array([(-lx + ray - ray * math.cos(a), ly - ray + ray * math.sin(a)) for a in np.linspace(0, math.pi / 2, 7)]); mil = np.linspace(-lx + ray, lx - ray, 181)[1:-1]
    haut = np.concatenate([haut, np.stack([mil, np.full_like(mil, ly)], -1), (haut * [-1, 1])[::-1]]); k = len(haut)
    dedans = np.sign(haut) * np.maximum(np.abs(haut) - bi, 0) ; dedans[:, 0] = haut[:, 0] * (lx - bi) / lx
    tour = lambda h: np.concatenate([h, (h * [1, -1])[::-1]]); ext, int_ = tour(haut), tour(dedans); m = 2 * k; dedans2 = int_ * .93
    P = np.concatenate([plier(c, s0, q[:, 0], q[:, 1], w) for q, w in ((int_, e), (ext, e - bi), (ext, bi - e), (int_, -e))]); F = []
    for a in range(3):
        for j in range(m): F.append((a * m + j, a * m + (j + 1) % m, (a + 1) * m + (j + 1) % m, (a + 1) * m + j))
    for j in range(k - 1): F.append((j, m - 1 - j, m - 2 - j, j + 1)); F.append((3 * m + j, 3 * m + j + 1, 3 * m + m - 2 - j, 3 * m + m - 1 - j))
    o = maille('dalle-' + i, P, F, mat_v[0], np.tile(np.stack([.5 + dedans2[:, 0] / .75 / MARGE, .5 + dedans2[:, 1] / MARGE], -1), (4, 1)), True); o.data.materials.append(mat_v[1]); o.data.polygons.foreach_set('material_index', [1] * (3 * m) + [0] * (len(F) - 3 * m)); o.data.set_sharp_from_angle(angle=math.radians(20))
    # La feuille : le relief avance vers le regard depuis le fond du verre
    nu, nv, mg = 300, 400, .009; u, y = np.linspace(-lx + mg, lx - mg, nu), np.linspace(ly - mg, -ly + mg, nv); U, Y = np.meshgrid(u, y, indexing='ij'); uv = np.stack([.5 + U / .75 / MARGE, .5 + Y / MARGE], -1)
    im = bpy.data.images.load(f'{dossier}/{i}-n.png', check_existing=True); a = np.array(im.pixels[:], 'f4').reshape(im.size[1], im.size[0], -1)[..., 2]
    prof = a[(uv[..., 1] * (a.shape[0] - 1)).astype(int), (uv[..., 0] * (a.shape[1] - 1)).astype(int)]; bord = np.minimum(np.minimum(lx - np.abs(U), ly - np.abs(Y)) / .02, 1)
    W = -.006 + r['creux'] * (.5 + (prof - .5) * bord); nappe(plier(c, s0, U, Y, W), 'relief-' + i, mat_m, uv)
    nappe(plier(c, s0, U[:, ::nv - 1], Y[:, ::nv - 1], np.full_like(U[:, ::nv - 1], -.0095)), 'dos-' + i, mat_dos, uv[:, ::nv - 1], envers=True)
    for a_, s_ in ((0, 1), (-1, -1)):                                                                    # les petits côtés de la feuille
        for G in ((U[a_], Y[a_], W[a_]), (U[:, a_], Y[:, a_], W[:, a_])):
            nappe(np.stack([plier(c, s0, *G), plier(c, s0, G[0], G[1], np.full_like(G[2], -.0095))]), 'cote-' + i, mat_dos, lisse=False)

def piece(r, dossier):
    murs = platre_mur(r, dossier)
    # u et v prolongés hors du déroulé : la partie cuite va de 0 à 1
    d = np.concatenate([np.linspace(0, 2.6, 27), 2.6 + np.linspace(0, math.pi / 2 * GORGE, 49)[1:], np.linspace(2.6 + math.pi / 2 * GORGE, LONG, 24)[1:]]) / LONG; z, y, _, _ = profil(d); x = np.linspace(-DEMI, DEMI, 33)
    X, Z = np.meshgrid(x, z, indexing='ij'); Y = np.broadcast_to(y, X.shape); uv = np.stack(np.broadcast_arrays((X + DEMI) / 2 / DEMI, d), -1); P = np.stack([X, Y, Z], -1)
    o = nappe(P, 'piece', murs, uv)
    for g in (-1, 1): nappe(np.stack([P[0 if g < 0 else -1] * [0, 1, 1] + [g * v, 0, 0] for v in ((DEMI, COTE) if g > 0 else (COTE, DEMI))]), 'cote', murs, uv[[0, -1]])
    plan = lambda a, c, d_: nappe(np.array([[a, c], [d_, np.add(d_, np.subtract(c, a))]], 'f8'), 'paroi', murs, np.ones((2, 2, 2)), lisse=False)
    T, A = PLAFOND, FOND; plan((-COTE, SOL, A), (COTE, SOL, A), (-COTE, SOL, AVANT)); plan((-COTE, HAUT, MUR), (COTE, HAUT, MUR), (-COTE, T, MUR)); plan((-COTE, T, MUR), (COTE, T, MUR), (-COTE, T, A)); plan((-COTE, SOL, A), (COTE, SOL, A), (-COTE, T, A)); plan((COTE, SOL, MUR), (COTE, SOL, A), (COTE, T, MUR))
    zs = sorted({MUR, A, *sum(map(list, VITRES_Z), [])}); ys = sorted({SOL, T, *sum(map(list, VITRES_Y), [])})
    for z0, z1 in zip(zs, zs[1:]):
        for y0, y1 in zip(ys, ys[1:]):
            if not ((z0, z1) in VITRES_Z and (y0, y1) in VITRES_Y): plan((FENETRE_X, y0, z0), (FENETRE_X, y0, z1), (FENETRE_X, y1, z0))
    return o

def lampe(nom, genre, force, couleur, lieu=(0, 0, 0), vers=None, taille=None, **k):
    d = bpy.data.lights.new(nom, genre); d.energy = force; d.color = couleur; o = bpy.data.objects.new(nom, d); bpy.context.scene.collection.objects.link(o)
    if taille: d.shape = 'RECTANGLE'; d.size, d.size_y = taille
    for a, v in k.items(): setattr(d, a, v)
    from mathutils import Vector
    o.location = b(lieu); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector(b(vers)).to_track_quat('-Z', 'Y'); o.visible_camera = False
    return o
def lumieres(r, quoi='tout'):
    if quoi != 'reste': lampe('soleil', 'SUN', r['soleil'], r['soleil_c'], vers=-VERS_SOLEIL, angle=math.radians(r['angle']))
    if quoi == 'soleil': return
    z0, z1, y0, y1 = VITRES_Z[0][0], VITRES_Z[-1][1], VITRES_Y[0][0], VITRES_Y[-1][1]; aire = (z1 - z0) * (y1 - y0)
    rad = lambda w, a: w * a * math.pi                                                                    # radiance -> watts d'une lampe plane
    lampe('ciel', 'AREA', rad(r['ciel'], aire), r['ciel_c'], (FENETRE_X - .12, (y0 + y1) / 2, (z0 + z1) / 2), (1, 0, 0), (z1 - z0, y1 - y0))
    lampe('zenith', 'AREA', rad(r['zenith'], 30), (1., .992, .98), (0, PLAFOND - .05, 2.), (0, -1, 0), (6, 5))
    lampe('face', 'AREA', rad(r['face'], 48.7), (1., .99, .975), (0, (PLAFOND + SOL) / 2, FOND - .05), (0, 0, -1), (7.2, 6.77))
    lampe('droite', 'AREA', rad(r['droite'], 2.6 * 4.4), (.97, .99, 1.), (COTE - .05, 1.7, 2.3), (-1, 0, 0), (2.6, 4.4))
    # Une haute porte entrouverte derrière le spectateur : son reflet, aux bords fondus, glisse sur les dalles
    n = Noeuds('porte'); x = n('SeparateXYZ', 0, i0=n('UVMap')); k = n('Math', op='POWER', i0=n('Math', op='SINE', i0=n.fois(x, math.pi)), i1=1.6)
    P = np.array([[(-1.75 + .95 * u + .12 * (y - 2), y, FOND - .08) for y in (SOL, PLAFOND)] for u in np.linspace(0, 1, 9)]); u = np.stack(np.meshgrid(np.linspace(0, 1, 9), (0, 1), indexing='ij'), -1)
    o = nappe(P, 'porte', n.fin(n('Emission', Color=(1., .985, .96), Strength=n.fois(k, r['fente']))), u, envers=True); o.visible_camera = False

VUES = {'repos': {}, 'ouverte': {'ouvert': 0}, 'voisine': {'ouvert': 1}, 'pli': {'d': .4}, 'telephone': {'jeu': 'M', 'format': (390, 664)}, 'vide': {'vide': True}, 'large': {'format': (2560, 1300)}}
def vider():
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
    for d in pr.devices: d.use = d.type != 'CPU'
    S.cycles.device = 'GPU'; S.world = bpy.data.worlds.new('noir'); S.world.use_nodes = True; S.world.node_tree.nodes['Background'].inputs[1].default_value = 0; c = S.cycles
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces, c.caustics_reflective, c.caustics_refractive, c.sample_clamp_indirect = 24, 8, 8, 16, 24, False, False, 8.
    S.view_settings.view_transform = 'Raw'; S.render.film_transparent = False
    return S
def garder(S, dossier, nom):
    """Le rendu linéaire, première ligne en haut"""
    f = f'{dossier}/{nom}.exr'; S.render.image_settings.file_format = 'OPEN_EXR'; S.render.image_settings.color_depth = '32'; S.render.filepath = f; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(f); im.colorspace_settings.name = 'Non-Color'; w, h = im.size; a = np.empty(w * h * im.channels, 'f4'); im.pixels.foreach_get(a); np.save(f'{dossier}/{nom}.npy', a.reshape(h, w, -1)[::-1, :, :3].astype('f4')); os.remove(f)
def vue(dossier, nom, v, r, ech, taille):
    S = vider(); p = M if v.get('jeu') == 'M' else L; W, H = v.get('format', (1440, 860)); piece(r, dossier); lumieres(dict(r, **{k: r[k] * r['baisse'] for k in ('soleil', 'ciel', 'zenith', 'face', 'droite', 'fente')}) if 'ouvert' in v else r)
    if not v.get('vide'):
        c = chemin(p); mv = [verre(r, j) for j in (0, 1)]; n = Noeuds('dos'); dos = n.fin(n('BsdfDiffuse', Color=(.80, .80, .795)))
        for k in range(-4, 5):
            i = ORDRE[(k + v.get('centre', 0)) % 9]; dalle(c, rang(p, k - v.get('d', 0)), i, [mv[0], verre(r, 1, f'{dossier}/{i}-c0.png')] if v.get('ouvert') == k else mv, monde(r, dossier, i, v.get('ouvert') == k), monde(r, dossier, i, True, True) if v.get('ouvert') == k else dos, r, dossier)
    cam = bpy.data.cameras.new('oeil'); o = bpy.data.objects.new('oeil', cam); S.collection.objects.link(o); S.camera = o; o.location = b((0, 0, p['D'])); o.rotation_euler = (math.pi / 2, 0, 0)
    g = max(W, H); cam.sensor_width = 36; cam.lens = 36 * p['foc'] * H / g; cam.shift_y = -(.5 - p['cy']) * H / g; cam.clip_start = .01
    S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = round(W * taille), round(H * taille), 100
    if 'coin' in v: S.render.use_border = S.render.use_crop_to_border = True; S.render.border_min_x, S.render.border_max_y, S.render.border_max_x, S.render.border_min_y = v['coin'][0], 1 - v['coin'][1], v['coin'][2], 1 - v['coin'][3]
    S.cycles.samples = ech; S.cycles.use_denoising = True; S.cycles.denoiser = 'OPENIMAGEDENOISE'; S.cycles.pixel_filter_type = 'BLACKMAN_HARRIS'; garder(S, dossier, 'vue-' + nom)

def cuire(dossier, r, ech):
    """Éclairement de la pièce vide, divisé par pi : ce que renverrait un blanc parfait"""
    for nom, quoi, passe, W, H, e in (('rebonds', 'tout', {'INDIRECT'}, 256, 192, ech * 4), ('ciel', 'reste', {'DIRECT'}, 256, 192, ech * 2), ('soleil', 'soleil', {'DIRECT'}, 1024, 768, ech)):
        S = vider(); o = piece(dict(r, grain=0.), dossier); lumieres(r, quoi); im = bpy.data.images.new(nom, W, H, float_buffer=True); im.colorspace_settings.name = 'Non-Color'
        a = o.data.materials[0].node_tree; n = a.nodes.new('ShaderNodeTexImage'); n.image = im; a.nodes.active = n; bpy.context.view_layer.objects.active = o; o.select_set(True); S.cycles.samples = e; S.cycles.use_denoising = False
        bpy.ops.object.bake(type='DIFFUSE', pass_filter=passe, margin=0, use_clear=True); p = np.empty(W * H * 4, 'f4'); im.pixels.foreach_get(p); np.save(f'{dossier}/cuit-{nom}.npy', p.reshape(H, W, 4)[..., :3])
    # Ce que voit une dalle : panorama pris au centre de la dalle du milieu, sources visibles
    S = vider(); piece(r, dossier); lumieres(r)
    for o in S.objects: o.visible_camera = True
    cam = bpy.data.cameras.new('oeil'); o = bpy.data.objects.new('oeil', cam); S.collection.objects.link(o); S.camera = o; o.rotation_euler = (math.pi / 2, 0, 0); cam.type = 'PANO'; cam.panorama_type = 'EQUIRECTANGULAR'; cam.clip_start = .01
    S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = 1024, 512, 100; S.cycles.samples = 256; garder(S, dossier, 'cuit-panorama')

def valeur(t):
    try: return tuple(json.loads(t)) if t[0] == '[' else float(t)
    except ValueError: return t
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if bpy else sys.argv[1:]; quoi, dossier = a[0], os.path.abspath(a[1]); os.makedirs(dossier, exist_ok=True); libres = [t for t in a[2:] if '=' not in t]; k = {t.split('=')[0]: valeur(t.split('=', 1)[1]) for t in a[2:] if '=' in t}
    if quoi == 'grain': grain(dossier)
    if quoi == 'matieres': matieres(dossier, *libres)
    if quoi == 'tirer': tirer(dossier, libres)
    if quoi == 'cuire': cuire(dossier, dict(REGLES, **{q: w for q, w in k.items() if q in REGLES}), int(k.get('ech', 512)))
    if quoi == 'ranger': ranger(dossier)
    if quoi == 'controle': controle(dossier)
    if quoi == 'vues':
        # Une série d'essais : vues <dossier> essais.json, où chaque essai donne sa vue et ses réglages
        lot = json.load(open(libres[0])) if libres and libres[0].endswith('.json') else [dict(k, vue=n, nom=n) for n in (libres or ['repos', 'ouverte', 'voisine', 'pli', 'telephone'])]
        for e in lot:
            if e['vue'] == 'cuire': cuire(dossier, REGLES, e['ech']); continue
            e = dict(k, **e); e = {q: tuple(w) if isinstance(w, list) else w for q, w in e.items()}
            vue(dossier, e['nom'], dict(VUES[e['vue']], **{q: int(e[q]) for q in ('centre', 'ouvert') if q in e}, **{q: e[q] for q in ('d', 'coin', 'format') if q in e}), dict(REGLES, **{q: w for q, w in e.items() if q in REGLES}), int(e.get('ech', 128)), e.get('taille', 1))
