// Contenus éditoriaux — chapitres du voyage, régions, destinations.
// Source unique : data/content/*.json (préchargés par index.html). Ce module les charge une fois.
// Les images "img/…" sont extraites du film généré par IA (illustrations, pas des photographies).
const base = new URL('../data/content/', import.meta.url);
const load = (f) => fetch(new URL(f, base)).then(r => { if (!r.ok) throw new Error(f + ' : HTTP ' + r.status); return r.json(); });
const [ch, re, de] = await Promise.all([load('chapters.json'), load('regions.json'), load('destinations.json')]);

export const CHAPTERS = ch.chapitres;
export const REGIONS = re.regions;
export const DESTS = de.destinations;
export const DEST_ORDER = de.ordre;
