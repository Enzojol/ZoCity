"""Sculpte par champ de distance la tête du dormeur, qui sert aussi aux deux astres.
visage.py <sortie.npz> [ouverture des yeux 0..1] [bonnet 0|1]"""
import sys, numpy as np
from skimage import measure

def lisse(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def ote(a, b, k): return -lisse(-a, b, k)
def boule(P, c, r): return np.sqrt(sum((p - q) ** 2 for p, q in zip(P, c))) - r
def oeuf(P, c, r):
    q = [(p - a) / b for p, a, b in zip(P, c, r)]; k0 = np.sqrt(sum(v * v for v in q)) + 1e-6
    k1 = np.sqrt(sum((v / b) ** 2 for v, b in zip(q, r))) + 1e-6; return k0 * (k0 - 1) / k1
def fuseau(P, a, b, ra, rb):
    a, b = np.array(a, float), np.array(b, float); d = b - a
    t = np.clip(sum((p - o) * v for p, o, v in zip(P, a, d)) / (d @ d), 0, 1)
    return np.sqrt(sum((p - o - t * v) ** 2 for p, o, v in zip(P, a, d))) - (ra + (rb - ra) * t)

def tete(x, y, z, ouvert=0., bonnet=True):
    X = np.abs(x); P = (X, y, z); S = lambda *a: np.array(a)
    d = oeuf(P, (0, .34, -.16), (.75, .82, .92))
    d = lisse(d, oeuf(P, (0, -.22, .16), (.585, .82, .60)), .16)
    d = lisse(d, fuseau(P, (.46, -.42, .05), (.12, -.90, .46), .15, .13), .22)      # mâchoire
    d = lisse(d, oeuf(P, (0, -.90, .50), (.17, .135, .15)), .12)                    # menton
    d = lisse(d, oeuf(P, (.36, -.20, .46), (.22, .20, .20)), .18)                   # pommette
    d = lisse(d, fuseau(P, (.13, .27, .66), (.46, .235, .44), .070, .055), .13)      # arcade
    d = ote(d, oeuf(P, (.275, .085, .86), (.19, .125, .22)), .10)                   # orbite
    d = lisse(d, oeuf(P, (0, -.36, .52), (.30, .26, .24)), .16)                     # maxillaire
    d = lisse(d, fuseau(P, (0, .30, .69), (0, -.22, .885), .058, .080), .11)        # arête du nez
    d = lisse(d, oeuf(P, (0, -.265, .895), (.098, .088, .10)), .07)                # bout
    d = lisse(d, oeuf(P, (.100, -.300, .800), (.070, .064, .100)), .055)             # aile
    d = ote(d, oeuf(P, (.052, -.362, .850), (.034, .026, .05)), .03)                 # narine
    # oeil : le globe, puis les paupières qui le couvrent
    c = (.272, .065, .515); g = boule(P, c, .172)
    bord = .065 - .075 + .055 * ((X - .272) / .16) ** 2                             # ligne des cils, creuse vers le bas
    haut = boule(P, c, .192); bas = boule(P, c, .186)
    if ouvert > 0:
        h = ouvert * .115 * np.clip(1 - ((X - .272) / .165) ** 2, 0, 1) - .02 * (1 - ouvert)
        haut = np.maximum(haut, (bord + h) - y); bas = np.maximum(bas, y - (bord - .012 * ouvert))
        d = lisse(d, g, .02)
    else:
        haut = np.maximum(haut, bord - y); bas = np.maximum(bas, y - bord)
    d = lisse(d, bas, .03); d = lisse(d, haut, .022)
    if ouvert == 0:
        d = ote(d, np.sqrt((y - bord + .006) ** 2 + (z - .70) ** 2 * .05) - .009 + 20 * np.maximum(np.abs(X - .272) - .155, 0) ** 2, .012)
    else:                                                                           # iris et pupille gravés
        r = np.sqrt((X - .268) ** 2 + (y - .075) ** 2); avant = np.where(z > .5, 0, 9)
        d = ote(d, np.maximum(np.abs(r - .062) - .007, g - .01) + avant, .008)
        d = ote(d, np.maximum(r - .028, np.abs(g) - .03) + avant, .008)
    d = ote(d, np.sqrt((y - (.20 - .5 * (X - .24) ** 2)) ** 2 + (z - .69) ** 2 * .02) - .008 + 20 * np.maximum(np.abs(X - .28) - .14, 0) ** 2, .03)  # pli de la paupière
    # bouche
    d = lisse(d, oeuf(P, (0, -.56, .60), (.27, .17, .17)), .12)
    d = lisse(d, fuseau(P, (.05, -.505, .757), (.215, -.552, .665), .052, .018), .035)
    d = lisse(d, fuseau(P, (0, -.615, .748), (.16, -.580, .685), .058, .022), .035)
    pli = -.556 + .10 * np.maximum(X - .06, 0) - .012 * np.exp(-(X / .035) ** 2)
    d = ote(d, np.sqrt((y - pli) ** 2 + (z - .74) ** 2 * .015) - .010 + 14 * np.maximum(X - .215, 0) ** 2, .016)
    d = ote(d, fuseau(P, (0, -.385, .82), (0, -.475, .825), .022, .03), .035)          # sillon sous le nez
    d = ote(d, oeuf(P, (0, -.715, .79), (.13, .035, .07)), .05)                      # creux du menton
    # oreille
    o = oeuf(P, (.70, -.02, -.10), (.075, .20, .13)); o = ote(o, oeuf(P, (.765, .0, -.07), (.04, .135, .075)), .03)
    d = lisse(d, o, .04)
    # cou
    d = lisse(d, fuseau(P, (0, -.6, -.22), (0, -1.75, -.40), .32, .37), .12)
    if bonnet:                                                                      # coiffe de lin
        r = np.sqrt((x * .98) ** 2 + ((y - .36) * .93) ** 2 + ((z + .20) * .83) ** 2)
        a = np.arctan2(x, y - .3); plis = .012 * np.sin(17 * a + 3 * np.sin(z * 4)) * np.clip((r - .3), 0, 1)
        front = z - .42 + .55 * np.clip(.42 - y, 0, 3) - .10 * np.clip(y - .55, 0, 1)
        co = np.maximum(oeuf(P, (0, .34, -.18), (.80, .885, .99)) - plis, front)
        co = np.maximum(co, -.62 - y)
        co = lisse(co, np.maximum(np.abs(front) - .035, np.maximum(np.abs(oeuf(P, (0, .34, -.18), (.80, .885, .99)) - .012) - .035, -.62 - y)), .02)
        d = np.minimum(d, co)
    return d

if __name__ == '__main__':
    ouvert = float(sys.argv[2]) if len(sys.argv) > 2 else 0.; bonnet = len(sys.argv) < 4 or sys.argv[3] == '1'
    p = float(sys.argv[4]) if len(sys.argv) > 4 else .0125
    gx, gy, gz = np.arange(-1.0, 1.0, p), np.arange(-1.7, 1.4, p), np.arange(-1.3, 1.25, p)
    v = tete(*np.meshgrid(gx, gy, gz, indexing='ij', sparse=True), ouvert, bonnet).astype(np.float32)
    s, f, n, _ = measure.marching_cubes(v, 0, spacing=(p, p, p)); s += [gx[0], gy[0], gz[0]]
    np.savez(sys.argv[1], v=s.astype('f4'), f=f.astype('i4')); print(len(s), len(f))
