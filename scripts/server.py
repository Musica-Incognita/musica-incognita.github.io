"""Serveur local du site construit (_site/), qui se comporte comme GitHub Pages : vraies adresses (/artist/<id>/ sert
artist/<id>/index.html, /artist/<id> est redirigée vers /artist/<id>/), adresse inconnue -> 404.html avec le code 404,
dossier sans index.html (/family/, /api/artists/…) aussi : jamais de liste des fichiers.
Utilisé par make.py serve (aperçu local), check.py et og.py (pages ouvertes dans Chromium)."""
import contextlib
import functools
import http.server
import threading
from pathlib import Path


def make_server(site, port=0):
    """Serveur http sur 127.0.0.1 (port 0 : un port libre au hasard), pas encore démarré."""
    site = Path(site)

    class Handler(http.server.SimpleHTTPRequestHandler):
        # types fixés ici : sous Windows, Python les lit sinon dans le registre, où .js et .css sont parfois mal déclarés
        extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                          ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
                          ".js": "text/javascript; charset=utf-8", ".json": "application/json; charset=utf-8",
                          ".webmanifest": "application/manifest+json", ".svg": "image/svg+xml", ".png": "image/png",
                          ".ico": "image/x-icon", ".woff2": "font/woff2", ".txt": "text/plain; charset=utf-8"}

        def log_message(self, *a):
            pass

        def list_directory(self, path):
            # GitHub Pages ne liste pas un dossier sans index.html : page 404 du site
            self.send_error(404)
            return None

        def send_error(self, code, message=None, explain=None):
            page = site / "404.html"
            if code != 404 or not page.exists():
                return super().send_error(code, message, explain)
            body = page.read_bytes()
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

    return http.server.ThreadingHTTPServer(("127.0.0.1", int(port)), functools.partial(Handler, directory=str(site)))


@contextlib.contextmanager
def served(site, port=0):
    """with served(_site) as base : site servi en tâche de fond le temps du bloc ; base = « http://127.0.0.1:<port> »."""
    srv = make_server(site, port)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{srv.server_address[1]}"
    finally:
        srv.shutdown()
        srv.server_close()
