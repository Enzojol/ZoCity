#!/bin/sh
# Refait tout le monde Skills, dans l'ordre. sh rendre.sh <dossier de travail hors du dépôt> <dossier des polices .ttf> [étapes]
# étapes : etiquettes glb decor affiches (toutes par défaut). BLENDER peut nommer un autre lanceur.
set -e
S=$(cd "$(dirname "$0")" && pwd); P=$S/../..; W=$1; F=$2; shift 2; [ $# = 0 ] && set -- etiquettes glb decor affiches
B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}; export PYTHONDONTWRITEBYTECODE=1
mkdir -p "$W/et"; python3 "$S/decalques.py" "$F" "$W/decalques.png" "$W/cadres.json"
for e in "$@"; do case $e in
  etiquettes) $B -b -P "$S/etiquettes.py" -- "$F" "$W/et"; python3 "$S/imprimer.py" "$F" "$W/et" "$P/affiches/skills";;
  glb) $B -b -P "$S/glb.py" -- "$W/decalques.png" "$W/cadres.json" "$P/objets/skills.glb" "$W/cuit"; python3 "$S/textures.py" "$W/cuit" "$W/decalques.png" "$P/objets";;
  decor) python3 "$S/dalle.py" "$W/et/dalle.png"; $B -b -P "$S/decor.py" -- "$W/decalques.png" "$W/cadres.json" "$W/et" "$W/decor.png"; python3 "$S/finir.py" "$W/decor.png" "$P/img/skills.webp";;
  affiches) python3 "$S/circuit.py" "$F" "$W/circuit.png" "$W/circuit.json"; $B -b -P "$S/affiches.py" -- "$W" "$F" eclate-l,eclate-p; $B -b -P "$S/affiches.py" -- "$W" "$F" duel,etagere-l,etagere-p,plateau-l,plateau-p,papier-l,papier-p; python3 "$S/finir-affiches.py" "$W/aff" "$P/affiches/skills";;
esac; done
