"""Point d'entrée unique : enchaîne les scripts dans le bon ordre.

    python3 scripts/make.py site              # construit les deux sites (_site/, _site/classical/)
    python3 scripts/make.py check [--ref X]   # construit et vérifie (comparaison avec le dernier commit ou X)
    python3 scripts/make.py serve [port]      # construit et sert _site/ en local comme GitHub Pages (8000)
                                              # (--open : ouvre le navigateur ; ./serve.sh, serve.bat)
    python3 scripts/make.py images            # logo, icônes, images d'aperçu des deux sites (après un changement de logo,
                                              # de couleurs, de polices ou de chiffres clés)
    python3 scripts/make.py screenshots       # captures de la documentation (à chaque version majeure ou mineure)
    python3 scripts/make.py data [étapes]     # classements puis MusicBrainz, puis le site (long, réseau)
    python3 scripts/make.py all               # data, images, check

Ordre des dépendances :
- charts.py écrit data/cache/charts.json, que build.py rattache aux fiches ; enrich.py lit ces rattachements dans
  data/db.json (périmètre des vérifications) : classements, construction, MusicBrainz, puis construction finale ;
- icons.py part du logo écrit par logo.py ;
- og.py rend ses images avec le site construit (_site/assets/app.css), qu'il faut reconstruire ensuite pour les y copier.

Site classique : ses outils réseau, lancés seuls et à la demande, sont classical_awards.py, classical_recordings.py et classical_wikipedia.py.

Chaque script reste utilisable seul. Les variables MB_SCOPE et MB_GAP gardent leur effet ;
make.py ne lance jamais MB_SCOPE=tout de lui-même. Le workflow GitHub appelle build.py et check.py directement."""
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


def screenshots(*_):
    run("build.py")
    run("screenshots.py")


def data(*stages):
    scope = os.environ.get("MB_SCOPE") or "scènes de niche"
    print(f"Mise à jour des données : téléchargement des classements, puis requêtes MusicBrainz et Wikidata "
          f"(périmètre : {scope}). Long (limite de débit), relance incrémentale possible.", flush=True)
    run("charts.py")
    run("build.py")  # rattachements des classements, lus par enrich.py
    run("enrich.py", *stages)
    run("build.py")


def serve(*args):
    """Construit le site et le sert comme GitHub Pages (scripts/server.py) : vraies adresses, 404.html.
    Arguments : un numéro de port (8000 par défaut) ; --open ouvre le navigateur (serve.sh, serve.bat)."""
    port = next((a for a in args if not a.startswith("-")), "8000")
    run("build.py")
    sys.path.insert(0, str(ROOT / "scripts"))
    from server import make_server
    try:
        srv = make_server(ROOT / "_site", port)
    except OSError as e:
        sys.exit(f"✗ port {port} indisponible ({e.strerror}) : préciser un autre port, ex. serve 8080")
    url = f"http://127.0.0.1:{port}/"
    print(f"Site local : {url}  (Ctrl+C pour arrêter)\nSite classique : {url}classical/", flush=True)
    if "--open" in args:
        import webbrowser
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print()


def all_(*_):
    data()
    images()
    check()


COMMANDS = {"site": site, "check": check, "serve": serve, "images": images, "screenshots": screenshots, "data": data, "all": all_}


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(__doc__.split("\n\n")[1])
        sys.exit(f"commande attendue : {', '.join(COMMANDS)}")
    t = time.time()
    COMMANDS[sys.argv[1]](*sys.argv[2:])
    print(f"✓ {sys.argv[1]} : {time.time() - t:.1f} s")


if __name__ == "__main__":
    main()
