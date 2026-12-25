/* Physique des canettes : des cylindres rigides, des boîtes fixes, des impulsions résolues contact par contact.
   Unité : 1 = 10 cm. Écrite pour quelques centaines de canettes, sans dépendance. */
const G = -52, PAS = 1 / 120, TOURS = 9, REBOND = .28, FROTTE = .62, MARGE = .008;

export class Physique {
  constructor(max, boites) {
    this.max = max; this.n = 0; this.boites = boites; this.reste = 0; this.fantome = null;
    const F = k => new Float32Array(max * k);
    this.p = F(3); this.q = F(4); this.v = F(3); this.w = F(3); this.a = F(3);
    this.r = F(1); this.h = F(1); this.im = F(1); this.ii = F(2); this.calme = F(1); this.dort = new Uint8Array(max);
    this.contacts = []; this.nc = 0; this.pris = -1; this.cible = [0, 0, 0]; this.chocs = 0;
  }

  poser(p, q, r, h, dort = false) {
    const i = this.n < this.max ? this.n++ : this.plusVieille();
    this.p.set(p, i * 3); this.q.set(q, i * 4); this.v.fill(0, i * 3, i * 3 + 3); this.w.fill(0, i * 3, i * 3 + 3);
    this.r[i] = r; this.h[i] = h; this.im[i] = 1;
    this.ii[i * 2] = 1 / (r * r * .72); this.ii[i * 2 + 1] = 1 / ((3 * r * r + 4 * h * h) / 12 + .02);
    this.dort[i] = dort ? 1 : 0; this.calme[i] = dort ? 1 : 0; this.axe(i);
    return i;
  }
  /* La pièce est pleine : la plus ancienne canette laisse sa place */
  plusVieille() { this.tour = ((this.tour ?? -1) + 1) % this.max; this.reveiller(this.tour, 2); return this.tour; }

  axe(i) {
    const q = this.q, k = i * 4, x = q[k], y = q[k + 1], z = q[k + 2], w = q[k + 3], a = this.a, j = i * 3;
    a[j] = 2 * (x * y - w * z); a[j + 1] = 1 - 2 * (x * x + z * z); a[j + 2] = 2 * (y * z + w * x);
  }
  reveiller(i, rayon = 0) {
    this.dort[i] = 0; this.calme[i] = 0;
    if (rayon) for (let j = 0; j < this.n; j++) if (this.dort[j]) {
      const d = Math.hypot(this.p[i * 3] - this.p[j * 3], this.p[i * 3 + 1] - this.p[j * 3 + 1], this.p[i * 3 + 2] - this.p[j * 3 + 2]);
      if (d < rayon) this.dort[j] = this.calme[j] = 0;
    }
  }
  secouer(force = 1) {
    for (let i = 0; i < this.n; i++) {
      this.reveiller(i);
      const k = i * 3, x = this.p[k] - 1.8, haut = this.p[k + 1];
      this.v[k] += (Math.random() - .5) * 7 * force - x * .5; this.v[k + 1] += (11 + Math.random() * 9 - haut * 1.2) * force; this.v[k + 2] += (Math.random() - .5) * 6 * force;
      for (let c = 0; c < 3; c++) this.w[k + c] += (Math.random() - .5) * 16 * force;
    }
  }
  get eveil() { for (let i = 0; i < this.n; i++) if (!this.dort[i]) return true; return false; }

  avancer(dt) {
    this.reste = Math.min(this.reste + dt, 5 * PAS); this.chocs = 0;
    while (this.reste >= PAS) { this.pas(); this.reste -= PAS; }
  }

