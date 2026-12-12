import * as THREE from 'three';
import { loadWorld, World, CameraPath, smooth } from './world3d.js';
import { FranceMap } from './mapfrance.js';
import { CHAPTERS, REGIONS, DESTS, DEST_ORDER } from './content.js';
import { locatorSVG } from './geo.js';
import { illustration } from './illus.js';

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const lerp = (a, b, t) => a + (b - a) * t;
const IMG = (n, lq) => `media/img/${n}${lq ? '_lq' : ''}.jpg`;
const regionById = Object.fromEntries(REGIONS.map(r => [r.id, r]));
const chapterById = Object.fromEntries(CHAPTERS.map(c => [c.id, c]));
const regionImage = (r) => r.img ? IMG(r.img) : illustration(r.illu);

const isTouch = matchMedia('(pointer:coarse)').matches;
const isMobile = isTouch || innerWidth < 760;
let reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
try { const s = localStorage.getItem('fi-reduced'); if (s !== null) reduced = s === '1'; } catch (e) {}

// =========================================================== moteur
const canvas = $('#gl');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: !isMobile, powerPreference: 'high-performance' });
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 0.62;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = !isMobile; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
let dprMax = isMobile ? 1.25 : Math.min(devicePixelRatio, 1.75), dpr = dprMax;
renderer.setPixelRatio(dpr);
const camera = new THREE.PerspectiveCamera(50, innerWidth / innerHeight, 0.5, 40000);
camera.up.set(0, 1, 0);

let world, path, fmap, data;
const S = { mode: 'world', overlay: null, frame: 1, heroQ: 0, p: 0, finaleQ: 0, fiche: null, orbitA: 0, drag: 0, hover: null, cloud: 0 };
const pose = { pos: new THREE.Vector3(), target: new THREE.Vector3(), lens: 24, roll: 0 };
const tmp = { pos: new THREE.Vector3(), target: new THREE.Vector3(), lens: 24, roll: 0 };
let pointerSeen = false;
const mouse = new THREE.Vector2(), mouseS = new THREE.Vector2(), ndc = new THREE.Vector2();

// =========================================================== chargement
const ldBar = $('#loader .bar i'), ldPct = $('#ld-pct'), ldStep = $('#ld-step');
function ldSet(p, step) { ldBar.style.transform = `scaleX(${p})`; ldPct.textContent = Math.round(p * 100) + ' %'; if (step) ldStep.textContent = step; }
const idle = (fn) => (window.requestIdleCallback ? requestIdleCallback(fn, { timeout: 600 }) : setTimeout(fn, 60));

async function boot() {
  try {
    data = await loadWorld('data/', p => ldSet(p * 0.8, 'Chargement du territoire'));
  } catch (e) {
    $('#ld-err').style.display = 'block'; $('#ld-err').textContent = 'Le monde 3D n’a pas pu être chargé. Vérifiez votre connexion puis rechargez la page.'; return;
  }
  ldSet(0.85, 'Construction des paysages');
  await new Promise(r => setTimeout(r, 30));
  world = new World(renderer, data, { mobile: isMobile, shadows: !isMobile });
  // même réglages pour le ciel servant à l'éclairage
  for (const k of ['turbidity', 'rayleigh', 'mieCoefficient', 'mieDirectionalG']) world.skyEnv.material.uniforms[k].value = world.sky.material.uniforms[k].value;
  path = new CameraPath(data.manifest.camera);
  world.buildTerrain(); world.buildRegion('paris');
  ldSet(0.95, 'Lever du soleil');
  fmap = new FranceMap(REGIONS);
  buildUI();
  resize();
  computeLayout();
  updateCamera(0.016);
  renderer.compile(world.scene, camera);
  ldSet(1, 'Prêt');
  // chargement différé des régions suivantes, dans l'ordre du voyage
  const queue = ['loire', 'normandie', 'provence', 'alpes', 'france', '__trees', '__clouds'];
  const next = () => {
    const r = queue.shift(); if (!r) return;
    if (r === '__trees') world.buildTrees(); else if (r === '__clouds') world.buildClouds(); else world.buildRegion(r);
    // précompilation des shaders pour éviter les à-coups à l'arrivée dans la région
    const done = () => idle(next);
    if (renderer.compileAsync) renderer.compileAsync(world.scene, camera).then(done, done); else { renderer.compile(world.scene, camera); done(); }
  };
  idle(next);
  setTimeout(() => { $('#loader').classList.add('done'); introAnim(); }, 350);
  requestAnimationFrame(loop);
}

