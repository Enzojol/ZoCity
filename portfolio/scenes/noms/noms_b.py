import sys
from noms import *
from noms import coin,chemin,hivezo as _h

bez_=lambda pts,n=0:pts
def courbe(pts):
    'contour ferme en cubiques vraies'
    q=Path();n=q.getPen();n.moveTo(pts[0])
    for i in range(1,len(pts),3):n.curveTo(*pts[i:i+3])
    n.closePath();return q
def flamme(x,y,h):
    return courbe([(x,y),(x-.42*h,y-.1*h),(x-.3*h,y-.5*h),(x-.02*h,y-h),(x+.02*h,y-.72*h),(x+.2*h,y-.7*h),(x+.16*h,y-.45*h),(x+.42*h,y-.3*h),(x+.3*h,y),(x,y)])
# ---------- Gymzo : des membres, pas des futs ----------
class Membre:
    def __init__(s,pts,base,bosses):
        s.p=bez(pts,14);N=len(s.p);L=[0]
        for a,b in zip(s.p,s.p[1:]):L.append(L[-1]+math.hypot(b[0]-a[0],b[1]-a[1]))
        s.L=L;s.N=N;s.w=lambda t:base+sum(a*math.exp(-((t-c)/r)**2) for c,r,a in bosses)
    def pos(s,t):
        l=max(0,min(1,t))*s.L[-1];i=0
        while i<s.N-2 and s.L[i+1]<l:i+=1
        a,b=s.p[i],s.p[i+1];k=(l-s.L[i])/(s.L[i+1]-s.L[i]);x,y=a[0]+(b[0]-a[0])*k,a[1]+(b[1]-a[1])*k
        c,d=s.p[max(i-1,0)],s.p[min(i+2,s.N-1)];h=math.hypot(d[0]-c[0],d[1]-c[1]);return x,y,(d[0]-c[0])/h,(d[1]-c[1])/h
    def P(s,t,u,av=0):
        x,y,tx,ty=s.pos(t);w=s.w(t)/2*u;return (x-ty*w+tx*av,y+tx*w+ty*av)
    def forme(s):
        n=30;return fuseau([s.pos(i/n)[:2] for i in range(n+1)],s.w)
    def facettes(s,t0,t1,n=5,f=7,dec=0):
        'peau en triangles, comme un modele 3D : deux bords et une arete centrale decalee d un demi-rang'
        E=lambda i:t0+(t1-t0)*i/n;g=[s.P(E(i),-1.08) for i in range(n+1)];d=[s.P(E(i),1.08) for i in range(n+1)]
        c=[s.P(E(i+.5),.0+(.16 if i%2 else -.16)) for i in range(n)];l=[]
        for i in range(n):l+=[(g[i],c[i]),(c[i],g[i+1]),(d[i],c[i]),(c[i],d[i+1])]
        for i in range(n-1):l.append((c[i],c[i+1]))
        l+=[(g[0],d[0]),(g[-1],d[-1])]
        return union(*[trait(poly([a,b],False),f,'round') for a,b in l])
