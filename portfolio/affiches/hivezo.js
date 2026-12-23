/* Hivezo : l'agenda est un donjon de figurines peintes. Chaque affiche montre des heures, des jours et des rendez-vous, tous inventés. */
import { serie } from './serie.js';

const img = n => new URL(`./hivezo/${n}.webp`, import.meta.url).href;
/* Une version large, une version haute, et une version 4:5 quand la scène la demande */
const fond = (n, alt, post = '') => `<picture>${post && `<source media="(min-width:720px) and (max-aspect-ratio:4/5) and (min-aspect-ratio:3/5)" srcset="${img(`${n}-post`)}">`}<source media="(max-width:719px),(max-aspect-ratio:4/5)" srcset="${img(`${n}-haut`)}"><img class="hv-fond" src="${img(`${n}-large`)}" alt="${alt}" loading="lazy" decoding="async"></picture>`;
const BESTIAIRE = { appel: 'Appel', concentration: 'Concentration', repas: 'Repas', sport: 'Sport', demarche: 'Démarche', important: 'Important', formation: 'Formation', trajet: 'Trajet', medical: 'Médical', sortie: 'Sortie', reunion: 'Réunion' };

export const html = `
<section class="affiche hv-arrivee" data-tete="#fff"><div class="feuille">
  <p class="hv-billet hv-b3"><b>18 h</b> Formation</p>
  <p class="hv-billet hv-b2"><b>12 h</b> Repas</p>
  <p class="hv-billet hv-b1"><b>9 h</b> Réunion</p>
  <div class="hv-pied"><h2 class="hv-titre">Une journée se traverse comme un donjon.</h2>
  <p class="hv-texte">Un agenda personnel ouvert aux agents IA. Rendez-vous, nuits, séances de sport et brief du matin au même endroit.</p></div>
</div></section>

<section class="affiche hv-planche" data-tete="#1d120c"><div class="feuille">
  <h2 class="hv-titre"><span>À chaque rendez-vous</span> sa créature</h2>
  <ul>${Object.entries(BESTIAIRE).map(([k, n], i) => `<li class="hv-${k}" style="--i:${i}"><img src="${img(`encre-${k}`)}" alt="" decoding="async"><b>${n}</b></li>`).join('')}</ul>
</div></section>

<section class="affiche hv-jouer" data-tete="#fff"><div class="feuille">
  <div class="hv-mots"><h2 class="hv-titre">Remplir la journée</h2>
  <p class="hv-texte"><span class="hv-geste">Glissez une figurine sur une heure.</span> <span class="hv-sens">Une torche bleue attend, une torche dorée est passée.</span></p></div>
  <div class="demo-hivezo"></div>
</div></section>

<section class="affiche hv-semaine" data-tete="#fff"><div class="feuille">
  ${fond('semaine', 'Une rotonde de pierre à sept niches, une par jour. Lundi 9 h et mardi 19 h sont passés : l’hydre des réunions et le minotaure du sport restent dessinés à l’or sur le mur. Mercredi 14 h, en cours, le sphinx des formations ; jeudi 10 h, le dragon ; vendredi 12 h, le crapaud des repas ; samedi 18 h, les gobelins des sorties. La niche de dimanche est vide.', true)}
  <h2 class="hv-titre">Sept jours,
sept niches</h2>
  <p class="hv-texte">Semaine d’exemple. Lundi et mardi sont faits, mercredi est en cours, dimanche est libre.</p>
</div></section>

<section class="affiche hv-herse" data-tete="#fff"><div class="feuille">
  ${fond('herse', 'Garder la main, en lettres de lumière derrière une herse. Un parchemin y est accroché : proposition, jeudi 14 h, appel. Huit clés de laiton pendent aux barreaux.')}
  <h2 class="sr">Garder la main</h2>
  <div class="hv-pied"><p class="hv-texte">Ce qu’un agent IA écrit arrive comme une proposition, à accepter ou à refuser. Seuls des agents de confiance écrivent en direct, pour quelques types d’entrées.</p>
  <p class="hv-texte"><b>Huit clés, huit outils MCP.</b> Qui ouvre quoi : 144 cas de droits, tous couverts par des tests.</p></div>
</div></section>

<section class="affiche hv-camp" data-tete="#fff"><div class="feuille">
  ${fond('camp', 'Le chevalier assis près d’un feu de camp, la journée finie')}
  <h2 class="hv-titre"><span>Demain,</span> <span>9 h</span></h2>
  <div class="hv-pied"><p class="hv-texte">1 929 tests automatiques réussis à la mise en service du serveur, 9 non exécutés.</p>
  <div class="cartel"></div></div>
</div></section>`;

export const monter = serie({ '.demo-hivezo': () => import('../demos/hivezo.js') });
