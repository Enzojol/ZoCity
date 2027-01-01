const GH = 'https://github.com/Enzojol/';

export default {
  id: 'last-track', n: 'Last Track', k: 'Veilleur d’agents de code', tech: 'Swift, app macOS native',
  c: '#1c2550', ink: '#f4f5ff', vif: '#3b4a7a', t: '#ffffff', ty: 0.74, tl: 0.66,
  etat: 'Public sous licence MIT, version 0.2.0. Pour Mac Apple silicon, testée sous macOS 26. L’app n’est pas notarisée : macOS bloque son premier lancement.',
  liens: [['Voir le code', GH + 'LastTrack'], ['Télécharger la 0.2.0', GH + 'LastTrack/releases/tag/v0.2.0']],
  vie: 'vec3 l=vec3(0.);for(int j=0;j<3;j++){float J=float(j),h=j==0?.322:j==1?.249:.168;vec2 p=vec2(a.x-.7998-J*.0892,max(max(h-a.y,a.y-.399),0.));float d=length(p),b=.5+.5*sin(t*(.62-J*.07)-J*1.9),m=pas(.037,.022,d);b*=b;vec3 C=j==2?vec3(1.,.36,.03):vec3(.86,.9,1.);l+=C*b*(.13*m+.11*exp(-d*13.));k*=1.-(1.-b)*m*(j==2?vec3(.04,.17,.2):vec3(.17,.16,.12));}k+=l;vec2 s=a-vec2(.889,.503);float e=abs(s.x)/max(-s.y,.01),f=pas(1.15,.85,e)*pas(.005,.03,-s.y)*pas(.21,.09,-s.y),n=0.;for(int j=0;j<2;j++){float J=float(j),z=44.+J*26.;vec2 g=vec2(a.x*z+sin(t*.21+J*2.)*.5,a.y*z+t*(.2+J*.12)),c=floor(g);float r=h1(c+J*17.);if(r>.62){vec2 v=fract(g)-.5-.3*vec2(sin(t*.5+r*40.),cos(t*.37+r*70.));n+=exp(-dot(v,v)*(230.-J*70.))*car(sin(t*(.4+r*.5)+r*90.));}}k+=mix(vec3(.9,.94,1.),vec3(1.,.55,.1),pas(-.01,.02,s.x))*n*f*.8;',
};