def gymzo():
    H=430;out=[];x=0;g=12;boite=lambda p,x,w:inter(p,rect(x,0,x+w,H));e=66
    # G
    w=214;q=x+w-34;a=Membre([(q,142),(q,60),(q-20,32),(x+w/2,32),(x+66,32),(x+45,80),(x+45,215),(x+45,350),(x+66,H-32),(x+w/2,H-32),(q-20,H-32),(q,H-60),(q,H-150)],62,[(.485,.21,38)])
    out.append(moins(boite(union(a.forme(),rect(x+w*.52,222,x+w-3,222+e)),x,w),a.facettes(.35,.62,4)));x+=w+g-6
    # Y
    w=250;B=[(.38,.22,36)];b1=Membre([(x+33,-24),(x+52,70),(x+94,150),(x+w/2,266)],60,B);b2=Membre([(x+w-33,-24),(x+w-52,70),(x+w-94,150),(x+w/2,266)],60,B)
    j=Membre([(x+w/2,214),(x+w/2,290),(x+w/2,360),(x+w/2,H+10)],60,[(.46,.22,38)])
    out.append(moins(boite(union(b1.forme(),b2.forme(),j.forme()),x-8,w+16),b2.facettes(.09,.70,3)));x+=w+g-19
    # M
    w=296;J=[(.27,.17,28),(.74,.12,30)];l=Membre([(x+40,-10),(x+40,130),(x+40,290),(x+40,H+10)],56,J);r=Membre([(x+w-40,-10),(x+w-40,130),(x+w-40,290),(x+w-40,H+10)],56,J)
    v=poly([(x+20,0),(x+88,0),(x+w/2,206),(x+w-88,0),(x+w-20,0),(x+w/2+22,328),(x+w/2-22,328)])
    out.append(moins(boite(union(l.forme(),r.forme(),v),x-6,w+12),l.facettes(.50,.98,3)));x+=w+g
    # Z
    w=204;d=Membre([(x+w-36,20),(x+w-62,140),(x+72,290),(x+36,H-20)],62,[(.5,.22,42)])
    out.append(moins(boite(union(rect(x+2,0,x+w-2,e),rect(x,H-e,x+w,H),d.forme()),x,w),d.facettes(.23,.77,4)));x+=w+g-2
    # O
    w=222;c=x+w/2;o=lambda s_:Membre([(c,32),(c+(w/2-60)*s_,32),(c+(w/2-46)*s_,80),(c+(w/2-46)*s_,215),(c+(w/2-46)*s_,350),(c+(w/2-60)*s_,H-32),(c,H-32)],60,[(.5,.25,40)])
    g2=o(1);T_=[i/26 for i in range(1,26)]
    def tour(u,y0):
        d=[g2.P(t,u) for t in T_];return doux([(c,y0)]+d+[(c,H-y0)]+[(2*c-X,Y) for X,Y in d[::-1]])
    u=1 if g2.P(.5,1)[0]>g2.P(.5,-1)[0] else -1
    out.append(moins(tour(u,1.5),tour(-u,62),g2.facettes(.27,.73,4)))
    return union(*out)

# ---------- Nox Sereo : onciale a la plume, lune en guise de o ----------
def nox():
    f=fonte('UncialAntiqua-Regular');c=292
    N=gras(glyphe(f,'N')[0],10)
    B=rect(0,0,c,c,8);pts=[]
    for k in range(13):
        u=17+k*(c-34)/12;pts+=[ell(u,15,4.6),ell(u,c-15,4.6)]
        if 0<k<12:pts+=[ell(15,u,4.6),ell(c-15,u,4.6)]
    B=moins(B,trait(rect(30,30,c-30,c-30,2),5),*pts,cadre(N,50,58,242,240))
    # lune
    R=112;x,y=c+14+R,240-R+8;m=lambda a:(x+a[0]*R/100,y+a[1]*R/100)
    creux=courbe(bez_([m(a) for a in [(36,-80),(6,-66),(-8,-42),(-5,-22),(-4,-14),(16,0),(22,9),(24,15),(12,17),(7,18),(12,24),(15,30),(8,34),(2,40),(12,48),(17,56),(24,66),(32,74),(42,79),(74,60),(88,30),(88,0),(88,-34),(70,-66),(36,-80)]],8))
    oeil=trait(doux([m(a) for a in[(-74,-10),(-64,6),(-48,10),(-32,4),(-24,-8)]],False),12,'round','round')
    luna=moins(ell(x,y,R),creux,oeil)
    # x, dont la jambe part en paraphe
    # x : le plein et sa queue sont un seul trait de plume, le delie est droit
    a,h,d=x+R+6,y-R+6,240;cc=a+232
    jambe=bez([(a,h+24),(a+22,h+2),(a+58,h-6),(a+82,h+38),(a+104,h+80),(a+128,h+126),(a+152,h+170),(a+180,h+222),(a+212,d+18),(a+262,d+18),(a+336,d+18),(a+352,d-44),(1000-4,d-44)],16)
    S_=lambda u,v,t:max(0,min(1,(t-u)/(v-u)))**2*(3-2*max(0,min(1,(t-u)/(v-u))))
    par=fuseau(jambe,lambda t:12+44*S_(0,.24,t)-34*S_(.40,.62,t)+9*math.exp(-((t-.74)/.09)**2)-13*S_(.80,1,t))
    p0,p1=(a+192,h+11),(a+36,d-11);emp=lambda x0,x1,y0,s_:poly([(x0,y0),(x1,y0),(x1,y0+s_*9),((x0+x1)/2+15,y0+s_*17),((x0+x1)/2-15,y0+s_*17),(x0,y0+s_*9)])
    X=union(trait(poly([p0,p1],False),19),emp(a+154,a+228,h,1),emp(a,a+74,d,-1))
    par=union(par,etoile(904,84,50,18),etoile(842,158,19,7),etoile(972,146,15,6))
    TR=fonte('UncialAntiqua-Regular')['head'].unitsPerEm*.052
    S=union(*[gras(g,18) for g in texte(f,'Sereo',TR)])
    k=1000/(S.bounds[2]-S.bounds[0])
    return union(B,luna,X,par,T(S,k,0,0,k,-S.bounds[0]*k,c+16-S.bounds[1]*k))

