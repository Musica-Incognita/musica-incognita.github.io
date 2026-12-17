"""Serveur local qui se comporte comme GitHub Pages : vraies adresses, 404.html du site concerné, jamais de liste de
fichiers. Plusieurs sites à la fois, chacun sous son préfixe : {"/classical": dossier, "": dossier du site principal}."""
import contextlib
import http.server
import threading
from pathlib import Path
from urllib.parse import urlsplit


def make_server(mounts, port=0):
    """mounts : préfixe d'adresse (sans barre finale) -> dossier construit. Port 0 : un port libre au hasard."""
    sites = sorted(((p, Path(d)) for p, d in mounts.items()), key=lambda x: -len(x[0]))

    class Handler(http.server.SimpleHTTPRequestHandler):
        extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                          ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
                          ".js": "text/javascript; charset=utf-8", ".json": "application/json; charset=utf-8",
                          ".svg": "image/svg+xml", ".woff2": "font/woff2", ".txt": "text/plain; charset=utf-8"}

        def site(self):
            path = urlsplit(self.path).path
            return next(((p, d) for p, d in sites if path == p or path.startswith(p + "/")), (None, None))

        def send_head(self):
            prefix, folder = self.site()
            if folder is None or urlsplit(self.path).path == prefix:  # hors des sites servis, ou « /classical » sans barre
                self.send_response(302)
                self.send_header("Location", (prefix if prefix is not None else sites[0][0]) + "/")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return None
            return super().send_head()

        def translate_path(self, path):
            prefix, folder = self.site()
            self.directory = str(folder)
            return super().translate_path(path[len(prefix):])

        def log_message(self, *a):
            pass

        def list_directory(self, path):
            self.send_error(404)

        def send_error(self, code, message=None, explain=None):
            page = (self.site()[1] or Path()) / "404.html"
            if code != 404 or not page.exists():
                return super().send_error(code, message, explain)
            body = page.read_bytes()
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

    return http.server.ThreadingHTTPServer(("127.0.0.1", int(port)), Handler)


@contextlib.contextmanager
def served(mounts, port=0):
    """with served({"/classical": _site}) as base : servi en tâche de fond ; base = « http://127.0.0.1:<port> »."""
    srv = make_server(mounts, port)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{srv.server_address[1]}"
    finally:
        srv.shutdown()
        srv.server_close()