  contact(i, j, px, py, pz, nx, ny, nz, prof, frotte) {
    const c = this.contacts[this.nc] ??= {}; this.nc++;
    c.i = i; c.j = j; c.nx = nx; c.ny = ny; c.nz = nz; c.prof = prof; c.f = frotte; c.N = c.T1 = c.T2 = 0;
    const p = this.p;
    c.ax = px - p[i * 3]; c.ay = py - p[i * 3 + 1]; c.az = pz - p[i * 3 + 2];
    if (j >= 0) { c.bx = px - p[j * 3]; c.by = py - p[j * 3 + 1]; c.bz = pz - p[j * 3 + 2]; }
    // deux tangentes quelconques
    if (Math.abs(nx) > .6) { const l = Math.hypot(ny, nx); c.tx = ny / l; c.ty = -nx / l; c.tz = 0; } else { const l = Math.hypot(ny, nz) || 1; c.tx = 0; c.ty = nz / l; c.tz = -ny / l; }
    c.ux = ny * c.tz - nz * c.ty; c.uy = nz * c.tx - nx * c.tz; c.uz = nx * c.ty - ny * c.tx;
    c.mn = 1 / this.masse(c, nx, ny, nz); c.mt = 1 / this.masse(c, c.tx, c.ty, c.tz); c.mu = 1 / this.masse(c, c.ux, c.uy, c.uz);
    const vn = this.vitesse(c, nx, ny, nz);
    c.cible = vn < -2.2 ? -vn * REBOND : 0;
    if (vn < -4) this.chocs = Math.max(this.chocs, -vn);
  }
  /* Inverse de l'inertie appliqué à un vecteur, dans l'axe de la canette et en travers */
  inerte(i, x, y, z, o) {
    const a = this.a, k = i * 3, l = this.ii[i * 2], t = this.ii[i * 2 + 1], s = (a[k] * x + a[k + 1] * y + a[k + 2] * z) * (l - t);
    o[0] = x * t + a[k] * s; o[1] = y * t + a[k + 1] * s; o[2] = z * t + a[k + 2] * s;
  }
  masse(c, x, y, z) {
    const o = O; let m = this.im[c.i];
    let rx = c.ay * z - c.az * y, ry = c.az * x - c.ax * z, rz = c.ax * y - c.ay * x;
    this.inerte(c.i, rx, ry, rz, o); m += rx * o[0] + ry * o[1] + rz * o[2];
    if (c.j >= 0) {
      m += this.im[c.j]; rx = c.by * z - c.bz * y; ry = c.bz * x - c.bx * z; rz = c.bx * y - c.by * x;
      this.inerte(c.j, rx, ry, rz, o); m += rx * o[0] + ry * o[1] + rz * o[2];
    }
    return m;
  }
  vitesse(c, x, y, z) {
    const v = this.v, w = this.w, i = c.i * 3;
    let s = (v[i] + w[i + 1] * c.az - w[i + 2] * c.ay) * x + (v[i + 1] + w[i + 2] * c.ax - w[i] * c.az) * y + (v[i + 2] + w[i] * c.ay - w[i + 1] * c.ax) * z;
    if (c.j >= 0) { const j = c.j * 3; s -= (v[j] + w[j + 1] * c.bz - w[j + 2] * c.by) * x + (v[j + 1] + w[j + 2] * c.bx - w[j] * c.bz) * y + (v[j + 2] + w[j] * c.by - w[j + 1] * c.bx) * z; }
    return s;
  }
  pousser(c, x, y, z, J) {
    const v = this.v, w = this.w, o = O, i = c.i * 3; x *= J; y *= J; z *= J;
    const m = this.im[c.i]; v[i] += x * m; v[i + 1] += y * m; v[i + 2] += z * m;
    this.inerte(c.i, c.ay * z - c.az * y, c.az * x - c.ax * z, c.ax * y - c.ay * x, o); w[i] += o[0]; w[i + 1] += o[1]; w[i + 2] += o[2];
    if (c.j < 0) return;
    const j = c.j * 3, k = this.im[c.j]; v[j] -= x * k; v[j + 1] -= y * k; v[j + 2] -= z * k;
    this.inerte(c.j, c.by * z - c.bz * y, c.bz * x - c.bx * z, c.bx * y - c.by * x, o); w[j] -= o[0]; w[j + 1] -= o[1]; w[j + 2] -= o[2];
  }

