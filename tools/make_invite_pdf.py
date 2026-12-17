#!/usr/bin/env python3
"""
Makes the 4-page English invitation PDF for office colleagues (A5, light warm and cool colours
matching the website).

    python tools/make_invite_pdf.py   ->  print/Rohit-Bulbul-Wedding-Invitation.pdf
                                      ->  print/Rohit-Bulbul-Website-QR.png  (the card's website QR, for stickers)

Needs Google Chrome or Microsoft Edge (prints the designed HTML to PDF) and OpenCV (QR codes).
Only the essentials are included: names, the wedding date, the reception & dinner, venue,
travel and the website. Edit the text below and run again.
"""
import math
import os
import re
import subprocess
import sys
import tempfile

import cv2

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import build as B  # noqa: E402  (reuses the site's icons, fonts and venue data)

ROOT = B.ROOT
OUT = os.path.join(ROOT, "print", "Rohit-Bulbul-Wedding-Invitation.pdf")
QR_PNG = os.path.join(ROOT, "print", "Rohit-Bulbul-Website-QR.png")
ASSETS = "file:///" + ROOT.replace("\\", "/").replace(" ", "%20") + "/assets/"

SITE = "rohitwedsbulbul.badiya.in"
GARDEN = B.PLACES["garden"]
MAP_URL = f"https://www.google.com/maps?q={GARDEN['lat']},{GARDEN['lng']}"   # same pin as the patrika's QR


# ------------------------------------------------------------------------------------ art
def qr_matrix(text):
    """QR modules as a 2-D array: 0 = dark, 255 = light (OpenCV adds a 2-module light border)."""
    enc = cv2.QRCodeEncoder.create() if hasattr(cv2.QRCodeEncoder, "create") else cv2.QRCodeEncoder_create()
    return enc.encode(text)


def qr_svg(text, dark="#1d3b53"):
    m = qr_matrix(text)
    n = m.shape[0]
    path = "".join(f"M{x} {y}h1v1h-1z" for y in range(n) for x in range(n) if m[y, x] == 0)
    return (f'<svg class="qr" viewBox="0 0 {n} {n}" shape-rendering="crispEdges" aria-label="QR code">'
            f'<rect width="{n}" height="{n}" fill="#fff"/><path d="{path}" fill="{dark}"/></svg>')


def petal(r1, r2, w):
    a = r1 + (r2 - r1) * 0.28
    b = r2 - (r2 - r1) * 0.22
    return (f"M0,{-r1:.1f} C{w:.1f},{-a:.1f} {w * .62:.1f},{-b:.1f} 0,{-r2:.1f} "
            f"C{-w * .62:.1f},{-b:.1f} {-w:.1f},{-a:.1f} 0,{-r1:.1f}Z")


def rangoli(palette):
    """A colourful rangoli / lotus motif as inline SVG (viewBox -100..100)."""
    rings = [(56, 98, 15, 20, palette[0]), (40, 74, 13, 16, palette[1]), (22, 52, 11, 12, palette[2]), (8, 30, 8, 8, palette[3])]
    out = []
    for idx, (r1, r2, w, n, col) in enumerate(rings):
        d = petal(r1, r2, w)
        inner = petal(r1 + (r2 - r1) * .3, r2 - (r2 - r1) * .2, w * .4)
        for i in range(n):
            ang = 360 / n * i + (180 / n if idx % 2 else 0)
            out.append(f'<path d="{d}" fill="{col}" stroke="#fff" stroke-opacity=".55" stroke-width="1.1" transform="rotate({ang:.1f})"/>')
            out.append(f'<path d="{inner}" fill="#fff" fill-opacity=".35" transform="rotate({ang:.1f})"/>')
    for i in range(24):
        a = 2 * math.pi * i / 24
        out.append(f'<circle cx="{100 * math.cos(a):.1f}" cy="{100 * math.sin(a):.1f}" r="2.6" fill="{palette[4]}"/>')
    out.append(f'<circle r="9" fill="{palette[4]}" stroke="#fff" stroke-width="1.5"/><circle r="3.5" fill="#fff"/>')
    return f'<svg viewBox="-106 -106 212 212" aria-hidden="true">{"".join(out)}</svg>'


