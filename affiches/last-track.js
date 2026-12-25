/* Last Track : extinction des feux. Six affiches de nuit, l'orange est gardé pour le dernier agent et pour l'alerte. */
import { serie } from './serie.js';

const img = n => new URL(`./last-track/${n}`, import.meta.url).href;
const fond = (n, alt) => `<picture><source media="(max-aspect-ratio:1/1)" srcset="${img(`${n}-haut.webp`)}"><img class="lt-fond" src="${img(`${n}-large.webp`)}" alt="${alt}" loading="lazy" decoding="async"></picture>`;

export const html = `
<section class="affiche lt-arrivee" data-tete="#fff"><div class="feuille">
  <h2 class="lt-titre"><span>Des agents de code travaillent, <b>le Mac reste éveillé.</b></span> <span>Le dernier a fini, <b>extinction des feux.</b></span></h2>
  <p class="lt-texte">Une app pour la barre de menus du Mac, écrite en Swift.</p>
</div></section>

<section class="affiche lt-nombre" data-tete="#fff"><div class="feuille">
  ${fond('nombre', '4 h 48 en tubes de lumière sur un mur : l’heure est encore allumée, les minutes sont éteintes')}
  <picture aria-hidden="true"><source media="(max-aspect-ratio:1/1)" srcset="${img('nombre-haut-allume.webp')}"><img class="lt-fond lt-allume" src="${img('nombre-large-allume.webp')}" alt="" decoding="async"></picture>
  <div class="lt-pied">
    <h2 class="lt-titre">Endormi en plein travail</h2>
    <p class="lt-texte">Pendant la construction de l’app, le Mac s’est mis en veille 4 h 48 alors que des tâches tournaient. C’est le cas exact qu’elle devait couvrir.</p>
  </div>
</div></section>

<section class="affiche lt-jouer" data-tete="#fff"><div class="feuille"><div class="demo-last-track"><h2 class="lt-titre">Trois agents travaillent</h2></div></div></section>

<section class="affiche lt-bouton" data-tete="#fff"><div class="feuille">
  ${fond('bouton', 'Un grand bouton orange lumineux marqué Annuler, sous une réserve de temps qui se vide')}
  <h2 class="lt-titre">Ne jamais forcer
l’extinction</h2>
  <p class="lt-texte">L’app demande l’extinction, les autres apps peuvent proposer d’enregistrer. Sans l’accord de macOS, le Mac se met en veille, rien de plus.</p>
</div></section>

<section class="affiche lt-lendemain" data-tete="#101528"><div class="feuille">
  ${fond('lendemain', 'Le matin, une façade de chaîne hi-fi à l’écran fendu dépasse d’une corbeille à papier, fils arrachés. Devant, un portable affiche le panneau actuel de l’app : douze agents au travail, extinction armée, éveil capot fermé actif')}
  <h2 class="lt-titre">Jetée le lendemain</h2>
  <p class="lt-texte">La première interface imitait une façade de chaîne hi-fi. Un jour plus tard, tout était repris avec les composants du Mac.</p>
</div></section>

<section class="affiche lt-porte" data-tete="#fff"><div class="feuille">
  ${fond('porte', 'Une porte à peine entrouverte : un trait de lumière traverse la pièce et un portable fermé')}
  <i class="lt-fente" aria-hidden="true"></i>
  <div class="lt-mesure">
    <h2 class="lt-titre">0,64 %</h2>
    <p class="lt-texte"><b>d’un cœur du processeur, en tâche de fond.</b> Mesuré pendant dix minutes sur un seul Mac, avec la version 0.1.0. La fente de la porte donne l’échelle.</p>
  </div>
  <p class="lt-tests"><b>891</b> tests automatiques</p>
  <div class="cartel"></div>
</div></section>`;

export const monter = serie({ '.demo-last-track': () => import('../demos/last-track.js') });
