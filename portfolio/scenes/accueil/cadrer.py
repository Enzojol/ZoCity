"""Des trois passes maîtresses aux deux images du site, avec leurs contrôles.

python3 cadrer.py <id> <dossier des passes> <dossier img du site> [dossier des contrôles]

Écrit img/platre/<id>.webp (gris, 90 Ko au plus) et img/relief/<id>.webp (normale x et y, profondeur, 100 Ko au plus),
puis dans les contrôles : superposition.png (plâtre à gauche, décor à droite, et contours du plâtre sur le décor),
rasante.png (lumière tournante sur le relief compressé, en haut sans compression) et dalle.png (l'image vue seule).
"""
import io, os, sys
import cv2
import numpy as np
from PIL import Image

np.seterr(all='ignore')     # fausses alertes de numpy sur Mac dans les produits de matrices

CADRES = {'gymzo': (.5, .27, .49), 'hivezo': (.642, .615, .68), 'nox-sereo': (.5, .37, .66), 'zocity': (.565, .462, .745),
          'last-track': (.5, .39, .66), 'quizzo': (.502, .42, .76), 'photozo': (.505, .4, .76), 'skills': (.53, .45, .88), 'canstack': (.502, .425, .68)}
UTILE, MARGE = (720, 960), .08
TAILLE = tuple(round(v * (1 + 2 * MARGE)) for v in UTILE)      # 835 x 1114
RAPPORT = 16 / 9


def lire(chemin, gris=False):
    a = cv2.imread(chemin, cv2.IMREAD_UNCHANGED)
    if a is None: raise SystemExit(f'Introuvable : {chemin}')
    a = a.astype(np.float32) / (65535 if a.dtype == np.uint16 else 255)
    if a.ndim == 3: a = a[..., 1] if gris else a[..., 2::-1]
    return a


def recadrer(a, cadre):
    """Le morceau de décor que montre la dalle, marge comprise. Hors du décor, le bord se prolonge."""
    h, l = a.shape[:2]; x, y, z = cadre
    H, W = z * (1 + 2 * MARGE) * h, z * .75 / RAPPORT * (1 + 2 * MARGE) * l
    sx, sy = W / TAILLE[0], H / TAILLE[1]
    M = np.float32([[sx, 0, x * l - W / 2 + sx / 2 - .5], [0, sy, y * h - H / 2 + sy / 2 - .5]])
    if max(sx, sy) > 1.02: a = cv2.GaussianBlur(a, (0, 0), .45 * max(sx, sy), borderType=cv2.BORDER_REPLICATE)
    return cv2.warpAffine(a, M, TAILLE, flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)


def peser(im, chemin, plafond, qualites):
    for q in qualites:
        b = io.BytesIO(); im.save(b, 'WEBP', quality=q, method=6, use_sharp_yuv=True)
        if b.tell() <= plafond * 1000: break
    os.makedirs(os.path.dirname(chemin), exist_ok=True); open(chemin, 'wb').write(b.getvalue())
    print(f'{chemin} : {im.size}, qualité {q}, {b.tell() / 1000:.0f} Ko' + ('' if b.tell() <= plafond * 1000 else '  TROP LOURD'))
    return np.asarray(Image.open(b).convert('RGB')).astype(np.float32) / 255


def normales(r):
    n = np.dstack([r[..., 0] * 2 - 1, r[..., 1] * 2 - 1]); z = np.sqrt(np.clip(1 - (n ** 2).sum(-1), .0004, 1)); return np.dstack([n, z])


def rasante(n, angle, hauteur=.28):
    v = np.array([np.cos(angle), np.sin(angle), hauteur]); v /= np.linalg.norm(v); return np.clip(n @ v, 0, 1)


