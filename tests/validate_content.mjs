// Vérifie les contenus : node tests/validate_content.mjs
import fs from 'fs';
import { validate } from '../js/content/schema.js';
const J = f => JSON.parse(fs.readFileSync(new URL('../data/content/' + f, import.meta.url)));
const c = J('chapters.json'), r = J('regions.json'), d = J('destinations.json');
const err = validate({ chapitres: c.chapitres, regions: r.regions, destinations: d.destinations, ordre: d.ordre });
const n = Object.values(d.destinations), sites = n.filter(x => x.site_officiel).length, prat = n.reduce((s, x) => s + x.pratique.length, 0);
console.log(`${c.chapitres.length} chapitres, ${r.regions.length} régions, ${n.length} destinations, ${prat} information(s) pratique(s) sourcée(s), ${sites} site(s) officiel(s) vérifié(s)`);
if (err.length) { console.error(err.join('\n')); process.exit(1); } else console.log('Contenus conformes');
