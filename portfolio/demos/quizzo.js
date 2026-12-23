// Le jeu télévisé des affiches Quizzo : quatre questions sur l'app, et une carte qui monte
// d'un niveau à chaque bonne réponse, ou retombe au premier, comme dans la répétition espacée.

// sujet : ce que la touche annonce au repos ; fait : ce qu’elle affiche au bilan
const QUESTIONS = [
  { sujet: 'Les questions', fait: '120 questions', q: 'Combien de questions contient Quizzo\u00a0?', r: ['120', '60', '500', '1\u00a0000'],
    dit: '60 QCM corrigés et 60 questions d’examen blanc.' },
  { sujet: 'Sans réseau', fait: 'Marche sans réseau', q: 'Sans réseau, que fait l’app\u00a0?', r: ['Elle marche pareil', 'Elle attend', 'Elle veut un compte', 'Elle se bloque'],
    dit: 'Tout est dans le téléphone, sans compte ni serveur.' },
  { sujet: 'Deux apps', fait: 'Fichiers partagés', q: 'iPhone et Android\u00a0: d’où viennent les questions\u00a0?', r: ['Des mêmes fichiers', 'D’un serveur', 'D’un compte en ligne', 'De deux saisies'],
    dit: 'Les deux apps lisent le même dossier de questions.' },
  { sujet: 'L’examen blanc', fait: '120 minutes d’examen', q: 'Examen blanc\u00a0: 60 questions en combien de temps\u00a0?', r: ['120 minutes', '30 minutes', '60 minutes', '90 minutes'],
    dit: 'Deux minutes par question, une note sur 1\u00a0000.' },
];
const JOURS = [1, 3, 7, 14, 30];
const DUREE = 20;
const LETTRES = 'ABCD';

// Les ampoules du Q, en % de la pièce rendue (voir lettre() dans scenes/quizzo/affiches.py),
// dans le sens horaire à partir du haut : le compte à rebours les éteint par la fin.
const AMPOULES = (() => {
  const en = (r, t, a) => ({ a, x: (50 + r * Math.cos(t) / .024).toFixed(2), y: (50 - r * Math.sin(t) / .024).toFixed(2) });
  const tour = [...Array(26).keys()].map(i => (i + .5) * 360 / 26)
    .filter(d => Math.abs(d - 318) >= 10).map(d => en(.94, d * Math.PI / 180, (450 - d) % 360));
  const queue = [...Array(5).keys()].map(i => en(.63 + i * .17, -42 * Math.PI / 180, 132));
  return [...tour, ...queue].sort((p, q) => p.a - q.a);
})();
const masque = liste => liste.map(p => `radial-gradient(4.8% 4.8% at ${p.x}% ${p.y}%, #000 72%, transparent)`).join();
const image = n => new URL(`../affiches/quizzo/${n}.webp`, import.meta.url).href;
const jours = n => `${JOURS[n - 1]}\u00a0jour${n > 1 ? 's' : ''}`;

const html = `
<div class="qz-jeu" data-etat="repos">
  <div class="qz-mur" aria-hidden="true"><img src="${image('mur')}" alt="" width="1520" height="1360"></div>
  <p class="qz-titre"></p>
  <div class="qz-lettre" aria-hidden="true">
    <img src="${image('q-eteint')}" alt="" width="1100" height="1100">
    <img class="qz-feux" src="${image('q-allume')}" alt="" width="1100" height="1100">
    <img class="qz-feux qz-impairs" src="${image('q-allume')}" alt="" width="1100" height="1100">
  </div>
  <div class="qz-ecran" aria-live="polite" aria-atomic="true"></div>
  <p class="qz-chrono" aria-hidden="true"></p>
  <button type="button" class="qz-buzzer">
    <img src="${image('buzzer')}" alt="" width="760" height="600">
    <img class="qz-enfonce" src="${image('buzzer-bas')}" alt="" width="760" height="600">
    <span class="qz-ordre"></span>
  </button>
  <div class="qz-pupitre" role="group" aria-label="Les quatre réponses">
    ${[...LETTRES].map((l, i) => `<button type="button" class="qz-touche" data-i="${i}"><b>${l}</b><span></span></button>`).join('')}
  </div>
  <div class="qz-niveaux" role="img">
    <p>Niveau de la carte</p>
    <ol>${JOURS.map((_, i) => `<li><b>${i + 1}</b><span>${jours(i + 1)}</span></li>`).join('')}</ol>
    <i class="qz-carte">Q</i>
  </div>
</div>`;

const melange = n => {
  const l = [...Array(n).keys()];
  for (let i = n - 1; i > 0; i--) { const j = Math.random() * (i + 1) | 0; [l[i], l[j]] = [l[j], l[i]]; }
  return l;
};