def mandala(color):
    """The site's mandala drawing recoloured for a page, inline so it stays vector in the PDF."""
    with open(os.path.join(ROOT, "assets", "mandala.svg"), encoding="utf-8") as f:
        svg = f.read().replace("#f3d78f", color)
    return f'<div class="mandala" aria-hidden="true">{svg[svg.index("<svg"):]}</div>'


_defined_tiles = set()


def strip(name, cls, n=7):
    """A repeating border (garland, string lights) as inline vector SVG, one tile centred like the
    site's `repeat-x`. A repeating CSS background would be printed as a blurry bitmap."""
    with open(os.path.join(ROOT, "assets", name + ".svg"), encoding="utf-8") as f:
        src = f.read()
    w, h = map(int, re.search(r'viewBox="0 0 (\d+) (\d+)"', src).groups())
    sid = "tile-" + name
    defs = ""
    if sid not in _defined_tiles:          # define the tile once; later strips reuse it
        _defined_tiles.add(sid)
        inner = src[src.index(">", src.index("<svg")) + 1:src.rindex("</svg>")]
        defs = f'<defs><symbol id="{sid}" viewBox="0 0 {w} {h}">{inner}</symbol></defs>'
    uses = "".join(f'<use href="#{sid}" x="{i * w}" width="{w}" height="{h}"/>' for i in range(n))
    return (f'<svg class="{cls}" viewBox="0 0 {w * n} {h}" preserveAspectRatio="xMidYMin slice" '
            f'aria-hidden="true">{defs}{uses}</svg>')


RANGOLI_A = rangoli(["#e84a8a", "#f59e0b", "#14b8a6", "#fcd34d", "#8b5cf6"])
RANGOLI_B = rangoli(["#f97316", "#e84a8a", "#fcd34d", "#22c55e", "#dc2626"])
RANGOLI_C = rangoli(["#14b8a6", "#fcd34d", "#e84a8a", "#f59e0b", "#7c3aed"])

ARCH = '''<svg class="arch" viewBox="0 0 100 140" preserveAspectRatio="none" aria-hidden="true">
  <path d="M6 139V54C6 31 31 22 50 3C69 22 94 31 94 54V139Z" fill="rgba(255,255,255,.5)" stroke="#f2a46d" stroke-width=".7"/>
  <path d="M9.5 136V55.5C9.5 34.5 32.5 25.5 50 8C67.5 25.5 90.5 34.5 90.5 55.5V136Z" fill="none" stroke="#f2a46d" stroke-width=".25" stroke-dasharray="1 1.2"/>
</svg>'''

RINGS = '''<svg class="rings" viewBox="0 0 120 80" aria-hidden="true">
  <circle cx="44" cy="44" r="24" fill="none" stroke="#2a9d8f" stroke-width="5"/>
  <circle cx="76" cy="44" r="24" fill="none" stroke="#f2a46d" stroke-width="5"/>
  <path d="M76,14 l6,-8 l6,8 l-6,6z" fill="#ffd9bc" stroke="#e76f51" stroke-width="1.5"/></svg>'''

THEME_LAGNA = "--ac:#ffb703;--ac2:#ff7b00;--soft:#ffd29d;--t3:#2b0004"
THEME_THALI = "--ac:#d4a017;--ac2:#f3d78f;--soft:#a87a2a;--t3:#5c0f1c"

