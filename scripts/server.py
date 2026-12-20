"""Local server of the built site (_site/), which behaves like GitHub Pages: real addresses (/artist/<id>/ serves
artist/<id>/index.html, /artist/<id> is redirected to /artist/<id>/), unknown address -> 404.html with the 404 code,
folder without an index.html (/family/, /api/artists/…) too: never a list of the files.
Used by make.py serve (local preview), check.py and og.py (pages opened in Chromium)."""
import contextlib
import functools
import http.server
import threading
from pathlib import Path


def make_server(site, port=0):
    """http server on 127.0.0.1 (port 0: a free port at random), not started yet."""
    site = Path(site)

    class Handler(http.server.SimpleHTTPRequestHandler):
        # types set here: on Windows, Python otherwise reads them in the registry, where .js and .css are sometimes declared wrongly
        extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                          ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
                          ".js": "text/javascript; charset=utf-8", ".json": "application/json; charset=utf-8",
                          ".webmanifest": "application/manifest+json", ".svg": "image/svg+xml", ".png": "image/png",
                          ".ico": "image/x-icon", ".woff2": "font/woff2", ".txt": "text/plain; charset=utf-8"}

        def log_message(self, *a):
            pass

        def list_directory(self, path):
            # GitHub Pages does not list a folder without an index.html: 404 page of the site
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
    """with served(_site) as base: site served in the background for the duration of the block; base = “http://127.0.0.1:<port>”."""
    srv = make_server(site, port)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{srv.server_address[1]}"
    finally:
        srv.shutdown()
        srv.server_close()
