// Explorateur : liste et étiquettes des régions, tiroir, interactions avec la carte.
import * as THREE from 'three';
import { REGIONS } from '../content.js';
import { $, $$, S, ctx, regionById, regionImage } from '../core/state.js';
import { setCursorHover } from './cursor.js';

function buildExplorerLists() {
  // explorer : liste & étiquettes
  $('#region-list').innerHTML = REGIONS.map(r => `<button role="listitem" data-region-select="${r.id}">${r.short}</button>`).join('');
  $('#labels').innerHTML = REGIONS.map(r => `<button class="lbl" data-region-select="${r.id}">${r.short}</button>`).join('');
}
function wireMap() {
  // carte : survol / clic
  const mapEl = $('.explorer-sticky');
  mapEl.addEventListener('pointermove', e => {
    if (S.mode !== 'map') return;
    const n = new THREE.Vector2(e.clientX / innerWidth * 2 - 1, -(e.clientY / innerHeight) * 2 + 1);
    const id = ctx.fmap.pick(n); ctx.fmap.hover = id; mapEl.style.cursor = id ? 'pointer' : '';
    setCursorHover(!!id);
  });
  mapEl.addEventListener('click', e => {
    if (S.mode !== 'map' || e.target.closest('button,a,#drawer')) return;
    const id = ctx.fmap.pick(new THREE.Vector2(e.clientX / innerWidth * 2 - 1, -(e.clientY / innerHeight) * 2 + 1));
    if (id) openDrawer(id);
  });
}
function openDrawer(id) {
  const r = regionById[id]; if (!r) return;
  ctx.fmap.focusOn(id);
  $('#dr-img').style.backgroundImage = `url(${regionImage(r)})`;
  $('#dr-k').textContent = r.chapter ? 'Région · dans le voyage' : 'Région';
  $('#dr-name').textContent = r.name; $('#dr-intro').textContent = r.intro;
  $('#dr-mon').innerHTML = r.monuments.map(x => `<li>${x}</li>`).join('');
  $('#dr-pay').innerHTML = r.paysages.map(x => `<li>${x}</li>`).join('');
  $('#dr-lieux').innerHTML = r.lieux.map(x => `<li>${x}</li>`).join('');
  $('#dr-acts').innerHTML = `<button class="btn solid" data-region="${id}" data-cursor>Explorer cette région <span class="arrow"></span></button>` +
    (r.chapter ? `<button class="btn ghost" data-goto="chapter:${r.chapter}">Survoler en 3D</button>` : '');
  $('#drawer').classList.add('open'); $('#drawer').scrollTop = 0;
  $$('[data-region-select]').forEach(b => b.classList.toggle('on', b.dataset.regionSelect === id));
}
function closeDrawer() { $('#drawer').classList.remove('open'); ctx.fmap && ctx.fmap.focusOn(null); $$('[data-region-select]').forEach(b => b.classList.remove('on')); }
function placeLabels() {
  const ls = ctx.fmap.labelPositions(innerWidth, innerHeight);
  for (const l of ls) {
    const el = document.querySelector(`.lbl[data-region-select="${l.id}"]`); if (!el) continue;
    el.style.left = l.x + 'px'; el.style.top = l.y + 'px';
    el.classList.toggle('on', l.id === ctx.fmap.hover || l.id === ctx.fmap.selected);
  }
}

export { buildExplorerLists, closeDrawer, openDrawer, placeLabels, wireMap };
