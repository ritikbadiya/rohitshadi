#!/usr/bin/env python3
"""
A4 landscape poster for the wedding vehicles: "Rohit weds Bulbul", big and readable from a distance.

    python tools/make_vehicle_poster.py
      -> print/Rohit-Bulbul-Vehicle-Poster.pdf  (vector, for printing)
      -> print/Rohit-Bulbul-Vehicle-Poster.png  (300 dpi, for print shops / WhatsApp)

Deliberately a different look from the website and the invitation: a white page, colourful bunting,
bold poster letters (Bebas Neue) with a pop-art shadow, "weds" in Pacifico, confetti at the edges and
Hindi in Baloo 2. The whole poster is one SVG drawn in millimetres. Made for an ordinary A4 colour
printer: white paper, nothing within 9 mm of the edges, print-safe colours.
Print at "Actual size / 100%", landscape, best quality. Needs Chrome or Edge (+ PyMuPDF for the PNG).
"""
import math
import os
import random
import subprocess
import sys
import tempfile

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import build as B   # noqa: E402  browser lookup, wedding date

ROOT = B.ROOT
OUT = os.path.join(ROOT, "print", "Rohit-Bulbul-Vehicle-Poster.pdf")
PNG = OUT[:-4] + ".png"

WED = B.d_of(B.by_slug(B.WEDDING_SLUG))
DATE = f"{WED.day:02d} . {WED.month:02d} . {WED.year}"
FONTS = "https://fonts.googleapis.com/css2?family=Bebas+Neue&family=Pacifico&family=Baloo+2:wght@700;800&display=block"

W, H = 297, 210                                   # mm, A4 landscape
SAFE = 9                                          # mm kept empty at every edge: ordinary printers can't print there
# Colours chosen to print well on ordinary inkjet/laser printers (no neon screen-only shades)
COLORS = ["#e63946", "#ffb703", "#43aa8b", "#0077b6", "#7b2cbf", "#f77f00", "#d81b60", "#2a9d8f"]
INK = "#1d3557"


def bunting():
    """A string of triangle flags across the top, inside the printable area."""
    x_a, x_b, top, sag = SAFE, W - SAFE, SAFE, 7.0
    y = lambda x: top + sag * (1 - ((x - W / 2) / ((x_b - x_a) / 2)) ** 2)   # noqa: E731  the string
    out = [f'<path d="M{x_a} {top} Q{W / 2} {top + 2 * sag} {x_b} {top}" fill="none" stroke="{INK}" '
           'stroke-width=".6" stroke-linecap="round"/>']
    n = 15
    for i in range(n):
        x0 = x_a + (x_b - x_a) * i / n + 1.1
        x1 = x_a + (x_b - x_a) * (i + 1) / n - 1.1
        xm = (x0 + x1) / 2
        out.append(f'<path d="M{x0:.1f} {y(x0):.1f} L{x1:.1f} {y(x1):.1f} L{xm:.1f} {(y(x0) + y(x1)) / 2 + 10.5:.1f}Z" '
                   f'fill="{COLORS[i % len(COLORS)]}"/>')
    return "".join(out)


def confetti(seed=27):
    """Small shapes scattered near the edges, kept clear of the names."""
    rnd = random.Random(seed)
    shapes = []
    tries = 0
    while len(shapes) < 46 and tries < 4000:
        tries += 1
        x, y = rnd.uniform(SAFE + 3, W - SAFE - 3), rnd.uniform(SAFE + 22, H - SAFE - 4)
        if 40 < x < W - 40:                          # the middle (names, text) stays clear: sides only
            continue
        if any((x - a) ** 2 + (y - b) ** 2 < 70 for a, b, _ in shapes):
            continue
        shapes.append((x, y, rnd.random()))
    out = []
    for i, (x, y, r) in enumerate(shapes):
        c = COLORS[i % len(COLORS)]
        rot = int(r * 360)
        kind = i % 5
        if kind == 0:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{1.6 + r * 1.4:.1f}" fill="{c}"/>')
        elif kind == 1:
            out.append(f'<rect x="{x - 1.6:.1f}" y="{y - 3.2:.1f}" width="3.2" height="6.4" rx=".8" fill="{c}" transform="rotate({rot} {x:.1f} {y:.1f})"/>')
        elif kind == 2:
            out.append(f'<path d="M{x:.1f} {y - 2.8:.1f} L{x + 2.6:.1f} {y + 1.8:.1f} L{x - 2.6:.1f} {y + 1.8:.1f}Z" fill="{c}" transform="rotate({rot} {x:.1f} {y:.1f})"/>')
        elif kind == 3:
            out.append(f'<path d="M{x - 4:.1f} {y:.1f} q2 -3 4 0 t4 0" fill="none" stroke="{c}" stroke-width="1.1" stroke-linecap="round" transform="rotate({rot} {x:.1f} {y:.1f})"/>')
        else:
            pts = " ".join(f"{x + (3 if k % 2 == 0 else 1.3) * math.cos(math.pi / 5 * k - math.pi / 2):.1f},"
                           f"{y + (3 if k % 2 == 0 else 1.3) * math.sin(math.pi / 5 * k - math.pi / 2):.1f}" for k in range(10))
            out.append(f'<polygon points="{pts}" fill="{c}"/>')
    return "".join(out)