# ---------- Quizzo : deux rubans, un i a ampoule ----------
def quizzo():
    W=128;H=620;h=W/2
    raye=lambda c:moins(trait(c,W,join='round'),trait(c,20,join='round'))
    out=[];R=H/2+30;cx=R;cy=H/2;w=132
    an=moins(ell(cx,cy,R),ell(cx,cy,R-w));t=math.radians(47)
    q=rot(rect(cx+R*.40,cy-47,cx+R*1.27,cy+47,45),47,cx,cy);an=moins(an,gras(q,26));amp=[]
    for k in range(2,17):
        a=k*2*math.pi/18+t;amp.append(ell(cx+(R-w/2)*math.cos(a),cy+(R-w/2)*math.sin(a),25))
    for u in(.58,.82,1.06):amp.append(ell(cx+R*u*math.cos(t),cy+R*u*math.sin(t),22))
    out.append(moins(union(an,q),*amp));x=2*R+34;l=268
    def arc(x,u):
        r=l/2-h;k=.5523*r;a,b=x+h,x+l-h
        if u:return chemin((a,0),(a,H-h-r),((a,H-h-r+k),(a+r-k,H-h),(a+r,H-h)),((a+r+k,H-h),(b,H-h-r+k),(b,H-h-r)),(b,0))
        p=chemin((a,h+r),((a,h+r-k),(a+r-k,h),(a+r,h)),((a+r+k,h),(b,h+r-k),(b,h+r)),(b,H-h-r),((b,H-h-r+k),(a+r+k,H-h),(a+r,H-h)),((a+r-k,H-h),(a,H-h-r+k),(a,H-h-r)),(a,h+r))
        q=Path();n=q.getPen();rejoue2(p,n);return q
    def rejoue2(p,n):
        for v,P in p.segments:
            if v=='moveTo':n.moveTo(P[0])
            elif v=='lineTo':n.lineTo(P[0])
            elif v=='curveTo':n.curveTo(*P)
        n.closePath()
    out.append(raye(arc(x,1)));x+=l+30
    i=x+h+4;out+=[raye(chemin((i,186),(i,H))),moins(ell(i,76,78),ell(i,76,31))];x+=W+38
    for _ in(0,1):
        z=262;out.append(raye(chemin((x,h),(x+z-h-6,h),(x+h+6,H-h),(x+z,H-h))));x+=z+22
    out.append(raye(arc(x+4,0)));return union(*out)

# ---------- Canstack ----------
def canettes(plein=False):
    f=fonte('Rubik',wght=900);w=190;h=262;ry=20
    def boite(ch,x,y,a=0):
        c=x+w/2;n=17;q=Path();p=q.getPen()
        p.moveTo((x+n,y+ry));p.curveTo((x+n,y+ry*2.1),(x+w-n,y+ry*2.1),(x+w-n,y+ry))
        p.curveTo((x+w-n+3,y+ry+16),(x+w,y+ry+22),(x+w,y+ry+44));p.lineTo((x+w,y+h-42));p.curveTo((x+w,y+h-22),(x+w-5,y+h-16),(x+w-n-2,y+h-6))
        p.curveTo((x+w-n-12,y+h+8),(x+n+12,y+h+8),(x+n+2,y+h-6));p.curveTo((x+5,y+h-16),(x,y+h-22),(x,y+h-42));p.lineTo((x,y+ry+44));p.curveTo((x,y+ry+22),(x+n-3,y+ry+16),(x+n,y+ry));p.closePath()
        if plein:return rot(union(q,ell(c,y+ry-8,w/2-n,ry-3)),a,x+w,y+h)
        couv=union(moins(ell(c,y+ry-8,w/2-n,ry-3),ell(c,y+ry-8,w/2-n-13,ry-10)),ell(c,y+ry-9,24,6))
        g=cadre(glyphe(f,ch)[0],-100,y+72,100,y+h-34)
        g=cubiques(g,lambda P:(c+(w/2-3)*math.sin(P[0]/100*1.02),P[1]+15*math.cos(P[0]/80)))
        return rot(union(moins(q,g),couv),a,x+w,y+h)
    s=w+12.5
    return union(*[boite(ch,i*s,h+2) for i,ch in enumerate('STACK')],*[boite(ch,(i+1)*s,0,(0,0,11)[i]) for i,ch in enumerate('CAN')])
