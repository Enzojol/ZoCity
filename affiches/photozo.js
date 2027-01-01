// Page PhotoZo : trois affiches. L'affiche 1 est transparente, le moteur du site peint derrière elle
// la page d'album et le nom. La page d'album des affiches 2 et 3 est calculée dans demos/photozo.js.
import { serie } from './serie.js';

export const html = `
<section class="affiche ph-arrivee" data-tete="#ffe9c4"><div class="feuille">
  <h2 class="ph-phrase"><span>Plusieurs prises</span> <span>d’une page d’album,</span> <em>une image sans reflet.</em></h2>
  <p class="ph-ensuite">Puis chaque photo est découpée et redressée.</p>
</div></section>

<section class="affiche ph-jouer" data-tete="#ffe9c4"><div class="feuille">
  <div class="demo-photozo"><h2 class="ph-titre" aria-live="polite">Une prise ne suffit pas.</h2></div>
</div></section>

<section class="affiche ph-fin" data-tete="#ffe9c4"><div class="feuille">
  <div class="fin-photozo" role="img" aria-label="Une page d’album : à gauche les tirages sous le reflet d’une fenêtre, à droite les mêmes tirages sans reflet."></div>
  <p class="ph-avec" aria-hidden="true">avec reflet</p>
  <p class="ph-sans" aria-hidden="true">sans reflet</p>
  <div class="ph-mot">
    <h2>Rien d’inventé.</h2>
    <p class="ph-preuve">Aucune retouche générative : ce que le reflet cache vient d’une autre prise. Ce qu’aucune prise ne montre est signalé.</p>
    <p class="ph-mesure"><b>12 s</b> environ pour 15 prises de 12 Mpx, sur images de synthèse.</p>
  </div>
  <div class="cartel"></div>
</div></section>`;

export const monter = serie({
  '.demo-photozo': () => import('../demos/photozo.js'),
  '.fin-photozo': () => import('../demos/photozo.js').then(m => ({ monter: m.monterFin })),
});
