/* Les programmes du rendu. La salle et les dalles partagent la caméra, la lumière et la lueur du monde découvert.
   Toutes les teintes se calculent en lumière linéaire ; sortie() les ramène à l'écran. */
import { MARGE } from './cadres.js';

/* smoothstep, carré et puissance, définis pour toutes les valeurs : la norme laisse a > b et les bases négatives au choix du navigateur, et Safari n'y rend plus rien */
const outils = `float pas(float a,float b,float x){x=clamp((x-a)/(b-a),0.,1.);return x*x*(3.-2.*x);}
float car(float x){return x*x;}float pui(float x,float n){return pow(max(x,1e-6),n);}
float h1(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float ns(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*f*(f*(f*6.-15.)+10.);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y);}
vec3 lin(vec3 c){return pow(max(c,0.),vec3(2.2));}`;

/* Nombre de dalles découvertes qui éclairent la salle en même temps : toutes celles que l'écran peut montrer */
export const LUES = 5;

const tete = N => `#version 300 es
precision highp float;precision highp int;precision highp sampler2D;precision highp sampler2DArray;
#define N ${N}
#define LUES ${LUES}
const float SOL=-.57;
const vec3 VERS=normalize(vec3(-.55,.62,.56));       /* direction de la fenêtre */
uniform float t;
uniform vec3 cam;uniform vec4 obj;                   /* caméra ; obj : focale et décalage de l'image, par axe */
${outils}
`;

/* Dalles allumées : place, taille, cadrage, avancée de la couleur. Une dalle découverte se redresse : un rectangle suffit à la décrire */
const allumees = `
uniform sampler2DArray art;
uniform int allu;uniform vec4 la[LUES],lb[LUES],lc[LUES],ld[LUES]; /* centre et angle ; demi-tailles, projet, force ; cadrage ; origine et rayon de la couleur */
vec3 emission(int j,vec2 p,float flou){vec3 k=textureLod(art,vec3(lc[j].xy+vec2(p.x,-p.y)*lc[j].zw,lb[j].z),flou).rgb;
return lin(k)*lb[j].w*pas(-.05,.09,ld[j].z-length(p-ld[j].xy));}
`;

/* Lumière reçue d'une dalle allumée, comme d'une vitre éclairée des deux côtés : la somme de ses carreaux */
const lueur = (x, y) => `
vec3 lueur(vec3 P,vec3 n,int sauf){vec3 s=vec3(0);
for(int j=0;j<allu;j++){if(int(lb[j].z)==sauf)continue;vec3 T=vec3(cos(la[j].w),0,sin(la[j].w)),F=vec3(-T.z,0,T.x);float da=4.*lb[j].x*lb[j].y/float(${x * y});
 for(int a=0;a<${x};a++)for(int b=0;b<${y};b++){vec2 q=(vec2(a,b)+.5)/vec2(${x},${y})*2.-1.;q*=lb[j].xy;vec3 d=la[j].xyz+T*q.x+vec3(0,q.y,0)-P;float r=dot(d,d)+.006;d/=sqrt(r);
  float c=max(dot(n,d),0.)*(.12+.88*abs(dot(F,d)));if(c>0.)s+=emission(j,q,5.6)*c*da/(3.1416*r);}}
return s;}
`;

/* Ombre des dalles sous la fenêtre. Une dalle est une bande verticale posée sur sept points vus de dessus :
   on suit le rayon vers la lumière et on lit où il la croise. La pénombre s'élargit avec la distance, sans grain ;
   large : sa pente, nette sur le sol, plus douce sur les dalles où l'ombre se calcule aux sommets ;
   creux : ce que chaque dalle retire à la lumière ambiante, et sur quelle distance */
