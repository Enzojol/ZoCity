# Portfolio

Site statique, sans étape de build : dans une pièce de plâtre blanc, une dalle de verre par projet avance sur un pli, avec le monde du projet sculpté en blanc. Au survol, la couleur entre dans le plâtre depuis le point touché, et la pièce la reçoit : reflet au sol, lueur sur le mur. Un clic fait avancer la caméra dans la dalle, qui devient la page du projet.

## Lancer

```bash
npm run dev:portfolio     # depuis la racine du dépôt, http://localhost:3002
npm run build:portfolio   # après npm run build, prépare le site publié dans dist-portfolio/
```

Le site publié est ce dossier sans `scenes/` ni ce README, avec le CV, le plan du site, la redirection de `/gymzo/` et la ville sous `/zocity/`. Ses scripts et ses styles y prennent une adresse qui change avec leur contenu, pour qu'une mise à jour se voie tout de suite ; une image remplacée doit changer de nom. `partage.jpg` est l'image des liens partagés : une capture de l'accueil en 1200 × 630.

## Où est quoi

| Dossier | Contenu |
|---|---|
| `js/projets.js`, `js/projets/` | L'ordre des projets, et un fichier par projet : nom, état, liens, couleurs, animation du décor |
| `js/` (accueil) | La salle, les dalles et leur rendu, détaillés ci-dessous |
| `js/page.js` | L'ouverture d'un projet : sa série d'affiches, son cartel, le projet suivant |
| `js/telephone.js`, `objets/` | Le téléphone 3D du contact |
| `js/objets.js` | Le ticket du CV |
| `affiches/` | Une série d'affiches par projet (`<id>.js`, `<id>.css`, images dans `<id>/`), sur la base commune `serie.js` |
| `demos/` | L'affiche jouable de chaque série. Celle de Gymzo recolore des vues déjà rendues (`demos/gymzo/`) : le modèle 3D reste dans l'application |
| `polices.css`, `polices/` | Les polices du site, réduites aux caractères latins. Un seul fichier de règles : une police ne se télécharge que si la page l'emploie |
| `img/` | Un décor 16:9 par projet, les noms dessinés (`noms/`), les bas-reliefs (`platre/`, `relief/`) et la lumière de la pièce (`salle/`) |
| `scenes/` | Les scripts qui fabriquent les décors (Blender), les noms (Python, fontTools), le téléphone et, dans `accueil/`, les images de l'accueil |

Certains scripts de `scenes/` écrivent les images finales directement dans le site et laissent des fichiers intermédiaires à côté : relire `git status` après un rendu. Les polices, modèles et captures qu'ils lisent ne sont pas tous dans le dépôt ; l'en-tête de chaque script ou ses variables d'environnement disent lesquels. Le modèle du corps de Gymzo n'est pas fourni.

## L'accueil

WebGL 2 sans bibliothèque.

| Module | Rôle |
|---|---|
| `js/site.js` | Le défilement sans fin, les gestes, le survol, l'ouverture et le retour, les adresses (`#<id>`), l'ordre de chargement, les replis |
| `js/pli.js` | Les mesures d'une dalle et sa trajectoire vue de dessus, pour écran large (`LARGE`) et haut (`HAUT`). Une dalle se plie sans s'étirer |
| `js/dalles.js` | Le maillage d'une dalle (faces, tranches, biseaux), commun à toutes |
| `js/rendu.js` | Les textures et les passes : ombres et lueurs sur la pièce, reflet du sol, dalles, pièce |
| `js/shaders.js` | Les nuanceurs : pli aux sommets, plâtre et front de couleur, verre, sol poli |
| `js/salle.js` | Charge les images de la pièce et les bas-reliefs ; éclaire la pièce par le calcul en les attendant |
| `js/gravure.js` | Le nom, la phrase et la technique gravés sur chaque dalle ; l'encre claire ou sombre selon le décor |
| `js/cadres.js` | Le cadrage de chaque monde dans sa dalle (`CADRES`) et la part haute laissée à l'état de bloc (`BLOC`) |

## Les images de l'accueil

### `img/platre/<id>.webp` et `img/relief/<id>.webp`

Deux images de 835 × 1114 par projet : le cadrage de la dalle (720 × 960) avec 8 % de marge de chaque côté. Elles se superposent au pixel près au décor `img/<id>.webp`.

| Image | Contenu | Poids maximal |
|---|---|---|
| `platre/` | Le monde en plâtre blanc, en niveaux de gris : blanc vers 0,9, ombres jusqu'à 0,35 | 90 Ko |
| `relief/` | R et V : normale x (vers la droite) et y (vers le haut), 0,5 de face. B : profondeur, 0 loin, 1 près | 100 Ko |

### `img/salle/`

La pièce vide, sans aucune dalle : leurs ombres et leurs lueurs se calculent en direct. La pièce est un profil (sol, gorge arrondie, mur) étiré en largeur, et ses images le déroulent : `u = (x + 3,2) / 6,4`, `v` = longueur parcourue depuis le bord avant du sol / 5,855. L'unité est la hauteur d'une dalle. 650 Ko au plus pour l'ensemble.

| Fichier | Format | Contenu |
|---|---|---|
| `lumiere.bin` | 256 × 192, RGBA en demi-flottants petit-boutistes, première ligne `v = 0` | RVB : lumière ambiante ; A : lumière directe, sans le motif de la fenêtre |
| `soleil.webp` | 1024 × 768, gris | La découpe de la lumière de la fenêtre, même déroulé |
| `grain.webp` | 1024 × 1024, répétable, 2 unités de mur | Luminance : pente de l'enduit vers la fenêtre ; écarts de R et de B : ton de la passe et ondulation |
| `ciel.bin` | 128 × 64, RGBA en demi-flottants | Panorama vu du centre de la pièce, pour les reflets du verre |

