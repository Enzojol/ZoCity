// Le soleil et la lune, posés en images. Une planche montre trois états du trait côte à côte ;
// celle du soleil finit par une colonne d'yeux : ouverts, paupières et clos, pour chaque état.
// Les règles .as-b de nox-sereo.css alternent les trois états ; les yeux suivent la variable --as-o : 1 ouverts, 0 fermés.
// La planche entière est décodée d'un coup : aucun état n'arrive après les autres.

const PLANCHES = { soleil: [4420, 1394], 'soleil-fin': [4420, 1394], lune: [1584, 528] };   // soleil-fin : un trait plus léger, pour le grand format
const adresse = nom => new URL(`./${nom}.webp`, import.meta.url).href;
const gardees = new Map();

/* Charge et décode des planches ; une planche qui manque ne bloque pas la page */
export const charger = (...noms) => Promise.all(noms.map(nom => {
  if (!gardees.has(nom)) { const im = new Image(); im.src = adresse(nom); gardees.set(nom, im); }
  return gardees.get(nom).decode().catch(() => {});
}));

export function astre(nom, { etats = 3 } = {}) {
  const [l, h] = PLANCHES[nom], soleil = nom !== 'lune';
  const cadre = (classe, place) => `<i class="as-cadre ${classe}" style="${place}"><img src="${adresse(nom)}" alt="" width="${l}" height="${h}" decoding="sync" draggable="false"></i>`;
  const oeil = v => `<i class="as-oeil">${['as-eo', 'as-lid', 'as-ec'].map((c, k) => cadre(c, `--rang:${v * 3 + k}`)).join('')}</i>`;
  const etat = v => `<i class="as-b as-b${v}">${cadre('as-corps', `--col:${v}`)}${soleil ? oeil(v).repeat(2) : ''}</i>`;
  return `<i class="astre as-${soleil ? 'soleil' : 'lune'} ${etats > 1 ? 'as-tremble' : ''}" aria-hidden="true"><i class="as-souffle">${Array.from({ length: etats }, (_, v) => etat(v)).join('')}</i></i>`;
}
