# Les .ttf (Google Fonts) se placent dans fontes/, non fourni. Lancer les scripts depuis ce dossier.
import math
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from pathops import Path,PathOp,op,LineCap,LineJoin,FillType
C={}
def fonte(n,**ax):
    k=(n,tuple(sorted(ax.items())))
    if k not in C:
        f=TTFont(f'fontes/{n}.ttf')
        if 'fvar' in f:f=instantiateVariableFont(f,{a.axisTag:ax.get(a.axisTag,a.defaultValue) for a in f['fvar'].axes})
        C[k]=f
    return C[k]
def union(*ps):
    r=Path()
    for p in ps:r=op(r,p,PathOp.UNION)
    return r
def moins(a,*bs):
    return op(a,union(*bs) if len(bs)>1 else bs[0],PathOp.DIFFERENCE)
def inter(a,b):return op(a,b,PathOp.INTERSECTION)
def xor(a,b):return op(a,b,PathOp.XOR)
def T(p,a=1,b=0,c=0,d=1,e=0,f=0):
    q=Path();pen=q.getPen()
    m=lambda P:(a*P[0]+c*P[1]+e,b*P[0]+d*P[1]+f)
    rejoue(p,pen,m);return q
def rejoue(p,pen,m):
    for v,pts in p.segments:
        pts=[m(P) for P in pts]
        if v=='moveTo':pen.moveTo(pts[0])
        elif v=='lineTo':pen.lineTo(pts[0])
        elif v=='qCurveTo':pen.qCurveTo(*pts)
        elif v=='curveTo':pen.curveTo(*pts)
        elif v=='closePath':pen.closePath()
        else:pen.endPath()
def dep(p,x,y):return T(p,e=x,f=y)
def rot(p,deg,cx=0,cy=0):
    t=math.radians(deg);c,s=math.cos(t),math.sin(t)
    return T(p,c,s,-s,c,cx-c*cx+s*cy,cy-s*cx-c*cy)
def cadre(p,x0,y0,x1,y1):
    a,b,c,d=p.bounds
    sx=(x1-x0)/(c-a);sy=(y1-y0)/(d-b)
    return T(p,sx,0,0,sy,x0-a*sx,y0-b*sy)
def glyphe(f,ch):
    gs=f.getGlyphSet();n=f.getBestCmap()[ord(ch)];q=Path();gs[n].draw(q.getPen(glyphSet=gs))
    q=T(q,d=-1);q.simplify(fix_winding=True);return q,gs[n].width
def texte(f,s,track=0,kern=()):
    x=0;r=[]
    for i,ch in enumerate(s):
        g,w=glyphe(f,ch);x+=kern[i] if i<len(kern) else 0
        r.append(dep(g,x,0));x+=w+track
    return r
def trait(p,w,cap='butt',join='miter',lim=8):
    q=Path(p);q.stroke(w,getattr(LineCap,cap.upper()+'_CAP'),getattr(LineJoin,join.upper()+'_JOIN'),lim)
    q.convertConicsToQuads();q.simplify(fix_winding=True);return q
def gras(p,w):return union(p,trait(p,w,join='round'))
def maigre(p,w):return moins(p,trait(p,w,join='miter'))
def poly(pts,clos=True):
    q=Path();n=q.getPen();n.moveTo(pts[0])
    for a in pts[1:]:n.lineTo(a)
    n.closePath() if clos else n.endPath();return q
def doux(pts,clos=True):
    'courbe lisse passant pres des points'
    q=Path();n=q.getPen();N=len(pts);mi=lambda a,b:((a[0]+b[0])/2,(a[1]+b[1])/2)
    if clos:
        n.moveTo(mi(pts[-1],pts[0]))
        for i in range(N):n.qCurveTo(pts[i],mi(pts[i],pts[(i+1)%N]))
        n.closePath()
    else:
        n.moveTo(pts[0])
        for i in range(1,N-2):n.qCurveTo(pts[i],mi(pts[i],pts[i+1]))
        n.qCurveTo(pts[-2],pts[-1]);n.endPath()
    return q
