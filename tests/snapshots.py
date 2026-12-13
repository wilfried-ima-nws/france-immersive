"""Captures des 14 points de contrôle, ordinateur et mobile.
Usage : python3 snapshots.py RACINE_DU_SITE DOSSIER_SORTIE [desktop|mobile|all]"""
import os, sys, json
import harness as H

def scenario(s, out, tag):
    shots = []
    def snap(name, settle=90):
        s.settle(settle); f = os.path.join(out, f'{tag}_{name}.png'); s.shot(f); shots.append(name)
    snap('01_accueil')
    for i, c in enumerate(['paris', 'loire', 'normandie', 'provence', 'alpes']):
        s.eval(f"FI.goto('chapter:{c}', true)"); snap(f'0{i+2}_chapitre_{c}', 150)
    s.eval("FI.goto('film', true)"); s.page.wait_for_timeout(1500); snap('07_film', 120)
    s.eval("FI.goto('explorer', true)"); snap('08_carte', 120)
    s.eval("FI.openDrawer('bre')"); snap('09_tiroir_region', 60)
    s.page.keyboard.press('Escape'); s.settle(30)
    s.eval("FI.openRegionPage('bre')"); s.page.wait_for_timeout(800); snap('10_page_region', 60)
    s.page.keyboard.press('Escape'); s.settle(30)
    s.eval("FI.openFiche('tour-eiffel')"); s.page.wait_for_timeout(800); snap('11_fiche', 120)
    s.page.keyboard.press('Escape'); s.settle(30)
    s.eval("(()=>{const L=FI.layout(); FI.scrollToY(L.fin + L.finH*0.6)})()"); snap('12_finale', 150)
    s.eval("FI.scrollToY(0)"); s.settle(60); s.page.click('#btn-menu'); snap('13_menu', 40)
    return shots

def main(root, out, which='all'):
    os.makedirs(out, exist_ok=True); report = {}
    with H.server(root) as url, H.browser() as b:
        for tag in (['desktop', 'mobile'] if which == 'all' else [which]):
            s = H.Site(b, url + 'index.html?debug=1', tag).ready()
            report[tag] = {'shots': scenario(s, out, tag), 'errors': list(s.errors)}; s.close()
            r = H.Site(b, url + 'index.html?debug=1', tag, reduced=True).ready()
            r.eval("FI.goto('chapter:loire', true)"); r.settle(90); r.shot(os.path.join(out, f'{tag}_14_sans_animation.png'))
            report[tag]['shots'].append('14_sans_animation'); report[tag]['errors'] += r.errors; r.close()
    json.dump(report, open(os.path.join(out, 'rapport.json'), 'w'), indent=1, ensure_ascii=False)
    print(json.dumps(report, ensure_ascii=False))

if __name__ == '__main__': main(*sys.argv[1:])
