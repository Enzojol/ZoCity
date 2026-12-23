# ZoCity

Ce dépôt contient deux versions de mon portfolio :

- **le site en ligne, [enzojolivet.com](https://enzojolivet.com)**, dans [`portfolio/`](portfolio/README.md) : une pièce
  de plâtre blanc et une dalle de verre pliée par projet, qui prend ses couleurs au survol ;
- **ZoCity, [enzojolivet.com/zocity/](https://enzojolivet.com/zocity/)**, la version précédente, dans le reste du dépôt :
  une ville miniature qui se visite.

[![L'accueil du portfolio](portfolio/partage.jpg)](https://enzojolivet.com)

## Mise en ligne

`npm run build` construit la ville, puis `npm run build:portfolio` assemble le site dans `dist-portfolio/`, la ville sous
`zocity/`, et vérifie que chaque fichier cité existe. À chaque push sur `main`, la CI refait ces étapes et publie ce
dossier sur la branche `dist`.

## La ville

ZoCity est une ville miniature au crépuscule, posée sur un socle au-dessus d'une mer de nuages.
La caméra descend du ciel, puis chaque bâtiment ouvre une section : un marqueur numéroté dessus, un clic, et on
plonge au niveau de la rue. La ville se laisse tourner, approcher, et une fois dans la rue on peut regarder autour de soi.

![La ville à l'arrivée](docs/screenshots/city-arrival.png)

| N° | Lieu                  | Section           |
| -- | --------------------- | ----------------- |
| 1  | Immeuble d'affaires   | Expériences       |
| 2  | Salle de sport        | Gymzo             |
| 3  | Maquette sur la place | ZoCity            |
| 4  | Dépôt                 | Open source       |
| 5  | École                 | Formation         |
| 6  | Atelier               | Compétences       |
| 7  | Librairie et garage   | Centres d'intérêt |
| 8  | Bureau de poste       | Contact           |

| Au niveau de la rue, Gymzo…                         | …et l'immeuble d'affaires                                    |
| --------------------------------------------------- | ------------------------------------------------------------ |
| ![Gymzo](docs/screenshots/city-gymzo.png)           | ![Expériences](docs/screenshots/city-experience.png)         |

Le dépôt range les projets publiés en open source : une pile de caisses et une lampe d'état par projet.

![Le dépôt et le panneau Open source](docs/screenshots/city-depot.png)

## Stack

- React 19, Vite, TypeScript
- Three.js via React Three Fiber (`@react-three/drei`, `@react-three/postprocessing`), Zustand
- Blender piloté par script pour modéliser les bâtiments et cuire leur lumière dans des atlas
- `gltf-transform` pour la compression : les 9 modèles pèsent 2,5 Mo au total
- Polices Unbounded, Instrument Sans et JetBrains Mono servies par le site, sans hébergeur tiers

## Développement

```bash
npm install
npm run dev     # http://localhost:3001/zocity/
npm run build   # vérification des types et build de production
npm run preview # sert le build sur http://localhost:3001/zocity/
npm run lint    # ESLint
npm run bake    # reconstruit les modèles (Blender requis), ou : npm run bake -- gym tower
```

`/zocity/?skip` saute la descente, `/zocity/?texte` ouvre la version texte.

## Architecture

```
blender/
  lib.py            # matériaux, volumes, lumière du crépuscule, bake, export
  models/           # un script par modèle
scripts/bake-city.sh
docs/cv/cv.html     # source du CV ; la commande qui l’imprime en public/cv-enzo-jolivet.pdf est en tête du fichier
public/
  city/             # modèles cuits, un fichier .glb par script
  fonts/            # polices variables et leur licence OFL
  gymzo/            # page statique du projet Gymzo
src/
  city/
    places.ts       # le registre des lieux
    layout.ts       # blocs, lots, terrain, immeubles de fond, mobilier urbain
    buildings.tsx   # éléments vivants des bâtiments : enseignes, néons, animations
    models.ts       # chargement des modèles cuits
    store.ts        # état partagé : phase, lieu ouvert, mouvement réduit, mesures du socle
    Scene.tsx       # toile 3D, lumière, effets d'écran
    scene/          # socle et paysage, rues, lieux et marqueurs, caméra, préparation, et la vie de la ville :
                    # circulation, passants, mouettes, dirigeable
    shaders.ts      # ciel, mer, sol, matériau des modèles cuits
  ui/               # titre, légende, panneaux, écran de chargement
  base.ts           # l’adresse de la ville, /zocity/
  static/page.ts    # version texte, écrite dans le HTML au build
  data/content.ts   # contenu éditorial, source unique de la ville et de la version texte
vite.config.ts      # écrit la version texte dans le HTML, sépare le moteur 3D du code du site
```

### Ajouter un lieu

Une entrée dans `src/city/places.ts` suffit : elle réserve des lots sur la grille, et les immeubles de fond, le
marqueur, la légende, la caméra et le panneau suivent. La vue de rue est calculée à partir du terrain et de la
hauteur ; on ne la règle à la main que si un voisin gêne le cadre. Un projet occupe un lot comme n'importe quel immeuble : c'est
son style et son marqueur qui le distinguent, pas sa taille. Tous les modèles partagent la même échelle.

Un bâtiment neuf demande en plus son script dans `blender/models/`, son nom dans `scripts/bake-city.sh` et dans
`src/city/models.ts`. Deux lieux du même bloc ont des marqueurs voisins : `markerShift` décale l'un des deux au sol
et `label` choisit le côté de son étiquette.

### Décisions notables

- **Lumière cuite.** Toute la lumière des bâtiments est dans leur texture, et seule l'ombre portée reste calculée en
  direct. Le rendu n'a donc pas besoin d'occlusion ambiante ni de flou en temps réel, les effets les plus coûteux à
  haute résolution.
- **Préparation derrière l'écran de chargement.** Modèles, polices, shaders, textures et premières images sont traités
  avant la descente, qui ne démarre qu'une fois les images fluides. Une machine lente passe en résolution inférieure à
  ce moment-là, là où le changement ne se voit pas.
- **Cadrage par décalage de l'objectif.** Quand un panneau s'ouvre, la caméra reste à l'endroit prévu pour le lieu :
  c'est la projection qui se décale pour placer le bâtiment dans la partie libre de l'écran, à côté du panneau sur
  ordinateur, au-dessus sur téléphone. Le mobilier urbain dégagé le long de chaque ligne de vue le reste donc toujours.
- **Une ville qui vit, sans simulateur.** Les véhicules suivent le réseau des rues déduit de la grille et du rivage,
  s'attendent aux carrefours et laissent passer les piétons. Les passants ne marchent que là où l'emprise réelle des
  bâtiments, lue dans la scène au chargement, laisse la place : un bâtiment qui change ne se fait jamais traverser.
  Tout ce qui bouge s'écarte de la caméra de rue et ne projette pas d'ombre, puisque l'ombre est figée.
- **Version texte pour tous les autres.** Moteurs de recherche, lecteurs d'écran, navigateurs sans WebGL ou sans
  JavaScript lisent une page écrite dans le HTML à partir des mêmes données. Elle prend aussi le relais si la ville
  échoue à se charger.
- **Le moteur 3D dans son propre fichier.** Il pèse 1,2 Mo, à part du code du site : la version texte ne le
  télécharge jamais.
- **Mouvement réduit.** Avec le réglage système qui réduit les animations, la descente est sautée et la ville reste
  complète mais immobile : véhicules, passants, mouettes et lampes gardent leur place.

## Versions

Les notes de chaque version sont dans les [releases](https://github.com/Enzojol/ZoCity/releases).
