"""Ornements au trait : semis de millefleurs, rinceau de marge, galon. ornements.py <dossier>"""
import sys, math, random; D = sys.argv[1]; R = random.Random(7); E = '#17100f'
f = lambda *v: ' '.join(f'{x:.0f}' if abs(x) > 40 else f'{x:.1f}' for x in v)
def feuille(x, y, a, L, c, w=.30):
    ca, sa = math.cos(a), math.sin(a); p = lambda u, v: (x + u * ca - v * sa, y + u * sa + v * ca)
    s = f'<path fill="{c}" d="M{f(x, y)}Q{f(*p(L*.45, -L*w*1.5))} {f(*p(L, 0))}Q{f(*p(L*.45, L*w*1.5))} {f(x, y)}Z"/><path fill="none" stroke-width="1.1" d="M{f(x, y)}L{f(*p(L*.8, 0))}'
    for u in (.3, .45, .6): s += f'M{f(*p(L*u, 0))}L{f(*p(L*(u+.10), L*w*.55*(1-u*.6)))}'
    return s + '"/>'
def fleur(x, y, r, t, c):
    s = ''
    if t == 0:                                                                   # ancolie à cinq pétales
        for k in range(5): a = k * 1.2566 - 1.57; s += f'<circle cx="{x+r*.62*math.cos(a):.1f}" cy="{y+r*.62*math.sin(a):.1f}" r="{r*.46:.1f}" fill="{c}"/>'
        s += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r*.27:.1f}" fill="#e6b548"/>'
    elif t == 1:                                                                 # marguerite
        d = ''.join(f'M{f(x, y)}L{f(x+r*math.cos(k*.524-.2), y+r*math.sin(k*.524-.2))}L{f(x+r*math.cos(k*.524+.2), y+r*math.sin(k*.524+.2))}Z' for k in range(12)); s = f'<path fill="{c}" d="{d}"/><circle cx="{x:.1f}" cy="{y:.1f}" r="{r*.36:.1f}" fill="#e6b548"/>'
    elif t == 2:                                                                 # clochette
        for k in (-1, 0, 1): X, Y = x + k * r * .8, y + abs(k) * r * .5; s += f'<path fill="{c}" d="M{f(X-r*.16, Y-r*.3)}Q{f(X-r*.2, Y+r*.3)} {f(X-r*.46, Y+r*.55)}L{f(X, Y+r*.38)}L{f(X+r*.46, Y+r*.55)}Q{f(X+r*.2, Y+r*.3)} {f(X+r*.16, Y-r*.3)}Z"/>'
    else:                                                                        # oeillet
        s = f'<path fill="{c}" d="M{f(x, y+r*.6)}L{f(x-r, y-r*.3)}L{f(x-r*.62, y-r*.42)}L{f(x-r*.55, y-r*.85)}L{f(x-r*.18, y-r*.6)}L{f(x, y-r)}L{f(x+r*.18, y-r*.6)}L{f(x+r*.55, y-r*.85)}L{f(x+r*.62, y-r*.42)}L{f(x+r, y-r*.3)}Z"/><path fill="none" stroke-width="1.1" d="M{f(x, y+r*.4)}L{f(x-r*.5, y-r*.4)}M{f(x, y+r*.4)}V{y-r*.6:.1f}M{f(x, y+r*.4)}L{f(x+r*.5, y-r*.4)}"/>'
    return s
