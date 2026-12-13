# France Immersive — un voyage 3D à travers la France

Expérience web immersive : le défilement pilote une caméra de drone à travers un seul grand territoire —
Paris, la vallée de la Loire, la Normandie, la Provence et les Alpes — sans coupure.

## Fonctionnalités
- Scène Three.js persistante pilotée par le scroll (GSAP ScrollTrigger + Lenis), trajectoire à images clés interpolées en Bézier.
- Monuments : tour Eiffel, Chambord, Étretat, Mont-Saint-Michel, Gordes, gorges du Verdon, lac d'Annecy, Mont-Blanc.
- Film de 18 s synchronisé au défilement, carte 3D des 13 régions, fiches de destinations, mode sans animation, version mobile.

## Lancer en local
Site statique : servez le dossier avec un serveur HTTP qui gère les requêtes partielles (pour le film), par exemple `python3 tests/serve.py . 8790` puis http://127.0.0.1:8790/france-immersive/

Options d'adresse : `?debug=1` (accès console `FI`), `?perf=1` ou `#perf` (panneau de mesure), `?perf=1&auto=1` ou `#perf-auto` (parcours de mesure automatique de 95 s).

## Structure
- `index.html` — mise en page et styles
- `js/main.js` — point d'entrée ; `js/core/` (état, défilement, rendu, caméra) ; `js/ui/` (interface) ; `js/world3d.js` (moteur 3D), `js/mapfrance.js` (carte) — détail dans `docs/ARCHITECTURE.md`
- `data/content/` — contenus éditoriaux (chapitres, régions, destinations), validés par `js/content/schema.js`
- `data/` — monde 3D pré-calculé (relief, monuments, arbres, trajectoire)
- `media/` — film et images
- `libs/` — Three.js, GSAP, ScrollTrigger, Lenis
- `tools/` — script Blender de la scène et exportateur des données web

## Tests et documentation
- `tests/run_all.sh` — comparaison avec la version de référence v1.0 (voir `tests/README.md`)
- `docs/CHANGELOG.md` — journal ; `docs/MESURES.md` — performances ; `docs/SOURCES.md` — sources et licences

## Crédits
Three.js (MIT), GSAP (licence GreenSock « no charge »), Lenis (MIT).
Le film et les images des fiches sont générés par IA à partir de la prévisualisation 3D du projet : ce ne sont pas des photographies.
