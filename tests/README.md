# Tests de France Immersive

Tout se lance depuis la racine du dépôt :

```
tests/run_all.sh
```

Le script compare la copie de travail à la version de référence `v1.0-vitrine` (commit `e9a494d`, branche `sauvegarde/v1.0-vitrine`), extraite automatiquement dans `tests/out/v1.0-source`.

| Script | Rôle |
| --- | --- |
| `serve.py` | Sert le site sous `/france-immersive/` comme GitHub Pages, avec gzip et requêtes partielles (vidéo) |
| `harness.py` | Navigateur Chromium à horloge virtuelle : le temps n'avance qu'à la demande, le rendu est reproductible |
| `snapshots.py` | 14 points de contrôle × ordinateur (1440 × 900) et mobile (390 × 844) |
| `compare.py` | Écart de pixels entre deux séries ; seuil 0,5 % (1,5 % pour la carte, dont les repères sont animés) |
| `functional.py` | 21 tests par vraies interactions (clics, clavier, souris) sur ordinateur et mobile, plus export des textes |
| `failures.py` | 11 scénarios de défaillance des contenus (coupure réseau, HTTP 500, fichier illisible, pour chacun des 3 fichiers) : message, bouton « Réessayer », reprise |
| `weight.py` | Octets réellement transférés (gzip compris) jusqu'à la première image 3D et après le parcours complet |
| `validate_content.mjs` | Contrôle des contenus (`node tests/validate_content.mjs`) : aucune information pratique sans source ni date |
| `loadtime.py` | Temps jusqu'à la première image 3D sous réseau 4G et 3G simulé, 3 passages, médiane |
| `sheet.py` | Planche contact d'une série de captures |

Limites : Chromium seul, rendu logiciel (sans carte graphique). Les performances, Safari iOS, Android et le tactile réel se vérifient sur appareils (voir `docs/MESURES.md`).
