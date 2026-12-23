"""Nox Sereo en stuc : la lune bombée comme un galet, ses traits en creux, des étoiles à facettes,
les constellations en fil, le ciel en tailles de burin.

python3 nox-sereo.py <dossier des passes>

Rien n'est redessiné : le script exécute `scenes/nox-sereo/decor.py`, qui peint le décor en couleurs, et relit ses
tracés (étoiles, constellations, tailles du ciel) ; la lune vient du dessin source, qui n'est pas fourni :
la variable DESSIN donne son chemin.
Tout se compose et s'éclaire au double de la taille, puis se réduit : les bords restent nets sans escalier.
"""
import os, runpy, sys, tempfile
import cv2
import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
import relief
from relief import bomber, flou

SOURCE = next(d for d in (os.environ.get('SCENE', ''), f'{ICI}/../nox-sereo') if d and os.path.exists(f'{d}/decor.py'))
E = 2                                    # échelle de travail ; les hauteurs et les longueurs suivent
W, H = 1920, 1080; w, h = W * E, H * E
S = 3                                    # les contours sont tracés encore trois fois plus grands
planche = lambda q: np.round((((np.asarray(q, np.float64) + .5) * E) * S - .5) * 16).astype(np.int32)      # du décor à la planche de tracé
petit = lambda m, l=w, k=h: cv2.resize(m, (l, k), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


def decor():
    """Peint le décor dans un fichier perdu et garde ses tracés."""
    sys.path.insert(0, SOURCE); avant, sys.argv = sys.argv, ['decor.py', f'{tempfile.mkdtemp()}/decor.webp']
    try: return runpy.run_path(f'{SOURCE}/decor.py')
    finally: sys.argv = avant


def forme(polygones):
    """Couverture 0..1 d'un lot de polygones donnés en pixels du décor."""
    m = np.zeros((h * S, w * S), np.uint8)
    for p in polygones: cv2.fillPoly(m, [planche(p)], 255, cv2.LINE_8, 4)
    return petit(m)


# Le bord du décor se prolonge dans la marge de la dalle : il doit être lisse
BORD = np.clip(np.minimum(np.arange(h), np.arange(h)[::-1])[:, None] / (10 * E) - .3, 0, 1).astype(np.float32)


def nette(m, s=2.6):
    """Le même contour sans la bavure de la plume, qui ferait des créneaux dans le plâtre."""
    return np.clip((flou(m, s * E) - .5) * 2.2 * s * E + .5, 0, 1)


# ─── Le ciel ─────────────────────────────────────────────────────────────────

def ciel(d):
    """Une niche à peine creusée autour de la lune, et les tailles du décor, chacune un coup de burin."""
    niche = d['niche'] = -80 * E * d['halo']
    s = d['tailles']((d['Y'] + d['houle']) * (8 / 11.4) * .99, d['ton'], 11.4, tremble=.22, graine=7).astype(np.float32)
    # Le burin appuie et se relève : sans cette respiration le ciel devient un velours côtelé
    r = np.random.default_rng(8); souffle = cv2.resize(r.random((14, 9)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    return niche - .50 * E * flou(s, .6 * E) * (.35 + .9 * souffle) * BORD


# ─── Les étoiles ─────────────────────────────────────────────────────────────

def etoile(c, x, y, z, haut=12.5):
    """Huit branches taillées en pointe de diamant : l'arête au milieu, deux facettes qui descendent jusqu'au bord."""
    r = int(E * (27 * z + 9)); X, Y = (x + .5) * E - .5, (y + .5) * E - .5; x0, y0, n = int(X) - r, int(Y) - r, 2 * r + 1
    if x0 < 0 or y0 < 0 or x0 + n > w or y0 + n > h: return
    q = 4; u, v = np.meshgrid(((np.arange(n * q) + .5) / q - .5 + x0 - X) / E, ((np.arange(n * q) + .5) / q - .5 + y0 - Y) / E); a = np.zeros_like(u)
    for angle, long, large, sommet in ((45, 17, 4.6, .72), (0, 25, 5.6, 1.0)):
        for k in range(4):
            t = np.radians(angle + 90 * k); p, cote = u * np.sin(t) - v * np.cos(t), np.abs(u * np.cos(t) + v * np.sin(t)); lo, la = long * z, large * z
            a = np.maximum(a, sommet * (1 - p / lo - cote / la * (1 - la / lo)) * (p > 0))      # le plan qui passe par le sommet, la pointe et le creux
    a = cv2.resize(np.maximum(a, 0).astype(np.float32), (n, n), interpolation=cv2.INTER_AREA); corps = np.clip(a / .05, 0, 1); lieu = c[y0:y0 + n, x0:x0 + n]
    # Un léger sillon la cerne, là où le décor pose son trait d'encre, puis elle s'assied sur un ciel aplani
    autour = np.clip(flou(corps, 2.2 * E) * 2.2, 0, 1); lieu += (flou(lieu, 5 * E) - lieu) * autour
    lieu -= 1.3 * E * autour * (1 - corps); lieu += E * (2.0 * z + haut * z * a) * corps


def constellations(c, d):
    """Un fil tendu d'étoile en étoile, sur la ligne de points du décor."""
    m = np.zeros((h * S, w * S), np.uint8)
    for fx, fy, z, p in d['FIGURES']: cv2.polylines(m, [planche([(fx * W + a * z, fy * H + b * z) for a, b in p])], False, 255, round(2.1 * E * S), cv2.LINE_AA, 4)
    fil = petit(m); lit = np.clip(flou(fil, 2.5 * E) * 3, 0, 1); c += (flou(c, 4 * E) - c) * lit * .8; c += 2.5 * E * flou(fil, .5 * E)


def poussiere(c, d):
    """Les plus petites étoiles : des perles."""
    m = np.zeros((h * S, w * S), np.uint8)
    for a, b, k in d['sable']:
        if k < .86: cv2.circle(m, tuple(int(v) for v in planche((a * W, b * H))), int((1.5 if k < .4 else 2.1) * E * S * 16), 255, -1, cv2.LINE_AA, 4)
    c += 2.6 * E * flou(petit(m), .6 * E)


# ─── La lune ─────────────────────────────────────────────────────────────────

def lune(c, d):
    """Posée sur le ciel comme une pièce de stuc : une assise au contour du trait d'encre, puis le visage qui se bombe."""
    from astres_app import calques
    a = calques('lune', ampli=.35, gras=.86); co, si = np.cos(np.radians(a['penche'])), np.sin(np.radians(a['penche'])); R = np.array([[co, -si], [si, co]])
    corps, hachures, visage, contour = (forme([np.array(r) @ R.T * d['TAILLE'] + d['LUNE'] for r in q['p']]) for q in a['calques'])
    tout = nette(np.maximum(np.maximum(corps, contour), visage), 1.6); chair = nette(np.clip(corps - contour, 0, 1), 3.2)
    assise = bomber(tout, 15 * E, 7 * E, lisse=.7 * E)
    galet = bomber(chair, 5 * E, 6 * E, lisse=1.0 * E) + bomber(chair, 34 * E, 92 * E, profil=1.8, lisse=7 * E) * flou(chair, 1.5 * E)
    creux = 6.5 * E * flou(visage, .9 * E) + 3.0 * E * flou(hachures, .9 * E)
    pose = flou(tout, .35 * E); c[:] = c * (1 - pose) + (d['niche'] + assise + galet - creux * chair) * pose


# ─── Lumière ─────────────────────────────────────────────────────────────────

def main(sortie):
    d = decor(); c = ciel(d); constellations(c, d); poussiere(c, d)
    for a, b, k in d['sable']:
        if k >= .86 and .04 < b < .95 and all(np.hypot(a * W - u, b * H - v) > 46 for u, v, _ in d['grandes']): etoile(c, a * W, b * H, .48)
    for g in d['grandes']: etoile(c, *g)
    lune(c, d)
    brouillon = tempfile.mkdtemp(); relief.H, relief.L = h, w; relief.eclairer(c + relief.grain(.10 * E, 7 * E) * BORD, brouillon, avec_grain=False, longueur=700 * E)
    for nom in ('platre', 'normale', 'profondeur'):
        a = cv2.imread(f'{brouillon}/{nom}.png', -1).astype(np.float32); a = cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA)
        if nom == 'normale': n = a / 65535 * 2 - 1; n /= np.linalg.norm(n, axis=-1, keepdims=True); a = (n * .5 + .5) * 65535
        cv2.imwrite(f'{sortie}/{nom}.png', np.clip(a + .5, 0, 65535).astype(np.uint16)); os.remove(f'{brouillon}/{nom}.png')


if __name__ == '__main__': main(sys.argv[1])
