# Journal des changements

## Phase B1 — restructuration sans changement visuel (branche `phase-b1`)

### Étape 1 — Filet de sécurité (13 décembre 2026)

- Ajout de `tests/` : serveur type GitHub Pages, navigateur à horloge virtuelle, 14 captures de référence × 2 tailles, 21 tests fonctionnels × 2 tailles, mesure des octets transférés.
- Reproductibilité vérifiée : deux captures successives de v1.0 sont identiques au pixel près, sauf l'accueil (0,13 %) et la carte (0,53 %, repères animés).
- Les 42 tests fonctionnels passent sur v1.0 (ordinateur et mobile), sans erreur console.
- Aucun fichier du site modifié.

### Étape 2 — Contenus en données et retrait des informations pratiques (13 décembre 2026)

- 2a : `js/content.js` ne contient plus de texte ; les contenus sont dans `data/content/chapters.json`, `regions.json` et `destinations.json`, préchargés par `index.html`. Contenus strictement identiques à v1.0 (comparaison profonde), 28 captures identiques.
- 2b : les 32 informations pratiques non sourcées des 8 fiches sont retirées, ainsi que la mention « Indications générales ». Elles sont remplacées par : « Informations pratiques en cours de vérification. Consultez le site officiel du lieu. »
- Liens vers le site officiel ajoutés seulement après vérification de l'adresse (12 décembre 2026) : tour Eiffel (SETE), Chambord (Domaine national), abbaye du Mont-Saint-Michel (Centre des monuments nationaux), Parc naturel régional du Verdon. Étretat, Gordes, Annecy et le Mont-Blanc n'ont pas de lien : leur gestionnaire officiel reste à choisir.
- Nouveau `js/content/schema.js` : toute information pratique sans source (titre + URL https) ni date de vérification est refusée par `tests/validate_content.mjs` et n'est jamais affichée.
- Textes des chapitres et des pages région inchangés ; seules les rubriques pratiques des fiches diffèrent de v1.0.

### Étape 3 — Découpage de `app.js` (13 décembre 2026)

- `js/app.js` (559 lignes) est remplacé par `js/main.js` et 13 modules dans `js/core/` et `js/ui/`, chacun sous 100 lignes.
- Le code est déplacé, pas réécrit : les seuls changements sont les imports/exports, l'accès aux variables partagées via `ctx` (`core/state.js`), et deux blocs de la boucle de rendu devenus des fonctions (`updateCursor`, `updateHero`), appelés au même moment.
- Le découpage a été produit par un outil d'analyse syntaxique (acorn) en une passe, puis vérifié : aucun identifiant non résolu, ordre d'initialisation de `buildUI` et de la boucle conservé.
- Tests : 42/42, 28 captures identiques à v1.0 (y compris le mode sans animation au chargement).
