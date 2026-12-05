import * as THREE from 'three';
import { Sky } from 'three/addons/Sky.js';

const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
export const smooth = (e0, e1, x) => { const t = clamp((x - e0) / (e1 - e0)); return t * t * (3 - 2 * t); };

// ------------------------------------------------------------ chargement binaire
export async function loadWorld(base, onProgress) {
  const manifest = await (await fetch(base + 'world.json')).json();
  // binaire encodé en base64 (format texte servi par l'hébergement)
  const res = await fetch(base + 'world_bin.b64.txt');
  if (!res.ok) throw new Error('world data ' + res.status);
  const total = +res.headers.get('content-length') || 5950000;
  let txt;
  if (res.body && res.body.getReader) {
    const reader = res.body.getReader(); const chunks = []; let got = 0;
    for (;;) { const { done, value } = await reader.read(); if (done) break; chunks.push(value); got += value.length; onProgress && onProgress(Math.min(got / total, 1)); }
    const all = new Uint8Array(got); let o = 0; for (const c of chunks) { all.set(c, o); o += c.length; }
    txt = new TextDecoder().decode(all);
  } else { txt = await res.text(); }
  const bin = atob(txt.trim()); const u8 = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
  const buf = u8.buffer;
  onProgress && onProgress(1);
  return { manifest, buf };
}
function view(buf, d) {
  const T = { '<f4': Float32Array, '<u4': Uint32Array, '<u2': Uint16Array, 'u1': Uint8Array }[d.type];
  return new T(buf, d.off, d.len);
}