const ombre = (large, creux) => `
uniform vec2 op[N*7];uniform vec4 oh[N];             /* contour de chaque dalle ; hauteur, demi-hauteur, présence */
vec2 ombre(vec3 P,int sauf){float m=length(VERS.xz);vec2 l=VERS.xz/m,g=vec2(-l.y,l.x);float o=1.,c=1.;
for(int i=0;i<N;i++){if(i==sauf||oh[i].z<.01)continue;vec2 a=op[i*7]-P.xz;float wa=dot(a,g),ta=dot(a,l),A=wa,B=wa,D=1e3,M=0.,Q=.004;
 for(int j=1;j<7;j++){vec2 b=op[i*7+j]-P.xz,e=b-a;float wb=dot(b,g),tb=dot(b,l),x=wb-wa,h=clamp(-wa/(abs(x)<1e-5?1e-5:x),0.,1.),w=abs(mix(wa,wb,h)),z=mix(ta,tb,h);
  /* Une dalle pliée peut croiser le rayon deux fois : chaque pan compte pour lui-même */
  float y=P.y+z/m*VERS.y-oh[i].x,p=.007+max(z,0.)*${large},k=pas(0.,.03,z)*pas(1.7*p,p,w)*pas(-p,p,oh[i].y-y)*pas(-p,p,oh[i].y+y);
  if(k>M)M=k;Q=max(Q,p);A=min(A,wb);B=max(B,wb);D=min(D,length(a+e*clamp(-dot(a,e)/dot(e,e),0.,1.)));a=b;wa=wb;ta=tb;}
 o*=1.-oh[i].z*M*pas(-Q,Q,-A)*pas(-Q,Q,B);
 float v=max(abs(P.y-oh[i].x)-oh[i].y,0.);c*=1.-oh[i].z*${creux[0]}/(1.+(D*D*2.2+v*v)*${creux[1]});}
return vec2(o,c);}
`;

/* La salle : sol, gorge arrondie, mur. m rend le point touché, sa normale et sa place sur les images déroulées */
const salle = `
uniform sampler2D lumiere,soleil,grain;uniform vec4 reglage; /* clarté ambiante, clarté directe, dérive du soleil (xy) */
struct Lieu{vec3 p,n;vec2 u;};
Lieu salle(vec3 o,vec3 d){Lieu m;float k=(SOL-o.y)/min(d.y,-1e-5),z=o.z+k*d.z;
if(d.y<0.&&z>=-1.){m.p=o+d*k;m.n=vec3(0,1,0);m.u.y=1.6-z;}
else{vec2 q=vec2(o.z+1.,o.y+.07),e=vec2(d.z,d.y);float a=dot(e,e),b=dot(q,e),c=dot(q,q)-.25;k=(-b+sqrt(max(b*b-a*c,0.)))/a;vec2 h=q+e*k;
 if(h.x<0.&&h.y<0.){m.p=o+d*k;m.n=vec3(0,-h.y,-h.x)*2.;m.u.y=2.6+.5*atan(-h.x,-h.y);}
 else{k=(-1.5-o.z)/min(d.z,-1e-5);m.p=o+d*k;m.n=vec3(0,0,1);m.u.y=2.6+.7854+m.p.y+.07;}}
m.u=vec2((m.p.x+3.2)/6.4,m.u.y/5.855);return m;}
/* Interpolation cubique en quatre lectures : les dégradés de blanc ne montrent pas la trame de l'image */
vec4 doux(sampler2D s,vec2 u){vec2 r=vec2(textureSize(s,0)),p=u*r-.5,f=fract(p),i=p-f;vec2 a=f*f,b=a*f,w0=(1.-3.*f+3.*a-b)/6.,w1=(4.-6.*a+3.*b)/6.,w3=b/6.,w2=1.-w0-w1-w3,g0=w0+w1,g1=w2+w3;
vec2 A=(i+w1/g0-.5)/r,B=(i+w3/g1+1.5)/r;return (texture(s,A)*g0.x+texture(s,vec2(B.x,A.y))*g1.x)*g0.y+(texture(s,vec2(A.x,B.y))*g0.x+texture(s,B)*g1.x)*g1.y;}
`;

/* La fin de chaîne : hautes lumières retenues, retour à l'écran, tramage fin contre les bandes */
const sortie = `
vec3 epaule(vec3 c){return mix(c,.6+.4*(1.-exp(-(c-.6)/.4)),step(.6,c));}
/* Un monde découvert éclaire de lui-même : ses couleurs restent franches plus haut */
vec3 eclaire(vec3 c){return mix(c,.86+.14*(1.-exp(-(c-.86)/.14)),step(.86,c));}
vec3 ecran(vec3 c){float g=h1(gl_FragCoord.xy*.0137)+h1(gl_FragCoord.yx*.0171+3.7)-1.;return pow(clamp(c,0.,1.),vec3(1./2.2))+g/255.;}
`;

