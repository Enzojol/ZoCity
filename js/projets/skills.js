const GH = 'https://github.com/Enzojol/';

export default {
  id: 'skills', n: 'Skills', k: 'Des fiches de méthode pour Claude', tech: 'Markdown, Python, Bash',
  c: '#ffc21a', ink: '#1b1430', vif: '#8a5600', t: '#fff4d9', ty: .37, tl: .5,
  etat: 'Fiches et garde-fou publics, licence MIT.',
  liens: [['claude-homelab-skills', GH + 'claude-homelab-skills'], ['fandom-kb', GH + 'WikiFandom-Skill'], ['lasttrack', GH + 'LastTrack']],
  /* Dalle : barre de balayage, tremblement et lignes ; puis le voyant de la console et ceux de l'adaptateur */
  vie: 'vec2 d=(q-vec2(.5,.374))/vec2(.128,.170);float m=pas(1.02,.9,max(abs(d.x),abs(d.y)));m*=1.-step(.423,q.x)*step(q.x,.578)*step(.483,q.y);float b=fract(q.y*1.6-t*.16);b=pui(b,6.)*pas(1.,.86,b);k+=vec3(.42,.46,1.)*m*(b*.6+.05*sin(t*23.)*ns(vec2(t*6.,2.)));k*=1.-m*.10*(.5+.5*sin(q.y*2300.));vec2 v=a-vec2(.6005,.7895);k+=vec3(1.,.10,.04)*(exp(-dot(v,v)*5200.)*.8+exp(-dot(v,v)*260.)*.16)*car(.5+.5*sin(t*2.2));for(int s=0;s<2;s++){vec2 g=a-(s==0?vec2(1.3815,.7955):vec2(1.6735,.8085));k+=vec3(1.,.12,.05)*(exp(-dot(g,g)*5200.)*.7+exp(-dot(g,g)*300.)*.13)*step(.5,fract(t*.45+float(s)*.5));}',
};
