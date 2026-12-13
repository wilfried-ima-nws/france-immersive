// Film de 18 secondes synchronisé au défilement.
import { CHAPTERS } from '../content.js';
import { $, $$, chapterById, clamp, ctx, isMobile } from '../core/state.js';

function buildFilmHud() {
  // film : repères
  $('#film-hud').innerHTML = CHAPTERS.map(c => `<span data-c="${c.id}">${c.title}</span>`).join('');
}
let filmTarget = 0;
function setupFilm() {
  const v = $('#film-video'), frame = $('#film-frame');
  const load = () => { if (v.src) return; v.poster = v.dataset.poster; v.src = isMobile ? 'media/voyage_mobile.mp4' : 'media/voyage.mp4'; v.preload = 'auto'; v.load(); };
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
  if (ctx.reduced || !v.duration || isNaN(v.duration)) return;
  const tgt = clamp(filmTarget * 1.04 - .02) * (v.duration - 0.05);
  filmShown += (tgt - filmShown) * 0.25;
  if (Math.abs(v.currentTime - filmShown) > 0.02 && !v.seeking) v.currentTime = filmShown;
  const s = Math.floor(filmShown); $('#film-time').textContent = `00:${String(s).padStart(2, '0')} / 00:18`;
  const f = filmShown / 18 * 431 + 1;
  $$('#film-hud span').forEach(sp => { const c = chapterById[sp.dataset.c]; sp.classList.toggle('on', f >= c.frames[0] && f <= c.frames[1] + 1); });
}

export { buildFilmHud, setupFilm, updateFilm };