def canettes_pleines():
    'etiquette claire, lettre pleine : le mot garde sa couleur quel que soit le decor'
    f=fonte('Rubik',wght=900);w=190;h=262;ry=20
    F=canettes(True)
    def boite(ch,x,y,a=0):
        c=x+w/2;n=17
        S=lambda k:rot(union(k),0)
        g=cadre(glyphe(f,ch)[0],-100,y+76,100,y+h-36);arc=lambda P:(c+(w/2-13)*math.sin(P[0]/100*1.02),P[1]+15*math.cos(P[0]/80))
        g=cubiques(g,arc)
        haut=y+64;bas=y+h-24
        ban=cubiques(rect(-150,haut,150,bas),lambda P:(c+P[0]*.62,P[1]+15*math.cos(min(1,abs(P[0]/150))*1.25)))
        return ban,g,a,(x+w,y+h)
    s=w+12.5;corps=canettes();r=F
    lid=lambda x,y,a:rot(moins(union(rect(x,y-20,x+w,y+h+30)),Path()),a,x+w,y+h)
    out=[]
    L=[(ch,i*s,h+2,0) for i,ch in enumerate('STACK')]+[(ch,(i+1)*s,0,(0,0,11)[i]) for i,ch in enumerate('CAN')]
    for ch,x,y,a in L:
        ban,g,_,_=boite(ch,x,y);c=x+w/2;n=17;q=canette_corps(x,y,w,h,ry,n)
        couv=union(moins(ell(c,y+ry-8,w/2-n,ry-3),ell(c,y+ry-8,w/2-n-13,ry-10)),ell(c,y+ry-9,24,6))
        q=moins(q,inter(ban,maigre(q,18)))
        out.append(rot(union(q,g,couv),a,x+w,y+h))
    return union(*out)
def canette_corps(x,y,w,h,ry,n):
    q=Path();p=q.getPen()
    p.moveTo((x+n,y+ry));p.curveTo((x+n,y+ry*2.1),(x+w-n,y+ry*2.1),(x+w-n,y+ry))
    p.curveTo((x+w-n+3,y+ry+16),(x+w,y+ry+22),(x+w,y+ry+44));p.lineTo((x+w,y+h-42));p.curveTo((x+w,y+h-22),(x+w-5,y+h-16),(x+w-n-2,y+h-6))
    p.curveTo((x+w-n-12,y+h+8),(x+n+12,y+h+8),(x+n+2,y+h-6));p.curveTo((x+5,y+h-16),(x,y+h-22),(x,y+h-42));p.lineTo((x,y+ry+44));p.curveTo((x,y+ry+22),(x+n-3,y+ry+16),(x+n,y+ry));p.closePath();return q
canstack=canettes_pleines

# ---------- Skills : quatre cartouches, les deux l sont des broches ----------
def skills():
    def corps(y0,y1):
        q=Path();p=q.getPen();a,b=150,850
        p.moveTo((a+18,y0));p.lineTo((b-18,y0));p.curveTo((b-6,y0),(b,y0+8),(b,y0+20));p.lineTo((b,y0+34));p.curveTo((b,y0+52),(b+12,y0+62),(b+30,y0+62))
        p.lineTo((972,y0+62));p.curveTo((990,y0+62),(1000,y0+72),(1000,y0+90));p.lineTo((1000,y1));p.lineTo((0,y1));p.lineTo((0,y0+90));p.curveTo((0,y0+72),(10,y0+62),(28,y0+62))
        p.lineTo((a-30,y0+62));p.curveTo((a-12,y0+62),(a,y0+52),(a,y0+34));p.lineTo((a,y0+20));p.curveTo((a,y0+8),(a+6,y0),(a+18,y0));p.closePath();return q
    pas=27;f=13;y=3*pas;bas=468
    av=union(corps(y,bas-20),rect(0,bas-60,1000,bas,18),rect(166,bas-20,810,bas+84,14))
    crans=[rect(500+k*27-6,y+22,500+k*27+6,y+62,5) for k in range(-10,11)]
    F=fonte('RussoOne-Regular');yb=bas-38;t=y+108;xh=(yb-t)*.79
    G={ch:glyphe(F,ch)[0] for ch in 'Skis'}
    st=64;pc=86;xs=[54,262];L=[cadre(G['S'],50,t,232,yb),cadre(G['k'],254,t,438,yb)]
    xi=456;L.append(union(rect(xi,yb-xh+4,xi+st,yb),rect(xi,t,xi+st,t+40)))
    broche=[]
    for k in(0,1):
        X=xi+pc*(k+1);c=X+st/2;L.append(union(rect(X,t,X+st,bas+2),poly([(X,bas),(X+st,bas),(c+20,bas+16),(c-20,bas+16)]),rect(c-20,bas+10,c+20,bas+66,8)))
    c0=xi+pc+st/2
    broche=[rect(c0+k*pc-20,bas+16,c0+k*pc+20,bas+66,8) for k in(-4,-3,-2,-1,2)]
    x=xi+3*pc-2;L.append(cadre(G['s'],x,yb-xh,950,yb))
    r=moins(av,*crans,*L,*broche)
    tr=[];dev=corps(y,bas)
    for k in(1,2,3):
        c=T(corps(0,300),1-.03*k,0,0,1,500*.03*k,y-k*pas);tr.append(moins(c,gras(dev,2*f)));dev=union(dev,c)
    return union(r,*[inter(z,rect(0,-5,1000,y+100)) for z in tr])

