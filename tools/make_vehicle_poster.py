#!/usr/bin/env python3
"""
A4 landscape poster for the wedding vehicles: "Rohit weds Bulbul" on one colourful page.

    python tools/make_vehicle_poster.py
      -> print/Rohit-Bulbul-Vehicle-Poster.pdf  (vector, for printing)
      -> print/Rohit-Bulbul-Vehicle-Poster.png  (300 dpi, for print shops / WhatsApp)

Made to be read from a distance: big names, strong contrast. Reuses the invitation PDF's garland,
rangolis and mandala (tools/make_invite_pdf.py). Needs Chrome or Edge, and PyMuPDF for the PNG.
"""
import os
import subprocess
import sys
import tempfile

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import build as B             # noqa: E402  fonts, browser lookup, wedding date
import make_invite_pdf as P   # noqa: E402  garland strip, rangolis, mandala

ROOT = B.ROOT
OUT = os.path.join(ROOT, "print", "Rohit-Bulbul-Vehicle-Poster.pdf")
PNG = OUT[:-4] + ".png"

WED = B.d_of(B.by_slug(B.WEDDING_SLUG))                     # 16 Feb 2027
DATE_EN = f"{WED.day} {WED:%B} {WED.year}"
DATE_HI = f"{WED.day} {B.MONTHS_HI[WED.month - 1]} {WED.year}"

CSS = '''
@page { size: 297mm 210mm; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.poster {
  position: relative; width: 297mm; height: 210mm; overflow: hidden; isolation: isolate;
  text-align: center; color: #fff8ec; font-family: 'Poppins', sans-serif;
  background:
    radial-gradient(ellipse at 50% 52%, rgba(255, 255, 255, .16), transparent 58%),
    linear-gradient(115deg, #0e7c86 0%, #2b4f9e 30%, #7b3fa0 56%, #d6336c 80%, #f2784b 100%);
}
.toran { position: absolute; top: 0; left: 0; display: block; width: 100%; height: 24mm; z-index: 3; }
.mandala { position: absolute; left: 50%; top: 54%; width: 230mm; aspect-ratio: 1; transform: translate(-50%, -50%); opacity: .13; z-index: 0; }
.mandala svg { display: block; width: 100%; height: 100%; }
.rg { position: absolute; z-index: 1; }
.rg svg { display: block; width: 100%; height: 100%; }
.content { position: absolute; left: 0; right: 0; top: 27mm; bottom: 12mm; z-index: 2;
           display: flex; flex-direction: column; align-items: center; justify-content: center; }
.om { margin: 0; font: 13pt/1.2 'Tiro Devanagari Hindi', serif; color: #ffe2a8; letter-spacing: .04em; }
.shubh { margin: 2mm 0 0; font: 400 30pt/1.15 'Yatra One', serif; color: #ffd27a; letter-spacing: .02em; }
.names { display: block; width: 286mm; height: 70mm; margin: -3mm 0 -4mm; overflow: visible; }
.hindi { margin: 0; font: 400 29pt/1.25 'Yatra One', serif; color: #fff8ec; }
.hindi span { font-size: .62em; color: #ffd27a; }
.flourish { display: block; width: 60mm; margin: 2.5mm auto 3mm; }
.date { display: inline-block; padding: 2.6mm 9mm; border-radius: 99mm; font: 600 17pt/1.2 'Poppins', sans-serif;
        letter-spacing: .14em; color: #5a1840; background: linear-gradient(90deg, #ffe8b0, #ffc86b);
        box-shadow: 0 2mm 6mm rgba(30, 10, 50, .3); }
.date small { display: inline-block; margin-left: 4mm; padding-left: 4mm; border-left: .4mm solid rgba(90, 24, 64, .35);
              font: 400 15pt/1.2 'Tiro Devanagari Hindi', serif; letter-spacing: 0; }
.tag { position: absolute; left: 0; right: 0; bottom: 6mm; z-index: 2; margin: 0; font-size: 9pt; letter-spacing: .32em; color: #ffe2a8; }
'''

