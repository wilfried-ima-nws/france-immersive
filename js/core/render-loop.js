// Rendu WebGL : moteur, caméra, boucle d’animation, résolution adaptative, redimensionnement.
import * as THREE from 'three';
import { updateCamera } from './camera-director.js';
import { $, S, ctx, isMobile, isTouch } from './state.js';
import { updateChapters, updateHero } from '../ui/chapters.js';
import { updateCursor } from '../ui/cursor.js';
import { placeLabels } from '../ui/explorer.js';
import { updateFilm } from '../ui/film.js';
import { highlight, pickMonument } from '../ui/picking.js';
import { updateRail } from '../ui/rail.js';

const canvas = $('#gl');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: !isMobile, powerPreference: 'high-performance' });
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.62;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = !isMobile;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
let dprMax = isMobile ? 1.25 : Math.min(devicePixelRatio, 1.75), dpr = dprMax;
renderer.setPixelRatio(dpr);
const camera = new THREE.PerspectiveCamera(50, innerWidth / innerHeight, 0.5, 40000);
camera.up.set(0, 1, 0);
let last = performance.now(), slow = 0, fast = 0;
const ray = new THREE.Raycaster();
function loop(now) {
  requestAnimationFrame(loop);
  const dt = Math.min((now - last) / 1000, 0.1); last = now;
  updateCamera(dt);
  updateRail(); updateChapters(); updateFilm();
  updateCursor();
  let cloud = 0;
  if (S.mode === 'world' || S.mode === 'orbit') {
    canvas.style.visibility = 'visible';
    const info = ctx.world.update(dt, camera); cloud = info.cloudInside;
    if (S.mode === 'world' && !isTouch && !S.overlay && ctx.pointerSeen) pickMonument(); else if (S.hover && S.mode !== 'world') { highlight(S.hover, false); S.hover = null; $('#tooltip').classList.remove('on'); }
    renderer.render(ctx.world.scene, camera);
  } else if (S.mode === 'map') {
    canvas.style.visibility = 'visible';
    ctx.fmap.update(now / 1000, dt); renderer.render(ctx.fmap.scene, ctx.fmap.camera); placeLabels();
  } else { canvas.style.visibility = 'hidden'; }
  $('#veil').style.opacity = S.mode === 'world' ? Math.max(S.veil || 0, cloud * 0.6) : 0;
  $('#vignette').classList.toggle('off', S.mode === 'map');
  updateHero();
  // résolution adaptative
  if (dt > 0.034) slow += dt; else fast += dt;
  if (slow > 1.5 && dpr > 0.7) { dpr = Math.max(0.7, dpr * 0.85); renderer.setPixelRatio(dpr); slow = fast = 0; }
  if (fast > 6 && dpr < dprMax) { dpr = Math.min(dprMax, dpr * 1.1); renderer.setPixelRatio(dpr); slow = fast = 0; }
}
function resize() {
  renderer.setSize(innerWidth, innerHeight, false);
  camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix();
  ctx.fmap && ctx.fmap.resize(innerWidth, innerHeight);
}

export { camera, canvas, fast, loop, ray, renderer, resize };
