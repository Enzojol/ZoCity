# Le nom Gymzo, dans la lettre des titres de l'application : très large, très noire, posée sur des lignes de balayage.
# À lancer depuis scenes/noms (police Unbounded.ttf dans noms/fontes) : python3 ../gymzo/nom.py [dossier de sortie]
import os, sys
sys.path.insert(0, os.getcwd())
from kit import *

f = fonte('Unbounded', wght=900); glyphes = f.getGlyphSet(); x, lettres = 0, []
for lettre, serre in zip('GYMZO', (70, 60, 62, 66, 0)):
    # L'O n'a aucun point sur sa courbe : on retourne la lettre d'un bloc, sans relire ses segments
    g, trace = glyphes[f.getBestCmap()[ord(lettre)]], Path(); g.draw(trace.getPen(glyphSet=glyphes))
    lettres.append(trace.transform(1, 0, 0, -1, x, 0)); x += g.width - serre
L = union(*lettres)
x0, y0, x1, y1 = L.bounds; h = y1 - y0
# De plus en plus larges vers le sol, comme sur le champ de l'écran d'accueil
raies = [rect(x0 - 9, y0 + h * y, x1 + 9, y0 + h * (y + e)) for y, e in ((.64, .026), (.755, .040), (.865, .054))]
svg(moins(L, *raies), 'gymzo', dest=sys.argv[1] if len(sys.argv) > 1 else 'sortie')
