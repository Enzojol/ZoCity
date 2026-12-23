const GH = 'https://github.com/Enzojol/';

export default {
  id: 'zocity', n: 'ZoCity', k: 'Ville miniature en 3D', tech: 'React Three Fiber, Blender',
  c: '#f2a0ae', ink: '#2b0f3a', vif: '#a23a62', t: '#2b0f3a', ty: .175,
  etat: 'Le portfolio précédent, en version 0.6.0. Le code est public.',
  liens: [['Visiter la ville', 'https://enzojolivet.com/zocity/'], ['Voir le code', GH + 'ZoCity']],
  vie: 'float c=ns(a*vec2(2.,4.5)+vec2(t*.09,0.))*.6+ns(a*vec2(4.,9.)+vec2(t*.15,2.))*.4;return k*(1.+.2*(c-.5))+vec3(1.,.75,.6)*pas(.62,.95,c)*.16;',
};
