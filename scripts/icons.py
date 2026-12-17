"""Icônes des deux sites (dans src/static/ et classical/src/static/, copiées par build.py), toutes tirées de leur assets/logo.svg (lancer
scripts/logo.py avant si le logo du site principal change).

- assets/logo-32.png, logo-192.png, logo-512.png : fond transparent (onglet, manifeste, avatar GitHub) ;
- apple-touch-icon.png (racine, 180 px) : fond opaque, pour l'écran d'accueil iOS, qui gère mal la transparence et
  cherche aussi ce fichier à la racine ;
- assets/icon-maskable-512.png : fond opaque, disque dans la zone sûre (80 %), pour Android (manifeste, « maskable ») ;
- favicon.ico (racine, 16/32/48 px, site principal) : pour les navigateurs et outils qui le demandent sans lire la page.

Rendu du SVG par Chromium headless (fond transparent), réductions par Pillow : python3 scripts/icons.py"""
import tempfile
from pathlib import Path

from PIL import Image

import chrome
from common import CLASSICAL, ROOT

# dossier, fond opaque : #121214, fond du thème sombre (--bg), sur lequel le liseré du disque a été réglé ; #fffdf8, crème du site classique
SITES = [(ROOT / "src" / "static", (18, 18, 20, 255)), (CLASSICAL / "src" / "static", (255, 253, 248, 255))]
N = 1024


def render(static):
    with tempfile.TemporaryDirectory() as d:
        page, png = Path(d) / "logo.html", Path(d) / "logo.png"
        page.write_text(f'<html><body style="margin:0;background:transparent"><img src="{(static / "assets" / "logo.svg").as_uri()}" '
                        f'width="{N}" height="{N}" style="display:block"></body></html>', encoding="utf-8")
        chrome.run("--default-background-color=00000000", f"--window-size={N},{N}", f"--screenshot={png}",
                   "--allow-file-access-from-files", page.as_uri(), check=True, capture_output=True)
        return Image.open(png).convert("RGBA")


def on_bg(logo, size, scale, bg):
    """Logo centré sur fond opaque, à scale (fraction du côté)."""
    im = Image.new("RGBA", (N, N), bg)
    s = round(N * scale)
    im.alpha_composite(logo.resize((s, s), Image.LANCZOS), ((N - s) // 2, (N - s) // 2))
    return im.resize((size, size), Image.LANCZOS).convert("RGB")


def main():
    for static, bg in SITES:
        logo = render(static)
        assert logo.getpixel((0, 0))[3] == 0 and logo.getpixel((N // 2, N // 2))[3] == 255, "rendu du logo inattendu"
        for s in (32, 192, 512):
            logo.resize((s, s), Image.LANCZOS).save(static / "assets" / f"logo-{s}.png", optimize=True)
        on_bg(logo, 180, 0.86, bg).save(static / "apple-touch-icon.png", optimize=True)
        on_bg(logo, 512, 0.72, bg).save(static / "assets" / "icon-maskable-512.png", optimize=True)
        if static == SITES[0][0]:
            logo.resize((48, 48), Image.LANCZOS).save(static / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
        print(f"{static.relative_to(ROOT)}/ : assets/logo-32/192/512.png, apple-touch-icon.png, assets/icon-maskable-512.png")
    print("src/static/favicon.ico")


if __name__ == "__main__":
    main()
