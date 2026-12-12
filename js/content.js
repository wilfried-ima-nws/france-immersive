// Contenus éditoriaux — chapitres du voyage, régions, destinations.
// Source unique : data/content/*.json (préchargés par index.html). Ce module les charge une fois.
// Les images "img/…" sont extraites du film généré par IA (illustrations, pas des photographies).
import { validate, sanitize } from './content/schema.js';
const base = new URL('../data/content/', import.meta.url);
const load = (f) => fetch(new URL(f, base)).then(r => { if (!r.ok) throw new Error(f + ' : HTTP ' + r.status); return r.json(); });
const [ch, re, de] = await Promise.all([load('chapters.json'), load('regions.json'), load('destinations.json')]);

const problems = validate({ chapitres: ch.chapitres, regions: re.regions, destinations: de.destinations, ordre: de.ordre });
if (problems.length) console.warn('[contenus] ' + problems.length + ' problème(s) :\n' + problems.join('\n'));

export const CHAPTERS = ch.chapitres;
export const REGIONS = re.regions;
export const DESTS = sanitize(de.destinations);
export const DEST_ORDER = de.ordre;
