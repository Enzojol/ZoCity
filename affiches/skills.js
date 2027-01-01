// Page Skills : un rayon de jeux vidéo de 1985. La cartouche est une fiche de méthode, la console est Claude.
import { serie } from './serie.js';

const img = n => new URL(`./skills/${n}.webp`, import.meta.url).href;
const couches = f => ['vis', 'dos', 'carte', 'face', 'etiquette'].map(n => `<img class="k-${n}" src="${img(`${f}-${n}`)}" alt="" loading="lazy" decoding="async">`).join('');

/* Chaque trait finit par un point posé sur la pièce qu'il nomme */
const fils = (cadre, ...d) => `<svg viewBox="${cadre}" aria-hidden="true">${d.map(([a, b, x, y]) => `<path d="M${a} ${b}L${x} ${y}"/><circle cx="${x}" cy="${y}"/>`).join('')}</svg>`;

/* Trois vraies lignes de skills/proxmox-ops/SKILL.md ; la fin de chaque ligne ne tient que sur un écran large */
const REGLE = [
  ['1. Safety net when relevant', ': destructive and config changes need a fresh snapshot or a verified recent backup.'],
  ['2. Show the exact operation', ': the full API call (method + path + body) or the exact shell command, before running it.'],
  ['3. Explicit user confirmation', ' on that exact operation. A yes to "restart the VM?" is not a yes to `qm stop`.'],
];

/* Essais réussis avec, sans, sur combien. Au-delà de vingt, la barre est continue. */
const ESSAIS = [['proxmox-ops', 10, 0, 12, '4 pièges × 3 essais'], ['tailscale-ops', 12, 3, 12, '4 pièges × 3 essais'], ['fandom-kb', 98, 82, 100, '21 questions × 3'], ['lasttrack', 9, 4, 15, '15 cas, 3 essais par cas']];
const barre = (n, t) => t > 20 ? `<i class="sk-barre pleine" style="--v:${n}%"></i>` : `<i class="sk-barre">${[...Array(t)].map((_, i) => `<i${i < n ? ' class="on"' : ''} style="--i:${i}"></i>`).join('')}</i>`;
const note = (n, t) => t === 100 ? `${n}<small> %</small>` : `${n}<small>/${t}</small>`;

export const html = `
<section class="affiche sk-arrivee" data-tete="#fff4d9"><div class="feuille">
  <div class="sk-fiche">
    <ol class="sk-listing" lang="en" aria-label="Extrait de la fiche proxmox-ops">${REGLE.map(([a, b]) => `<li><b>${a}</b><span>${b}</span></li>`).join('')}</ol>
    <h2><span>La méthode est</span> <span>dans la cartouche.</span></h2>
    <p>Une skill est une fiche écrite pour Claude. Il l’ouvre quand la tâche la demande, il y lit comment faire et quand s’arrêter.</p>
  </div>
</div></section>

<section class="affiche sk-jouer" data-tete="#1b1430"><div class="feuille">
  <div class="sk-invite"><h2>Attrapez une cartouche.</h2><p>La même demande, sans la fiche puis avec.</p></div>
  <div class="demo demo-skills"></div>
</div></section>

<section class="affiche sk-dedans" data-tete="#1b1430"><div class="feuille">
  <h2>1<i> </i>098 mots</h2>
  <p class="sk-total">C’est ce que Claude lit en ouvrant <span>proxmox-ops.</span></p>
  <div class="sk-eclate couche" role="img" aria-label="La cartouche proxmox-ops démontée : étiquette, coque, carte électronique, fond, vis">${couches('l')}${fils('0 0 1000 565', [100, 205, 100, 268], [392, 78, 470, 178], [548, 92, 548, 214], [694, 402, 606, 356])}</div>
  <div class="sk-eclate debout" role="img" aria-label="La cartouche proxmox-ops démontée : étiquette, coque, carte électronique, fond, vis">${couches('p')}${fils('0 0 1000 1900', [895, 185, 690, 265], [895, 760, 520, 985], [895, 1180, 770, 1080], [895, 1500, 610, 1190])}</div>
  <dl class="sk-legendes">
    <div class="g-description"><dt>Description</dt><dd>Claude la connaît d’avance. Elle dit quand ouvrir la fiche.</dd></div>
    <div class="g-methode"><dt>SKILL.md</dt><dd>La méthode, lue en entier à l’ouverture.</dd></div>
    <div class="g-references"><dt>10 références</dt><dd>Lues au cas par cas.</dd></div>
    <div class="g-scripts"><dt>3 scripts</dt><dd>Installer, contrôler l’état, retenir une commande risquée.</dd></div>
  </dl>
</div></section>

<section class="affiche sk-duel" data-tete="#fff4d9"><div class="feuille">
  <div class="sk-sans"></div>
  <h2><span>Avec</span> <span class="sr">ou</span> <span>sans</span></h2>
  <div class="sk-console" role="img" aria-label="La même console, à gauche avec sa cartouche, à droite la fente vide"><i style="background-image:url(${img('avec')})"></i><i style="background-image:url(${img('sans')})"></i></div>
  <ul class="sk-scores">${ESSAIS.map(([n, a, s, t, p]) => `<li><b>${n}</b>${barre(a, t)}<span class="a"><span class="sr">avec la fiche : </span>${note(a, t)}</span><span class="s"><span class="sr">sans : </span>${note(s, t)}</span>${barre(s, t)}<em>${p}</em></li>`).join('')}</ul>
  <p class="sk-portee">Essais ou cas réussis ; score moyen pour <span class="uni">fandom-kb</span> (réponse partielle : un demi-point). Petits tests maison, publiés avec le code.</p>
</div></section>

<section class="affiche sk-fin" data-tete="#fff4d9"><div class="feuille">
  <picture><source media="(max-width:719px),(max-aspect-ratio:4/5)" srcset="${img('etagere-p')}"><img src="${img('etagere-l')}" alt="Une étagère : les cinq cartouches, l’adaptateur garde-fou" loading="lazy" decoding="async"></picture>
  <h2 class="sr">Cinq cartouches et un garde-fou</h2>
  <div class="sk-carte"><p class="sk-petites"><span><b>/homelab</b> vérifie les connexions.</span> Le <b>garde-fou</b> demande l’accord avant <span>les commandes destructrices qu’il reconnaît</span><i>les suppressions qu’il reconnaît</i>. Testé sur 108 cas.</p><div class="cartel"></div></div>
</div></section>`;

export const monter = serie({ '.demo-skills': () => import('../demos/skills.js') });
