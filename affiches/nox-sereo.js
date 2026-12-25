// Page Nox Sereo : une nuit gravée, de la chambre au lever du soleil.
import { serie } from './serie.js';
import { astre } from './nox-sereo/planches.js';

const img = n => new URL(`./nox-sereo/${n}`, import.meta.url).href;
const SCEAUX = [['souffle', 'Le souffle', 'un ronflement'], ['parole', 'La parole', 'quelques mots'], ['eclat', 'L’éclat', 'une toux'], ['dehors', 'Le dehors', 'un bruit de la rue']];
const plateau = (cle, nom, sort) => `<div class="ns-plateau ns-${cle}"><img src="${img(`plat-${cle}.webp`)}" alt="" width="620" height="806" loading="lazy" decoding="async"><p><b>${nom}</b> ${sort}</p></div>`;

export const html = `
<!-- Le ciel, la lune et le nom sont peints derrière par le site : l'affiche n'apporte que la chambre -->
<section class="affiche ns-arrivee" data-tete="#f6ecd6"><div class="feuille">
  <div class="ns-dormeur" role="img" aria-label="Un dormeur dans son lit, vu de profil"></div>
  <div class="ns-chevet" role="img" aria-label="Un téléphone posé sur une table de chevet"></div>
  <h2 class="ns-banderole"><svg class="ns-longue" viewBox="0 0 640 232" role="img" aria-label="Le téléphone écoute la nuit, au matin il la raconte.">
    <g stroke="#17100f" stroke-width="3" stroke-linejoin="round"><path fill="#b99a5e" d="M40 128 6 150l24 18-14 34 66-30 4-44ZM600 104l34-22-24-18 14-34-66 30-4 44Z"/><path fill="#8d6f3f" d="M40 128l46 0-4 40ZM600 104l-46 0 4-40Z"/>
    <path fill="#f3e7cc" d="M40 40Q190 8 320 34T600 16V104V178Q450 206 320 182T40 206Z"/></g>
    <path fill="none" stroke="#17100f" stroke-width="1.4" d="M40 46l22-4M40 56l34-5M40 66l24-3M40 76l38-4M40 88l22-2M40 100l30-2M40 112l24-1M40 124l36-2M40 136l22-1M40 148l32-2M40 160l22-1M40 172l36-4M40 184l24-3M600 28l-24 4M600 40l-36 5M600 52l-22 3M600 64l-32 4M600 76l-24 2M600 88l-38 3M600 100l-22 1M600 112l-34 2M600 124l-22 1M600 136l-32 2M600 148l-24 2M600 160l-36 4M600 172l-22 3"/>
    <g aria-hidden="true"><path id="ns-l1" fill="none" d="M84 98Q200 70 320 92T572 78"/><path id="ns-l2" fill="none" d="M84 160Q200 132 320 154T572 140"/>
    <text class="ns-ecrit"><textPath href="#ns-l1" startOffset="50%" text-anchor="middle">Le téléphone écoute la nuit,</textPath></text><text class="ns-ecrit"><textPath href="#ns-l2" startOffset="50%" text-anchor="middle">au matin il la raconte.</textPath></text></g>
  </svg><svg class="ns-haute" viewBox="0 0 300 320" role="img" aria-label="Le téléphone écoute la nuit, au matin il la raconte.">
    <g stroke="#17100f" stroke-width="3.4" stroke-linejoin="round"><path fill="#b99a5e" d="M22 206Q58 236 30 268Q8 292-38 312Q36 316 70 278Q96 246 78 210Z"/><path fill="#8d6f3f" d="M214 16Q236-20 292-26L276-4L296 14L288 34Z"/>
    <path fill="#f3e7cc" d="M14 20Q80 2 150 14T288 8Q296 60 288 112T290 214Q220 230 150 218T14 226Q6 172 14 122T14 20Z"/></g>
    <path fill="none" stroke="#17100f" stroke-width="1.5" d="M16 30l13 -2M288 26l-9 2M16 42l8 -2M288 38l-15 2M16 54l17 -2M288 50l-8 2M16 66l9 -2M288 62l-12 2M16 78l13 -2M288 74l-9 2M16 90l6 -2M288 86l-6 2M16 102l6 -2M288 98l-6 2M16 114l9 -2M288 110l-12 2M15 126l13 -2M288 122l-9 2M13 138l8 -2M288 134l-15 2M12 150l17 -2M289 146l-8 2M11 162l9 -2M289 158l-12 2M10 174l13 -2M289 170l-9 2M11 186l8 -2M289 182l-15 2M12 198l17 -2M289 194l-8 2M14 210l9 -2M289 206l-12 2M52 240l22-6M50 252l28-4M44 264l30-2M32 276l34 2M18 288l36 4"/>
    <g class="ns-ecrit" text-anchor="middle" aria-hidden="true"><text x="151" y="57">Le téléphone</text><text x="151" y="105">écoute la nuit,</text><text x="151" y="153">au matin</text><text x="151" y="201">il la raconte.</text></g>
  </svg></h2>
</div></section>

<section class="affiche ns-chambre" data-tete="#f1e4c8"><div class="feuille">
  <div class="ns-vue"><img src="${img('chambre.webp')}" alt="De nuit, un dormeur. Les ondes de son souffle courent sur le drap jusqu’au téléphone posé sur la table de chevet." width="1640" height="1312"><i class="ns-onde" aria-hidden="true"></i></div>
  <div class="ns-dit">
    <h2 class="ns-titre">Il écoute.</h2>
    <p class="ns-texte">Pas de montre au poignet. Le téléphone reste près du lit et analyse les sons sur place.</p>
    <p class="ns-texte">La version par défaut n’a pas accès au réseau.</p>
  </div>
</div></section>

<section class="affiche ns-sceaux" data-tete="#17100f"><div class="feuille">
  <ul>${SCEAUX.map(([c, n, d], i) => `<li style="--i:${i}"><div class="ns-pend"><img src="${img(`sceau-${c}.webp`)}" alt="" width="620" height="620" loading="lazy" decoding="async"><p><b>${n}</b> <span>${d}</span></p></div></li>`).join('')}</ul>
  <div class="ns-charte"><h2 class="ns-titre">Quatre bruits de la nuit</h2><p class="ns-texte">Un modèle embarqué dans le téléphone reconnaît les sons et leur donne un signe.</p></div>
</div></section>

<section class="affiche ns-jouer" data-tete="#f6ecd6"><div class="feuille">
  <h2 class="ns-titre">Traversez la nuit</h2>
  <div class="demo demo-nox-sereo"></div>
</div></section>

<section class="affiche ns-balance" data-tete="#f1e4c8"><div class="feuille">
  <div class="ns-pesee"><img class="ns-fleau" src="${img('fleau.webp')}" alt="Une balance d’or penche du côté de 0,76, contre 0,64." width="1500" height="338" loading="lazy" decoding="async">${plateau('a', 'YAMNet', 'gardé')}${plateau('b', 'CED-tiny', 'écarté')}</div>
  <div class="ns-dit">
    <h2 class="ns-titre">Mesurer, puis choisir</h2>
    <p class="ns-texte">Deux modèles, les mêmes sons. Le poids est la précision moyenne sur le ronflement. YAMNet calcule aussi presque trois fois plus vite, mesuré sur un ordinateur portable.</p>
  </div>
</div></section>

<section class="affiche ns-gratte" data-tete="#17100f"><div class="feuille">
  <div class="ns-cent"><img src="${img('cent.webp')}" alt="Un 100 enluminé d’or, à moitié gratté au couteau" width="1560" height="919" loading="lazy" decoding="async"><img class="ns-couteau" src="${img('grattoir.webp')}" alt="" width="1200" height="300" loading="lazy" decoding="async"></div>
  <div class="ns-dit">
    <h2 class="ns-titre">Pas de note plutôt qu’une fausse note</h2>
    <p class="ns-texte">Une session rejouée de treize minutes affichait 100&nbsp;sur&nbsp;100, sur le seul ressenti. Désormais, sans repos estimé, la note disparaît et chaque composante dit pourquoi.</p>
  </div>
</div></section>

<section class="affiche ns-fin" data-tete="#17100f"><div class="feuille">
  <div class="ns-sol" role="img" aria-label="Le soleil de l’application ouvre les yeux">${astre('soleil-fin')}</div>
  <img class="ns-pays" src="${img('pays.webp')}" alt="" width="1700" height="614" loading="lazy" decoding="async">
  <div class="ns-dit"><h2 class="ns-titre">Au matin, tout est écrit.</h2>
  <p class="ns-texte"><b>9,8 fausses alertes par heure</b>, contre 31,5 avec les premiers seuils. Mesuré sur huit nuits de synthèse, sans ventilateur.</p></div>
  <div class="ns-feuillet"><div class="cartel"></div></div>
</div></section>`;

export const monter = serie({ '.demo-nox-sereo': () => import('../demos/nox-sereo.js') });
