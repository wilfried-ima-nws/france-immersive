// Point d’entrée : démarre les modules dans un ordre explicite.
import { loadWorld, World, CameraPath } from './world3d.js';
import { FranceMap } from './mapfrance.js';
import { REGIONS } from './content.js';
import { updateCamera } from './core/camera-director.js';
import { idle, ldSet } from './core/loader.js';
import { camera, loop, renderer, resize } from './core/render-loop.js';
import { computeLayout, goto, scrollToY } from './core/scroll.js';
import { $, S, ctx, isMobile, isTouch } from './core/state.js';
import { buildChapters, introAnim } from './ui/chapters.js';
import { onPointer, setupCursor } from './ui/cursor.js';
import { buildExplorerLists, openDrawer, wireMap } from './ui/explorer.js';
import { buildFilmHud, setupFilm } from './ui/film.js';
import { setReduced, wireControls } from './ui/menu.js';
import { buildDestGrid, openFiche, openRegionPage, revealOnView } from './ui/overlays.js';
import { wireWorldClick } from './ui/picking.js';

function buildUI() {
  buildChapters();
  buildFilmHud();
  buildExplorerLists();
  buildDestGrid();
  wireControls();
  wireMap();
  wireWorldClick();
  addEventListener('pointermove', onPointer, { passive: true });
  // film
  setupFilm();
  // animations d'apparition : le texte est visible par défaut et ne s'anime qu'à son entrée à l'écran
  revealOnView('#destinations .sec-head > *', .12);
  revealOnView('#dest-grid .card', .08);
  revealOnView('.explorer-head > *', .1);
  revealOnView('#finale-quote', 0, 60);
  revealOnView('.finale-links, .finale-foot', .1);
  // curseur
  if (!isTouch) setupCursor();
  setReduced(ctx.reduced, true);
  addEventListener('resize', () => { resize(); computeLayout(); ScrollTrigger.refresh(); });
  if (document.fonts) document.fonts.ready.then(() => { computeLayout(); ScrollTrigger.refresh(); });
}
async function boot() {
  try {
    ctx.data = await loadWorld('data/', p => ldSet(p * 0.8, 'Chargement du territoire'));
  } catch (e) {
    $('#ld-err').style.display = 'block'; $('#ld-err').textContent = 'Le monde 3D n’a pas pu être chargé. Vérifiez votre connexion puis rechargez la page.'; return;
  }
  ldSet(0.85, 'Construction des paysages');
  await new Promise(r => setTimeout(r, 30));
  ctx.world = new World(renderer, ctx.data, { mobile: isMobile, shadows: !isMobile });
  // même réglages pour le ciel servant à l'éclairage
  for (const k of ['turbidity', 'rayleigh', 'mieCoefficient', 'mieDirectionalG']) ctx.world.skyEnv.material.uniforms[k].value = ctx.world.sky.material.uniforms[k].value;
  ctx.path = new CameraPath(ctx.data.manifest.camera);
  ctx.world.buildTerrain(); ctx.world.buildRegion('paris');
  ldSet(0.95, 'Lever du soleil');
  ctx.fmap = new FranceMap(REGIONS);
  buildUI();
  resize();
  computeLayout();
  updateCamera(0.016);
  renderer.compile(ctx.world.scene, camera);
  ldSet(1, 'Prêt');
  // chargement différé des régions suivantes, dans l'ordre du voyage
  const queue = ['loire', 'normandie', 'provence', 'alpes', 'france', '__trees', '__clouds'];
  const next = () => {
    const r = queue.shift(); if (!r) return;
    if (r === '__trees') ctx.world.buildTrees(); else if (r === '__clouds') ctx.world.buildClouds(); else ctx.world.buildRegion(r);
    // précompilation des shaders pour éviter les à-coups à l'arrivée dans la région
    const done = () => idle(next);
    if (renderer.compileAsync) renderer.compileAsync(ctx.world.scene, camera).then(done, done); else { renderer.compile(ctx.world.scene, camera); done(); }
  };
  idle(next);
  setTimeout(() => { $('#loader').classList.add('done'); introAnim(); }, 350);
  requestAnimationFrame(loop);
}
if (!window.WebGLRenderingContext) { $('#ld-err').style.display = 'block'; $('#ld-err').textContent = 'Votre navigateur ne prend pas en charge WebGL.'; }
else boot();
// accès de débogage (console) : FI.goto('chapter:alpes') — seulement avec ?debug=1 ou ?perf=1
// (aussi #debug, #perf, #perf-auto : seule forme d'adresse qui traverse l'aperçu claude.ai)
const params = new URLSearchParams(location.search), hash = location.hash.slice(1);
const wantPerf = params.has('perf') || hash.startsWith('perf');
if (params.has('debug') || hash === 'debug' || wantPerf) window.FI = { camera, world: () => ctx.world, goto, scrollToY: (y) => scrollToY(y, true), state: S, layout: () => ctx.L, openFiche, openRegionPage, openDrawer };
// panneau de mesure pour les tests sur appareils réels (?perf=1, ?perf=1&auto=1) : chargé seulement à la demande
if (wantPerf) import('./dev/perf.js').then(m => m.start());
