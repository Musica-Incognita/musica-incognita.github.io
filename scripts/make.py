"""Point d'entrée unique : enchaîne les scripts dans le bon ordre.

    python3 scripts/make.py site              # construit le site (_site/)
    python3 scripts/make.py check [--ref X]   # construit et vérifie (comparaison avec le dernier commit ou X)
    python3 scripts/make.py serve [port]      # construit et sert _site/ en local avec les vraies adresses (8000)
    python3 scripts/make.py images            # logo, icônes, images d'aperçu (après un changement de logo,
                                              # de couleurs, de polices ou de chiffres clés)
    python3 scripts/make.py data [étapes]     # classements puis MusicBrainz, puis le site (long, réseau)
    python3 scripts/make.py all               # data, images, check

Ordre des dépendances :
- canon.py écrit data/cache/canon.json, que enrich.py lit (périmètre des vérifications) : classements d'abord ;
- icons.py part du logo écrit par logo.py ;
- og.py rend ses images avec le site construit (_site/assets/app.css), qu'il faut reconstruire ensuite pour les y copier.

Chaque script reste utilisable seul. Les variables MB_SCOPE et MB_GAP gardent leur effet ;
make.py ne lance jamais MB_SCOPE=tout de lui-même. Le workflow GitHub appelle build.py et check.py directement."""
import functools
import http.server
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(script, *args):
    """Lance scripts/<script> ; arrêt à la première erreur."""
    print(f"→ {script} {' '.join(args)}".rstrip(), flush=True)
    t = time.time()
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / script), *args], cwd=ROOT)
    if r.returncode:
        sys.exit(f"✗ {script} a échoué (code {r.returncode})")
    print(f"  {script} : {time.time() - t:.1f} s", flush=True)


def site(*_):
    run("build.py")


def check(*args):
    run("check.py", *args)  # check.py reconstruit le site lui-même


def images(*_):
    for s in ("logo.py", "icons.py", "build.py", "og.py", "build.py"):
        run(s)


def data(*stages):
    scope = os.environ.get("MB_SCOPE") or "scènes de niche"
    print(f"Mise à jour des données : téléchargement des classements, puis requêtes MusicBrainz "
          f"(périmètre : {scope}). Long (limite de débit), relance incrémentale possible.", flush=True)
    run("canon.py")
    run("enrich.py", *stages)
    run("build.py")


def serve(port="8000", *_):
    run("build.py")
    site = ROOT / "_site"

    class Handler(http.server.SimpleHTTPRequestHandler):
        """Comme GitHub Pages : adresse inconnue -> _site/404.html (avec le code 404)."""
        def log_message(self, *a):
            pass

        def send_error(self, code, message=None, explain=None):
            if code != 404:
                return super().send_error(code, message, explain)
            body = (site / "404.html").read_bytes()
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

    handler = functools.partial(Handler, directory=str(site))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", int(port)), handler)
    print(f"Site local : http://127.0.0.1:{port}/  (Ctrl+C pour arrêter)", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print()


def all_(*_):
    data()
    images()
    check()


COMMANDS = {"site": site, "check": check, "serve": serve, "images": images, "data": data, "all": all_}


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(__doc__.split("\n\n")[1])
        sys.exit(f"commande attendue : {', '.join(COMMANDS)}")
    t = time.time()
    COMMANDS[sys.argv[1]](*sys.argv[2:])
    print(f"✓ {sys.argv[1]} : {time.time() - t:.1f} s")


if __name__ == "__main__":
    main()
