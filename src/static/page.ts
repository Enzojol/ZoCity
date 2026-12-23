// La version texte du site : écrite dans le HTML au build, à partir des mêmes données que la ville.
// C'est ce que voient les moteurs de recherche, les lecteurs d'écran, et les navigateurs sans WebGL ni JavaScript.
import { BASE, asset } from '../base'
import { CONTACT, IDENTITY, INTERESTS, JOBS, PROJECTS, SCHOOLS, SKILLS, SOCIALS, type TimelineEntry } from '../data/content'
import { resultLines } from '../ui/results'

const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')

/** Un poste : une ligne par phrase, chiffres clés en gras, comme dans la ville. La formation garde son paragraphe. */
const entry = (e: TimelineEntry, lines = false) => {
  const detail = lines
    ? `<ul class="s-lines">${resultLines(e.detail, e.highlights)
        .map((line) => `<li>${line.map((s) => (s.strong ? `<strong>${esc(s.text)}</strong>` : esc(s.text))).join('')}</li>`)
        .join('')}</ul>`
    : `<p>${esc(e.detail)}</p>`
  return `
      <article>
        <p class="s-meta">${esc(e.period)}</p>
        <h3>${esc(e.title)}</h3>
        <p class="s-meta">${esc(e.place)}</p>
        ${detail}
      </article>`
}

export function staticPage(build: string) {
  const jobs = JOBS.map((e) => entry(e, true)).join('')
  const school = SCHOOLS.map((e) => entry(e)).join('')
  const projects = PROJECTS.map((p) => {
    const links = [
      p.caseStudy && `<a href="${esc(p.caseStudy)}">Voir le projet</a>`,
      p.github && `<a href="${esc(p.github)}">GitHub</a>`,
      p.evidence && `<a href="${esc(p.evidence)}">Résultats de l’évaluation</a>`,
    ]
      .filter(Boolean)
      .join(' · ')
    const ship = p.release && p.install ? `<p class="s-meta">Version ${esc(p.release)} · Installation : ${p.install.map((c) => `<code>${esc(c)}</code>`).join(', puis ')}</p>` : ''
    return `
      <article>
        <h3>${esc(p.title)}</h3>
        <p class="s-meta">${esc(p.kind)}</p>
        <p>${esc(p.description)}</p>
        <p class="s-meta">${p.tech.map(esc).join(', ')}</p>
        ${ship}
        ${links ? `<p>${links}</p>` : ''}
      </article>`
  }).join('')
  const skills = SKILLS.map((s) => `<li><b>${esc(s.name)}</b> : ${s.items.map(esc).join(', ')}</li>`).join('')
  const interests = INTERESTS.map((i) => `<li><b>${esc(i.name)}</b> : ${esc(i.detail)}</li>`).join('')
  const socials = SOCIALS.map((s) => `<li><a href="${esc(s.url)}">${esc(s.name)}</a> : ${esc(s.handle)}</li>`).join('')
  return `
    <main id="static">
      <header>
        <h1>${esc(IDENTITY.name)}</h1>
        <p class="s-role">${esc(IDENTITY.role)} — ${esc(IDENTITY.specialty)}</p>
        <p><a href="${esc(CONTACT.cv)}">CV (PDF)</a> · <a href="mailto:${esc(CONTACT.email)}">${esc(CONTACT.email)}</a></p>
      </header>
      <section><h2>Expériences</h2>${jobs}</section>
      <section><h2>Projets</h2>${projects}</section>
      <section><h2>Formation</h2>${school}</section>
      <section><h2>Compétences</h2><ul>${skills}</ul></section>
      <section><h2>Centres d’intérêt</h2><ul>${interests}</ul></section>
      <section><h2>Contact</h2><ul>${socials}</ul></section>
      <footer class="s-city"><a href="${BASE}">Voir la ville en 3D</a></footer>
      <p class="s-build">Version ${esc(build)}</p>
    </main>`
}

/** Décide avant le premier affichage : la ville si le navigateur peut l'afficher, le texte sinon. La classe gl ne dit que « WebGL2 présent » : elle montre le lien vers la ville, même à qui a choisi ?texte. */
export const CHOOSE_MODE = `(function(){try{var d=document.documentElement,q=new URLSearchParams(location.search),g=document.createElement('canvas').getContext('webgl2');if(g)d.classList.add('gl');if(q.has('texte'))return;if(g)d.classList.add('city')}catch(e){}})()`

export const STATIC_CSS = `
  /* Polices servies par le site : variables, latin d'abord (accents français, apostrophe typographique), latin étendu à la demande. */
  @font-face{font-family:'Instrument Sans';font-style:normal;font-weight:400 700;font-display:swap;src:url(${asset('/fonts/instrument-sans-latin-ext.woff2')}) format('woff2');unicode-range:U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF}
  @font-face{font-family:'Instrument Sans';font-style:normal;font-weight:400 700;font-display:swap;src:url(${asset('/fonts/instrument-sans-latin.woff2')}) format('woff2');unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD}
  @font-face{font-family:'Unbounded';font-style:normal;font-weight:200 900;font-display:swap;src:url(${asset('/fonts/unbounded-latin-ext.woff2')}) format('woff2');unicode-range:U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF}
  @font-face{font-family:'Unbounded';font-style:normal;font-weight:200 900;font-display:swap;src:url(${asset('/fonts/unbounded-latin.woff2')}) format('woff2');unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD}
  body{margin:0;background:#14163a;color:#fff3e6;font:16px/1.6 'Instrument Sans',ui-sans-serif,system-ui,sans-serif}
  #static{max-width:720px;margin:0 auto;padding:48px 24px 64px}
  #static h1{margin:0;font:800 clamp(34px,7vw,52px)/1.05 'Unbounded',ui-sans-serif,system-ui,sans-serif;letter-spacing:-.03em}
  #static h2{margin:44px 0 14px;padding-bottom:8px;border-bottom:1px solid rgba(255,201,194,.25);font:700 20px/1.2 'Unbounded',ui-sans-serif,system-ui,sans-serif}
  #static h3{margin:0;font-size:17px;line-height:1.35}
  #static article{margin:0 0 24px}
  #static p{margin:4px 0}
  #static ul{margin:0;padding-left:20px}
  #static li{margin:6px 0}
  #static a{color:#ffe14d}
  #static .s-role{font-size:18px}
  #static .s-meta{color:#ffc9c2;font-size:14px}
  #static .s-build{margin-top:32px;color:#ffc9c2;font-size:12px;opacity:.7}
  #static .s-city{display:none;margin-top:48px}
  html.gl #static .s-city{display:block}
  #static ul.s-lines{list-style:none;margin:8px 0 0;padding:0}
  #static .s-lines li{margin:9px 0 0;padding-left:12px;border-left:2px solid #34376f}
  #static .s-lines li:first-child{margin-top:0}
  #static strong{font-weight:600;color:#ffe14d}
  html.city body{background:linear-gradient(#2a2360,#8c4a86 58%,#ff9d7e)}
  html.city #static{position:absolute;width:1px;height:1px;margin:-1px;padding:0;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
  @media (prefers-reduced-motion:no-preference){html{scroll-behavior:smooth}}
`
