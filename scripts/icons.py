"""Icons of both sites (in src/static/ and src/static/classical/, copied by build.py), all made from their assets/logo.svg (run
scripts/logo.py first if the logo of the main site changes).

- assets/logo-32.png, logo-192.png, logo-512.png: transparent background (tab, manifest, GitHub avatar);
- apple-touch-icon.png (root, 180 px): opaque background, for the iOS home screen, which handles transparency badly and
  also looks for this file at the root;
- assets/icon-maskable-512.png: opaque background, disc within the safe area (80%), for Android (manifest, “maskable”);
- favicon.ico (root, 16/32/48 px, main site): for the browsers and tools that ask for it without reading the page.

SVG rendered by headless Chromium (transparent background), reductions by Pillow: python3 scripts/icons.py"""
import tempfile
from pathlib import Path

from PIL import Image

import chrome
from common import ROOT

# folder, opaque background: #121214, background of the dark theme (--bg), on which the edge of the disc was adjusted; #fffdf8, cream of the classical site
SITES = [(ROOT / "src" / "static", (18, 18, 20, 255)), (ROOT / "src" / "static" / "classical", (255, 253, 248, 255))]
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
    """Logo centred on an opaque background, at scale (fraction of the side)."""
    im = Image.new("RGBA", (N, N), bg)
    s = round(N * scale)
    im.alpha_composite(logo.resize((s, s), Image.LANCZOS), ((N - s) // 2, (N - s) // 2))
    return im.resize((size, size), Image.LANCZOS).convert("RGB")


def main():
    for static, bg in SITES:
        logo = render(static)
        assert logo.getpixel((0, 0))[3] == 0 and logo.getpixel((N // 2, N // 2))[3] == 255, "unexpected rendering of the logo"
        for s in (32, 192, 512):
            logo.resize((s, s), Image.LANCZOS).save(static / "assets" / f"logo-{s}.png", optimize=True)
        on_bg(logo, 180, 0.86, bg).save(static / "apple-touch-icon.png", optimize=True)
        on_bg(logo, 512, 0.72, bg).save(static / "assets" / "icon-maskable-512.png", optimize=True)
        if static == SITES[0][0]:
            logo.resize((48, 48), Image.LANCZOS).save(static / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
        print(f"{static.relative_to(ROOT)}/: assets/logo-32/192/512.png, apple-touch-icon.png, assets/icon-maskable-512.png")
    print("src/static/favicon.ico")


if __name__ == "__main__":
    main()
