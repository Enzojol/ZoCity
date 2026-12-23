"""Balance d'enlumineur et grattoir de copiste, en champs de distance."""
import numpy as np
from scipy.ndimage import map_coordinates, distance_transform_edt as edt
from visage import lisse, ote, boule, oeuf, fuseau
_g = {}
def glyphe(txt):
    if txt not in _g:
        from PIL import Image, ImageDraw, ImageFont
        f = ImageFont.truetype('polices/titre.ttf', 300); im = Image.new('L', (900, 420)); d = ImageDraw.Draw(im)
        d.text((450, 330), txt, font=f, fill=255, anchor='ms', stroke_width=7, stroke_fill=255); m = np.array(im) > 127; _g[txt] = ((edt(~m) - edt(m)) / 300).astype('f4')
    return _g[txt]
def lettres(x, y, z, txt, h, ep):
    g = glyphe(txt); d = map_coordinates(g, [330 - y / h * 300, 450 + x / h * 300], order=1, mode='nearest') * h
    q = np.abs(z) - ep; a = d + .035; b = q + .035; return np.minimum(np.maximum(a, b), 0) + np.hypot(np.maximum(a, 0), np.maximum(b, 0)) - .035
def tore(x, y, z, R, r): return np.hypot(np.hypot(x, y) - R, z) - r
def maillon(p, a, b, n=17):
    """chaîne de a vers b, maillons alternés de face et de profil"""
    a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d); d /= L; s = np.cross(d, [0, 0, 1.]); s /= np.linalg.norm(s); t = np.cross(d, s)
    q = [x - o for x, o in zip(p, a)]; u, v, w = [sum(k * e for k, e in zip(q, ax)) for ax in (d, s, t)]; pas = L / n; i = np.clip(np.round(u / pas - .5), 0, n - 1); u = u - (i + .5) * pas; pair = (i % 2) == 0
    v, w = np.where(pair, v, w), np.where(pair, w, v); u = np.abs(u) - np.clip(np.abs(u), 0, pas * .30); return np.hypot(np.hypot(u, v) - pas * .26, w) - pas * .10
def f_fleau(x, y, z, _):
    X = np.abs(x); b = .16 + .10 * np.cos(np.clip(X / 2.35, 0, 1) * np.pi) ** 1 * (X < 1.2) + 0; b = .10 * (1 - (X / 2.5).clip(0, 1)) ** .6 + .035
    cy = .10 * np.sin(X * 2.6) * np.clip(X * 1.4, 0, 1) - .02; bras = np.maximum(np.hypot((y - cy) / 1., z * .9) - b, X - 2.36) * .7
    for c, r in ((.62, .085), (.70, .06), (1.35, .068), (1.42, .05), (2.02, .055)): bras = lisse(bras, oeuf((X, y - .10 * np.sin(c * 2.6), z), (c, -.02, 0), (.03, r + .06, r + .06)), .02)
    volute = np.hypot(np.hypot(X - 2.44, y - .06) - .10, z) - .036; crochet = np.hypot(np.hypot(X - 2.36, y + .12) - .07, z) - .022
    moyeu = lisse(oeuf((x, y, z), (0, 0, .02), (.27, .27, .17)), tore(x, y, z - .10, .20, .035), .02); moyeu = ote(moyeu, np.hypot(np.hypot(x, y) - .115, z - .19) - .02, .01); moyeu = np.minimum(moyeu, boule((x, y, z), (0, 0, .17), .06))
    a = np.arctan2(y, x); moyeu = moyeu - .012 * np.cos(12 * a) * np.exp(-((np.hypot(x, y) - .24) / .03) ** 2)
    aig = np.maximum(np.maximum(np.abs(x) - .040 * (.62 - y) / .4, np.abs(z - .04) - .03), np.maximum(y - .60, .15 - y)) * .8
    return np.minimum(np.minimum(lisse(bras, moyeu, .05), np.minimum(volute, crochet)), aig)
