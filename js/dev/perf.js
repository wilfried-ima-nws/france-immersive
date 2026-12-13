// Panneau de mesure de performance, pour les tests sur appareils réels.
// Activé par ?perf=1 ou #perf (et ?perf=1&auto=1 ou #perf-auto pour le parcours automatique). Absent sinon : aucun coût pour les visiteurs.
// N'utilise que l'interface de débogage window.FI, ce qui permet de mesurer v1.0 et B1 avec le même outil.

const q = new URLSearchParams(location.search);
const T0 = performance.now();
const css = `#fi-perf{position:fixed;left:8px;top:8px;z-index:99999;font:12px/1.35 ui-monospace,Menlo,Consolas,monospace;color:#e8ffe8;background:rgba(0,0,0,.78);
  padding:8px 10px;border-radius:8px;max-width:min(92vw,420px);pointer-events:auto}#fi-perf b{color:#9f9}#fi-perf button{font:inherit;margin:6px 6px 0 0;padding:4px 8px;border-radius:6px;border:1px solid #9f9;background:#123;color:#e8ffe8}
  #fi-perf textarea{width:100%;height:160px;margin-top:6px;font:11px ui-monospace,monospace;background:#000;color:#cfc;border:1px solid #363}`;

function gpuName() {
  try { const gl = document.createElement('canvas').getContext('webgl'); const e = gl.getExtension('WEBGL_debug_renderer_info');
    return e ? gl.getParameter(e.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER); } catch { return 'inconnu'; }
}
const pct = (a, p) => { if (!a.length) return null; const s = [...a].sort((x, y) => x - y); return s[Math.min(s.length - 1, Math.floor(p * s.length))]; };
const r1 = (v) => v == null ? null : Math.round(v * 10) / 10;