CSS = f'''
/* Light theme, matching the website: warm ivory / peach with cool sky, mint and lavender;
   ocean ink for text, teal-to-ocean names, coral accents, apricot borders. */
@page {{ size: 148mm 210mm; margin: 0; }}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; padding: 0; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
body {{ font-family: 'Poppins', sans-serif; color: #2c3e50; font-variant-numeric: lining-nums; }}
.page {{ position: relative; width: 148mm; height: 210mm; overflow: hidden; isolation: isolate; break-after: page; text-align: center; }}
.page:last-child {{ break-after: auto; }}
.script {{ font-family: 'Great Vibes', cursive; font-weight: 400; }}
.serif {{ font-family: 'Cormorant Garamond', serif; }}
.toran {{ position: absolute; top: 0; left: 0; display: block; width: 100%; height: 21mm; z-index: 3; }}
.lights {{ position: absolute; top: 0; left: 0; display: block; width: 100%; height: 15mm; z-index: 3; }}
.mandala {{ position: absolute; left: 50%; top: 50%; width: 200mm; aspect-ratio: 1; transform: translate(-50%, -50%); opacity: .12; z-index: -1; }}
.mandala svg {{ display: block; width: 100%; height: 100%; }}
.rg {{ position: absolute; z-index: 1; }}
.rg svg {{ width: 100%; height: 100%; display: block; }}
.flourish {{ display: block; width: 46mm; margin: 2.5mm auto; }}
.ico {{ display: block; overflow: visible; }}
.ico .a {{ fill: var(--ac); }} .ico .b {{ fill: var(--ac2); }} .ico .s {{ fill: var(--soft); }} .ico .d {{ fill: var(--t3); }}
.ico .k {{ fill: none; stroke: var(--soft); stroke-width: 2.5; stroke-linecap: round; }}
.ico .kd {{ fill: none; stroke: var(--t3); stroke-width: 2; stroke-linecap: round; opacity: .8; }}
.ico .br {{ fill: #8d5524; }} .ico .f1 {{ fill: #ff7a00; }} .ico .f2 {{ fill: #ffc23d; }} .ico .f3 {{ fill: #fff4c7; }}
.ico .mg {{ fill: #f59e0b; stroke: #c2410c; stroke-width: 2; stroke-dasharray: 2.2 1.3; }}
.ico .my {{ fill: #fcd34d; stroke: #d97706; stroke-width: 2; stroke-dasharray: 2.2 1.3; }}
.ico .kum {{ fill: #d00000; }}

/* ---------- page 1: cover (warm ivory glow, sky edges) ---------- */
.p1 {{ color: #1d3b53; background: radial-gradient(ellipse at 50% 42%, #fffaf2 0%, #e6f4fb 58%, #cfe6f3 100%); }}
.p1 .mandala {{ opacity: .1; }}
.p1 .arch {{ position: absolute; left: 50%; top: 27mm; width: 108mm; height: 158mm; transform: translateX(-50%); z-index: 0; }}
.p1 .inner {{ position: absolute; left: 22mm; right: 22mm; top: 58mm; z-index: 2; }}
.p1 .om {{ font-family: 'Tiro Devanagari Hindi', serif; font-size: 9pt; color: #2a7f8f; margin: 0 0 3mm; }}
.p1 .eyebrow {{ font-size: 6.6pt; letter-spacing: .32em; text-transform: uppercase; color: #2a7f8f; margin: 0; }}
.p1 .nm {{ display: block; width: 94mm; height: 28.2mm; margin: 0 auto; overflow: visible; }}
.p1 .amp {{ display: block; font: italic 500 20pt/1 'Cormorant Garamond', serif; color: #e76f51; margin: -2.5mm 0 -3mm; }}
.p1 .married {{ font: italic 500 15pt/1.3 'Cormorant Garamond', serif; margin: 3mm 0 0; color: #1d3b53; }}
.p1 .when {{ font: 500 13pt/1.2 'Poppins', sans-serif; letter-spacing: .34em; margin: 1mm 0 0; color: #c8502c; }}
.p1 .where {{ font-size: 6.8pt; letter-spacing: .26em; text-transform: uppercase; color: #2a7f8f; margin: 2mm 0 0; }}
.p1 .tag {{ position: absolute; left: 0; right: 0; bottom: 9mm; font-size: 7pt; letter-spacing: .2em; color: #1f4e6b; z-index: 2; }}

/* ---------- page 2: invitation (ivory, peach and sky corners) ---------- */
.p2 {{ background: radial-gradient(circle at 0 0, #ffe3cc, transparent 45%), radial-gradient(circle at 100% 100%, #d6ecf8, transparent 45%), #fffaf4; }}
.p2 .frame {{ position: absolute; left: 7mm; top: 7mm; width: 134mm; height: 196mm; z-index: 0; }}
.p2 .mandala {{ opacity: .16; width: 150mm; }}
.p2 .emblem {{ width: 20mm; height: 20mm; margin: 0 auto; }}
.p2 .emblem svg {{ width: 100%; height: 100%; }}
.p2 .content {{ position: absolute; z-index: 2; left: 19mm; right: 19mm; top: 14mm; bottom: 14mm; display: flex; flex-direction: column; justify-content: center; align-items: center; }}
.p2 .content > * {{ flex: none; }}
.p2 h1 {{ margin: 3mm 0 0; font: 400 36pt/1.1 'Great Vibes', cursive; color: #c8502c; }}
.p2 .lead {{ font: 500 12.5pt/1.5 'Cormorant Garamond', serif; color: #2c3e50; margin: 1mm 0 3mm; }}
.p2 .name {{ display: block; font: 400 42pt/1.1 'Great Vibes', cursive; color: #1f4e6b; }}
.p2 .rings {{ display: block; width: 17mm; margin: .5mm auto; }}
.p2 .close {{ font: 500 12pt/1.5 'Cormorant Garamond', serif; margin: 4mm 0 0; }}
.p2 .pill {{ display: inline-block; margin: 4.5mm 0 0; padding: 2mm 5mm; border-radius: 99mm; color: #fff; font-size: 7.6pt; letter-spacing: .06em;
            background: linear-gradient(90deg, #2a9d8f, #1f6f8b); }}
.p2 .with {{ font: italic 500 12pt/1.3 'Cormorant Garamond', serif; margin: 6mm 0 0; color: #5d6d7e; }}
.p2 .fam {{ font: 600 14pt/1.3 'Cormorant Garamond', serif; color: #1f4e6b; margin: .5mm 0 0; }}

/* ---------- page 3: celebrations (blush and lavender) ---------- */
.p3 {{ color: #1d3b53; background: radial-gradient(ellipse at 50% 38%, #fffafc 0%, #f6efff 55%, #e7e4fb 100%); }}
.p3 .head {{ position: relative; z-index: 2; padding-top: 20mm; }}
.p3 h2, .p4 h2 {{ margin: 0; font: 600 25pt/1.1 'Cormorant Garamond', serif; color: #1f4e6b; }}
.p3 .sub, .p4 .sub {{ margin: .5mm 0 0; font: 400 19pt/1.2 'Great Vibes', cursive; color: #d9607a; }}
.card {{ position: relative; z-index: 2; margin: 0 12mm; border-radius: 5mm; text-align: left; }}
.wed {{ display: flex; align-items: center; gap: 5mm; margin-top: 6mm; padding: 4.5mm 6mm; background: rgba(255,255,255,.75); border: .3mm solid rgba(139,124,246,.35); }}
.wed .ico {{ width: 21mm; height: 21mm; flex: none; }}
.ev-k {{ margin: 0; font-size: 6.6pt; letter-spacing: .24em; text-transform: uppercase; color: #2a7f8f; }}
.ev-t {{ margin: .5mm 0 0; font: 600 17pt/1.15 'Cormorant Garamond', serif; color: #1f4e6b; }}
.ev-h {{ margin: 0; font: 400 15pt/1.1 'Great Vibes', cursive; color: #c8502c; }}
.ev-d {{ margin: 1.2mm 0 0; font-size: 8.6pt; }}
.rec {{ margin-top: 5mm; padding: 5.5mm 7mm 5mm; color: #2c3e50; background: #fffdf9; border: .7mm solid #f2a46d; box-shadow: 0 0 0 1.4mm rgba(242,164,109,.25); }}
.rec .top {{ display: flex; align-items: center; gap: 4mm; }}
.rec .ico {{ width: 20mm; height: 20mm; flex: none; }}
.rec .ev-k {{ color: #c2602e; }}
.rec .ev-t {{ font-size: 21pt; color: #1f4e6b; }}
.rec .ev-h {{ color: #2a7f8f; font-size: 17pt; }}
.facts {{ list-style: none; margin: 4mm 0 0; padding: 0; display: grid; gap: 2.2mm; }}
.facts li {{ display: flex; align-items: center; gap: 3mm; font-size: 9.2pt; line-height: 1.35; }}
.facts li b {{ font-weight: 600; color: #1f4e6b; }}
.fi {{ display: grid; place-items: center; width: 7.5mm; height: 7.5mm; flex: none; border-radius: 50%; color: #fff; background: linear-gradient(135deg, #2a9d8f, #1f6f8b); }}
.fi svg {{ width: 4.2mm; height: 4.2mm; }}
.sched {{ list-style: none; margin-top: 5mm; padding: 2.5mm 3mm; background: rgba(255,255,255,.8); border: .3mm solid rgba(139,124,246,.35); }}
.row {{ display: flex; align-items: center; gap: 3mm; padding: 1.6mm 2mm; border-radius: 3mm; }}
.row + .row {{ margin-top: .8mm; }}
.row.hl {{ background: #fff3ea; }}
.dchip {{ flex: none; display: grid; place-items: center; width: 13mm; padding: 1mm 0 1.1mm; border-radius: 2.6mm; line-height: 1; }}
.dchip b {{ font: 600 14pt/1 'Cormorant Garamond', serif; }}
.dchip i {{ font: normal 500 5.2pt/1 'Poppins', sans-serif; letter-spacing: .04em; margin-top: .6mm; opacity: .9; }}
.ricon {{ flex: none; width: 9.5mm; height: 9.5mm; }}
.ricon .ico {{ width: 100%; height: 100%; }}
.rtxt {{ flex: 1; display: flex; flex-direction: column; text-align: left; }}
.rname {{ font: 600 12.5pt/1.15 'Cormorant Garamond', serif; color: #1f4e6b; }}
.rtag {{ font-size: 7pt; line-height: 1.3; color: #5d6d7e; }}
.rbadge {{ flex: none; padding: .8mm 2.4mm; border-radius: 99mm; font-size: 5.8pt; letter-spacing: .08em; text-transform: uppercase; color: #fff;
          background: linear-gradient(90deg, #ef7d57, #f4a261); }}
a {{ color: inherit; text-decoration: none; }}
.lnk {{ text-decoration: underline; text-decoration-color: rgba(42,127,143,.55); text-underline-offset: .7mm; }}

/* ---------- page 4: venue & travel (mint and sky) ---------- */
.p4 {{ color: #1d3b53; background: radial-gradient(ellipse at 50% 38%, #f7fffc 0%, #e4f6f1 56%, #d3ebf4 100%); }}
.p4 .head {{ position: relative; z-index: 2; padding-top: 23mm; }}
.p4 .sub {{ color: #2a9d8f; }}
.venue {{ display: flex; align-items: center; gap: 5mm; margin-top: 6mm; padding: 5mm 6mm; color: #1d3b53; background: #fffdf9; border: .6mm solid #f2a46d; }}
.venue .vt {{ flex: 1; }}
.venue .ev-k {{ color: #2a7f8f; }}
.venue .ev-t {{ color: #1f4e6b; font-size: 18pt; }}
.venue .addr {{ margin: 1mm 0 0; font-size: 8.4pt; line-height: 1.45; }}
.venue .maplink {{ display: block; margin-top: 2mm; font-size: 7.4pt; font-weight: 500; color: #1f6f8b; }}
.venue .chip {{ display: inline-block; margin-top: 2.5mm; padding: 1mm 3mm; border-radius: 99mm; font-size: 7pt; color: #fff; background: #e76f51; }}
.qrbox {{ display: block; flex: none; width: 27mm; text-align: center; }}
.qr {{ display: block; width: 27mm; height: 27mm; border-radius: 2mm; }}
.qrbox span {{ display: block; margin-top: 1mm; font-size: 6.4pt; letter-spacing: .08em; text-transform: uppercase; color: #2a7f8f; }}
.travel {{ display: grid; grid-template-columns: 1fr 1fr; gap: 4mm; margin: 5mm 12mm 0; position: relative; z-index: 2; }}
.tv {{ padding: 4.5mm 4mm; border-radius: 5mm; background: rgba(255,255,255,.78); border: .3mm solid rgba(42,157,143,.3); }}
.tv .fi {{ margin: 0 auto 2mm; width: 9mm; height: 9mm; background: linear-gradient(135deg, #ffb38a, #e76f51); color: #fff; }}
.tv .fi svg {{ width: 5mm; height: 5mm; }}
.tv-k {{ margin: 0; font: 600 12.5pt/1.2 'Cormorant Garamond', serif; color: #1f4e6b; }}
.tv-v {{ margin: 1mm 0 0; font-size: 7.8pt; line-height: 1.45; }}
.web {{ display: flex; align-items: center; gap: 5mm; margin-top: 5mm; padding: 4.5mm 6mm; background: rgba(255,255,255,.7); border: .3mm dashed #2a9d8f; }}
.web .wt {{ flex: 1; }}
.web .ev-k {{ color: #2a7f8f; }}
.web .url {{ margin: 1mm 0 0; font: 600 11.5pt/1.2 'Poppins', sans-serif; color: #c8502c; }}
.web .note {{ margin: 1mm 0 0; font-size: 7.6pt; opacity: .85; }}
.p4 .bye {{ position: absolute; left: 0; right: 0; bottom: 9mm; z-index: 2; }}
.p4 .bye p {{ margin: 0; }}
.p4 .bye .s1 {{ font: 400 21pt/1.2 'Great Vibes', cursive; color: #1f4e6b; }}
.p4 .bye .s2 {{ font-size: 7pt; letter-spacing: .22em; color: #2a7f8f; margin-top: 1mm; }}
'''


