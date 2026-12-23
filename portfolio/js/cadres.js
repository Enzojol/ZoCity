/* Le cadrage de chaque monde dans sa dalle : centre x, y dans le décor 16:9 (0..1) et part de sa hauteur montrée.
   La largeur suit le rapport de la dalle, .75. Les bas-reliefs sont recadrés sur ces valeurs, avec 8 % de marge de chaque côté. */
export const CADRES = {
  gymzo: [.5, .27, .49],
  hivezo: [.642, .615, .68],
  'nox-sereo': [.5, .37, .66],
  zocity: [.565, .462, .745],
  'last-track': [.5, .39, .66],
  quizzo: [.502, .42, .76],
  photozo: [.505, .4, .76],
  skills: [.53, .45, .88],
  canstack: [.502, .425, .68],
};
export const MARGE = 1.16;

/* Le haut du bas-relief reste à l'état de bloc, comme une sculpture inachevée : le texte gravé y trouve un fond calme.
   Hauteur, depuis le haut de la dalle, où le bloc est nu, puis où la sculpture est entière ; force sur le plâtre, force sur le monde découvert. */
export const BLOC = {
  gymzo: [.04, .17, .35, .3],
  hivezo: [.15, .31, 1, .7],
  'nox-sereo': [.14, .27, 1, .95],
  zocity: [.1, .2, 0, 0],
  'last-track': [.1, .2, 0, 0],
  quizzo: [.12, .25, .94, .8],
  photozo: [.13, .25, .9, .7],
  skills: [.13, .22, .96, .9],
  canstack: [.17, .29, .96, .92],
};