  contreBoites(i) {
    const k = i * 3, { p, a } = this, r = this.r[i], h = this.h[i], px = p[k], py = p[k + 1], pz = p[k + 2], ax = a[k], ay = a[k + 1], az = a[k + 2];
    // Le sol touche les vrais bords du cylindre : une canette tient debout, bascule et roule
    if (py < h + r) {
      const l = Math.sqrt(Math.max(0, 1 - ay * ay));
      for (const s of [1, -1]) {
        const cx = px + ax * h * s, cy = py + ay * h * s, cz = pz + az * h * s;
        if (l > .25) { const dx = ay * ax / l, dy = -l, dz = ay * az / l, y = cy + dy * r; if (y < MARGE) this.contact(i, -1, cx + dx * r, y, cz + dz * r, 0, 1, 0, -y, .5); }
        else if (cy < py) for (let q = 0; q < 3; q++) { const t = q * 2.0944, dx = Math.cos(t), dz = Math.sin(t), y = cy - (ax * dx + az * dz) / ay * r; if (y < MARGE) this.contact(i, -1, cx + dx * r, y, cz + dz * r, 0, 1, 0, -y, .5); }
      }
    }
    for (const b of this.boites) {
      const R = h + r;
      if (px < b[0] - R || px > b[3] + R || py < b[1] - R || py > b[4] + R || pz < b[2] - R || pz > b[5] + R) continue;
      const m = h - r * .75;
      for (const s of [1, 0, -1]) {
        const cx = px + ax * m * s, cy = py + ay * m * s, cz = pz + az * m * s;
        const qx = Math.max(b[0], Math.min(b[3], cx)), qy = Math.max(b[1], Math.min(b[4], cy)), qz = Math.max(b[2], Math.min(b[5], cz));
        let dx = cx - qx, dy = cy - qy, dz = cz - qz, d = Math.hypot(dx, dy, dz);
        if (d > r + MARGE) continue;
        if (d > 1e-5) this.contact(i, -1, qx, qy, qz, dx / d, dy / d, dz / d, r - d, .4);
        else { // centre à l'intérieur : sortir par la face la plus proche
          const e = [cx - b[0], b[3] - cx, 1e9, b[4] - cy, cz - b[2], b[5] - cz]; let f = 0; for (let q = 1; q < 6; q++) if (e[q] < e[f]) f = q;
          this.contact(i, -1, cx, cy, cz, f === 0 ? -1 : f === 1 ? 1 : 0, f === 3 ? 1 : 0, f === 4 ? -1 : f === 5 ? 1 : 0, r + e[f], .4);
        }
      }
    }
  }

  entreElles(i, j) {
    const { p, a, r, h } = this, I = i * 3, J = j * 3, R = r[i] + r[j], dx = p[I] - p[J], dy = p[I + 1] - p[J + 1], dz = p[I + 2] - p[J + 2];
    const loin = h[i] + h[j] + MARGE; if (dx * dx + dy * dy + dz * dz > loin * loin + R * R * .3) return;
    const ha = h[i] - r[i] * .55, hb = h[j] - r[j] * .55, b = a[I] * a[J] + a[I + 1] * a[J + 1] + a[I + 2] * a[J + 2];
    const da = dx * a[I] + dy * a[I + 1] + dz * a[I + 2], db = dx * a[J] + dy * a[J + 1] + dz * a[J + 2], D = 1 - b * b;
    const borne = (x, m) => x < -m ? -m : x > m ? m : x;
    const essai = s => {
      const t = borne(db + s * b, hb); s = borne(t * b - da, ha);
      const ax = p[I] + a[I] * s, ay = p[I + 1] + a[I + 1] * s, az = p[I + 2] + a[I + 2] * s, bx = p[J] + a[J] * t, by = p[J + 1] + a[J + 1] * t, bz = p[J + 2] + a[J + 2] * t;
      let nx = ax - bx, ny = ay - by, nz = az - bz, d = Math.hypot(nx, ny, nz); if (d > R + MARGE) return;
      if (d < 1e-4) { nx = 0; ny = 1; nz = 0; } else { nx /= d; ny /= d; nz /= d; }
      const m = r[j] - (R - d) / 2; this.contact(i, j, bx + nx * m, by + ny * m, bz + nz * m, nx, ny, nz, R - d, FROTTE);
    };
    if (D > .04) essai(borne((b * db - da) / D, ha));
    else { essai(ha); essai(-ha); } // presque parallèles : deux appuis, sinon elles pivotent
  }

