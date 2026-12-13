// Curseur personnalisé (ordinateur) et position du pointeur.
import { $, S, ctx, mouse } from '../core/state.js';

let cursorEl, rx = 0, ry = 0;
function setupCursor() {
  document.body.classList.add('cursor-on'); cursorEl = $('#cursor'); cursorEl.style.opacity = 0; addEventListener('pointermove', () => cursorEl.style.opacity = 1, { once: true });
  addEventListener('pointerover', e => setCursorHover(!!e.target.closest('a,button,[data-cursor],.card,.lbl')));
}
function setCursorHover(on) { if (cursorEl) cursorEl.classList.toggle('hover', on || !!S.hover); }
function onPointer(e) {
  ctx.cx = e.clientX; ctx.cy = e.clientY; ctx.pointerSeen = e.pointerType !== 'touch';
  mouse.set(e.clientX / innerWidth * 2 - 1, -(e.clientY / innerHeight) * 2 + 1);
  if (ctx.fmap) ctx.fmap.mouse.set(mouse.x, mouse.y);
}
function updateCursor() {
  if (cursorEl) {
    rx += (ctx.cx - rx) * 0.18; ry += (ctx.cy - ry) * 0.18;
    cursorEl.children[0].style.transform = `translate(${rx}px,${ry}px) translate(-50%,-50%)`;
    cursorEl.children[1].style.transform = `translate(${ctx.cx}px,${ctx.cy}px) translate(-50%,-50%)`;
  }
}

export { onPointer, setCursorHover, setupCursor, updateCursor };
