# Compose le décor à partir de rendus de la rue (image, reflets, masque du sol) : sol mouillé, pluie, brume, étalonnage.
# Ces rendus sont gardés hors du dépôt.
# python3 decor.py <passes> '{"pos":[613,13,63.5],"look":[600.35,7.1,4],"fov":30}' <sortie sans extension> [qualité]
import sys, json, warnings, numpy as np; warnings.filterwarnings('ignore')
from PIL import Image
from scipy.ndimage import gaussian_filter as flou, map_coordinates, zoom
Q, C, SORTIE = sys.argv[1], json.loads(sys.argv[2]), sys.argv[3]
W, H = 3840, 2160
g = np.random.default_rng(12)
def lin(a): a = a/255; return np.where(a <= .04045, a/12.92, ((a+.055)/1.055)**2.4).astype('f4')
def srgb(a): a = np.clip(a, 0, 1); return np.where(a <= .0031308, a*12.92, 1.055*a**(1/2.4)-.055)
def lire(n): return np.asarray(Image.open(f'{Q}/{n}.png').convert('RGB')).astype('f4')
def gf(a, s): # grand flou à résolution réduite
    k = max(1, int(s/4)); b = np.asarray([np.asarray(Image.fromarray(a[..., i]).resize((W//k, a.shape[0]//k), Image.BOX)) for i in range(3)])
    b = [flou(x, s/k, mode='nearest') for x in b]
    return np.stack([np.asarray(Image.fromarray(x).resize((W, a.shape[0]), Image.BICUBIC)) for x in b], -1)
img, m = lin(lire('image')), lire('masque')
route = flou(((m[..., 0] > 90) & (m[..., 1] < 90) & (m[..., 2] < 90)).astype('f4'), 1)
pave = flou(((m[..., 1] > 90) & (m[..., 0] < 90) & (m[..., 2] < 90)).astype('f4'), 1)
# le ciel est au-dessus de l'horizon : jamais du sol
lignes = np.arange(H)[:, None]; route = route*(lignes > 1300); pave = pave*(lignes > 1300)
Rr = np.concatenate([lin(lire('route'))[::-1], lin(lire('route-haut'))[::-1]])
Rp = lin(lire('pave'))[::-1]; Rp = np.concatenate([Rp, Rp[::-1]])

# position au sol de chaque pixel
o, l = np.array(C['pos'], float), np.array(C['look'], float); z = (o-l)/np.linalg.norm(o-l)
x = np.cross([0, 1, 0], z); x /= np.linalg.norm(x); y = np.cross(z, x); t = np.tan(np.radians(C['fov']/2))
X, Y = np.meshgrid(((np.arange(W)+.5)/W*2-1)*t*W/H, (1-(np.arange(H)+.5)/H*2)*t)
d = np.stack([X*x[i]+Y*y[i]-z[i] for i in range(3)], -1); d /= np.linalg.norm(d, axis=-1, keepdims=True); d = d.astype('f4')
hy = np.where(route > pave, -1.3, 0); k = np.where(d[..., 1] < -.01, (hy-o[1])/np.minimum(d[..., 1], -.01), 0)
gx, gz = o[0]-600+d[..., 0]*k, o[2]+d[..., 2]*k; gx = np.clip(gx, -90, 90); gz = np.clip(gz, -80, 60)

# bruits du monde, en unités de la scène
def bruit(e, s, n=1024): # tuile de bruit lue en (gx,gz)/e
    T = flou(np.random.default_rng(s).standard_normal((n, n)).astype('f4'), 4, mode='wrap'); T /= T.std()
    return map_coordinates(T, [(gz/e*8) % n, (gx/e*8) % n], order=1, mode='grid-wrap').astype('f4')
nappe = bruit(9, 1)+.55*bruit(4, 2)+.25*bruit(1.6, 3)
flaque = np.clip((nappe-.05)/.5, 0, 1); flaque = flaque*flaque*(3-2*flaque)
flaque = np.where(route > pave, flaque, .5*flaque)
grain = bruit(.16, 4)

# ronds de pluie : anneaux posés au sol
ond = np.zeros((H, W), 'f4'); clair = np.zeros((H, W), 'f4')
for _ in range(230):
    cx, cz, r = g.uniform(-34, 34), g.uniform(4.6, 40), g.uniform(.15, 1.0)
    p = np.array([cx+600, -1.3 if cz > 13 else 0, cz])-o; zz = -p@z
    if zz < 5: continue
    sx, sy = (p@x)/zz/t/(W/H)*W/2+W/2, H/2-(p@y)/zz/t*H/2; e = H/2/t/zz*r*1.5
    a, b, c0, c1 = int(max(0, sy-e*.6)), int(min(H, sy+e*.6)), int(max(0, sx-e)), int(min(W, sx+e))
    if b <= a or c1 <= c0: continue
    q = np.hypot(gx[a:b, c0:c1]-cx, gz[a:b, c0:c1]-cz)/r; am = 1-.6*r
    an = np.exp(-((q-1)/.10)**2)+.5*np.exp(-((q-.62)/.1)**2)
    ond[a:b, c0:c1] += am*np.sin((q-1)*16)*np.exp(-((q-.9)/.28)**2); clair[a:b, c0:c1] = np.maximum(clair[a:b, c0:c1], an*am)

cos = np.clip(-d[..., 1], .02, 1); F = .03+.97*(1-cos)**5
yy, xx = np.mgrid[0:H, 0:W].astype('f4')
def reflet(R, large, fin):
    ax = fin*(.5*bruit(1.1, 7)+1.6*ond); ay = fin*(1.6*bruit(1.1, 8)+3.*ond)
    net = np.stack([map_coordinates(R[..., i], [np.clip(yy+ay, 0, R.shape[0]-1), np.clip(xx+ax, 0, W-1)], order=1) for i in range(3)], -1)
    S = np.stack([flou(R[..., i], (large, large*.13), mode='nearest') for i in range(3)], -1)
    ry, rx = yy+grain*large*.55, xx+bruit(.2, 9)*5
    flouu = np.stack([map_coordinates(S[..., i], [np.clip(ry, 0, R.shape[0]-1), np.clip(rx, 0, W-1)], order=1) for i in range(3)], -1)
    f = flaque[..., None]; return net*f+flouu*(1-f)
sol = np.clip(route+pave, 0, 1)[..., None]
Ref = reflet(Rr, 60, 9)*route[..., None]+reflet(Rp, 34, 6)*pave[..., None]
mouille = (.62+.38*flaque)[..., None]
part = np.clip(F*3.3, 0, .92)[..., None]*(.62+.55*flaque[..., None])
base = img*(1-sol*mouille*.62)
out = base+Ref*part*sol
local = gf(img, 120).max(-1)+.25*gf(img, 40).max(-1)
out += (clair*np.clip(local*2.4, 0, .5))[..., None]*np.array([.8, .92, 1.])*sol*.5
# bordure de trottoir mouillée
bord = np.clip((lignes > 1300)*(m.max(-1) < 90), 0, 1).astype('f4')[..., None]; out *= 1-.3*flou(bord[..., 0], 1)[..., None]

# halo dans l'air humide
fort = np.clip(out-.6, 0, 2); halo = .16*gf(fort, 28)+.42*gf(fort, 110)+.75*gf(fort, 300)
out = out+halo

# pluie : trois distances, éclairée par ce qui l'entoure
eclat = gf(np.clip(out, 0, 1.2), 90); eclat = eclat*1.5+eclat.mean((0, 1))*.35+np.array([.012, .014, .03])
def nappe_pluie(n, lo, ep, force, s, fl=0):
    r = np.random.default_rng(s); T = np.zeros((H, W), 'f4')
    for _ in range(n):
        px, py, L, e, f = r.uniform(-80, W), r.uniform(-lo*2, H), r.uniform(.5, 1.25)*lo, ep*r.uniform(.7, 1.2), r.uniform(.35, 1)
        a, b = int(max(0, py)), int(min(H, py+L));
        if b <= a: continue
        v = np.arange(a, b); cx = px+(v-py)*.075; u = (v-py)/L; prof = f*np.clip(u/.75, 0, 1)*np.clip((1-u)/.08, 0, 1)
        w = int(np.ceil(e))+1
        for j in range(-w, w+1):
            ci = np.round(cx).astype(int)+j; ok = (ci >= 0) & (ci < W)
            T[v[ok], ci[ok]] = np.maximum(T[v[ok], ci[ok]], (prof*np.exp(-((ci-cx)/e)**2))[ok])
    return (flou(T, fl) if fl else T)*force
pluie = nappe_pluie(2600, 70, 1.1, .55, 21)+nappe_pluie(900, 150, 1.6, .8, 22)+nappe_pluie(70, 420, 3.6, .75, 23, 3)
# la vitrine reste lisible : moins de pluie devant elle
cx, cy = W/2, .42*H; voile = 1-.72*np.exp(-(((xx-cx)/(.075*W))**4+((yy-cy)/(.27*H))**4))
out += (pluie*voile)[..., None]*eclat*1.5

# brume basse dans la rue, à gauche et au loin
b = np.exp(-((yy-.70*H)/(.17*H))**2)*(.35+.65*np.clip(1-xx/(.42*W), 0, 1))
out += b[..., None]*np.array([.012, .007, .030])*(1-.6*sol)

# étalonnage : noirs violets, milieu ouvert, chaud contre froid
a = srgb(out/(1+.12*out.max(-1, keepdims=True))).astype('f4')
a = a+(0.035*np.sin(np.pi*np.clip(a, 0, 1)))                       # milieu
lum = (a@np.array([.2126, .7152, .0722], 'f4'))[..., None]
a = lum+(a-lum)*1.06
a = a+(1-a)*np.array([.012, .010, .030])*(1-lum)**3
v = np.clip(yy/190, 0, 1)[..., None]**.8; a = a*v+np.array([.062, .036, .19])*(1-v)   # le haut se fond dans la nuit : l'image s'y prolonge en miroir pendant l'ouverture
im = Image.fromarray((np.clip(a, 0, 1)*255+.5).astype('u1')).resize((1920, 1080), Image.LANCZOS)
im.save(SORTIE+'.png'); im.save(SORTIE+'.webp', quality=int(sys.argv[4]) if len(sys.argv) > 4 else 86, method=6)
import os; print(os.path.getsize(SORTIE+'.webp')//1024, 'Ko')
