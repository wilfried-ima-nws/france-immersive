// Validation des contenus touristiques.
// Règle de la mission : aucune information pratique sans source identifiable ni date de vérification.
// Utilisé au chargement (navigateur) et par tests/validate_content.mjs.

const FRANCE = { lon: [-5.6, 9.7], lat: [41.3, 51.2] };          // métropole et Corse
const isDate = (s) => typeof s === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(s) && !isNaN(Date.parse(s));
const isUrl = (s) => { try { return new URL(s).protocol === 'https:'; } catch { return false; } };
const isText = (s) => typeof s === 'string' && s.trim().length > 0;
const inFrance = (lon, lat) => lon >= FRANCE.lon[0] && lon <= FRANCE.lon[1] && lat >= FRANCE.lat[0] && lat <= FRANCE.lat[1];

/** Une information pratique : { libelle, texte, source: { titre, url }, verifie_le: 'AAAA-MM-JJ' } */
export function practicalErrors(p) {
  const e = [];
  if (!isText(p?.libelle)) e.push('libellé manquant');
  if (!isText(p?.texte)) e.push('texte manquant');
  if (!isText(p?.source?.titre) || !isUrl(p?.source?.url)) e.push('source manquante (titre + URL https)');
  if (!isDate(p?.verifie_le)) e.push('date de vérification manquante');
  return e;
}

/** Lien vers le site officiel : { libelle, url, gestionnaire, verifie_le } */
export function officialSiteErrors(s) {
  const e = [];
  if (!isText(s?.libelle) || !isText(s?.gestionnaire)) e.push('libellé ou gestionnaire manquant');
  if (!isUrl(s?.url)) e.push('URL https manquante');
  if (!isDate(s?.verifie_le)) e.push('date de vérification manquante');
  return e;
}

/** Vérifie l'ensemble ; renvoie la liste des erreurs (vide si tout est conforme). */
export function validate({ chapitres, regions, destinations, ordre }) {
  const err = []; const R = new Map(regions.map(r => [r.id, r])); const C = new Map(chapitres.map(c => [c.id, c]));
  for (const c of chapitres) {
    if (!isText(c.id) || !isText(c.title) || !isText(c.text)) err.push(`chapitre ${c.id} : champs manquants`);
    if (!R.has(c.regionId)) err.push(`chapitre ${c.id} : région ${c.regionId} inconnue`);
    if (!destinations[c.dest]) err.push(`chapitre ${c.id} : destination ${c.dest} inconnue`);
  }
  for (const r of regions) {
    if (!isText(r.name) || !isText(r.intro)) err.push(`région ${r.id} : nom ou introduction manquant`);
    if (!inFrance(r.lon, r.lat)) err.push(`région ${r.id} : coordonnées hors de France`);
    for (const d of r.dests) if (!destinations[d]) err.push(`région ${r.id} : destination ${d} inconnue`);
  }
  for (const [id, d] of Object.entries(destinations)) {
    if (!isText(d.name) || !isText(d.lead)) err.push(`destination ${id} : nom ou chapeau manquant`);
    if (!R.has(d.region)) err.push(`destination ${id} : région ${d.region} inconnue`);
    if (d.chapter && !C.has(d.chapter)) err.push(`destination ${id} : chapitre ${d.chapter} inconnu`);
    if (!inFrance(d.lon, d.lat)) err.push(`destination ${id} : coordonnées hors de France`);
    if (!Array.isArray(d.pratique)) err.push(`destination ${id} : pratique doit être une liste`);
    else d.pratique.forEach((p, i) => practicalErrors(p).forEach(m => err.push(`destination ${id}, information pratique ${i + 1} : ${m}`)));
    if (d.site_officiel) officialSiteErrors(d.site_officiel).forEach(m => err.push(`destination ${id}, site officiel : ${m}`));
    for (const n of d.near || []) if (!destinations[n]) err.push(`destination ${id} : voisine ${n} inconnue`);
  }
  for (const id of ordre) if (!destinations[id]) err.push(`ordre : destination ${id} inconnue`);
  return err;
}

/** Ne garde que les informations pratiques conformes (jamais d'information non sourcée à l'écran). */
export function sanitize(destinations) {
  for (const [id, d] of Object.entries(destinations)) {
    const ok = (d.pratique || []).filter(p => practicalErrors(p).length === 0);
    if (ok.length !== (d.pratique || []).length) console.warn(`[contenus] ${id} : ${(d.pratique || []).length - ok.length} information(s) pratique(s) écartée(s), non sourcée(s)`);
    d.pratique = ok;
    if (d.site_officiel && officialSiteErrors(d.site_officiel).length) { console.warn(`[contenus] ${id} : site officiel écarté (non vérifié)`); delete d.site_officiel; }
  }
  return destinations;
}
