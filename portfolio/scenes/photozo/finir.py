# Finition : léger halo des hautes lumières, coins assombris, export webp. python3 finir.py <rendu.png> <photozo.webp>
import os, sys
from PIL import Image, ImageFilter
import numpy as np
im = Image.open(sys.argv[1]).convert('RGB')
a = np.asarray(im).astype(np.float32) / 255
W, H = im.size
haut = np.clip((a.max(2, keepdims=True) - .86) / .14, 0, 1) * a
halo = 0
for r, f in ((W / 240, .16), (W / 60, .13)):
    t = Image.fromarray((haut * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))
    halo = halo + np.asarray(t).astype(np.float32) / 255 * f * np.array([1.05, .97, .85])
a = 1 - (1 - a) * (1 - np.clip(halo, 0, 1))
y, x = np.mgrid[0:H, 0:W]
d = np.hypot((x / W - .5) * 1.5, (y / H - .45) * 1.1)
a *= (1 - .30 * np.clip(d - .35, 0, 1) ** 1.3)[..., None]
out = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
p = sys.argv[2]
out.save(p, quality=88, method=6)
print(out.size, os.path.getsize(p) // 1024, 'Ko')
