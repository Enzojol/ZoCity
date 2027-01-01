export default {
  id: 'nox-sereo', n: 'Nox Sereo', k: 'Compagnon de sommeil', tech: 'IA sur l’appareil, Kotlin, Swift',
  c: '#242e63', ink: '#f1e4c8', vif: '#2c3f94', t: '#f1e4c8', ty: .75, tl: .66, nom: 'webp',
  etat: 'En service sur le téléphone Android de son auteur depuis début décembre, dans une version à part qui envoie les nuits à son serveur personnel. La justesse n’est mesurée que sur des nuits de synthèse, pas encore sur les vraies. La version iPhone n’a tourné qu’au simulateur. Le code est privé.',
  liens: [],
  /* La lune dort et respire en dix secondes ; les grandes étoiles scintillent, chacune à son tour.
     Les places viennent de scenes/nox-sereo/decor.py */
  vie: 'vec2 L=a-vec2(.891,.346);float l=length(L);if(l<.27){vec2 o=vec2(.891,.346)+L/(1.+.022*(.5-.5*cos(t*.628))*clamp((.27-l)/.07,0.,1.));k+=textureLod(art,vec3(o/vec2(1.778,1.),float(i)),0.).rgb-textureLod(art,vec3(q,float(i)),0.).rgb;}const vec2 E[16]=vec2[16](vec2(1.01,.052),vec2(1.229,.166),vec2(1.358,.187),vec2(.08,.5),vec2(.254,.596),vec2(.453,.48),vec2(.626,.584),vec2(.711,.125),vec2(1.024,.335),vec2(.686,.925),vec2(.948,.902),vec2(1.123,.943),vec2(1.422,.3),vec2(1.608,.403),vec2(.598,.224),vec2(.391,.1));for(int j=0;j<16;j++){vec2 d=abs(a-E[j]);if(d.x+d.y<.075){float J=float(j),w=pui(.5+.5*sin(t*(.6+fract(J*.37)*.7)+J*2.4),7.);k+=vec3(1.,.86,.55)*w*(exp(-dot(d,d)*7e3)*.8+exp(-d.x*300.-d.y*85.)*.7+exp(-d.y*300.-d.x*85.)*.7);}}',
};
