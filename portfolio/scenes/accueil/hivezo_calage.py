"""Pose les créatures d'Hivezo sur l'image du décor et prépare ce dont `hivezo.py` a besoin.

python3 hivezo_calage.py <modèles> <pièces>

Le décor est une image, mais ses créatures existent en volume, à une pose voisine. Pour chacune : des repères relevés à la main
(yeux, cornes, griffes) donnent la pose exacte devant la caméra, puis le contour du modèle est attiré par celui de l'image et
l'écart se répartit en douceur dans tout le volume. Écart restant : un à deux pixels.

<modèles>, non fourni : hydre, crapaud, sphinx et chevalier en .glb, `image.png` (l'image d'origine) et `salle.png` (la même, vide).
<pièces> reçoit un .npz par créature, dans les axes de la scène, ses normales, les silhouettes des flammes et les creux lus sur l'image.
"""
import ctypes, io, json, os, struct, subprocess, sys, tempfile
import cv2
import numpy as np
from PIL import Image
from scipy.interpolate import RBFInterpolator
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

np.seterr(all='ignore')
MODELES, PIECES = sys.argv[1:3]
L, H = 1920, 1500                                                     # le décor, prolongé vers le bas : l'hydre et le chevalier en sortent
FOCALE, CX, CY, HORIZON, HAUTEUR = 3853.3, 960., 437.6, -645.9, 3.2   # la caméra de l'image, lue sur les joints des dalles
P = np.arctan((CY - HORIZON) / FOCALE); K = np.array([[FOCALE, 0, CX], [0, FOCALE, CY], [0, 0, 1]])
TOUR = np.array([[1, 0, 0], [0, -np.cos(P), np.sin(P)], [0, -np.sin(P), -np.cos(P)]]); RECUL = -TOUR @ [0, HAUTEUR, 0]

