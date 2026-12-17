"""Icônes (onglet, écran d'accueil) et image d'aperçu des liens partagés, tirées du logo et des polices du site : python3 scripts/images.py
À relancer si le logo, les polices ou les textes de l'aperçu changent (aucun chiffre dessiné : rien à refaire quand la base grandit). Demande Playwright."""
from pathlib import Path

from playwright.sync_api import sync_playwright

A = Path(__file__).resolve().parent.parent / "src/static/assets"
PAGE = """<style>@font-face{font-family:R;src:url(../../../../src/static/assets/fonts/righteous-logo.woff2)}@font-face{font-family:P;src:url(fonts/pinyon-script.woff2)}@font-face{font-family:A;font-weight:100 900;src:url(../../../../src/static/assets/fonts/archivo-latin.woff2)}
*{margin:0;box-sizing:border-box}body{display:grid;place-items:center;height:100vh;background:%s}</style>%s"""
OG = """<style>main{display:flex;gap:56px;align-items:center;color:#2d1812}img{width:330px}h1{font:400 104px/1 R}i{display:block;margin-top:6px;font:400 112px/1 P;color:#5d1119}p{margin-top:26px;font:700 31px/1.3 A}</style><main><img src="logo.svg"><div><h1>Musica<br>Incognita</h1><i>Classical</i></div></main>"""


def main():
    with sync_playwright() as p:
        b = p.chromium.launch()
        tmp = A / "_tmp.html"  # à côté du logo, le temps de la capture ; polices du site principal, sauf Pinyon Script
        try:
            def shot(name, w, h, bg, body):
                tmp.write_text(PAGE % (bg, body), "utf-8")
                g = b.new_page(viewport={"width": w, "height": h})
                g.goto(tmp.as_uri())
                g.evaluate("document.fonts.ready")
                g.screenshot(path=A / name, omit_background=bg == "transparent")
                g.close()
            for n in (32, 192, 512):
                shot(f"logo-{n}.png", n, n, "transparent", f'<img src="logo.svg" width="{n}" height="{n}">')
            shot("../apple-touch-icon.png", 180, 180, "#fffdf8", '<img src="logo.svg" width="155">')  # fond opaque : iOS
            shot("icon-maskable-512.png", 512, 512, "#fffdf8", '<img src="logo.svg" width="368">')  # disque dans la zone sûre : Android
            shot("og.png", 1200, 630, "#f8f1e4", OG)
        finally:
            tmp.unlink(missing_ok=True)
            b.close()
    print("src/static/ : apple-touch-icon.png ; assets/ : logo-32/192/512.png, icon-maskable-512.png, og.png")


if __name__ == "__main__":
    main()