export const PLEIN = `#version 300 es
out vec2 v;void main(){v=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(v*2.-1.,.99999,1);}`;

/* Ombre et lueur des dalles, calculées sur la salle déroulée : leur coût ne dépend pas de la taille de l'écran */
const deplier = `
void lieu(vec2 u,out vec3 P,out vec3 n){float x=u.x*6.4-3.2,s=u.y*5.855;
if(s<2.6){P=vec3(x,SOL,1.6-s);n=vec3(0,1,0);}else if(s<3.3854){float a=(s-2.6)*2.;n=vec3(0,cos(a),sin(a));P=vec3(x,-.07,-1.)-n*.5;}else{P=vec3(x,s-3.4554,-1.5);n=vec3(0,0,1);}}`;
export const OMBRES = N => tete(N) + ombre('.024', ['.60', '20.']) + deplier + `in vec2 v;out vec4 o;void main(){vec3 P,n;lieu(v,P,n);o=vec4(ombre(P,-1),0,1);}`;
export const LUEURS = N => tete(N) + allumees + lueur(7, 9) + deplier + `in vec2 v;out vec4 o;void main(){vec3 P,n;lieu(v,P,n);o=vec4(lueur(P+n*.004,n,-1),1);}`;

/* La salle à l'écran. Le sol poli devient mur de plâtre dans la gorge, sans ligne de raccord */
export const SALLE = (N, reflets) => tete(N) + salle + sortie + `
uniform sampler2D ombres,lueurs;${reflets ? 'uniform sampler2D miroir,hauteurs;' : ''}
in vec2 v;out vec4 o;
const vec3 CHAUD=vec3(1.,.93,.825);
const float RASANT=.24,OMBRE=.065,CREUX=.05,TON=.03,POLI=.0013,RUG=.25; /* relief au soleil, à l'ombre, et ce que le blanc lui cède ; ton des passes ; ondulation et poli du sol */
/* Lumière reçue par la surface lisse : le ciel d'un côté, le soleil de l'autre */
void eclat(vec2 u,out vec3 ciel,out vec3 direct){vec4 l=doux(lumiere,u);vec2 b=doux(ombres,u).rg;ciel=l.rgb*reglage.x*b.g;direct=CHAUD*l.a*textureLod(soleil,u+reglage.zw,0.).r*b.r*reglage.y;}
${reflets ? `/* L'enduit. La fenêtre ne bouge pas : l'image garde la pente vers elle dans sa luminance, donc à pleine finesse, et le ton
   et l'ondulation de chaque passe dans ses deux écarts de couleur. Le mur est couvert de morceaux de la même image pris à des
   endroits différents, fondus l'un dans l'autre : rien ne se répète, et la pente reste tournée vers la lumière.
   Les niveaux de détail suivent le mur, pas ces sauts */
vec3 enduit(vec2 p){vec2 x=dFdx(p),y=dFdy(p);float z=ns(p*2.1+11.3)*2.6+dot(p,vec2(2.3,-1.6)),i=floor(z);z-=i;
 vec3 a=textureGrad(grain,p+vec2(h1(vec2(i,1.7)),h1(vec2(i,5.3))),x,y).rgb,b=textureGrad(grain,p+vec2(h1(vec2(i+1.,1.7)),h1(vec2(i+1.,5.3))),x,y).rgb,g=mix(a,b,pas(.37,.63,z));
 float l=dot(g,vec3(.299,.587,.114));return vec3(l-.502,g.r-l,g.b-l)*vec3(2.,10.,10.);}
