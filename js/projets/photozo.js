export default {
  id: 'photozo', n: 'PhotoZo', k: 'Numérisation de photos', tech: 'Python, vision par ordinateur', petit: true,
  c: '#3a2363', ink: '#f7ecd6', vif: '#5a35a0', t: '#ffe9c4', ty: 0.85,
  etat: 'Version alpha, testée sur des images de synthèse, pas encore sur de vrais tirages. Le code est privé.',
  liens: [],
  /* Le reflet glisse sur l'album, jamais sur le détail découpé */
  vie: 'vec2 b=abs(a-vec2(.889,.396))-vec2(.151,.205);float g=a.x*.92+a.y*.38-(fract(t*.085)*3.4-.7);k=mix(k,vec3(1.,.97,.9),exp(-g*g*70.)*.24*step(0.,max(b.x,b.y)));',
};
