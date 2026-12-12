# Mesures de performance

## Phase B1 — mesures automatiques (13 décembre 2026)

Conditions : Chromium sans carte graphique (rendu logiciel), serveur local compressant comme GitHub Pages (gzip), cache désactivé, réseau simulé par Chrome. Médiane de 3 passages. Ces chiffres comparent des versions entre elles ; ils ne remplacent pas les mesures sur appareils réels (section suivante).

### Octets transférés, compression comprise

| Mesure | v1.0 | B1 | Écart |
| --- | --- | --- | --- |
| Avant la première image 3D (ordinateur et mobile) | 3.05 Mo | 2.62 Mo | -14 % |
| Parcours complet, ordinateur | 10.68 Mo | 10.68 Mo | +0 % |
| Parcours complet, mobile | 6.43 Mo | 6.39 Mo | -1 % |

Le monde 3D représente 2,27 Mo des octets initiaux : l'objectif de −20 % n'est pas atteignable sans toucher à ses données, ce qui sort de B1.

### Temps jusqu'à la fermeture de l'écran de chargement (première image 3D)

| Appareil / réseau | v1.0 | Après découpage (étape 3) | A : modules préchargés | B : A + monde 3D préchargé | C : B + images différées (retenu) |
| --- | --- | --- | --- | --- | --- |
| desktop / 4G | 4.3 s | 4.5 s | 4.4 s | 4.2 s | 3.9 s |
| desktop / 3G rapide | 15.3 s | 15.6 s | 15.4 s | 15.1 s | 14.8 s |
| mobile / 4G | 3.8 s | 4.0 s | 3.9 s | 3.5 s | 3.5 s |
| mobile / 3G rapide | 14.8 s | 15.1 s | 15.0 s | 14.6 s | 14.3 s |

Le découpage en modules seul ralentissait le démarrage de 0,2 à 0,3 s (chaînes d'imports) : corrigé par A. B et C sont conservés car ils améliorent tous les profils, mobile compris, sans octet supplémentaire.

### Format binaire du monde 3D (étape 4) : non retenu

| Format | Taille brute | Compressé (gzip 6) |
| --- | --- | --- |
| Base64 actuel | 5,95 Mo | 2,33 Mo |
| Binaire | 4,46 Mo | 2,25 Mo (si l'hébergeur le compresse) |

Gain de 3 % au mieux, et 2,1 Mo de plus si GitHub Pages ne compresse pas ce type de fichier (non vérifiable depuis ici). Le base64 est conservé.

## Mesures sur appareils réels

À faire : 3 passages par appareil, dans les mêmes conditions, version v1.0 puis B1. Résultats détaillés à consigner ici.
