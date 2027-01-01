// Le plan de la ville et ses huit lieux, repris du registre de ZoCity (src/city/places.ts et layout.ts).
export const PLAN = {
  fond: [[2,-17.55,-9.55,"#d4d0de"],[1,-14.45,-9.55,"#c4cdd8"],[10,-9.55,-9.55,"#d9bbbf"],[3,-6.45,-9.55,"#c8d1db"],[17,-1.55,-9.55,"#ddbeb5"],[8,1.55,-9.55,"#e4cfc8"],[4,1.55,-6.45,"#cfc3d7"],[3,6.45,-9.55,"#cad3dc"],[14,9.55,-9.55,"#cfc3d7"],[17,9.55,-6.45,"#dcd9e4"],[11,-9.55,-1.55,"#c1d3d1"],[13,-6.45,-1.55,"#dbbfc2"],[7,6.45,-1.55,"#cec2d6"],[5,9.55,-1.55,"#e8e2d8"],[4,6.45,1.55,"#dbbfc2"],[18,9.55,1.55,"#bfd2d0"],[11,-1.55,6.45,"#d9d5e1"],[12,1.55,6.45,"#d1c7d9"],[10,1.55,9.55,"#bec6d0"],[4,9.55,6.45,"#c3cbd4"]],
  palmiers: [[-18.5,-4.3,1.353,5.578],[-13.4,0.8,1.44,1.078],[-11.7,2.5,1.248,3.795],[-6.6,7.6,1.59,1.532],[-4.9,9.3,1.113,0.037],[3.1,4.9,1.155,1.126],[3.25,11.2,1.09,1.344],[11.1,-4.9,1.137,3.357],[4.9,-11.1,1.184,1.325],[11.1,-11.1,1.226,3.566]],
  arbres: [[-7.138,-6.774,1.198,1.439],[-6.155,-5.654,1.041,0.704],[-7.146,-7.002,1.092,5.947],[5.852,6.562,1.374,1.998],[6.856,6.88,1.393,4.995],[6.38,7.199,1.011,2.182],[-18.9,-5.4,1.1,1.954],[-13.1,-5.4,1.1,0.057],[-18.9,-2.8,1.1,5.321],[2.388,0.739,1.274,0.694],[1.166,2.211,1.294,0.67],[-0.739,2.388,1.013,3.291],[2.211,-1.166,1.289,0.139]],
  parasols: [[-6.943,6.84,"#ffe14d",1.509],[-12.32,1.813,"#ff9ec2",3.836],[-13.231,0.43,"#ffe14d",2.894],[-10.512,3.368,"#ff9ec2",3.266],[-4.93,8.036,"#ffffff",1.608]],
  lampes: [[-19.15,-11.15],[-12.85,-11.15],[-19.15,-4.85],[-12.85,-4.85],[-11.15,-11.15],[-4.85,-11.15],[-4.85,-4.85],[-3.15,-11.15],[3.15,-11.15],[-3.15,-4.85],[4.85,-11.15],[11.15,-11.15],[11.15,-4.85],[-4.85,-3.15],[-11.15,3.15],[-4.85,3.15],[-3.15,-3.15],[3.15,-3.15],[3.15,3.15],[4.85,-3.15],[11.15,-3.15],[4.85,3.15],[11.15,3.15],[-3.15,4.85],[3.15,4.85],[3.15,11.15],[4.85,4.85],[11.15,4.85],[11.15,11.15]],
};

/* l, p : largeur et profondeur du terrain ; h : hauteur du bâtiment ; azimut : le côté d'où on le regarde */
export const SECTIONS = [
  { id: "experience", modele: "tower", nom: "Expériences", titre: ["Expé-","riences"], dit: "Une tour de bureaux, la plus haute de la ville.",
    x: 6.45, z: -6.45, l: 3.1, p: 3.1, h: 7.25, azimut: -0.75, ciel: ["#c06ad8","#f58ab4","#ffc49a"], soleil: "#fff0c2", mer: "#3a1d6e", texte: "#fff4e2" },
  { id: "gymzo", modele: "gym", nom: "Gymzo", titre: ["Gymzo"], dit: "Une salle de sport, pour l’application de musculation.",
    x: -1.55, z: 9.55, l: 3.1, p: 3.1, h: 2, azimut: -0.15, ciel: ["#ff5a3c","#ff8a4a","#ffc46b"], soleil: "#fff0c2", mer: "#c22a5e", texte: "#fff4e2",
    enseignes: [["GYMZO",[0,2.02,1.942],3.1,0.66,"#ff8a4a"]] },
  { id: "zocity", modele: "square", nom: "ZoCity", titre: ["ZoCity"], dit: "La maquette de la ville, posée au milieu de la ville.",
    x: 0, z: 0, l: 5.4, p: 5.4, h: 1.3, azimut: -0.85, ciel: ["#f2769a","#ffa28a","#ffd9a0"], soleil: "#fff4e2", mer: "#1fa7b8", texte: "#23104a" },
  { id: "opensource", modele: "depot", nom: "Open source", titre: ["Open","source"], dit: "Un dépôt, un voyant par projet publié au-dessus de la porte.",
    x: 9.55, z: 9.55, l: 3.1, p: 3.1, h: 2.2, azimut: 0.35, ciel: ["#ffb52e","#ffc95c","#ffe6a3"], soleil: "#ff6a4a", mer: "#2b4aa8", texte: "#fff4e2",
    enseignes: [["DÉPÔT",[0,2.6,1.43],1.9,0.4,"#ffe0a0"]] },
  { id: "formation", modele: "school", nom: "Formation", titre: ["Formation"], dit: "Une école, son horloge à l’heure du visiteur.",
    x: -16, z: -6.45, l: 6.2, p: 3.1, h: 3.5, azimut: 0.34, ciel: ["#38aaa4","#7fd0c0","#d5f0d4"], soleil: "#ff8a68", mer: "#14526b", texte: "#fff4e2" },
  { id: "competences", modele: "workshop", nom: "Compétences", titre: ["Compé-","tences"], dit: "Un atelier, des étincelles sur l’établi.",
    x: -9.55, z: -6.45, l: 3.1, p: 3.1, h: 2.2, azimut: -0.12, ciel: ["#f0573f","#ff8f5c","#ffc474"], soleil: "#ffeab4", mer: "#5a1546", texte: "#fff4e2",
    enseignes: [["ATELIER",[0,2.34,1.62],2.1,0.44,"#ffd79a"]] },
  { id: "interets", modele: "interests", nom: "Centres d’intérêt", titre: ["Centres","d’intérêt"], dit: "Une librairie et un garage à serveurs, face au ponton.",
    x: -8, z: 1.55, l: 6.2, p: 3.1, h: 1.95, azimut: -0.31, ciel: ["#8a90f0","#b9a4f4","#ffc4d0"], soleil: "#fff0b0", mer: "#1f2a78", texte: "#fff4e2",
    enseignes: [["LIBRAIRIE",[-2.9,3.32,1.42],3,0.48,"#ffdfa8"],["HOMELAB",[2.9,1.86,1.47],2.1,0.34,"#8effd8"]] },
  { id: "contact", modele: "post", nom: "Contact", titre: ["Contact"], dit: "Un bureau de poste, et son antenne qui émet.",
    x: 6.45, z: 9.55, l: 3.1, p: 3.1, h: 3.5, azimut: -0.45, ciel: ["#ff7f5c","#ffa070","#ffd59a"], soleil: "#fff0c2", mer: "#1a8f95", texte: "#fff4e2",
    enseignes: [["POSTE",[0,2.86,1.67],2.1,0.44,"#fff0b0"]] },
];
