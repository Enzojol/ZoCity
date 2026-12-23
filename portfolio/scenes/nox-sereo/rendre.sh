#!/bin/sh
# Refait toutes les images de la série et le décor du site. Il faut Blender et node dans le PATH, numpy, opencv, Pillow,
# et la police de titre de la page (IM Fell English) dans polices/titre.ttf.
# Le dessin source du soleil et de la lune n'est pas fourni : DESSIN donne son chemin. Leurs planches (soleil, soleil-fin, lune)
# et le nom dessiné en sont tirés à part et ne sont pas refaits ici.
set -e
: "${DESSIN:?chemin du dessin source}"; DESSIN=$(cd "$(dirname "$DESSIN")" && pwd)/$(basename "$DESSIN"); export DESSIN
cd "$(dirname "$0")"; mkdir -p f
python3 visage.py dormeur.npz 0 1; python3 visage.py leger.npz 0 1 .05
blender -b -P chambre.py -- "$PWD/pres" 1900 96
blender -b -P chambre.py -- "$PWD/large" 1900 80 large
python3 graver_chambre.py pres f/chambre.webp nuit
python3 graver_chambre.py large f/lit.webp jour
python3 sceaux.py 760; python3 cent.py 1640; python3 graver_pays.py 1700
python3 graver_objets.py fleau:1500 plat-a:760 plat-b:760 grattoir:1200
cp *.webp f/; python3 ornements.py f
python3 decor.py ../../img/nox-sereo.webp
python3 alleger.py f ../../affiches/nox-sereo; cp f/*.svg ../../affiches/nox-sereo/