` : ''}void main(){vec3 d=vec3((v*2.-1.-obj.zw)/obj.xy,-1.);Lieu m=salle(cam,d);float mur=pas(.3843,.538,m.u.y);
 vec3 am,di;eclat(m.u,am,di);vec3 c=(am+di+texture(lueurs,m.u).rgb)*mix(.46,.80,mur);
${reflets ? `
 vec3 g=enduit(vec2(m.u.x*3.2,m.u.y*2.9275));vec2 q=g.zy*POLI*(1.-mur);c*=1.+g.y*TON*mix(.6,1.,mur);
 float plat=m.n.y*(1.-pas(.40,.47,m.u.y));
 if(m.n.y>.02){vec3 V=normalize(d),r=reflect(V,m.n);Lieu z=salle(m.p+m.n*.002,r.z<0.?r:vec3(r.xy,-.02));
  float co=max(-dot(V,m.n),0.),F=(.36+.64*pui(1.-co,5.))*(1.-.93*mur);
  vec4 l=texture(lumiere,z.u);vec3 k=(l.rgb*reglage.x*texture(ombres,z.u).g+CHAUD*l.a*textureLod(soleil,z.u+reglage.zw,2.).r*texture(ombres,z.u).r*reglage.y+texture(lueurs,z.u).rgb)*.80;
  if(plat>0.){
   /* La hauteur de ce qui se reflète règle le flou : net au contact, fondu plus haut */
   vec2 s=v+q;vec2 hc=textureLod(hauteurs,s,4.).rg;float a=textureLod(miroir,s,4.).a,H=hc.r/max(a,.02);
   /* La couleur d'un monde découvert pèse plus que le blanc sur le sol poli */
   F+=.20*clamp(hc.g,0.,1.)*plat;vec2 T=vec2(textureSize(miroir,0));
   float R=.40+(H+.02)*obj.y*T.y*.5*.0095*(1.+g.y*RUG),an=h1(gl_FragCoord.xy*.0231)*6.283,flou=max(log2(R*.6),0.);vec4 x=vec4(0);
   for(int i=0;i<12;i++){float f=sqrt((float(i)+.5)/12.),e=an+float(i)*2.39996;x+=textureLod(miroir,s+vec2(cos(e),sin(e)*1.7)*f*R/T,flou);}x*=plat/12.;k=x.rgb+k*(1.-x.a);}
  c=mix(c,k,clamp(F,0.,1.));}
 /* Le relief s'ajoute après l'épaule : le blanc au soleil garde ses arêtes. Il vit du soleil rasant ; à l'ombre, le ciel l'efface presque */
 float s=di.g/(di.g+am.g);c=epaule(c)*(1.-CREUX*s*mur);c*=1.+g.x*mur*mix(OMBRE,RASANT,s);o=vec4(ecran(min(c,1.)),1);}` : ' o=vec4(epaule(c),1);}'}`;

/* Une dalle, pliée sur la trajectoire. miroir : la même scène sous le sol, pour le reflet */
export const DALLE_V = (N, x, y) => tete(N) + allumees + lueur(x, y) + ombre('.085', ['.42', '70.']) + `
layout(location=0)in vec4 k;layout(location=1)in vec4 c;layout(location=2)in float s;
uniform sampler2D pli;uniform vec4 dp,pl;uniform vec3 arr;uniform float miroir;uniform int i; /* dp : place, hauteur, demi-tailles ; pl : plan de redressement ; arr : arrondi, longueur et points de la table */
out vec2 ab;out vec3 P,nl;out vec2 T;out vec2 lum;out vec3 recu;out float prof,sorte;
vec4 en(float a){float g=a<0.?-1.:1.,u=min(abs(a)/arr.y*(arr.z-1.),arr.z-1.01);int j=int(u);vec4 q=mix(texelFetch(pli,ivec2(j,0),0),texelFetch(pli,ivec2(j+1,0),0),u-float(j));return vec4(g*q.x,q.y,cos(q.z),g*sin(q.z));}
void main(){ab=k.xy*(dp.zw-arr.x)+k.zw;vec4 q=en(dp.x+ab.x);vec2 e=vec2(cos(pl.z),sin(pl.z)),p=mix(q.xy,pl.xy+e*ab.x,pl.w);T=normalize(mix(q.zw,e,pl.w));
 vec3 n=vec3(-T.y,0,T.x);P=vec3(p.x,dp.y+ab.y,p.y)+n*c.x;nl=c.yzw;prof=c.x;sorte=s;
 vec3 nm=vec3(T.x,0,T.y)*nl.x+vec3(0,nl.y,0)+n*nl.z;lum=ombre(P,i);recu=lueur(P,nm,i);
 float Y=miroir>.5?2.*SOL-P.y:P.y,w=cam.z-P.z;gl_Position=vec4(obj.xy*(vec2(P.x,Y)-cam.xy)+obj.zw*w,w*1.0101-.0404,w);}`;

