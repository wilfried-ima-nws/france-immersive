# France Immersive — un voyage 3D à travers la France

Expérience web immersive : le défilement pilote une caméra de drone à travers un seul grand territoire —
Paris, la vallée de la Loire, la Normandie, la Provence et les Alpes — sans coupure.

## Fonctionnalités
- Scène Three.js persistante pilotée par le scroll (GSAP ScrollTrigger + Lenis), trajectoire à images clés interpolées en Bézier.
- Monuments : tour Eiffel, Chambord, Étretat, Mont-Saint-Michel, Gordes, gorges du Verdon, lac d'Annecy, Mont-Blanc.
- Film de 18 s synchronisé au défilement, carte 3D des 13 régions, fiches de destinations, mode sans animation, version mobile.

## Lancer en local
Site statique : servez le dossier avec un serveur HTTP qui gère les requêtes partielles (pour le film), par exemple `npx serve .`

## Structure
- `index.html` — mise en page et styles
- `js/` — moteur 3D (`world3d.js`), carte (`mapfrance.js`), contenus (`content.js`), orchestration (`app.js`)
- `data/` — monde 3D pré-calculé (relief, monuments, arbres, trajectoire)
- `media/` — film et images
- `libs/` — Three.js, GSAP, ScrollTrigger, Lenis
- `tools/` — script Blender de la scène et exportateur des données web

## Crédits
Three.js (MIT), GSAP (licence GreenSock « no charge »), Lenis (MIT).
Le film et les images des fiches sont générés par IA à partir de la prévisualisation 3D du projet : ce ne sont pas des photographies.
