#!/usr/bin/env python3
"""
Twelve vehicle-poster templates (A4 landscape), one style per page, between the fully filled
traditional poster and the white minimal one. Pages 1-6 are English with Hindi lines; pages 7-12
are entirely in Hindi (Devanagari numerals too).

    python tools/make_poster_templates.py
      -> print/Rohit-Bulbul-Vehicle-Poster-Templates.pdf   (12 pages, vector)
      -> print/poster-templates/template-1.png … template-12.png   (300 dpi each)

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
         "&family=Teko:wght@600&family=Yeseva+One"
         "&family=Amita:wght@700&family=Modak&family=Laila:wght@700&family=Sarpanch:wght@900&family=Khand:wght@600;700"
         "&family=Eczar:wght@600;800&family=Palanquin+Dark:wght@600;700&display=block")


def hi_digits(s):
    """Western digits -> Devanagari digits (१६ फरवरी २०२७)."""
    return "".join("०१२३४५६७८९"[int(c)] if c.isdigit() else c for c in s)


DATE_HI_DEV = hi_digits(DATE_HI)                    # १६ फरवरी २०२७
DATE_DOT_DEV = hi_digits(DATE_DOT)                  # १६ . ०२ . २०२७
WEEKDAY_HI = B.WEEKDAYS_HI[WED.weekday()]           # मंगलवार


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


# ---------------------------------------------------------------------------------- Hindi motifs
def swastik(x, y, a, color="#c62828", w=1.6):
    d = (f"M{x} {y} V{y - a} H{x + a} M{x} {y} H{x + a} V{y + a} M{x} {y} V{y + a} H{x - a} "
         f"M{x} {y} H{x - a} V{y - a}")
    dots = "".join(f'<circle cx="{x + dx * a * .5:.1f}" cy="{y + dy * a * .5:.1f}" r="{w * .6:.2f}" fill="{color}"/>'
                   for dx, dy in [(-1, -1), (1, -1), (1, 1), (-1, 1)])
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="square"/>' + dots


def kalash(x, y, s=1.0):
    """A kalash: copper pot, mango leaves, coconut. (x, y) is the bottom centre."""
    leaves = "".join(leaf(0, -25, 15, 180 + a, "#2e7d32" if i % 2 else "#43a047") for i, a in enumerate([-62, -32, 0, 32, 62]))
    return (f'<g transform="translate({x:.1f} {y:.1f}) scale({s})">'
            '<ellipse cx="0" cy="0" rx="10" ry="2" fill="#b45309" opacity=".35"/>'
            + leaves +
            '<ellipse cx="0" cy="-32" rx="6.2" ry="7.4" fill="#8d5524"/>'
            '<path d="M-2 -39 L0 -43 L2 -39" fill="none" stroke="#5d3a1a" stroke-width=".8"/>'
            '<path d="M-12 0 C-17 -6 -17 -16 -9 -21 L-7 -24 L7 -24 L9 -21 C17 -16 17 -6 12 0 Z" fill="#e07b1a" stroke="#92400e" stroke-width=".7"/>'
            '<rect x="-8" y="-27" width="16" height="3.4" rx="1" fill="#b45309"/>'
            '<path d="M-15 -12 H15" stroke="#c62828" stroke-width="1.6"/>'
            '<path d="M-15.4 -8.6 H15.4" stroke="#fde68a" stroke-width=".7" stroke-dasharray="1.2 1.2"/>'
            +
            '<circle cx="0" cy="-17" r="2" fill="#fde68a"/><circle cx="0" cy="-17" r=".9" fill="#c62828"/>'
            '</g>')


def lotus(x, y, s=1.0, color="#ec407a", light="#f8bbd0"):
    petal = "M0 0 C-5 -6 -5.5 -15 0 -22 C5.5 -15 5 -6 0 0Z"
    back = "".join(f'<path d="{petal}" fill="{light}" transform="rotate({a})"/>' for a in (-48, -16, 16, 48))
    front = "".join(f'<path d="{petal}" fill="{color}" stroke="#ffffff" stroke-width=".5" transform="rotate({a}) scale({.85 if a else 1})"/>'
                    for a in (-66, -33, 33, 66, 0))
    return (f'<g transform="translate({x:.1f} {y:.1f}) scale({s})">{back}{front}'
            '<ellipse cx="0" cy="1" rx="7" ry="1.8" fill="#2e7d32"/></g>')


def lily_pad(x, y, rx, color="#2e7d32"):
    ry = rx * .3
    return (f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{color}"/>'
            f'<path d="M{x:.1f} {y:.1f} L{x + rx * .9:.1f} {y - ry * .5:.1f} L{x + rx * .9:.1f} {y + ry * .2:.1f}Z" fill="#e0f2f1"/>'
            f'<path d="M{x:.1f} {y:.1f} L{x - rx * .7:.1f} {y - ry * .3:.1f} M{x:.1f} {y:.1f} L{x - rx * .4:.1f} {y + ry * .8:.1f}" '
            'stroke="#1b5e20" stroke-width=".4"/>')


def flower5(x, y, r, color, center="#ffd60a"):
    petals = "".join(f'<circle cx="{x + r * .62 * math.cos(2 * math.pi * k / 5 - math.pi / 2):.1f}" '
                     f'cy="{y + r * .62 * math.sin(2 * math.pi * k / 5 - math.pi / 2):.1f}" r="{r * .48:.2f}" fill="{color}" '
                     'stroke="#111" stroke-width=".45"/>' for k in range(5))
    return petals + f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * .34:.2f}" fill="{center}" stroke="#111" stroke-width=".45"/>'


def heart_path(x, y, s):
    return (f'M{x} {y + 9 * s} C{x - 3 * s} {y + 5 * s} {x - 10 * s} {y + 3 * s} {x - 10 * s} {y - 2 * s} '
            f'C{x - 10 * s} {y - 6.5 * s} {x - 6.6 * s} {y - 9 * s} {x - 3.4 * s} {y - 9 * s} '
            f'C{x - 1.2 * s} {y - 9 * s} {x} {y - 7.5 * s} {x} {y - 6.3 * s} '
            f'C{x} {y - 7.5 * s} {x + 1.2 * s} {y - 9 * s} {x + 3.4 * s} {y - 9 * s} '
            f'C{x + 6.6 * s} {y - 9 * s} {x + 10 * s} {y - 6.5 * s} {x + 10 * s} {y - 2 * s} '
            f'C{x + 10 * s} {y + 3 * s} {x + 3 * s} {y + 5 * s} {x} {y + 9 * s}Z')


# ---------------------------------------------------------------------------------- Hindi templates
def t7_shubh_labh():
    """Cream page, swastik and शुभ / लाभ at the top, two kalash at the bottom; calligraphic red names."""
    red, gold = "#a4161a", "#c48a12"
    corner = lambda x, word: (f'<circle cx="{x}" cy="24" r="15" fill="#fff1d6" stroke="{red}" stroke-width="1.2"/>'   # noqa: E731
                              + text(x, 29.5, word, "'Amita', cursive", 13, red, extra='font-weight="700"'))
    body = (f'<rect x="5" y="5" width="{W - 10}" height="{H - 10}" fill="none" stroke="{gold}" stroke-width=".9"/>'
            f'<rect x="7.5" y="7.5" width="{W - 15}" height="{H - 15}" fill="none" stroke="{red}" stroke-width=".5" stroke-dasharray="2 1.5"/>'
            + corner(30, "शुभ") + corner(W - 30, "लाभ")
            + swastik(CX, 22, 6.5, red, 1.7)
            + text(CX, 37, "॥ श्री गणेशाय नमः ॥", "'Amita', cursive", 8.5, gold, extra='font-weight="700"')
            + shadowed(CX, 96, "रोहित", "'Amita', cursive", 48, red, "#f2c46b", 1, 1, extra='font-weight="700"')
            + text(CX, 117, "संग", "'Amita', cursive", 16, gold, extra='font-weight="700"')
            + shadowed(CX, 160, "बुलबुल", "'Amita', cursive", 48, red, "#f2c46b", 1, 1, extra='font-weight="700"')
            + kalash(38, 196, 1.15) + kalash(W - 38, 196, 1.15)
            + text(CX, 199, f"शुभ विवाह · {DATE_HI_DEV}", "'Amita', cursive", 9.5, "#5b2c06", extra='font-weight="700"'))
    return svg(body, "#fff8ec")


def t8_bubbly():
    """White page with big soft colour circles; bubbly Modak names and a heart."""
    blobs = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" opacity="{o}"/>' for x, y, r, c, o in [
        (8, 12, 38, "#ff80ab", .35), (44, -6, 22, "#ffd54f", .45), (-6, 70, 20, "#4dd0e1", .35),
        (W - 6, 18, 34, "#b388ff", .35), (W - 46, -8, 20, "#ff8a65", .4), (W + 4, 80, 18, "#ffd54f", .45),
        (10, H - 8, 34, "#4dd0e1", .35), (48, H + 6, 20, "#ff80ab", .4), (W - 10, H - 6, 38, "#ffd54f", .4),
        (W - 50, H + 8, 22, "#b388ff", .35), (W + 2, H - 64, 16, "#ff80ab", .35)])
    body = (blobs
            + text(CX, 30, "शुभ विवाह", "'Modak', cursive", 14, "#7c3aed")
            + shadowed(CX, 94, "रोहित", "'Modak', cursive", 56, "#ec407a", "#880e4f", 1.3, 1.5)
            + f'<path d="{heart_path(CX, 111, 1.1)}" fill="#ef5350"/>'
            + shadowed(CX, 164, "बुलबुल", "'Modak', cursive", 56, "#00acc1", "#004d61", 1.3, 1.5)
            + text(CX, 201, DATE_HI_DEV, "'Eczar', serif", 10, "#455a64", extra='font-weight="800" letter-spacing=".4"'))
    return svg(body)


def t9_royal():
    """Deep green page with a gold double frame and corner ornaments; gold names."""
    gold = "#e8c171"
    def corner(cx, cy, sx, sy):
        return (f'<path d="M{cx} {cy + sy * 26} V{cy} H{cx + sx * 26}" fill="none" stroke="{gold}" stroke-width="1.2"/>'
                f'<path d="M{cx + sx * 4} {cy + sy * 18} Q{cx + sx * 4} {cy + sy * 4} {cx + sx * 18} {cy + sy * 4}" fill="none" stroke="{gold}" stroke-width=".7"/>'
                f'<path d="M{cx + sx * 8} {cy + sy * 8} l{sx * 3} {sy * -3} l{sx * 3} {sy * 3} l{sx * -3} {sy * 3}Z" fill="{gold}"/>')
    body = ('<defs><radialGradient id="rg9" cx=".5" cy=".45" r=".7"><stop offset="0" stop-color="#14684f"/>'
            '<stop offset="1" stop-color="#062b20"/></radialGradient>'
            '<linearGradient id="gold9" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff1c1"/>'
            '<stop offset=".55" stop-color="#e8c171"/><stop offset="1" stop-color="#b9862c"/></linearGradient></defs>'
            f'<rect width="{W}" height="{H}" fill="url(#rg9)"/>'
            f'<rect x="9" y="9" width="{W - 18}" height="{H - 18}" fill="none" stroke="{gold}" stroke-width="1.4"/>'
            f'<rect x="13" y="13" width="{W - 26}" height="{H - 26}" fill="none" stroke="{gold}" stroke-width=".5"/>'
            + corner(9, 9, 1, 1) + corner(W - 9, 9, -1, 1) + corner(9, H - 9, 1, -1) + corner(W - 9, H - 9, -1, -1)
            + text(CX, 38, "॥ मंगल परिणय ॥", "'Eczar', serif", 11, gold, extra='font-weight="600"')
            + shadowed(CX, 96, "रोहित", "'Rozha One', serif", 58, "url(#gold9)", "rgba(0,0,0,.35)", 1.2, 1.4)
            + f'<path d="M{CX - 60} 114 H{CX - 18} M{CX + 18} 114 H{CX + 60}" stroke="{gold}" stroke-width=".6"/>'
            + text(CX, 119, "संग", "'Eczar', serif", 15, "#fdf6e3", extra='font-weight="600"')
            + shadowed(CX, 164, "बुलबुल", "'Rozha One', serif", 58, "url(#gold9)", "rgba(0,0,0,.35)", 1.2, 1.4)
            + text(CX, 196, f"शुभ विवाह  ·  {WEEKDAY_HI}, {DATE_HI_DEV}", "'Eczar', serif", 8.6, "#fdf6e3", extra='font-weight="600"'))
    return svg(body)


def t10_lotus():
    """Light aqua page with a lotus pond along the bottom; the names on one line."""
    ripples = "".join(f'<path d="M{x} {y} q4 -1.6 8 0 t8 0" fill="none" stroke="#80deea" stroke-width=".6"/>'
                      for x, y in [(20, 168), (70, 176), (130, 170), (190, 178), (240, 168), (95, 194), (165, 198), (225, 192), (35, 198)])
    pond = (f'<path d="M0 150 C60 142 120 158 180 150 C230 144 270 152 {W} 148 V{H} H0Z" fill="#b2ebf2" opacity=".7"/>'
            + ripples
            + "".join(lily_pad(x, y, r) for x, y, r in [(26, 186, 15), (88, 166, 11), (150, 192, 16), (212, 170, 12), (268, 188, 15), (120, 204, 10)])
            + "".join(lotus(x, y, s) for x, y, s in [(40, 182, 1.25), (112, 162, .9), (178, 188, 1.3), (238, 164, .95), (282, 182, 1.1)]))
    body = ('<defs><linearGradient id="aqua" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/>'
            '<stop offset="1" stop-color="#e0f7fa"/></linearGradient></defs>'
            f'<rect width="{W}" height="{H}" fill="url(#aqua)"/>' + pond
            + lotus(CX, 30, .7)
            + text(CX, 47, "॥ शुभ विवाह ॥", "'Laila', serif", 13, "#ad1457", extra='font-weight="700"')
            + shadowed(119, 104, "रोहित", "'Laila', serif", 46, "#00695c", "#b2dfdb", 1.1, 1.1, anchor="end", extra='font-weight="700"')
            + text(133.5, 99, "संग", "'Laila', serif", 15, "#ec407a", extra='font-weight="700"')
            + shadowed(148, 104, "बुलबुल", "'Laila', serif", 46, "#ad1457", "#f8bbd0", 1.1, 1.1, anchor="start", extra='font-weight="700"')
            + text(CX, 132, f"{WEEKDAY_HI}, {DATE_HI_DEV}", "'Laila', serif", 11, "#37474f", extra='font-weight="700"'))
    return svg(body)


def lantern(x, length, color, light, s=1.0):
    """A paper lantern hanging on a string from the top edge, with a soft glow."""
    y = length
    gid = f"glow{int(x * 10)}"
    ribs = "".join(f'<path d="M{dx * s:.2f} {-7.6 * s:.2f} Q{dx * 1.5 * s:.2f} 0 {dx * s:.2f} {7.6 * s:.2f}" fill="none" '
                   f'stroke="{light}" stroke-width="{.35 * s:.2f}" opacity=".8"/>' for dx in (-4.2, -2, 0, 2, 4.2))
    return (f'<defs><radialGradient id="{gid}"><stop offset="0" stop-color="{light}" stop-opacity=".55"/>'
            f'<stop offset="1" stop-color="{light}" stop-opacity="0"/></radialGradient></defs>'
            f'<line x1="{x}" y1="0" x2="{x}" y2="{y - 10 * s:.1f}" stroke="#c9b8ff" stroke-width=".4"/>'
            f'<circle cx="{x}" cy="{y:.1f}" r="{20 * s:.1f}" fill="url(#{gid})"/>'
            f'<g transform="translate({x} {y:.1f})">'
            f'<rect x="{-3.2 * s:.2f}" y="{-10.6 * s:.2f}" width="{6.4 * s:.2f}" height="{2.6 * s:.2f}" rx=".6" fill="#f5c451"/>'
            f'<ellipse cx="0" cy="0" rx="{7.4 * s:.2f}" ry="{8.6 * s:.2f}" fill="{color}"/>' + ribs +
            f'<rect x="{-3.2 * s:.2f}" y="{8 * s:.2f}" width="{6.4 * s:.2f}" height="{2.4 * s:.2f}" rx=".6" fill="#f5c451"/>'
            f'<path d="M{-1.4 * s:.2f} {10.4 * s:.2f} L{-2.2 * s:.2f} {17 * s:.2f} M0 {10.4 * s:.2f} L0 {17.6 * s:.2f} '
            f'M{1.4 * s:.2f} {10.4 * s:.2f} L{2.2 * s:.2f} {17 * s:.2f}" stroke="#f5c451" stroke-width="{.55 * s:.2f}" stroke-linecap="round"/>'
            '</g>')


def sparkle(x, y, r, color="#fff7d6"):
    return (f'<path d="M{x} {y - r} Q{x + r * .18} {y - r * .18} {x + r} {y} Q{x + r * .18} {y + r * .18} {x} {y + r} '
            f'Q{x - r * .18} {y + r * .18} {x - r} {y} Q{x - r * .18} {y - r * .18} {x} {y - r}Z" fill="{color}"/>')


def t11_lanterns():
    """Night sky: colourful glowing paper lanterns at the top, stars, warm white names."""
    rnd = random.Random(11)
    hanging = [(16, 38, "#ef4444", "#fecaca", 1.15), (46, 24, "#f59e0b", "#fde68a", .95), (78, 33, "#ec4899", "#fbcfe8", 1.05),
               (110, 22, "#14b8a6", "#99f6e4", .9), (187, 22, "#a855f7", "#e9d5ff", .9), (219, 33, "#f97316", "#fed7aa", 1.05),
               (251, 24, "#22c55e", "#bbf7d0", .95), (281, 38, "#e11d48", "#fecdd3", 1.15)]
    lanterns = "".join(lantern(x, l, c, lt, sc) for x, l, c, lt, sc in hanging)
    stars = []
    while len(stars) < 34:
        x, y = rnd.uniform(6, W - 6), rnd.uniform(56, H - 6)
        if 40 < x < W - 40 and 44 < y < H - 18:
            continue
        stars.append(sparkle(x, y, rnd.uniform(.9, 2.2), rnd.choice(["#fff7d6", "#fde68a", "#c4b5fd"])))
    tiny = "".join(f'<circle cx="{rnd.uniform(4, W - 4):.1f}" cy="{rnd.uniform(4, H - 4):.1f}" r="{rnd.uniform(.25, .55):.2f}" fill="#ffffff" opacity=".7"/>'
                   for _ in range(70))
    font = "'Palanquin Dark', sans-serif"
    body = ('<defs><linearGradient id="night" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1e1b4b"/>'
            '<stop offset=".6" stop-color="#312e81"/><stop offset="1" stop-color="#4c1d95"/></linearGradient>'
            '<linearGradient id="warmwhite" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/>'
            '<stop offset="1" stop-color="#ffe2a8"/></linearGradient></defs>'
            f'<rect width="{W}" height="{H}" fill="url(#night)"/>' + tiny + "".join(stars) + lanterns
            + text(CX, 40, "॥ शुभ विवाह ॥", font, 12, "#fde68a", extra='font-weight="700"')
            + shadowed(CX, 100, "रोहित", font, 54, "url(#warmwhite)", "rgba(10,5,40,.55)", 1.2, 1.5, extra='font-weight="700"')
            + f'<path d="M{CX - 58} 116 H{CX - 18} M{CX + 18} 116 H{CX + 58}" stroke="#fde68a" stroke-width=".6"/>'
            + text(CX, 121, "संग", font, 15, "#f9a8d4", extra='font-weight="700"')
            + shadowed(CX, 166, "बुलबुल", font, 54, "url(#warmwhite)", "rgba(10,5,40,.55)", 1.2, 1.5, extra='font-weight="700"')
            + text(CX, 197, f"{WEEKDAY_HI}, {DATE_HI_DEV}", "'Eczar', serif", 10, "#fde68a", extra='font-weight="800" letter-spacing=".3"'))
    return svg(body)


def t12_typography():
    """White page; huge रोहित / बुलबुल on the left, the date big on the right."""
    col = 226
    body = (f'<path d="{heart_path(104, 106, 9.4)}" fill="#fde4ec"/>'
            + text(18, 92, "रोहित", "'Khand', sans-serif", 80, "#e64a19", anchor="start", extra='font-weight="700"')
            + f'<path d="M20 113 H44" stroke="#c2185b" stroke-width="1"/>'
            + text(48, 117, "संग", "'Khand', sans-serif", 17, "#c2185b", anchor="start", extra='font-weight="700"')
            + text(18, 178, "बुलबुल", "'Khand', sans-serif", 80, "#3949ab", anchor="start", extra='font-weight="700"')
            + f'<rect x="{col - 12}" y="34" width="1" height="142" fill="#e0e0e0"/>'
            + text(col + 32, 60, "शुभ विवाह", "'Khand', sans-serif", 17, "#c2185b", extra='font-weight="700"')
            + text(col + 32, 122, hi_digits(str(WED.day)), "'Eczar', serif", 60, "#e64a19", extra='font-weight="800"')
            + text(col + 32, 142, hi_digits(f"फरवरी {WED.year}"), "'Eczar', serif", 13, "#3949ab", extra='font-weight="800"')
            + text(col + 32, 158, WEEKDAY_HI, "'Khand', sans-serif", 12, "#757575", extra='font-weight="600"')
            + f'<rect x="0" y="{H - 5}" width="{W / 3}" height="5" fill="#e64a19"/><rect x="{W / 3}" y="{H - 5}" width="{W / 3}" height="5" fill="#c2185b"/>'
              f'<rect x="{2 * W / 3}" y="{H - 5}" width="{W / 3}" height="5" fill="#3949ab"/>')
    return svg(body)


TEMPLATES = [t1_marigold, t2_rangoli, t3_band, t4_arch, t5_sunburst, t6_split,          # English + Hindi
             t7_shubh_labh, t8_bubbly, t9_royal, t10_lotus, t11_lanterns, t12_typography]    # all Hindi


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
    print("wrote", os.path.relpath(PNG_DIR, ROOT) + os.sep + f"template-1…{len(TEMPLATES)}.png (300 dpi)")


if __name__ == "__main__":
    main()
