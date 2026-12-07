"""Logo de Musica Incognita : un disque vinyle dont l'étiquette est une roue chromatique (couleurs de l'ancien
point coloré du titre). Écrit assets/logo.svg ; l'avatar PNG se fait avec Chromium (voir README)."""
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COLORS = ["#ff4d6d", "#ffb020", "#2ec27e", "#2b8cf0", "#9b5cf6", "#ff4d6d"]  # couleurs de la roue
C, R = 256, 252          # centre et rayon du disque (viewBox 512)
LABEL, HOLE = 128, 13    # rayon de l'étiquette (roue chromatique) et du trou central
STEPS = 120              # secteurs de la roue : assez pour un dégradé continu


def rgb(h):
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


def mix(t):
    t *= len(COLORS) - 1
    i = min(int(t), len(COLORS) - 2)
    a, b, f = rgb(COLORS[i]), rgb(COLORS[i + 1]), t - i
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * f) for x, y in zip(a, b))


def pt(r, ang):
    a = math.radians(ang - 90)
    return f"{C + r * math.cos(a):.2f},{C + r * math.sin(a):.2f}"


wedges = []
for k in range(STEPS):
    a0, a1 = 360 * k / STEPS, 360 * (k + 1) / STEPS + 0.6  # léger recouvrement : pas de joint visible
    wedges.append(f'<path d="M{C},{C}L{pt(LABEL, a0)}A{LABEL},{LABEL} 0 0 1 {pt(LABEL, a1)}Z" fill="{mix(k / STEPS)}" stroke="{mix(k / STEPS)}" stroke-width="1"/>')

grooves = "".join(f'<circle cx="{C}" cy="{C}" r="{r}" fill="none" stroke="#fff" stroke-opacity="{0.05 + 0.04 * (i % 3 == 0):.2f}" stroke-width="1.6"/>'
                  for i, r in enumerate(range(LABEL + 18, R - 10, 9)))
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
<title>Musica Incognita</title>
<defs>
<radialGradient id="vinyl" cx="50%" cy="50%" r="50%"><stop offset="0.45" stop-color="#26262b"/><stop offset="1" stop-color="#0d0d10"/></radialGradient>
<filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="16"/></filter>
<clipPath id="disc"><circle cx="{C}" cy="{C}" r="{R}"/></clipPath>
</defs>
<circle cx="{C}" cy="{C}" r="{R}" fill="url(#vinyl)"/>
{grooves}
<g clip-path="url(#disc)"><path d="M{C},{C}L{pt(R + 30, 305)}A{R + 30},{R + 30} 0 0 1 {pt(R + 30, 335)}Z" fill="#fff" fill-opacity="0.16" filter="url(#soft)"/><path d="M{C},{C}L{pt(R + 30, 125)}A{R + 30},{R + 30} 0 0 1 {pt(R + 30, 155)}Z" fill="#fff" fill-opacity="0.10" filter="url(#soft)"/></g>
<circle cx="{C}" cy="{C}" r="{R - 1.5}" fill="none" stroke="#fff" stroke-opacity="0.14" stroke-width="3"/>
<g>{"".join(wedges)}</g>
<circle cx="{C}" cy="{C}" r="{LABEL}" fill="none" stroke="#0d0d10" stroke-opacity="0.35" stroke-width="3"/>
<circle cx="{C}" cy="{C}" r="{HOLE}" fill="#0d0d10"/>
</svg>
'''
(ROOT / "assets" / "logo.svg").write_text(svg, encoding="utf-8")
# variante pour le thème sombre : disque plus clair et liseré plus marqué, pour se détacher d'un fond presque noir
dark = (svg.replace('stop-color="#26262b"', 'stop-color="#4a4a53"').replace('stop-color="#0d0d10"/></radialGradient>', 'stop-color="#2c2c33"/></radialGradient>')
        .replace('stroke="#fff" stroke-opacity="0.14" stroke-width="3"', 'stroke="#fff" stroke-opacity="0.32" stroke-width="4"'))
assert dark != svg
(ROOT / "assets" / "logo-dark.svg").write_text(dark, encoding="utf-8")
print("assets/logo.svg, assets/logo-dark.svg", len(svg), "octets")
