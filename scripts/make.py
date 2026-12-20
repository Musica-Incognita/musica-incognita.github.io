"""Single entry point: runs the scripts in the right order.

    python3 scripts/make.py site              # builds both sites (_site/, _site/classical/)
    python3 scripts/make.py check [--ref X]   # builds and checks (comparison with the last commit or X)
    python3 scripts/make.py serve [port]      # builds and serves _site/ locally like GitHub Pages (8000)
                                              # (--open: opens the browser; ./serve.sh, serve.bat)
    python3 scripts/make.py images            # logo, icons, preview images of both sites (after a change of logo,
                                              # colours, fonts or key figures)
    python3 scripts/make.py screenshots       # screenshots of the documentation (at each major or minor version)
    python3 scripts/make.py data [stages]     # rankings then MusicBrainz, then the site (long, network)
    python3 scripts/make.py all               # data, images, check

Order of the dependencies:
- charts.py writes data/cache/charts.json, which build.py matches with the artists' pages; enrich.py reads these matches in
  data/db.json (scope of the checks): rankings, build, MusicBrainz, then final build;
- icons.py starts from the logo written by logo.py;
- og.py renders its images with the built site (_site/assets/app.css), which must be rebuilt afterwards to copy them into it.

Classical site: its network tools, run on their own and on demand, are classical_awards.py, classical_recordings.py and classical_wikipedia.py.

Each script can still be used on its own. The variables MB_SCOPE and MB_GAP keep their effect;
make.py never uses MB_SCOPE=all by itself. The GitHub workflow calls build.py and check.py directly."""
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(script, *args):
    """Runs scripts/<script>; stops at the first error."""
    print(f"→ {script} {' '.join(args)}".rstrip(), flush=True)
    t = time.time()
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / script), *args], cwd=ROOT)
    if r.returncode:
        sys.exit(f"✗ {script} failed (code {r.returncode})")
    print(f"  {script}: {time.time() - t:.1f} s", flush=True)


def site(*_):
    run("build.py")


def check(*args):
    run("check.py", *args)  # check.py rebuilds the site itself


def images(*_):
    for s in ("logo.py", "icons.py", "build.py", "og.py", "build.py"):
        run(s)


def screenshots(*_):
    run("build.py")
    run("screenshots.py")


def data(*stages):
    scope = os.environ.get("MB_SCOPE") or "niche scenes"
    print(f"Updating the data: download of the rankings, then MusicBrainz and Wikidata requests "
          f"(scope: {scope}). Long (rate limit), can be resumed where it stopped.", flush=True)
    run("charts.py")
    run("build.py")  # matches of the rankings, read by enrich.py
    run("enrich.py", *stages)
    run("build.py")


def serve(*args):
    """Builds the site and serves it like GitHub Pages (scripts/server.py): real addresses, 404.html.
    Arguments: a port number (8000 by default); --open opens the browser (serve.sh, serve.bat)."""
    port = next((a for a in args if not a.startswith("-")), "8000")
    run("build.py")
    sys.path.insert(0, str(ROOT / "scripts"))
    from server import make_server
    try:
        srv = make_server(ROOT / "_site", port)
    except OSError as e:
        sys.exit(f"✗ port {port} not available ({e.strerror}): give another port, e.g. serve 8080")
    url = f"http://127.0.0.1:{port}/"
    print(f"Local site: {url}  (Ctrl+C to stop)\nClassical site: {url}classical/", flush=True)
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
        sys.exit(f"expected command: {', '.join(COMMANDS)}")
    t = time.time()
    COMMANDS[sys.argv[1]](*sys.argv[2:])
    print(f"✓ {sys.argv[1]}: {time.time() - t:.1f} s")


if __name__ == "__main__":
    main()
