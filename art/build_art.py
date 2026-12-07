#!/usr/bin/env python3
"""Editable source for all Voice Mode Skill theatre artwork.

Run:  python3 art/build_art.py
Writes docs/assets/curtain.svg, curtain-right.svg, valance.svg, audience.svg and favicon.svg.
The site and the social card (art/social-card.html) both use these files,
so change the drawing here and rebuild rather than editing the SVGs.
No dependencies beyond the Python standard library.
"""
from pathlib import Path
import random

OUT = Path(__file__).resolve().parent.parent / "docs" / "assets"

# Shared palette (mirrors the CSS custom properties in docs/styles.css).
VELVET = "#9c1422"
VELVET_DEEP = "#3b060d"
VELVET_LIGHT = "#e2545c"
GILT = "#e0b25a"
GILT_DEEP = "#8a5a17"
HOUSE = "#140607"


def f(n):
    return f"{n:.1f}"


# --------------------------------------------------------------- curtain
def curtain_svg():
    """Left-hand curtain, swept to a tie-back. Mirror it in CSS for the right."""
    W, H, TIE = 400, 1000, 580
    N = 10

    def boundary(t):
        """Points for the fold line at fraction t (0 = wall side, 1 = stage side)."""
        top = W * t
        mid = 14 + 118 * (t ** 1.15)
        bot = 6 + 176 * (t ** 0.9)
        return top, mid, bot

    def down(t):
        top, mid, bot = boundary(t)
        return (
            f"M{f(top)},0 "
            f"C{f(top)},{f(TIE * 0.52)} {f(mid + (top - mid) * 0.42)},{f(TIE * 0.84)} {f(mid)},{TIE} "
            f"C{f(mid)},{f(TIE + 90)} {f(bot)},{f(TIE + 230)} {f(bot)},{H}"
        )

    def up(t):
        top, mid, bot = boundary(t)
        return (
            f"L{f(bot)},{H} "
            f"C{f(bot)},{f(TIE + 230)} {f(mid)},{f(TIE + 90)} {f(mid)},{TIE} "
            f"C{f(mid + (top - mid) * 0.42)},{f(TIE * 0.84)} {f(top)},{f(TIE * 0.52)} {f(top)},0"
        )

    outline = f"M0,0 L0,{H} {up(1.0)} Z"
    shadows = "".join(
        f'<path d="{down(i / N)}"/>' for i in range(1, N)
    )
    lights = "".join(
        f'<path d="{down((i + 0.5) / N)}"/>' for i in range(0, N)
    )
    top, mid, bot = boundary(1.0)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="none">
<defs>
  <clipPath id="c"><path d="{outline}"/></clipPath>
  <filter id="soft" x="-20%" y="-5%" width="140%" height="110%"><feGaussianBlur stdDeviation="6"/></filter>
  <filter id="softer" x="-20%" y="-5%" width="140%" height="110%"><feGaussianBlur stdDeviation="9"/></filter>
  <linearGradient id="fall" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#000" stop-opacity=".55"/>
    <stop offset=".22" stop-color="#000" stop-opacity=".05"/>
    <stop offset=".7" stop-color="#000" stop-opacity=".1"/>
    <stop offset="1" stop-color="#000" stop-opacity=".6"/>
  </linearGradient>
  <linearGradient id="wall" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#000" stop-opacity=".6"/>
    <stop offset=".45" stop-color="#000" stop-opacity="0"/>
  </linearGradient>
  <linearGradient id="rope" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#f6dc97"/>
    <stop offset=".5" stop-color="{GILT}"/>
    <stop offset="1" stop-color="{GILT_DEEP}"/>
  </linearGradient>
</defs>
<g clip-path="url(#c)">
  <rect width="{W}" height="{H}" fill="{VELVET}"/>
  <g fill="none" stroke="{VELVET_DEEP}" stroke-width="20" opacity=".9" filter="url(#soft)">{shadows}</g>
  <g fill="none" stroke="{VELVET_LIGHT}" stroke-width="9" opacity=".5" filter="url(#softer)">{lights}</g>
  <rect width="{W}" height="{H}" fill="url(#fall)"/>
  <rect width="{W}" height="{H}" fill="url(#wall)"/>
  <path d="{down(1.0)}" fill="none" stroke="{GILT}" stroke-width="5" opacity=".75"/>
</g>
<!-- tie-back rope and tassel -->
<path d="M-4,{TIE - 30} C40,{TIE - 4} 96,{TIE + 4} {f(mid + 10)},{TIE - 20} L{f(mid + 10)},{TIE + 6} C96,{TIE + 32} 40,{TIE + 24} -4,{TIE - 2} Z" fill="url(#rope)"/>
<path d="M-4,{TIE - 30} C40,{TIE - 4} 96,{TIE + 4} {f(mid + 10)},{TIE - 20}" fill="none" stroke="#fff3c9" stroke-width="2" opacity=".6"/>
<g transform="translate({f(mid - 6)},{TIE + 4})">
  <circle r="11" cy="8" fill="url(#rope)"/>
  <path d="M-10,16 L-14,74 L14,74 L10,16 Z" fill="url(#rope)"/>
  <path d="M-8,26 L-10,74 M-3,26 L-4,74 M3,26 L4,74 M8,26 L10,74" stroke="{GILT_DEEP}" stroke-width="1.6" fill="none"/>
