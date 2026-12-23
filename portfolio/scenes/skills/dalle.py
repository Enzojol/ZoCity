# L'image que montre la dalle du téléviseur dans le décor. python3 dalle.py <sortie.png>
import sys
import numpy as np
from PIL import Image
L, H = 1040, 784
y, x = np.mgrid[0:H, 0:L].astype(float)
u, v = x / L * 2 - 1, (y / H * 2 - 1) * H / L
r, a = np.hypot(u, v + .05), np.arctan2(v + .05, u)
rayon = .5 + .5 * np.tanh(6 * np.sin(a * 14 + .3))
k = np.array([.10, .08, .62]) * (1.15 - .75 * r)[..., None] + np.array([.10, .10, .42]) * (rayon * np.clip(r - .12, 0, .5) * .9)[..., None]
sol = np.clip((v - .30) / .4, 0, 1)
k = k * (1 - sol[..., None]) + np.array([.62, .06, .42]) * sol[..., None] * .8
k *= (.72 + .28 * np.sin(y * np.pi / 2) ** 2)[..., None]  # lignes de balayage
k *= 1 + .12 * np.stack([np.cos((x + d) * 2 * np.pi / 3) for d in (0, 1, 2)], 2)  # luminophores
k *= np.clip(1.25 - np.abs(u) ** 6 * .6 - np.abs(v / .75) ** 6 * .6, 0, 1)[..., None]
Image.fromarray((np.clip(k, 0, 1) ** (1 / 1.5) * 255).astype(np.uint8)).save(sys.argv[1])