export function start() {
  const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
  const el = document.createElement('div'); el.id = 'fi-perf'; el.innerHTML = '<b>Mesure</b> · en attente du chargement…'; document.body.appendChild(el);
  const frames = {}; let last = 0, phase = 'chargement', readyAt = null, running = true;
  const section = () => {
    const FI = window.FI; if (!FI) return 'chargement';
    const S = FI.state, L = FI.layout(), y = scrollY;
    if (S.overlay) return S.fiche ? 'fiche (orbite 3D)' : 'page superposée';
    if (S.mode === 'map') return 'carte';
    if (S.mode === 'off') return y >= L.dest - L.vh ? 'destinations' : 'film';
    if (y < L.jTop) return 'accueil';
    if (y >= L.fin - L.vh) return 'finale';
    const f = S.frame; return f < 73 ? 'Paris' : f < 145 ? 'Loire' : f < 217 ? 'Normandie' : f < 289 ? 'Provence' : 'Alpes';
  };
  let info = {};
  function tick() {
    if (!running) return; requestAnimationFrame(tick);
    const t = performance.now();   // horloge réelle (l'horodatage de requestAnimationFrame peut être accéléré par les outils de test)
    if (readyAt == null && document.querySelector('#loader.done')) readyAt = performance.now();
    if (last && readyAt != null) {
      const dt = t - last; phase = section(); (frames[phase] ||= { dt: [], calls: [], tris: [] }).dt.push(dt);
      const w = window.FI && window.FI.world && window.FI.world();
      if (w && w.r && frames[phase].dt.length % 10 === 0) { frames[phase].calls.push(w.r.info.render.calls); frames[phase].tris.push(w.r.info.render.triangles); }
    }
    last = t;
    if (readyAt != null && Math.floor(t / 500) !== Math.floor((t - 16) / 500)) {
      const a = frames[phase]?.dt.slice(-60) || []; const fps = a.length ? 1000 / (a.reduce((s, x) => s + x, 0) / a.length) : 0;
      el.innerHTML = `<b>Mesure</b> · ${phase} · ${fps.toFixed(0)} images/s` + (auto ? ` · parcours ${Math.min(100, Math.round((performance.now() - autoT0) / AUTO_MS * 100))} %` : '') +
        `<br><button id="fi-perf-end">Terminer et afficher le résumé</button>`;
      el.querySelector('#fi-perf-end').onclick = finish;
    }
  }
  requestAnimationFrame(tick);

  function summary() {
    const res = performance.getEntriesByType('resource'), nav = performance.getEntriesByType('navigation')[0];
    const before = res.filter(r => readyAt == null || r.responseEnd <= readyAt);
    const sum = (a, k) => a.reduce((s, r) => s + (r[k] || 0), 0);
    const parties = {};
    for (const [k, v] of Object.entries(frames)) {
      const dt = v.dt.slice(5); if (dt.length < 10) continue;
      parties[k] = { images: dt.length, images_par_s_mediane: r1(1000 / pct(dt, .5)), images_par_s_5pc_plus_lentes: r1(1000 / pct(dt, .95)),
        temps_image_ms_mediane: r1(pct(dt, .5)), temps_image_ms_p95: r1(pct(dt, .95)), images_au_dela_de_50ms: dt.filter(x => x > 50).length,
        appels_de_rendu: pct(v.calls, .5), triangles: pct(v.tris, .5) };
    }
    return {
      outil: 'France Immersive — panneau de mesure v1', version_mesuree: document.querySelector('script[src*="main.js"]') ? 'B1' : 'v1.0',
      date: new Date().toISOString(), adresse: location.origin + location.pathname, navigateur: navigator.userAgent, gpu: gpuName(),
      ecran: { largeur: innerWidth, hauteur: innerHeight, densite: devicePixelRatio, rendu_dpr: window.FI?.world?.()?.r?.getPixelRatio?.() ?? null },
      chargement: { premiere_image_3d_s: readyAt == null ? null : r1((readyAt) / 1000), page_chargee_s: nav ? r1(nav.loadEventEnd / 1000) : null,
        octets_transferes_avant_3d: sum(before, 'transferSize'), octets_transferes_total: sum(res, 'transferSize'), requetes: res.length,
        note: 'octets à 0 : navigateur qui ne les expose pas (certains Safari) ou fichiers en cache — vider le cache avant la mesure' },
      memoire_js_mo: performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1048576) : null,
      parties,
    };
  }
  function finish() {
    running = false; const s = summary(), txt = JSON.stringify(s, null, 1);
    el.innerHTML = `<b>Résumé</b> · copiez ce texte et collez-le dans la conversation<br><button id="fi-c">Copier</button><button id="fi-d">Télécharger</button><textarea readonly></textarea>`;
    el.querySelector('textarea').value = txt;
    el.querySelector('#fi-c').onclick = async () => { try { await navigator.clipboard.writeText(txt); el.querySelector('#fi-c').textContent = 'Copié'; } catch { el.querySelector('textarea').select(); } };
    el.querySelector('#fi-d').onclick = () => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([txt], { type: 'application/json' })); a.download = `mesure-${s.version_mesuree}-${Date.now()}.json`; a.click(); };
    window.__FI_PERF = s;
  }
  // ------------------------------------------------ parcours automatique (≈ 95 s)
  const auto = q.get('auto') === '1' || location.hash === '#perf-auto'; const AUTO_MS = 95000; let autoT0 = 0;
  if (auto) {
    const wait = setInterval(() => {
      if (!window.FI || !document.querySelector('#loader.done')) return; clearInterval(wait);
      setTimeout(run, 4000);   // laisser finir le chargement des régions en tâche de fond
    }, 200);
  }
  const sleep = (ms) => new Promise(r => setTimeout(r, ms));
  async function glide(y0, y1, ms) {   // défilement régulier, comme un visiteur
    const t0 = performance.now();
    for (;;) { const k = Math.min(1, (performance.now() - t0) / ms); window.FI.scrollToY(y0 + (y1 - y0) * k); if (k >= 1) break; await new Promise(r => requestAnimationFrame(r)); }
  }
  async function run() {
    autoT0 = performance.now(); const FI = window.FI, L = FI.layout();
    await sleep(5000);                                                          // accueil
    await glide(0, L.jTop, 2000);
    await glide(L.jTop, L.jTop + L.jH - L.vh, 50000);                             // voyage
    await glide(L.film, L.film + L.filmH - L.vh, 10000);                          // film
    FI.scrollToY(L.exp + 10); await sleep(2500); FI.openDrawer('bre'); await sleep(2500);   // carte
    dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }));
    FI.openFiche('annecy'); await sleep(8000);                                  // fiche, orbite 3D
    dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' })); await sleep(500);
    await glide(L.fin, L.fin + L.finH - L.vh, 6000); await sleep(1500);         // finale
    finish();
  }
}