// =========================================================== défilement
let lenis = null;
gsap.registerPlugin(ScrollTrigger);
function setupScroll() {
  if (lenis) { lenis.destroy(); lenis = null; }
  if (!reduced && window.Lenis) {
    lenis = new Lenis({ duration: 1.25, easing: t => Math.min(1, 1.001 - Math.pow(2, -10 * t)), smoothWheel: true, wheelMultiplier: 0.9, touchMultiplier: 1.4 });
    lenis.on('scroll', ScrollTrigger.update);
  }
}
gsap.ticker.add(t => { if (lenis) lenis.raf(t * 1000); });
gsap.ticker.lagSmoothing(0);
function scrollToY(y, immediate) {
  if (lenis) lenis.scrollTo(y, { immediate: !!immediate, duration: immediate ? 0 : 2.2, lock: false });
  else window.scrollTo({ top: y, behavior: immediate || reduced ? 'auto' : 'smooth' });
}
let L = {};
function computeLayout() {
  const top = el => el.getBoundingClientRect().top + scrollY;
  const j = $('#journey');
  L = { vh: innerHeight, hero: 0, jTop: top(j), jH: j.offsetHeight, film: top($('#film')), filmH: $('#film').offsetHeight,
        exp: top($('#explorer')), expH: $('#explorer').offsetHeight, dest: top($('#destinations')), destH: $('#destinations').offsetHeight,
        fin: top($('#finale')), finH: $('#finale').offsetHeight, max: document.documentElement.scrollHeight - innerHeight };
  buildRail();
}
const frameToY = f => L.jTop + (f - 1) / 431 * (L.jH - L.vh);
function goto(target, immediate) {
  closeMenu();
  if (target === 'top') return scrollToY(0, immediate);
  if (target.startsWith('chapter:')) {
    const c = chapterById[target.split(':')[1]];
    const f = reduced ? keyFrame(c) : c.frames[0] + 9;
    world && world.buildRegion(c.id);
    return scrollToY(frameToY(f), immediate);
  }
  const y = { film: L.film + L.vh * 0.6, explorer: L.exp, destinations: L.dest }[target];
  if (y != null) scrollToY(y, immediate);
}
const keyFrame = c => ({ paris: 46, loire: 100, normandie: 192, provence: 238, alpes: 395 })[c.id];

