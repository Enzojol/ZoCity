# halo doux des hautes lumières, léger vignettage, export webp
import sys, cv2, numpy as np
from PIL import Image
im = np.asarray(Image.open(sys.argv[1]).convert('RGB'), np.float32) / 255; h, w = im.shape[:2]; l = (im ** 2.2)
b = np.clip(l - .60, 0, 1); halo = sum(cv2.GaussianBlur(b, (0, 0), w * s) * k for s, k in ((.006, .22), (.02, .20), (.055, .22)))
l = l + halo * np.array([1., .80, .58]); yy, xx = np.mgrid[0:h, 0:w]
l *= 1 - .22 * np.clip(np.abs(xx / w - .5) * 2 - .45, 0, 1)[..., None] ** 1.3
g = (l * [.2126, .7152, .0722]).sum(2, keepdims=True); l = np.maximum(g + (l - g) * (.92 + .32 * np.clip(g / .09, 0, 1)), 0)   # couleurs d'affiche plus franches
o = np.uint8(np.clip(l, 0, 1) ** (1 / 2.2) * 255 + .5); im = Image.fromarray(o)
im.save(sys.argv[2], **({'quality': 82, 'method': 6} if sys.argv[2].endswith('webp') else {}))
