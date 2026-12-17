"""Images d'aperçu des liens partagés (Open Graph, 1200 x 630), dans src/static/assets/ :
- og.png : image générale (accueil, classement, à propos) ;
- og/<famille>.png : une par famille, à sa couleur (pages de la famille, de ses sous-genres et de ses artistes) ;
- og.png du site classique (classical/src/static/assets/) : une seule, sans chiffres.

Pages temporaires mises en forme avec le app.css du site (polices et tokens du site) et la feuille des couleurs de
famille que calcule src/main.js (lue dans la page rendue), puis rendues par Chromium headless. Relancer après un
changement du logo, des polices, des couleurs ou des chiffres clés : python3 scripts/build.py && python3 scripts/og.py,
puis build.py de nouveau pour les copier dans _site/."""
import json
import re
from pathlib import Path

import chrome
from common import CLASSICAL, ROOT, SITE
from server import served

W, H = 1200, 630

# mise en page propre à l'image (hors site) ; couleurs, polices et graisses du design system
CSS = """
html,body{margin:0;width:1200px;height:630px;overflow:hidden;background:var(--bg)}
.og{box-sizing:border-box;display:grid;grid-template-columns:auto 1fr;align-items:center;gap:72px;height:100%;padding:0 88px;
  border-bottom:14px solid transparent;border-image:linear-gradient(90deg,oklch(.66 .22 0),oklch(.72 .19 60),oklch(.72 .17 140),
  oklch(.66 .17 240),oklch(.62 .2 300)) 1}
.og img{width:380px;height:380px}
.og h1{margin:0;font:var(--fw-bold) 76px/var(--lh-tight) var(--disp);letter-spacing:var(--tr-display);color:var(--fg)}
.og p{margin:22px 0 0;font:var(--fw-regular) 34px/var(--lh-snug) var(--txt);color:var(--fg)}
.og p.fr{margin-top:8px;font-size:26px;color:var(--mut)}
.og .figs{display:flex;gap:36px;margin-top:44px;color:var(--mut);font:var(--fw-regular) 22px var(--txt)}
.og .figs b{display:block;color:var(--fg);font:var(--fw-bold) 40px/var(--lh-none) var(--disp)}
/* image de famille : fond teinté, nom à la couleur de la famille, filet à l'aplat de la famille */
.og.fam{background:var(--f-2);border-image:none;border-bottom-color:var(--fs)}
.og.fam .kicker{font:var(--fw-semibold) 28px var(--disp);color:var(--fg)}
/* nom du site en police du logo (Righteous) */
.og:not(.fam) h1,.og.fam .kicker{font-family:var(--brand-font);font-weight:var(--fw-regular);letter-spacing:normal}
.og.fam h1{margin-top:10px;color:var(--fc);font-size:72px}
.og.fam .subs{margin-top:22px;font:var(--fw-regular) 24px/var(--lh-body) var(--txt);color:var(--mut);
  display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
/* site classique : étiquette manuscrite sous le nom, comme dans son en-tête */
.classical .og{justify-content:center;grid-template-columns:auto auto;gap:56px;background:var(--g-1);border-image:none;border-bottom-color:var(--solid)}
.classical .og img{width:330px;height:330px}
.classical .og h1{font-size:104px;line-height:1}
.classical .og i{display:block;margin-top:6px;font:var(--fw-regular) 112px/1 var(--script);color:var(--link)}
"""


def shoot(html, out, base, site=""):
    """Rend une page en PNG opaque optimisé. La page est écrite dans _site/assets/ (chemins de app.css et logo.svg ; site classique :
    site="/classical") et
    ouverte sur le site servi en http (base : scripts/server.py), comme le site lui-même, jamais en file://."""
    from PIL import Image
    tmp = SITE / site.strip("/") / "assets" / "_og.html"
    tmp.write_text(html, encoding="utf-8")
    try:
        chrome.run("--virtual-time-budget=4000", f"--window-size={W},{H}", f"--screenshot={out}",
                   f"{base}{site}/assets/{tmp.name}", check=True, capture_output=True)
    finally:
        tmp.unlink()
    Image.open(out).convert("RGB").save(out, optimize=True)  # pas de transparence : fichier plus léger