def semis(nom, feuilles, fleurs, n=5, T=700):
    s = ''; pas = T / n
    for i in range(n):
        for j in range(n):
            x = (i + .5 + (j % 2) * .5 - .25 + R.uniform(-.14, .14)) * pas; y = (j + .5 + R.uniform(-.13, .13)) * pas; h = pas * R.uniform(.40, .47); t = R.choice([0, 1, 2, 3]); c = R.choice(fleurs); l = R.choice(feuilles); b = R.uniform(-.25, .25)
            g = f'<path fill="none" stroke-width="3" d="M{f(x, y+h)}Q{f(x-h*b, y)} {f(x+h*b, y-h*.62)}M{f(x, y+h*.4)}Q{f(x-h*.2, y)} {f(x-h*.52, y-h*.12)}M{f(x, y+h*.4)}Q{f(x+h*.2, y+h*.1)} {f(x+h*.55, y-h*.06)}"/>'
            for a in (-2.7, -.45, 2.75, .35): g += feuille(x, y + h * .82, a, h * .62, l)
            s += g + fleur(x + h * b, y - h * .74, h * .30, t, c) + fleur(x - h * .56, y - h * .20, h * .19, t, c) + fleur(x + h * .60, y - h * .14, h * .19, t, c)
    open(f'{D}/{nom}.svg', 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {T} {T}" width="{T}" height="{T}"><g stroke="{E}" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"><g id="a">{s}</g><use href="#a" x="{T}"/><use href="#a" x="-{T}"/><use href="#a" y="{T}"/><use href="#a" y="-{T}"/></g></svg>')
semis('fleurs', ['#4f7f5a', '#6b8f55', '#3f6b4e'], ['#f1e4c8', '#e9a48f', '#e2ae3f', '#7f94d6'])
# rinceau de marge : une tige ondulée, ses feuilles de lierre d'or, ses baies
W, H = 320, 72; s = f'<path fill="none" stroke-width="2.6" d="M0 36C40 0 40 0 80 36S120 72 160 36S200 0 240 36S280 72 320 36"/>'
for k in range(4):
    x = 80 * k + 40; h = 1 if k % 2 == 0 else -1; y = 36 - 15 * h; s += f'<path fill="none" d="M{f(x, y-6*h)}Q{f(x+4, y+16*h)} {f(x-9, y+24*h)}M{f(x+6, y-5*h)}Q{f(x+26, y+6*h)} {f(x+22, y+22*h)}"/>'
    s += feuille(x - 9, y + 22 * h, 1.9 * h, 21, ('#a8322d', '#2b4a9c')[k % 2], .45) + feuille(x + 22, y + 19 * h, 1.2 * h, 18, '#d9a93a', .5) + fleur(x + 4, y + 27 * h, 8.5, 0, ('#e9a48f', '#f1e4c8')[k % 2])
    for dx, dy in ((-24, 12), (-19, 20), (-28, 20)): s += f'<circle cx="{x+dx}" cy="{y+dy*h:.0f}" r="3" fill="#e2ae3f" stroke-width="1.1"/>'
open(f'{D}/rinceau.svg', 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}"><g stroke="{E}" stroke-width="1.5" stroke-linejoin="round" stroke-linecap="round">{s}</g></svg>')
# nuée : trois rangs de volutes, comme au bord des ciels peints
W, H = 360, 150; s = ''
for k, (y, r, n, c, l) in enumerate(((52, 38, 5, '#f1e4c8', 5), (84, 32, 6, '#8ea2dd', 4), (112, 26, 8, '#35499c', 3))):
    p = W / n; d = r * 1.18
    for i in range(-1, n + 1):
        x = (i + (.5 if k % 2 else 0)) * p + p / 2; R_ = r * (1.12 if i % 2 else .92) if n % 2 == 0 else r
        s += f'<circle cx="{x:.0f}" cy="{y}" r="{R_:.0f}" fill="{c}" stroke-width="3.4"/><path fill="none" stroke-width="2.2" d="M{x-R_*.5:.0f} {y+4}a{R_*.42:.0f} {R_*.42:.0f} 0 1 1 {R_*.62:.0f} {R_*.34:.0f}a{R_*.24:.0f} {R_*.24:.0f} 0 0 1 -{R_*.34:.0f} -{R_*.3:.0f}"/>'
        s += '<path fill="none" stroke-width="1.3" d="' + ''.join(f'M{x+R_*.72-j*1.5:.0f} {y-R_*.45+j*R_*.17:.1f}l{R_*.2+j*1.4:.1f} {R_*.07:.1f}' for j in range(l + 1)) + '"/>'
open(f'{D}/nuee.svg', 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}"><g stroke="{E}" stroke-linejoin="round" stroke-linecap="round">{s}</g></svg>')
