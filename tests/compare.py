"""Compare deux dossiers de captures. Écart = part des pixels dont une composante diffère de plus de 24/255.
Usage : python3 compare.py REF NOUVEAU [seuil_pourcent=0.5] [planche.jpg]"""
import os, sys, json
import numpy as np
from PIL import Image

def diff(a, b):
    A = np.asarray(Image.open(a).convert('RGB'), dtype=np.int16); B = np.asarray(Image.open(b).convert('RGB'), dtype=np.int16)
    if A.shape != B.shape: return 100.0, None
    d = np.abs(A - B).max(axis=2) > 24
    return float(d.mean() * 100), d

# bruit mesuré entre deux captures identiques de v1.0 (anneaux animés de la carte) : jusqu'à 0,53 %
TOLERANCE = {'desktop_08_carte.png': 1.5, 'desktop_09_tiroir_region.png': 1.5, 'mobile_08_carte.png': 1.5, 'mobile_09_tiroir_region.png': 1.5}
def main(ref, new, seuil=0.5, sheet=None):
    base = float(seuil); rows = []; ok = True
    for f in sorted(x for x in os.listdir(ref) if x.endswith('.png')):
        if not os.path.exists(os.path.join(new, f)): rows.append((f, None)); ok = False; continue
        seuil = TOLERANCE.get(f, base); pct, d = diff(os.path.join(ref, f), os.path.join(new, f)); rows.append((f, pct)); ok &= pct <= seuil
        if sheet and d is not None and pct > 0:
            m = Image.fromarray((d * 255).astype('uint8')).resize((360, int(360 * d.shape[0] / d.shape[1])))
            m.save(os.path.join(new, 'diff_' + f.replace('.png', '.jpg')))
    for f, p in rows: print(f"{'MANQUANT' if p is None else ('OK ' if p <= TOLERANCE.get(f, base) else 'ÉCART')} {f:42s} {'' if p is None else f'{p:6.3f} %'}")
    print('RÉSULTAT :', 'identique' if ok else 'différences au-delà du seuil')
    return ok

if __name__ == '__main__': sys.exit(0 if main(*sys.argv[1:]) else 1)
