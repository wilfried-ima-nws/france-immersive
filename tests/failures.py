"""Défaillances réseau des contenus : chaque fichier data/content/*.json échoue au chargement
(coupure réseau, erreur HTTP 500, fichier illisible). Attendu : message compréhensible + bouton « Réessayer »,
puis démarrage normal du site après un nouvel essai réussi.
Usage : python3 failures.py RACINE SORTIE.json"""
import json, sys, time
import harness as H

FILES = ['chapters.json', 'regions.json', 'destinations.json']
MSG = 'n’ont pas pu être chargés'

def scenario(b, url, size, fichier, mode, echecs=1):
    s = H.Site(b, 'about:blank', size, clock=False); state = {'n': 0, 'fail': True}
    def handler(route):
        if state['fail']:
            state['n'] += 1
            if mode == 'coupure': return route.abort('internetdisconnected')
            if mode == 'http500': return route.fulfill(status=500, body='erreur serveur')
            if mode == 'illisible': return route.fulfill(status=200, content_type='application/json', body='{"chapitres": [')
        return route.continue_()
    s.page.route(f'**/data/content/{fichier}*', handler)
    s.page.goto(url + 'index.html?debug=1')
    out = {'fichier': fichier, 'mode': mode, 'taille': size}
    # 1. message et bouton
    for k in range(echecs):
        s.page.wait_for_function(f"document.querySelector('#ld-err').textContent.includes('{MSG}') && !document.querySelector('#ld-retry').hidden && !document.querySelector('#ld-retry').disabled", timeout=60000)
        vis = s.eval("(()=>{const m=document.querySelector('#ld-err'),b=document.querySelector('#ld-retry');const r=b.getBoundingClientRect();return getComputedStyle(m).display!=='none' && r.width>0 && r.height>0})()")
        assert vis, 'message ou bouton invisible'
        assert not s.eval("document.querySelector('#loader').classList.contains('done')"), 'écran de chargement fermé malgré l’erreur'
        if k < echecs - 1: s.page.click('#ld-retry')          # nouvel essai qui échoue encore
    out['message'] = s.eval("document.querySelector('#ld-err').textContent")
    # 2. réseau rétabli, nouvel essai
    state['fail'] = False; s.page.click('#ld-retry')
    s.page.wait_for_function("document.querySelector('#loader').classList.contains('done') && !!window.FI", timeout=240000)
    assert s.eval("document.querySelector('#ld-retry').hidden"), 'bouton encore visible après réussite'
    assert s.eval("getComputedStyle(document.querySelector('#ld-err')).display") == 'none', 'message encore visible après réussite'
    n = s.eval("document.querySelectorAll('#region-list [data-region-select]').length"); assert n == 13, f'{n} régions'
    s.eval("FI.openFiche('tour-eiffel')"); s.page.wait_for_timeout(500)
    assert 'Tour Eiffel' in s.eval("document.querySelector('#fiche').innerText"), 'fiche vide'
    out['requetes_en_echec'] = state['n']
    unexpected = [e for e in s.errors if 'pageerror' in e]
    assert not unexpected, 'erreur JavaScript : ' + '; '.join(unexpected)
    s.close(); return out

def main(root, out):
    cases = [(f, m, 'desktop', 1) for f in FILES for m in ('coupure', 'http500', 'illisible')]
    cases += [('regions.json', 'coupure', 'mobile', 1), ('destinations.json', 'http500', 'desktop', 2)]
    res = []
    with H.server(root) as url, H.browser() as b:
        for f, m, size, n in cases:
            t = time.time()
            try: r = scenario(b, url, size, f, m, n); r['ok'] = True
            except Exception as e: r = {'fichier': f, 'mode': m, 'taille': size, 'ok': False, 'detail': str(e)[:300]}
            r['echecs_successifs'] = n; r['s'] = round(time.time() - t, 1); res.append(r)
            print(('  OK    ' if r['ok'] else '  ÉCHEC ') + f'{f:18s} {m:9s} {size:7s} {n} échec(s) puis réussite' + ('' if r['ok'] else ' — ' + r['detail']), flush=True)
    json.dump(res, open(out, 'w'), indent=1, ensure_ascii=False)
    ko = [r for r in res if not r['ok']]; print('RÉSULTAT :', 'tout passe' if not ko else f'{len(ko)} échec(s)')
    return not ko

if __name__ == '__main__': sys.exit(0 if main(*sys.argv[1:]) else 1)