`scenes/accueil/salle.py` les fabrique, dans cet ordre (`<travail>` : un dossier hors du dépôt) :

```bash
python3 salle.py grain <travail>
blender -b -P salle.py -- cuire <travail>
python3 salle.py ranger <travail>
blender -b -P salle.py -- vues <travail> vide && python3 salle.py controle <travail>
```

## Ajouter un projet

Les scripts de `scenes/accueil/` demandent Blender et Python avec NumPy, OpenCV, Pillow et SciPy.

1. **La fiche** `js/projets/<id>.js`, importée et placée dans la liste `P` de `js/projets.js`. L'ajouter aux `modulepreload` de `index.html`, et corriger le nombre de projets de sa description.
2. **Le décor** `img/<id>.webp`, 1920 × 1080, le **nom dessiné** `img/noms/<id>.svg`, blanc sur fond transparent (ou `.webp`, avec `nom: 'webp'` dans la fiche), et la **série** `affiches/<id>.js` et `.css`.
3. **Le cadrage** : une ligne `[x, y, z]` dans `CADRES` (`js/cadres.js`). `x`, `y` : centre de la dalle dans le décor, de 0 à 1 depuis le coin haut gauche ; `z` : part de la hauteur du décor montrée. La dalle est au format 3:4. Recopier la ligne dans `scenes/accueil/cadrer.py` ; `salle.py` en a aussi une copie (`CADRES`, `ORDRE`), lue par ses rendus de contrôle avec dalles.
4. **Le bloc**, facultatif : `BLOC[<id>] = [début, fin, plâtre, couleur]`. Jusqu'à `début` (hauteur de dalle comptée depuis le haut), la sculpture est nue ; à partir de `fin`, elle est entière. Les deux derniers nombres règlent la force de l'effet, de 0 à 1, au repos puis en couleur. Il sert à garder le texte gravé lisible sur un relief chargé.
5. **Le plâtre** : trois passes de 1920 × 1080, `platre.png`, `normale.png` et `profondeur.png`, vues par la même caméra que le décor.
   - Depuis une scène Blender : `blender -b monde.blend -P platre.py -- <passes> [reglages.json] [apercu]`, ou `platre.convertir()` puis `platre.rendre()` à la fin du script qui construit la scène.
   - Sans Blender : `relief.py`, à partir d'une carte de hauteur ou de passes d'un autre moteur.

   Les scripts par projet (`<id>.py`) montrent les deux voies.
6. **Les deux images** : `python3 cadrer.py <id> <passes> ../../img <contrôles>`. Il écrit `img/platre/` et `img/relief/`, puis des planches à regarder : superposition au décor, image seule, lumière rasante.

Tant que les deux images manquent, l'accueil tire un relief provisoire de la luminance du décor.

## Une série d'affiches

- Le module exporte `html`, une suite de `<section class="affiche">`, et `monter = serie({ '.demo-<id>': () => import('../demos/<id>.js') })`.
- La première affiche est transparente : le décor et le nom sont peints derrière elle. La dernière contient `<div class="cartel"></div>`, rempli par le site.
- Tout se mesure en `cqw` et `cqh` : la même composition sert à l'écran, au téléphone et en image à publier (4:5 et 9:16). Ce qui ne s'efface que pour l'image (un bouton, une consigne) se règle à partir de 1060 px de large, au-dessus des tablettes tenues debout.
- `serie.js` pose les classes `anime`, `vue`, `en-scene` et `monte`. Une animation continue ne tourne que sous `en-scene`.
- Une démonstration exporte `monter(el, { calme })` et rend `{ detruire() }`, qui libère écouteurs, boucles et WebGL.

## Replis

- Sans WebGL 2 ou sans rendu en demi-flottants : les mêmes dalles en images à plat, plâtre au repos et couleur au survol, avec les mêmes liens. Les démonstrations en 3D disent qu'elles ont besoin de WebGL 2. Une démonstration qui ne se charge pas le dit et invite à recharger la page.
- Contexte WebGL perdu : même repli, puis la page se recharge quand le contexte revient.
- La démonstration Hivezo sans WebGL, qui le perd, ou à qui une image manque : une image fixe du couloir, et les gestes aboutissent aussitôt.
- Feuille de style d'un projet non chargée : redemandée à la prochaine ouverture du projet.
- Image de la pièce absente : une version calculée sur place la remplace. Bas-relief absent : la dalle reste un bloc de plâtre lisse, sa couleur vient quand même.
- Animations réduites : ni dérive ni parallaxe, la couleur arrive en fondu court et la page s'ouvre sans trajet.
- Un projet ouvert garde ses couleurs dans la salle, le temps de la visite (`ouverts` dans `js/site.js`, retenu par l'onglet). Il éclaire alors la pièce moins fort que la dalle que l'on regarde.
- Au doigt : la dalle du centre se colore sans survol ; toucher une dalle de côté l'amène au centre.
- Au clavier : les flèches font défiler, la dalle qui a le focus se colore, Échap revient à l'accueil.
- Machine qui peine : moins de pixels calculés.

## Crédits

three.js (MIT, `lib/three-LICENSE.txt`). Les polices sont servies par le site, sans hébergeur tiers : `polices/`, déclarées dans `polices.css`, toutes sous SIL Open Font License (`polices/OFL.txt`). Les noms dessinés en emploient d'autres, de Google Fonts, sous la même licence.

Les six sons de Canstack viennent de Freesound (CC0 1.0) : xkeril, BeatsBasteln, Emma7073, MutilatorBCB, kyles et IENBA.

Les projets montrés, leurs images et leurs textes ne sont pas sous licence libre.