def f_plat(x, y, z, txt):
    """vu d'un peu haut : la coupe est inclinée vers nous"""
    c, s = np.cos(.30), np.sin(.30); Y, Z = y + 1.62, z; u, w = c * Y - s * Z, s * Y + c * Z; r = np.hypot(x, w)
    a = np.arctan2(x, w); coupe = np.maximum(np.abs(np.sqrt((r / .90) ** 2 + ((u - .02) / .25) ** 2) - 1) * .22 - .022, u - .02); lev = np.hypot(r - .90, u - .02) - .040; perles = np.hypot(np.hypot((a - np.round(a * 26 / np.pi) * np.pi / 26) * .90, r - .90), u - .06) - .034
    pied = oeuf((x, u, w), (0, -.27, 0), (.12, .06, .12)); d = np.minimum(np.minimum(coupe, lev), np.minimum(pied, perles))
    for t in (.52, -.52, np.pi): d = np.minimum(d, maillon((x, y, z), (.90 * np.sin(t), -1.62 + c * .04 + s * .90 * np.cos(t), -s * .04 + c * .90 * np.cos(t)), (.0, .30, .0), 15))
    d = np.minimum(d, lisse(tore(x, y - .38, z, .075, .024), boule((x, y, z), (0, .28, 0), .07), .02))
    return np.minimum(d, lettres(x, y + 1.25, z - .82, txt, .98, .10))
def f_grattoir(x, y, z, _):
    lame = np.maximum(np.abs(z) - .035 * np.clip((y + .32 + .10 * x) * 3, 0.05, 1), np.maximum(-(x + .05) , np.maximum(np.hypot(x + .35, y - 2.35) - 2.72, -(np.hypot(x - .15, y - 3.1) - 2.98)))) * .8; lame = np.maximum(lame, x - 1.95)
    m = np.clip((-x) / 1.9, 0, 1); manche = np.hypot(y + .02 - .03 * np.sin(x * 3), z) - (.10 + .055 * np.sin(np.pi * m ** .7) + .05 * m); manche = np.maximum(manche, np.maximum(x + .02, -x - 2.0)) * .8
    vir = np.maximum(np.hypot(y + .02, z) - .135, np.abs(x + .04) - .07)
    for c in (-.35, -.42, -1.6, -1.67): manche = ote(manche, np.maximum(np.abs(x - c) - .008, .12 - np.hypot(y, z)) , .02)
    return np.minimum(np.minimum(lame, manche), vir - .01)

# le pays du dehors : collines, clocher, tour, arbres
import numpy.random as nr
_r = nr.RandomState(12); _arbres = []
def relief(x, z): return .34 * np.exp(-((x + 2.6) / 1.5) ** 2 - ((z + 3.2) / 1.0) ** 2) + .55 * np.exp(-((x - 1.7) / 1.3) ** 2 - ((z + 3.6) / 1.1) ** 2) + .22 * np.exp(-((x - .1) / 1.2) ** 2 - ((z + 1.6) / .7) ** 2) + .20 * np.exp(-((x - 3.4) / 1.0) ** 2 - ((z + 1.2) / .8) ** 2) + .26 * np.exp(-((x + 3.3) / 1.2) ** 2 - ((z + .9) / .8) ** 2) + .03 * np.sin(x * 2.3 + z * 1.7)
for _ in range(400):
    x, z = _r.uniform(-4.2, 4.2), _r.uniform(-4., .2)
    if np.sin(x * 1.7 + z * 2.1 + 1) > .35 and abs(x - 1.75) > .55 and all((x - a[0]) ** 2 + (z - a[1]) ** 2 > .05 for a in _arbres) and len(_arbres) < 46: _arbres.append((x, z, _r.uniform(.09, .15), _r.rand() < .5))
