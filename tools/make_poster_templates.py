#!/usr/bin/env python3
"""
Six vehicle-poster templates (A4 landscape), each a different style between the fully filled
traditional poster and the white minimal one. One page per template.

    python tools/make_poster_templates.py
      -> print/Rohit-Bulbul-Vehicle-Poster-Templates.pdf   (6 pages, vector)
      -> print/poster-templates/template-1.png … template-6.png   (300 dpi each)

Every page is one SVG drawn in millimetres. Designs run to the edges (an ordinary printer leaves a
thin white rim). Needs Chrome or Edge, and PyMuPDF for the PNGs.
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
OUT = os.path.join(ROOT, "print", "Rohit-Bulbul-Vehicle-Poster-Templates.pdf")
PNG_DIR = os.path.join(ROOT, "print", "poster-templates")

W, H = 297, 210
CX, CY = W / 2, H / 2
WED = B.d_of(B.by_slug(B.WEDDING_SLUG))
DATE_DOT = f"{WED.day:02d} . {WED.month:02d} . {WED.year}"
DATE_EN = f"{WED.day} {WED:%B} {WED.year}".upper()
DATE_HI = f"{WED.day} {B.MONTHS_HI[WED.month - 1]} {WED.year}"

FONTS = ("https://fonts.googleapis.com/css2?family=Abril+Fatface&family=Alfa+Slab+One&family=Anton"
         "&family=Kalam:wght@700&family=Lobster&family=Playfair+Display:ital,wght@1,900&family=Rozha+One"
         "&family=Teko:wght@600&family=Yeseva+One&display=block")


def svg(body, bg="#ffffff"):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}mm" height="{H}mm">'
            f'<rect width="{W}" height="{H}" fill="{bg}"/>{body}</svg>')


def text(x, y, s, font, size, fill, anchor="middle", extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-family="{font}" font-size="{size}" '
            f'fill="{fill}" {extra}>{s}</text>')


def shadowed(x, y, s, font, size, fill, shadow, dx=1.2, dy=1.2, anchor="middle", extra=""):
    return (text(x + dx, y + dy, s, font, size, shadow, anchor, extra) + text(x, y, s, font, size, fill, anchor, extra))


# ---------------------------------------------------------------------------------- motifs
def marigold(x, y, r, outer="#f57c00", inner="#ffb300"):
    return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" fill="{outer}" stroke="#e65100" stroke-width="{r * .28:.2f}" '
            f'stroke-dasharray="{r * .32:.2f} {r * .22:.2f}"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * .55:.2f}" fill="{inner}"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * .18:.2f}" fill="#bf360c"/>')


def leaf(x, y, length, angle, color="#2e7d32"):
    w = length * .32
    return (f'<path transform="translate({x:.1f} {y:.1f}) rotate({angle:.1f})" fill="{color}" '
            f'd="M0 0 C{w:.1f} {length * .3:.1f} {w * .6:.1f} {length * .8:.1f} 0 {length:.1f} '
            f'C{-w * .6:.1f} {length * .8:.1f} {-w:.1f} {length * .3:.1f} 0 0Z"/>'
            f'<path transform="translate({x:.1f} {y:.1f}) rotate({angle:.1f})" d="M0 1 L0 {length * .9:.1f}" '
            f'stroke="#1b5e20" stroke-width=".35" fill="none"/>')


def bell(x, y, s=1.0):
    return (f'<g transform="translate({x:.1f} {y:.1f}) scale({s})">'
            '<path d="M0 0 C-1 0 -1.4 .8 -1.4 2 L-1.6 4.4 C-2.6 5 -2.8 5.6 -2.8 6 L2.8 6 C2.8 5.6 2.6 5 1.6 4.4 L1.4 2 C1.4 .8 1 0 0 0Z" fill="#d4a017" stroke="#9a6b00" stroke-width=".25"/>'
            '<circle cx="0" cy="6.6" r=".8" fill="#9a6b00"/></g>')


def petal_ring(cx, cy, r1, r2, n, color, rot=0, white=True):
    a = r1 + (r2 - r1) * .3
    b = r2 - (r2 - r1) * .25
    w = (r2 - r1) * .55
    d = f"M0,{-r1:.1f} C{w:.1f},{-a:.1f} {w * .6:.1f},{-b:.1f} 0,{-r2:.1f} C{-w * .6:.1f},{-b:.1f} {-w:.1f},{-a:.1f} 0,{-r1:.1f}Z"
    stroke = ' stroke="#ffffff" stroke-width=".5"' if white else ""
    return "".join(f'<path d="{d}" fill="{color}"{stroke} transform="translate({cx:.1f} {cy:.1f}) rotate({rot + 360 / n * i:.2f})"/>'
                   for i in range(n))


def kolam(cx, cy, scale, palette):
    """A big round rangoli (kolam) of petal rings and dot rings; placed on a corner, a quarter shows."""
    s = scale
    out = [f'<circle cx="{cx}" cy="{cy}" r="{70 * s:.1f}" fill="{palette[5]}" opacity=".18"/>']
    out.append(petal_ring(cx, cy, 48 * s, 68 * s, 28, palette[0]))
    out.append("".join(f'<circle cx="{cx + 72 * s * math.cos(t):.1f}" cy="{cy + 72 * s * math.sin(t):.1f}" r="{1.3 * s:.2f}" fill="{palette[4]}"/>'
                       for t in [2 * math.pi * k / 48 for k in range(48)]))
    out.append(petal_ring(cx, cy, 30 * s, 48 * s, 20, palette[1], rot=9))
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{30 * s:.1f}" fill="{palette[2]}"/>')
    out.append(petal_ring(cx, cy, 12 * s, 29 * s, 14, palette[3], rot=6))
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{11 * s:.1f}" fill="{palette[4]}"/>')
    out.append("".join(f'<circle cx="{cx + 20 * s * math.cos(t):.1f}" cy="{cy + 20 * s * math.sin(t):.1f}" r="{1 * s:.2f}" fill="#fff"/>'
                       for t in [2 * math.pi * k / 14 for k in range(14)]))
    return "".join(out)


def paisley(x, y, s, rot, fill, line="#ffffff"):
    return (f'<g transform="translate({x:.1f} {y:.1f}) rotate({rot}) scale({s})">'
            f'<path d="M0 12 C-8 12 -9.5 3.5 -5 -3 C-1.5 -8 3.5 -9 4.5 -15.5 C8 -10 8.5 -2 6.5 4 C5 9 3.5 12 0 12Z" fill="{fill}"/>'
            f'<path d="M0 8.6 C-4.6 8.6 -5.4 3.6 -2.8 -.4 C-.8 -3.4 2 -4.4 2.8 -8 C4.8 -4.6 5 0 3.8 3.4 C3 6 2 8.6 0 8.6Z" '
            f'fill="none" stroke="{line}" stroke-width=".55"/>'
            f'<circle cx="0" cy="4.6" r="1.4" fill="{line}"/>'
            + "".join(f'<circle cx="{-10.5 + 0 * k:.1f}" cy="{9 - 5 * k:.1f}" r=".55" fill="{fill}"/>' for k in range(0)) + '</g>')


def star(x, y, r, color, rot=0):
    pts = " ".join(f"{x + (r if k % 2 == 0 else r * .42) * math.cos(math.pi / 5 * k - math.pi / 2 + rot):.1f},"
                   f"{y + (r if k % 2 == 0 else r * .42) * math.sin(math.pi / 5 * k - math.pi / 2 + rot):.1f}" for k in range(10))
    return f'<polygon points="{pts}" fill="{color}"/>'


def zigzag(y, h, colors, flip=False, step=9):
    out = []
    for i, x in enumerate(range(0, W + step, step)):
        tip = y + (h if not flip else -h)
        out.append(f'<path d="M{x} {y} L{x + step} {y} L{x + step / 2} {tip}Z" fill="{colors[i % len(colors)]}"/>')
    return "".join(out)


# ---------------------------------------------------------------------------------- templates
def t1_marigold():
    """Cream page, a leaf garland with marigold strings and bells; deep red Playfair names."""
    rnd = random.Random(4)
    g = []
    for i, x in enumerate(range(-4, W + 8, 9)):                       # mango-leaf garland along the top
        g.append(leaf(x, -1, 13, 12 if i % 2 else -12, "#2e7d32" if i % 2 else "#43a047"))
    for k, x in enumerate([14, 44, 74, 104, 134, 163, 193, 223, 253, 283]):   # marigold strings with bells
        length = 22 + (k % 3) * 8 + rnd.uniform(-2, 2)
        n = int(length / 5.6)
        for j in range(n):
            g.append(marigold(x, 8 + j * 5.6, 2.7, "#f57c00" if j % 2 else "#fbc02d", "#ffe082" if j % 2 else "#ffb300"))
        g.append(bell(x, 8 + n * 5.6 - 1.5, .95))
    for sx in (1, -1):                                                  # marigold clusters in the bottom corners
        bx = 0 if sx == 1 else W
        for j, (dx, dy, r) in enumerate([(14, -10, 6.5), (28, -5, 5.2), (7, -24, 5.2), (40, -2, 4)]):
            g.append(leaf(bx + sx * (dx + 4), H + dy + 3, 12, 200 * sx + j * 25, "#388e3c"))
        for dx, dy, r in [(14, -10, 6.5), (28, -5, 5.2), (7, -24, 5.2), (40, -2, 4)]:
            g.append(marigold(bx + sx * dx, H + dy, r))
    red, gold = "#b71c1c", "#c48a12"
    body = "".join(g) + (
        text(CX, 61, "॥ शुभ विवाह ॥", "'Rozha One', serif", 12, red)
        + shadowed(CX, 109, "Rohit", "'Playfair Display', serif", 54, red, "#f3c26b", 1.1, 1.1, extra='font-style="italic" font-weight="900"')
        + f'<path d="M{CX - 70} 120 H{CX - 20} M{CX + 20} 120 H{CX + 70}" stroke="{gold}" stroke-width=".8"/>'
        + text(CX, 124.5, "weds", "'Playfair Display', serif", 13, gold, extra='font-style="italic" font-weight="900"')
        + shadowed(CX, 174, "Bulbul", "'Playfair Display', serif", 54, red, "#f3c26b", 1.1, 1.1, extra='font-style="italic" font-weight="900"')
        + f'<rect x="{CX - 46}" y="185" width="92" height="11" rx="5.5" fill="{red}"/>'
        + text(CX, 193.2, f"रोहित संग बुलबुल · {DATE_DOT}", "'Rozha One', serif", 6.6, "#fff8e1"))
    return svg(body, "#fffaf0")


def t2_rangoli():
    """White page, a big rangoli on every corner, names set on a diagonal."""
    pals = [["#e91e63", "#ff9800", "#ffc107", "#00897b", "#7b1fa2", "#ffc107"],
            ["#00897b", "#e91e63", "#ff9800", "#ffc107", "#3949ab", "#00897b"],
            ["#7b1fa2", "#ffc107", "#e91e63", "#00897b", "#ff5722", "#7b1fa2"],
            ["#ff5722", "#00897b", "#7b1fa2", "#ffc107", "#e91e63", "#ff5722"]]
    body = (kolam(0, 0, .82, pals[0]) + kolam(W, 0, .82, pals[1]) + kolam(0, H, .82, pals[2]) + kolam(W, H, .82, pals[3])
            + text(CX, 30, "शुभ विवाह", "'Kalam', cursive", 13, "#7b1fa2", extra='font-weight="700"')
            + shadowed(CX - 30, 98, "Rohit", "'Abril Fatface', serif", 60, "#00897b", "#b2dfdb", 1.3, 1.3)
            + text(CX + 8, 118, "weds", "'Kalam', cursive", 17, "#ff5722", extra='font-weight="700"')
            + shadowed(CX + 12, 168, "Bulbul", "'Abril Fatface', serif", 57, "#c2185b", "#f8bbd0", 1.3, 1.3)
            + text(CX, 194, f"रोहित संग बुलबुल  •  {DATE_DOT}", "'Kalam', cursive", 8, "#37474f", extra='font-weight="700"'))
    return svg(body)


def t3_band():
    """White page, a wide colourful band across the middle carrying the names; zigzag edges."""
    cols = ["#ff6f00", "#e91e63", "#7b1fa2", "#00897b", "#fbc02d"]
    dots = "".join(f'<circle cx="{x}" cy="{y}" r=".7" fill="#ffffff" opacity=".22"/>'
                   for x in range(4, W, 8) for y in range(66, 146, 8))
    body = (zigzag(0, 7, cols) + zigzag(H, 7, cols[::-1], flip=True)
            + '<defs><linearGradient id="band" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ff6f00"/>'
              '<stop offset=".5" stop-color="#e91e63"/><stop offset="1" stop-color="#6a1b9a"/></linearGradient></defs>'
            + '<rect x="0" y="60" width="297" height="90" fill="url(#band)"/>' + dots
            + '<rect x="0" y="57.5" width="297" height="1.4" fill="#fbc02d"/><rect x="0" y="151.1" width="297" height="1.4" fill="#fbc02d"/>'
            + text(CX, 45, "॥ शुभ विवाह ॥", "'Teko', sans-serif", 19, "#e91e63", extra='font-weight="600"')
            + shadowed(CX - 21, 124, "Rohit", "'Lobster', cursive", 46, "#ffffff", "rgba(40,0,40,.35)", 1.2, 1.4, anchor="end")
            + text(CX - 1, 117, "weds", "'Lobster', cursive", 17, "#ffe082")
            + shadowed(CX + 19, 124, "Bulbul", "'Lobster', cursive", 46, "#ffffff", "rgba(40,0,40,.35)", 1.2, 1.4, anchor="start")
            + text(CX, 177, "रोहित संग बुलबुल", "'Teko', sans-serif", 17, "#6a1b9a", extra='font-weight="600"')
            + text(CX, 191, DATE_EN, "'Teko', sans-serif", 10, "#ff6f00", extra='font-weight="600" letter-spacing="2.5"'))
    return svg(body)


def t4_arch():
    """Soft peach page, a palace-style arch framing the names; paisleys in the corners."""
    x0, x1, top = 46, W - 46, 10
    arch = (f"M{x0} {H + 2} V78 C{x0} 44 {CX - 52} 30 {CX} {top} C{CX + 52} 30 {x1} 44 {x1} 78 V{H + 2} Z")
    inner = (f"M{x0 + 6} {H + 2} V80 C{x0 + 6} 50 {CX - 48} 37 {CX} {top + 8} C{CX + 48} 37 {x1 - 6} 50 {x1 - 6} 80 V{H + 2}")
    pais = "".join(paisley(x, y, s, r, c) for x, y, s, r, c in [
        (22, 40, 1.5, 20, "#ef6c00"), (12, 80, 1.1, -30, "#00897b"), (30, 120, 1.3, 40, "#c2185b"), (14, 170, 1.4, 10, "#7b1fa2"),
        (W - 22, 40, 1.5, -20, "#00897b"), (W - 12, 85, 1.1, 30, "#ef6c00"), (W - 30, 125, 1.3, -40, "#7b1fa2"), (W - 14, 172, 1.4, -10, "#c2185b")])
    dots = "".join(f'<circle cx="{CX + 34 * math.cos(t):.1f}" cy="{36 + 12 * math.sin(t):.1f}" r=".9" fill="#f59e0b"/>'
                   for t in [math.pi * k / 10 for k in range(1, 10)])
    body = ('<defs><linearGradient id="peach" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff3e6"/>'
            '<stop offset="1" stop-color="#ffe1ec"/></linearGradient></defs>'
            f'<rect width="{W}" height="{H}" fill="url(#peach)"/>' + pais
            + f'<path d="{arch}" fill="#ffffff" stroke="#0f766e" stroke-width="2.4"/>'
            + f'<path d="{inner}" fill="none" stroke="#f59e0b" stroke-width=".7" stroke-dasharray="2 1.6"/>' + dots
            + text(CX, 58, "शुभ विवाह", "'Rozha One', serif", 12, "#0f766e")
            + text(CX, 107, "Rohit", "'Yeseva One', serif", 54, "#9d174d")
            + text(CX, 127, "— weds —", "'Kalam', cursive", 14, "#0f766e", extra='font-weight="700"')
            + text(CX, 172, "Bulbul", "'Yeseva One', serif", 54, "#9d174d")
            + text(CX, 193, f"रोहित संग बुलबुल · {DATE_HI}", "'Rozha One', serif", 7.6, "#5b21b6"))
    return svg(body)


def t5_sunburst():
    """Light rays from the centre and a big red badge holding the names."""
    rays = []
    for k in range(36):
        a0, a1 = 2 * math.pi * k / 36, 2 * math.pi * (k + .5) / 36
        rays.append(f'<path d="M{CX} {CY} L{CX + 260 * math.cos(a0):.1f} {CY + 260 * math.sin(a0):.1f} '
                    f'L{CX + 260 * math.cos(a1):.1f} {CY + 260 * math.sin(a1):.1f}Z" fill="#ffe8a3"/>')
    rnd = random.Random(9)
    stars = "".join(star(x, y, rnd.uniform(3, 5.5), c, rnd.uniform(0, 1))
                    for (x, y), c in zip([(22, 26), (40, 70), (18, 120), (46, 172), (275, 30), (254, 78), (280, 128), (252, 176), (90, 196), (208, 14)],
                                         ["#d62828", "#f77f00", "#1565c0", "#2e7d32", "#f77f00", "#d62828", "#2e7d32", "#1565c0", "#7b1fa2", "#7b1fa2"]))
    r = 98
    body = ("".join(rays) + stars
            + f'<circle cx="{CX}" cy="{CY}" r="{r + 4}" fill="#f77f00"/>'
            + f'<circle cx="{CX}" cy="{CY}" r="{r}" fill="#d62828"/>'
            + f'<circle cx="{CX}" cy="{CY}" r="{r - 6}" fill="none" stroke="#ffffff" stroke-width=".8" stroke-dasharray="2.4 2"/>'
            + text(CX, 46, "॥ शुभ विवाह ॥", "'Rozha One', serif", 11, "#ffe082")
            + shadowed(CX, 100, "ROHIT", "'Alfa Slab One', serif", 42, "#ffffff", "#8e1b1b", 1.2, 1.2)
            + text(CX, 120, "weds", "'Lobster', cursive", 17, "#ffe082")
            + shadowed(CX, 160, "BULBUL", "'Alfa Slab One', serif", 42, "#ffffff", "#8e1b1b", 1.2, 1.2)
            + text(CX, 180, DATE_DOT, "'Alfa Slab One', serif", 7, "#ffe082", extra='letter-spacing=".6"'))
    return svg(body, "#fffdf3")


def t6_split():
    """A deep teal panel on the left with शुभ विवाह and the date; huge names on the white right."""
    px = 98
    pattern = "".join(f'<circle cx="{x}" cy="{y}" r=".8" fill="#ffffff" opacity=".14"/>' for x in range(6, px, 9) for y in range(6, H, 9))
    body = ('<defs><linearGradient id="teal" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0f766e"/>'
            '<stop offset="1" stop-color="#312e81"/></linearGradient></defs>'
            f'<rect x="0" y="0" width="{px}" height="{H}" fill="url(#teal)"/>' + pattern
            + f'<rect x="{px}" y="0" width="2.2" height="{H}" fill="#f59e0b"/>'
            + kolam(px / 2, 52, .32, ["#fcd34d", "#f472b6", "#ffffff", "#fb923c", "#fcd34d", "#ffffff"])
            + text(px / 2, 108, "शुभ", "'Rozha One', serif", 26, "#fcd34d")
            + text(px / 2, 136, "विवाह", "'Rozha One', serif", 26, "#fcd34d")
            + text(px / 2, 170, f"{WED.day}", "'Anton', sans-serif", 26, "#ffffff")
            + text(px / 2, 183, f"{WED:%B} {WED.year}".upper(), "'Anton', sans-serif", 7.5, "#ffffff", extra='letter-spacing="1.6"')
            + text(px / 2, 196, "रोहित संग बुलबुल", "'Rozha One', serif", 7, "#fcd34d")
            + text(px + 16, 92, "ROHIT", "'Anton', sans-serif", 66, "#0f766e", anchor="start")
            + text(px + 18, 121, "weds", "'Lobster', cursive", 22, "#ef6c00", anchor="start")
            + text(px + 16, 188, "BULBUL", "'Anton', sans-serif", 66, "#be185d", anchor="start"))
    return svg(body)


TEMPLATES = [t1_marigold, t2_rangoli, t3_band, t4_arch, t5_sunburst, t6_split]


def main():
    pages = "".join(f'<div class="page">{t()}</div>' for t in TEMPLATES)
    doc = f'''<!DOCTYPE html><html lang="hi"><head><meta charset="utf-8">
<title>Rohit weds Bulbul · vehicle poster templates</title>
<link href="{FONTS}" rel="stylesheet">
<style>@page {{ size: {W}mm {H}mm; margin: 0; }} html, body {{ margin: 0; padding: 0; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
.page {{ width: {W}mm; height: {H}mm; overflow: hidden; break-after: page; }} .page:last-child {{ break-after: auto; }} svg {{ display: block; }}</style>
</head><body>{pages}</body></html>'''
    browser = B.find_browser()
    if not browser:
        sys.exit("Chrome/Edge not found.")
    src = os.path.join(tempfile.mkdtemp(), "templates.html")
    with open(src, "w", encoding="utf-8") as f:
        f.write(doc)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--print-to-pdf-no-header",
                    "--virtual-time-budget=15000", f"--print-to-pdf={OUT}", "file:///" + src.replace("\\", "/")],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=240)
    print("wrote", os.path.relpath(OUT, ROOT), f"({os.path.getsize(OUT) / 1e6:.1f} MB)")
    try:
        import pymupdf
    except ImportError:
        print("(PyMuPDF not installed: skipped the PNGs)")
        return
    os.makedirs(PNG_DIR, exist_ok=True)
    for i, page in enumerate(pymupdf.open(OUT), 1):
        path = os.path.join(PNG_DIR, f"template-{i}.png")
        page.get_pixmap(dpi=300).save(path)
    print("wrote", os.path.relpath(PNG_DIR, ROOT) + os.sep + "template-1…6.png (300 dpi)")


if __name__ == "__main__":
    main()
