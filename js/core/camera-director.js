// Mise en scène de la caméra : accueil, voyage, finale, orbite des fiches.
import * as THREE from 'three';
import { smooth } from '../world3d.js';
import { CHAPTERS, DESTS } from '../content.js';
import { camera } from './render-loop.js';
import { keyFrame } from './scroll.js';
import { S, chapterById, clamp, ctx, lerp, mouse, mouseS } from './state.js';

const pose = { pos: new THREE.Vector3(), target: new THREE.Vector3(), lens: 24, roll: 0 };
const tmp = { pos: new THREE.Vector3(), target: new THREE.Vector3(), lens: 24, roll: 0 };
const HERO_SUN = { el: 7, az: 15, col: [1, .6, .34], k: 3.2 };
function lensToFov(lens) {
  const a = camera.aspect, hf = 2 * Math.atan(18 / lens);
  let v = 2 * Math.atan(Math.tan(hf / 2) / a);
  if (a < 1) v = Math.min(2 * Math.atan(18 / lens) * 1.05, THREE.MathUtils.degToRad(80));
  return THREE.MathUtils.radToDeg(v);
}
function updateCamera(dt) {
  const y = scrollY, t = performance.now() * 0.001;
  S.heroQ = clamp(y / ctx.L.vh);
  S.p = clamp((y - ctx.L.jTop) / (ctx.L.jH - ctx.L.vh));
  S.finaleQ = clamp((y - ctx.L.fin + ctx.L.vh) / (ctx.L.finH));
  // mode d'affichage
  const filmCover = y > ctx.L.film + ctx.L.vh * .55 && y < ctx.L.exp - ctx.L.vh * .55;
  const inMap = y >= ctx.L.exp - ctx.L.vh * .55 && y < ctx.L.dest - ctx.L.vh * .35;
  const inDest = y >= ctx.L.dest - ctx.L.vh * .35 && y < ctx.L.fin - ctx.L.vh * .2;
  S.mode = S.overlay ? (S.fiche ? 'orbit' : 'off') : filmCover || inDest ? 'off' : inMap ? 'map' : 'world';
  if (S.mode !== 'world' && S.mode !== 'orbit') return;
  let sun, veil = 0, mp = ctx.reduced ? 0 : 1, fogK = 1;
  if (S.mode === 'orbit') {
    const dp = ctx.data.manifest.dests[S.fiche] || [0, 0, 0];
    const R = { 'tour-eiffel': 95, chambord: 115, etretat: 130, 'mont-saint-michel': 150, gordes: 120, verdon: 150, annecy: 260, 'mont-blanc': 560 }[S.fiche] || 150;
    S.orbitA += dt * (ctx.reduced ? 0 : 0.06); const a = S.orbitA + S.drag + 3.6;
    tmp.pos.set(dp[0] + Math.cos(a) * R, dp[1] + R * 0.42, dp[2] + Math.sin(a) * R);
    tmp.target.set(dp[0], dp[1], dp[2]); tmp.lens = 28; tmp.roll = 0;
    sun = ctx.world.sunAt(keyFrame(chapterById[DESTS[S.fiche].chapter]));
  } else if (y < ctx.L.jTop && S.heroQ < 0.86) {
    // accueil : le massif du Mont-Blanc à l'aube
    const mb = ctx.data.manifest.dests['mont-blanc']; const a = 3.55 + (ctx.reduced ? 0 : t * 0.012);
    const up = S.heroQ * 300;
    tmp.pos.set(mb[0] + Math.cos(a) * 520, mb[1] + 20 + up, mb[2] - Math.sin(a) * 520);
    tmp.target.set(mb[0], mb[1] + 20 + up * 1.4, mb[2]); tmp.lens = 30; tmp.roll = 0;
    sun = HERO_SUN; veil = smooth(0.3, 0.85, S.heroQ); fogK = 0.55;
  } else if (y < ctx.L.fin - ctx.L.vh) {
    // voyage
    let f = 1 + S.p * 431;
    if (ctx.reduced) { const c = CHAPTERS.find(c => f <= c.frames[1]) || CHAPTERS[4]; f = keyFrame(c); }
    S.frame = f; ctx.path.at(f, tmp); sun = ctx.world.sunAt(f);
    if (!ctx.reduced) {
      veil = Math.max(1 - smooth(0, 0.012, S.p), ...[72, 144, 216, 288].map(b => 0.3 * (1 - smooth(0, 7, Math.abs(f - b)))));
    }
  } else {
    // final : la caméra s'éloigne du territoire
    ctx.path.at(432, tmp); const q = smooth(0, 1, S.finaleQ);
    const pano = new THREE.Vector3(1250, 2100, 1700), pt = new THREE.Vector3(1450, 0, -250);
    tmp.pos.lerp(pano, q); tmp.target.lerp(pt, q); tmp.lens = lerp(tmp.lens, 30, q); tmp.roll *= 1 - q;
    const s0 = ctx.world.sunAt(432); sun = { ...s0, el: lerp(s0.el, 12, q) }; fogK = lerp(1, 0.28, q);
  }
  // lissage (inertie de drone) + parallaxe souris
  const k = 1 - Math.pow(ctx.reduced ? 0.0001 : 0.0009, dt);
  pose.pos.lerp(tmp.pos, k); pose.target.lerp(tmp.target, k); pose.lens = lerp(pose.lens, tmp.lens, k); pose.roll = lerp(pose.roll, tmp.roll, k);
  if (pose.pos.distanceTo(tmp.pos) > 400) { pose.pos.copy(tmp.pos); pose.target.copy(tmp.target); }
  mouseS.lerp(mouse, 1 - Math.pow(0.02, dt));
  camera.position.copy(pose.pos);
  const dir = pose.target.clone().sub(pose.pos); const dist = dir.length();
  const right = new THREE.Vector3().crossVectors(dir, camera.up).normalize();
  const upv = new THREE.Vector3().crossVectors(right, dir).normalize();
  const look = pose.target.clone().addScaledVector(right, mouseS.x * dist * 0.045 * mp).addScaledVector(upv, mouseS.y * dist * 0.03 * mp);
  camera.lookAt(look); camera.rotateZ(THREE.MathUtils.degToRad(pose.roll));
  camera.fov = lensToFov(pose.lens); camera.updateProjectionMatrix();
  ctx.world.setSun(sun, pose.target);
  // brume plus dense avant les Alpes : les sommets lointains ne dominent pas Paris ou la Normandie
  const fd = S.mode === 'world' && y >= ctx.L.jTop && y < ctx.L.fin - ctx.L.vh ? lerp(0.00095, 0.0005, smooth(245, 300, S.frame)) : 0.00056;
  ctx.world.scene.fog.density = fd * fogK;
  S.veil = veil;
}

export { updateCamera };
