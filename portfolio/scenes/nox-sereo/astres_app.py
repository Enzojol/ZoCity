"""Peint le soleil et la lune pour les images fixes. Le dessin source n'est pas fourni :
la variable DESSIN donne le chemin du module qui l'exporte (fonction calques), lu avec node."""
import json, os, subprocess, numpy as np, cv2; from graver import *

SOURCE = os.path.abspath(os.environ['DESSIN']) if os.environ.get('DESSIN') else None

def calques(nom, **reglages):
    if not SOURCE: raise SystemExit("Le dessin source du soleil et de la lune n'est pas fourni : donner son chemin dans DESSIN.")
    js = 'import(process.argv[1]).then(m => console.log(JSON.stringify(m.calques(process.argv[2], JSON.parse(process.argv[3])))))'
    return json.loads(subprocess.check_output(['node', '-e', js, SOURCE, nom, json.dumps(reglages)]))

def peindre(nom, l, h, ech, ox, oy, ouvert=False, sur=4, grain=True, **reglages):
    """L'astre dans une planche l x h : centre (ox, oy), ech pixels par unité. Rend (couleur, alpha)"""
    a = calques(nom, **reglages); c, s = np.cos(np.radians(a['penche'])), np.sin(np.radians(a['penche'])); R = np.array([[c, -s], [s, c]])
    liste = list(a['calques'])
    for o in a['yeux']:
        for q in (o['ouvert'] + o['paupiere'] if ouvert else o['clos']):
            liste.append(dict(q, p=[[(x + o['x'], y + o['y']) for x, y in r] for r in q['p']]))
    im = np.zeros((h * sur, l * sur, 3), 'f4'); al = np.zeros((h * sur, l * sur), 'f4')
    for q in liste:
        m = np.zeros((h * sur, l * sur), 'u1')
        for r in q['p']:
            pts = (np.array(r) @ R.T * ech + (ox, oy)) * sur
            cv2.fillPoly(m, [np.round(pts * 16).astype('i4')], 255, cv2.LINE_8, 4)
        k = m.astype('f4') / 255 * (q.get('o') or 1)
        coul = hexa(q['c'][1:])
        # les premiers aplats ne doivent pas se mêler au noir du fond sur leurs bords
        im = np.where(((al == 0) & (k > 0))[..., None], coul, im + (coul - im) * k[..., None]); al = al + (1 - al) * k
    if grain:                                        # les hachures courtes de la page, couchées à -30 degrés, sur les aplats seuls
        R_ = np.random.RandomState(14); g = np.zeros_like(al); pas = 1.5 * ech * sur; co, si = np.cos(np.radians(-30)), np.sin(np.radians(-30)); n = int(max(l, h) * sur / pas) + 2
        for j in range(-n, 2 * n):
            for i in range(-n, 2 * n):
                u, v = (i + j % 2 * .5 + R_.rand() * .3) * pas, (j + R_.rand() * .35) * pas; L = (.4 + R_.rand() * .7) * ech * sur
                a = np.array([u * co - v * si, u * si + v * co]); b = a + L * np.array([co, si])
                cv2.line(g, tuple(np.round(a * 16).astype(int)), tuple(np.round(b * 16).astype(int)), 1., max(1, round(.22 * ech * sur)), cv2.LINE_AA, 4)
        im = pose(im, hexa('2A1A14'), g * .2 * (al > .99) * (im.mean(-1) > .4))
    petit = lambda x: cv2.resize(x, (l, h), interpolation=cv2.INTER_AREA)
    al_ = petit(al); im_ = petit(im * al[..., None]) / np.maximum(al_, 1e-4)[..., None]
    return np.where(al_[..., None] > 1e-3, im_, hexa('2A1A14')).astype('f4'), al_