# x y z dans le modèle, puis x y dans le décor
REPERES = {
    'hydre': '''-0.316 0.746 -0.276 958.5 675; -0.34 0.719 -0.249 957.5 702; -0.354 0.676 -0.217 967 741; -0.34 0.625 -0.196 984 781; -0.311 0.714 -0.02 1070.5 767.5; 
        -0.279 0.738 0.066 1128.5 777.5; -0.225 0.717 0.108 1173.5 782.5; -0.289 0.656 0.097 1130.5 836; -0.242 0.657 0.096 1161 826; -0.268 0.586 0.072 1135 870; 
        -0.122 0.757 -0.24 1076.5 648; -0.16 0.763 -0.132 1108 667.5; -0.302 0.651 -0.038 1073.5 803.5; 0.036 0.445 -0.219 1165 849; -0.217 0.741 -0.218 1036 676; 
        -0.016 0.839 -0.307 1100 544; -0.084 0.834 -0.24 1098 572.5; -0.039 0.743 -0.224 1114 610; 0 0.706 -0.229 1130 650; -0.001 0.82 -0.083 1200.5 619; 
        0.032 0.865 0.011 1255 615; 0.073 0.843 0.064 1307.5 610; 0.017 0.79 0.049 1262.5 676; 0.058 0.79 0.111 1311 664; 0.049 0.73 0.045 1275 694; 
        0.227 0.831 -0.253 1228.5 512.5; 0.002 0.777 -0.057 1220 652.5; 0.067 0.848 -0.223 1176 542.5; -0.109 0.767 0.245 1267 765; -0.063 0.784 0.279 1302.5 762.5; 
        0.025 0.751 0.322 1374 768; 0.253 0.765 0.182 1451 665; 0.31 0.752 0.301 1531.5 692.5; 0.277 0.728 0.328 1526 725; 0.303 0.653 0.265 1492.5 762.5; 
        -0.091 0.708 0.253 1297.5 810; -0.088 0.706 0.286 1312.5 817.5; -0.177 0.686 0.276 1271.5 844; -0.078 0.623 0.278 1310 862.5; 0.038 0.69 0.327 1377.5 807.5; 
        0.139 0.788 0.2 1387.5 686; 0.276 0.197 0.338 1530 1090; 0.28 0.219 0.253 1482.5 1049; 0.193 0.064 0.365 1513.5 1160; -0.04 0.025 0.399 1370 1306; 
        -0.066 0.06 0.385 1380 1270; -0.336 0.075 -0.27 946 1075; -0.317 0.045 0.129 1130 1260; -0.262 0.222 0.103 1145 1140; -0.12 0.267 0.219 1280 1110; 
        0.02 0.258 0.248 1355 1095; -0.085 0.186 -0.319 1045 977.5; 0.224 0.132 0.249 1472.5 1150; -0.045 0.215 -0.005 1232.5 1055; -0.209 0.371 -0.214 1037.5 920; 
        -0.069 0.159 -0.304 1072.5 982.5; 0.201 0.488 0.18 1422.5 860; 0.153 0.398 0.168 1395 935; 0.218 0.285 0.243 1460 995; 0.035 0.386 -0.282 1160 880; 
        0.173 0.47 -0.236 1222.5 790; 0.133 0.668 -0.151 1230 705''',
    'crapaud': '''-0.258 0.508 0.032 611 355; -0.065 0.403 0.379 782.5 447.5; 0.238 0.505 0.029 919 325; 0.034 0.398 0.374 836 445; -0.054 0.392 0.364 786 447; 
        -0.338 0.416 0.05 575 415; -0.275 0.341 0.121 630 462.5; 0.32 0.413 0.049 959 379; -0.21 0.404 0.241 676 435; -0.296 0.224 0.122 622.5 527.5; 
        0.261 0.213 0.139 952.5 504; 0.029 0.041 0.321 861 650; 0.094 0.187 0.378 891 580; -0.418 0.02 0.272 587.5 684; -0.349 0.019 0.328 640 690; 
        -0.257 0.018 0.329 684 685; -0.179 0.014 0.281 723.5 672.5; 0.149 0.018 0.28 924 654; 0.22 0.02 0.329 966.5 654; 0.314 0.021 0.326 1005 641; 
        0.389 0.02 0.272 1037.5 628.5; -0.196 0.26 0.272 692.5 535; -0.1 0.292 0.365 762.5 515; 0.072 0.289 0.362 864 502.5; -0.472 0.123 -0.17 502.5 550; 
        -0.106 0.494 -0.074 740 332.5; -0.036 0.051 0.201 775 632.5''',
    'sphinx': '''-0.128 0.58 0.081 1017.5 -31; 0.133 0.579 0.079 1170 -11; 0.002 0.5 0.205 1059 34; 0.137 0.492 0.099 1162.5 47.5; 0.005 0.37 0.196 1059 125; 
        -0.001 0.276 0.196 1059 190; -0.148 0.272 0.142 981 165; 0.16 0.272 0.085 1175 185; 0.13 0.369 -0.199 1264 80; 0.006 0.233 -0.633 1325 92.5; 
        0.003 0.095 -0.713 1347.5 172.5; 0.022 0.18 -0.725 1367.5 135; 0.003 0.011 -0.441 1260 256; 0.007 0.132 -0.538 1295 180; -0.153 0.02 0.262 947.5 335; 
        -0.061 0.004 0.266 1002.5 347.5; 0.062 0.018 0.28 1059 359; 0.153 0.007 0.259 1125 367.5; 0.137 0.046 0.172 1135 335; 0.146 0.007 0.026 1195 337.5; 
        0.109 0.086 -0.166 1227.5 250; -0.093 0.096 0.189 1012.5 280; 0.111 0.088 0.193 1112.5 300; 0.003 0.572 0.11 1080 -11''',
    'chevalier': '''0.005 1.094 0.082 710 836; 0.002 1.069 -0.047 652.5 910; 0.008 1.012 -0.085 639 996; 0.005 0.917 -0.082 639 1097.5; 0.082 1.009 -0.015 584 960; 
        -0.085 1.004 0.032 800 965; -0.068 1.053 0.031 737.5 925; 0.072 1.059 0.032 587.5 911; -0.079 0.912 0.047 790 1077.5; 0.175 0.913 -0.003 517.5 1035; 
        0.123 0.909 0.051 577.5 1042.5; -0.116 0.908 0.055 852.5 1077.5; -0.168 0.913 -0.002 879 1106''',
}


