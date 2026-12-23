import sys,math,random
from kit import *
def ruban(hv,bs):
    A=doux(hv,False);B=doux(bs[::-1],False);q=Path();pen=q.getPen()
    S=list(A.segments);pen.moveTo(S[0][1][0]);[pen.qCurveTo(*p) for v,p in S[1:] if v=='qCurveTo']
    S=list(B.segments);pen.lineTo(S[0][1][0]);[pen.qCurveTo(*p) for v,p in S[1:] if v=='qCurveTo'];pen.closePath();return q
def place(L,W=1000,H=None):
    x0,y0,x1,y1=union(*L).bounds;k=W/(x1-x0);v=(H/(y1-y0)) if H else k
    return [T(g,k,0,0,v,-x0*k,-y0*v) for g in L]

def flamme(x,y,h):
    a=bez([(x,y),(x-.42*h,y-.1*h),(x-.3*h,y-.5*h),(x-.02*h,y-h),(x+.02*h,y-.72*h),(x+.2*h,y-.7*h),(x+.16*h,y-.45*h),(x+.42*h,y-.3*h),(x+.3*h,y),(x,y)],8)
    return poly(a)
def hivezo():
    L=place(texte(fonte('NewRocker-Regular'),'Hivezo',-26),1000,360)
    H,i,v,e,z,o=L
    # porte : le bas du H devient une arche fermee par une herse
    a,b,c,d=H.bounds
    H=T(H,1,0,0,1.22,0,-b*1.22-10);a,b,c,d=H.bounds
    m=(a+c)/2-2;ha=b+(d-b)*.60;bas=d-44;l=62
    plein=rect(m-l-10,b+(d-b)*.5,m+l+14,bas)
    arche=poly(bez([(m-l,bas+30),(m-l,bas-10),(m-l,ha+70),(m-l,ha+64),(m-l,ha+30),(m-20,ha+4),(m,ha-14),(m+20,ha+4),(m+l,ha+30),(m+l,ha+64),(m+l,ha+70),(m+l,bas-10),(m+l,bas+30)],8))
    barres=[]
    for k in(-1,0,1):
        x=m+k*31;barres.append(poly([(x-7,ha-30),(x+7,ha-30),(x+7,bas-26),(x,bas-2),(x-7,bas-26)]))
    barres+=[rect(m-l,ha+44,m+l,ha+55),rect(m-l,ha+88,m+l,ha+99)]
    H=union(moins(union(H,plein),arche),inter(union(*barres),arche))
    # torche : le point du i brule
    ia,ib,ic,id_=i.bounds
    i=inter(i,rect(ia-5,ib+92,ic+5,id_+5));cx=(ia+ic)/2+4
    feu=poly(bez([(cx-4,ib+88),(cx-62,ib+70),(cx-44,ib+6),(cx-6,ib-62),(cx-8,ib-26),(cx+8,ib-16),(cx+16,ib-2),(cx+22,ib-14),(cx+22,ib-22),(cx+20,ib-32),(cx+50,ib+6),(cx+56,ib+68),(cx-4,ib+88)],10))
    coeur=poly(bez([(cx-2,ib+76),(cx-24,ib+64),(cx-14,ib+38),(cx,ib+18),(cx+2,ib+36),(cx+24,ib+48),(cx-2,ib+76)],8))
    i=union(i,moins(feu,coeur))
    # queue de dragon tiree du z
    za,zb,zc,zd=z.bounds
    p=bez([(zc-26,zd-22),(zc+30,zd+26),(zc+0,zd+92),(zc-120,zd+84),(zc-250,zd+76),(zc-300,zd+22),(zc-400,zd+66)],22)
    q=fuseau(p,lambda t:46*(1-t)**.8+9)
    fx,fy=p[-1];q=union(q,poly([(fx+26,fy-34),(fx-62,fy+30),(fx+34,fy+38),(fx+14,fy+4)]))
    ep=[]
    for k in(9,14,19,24,29,34):
        x,y=p[k];x2,y2=p[k+1];l_=math.hypot(x2-x,y2-y);tx,ty=(x2-x)/l_,(y2-y)/l_;nx,ny=-ty,tx
        if k<12 or True:
            t=k/(len(p)-1);w=(46*(1-t)**.8+9)/2;g=30-18*t
            s_=-1
            ep.append(poly([(x+nx*s_*(w-4)-tx*g*.6,y+ny*s_*(w-4)-ty*g*.6),(x+nx*s_*(w+g)+tx*g*.5,y+ny*s_*(w+g)+ty*g*.5),(x+nx*s_*(w-4)+tx*g*.6,y+ny*s_*(w-4)+ty*g*.6)]))
    q=union(q,*ep)
    # oeil dans le o
    oa,ob,oc,od=o.bounds;x=(oa+oc)/2+2;y=(ob+od)/2+2
    plein=union(o,rect(x-46,y-82,x+46,y+66))
    blanc=poly(bez([(x,y-72),(x+58,y-34),(x+58,y+34),(x,y+72),(x-58,y+34),(x-58,y-34),(x,y-72)],10))
    pup=poly(bez([(x,y-50),(x+19,y-16),(x+19,y+16),(x,y+50),(x-19,y+16),(x-19,y-16),(x,y-50)],8))
    o=union(moins(plein,blanc),pup)
    r=union(H,i,v,e,z,o)
    return union(moins(r,moins(gras(q,13),z)),q)

