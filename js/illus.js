// Illustrations génératives (régions sans images du film) — paysages stylisés peints sur canvas.
const cache = {};
function rng(seed) { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }
function ridge(ctx, w, h, base, amp, freq, color, seed, rough = 0.5) {
  const r = rng(seed); const ph = [r() * 10, r() * 10, r() * 10];
  ctx.beginPath(); ctx.moveTo(0, h);
  for (let x = 0; x <= w; x += 4) {
    const t = x / w;
    const y = base - amp * (Math.sin(t * freq + ph[0]) * 0.5 + Math.sin(t * freq * 2.3 + ph[1]) * 0.3 * rough + Math.sin(t * freq * 5.1 + ph[2]) * 0.2 * rough);
    ctx.lineTo(x, y);
  }
  ctx.lineTo(w, h); ctx.closePath(); ctx.fillStyle = color; ctx.fill();
}
function sky(ctx, w, h, top, mid, bottom, sunX, sunY) {
  const g = ctx.createLinearGradient(0, 0, 0, h);
  g.addColorStop(0, top); g.addColorStop(0.55, mid); g.addColorStop(1, bottom);
  ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
  const s = ctx.createRadialGradient(sunX, sunY, 0, sunX, sunY, w * 0.45);
  s.addColorStop(0, 'rgba(255,232,190,0.85)'); s.addColorStop(0.12, 'rgba(255,210,150,0.35)'); s.addColorStop(1, 'rgba(255,200,140,0)');
  ctx.fillStyle = s; ctx.fillRect(0, 0, w, h);
}
function sea(ctx, w, h, y, c1, c2) {
  const g = ctx.createLinearGradient(0, y, 0, h); g.addColorStop(0, c1); g.addColorStop(1, c2);
  ctx.fillStyle = g; ctx.fillRect(0, y, w, h - y);
  ctx.strokeStyle = 'rgba(255,236,200,0.18)'; ctx.lineWidth = 1;
  const r = rng(7);
  for (let i = 0; i < 60; i++) { const yy = y + Math.pow(r(), 1.6) * (h - y); const x = r() * w; ctx.beginPath(); ctx.moveTo(x, yy); ctx.lineTo(x + 10 + r() * 40, yy); ctx.stroke(); }
}
function grain(ctx, w, h) {
  const img = ctx.getImageData(0, 0, w, h); const d = img.data; const r = rng(3);
  for (let i = 0; i < d.length; i += 4) { const n = (r() - 0.5) * 14; d[i] += n; d[i + 1] += n; d[i + 2] += n; }
  ctx.putImageData(img, 0, 0);
  const v = ctx.createRadialGradient(w / 2, h / 2, h * 0.3, w / 2, h / 2, w * 0.75);
  v.addColorStop(0, 'rgba(8,11,14,0)'); v.addColorStop(1, 'rgba(8,11,14,0.55)');
  ctx.fillStyle = v; ctx.fillRect(0, 0, w, h);
}
const P = { // palette maison
  dawnTop: '#1d3247', dawnMid: '#c99a6a', dawnLow: '#f0d2a4', gold: '#C8A875', deep: '#163D55', green: '#627C68', night: '#080B0E', graph: '#171C20'
};
const PAINTERS = {
  bretagne(ctx, w, h) {
    sky(ctx, w, h, '#22384a', '#b98d6a', '#e8c9a0', w * 0.72, h * 0.42); sea(ctx, w, h, h * 0.58, '#3b5a68', '#13293a');
    ctx.fillStyle = '#1b2228'; ctx.beginPath(); ctx.moveTo(0, h * 0.62); ctx.quadraticCurveTo(w * 0.18, h * 0.5, w * 0.36, h * 0.6); ctx.lineTo(w * 0.42, h); ctx.lineTo(0, h); ctx.fill();
    // phare
    const x = w * 0.2, y = h * 0.53; ctx.fillStyle = '#e9e2d2'; ctx.beginPath(); ctx.moveTo(x - 9, y); ctx.lineTo(x - 6, y - 70); ctx.lineTo(x + 6, y - 70); ctx.lineTo(x + 9, y); ctx.fill();
    ctx.fillStyle = '#8a2f2a'; ctx.fillRect(x - 7, y - 50, 14, 10); ctx.fillRect(x - 7, y - 28, 15, 9);
    ctx.fillStyle = '#ffd59a'; ctx.fillRect(x - 5, y - 80, 10, 10); ctx.fillStyle = '#1b2228'; ctx.fillRect(x - 7, y - 84, 14, 4);
    const g = ctx.createRadialGradient(x, y - 75, 0, x, y - 75, 60); g.addColorStop(0, 'rgba(255,220,160,0.6)'); g.addColorStop(1, 'rgba(255,220,160,0)'); ctx.fillStyle = g; ctx.fillRect(x - 60, y - 135, 120, 120);
    for (let i = 0; i < 6; i++) { ctx.fillStyle = '#20282e'; ctx.beginPath(); const rx = w * (0.5 + i * 0.08), ry = h * (0.66 + (i % 3) * 0.06); ctx.ellipse(rx, ry, 26 - i * 2, 9, 0, Math.PI, 0); ctx.fill(); }
  },
  hdf(ctx, w, h) {
    sky(ctx, w, h, '#2a3b4c', '#a8a39a', '#e2d6c0', w * 0.3, h * 0.35); sea(ctx, w, h, h * 0.6, '#5a6e72', '#22323a');
    ctx.fillStyle = '#d9d3c5'; ctx.beginPath(); ctx.moveTo(w * 0.45, h * 0.6); ctx.lineTo(w * 0.52, h * 0.42); ctx.lineTo(w, h * 0.38); ctx.lineTo(w, h * 0.62); ctx.fill();
    ctx.fillStyle = '#627C68'; ctx.beginPath(); ctx.moveTo(w * 0.52, h * 0.42); ctx.lineTo(w, h * 0.38); ctx.lineTo(w, h * 0.41); ctx.lineTo(w * 0.53, h * 0.445); ctx.fill();
    // beffroi
    const x = w * 0.82, y = h * 0.39; ctx.fillStyle = '#2a2622'; ctx.fillRect(x - 8, y - 70, 16, 70); ctx.beginPath(); ctx.moveTo(x - 11, y - 70); ctx.lineTo(x, y - 100); ctx.lineTo(x + 11, y - 70); ctx.fill();
    ctx.fillRect(x - 12, y - 74, 24, 5); ctx.fillStyle = '#C8A875'; ctx.fillRect(x - 3, y - 60, 6, 8);
  },
  grandest(ctx, w, h) {
    sky(ctx, w, h, '#283a4c', '#c89f74', '#efd7ae', w * 0.65, h * 0.38);
    ridge(ctx, w, h, h * 0.5, 30, 3, '#5d6f63', 11); ridge(ctx, w, h, h * 0.62, 26, 2.2, '#56703f', 12);
    ctx.strokeStyle = 'rgba(30,45,25,0.55)'; ctx.lineWidth = 2;
    for (let i = 0; i < 26; i++) { const t = i / 26; ctx.beginPath(); ctx.moveTo(w * t, h); ctx.quadraticCurveTo(w * (0.5 + (t - 0.5) * 0.6), h * 0.75, w * (0.5 + (t - 0.5) * 0.25), h * 0.62); ctx.stroke(); }
    const x = w * 0.3, y = h * 0.52; ctx.fillStyle = '#4a2f2a';
    ctx.fillRect(x - 14, y - 40, 28, 40); ctx.fillRect(x - 5, y - 80, 10, 40); ctx.beginPath(); ctx.moveTo(x - 6, y - 80); ctx.lineTo(x, y - 120); ctx.lineTo(x + 6, y - 80); ctx.fill();
  },
  bourgogne(ctx, w, h) {
    sky(ctx, w, h, '#2b3a46', '#b98a63', '#ebcf9e', w * 0.5, h * 0.4);
    ridge(ctx, w, h, h * 0.48, 22, 2.5, '#6a7c6c', 21); ridge(ctx, w, h, h * 0.58, 30, 1.8, '#7d8a4a', 22);
    ctx.fillStyle = '#5c6b35'; ctx.fillRect(0, h * 0.68, w, h * 0.32);
    ctx.strokeStyle = 'rgba(40,52,22,0.7)'; ctx.lineWidth = 3;
    for (let i = 0; i < 30; i++) { const y = h * 0.69 + i * i * 0.45; ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y + 6); ctx.stroke(); }
    // toits vernissés
    const x = w * 0.7, y = h * 0.6; ctx.fillStyle = '#e6dcc6'; ctx.fillRect(x - 40, y - 22, 80, 22);
    ctx.fillStyle = '#9b4a2a'; ctx.beginPath(); ctx.moveTo(x - 46, y - 22); ctx.lineTo(x, y - 52); ctx.lineTo(x + 46, y - 22); ctx.fill();
    ctx.fillStyle = '#C8A875'; for (let i = 0; i < 5; i++) ctx.fillRect(x - 30 + i * 13, y - 34 + Math.abs(i - 2) * 5, 6, 4);
  },
  aquitaine(ctx, w, h) {
    sky(ctx, w, h, '#22374a', '#d29a6a', '#f2d1a0', w * 0.25, h * 0.45); sea(ctx, w, h, h * 0.62, '#2f5d6b', '#0f2a38');
    ctx.fillStyle = '#d8b884'; ctx.beginPath(); ctx.moveTo(w * 0.35, h * 0.64); ctx.quadraticCurveTo(w * 0.62, h * 0.28, w * 0.95, h * 0.5); ctx.lineTo(w, h * 0.52); ctx.lineTo(w, h); ctx.lineTo(w * 0.3, h); ctx.fill();
    ctx.fillStyle = 'rgba(120,80,40,0.25)'; ctx.beginPath(); ctx.moveTo(w * 0.62, h * 0.37); ctx.quadraticCurveTo(w * 0.8, h * 0.45, w, h * 0.52); ctx.lineTo(w, h); ctx.lineTo(w * 0.7, h); ctx.fill();
    ridge(ctx, w, h, h * 0.78, 12, 6, '#2f4630', 31);
  },
  occitanie(ctx, w, h) {
    sky(ctx, w, h, '#26364a', '#c58c63', '#f0cf9c', w * 0.75, h * 0.35);
    ridge(ctx, w, h, h * 0.5, 40, 2, '#5c6a70', 41, 0.8); ridge(ctx, w, h, h * 0.66, 16, 3, '#6b6a44', 42);
    ctx.fillStyle = '#2b2521'; const base = h * 0.62;
    ctx.fillRect(w * 0.15, base - 30, w * 0.62, 30);
    for (let i = 0; i < 9; i++) { const x = w * (0.15 + i * 0.0775); ctx.fillRect(x - 9, base - 52, 18, 52); ctx.beginPath(); ctx.moveTo(x - 11, base - 52); ctx.lineTo(x, base - 80); ctx.lineTo(x + 11, base - 52); ctx.fill(); }
    ctx.fillStyle = '#C8A875'; for (let i = 0; i < 9; i++) { const x = w * (0.15 + i * 0.0775); ctx.fillRect(x - 2, base - 40, 4, 6); }
  },
  corse(ctx, w, h) {
    sky(ctx, w, h, '#1e3448', '#b88c6c', '#ecc9a0', w * 0.8, h * 0.4); sea(ctx, w, h, h * 0.6, '#1f5f70', '#0b2433');
    ridge(ctx, w, h, h * 0.45, 70, 2.5, '#3c4a52', 51, 0.9); ridge(ctx, w, h, h * 0.6, 40, 3.5, '#7a3e2c', 52, 0.9);
    const x = w * 0.68, y = h * 0.55; ctx.fillStyle = '#cbb894'; ctx.beginPath(); ctx.moveTo(x - 12, y); ctx.lineTo(x - 10, y - 38); ctx.lineTo(x + 10, y - 38); ctx.lineTo(x + 12, y); ctx.fill();
    ctx.fillStyle = '#8c7a5c'; ctx.fillRect(x - 12, y - 42, 24, 5);
  },
  paysloire(ctx, w, h) {
    sky(ctx, w, h, '#27384a', '#bc9068', '#edd3a7', w * 0.55, h * 0.4);
    ridge(ctx, w, h, h * 0.55, 14, 2, '#5e7262', 61); ctx.fillStyle = '#c7b58f';
    const g = ctx.createLinearGradient(0, h * 0.62, 0, h); g.addColorStop(0, '#8fa3a8'); g.addColorStop(1, '#243a48');
    ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(0, h * 0.7); ctx.quadraticCurveTo(w * 0.5, h * 0.6, w, h * 0.68); ctx.lineTo(w, h * 0.8); ctx.quadraticCurveTo(w * 0.5, h * 0.74, 0, h * 0.86); ctx.fill();
    ctx.fillStyle = '#41583a'; ctx.fillRect(0, h * 0.84, w, h * 0.16);
    const x = w * 0.38, y = h * 0.6; ctx.fillStyle = '#e8dfca'; ctx.fillRect(x - 50, y - 30, 100, 30);
    for (const dx of [-50, 50]) { ctx.fillRect(x + dx - 10, y - 42, 20, 42); ctx.fillStyle = '#3a4250'; ctx.beginPath(); ctx.moveTo(x + dx - 12, y - 42); ctx.lineTo(x + dx, y - 66); ctx.lineTo(x + dx + 12, y - 42); ctx.fill(); ctx.fillStyle = '#e8dfca'; }
    ctx.fillStyle = '#3a4250'; ctx.beginPath(); ctx.moveTo(x - 52, y - 30); ctx.lineTo(x - 40, y - 46); ctx.lineTo(x + 40, y - 46); ctx.lineTo(x + 52, y - 30); ctx.fill();
  },
};
export function illustration(kind, w = 1280, h = 720) {
  const key = kind + w;
  if (cache[key]) return cache[key];
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const ctx = c.getContext('2d');
  const sx = w / 1280; ctx.save(); ctx.scale(sx, sx);
  (PAINTERS[kind] || PAINTERS.bourgogne)(ctx, 1280, 720);
  ctx.restore(); grain(ctx, w, h);
  return (cache[key] = c.toDataURL('image/jpeg', 0.86));
}