def main(ident, passes, img, controle=None):
    controle = controle or passes; os.makedirs(controle, exist_ok=True); cadre = CADRES[ident]
    platre, normale, prof = lire(f'{passes}/platre.png', True), lire(f'{passes}/normale.png'), lire(f'{passes}/profondeur.png', True)
    if platre.shape != (1080, 1920): print(f'ATTENTION : passes en {platre.shape[1]}x{platre.shape[0]}, 1920x1080 attendu')
    p, r = recadrer(platre, cadre), np.dstack([recadrer(normale[..., :2], cadre), recadrer(prof, cadre)])
    # La profondeur est étirée sur ce que montre la dalle : huit bits seulement, autant s'en servir
    bas, haut = np.percentile(r[..., 2], [0, 99.9]); r[..., 2] = np.clip((r[..., 2] - bas) / max(haut - bas, 1e-4), 0, 1)
    # Le grain du plâtre est déjà dans `grain.webp` et dans le gris : ici il ne ferait que nourrir le bruit de compression
    r[..., :2] = cv2.bilateralFilter(cv2.bilateralFilter(np.dstack([r[..., :2], r[..., 0] * 0]), 7, .05, 2.2), 7, .035, 2.2)[..., :2]
    pc = peser(Image.fromarray(np.clip(p * 255 + .5, 0, 255).astype(np.uint8)).convert('RGB'), f'{img}/platre/{ident}.webp', 90, range(94, 40, -3))
    rc = peser(Image.fromarray(np.clip(r * 255 + .5, 0, 255).astype(np.uint8)), f'{img}/relief/{ident}.webp', 100, range(95, 30, -3))

    # Contrôles chiffrés
    vrai, lu = normales(r), normales(rc); ecart = np.degrees(np.arccos(np.clip((vrai * lu).sum(-1) / np.linalg.norm(vrai, axis=-1) / np.linalg.norm(lu, axis=-1), -1, 1)))
    print('Plâtre, centiles 1 5 25 50 75 95 99 :', np.percentile(pc[..., 0], [1, 5, 25, 50, 75, 95, 99]).round(2), '(blanc attendu vers .9, ombres jusqu’à .35)')
    print(f'Normales, écart dû à la compression : médiane {np.median(ecart):.1f}°, 95 % sous {np.percentile(ecart, 95):.1f}°')

    # Superposition : le décor et le plâtre doivent se suivre au pixel près
    decor = lire(f'{img}/{ident}.webp')
    if decor.shape[:2] != (1080, 1920): decor = cv2.resize(decor, (1920, 1080), interpolation=cv2.INTER_AREA)
    d = recadrer(decor, cadre); g = np.repeat(p[..., None], 3, 2); moitie = g.copy(); m = TAILLE[0] // 2; moitie[:, m:] = d[:, m:]
    bord = cv2.Canny(np.clip(p * 255, 0, 255).astype(np.uint8), 40, 110) > 0; trait = d * .8; trait[bord] = (0, 1, 1)
    sauver = lambda a, nom: cv2.imwrite(f'{controle}/{nom}.png', np.clip(a[..., ::-1] * 255, 0, 255).astype(np.uint8))
    sauver(np.hstack([moitie, trait]), 'superposition'); sauver(pc, 'dalle')
    # Lumière rasante : quatre directions, relief d'origine en haut, relief compressé en bas
    A = np.radians([20, 110, 200, 290]); u = tuple(slice(int(v * MARGE / (1 + 2 * MARGE)), int(-v * MARGE / (1 + 2 * MARGE))) for v in TAILLE[::-1])
    ligne = lambda n: np.hstack([rasante(n, a)[u] for a in A])
    b = np.vstack([ligne(vrai), ligne(lu)]) ** .8; sauver(np.repeat(b[..., None], 3, 2), 'rasante')
    # Le rendu que fera la salle : plâtre, plus une lumière qui tourne
    v = [np.clip(pc[..., 0] * (.72 + .55 * rasante(lu, a, .75)), 0, 1) for a in A[:3]]; sauver(np.repeat(np.hstack(v)[..., None], 3, 2), 'vivant')


if __name__ == '__main__': main(*sys.argv[1:])
