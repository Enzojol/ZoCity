# Assemble les étiquettes, le couvercle et le fond dans une seule image pour la scène jouable.
# Les petits textes sont floutés et chaque case est réduite aux trois quarts : la scène n'en demande pas plus.
# python3 planche.py <dossier des étiquettes> <sortie.webp>
import sys
from PIL import Image, ImageDraw, ImageFilter
ETIQ, SORTIE = sys.argv[1:3]
NOMS = 'goblin-original goblin-pale-mine goblin-mangue-mutante goblin-coup-de-poing escargot-original escargot-sans-sucre escargot-abricot roadie-original roadie-zero-rappel fahrenheit-framboise-burpee fahrenheit-peche-gainage levier-krach-orange levier-bulle-bleue levier-dette-citron pow-cerise pow-myrtille lazy-tiger-original lazy-tiger-sieste-coco'.split()
L, H = 352, 256
# Petits textes (ingrédients, tableau, code-barres, mentions), repérés sur une case de 352 x 256 d'après le début du nom
FLOUS = {
    'goblin': [(8, 142, 113, 183), (241, 45, 345, 95), (241, 103, 345, 128), (261, 145, 323, 176), (258, 197, 294, 215), (116, 134, 141, 151)],
    'escargot': [(148, 35, 202, 49), (11, 94, 104, 135), (243, 71, 342, 110), (243, 114, 345, 140), (292, 144, 352, 174), (295, 184, 330, 200)],
    'escargot-original': [(220, 52, 245, 70)],
    'roadie': [(86, 11, 264, 24), (10, 108, 106, 149), (243, 51, 343, 98), (261, 124, 323, 157), (258, 177, 294, 195)],
    'fahrenheit': [(129, 10, 221, 23), (10, 82, 108, 122), (10, 139, 47, 153), (26, 163, 61, 181), (243, 42, 342, 89), (243, 98, 342, 123), (261, 185, 323, 216)],
    'levier': [(150, 8, 202, 21), (10, 86, 105, 133), (243, 44, 343, 90), (263, 122, 322, 151), (260, 173, 296, 190)],
    'pow': [(15, 37, 106, 49), (121, 32, 160, 49), (245, 46, 339, 92), (262, 121, 321, 151), (9, 168, 108, 193), (260, 177, 296, 196)],
    'lazy': [(10, 123, 109, 156), (244, 72, 340, 111), (263, 123, 321, 153), (262, 160, 297, 178)],
    'base': [(46, 122, 210, 137)],
}


def case(nom, l, h):
    im = Image.open(f'{ETIQ}/{nom}.png').convert('RGB').resize((l, h), Image.LANCZOS)
    zones = [z for debut, liste in FLOUS.items() if nom.startswith(debut) for z in liste]
    if zones:
        m = Image.new('L', im.size, 0); d = ImageDraw.Draw(m)
        for z in zones:
            d.rectangle(z, fill=255)
        im = Image.composite(im.filter(ImageFilter.GaussianBlur(2)), im, m.filter(ImageFilter.GaussianBlur(1.5)))
    return im.resize((l * 3 // 4, h * 3 // 4), Image.LANCZOS).filter(ImageFilter.UnsharpMask(.8, 35, 2))


l, h = L * 3 // 4, H * 3 // 4
im = Image.new('RGB', (l * 6 + h, h * 3), '#c9ced4')
for i, n in enumerate(NOMS):
    im.paste(case(n, L, H), (i % 6 * l, i // 6 * h))
for i, n in enumerate(('tab', 'base')):
    im.paste(case(n, H, H), (l * 6, i * h))
im.save(SORTIE, quality=80, method=6)