  pas() {
    const { p, q, v, w, n, dort } = this;
    for (let i = 0; i < n; i++) if (!dort[i]) v[i * 3 + 1] += G * PAS;
    if (this.pris >= 0) { const k = this.pris * 3; for (let c = 0; c < 3; c++) { v[k + c] += ((this.cible[c] - p[k + c]) * 16 - v[k + c]) * .35; w[k + c] *= .92; } }
    this.nc = 0;
    // Tri sur x : seules les voisines sont comparées
    const o = this.ordre?.length === n ? this.ordre : (this.ordre = Array.from({ length: n }, (_, i) => i));
    for (let s = 1; s < n; s++) { const e = o[s], x = p[e * 3]; let t = s - 1; while (t >= 0 && p[o[t] * 3] > x) { o[t + 1] = o[t]; t--; } o[t + 1] = e; }
    for (let s = 0; s < n; s++) {
      const i = o[s]; if (!dort[i]) this.contreBoites(i);
      for (let t = s + 1; t < n; t++) { const j = o[t]; if (p[j * 3] - p[i * 3] > 1.95) break; if (dort[i] && dort[j]) continue; this.entreElles(i, j); }
    }
    const C = this.contacts;
    // Une canette endormie se réveille si on la heurte ; sinon elle compte comme fixe
    for (let s = 0; s < this.nc; s++) { const c = C[s]; if (c.j < 0) continue; const e = dort[c.i] ? c.i : dort[c.j] ? c.j : -1; if (e >= 0 && (this.vitesse(c, c.nx, c.ny, c.nz) < -1.1 || c.prof > .05)) this.reveiller(e); }
    for (let i = 0; i < n; i++) { this.im[i] = dort[i] ? 0 : i === this.pris ? .12 : 1; const r = this.r[i], h = this.h[i]; this.ii[i * 2] = dort[i] ? 0 : 1 / (r * r * .72); this.ii[i * 2 + 1] = dort[i] ? 0 : 1 / ((3 * r * r + 4 * h * h) / 12 + .02); }
    for (let s = 0; s < this.nc; s++) { const c = C[s]; c.mn = 1 / (this.masse(c, c.nx, c.ny, c.nz) || 1); c.mt = 1 / (this.masse(c, c.tx, c.ty, c.tz) || 1); c.mu = 1 / (this.masse(c, c.ux, c.uy, c.uz) || 1); }
    for (let k = 0; k < TOURS; k++) for (let s = 0; s < this.nc; s++) {
      const c = C[s]; if (!this.im[c.i] && (c.j < 0 || !this.im[c.j])) continue;
      const biais = Math.max(c.cible, Math.min(3, Math.max(0, c.prof - MARGE) * 14));
      let J = (biais - this.vitesse(c, c.nx, c.ny, c.nz)) * c.mn, N = Math.max(0, c.N + J); J = N - c.N; c.N = N; this.pousser(c, c.nx, c.ny, c.nz, J);
      const lim = c.f * c.N;
      J = -this.vitesse(c, c.tx, c.ty, c.tz) * c.mt; N = Math.max(-lim, Math.min(lim, c.T1 + J)); J = N - c.T1; c.T1 = N; this.pousser(c, c.tx, c.ty, c.tz, J);
      J = -this.vitesse(c, c.ux, c.uy, c.uz) * c.mu; N = Math.max(-lim, Math.min(lim, c.T2 + J)); J = N - c.T2; c.T2 = N; this.pousser(c, c.ux, c.uy, c.uz, J);
    }
    const touche = this.touche ??= new Uint8Array(this.max); touche.fill(0);
    for (let s = 0; s < this.nc; s++) if (C[s].N > 0) { touche[C[s].i] = 1; if (C[s].j >= 0) touche[C[s].j] = 1; }
    for (let i = 0; i < n; i++) {
      if (dort[i]) continue;
      const k = i * 3, l = i * 4, fr = touche[i] ? .978 : .999;
      w[k] *= fr; w[k + 1] *= fr; w[k + 2] *= fr; if (touche[i]) { v[k] *= .996; v[k + 2] *= .996; }
      const vw = Math.hypot(w[k], w[k + 1], w[k + 2]); if (vw > 26) { const s = 26 / vw; w[k] *= s; w[k + 1] *= s; w[k + 2] *= s; }
      p[k] += v[k] * PAS; p[k + 1] += v[k + 1] * PAS; p[k + 2] += v[k + 2] * PAS;
      const x = q[l], y = q[l + 1], z = q[l + 2], e = q[l + 3], d = PAS / 2, a = w[k] * d, b = w[k + 1] * d, c = w[k + 2] * d;
      let X = x + a * e + b * z - c * y, Y = y + b * e + c * x - a * z, Z = z + c * e + a * y - b * x, W = e - a * x - b * y - c * z; const L = Math.hypot(X, Y, Z, W);
      q[l] = X / L; q[l + 1] = Y / L; q[l + 2] = Z / L; q[l + 3] = W / L; this.axe(i);
      const agite = v[k] ** 2 + v[k + 1] ** 2 + v[k + 2] ** 2 + (w[k] ** 2 + w[k + 1] ** 2 + w[k + 2] ** 2) * .1;
      this.calme[i] = agite < .22 && touche[i] && i !== this.pris ? this.calme[i] + PAS : 0;
      if (this.calme[i] > .45) { dort[i] = 1; v[k] = v[k + 1] = v[k + 2] = w[k] = w[k + 1] = w[k + 2] = 0; }
      if (p[k + 1] < -3) { p[k + 1] = 6; v[k + 1] = 0; }
    }
  }
}
const O = [0, 0, 0];
