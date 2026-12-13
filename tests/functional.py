"""Tests fonctionnels de bout en bout, par de vraies interactions (clics, touches, souris).
Usage : python3 functional.py RACINE_DU_SITE SORTIE.json [desktop|mobile|all]"""
import json, sys, time, traceback
import harness as H

DESTS = ['tour-eiffel', 'chambord', 'etretat', 'mont-saint-michel', 'gordes', 'verdon', 'annecy', 'mont-blanc']
CHAPS = ['paris', 'loire', 'normandie', 'provence', 'alpes']

class Run:
    def __init__(self, s): self.s = s; self.results = []
    def check(self, name, fn):
        t = time.time()
        try: detail = fn(); ok = True
        except AssertionError as e: ok, detail = False, str(e)
        except Exception as e: ok, detail = False, 'exception : ' + ''.join(traceback.format_exception_only(type(e), e)).strip()[:300]
        self.results.append({'test': name, 'ok': ok, 'detail': detail, 's': round(time.time() - t, 1)})
        print(('  OK   ' if ok else '  ÉCHEC ') + name + ('' if ok else ' — ' + str(detail)), flush=True)
        # remise à zéro légère entre tests
        try: self.s.page.keyboard.press('Escape'); self.s.page.keyboard.press('Escape'); self.s.fast(20)
        except Exception: pass

def E(s, js): return s.eval(js)
def visible(s, sel): return E(s, f"(()=>{{const e=document.querySelector('{sel}');if(!e)return false;const r=e.getBoundingClientRect(),c=getComputedStyle(e);return r.width>0&&r.height>0&&c.visibility!=='hidden'&&+c.opacity>0.05}})()")

