/* La chambre telle que la photo la montre : le point de vue, le soleil de 19 h 30 et les meubles en boîtes.
   Une boîte : [x mini, y mini, z mini, x maxi, y maxi, z maxi], en dizaines de centimètres. */
export const VUE = { position: [2.2, 9.2, 11.5], cible: [2, 4.1, -9], angle: 58 };
export const SOLEIL = { position: [20.72, 49.53, -57.79], cible: [1.4, 3.2, -9], angle: .094, couleur: '#ffb05a' };
const MEUBLES = [
  [-14.5, 7, -13, -2.5, 7.4, -7],           // bureau
  [-3, 0, -12.8, -2.6, 7, -7.2],
  [-5.35, 0, -12.5, -3.45, 4.4, -8.3],      // tour de l'ordinateur
  [8, 0, -13, 13.6, 4.6, -8.6],             // meuble de la télé
  [8.2, 4.6, -12.8, 13.4, 9.4, -8.95],
  [-.4, 0, -13, 7.2, .6, -12.6],            // seuil de la fenêtre
  [6.4, 0, 1.4, 12, 3.4, 6.4],              // pouf
];
export const OMBRES = MEUBLES;
export const BOITES = [...MEUBLES,
  [-20, -1, -17, 20, 30, -13],              // mur du fond
  [-14, 0, -13, -7, 5, 14],                 // lit et chaise
  [-14, -1, 4.6, 14, 40, 9], [12.5, -1, -13, 16, 40, 9], [-12, 9.5, -13, -7, 40, 9],
  [-14, -1, -2.4, -2.2, 40, 9], [3.6, -1, -1.2, 14, 40, 9], // le tas ne roule ni sous le texte, ni sous les boutons
];
