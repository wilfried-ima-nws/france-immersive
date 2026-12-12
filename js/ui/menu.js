// Menu, commandes globales, messages, mode sans animation.
import { computeLayout, goto, scrollToY, setupScroll } from '../core/scroll.js';
import { $, $$, S, ctx } from '../core/state.js';
import { closeDrawer, openDrawer } from './explorer.js';
import { closeOverlay, openFiche, openRegionPage } from './overlays.js';

function onClick(e) {
  const t = e.target.closest('[data-goto],[data-fiche],[data-region],[data-region-select],[data-open],[data-close-overlay],[data-img]');
  if (!t) return;
  if (t.dataset.goto) { e.preventDefault(); if (S.overlay) closeOverlay(true); goto(t.dataset.goto); }
  else if (t.dataset.fiche) { e.preventDefault(); openFiche(t.dataset.fiche, e); }
  else if (t.dataset.region) { e.preventDefault(); openRegionPage(t.dataset.region, e); }
  else if (t.dataset.regionSelect) { e.preventDefault(); openDrawer(t.dataset.regionSelect); }
  else if (t.dataset.open) { closeMenu(); $('#' + t.dataset.open).showModal(); }
  else if (t.hasAttribute('data-close-overlay')) closeOverlay();
  else if (t.dataset.img) { const lb = $('#lightbox'); $('img', lb).src = t.dataset.img; $('img', lb).alt = t.getAttribute('aria-label') || ''; lb.classList.add('open'); }
}
function openMenu() { document.body.classList.add('menu-open'); $('#btn-menu').setAttribute('aria-expanded', 'true'); ctx.lenis && ctx.lenis.stop(); }
function closeMenu() { if (!document.body.classList.contains('menu-open')) return; document.body.classList.remove('menu-open'); $('#btn-menu').setAttribute('aria-expanded', 'false'); if (!S.overlay) ctx.lenis && ctx.lenis.start(); }
function restart() { closeMenu(); if (S.overlay) closeOverlay(true); closeDrawer(); scrollToY(0, ctx.reduced); }
function toast(msg) { const t = $('#toast'); t.textContent = msg; t.classList.add('on'); clearTimeout(t._h); t._h = setTimeout(() => t.classList.remove('on'), 2400); }
async function copyLink() { try { await navigator.clipboard.writeText(location.href.split('#')[0]); toast('Lien copié'); } catch (e) { toast('Copie impossible dans ce navigateur'); } }
async function share() {
  const d = { title: 'France Immersive', text: 'Un voyage. Mille paysages. Une seule destination : la France.', url: location.href.split('#')[0] };
  if (navigator.share) { try { await navigator.share(d); return; } catch (e) { if (e && e.name === 'AbortError') return; } }
  copyLink();
}
function setReduced(v, initial) {
  ctx.reduced = v; document.body.classList.toggle('reduced', v);
  for (const b of ['#btn-motion']) $(b).setAttribute('aria-pressed', String(v));
  $('#menu-motion').textContent = v ? 'Réactiver les animations' : 'Mode sans animation';
  try { if (!initial) localStorage.setItem('fi-reduced', v ? '1' : '0'); } catch (e) {}
  setupScroll();
  const vid = $('#film-video'); vid.controls = v;
  if (!initial) { toast(v ? 'Mode sans animation activé' : 'Animations réactivées'); computeLayout(); ScrollTrigger.refresh(); }
}
function wireControls() {
  // délégation des clics
  document.addEventListener('click', onClick);
  $('#btn-menu').addEventListener('click', () => document.body.classList.contains('menu-open') ? closeMenu() : openMenu());
  for (const b of ['#btn-restart', '#menu-restart', '#foot-restart']) $(b).addEventListener('click', restart);
  for (const b of ['#btn-motion', '#menu-motion']) $(b).addEventListener('click', () => setReduced(!ctx.reduced));
  $('#btn-discover').addEventListener('click', () => scrollToY(ctx.L.jTop + 2, false));
  $('#drawer-close').addEventListener('click', closeDrawer);
  $('#share').addEventListener('click', share);
  $('#copy-link').addEventListener('click', copyLink);
  $('#lightbox').addEventListener('click', () => $('#lightbox').classList.remove('open'));
  $$('dialog').forEach(d => d.addEventListener('click', e => { if (e.target === d || e.target.hasAttribute('data-close')) d.close(); }));
  addEventListener('keydown', e => {
    if (e.key === 'Escape') { if ($('#lightbox').classList.contains('open')) $('#lightbox').classList.remove('open'); else if (S.overlay) closeOverlay(); else if ($('#drawer').classList.contains('open')) closeDrawer(); else closeMenu(); }
  });
}

export { closeMenu, setReduced, wireControls };
