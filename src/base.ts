/** La ville est servie sous cette adresse, le portfolio à la racine du domaine. */
export const BASE = '/zocity/'

/** L'adresse d'un fichier de public/, donné par son chemin depuis ce dossier : `/city/gym.glb`. */
export const asset = (path: string) => BASE + path.replace(/^\//, '')
