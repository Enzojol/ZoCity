"""Des passes doublées (option « grand » de gymzo, quizzo et photozo) aux passes maîtresses de 1920 x 1080.   python3 reduire.py <passes doublées> <sortie>
cadrer.py accepte les deux tailles : on lui donne les doublées, la dalle est plus nette."""
import os, sys
import cv2
import numpy as np

source, sortie = sys.argv[1:3]; os.makedirs(sortie, exist_ok=True)
for nom in ('platre', 'normale', 'profondeur'):
    a = cv2.resize(cv2.imread(f'{source}/{nom}.png', -1).astype(np.float32) / 65535, (1920, 1080), interpolation=cv2.INTER_AREA)
    if nom == 'normale': n = a * 2 - 1; a = n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-4) * .5 + .5
    cv2.imwrite(f'{sortie}/{nom}.png', np.uint16(np.clip(a, 0, 1) * 65535 + .5))