def hivezo():
    L=place(texte(fonte('NewRocker-Regular'),'Hivezo',-26),1000,360)
    H,i,v,e,z,o=L
    # porte : le bas du H devient une arche fermee par une herse
    a,b,c,d=H.bounds
    H=T(H,1,0,0,1.22,0,-b*1.22-10);a,b,c,d=H.bounds
    m=(a+c)/2-2;ha=b+(d-b)*.60;bas=d-44;l=62
    plein=rect(m-l-10,b+(d-b)*.5,m+l+14,bas)
    arche=courbe(bez_([(m-l,bas+30),(m-l,bas-10),(m-l,ha+70),(m-l,ha+64),(m-l,ha+30),(m-20,ha+4),(m,ha-14),(m+20,ha+4),(m+l,ha+30),(m+l,ha+64),(m+l,ha+70),(m+l,bas-10),(m+l,bas+30)],8))
    barres=[]
    for k in(-1,0,1):
        x=m+k*31;barres.append(poly([(x-7,ha-30),(x+7,ha-30),(x+7,bas-26),(x,bas-2),(x-7,bas-26)]))
    barres+=[rect(m-l,ha+44,m+l,ha+55),rect(m-l,ha+88,m+l,ha+99)]
    H=union(moins(union(H,plein),arche),inter(union(*barres),arche))
    # torche : le point du i brule
    ia,ib,ic,id_=i.bounds
    i=inter(i,rect(ia-5,ib+92,ic+5,id_+5));cx=(ia+ic)/2+4
    feu=courbe(bez_([(cx-4,ib+88),(cx-62,ib+70),(cx-44,ib+6),(cx-6,ib-62),(cx-8,ib-26),(cx+8,ib-16),(cx+16,ib-2),(cx+22,ib-14),(cx+22,ib-22),(cx+20,ib-32),(cx+50,ib+6),(cx+56,ib+68),(cx-4,ib+88)],10))
    coeur=courbe(bez_([(cx-2,ib+76),(cx-24,ib+64),(cx-14,ib+38),(cx,ib+18),(cx+2,ib+36),(cx+24,ib+48),(cx-2,ib+76)],8))
    i=union(i,moins(feu,coeur))
    # la barre basse du z se prolonge en queue de dragon : un seul contour
    z=moins(z,rect(772,277,840,345))
    p=bez([(742,305),(772,305),(792,303),(808,314),(840,336),(836,404),(752,411),(640,420),(590,352),(436,392)],24)
    lar=lambda t:52-43*max(0,(t-.12)/.88)**.85-7*math.exp(-(t/.025)**2)
    q=fuseau(p,lar);D=[0]
    for u,v_ in zip(p,p[1:]):D.append(D[-1]+math.hypot(v_[0]-u[0],v_[1]-u[1]))
    def au(l):
        i=min(range(len(p)),key=lambda i:abs(D[i]-l));A,B=p[max(i-2,0)],p[min(i+2,len(p)-1)];n=math.hypot(B[0]-A[0],B[1]-A[1]);return p[i],((B[0]-A[0])/n,(B[1]-A[1])/n),lar(i/(len(p)-1))/2
    ep=[]
    for k in range(6):
        l=120+k*43;g=33-3.1*k;b=17-1.5*k;c=[]
        for m_,ec in((-1,-5),(0,g),(1,-5)):
            (x,y),(tx,ty),w=au(l+(b*m_ if m_ else 0));sh=.95*g if not m_ else 0
            c.append((x+ty*(w+ec)+tx*sh,y-tx*(w+ec)+ty*sh))
        (x,y),(tx,ty),w=au(l);m2=lambda A,B,f:((A[0]+B[0])/2+(x-(A[0]+B[0])/2)*f,(A[1]+B[1])/2+(y-(A[1]+B[1])/2)*f)
        e_=Path();n=e_.getPen();n.moveTo(c[0]);n.qCurveTo(m2(c[0],c[1],.28),c[1]);n.qCurveTo(m2(c[2],c[1],.34),c[2]);n.closePath();ep.append(e_)
    (fx,fy),(tx,ty),_=au(D[-1]);F=lambda a,b:(fx+tx*a-ty*b,fy+ty*a+tx*b)
    d=Path();n=d.getPen();n.moveTo(F(78,0));n.qCurveTo(F(18,-12),F(-26,-40));n.qCurveTo(F(-8,-14),F(-10,0));n.qCurveTo(F(-8,14),F(-26,40));n.qCurveTo(F(18,12),F(78,0));n.closePath()
    q=union(q,*ep,d)
    # oeil dans le o
    oa,ob,oc,od=o.bounds;x=(oa+oc)/2+2;y=(ob+od)/2+2
    plein=union(o,rect(x-46,y-82,x+46,y+66))
    blanc=courbe(bez_([(x,y-72),(x+58,y-34),(x+58,y+34),(x,y+72),(x-58,y+34),(x-58,y-34),(x,y-72)],10))
    pup=courbe(bez_([(x,y-50),(x+19,y-16),(x+19,y+16),(x,y+50),(x-19,y+16),(x-19,y-16),(x,y-50)],8))
    o=union(moins(plein,blanc),pup)
    return union(moins(union(H,i,v,e,o),gras(q,20)),z,q)