def page1():
    return f'''
<section class="page p1">
  {strip("toran", "toran")}
  {mandala("#2a7f8f")}
  <div class="rg" style="left:-30mm;bottom:-30mm;width:72mm;height:72mm">{RANGOLI_A}</div>
  <div class="rg" style="right:-30mm;bottom:-30mm;width:72mm;height:72mm">{RANGOLI_B}</div>
  {ARCH}
  <div class="inner">
    <p class="om">॥ श्री गणेशाय नमः ॥</p>
    <p class="eyebrow">Together with their families</p>
    <svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
      <linearGradient id="gold" x1="0" y1="0" x2="0" y2="1"><stop offset=".1" stop-color="#45bfae"/><stop offset=".55" stop-color="#1f7f8f"/><stop offset=".95" stop-color="#1d4e6b"/></linearGradient></defs></svg>
    <svg class="nm" viewBox="0 0 400 120" role="img" aria-label="Rohit"><text x="200" y="90" text-anchor="middle" font-family="Great Vibes, cursive" font-size="102" fill="url(#gold)">Rohit</text></svg>
    <span class="amp">&amp;</span>
    <svg class="nm" viewBox="0 0 400 120" role="img" aria-label="Bulbul"><text x="200" y="90" text-anchor="middle" font-family="Great Vibes, cursive" font-size="102" fill="url(#gold)">Bulbul</text></svg>
    <p class="married">are getting married</p>
    <img class="flourish" src="{ASSETS}flourish.svg" alt="">
    <p class="when">16 FEBRUARY 2027</p>
    <p class="where">Makdon · Ujjain · Madhya Pradesh</p>
  </div>
  <p class="tag">#ROHITWEDSBULBUL</p>
</section>'''


