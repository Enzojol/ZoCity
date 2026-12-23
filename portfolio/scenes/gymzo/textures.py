# Fabrique les affiches du mur : couleur + découpe (PNG), relief et colle (NPZ)
# UNBOUNDED_900=<police> CORPS=<dossier des images du corps, en PNG, non fournies> python3 textures.py [affiche ...]
import numpy as np, cv2, os, sys
from PIL import Image, ImageDraw, ImageFont
ICI = os.path.dirname(os.path.abspath(__file__)); T = os.path.join(ICI, 'tex')
CORPS = os.environ['CORPS']  # images « mur-* » du corps de verre
PO = os.environ['UNBOUNDED_900']  # chemin de Unbounded_900Black.ttf (Google Fonts)
MM = 1000  # pixels par mètre
ORANGE = np.array([255, 78, 14]) / 255; CREME = np.array([240, 228, 203]) / 255
NOIR = np.array([15, 13, 12]) / 255; ROSE = np.array([255, 42, 112]) / 255
VIOLET = np.array([44, 32, 112]) / 255; VIF = np.array([112, 66, 255]) / 255
PAPIER = np.array([236, 230, 216]) / 255

def fbm(h, w, taille, graine, octaves=4, ay=1.0):
    r = np.random.default_rng(graine); s = np.zeros((h, w), np.float32); a = 1.; tot = 0
    for o in range(octaves):
        t = max(taille / 2 ** o, 2)
        g = r.random((int(h / (t * ay)) + 4, int(w / t) + 4)).astype(np.float32)
        s += a * cv2.resize(g, (w + int(2 * t), h + int(2 * t)), interpolation=cv2.INTER_CUBIC)[:h, :w]
        tot += a; a *= .5
    return s / tot - .5

# ---------- corps de verre ----------
def verre(im, nom, larg=1., cx=.5, bas=1., encre=1.6):
    """Pose un corps rendu sur l'affiche ; rend aussi la part de couleur, qui luit un peu. encre : verre plus dense à l'impression"""
    H, W = im.shape[:2]; c = Image.open(f'{CORPS}/{nom}.png').convert('RGBA')
    l = int(W * larg); c = c.resize((l, int(c.height * l / c.width)), Image.LANCZOS)
    p = Image.new('RGBA', (W, H)); p.paste(c, (int(W * cx - l / 2), int(H * bas - c.height)))
    q = np.asarray(p, np.float32) / 255; rgb, a = q[..., :3], q[..., 3]
    vif = np.clip((rgb.max(2) - rgb.min(2) - .35) * 3, 0, 1) * a
    return mele(im, rgb, 1 - (1 - a) ** encre), cv2.GaussianBlur(vif, (0, 0), 2)

def geant(im, s, larg, sol, dessus, dessous, passe=.24):
    """Le mot géant : la ligne du sol le coupe, l'encre s'inverse dessous"""
    H, W = im.shape[:2]; y = int(H * sol); f = ImageFont.truetype(PO, 400); b = f.getbbox(s); h = (b[3] - b[1]) * larg * W / (b[2] - b[0])
    haut, bas = (texte(im, s, W / 2, y - h * (.5 - passe), larg * W, c) for c in (dessus, dessous)); haut[y:] = bas[y:]; return haut

def mele(a, b, t): return a * (1 - t[..., None]) + b * t[..., None]

def texte(img, s, cx, cy, larg, coul, rot=0):
    f = ImageFont.truetype(PO, 400); b = f.getbbox(s); k = larg / (b[2] - b[0])
    f = ImageFont.truetype(PO, int(400 * k)); b = f.getbbox(s)
    c = Image.new('L', (b[2] - b[0] + 8, b[3] - b[1] + 8)); ImageDraw.Draw(c).text((4 - b[0], 4 - b[1]), s, 255, f)
    if rot: c = c.rotate(rot, expand=True)
    p = Image.new('L', (img.shape[1], img.shape[0])); p.paste(c, (int(cx - c.width / 2), int(cy - c.height / 2)))
    return mele(img, np.array(coul), np.asarray(p, np.float32) / 255)

def fond(H, W, c): return np.ones((H, W, 3), np.float32) * np.array(c, np.float32)

# ---------- dessins ----------
def trame(im, pas, trait, force): im[np.arange(im.shape[0]) % pas < trait] *= 1 - force; return im

