"""Octets réellement transférés (compression gzip comprise, comme GitHub Pages) et requêtes.
Mesure 1 : jusqu'à la première image 3D (écran de chargement terminé).
Mesure 2 : après le parcours complet (film et fiches compris).
Usage : python3 weight.py RACINE SORTIE.json"""
import json, sys
from collections import defaultdict
import harness as H

def measure(b, url, size):
    s = H.Site(b, url, size, clock=False)
    cdp = s.ctx.new_cdp_session(s.page); cdp.send('Network.enable'); cdp.send('Network.setCacheDisabled', {'cacheDisabled': True})
    urls, got = {}, defaultdict(int)
    cdp.on('Network.responseReceived', lambda e: urls.__setitem__(e['requestId'], e['response']['url']))
    cdp.on('Network.loadingFinished', lambda e: got.__setitem__(e['requestId'], e['encodedDataLength']))
    s.page.reload()
    s.page.wait_for_function("document.querySelector('#loader').classList.contains('done') && !!window.FI", timeout=240000)
    def snap():
        per = defaultdict(int)
        for rid, n in got.items():
            u = urls.get(rid, '?').split('/france-immersive/')[-1].split('?')[0]; per[u] += n
        return {'octets': sum(per.values()), 'requetes': len(per), 'fichiers': dict(sorted(per.items(), key=lambda x: -x[1]))}
    first = snap()
    s.page.wait_for_timeout(8000)
    for t in ["FI.goto('chapter:alpes', true)", "FI.goto('film', true)", "FI.goto('explorer', true)", "FI.openFiche('annecy')"]:
        s.eval(t); s.page.wait_for_timeout(4000)
    full = snap(); s.close()
    return {'premiere_image_3d': first, 'parcours_complet': full}

def main(root, out):
    res = {}
    with H.server(root, gzip=True) as url, H.browser() as b:
        for size in ('desktop', 'mobile'): res[size] = measure(b, url + 'index.html?debug=1', size)
    json.dump(res, open(out, 'w'), indent=1, ensure_ascii=False)
    for k, v in res.items():
        for m, d in v.items(): print(f"{k:8s} {m:18s} {d['octets']/1e6:6.2f} Mo  {d['requetes']:3d} requêtes")

if __name__ == '__main__': main(*sys.argv[1:])