def page(body, extra_css="", cls=""):
    return f"""<!DOCTYPE html><html lang="en" class="{cls}" data-theme="light"><head><meta charset="utf-8">
<link rel="stylesheet" href="app.css"><style>{CSS}{extra_css}</style></head><body>
{body}
</body></html>"""


def fam_colors(base):
    """Feuille <style id="fam-colors"> générée par src/main.js, lue dans la page d'accueil rendue (site servi en local)."""
    dom = chrome.run("--virtual-time-budget=4000", "--dump-dom", base + "/", capture_output=True, text=True).stdout
    m = re.search(r'<style id="fam-colors">(.*?)</style>', dom, re.S)
    if not m:
        raise SystemExit("couleurs de famille introuvables dans la page rendue")
    return m.group(1)


def figures(db):
    """Chiffres dessinés dans les images d'aperçu ; og.py les enregistre (data/og-figures.json), check.py vérifie qu'ils sont à jour."""
    st, S = db["stats"], {s["id"]: s for s in db["subgenres"]}
    return {"site": {k: st[k] for k in ("subgenres", "artists", "albums", "countries")},
            "families": {f["id"]: {"subs": f["subs"], "artists": len({x for i in f["subs"] for x in S[i]["artists"]})}
                         for f in db["families"]}}


def main():
    if not (SITE / "assets" / "app.css").exists():
        raise SystemExit("lancer d'abord python3 scripts/build.py (le rendu utilise _site/assets/app.css)")
    with served(SITE) as base:
        draw(base)


def draw(base):
    """Images générale et de famille, rendues sur le site servi à l'adresse base."""
    out = ROOT / "src" / "static" / "assets"
    db = json.loads((ROOT / "data" / "db.json").read_text(encoding="utf-8"))
    st = db["stats"]
    figs = [(st["subgenres"], "styles"), (st["artists"], "artists"), (st["albums"], "albums"), (st["countries"], "countries")]
    shoot(page(f"""<div class="og"><img src="logo.svg" alt="">
<div><h1>Musica Incognita</h1><p>Listen to what you don’t know yet.</p><p class="fr" lang="fr">Écoute ce que tu ne connais pas encore.</p>
<div class="figs">{''.join(f'<div><b>{n:,}</b>{label}</div>' for n, label in figs)}</div></div></div>"""), out / "og.png", base)
    print("src/static/assets/og.png")
    shoot(page("""<div class="og"><img src="logo.svg" alt=""><div><h1>Musica<br>Incognita</h1><i>Classical</i></div></div>""", cls="classical"),
          CLASSICAL / "src" / "static" / "assets" / "og.png", base, "/classical")
    print("classical/src/static/assets/og.png")
    colors, en = fam_colors(base), db["i18n"]["en"]  # images en anglais (langue par défaut du site)
    S = {s["id"]: s for s in db["subgenres"]}
    (out / "og").mkdir(exist_ok=True)
    for f in db["families"]:
        name = en["families"].get(f["id"], f["name"])
        subs = " · ".join(en["subgenres"].get(i, [S[i]["name"]])[0] for i in f["subs"])
        n_art = len({x for i in f["subs"] for x in S[i]["artists"]})
        shoot(page(f"""<div class="og fam" data-fam="{f['id']}"><img src="logo.svg" alt="">
<div><div class="kicker">Musica Incognita</div><h1>{name}</h1>
<p>{len(f['subs'])} styles · {n_art:,} artists</p><p class="subs">{subs}</p></div></div>""", colors), out / "og" / f"{f['id']}.png", base)
    (ROOT / "data" / "og-figures.json").write_text(json.dumps(figures(db), ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    print(f"src/static/assets/og/ : {len(db['families'])} images de famille (relancer build.py pour les copier dans _site/)")


if __name__ == "__main__":
    main()