def d_centre(H, W):
    # l'écran d'accueil de l'application : champ os rayé, mot derrière le verre, sol noir, tranche orange
    sol = .745; im = fond(H, W, CREME); im[int(H * sol):] = NOIR; im = trame(im, 15, 3.4, .13)
    im = geant(im, 'PECS', .96, sol, NOIR, CREME); im, m = verre(im, 'mur-centre', 1.0, .5, .985, 1.9)
    e = 52
    for x in (e, W - e - 17):
        for x0, x1, y1 in ((x, x + 17, e + 85), (e if x == e else W - e - 85, e + 85 if x == e else W - e, e + 17)): im[e:y1, x0:x1] = np.array([1., .33, .0])
    return im, m

def d_bandeau(H, W): return fond(H, W, ORANGE), None

def d_nuit(H, W):
    im = fond(H, W, VIOLET); im[int(H * .8):] = NOIR; im = trame(im, 11, 3, .25)
    im = geant(im, 'DOS', .94, .8, VIF, CREME); return verre(im, 'mur-nuit', 1.12, .5, 1.02, 1.5)

def d_fait(H, W):
    im = fond(H, W, ROSE); im[int(H * .86):] = NOIR; im = geant(im, 'FAIT', .95, .86, NOIR, CREME)
    return verre(im, 'mur-rose', 1.18, .5, 1.03, 1.7)[0], None

def d_bras(H, W): return verre(fond(H, W, NOIR), 'mur-bras', 1.12, .5, 1.02, 1.5)

def d_relief(H, W):
    # douze semaines de séries, une ligne chacune
    im = Image.new('RGB', (W, H), tuple(np.uint8(NOIR * 255))); d = ImageDraw.Draw(im); r = np.random.default_rng(9); x = np.arange(0, W + 9, 9)
    for s in range(12):
        base = H * (.30 + .052 * s); h = H * .26 * np.exp(-((x / W - .5) / (.13 + .012 * s)) ** 4) * r.uniform(.45, 1, len(x)); h = np.convolve(h, [.25, .5, .25], 'same') + 2
        p = list(zip(x.tolist(), (base - h).tolist())); d.polygon(p + [(W, base + 60), (0, base + 60)], fill=tuple(np.uint8(NOIR * 255)))
        d.line(p, fill=tuple(np.uint8((ROSE if s == 11 else CREME) * 255)), width=9 if s == 11 else 5, joint='curve')
    return np.asarray(im, np.float32) / 255, None

def d_70(H, W):
    im = fond(H, W, ORANGE); im = texte(im, '70', W / 2, H * .36, W * .86, NOIR); im = texte(im, 'KG', W / 2, H * .74, W * .86, CREME); return im, None

def d_reps(H, W):
    im = fond(H, W, NOIR); im = texte(im, '8', W / 2, H * .36, W * .62, CREME)
    im[int(H * .70):int(H * .715), int(W * .1):int(W * .9)] = ORANGE; im = texte(im, 'REPS', W / 2, H * .82, W * .8, ORANGE); return im, None

def d_push(H, W):
    im = fond(H, W, CREME); im[:, :int(W * .16)] = ORANGE
    return texte(im, 'PUSH', W * .60, H * .5, H * .88, NOIR, 90), None

def d_haltere(H, W):
    im = fond(H, W, CREME); p = Image.new('L', (W * 2, H * 2)); d = ImageDraw.Draw(p); cx, cy = W, H * .98
    def r(x0, x1, h): d.rounded_rectangle((cx + x0 * W, cy - h * W, cx + x1 * W, cy + h * W), 14, fill=255)
    r(-.95, .95, .045)
    for s in (-1, 1):
        for a, b, h in ((.34, .50, .62), (.54, .66, .46), (.69, .77, .28)): r(*sorted((s * a, s * b)), h)
    p = np.asarray(p.resize((W, H), Image.LANCZOS), np.float32) / 255
    yy, xx = np.mgrid[0:H, 0:W]; disque = np.clip(W * .43 - np.hypot(xx - W / 2, yy - H * .49), 0, 1)
    im = mele(im, ORANGE, disque); return mele(im, NOIR, p), None

def d_bandes(H, W):
    im = fond(H, W, ORANGE); y = 0; i = 0
    while y < H:
        e = int(6 + 46 * (y / H) ** 1.2); im[y:y + e] = NOIR; y += e + int(40 - 26 * y / H); i += 1
    return im, None

