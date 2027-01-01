/* Le contenu du site. Un projet = un fichier dans projets/ + un décor img/<id>.webp + un nom dessiné img/noms/<id>.svg + une série affiches/<id>.js.
   n nom ; k genre ; tech ; etat, liens : le cartel de fin de série ;
   c couleur du décor ; ink texte posé dessus ; vif couleur d'accent sur blanc ;
   t, ty couleur et hauteur du titre dans le décor (0 haut, 1 bas) ; tl largeur du nom ; nom format du nom dessiné quand ce n'est pas un svg ;
   petit : projet secondaire, graduation plus courte sous la rangée ;
   vie : ce qui bouge dans le décor (GLSL ; q position 0..1, a position à l'échelle, k couleur, t temps). */
import gymzo from './projets/gymzo.js';
import hivezo from './projets/hivezo.js';
import noxSereo from './projets/nox-sereo.js';
import zocity from './projets/zocity.js';
import lastTrack from './projets/last-track.js';
import quizzo from './projets/quizzo.js';
import photozo from './projets/photozo.js';
import skills from './projets/skills.js';
import canstack from './projets/canstack.js';

export const MOI = {
  nom: 'Enzo Jolivet', role: 'Chef de projet technique, IA, data et automatisation',
  mail: 'enzojol@hotmail.com', github: 'https://github.com/Enzojol', linkedin: 'https://www.linkedin.com/in/enzojolivet', cv: 'https://enzojolivet.com/cv-enzo-jolivet.pdf',
  parcours: [
    ['2023 – 2026', 'Chef de Projet IT', 'Lunettes Pour Tous'],
    ['2022', 'Développeur Full-Stack', 'Orchestra, alternance'],
    ['2021', 'Développeur Full-Stack', 'Sikiwis Digitalizr, alternance'],
    ['2019 – 2024', 'EPITECH Paris', 'Bac+5, systèmes d’information'],
  ],
  divers: [['Ville', 'Paris'], ['Langues', 'français, anglais'], ['Hors écran', 'musculation, pêche, lecture']],
};

/* L'ordre de l'anneau */
export const P = [gymzo, hivezo, noxSereo, zocity, lastTrack, quizzo, photozo, skills, canstack];