def etoile(x,y,R,r,n=8,a0=0):
    return poly([(x+(R if k%2==0 else r)*math.sin(math.pi*k/n+a0),y-(R if k%2==0 else r)*math.cos(math.pi*k/n+a0)) for k in range(2*n)])
def tours():
    'lettres a pans coupes, une hauteur par immeuble'
    e=54;c=20
    def Z(w,h):return [(0,-h),(w,-h),(w,-h+e*1.15),(e*1.12,-e),(w,-e),(w,0),(0,0),(0,-e*1.15),(w-e*1.12,-h+e),(0,-h+e)]
    def O(w,h):return [(c,-h),(w-c,-h),(w,-h+c),(w,-c),(w-c,0),(c,0),(0,-c),(0,-h+c)],[(e,-h+e),(e,-e),(w-e,-e),(w-e,-h+e)]
    def C(w,h):return [(c,-h),(w-c,-h),(w,-h+c),(w,-h+118),(w-e,-h+118),(w-e,-h+e),(e,-h+e),(e,-e),(w-e,-e),(w-e,-118),(w,-118),(w,-c),(w-c,0),(c,0),(0,-c),(0,-h+c)]
    def I(w,h):return [(0,-h),(w,-h),(w,0),(0,0)]
    def Tt(w,h):m=(w-e)/2;return [(0,-h),(w,-h),(w,-h+e),(w-m,-h+e),(w-m,0),(m,0),(m,-h+e),(0,-h+e)]
    def Y(w,h):m=(w-e)/2;k=h*.46;return [(0,-h),(e,-h),(w/2,-k-44),(w-e,-h),(w,-h),(w-m,-k),(w-m,0),(m,0),(m,-k)]
    return [(Z,150,330),(O,140,232),(C,144,360),(I,66,440),(Tt,140,286),(Y,168,350)]
def chemin(*seg):
    q=Path();n=q.getPen();n.moveTo(seg[0])
    for s in seg[1:]:
        if isinstance(s[0],tuple):n.curveTo(*s)
        else:n.lineTo(s)
    n.endPath();return q
def coin(pts,r):
    'ligne brisee aux angles arrondis'
    q=Path();n=q.getPen();n.moveTo(pts[0])
    for a,b,c in zip(pts,pts[1:],pts[2:]):
        u=lambda P,Q,k:(P[0]+(Q[0]-P[0])*k/math.hypot(Q[0]-P[0],Q[1]-P[1]),P[1]+(Q[1]-P[1])*k/math.hypot(Q[0]-P[0],Q[1]-P[1]))
        n.lineTo(u(b,a,r));n.curveTo(u(b,a,r*.45),u(b,c,r*.45),u(b,c,r))
    n.lineTo(pts[-1]);n.endPath();return q
def photozo():
    A=fonte('AbrilFatface-Regular')
    Ph=gras(union(*place(texte(A,'Photo',-24),655,262)),5)
    Z=gras(union(*place(texte(A,'Zo',-20),322,262)),4)
    X0,Y0,X1,Y1=0,0,392,366
    def dent(x0,y0,x1,y1,n,m,p):
        P=[]
        for i in range(n):P+=[(x0+(x1-x0)*(i+.0)/n,y0),(x0+(x1-x0)*(i+.5)/n,y0-p)]
        for i in range(m):P+=[(x1,y0+(y1-y0)*i/m),(x1+p,y0+(y1-y0)*(i+.5)/m)]
        for i in range(n):P+=[(x1-(x1-x0)*i/n,y1),(x1-(x1-x0)*(i+.5)/n,y1+p)]
        for i in range(m):P+=[(x0,y1-(y1-y0)*i/m),(x0-p,y1-(y1-y0)*(i+.5)/m)]
        return doux(P)
    D=dent(X0,Y0,X1,Y1,18,17,11);bord=moins(D,rect(X0+8,Y0+8,X1-8,Y1-8))
    im=moins(rect(X0+24,Y0+24,X1-24,Y1-24),dep(Z,36,56))
    t=70;co=union(poly([(X0-17,Y0-17),(X0+t,Y0-17),(X0-17,Y0+t)]),poly([(X1+17,Y1+17),(X1-t,Y1+17),(X1+17,Y1-t)]))
    tir=union(moins(union(bord,im),trait(co,13)),co);ent=union(D,co)
    f=lambda p:dep(rot(p,-7,195,183),652,0)
    return union(moins(dep(Ph,0,70),gras(f(ent),15)),f(tir))

if __name__=='__main__':
    import noms_b
    SOURCES={'hivezo':noms_b.hivezo,'nox-sereo':noms_b.nox,'zocity':noms_b.zocity,'quizzo':noms_b.quizzo,'photozo':photozo,'canstack':noms_b.canettes_pleines,'skills':noms_b.skills}
    for n in sys.argv[1:] or SOURCES:svg(SOURCES[n](),n)