def d_code(H, W):
    im = fond(H, W, CREME); r = np.random.default_rng(4); x = int(W * .1)
    while x < W * .9:
        e = int(r.choice([5, 8, 14, 22])); im[int(H * .1):int(H * .9), x:min(x + e, int(W * .9))] = ORANGE if r.random() < .15 else NOIR; x += e + int(r.choice([5, 8, 13]))
    return im, None

def d_uni_noir(H, W): return fond(H, W, NOIR), None
def d_uni_creme(H, W): return fond(H, W, CREME * .95), None

# ---------- papier : relief, déchirures, usure ----------
def froisser(H, W, g, plis, force, bulles, creux):
    """relief en mètres sur grille demi-résolution"""
    r = np.random.default_rng(g); h, w = H // 2, W // 2
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) * 2 / MM
    z = fbm(h, w, 60, g, 3) * .0022 * creux
    a = np.zeros_like(z)
    for i in range(plis):
        cx, cy = r.random() * W / MM, r.random() * H / MM
        t = r.normal(np.pi / 2, .5) if r.random() < .7 else r.random() * np.pi
        L = r.uniform(.05, .30); la = r.uniform(.0022, .0055); amp = force * r.uniform(.0010, .0036)
        u = (xx - cx) * np.cos(t) + (yy - cy) * np.sin(t); v = -(xx - cx) * np.sin(t) + (yy - cy) * np.cos(t)
        v = v - r.uniform(-.3, .3) * u * u / L - .006 * np.sin(u * r.uniform(12, 40) + r.random() * 6)
        e = np.exp(-(u / L) ** 4); a = np.maximum(a, amp * e * (1 / (1 + (v / la) ** 2)))
    b = np.zeros_like(z)
    for i in range(bulles):
        cx, cy = r.random() * W / MM, r.random() * H / MM; R = r.uniform(.008, .034); s = r.uniform(.6, 1.7)
        d = np.sqrt(((xx - cx) / s) ** 2 + ((yy - cy) * s) ** 2) / R
        b = np.maximum(b, R * .16 * np.sqrt(np.clip(1 - d ** 2, 0, 1)))
    b = cv2.GaussianBlur(b, (0, 0), 2)
    return z + a + b, a, b