// =========================================================== interface
function buildUI() {
  // chapitres
  const host = $('#chapters');
  for (const c of CHAPTERS) {
    const a = document.createElement('article'); a.className = 'chap'; a.id = 'chap-' + c.id;
    const words = c.title.split(' ').map(w => `<span class="w"><span>${w}</span></span>`).join(' ');
    a.innerHTML = `<div class="eyebrow">Chapitre ${c.num} · ${c.region}</div><h2>${words}</h2><h3>${c.subtitle}</h3><p>${c.text}</p>
      <div class="acts"><button class="btn" data-fiche="${c.dest}" data-cursor>Ouvrir la fiche <span class="arrow"></span></button>
      <button class="btn ghost" data-region="${c.regionId}" data-cursor>La région</button></div>`;
    host.appendChild(a);
  }
  // film : repères
  $('#film-hud').innerHTML = CHAPTERS.map(c => `<span data-c="${c.id}">${c.title}</span>`).join('');
  // explorer : liste & étiquettes
  $('#region-list').innerHTML = REGIONS.map(r => `<button role="listitem" data-region-select="${r.id}">${r.short}</button>`).join('');
  $('#labels').innerHTML = REGIONS.map(r => `<button class="lbl" data-region-select="${r.id}">${r.short}</button>`).join('');
  // destinations
  $('#dest-grid').innerHTML = DEST_ORDER.map(id => cardHTML(id)).join('');
  // délégation des clics
  document.addEventListener('click', onClick);
  $('#btn-menu').addEventListener('click', () => document.body.classList.contains('menu-open') ? closeMenu() : openMenu());
  for (const b of ['#btn-restart', '#menu-restart', '#foot-restart']) $(b).addEventListener('click', restart);
  for (const b of ['#btn-motion', '#menu-motion']) $(b).addEventListener('click', () => setReduced(!reduced));
  $('#btn-discover').addEventListener('click', () => scrollToY(L.jTop + 2, false));
  $('#drawer-close').addEventListener('click', closeDrawer);
  $('#share').addEventListener('click', share);
  $('#copy-link').addEventListener('click', copyLink);
  $('#lightbox').addEventListener('click', () => $('#lightbox').classList.remove('open'));
  $$('dialog').forEach(d => d.addEventListener('click', e => { if (e.target === d || e.target.hasAttribute('data-close')) d.close(); }));
  addEventListener('keydown', e => {
    if (e.key === 'Escape') { if ($('#lightbox').classList.contains('open')) $('#lightbox').classList.remove('open'); else if (S.overlay) closeOverlay(); else if ($('#drawer').classList.contains('open')) closeDrawer(); else closeMenu(); }
  });
  // carte : survol / clic
  const mapEl = $('.explorer-sticky');
  mapEl.addEventListener('pointermove', e => {
    if (S.mode !== 'map') return;
    const n = new THREE.Vector2(e.clientX / innerWidth * 2 - 1, -(e.clientY / innerHeight) * 2 + 1);
    const id = fmap.pick(n); fmap.hover = id; mapEl.style.cursor = id ? 'pointer' : '';
    setCursorHover(!!id);
  });
  mapEl.addEventListener('click', e => {
    if (S.mode !== 'map' || e.target.closest('button,a,#drawer')) return;
    const id = fmap.pick(new THREE.Vector2(e.clientX / innerWidth * 2 - 1, -(e.clientY / innerHeight) * 2 + 1));
    if (id) openDrawer(id);
  });
  // monde : survol / clic sur les monuments
  addEventListener('click', e => { if (S.hover && S.mode === 'world' && !S.overlay && !e.target.closest('a,button,#menu,#top,.chap .acts,dialog')) openFiche(S.hover, e); });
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
  setReduced(reduced, true);
  addEventListener('resize', () => { resize(); computeLayout(); ScrollTrigger.refresh(); });
  if (document.fonts) document.fonts.ready.then(() => { computeLayout(); ScrollTrigger.refresh(); });
}
function revealOnView(sel, stagger = 0, dy = 34) {
  if (reduced) return;
  const els = $$(sel); if (!els.length) return;
  const ob = new IntersectionObserver(es => es.forEach(e => {
    if (!e.isIntersecting) return; ob.unobserve(e.target);
    gsap.from(e.target, { opacity: 0, y: dy, duration: 1.2, ease: 'expo.out', delay: (els.indexOf(e.target) % 4) * stagger, clearProps: 'opacity,transform' });
  }), { threshold: .12 });
  els.forEach(el => ob.observe(el));
}
function cardHTML(id) {
  const d = DESTS[id];
  return `<button class="card" data-fiche="${id}" data-cursor aria-label="${d.name}"><div class="ph" style="background-image:url(${IMG(d.imgs[0])}),url(${IMG(d.imgs[0], 1)})"></div>
    <span class="go">↗</span><div class="tx"><div class="k">${d.place}</div><h3>${d.name}</h3></div></button>`;
}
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
function openMenu() { document.body.classList.add('menu-open'); $('#btn-menu').setAttribute('aria-expanded', 'true'); lenis && lenis.stop(); }
function closeMenu() { if (!document.body.classList.contains('menu-open')) return; document.body.classList.remove('menu-open'); $('#btn-menu').setAttribute('aria-expanded', 'false'); if (!S.overlay) lenis && lenis.start(); }
function restart() { closeMenu(); if (S.overlay) closeOverlay(true); closeDrawer(); scrollToY(0, reduced); }
function toast(msg) { const t = $('#toast'); t.textContent = msg; t.classList.add('on'); clearTimeout(t._h); t._h = setTimeout(() => t.classList.remove('on'), 2400); }
async function copyLink() { try { await navigator.clipboard.writeText(location.href.split('#')[0]); toast('Lien copié'); } catch (e) { toast('Copie impossible dans ce navigateur'); } }
async function share() {
  const d = { title: 'France Immersive', text: 'Un voyage. Mille paysages. Une seule destination : la France.', url: location.href.split('#')[0] };
  if (navigator.share) { try { await navigator.share(d); return; } catch (e) { if (e && e.name === 'AbortError') return; } }
  copyLink();
}
function setReduced(v, initial) {
  reduced = v; document.body.classList.toggle('reduced', v);
  for (const b of ['#btn-motion']) $(b).setAttribute('aria-pressed', String(v));
  $('#menu-motion').textContent = v ? 'Réactiver les animations' : 'Mode sans animation';
  try { if (!initial) localStorage.setItem('fi-reduced', v ? '1' : '0'); } catch (e) {}
  setupScroll();
  const vid = $('#film-video'); vid.controls = v;
  if (!initial) { toast(v ? 'Mode sans animation activé' : 'Animations réactivées'); computeLayout(); ScrollTrigger.refresh(); }
}

