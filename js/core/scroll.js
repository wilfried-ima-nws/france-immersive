// Défilement : Lenis, ScrollTrigger, mise en page des sections, navigation.
import { $, chapterById, ctx } from './state.js';
import { closeMenu } from '../ui/menu.js';
import { buildRail } from '../ui/rail.js';

gsap.registerPlugin(ScrollTrigger);
function setupScroll() {
  if (ctx.lenis) { ctx.lenis.destroy(); ctx.lenis = null; }
  if (!ctx.reduced && window.Lenis) {
    ctx.lenis = new Lenis({ duration: 1.25, easing: t => Math.min(1, 1.001 - Math.pow(2, -10 * t)), smoothWheel: true, wheelMultiplier: 0.9, touchMultiplier: 1.4 });
    ctx.lenis.on('scroll', ScrollTrigger.update);
  }
}
gsap.ticker.add(t => { if (ctx.lenis) ctx.lenis.raf(t * 1000); });
gsap.ticker.lagSmoothing(0);
function scrollToY(y, immediate) {
  if (ctx.lenis) ctx.lenis.scrollTo(y, { immediate: !!immediate, duration: immediate ? 0 : 2.2, lock: false });
  else window.scrollTo({ top: y, behavior: immediate || ctx.reduced ? 'auto' : 'smooth' });
}
function computeLayout() {
  const top = el => el.getBoundingClientRect().top + scrollY;
  const j = $('#journey');
  ctx.L = { vh: innerHeight, hero: 0, jTop: top(j), jH: j.offsetHeight, film: top($('#film')), filmH: $('#film').offsetHeight,
        exp: top($('#explorer')), expH: $('#explorer').offsetHeight, dest: top($('#destinations')), destH: $('#destinations').offsetHeight,
        fin: top($('#finale')), finH: $('#finale').offsetHeight, max: document.documentElement.scrollHeight - innerHeight };
  buildRail();
}
const frameToY = f => ctx.L.jTop + (f - 1) / 431 * (ctx.L.jH - ctx.L.vh);
function goto(target, immediate) {
  closeMenu();
  if (target === 'top') return scrollToY(0, immediate);
  if (target.startsWith('chapter:')) {
    const c = chapterById[target.split(':')[1]];
    const f = ctx.reduced ? keyFrame(c) : c.frames[0] + 9;
    ctx.world && ctx.world.buildRegion(c.id);
    return scrollToY(frameToY(f), immediate);
  }
  const y = { film: ctx.L.film + ctx.L.vh * 0.6, explorer: ctx.L.exp, destinations: ctx.L.dest }[target];
  if (y != null) scrollToY(y, immediate);
}
const keyFrame = c => ({ paris: 46, loire: 100, normandie: 192, provence: 238, alpes: 395 })[c.id];

export { computeLayout, frameToY, goto, keyFrame, scrollToY, setupScroll };