// ------------------------------------------------------------ textures procédurales
function canvasTex(w, h, draw, repeat = true) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping;
  return t;
}
function facadeTexture() {
  const t = canvasTex(64, 64, (g, w, h) => {
    g.fillStyle = '#d9ccb0'; g.fillRect(0, 0, w, h);
    g.fillStyle = '#c9bb9c'; g.fillRect(0, h * 0.9, w, h * 0.1);
    g.fillStyle = '#2a3139'; g.fillRect(w * 0.27, h * 0.2, w * 0.46, h * 0.58);
    g.fillStyle = '#4a4e52'; g.fillRect(w * 0.22, h * 0.74, w * 0.56, h * 0.05);
    g.fillStyle = 'rgba(255,220,170,0.08)'; g.fillRect(w * 0.27, h * 0.2, w * 0.46, h * 0.12);
  });
  t.colorSpace = THREE.SRGBColorSpace; t.repeat.set(1 / 0.55, 1 / 0.72); t.anisotropy = 8;
  return t;
}
function waterNormal() {
  const N = 256; const hgt = new Float32Array(N * N);
  const waves = []; let s = 7;
  const r = () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
  for (let i = 0; i < 24; i++) waves.push([Math.floor(1 + r() * 9) * (r() < .5 ? -1 : 1), Math.floor(r() * 9) * (r() < .5 ? -1 : 1), r() * 6.28, 1 / (1 + i * 0.35)]);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    let v = 0; for (const [kx, ky, ph, a] of waves) v += a * Math.sin(2 * Math.PI * (kx * x + ky * y) / N + ph); hgt[y * N + x] = v;
  }
  return canvasTex(N, N, (g) => {
    const img = g.createImageData(N, N);
    for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
      const dx = hgt[y * N + (x + 1) % N] - hgt[y * N + (x - 1 + N) % N];
      const dy = hgt[((y + 1) % N) * N + x] - hgt[((y - 1 + N) % N) * N + x];
      const nx = -dx * 0.35, ny = -dy * 0.35, l = Math.hypot(nx, ny, 1);
      const i = (y * N + x) * 4;
      img.data[i] = (nx / l * 0.5 + 0.5) * 255; img.data[i + 1] = (ny / l * 0.5 + 0.5) * 255; img.data[i + 2] = (1 / l * 0.5 + 0.5) * 255; img.data[i + 3] = 255;
    }
    g.putImageData(img, 0, 0);
  });
}
function cloudTexture() {
  const t = canvasTex(128, 128, (g, w, h) => {
    let s = 11; const r = () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
    for (let i = 0; i < 26; i++) {
      const x = w / 2 + (r() - .5) * w * .45, y = h / 2 + (r() - .5) * h * .3, rad = w * (.12 + r() * .2);
      const gr = g.createRadialGradient(x, y, 0, x, y, rad);
      gr.addColorStop(0, 'rgba(255,255,255,0.22)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
      g.fillStyle = gr; g.fillRect(0, 0, w, h);
    }
  }, false);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

// ------------------------------------------------------------ matériaux
function makeMaterials(water) {
  const S = (c, r = .8, m = 0, extra = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m, ...extra });
  const W = (c, rep = 1 / 18, ns = .35) => {
    const n = water.clone(); n.needsUpdate = true; n.repeat.set(rep, rep);
    const mat = new THREE.MeshStandardMaterial({ color: c, roughness: .07, metalness: .05, normalMap: n, normalScale: new THREE.Vector2(ns, ns), envMapIntensity: 1.2 });
    mat.userData.water = n; return mat;
  };
  return {
    A_Facade_haussmann: S(0xffffff, .8, 0, { map: facadeTexture() }),
    A_Toit_zinc: S(0x6c7b86, .42, .55), A_Eiffel_fer_puddle: S(0x6a4630, .55, .55),
    T_Quai_pierre: S(0xa79f8d, .85), A_Tuffeau: S(0xe8dfca, .75), A_Ardoise: S(0x3a4352, .45, .2), A_Dore: S(0xd9b36a, .3, 1),
    T_Pelouse: S(0x4e7a34, .9), A_Haie_buis: S(0x234020, .85), A_Granit_MSM: S(0x8b8478, .8), A_Tuiles: S(0xb0603c, .7),
    A_Pierre_Provence: S(0xd8c5a0, .85), V_Lavande: S(0x7f5cbc, .75), T_Craie_falaise: S(0xddd8cb, .9),
    W_Seine: W(0x24403f, 1 / 14, .25), W_Verdon_turquoise: W(0x1aa59c, 1 / 10, .3), W_Lac_Annecy: W(0x1f7088, 1 / 30, .3),
    W_Manche: W(0x0f3c4a, 1 / 40, .55),
  };
}

// ------------------------------------------------------------ arbres
function treeGeometry(kind) {
  const parts = [];
  const add = (geo, color, jitter = 0) => {
    geo = geo.index ? geo.toNonIndexed() : geo;
    const p = geo.attributes.position; const col = new Float32Array(p.count * 3); const c = new THREE.Color(color);
    for (let i = 0; i < p.count; i++) {
      if (jitter) { const k = 1 + (Math.sin(p.getX(i) * 3.1 + p.getY(i) * 1.7) + Math.cos(p.getZ(i) * 2.3)) * jitter; p.setXYZ(i, p.getX(i) * k, p.getY(i), p.getZ(i) * k); }
      const v = 0.85 + 0.3 * ((i * 7919) % 13) / 13; col[i * 3] = c.r * v; col[i * 3 + 1] = c.g * v; col[i * 3 + 2] = c.b * v;
    }
    geo.setAttribute('color', new THREE.BufferAttribute(col, 3)); geo.deleteAttribute('uv'); parts.push(geo);
  };
  const trunk = (h, r = .3) => { const g = new THREE.CylinderGeometry(r * .7, r, h, 6); g.translate(0, h / 2 - .5, 0); add(g, 0x3b2c22); };
  const blob = (r, sx, sy, y, color, det = 1) => { const g = new THREE.IcosahedronGeometry(r, det); g.scale(sx, sy, sx); g.translate(0, y, 0); add(g, color, .07); };
  switch (kind) {
    case 'feuillus': trunk(4.5); blob(3, 1, .85, 6.5, 0x2f5420); blob(1.9, 1, .9, 8.4, 0x3d6527); break;
    case 'platanes': trunk(4.5, .35); blob(3.1, 1, 1.0, 7.3, 0x3f6a2a); break;
    case 'peupliers': trunk(3, .25); blob(1.5, 1, 3.6, 7.5, 0x66702f); break;
    case 'sapins': trunk(2, .3); for (const [r, y0, y1] of [[2.6, 1.5, 6], [2, 4, 8.5], [1.3, 6.5, 11]]) { const g = new THREE.ConeGeometry(r, y1 - y0, 7); g.translate(0, (y0 + y1) / 2, 0); add(g, 0x1c3a26); } break;
    case 'pins': trunk(6, .3); blob(3.2, 1, .38, 6.6, 0x3c5a26); break;
    case 'cypres': trunk(1, .25); blob(1, 1, 4.2, 4.6, 0x1f3d22); break;
  }
  let n = 0; for (const g of parts) n += g.attributes.position.count;
  const pos = new Float32Array(n * 3), nor = new Float32Array(n * 3), col = new Float32Array(n * 3); let o = 0;
  for (const g of parts) { g.computeVertexNormals(); pos.set(g.attributes.position.array, o * 3); nor.set(g.attributes.normal.array, o * 3); col.set(g.attributes.color.array, o * 3); o += g.attributes.position.count; }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('normal', new THREE.BufferAttribute(nor, 3)); geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
  return geo;
}

// ------------------------------------------------------------ monde
export class World {
  constructor(renderer, data, opts) {
    this.r = renderer; this.m = data.manifest; this.buf = data.buf; this.opts = opts;
    this.scene = new THREE.Scene();
    this.scene.fog = new THREE.FogExp2(0xc9b89c, 0.00056);
    this.water = waterNormal();
    this.mats = makeMaterials(this.water);
    this.groups = {}; this.destBoxes = []; this.clouds = []; this.built = new Set();
    this.sunDir = new THREE.Vector3(0, 1, 0);
    // lumière
    this.sun = new THREE.DirectionalLight(0xffffff, 3);
    this.scene.add(this.sun, this.sun.target);
    if (opts.shadows) {
      this.sun.castShadow = true; const sc = this.sun.shadow.camera;
      sc.left = -260; sc.right = 260; sc.top = 260; sc.bottom = -260; sc.near = 10; sc.far = 4000;
      this.sun.shadow.mapSize.set(2048, 2048); this.sun.shadow.bias = -0.0004; this.sun.shadow.normalBias = 0.6;
    }
    this.hemi = new THREE.HemisphereLight(0xbfd4ff, 0x4a4030, 0.35); this.scene.add(this.hemi);
    // ciel
    this.sky = new Sky(); this.sky.scale.setScalar(20000);
    const u = this.sky.material.uniforms;
    u.turbidity.value = 5; u.rayleigh.value = 1.6; u.mieCoefficient.value = 0.004; u.mieDirectionalG.value = 0.86;
    this.scene.add(this.sky);
    this.skyScene = new THREE.Scene(); this.skyEnv = new Sky(); this.skyEnv.scale.setScalar(20000); this.skyScene.add(this.skyEnv);
    Object.assign(this.skyEnv.material.uniforms.turbidity, {});
    this.pmrem = new THREE.PMREMGenerator(renderer); this.envRT = null; this.lastEnvSun = new THREE.Vector3(9, 9, 9);
    this.cam = this.m.camera; this.sunKeys = this.m.sun;
  }

  // -------------------------------------------------- relief
  buildTerrain() {
    const zones = this.m.terrain;
    const rectsAbove = (lvl) => zones.filter(z => z.level > lvl).map(z => [z.x0, z.x0 + (z.nx - 1) * z.step, z.y0, z.y0 + (z.ny - 1) * z.step]);
    const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .95, metalness: 0, side: THREE.DoubleSide });
    this.terrainMat = mat;
    const lut = new Float32Array(256); for (let i = 0; i < 256; i++) { const c = i / 255; lut[i] = c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); }
    for (const z of zones) {
      if (this.opts.mobile && z.level === 0) continue;
      const H = view(this.buf, z.h), Cc = view(this.buf, z.c);
      const { nx, ny, step: st, x0, y0 } = z;
      const above = rectsAbove(z.level);
      const nV = nx * ny, ring = 2 * (nx + ny) - 4;
      const pos = new Float32Array((nV + ring) * 3), col = new Float32Array((nV + ring) * 3);
      for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
        const k = j * nx + i; pos[k * 3] = x0 + i * st; pos[k * 3 + 1] = H[k]; pos[k * 3 + 2] = -(y0 + j * st);
        col[k * 3] = lut[Cc[k * 3]]; col[k * 3 + 1] = lut[Cc[k * 3 + 1]]; col[k * 3 + 2] = lut[Cc[k * 3 + 2]];
      }
      const idx = [];
      const inside = (xa, xb, ya, yb) => above.some(r => xa >= r[0] - 1e-3 && xb <= r[1] + 1e-3 && ya >= r[2] - 1e-3 && yb <= r[3] + 1e-3);
      for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
        const xa = x0 + i * st, ya = y0 + j * st;
        if (above.length && inside(xa, xa + st, ya, ya + st)) continue;
        const a = j * nx + i, b = a + 1, c = a + nx + 1, d = a + nx;
        idx.push(a, b, c, a, c, d);
      }
      // jupe sur le pourtour (cache les fissures entre niveaux)
      if (z.level > 0) {
        const per = [];
        for (let i = 0; i < nx; i++) per.push(i);
        for (let j = 1; j < ny; j++) per.push(j * nx + nx - 1);
        for (let i = nx - 2; i >= 0; i--) per.push((ny - 1) * nx + i);
        for (let j = ny - 2; j > 0; j--) per.push(j * nx);
        per.forEach((k, n) => { const o = nV + n; pos[o * 3] = pos[k * 3]; pos[o * 3 + 1] = pos[k * 3 + 1] - 6; pos[o * 3 + 2] = pos[k * 3 + 2]; col.set(col.subarray(k * 3, k * 3 + 3), o * 3); });
        for (let n = 0; n < per.length; n++) { const a = per[n], b = per[(n + 1) % per.length], a2 = nV + n, b2 = nV + (n + 1) % per.length; idx.push(a, b, b2, a, b2, a2); }
      }
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.BufferAttribute(col, 3));
      g.setIndex(nV + ring > 65535 ? new THREE.Uint32BufferAttribute(idx, 1) : new THREE.Uint16BufferAttribute(idx, 1));
      g.computeVertexNormals(); g.computeBoundingSphere();
      const mesh = new THREE.Mesh(g, mat); mesh.receiveShadow = !!this.opts.shadows; mesh.name = 'terrain' + z.level;
      this.scene.add(mesh);
    }
    // mer
    const s = this.m.sea.rect, sea = new THREE.Mesh(new THREE.PlaneGeometry(s[1] - s[0], s[3] - s[2]).rotateX(-Math.PI / 2), this.mats.W_Manche);
    sea.position.set((s[0] + s[1]) / 2, this.m.sea.z, -(s[2] + s[3]) / 2); sea.receiveShadow = !!this.opts.shadows;
    this.scene.add(sea);
  }

  // -------------------------------------------------- monuments (chargés par région)
  buildRegion(region) {
    if (this.built.has(region)) return; this.built.add(region);
    for (const d of this.m.meshes) {
      if (d.region !== region) continue;
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(view(this.buf, d.pos), 3));
      if (d.uv) g.setAttribute('uv', new THREE.BufferAttribute(view(this.buf, d.uv), 2));
      g.setIndex(new THREE.BufferAttribute(view(this.buf, d.idx), 1));
      g.computeVertexNormals();
      const mats = []; d.groups.forEach((gr, i) => { g.addGroup(gr.start, gr.count, i); mats.push(this.mats[gr.mat] || this.mats.A_Tuffeau); });
      const mesh = new THREE.Mesh(g, mats.length === 1 ? mats[0] : mats);
      const water = mats.some(m => m.userData.water);
      mesh.castShadow = !!this.opts.shadows && !water; mesh.receiveShadow = !!this.opts.shadows;
      mesh.name = d.name; this.scene.add(mesh);
      if (d.dest) {
        g.computeBoundingBox();
        const box = g.boundingBox.clone().expandByScalar(2);
        const e = this.destBoxes.find(x => x.dest === d.dest);
        if (e) e.box.union(box); else this.destBoxes.push({ dest: d.dest, box, meshes: [] });
        if (!water && d.name !== 'Provence_Lavande_Luberon') this.destBoxes.find(x => x.dest === d.dest).meshes.push(mesh);
      }
    }
  }

  buildTrees() {
    const keepEvery = this.opts.mobile ? 2 : 1;
    for (const [kind, d] of Object.entries(this.m.trees)) {
      const a = view(this.buf, d); const n = Math.floor(a.length / 4 / keepEvery);
      const geo = treeGeometry(kind);
      const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .9 });
      const im = new THREE.InstancedMesh(geo, mat, n);
      const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), p = new THREE.Vector3(), sc = new THREE.Vector3();
      for (let i = 0; i < n; i++) {
        const k = i * keepEvery * 4; const s = a[k + 3] || 1;
        e.set(0, ((a[k] * 12.9898 + a[k + 2] * 78.233) % 6.283), 0); q.setFromEuler(e);
        p.set(a[k], a[k + 1], a[k + 2]); sc.set(s, s * (0.9 + 0.2 * Math.abs(Math.sin(a[k] * 0.37))), s);
        im.setMatrixAt(i, m4.compose(p, q, sc));
      }
      im.castShadow = !!this.opts.shadows; im.receiveShadow = false; im.computeBoundingSphere();
      im.name = 'arbres_' + kind; this.scene.add(im);
    }
  }

  buildClouds() {
    const tex = cloudTexture(); const per = this.opts.mobile ? 7 : 16;
    let seed = 5; const r = () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296);
    for (const c of this.m.clouds) {
      const group = { center: new THREE.Vector3(...c.p), size: new THREE.Vector3(...c.s), sprites: [] };
      for (let i = 0; i < per; i++) {
        const mat = new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false, opacity: 0, fog: true, color: 0xffffff });
        const sp = new THREE.Sprite(mat);
        let x, y, z; do { x = r() * 2 - 1; y = r() * 2 - 1; z = r() * 2 - 1; } while (x * x + y * y + z * z > 1);
        sp.position.set(c.p[0] + x * c.s[0] * .8, c.p[1] + y * c.s[1] * .55, c.p[2] + z * c.s[2] * .8);
        const k = Math.min(c.s[0], c.s[2]) * (0.9 + r() * 0.9); sp.scale.set(k, k * 0.62, 1);
        sp.userData.base = 0.55 + r() * 0.35; group.sprites.push(sp); this.scene.add(sp);
      }
      this.clouds.push(group);
    }
  }

  // -------------------------------------------------- soleil / ciel par image
  sunAt(f) {
    const K = this.sunKeys; let i = 0; while (i < K.length - 2 && K[i + 1].f < f) i++;
    const a = K[i], b = K[i + 1]; const t = smooth(0, 1, clamp((f - a.f) / (b.f - a.f)));
    const L = (x, y) => x + (y - x) * t;
    return { el: L(a.el, b.el), az: L(a.az, b.az), col: [0, 1, 2].map(j => L(a.col[j], b.col[j])), k: L(a.k, b.k) };
  }
  setSun(s, target) {
    const e = THREE.MathUtils.degToRad(Math.max(s.el, 1.5)), a = THREE.MathUtils.degToRad(s.az);
    // Blender (x, y, z) → three (x, z, -y)
    this.sunDir.set(Math.cos(e) * Math.cos(a), Math.sin(e), -Math.cos(e) * Math.sin(a)).normalize();
    this.sky.material.uniforms.sunPosition.value.copy(this.sunDir);
    this.skyEnv.material.uniforms.sunPosition.value.copy(this.sunDir);
    this.sun.color.setRGB(s.col[0], s.col[1], s.col[2]);
    this.sun.intensity = 0.62 * s.k * (0.55 + 0.45 * smooth(2, 25, s.el));
    if (target) { this.sun.target.position.copy(target); this.sun.position.copy(target).addScaledVector(this.sunDir, 1500); }
    const warm = 1 - smooth(4, 35, s.el);
    this.scene.fog.color.setRGB(0.74 + 0.16 * warm, 0.79 + 0.02 * warm, 0.86 - 0.22 * warm).convertSRGBToLinear();
    this.hemi.intensity = 0.25 + 0.2 * smooth(3, 35, s.el);
    for (const c of this.clouds) for (const sp of c.sprites) sp.material.color.setRGB(1, 0.93 - 0.12 * warm, 0.86 - 0.26 * warm);
    if (this.sunDir.distanceTo(this.lastEnvSun) > 0.035) {
      this.lastEnvSun.copy(this.sunDir);
      const old = this.envRT; this.envRT = this.pmrem.fromScene(this.skyScene, 0, 1, 50000);
      this.scene.environment = this.envRT.texture; this.scene.environmentIntensity = 0.55;
      if (old) old.dispose();
    }
  }

  update(dt, camera) {
    const t = performance.now() * 0.001;
    for (const m of Object.values(this.mats)) if (m.userData.water) { m.userData.water.offset.set(t * 0.004, t * 0.0027); }
    let inside = 0;
    for (const c of this.clouds) {
      const d = camera.position.distanceTo(c.center); const R = Math.max(c.size.x, c.size.z) * 1.6;
      for (const sp of c.sprites) {
        if (d > R + 4000) { sp.visible = false; continue; }
        sp.visible = true;
        const ds = camera.position.distanceTo(sp.position);
        sp.material.opacity = sp.userData.base * smooth(sp.scale.x * 0.15, sp.scale.x * 0.7, ds);
      }
      const q = camera.position.clone().sub(c.center);
      const e = Math.sqrt((q.x / c.size.x) ** 2 + (q.y / c.size.y) ** 2 + (q.z / c.size.z) ** 2);
      inside = Math.max(inside, 1 - smooth(0.55, 1.15, e));
    }
    return { cloudInside: inside };
  }

  pick(raycaster) {
    let best = null;
    for (const d of this.destBoxes) {
      const p = raycaster.ray.intersectBox(d.box, new THREE.Vector3());
      if (p) { const dist = p.distanceTo(raycaster.ray.origin); if (dist < 1800 && (!best || dist < best.dist)) best = { dest: d.dest, dist, entry: d }; }
    }
    return best;
  }
}

