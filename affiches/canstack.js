/* Canstack : un coin de rue vers 2005, puis la chambre où tout s'entasse. Six affiches ; chacune monte en poussant une rangée de canettes. */
import { serie } from './serie.js';

const img = n => new URL(`./canstack/${n}.webp`, import.meta.url).href;
const fond = (n, alt) => `<picture><source media="(max-width:719px),(max-aspect-ratio:4/5)" srcset="${img(`${n}-haut`)}"><img class="cs-fond" src="${img(`${n}-large`)}" alt="${alt}" loading="lazy" decoding="async"></picture>`;
const HEURES = [['7 h', 'matin'], ['13 h', 'jour'], ['19 h <i>30</i>', 'dore'], ['23 h <i>30</i>', 'nuit']];
const PHRASE = 'La chambre vit à l’heure du téléphone.';

export const html = `
<section class="affiche cs-arrivee" data-tete="#fff"><div class="feuille">
  <div class="cs-chute" aria-hidden="true">${['goblin', 'pow', 'escargot', 'levier', 'lazy'].map(n => `<img class="cs-${n}" src="${img(`chute-${n}`)}" alt="">`).join('')}</div>
  <h2 class="cs-titre"><span>Une boisson</span> <span>énergisante bue,</span> <span>une canette</span> <span>qui tombe.</span></h2>
</div></section>

<section class="affiche cs-mur" data-tete="#1b1016"><div class="feuille">
  <div class="cs-cadre">${fond('mur', 'La vitrine du distributeur vue de face : des rangées de canettes, et deux rangées où les lettres FAUSSES MARQUES sont rangées dans les cases')}
  <h2 class="sr">Fausses marques</h2>
  <p class="cs-texte">Goblin, Escargot Pressé, Levier : des boissons parodiques. Les vrais noms et logos pourraient faire refuser l’app des boutiques.</p></div>
</div></section>

<section class="affiche cs-jouer" data-tete="#ffe9c4"><div class="feuille">
  <img class="cs-chambre" src="${img('chambre')}" alt="Une chambre d’adolescent vers 2005 au soleil couchant : bureau, ordinateur, télé, lumière à travers les stores" loading="lazy" decoding="async">
  <h2 class="cs-titre">Ça <span>tombe</span></h2>
  <div class="demo-canstack"></div>
  <p class="cs-texte">Chaque +1 fait tomber une canette dans la chambre. <span class="cs-geste">Attrapez-en une pour bousculer le tas.</span></p>
</div></section>

<section class="affiche cs-heures" data-tete="#141a44"><div class="feuille">
  <h2 class="sr">${PHRASE}</h2>
  <div class="cs-bandes">${HEURES.map(([h, n]) => `<div class="cs-${n}"><img src="${img(`heure-${n}`)}" alt="La chambre et son tas de canettes à ${h.replace(/<\/?i>/g, '')}" loading="lazy" decoding="async"><span class="cs-titre" aria-hidden="true">${PHRASE}</span><b>${h}</b></div>`).join('')}</div>
</div></section>

<section class="affiche cs-sons" data-tete="#1b1016"><div class="feuille">
  <div class="cs-dit"><h2 class="cs-titre"><span>Dix-huit</span> <span>vrais bruits</span></h2>
  <p class="cs-texte">Les bruits fabriqués par ordinateur sonnaient faux. Des enregistrements libres de droits, choisis à l’oreille, les ont remplacés.</p>
  <p class="cs-texte cs-geste">En voici six : appuyez pour écouter.</p></div>
  <div class="demo-canstack-sons"></div>
</div></section>

<section class="affiche cs-fin" data-tete="#fff1d8"><div class="feuille">
  <h2 class="cs-titre"><span>Monde web,</span> <span>coquille native</span></h2>
  <img class="cs-telephone" src="${img('telephone')}" alt="Un téléphone dressé : la chambre est dans son écran, et les canettes en débordent sur le sol" loading="lazy" decoding="async">
  <p class="cs-texte">La rue, la chambre et le tas sont une page web en Three.js. Expo l’embarque dans une app Android.</p>
  <div class="cartel"></div>
</div></section>`;

export const monter = serie({ '.demo-canstack': () => import('../demos/canstack.js'), '.demo-canstack-sons': () => import('../demos/canstack-sons.js') });