export function monter(el, { calme = false } = {}) {
  el.innerHTML = html;
  const $ = s => el.querySelector(s);
  const jeu = $('.qz-jeu'), ecran = $('.qz-ecran'), titre = $('.qz-titre'), buzzer = $('.qz-buzzer'), ordre = $('.qz-ordre');
  const feux = $('.qz-feux'), impairs = $('.qz-impairs'), chrono = $('.qz-chrono'), niveaux = $('.qz-niveaux'), carte = $('.qz-carte');
  const touches = [...el.querySelectorAll('.qz-touche')], marches = [...el.querySelectorAll('.qz-niveaux li')];
  let etat = 'repos', n = 0, niveau = 1, allumees = 0, file = [0, 1, 2, 3], reussies = [], ordreR = [], reste = DUREE, avant = 0, image_ = 0, visible = false;

  const placer = v => {
    niveau = v;
    marches.forEach((m, i) => m.classList.toggle('qz-atteint', i < v));
    jeu.style.setProperty('--niveau', v - 1);
    niveaux.setAttribute('aria-label', `Niveau de la carte : ${v} sur 5, revue dans ${jours(v)}`);
  };
  const etatDe = e => { etat = e; jeu.dataset.etat = e; };
  const dire = (contenu) => { ecran.innerHTML = contenu; };
  const bouton = texte => { ordre.textContent = texte; buzzer.setAttribute('aria-label', texte); };

  /* Un masque d'un disque par ampoule : aucune n'est jamais coupée en deux */
  const eclairer = (a, b = []) => { feux.style.maskImage = a ? masque(a) : ''; impairs.style.maskImage = masque(b); impairs.hidden = !b.length; };
  const courir = () => eclairer(AMPOULES.filter((_, i) => i % 2 === 0), AMPOULES.filter((_, i) => i % 2));
  const reinitialiser = () => touches.forEach((b, i) => { b.className = 'qz-touche'; b.removeAttribute('aria-disabled'); b.removeAttribute('aria-label'); b.querySelector('b').textContent = LETTRES[i]; });

  /* Le compte à rebours : les ampoules s'éteignent une à une autour de la question */
  const tic = t => {
    image_ = 0;
    if (etat !== 'question' || !visible || !scene.classList.contains('en-scene')) { avant = 0; return; }
    if (avant) reste -= Math.min(.1, (t - avant) / 1000);
    avant = t;
    if (reste <= 0) return repondre(-1);
    const k = Math.ceil(reste / DUREE * AMPOULES.length);
    if (k !== allumees) eclairer(AMPOULES.slice(0, allumees = k));
    chrono.textContent = `${Math.ceil(reste)}\u00a0s`;
    jeu.classList.toggle('qz-presse', reste <= 5);
    image_ = requestAnimationFrame(tic);
  };
  const scene = el.closest('.affiche'), couvert = new MutationObserver(() => relancer());
  const relancer = () => { if (!calme && !image_ && etat === 'question' && visible) image_ = requestAnimationFrame(tic); };

  const poser = () => {
    const { q, r } = QUESTIONS[file[n]];
    etatDe('question');
    ordreR = melange(4);
    reste = DUREE; avant = 0; allumees = AMPOULES.length;
    eclairer(AMPOULES);
    chrono.textContent = calme ? '' : `${DUREE}\u00a0s`;
    jeu.classList.remove('qz-presse');
    titre.textContent = chrono.dataset.rang = `Question ${n + 1} sur ${QUESTIONS.length}`;
    dire(`<p class="qz-question">${q}</p>`);
    reinitialiser();
    touches.forEach((b, i) => { b.querySelector('span').textContent = r[ordreR[i]]; });
    bouton('Répondez');
    relancer();
  };

  const repondre = choix => {
    if (etat !== 'question') return;
    cancelAnimationFrame(image_); image_ = 0;
    const bon = ordreR.indexOf(0), juste = choix === bon;
    etatDe(juste ? 'juste' : 'faux');
    chrono.textContent = chrono.dataset.rang = '';
    if (juste) courir(); else eclairer(AMPOULES);
    jeu.classList.remove('qz-presse');
    touches.forEach((b, i) => {
      b.setAttribute('aria-disabled', 'true');
      b.classList.toggle('qz-bonne', i === bon);
      b.classList.toggle('qz-mauvaise', i === choix && !juste);
      b.classList.toggle('qz-ecartee', i !== bon && i !== choix);
    });
    reussies[file[n]] = juste;
    const avantNiveau = niveau;
    placer(juste ? Math.min(5, niveau + 1) : 1);
    const { r, dit } = QUESTIONS[file[n]];
    const verdict = juste ? 'Juste' : choix < 0 ? 'Trop tard' : 'Raté';
    const suite = juste ? `La carte passe au niveau\u00a0${niveau}.` : `La carte ${avantNiveau > 1 ? 'retombe' : 'reste'} au niveau\u00a01.`;
    dire(`<p class="qz-verdict${choix < 0 ? ' qz-long' : ''}">${verdict}</p>${juste ? '' : `<p class="qz-reponse">${r[0]}</p>`}<p class="qz-dit">${dit}</p><p class="qz-suite">${suite}</p>`);
    n++;
    bouton(n < QUESTIONS.length ? 'Question suivante' : 'Voir le résultat');
  };

  /* Le pupitre devient le tableau de score : une touche par question, avec ce qu'elle a appris */
  const bilan = () => {
    etatDe('fin');
    courir();
    const total = `${reussies.filter(Boolean).length} sur ${QUESTIONS.length}`;
    titre.textContent = chrono.dataset.rang = total;
    dire(`<p class="qz-mot">Niveau</p><p class="qz-note">${niveau}</p><p class="qz-suite">La carte reviendra dans ${jours(niveau)}.</p>`);
    reinitialiser();
    touches.forEach((b, i) => {
      const { sujet, fait } = QUESTIONS[i], ok = reussies[i];
      b.classList.add(ok ? 'qz-bonne' : 'qz-mauvaise');
      b.setAttribute('aria-disabled', 'true');
      b.setAttribute('aria-label', `${sujet} : ${fait}, ${ok ? 'réussie' : 'ratée'}`);
      b.querySelector('b').textContent = ok ? '✓' : '✕';
      b.querySelector('span').textContent = fait;
    });
    bouton('Rejouer');
  };

  const repos = () => {
    etatDe('repos');
    n = 0; file = [0, 1, 2, 3]; reussies = [];
    eclairer();
    titre.textContent = 'À vous de jouer';
    chrono.dataset.rang = '';
    dire('<p class="qz-grand">4 questions sur Quizzo</p><p class="qz-suite">Buzzez, ou choisissez un sujet</p>');
    reinitialiser();
    touches.forEach((b, i) => { b.querySelector('span').textContent = QUESTIONS[i].sujet; });
    bouton('Commencer');
    placer(1);
  };

  const buzzer_ = e => {
    if (etat === 'question') {
      // pendant une question, le buzzer renvoie l'œil vers le pupitre
      jeu.classList.remove('qz-appel'); void jeu.offsetWidth; jeu.classList.add('qz-appel');
    } else if (etat === 'fin') { repos(); poser(); }
    else if (n < QUESTIONS.length) poser();
    else bilan();
    if (e.detail === 0 && etat === 'question') touches[0].focus({ preventScroll: true });
  };
  const choisir = e => {
    const b = e.currentTarget;
    if (etat === 'repos') {
      // le sujet choisi ouvre la partie, les trois autres suivent
      file = [+b.dataset.i, ...file.filter(i => i !== +b.dataset.i)];
      poser();
      if (e.detail === 0) buzzer.focus({ preventScroll: true });
    } else if (etat === 'question') {
      repondre(+b.dataset.i);
      if (e.detail === 0) buzzer.focus({ preventScroll: true });
    }
  };
  // les touches A à D répondent aussi quand le jeu a le focus
  const clavier = e => {
    const i = LETTRES.indexOf(e.key.toUpperCase());
    if (etat === 'question' && e.key.length === 1 && i >= 0 && !e.metaKey && !e.ctrlKey) { e.preventDefault(); repondre(i); buzzer.focus({ preventScroll: true }); }
  };
  const enfoncer = () => buzzer.classList.add('qz-bas');
  const lacher = () => setTimeout(() => buzzer.classList.remove('qz-bas'), 110);
  const touche = e => { if (e.key === 'Enter' || e.key === ' ') enfoncer(); };

  buzzer.addEventListener('click', buzzer_);
  buzzer.addEventListener('pointerdown', enfoncer);
  buzzer.addEventListener('keydown', touche);
  for (const t of ['pointerup', 'pointercancel', 'pointerleave', 'keyup', 'blur']) buzzer.addEventListener(t, lacher);
  touches.forEach(b => b.addEventListener('click', choisir));
  jeu.addEventListener('keydown', clavier);

  const guet = new IntersectionObserver(([e]) => { visible = e.intersectionRatio > .4; relancer(); }, { threshold: [0, .4, .5] });
  guet.observe(jeu); couvert.observe(scene, { attributes: true, attributeFilter: ['class'] });
  repos();

  return {
    detruire() { cancelAnimationFrame(image_); guet.disconnect(); couvert.disconnect(); el.innerHTML = ''; },
  };
}