def page2():
    return f'''
<section class="page p2">
  {mandala("#f2a46d")}
  <svg class="frame" viewBox="0 0 134 196" preserveAspectRatio="none" aria-hidden="true"><defs>
    <linearGradient id="fg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#e76f51"/><stop offset=".3" stop-color="#f4a261"/>
      <stop offset=".6" stop-color="#2a9d8f"/><stop offset=".85" stop-color="#5aa9e6"/><stop offset="1" stop-color="#e76f51"/></linearGradient></defs>
    <rect x=".8" y=".8" width="132.4" height="194.4" fill="none" stroke="url(#fg)" stroke-width="1.6"/>
    <rect x="3.2" y="3.2" width="127.6" height="189.6" fill="none" stroke="#f2a46d" stroke-width=".3"/></svg>
  <div class="rg" style="left:1mm;top:1mm;width:24mm;height:24mm">{RANGOLI_A}</div>
  <div class="rg" style="right:1mm;top:1mm;width:24mm;height:24mm">{RANGOLI_C}</div>
  <div class="rg" style="left:1mm;bottom:1mm;width:24mm;height:24mm">{RANGOLI_C}</div>
  <div class="rg" style="right:1mm;bottom:1mm;width:24mm;height:24mm">{RANGOLI_A}</div>
  <div class="content">
    <div class="emblem">{RANGOLI_B}</div>
    <h1>You're Invited</h1>
    <img class="flourish" src="{ASSETS}flourish.svg" alt="">
    <p class="lead">With joy in our hearts and the blessings of our elders,<br>we warmly invite you to celebrate the wedding of</p>
    <span class="name">Rohit</span>
    {RINGS}
    <span class="name">Bulbul</span>
    <p class="close">Your presence and good wishes will make<br>our celebration complete.</p>
    <span class="pill">RECEPTION &amp; DINNER · THURSDAY, 18 FEBRUARY 2027</span>
    <p class="with">With love,</p>
    <p class="fam">The Badiya Family</p>
  </div>
</section>'''