def pays(x, y, z, mat=False):
    c, s = np.cos(.27), np.sin(.27); y, z = c * y + s * z, -s * y + c * z; h = relief(x, z); sol = (y - h) * .72
    A = np.full(np.shape(x), 9.); 
    for i in range(0, len(_arbres)):
        ax, az, r, pointu = _arbres[i]; ay = relief(ax, az); q = (x - ax, y - ay, z - az)
        if pointu: k = np.hypot(q[0], q[2]); d = np.maximum(np.maximum((k - r * .62 * np.clip(1 - q[1] / (r * 3.6), 0, 1)) * .8, -q[1] + .03), q[1] - r * 3.5)
        else: d = oeuf((q[0], q[1] - r * 1.25, q[2]), (0, 0, 0), (r * .85, r, r * .85)) - .012 * np.sin(q[0] * 60) * np.sin(q[1] * 60 + 1) * np.sin(q[2] * 60)
        A = np.minimum(A, np.minimum(d, np.maximum(np.hypot(q[0], q[2]) - .014, np.abs(q[1] - r * .3) - r * .4)))
    tx, tz = 1.75, -3.35; ty = relief(tx, tz) - .04; k = np.hypot(x - tx, z - tz); a = np.arctan2(x - tx, z - tz); T = np.maximum(k - .125, np.abs(y - ty - .40) - .42); cr = np.maximum(np.maximum(k - .165, np.abs(y - ty - .84) - .05), -np.maximum(np.maximum(np.sin(a * 9) * .02, .02 - (y - ty - .84)), -9)); T = np.minimum(T, cr)
    toit = np.maximum((k - .175 * (1.42 - (y - ty)) / .55) * .85, .88 - (y - ty)); fen = np.maximum(np.maximum(np.abs(x - tx + .03) - .028, np.abs(y - ty - .60) - .055), tz - z)
    M = np.full(np.shape(x), 9.); R = np.full(np.shape(x), 9.)
    for mx, mz, l, hh, rot in ((1.05, -2.75, .16, .13, .3), (1.32, -2.35, .13, .12, -.4), (.72, -2.95, .13, .12, .1), (2.35, -2.75, .15, .13, -.3), (2.75, -3.05, .13, .11, .4), (-2.2, -2.8, .15, .12, .2), (-2.6, -2.55, .13, .11, -.3)):
        u, w = np.cos(rot) * (x - mx) - np.sin(rot) * (z - mz), np.sin(rot) * (x - mx) + np.cos(rot) * (z - mz); v = y - relief(mx, mz) + .02
        M = np.minimum(M, np.maximum(np.maximum(np.abs(u) - l, np.abs(w) - .09), np.abs(v - hh * .5) - hh * .55)); R = np.minimum(R, np.maximum(np.maximum(np.abs(u) - l - .02, (np.abs(w) + (v - hh - .10) * .85) * .76 ), hh * .95 - v))
    cx, cz = -1.75, -3.0; v = y - relief(cx, cz) + .02; M = np.minimum(M, np.maximum(np.maximum(np.abs(x - cx), np.abs(z - cz)) - .075, np.abs(v - .24) - .26)); R = np.minimum(R, np.maximum((np.maximum(np.abs(x - cx), np.abs(z - cz)) - .09 * (.98 - v) / .5) * .8, .48 - v)); M = np.minimum(M, np.maximum(np.maximum(np.abs(x - cx + .25) - .20, np.abs(z - cz) - .10), np.abs(v - .09) - .11)); R = np.minimum(R, np.maximum(np.maximum(np.abs(x - cx + .25) - .22, (np.abs(z - cz) + (v - .34) * .8) * .78), .19 - v))
    tout = [sol, A, np.minimum(T, M), np.minimum(toit, R)]
    if mat: return np.where((fen < .012) & (np.minimum(T, 9) < .02), 5, np.argmin(tout, 0) + 1), h, z
    return np.minimum(np.minimum(tout[0], tout[1]), np.minimum(tout[2], tout[3]))
def f_pays(x, y, z, _): return pays(x, y, z)
