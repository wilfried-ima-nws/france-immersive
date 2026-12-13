"""Temps de chargement sous réseau simulé (3 passages par profil, médiane retenue).
Mesure : fin du téléchargement du monde 3D, et disparition de l'écran de chargement (première image 3D).
Usage : python3 loadtime.py RACINE SORTIE.json [passages=3]"""
import json, statistics, sys
import harness as H

PROFILS = {  # débit descendant en octets/s, latence en ms (valeurs proches des préréglages Chrome)
    '4G': dict(downloadThroughput=9_000_000 / 8, uploadThroughput=1_500_000 / 8, latency=85),
    '3G rapide': dict(downloadThroughput=1_600_000 / 8, uploadThroughput=750_000 / 8, latency=150),
}
JS = """(()=>{const e=performance.getEntriesByType('resource'), n=performance.getEntriesByType('navigation')[0];
  const w=e.find(x=>x.name.includes('world_bin')); const imgs=e.filter(x=>x.name.includes('/media/img/'));
  return {monde_recu_ms: w? Math.round(w.responseEnd):null, images_avant_3d: imgs.filter(x=>x.responseEnd < window.__ready).length,
          pret_ms: Math.round(window.__ready)}})()"""

def run(b, url, size, prof):
    s = H.Site(b, 'about:blank', size, clock=False)
    cdp = s.ctx.new_cdp_session(s.page); cdp.send('Network.enable'); cdp.send('Network.setCacheDisabled', {'cacheDisabled': True})
    cdp.send('Network.emulateNetworkConditions', dict(offline=False, **PROFILS[prof]))
    s.page.add_init_script("new MutationObserver((m,o)=>{const l=document.querySelector('#loader');if(l&&l.classList.contains('done')){window.__ready=performance.now();o.disconnect()}}).observe(document,{subtree:true,attributes:true,attributeFilter:['class']})")
    s.page.goto(url); s.page.wait_for_function('window.__ready', timeout=600000)
    r = s.eval(JS); s.close(); return r

def main(root, out, n=3):
    res = {}
    with H.server(root) as url, H.browser() as b:
        for size in ('desktop', 'mobile'):
            for prof in PROFILS:
                runs = [run(b, url + 'index.html', size, prof) for _ in range(int(n))]
                med = {k: statistics.median(r[k] for r in runs) for k in runs[0]}
                res[f'{size} / {prof}'] = {'mediane': med, 'passages': runs}
                print(f"{size:8s} {prof:10s} monde reçu {med['monde_recu_ms']/1000:5.1f} s   écran de chargement fermé {med['pret_ms']/1000:5.1f} s   images avant la 3D {med['images_avant_3d']}", flush=True)
    json.dump(res, open(out, 'w'), indent=1, ensure_ascii=False)

if __name__ == '__main__': main(*sys.argv[1:])
