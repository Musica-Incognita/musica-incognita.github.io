"""Icônes du site (dans src/static/, copiées dans le site par build.py), toutes tirées de assets/logo.svg (lancer scripts/logo.py avant si le logo change).

- assets/logo-32.png, logo-192.png, logo-512.png : fond transparent (onglet, manifeste, avatar GitHub) ;
- apple-touch-icon.png (racine, 180 px) : fond opaque, pour l'écran d'accueil iOS, qui gère mal la transparence et
  cherche aussi ce fichier à la racine ;
- assets/icon-maskable-512.png : fond opaque, disque dans la zone sûre (80 %), pour Android (manifeste, « maskable ») ;
- favicon.ico (racine, 16/32/48 px) : pour les navigateurs et outils qui le demandent sans lire la page.

Rendu du SVG par Chromium headless (fond transparent), réductions par Pillow : python3 scripts/icons.py"""
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "src" / "static"
BG = (18, 18, 20, 255)  # #121214 : fond du thème sombre (--bg), sur lequel le liseré du disque a été réglé
N = 1024


def render():
    with tempfile.TemporaryDirectory() as d:
        page, png = Path(d) / "logo.html", Path(d) / "logo.png"
        page.write_text(f'<html><body style="margin:0;background:transparent"><img src="{(STATIC / "assets" / "logo.svg").as_uri()}" '
                        f'width="{N}" height="{N}" style="display:block"></body></html>', encoding="utf-8")
        subprocess.run(["chromium", "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
                        "--default-background-color=00000000", f"--window-size={N},{N}", f"--screenshot={png}",
                        "--allow-file-access-from-files", page.as_uri()], check=True, capture_output=True)
        return Image.open(png).convert("RGBA")


def on_bg(logo, size, scale):
    """Logo centré sur fond opaque, à scale (fraction du côté)."""
    im = Image.new("RGBA", (N, N), BG)
    s = round(N * scale)
    im.alpha_composite(logo.resize((s, s), Image.LANCZOS), ((N - s) // 2, (N - s) // 2))
    return im.resize((size, size), Image.LANCZOS).convert("RGB")


def main():
    logo = render()
    assert logo.getpixel((0, 0))[3] == 0 and logo.getpixel((N // 2, N // 2))[3] == 255, "rendu du logo inattendu"
    for s in (32, 192, 512):
        logo.resize((s, s), Image.LANCZOS).save(STATIC / "assets" / f"logo-{s}.png", optimize=True)
    on_bg(logo, 180, 0.86).save(STATIC / "apple-touch-icon.png", optimize=True)
    on_bg(logo, 512, 0.72).save(STATIC / "assets" / "icon-maskable-512.png", optimize=True)
    logo.resize((48, 48), Image.LANCZOS).save(STATIC / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
    print("src/static/ : assets/logo-32/192/512.png, apple-touch-icon.png, assets/icon-maskable-512.png, favicon.ico")


if __name__ == "__main__":
    main()