def heart(x, y, s, color):
    return (f'<path transform="translate({x} {y}) scale({s})" fill="{color}" '
            'd="M0 3 C-1 1.6 -3.4 1.4 -3.4 -0.6 C-3.4 -2.1 -2.2 -3 -1.1 -3 C-0.4 -3 0 -2.5 0 -2.1 '
            'C0 -2.5 0.4 -3 1.1 -3 C2.2 -3 3.4 -2.1 3.4 -0.6 C3.4 1.4 1 1.6 0 3Z"/>')


def poster_svg():
    cx = W / 2
    big = ('font-family="Bebas Neue, Impact, sans-serif" font-size="90" letter-spacing="1.5" text-anchor="middle"')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}mm" height="{H}mm">
  <defs>
    <linearGradient id="warm" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#e63946"/><stop offset=".55" stop-color="#f77f00"/><stop offset="1" stop-color="#ffb703"/></linearGradient>
    <linearGradient id="cool" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#5a189a"/><stop offset=".5" stop-color="#9d0191"/><stop offset="1" stop-color="#d81b60"/></linearGradient>
  </defs>
  <rect width="{W}" height="{H}" fill="#ffffff"/>
  {confetti()}
  {bunting()}
  <text x="{cx}" y="37.5" text-anchor="middle" font-family="'Baloo 2', sans-serif" font-weight="800" font-size="9.5" fill="#7b2cbf" letter-spacing=".4">॥ शुभ विवाह ॥</text>

  <text x="{cx + 1.8}" y="{105 + 1.8}" {big} fill="{INK}">ROHIT</text>
  <text x="{cx}" y="105" {big} fill="url(#warm)">ROHIT</text>

  <line x1="{cx - 62}" y1="118.5" x2="{cx - 24}" y2="118.5" stroke="{INK}" stroke-width=".7" stroke-linecap="round"/>
  <line x1="{cx + 24}" y1="118.5" x2="{cx + 62}" y2="118.5" stroke="{INK}" stroke-width=".7" stroke-linecap="round"/>
  {heart(cx - 66, 118.1, 1.05, "#e63946")}{heart(cx + 66, 118.1, 1.05, "#d81b60")}
  <text x="{cx}" y="123.5" text-anchor="middle" font-family="Pacifico, cursive" font-size="14" fill="#0077b6">weds</text>

  <text x="{cx + 1.8}" y="{187 + 1.8}" {big} fill="{INK}">BULBUL</text>
  <text x="{cx}" y="187" {big} fill="url(#cool)">BULBUL</text>

  <text x="{cx}" y="{H - SAFE - 2.6}" text-anchor="middle" font-family="'Baloo 2', sans-serif" font-weight="700" font-size="7.2" fill="{INK}">रोहित संग बुलबुल<tspan dx="3" fill="#e63946">♥</tspan><tspan dx="3">{DATE}</tspan></text>
</svg>'''


def main():
    doc = f'''<!DOCTYPE html><html lang="hi"><head><meta charset="utf-8">
<title>Rohit weds Bulbul · vehicle poster</title>
<link href="{FONTS}" rel="stylesheet">
<style>@page {{ size: {W}mm {H}mm; margin: 0; }} html, body {{ margin: 0; padding: 0; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
svg {{ display: block; }}</style></head><body>{poster_svg()}</body></html>'''
    browser = B.find_browser()
    if not browser:
        sys.exit("Chrome/Edge not found.")
    src = os.path.join(tempfile.mkdtemp(), "poster.html")
    with open(src, "w", encoding="utf-8") as f:
        f.write(doc)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--print-to-pdf-no-header",
                    "--virtual-time-budget=12000", f"--print-to-pdf={OUT}", "file:///" + src.replace("\\", "/")],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
    print("wrote", os.path.relpath(OUT, ROOT), f"({os.path.getsize(OUT) / 1e6:.1f} MB)")
    try:
        import pymupdf
        pymupdf.open(OUT)[0].get_pixmap(dpi=300).save(PNG)
        print("wrote", os.path.relpath(PNG, ROOT), f"({os.path.getsize(PNG) / 1e6:.1f} MB, 300 dpi)")
    except ImportError:
        print("(PyMuPDF not installed: skipped the PNG)")


if __name__ == "__main__":
    main()
