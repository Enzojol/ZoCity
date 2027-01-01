export default {
  id: 'gymzo', n: 'Gymzo', k: 'Carnet de musculation', tech: 'React Native, three.js, FastAPI, PostgreSQL', depart: true,
  c: '#a82400', ink: '#f9efdb', vif: '#c23a05', t: '#f9efdb', ty: 0.79,
  etat: 'Utilisé chaque semaine par son auteur, sur Android. Le code est privé et l’application n’est sur aucun store. Le corps estime un volume d’entraînement, il ne mesure ni activation ni fatigue.',
  liens: [],
  /* Une ligne de balayage descend l'affiche du milieu et chaque muscle s'éclaire à son passage ; la lampe tremble un peu */
  vie: 'float z=step(.326,q.x)*step(q.x,.675)*step(q.y,.705)*step(.024,q.y),y=fract(t*.12)*.95-.1,d=q.y-y,m=pas(.24,.5,k.r-min(k.g,k.b));k+=z*((vec3(1.,.5,.44)-k*.45)*m*exp(-d*d*110.)*.55+vec3(1.,.28,.2)*(exp(-d*d*9e4)*.5+exp(-max(-d,0.)*26.)*step(d,0.)*.10));float l=.5+.5*ns(vec2(t*7.,2.));vec2 e=a-vec2(.249,.058);k+=vec3(1.,.8,.55)*exp(-dot(e,e)*22.)*.16*l;',
};
