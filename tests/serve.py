"""Serveur de test : sert le dépôt sous /france-immersive/ (comme GitHub Pages),
avec prise en charge des requêtes Range (lecture vidéo au défilement)
et compression gzip optionnelle pour mesurer les octets transférés."""
import gzip, io, os, re, sys, http.server, socketserver
PREFIX = '/france-immersive'
ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 8790
GZIP = os.environ.get('GZIP', '1') == '1'
GZ_TYPES = ('text/', 'application/javascript', 'application/json', 'image/svg')

class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=ROOT, **k)
    def translate_path(self, path):
        p = path.split('?')[0].split('#')[0]
        if not p.startswith(PREFIX + '/') and p != PREFIX: return os.path.join(ROOT, '__absent__')
        return super().translate_path(p[len(PREFIX):] or '/')
    def send_head(self):
        path = self.translate_path(self.path)
        if os.path.isdir(path): path = os.path.join(path, 'index.html')
        if not os.path.isfile(path): self.send_error(404); return None
        ctype = self.guess_type(path); size = os.path.getsize(path)
        rng = self.headers.get('Range')
        if rng:
            m = re.match(r'bytes=(\d*)-(\d*)', rng); a = int(m.group(1) or 0); b = int(m.group(2)) if m.group(2) else size - 1
            f = open(path, 'rb'); f.seek(a); self._n = b - a + 1
            self.send_response(206); self.send_header('Content-Type', ctype); self.send_header('Accept-Ranges', 'bytes')
            self.send_header('Content-Range', f'bytes {a}-{b}/{size}'); self.send_header('Content-Length', str(self._n)); self.end_headers()
            return f
        body = open(path, 'rb').read()
        enc = GZIP and ctype.startswith(GZ_TYPES) and 'gzip' in self.headers.get('Accept-Encoding', '')
        if enc: body = gzip.compress(body, 6)
        self.send_response(200); self.send_header('Content-Type', ctype); self.send_header('Accept-Ranges', 'bytes')
        if enc: self.send_header('Content-Encoding', 'gzip')
        self.send_header('Content-Length', str(len(body))); self.send_header('Cache-Control', 'no-store'); self.end_headers()
        self._n = None; return io.BytesIO(body)
    def copyfile(self, src, dst):
        n = getattr(self, '_n', None)
        if n is None: return super().copyfile(src, dst)
        while n > 0:
            buf = src.read(min(65536, n))
            if not buf: break
            dst.write(buf); n -= len(buf)
    def log_message(self, *a): pass
class S(socketserver.ThreadingTCPServer):
    allow_reuse_address = True; daemon_threads = True
    def handle_error(self, *a): pass   # coupures normales (vidéo par plages, onglet fermé)
S(('127.0.0.1', PORT), H).serve_forever()