def suite(s, size):
    R = Run(s); touch = size == 'mobile'
    def t_load():
        assert E(s, "document.querySelector('#loader').classList.contains('done')"), 'écran de chargement toujours affiché'
        n = E(s, "(()=>{let n=0;FI.world().scene.traverse(o=>{if(o.isMesh||o.isInstancedMesh)n++});return n})()"); assert n > 20, f'scène 3D vide ({n} objets)'
        return f'{n} objets 3D'
    R.check('chargement et scène 3D', t_load)
    def t_hero():
        assert visible(s, '#hero-title'), 'titre d’accueil invisible'
        s.page.click('#btn-discover'); s.fast(120); y = E(s, 'scrollY'); L = E(s, 'FI.layout()')
        assert abs(y - L['jTop']) < L['vh'] * 0.3, f'« Découvrir » ne mène pas au voyage (scrollY={y:.0f}, attendu≈{L["jTop"]:.0f})'
        return f'scrollY={y:.0f}'
    R.check('bouton Découvrir la France', t_hero)
    for c in CHAPS:
        def t_chap(c=c):
            E(s, "FI.scrollToY(0)"); s.fast(20)
            s.page.click('#btn-menu'); s.fast(20); assert E(s, "document.body.classList.contains('menu-open')"), 'menu non ouvert'
            s.page.click(f'#menu [data-goto="chapter:{c}"]'); s.fast(150)
            assert visible(s, f'#chap-{c}'), f'texte du chapitre {c} invisible'
            f = E(s, 'FI.state.frame'); return f'image caméra {f:.0f}'
        R.check(f'menu → chapitre {c}', t_chap)
    def t_rail():
        E(s, "FI.goto('chapter:loire', true)"); s.fast(60)
        n = E(s, "document.querySelectorAll('#rail .tick').length"); assert n == 8, f'{n} repères au lieu de 8'
        if touch: return f'{n} repères (masqués sur mobile)'
        s.page.click('#rail .tick[data-key="explorer"]', force=True); s.fast(120)
        L = E(s, 'FI.layout()'); y = E(s, 'scrollY'); assert abs(y - L['exp']) < 5, f'repère « carte » : scrollY={y:.0f}'
        return f'{n} repères, saut vers la carte OK'
    R.check('rail de progression', t_rail)
    def t_film():
        L = E(s, 'FI.layout()'); out = []
        for p in (0.25, 0.5, 0.75):
            y = L['film'] + p * (L['filmH'] - L['vh']); E(s, f'FI.scrollToY({y})')
            for _ in range(40): s.pump(2, real_ms=40)
            st = E(s, "(()=>{const v=document.querySelector('#film-video');return [v.currentTime, v.duration||0, document.querySelector('#film-time').textContent]})()")
            exp = max(0, min(1, p * 1.04 - .02)) * (st[1] - .05)
            assert st[1] > 0, 'vidéo non chargée'
            assert abs(st[0] - exp) < 0.6, f'à {int(p*100)} % : temps vidéo {st[0]:.2f} s, attendu ≈ {exp:.2f} s'
            out.append(f'{int(p*100)} % → {st[0]:.1f} s')
        return ', '.join(out)
    R.check('film synchronisé au défilement', t_film)
    def t_map():
        E(s, "FI.goto('explorer', true)"); s.fast(90)
        assert E(s, 'FI.state.mode') == 'map', f"mode {E(s, 'FI.state.mode')} au lieu de map"
        n = E(s, "document.querySelectorAll('#region-list [data-region-select]').length"); assert n == 13, f'{n} régions listées'
        s.page.click('#region-list [data-region-select="occ"]'); s.fast(40)
        assert E(s, "document.querySelector('#drawer').classList.contains('open')"), 'tiroir non ouvert'
        name = E(s, "document.querySelector('#dr-name').textContent"); assert name, 'tiroir vide'
        s.page.click('#dr-acts [data-region]'); s.fast(40); s.page.wait_for_timeout(300)
        assert E(s, "document.querySelector('#region-page').classList.contains('open')"), 'page région non ouverte'
        return f'13 régions, tiroir et page « {name} »'
    R.check('carte, liste, tiroir et page région', t_map)
    def t_labels():
        if touch: return 'étiquettes masquées sous 600 px (attendu)'
        E(s, "FI.goto('explorer', true)"); s.fast(90)
        s.page.click('.lbl[data-region-select="bre"]', force=True); s.fast(30)
        assert E(s, "document.querySelector('#drawer').classList.contains('open')"), 'clic sur l’étiquette sans effet'
        return 'étiquette Bretagne → tiroir'
    R.check('étiquettes de la carte', t_labels)
    def t_cards():
        E(s, "FI.goto('destinations', true)"); s.fast(60)
        n = E(s, "document.querySelectorAll('#dest-grid [data-fiche]').length"); assert n == 8, f'{n} cartes au lieu de 8'
        s.page.click('#dest-grid [data-fiche="chambord"]'); s.fast(40); s.page.wait_for_timeout(300)
        assert E(s, "document.querySelector('#fiche').classList.contains('open')"), 'fiche non ouverte depuis la carte'
        return '8 cartes, ouverture OK'
    R.check('grille des destinations', t_cards)
    def t_fiches():
        bad = []
        for d in DESTS:
            E(s, f"FI.openFiche('{d}')"); s.fast(20)
            txt = E(s, "document.querySelector('#fiche').innerText")
            if len(txt) < 400 or 'undefined' in txt: bad.append(d)
            E(s, "document.querySelector('#fiche [data-close-overlay]').click()"); s.fast(20)
        assert not bad, 'fiches incomplètes : ' + ', '.join(bad)
        return '8 fiches complètes'
    R.check('ouverture des 8 fiches', t_fiches)
    def t_gallery():
        E(s, "FI.openFiche('etretat')"); s.fast(30)
        E(s, "document.querySelector('#fiche .gallery button').scrollIntoView()"); s.fast(10)
        s.page.click('#fiche .gallery button'); s.fast(20)
        assert E(s, "document.querySelector('#lightbox').classList.contains('open')"), 'visionneuse non ouverte'
        s.page.keyboard.press('Escape'); s.fast(5)
        assert not E(s, "document.querySelector('#lightbox').classList.contains('open')"), 'Échap ne ferme pas la visionneuse'
        assert E(s, "document.querySelector('#fiche').classList.contains('open')"), 'la fiche s’est fermée avec la visionneuse'
        return 'ouverture et fermeture OK'
    R.check('galerie et visionneuse', t_gallery)
    def t_orbit():
        E(s, "FI.openFiche('mont-saint-michel')"); s.fast(30)
        assert E(s, 'FI.state.mode') == 'orbit', f"mode {E(s, 'FI.state.mode')} au lieu de orbit"
        return 'vue 3D en orbite'
    R.check('vue 3D de la fiche', t_orbit)
    def t_monument():
        if touch: return 'survol non applicable au tactile'
        E(s, "FI.goto('chapter:paris', true)"); s.fast(150)
        xy = E(s, """(()=>{const w=FI.world(), e=w.destBoxes.find(d=>d.dest==='tour-eiffel'); const c=e.box.getCenter(e.box.min.clone());
          c.project(FI.camera); return [(c.x+1)/2*innerWidth, (1-c.y)/2*innerHeight]})()""")
        assert 0 < xy[0] < 1440 and 0 < xy[1] < 900, f'tour Eiffel hors champ {xy}'
        s.page.mouse.move(xy[0], xy[1]); s.pump(6, real_ms=20)
        assert E(s, "document.querySelector('#tooltip').classList.contains('on')"), 'pas d’infobulle au survol de la tour Eiffel'
        s.page.mouse.click(xy[0], xy[1]); s.fast(30)
        assert E(s, "document.querySelector('#fiche').classList.contains('open')"), 'le clic sur la tour n’ouvre pas sa fiche'
        s.page.mouse.move(1430, 890); s.fast(5)
        return f'survol et clic en ({xy[0]:.0f}, {xy[1]:.0f})'
    R.check('survol et clic sur un monument', t_monument)
    def t_restart():
        E(s, "FI.goto('destinations', true)"); s.fast(30)
        s.page.click('#btn-menu'); s.fast(20); s.page.click('#menu-restart'); s.fast(200)
        y = E(s, 'scrollY'); assert y < 5, f'scrollY={y:.0f} après « recommencer »'
        return 'retour en haut'
    R.check('recommencer le voyage', t_restart)
    def t_copy():
        s.ctx.grant_permissions(['clipboard-read', 'clipboard-write'])
        E(s, "FI.goto('destinations', true)"); L = E(s, 'FI.layout()'); E(s, f"FI.scrollToY({L['max']})"); s.fast(60)
        s.page.click('#copy-link', force=True)
        for _ in range(30):   # l'écriture dans le presse-papiers est asynchrone
            s.pump(1, real_ms=100); t = E(s, "document.querySelector('#toast').textContent")
            if t: break; assert 'copi' in t.lower(), f'message : {t!r}'
        return t
    R.check('copier le lien', t_copy)
    def t_dialogs():
        E(s, "document.querySelector('#about').showModal()"); s.fast(5); assert E(s, "document.querySelector('#about').open"), 'À propos ne s’ouvre pas'
        s.page.keyboard.press('Escape'); s.fast(5); assert not E(s, "document.querySelector('#about').open"), 'À propos ne se ferme pas'
        return 'À propos OK'
    R.check('fenêtre À propos', t_dialogs)
    def t_motion():
        E(s, "FI.scrollToY(0)"); s.fast(30)
        sel = '#menu-motion' if touch else '#btn-motion'
        if touch: s.page.click('#btn-menu'); s.fast(20)
        s.page.click(sel); s.fast(30)
        on = E(s, "document.documentElement.classList.contains('reduced')||document.body.classList.contains('reduced')")
        assert on, 'le mode sans animation ne s’active pas'
        if touch and not E(s, "document.body.classList.contains('menu-open')"): s.page.click('#btn-menu'); s.fast(20)
        s.page.click(sel); s.fast(10)
        assert not E(s, "document.body.classList.contains('reduced')"), 'le mode sans animation ne se désactive pas'
        s.page.keyboard.press('Escape')
        return 'activation et désactivation OK'
    R.check('mode sans animation (bouton)', t_motion)
    R.check('aucune erreur console', lambda: (_ for _ in ()).throw(AssertionError('; '.join(s.errors[:5]))) if s.errors else '0 erreur')
    return R.results

