// Survol et clic sur les monuments du monde 3D.
import * as THREE from 'three';
import { DESTS } from '../content.js';
import { camera, canvas, ray } from '../core/render-loop.js';
import { $, S, ctx, mouse } from '../core/state.js';
import { setCursorHover } from './cursor.js';
import { openFiche } from './overlays.js';

function wireWorldClick() {
  // monde : survol / clic sur les monuments
  addEventListener('click', e => { if (S.hover && S.mode === 'world' && !S.overlay && !e.target.closest('a,button,#menu,#top,.chap .acts,dialog')) openFiche(S.hover, e); });
}
let pickT = 0;
function pickMonument() {
  const now = performance.now(); if (now - pickT < 90) return; pickT = now;
  ray.setFromCamera(mouse, camera);
  const hit = ctx.world.pick(ray); const id = hit ? hit.dest : null;
  if (id !== S.hover) {
    if (S.hover) highlight(S.hover, false);
    S.hover = id; if (id) highlight(id, true);
    canvas.style.cursor = id ? 'pointer' : ''; setCursorHover(!!id);
  }
  const tt = $('#tooltip');
  if (id) { tt.innerHTML = `<b>${DESTS[id].name}</b> · ouvrir la fiche`; tt.style.left = ctx.cx + 'px'; tt.style.top = ctx.cy + 'px'; tt.classList.add('on'); }
  else tt.classList.remove('on');
}
function highlight(id, on) {
  const e = ctx.world.destBoxes.find(d => d.dest === id); if (!e) return;
  for (const m of e.meshes) {
    if (!m.userData.own) { m.material = Array.isArray(m.material) ? m.material.map(x => x.clone()) : m.material.clone(); m.userData.own = true; }
    for (const mat of [].concat(m.material)) { mat.emissive = new THREE.Color(0xC8A875); gsap.to(mat, { emissiveIntensity: on ? .35 : 0, duration: .6 }); }
  }
}

export { highlight, pickMonument, wireWorldClick };