def affiche(nom, dessin, w, h, graine, plis=40, force=1., bulles=14, creux=1., dech=(), fane=0., usure=.5, lisse=None):
    W, H = int(w * MM), int(h * MM); im, lum = dessin(H, W); im = im.astype(np.float32)
    z, a, b = froisser(H, W, graine, plis, force, bulles, creux)
    if lisse:  # zone calme : relief atténué au centre
        z = z * lisse; a = a * lisse
    A = cv2.resize(a, (W, H)); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32) / MM
    n1 = fbm(H, W, 60, graine + 5, 5); n2 = fbm(H, W, 9, graine + 6, 3); n3 = fbm(H, W, 220, graine + 7, 4)
    # encre inégale, arêtes usées
    im = im * (1 + n1[..., None] * .10 + n2[..., None] * .07)
    use = np.clip((A / .0036 - .55 + n2 * 1.4) * 3, 0, 1) * usure
    use = np.maximum(use, np.clip((n2 + n3 * .9 - .47 + .12 * usure) * 9, 0, 1) * usure * .7)
    im = mele(im, PAPIER, use)
    if fane:
        g = im.mean(2, keepdims=True); im = im * (1 - .55 * fane) + g * .55 * fane; im = im * (1 - .28 * fane) + np.array([.62, .56, .47]) * .28 * fane
        im *= 1 - .45 * fane * np.clip(n3 * 2 + .4, 0, 1)[..., None]
    im *= (1 - np.clip(n3 * 1.2, 0, .22) * .35)[..., None]
    # découpe : bord presque droit + déchirures (x, y, angle, amplitude) ; matière gardée côté normal
    f = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy)) + n2 * .0016 - .0010
    fibre = np.zeros((H, W), np.float32)
    for (x0, y0, ang, amp) in dech:
        c, s = np.cos(np.radians(ang)), np.sin(np.radians(ang))
        q = (xx - x0) * c + (yy - y0) * s + n1 * amp + n3 * amp * 1.4 + n2 * .010
        lw = .010 + .040 * np.clip(n1 + .42 + n3, .1, 1) ** 2
        fibre = np.maximum(fibre, np.clip((lw - q) / .0015, 0, 1)); f = np.minimum(f, q)
    im = mele(im, PAPIER * (1 + n2[..., None] * .22), fibre)
    alpha = np.clip(f / .0010 + .5, 0, 1)
    Image.fromarray(np.uint8(np.clip(np.dstack([im, alpha]), 0, 1) * 255), 'RGBA').save(f'{T}/{nom}.png')
    # colle : larges coups de brosse brillants
    col = np.clip(fbm(H // 2, W // 2, 260, graine + 9, 3) * 2.6 + fbm(H // 2, W // 2, 26, graine + 10, 2, ay=9) * 1.1 + .45, 0, 1)
    M = cv2.resize(lum, (W // 2, H // 2)) if lum is not None else np.zeros_like(z)
    Image.fromarray(np.uint8(np.dstack([col, np.clip(M, 0, 1), np.clip(a / .004, 0, 1)]) * 255)).save(f'{T}/{nom}_m.png')
    np.savez_compressed(f'{T}/{nom}.npz', z=z.astype(np.float32), taille=np.float32([w, h]))
    print(nom, W, H, flush=True)

L = dict(
 centre=lambda: affiche('centre', d_centre, 1.44, 1.94, 11, 85, .95, 34, 1.0, usure=.35, dech=[(-.022, 1., 0, .085), (1.462, 1., 180, .075)]),
 bandeau=lambda: affiche('bandeau', d_bandeau, 1.86, .385, 23, 20, .5, 4, .6, usure=.16),
 nuit=lambda: affiche('nuit', d_nuit, .64, .92, 31, 34, 1.1, 14, 1.1, dech=[(.3, .945, -90, .10)]),
 fait=lambda: affiche('fait', d_fait, .64, .92, 37, 34, 1.1, 14, 1.1, dech=[(.665, .4, 180, .10)]),
 bras=lambda: affiche('bras', d_bras, .66, .90, 41, 34, 1.2, 12, 1.2, dech=[(.60, .06, 140, .10)]),
 k70=lambda: affiche('k70', d_70, .62, .90, 43, 32, 1.1, 14, 1.1, dech=[(.3, .925, -90, .10)]),
 reps=lambda: affiche('reps', d_reps, .62, .88, 47, 34, 1.1, 14, 1.1),
 push=lambda: affiche('push', d_push, .62, .92, 53, 34, 1.2, 14, 1.2, dech=[(-.01, .4, 0, .10), (.05, .88, -60, .10)]),
 haltere=lambda: affiche('haltere', d_haltere, .62, .86, 59, 34, 1.1, 14, 1.1, dech=[(.3, -.02, 90, .10)]),
 relief=lambda: affiche('relief', d_relief, .64, .90, 61, 34, 1.2, 14, 1.2, dech=[(.1, .74, -68, .13), (-.01, .3, 8, .09)]),
 rouleau=lambda: affiche('rouleau', d_uni_creme, .6, .8, 97, 12, .5, 4, .6, usure=.4),
 v1=lambda: affiche('v1', d_bandes, .80, .95, 71, 40, 1.4, 18, 1.3, dech=[(.30, .30, 40, .30), (.75, .5, 170, .2)], fane=.8, usure=.9),
 v2=lambda: affiche('v2', d_uni_creme, .85, 1.0, 73, 44, 1.4, 18, 1.3, dech=[(.4, .16, 80, .30), (.70, .5, 190, .3)], fane=.7, usure=.9),
 v3=lambda: affiche('v3', d_uni_noir, .80, .95, 79, 44, 1.4, 18, 1.3, dech=[(.1, .3, 20, .35), (.4, .82, -95, .3)], fane=.8, usure=1.),
 v4=lambda: affiche('v4', d_code, .70, .90, 83, 40, 1.4, 18, 1.3, dech=[(.5, .35, 200, .35)], fane=.7, usure=.9),
 v5=lambda: affiche('v5', d_bandeau, .85, .95, 89, 44, 1.4, 18, 1.3, dech=[(.3, .4, 60, .4), (.6, .75, -80, .3)], fane=.75, usure=1.),
)
def mur():
    # ondulation commune du mur, 4 mm par pixel, 4,8 x 3 m
    h, w = 750, 1200; z = fbm(h, w, 110, 1, 3) * .016 + fbm(h, w, 26, 2, 3) * .005
    np.savez_compressed(f'{T}/mur.npz', z=z.astype(np.float32))

if __name__ == '__main__':
    os.makedirs(T, exist_ok=True); mur()
    for n in (sys.argv[1:] or L): L[n]()
