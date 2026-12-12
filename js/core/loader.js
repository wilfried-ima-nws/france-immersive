// Écran de chargement et chargement progressif.
import { $ } from './state.js';

const ldBar = $('#loader .bar i'), ldPct = $('#ld-pct'), ldStep = $('#ld-step');
function ldSet(p, step) { ldBar.style.transform = `scaleX(${p})`; ldPct.textContent = Math.round(p * 100) + ' %'; if (step) ldStep.textContent = step; }
const idle = (fn) => (window.requestIdleCallback ? requestIdleCallback(fn, { timeout: 600 }) : setTimeout(fn, 60));

export { idle, ldSet };
