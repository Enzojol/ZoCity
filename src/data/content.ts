/** Contenu éditorial du portfolio (source : CV Enzo Jolivet). */

export const IDENTITY = {
  name: 'Enzo Jolivet',
  role: 'Chef de projet technique',
  specialty: 'IA, Data & Automatisation',
  city: 'Paris',
  pitch: 'Web, mobile et machine learning, du cadrage au déploiement.',
  knowsAbout: ['Intelligence artificielle', 'Machine learning', 'Automatisation', 'Développement web', 'Développement mobile'],
}

export interface Project {
  /** Identifiant stable : les panneaux retrouvent leur projet par lui, jamais par sa place dans la liste. */
  slug: string
  title: string
  /** Nature du projet en deux mots. */
  kind: string
  description: string
  tech: string[]
  github?: string
  /** Page des résultats qui appuient un chiffre de la description. */
  evidence?: string
  /** Dernière version publiée, saisie à la main (sans le « v »). */
  release?: string
  /** Commandes d'installation, recopiées du README du projet. */
  install?: string[]
  demo?: string
  /** Page de présentation du projet, servie depuis public/. */
  caseStudy?: string
  /** Visuel du panneau. */
  image?: string
  /** Rangé au dépôt, avec les autres projets publiés, plutôt que dans un bâtiment à lui. */
  depot?: boolean
  /** Couleur de sa pile de caisses au dépôt, reprise par son voyant au-dessus de la porte. */
  accent?: string
}

export const PROJECTS: Project[] = [
  {
    slug: 'gymzo',
    title: 'Gymzo',
    kind: 'App mobile',
    description:
      'Un carnet de musculation mis en scène comme un HUD de jeu : un corps scanné s’allume muscle par muscle, avec un feed privé entre amis.',
    tech: ['React Native', 'Expo', 'TypeScript', 'FastAPI', 'PostgreSQL'],
    caseStudy: '/gymzo/',
    image: '/gymzo/cover.jpg',
  },
  {
    slug: 'zocity',
    title: 'ZoCity',
    kind: 'Portfolio 3D',
    description:
      'Ce portfolio : une ville miniature en 3D où chaque bâtiment ouvre une section. Modèles Blender générés par script, lumière précalculée, et une version texte pour les navigateurs sans 3D.',
    tech: ['React', 'Three.js', 'R3F', 'Blender', 'TypeScript', 'Zustand'],
    github: 'https://github.com/Enzojol/ZoCity',
    image: '/zocity/cover.jpg',
  },
  {
    slug: 'last-track',
    title: 'Last Track',
    kind: 'App macOS',
    description:
      'Une app de barre de menus qui montre quels agents de code travaillent sur le Mac (Claude Code, Codex et d’autres), le garde éveillé pendant ce temps, puis peut le mettre en veille ou l’éteindre quand le dernier a fini, après un compte à rebours annulable.',
    tech: ['Swift 6', 'SwiftUI', 'AppKit', 'Swift Testing'],
    github: 'https://github.com/Enzojol/LastTrack',
    release: '0.2.0',
    install: ['git clone https://github.com/Enzojol/LastTrack.git lasttrack', 'cd lasttrack && scripts/install.sh'],
    depot: true,
    accent: '#ff8a3d',
  },
  {
    slug: 'fandom-kb',
    title: 'fandom-kb',
    kind: 'Skill Claude Code',
    description:
      'Télécharge un wiki Fandom ou MediaWiki dans une base SQLite locale, pour que Claude réponde aux questions de classement, de comptage et de comparaison avec du SQL plutôt qu’à partir d’extraits de recherche. Sur 3 wikis, 3 passages de 21 questions, pas un benchmark : 98 % de bonnes réponses, contre 82 % avec la recherche web seule.',
    tech: ['Python', 'SQLite', 'API MediaWiki'],
    github: 'https://github.com/Enzojol/WikiFandom-Skill',
    evidence: 'https://github.com/Enzojol/WikiFandom-Skill/blob/main/evals/results/2026-12-17-v4/report.md',
    release: '0.2.0',
    install: ['/plugin marketplace add Enzojol/WikiFandom-Skill', '/plugin install fandom-kb@fandom-kb'],
    depot: true,
    accent: '#5f9dff',
  },
  {
    slug: 'homelab-ops',
    title: 'homelab-ops',
    kind: 'Skills Claude Code',
    description:
      'Des skills pour administrer un homelab sans casse : snapshot ou sauvegarde avant chaque écriture Proxmox, validation et garde-fou anti-verrouillage avant chaque changement de politique Tailscale. Du Markdown et du Bash, avec curl et jq pour seules dépendances.',
    tech: ['Bash', 'Proxmox', 'Tailscale'],
    github: 'https://github.com/Enzojol/claude-homelab-skills',
    release: '0.3.0',
    install: ['/plugin marketplace add Enzojol/claude-homelab-skills', '/plugin install homelab-ops@enzojol-homelab'],
    depot: true,
    accent: '#4fd39a',
  },
]

/** Les projets publiés rangés au dépôt, dans l'ordre de leurs piles de caisses. */
export const DEPOT_PROJECTS = PROJECTS.filter((p) => p.depot)