# ─── Modèles et images ───────────────────────────────────────────────────────

def lire_glb(f):
    b = open(f, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); b = b[28 + n:]

    def tableau(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; c = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]
        return np.frombuffer(b, {5126: 'f4', 5125: 'u4', 5123: 'u2'}[a['componentType']], a['count'] * c, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, c)
    p = j['meshes'][0]['primitives'][0]; V = tableau(p['attributes']['POSITION']).astype('f8'); x, y, z, w = j['nodes'][0].get('rotation', (0, 0, 0, 1))
    V = V @ np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]).T
    V[:, 1] -= V[:, 1].min(); v = j['bufferViews'][j['images'][j['textures'][j['materials'][p['material']]['normalTexture']['index']]['source']]['bufferView']]
    normales = Image.open(io.BytesIO(b[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']])).convert('RGB')
    return V, tableau(p['attributes']['TEXCOORD_0']), tableau(p['indices']).reshape(-1, 3).astype('i4'), normales


def souder(V, t):
    """Les sommets dédoublés par les coutures de texture redeviennent un seul."""
    _, un, inv = np.unique(np.round(V, 5), axis=0, return_index=True, return_inverse=True); return un, inv.ravel()[t]


def corps_principal(V, t):
    """Garde le plus gros morceau : l'hydre du modèle porte une petite tête de plus, qui n'est pas dans l'image."""
    un, s = souder(V, t); n = len(un); _, l = connected_components(coo_matrix((np.ones(s.size), (s.ravel(), np.roll(s, 1, 1).ravel())), (n, n)), False)
    return t[l[s[:, 0]] == np.bincount(l).argmax()]


def image(nom, h=H):
    a = cv2.imread(f'{MODELES}/{nom}.png')[..., ::-1]; return cv2.warpAffine(a, np.float32([[1.25, 0, 0], [0, 1.25, -1262.38]]), (L, h), flags=cv2.INTER_CUBIC)


# ─── Projection ──────────────────────────────────────────────────────────────

RASTER = """#include <math.h>
void raster(const double*v,const int*t,int m,int L,int H,int*id,float*b,float*zb){for(int i=0;i<L*H;i++){id[i]=-1;zb[i]=1e30f;}
for(int k=0;k<m;k++){const double*A=v+3*t[3*k],*B=v+3*t[3*k+1],*C=v+3*t[3*k+2];double s=(B[0]-A[0])*(C[1]-A[1])-(B[1]-A[1])*(C[0]-A[0]);if(fabs(s)<1e-12)continue;
int x0=fmax(0,floor(fmin(A[0],fmin(B[0],C[0])))),x1=fmin(L-1,ceil(fmax(A[0],fmax(B[0],C[0])))),y0=fmax(0,floor(fmin(A[1],fmin(B[1],C[1])))),y1=fmin(H-1,ceil(fmax(A[1],fmax(B[1],C[1]))));
for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){double a=((B[0]-x)*(C[1]-y)-(B[1]-y)*(C[0]-x))/s,c=((A[0]-x)*(B[1]-y)-(A[1]-y)*(B[0]-x))/s,q=1-a-c;if(a<-1e-9||q<-1e-9||c<-1e-9)continue;
float z=1/(a/A[2]+q/B[2]+c/C[2]);int i=y*L+x;if(z<zb[i]){zb[i]=z;id[i]=k;b[3*i]=a/A[2]*z;b[3*i+1]=q/B[2]*z;b[3*i+2]=c/C[2]*z;}}}}"""


def compiler():
    d = tempfile.mkdtemp(); open(f'{d}/r.c', 'w').write(RASTER); subprocess.check_call(['cc', '-O3', '-shared', '-fPIC', '-o', f'{d}/r.so', f'{d}/r.c', '-lm']); return ctypes.CDLL(f'{d}/r.so')


def raster(uvz, t):
    i, b, z = np.empty(L * H, 'i4'), np.zeros(L * H * 3, 'f4'), np.empty(L * H, 'f4'); q = [np.ascontiguousarray(uvz, 'f8'), np.ascontiguousarray(t, 'i4')]; p = lambda a: a.ctypes.data_as(ctypes.c_void_p)
    LIB.raster(p(q[0]), p(q[1]), len(t), L, H, p(i), p(b), p(z)); return i.reshape(H, L), b.reshape(H, L, 3)


projeter = lambda C: np.stack([CX + FOCALE * C[:, 0] / C[:, 2], CY + FOCALE * C[:, 1] / C[:, 2]], 1)


# ─── Pose et déformation ─────────────────────────────────────────────────────

def poser(V, X, B):
    """Pose rigide, puis l'échelle qui met les pieds au sol : une seule image ne la donne pas."""
    _, r, t = cv2.solvePnP(X, B, K, None, flags=cv2.SOLVEPNP_SQPNP); r, t = cv2.solvePnPRefineLM(X, B, K, None, r, t); R, t = cv2.Rodrigues(r)[0], t[:, 0]
    d = (V @ R.T + t - RECUL) @ TOUR - [0, HAUTEUR, 0]; k = HAUTEUR / -np.percentile(d[:, 1], .3); return R * k, t * k


def bord(m):
    y, x = np.nonzero((m > 0) & (cv2.erode(m, np.ones((3, 3))) == 0)); d = cv2.GaussianBlur(m.astype('f4'), (0, 0), 2.5)
    n = np.c_[cv2.Sobel(d, cv2.CV_32F, 1, 0)[y, x], cv2.Sobel(d, cv2.CV_32F, 0, 1)[y, x]]; return np.c_[x, y].astype('f8'), n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)


def plier(V, t, R, T, X, B, masque, exclu, tours):
    """Contour contre contour, de loin puis de près. Un point ne suit que le bord de même orientation qui le désigne en retour."""
    C = V @ R.T + T; depart, repere = projeter(C), projeter(X @ R.T + T); doux = lambda x, d, s: RBFInterpolator(x, d, kernel='thin_plate_spline', smoothing=s)
    if masque is None: return depart + doux(X, B - repere, 3e-4)(V), C[:, 2]
    Q, N = bord(masque); ok = ~exclu[Q[:, 1].astype(int), Q[:, 0].astype(int)]; Q, N = Q[ok], N[ok]; arbre = cKDTree(Q); f = doux(X, B - repere, tours[0][1] / 100)
    for r, s in tours:
        i, b = raster(np.c_[depart + f(V), C[:, 2]], t); p, n = bord((i >= 0).astype(np.uint8)); y, x = p.T[::-1].astype(int)
        d, j = arbre.query(p, k=60, distance_upper_bound=r); j = np.where(np.isfinite(d), j, 0); d = np.where(np.isfinite(d) & ((N[j] * n[:, None]).sum(-1) > .6), d, 1e9)
        k = d.argmin(1); q = np.arange(len(p)); d, j = d[q, k], j[q, k]; retour = cKDTree(p).query(Q[j])[1]; v = (d < r) & (np.linalg.norm(p[retour] - p, axis=1) < r * .8) & ~exclu[y, x]
        q = np.nonzero(v)[0][::max(1, v.sum() // 900)]; g = (V[t[i[y[q], x[q]]]] * b[y[q], x[q], :, None]).sum(1); _, u = np.unique(np.round(g, 3), axis=0, return_index=True); g, q = g[u], q[u]
        f = doux(np.r_[X, g], np.r_[B - repere, Q[j[q]] - projeter(g @ R.T + T)], np.r_[np.full(len(X), s * 3), np.full(len(g), s)])
    print(f'  contour : {v.sum()} points sur {len(p)}, écart médian {np.median(d[v]):.1f} px, 90 % sous {np.percentile(d[v], 90):.1f}'); return depart + f(V), C[:, 2]


# ─── Silhouettes lues sur l'image ────────────────────────────────────────────

def plus_gros(m, trous):
    _, l, s, _ = cv2.connectedComponentsWithStats(m); m = (l == 1 + s[1:, 4].argmax()).astype(np.uint8); n, l, s, _ = cv2.connectedComponentsWithStats(1 - m)
    for i in range(1, n):
        if s[i, 4] < trous: m[l == i] = 1
    return m


def zones(*boites):
    m = np.zeros((H, L), bool)
    for x0, y0, x1, y1 in boites: m[y0:y1, x0:x1] = 1
    return m


def detourer(im, boite, sur, peut_etre, jamais=None, tours=5):
    g = np.full((H, L), cv2.GC_BGD, np.uint8); b = zones(boite); g[b] = cv2.GC_PR_BGD; g[b & peut_etre] = cv2.GC_PR_FGD; g[b & sur] = cv2.GC_FGD
    if jamais is not None: g[jamais] = cv2.GC_BGD
    cv2.grabCut(np.ascontiguousarray(im[..., ::-1]), g, None, np.zeros((1, 65)), np.zeros((1, 65)), tours, cv2.GC_INIT_WITH_MASK); return ((g == 1) | (g == 3)).astype(np.uint8)


def masque_hydre(im):
    f = im.astype('f4'); vert = (f[..., 1] - f[..., 2] > 12) & (f[..., 1] > f[..., 0] * 1.05)
    return plus_gros(cv2.morphologyEx(detourer(im, (935, 495, 1540, 1320), cv2.erode(vert.astype(np.uint8), np.ones((9, 9))) > 0, vert, tours=6), cv2.MORPH_OPEN, np.ones((3, 3))), 0)


def masque(im, vide, V, t, u, z, boite, seuil, ocre, jamais):
    m = (raster(np.c_[u, z], t)[0] >= 0).astype(np.uint8); fl = lambda a: cv2.GaussianBlur(a.astype('f4'), (0, 0), 1.5); neuf = np.abs(fl(im) - fl(vide)).max(-1) > seuil
    if ocre: neuf &= im[..., 0] > im[..., 2] + 8.
    pres = cv2.dilate(m, np.ones((41, 41))) > 0; clair = np.clip((im / 255.) ** .6 * 255, 0, 255).astype(np.uint8)
    return plus_gros(cv2.morphologyEx(detourer(clair, boite, cv2.erode(m, np.ones((25, 25))) > 0, neuf & pres, jamais), cv2.MORPH_OPEN, np.ones((5, 5))), 400)


# ─── Ce que l'image dit des surfaces ─────────────────────────────────────────

def sillons(im, tailles, echelle, seuil=0):
    """Ce qui est sombre et fin devient un creux : plis du ventre, écailles, joints, fissures."""
    l = np.log(cv2.GaussianBlur(im.astype('f4') / 255 @ np.float32([.3, .6, .1]), (0, 0), 1) + .03); e = lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    return np.clip(np.clip(np.maximum.reduce([p * (cv2.morphologyEx(l, cv2.MORPH_CLOSE, e(k)) - l) for k, p in tailles]) / echelle, 0, 1) - seuil, 0, 1)


def surfaces(im, vide, hydre):
    ecrire = lambda a, nom: cv2.imwrite(f'{PIECES}/{nom}.png', (cv2.GaussianBlur(a.astype('f4'), (0, 0), .7) * 65535).astype(np.uint16))
    flou = lambda m, s: cv2.GaussianBlur(m[:1080].astype('f4'), (0, 0), s); im, vide = im[:1080], vide[:1080]
    dedans = np.clip((cv2.distanceTransform(cv2.morphologyEx(hydre[:1080], cv2.MORPH_CLOSE, np.ones((9, 9))), cv2.DIST_L2, 5) - 3) / 6, 0, 1)
    ecrire(1 - sillons(im, ((9, 1.), (17, .8)), 1.1, .13) * dedans * (1 - flou(zones(*GUEULES), 4)), 'creux-hydre'); ecrire(1 - sillons(vide, ((13, 1.), (25, .7)), 1.6), 'creux-salle')
    cv2.imwrite(f'{PIECES}/tetes.png', (flou(zones((1085, 500, 1320, 705), (945, 640, 1185, 878), (1260, 655, 1540, 790), (1260, 780, 1440, 872)), 7) * 255).astype(np.uint8))
    for nom, (x0, y0, x1, y1), axe in (('droite', (1500, 10, 1625, 250), 1560), ('gauche', (290, 10, 405, 248), 347)):
        c = vide[y0:y1, x0:x1] / 255.; y, x = np.mgrid[y0:y1, x0:x1]; m = ((c.min(-1) > .33) & (c[..., 2] > .62) & ~((np.abs(x - axe) > 39 - .62 * (y - 190)) & (y > 190)) & (y < 238)).astype(np.uint8)
        cv2.imwrite(f'{PIECES}/flamme-{nom}.png', cv2.morphologyEx(plus_gros(m, 0), cv2.MORPH_CLOSE, np.ones((5, 5))) * 255)


GUEULES = (1215, 640, 1305, 695), (1070, 798, 1168, 868), (1262, 780, 1385, 868)


def main():
    os.makedirs(PIECES, exist_ok=True); im, vide = image('image'), image('salle'); hydre = masque_hydre(im); surfaces(im, vide, hydre)
    for nom, lignes in REPERES.items():
        print(nom); q = np.array([l.split() for l in lignes.replace('\n', ' ').split(';')], float); X, B = q[:, :3].copy(), q[:, 3:].copy(); V, uv, t, normales = lire_glb(f'{MODELES}/{nom}.glb')
        if nom == 'hydre': t = corps_principal(V, t)
        R, T = poser(V, X, B); u, z = plier(V, t, R, T, X, B, None, None, ())
        if nom == 'hydre':
            # Le cou arrière du modèle n'a pas d'épines : son contour ne doit pas suivre celles de l'image, que la scène ajoute
            m = plus_gros(hydre, 1500); c = np.s_[785:980, 1212:1345]; m[c] &= cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (27, 27)))[c]
            ex = zones((0, 1215, L, H), (0, 1090, 1090, H), (1300, 1150, 1470, 1310), *GUEULES, (1225, 800, 1300, 870)); ex[1215:1290, 1500:1530] = 0      # hors du décor, et la queue qu'on garde
            u, z = plier(V, t, R, T, X, B, m, ex, ((40, .02), (30, .01), (20, .004), (14, .002), (10, .001), (8, .0006)))
        elif nom == 'crapaud':      # son flanc gauche se perd dans le noir, son ombre se confond avec ses pieds
            m = masque(im, vide, V, t, u, z, (480, 310, 1070, 720), 10, True, hydre > 0); u, z = plier(V, t, R, T, X, B, m, zones((0, 0, 620, H), (620, 600, 900, H), (985, 585, L, H), (0, 0, L, 313), (0, 717, L, H)), TOURS)
        elif nom == 'chevalier':
            m = masque(im, vide, V, t, u, z, (410, 820, 1000, 1200), 14, False, None); u, z = plier(V, t, R, T, X, B, m, zones((0, 0, 600, H), (0, 1035, L, H), (0, 0, L, 823), (997, 0, L, H)), TOURS)
        W = (np.stack([(u[:, 0] - CX) / FOCALE * z, (u[:, 1] - CY) / FOCALE * z, z], 1) - RECUL) @ TOUR; un, s = souder(V, t); ok = (s != np.roll(s, 1, 1)).all(1)
        np.savez_compressed(f'{PIECES}/{nom}.npz', V=(W[un] * [1, 1, -1])[:, [0, 2, 1]].astype('f4'), t=s[ok].astype('i4'), uv=uv[t[ok]].reshape(-1, 2).astype('f4')); normales.save(f'{PIECES}/{nom}-normale.png')


TOURS = (26, .02), (18, .01), (12, .006), (9, .004)
if __name__ == '__main__': LIB = compiler(); main()
