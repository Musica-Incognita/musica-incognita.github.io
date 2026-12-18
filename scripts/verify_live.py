#!/usr/bin/env python3
"""Checks that a commit of main is really online: GitHub Actions publication successful, then public site up to date.

Usage: python3 scripts/verify_live.py [commit]   (HEAD by default, already pushed to main; tags up to date locally)

1. waits for the end of this commit's publication (.github/workflows/pages.yml, gh command);
2. waits for the site to serve the right version (git describe) and commit (GitHub Pages cache: a few minutes);
3. opens the main pages in Chromium (Playwright): code 200, content shown, no JavaScript error, version
   number; an unknown address gives the 404 page; the API answers.
Code 0 if everything is fine, 1 otherwise. Changes nothing."""
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import build  # noqa: E402

PAGES = ["/", "/family/rock/", "/subgenre/british-invasion/", "/artist/the-beatles/", "/ranking/", "/map/", "/about/", "/api/",
         "/classical/", "/classical/work/wolfgang-amadeus-mozart-requiem-in-d-minor/", "/classical/composers/", "/classical/map/"]
MISSING = ["/unknown-address/", "/classical/unknown-address/"]  # 404 code, “not found” page of the right site
RUN_TRIES, LIVE_TRIES, PAUSE = 20, 40, 15  # attempts, seconds between two attempts


def run(*a):
    return subprocess.run(a, cwd=build.ROOT, capture_output=True, text=True, check=True).stdout.strip()


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": build.USER_AGENT, "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8")


def wait_run(repo, sha):
    """Waits for the GitHub Actions publication of the commit; stops if it fails."""
    for _ in range(RUN_TRIES):
        runs = json.loads(run("gh", "run", "list", "--repo", repo, "--workflow", "pages.yml", "--commit", sha,
                              "--json", "databaseId,url", "--limit", "1"))
        if runs:
            break
        time.sleep(PAUSE)
    else:
        sys.exit(f"✗ no publication found for {sha[:7]}: has the commit been pushed to main?")
    print(f"  publication: {runs[0]['url']}", flush=True)
    r = subprocess.run(["gh", "run", "watch", str(runs[0]["databaseId"]), "--repo", repo, "--exit-status", "--interval", "15"],
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"✗ publication failed: gh run view {runs[0]['databaseId']} --repo {repo} --log-failed")
    print("  publication successful", flush=True)


def wait_live(site, version, sha):
    """Waits for the database served to carry the right version and commit."""
    got = None
    for i in range(LIVE_TRIES):
        try:
            db = fetch(f"{site}/assets/db.js?verif={int(time.time())}")
            v, c = (re.search(rf'"{k}":"([^"]*)"', db) for k in ("version", "commit"))
            got = (v and v[1], c and c[1])
            if got[0] == version and got[1] and sha.startswith(got[1]):
                print(f"  online: version {version}, commit {got[1]}", flush=True)
                return
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            got = e
        if i < LIVE_TRIES - 1:
            time.sleep(PAUSE)
    sys.exit(f"✗ the site does not serve version {version} ({sha[:7]}): {got}")


def check_pages(site, version):
    from playwright.sync_api import Error, sync_playwright
    bad = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for path in PAGES + MISSING:
            page, errors = browser.new_page(), []
            page.on("pageerror", lambda e: errors.append(str(e)))
            want, status, shown = 404 if path in MISSING else 200, None, ""
            try:
                status = page.goto(site + path, wait_until="load", timeout=60000).status
                page.wait_for_selector("#main > *", timeout=15000)
                shown = (page.text_content("#setver") or "").strip()
            except Error as e:
                errors.append(str(e).splitlines()[0])
            ok = status == want and not errors and version in shown
            print(f"  {'✓' if ok else '✗'} {path}: code {status}, “{shown}” {errors or ''}", flush=True)
            bad += [] if ok else [path]
            page.close()
        browser.close()
    for path in ("/api/index.json", "/classical/api/index.json"):
        print(f"  ✓ {path}: {json.loads(fetch(site + path))['stats']}")
    if bad:
        sys.exit(f"✗ pages with errors: {', '.join(bad)}")


def main():
    sha = run("git", "rev-parse", (sys.argv[1] if len(sys.argv) > 1 else "HEAD") + "^{commit}")
    version = build.version_from_describe(run("git", "describe", "--tags", "--long", "--match", "v[0-9]*", sha))
    repo = re.search(r"[:/]([^/:]+/[^/]+?)(?:\.git)?$", run("git", "remote", "get-url", "origin"))[1]
    print(f"Version {version}, commit {sha[:7]}, repository {repo}", flush=True)
    wait_run(repo, sha)
    wait_live(build.SITE_URL, version, sha)
    check_pages(build.SITE_URL, version)
    print(f"✓ version {version} online at {build.SITE_URL}/")


if __name__ == "__main__":
    main()