# Big names as SVG text (vector in the PDF, cream-to-gold fill with a soft dark copy behind for depth)
NAMES = '''<svg class="names" viewBox="0 0 1220 300" role="img" aria-label="Rohit weds Bulbul">
  <defs><linearGradient id="ng" x1="0" y1="0" x2="0" y2="1">
    <stop offset=".1" stop-color="#ffffff"/><stop offset=".55" stop-color="#ffe9c7"/><stop offset=".95" stop-color="#ffc35c"/></linearGradient></defs>
  <g font-family="Great Vibes, cursive" font-size="196" text-anchor="middle">
    <text x="285" y="214" fill="rgba(25,8,45,.32)" transform="translate(7 9)">Rohit</text>
    <text x="938" y="214" fill="rgba(25,8,45,.32)" transform="translate(7 9)">Bulbul</text>
    <text x="285" y="214" fill="url(#ng)">Rohit</text>
    <text x="938" y="214" fill="url(#ng)">Bulbul</text>
  </g>
  <text x="578" y="182" text-anchor="middle" font-family="Cormorant Garamond, serif" font-style="italic"
        font-weight="600" font-size="58" letter-spacing="5" fill="#ffd27a">weds</text>
</svg>'''


def poster():
    return f'''
<section class="poster">
  {P.strip("toran", "toran", n=11)}
  {P.mandala("#ffffff")}
  <div class="rg" style="left:-38mm;bottom:-40mm;width:105mm;height:105mm">{P.RANGOLI_A}</div>
  <div class="rg" style="right:-38mm;bottom:-40mm;width:105mm;height:105mm">{P.RANGOLI_B}</div>
  <div class="rg" style="left:-22mm;top:34mm;width:50mm;height:50mm;opacity:.95">{P.RANGOLI_C}</div>
  <div class="rg" style="right:-22mm;top:34mm;width:50mm;height:50mm;opacity:.95">{P.RANGOLI_C}</div>
  <div class="content">
    <p class="om">॥ श्री गणेशाय नमः ॥</p>
    <p class="shubh">शुभ विवाह</p>
    {NAMES}
    <p class="hindi">रोहित <span>संग</span> बुलबुल</p>
    <img class="flourish" src="{P.ASSETS}flourish.svg" alt="">
    <span class="date">{DATE_EN.upper()}<small>{DATE_HI}</small></span>
  </div>
  <p class="tag">#ROHITWEDSBULBUL</p>
</section>'''


def main():
    doc = f'''<!DOCTYPE html><html lang="hi"><head><meta charset="utf-8">
<title>Rohit weds Bulbul · vehicle poster</title>
<link href="{B.FONTS.replace('display=swap', 'display=block')}" rel="stylesheet">
<style>{CSS}</style></head><body>{poster()}</body></html>'''
    browser = B.find_browser()
    if not browser:
        sys.exit("Chrome/Edge not found.")
    src = os.path.join(tempfile.mkdtemp(), "poster.html")
    with open(src, "w", encoding="utf-8") as f:
        f.write(doc)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    subprocess.run([browser, "--headless=new", "--disable-gpu", "--allow-file-access-from-files",
                    "--no-pdf-header-footer", "--print-to-pdf-no-header", "--virtual-time-budget=12000",
                    f"--print-to-pdf={OUT}", "file:///" + src.replace("\\", "/")],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
    print("wrote", os.path.relpath(OUT, ROOT), f"({os.path.getsize(OUT) / 1e6:.1f} MB)")
    try:
        import pymupdf
        page = pymupdf.open(OUT)[0]
        page.get_pixmap(dpi=300).save(PNG)
        print("wrote", os.path.relpath(PNG, ROOT), f"({os.path.getsize(PNG) / 1e6:.1f} MB, 300 dpi)")
    except ImportError:
        print("(PyMuPDF not installed: skipped the PNG)")


if __name__ == "__main__":
    main()
