"""Image d'aperçu des liens partagés (Open Graph, 1200 x 630) : src/static/assets/og.png.

Page temporaire mise en forme avec _site/assets/app.css (polices et tokens du site), rendue par Chromium headless.
Relancer après un changement du logo, des polices ou des chiffres clés : python3 scripts/build.py && python3 scripts/og.py"""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
W, H = 1200, 630

# mise en page propre à l'image (hors site) ; couleurs, polices et graisses du design system
CSS = """
html,body{margin:0;width:1200px;height:630px;overflow:hidden;background:var(--bg)}
.og{box-sizing:border-box;display:grid;grid-template-columns:auto 1fr;align-items:center;gap:72px;height:100%;padding:0 88px;
  border-bottom:14px solid transparent;border-image:linear-gradient(90deg,oklch(.66 .22 0),oklch(.72 .19 60),oklch(.72 .17 140),
  oklch(.66 .17 240),oklch(.62 .2 300)) 1}
.og img{width:380px;height:380px}
.og h1{margin:0;font:var(--fw-black) 76px/var(--lh-tight) var(--disp);letter-spacing:var(--tr-display);color:var(--fg)}
.og p{margin:22px 0 0;font:var(--fw-medium) 34px/var(--lh-snug) var(--txt);color:var(--fg)}
.og p.fr{margin-top:8px;font-size:26px;color:var(--mut)}
.og .figs{display:flex;gap:36px;margin-top:44px;color:var(--mut);font:var(--fw-medium) 22px var(--txt)}
.og .figs b{display:block;color:var(--fg);font:var(--fw-black) 40px/var(--lh-none) var(--disp)}
"""


def main():
    st = json.loads((ROOT / "data" / "db.json").read_text(encoding="utf-8"))["stats"]
    figs = [(st["subgenres"], "styles"), (st["artists"], "artists"), (st["albums"], "albums"), (st["countries"], "countries")]
    html = f"""<!DOCTYPE html><html lang="en" data-theme="light"><head><meta charset="utf-8">
<link rel="stylesheet" href="app.css"><style>{CSS}</style></head><body>
<div class="og"><img src="logo.svg" alt="">
<div><h1>Musica Incognita</h1><p>Listen to what you don’t know yet.</p><p class="fr" lang="fr">Écoute ce que tu ne connais pas encore.</p>
<div class="figs">{''.join(f'<div><b>{n:,}</b>{label}</div>' for n, label in figs)}</div></div></div>
</body></html>"""
    site = ROOT / "_site" / "assets"
    if not (site / "app.css").exists():
        raise SystemExit("lancer d'abord python3 scripts/build.py (le rendu utilise _site/assets/app.css)")
    out = ROOT / "src" / "static" / "assets" / "og.png"
    tmp = site / "_og.html"
    tmp.write_text(html, encoding="utf-8")
    try:
        subprocess.run(["chromium", "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
                        "--virtual-time-budget=4000", f"--window-size={W},{H}", f"--screenshot={out}",
                        tmp.as_uri()], check=True, capture_output=True)
    finally:
        tmp.unlink()
    from PIL import Image
    Image.open(out).convert("RGB").save(out, optimize=True)  # pas de transparence : fichier plus léger
    print("src/static/assets/og.png", W, "x", H, "(relancer build.py pour le copier dans _site/)")


if __name__ == "__main__":
    main()
