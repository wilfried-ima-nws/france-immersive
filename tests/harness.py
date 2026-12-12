"""Outils communs aux tests : serveur, navigateur à horloge virtuelle, navigation."""
import os, subprocess, sys, time, socket, json
from contextlib import contextmanager
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
ARGS = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist',
        '--autoplay-policy=no-user-gesture-required', '--disable-features=PaintHolding', '--disable-background-networking', '--no-first-run']
DESKTOP = dict(viewport={'width': 1440, 'height': 900}, device_scale_factor=1)
MOBILE = dict(viewport={'width': 390, 'height': 844}, device_scale_factor=1, is_mobile=True, has_touch=True)
SIZES = {'desktop': DESKTOP, 'mobile': MOBILE}

# horloge virtuelle : le temps n'avance que sur __advance(ms) -> rendu reproductible
CLOCK = """(()=>{let vt=0;const d0=1765584000000;performance.now=()=>vt;Date.now=()=>d0+vt;
let s=1234567;Math.random=()=>{s=(s*16807)%2147483647;return (s-1)/2147483646};
let q=[];window.requestAnimationFrame=cb=>{q.push(cb);return q.length};window.cancelAnimationFrame=()=>{};
window.requestIdleCallback=(cb)=>setTimeout(()=>cb({timeRemaining:()=>50,didTimeout:false}),0);
window.__advance=ms=>{vt+=ms;const c=q;q=[];for(const f of c){try{f(vt)}catch(e){console.error('RAF',e&&e.stack||e)}}};})()"""

def free_port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p

@contextmanager
def server(root, gzip=True):
    port = free_port(); env = dict(os.environ, GZIP='1' if gzip else '0')
    p = subprocess.Popen([sys.executable, os.path.join(HERE, 'serve.py'), root, str(port)], env=env)
    for _ in range(50):
        try: socket.create_connection(('127.0.0.1', port), 0.2).close(); break
        except OSError: time.sleep(0.1)
    try: yield f'http://127.0.0.1:{port}/france-immersive/'
    finally: p.terminate(); p.wait()

class Site:
    """Une page du site pilotée image par image."""
    def __init__(self, browser, url, size='desktop', reduced=False, clock=True):
        kw = dict(SIZES[size]); 
        if reduced: kw['reduced_motion'] = 'reduce'
        self.ctx = browser.new_context(**kw); self.size = size
        if clock: self.ctx.add_init_script(CLOCK)
        # polices jsDelivr bloquées ici : on les coupe pour un rendu identique d'une exécution à l'autre
        self.ctx.route('**/cdn.jsdelivr.net/**', lambda r: r.abort())
        self.page = self.ctx.new_page(); self.errors = []; self.responses = []
        self.page.on('pageerror', lambda e: self.errors.append('pageerror: ' + str(e)[:300]))
        self.page.on('console', lambda m: m.type == 'error' and not self._ignorable(m.text + ' ' + (m.location or {}).get('url', '')) and self.errors.append(m.text[:300]))
        # une vidéo lue par plages voit ses requêtes annulées par le navigateur : normal (ERR_ABORTED)
        self.page.on('requestfailed', lambda r: not self._ignorable(r.url) and not (r.url.endswith('.mp4') and 'ABORTED' in (r.failure or '')) and self.errors.append('requestfailed: ' + r.url + ' ' + str(r.failure)))
        self.cdp = self.ctx.new_cdp_session(self.page); self.cdp.send('Animation.enable')
        self.cdp.send('Animation.setPlaybackRate', {'playbackRate': 1000})  # transitions CSS instantanées
        self.clock = clock; self.page.goto(url)
    @staticmethod
    def _ignorable(t):  # polices jsDelivr bloquées dans cet environnement de test
        return 'fontsource' in t or 'jsdelivr' in t or 'ERR_TUNNEL' in t
    def pump(self, n=1, ms=33.333, real_ms=0):
        for _ in range(n):
            self.page.evaluate(f'__advance({ms})')
            if real_ms: self.page.wait_for_timeout(real_ms)
    def ready(self, timeout=240):
        t0 = time.time()
        while time.time() - t0 < timeout:
            self.pump(5, real_ms=10)
            if self.page.evaluate("document.querySelector('#loader').classList.contains('done') && !!window.FI"): break
        else: raise TimeoutError('chargement trop long')
        # régions compilées en tâche de fond : on attend que le monde soit complet
        for _ in range(400):
            self.fast(3, real_ms=40)
            if self.page.evaluate("(()=>{let n=0;FI.world().scene.traverse(o=>{if(o.isSprite)n++});return n>0})()"): break
        self.settle(60)
        return self
    def fast(self, n, chunk=10, real_ms=15):
        """Avance n images sans dessiner (la logique tourne, le rendu GPU est sauté)."""
        self.page.evaluate("(()=>{const r=FI.world().r; if(!r.__render){r.__render=r.render; r.render=()=>{}}})()")
        try:
            while n > 0:
                k = min(chunk, n); n -= k
                self.page.evaluate(f"(()=>{{for(let i=0;i<{k};i++)__advance(33.333)}})()")
                if real_ms: self.page.wait_for_timeout(real_ms)
        finally:
            self.page.evaluate("(()=>{const r=FI.world().r; if(r.__render){r.render=r.__render; delete r.__render}})()")
    def settle(self, n=90):
        """Laisse caméra et interface se stabiliser, puis dessine 3 images réelles."""
        self.fast(max(0, n - 3)); self.pump(3, real_ms=20)
    def eval(self, js): return self.page.evaluate(js)
    def shot(self, path): self.page.screenshot(path=path)
    def close(self): self.ctx.close()

@contextmanager
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME, args=ARGS)
        try: yield b
        finally: b.close()