// ---------------------------------------------------------- rail
function buildRail() {
  const rail = $('#rail'); $$('.tick', rail).forEach(t => t.remove());
  const marks = CHAPTERS.map(c => ({ y: frameToY(c.frames[0] + 9), label: c.title, go: 'chapter:' + c.id, key: c.id }))
    .concat([{ y: L.film + L.vh * .6, label: 'Le film', go: 'film', key: 'film' }, { y: L.exp, label: 'La carte', go: 'explorer', key: 'explorer' }, { y: L.dest, label: 'Destinations', go: 'destinations', key: 'destinations' }]);
  for (const m of marks) {
    const b = document.createElement('button'); b.className = 'tick'; b.dataset.goto = m.go; b.dataset.key = m.key;
    b.style.top = (clamp(m.y / L.max) * 100) + '%'; b.innerHTML = `<span>${m.label}</span><i></i>`; b.setAttribute('aria-label', 'Aller à : ' + m.label);
    rail.appendChild(b);
  }
}
function updateRail() {
  const p = clamp(scrollY / L.max);
  $('#rail .fill').style.transform = `scaleY(${p})`;
  $('#rail .pct').textContent = Math.round(p * 100) + ' %';
  let cur = null;
  const y = scrollY + 2;
  for (const t of $$('#rail .tick')) { const ty = parseFloat(t.style.top) / 100 * L.max; if (y >= ty - L.vh * .2) cur = t; }
  $$('#rail .tick').forEach(t => t.classList.toggle('on', t === cur));
  $('#rail').style.opacity = S.overlay || scrollY < L.vh * .5 || $('#drawer').classList.contains('open') ? 0 : 1;
}

// ---------------------------------------------------------- curseur
let cursorEl, cx = 0, cy = 0, rx = 0, ry = 0;
function setupCursor() {
  document.body.classList.add('cursor-on'); cursorEl = $('#cursor'); cursorEl.style.opacity = 0; addEventListener('pointermove', () => cursorEl.style.opacity = 1, { once: true });
  addEventListener('pointerover', e => setCursorHover(!!e.target.closest('a,button,[data-cursor],.card,.lbl')));
}
function setCursorHover(on) { if (cursorEl) cursorEl.classList.toggle('hover', on || !!S.hover); }
function onPointer(e) {
  cx = e.clientX; cy = e.clientY; pointerSeen = e.pointerType !== 'touch';
  mouse.set(e.clientX / innerWidth * 2 - 1, -(e.clientY / innerHeight) * 2 + 1);
  if (fmap) fmap.mouse.set(mouse.x, mouse.y);
}

