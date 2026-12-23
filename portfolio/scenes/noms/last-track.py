# Last Track : les lumières s'éteignent une à une, la dernière lettre reste allumée.
import sys
from kit import *
H, ENTRE, RAIES = 250, 24, 9

def ligne(largeur, mot, y, ecarts):
    L = texte(fonte('Archivo', wght=900, wdth=largeur), mot, -12, ecarts); x0, y0, x1, y1 = union(*L).bounds
    k, v = 1000 / (x1 - x0), H / (y1 - y0); return [T(g, k, 0, 0, v, -x0 * k, y - y0 * v) for g in L]
def raies(g, y, plein):
    'coupe la lettre en raies ; plein : part de lumière. La première et la dernière raie touchent le haut et le bas'
    pas = H / (RAIES - 1 + plein); a, _, b, _ = g.bounds
    return inter(g, union(*[rect(a - 1, y + i * pas, b + 1, y + (i + plein) * pas) for i in range(RAIES)]))
def last_track():
    L = [(g, 0) for g in ligne(118, 'LAST', 0, (0, -16, -6, -6))] + [(g, H + ENTRE) for g in ligne(104, 'TRACK', H + ENTRE, (0, 0, -18, -8, 0))]
    return union(*[raies(g, y, .54 + .32 * i / 7) for i, (g, y) in enumerate(L[:-1])], L[-1][0])

if __name__ == '__main__': svg(last_track(), 'last-track', dest=sys.argv[1] if len(sys.argv) > 1 else 'sortie')
