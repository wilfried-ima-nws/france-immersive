// Contenus éditoriaux — chapitres du voyage, régions, destinations.
// Source unique : data/content/*.json (préchargés par index.html). Ce module les charge une fois.
// Les images "img/…" sont extraites du film généré par IA (illustrations, pas des photographies).
// En cas d'échec (réseau, fichier absent ou illisible), l'écran de chargement affiche un message et un
// bouton « Réessayer » ; le démarrage du site reste en attente jusqu'à ce que les trois fichiers arrivent.
import { validate, sanitize } from './content/schema.js';
const FILES = ['chapters.json', 'regions.json', 'destinations.json'];
const base = new URL('../data/content/', import.meta.url);

async function load(f, retry) {
  // premier essai : réutilise le préchargement de index.html ; ensuite, on force une nouvelle requête
  const r = await fetch(new URL(f, base), retry ? { cache: 'reload' } : undefined);
  if (!r.ok) throw new Error(`${f} : HTTP ${r.status}`);
  try { return await r.json(); } catch (e) { throw new Error(`${f} : contenu illisible`); }
}

function waitForRetry(err) {
  console.error('[contenus] chargement impossible —', err.message);
  const msg = document.querySelector('#ld-err'), btn = document.querySelector('#ld-retry');
  msg.textContent = 'Les contenus du site n’ont pas pu être chargés. Vérifiez votre connexion, puis réessayez.';
  msg.style.display = 'block'; btn.hidden = false; btn.disabled = false; btn.focus({ preventScroll: true });
  return new Promise(res => btn.addEventListener('click', () => {
    btn.disabled = true; msg.textContent = 'Nouvelle tentative…'; res();
  }, { once: true }));
}

let parts, attempt = 0;
for (;;) {
  try {
    parts = await Promise.all(FILES.map(f => load(f, attempt > 0)));
    const [c, r, d] = parts;   // structure minimale attendue avant de démarrer le site
    if (!Array.isArray(c?.chapitres) || !Array.isArray(r?.regions) || !d?.destinations || !Array.isArray(d?.ordre)) throw new Error('structure inattendue');
    break;
  }
  catch (e) { attempt++; await waitForRetry(e); }
}
if (attempt) {   // réussite après une ou plusieurs erreurs : l'écran de chargement reprend son aspect normal
  const msg = document.querySelector('#ld-err'), btn = document.querySelector('#ld-retry');
  msg.textContent = ''; msg.style.display = ''; btn.hidden = true;
}
const [ch, re, de] = parts;

const problems = validate({ chapitres: ch.chapitres, regions: re.regions, destinations: de.destinations, ordre: de.ordre });
if (problems.length) console.warn('[contenus] ' + problems.length + ' problème(s) :\n' + problems.join('\n'));

export const CHAPTERS = ch.chapitres;
export const REGIONS = re.regions;
export const DESTS = sanitize(de.destinations);
export const DEST_ORDER = de.ordre;
