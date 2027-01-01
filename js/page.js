/* Une page de projet = une série d'affiches, puis la dalle du projet suivant. */

/* Espaces et traits d'union qui ne doivent pas se couper en fin de ligne. Les balises et leurs attributs (alt, aria-label) restent intacts */
const typo = h => h.replace(/<[^>]*>|[^<]+/g, m => m[0] === '<' ? m : m.replace(/ ([:;!?»%])/g, '\u00a0$1').replace(/« /g, '«\u00a0').replace(/hi-fi|Dix-huit/g, '<span class="uni">$&</span>'));

export const remplir = (p, suivant) => typo(`<h1 class="sr">${p.n}</h1><div class="serie serie-${p.id}"></div>
<a class="suite" href="#${suivant.id}"><span class="place" aria-hidden="true"></span><span class="vers">Projet suivant<span class="sr"> : ${suivant.n}</span></span></a>`);

/* Le même cartel ferme toutes les séries, dans la typographie du site : c'est ce qui relie les mondes */
const cartel = p => `<p class="cartel-nom"><b>${p.n}</b> <span>${p.k}</span></p><p class="cartel-etat">${p.etat}</p><p class="cartel-tech">${p.tech}</p>${p.liens.length ? `<p class="cartel-liens">${p.liens.map(([t, u]) => `<a href="${u}" target="_blank" rel="noopener">${t}</a>`).join('')}</p>` : ''}`;

/* Une feuille qui n'arrive pas n'est pas gardée en mémoire : la prochaine ouverture du projet la redemande */
const styles = new Map();
const style = href => { if (!styles.has(href)) styles.set(href, new Promise(ok => { const l = Object.assign(document.createElement('link'), { rel: 'stylesheet', href }); l.onload = ok; l.onerror = () => { styles.delete(href); l.remove(); ok(); }; document.head.append(l); })); return styles.get(href); };
const affiches = async p => { const [m] = await Promise.all([import(`../affiches/${p.id}.js`), style(import.meta.resolve?.(`../affiches/${p.id}.css`) ?? `affiches/${p.id}.css`)]); return m; };

/* Rend la fonction qui démonte tout */
export function animer(page, p, calme) {
  const el = page.querySelector('.serie'); let monte = null, fini = false;
  affiches(p).then(m => {
    if (fini) return;
    el.innerHTML = typo(m.html); const c = el.querySelector('.cartel'); if (c) c.innerHTML = typo(cartel(p));
    monte = m.monter(el, { calme, conteneur: page });
  }, err => console.error(err));
  return () => { fini = true; monte?.detruire(); };
}
