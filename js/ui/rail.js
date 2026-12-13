// Rail de progression latéral.
import { CHAPTERS } from '../content.js';
import { frameToY } from '../core/scroll.js';
import { $, $$, S, clamp, ctx } from '../core/state.js';

function buildRail() {
  const rail = $('#rail'); $$('.tick', rail).forEach(t => t.remove());
  const marks = CHAPTERS.map(c => ({ y: frameToY(c.frames[0] + 9), label: c.title, go: 'chapter:' + c.id, key: c.id }))
    .concat([{ y: ctx.L.film + ctx.L.vh * .6, label: 'Le film', go: 'film', key: 'film' }, { y: ctx.L.exp, label: 'La carte', go: 'explorer', key: 'explorer' }, { y: ctx.L.dest, label: 'Destinations', go: 'destinations', key: 'destinations' }]);
  for (const m of marks) {
    const b = document.createElement('button'); b.className = 'tick'; b.dataset.goto = m.go; b.dataset.key = m.key;
    b.style.top = (clamp(m.y / ctx.L.max) * 100) + '%'; b.innerHTML = `<span>${m.label}</span><i></i>`; b.setAttribute('aria-label', 'Aller à : ' + m.label);
    rail.appendChild(b);
  }
}
function updateRail() {
  const p = clamp(scrollY / ctx.L.max);
  $('#rail .fill').style.transform = `scaleY(${p})`;
  $('#rail .pct').textContent = Math.round(p * 100) + ' %';
  let cur = null;
  const y = scrollY + 2;
  for (const t of $$('#rail .tick')) { const ty = parseFloat(t.style.top) / 100 * ctx.L.max; if (y >= ty - ctx.L.vh * .2) cur = t; }
  $$('#rail .tick').forEach(t => t.classList.toggle('on', t === cur));
  $('#rail').style.opacity = S.overlay || scrollY < ctx.L.vh * .5 || $('#drawer').classList.contains('open') ? 0 : 1;
}

export { buildRail, updateRail };
