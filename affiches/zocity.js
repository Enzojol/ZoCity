// Page ZoCity : la ville miniature en cartes postales et affiches de voyage.
// Les images viennent de scenes/zocity/affiches.py, avec les mêmes bâtiments que le site.
import { serie } from './serie.js';

const img = n => new URL(`./zocity/${n}.webp`, import.meta.url).href;
/* Un drapeau par section, planté sur son bâtiment : nom, pied et haut du mât en pixels du décor (1920 × 1080), couleur, sens */
const DRAPEAUX = [
  ['Formation', 467, 580, 455, '#14777d', 1], ['Compétences', 676, 592, 520, '#cc3522', 1], ['Expériences', 1124, 370, 336, '#5a2a9c', -1], ['Open source', 1482, 684, 520, '#ffc23c', 1],
  ['Contact', 1393, 640, 596, '#ff7f5c', -1], ['Centres d’intérêt', 765, 690, 640, '#4a57c8', -1], ['Gymzo', 1135, 768, 700, '#cf3a5e', 1],
];

export const html = `
<section class="affiche zo-arrivee" data-tete="#2b0f3a"><div class="feuille">
  <div class="zo-drapeaux" aria-hidden="true">${DRAPEAUX.map(([n, x, y0, y1, c, s], i) => `<i style="--x:${x - 960};--y:${y0 - 540};--h:${y0 - y1};--c:${c};--i:${i}" class="${s < 0 ? 'zo-gauche' : ''}${/^(#ffc|#ff7)/.test(c) ? ' zo-clair' : ''}"><b>${n}</b></i>`).join('')}</div>
  <div class="zo-bloc">
    <h2 class="zo-titre"><span>Une ville</span> <span>qui est</span> <span>un portfolio</span></h2>
    <p class="zo-texte">Huit lieux, huit sections à ouvrir.</p>
  </div>
</div></section>

<section class="affiche zo-poste" data-tete="#2b0f3a"><div class="feuille">
  <div class="zo-soleil" aria-hidden="true"></div>
  <h2 class="zo-titre">Contact</h2>
  <img src="${img('poste')}" alt="Le bureau de poste de ZoCity entre deux palmiers, au soleil couchant" width="1900" height="1239">
  <p class="zo-texte">La page de contact est un bureau de poste. La formation se lit à l’école, les compétences à l’atelier.</p>
</div></section>

<section class="affiche zo-main" data-tete="#fff4e2"><div class="feuille">
  <h2 class="zo-titre">Soulevez <span>un bâtiment.</span></h2>
  <div class="demo demo-zocity"></div>
</div></section>

<section class="affiche zo-peinte" data-tete="#2b0f3a"><div class="feuille">
  <img class="zo-fond" src="${img('peinte')}" alt="La ville en plâtre nu ; un large pinceau y passe une bande de crépuscule" width="2200" height="2200" loading="lazy" decoding="async">
  <h2 class="zo-titre">La lumière <span>est peinte.</span></h2>
  <p class="zo-texte">Calculés en direct, les effets d’éclairage et de flou coûtaient environ 28&nbsp;ms par image sur un M4&nbsp;Pro. La lumière est donc calculée d’avance dans Blender, puis rangée dans les textures.</p>
</div></section>

<section class="affiche zo-essais" data-tete="#2b0f3a"><div class="feuille">
  <picture><source media="(max-width:719px),(max-aspect-ratio:4/5)" srcset="${img('essais-p')}"><img class="zo-fond" src="${img('essais-l')}" alt="Trois maquettes sur un escalier rose : un théâtre de papier, un bureau, la ville" width="2300" height="1438" loading="lazy" decoding="async"></picture>
  <h2 class="zo-titre">Trois essais</h2>
  <p class="zo-texte">Une scène illustrée en parallaxe, puis un bureau en 3D. La ville est la troisième version, en novembre 2026.</p>
</div></section>

<section class="affiche zo-fin" data-tete="#fff4e2"><div class="feuille">
  <div class="zo-baie" role="img" aria-label="Les neuf modèles de la ville autour d’une baie, la nuit : les lettres lumineuses posées dessus écrivent portfolio"></div>
  <div class="zo-rue" role="img" aria-label="Les neuf modèles de la ville sur deux quais, la nuit : les lettres lumineuses posées dessus écrivent portfolio">${[...'PORTFOLIO'].map((l, i) => `<i style="--i:${i}"></i>`).join('')}</div>
  <div class="zo-bas">
    <p class="zo-poids"><b>2,6 Mo</b> <span>pour les neuf modèles 3D, lumière comprise. Le plafond est de 3&nbsp;Mo, vérifié à chaque build.</span></p>
    <div class="cartel"></div>
  </div>
</div></section>`;

export const monter = serie({ '.demo-zocity': () => import('../demos/zocity.js') });
