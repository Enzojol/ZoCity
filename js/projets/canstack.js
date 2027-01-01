export default {
  id: 'canstack', n: 'Canstack', k: 'Compteur de boissons énergisantes en 3D', tech: 'Three.js, TypeScript, Expo',
  c: '#115a70', ink: '#ffe9c4', vif: '#0d6f8c', t: '#ffdf9e', ty: .738,
  etat: 'Version d’essai Android. Le code est privé.',
  liens: [],
  vie: 'float v=1.-.7*exp(-dot((a-vec2(.81,.4))*(a-vec2(.81,.4)),vec2(34.,17.)));for(int s=0;s<2;s++){float z=s==0?1.:1.9;vec2 g=vec2((a.x-a.y*.075)*52.*z,a.y*2.6*z-t*(5.2-float(s)));float c=floor(g.x),h=h1(vec2(c,floor(g.y+h1(vec2(c,3.))*5.)));float y=fract(g.y+h1(vec2(c,3.))*5.);k+=vec3(.66,.7,.92)*step(.8,h)*pas(.5,.06,abs(fract(g.x)-.5))*pas(.55,1.,y)*(s==0?.17:.09)*v;}k*=1.+.5*pas(.83,.9,a.y)*(ns(vec2(a.x*24.,a.y*58.-t*1.1))-.5);vec2 d=(a-vec2(1.283,.414))*vec2(1.,1.7);k+=vec3(.16,.9,.86)*exp(-dot(d,d)*70.)*(.06+.03*sin(t*1.7)-.09*step(.88,ns(vec2(t*7.,1.))));',
};