// ---------------------------------------------------------- film synchronisé au défilement
let filmTarget = 0;
function setupFilm() {
  const v = $('#film-video'), frame = $('#film-frame');
  const load = () => { if (v.src) return; v.src = isMobile ? 'media/voyage_mobile.mp4' : 'media/voyage.mp4'; v.preload = 'auto'; v.load(); };
  v.addEventListener('loadeddata', () => frame.classList.add('ready'));
  ScrollTrigger.create({ trigger: '#film', start: 'top 180%', onEnter: load, onEnterBack: load });
  ScrollTrigger.create({ trigger: '#film', start: 'top top', end: 'bottom bottom', onUpdate: st => { filmTarget = st.progress; } });
  gsap.fromTo(frame, { scale: .78, opacity: .2 }, { scale: 1, opacity: 1, ease: 'none', scrollTrigger: { trigger: '#film', start: 'top 80%', end: 'top -30%', scrub: true } });
  gsap.fromTo('.film-head', { opacity: 1, y: 0 }, { opacity: 0, y: -40, ease: 'none', scrollTrigger: { trigger: '#film', start: 'top -20%', end: 'top -70%', scrub: true } });
  gsap.to(frame, { scale: .9, opacity: 0, ease: 'none', scrollTrigger: { trigger: '#film', start: 'bottom 140%', end: 'bottom 100%', scrub: true } });
}
let filmShown = 0;
function updateFilm() {
  const v = $('#film-video');
  if (reduced || !v.duration || isNaN(v.duration)) return;
  const tgt = clamp(filmTarget * 1.04 - .02) * (v.duration - 0.05);
  filmShown += (tgt - filmShown) * 0.25;
  if (Math.abs(v.currentTime - filmShown) > 0.02 && !v.seeking) v.currentTime = filmShown;
  const s = Math.floor(filmShown); $('#film-time').textContent = `00:${String(s).padStart(2, '0')} / 00:18`;
  const f = filmShown / 18 * 431 + 1;
  $$('#film-hud span').forEach(sp => { const c = chapterById[sp.dataset.c]; sp.classList.toggle('on', f >= c.frames[0] && f <= c.frames[1] + 1); });
}