SCHEDULE = ["mandap-chhaya", "ghar-vivah", "shubh-lagna", "sangeet", "ashirwad-samaroh"]   # 14-18 Feb
HIGHLIGHT = {"shubh-lagna": "The wedding", "ashirwad-samaroh": "Reception"}


def schedule_rows():
    rows = []
    for slug in SCHEDULE:
        ev = B.by_slug(slug)
        d, t = B.d_of(ev), B.THEMES[slug]
        icon_vars = f"--ac:{t['ac']};--ac2:{t['ac2']};--soft:{t['soft']};--t3:{t['t3']}"
        tag = f'<span class="rbadge">{HIGHLIGHT[slug]}</span>' if slug in HIGHLIGHT else ""
        rows.append(f'''<li class="row{' hl' if slug in HIGHLIGHT else ''}">
      <span class="dchip" style="background:linear-gradient(160deg,{t['t1']},{t['t2']});color:{t['hink']}"><b>{d.day}</b><i>{d:%b} · {d:%a}</i></span>
      <span class="ricon" style="{icon_vars}">{B.icon_svg(ev["icon"])}</span>
      <span class="rtxt"><span class="rname">{B.E(ev["en"])}</span><span class="rtag">{B.E(ev["tag_en"])}</span></span>
      {tag}
    </li>''')
    return "\n    ".join(rows)


