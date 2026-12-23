// Série Quizzo : trois affiches sur le même plateau de télévision.
// L'affiche 1 est transparente : le moteur du site peint le décor et le nom derrière elle.
import { serie } from './serie.js';

const image = n => new URL(`./quizzo/${n}.webp`, import.meta.url).href;

export const html = `
<section class="affiche qz-arrivee" data-tete="#fbe9c8"><div class="feuille">
  <img class="qz-objet" src="${image('revision')}" alt="Sur le plateau, un téléphone affiche une question à quatre réponses, des cartes à ses pieds" width="520" height="760">
  <img class="qz-antenne" src="${image('antenne')}" alt="Caisson lumineux de studio : hors ligne" width="640" height="800">
  <h2 class="qz-accroche"><span>Réviser</span> <span>un examen</span> <span>sans réseau</span></h2>
</div></section>

<section class="affiche qz-jouer" data-tete="#fbe9c8"><div class="feuille">
  <h2 class="sr">Quatre questions sur Quizzo, une carte à faire monter</h2>
  <div class="demo-quizzo"></div>
</div></section>

<section class="affiche qz-fin" data-tete="#3a1509"><div class="feuille">
  <picture class="qz-escalier">
    <source media="(min-width: 900px) and (max-aspect-ratio: 3/5)" srcset="${image('escalier-story')}" width="1080" height="1920">
    <source media="(max-aspect-ratio: 3/5)" srcset="${image('escalier-haut')}" width="1080" height="1920">
    <source media="(max-width: 719px), (max-aspect-ratio: 1/1)" srcset="${image('escalier-carre')}" width="1080" height="1350">
    <img src="${image('escalier-large')}" alt="Escalier lumineux de cinq marches : 1, 3, 7, 14 et 30 jours. Une carte monte d’une marche, une autre retombe à la première." width="2000" height="1194" loading="lazy" decoding="async">
  </picture>
  <div class="qz-lecon">
    <h2><span>Juste,</span> <span>elle monte.</span></h2>
    <p>Répétition espacée sur cinq niveaux. Une question réussie monte d’une marche et revient plus tard. Ratée, elle retombe à la première.</p>
    <p class="qz-contenu">120 questions, dont 60 d’examen blanc.</p>
  </div>
  <div class="cartel"></div>
</div></section>`;

export const monter = serie({ '.demo-quizzo': () => import('../demos/quizzo.js') });
