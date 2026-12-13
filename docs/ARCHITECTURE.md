# Architecture de France Immersive (après la phase B1)

Site statique, sans étape de compilation, publié par GitHub Pages depuis la branche `main`. Les bibliothèques sont copiées dans `libs/` (three.js r170, GSAP 3.12.5 + ScrollTrigger, Lenis 1.1.13).

## Démarrage

1. `index.html` déclare la carte d'imports, précharge tous les modules (`modulepreload`), les contenus (`data/content/*.json`) et le monde 3D (`data/world.json`, `data/world_bin.b64.txt`).
2. `js/main.js` est le point d'entrée : `boot()` charge le monde 3D, construit la scène et la carte, appelle `buildUI()`, puis compile les régions suivantes en tâche de fond.
3. `core/render-loop.js` fait tourner la boucle : caméra, interface, rendu WebGL (un seul contexte, modes monde / carte / orbite / éteint), résolution adaptative.

## Modules

| Dossier | Module | Rôle |
| --- | --- | --- |
| `js/` | `main.js` | Démarrage ordonné, câblage de l'interface, accès de débogage (`?debug=1`, `#debug`) |
| `js/` | `world3d.js` | Moteur du monde du film : terrain, eau, arbres, nuages, soleil, monuments, trajectoire caméra |
| `js/` | `mapfrance.js`, `geo.js` | Carte 3D stylisée des 13 régions (coordonnées réelles) |
| `js/` | `content.js`, `content/schema.js` | Chargement et validation des contenus |
| `js/` | `illus.js` | Illustrations génératives des régions sans image |
| `js/core/` | `state.js` | État partagé (`S`, `ctx`) et utilitaires |
| `js/core/` | `loader.js` | Écran de chargement |
| `js/core/` | `scroll.js` | Lenis, ScrollTrigger, mise en page des sections, navigation (`goto`) |
| `js/core/` | `render-loop.js` | Moteur WebGL, boucle, redimensionnement |
| `js/core/` | `camera-director.js` | Caméra : accueil, voyage, finale, orbite des fiches, brume |
| `js/ui/` | `chapters.js` | Textes des chapitres, animation d'accueil |
| `js/ui/` | `rail.js` | Rail de progression |
| `js/ui/` | `cursor.js` | Curseur personnalisé, position du pointeur |
| `js/ui/` | `menu.js` | Menu, commandes globales, clavier, mode sans animation, partage |
| `js/ui/` | `overlays.js` | Fiches, pages région, grille des destinations, visionneuse |
| `js/ui/` | `film.js` | Film synchronisé au défilement |
| `js/ui/` | `explorer.js` | Liste, étiquettes et tiroir des régions |
| `js/ui/` | `picking.js` | Survol et clic sur les monuments |
| `js/dev/` | `perf.js` | Panneau de mesure (`?perf=1`, `#perf`, `#perf-auto`), jamais chargé autrement |

## Deux géographies, à ne pas mélanger

- **Monde du film** (`data/world.json`, `data/world_bin.b64.txt`) : géographie recomposée et compressée (1 unité ≈ 4,7 m), produite par `tools/france_previz_blender.py` puis `tools/export_web.py`. Sert uniquement au parcours cinématographique et aux vues 3D des fiches.
- **Géographie réelle** (`lon`, `lat` dans `data/content/*.json`) : sert à la carte et aux fiches. Validée dans les limites de la France par `content/schema.js`.

## Contenus

Les contenus sont dans `data/content/` (voir `_regles` dans `destinations.json`). Une information pratique doit avoir `libelle`, `texte`, `source` (`titre`, `url` https) et `verifie_le` (AAAA-MM-JJ) ; sinon elle est refusée par `node tests/validate_content.mjs` et n'est jamais affichée. Un `site_officiel` n'est ajouté qu'après vérification de son adresse.

## Tests

Voir `tests/README.md` : `tests/run_all.sh` compare la copie de travail à v1.0 (captures, tests fonctionnels, poids, temps de chargement).