def rect(x0,y0,x1,y1,r=0):
    if not r:return poly([(x0,y0),(x1,y0),(x1,y1),(x0,y1)])
    k=r*.45;q=Path();n=q.getPen()
    n.moveTo((x0+r,y0));n.lineTo((x1-r,y0));n.curveTo((x1-k,y0),(x1,y0+k),(x1,y0+r));n.lineTo((x1,y1-r));n.curveTo((x1,y1-k),(x1-k,y1),(x1-r,y1))
    n.lineTo((x0+r,y1));n.curveTo((x0+k,y1),(x0,y1-k),(x0,y1-r));n.lineTo((x0,y0+r));n.curveTo((x0,y0+k),(x0+k,y0),(x0+r,y0));n.closePath();return q
def ell(cx,cy,a,b=None):
    b=b or a;k=.5523;q=Path();n=q.getPen();n.moveTo((cx+a,cy))
    n.curveTo((cx+a,cy+k*b),(cx+k*a,cy+b),(cx,cy+b));n.curveTo((cx-k*a,cy+b),(cx-a,cy+k*b),(cx-a,cy))
    n.curveTo((cx-a,cy-k*b),(cx-k*a,cy-b),(cx,cy-b));n.curveTo((cx+k*a,cy-b),(cx+a,cy-k*b),(cx+a,cy));n.closePath();return q
def bez(pts,n=16):
    'chaine de beziers cubiques -> points'
    o=[pts[0]]
    for i in range(0,len(pts)-1,3):
        a,b,c,d=pts[i:i+4]
        for j in range(1,n+1):
            t=j/n;u=1-t;o.append(tuple(u**3*a[k]+3*u*u*t*b[k]+3*u*t*t*c[k]+t**3*d[k] for k in(0,1)))
    return o
def fuseau(pts,w):
    'trait d epaisseur variable w(t)'
    N=len(pts);g=[];d=[]
    for i,(x,y) in enumerate(pts):
        a=pts[max(i-1,0)];b=pts[min(i+1,N-1)];l=math.hypot(b[0]-a[0],b[1]-a[1]) or 1
        nx,ny=-(b[1]-a[1])/l,(b[0]-a[0])/l;e=w(i/(N-1))/2
        g.append((x+nx*e,y+ny*e));d.append((x-nx*e,y-ny*e))
    a=doux(g,False);b=doux(d[::-1],False);q=Path();n=q.getPen();S=list(a.segments);U=list(b.segments)
    n.moveTo(S[0][1][0])
    for v,p in S[1:]:
        if v=='qCurveTo':n.qCurveTo(*p)
        elif v=='lineTo':n.lineTo(p[0])
    n.lineTo(U[0][1][0])
    for v,p in U[1:]:
        if v=='qCurveTo':n.qCurveTo(*p)
        elif v=='lineTo':n.lineTo(p[0])
    n.closePath();q.simplify(fix_winding=True);return q
def tord(p,m,pas=30):
    'deformation libre : subdivise puis deplace les points'
    q=Path();n=q.getPen();cur=None
    def L(a,b):
        k=max(1,int(math.hypot(b[0]-a[0],b[1]-a[1])/pas))
        for i in range(1,k+1):n.lineTo(m((a[0]+(b[0]-a[0])*i/k,a[1]+(b[1]-a[1])*i/k)))
    for v,P in p.segments:
        if v=='moveTo':cur=deb=P[0];n.moveTo(m(cur))
        elif v=='lineTo':L(cur,P[0]);cur=P[0]
        elif v=='qCurveTo':
            off=list(P[:-1]);fin=P[-1]
            for i,c in enumerate(off):
                e=fin if i==len(off)-1 else ((c[0]+off[i+1][0])/2,(c[1]+off[i+1][1])/2)
                n.qCurveTo(m(c),m(e));cur=e
        elif v=='curveTo':n.curveTo(*[m(a) for a in P]);cur=P[-1]
        elif v=='closePath':
            if cur!=deb:L(cur,deb)
            n.closePath()
    q.simplify(fix_winding=True);return q
def nettoie(p,mini=6):
    'retire les miettes laissees par les operations'
    r=Path();r.fillType=p.fillType
    for c in p.contours:
        if abs(c.area)>mini:
            rejoue(c,r.getPen(),lambda a:a)
    return r
