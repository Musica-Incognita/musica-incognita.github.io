"""Point d'entrée : python3 scripts/make.py site | check | serve [port] [--open]

site  : construit _site/
check : construit, puis lance les tests unitaires et les tests d'interface (Playwright)
serve : construit et sert sur http://127.0.0.1:8001/classical/ ; si ../musica-incognita est construit, le site
        principal est servi à la racine, comme en ligne (liens entre les deux sites, réglages partagés)"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAIN = ROOT.parent / "musica-incognita" / "_site"
sys.path.insert(0, str(ROOT / "scripts"))


def run(*args):
    if code := subprocess.run([sys.executable, *args], cwd=ROOT).returncode:
        sys.exit(code)


def serve(args):
    from build import BASE
    from server import make_server
    run("scripts/build.py")
    port = next((a for a in args if a.isdigit()), "8001")
    main = (MAIN / "index.html").exists()
    try:
        srv = make_server({BASE: ROOT / "_site", **({"": MAIN} if main else {})}, port)
    except OSError as e:
        sys.exit(f"✗ port {port} indisponible ({e.strerror}) : préciser un autre port, ex. ./serve.sh 8090")
    url = f"http://127.0.0.1:{port}{BASE}/"
    print(f"Site local : {url}  (Ctrl+C pour arrêter)" + (f"\nSite principal : http://127.0.0.1:{port}/" if main else ""), flush=True)
    if "--open" in args:
        import webbrowser
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print()


def main():
    cmd, *args = sys.argv[1:] or [""]
    if cmd == "site":
        run("scripts/build.py")
    elif cmd == "check":
        run("scripts/build.py")
        run("-m", "unittest", "discover", "-s", "tests")
        run("-m", "unittest", "discover", "-s", "tests/navigateur")
    elif cmd == "serve":
        serve(args)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