def page3():
    return f'''
<section class="page p3">
  {strip("lights-color", "lights")}
  {mandala("#8b7cf6")}
  <div class="rg" style="left:-26mm;top:120mm;width:52mm;height:52mm;opacity:.9">{RANGOLI_B}</div>
  <div class="rg" style="right:-26mm;top:60mm;width:52mm;height:52mm;opacity:.9">{RANGOLI_C}</div>
  <div class="head">
    <h2>The Celebrations</h2>
    <p class="sub">join us as two hearts become one</p>
  </div>
  <ol class="card sched">
    {schedule_rows()}
  </ol>
  <div class="card rec">
    <div class="top">
      <div style="{THEME_THALI}">{B.icon_svg("thali")}</div>
      <div>
        <p class="ev-k">Reception &amp; Dinner</p>
        <p class="ev-t">Ashirwad Samaroh</p>
        <p class="ev-h">blessings &amp; celebration</p>
      </div>
    </div>
    <ul class="facts">
      <li><span class="fi">{B.CAL_SVG}</span><span><b>Thursday, 18 February 2027</b></span></li>
      <li><span class="fi">{B.CLOCK_SVG}</span><span>4:00 PM onwards</span></li>
      <li><span class="fi">{B.PIN_SVG}</span><span><a class="lnk" href="{GARDEN['link']}">{GARDEN['en']}</a><br>District Ujjain, Madhya Pradesh</span></li>
    </ul>
  </div>
</section>'''


