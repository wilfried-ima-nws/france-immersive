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

- `js/app.js` (559 lignes) est remplacé par `js/main.js` et 13 modules dans `js/core/` et `js/ui/`, chacun sous 110 lignes.
- Le code est déplacé, pas réécrit : les seuls changements sont les imports/exports, l'accès aux variables partagées via `ctx` (`core/state.js`), et deux blocs de la boucle de rendu devenus des fonctions (`updateCursor`, `updateHero`), appelés au même moment.
- Le découpage a été produit par un outil d'analyse syntaxique (acorn) en une passe, puis vérifié : aucun identifiant non résolu, ordre d'initialisation de `buildUI` et de la boucle conservé.
- Tests : 42/42, 28 captures identiques à v1.0 (y compris le mode sans animation au chargement).

### Étape 4 — Monde 3D en binaire : non retenu (13 décembre 2026)

- Mesure : compressé, le base64 actuel fait 2,33 Mo ; le binaire ferait 2,25 Mo si GitHub Pages le compresse, 4,46 Mo sinon. Gain au mieux de 3 % pour un risque de +2,1 Mo : le format actuel est conservé (voir `docs/MESURES.md`).

### Étape 5 — Optimisations mesurées (13 décembre 2026)

- Découpage de l'étape 3 : ralentissement mesuré de 0,2 à 0,3 s (chaîne d'imports). Corrigé : carte d'imports et `modulepreload` de tous les modules dans `<head>`.
- Préchargement du monde 3D (`world.json` et `world_bin.b64.txt`) dès la lecture de la page : gain de 0,2 à 0,3 s, mobile compris, sans octet supplémentaire. Retenu.
- Images de la grille des destinations et affiche du film chargées à l'approche de leur section (vignette floue immédiate) : 0,43 Mo de moins avant la première image 3D. Rendu final identique (captures de la grille et du film à 0,000 %).
- Résultat : 3,05 → 2,62 Mo avant la première image 3D (−14 %) ; fermeture de l'écran de chargement plus rapide de 0,3 à 0,5 s selon le profil.
- Non fait, faute de pouvoir le mesurer sans carte graphique : allocations dans la boucle de rendu, libération mémoire des fiches. Reporté aux mesures sur appareils.
- Tests : 42/42, 28 captures identiques.

### Étape 6 — Outils de mesure (13 décembre 2026)

- `js/dev/perf.js` : panneau de mesure chargé seulement avec `?perf=1` (aucun coût pour les visiteurs). `?perf=1&auto=1` joue seul un parcours de 95 s (accueil, voyage, film, carte, fiche, finale) puis affiche un résumé JSON à copier : images/s médianes et des 5 % les plus lentes par partie, appels de rendu, triangles, carte graphique, écran, temps et octets de chargement.
- Le même panneau fonctionne sur v1.0 (copie d'aperçu de mesure) et sur B1, pour une comparaison à outil identique.
- `window.FI` (accès de débogage) n'est plus exposé par défaut : seulement avec `?debug=1` ou `?perf=1`. Les tests utilisent `?debug=1`.
- Tests : 42/42, 28 captures identiques.
- Complément : activation aussi par l'adresse `#perf`, `#perf-auto` et `#debug`, seule forme transmise par l'aperçu claude.ai.

### Étape 7 — Documentation et demande de fusion (13 décembre 2026)

- `README.md` mis à jour ; ajout de `docs/ARCHITECTURE.md`, `docs/SOURCES.md` (registre des sources et licences), `docs/MESURES.md`.
- Aperçus claude.ai pour comparer avant fusion : v1.0 avec panneau de mesure, et B1 (bibliothèques chargées depuis leurs CDN officiels, mêmes versions).
- Constats pour B2, non corrigés en B1 (aucun changement visuel autorisé) : silhouettes des Alpes visibles derrière Paris, la Loire et la Normandie ; étiquette « Gordes et le Luberon » coupée sur la carte de localisation de la fiche.

### Correction avant validation — erreurs de chargement des contenus (13 décembre 2026)

- Si `chapters.json`, `regions.json` ou `destinations.json` ne se charge pas (coupure réseau, erreur HTTP, fichier illisible ou de structure inattendue), l'écran de chargement affiche « Les contenus du site n’ont pas pu être chargés. Vérifiez votre connexion, puis réessayez. » et un bouton « Réessayer ». Le site démarre normalement dès qu'un nouvel essai réussit, sans recharger la page. Avant : écran de chargement bloqué, sans message.
- Rendu inchangé quand les fichiers se chargent : le message et le bouton sont masqués (28 captures identiques à v1.0).
- Nouveau `tests/failures.py` : 11 scénarios (3 fichiers × coupure, HTTP 500, fichier illisible ; plus un cas mobile et un cas avec deux échecs successifs). Vérifié qu'il échoue sur la version précédente (d8cebd2).