def zocity():
    d=(48,-32);x=0;blocs=[]
    for F,w,h in tours():
        C=F(w,h);C=[C] if isinstance(C[0][0],(int,float)) else list(C)
        blocs.append([[(a+x,b) for a,b in c] for c in C]);x+=w+d[0]+16
    r=Path()
    for B in reversed(blocs):
        face=poly(B[0])
        for t in B[1:]:face=moins(face,poly(t))
        sens=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(B[0],B[0][1:]+B[0][:1]))
        murs=[];toits=[];tout=[face]
        for j,c in enumerate(B):
            s=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(c,c[1:]+c[:1]));sg=1 if s>0 else -1
            if j:sg=-sg
            for a,b in zip(c,c[1:]+c[:1]):
                vx,vy=b[0]-a[0],b[1]-a[1];nx,ny=vy*sg,-vx*sg
                if nx*d[0]+ny*d[1]<=1e-6:continue
                q=poly([a,b,(b[0]+d[0],b[1]+d[1]),(a[0]+d[0],a[1]+d[1])]);tout.append(q)
                L=math.hypot(vx,vy)
                if abs(vy)>abs(vx)*.8:
                    n=max(1,int(L/38));f=[]
                    if L>52:
                        A,Z=(a,b)
                        for k in range(n):
                            for u0,u1 in((.40,.80),):
                                t0,t1=(k+.26)/n,(k+.74)/n
                                P=lambda t,u:(A[0]+vx*t+d[0]*u,A[1]+vy*t+d[1]*u);f.append(poly([P(t0,u0),P(t0,u1),P(t1,u1),P(t1,u0)]))
                    garde=gras(face,20);f=[w_ for w_ in f if inter(w_,garde).area<1]
                    murs.append(moins(q,*f) if f else q)
                else:toits.append(moins(q,maigre(q,9)))
        corps=union(*tout);cote=union(*murs,*toits)
        r=union(moins(r,gras(corps,18)),moins(cote,gras(face,20)),face)
    # rue
    X=r.bounds[2];rue=poly([(-4,16),(X,16),(X,58),(-4,58)])
    k=0;tir=[]
    while 18+k*62+34<X-8:tir.append(rect(18+k*62,34,18+k*62+34,41));k+=1
    # antenne
    ax=blocs[3][0][0][0]+66/2+d[0]/2;ay=-440+d[1]/2
    return union(r,moins(rue,*tir),poly([(ax-6,ay+2),(ax+6,ay+2),(ax+2.5,ay-66),(ax-2.5,ay-66)]),rect(ax-13,ay-38,ax+13,ay-33))