</g>
</svg>
"""


# --------------------------------------------------------------- valance
def valance_svg():
    """One swag of the top valance. Tiles horizontally."""
    W, H = 320, 170
    pleats = "".join(
        f'<rect x="{x}" y="0" width="12" height="62" fill="{VELVET_DEEP}" opacity=".75"/>'
        f'<rect x="{x + 18}" y="0" width="8" height="62" fill="{VELVET_LIGHT}" opacity=".28"/>'
        for x in range(4, W, 40)
    )
    swag = f"M0,50 C60,{H - 22} {W - 60},{H - 22} {W},50"
    folds = "".join(
        f'<path d="M0,{50 - k * 9} C70,{H - 34 - k * 26} {W - 70},{H - 34 - k * 26} {W},{50 - k * 9}"/>'
        for k in range(1, 4)
    )
    tassel = (
        '<g transform="translate({x},48)">'
        '<circle r="9" cy="6" fill="url(#g)"/>'
        '<path d="M-8,12 L-12,62 L12,62 L8,12 Z" fill="url(#g)"/>'
        f'<path d="M-5,20 L-7,62 M0,20 L0,62 M5,20 L7,62" stroke="{GILT_DEEP}" stroke-width="1.5"/>'
        "</g>"
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
<defs>
  <linearGradient id="g" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#f6dc97"/><stop offset=".5" stop-color="{GILT}"/><stop offset="1" stop-color="{GILT_DEEP}"/>
  </linearGradient>
  <linearGradient id="shade" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#000" stop-opacity=".6"/><stop offset=".5" stop-color="#000" stop-opacity=".12"/><stop offset="1" stop-color="#000" stop-opacity=".3"/>
  </linearGradient>
  <filter id="b"><feGaussianBlur stdDeviation="3.5"/></filter>
  <clipPath id="s"><path d="M0,0 L0,50 C60,{H - 22} {W - 60},{H - 22} {W},50 L{W},0 Z"/></clipPath>
</defs>
<g clip-path="url(#s)">
  <rect width="{W}" height="{H}" fill="{VELVET}"/>
  <g filter="url(#b)">{pleats}</g>
  <g fill="none" stroke="{VELVET_DEEP}" stroke-width="9" opacity=".8" filter="url(#b)">{folds}</g>
  <rect width="{W}" height="{H}" fill="url(#shade)"/>
</g>
<path d="{swag}" fill="none" stroke="url(#g)" stroke-width="5"/>
<path d="M0,58 C60,{H - 14} {W - 60},{H - 14} {W},58" fill="none" stroke="{GILT}" stroke-width="12" stroke-dasharray="2 3" opacity=".9"/>
{tassel.format(x=0)}{tassel.format(x=W)}
</svg>
"""


# -------------------------------------------------------------- audience
def audience_svg():
    """Silhouetted heads along the bottom of the stage. Tiles horizontally."""
    rnd = random.Random(7)
    W, H = 760, 96
    parts = []
    # back row, then front row
    for row, (base, step, r0) in enumerate([(52, 58, 15), (74, 76, 20)]):
        count = W // step
        for i in range(count):
            x0 = row * 30 + i * (W / count) + rnd.uniform(-6, 6)
            r = r0 + rnd.uniform(-2, 3)
            y = base + rnd.uniform(-5, 5)
            # Draw each head three times so the tile joins cleanly at its seam.
            for x in (x0 - W, x0, x0 + W):
                parts.append(
                    f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}"/>'
                    f'<ellipse cx="{f(x)}" cy="{f(y + r * 2.5)}" rx="{f(r * 2.1)}" ry="{f(r * 1.7)}"/>'
                )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
<g fill="{HOUSE}">{''.join(parts)}<rect y="{H - 6}" width="{W}" height="6"/></g>
</svg>
"""


# --------------------------------------------------------------- favicon
def favicon_svg():
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<defs>
  <radialGradient id="l" cx=".5" cy=".3" r=".7">
    <stop offset="0" stop-color="#fff3c9"/><stop offset=".4" stop-color="{GILT}"/><stop offset="1" stop-color="{HOUSE}"/>
  </radialGradient>
</defs>
<rect width="64" height="64" rx="12" fill="{HOUSE}"/>
<rect x="6" y="6" width="52" height="52" rx="6" fill="url(#l)"/>
<path d="M6,12 Q6,6 12,6 L30,6 C28,26 18,38 12,42 L12,58 Q6,58 6,52 Z" fill="{VELVET}"/>
<path d="M58,12 Q58,6 52,6 L34,6 C36,26 46,38 52,42 L52,58 Q58,58 58,52 Z" fill="{VELVET}"/>
<path d="M16,6 C16,22 12,32 9,40 M22,6 C21,22 15,34 11,42" stroke="{VELVET_DEEP}" stroke-width="2.5" fill="none" opacity=".8"/>
<path d="M48,6 C48,22 52,32 55,40 M42,6 C43,22 49,34 53,42" stroke="{VELVET_DEEP}" stroke-width="2.5" fill="none" opacity=".8"/>
<path d="M8,41 L14,43 M56,41 L50,43" stroke="{GILT}" stroke-width="3" stroke-linecap="round"/>
</svg>
"""


def mirrored(svg, width):
    """Flip a generated SVG left to right (used for the right-hand curtain)."""
    head, rest = svg.split(">", 1)
    body = rest.rsplit("</svg>", 1)[0]
    return f'{head}><g transform="translate({width},0) scale(-1,1)">{body}</g></svg>\n'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, svg in {
        "curtain.svg": curtain_svg(),
        "curtain-right.svg": mirrored(curtain_svg(), 400),
        "valance.svg": valance_svg(),
        "audience.svg": audience_svg(),
        "favicon.svg": favicon_svg(),
    }.items():
        (OUT / name).write_text(svg, encoding="utf-8")
        print("wrote", OUT / name)


if __name__ == "__main__":
    main()