def content_dump(s):
    """Texte de chaque fiche et page région, pour comparer les contenus entre versions."""
    out = {'fiches': {}, 'regions': {}}
    for d in DESTS:
        E(s, f"FI.openFiche('{d}')"); s.fast(5); out['fiches'][d] = E(s, "document.querySelector('#fiche').innerText")
        E(s, "document.querySelector('#fiche [data-close-overlay]').click()"); s.fast(5)
    for r in E(s, "[...document.querySelectorAll('#region-list [data-region-select]')].map(b=>b.dataset.regionSelect)"):
        E(s, f"FI.openRegionPage('{r}')"); s.fast(5); out['regions'][r] = E(s, "document.querySelector('#region-page').innerText")
        E(s, "document.querySelector('#region-page [data-close-overlay]').click()"); s.fast(5)
    out['chapitres'] = E(s, "document.querySelector('#chapters').innerText")
    return out

def main(root, out, which='all'):
    res = {}
    with H.server(root) as url, H.browser() as b:
        for size in (['desktop', 'mobile'] if which == 'all' else [which]):
            print(size, flush=True)
            s = H.Site(b, url + 'index.html?debug=1', size).ready()
            res[size] = suite(s, size)
            if size == 'desktop': res['contenus'] = content_dump(s)
            s.close()
    json.dump(res, open(out, 'w'), indent=1, ensure_ascii=False)
    fails = [(k, r['test']) for k, v in res.items() if k != 'contenus' for r in v if not r['ok']]
    print('RÉSULTAT :', 'tout passe' if not fails else f'{len(fails)} échec(s)')
    return not fails

if __name__ == '__main__': sys.exit(0 if main(*sys.argv[1:]) else 1)