/* fin : la vraie matière ; sinon, l'aperçu qui sert au reflet du sol et à ce qu'on voit à travers les tranches */
export const DALLE_F = (N, vie, fin) => tete(N) + allumees + sortie + `
in vec2 ab;in vec3 P,nl;in vec2 T;in vec2 lum;in vec3 recu;in float prof,sorte;
uniform sampler2DArray platre,relief,texte;uniform sampler2D soleil,fond,ciel;uniform vec4 reglage;
uniform vec4 dp,cad,bloc;uniform vec3 K,org,ouv;uniform vec4 souris;uniform vec2 encre;uniform int i;uniform float miroir,force,prets,taillee;
uniform vec4 nm;uniform vec3 tc;uniform sampler2DArray noms;
/* taillee : 0 = bloc lisse, 1 = bas-relief ; cad : cadrage du décor ; K : cadrage du bas-relief ; org : origine et rayon de la couleur ; ouv : ouverture, image seule, présence du texte */
layout(location=0)out vec4 o;${fin ? '' : 'layout(location=1)out vec4 o2;'}
vec3 life(int i,vec2 q,vec3 k){vec2 a=q*vec2(1.778,1.);
${vie}
return k;}
vec3 N3,T3;vec2 gx,gy;vec3 AMB,SOLEIL;float avance;
vec2 vers(vec2 p){return cad.xy+vec2(p.x,-p.y)*cad.zw;}
vec2 rel(vec2 u){return (u-K.xy)/(K.z*vec2(.421875,1.))/${MARGE}+.5;}
/* Où en est la couleur : elle gagne d'abord les creux, puis les bosses */
float front(vec2 p,float h){return org.z-length(p-org.xy)+(.5-h)*.16-ns(p*9.)*.035;}
/* Le bas-relief et son monde, au point p du fond de la dalle, sous un regard de pente s */
vec3 monde(vec2 p,vec2 s,float net){vec2 A=s*.055*(1.-ouv.y),c=p;float h=.5;
 ${fin ? 'for(int k=0;k<5;k++){float z=h;h=mix(h,textureLod(relief,vec3(rel(vers(c)),float(i)),2.5).b,.7);c=p+A*(1.-h)-A*.35;if(abs(h-z)<.008)break;}' : 'h=textureLod(relief,vec3(rel(vers(c)),float(i)),2.).b;'}
 vec2 u=vers(c),r=rel(u);vec2 sc=cad.zw,rs=cad.zw/(K.z*vec2(.421875,1.))/${MARGE};
 float m=pas(0.,.03,front(c,h));if(prets<1.)m*=prets;vec3 k=vec3(0);
 float mg=${fin ? '1.' : '1.4'}/net,nu=(1.-pas(bloc.x,bloc.y,.5-c.y))*ouv.z;
 if(m<1.){vec3 rr=textureGrad(relief,vec3(r,float(i)),gx*rs*mg,gy*rs*mg).rgb;float g=textureGrad(platre,vec3(r,float(i)),gx*rs*mg,gy*rs*mg).r;
  float lisse=max(nu*bloc.z,1.-taillee);vec2 e=(rr.rg*255.-128.)/127.;e*=1.-lisse;g=mix(g,.90,lisse);vec3 ni=vec3(e,sqrt(max(1.-dot(e,e),.02))),nw=T3*ni.x+vec3(0,ni.y,0)+N3*ni.z;
  /* Le plâtre porte déjà sa lumière de face : on n'ajoute que ce que l'angle de la dalle et la souris y changent */
  vec3 lm=normalize(souris.xyz-P);float d0=max(dot(ni,VERS),0.),d1=max(dot(nw,VERS),0.),q=1.+souris.w*(dot(nw,lm)-dot(N3,lm));
  k=vec3(pui(g,2.2))*(AMB*q+SOLEIL*d1)/(.60+.60*d0);k+=recu*pui(g,1.4)*(1.+.8*dot(ni.xy,vec2(0,-.4)));}
 if(m>0.){vec3 a=textureGrad(art,vec3(u,float(i)),vec3(gx*sc*mg,0).xy,gy*sc*mg).rgb;${fin ? 'a=life(i,1.-abs(1.-mod(u,2.)),a);' : ''}
  /* Sous le texte, le monde passe hors foyer et prend le ton de l'encre opposée */
  if(nu*bloc.w>0.){vec3 z=vec3(0);for(int j=0;j<4;j++)z+=textureLod(art,vec3(u+vec2(float(j&1)-.5,float(j>>1)-.5)*.022,float(i)),5.).rgb*.25;a=mix(a,z*mix(.62,1.06,encre.x),nu*bloc.w);}
  a=lin(a);k=mix(k,a*(1.+(1.-ouv.y)*(.18*dot(N3,VERS)-.02+recu*.25)),m);}
 /* Une crête fine marche en tête */
 float f=front(c,h);avance=m;k+=(vec3(.10)+lin(textureLod(art,vec3(u,float(i)),4.).rgb)*1.6)*(exp(-car((f-.016)*75.))*.55+exp(-max(f,0.)*16.)*step(0.,f)*.16)*step(.001,org.z)*(1.-ouv.y);
 return k;}
/* Ce que le verre reflète : le panorama de la salle, et ses ouvertures tracées nettes, à leur vraie place :
   les vitres du mur de gauche, une haute porte derrière le spectateur, une grande lumière douce à droite */
float baie(float x,float a,float b,float f){return pas(a-f,a+f,x)*pas(b+f,b-f,x);}
vec3 autour(vec3 d,vec3 P){vec3 c=min(textureLod(ciel,vec2(atan(d.x,-d.z)*.159155+.5,asin(clamp(d.y,-1.,1.))*.31831+.5),0.).rgb,vec3(.95))*reglage.x;
 if(d.x<-.01){float q=(-3.6-P.x)/d.x;vec2 e=(P+d*q).zy;float f=.020+q*.005;c+=vec3(.95,.98,1.)*reglage.x*2.6*(baie(e.x,.95,1.55,f)+baie(e.x,2.75,3.42,f)+baie(e.x,3.52,4.19,f)+baie(e.x,4.29,4.96,f))*(baie(e.y,-.30,1.62,f)+baie(e.y,1.72,3.64,f)+baie(e.y,3.74,5.66,f));}
 if(d.x>.01){vec2 e=(P+d*(3.55-P.x)/d.x).zy;c+=vec3(.97,.99,1.)*reglage.x*2.*baie(e.x,1.,3.6,.10)*baie(e.y,-.5,3.9,.10);}
 if(d.z>.02){vec2 e=(P+d*(5.72-P.z)/d.z).xy;float x=(e.x+1.75-.12*(e.y-2.))/.95;c+=vec3(1.,.985,.96)*reglage.y*3.6*pas(.06,.34,x)*pas(.94,.66,x)*pas(6.2,5.6,e.y);}
 for(int j=0;j<allu;j++){if(int(lb[j].z)==i)continue;vec3 a=vec3(cos(la[j].w),0,sin(la[j].w)),n=vec3(-a.z,0,a.x);float q=dot(la[j].xyz-P,n)/(abs(dot(d,n))<1e-4?1e-4:dot(d,n));
  if(q>.02){vec3 e=P+d*q-la[j].xyz;vec2 z=vec2(dot(e,a),e.y),f=lb[j].xy-abs(z);float w=.006+q*.03;c=mix(c,emission(j,z,1.5+q*1.4)*1.5,pas(-w,w,f.x)*pas(-w,w,f.y));}}
 return c;}
/* La lumière que les arêtes décomposent : une raie qui court le long du pli, chaque couleur un peu plus loin que la précédente */
vec3 irise(vec3 V){float x=dot(T3,VERS)*1.25+dot(V,T3)*.9+ab.y*.32+souris.x*.10;x=fract(x*1.15+.18)-.5;vec3 d=(vec3(x)-vec3(-.075,0.,.075))*9.;return exp(-d*d);}
void main(){N3=vec3(-T.y,0,T.x);T3=vec3(T.x,0,T.y);gx=dFdx(ab)*vec2(1,-1);gy=dFdy(ab)*vec2(1,-1);
 vec3 oe=miroir>.5?vec3(cam.x,2.*SOL-cam.y,cam.z):cam,V=normalize(P-oe),v=vec3(dot(V,T3),V.y,dot(V,N3));
 /* La découpe de la fenêtre passe sur la dalle avant d'atteindre le mur */
 vec3 D=-VERS;float tt=min((-1.5-P.z)/D.z,(SOL-P.y)/D.y);vec3 q=P+D*tt;float su=q.y>SOL+.01?3.4554+q.y:1.6-q.z;
 float s0=textureLod(soleil,vec2((q.x+3.2)/6.4,su/5.855)+reglage.zw,2.).r;
 /* La salle claire renvoie sa lumière aux dalles qui tournent le dos à la fenêtre : elles restent blanches */
 AMB=vec3(.660,.668,.676)*lum.y*reglage.x*(1.+.32*(1.-pas(0.,.6,dot(N3,VERS))));SOLEIL=vec3(1.16,1.10,1.04)*lum.x*mix(.30,1.,s0)*reglage.y;
 vec3 c;vec3 verre=vec3(.955,.975,.972);
${fin ? `
 vec3 n=T3*nl.x+vec3(0,nl.y,0)+N3*nl.z,ton=vec3(0);vec2 lim=dp.zw-.0015;float trait=0.;
 if(ouv.y>.999){/* La page est ouverte : il ne reste que le décor et son nom, au cadrage exact que les affiches attendent */
  vec2 u=vers(ab);c=lin(life(i,1.-abs(1.-mod(u,2.)),textureGrad(art,vec3(u,float(i)),gx*cad.zw,gy*cad.zw).rgb));
  vec2 h=(u-vec2(.5,nm.z))/nm.xy*.5+.5;if(h.x>0.&&h.x<1.&&h.y>0.&&h.y<1.){vec2 d=cad.zw/nm.xy*.5;c=mix(c,lin(tc),textureGrad(noms,vec3(h,float(i)),gx*d,gy*d).r*nm.w);}
  o=vec4(ecran(c),1);return;}
 if(sorte<.5){
  vec3 r=refract(v,vec3(0,0,1),.6667);vec2 s=r.xy/max(-r.z,.2),p=ab+s*.028*(1.-ouv.y),b=lim-abs(p);
  if(min(b.x,b.y)>.006)c=monde(p,s,1.);
  else{/* La tranche vue de l'intérieur : le rayon s'y retourne, chaque couleur à sa place */
   for(int k=0;k<3;k++){vec3 z=refract(v,vec3(0,0,1),1./(1.40+.10*float(k)));vec2 a=z.xy/max(-z.z,.2),e=ab+a*.028,f=abs(e)-lim;float w=max(f.x,f.y);vec3 x;
    if(w>0.){vec2 j=e-2.*sign(e)*max(f,0.);x=monde(j,a*(1.-2.*step(0.,f)),.35)*.80;x=x*vec3(.50,.68,.70)+recu*.2+vec3(.01,.03,.03);}else x=monde(e,a,1.);
    x*=1.-.42*exp(-car(w*520.));c[k]=x[k]+(w>0.?irise(V)[k]*.16*(1.-ouv.y):0.);}
  }
  /* Le bord poli : un liseré d'eau, puis le filet clair où la lumière ressort */
  float bd=min(b.x,b.y),li=(1.-pas(.002,.0095,bd))*(1.-ouv.y);c=mix(c,c*vec3(.66,.82,.85)+vec3(.005,.022,.026),li*.75)+vec3(.16,.17,.17)*exp(-car((bd-.0105)*620.))*(1.-ouv.y)*reglage.x;
  c*=mix(verre,vec3(1),ouv.y);
  /* Le nom, gravé dans le verre : son ombre tombe sur le relief */
  if(ouv.z>0.){vec2 e=vec2(ab.x/.75,-ab.y)+.5;vec3 z=vec3(e,float(i));float g=textureGrad(texte,z,gx/vec2(.75,1.),gy).r*ouv.z,h=textureLod(texte,z,4.2).r*ouv.z,q2=mix(1.,mix(encre.x,encre.y,step(.5,e.y)),avance);
   c=mix(c,mix(c*.42,c*.5+.42,q2),pas(0.,.30,h)*mix(.36,.70,avance));
   float so=textureGrad(texte,vec3(e+vec2(-.0016,-.0020)+s.xy*vec2(-.01,.01),float(i)),gx/vec2(.75,1.),gy).r*ouv.z;c*=1.-so*.22*q2;
   trait=g;ton=mix(vec3(.96),vec3(.012,.013,.015),q2);}
  /* Le nom peint du projet, à sa place dans le décor ouvert */
  if(nm.w>0.){vec2 h=(vers(ab)-vec2(.5,nm.z))/nm.xy*.5+.5;if(h.x>0.&&h.x<1.&&h.y>0.&&h.y<1.){vec2 d=cad.zw/nm.xy*.5;c=mix(c,lin(tc),textureGrad(noms,vec3(h,float(i)),gx*d,gy*d).r*nm.w);}}
  float F=.042+.958*pui(1.-max(-v.z,0.),5.);
  c=mix(c,vec3(0),F*.8*(1.-ouv.y))+autour(reflect(V,N3),P)*F*(1.-ouv.y)*(1.-.45*avance)*(1.-.7*ouv.x);c=mix(c,ton,trait*.985);
 }else if(sorte<1.5){
  /* Tranche et biseau : trois longueurs d'onde, chacune son chemin dans le verre */
  vec2 ec=gl_FragCoord.xy*.25/vec2(textureSize(fond,0));float F=.045+.955*pui(1.-abs(dot(V,n)),5.);
  for(int k=0;k<3;k++){vec3 z=refract(v,dot(v,nl)<0.?nl:-nl,1./(1.38+.12*float(k)));float dz=(prof+.014)/max(-z.z,.05);vec2 e=ab+z.xy*min(dz,.5);vec3 x;
   if(z.z<-.02&&max(abs(e.x)-lim.x,abs(e.y)-lim.y)<0.)x=monde(e,vec2(0),.3)*vec3(.80,.90,.89);
   else{vec3 w=T3*z.x+vec3(0,z.y,0)+N3*z.z;x=textureLod(fond,ec+(w.xy-V.xy)*vec2(.05,.07),1.).rgb*vec3(.72,.84,.83);}
   c[k]=x[k];}
  c=c*(1.-F)+autour(reflect(V,n),P)*F*1.4;
  float al=length(ab-org.xy);vec3 h=lin(textureLod(art,vec3(vers(clamp(ab,-dp.zw*.8,dp.zw*.8)),float(i)),5.).rgb);
  c+=h*force*pas(-.1,.1,org.z-al)*1.15;c+=recu*.35+irise(V)*(abs(nl.z)>.01?.55:.16)*reglage.y;
 }else{c=(AMB*.95+SOLEIL*max(dot(-N3,VERS),0.))*.80+recu*.7;vec3 h=lin(textureLod(art,vec3(vers(ab),float(i)),5.5).rgb);c+=h*force*.5*pas(-.1,.1,org.z-length(ab-org.xy));float F=.04+.96*pui(1.-abs(v.z),5.);c+=autour(reflect(V,-N3),P)*F;}
 c=mix(mix(epaule(c),eclaire(c),avance),c,ouv.y);o=vec4(ecran(c),1);}` : `
 if(sorte<.5){c=monde(ab,vec2(0),1.);float F=.042+.958*pui(1.-abs(v.z),5.);c=c*(1.-F)+textureLod(ciel,vec2(.5,.6),3.).rgb*F;}
 else if(sorte<1.5){vec3 h=lin(textureLod(art,vec3(vers(clamp(ab,-dp.zw*.8,dp.zw*.8)),float(i)),5.).rgb);c=vec3(.55,.60,.60)*reglage.x+h*force*pas(-.1,.1,org.z-length(ab-org.xy));}
 else c=(AMB+SOLEIL*max(dot(-N3,VERS),0.))*.8+recu*.7;
 o=vec4(c,1);o2=vec4((P.y-SOL)/(cam.z-P.z),avance,0,1);}`}`;