def svg(p,nom,W=1000,dest='sortie',dec=1):
    p=Path(p);p.convertConicsToQuads();p.simplify(fix_winding=True)
    x0,y0,x1,y1=p.bounds;s=W/(x1-x0);H=(y1-y0)*s
    p=nettoie(T(p,s,0,0,s,-x0*s,-y0*s),4)
    o=[];cur=(0,0)
    r=lambda v:round(v,dec)
    def f(v):
        t=f'{r(v):.{dec}f}'.rstrip('0').rstrip('.') if dec else str(int(round(v)));t='0' if t in('-0','') else t
        return t.replace('0.','.',1) if t.startswith(('0.','-0.')) else t
    def e(c,pts):
        nonlocal cur
        s=''
        for q in pts:
            for a,b in((q[0],cur[0]),(q[1],cur[1])):
                t=f(a-b);s+=(t if (not s or t[0]=='-') else ' '+t)
        o.append(c+s);cur=pts[-1]
    R=lambda q:(r(q[0]),r(q[1]))
    for v,P in p.segments:
        P=[R(q) for q in P]
        if v=='moveTo':
            cur=(0,0);s='M'+f(P[0][0])+(' ' if P[0][1]>=0 else '')+f(P[0][1]);o.append(s);cur=deb=P[0]
        elif v=='lineTo':
            if P[0]!=cur:e('l',P)
        elif v=='qCurveTo':
            off=P[:-1];fin=P[-1]
            for i,c in enumerate(off):
                z=fin if i==len(off)-1 else R(((c[0]+off[i+1][0])/2,(c[1]+off[i+1][1])/2));e('q',[c,z])
        elif v=='curveTo':e('c',P)
        elif v=='closePath':o.append('z');cur=deb
    H=math.ceil(H*10)/10
    d=f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H:g}" viewBox="0 0 {W} {H:g}"><path fill="#fff" d="{"".join(o)}"/></svg>\n'
    import os;os.makedirs(dest,exist_ok=True);open(f'{dest}/{nom}.svg','w').write(d)
    aire=abs(p.area)/(W*H)
    print(f'{nom:11} {len(d)/1024:5.1f} Ko  ratio {W/H:.2f}  encre {aire:.0%} du cadre  {abs(p.area)/W/1000:.3f}')

def cubiques(p,m,pas=40):
    'deformation reguliere : chaque morceau devient une cubique dont les tangentes suivent la deformation'
    q=Path();n=q.getPen();e=.05
    def seg(B,dB,L):
        k=max(1,math.ceil(L/pas))
        for i in range(k):
            t0,t1=i/k,(i+1)/k;h=t1-t0;r=[]
            for t,s in((t0,1),(t1,-1)):
                P=B(t);D=dB(t);l=math.hypot(*D) or 1;u=(D[0]/l*e,D[1]/l*e)
                a=m((P[0]-u[0],P[1]-u[1]));b=m((P[0]+u[0],P[1]+u[1]));M=m(P);g=l/(2*e)*h/3*s
                r.append((M,(M[0]+(b[0]-a[0])*g,M[1]+(b[1]-a[1])*g)))
            n.curveTo(r[0][1],r[1][1],r[1][0])
    d=lambda a,b:math.hypot(b[0]-a[0],b[1]-a[1])
    def L(a,b):
        if d(a,b)>.01:seg(lambda t:(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t),lambda t:(b[0]-a[0],b[1]-a[1]),d(a,b))
    def Q(a,c,b):seg(lambda t:tuple((1-t)**2*a[k]+2*t*(1-t)*c[k]+t*t*b[k] for k in(0,1)),lambda t:tuple(2*(1-t)*(c[k]-a[k])+2*t*(b[k]-c[k]) for k in(0,1)),d(a,c)+d(c,b))
    for v,P in p.segments:
        if v=='moveTo':cur=deb=P[0];n.moveTo(m(cur))
        elif v=='lineTo':L(cur,P[0]);cur=P[0]
        elif v=='qCurveTo':
            off=list(P[:-1])
            for i,c in enumerate(off):
                f=P[-1] if i==len(off)-1 else ((c[0]+off[i+1][0])/2,(c[1]+off[i+1][1])/2)
                Q(cur,c,f);cur=f
        elif v=='closePath':
            L(cur,deb);n.closePath()
    return q