def page4():
    return f'''
<section class="page p4">
  {strip("toran", "toran")}
  {mandala("#2a9d8f")}
  <div class="head">
    <h2>Venue &amp; Travel</h2>
    <p class="sub">find your way to us</p>
  </div>
  <div class="card venue">
    <div class="vt">
      <p class="ev-k">Reception venue</p>
      <p class="ev-t">Shri Vaidev Garden</p>
      <p class="addr">Makdon, District Ujjain<br>Madhya Pradesh, India</p>
      <span class="chip">Thu, 18 Feb · 4:00 PM onwards</span>
      <a class="maplink lnk" href="{GARDEN['link']}">Open in Google Maps ↗</a>
    </div>
    <a class="qrbox" href="{MAP_URL}">{qr_svg(MAP_URL, "#0b3b33")}<span>Scan or tap for map</span></a>
  </div>
  <div class="travel">
    <div class="tv"><span class="fi">{B.PLANE_SVG}</span><p class="tv-k">By Air</p>
      <p class="tv-v">Nearest airport:<br>Devi Ahilya Bai Holkar Airport, Indore</p></div>
    <div class="tv"><span class="fi">{B.BUS_SVG}</span><p class="tv-k">By Road</p>
      <p class="tv-v">Makdon is about<br>2 hours from Ujjain by bus</p></div>
  </div>
  <div class="card web">
    <a class="qrbox" href="https://{SITE}">{qr_svg("https://" + SITE)}<span>Scan or tap to open</span></a>
    <div class="wt">
      <p class="ev-k">Wedding website</p>
      <p class="url"><a class="lnk" href="https://{SITE}">{SITE}</a></p>
      <p class="note">Directions, live updates and the photo album after the wedding.</p>
    </div>
  </div>
  <div class="bye">
    <p class="s1">We look forward to celebrating with you!</p>
    <p class="s2">ROHIT &amp; BULBUL · #ROHITWEDSBULBUL</p>
  </div>
</section>'''


def save_qr_png(text=None, path=QR_PNG, dark="#1d3b53", px=48, quiet=4):
    """The card's website QR as a large PNG for printed stickers: same code and colour, white rounded
    square, a 4-module white margin (scans reliably on any surface), 300 dpi."""
    from PIL import Image, ImageDraw
    m = qr_matrix(text or "https://" + SITE)
    ys, xs = (m == 0).nonzero()
    m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]            # drop OpenCV's own border
    n = m.shape[0] + 2 * quiet
    size = n * px
    rgb = tuple(int(dark[i:i + 2], 16) for i in (1, 3, 5))
    img = Image.new("RGBA", (size, size), (255, 255, 255, 255))
    d = ImageDraw.Draw(img)
    for y, x in zip(*(m == 0).nonzero()):
        d.rectangle([(x + quiet) * px, (y + quiet) * px, (x + quiet + 1) * px - 1, (y + quiet + 1) * px - 1], fill=rgb)
    mask = Image.new("L", (size, size), 0)                            # rounded corners, as on the card
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size - 1, size - 1], radius=round(size * 2 / 27), fill=255)
    img.putalpha(mask)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, dpi=(300, 300), optimize=True)
    print("wrote", os.path.relpath(path, ROOT), f"({size} x {size} px, {size / 300 * 2.54:.1f} cm at 300 dpi)")


def main():
    html_doc = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>Rohit &amp; Bulbul · Wedding Invitation</title>
<link href="{B.FONTS.replace('display=swap', 'display=block')}" rel="stylesheet">
<style>{CSS}</style></head><body>
{page1()}{page2()}{page3()}{page4()}
</body></html>'''
    browser = B.find_browser()
    if not browser:
        sys.exit("Chrome/Edge not found.")
    tmp = tempfile.mkdtemp()
    src = os.path.join(tmp, "invitation.html")
    with open(src, "w", encoding="utf-8") as f:
        f.write(html_doc)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    subprocess.run([browser, "--headless=new", "--disable-gpu", "--allow-file-access-from-files",
                    "--no-pdf-header-footer", "--print-to-pdf-no-header", "--virtual-time-budget=12000",
                    f"--print-to-pdf={OUT}", "file:///" + src.replace("\\", "/")],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
    print("wrote", os.path.relpath(OUT, ROOT), f"({os.path.getsize(OUT) / 1e6:.1f} MB)")
    save_qr_png()


if __name__ == "__main__":
    main()
