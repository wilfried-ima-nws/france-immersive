// Textes des chapitres du voyage et animation d’accueil.
import { CHAPTERS } from '../content.js';
import { $, $$, S, clamp, ctx } from '../core/state.js';

function buildChapters() {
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
}
let curChap = null;
function updateChapters() {
  let id = null;
  if (S.mode === 'world' && !S.overlay && scrollY >= ctx.L.jTop && scrollY < ctx.L.fin - ctx.L.vh) {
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
function introAnim() {
  const h = $('#hero-title');
  h.innerHTML = 'France<br>Immersive'.split(/(<br>)/).map(s => s === '<br>' ? s : [...s].map(ch => `<span class="l">${ch}</span>`).join('')).join('');
  const tl = gsap.timeline({ delay: .2 });
  tl.to('#hero-eyebrow', { opacity: 1, duration: 1.4, ease: 'power2.out' })
    .to('#hero-title .l', { opacity: 1, y: 0, filter: 'blur(0px)', duration: 1.6, ease: 'expo.out', stagger: .045 }, '-=1.1')
    .to('.hero-inner .tag', { opacity: 1, duration: 1.4 }, '-=1')
    .to('.hero-inner .btn', { opacity: 1, duration: 1.2 }, '-=1');
  if (ctx.reduced) tl.progress(1);
}
function updateHero() {
  const h = clamp(1 - S.heroQ * 1.6);
  $('.hero-inner').style.opacity = h; $('.hero-inner').style.visibility = h > 0.01 ? 'visible' : 'hidden';
  $('.hero-inner').style.transform = `translateY(${-S.heroQ * 80}px)`;
  $('#scroll-hint').style.opacity = clamp(1 - S.heroQ * 4);
}

export { buildChapters, introAnim, updateChapters, updateHero };
