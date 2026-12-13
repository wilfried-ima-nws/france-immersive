// Pages superposées : fiches destinations, pages régions, visionneuse, cartes de destination.
import { DESTS, DEST_ORDER } from '../content.js';
import { locatorSVG } from '../geo.js';
import { $, $$, IMG, S, chapterById, ctx, regionById, regionImage } from '../core/state.js';
import { closeMenu } from './menu.js';

function revealOnView(sel, stagger = 0, dy = 34) {
  if (ctx.reduced) return;
  const els = $$(sel); if (!els.length) return;
  const ob = new IntersectionObserver(es => es.forEach(e => {
    if (!e.isIntersecting) return; ob.unobserve(e.target);
    gsap.from(e.target, { opacity: 0, y: dy, duration: 1.2, ease: 'expo.out', delay: (els.indexOf(e.target) % 4) * stagger, clearProps: 'opacity,transform' });
  }), { threshold: .12 });
  els.forEach(el => ob.observe(el));
}
function cardHTML(id, lazy = false) {
  const d = DESTS[id];
  // lazy : seule la vignette floue (≈ 0,7 Ko) est chargée d'emblée ; l'image arrive à l'approche de la carte
  const bg = lazy ? `url(${IMG(d.imgs[0], 1)})` : `url(${IMG(d.imgs[0])}),url(${IMG(d.imgs[0], 1)})`;
  return `<button class="card" data-fiche="${id}" data-cursor aria-label="${d.name}"><div class="ph" style="background-image:${bg}"${lazy ? ` data-bg="url(${IMG(d.imgs[0])}),url(${IMG(d.imgs[0], 1)})"` : ''}></div>
    <span class="go">↗</span><div class="tx"><div class="k">${d.place}</div><h3>${d.name}</h3></div></button>`;
}
function buildDestGrid() {
  // destinations
  $('#dest-grid').innerHTML = DEST_ORDER.map(id => cardHTML(id, true)).join('');
  // images de la grille chargées à moins d'environ un écran et demi de distance
  const ob = new IntersectionObserver(es => es.forEach(e => {
    if (!e.isIntersecting) return; ob.unobserve(e.target); e.target.style.backgroundImage = e.target.dataset.bg; delete e.target.dataset.bg;
  }), { rootMargin: '150% 0px' });
  $$('#dest-grid .ph[data-bg]').forEach(el => ob.observe(el));
}
function setOrigin(el, e) {
  const x = e && e.clientX ? e.clientX : innerWidth / 2, y = e && e.clientY ? e.clientY : innerHeight / 2;
  el.style.setProperty('--ox', x + 'px'); el.style.setProperty('--oy', y + 'px');
}
function openOverlay(el, e) {
  if (S.overlay && S.overlay !== el) { S.overlay.classList.remove('open'); }
  setOrigin(el, e); el.scrollTop = 0; el.classList.add('open'); S.overlay = el; ctx.lenis && ctx.lenis.stop(); closeMenu();
  document.body.classList.toggle('fiche-open', el.id === 'fiche');
  el.querySelectorAll('.fi-reveal').forEach(n => io.observe(n));
  setTimeout(() => { const f = el.querySelector('.closebar button'); f && f.focus({ preventScroll: true }); }, 400);
}
function closeOverlay(fast) {
  const el = S.overlay; if (!el) return;
  el.classList.remove('open'); S.overlay = null; S.fiche = null; ctx.lenis && ctx.lenis.start(); document.body.classList.remove('fiche-open');
  if (fast) { el.style.transition = 'none'; requestAnimationFrame(() => el.style.transition = ''); }
}
const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { gsap.fromTo(e.target, { opacity: 0, y: 40 }, { opacity: 1, y: 0, duration: 1.1, ease: 'expo.out' }); io.unobserve(e.target); } }), { root: null, threshold: .15 });
function openRegionPage(id, e) {
  const r = regionById[id]; if (!r) return;
  const el = $('#region-page');
  const dests = r.dests.map(d => cardHTML(d)).join('');
  el.innerHTML = `<div class="closebar"><span class="eyebrow">Région</span><button class="chip" data-close-overlay>Fermer ✕</button></div>
    <header class="rp-hero"><div class="bg" style="background-image:url(${regionImage(r)})"></div>
      <div class="tx"><div class="eyebrow">${r.chapter ? 'Chapitre ' + chapterById[r.chapter].num + ' du voyage' : 'Explorer la France'}</div>
      <h1>${r.name}</h1><p>${r.intro}</p>
      <div class="rp-acts">${r.chapter ? `<button class="btn solid" data-goto="chapter:${r.chapter}">Survoler en 3D <span class="arrow"></span></button>` : ''}
      <button class="btn ghost" data-goto="explorer">Retour à la carte</button></div></div></header>
    <section class="rp-body">
      <div class="fi-reveal"><div class="eyebrow">Patrimoine</div><h3>Monuments emblématiques</h3><ol>${r.monuments.map(x => `<li>${x}</li>`).join('')}</ol></div>
      <div class="fi-reveal"><div class="eyebrow">Nature</div><h3>Paysages incontournables</h3><ol>${r.paysages.map(x => `<li>${x}</li>`).join('')}</ol></div>
      <div class="fi-reveal"><div class="eyebrow">Sélection</div><h3>Lieux à visiter</h3><ol>${r.lieux.map(x => `<li>${x}</li>`).join('')}</ol></div>
    </section>
    <section class="rp-more fi-reveal">
      ${dests ? `<div class="eyebrow">Fiches détaillées</div><h3>Destinations à la une</h3><div class="grid">${dests}</div>` :
      `<div class="eyebrow">Itinéraire suggéré</div><h3>Quatre étapes pour découvrir la région</h3>
       <div class="route">${r.lieux.map((x, i) => `<span><b>Étape ${i + 1}</b>${x}</span>`).join('')}</div>
       <p class="credit">Illustration générative. Les fiches détaillées couvrent pour l’instant les huit destinations du voyage.</p>`}
    </section>`;
  openOverlay(el, e);
}
const esc = (t) => String(t).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const frDate = (iso) => new Date(iso + 'T12:00:00').toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' });
function practicalHTML(d) {
  const site = d.site_officiel ? `<p class="pr-site"><a href="${esc(d.site_officiel.url)}" target="_blank" rel="noopener">${esc(d.site_officiel.libelle)}</a><br><span class="credit">${esc(d.site_officiel.gestionnaire)} · adresse vérifiée le ${frDate(d.site_officiel.verifie_le)}</span></p>` : '';
  if (!d.pratique.length) return `<p class="pr-pending">Informations pratiques en cours de vérification. Consultez le site officiel du lieu.</p>${site}`;
  return `<dl class="pr">${d.pratique.map(p => `<dt>${esc(p.libelle)}</dt><dd>${esc(p.texte)}<span class="credit">Source : <a href="${esc(p.source.url)}" target="_blank" rel="noopener">${esc(p.source.titre)}</a>, vérifié le ${frDate(p.verifie_le)}</span></dd>`).join('')}</dl>${site}`;
}
function openFiche(id, e) {
  const d = DESTS[id]; if (!d) return;
  const el = $('#fiche'), ch = chapterById[d.chapter];
  ctx.world && ctx.world.buildRegion(d.chapter);
  S.fiche = id; S.orbitA = 0;
  const near = d.near.map(n => cardHTML(n)).join('');
  el.innerHTML = `<div class="closebar blk" style="background:linear-gradient(to bottom,rgba(8,11,14,.9),rgba(8,11,14,0))"><span class="eyebrow">Destination · ${regionById[d.region].short}</span><button class="chip" data-close-overlay>Fermer ✕</button></div>
    <header class="fi-hero blk"><div class="bg" style="background-image:url(${IMG(d.imgs[0])}),url(${IMG(d.imgs[0], 1)})"></div>
      <div class="tx"><div class="eyebrow">${d.place}</div><h1>${d.name}</h1><p>${d.lead}</p>
      <div class="rp-acts"><button class="btn solid" data-goto="chapter:${d.chapter}">Voir dans le voyage <span class="arrow"></span></button>
      <button class="btn ghost" data-region="${d.region}">${regionById[d.region].name}</button></div></div></header>
    <section class="fi-3d" id="fi-3d" aria-label="Vue 3D interactive"><div class="lab"><div class="eyebrow">Vue 3D</div><h2>Tourner autour</h2><p>Faites glisser pour faire pivoter la caméra autour du site. Modèle stylisé de notre voyage, géographie compressée.</p></div></section>
    <section class="fi-sec blk"><div class="fi-two"><div class="fi-reveal"><div class="eyebrow">Histoire</div><h2>Ce qu’il faut savoir</h2></div>
      <div class="fi-reveal">${d.histoire.map(p => `<p>${p}</p>`).join('')}</div></div></section>
    <section class="fi-sec blk fi-reveal"><div class="eyebrow">Galerie</div><h2>Regards</h2>
      <div class="gallery">${d.imgs.map((n, i) => `<button data-img="${IMG(n)}" aria-label="${d.name}, image ${i + 1}" style="background-image:url(${IMG(n)}),url(${IMG(n, 1)})"></button>`).join('')}</div>
      <p class="credit">Images générées par IA à partir de la prévisualisation 3D du projet — illustrations, non des photographies.</p></section>
    <section class="fi-sec blk"><div class="fi-two"><div class="fi-reveal"><div class="eyebrow">Informations pratiques</div><h2>Préparer la visite</h2>
      ${practicalHTML(d)}</div>
      <div class="fi-reveal"><div class="eyebrow">Localisation</div><h2>Sur la carte</h2>${locatorSVG(d.lon, d.lat, d.name)}</div></div></section>
    <section class="fi-sec blk near fi-reveal"><div class="eyebrow">À proximité du voyage</div><h2>Destinations proches</h2><div class="grid">${near}</div></section>`;
  // glisser pour tourner
  const z = $('#fi-3d', el); let down = false, lx = 0;
  z.addEventListener('pointerdown', ev => { down = true; lx = ev.clientX; z.setPointerCapture(ev.pointerId); });
  z.addEventListener('pointermove', ev => { if (down) { S.drag += (ev.clientX - lx) * 0.006; lx = ev.clientX; } });
  z.addEventListener('pointerup', () => down = false); z.addEventListener('pointercancel', () => down = false);
  openOverlay(el, e);
}

export { buildDestGrid, closeOverlay, openFiche, openRegionPage, revealOnView };