// ------------------------------------------------------------ trajectoire caméra (mêmes règles que Blender AUTO_CLAMPED)
export class CameraPath {
  constructor(keys) {
    this.k = keys; this.f = keys.map(k => k.f);
    const ch = (fn) => keys.map(fn);
    this.ch = [0, 1, 2].map(a => ch(k => k.p[a])).concat([0, 1, 2].map(a => ch(k => k.t[a])), [ch(k => k.lens)]);
    // roulis automatique (même formule que le script Blender)
    const yaw = keys.map(k => Math.atan2(-(k.t[2] - k.p[2]), k.t[0] - k.p[0]) * 180 / Math.PI);
    const wrap = a => { while (a > 180) a -= 360; while (a < -180) a += 360; return a; };
    this.ch.push(keys.map((k, i) => {
      if (k.roll != null) return k.roll;
      const i0 = Math.max(i - 1, 0), i1 = Math.min(i + 1, keys.length - 1);
      return clamp(wrap(yaw[i1] - yaw[i0]) / Math.max(keys[i1].f - keys[i0].f, 1) * 1.8, -14, 14);
    }));
    this.slopes = this.ch.map(v => this._slopes(v));
  }
  _slopes(v) {
    const t = this.f, n = v.length, m = new Array(n).fill(0);
    for (let i = 1; i < n - 1; i++) {
      const a = v[i - 1], b = v[i], c = v[i + 1];
      if ((b >= a && b >= c) || (b <= a && b <= c)) m[i] = 0;
      else m[i] = 0.5 * ((b - a) / (t[i] - t[i - 1]) + (c - b) / (t[i + 1] - t[i]));
    }
    return m;
  }
  _eval(c, f) {
    const t = this.f, v = this.ch[c], m = this.slopes[c];
    if (f <= t[0]) return v[0]; if (f >= t[t.length - 1]) return v[v.length - 1];
    let i = 0; while (t[i + 1] < f) i++;
    const h = t[i + 1] - t[i], u = (f - t[i]) / h;
    const h00 = 2 * u ** 3 - 3 * u ** 2 + 1, h10 = u ** 3 - 2 * u ** 2 + u, h01 = -2 * u ** 3 + 3 * u ** 2, h11 = u ** 3 - u ** 2;
    return h00 * v[i] + h10 * h * m[i] + h01 * v[i + 1] + h11 * h * m[i + 1];
  }
  at(f, out) {
    out.pos.set(this._eval(0, f), this._eval(1, f), this._eval(2, f));
    out.target.set(this._eval(3, f), this._eval(4, f), this._eval(5, f));
    out.lens = this._eval(6, f); out.roll = this._eval(7, f);
    return out;
  }
}