/** Le projet de ce slug. Appelé au chargement des panneaux : un slug inconnu échoue tout de suite, au lieu d'un panneau vide. */
export function projectBySlug(slug: string): Project {
  const project = PROJECTS.find((p) => p.slug === slug)
  if (!project) throw new Error(`Projet inconnu : ${slug}`)
  return project
}

export interface SkillCategory {
  name: string
  accent: string
  items: string[]
}

export const SKILLS: SkillCategory[] = [
  { name: 'IA & Data', accent: '#c3a6ff', items: ['Machine learning', 'Autone', 'TensorFlow', 'SQL', 'PostgreSQL', 'MongoDB'] },
  {
    name: 'Pilotage & Produit',
    accent: '#ffb066',
    items: ['Cadrage fonctionnel', 'Roadmap & backlog', 'Maquettes (Adobe XD)', 'Jira', 'Linear', 'Notion', 'Klaviyo'],
  },
  { name: 'Frontend', accent: '#7ec3ff', items: ['React', 'React Native', 'Expo', 'Angular', 'TypeScript', 'HTML/CSS'] },
  { name: 'Backend', accent: '#8ef0c0', items: ['Python', 'FastAPI', 'Java (Spring Boot)', 'PHP (Symfony)', 'C / C++'] },
  { name: 'Infra & Ops', accent: '#7fe3e0', items: ['Docker', 'Proxmox', 'Cloudflare Tunnel', 'GitHub Actions', 'Grafana', 'Git'] },
  { name: '3D & Créatif', accent: '#ff9db8', items: ['Three.js', 'React Three Fiber', 'GLTF', 'Motion design'] },
]

export interface TimelineEntry {
  kind: 'job' | 'school'
  period: string
  title: string
  place: string
  detail: string
  /** Passages de detail à faire ressortir, recopiés tels quels : l'affichage les retrouve dans le texte. */
  highlights?: string[]
}

export const TIMELINE: TimelineEntry[] = [
  {
    kind: 'job',
    period: 'Nov. 2023 — Avr. 2026',
    title: 'Chef de Projet IT',
    place: 'Lunettes Pour Tous — Paris',
    detail:
      'Roadmap de l’app de gestion de stock RFID (React) du cadrage au déploiement en 31 magasins — précision inventaire 98 %. Implémentation ML (Autone) : disponibilité produit de 70 % à 95 %. Scripts Python d’automatisation multi-équipes, support IT (~80 tickets/semaine) et supervision du centre logistique (16 personnes, +25 % de productivité).',
    highlights: ['31 magasins', '98 %', '70 % à 95 %', '~80 tickets/semaine', '16 personnes, +25 % de productivité'],
  },
  {
    kind: 'job',
    period: 'Jan. 2022 — Août 2022',
    title: 'Développeur Full-Stack (alternance)',
    place: 'Orchestra — Paris',
    detail:
      'App interne de data-visualisation (React / Angular), optimisation des workflows support via Jira (Java Spring), monitoring bout-en-bout Grafana : indisponibilités réduites de 30 %.',
    highlights: ['30 %'],
  },
  {
    kind: 'job',
    period: 'Juil. 2021 — Déc. 2021',
    title: 'Développeur Full-Stack (alternance)',
    place: 'Sikiwis Digitalizr — Paris',
    detail:
      'Plateforme ERP (PHP / Symfony / JS) pour les métaux précieux : architecture modulaire, validation automatique des données (saisie manuelle −40 %), modules sur mesure issus des consultations clients.',
    highlights: ['−40 %'],
  },
  {
    kind: 'school',
    period: '2019 — 2024',
    title: 'EPITECH Paris',
    place: 'Formation',
    detail:
      'Expert en Management des Systèmes d’Information (Bac+5, 2024) et Responsable de Projet Web & Mobile (Bac+3/4, 2022).',
  },
]

export const JOBS = TIMELINE.filter((e) => e.kind === 'job')
export const SCHOOLS = TIMELINE.filter((e) => e.kind === 'school')

export const CONTACT = {
  email: 'enzojol@hotmail.com',
  github: 'https://github.com/Enzojol',
  linkedin: 'https://www.linkedin.com/in/enzojolivet',
  cv: '/cv-enzo-jolivet.pdf',
}

export const SOCIALS = [
  { name: 'GitHub', handle: '@Enzojol', url: CONTACT.github },
  { name: 'LinkedIn', handle: 'Enzo Jolivet', url: CONTACT.linkedin },
  { name: 'Email', handle: CONTACT.email, url: `mailto:${CONTACT.email}` },
]

export const INTERESTS = [
  { name: 'Homelab', detail: 'Serveur perso qui héberge mes projets code & IA — le terrain de jeu du soir.' },
  { name: 'Musculation', detail: 'Performance physique et régularité : les mêmes principes qu’un bon sprint.' },
  { name: 'Pêche', detail: 'Patience, observation, itération. Le meilleur anti-écran.' },
  { name: 'Lecture', detail: 'De la tech au reste — toujours un livre en cours sur la table de nuit.' },
]