// ---------------------------------------------------------- carte : tiroir
function openDrawer(id) {
  const r = regionById[id]; if (!r) return;
  fmap.focusOn(id);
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
function closeDrawer() { $('#drawer').classList.remove('open'); fmap && fmap.focusOn(null); $$('[data-region-select]').forEach(b => b.classList.remove('on')); }

// ---------------------------------------------------------- pages superposées
function setOrigin(el, e) {
  const x = e && e.clientX ? e.clientX : innerWidth / 2, y = e && e.clientY ? e.clientY : innerHeight / 2;
  el.style.setProperty('--ox', x + 'px'); el.style.setProperty('--oy', y + 'px');
}
function openOverlay(el, e) {
  if (S.overlay && S.overlay !== el) { S.overlay.classList.remove('open'); }
  setOrigin(el, e); el.scrollTop = 0; el.classList.add('open'); S.overlay = el; lenis && lenis.stop(); closeMenu();
  document.body.classList.toggle('fiche-open', el.id === 'fiche');
  el.querySelectorAll('.fi-reveal').forEach(n => io.observe(n));
  setTimeout(() => { const f = el.querySelector('.closebar button'); f && f.focus({ preventScroll: true }); }, 400);
}
function closeOverlay(fast) {
  const el = S.overlay; if (!el) return;
  el.classList.remove('open'); S.overlay = null; S.fiche = null; lenis && lenis.start(); document.body.classList.remove('fiche-open');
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

// Informations pratiques : affichées seulement si sourcées et datées (voir js/content/schema.js)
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
  world && world.buildRegion(d.chapter);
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

// =========================================================== caméra
const HERO_SUN = { el: 7, az: 15, col: [1, .6, .34], k: 3.2 };
function lensToFov(lens) {
  const a = camera.aspect, hf = 2 * Math.atan(18 / lens);
  let v = 2 * Math.atan(Math.tan(hf / 2) / a);
  if (a < 1) v = Math.min(2 * Math.atan(18 / lens) * 1.05, THREE.MathUtils.degToRad(80));
  return THREE.MathUtils.radToDeg(v);
}
function updateCamera(dt) {
  const y = scrollY, t = performance.now() * 0.001;
  S.heroQ = clamp(y / L.vh);
  S.p = clamp((y - L.jTop) / (L.jH - L.vh));
  S.finaleQ = clamp((y - L.fin + L.vh) / (L.finH));
  // mode d'affichage
  const filmCover = y > L.film + L.vh * .55 && y < L.exp - L.vh * .55;
  const inMap = y >= L.exp - L.vh * .55 && y < L.dest - L.vh * .35;
  const inDest = y >= L.dest - L.vh * .35 && y < L.fin - L.vh * .2;
  S.mode = S.overlay ? (S.fiche ? 'orbit' : 'off') : filmCover || inDest ? 'off' : inMap ? 'map' : 'world';
  if (S.mode !== 'world' && S.mode !== 'orbit') return;
  let sun, veil = 0, mp = reduced ? 0 : 1, fogK = 1;
  if (S.mode === 'orbit') {
    const dp = data.manifest.dests[S.fiche] || [0, 0, 0];
    const R = { 'tour-eiffel': 95, chambord: 115, etretat: 130, 'mont-saint-michel': 150, gordes: 120, verdon: 150, annecy: 260, 'mont-blanc': 560 }[S.fiche] || 150;
    S.orbitA += dt * (reduced ? 0 : 0.06); const a = S.orbitA + S.drag + 3.6;
    tmp.pos.set(dp[0] + Math.cos(a) * R, dp[1] + R * 0.42, dp[2] + Math.sin(a) * R);
    tmp.target.set(dp[0], dp[1], dp[2]); tmp.lens = 28; tmp.roll = 0;
    sun = world.sunAt(keyFrame(chapterById[DESTS[S.fiche].chapter]));
  } else if (y < L.jTop && S.heroQ < 0.86) {
    // accueil : le massif du Mont-Blanc à l'aube
    const mb = data.manifest.dests['mont-blanc']; const a = 3.55 + (reduced ? 0 : t * 0.012);
    const up = S.heroQ * 300;
    tmp.pos.set(mb[0] + Math.cos(a) * 520, mb[1] + 20 + up, mb[2] - Math.sin(a) * 520);
    tmp.target.set(mb[0], mb[1] + 20 + up * 1.4, mb[2]); tmp.lens = 30; tmp.roll = 0;
    sun = HERO_SUN; veil = smooth(0.3, 0.85, S.heroQ); fogK = 0.55;
  } else if (y < L.fin - L.vh) {
    // voyage
    let f = 1 + S.p * 431;
    if (reduced) { const c = CHAPTERS.find(c => f <= c.frames[1]) || CHAPTERS[4]; f = keyFrame(c); }
    S.frame = f; path.at(f, tmp); sun = world.sunAt(f);
    if (!reduced) {
      veil = Math.max(1 - smooth(0, 0.012, S.p), ...[72, 144, 216, 288].map(b => 0.3 * (1 - smooth(0, 7, Math.abs(f - b)))));
    }
  } else {
    // final : la caméra s'éloigne du territoire
    path.at(432, tmp); const q = smooth(0, 1, S.finaleQ);
    const pano = new THREE.Vector3(1250, 2100, 1700), pt = new THREE.Vector3(1450, 0, -250);
    tmp.pos.lerp(pano, q); tmp.target.lerp(pt, q); tmp.lens = lerp(tmp.lens, 30, q); tmp.roll *= 1 - q;
    const s0 = world.sunAt(432); sun = { ...s0, el: lerp(s0.el, 12, q) }; fogK = lerp(1, 0.28, q);
  }
  // lissage (inertie de drone) + parallaxe souris
  const k = 1 - Math.pow(reduced ? 0.0001 : 0.0009, dt);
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
  world.setSun(sun, pose.target);
  // brume plus dense avant les Alpes : les sommets lointains ne dominent pas Paris ou la Normandie
  const fd = S.mode === 'world' && y >= L.jTop && y < L.fin - L.vh ? lerp(0.00095, 0.0005, smooth(245, 300, S.frame)) : 0.00056;
  world.scene.fog.density = fd * fogK;
  S.veil = veil;
}

// =========================================================== rendu
let last = performance.now(), slow = 0, fast = 0;
const ray = new THREE.Raycaster();
function loop(now) {
  requestAnimationFrame(loop);
  const dt = Math.min((now - last) / 1000, 0.1); last = now;
  updateCamera(dt);
  updateRail(); updateChapters(); updateFilm();
  // curseur
  if (cursorEl) {
    rx += (cx - rx) * 0.18; ry += (cy - ry) * 0.18;
    cursorEl.children[0].style.transform = `translate(${rx}px,${ry}px) translate(-50%,-50%)`;
    cursorEl.children[1].style.transform = `translate(${cx}px,${cy}px) translate(-50%,-50%)`;
  }
  let cloud = 0;
  if (S.mode === 'world' || S.mode === 'orbit') {
    canvas.style.visibility = 'visible';
    const info = world.update(dt, camera); cloud = info.cloudInside;
    if (S.mode === 'world' && !isTouch && !S.overlay && pointerSeen) pickMonument(); else if (S.hover && S.mode !== 'world') { highlight(S.hover, false); S.hover = null; $('#tooltip').classList.remove('on'); }
    renderer.render(world.scene, camera);
  } else if (S.mode === 'map') {
    canvas.style.visibility = 'visible';
    fmap.update(now / 1000, dt); renderer.render(fmap.scene, fmap.camera); placeLabels();
  } else { canvas.style.visibility = 'hidden'; }
  $('#veil').style.opacity = S.mode === 'world' ? Math.max(S.veil || 0, cloud * 0.6) : 0;
  $('#vignette').classList.toggle('off', S.mode === 'map');
  // hero
  const h = clamp(1 - S.heroQ * 1.6);
  $('.hero-inner').style.opacity = h; $('.hero-inner').style.visibility = h > 0.01 ? 'visible' : 'hidden';
  $('.hero-inner').style.transform = `translateY(${-S.heroQ * 80}px)`;
  $('#scroll-hint').style.opacity = clamp(1 - S.heroQ * 4);
  // résolution adaptative
  if (dt > 0.034) slow += dt; else fast += dt;
  if (slow > 1.5 && dpr > 0.7) { dpr = Math.max(0.7, dpr * 0.85); renderer.setPixelRatio(dpr); slow = fast = 0; }
  if (fast > 6 && dpr < dprMax) { dpr = Math.min(dprMax, dpr * 1.1); renderer.setPixelRatio(dpr); slow = fast = 0; }
}
let pickT = 0;
function pickMonument() {
  const now = performance.now(); if (now - pickT < 90) return; pickT = now;
  ray.setFromCamera(mouse, camera);
  const hit = world.pick(ray); const id = hit ? hit.dest : null;
  if (id !== S.hover) {
    if (S.hover) highlight(S.hover, false);
    S.hover = id; if (id) highlight(id, true);
    canvas.style.cursor = id ? 'pointer' : ''; setCursorHover(!!id);
  }
  const tt = $('#tooltip');
  if (id) { tt.innerHTML = `<b>${DESTS[id].name}</b> · ouvrir la fiche`; tt.style.left = cx + 'px'; tt.style.top = cy + 'px'; tt.classList.add('on'); }
  else tt.classList.remove('on');
}
function highlight(id, on) {
  const e = world.destBoxes.find(d => d.dest === id); if (!e) return;
  for (const m of e.meshes) {
    if (!m.userData.own) { m.material = Array.isArray(m.material) ? m.material.map(x => x.clone()) : m.material.clone(); m.userData.own = true; }
    for (const mat of [].concat(m.material)) { mat.emissive = new THREE.Color(0xC8A875); gsap.to(mat, { emissiveIntensity: on ? .35 : 0, duration: .6 }); }
  }
}
function placeLabels() {
  const ls = fmap.labelPositions(innerWidth, innerHeight);
  for (const l of ls) {
    const el = document.querySelector(`.lbl[data-region-select="${l.id}"]`); if (!el) continue;
    el.style.left = l.x + 'px'; el.style.top = l.y + 'px';
    el.classList.toggle('on', l.id === fmap.hover || l.id === fmap.selected);
  }
}

// ---------------------------------------------------------- chapitres (textes)
let curChap = null;
function updateChapters() {
  let id = null;
  if (S.mode === 'world' && !S.overlay && scrollY >= L.jTop && scrollY < L.fin - L.vh) {
    const f = S.frame; const c = CHAPTERS.find(c => f >= c.frames[0] + 6 && f <= c.frames[1] - 6); if (c) id = c.id;
  }
  if (id === curChap) return;
  if (curChap) { const o = $('#chap-' + curChap); gsap.to(o, { opacity: 0, y: -20, duration: .6, ease: 'power2.in', onComplete: () => o.classList.remove('show') }); }
  curChap = id;
  if (id) {
    const a = $('#chap-' + id); a.classList.add('show');
    gsap.fromTo(a, { opacity: 0, y: 30 }, { opacity: 1, y: 0, duration: 1.1, ease: 'expo.out' });
    gsap.fromTo($$('h2 .w > span', a), { yPercent: 110 }, { yPercent: 0, duration: 1.3, ease: 'expo.out', stagger: .06 });
    gsap.fromTo($$('.eyebrow, h3, p, .acts', a), { opacity: 0, y: 16 }, { opacity: 1, y: 0, duration: 1, ease: 'expo.out', stagger: .08, delay: .15 });
  }
}

// ---------------------------------------------------------- intro
function introAnim() {
  const h = $('#hero-title');
  h.innerHTML = 'France<br>Immersive'.split(/(<br>)/).map(s => s === '<br>' ? s : [...s].map(ch => `<span class="l">${ch}</span>`).join('')).join('');
  const tl = gsap.timeline({ delay: .2 });
  tl.to('#hero-eyebrow', { opacity: 1, duration: 1.4, ease: 'power2.out' })
    .to('#hero-title .l', { opacity: 1, y: 0, filter: 'blur(0px)', duration: 1.6, ease: 'expo.out', stagger: .045 }, '-=1.1')
    .to('.hero-inner .tag', { opacity: 1, duration: 1.4 }, '-=1')
    .to('.hero-inner .btn', { opacity: 1, duration: 1.2 }, '-=1');
  if (reduced) tl.progress(1);
}

function resize() {
  renderer.setSize(innerWidth, innerHeight, false);
  camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix();
  fmap && fmap.resize(innerWidth, innerHeight);
}

if (!window.WebGLRenderingContext) { $('#ld-err').style.display = 'block'; $('#ld-err').textContent = 'Votre navigateur ne prend pas en charge WebGL.'; }
else boot();

// accès de débogage (console) : FI.goto('chapter:alpes')
window.FI = { camera, world: () => world, goto, scrollToY: (y) => scrollToY(y, true), state: S, layout: () => L, openFiche, openRegionPage, openDrawer };
