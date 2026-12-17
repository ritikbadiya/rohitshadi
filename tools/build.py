#!/usr/bin/env python3
"""
Builds the Rohit weds Bulbul wedding site from the data in this file.

    python tools/build.py                 writes index.html (+ one page per ceremony if MULTI_PAGE),
                                          css/themes.css, js/events-data.js and the calendar files
    python tools/build.py --placeholders  creates dummy photos for any photo file that is missing
    python tools/build.py --images        also re-renders the WhatsApp/link-preview images
                                          (--placeholders and --images need Chrome/Edge + Pillow)

Edit the DATA section below (dates, places, text, colours), run the script, then commit and push.
"""
import base64
import datetime as dt
import html
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import re
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# =====================================================================================
# DATA
# =====================================================================================

SITE_URL = "https://rohitwedsbulbul.badiya.in/"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

GROOM = {
    "hi": "रोहित", "en": "Rohit", "title_hi": "आयुष्मान",
    "lineage": [
        ("सुपौत्र", "स्व. श्री जालमसिंह जी बढ़िया", "grandson of Late Shri Jalamsingh ji Badiya"),
        ("सुपुत्र", "प. मनोहरलाल बढ़िया", "son of Shri Manoharlal Badiya"),
        ("निवासी", "माकड़ोन", "Makdon"),
    ],
}
BRIDE = {
    "hi": "बुलबुल", "en": "Bulbul", "title_hi": "आयुष्मति",
    "lineage": [
        ("सुपौत्री", "स्व. श्री हीरालाल जी पाटीदार", "granddaughter of Late Shri Hiralal ji Patidar"),
        ("सुपुत्री", "प.सा. श्री भागीरथ जी पाटीदार", "daughter of Shri Bhagirath ji Patidar"),
        ("निवासी", "लसूड़िया कुलमी (बाँध)", "Lasudiya Kulmi (Bandh)"),
    ],
}

# Sender block (प्रेषक) from the patrika, shown as one group of equals
SENDERS = [
    (["प. अनोखीलाल बढ़िया", "प. मनोहरलाल बढ़िया", "प. कमलकिशोर बढ़िया", "प. कैलाशचंद्र बढ़िया"],
     "निवासी – माकड़ोन, जिला उज्जैन (म.प्र.)",
     ["Shri Anokhilal Badiya", "Shri Manoharlal Badiya", "Shri Kamalkishor Badiya", "Shri Kailashchandra Badiya"],
     "Makdon, District Ujjain (MP)"),
]

PLACES = {
    "home": {
        "hi": "निवास स्थान, माकड़ोन", "en": "Family home, Makdon",
        "sub_hi": "जिला उज्जैन (म.प्र.)", "sub_en": "District Ujjain, Madhya Pradesh",
        # Location shared by the family for all ceremonies at home. Add "lat"/"lng" here to also
        # show an embedded map (like the garden has).
        "link": "https://maps.app.goo.gl/Mqtom5b8pBmG8JNH7",
    },
    "bride_home": {
        "hi": "श्री भागीरथ जी पाटीदार का निवास", "en": "Residence of Shri Bhagirath ji Patidar",
        "sub_hi": "लसूड़िया कुलमी (बाँध)", "sub_en": "Lasudiya Kulmi (Bandh)",
    },
    "garden": {
        "hi": "श्री वैदेव गार्डन, माकड़ोन", "en": "Shri Vaidev Garden, Makdon",
        "sub_hi": "जिला उज्जैन (म.प्र.)", "sub_en": "District Ujjain, Madhya Pradesh",
        # From the QR code printed on the patrika
        "lat": 23.5050710, "lng": 76.0816637,
        "link": "https://maps.app.goo.gl/egrfGFivVz89nwz58",
    },
}

# Colours for each page. t1/t2/t3 = hero gradient (centre -> edge), ac/ac2 = accents,
# acink = text on accent buttons, hink = hero text, soft = soft hero text/ornaments,
# surface = light section background, deep = headings on light sections.
THEMES = {
    # page-wide theme: warm light (ivory centre, coral accents) with cool sky edges and ocean ink
    "home":             dict(t1="#fffaf2", t2="#e6f4fb", t3="#cfe6f3", ac="#c8502c", ac2="#f4a261", acink="#ffffff", hink="#1d3b53", soft="#2a7f8f", surface="#fffaf4", deep="#1f4e6b"),
    "mata-poojan":      dict(t1="#b5172a", t2="#7a0c18", t3="#3d050b", ac="#ffb703", ac2="#fb8500", acink="#3d050b", hink="#fff6e6", soft="#ffd58a", surface="#fff4ec", deep="#8f1020"),
    "ganesh-poojan":    dict(t1="#ef6c1a", t2="#b8420b", t3="#5c1a04", ac="#ffe066", ac2="#ffc93c", acink="#5c1a04", hink="#fff8ec", soft="#ffe3a3", surface="#fff6ec", deep="#9a3412"),
    "haldi":            dict(t1="#ffe36e", t2="#fbbf24", t3="#ea8a0c", ac="#b9380a", ac2="#e85d04", acink="#fffbea", hink="#4a2300", soft="#7c3a03", surface="#fffbe9", deep="#92400e"),
    "mehndi":           dict(t1="#5f8a1e", t2="#3c6314", t3="#1c3209", ac="#e9a03b", ac2="#f6d365", acink="#1c3209", hink="#f7fdea", soft="#e3f2b2", surface="#f6faec", deep="#3f6212"),
    "mandap-chhaya":    dict(t1="#14917a", t2="#0b6152", t3="#03302a", ac="#ffd166", ac2="#f4a261", acink="#03302a", hink="#effffa", soft="#b8efe0", surface="#effaf6", deep="#0f5e4f"),
    "ghar-vivah":       dict(t1="#d9406f", t2="#a3204f", t3="#4f0a26", ac="#ffd166", ac2="#ff9ebb", acink="#4f0a26", hink="#fff0f5", soft="#ffd0e1", surface="#fff3f7", deep="#9d174d"),
    "shubh-lagna":      dict(t1="#c8102e", t2="#7d0011", t3="#2b0004", ac="#ffb703", ac2="#ff7b00", acink="#2b0004", hink="#fff4e0", soft="#ffd29d", surface="#fff5ef", deep="#8b0f1f"),
    "sangeet":          dict(t1="#6a1fb0", t2="#3c096c", t3="#10002b", ac="#ff5fae", ac2="#ffd166", acink="#10002b", hink="#f8f0ff", soft="#e3c8ff", surface="#f7f1ff", deep="#5b21b6"),
    "ashirwad-samaroh": dict(t1="#a32739", t2="#5c0f1c", t3="#2a050b", ac="#e9c46a", ac2="#f3d78f", acink="#3a0710", hink="#fff8ee", soft="#f3d78f", surface="#fff8ee", deep="#7b1626"),
}

# The ceremonies, in order. time=None means the patrika gives no time.
EVENTS = [
    dict(slug="mata-poojan", hi="माता पूजन", en="Mata Poojan", tag_en="Worship of the Kuldevi",
         emoji="🪔", date="2027-02-09", tithi="मिती माघ, सुदी 3", place="home",
         icon="kalash", fx="petals", fx_colors="#ffb703,#fb8500,#ffd166,#e63946", top="toran",
         about_hi="विवाह के मांगलिक कार्यों का शुभारंभ कुलदेवी एवं माता रानी के पूजन से होता है। "
                  "परिवार माँ से आशीर्वाद माँगता है कि आगे के सभी कार्य निर्विघ्न और मंगलमय रूप से सम्पन्न हों।",
         about_en="The wedding rituals begin with worship of the Kuldevi, the family goddess. The family seeks "
                  "her blessings so that every ceremony ahead is auspicious and goes smoothly."),
    dict(slug="ganesh-poojan", hi="गणेश पूजन", en="Ganesh Poojan", tag_en="Invoking Lord Ganesha",
         emoji="🙏", date="2027-02-10", tithi="मिती माघ, सुदी 4", place="home",
         icon="om", fx="petals", fx_colors="#ffd166,#ff9f1c,#ffe8a3,#f77f00", top="toran",
         about_hi="प्रथम पूज्य श्री गणेश जी का पूजन कर उन्हें विवाह का प्रथम निमंत्रण दिया जाता है — "
                  "“प्रथम निमंत्रण आपको” — ताकि विघ्नहर्ता की कृपा से सभी कार्य शुभ हों।",
         about_en="Lord Ganesha, who is worshipped first at every auspicious beginning, receives the first "
                  "invitation to the wedding, so that the remover of obstacles blesses every ceremony."),
    dict(slug="haldi", hi="हल्दी", en="Haldi", tag_en="The turmeric ceremony",
         emoji="💛", date="2027-02-12", tithi=None, place="home",
         icon="haldi", fx="petals", fx_colors="#ffd60a,#ffc300,#ff9f1c,#fff3b0", top="toran",
         about_hi="हल्दी की रस्म में परिवारजन दूल्हे को हल्दी का उबटन लगाते हैं — शुभता, निखार और "
                  "ढेर सारी हँसी-ठिठोली के साथ। पीले रंग में रंगा आँगन खुशियों से भर उठता है।",
         about_en="Family members apply turmeric paste to the groom, a bright and joyful ritual for good luck "
                  "and a radiant glow, full of laughter and colour."),
    dict(slug="mehndi", hi="मेहंदी", en="Mehndi", tag_en="The henna celebration",
         emoji="🌿", date="2027-02-13", tithi=None, place="home",
         icon="hand", fx="leaves", fx_colors="#6a994e,#a7c957,#386641,#90be6d", top="toran",
         about_hi="हाथों पर रचती मेहंदी और घर में गूँजते मंगल गीत — मेहंदी की रंगत के साथ "
                  "उत्सव का माहौल और भी रंगीन हो जाता है।",
         about_en="Hands are adorned with henna while the house fills with wedding songs. As the colour deepens, "
                  "so does the celebration."),
    dict(slug="mandap-chhaya", hi="मण्डप छाया", en="Mandap Chhaya", tag_en="Raising the wedding mandap",
         emoji="🌸", date="2027-02-14", tithi="मिती माघ, सुदी 8", place="home",
         icon="mandap", fx="leaves", fx_colors="#2d6a4f,#52b788,#95d5b2,#ffd166", top="toran",
         about_hi="आँगन में विवाह मण्डप की छाया की जाती है — आम के पत्तों और फूलों से सजा मण्डप "
                  "आगे होने वाले सभी वैवाहिक संस्कारों का साक्षी बनता है।",
         about_en="The wedding mandap is raised in the courtyard and decorated with mango leaves and flowers. "
                  "It shelters the sacred rites that follow."),
    dict(slug="ghar-vivah", hi="घर विवाह", en="Ghar Vivah", tag_en="Wedding rites at home",
         emoji="🏡", date="2027-02-15", tithi="मिती माघ, सुदी 9", place="home",
         icon="house", fx="petals", fx_colors="#ff8fab,#ffb3c6,#fb6f92,#ffd166", top="toran",
         about_hi="घर पर परिवार और समाज के साथ पारंपरिक वैवाहिक रस्में निभाई जाती हैं, "
                  "जिनमें बड़ों का आशीर्वाद और अपनों का स्नेह शामिल रहता है।",
         about_en="Traditional wedding rites are performed at home with family and community, surrounded by the "
                  "blessings of elders and the warmth of loved ones."),
    dict(slug="shubh-lagna", hi="शुभलग्न", en="Shubh Lagna", tag_en="The wedding · Baraat",
         emoji="🔥", date="2027-02-16", tithi="मिती माघ, सुदी 10", place="bride_home",
         time="07:00", time_hi="बारात आगमन: सुबह 07:00 बजे", time_en="Baraat arrives at 7:00 AM", og_time="बारात सुबह 7 बजे",
         icon="havan", fx="sparks", fx_colors="#ffb703,#ff7b00,#ffd29d,#ff4d00", top="toran",
         about_hi="शुभ मुहूर्त में बारात दुल्हन के घर जाएगी, जहाँ अग्नि को साक्षी मानकर सात फेरों के साथ "
                  "रोहित और बुलबुल जीवन भर के पवित्र बंधन में बंधेंगे।",
         about_en="The baraat sets out for the bride's home, where, with the sacred fire as witness, Rohit and "
                  "Bulbul take the seven pheras and begin their life together.",
         notes=[("बारात 16 फरवरी मंगलवार को सुबह 07:00 बजे श्री भागीरथ जी पाटीदार, पिता स्व. श्री हीरालाल जी पाटीदार, "
                 "लसूड़िया कुलमी (बाँध) के यहाँ पहुँचेगी।",
                 "The baraat will arrive at 7:00 AM on Tuesday, 16 February at the home of Shri Bhagirath ji "
                 "Patidar (son of Late Shri Hiralal ji Patidar), Lasudiya Kulmi (Bandh).")]),
    dict(slug="sangeet", hi="संगीत संध्या", en="Sangeet", tag_en="An evening of music & dance",
         emoji="🎶", date="2027-02-17", tithi=None, place="home",
         icon="dholak", fx="notes", fx_colors="#ff5fae,#ffd166,#c77dff,#7ae7ff", top="lights-color",
         about_hi="ढोलक की थाप, गीतों की मिठास और नृत्य की उमंग — संगीत संध्या में पूरा परिवार "
                  "मिलकर इस खुशी को गीत-संगीत के साथ मनाएगा।",
         about_en="Dholak beats, folk songs and dancing: an evening when the whole family celebrates together.",
         notes=[("सभी से निवेदन है कि एक डांस ज़रूर तैयार करके आएँ! 💃🕺",
                 "Everyone, please come with one dance prepared! 💃🕺")]),
    dict(slug="ashirwad-samaroh", hi="आशीर्वाद समारोह एवं स्वरुचिभोज", hi_short="आशीर्वाद समारोह",
         en="Ashirwad Samaroh", en_full="Ashirwad Samaroh & Dinner", tag_en="Blessing ceremony & dinner",
         emoji="🙏", date="2027-02-18", tithi=None, place="garden",
         time="16:00", cal_end="21:00", time_hi="शाम 04:00 बजे से आपके आगमन तक", time_en="From 4:00 PM onwards", og_time="शाम 4 बजे से",
         icon="thali", fx="sparkles", fx_colors="#f3d78f,#ffe9a8,#e9c46a,#fff6d8", top="lights",
         about_hi="नवदम्पति को आशीर्वाद देने हेतु आप सपरिवार सादर आमंत्रित हैं। "
                  "स्वरुचिभोज के साथ इस मंगल अवसर पर पधारकर हमारी खुशियों को दोगुना करें।",
         about_en="You and your family are warmly invited to bless the newlyweds, followed by dinner "
                  "(swaruchi bhoj). Your presence will make the occasion complete.",
         notes=[("मामेरा प्रथा बंद है।", "Note: the mamera custom is discontinued.")]),
]

# The hero's "next ceremony" countdown starts with this, then follows EVENTS. It is not a ceremony
# card, not on the timeline and not in the calendar files.
NEXT_PRELUDE = [
    dict(slug="shubharambh", hi="शुभारंभ", en="Shubharambh", en_long="The celebrations begin",
         date="2027-02-08", place="home"),
]

MAIN_SLUG = "ashirwad-samaroh"
WEDDING_SLUG = "shubh-lagna"

# --- Single page vs. one page per ceremony ------------------------------------------------
# False: everything on index.html; each ceremony opens up as you scroll to it.
# True:  ALSO generate one themed page per ceremony (the earlier design, git tag v1-multi-page).
MULTI_PAGE = False

# --- Photos: replace these files with real photos (keep the same names) ---------------------
# Groom/bride work best square; `python tools/build.py --placeholders` only creates missing files.
PHOTOS = {"groom": "assets/photos/rohit.jpg", "bride": "assets/photos/bulbul.jpg"}
COUPLE_PHOTO = "assets/photos/couple.jpg"      # the big first photo of the Album (landscape works best)
COUPLE_POS = "66% 50%"                        # which part stays in view when the tile crops it
COVER_PHOTO = "assets/photos/cover.jpg"       # the arch photo on the opening screen
# (file, caption[, focus]) – focus is the CSS object-position kept in view in the cropped tile
GALLERY = [
    ("assets/photos/gallery-1.jpg", ""),
    ("assets/photos/gallery-2.jpg", ""),
    ("assets/photos/gallery-3.jpg", ""),
    ("assets/photos/gallery-4.jpg", ""),
    ("assets/photos/gallery-5.jpg", "", "50% 12%"),
]

# --- After the wedding: paste the Google Photos / Google Drive album link here --------------
ALBUM_URL = ""

# --- Background music: a 10-minute cut of assets/music/music.opus (tools/cut_music.py) ----
MUSIC = "assets/music/wedding-music.m4a"

# --- Helpline: tap-to-call + WhatsApp icons. Placeholder cards show while this is empty. ------
# These numbers are public on the site. Optional: role="वर के भाई".
CONTACTS = [
    dict(name="चंद्रप्रकाश बढ़िया", en="Chandraprakash Badiya", phone="7999360391"),
    dict(name="राहुल बढ़िया", en="Rahul Badiya", phone="9752848898"),
    dict(name="रोहित बढ़िया", en="Rohit Badiya", phone="9589271324"),
]

# The baraat ARRIVES at the bride's home at 7:00 (only the arrival time is shown).
BARAAT = dict(arrive_time="सुबह 07:00", arrive_time_en="7:00 AM",
              transport_hi="बारातियों के लिए बस/कार की व्यवस्था की गई है।",
              transport_en="Bus/car transport has been arranged for the baraatis.")

# Dress code / colour theme for each ceremony (suggested; edit freely)
DRESS = {
    "mata-poojan":      dict(hi="पारंपरिक परिधान — लाल / केसरिया", en="Traditional — red or saffron", colors=["#c1121f", "#f77f00"]),
    "ganesh-poojan":    dict(hi="पारंपरिक परिधान — केसरिया / पीला", en="Traditional — saffron or yellow", colors=["#f77f00", "#fcbf49"]),
    "haldi":            dict(hi="पीला — ऐसे कपड़े पहनें जिन पर हल्दी लगने की चिंता न हो", en="Yellow — wear something you won't mind getting haldi on", colors=["#ffd60a", "#ffc300"]),
    "mehndi":           dict(hi="हरा", en="Green", colors=["#2d6a4f", "#80b918"]),
    "mandap-chhaya":    dict(hi="पारंपरिक परिधान", en="Traditional wear", colors=["#2a9d8f", "#e9c46a"]),
    "ghar-vivah":       dict(hi="गुलाबी", en="Pink", colors=["#e75480", "#ffb3c6"]),
    "shubh-lagna":      dict(hi="अपनी पसंद के अनुसार", en="Wear what you like", colors=[]),
    "sangeet":          dict(hi="रंग-बिरंगा", en="Colourful", colors=["#ff5fae", "#7b2cbf", "#ffd166", "#06d6a0"]),
    "ashirwad-samaroh": dict(hi="अपनी पसंद के अनुसार", en="Wear what you like", colors=[]),
}

# =====================================================================================
# Helpers
# =====================================================================================

WEEKDAYS_HI = ["सोमवार", "मंगलवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार", "रविवार"]
MONTHS_HI = ["जनवरी", "फरवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"]
E = html.escape


def d_of(ev):
    return dt.date.fromisoformat(ev["date"])


def date_hi(d):
    return f"{WEEKDAYS_HI[d.weekday()]}, {d.day} {MONTHS_HI[d.month - 1]} {d.year}"


def date_en(d):
    return f"{d.strftime('%A')}, {d.day} {d.strftime('%B')} {d.year}"


def ms(d, hhmm="00:00"):
    h, m = map(int, hhmm.split(":"))
    return int(dt.datetime(d.year, d.month, d.day, h, m, tzinfo=IST).timestamp() * 1000)


def page_of(ev):
    return f"{ev['slug']}.html"


def T(hi, en, cls="", raw=False):
    """The same text in Hindi and English; the site's हिंदी / English switch shows one of them."""
    if not raw:
        hi, en = E(hi), E(en)
    c = f" {cls}" if cls else ""
    return f'<span class="l-hi{c}">{hi}</span><span class="l-en{c}" lang="en">{en}</span>'


def tithi_en(t):
    """'मिती माघ, सुदी 3' -> 'Magh, Shukla 3' (सुदी = the bright half of the lunar month)."""
    m = re.search(r"सुदी\s*(\d+)", t or "")
    return f"Magh, Shukla {m.group(1)}" if m else ""


WEEKDAYS_EN_SHORT = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def short_hi(ev):
    return ev.get("hi_short", ev["hi"])


def place_of(ev):
    return PLACES[ev["place"]]


def gcal_link(ev):
    d = d_of(ev)
    if ev.get("time"):
        start = dt.datetime.combine(d, dt.time.fromisoformat(ev["time"]), IST).astimezone(dt.timezone.utc)
        end_t = ev.get("cal_end") or (dt.datetime.combine(d, dt.time.fromisoformat(ev["time"])) + dt.timedelta(hours=2)).strftime("%H:%M")
        end = dt.datetime.combine(d, dt.time.fromisoformat(end_t), IST).astimezone(dt.timezone.utc)
        dates = f"{start:%Y%m%dT%H%M%SZ}/{end:%Y%m%dT%H%M%SZ}"
    else:
        dates = f"{d:%Y%m%d}/{d + dt.timedelta(days=1):%Y%m%d}"
    p = place_of(ev)
    q = {
        "action": "TEMPLATE",
        "text": f"{ev['hi']} ({ev['en']}) – रोहित संग बुलबुल",
        "dates": dates,
        "location": f"{p['hi']}, {p['sub_hi']}",
        "details": f"{ev['about_hi']}\n\n" + (f"लोकेशन: {p['link']}\n" if p.get("link") else "") + f"{SITE_URL}{page_of(ev)}",
    }
    return "https://calendar.google.com/calendar/render?" + urllib.parse.urlencode(q, quote_via=urllib.parse.quote)


def maps_dir(p):
    return f"https://www.google.com/maps/dir/?api=1&destination={p['lat']},{p['lng']}"


def maps_embed(p):
    return f"https://maps.google.com/maps?q={p['lat']},{p['lng']}&z=16&output=embed"


def share_text_event(ev):
    p = place_of(ev)
    lines = [f"{ev['emoji']} {ev['hi']} · {ev['en']}", "रोहित संग बुलबुल – मंगल परिणय", f"📅 {date_hi(d_of(ev))}"]
    if ev.get("time_hi"):
        lines.append(f"⏰ {ev['time_hi']}")
    lines.append(f"📍 {p['hi']}")
    if p.get("link"):
        lines.append(f"🗺️ लोकेशन: {p['link']}")
    return "\n".join(lines)


def share_text_home():
    main = by_slug(MAIN_SLUG)
    wed = by_slug(WEDDING_SLUG)
    return "\n".join([
        "🙏 मंगल परिणय – रोहित संग बुलबुल",
        f"🔥 शुभलग्न: {date_hi(d_of(wed))}",
        f"🌼 आशीर्वाद समारोह एवं स्वरुचिभोज: {date_hi(d_of(main))}, {main['time_hi']}",
        f"📍 {PLACES['garden']['hi']}",
        "आप सपरिवार सादर आमंत्रित हैं।",
    ])


def wa_href(text, path):
    return "https://wa.me/?text=" + urllib.parse.quote(f"{text}\n\n{SITE_URL}{path}")


def by_slug(slug):
    return next(e for e in EVENTS if e["slug"] == slug)


# =====================================================================================
# Icons (inline SVG, coloured by the page theme through CSS classes)
# =====================================================================================

def _rays(cx, cy, r1, r2, n):
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        out.append(f"M{cx + r1 * math.cos(a):.1f} {cy + r1 * math.sin(a):.1f}L{cx + r2 * math.cos(a):.1f} {cy + r2 * math.sin(a):.1f}")
    return "".join(out)


def _ring_dots(cx, cy, r, n, rad, cls):
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        out.append(f'<circle class="{cls}" cx="{cx + r * math.cos(a):.1f}" cy="{cy + r * math.sin(a):.1f}" r="{rad}"/>')
    return "".join(out)


def _scallops(x0, x1, y, n, depth):
    w = (x1 - x0) / n
    d = f"M{x0} {y}"
    for _ in range(n):
        d += f" q{w / 2:.2f} {depth} {w:.2f} 0"
    return d


MODAK = 'M0 -14C5 -8 11 0 10 6C8 11 -8 11 -10 6C-11 0 -5 -8 0 -14Z'

ICONS = {
    "kalash": f'''
<path class="g" d="M60 44C48 34 36 30 22 32C30 41 44 46 60 46Z"/>
<path class="g2" d="M60 44C53 31 44 22 32 17C34 30 45 41 60 46Z"/>
<path class="g" d="M60 44C72 34 84 30 98 32C90 41 76 46 60 46Z"/>
<path class="g2" d="M60 44C67 31 76 22 88 17C86 30 75 41 60 46Z"/>
<circle class="br" cx="60" cy="31" r="12"/>
<path class="kc" d="M54 22L60 14L66 22M60 14V24"/>
<path class="a" d="M30 78C30 60 44 55 60 55C76 55 90 60 90 78C90 97 76 108 60 108C44 108 30 97 30 78Z"/>
<rect class="b" x="46" y="47" width="28" height="10"/>
<rect class="a" x="40" y="40" width="40" height="9" rx="4.5"/>
<path class="kd" d="M33 74H87M35 86H85"/>
<circle class="d" cx="42" cy="80" r="2"/><circle class="d" cx="51" cy="80" r="2"/><circle class="d" cx="60" cy="80" r="2"/><circle class="d" cx="69" cy="80" r="2"/><circle class="d" cx="78" cy="80" r="2"/>
<path class="d" d="M60 92l4 6-4 6-4-6z"/>''',

    "om": f'''
<circle class="k" cx="60" cy="52" r="36"/>
<path class="k" d="{_rays(60, 52, 41, 49, 16)}"/>
<text class="a om" x="60" y="70" text-anchor="middle" font-size="50">ॐ</text>
<path class="s" d="M26 104Q60 114 94 104L92 109Q60 119 28 109Z"/>
<g transform="translate(44 100)"><path class="b" d="{MODAK}"/><path class="kd" d="M0 -12V8M-5 -5Q-6 2-6 8M5 -5Q6 2 6 8"/></g>
<g transform="translate(76 100)"><path class="b" d="{MODAK}"/><path class="kd" d="M0 -12V8M-5 -5Q-6 2-6 8M5 -5Q6 2 6 8"/></g>
<g transform="translate(60 97) scale(1.15)"><path class="b" d="{MODAK}"/><path class="kd" d="M0 -12V8M-5 -5Q-6 2-6 8M5 -5Q6 2 6 8"/></g>''',

    "haldi": '''
<path class="g" d="M82 30C90 17 103 14 110 16C106 27 96 34 82 30Z"/>
<path class="g2" d="M84 31C92 26 100 22 108 18"/>
<circle class="mg" cx="24" cy="44" r="9"/><circle class="my" cx="40" cy="28" r="7"/><circle class="mg" cx="96" cy="44" r="8"/><circle class="my" cx="72" cy="22" r="5.5"/>
<path class="tr" d="M10 98C8 92 14 87 20 90L30 92C36 88 42 92 40 98C38 103 32 103 28 101L20 103C15 104 11 102 10 98Z"/>
<path class="tr" d="M84 102C84 97 90 95 94 98L104 97C109 96 112 101 108 104C104 107 99 105 96 106L90 107C86 107 84 105 84 102Z"/>
<path class="a" d="M22 62H98C96 87 80 101 60 101C40 101 24 87 22 62Z"/>
<ellipse class="ty" cx="60" cy="62" rx="38" ry="9"/>
<path class="kd" d="M28 75C44 82 76 82 92 75"/>
<rect class="a" x="47" y="99" width="26" height="7" rx="3.5"/>''',

    "hand": f'''
<g class="sk">
<rect x="23" y="56" width="11" height="32" rx="5.5" transform="rotate(-32 28 72)"/>
<rect x="37" y="20" width="11" height="44" rx="5.5"/>
<rect x="49.5" y="13" width="11" height="50" rx="5.5"/>
<rect x="62" y="17" width="11" height="46" rx="5.5"/>
<rect x="74" y="27" width="10" height="38" rx="5"/>
<rect x="36" y="48" width="48" height="56" rx="18"/>
<rect x="44" y="96" width="32" height="22" rx="4"/>
</g>
<circle class="hn" cx="60" cy="76" r="11"/><circle class="hn" cx="60" cy="76" r="5"/><circle class="hnf" cx="60" cy="76" r="1.8"/>
{_ring_dots(60, 76, 15.5, 10, 2.1, "hnf")}
<circle class="hnf" cx="42.5" cy="26" r="3.6"/><circle class="hnf" cx="55" cy="19" r="3.6"/><circle class="hnf" cx="67.5" cy="23" r="3.6"/><circle class="hnf" cx="79" cy="33" r="3.3"/><circle class="hnf" cx="21.5" cy="61" r="3.2"/>
<path class="hn" d="M39 38H46M39 44H46M51.5 34H58.5M51.5 40H58.5M64 36H71M64 42H71M76 44H82M76 50H82"/>
<path class="hn" d="M45 58C49 64 46 70 49 76M75 58C71 64 74 70 71 76M48 94C54 98 66 98 72 94"/>
<path class="hn" d="M46 106H74"/><circle class="hnf" cx="50" cy="111" r="1.5"/><circle class="hnf" cx="56" cy="111" r="1.5"/><circle class="hnf" cx="64" cy="111" r="1.5"/><circle class="hnf" cx="70" cy="111" r="1.5"/>''',

    "mandap": f'''
<path class="g" d="M26 98C10 86 8 70 14 58C20 70 26 84 26 98Z"/>
<path class="g2" d="M26 98C14 80 16 64 24 54C28 68 28 84 26 98Z"/>
<path class="g" d="M94 98C110 86 112 70 106 58C100 70 94 84 94 98Z"/>
<path class="g2" d="M94 98C106 80 104 64 96 54C92 68 92 84 94 98Z"/>
<rect class="a" x="22" y="50" width="8" height="49" rx="2"/>
<rect class="a" x="90" y="50" width="8" height="49" rx="2"/>
<path class="a" d="M8 54Q60 4 112 54Z"/>
<path class="kd" d="M22 48Q60 16 98 48"/>
<circle class="b" cx="60" cy="25" r="5"/><path class="b" d="M57 21L60 11L63 21Z"/>
<path class="k" d="{_scallops(14, 106, 54, 6, 10)}"/>
{"".join(f'<circle class="mg" cx="{14 + (106 - 14) / 6 * (i + 0.5):.1f}" cy="59.5" r="3.4"/>' for i in range(6))}
<rect class="b" x="10" y="98" width="100" height="9" rx="3"/>
<rect class="a" x="18" y="106" width="84" height="6" rx="2"/>''',

    "house": '''
<path class="a" d="M14 58L60 20L106 58Z"/>
<rect class="s" x="24" y="56" width="72" height="48"/>
<rect class="b" x="18" y="54" width="84" height="6" rx="3"/>
<circle class="b" cx="60" cy="17" r="5"/><path class="b" d="M57 13L60 5L63 13Z"/>
<rect class="d" x="31" y="70" width="12" height="13" rx="2"/><rect class="d" x="77" y="70" width="12" height="13" rx="2"/>
<path class="a" d="M50 104V82A10 10 0 0 1 70 82V104Z"/>
<path class="kd" d="M45 70Q60 79 75 70"/>
<path class="g" d="M51 74l2 6 2-5z"/><path class="g" d="M58 76l2 6 2-6z"/><path class="g" d="M65 75l2 5 2-6z"/>
<rect class="b" x="44" y="104" width="32" height="5" rx="1.5"/>
<path class="b" d="M6 106Q15 115 24 106Z"/><path class="f2 flame" d="M15 104C12 100 14 96 15 92C16 96 18 100 15 104Z"/>
<path class="b" d="M96 106Q105 115 114 106Z"/><path class="f2 flame" d="M105 104C102 100 104 96 105 92C106 96 108 100 105 104Z"/>''',

    "havan": '''
<g class="flame">
<path class="f1" d="M60 16C75 34 87 50 81 68C77 80 43 80 39 68C33 50 45 34 60 16Z"/>
<path class="f2" d="M60 33C71 45 77 56 73 68C69 76 51 76 47 68C43 56 49 45 60 33Z"/>
<path class="f3" d="M60 50C66 58 68 64 65 70C62 74 58 74 55 70C52 64 54 58 60 50Z"/>
</g>
<path class="f1 flame flame-slow" d="M36 74C31 66 35 58 40 53C40 62 45 66 43 75Z"/>
<path class="f1 flame flame-slow" d="M84 74C89 66 85 58 80 53C80 62 75 66 77 75Z"/>
<path class="br" d="M32 74L88 68L89 73L33 79Z"/><path class="br" d="M31 68L87 74L86 79L30 73Z"/>
<path class="a" d="M24 78H96L89 92H31Z"/>
<rect class="b" x="18" y="92" width="84" height="8"/>
<rect class="a" x="12" y="100" width="96" height="10" rx="1.5"/>
<circle class="d" cx="40" cy="85" r="2"/><circle class="d" cx="50" cy="85" r="2"/><circle class="d" cx="60" cy="85" r="2"/><circle class="d" cx="70" cy="85" r="2"/><circle class="d" cx="80" cy="85" r="2"/>''',

    "dholak": '''
<g class="b note bob"><rect x="26" y="12" width="3" height="21"/><path d="M29 12C36 16 38 21 34 27C35 21 32 18 29 18Z"/><ellipse cx="23.5" cy="34" rx="5.5" ry="4" transform="rotate(-20 23.5 34)"/></g>
<g class="s note bob bob-2"><rect x="84" y="13" width="3" height="22"/><rect x="100" y="9" width="3" height="22"/><path d="M84 13L103 9V14L84 18Z"/><ellipse cx="81" cy="36" rx="5.5" ry="4" transform="rotate(-20 81 36)"/><ellipse cx="97" cy="32" rx="5.5" ry="4" transform="rotate(-20 97 32)"/></g>
<path class="a" d="M28 50C22 62 22 78 28 90H92C98 78 98 62 92 50Z"/>
<path class="kd" d="M32 52L40 88L48 52L56 88L64 52L72 88L80 52L88 88"/>
<path class="kd" d="M30 70H90"/>
<ellipse class="s" cx="28" cy="70" rx="8" ry="20"/><ellipse class="s" cx="92" cy="70" rx="8" ry="20"/>
<ellipse class="kd" cx="28" cy="70" rx="5" ry="15"/><ellipse class="kd" cx="92" cy="70" rx="5" ry="15"/>
<circle class="b" cx="44" cy="100" r="3"/><circle class="b" cx="60" cy="102" r="3"/><circle class="b" cx="76" cy="100" r="3"/>''',

    "thali": '''
<circle class="s" cx="60" cy="62" r="36" opacity=".1"/><circle class="s" cx="60" cy="62" r="26" opacity=".14"/><circle class="s" cx="60" cy="62" r="16" opacity=".18"/>
<g class="flame">
<path class="f1" d="M60 44C69 55 72 64 67 72C64 77 56 77 53 72C48 64 51 55 60 44Z"/>
<path class="f3" d="M60 56C64 62 64 68 62 72C61 74 59 74 58 72C56 68 56 62 60 56Z"/>
</g>
<ellipse class="a" cx="60" cy="88" rx="50" ry="15"/>
<ellipse class="b" cx="60" cy="86" rx="41" ry="10"/>
<path class="a" d="M43 78C47 91 73 91 77 78Z"/><path class="a" d="M74 78L88 73L79 85Z"/>
<circle class="mg" cx="27" cy="86" r="6"/><circle class="my" cx="93" cy="86" r="6"/><circle class="my" cx="38" cy="93" r="4.5"/><circle class="mg" cx="82" cy="93" r="4.5"/>
<circle class="kum" cx="60" cy="94" r="4"/>''',
}


def icon_svg(name, cls="ico"):
    return f'<svg class="{cls}" viewBox="0 0 120 120" aria-hidden="true" focusable="false">{ICONS[name]}</svg>'


# =====================================================================================
# Shared page pieces
# =====================================================================================

FONTS = ("https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;1,500"
         "&family=Great+Vibes&family=Poppins:wght@300;400;500&family=Tiro+Devanagari+Hindi"
         "&family=Yatra+One&display=swap")


def head(title, desc, path, og_image, theme_color):
    url = SITE_URL + ("" if path == "index.html" else path)
    return f'''<!DOCTYPE html>
<html lang="hi">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <meta name="robots" content="noindex, nofollow, noimageindex">
  <title>{E(title)}</title>
  <meta name="description" content="{E(desc)}">
  <meta name="theme-color" content="{theme_color}">
  <link rel="canonical" href="{url}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="रोहित संग बुलबुल · Rohit weds Bulbul">
  <meta property="og:url" content="{url}">
  <meta property="og:title" content="{E(title)}">
  <meta property="og:description" content="{E(desc)}">
  <meta property="og:image" content="{SITE_URL}{og_image}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
  <link rel="apple-touch-icon" href="assets/apple-touch-icon.png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="{FONTS}" rel="stylesheet">
  <link rel="stylesheet" href="css/style.css">
  <link rel="stylesheet" href="css/themes.css">
  <script>document.documentElement.classList.add('js');try{{if(localStorage.getItem('lang')==='en'){{document.documentElement.classList.add('lang-en');document.documentElement.lang='en'}}}}catch(e){{}}</script>
</head>
'''


def countdown(target, cls="countdown", extra=""):
    return f'''<div class="{cls}" data-target="{target}"{extra}>
          <div class="cd-box"><span class="cd-num" data-unit="days">--</span><span class="cd-label">{T("दिन", "Days")}</span></div>
          <div class="cd-box"><span class="cd-num" data-unit="hours">--</span><span class="cd-label">{T("घंटे", "Hours")}</span></div>
          <div class="cd-box"><span class="cd-num" data-unit="minutes">--</span><span class="cd-label">{T("मिनट", "Min")}</span></div>
          <div class="cd-box"><span class="cd-num" data-unit="seconds">--</span><span class="cd-label">{T("सेकंड", "Sec")}</span></div>
        </div>'''


def deco_top(kind):
    return f'<div class="deco-top deco-{kind}" aria-hidden="true"></div>'


def fx(kind, colors):
    return f'<div class="fx" data-fx="{kind}" data-colors="{colors}" aria-hidden="true"></div>'


WA_SVG = ('<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path fill="currentColor" d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 0 1-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 0 1-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 0 1 2.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0 0 12.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 0 0 5.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 0 0-3.48-8.413z"/></svg>')
PIN_SVG = ('<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path fill="currentColor" d="M12 2a7 7 0 0 0-7 7c0 5.25 7 13 7 13s7-7.75 7-13a7 7 0 0 0-7-7zm0 9.5A2.5 2.5 0 1 1 12 6.5a2.5 2.5 0 0 1 0 5z"/></svg>')
CAL_SVG = ('<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path fill="currentColor" d="M7 2v2H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2h-2V2h-2v2H9V2zm-2 8h14v10H5z"/></svg>')
LINK_SVG = ('<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path fill="currentColor" d="M10.6 13.4a1 1 0 0 1 0-1.4l3.4-3.4a3 3 0 1 1 4.2 4.2l-2 2-1.4-1.4 2-2a1 1 0 0 0-1.4-1.4L12 13.4a1 1 0 0 1-1.4 0zm2.8-2.8a1 1 0 0 1 0 1.4L10 15.4a3 3 0 1 1-4.2-4.2l2-2 1.4 1.4-2 2a1 1 0 0 0 1.4 1.4l3.4-3.4a1 1 0 0 1 1.4 0z"/></svg>')


def share_text_home_en():
    main = by_slug(MAIN_SLUG)
    wed = by_slug(WEDDING_SLUG)
    return "\n".join([
        "🙏 Wedding of Rohit & Bulbul",
        f"🔥 Shubh Lagna (wedding): {date_en(d_of(wed))}",
        f"🌼 Ashirwad Samaroh & dinner: {date_en(d_of(main))}, {main['time_en']}",
        f"📍 {PLACES['garden']['en']}, {PLACES['garden']['sub_en']}",
        "You and your family are warmly invited.",
    ])


def share_buttons(text, path, ghost_cls="btn-ghost", text_en=""):
    en_attr = f' data-text-en="{E(text_en)}"' if text_en else ""
    return f'''<a class="btn btn-wa" data-share-wa data-text="{E(text)}"{en_attr} data-path="{path}" href="{E(wa_href(text, path))}" target="_blank" rel="noopener">{WA_SVG}{T("WhatsApp पर भेजें", "Share on WhatsApp")}</a>
          <button class="btn {ghost_cls}" type="button" data-copy data-path="{path}">{LINK_SVG}{T("लिंक कॉपी करें", "Copy link")}</button>'''


def footer():
    return f'''
  <footer class="footer">
    <div class="footer-mandala" aria-hidden="true"></div>
    <p class="footer-mangal hd reveal">{T("मंगल परिणय", "The Wedding")}</p>
    <p class="footer-names reveal rv-zoom">Rohit <span class="amp">&amp;</span> Bulbul</p>
    <p class="hashtag reveal">#RohitWedsBulbul</p>
    <p class="hi footer-hi reveal">{T("दर्शनाभिलाषी – समस्त बढ़िया परिवार, मेवासा एवं माकड़ोन", "With love, the whole Badiya family, Mewasa & Makdon")}</p>
    <p class="footer-small reveal">{T("09 – 18 फरवरी 2027 &nbsp;·&nbsp; माकड़ोन, जिला उज्जैन (म.प्र.)", "9 – 18 February 2027 &nbsp;·&nbsp; Makdon, District Ujjain (MP)", raw=True)}</p>
  </footer>

  <div class="toast" id="toast" role="status" aria-live="polite"></div>
  <script src="js/events-data.js" defer></script>
  <script src="js/main.js" defer></script>
</body>
</html>
'''


def ceremony_card(ev, i, compact=False):
    d = d_of(ev)
    p = place_of(ev)
    tithi = f'<span class="cc-tithi hi">{E(ev["tithi"])}</span>' if ev.get("tithi") else ""
    time = f'<span class="cc-time hi">{E(ev["time_hi"])}</span>' if ev.get("time_hi") else ""
    if compact:
        return f'''<a class="mini theme-{ev['slug']}" href="{page_of(ev)}" data-ev="{ev['slug']}">
            {icon_svg(ev['icon'], 'ico mini-ico')}
            <span class="mini-name hd">{E(short_hi(ev))}</span>
            <span class="mini-date">{d.day} फरवरी</span>
            <span class="badge" data-badge></span>
          </a>'''
    return f'''<a class="cc theme-{ev['slug']} reveal" href="{page_of(ev)}" data-ev="{ev['slug']}">
          <span class="cc-num">{i:02d}</span>
          <span class="badge" data-badge></span>
          {icon_svg(ev['icon'], 'ico cc-ico')}
          <span class="cc-hi hd">{E(ev['hi'])}</span>
          <span class="cc-en">{E(ev['en'])}</span>
          <span class="cc-meta">
            <span class="cc-date hi">{E(date_hi(d))}</span>
            {tithi}{time}
            <span class="cc-place hi">{PIN_SVG}{E(p['hi'])}</span>
          </span>
          <span class="cc-more">देखें <span aria-hidden="true">→</span></span>
        </a>'''


# =====================================================================================
# Home page
# =====================================================================================

CLOCK_SVG = ('<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path fill="currentColor" d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm1 5v5.4l4 2.3-1 1.7-5-2.9V7z"/></svg>')
DRESS_SVG = ('<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path fill="currentColor" fill-rule="evenodd" d="M12 3a2.5 2.5 0 0 0-2.5 2.5h2A.5.5 0 1 1 12 6c-.55 0-1 .45-1 1v2.1l-7.6 5.3A1.4 1.4 0 0 0 4.2 17h15.6a1.4 1.4 0 0 0 .8-2.6L13 9.1V7.9A2.5 2.5 0 0 0 12 3zm0 8.1 6.3 4.4H5.7z"/></svg>')
PLANE_SVG = ('<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path fill="currentColor" d="M21 16v-2l-8-5V3.5a1.5 1.5 0 0 0-3 0V9l-8 5v2l8-2.5V19l-2 1.5V22l3.5-1 3.5 1v-1.5L13 19v-5.5z"/></svg>')
BUS_SVG = ('<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path fill="currentColor" d="M4 16c0 .88.39 1.67 1 2.22V20a1 1 0 0 0 1 1h1a1 1 0 0 0 1-1v-1h8v1a1 1 0 0 0 1 1h1a1 1 0 0 0 1-1v-1.78c.61-.55 1-1.34 1-2.22V6c0-3.5-3.58-4-8-4s-8 .5-8 4v10zm3.5 1a1.5 1.5 0 1 1 0-3 1.5 1.5 0 0 1 0 3zm9 0a1.5 1.5 0 1 1 0-3 1.5 1.5 0 0 1 0 3zm1.5-6H6V6h12v5z"/></svg>')
CAR_SVG = ('<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path fill="currentColor" d="M18.92 6.01C18.72 5.42 18.16 5 17.5 5h-11c-.66 0-1.21.42-1.42 1.01L3 12v8a1 1 0 0 0 1 1h1a1 1 0 0 0 1-1v-1h12v1a1 1 0 0 0 1 1h1a1 1 0 0 0 1-1v-8l-2.08-5.99zM6.5 16a1.5 1.5 0 1 1 0-3 1.5 1.5 0 0 1 0 3zm11 0a1.5 1.5 0 1 1 0-3 1.5 1.5 0 0 1 0 3zM5 11l1.5-4.5h11L19 11H5z"/></svg>')
PHONE_SVG = ('<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path fill="currentColor" d="M20.01 15.38c-1.23 0-2.42-.2-3.53-.56a.977.977 0 0 0-1.01.24l-1.57 1.97c-2.83-1.35-5.48-3.9-6.89-6.83l1.95-1.66c.27-.28.35-.67.24-1.02-.37-1.11-.56-2.3-.56-3.53 0-.54-.45-.99-.99-.99H4.19C3.65 3 3 3.24 3 3.99 3 13.28 10.73 21 20.01 21c.71 0 .99-.63.99-1.18v-3.45c0-.54-.45-.99-.99-.99z"/></svg>')
CAMERA_SVG = ('<svg viewBox="0 0 24 24" width="34" height="34" aria-hidden="true"><path fill="currentColor" d="M9 3 7.17 5H4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-3.17L15 3H9zm3 15a5 5 0 1 1 0-10 5 5 0 0 1 0 10zm0-2a3 3 0 1 0 0-6 3 3 0 0 0 0 6z"/></svg>')
NOTE_SVG = ('<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path fill="currentColor" d="M12 3v10.55A4 4 0 1 0 14 17V7h4V3h-6z"/></svg>')

def link_of(ev):
    return page_of(ev) if MULTI_PAGE else f"#c-{ev['slug']}"


def lineage_html(person):
    rows = "".join(
        f'<li><span class="ln-k">{E(k)}</span> – <span class="ln-v">{E(v)}</span></li>' for k, v, _ in person["lineage"])
    return f'<ul class="lineage hi l-hi">{rows}</ul>'


def lineage_en_html(person):
    """English version of the lineage, swapped in by the हिंदी / English toggle."""
    def line(k, en):
        return f"From {en}" if k == "निवासी" else en[:1].upper() + en[1:]
    rows = "".join(f'<li>{E(line(k, en))}</li>' for k, _, en in person["lineage"])
    return f'<ul class="lineage l-en" lang="en">{rows}</ul>'


def place_link_html(p):
    if p.get("link"):
        return (f'<a href="{p["link"]}" target="_blank" rel="noopener">{T(p["hi"], p["en"])}</a>'
                f'<span class="cf-sub">{T(p["sub_hi"], p["sub_en"])} · <a href="{p["link"]}" target="_blank" rel="noopener">'
                f'{T("मैप देखें ↗", "View map ↗")}</a></span>')
    return f'{T(p["hi"], p["en"])}<span class="cf-sub">{T(p["sub_hi"], p["sub_en"])}</span>'


def baraat_html():
    b = BARAAT
    bride = PLACES["bride_home"]
    return f'''<div class="baraat">
              <p class="baraat-title hd">{T("बारात कार्यक्रम", "Baraat plan")} <span class="l-hi">· Baraat plan</span></p>
              <ol class="steps">
                <li><span class="st-time">{T(b["arrive_time"], b["arrive_time_en"])}</span><span class="st-what hi">{T("बारात आगमन", "Baraat arrives")}</span>
                  <span class="st-where hi">{T(bride["hi"] + ", " + bride["sub_hi"], bride["en"] + ", " + bride["sub_en"])}</span></li>
                <li><span class="st-time">🔥</span><span class="st-what hi">{T("शुभलग्न एवं फेरे", "Shubh Lagna & pheras")}</span>
                  <span class="st-where hi">{T("शुभ मुहूर्त में", "At the auspicious hour")}</span></li>
              </ol>
              <p class="baraat-note hi">{CAR_SVG}{T(b["transport_hi"], b["transport_en"])}</p>
              <p class="baraat-en l-hi">The baraat arrives at {E(b["arrive_time_en"])}. {E(b["transport_en"])}</p>
            </div>'''


def ceremony_panel(ev, i):
    d = d_of(ev)
    p = place_of(ev)
    slug = ev["slug"]
    facts = [f'''<li class="cf"><span class="cf-ico">{CAL_SVG}</span><span class="cf-k hi">{T("दिनांक", "Date")}</span>
                <span class="cf-v hi">{T(date_hi(d), date_en(d))}{f'<span class="cf-sub">{T(ev["tithi"], tithi_en(ev["tithi"]))}</span>' if ev.get("tithi") else ""}</span></li>''']
    if ev.get("time_hi"):
        facts.append(f'''<li class="cf"><span class="cf-ico">{CLOCK_SVG}</span><span class="cf-k hi">{T("समय", "Time")}</span>
                <span class="cf-v hi">{T(ev["time_hi"], ev["time_en"])}<span class="cf-sub l-hi">{E(ev["time_en"])}</span></span></li>''')
    facts.append(f'''<li class="cf"><span class="cf-ico">{PIN_SVG}</span><span class="cf-k hi">{T("स्थान", "Place")}</span>
                <span class="cf-v hi">{place_link_html(p)}</span></li>''')
    dress = DRESS.get(slug)
    if dress:
        sw = "".join(f'<i style="background:{c}"></i>' for c in dress["colors"])
        sw = f'<span class="sw" aria-hidden="true">{sw}</span>' if sw else ""   # no swatches for "your choice"
        facts.append(f'''<li class="cf cf-dress"><span class="cf-ico">{DRESS_SVG}</span><span class="cf-k hi">{T("वेशभूषा", "Dress code")}</span>
                <span class="cf-v hi">{sw}{T(dress["hi"], dress["en"])}<span class="cf-sub l-hi">{E(dress["en"])}</span></span></li>''')
    shown = ev.get("notes", [])
    notes = "".join(f'<div class="cp-note"><p class="hi l-hi">{E(hi)}</p><p class="cp-note-en">{E(en)}</p></div>'
                    for hi, en in shown)
    actions = []
    if MULTI_PAGE:
        actions.append(f'<a class="btn btn-sm btn-ghost" href="{page_of(ev)}">पूरा पेज देखें →</a>')

    return f'''<article class="cp reveal theme-{slug}" id="c-{slug}" data-ev="{slug}">
          {f'<div class="fx" data-fx="{ev["fx"]}" data-colors="{ev["fx_colors"]}" data-lazy aria-hidden="true"></div>'}
          <button class="cp-head" type="button" aria-expanded="false" aria-controls="cpb-{slug}">
            <span class="cp-num">{i:02d}</span>
            {icon_svg(ev['icon'], 'ico cp-ico')}
            <span class="cp-titles"><span class="cp-hi hd">{T(short_hi(ev), ev['en'])}</span><span class="cp-en l-hi">{E(ev['en'])}</span></span>
            <span class="cp-when"><span class="cp-day">{d.day}</span><span class="cp-mon hi">{T(MONTHS_HI[d.month - 1], d.strftime('%b'))}</span><span class="cp-wd hi">{T(WEEKDAYS_HI[d.weekday()], WEEKDAYS_EN_SHORT[d.weekday()])}</span><span class="cp-chev" aria-hidden="true"></span></span>
            <span class="badge" data-badge></span>
          </button>
          <div class="cp-body" id="cpb-{slug}">
            <div class="cp-inner">
              {f'<p class="cp-full hd">{T(ev["hi"], ev.get("en_full", ev["en"]))}</p>' if short_hi(ev) != ev["hi"] else ""}
              <p class="cp-tag">{E(ev['tag_en'])}</p>
              <p class="cp-about hi">{T(ev['about_hi'], ev['about_en'])}</p>
              <p class="cp-about-en l-hi">{E(ev['about_en'])}</p>
              <ul class="cp-facts">
                {"".join(facts)}
              </ul>
              {baraat_html() if slug == WEDDING_SLUG else ""}
              {notes}
              {f'<div class="cp-actions">{"".join(actions)}</div>' if actions else ""}
            </div>
          </div>
        </article>'''


def cover_html():
    return f'''
  <div class="cover" id="cover" role="dialog" aria-modal="true" aria-label="निमंत्रण">
    <div class="cover-door cover-l" aria-hidden="true"></div>
    <div class="cover-door cover-r" aria-hidden="true"></div>
    {deco_top("toran")}
    <div class="cover-content">
      <p class="ganesh hi">ॐ श्री गणेशाय नमः</p>
      <figure class="cover-photo">
        <img src="{COVER_PHOTO}" alt="रोहित संग बुलबुल" fetchpriority="high">
        <span class="cover-seal" aria-hidden="true"><svg viewBox="0 0 120 120"><circle cx="60" cy="60" r="56" fill="#1f6f8b" stroke="#f4a261" stroke-width="3"/>
          <circle cx="60" cy="60" r="47" fill="none" stroke="#ffd9bc" stroke-width="1.5" stroke-dasharray="3 4"/>
          <text x="38" y="74" text-anchor="middle" font-family="Great Vibes, cursive" font-size="44" fill="#fff4e6">R</text>
          <text x="84" y="74" text-anchor="middle" font-family="Great Vibes, cursive" font-size="44" fill="#fff4e6">B</text>
          <path d="M60 70C52 64 53 56 57.5 56C59 56 60 57.5 60 58.5C60 57.5 61 56 62.5 56C67 56 68 64 60 70Z" fill="#fb923c"/></svg></span>
      </figure>
      <p class="mangal hd">{T("मंगल परिणय", "The Wedding of")}</p>
      <p class="cover-names hd">{T("रोहित <span>संग</span> बुलबुल", "Rohit <span>&amp;</span> Bulbul", raw=True)}</p>
      <p class="cover-sub hi">{T("आप सपरिवार सादर आमंत्रित हैं", "You and your family are warmly invited")}</p>
      <button class="btn btn-accent cover-open" id="open-invite" type="button"
        onclick="if(!window.__openInvite){{document.getElementById('cover').remove();}}">💌 {T("निमंत्रण खोलें", "Open the invitation")}</button>
      <p class="cover-hint">{NOTE_SVG} {T("संगीत के साथ · Tap to open", "With music · Tap to open")}</p>
    </div>
  </div>'''


def gallery_html():
    items = [(COUPLE_PHOTO, "रोहित संग बुलबुल", COUPLE_POS)] + list(GALLERY)
    tiles = []
    for i, (src, cap, *focus) in enumerate(items):
        pos = f' style="object-position:{focus[0]}"' if focus else ""
        cls = "g-item g-main rv-zoom" if i == 0 else "g-item rv-zoom"
        tiles.append(f'''<button class="{cls} reveal" type="button" data-lb="{i}" data-src="{src}" data-cap="{E(cap)}">
            <img src="{src}" alt="{E(cap) or 'रोहित संग बुलबुल'}" loading="lazy"{pos}>
            {f'<span class="g-cap hi">{T(cap, "Rohit & Bulbul") if cap == "रोहित संग बुलबुल" else E(cap)}</span>' if cap else ''}
          </button>''')
    return f'''
    <section class="section gallery xp" id="gallery">
      <div class="container">
        <h2 class="section-title reveal rv-blur"><span class="kick-en">Album</span>Rohit &amp; Bulbul</h2>
        <div class="g-grid">
          {"".join(tiles)}
        </div>
      </div>
    </section>'''


def contact_html():
    people = CONTACTS or [dict(name="नाम जल्द जोड़ा जाएगा", phone=None)] * 3
    msg_text = "नमस्ते 🙏 रोहित संग बुलबुल के विवाह के संबंध में जानकारी चाहिए।"
    cards = []
    for i, c in enumerate(people):
        name = E(c["name"])
        role = f'<span class="ct-role hi">{E(c["role"])}</span>' if c.get("role") else ""
        if c.get("phone"):
            digits = "".join(ch for ch in c["phone"] if ch.isdigit())
            if len(digits) == 10:
                digits = "91" + digits
            # Encoded (reversed, base64) so bots scanning the page for numbers don't find them;
            # js/main.js decodes it into the call / WhatsApp links and the visible number.
            code = base64.b64encode(digits[::-1].encode()).decode()
            pretty = f'<span data-ph="{code}" data-kind="text">+91 ••••• •••••</span>'
            btns = (f'<a class="ct-ic ct-call" href="#contact" data-ph="{code}" data-kind="tel" aria-label="{name} को कॉल करें" title="कॉल करें">{PHONE_SVG}</a>'
                    f'<a class="ct-ic ct-wa" href="#contact" data-ph="{code}" data-kind="wa" data-msg="{E(msg_text)}" target="_blank" rel="noopener" '
                    f'aria-label="{name} को WhatsApp करें" title="WhatsApp">{WA_SVG}</a>')
            cls, initial = "ct", (c.get("en") or c["name"]).strip()[0]
        else:
            btns = (f'<span class="ct-ic ct-call is-disabled" aria-hidden="true">{PHONE_SVG}</span>'
                    f'<span class="ct-ic ct-wa is-disabled" aria-hidden="true">{WA_SVG}</span>')
            cls, initial, pretty = "ct ct-placeholder", "?", "+91 XXXXX XXXXX"
        side = ("rv-left", "", "rv-right")[i % 3]
        cards.append(f'''<div class="{cls} reveal {side}"><span class="ct-avatar">{E(initial)}</span>
            <div class="ct-text"><p class="ct-name hd">{T(c["name"], c.get("en") or c["name"])}</p>{role}<p class="ct-phone">{pretty}</p></div>
            <div class="ct-btns">{btns}</div></div>''')
    return f'''
    <section class="section contact xp" id="contact">
      <div class="container">
        <h2 class="section-title sm reveal rv-blur"><span class="hi l-hi">संपर्क / हेल्पलाइन</span><span class="kick-en l-en">Helpline</span>Need Help?</h2>
        <div class="ct-grid">{"".join(cards)}</div>
      </div>
    </section>'''


def album_html():
    if ALBUM_URL:
        body = (f'<p class="al-v hi">{T("विवाह की सभी यादें — फ़ोटो और वीडियो", "All the wedding memories: photos & videos")}</p>'
                f'<a class="btn btn-accent" href="{ALBUM_URL}" target="_blank" rel="noopener">{CAMERA_SVG}{T("एल्बम देखें", "View album")}</a>')
    else:
        body = (f'<p class="al-v hi">{T("विवाह के बाद सभी फ़ोटो और वीडियो यहीं देख सकेंगे।", "After the wedding, all photos & videos will be shared right here.")}</p>'
                '<p class="al-en l-hi">After the wedding, all photos &amp; videos will be shared right here.</p>'
                f'<span class="al-soon hd">{T("जल्द आ रहा है · Coming soon", "Coming soon")}</span>')
    return f'''
    <section class="section album xp" id="album">
      <div class="container narrow">
        <div class="al-card reveal rv-zoom">
          <div class="al-film" aria-hidden="true"></div>
          <span class="al-ico">{CAMERA_SVG}</span>
          <h2 class="al-title"><span class="hd l-hi">फ़ोटो और वीडियो</span>Photos &amp; Videos</h2>
          {body}
        </div>
      </div>
    </section>'''


def music_html():
    return f'''
  <button class="lang-switch" id="lang-switch" type="button" aria-pressed="false" aria-label="English / हिंदी">
    <span class="ls-opt ls-hi">हिंदी</span><span class="ls-opt ls-en">English</span>
  </button>
  <audio id="bg-music" src="{MUSIC}" loop preload="none"></audio>
  <button class="music-btn" id="music-btn" type="button" aria-pressed="false" aria-label="संगीत चालू / बंद करें" hidden>
    {NOTE_SVG}<span class="eq" aria-hidden="true"><i></i><i></i><i></i><i></i></span>
  </button>
  <div class="lightbox" id="lightbox" role="dialog" aria-modal="true" aria-label="तस्वीर" hidden>
    <button class="lb-btn lb-close" type="button" aria-label="बंद करें">×</button>
    <button class="lb-btn lb-prev" type="button" aria-label="पिछली">‹</button>
    <figure class="lb-fig"><img alt=""><figcaption class="hi"></figcaption></figure>
    <button class="lb-btn lb-next" type="button" aria-label="अगली">›</button>
  </div>'''


def build_home():
    main = by_slug(MAIN_SLUG)
    wed = by_slug(WEDDING_SLUG)
    garden = PLACES["garden"]
    home = PLACES["home"]
    first = (NEXT_PRELUDE or EVENTS)[0]
    track = "".join(
        f'<li data-ev="{e["slug"]}" class="theme-{e["slug"]}"><a href="{link_of(e)}" title="{E(e["hi"])} – {E(date_hi(d_of(e)))}">'
        f'<span class="tr-dot"></span><span class="tr-day">{d_of(e).day}</span><span class="tr-name hi">{T(short_hi(e), e["en"])}</span></a></li>'
        for e in EVENTS)
    panels = "\n        ".join(ceremony_panel(e, i + 1) for i, e in enumerate(EVENTS))
    senders = "".join(
        f'<div class="sender"><p class="hi">{T("<br>".join(E(n) for n in names), "<br>".join(E(n) for n in names_en), raw=True)}</p>'
        f'<p class="sender-place hi">{T(place, place_en)}</p></div>'
        for names, place, names_en, place_en in SENDERS)

    out = head(
        "रोहित संग बुलबुल · Rohit weds Bulbul · मंगल परिणय 2027",
        f"मंगल परिणय: रोहित संग बुलबुल। शुभलग्न {date_hi(d_of(wed))}; आशीर्वाद समारोह एवं स्वरुचिभोज "
        f"{date_hi(d_of(main))}, शाम 4 बजे से, {garden['hi']}।",
        "index.html", "assets/og-image.jpg", THEMES["home"]["t2"])
    out += f'''<body class="home theme-home has-cover">
{cover_html()}

  <header class="hero" id="home">
    {deco_top("toran")}
    <div class="hero-pattern" aria-hidden="true"></div>
    {fx("petals", "#f59e0b,#f97316,#fbbf24,#ea580c,#f43f5e")}

    <div class="hero-inner">
      <p class="ganesh hi">ॐ श्री गणेशाय नमः</p>
      <p class="mangal hd">{T("मंगल परिणय", "The Wedding of")}</p>
      <h1 class="names">
        <span class="name">Rohit</span>
        <span class="weds">weds</span>
        <span class="name">Bulbul</span>
      </h1>
      <p class="names-hi hd l-hi">रोहित <span>संग</span> बुलबुल</p>

      <img class="divider" src="assets/flourish.svg" alt="" aria-hidden="true">

      <div class="key-dates">
        <a class="kd theme-{wed['slug']}" href="{link_of(wed)}">
          <span class="kd-label hd">{T("शुभलग्न", "The Wedding")}</span>
          <span class="kd-date">{T(f"{d_of(wed).day} फरवरी 2027", f"{d_of(wed).day} February 2027")}</span>
          <span class="kd-sub hi">{T(f"{WEEKDAYS_HI[d_of(wed).weekday()]} · बारात सुबह 7 बजे", f"{d_of(wed).strftime('%A')} · Baraat 7 AM")}</span>
        </a>
        <a class="kd theme-{main['slug']}" href="{link_of(main)}">
          <span class="kd-label hd">{T("आशीर्वाद समारोह", "Reception")}</span>
          <span class="kd-date">{T(f"{d_of(main).day} फरवरी 2027", f"{d_of(main).day} February 2027")}</span>
          <span class="kd-sub hi">{T(f"{WEEKDAYS_HI[d_of(main).weekday()]} · शाम 4 बजे से", f"{d_of(main).strftime('%A')} · from 4 PM")}</span>
        </a>
      </div>

      <div class="next" id="next-event">
        <p class="next-label">{T('<span class="hi">अगला कार्यक्रम</span> · Next ceremony', "Next ceremony", raw=True)}</p>
        <a class="next-name hd" href="{link_of(first) if first in EVENTS else '#ceremonies'}" data-next-link>{T(first['hi'], first['en'])}</a>
        <p class="next-date hi" data-next-date>{T(date_hi(d_of(first)), date_en(d_of(first)))}</p>
        {countdown(ms(d_of(first), first.get('time') or '00:00'), extra=' data-next-countdown')}
        <p class="next-msg" data-next-msg hidden></p>
      </div>

      <div class="hero-actions">
        <a class="btn btn-accent" href="#ceremonies">{T("सभी कार्यक्रम देखें", "See all ceremonies")}</a>
        <a class="btn btn-ghost" href="#venue">{T("स्थल · Venue", "Venue")}</a>
      </div>
    </div>

    <a class="scroll-cue" href="#invitation" aria-label="नीचे देखें"><span></span></a>
  </header>

  <main>
    <!-- ============ INVITATION (from the patrika) ============ -->
    <section class="section invitation xp" id="invitation">
      <div class="container narrow">
        <div class="invite-card reveal rv-zoom">
          <p class="small-ganesh hi reveal">श्री गणेशाय नमः</p>
          <p class="shloka hi reveal">विघ्न हरण मंगल करण, गौरी पुत्र गणेश।<br>प्रथम निमंत्रण आपको, ब्रह्मा विष्णु महेश॥</p>

          <div class="ic-body">
            <h2 class="section-title reveal rv-blur">
              <span class="l-hi"><span class="hi">सादर आमंत्रण</span>आत्मीय स्वजन</span>
              <span class="l-en" lang="en"><span class="kick-en">A heartfelt invitation</span>Dear Loved Ones</span>
            </h2>

            <p class="lead reveal">
              <span class="l-hi hi">परम पिता परमेश्वर की असीम कृपा से हमारे परिवार में खुशियों का शुभ अवसर आया है,
                प्रसंग है हमारे लाडले</span>
              <span class="l-en" lang="en">By the boundless grace of God, a joyous occasion has come to our family:
                the wedding of our beloved</span>
            </p>

            <div class="couple-grid">
              <article class="person reveal rv-left">
                <div class="portrait"><img src="{PHOTOS['groom']}" alt="{E(GROOM['hi'])}" loading="lazy"></div>
                <p class="person-title"><span class="l-hi hi">{E(GROOM['title_hi'])}</span><span class="l-en" lang="en">The Groom</span></p>
                <h3 class="hd"><span class="l-hi">{E(GROOM['hi'])}</span><span class="l-en en-name" lang="en">{E(GROOM['en'])}</span></h3>
                {lineage_html(GROOM)}
                {lineage_en_html(GROOM)}
              </article>
              <div class="sang reveal rv-zoom">
                <svg viewBox="0 0 120 80" width="96" height="64" aria-hidden="true">
                  <circle cx="44" cy="44" r="24" fill="none" stroke="#c99a45" stroke-width="5"/>
                  <circle cx="76" cy="44" r="24" fill="none" stroke="#e2b862" stroke-width="5"/>
                  <path d="M76,14 l6,-8 l6,8 l-6,6z" fill="#f3d78f" stroke="#c99a45" stroke-width="1.5"/>
                </svg>
                <span class="hd l-hi">संग</span><span class="l-en en-sang" lang="en">with</span>
              </div>
              <article class="person reveal rv-right">
                <div class="portrait"><img src="{PHOTOS['bride']}" alt="{E(BRIDE['hi'])}" loading="lazy"></div>
                <p class="person-title"><span class="l-hi hi">{E(BRIDE['title_hi'])}</span><span class="l-en" lang="en">The Bride</span></p>
                <h3 class="hd"><span class="l-hi">{E(BRIDE['hi'])}</span><span class="l-en en-name" lang="en">{E(BRIDE['en'])}</span></h3>
                {lineage_html(BRIDE)}
                {lineage_en_html(BRIDE)}
              </article>
            </div>

            <p class="lead reveal">
              <span class="l-hi hi">के मंगल परिणयोत्सव पर आयोजित मांगलिक कार्यक्रम के निमंत्रण को स्वीकार कर
                अपना आशीर्वाद वर – वधु को प्रदान करें।</span>
              <span class="l-en" lang="en">Please accept our invitation to the wedding ceremonies and bless
                the bride and groom with your presence.</span>
            </p>
          </div>
        </div>
      </div>
    </section>
{gallery_html()}

    <!-- ============ CEREMONIES ============ -->
    <section class="section ceremonies xp" id="ceremonies">
      <div class="container">
        <p class="shloka hi reveal">वक्रतुण्ड महाकाय सूर्यकोटि समप्रभ।<br>निर्विघ्नं कुरु मे देव सर्वकार्येषु सर्वदा॥</p>
        <h2 class="section-title reveal rv-blur"><span class="hi l-hi">वैवाहिक मांगलिक कार्यक्रम</span><span class="kick-en l-en">Nine days of celebration</span>The Ceremonies</h2>

        <ol class="track reveal" aria-label="उत्सव यात्रा">
          <li class="track-line" aria-hidden="true"><span></span></li>
          {track}
        </ol>
        <p class="cp-hint hi reveal">{T("पूरी जानकारी के लिए किसी भी कार्यक्रम पर टैप करें · Tap a ceremony to see the details", "Tap a ceremony to see the details")}</p>

        <div class="cp-list">
        {panels}
        </div>

        <p class="mamera hi reveal">{T("( मामेरा प्रथा बंद है )", "( The mamera custom is discontinued )")}</p>
      </div>
    </section>

    <!-- ============ MAIN EVENT + VENUE ============ -->
    <section class="section venue xp theme-home" id="venue">
      {deco_top("lights")}
      <div class="container">
        <h2 class="section-title light reveal rv-blur"><span class="hi l-hi">कार्यक्रम स्थल</span><span class="kick-en l-en">The venue</span>{T(main['hi'], main['en_full'])}</h2>

        <div class="venue-grid single">
          <div class="venue-info reveal rv-zoom">
            <p class="vi-date hd">{T(date_hi(d_of(main)), date_en(d_of(main)))}</p>
            <p class="vi-time hi">{T(main['time_hi'], main['time_en'])}</p>
            <h3 class="hd">{T(garden['hi'], garden['en'])}</h3>
            <p class="vi-sub hi">{T(garden['sub_hi'], garden['sub_en'])}</p>
            <p class="vi-en l-hi">{E(garden['en'])}, {E(garden['sub_en'])}</p>
            <div class="vi-actions">
              <a class="btn btn-accent" href="{maps_dir(garden)}" target="_blank" rel="noopener">{PIN_SVG}{T("रास्ता देखें", "Get directions")}</a>
            </div>
          </div>
        </div>
      </div>
    </section>
{contact_html()}

    <!-- ============ FAMILY ============ -->
    <section class="section family xp" id="family">
      <div class="container narrow">
        <h2 class="section-title reveal rv-blur"><span class="hi l-hi">स्नेह निमंत्रण</span><span class="kick-en l-en">A warm invitation</span>With love from the family</h2>
        <div class="family-grid">
          <div class="fam-card reveal rv-zoom">
            <h3 class="hd">{T("प्रेषक", "Invited by")}</h3>
            {senders}
          </div>
        </div>
      </div>
    </section>
{album_html()}

    <!-- ============ SAVE THE DATE ============ -->
    <section class="section save xp" id="save-the-date">
      <div class="container narrow">
        <h2 class="section-title light reveal rv-blur"><span class="hi l-hi">तारीख याद रखें</span><span class="kick-en l-en">Mark your calendar</span>Save the Date</h2>
        <p class="save-text reveal">{T(main['hi'] + " की तारीख अपने कैलेंडर में जोड़ें और निमंत्रण परिवार व मित्रों के साथ साझा करें।", "Add the reception to your calendar and share the invitation.")}<br class="l-hi">
          <span class="en-sub l-hi">Add the reception to your calendar and share the invitation.</span></p>
        <div class="save-actions reveal">
          <!-- Google Calendar link; js/main.js switches it to the .ics file on iPhone, iPad and Mac -->
          <a class="btn btn-accent" href="{E(gcal_link(main))}" data-ics="assets/calendar/{main['slug']}.ics"
            target="_blank" rel="noopener">{CAL_SVG}{T("कैलेंडर में जोड़ें · आशीर्वाद समारोह", "Add to calendar · Reception")}</a>
          {share_buttons(share_text_home(), "", text_en=share_text_home_en())}
        </div>
      </div>
    </section>
  </main>
{music_html()}
'''
    out += footer()
    return out


# =====================================================================================
# Ceremony pages
# =====================================================================================

def build_event(ev, idx):
    d = d_of(ev)
    p = place_of(ev)
    n = len(EVENTS)
    prev_ev = EVENTS[idx - 1] if idx > 0 else None
    next_ev = EVENTS[idx + 1] if idx < n - 1 else None
    start = ms(d, ev.get("time") or "00:00")
    path = page_of(ev)

    tithi = f'<p class="ev-tithi hi">{E(ev["tithi"])}</p>' if ev.get("tithi") else ""
    time_line = f'<p class="ev-time hi">{E(ev["time_hi"])}</p>' if ev.get("time_hi") else ""

    detail_cards = [f'''<div class="dcard reveal">
            <span class="dc-ico">{CAL_SVG}</span>
            <p class="dc-k hi">दिनांक <span>· Date</span></p>
            <p class="dc-v hi">{E(date_hi(d))}</p>
            <p class="dc-en">{E(date_en(d))}</p>
            {f'<p class="dc-en hi">{E(ev["tithi"])}</p>' if ev.get("tithi") else ""}
          </div>''']
    if ev.get("time_hi"):
        detail_cards.append(f'''<div class="dcard reveal">
            <span class="dc-ico"><svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path fill="currentColor" d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm1 5v5.4l4 2.3-1 1.7-5-2.9V7z"/></svg></span>
            <p class="dc-k hi">समय <span>· Time</span></p>
            <p class="dc-v hi">{E(ev["time_hi"])}</p>
            <p class="dc-en">{E(ev["time_en"])}</p>
          </div>''')
    detail_cards.append(f'''<div class="dcard reveal">
            <span class="dc-ico">{PIN_SVG}</span>
            <p class="dc-k hi">स्थान <span>· Venue</span></p>
            <p class="dc-v hi">{E(p["hi"])}</p>
            <p class="dc-en hi">{E(p["sub_hi"])}</p>
            <p class="dc-en">{E(p["en"])}, {E(p["sub_en"])}</p>
          </div>''')

    notes = "".join(
        f'<div class="note reveal"><p class="hi">{E(hi)}</p><p class="note-en">{E(en)}</p></div>'
        for hi, en in ev.get("notes", []))

    map_block = ""
    venue_btns = ""
    if "lat" in p:
        venue_btns = (f'<a class="btn btn-deep" href="{maps_dir(p)}" target="_blank" rel="noopener">{PIN_SVG}रास्ता देखें</a>'
                      f'<a class="btn btn-line" href="{p["link"]}" target="_blank" rel="noopener">Google Maps में खोलें</a>')
    elif p.get("link"):
        venue_btns = f'<a class="btn btn-deep" href="{p["link"]}" target="_blank" rel="noopener">{PIN_SVG}लोकेशन / रास्ता देखें</a>'
    if "lat" in p:
        map_block = f'''
        <div class="map-frame reveal rv-right">
          <iframe title="{E(p['hi'])} – मानचित्र" src="{maps_embed(p)}" loading="lazy"
            referrerpolicy="no-referrer-when-downgrade" allowfullscreen></iframe>
        </div>'''

    strip = "\n          ".join(ceremony_card(e, i + 1, compact=True) for i, e in enumerate(EVENTS))
    prev_link = (f'<a class="pn pn-prev theme-{prev_ev["slug"]}" href="{page_of(prev_ev)}"><span class="pn-k">‹ पिछला</span>'
                 f'<span class="pn-v hd">{E(short_hi(prev_ev))}</span></a>') if prev_ev else '<span></span>'
    next_link = (f'<a class="pn pn-next theme-{next_ev["slug"]}" href="{page_of(next_ev)}"><span class="pn-k">अगला ›</span>'
                 f'<span class="pn-v hd">{E(short_hi(next_ev))}</span></a>') if next_ev else '<span></span>'
    tb_prev = f'<a class="tb-arrow" href="{page_of(prev_ev)}" aria-label="पिछला कार्यक्रम: {E(short_hi(prev_ev))}">‹</a>' if prev_ev else '<span class="tb-arrow is-off">‹</span>'
    tb_next = f'<a class="tb-arrow" href="{page_of(next_ev)}" aria-label="अगला कार्यक्रम: {E(short_hi(next_ev))}">›</a>' if next_ev else '<span class="tb-arrow is-off">›</span>'

    desc = f"{ev['hi']} ({ev['en']}) – रोहित संग बुलबुल। {date_hi(d)}" + (f", {ev['time_hi']}" if ev.get("time_hi") else "") + f"। {p['hi']}।"
    out = head(f"{short_hi(ev)} · {ev['en']} – रोहित संग बुलबुल", desc, path, f"assets/og/{ev['slug']}.jpg", THEMES[ev["slug"]]["t2"])
    out += f'''<body class="event-page theme-{ev['slug']}" data-event="{ev['slug']}">

  <nav class="topbar" aria-label="कार्यक्रम">
    <a class="tb-back" href="index.html#ceremonies"><span aria-hidden="true">‹</span> <span class="hi">सभी कार्यक्रम</span></a>
    <a class="tb-title hd" href="index.html">रोहित संग बुलबुल</a>
    <span class="tb-arrows">{tb_prev}{tb_next}</span>
  </nav>

  <header class="hero ev-hero">
    {deco_top(ev['top'])}
    <div class="hero-pattern" aria-hidden="true"></div>
    {fx(ev['fx'], ev['fx_colors'])}

    <div class="hero-inner">
      <p class="ev-step">मांगलिक कार्यक्रम {idx + 1} / {n} &nbsp;·&nbsp; Ceremony {idx + 1} of {n}</p>
      <div class="ev-icon">{icon_svg(ev['icon'])}</div>
      <h1 class="ev-title"><span class="ev-hi hd">{E(ev['hi'])}</span><span class="ev-en">{E(ev['en'])}</span></h1>
      <p class="ev-tag">{E(ev['tag_en'])}</p>
      <div class="divider divider-mask" aria-hidden="true"></div>
      <p class="ev-date hd">{E(date_hi(d))}</p>
      <p class="ev-date-en">{E(date_en(d))}</p>
      {tithi}
      {time_line}
      {f'<a class="ev-place hi" href="{p["link"]}" target="_blank" rel="noopener">{PIN_SVG}{E(p["hi"])} <span class="ev-map">· मैप</span></a>' if p.get("link") else f'<p class="ev-place hi">{PIN_SVG}{E(p["hi"])}</p>'}

      <div class="ev-status" data-status="{ev['slug']}">
        <p class="st-label hi" data-st-label>कार्यक्रम में शेष समय</p>
        {countdown(start)}
        <p class="st-msg" data-st-msg hidden></p>
      </div>
    </div>
    <a class="scroll-cue" href="#about" aria-label="नीचे देखें"><span></span></a>
  </header>

  <main>
    <section class="section ev-about" id="about">
      <div class="container narrow">
        <h2 class="section-title reveal rv-blur"><span class="hi">रस्म</span>{E(ev['en'])}</h2>
        <p class="about-hi hi reveal">{E(ev['about_hi'])}</p>
        <p class="about-en reveal">{E(ev['about_en'])}</p>
      </div>
    </section>

    <section class="section ev-details">
      <div class="container">
        <div class="dgrid dgrid-{len(detail_cards)}">
          {"".join(detail_cards)}
        </div>
        {notes}
        {map_block}
        <div class="ev-actions reveal">
          {venue_btns}
          <a class="btn btn-deep" href="{E(gcal_link(ev))}" target="_blank" rel="noopener">{CAL_SVG}Google Calendar</a>
          <a class="btn btn-line" href="assets/calendar/{ev['slug']}.ics" download>{CAL_SVG}Apple / Outlook</a>
          {share_buttons(share_text_event(ev), path, "btn-line")}
        </div>
      </div>
    </section>

    <section class="section ev-more">
      <div class="container">
        <h2 class="section-title reveal rv-blur"><span class="hi">सभी मांगलिक कार्यक्रम</span>All Ceremonies</h2>
        <div class="pn-row reveal">{prev_link}{next_link}</div>
        <div class="strip reveal">
          {strip}
        </div>
      </div>
    </section>
  </main>
'''
    out += footer()
    return out


# =====================================================================================
# Theme CSS, JS data, calendar files
# =====================================================================================

def build_themes_css():
    lines = ["/* Generated by tools/build.py – edit THEMES there, not here. */"]
    for slug, t in THEMES.items():
        lines.append(
            f".theme-{slug}{{--t1:{t['t1']};--t2:{t['t2']};--t3:{t['t3']};--ac:{t['ac']};--ac2:{t['ac2']};"
            f"--acink:{t['acink']};--hink:{t['hink']};--soft:{t['soft']};--surface:{t['surface']};--deep:{t['deep']}}}")
    return "\n".join(lines) + "\n"


def build_events_js():
    data = []
    for ev in EVENTS:
        d = d_of(ev)
        data.append({
            "slug": ev["slug"], "hi": ev["hi"], "short": short_hi(ev), "en": ev["en"], "page": link_of(ev),
            "dateHi": date_hi(d), "timeHi": ev.get("time_hi"), "dateEn": date_en(d), "timeEn": ev.get("time_en"),
            "start": ms(d, ev.get("time") or "00:00"), "dayStart": ms(d), "dayEnd": ms(d + dt.timedelta(days=1)),
            "hasTime": bool(ev.get("time")),
        })
    prelude = []
    for ev in NEXT_PRELUDE:
        d = d_of(ev)
        prelude.append({
            "slug": ev["slug"], "hi": ev["hi"], "en": ev["en"], "page": "#ceremonies",
            "dateHi": date_hi(d), "timeHi": None, "dateEn": date_en(d), "timeEn": None,
            "start": ms(d), "dayStart": ms(d), "dayEnd": ms(d + dt.timedelta(days=1)), "hasTime": False,
        })
    return ("/* Generated by tools/build.py – edit EVENTS there, not here. */\n"
            f"window.SITE_URL = {json.dumps(SITE_URL)};\n"
            f"window.WEDDING_EVENTS = {json.dumps(data, ensure_ascii=False, indent=2)};\n"
            "/* Shown first in the hero's next-ceremony countdown only (NEXT_PRELUDE in build.py). */\n"
            f"window.NEXT_PRELUDE = {json.dumps(prelude, ensure_ascii=False, indent=2)};\n")


def ics_escape(s):
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def ics_fold(line):
    out, cur = [], b""
    for ch in line:
        b = ch.encode("utf-8")
        if len(cur) + len(b) > (75 if not out else 74):
            out.append(cur)
            cur = b""
        cur += b
    out.append(cur)
    return "\r\n ".join(x.decode("utf-8") for x in out)


def vevent(ev):
    d = d_of(ev)
    p = place_of(ev)
    # UID is a fixed identifier (it keeps the first domain on purpose, so re-imported events don't duplicate)
    lines = ["BEGIN:VEVENT", f"UID:{ev['slug']}-{d:%Y%m%d}@rohitshadi.badiya.in", "DTSTAMP:20261212T000000Z"]
    if ev.get("time"):
        start = dt.datetime.combine(d, dt.time.fromisoformat(ev["time"]), IST).astimezone(dt.timezone.utc)
        end_t = ev.get("cal_end") or (dt.datetime.combine(d, dt.time.fromisoformat(ev["time"])) + dt.timedelta(hours=2)).strftime("%H:%M")
        end = dt.datetime.combine(d, dt.time.fromisoformat(end_t), IST).astimezone(dt.timezone.utc)
        lines += [f"DTSTART:{start:%Y%m%dT%H%M%SZ}", f"DTEND:{end:%Y%m%dT%H%M%SZ}"]
    else:
        lines += [f"DTSTART;VALUE=DATE:{d:%Y%m%d}", f"DTEND;VALUE=DATE:{d + dt.timedelta(days=1):%Y%m%d}"]
    desc = (ev["about_hi"] + (f"\n{ev['time_hi']}" if ev.get("time_hi") else "")
            + (f"\nलोकेशन: {p['link']}" if p.get("link") else "") + f"\n{SITE_URL}{page_of(ev)}")
    lines += [
        f"SUMMARY:{ics_escape(ev['hi'] + ' (' + ev['en'] + ') – रोहित संग बुलबुल')}",
        f"LOCATION:{ics_escape(p['hi'] + ', ' + p['sub_hi'])}",
        f"DESCRIPTION:{ics_escape(desc)}",
        f"URL:{SITE_URL}{page_of(ev)}",
    ]
    if "lat" in p:
        lines.append(f"GEO:{p['lat']};{p['lng']}")
    lines += [
        "BEGIN:VALARM", "TRIGGER:-PT12H", "ACTION:DISPLAY",
        f"DESCRIPTION:{ics_escape('कल: ' + ev['hi'])}", "END:VALARM",
        "END:VEVENT",
    ]
    return lines


def ics(events, name):
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Rohit weds Bulbul//Wedding//HI", "CALSCALE:GREGORIAN",
             "METHOD:PUBLISH", f"X-WR-CALNAME:{ics_escape(name)}", "X-WR-TIMEZONE:Asia/Kolkata"]
    for ev in events:
        lines += vevent(ev)
    lines.append("END:VCALENDAR")
    return "\r\n".join(ics_fold(l) for l in lines) + "\r\n"


def write(rel, text, newline="\n"):
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline=newline) as f:
        f.write(text)
    print("  wrote", rel)


# =====================================================================================
# Link-preview images (optional, needs Chrome/Edge + Pillow)
# =====================================================================================

def find_browser():
    for c in [
        shutil.which("chrome"), shutil.which("google-chrome"), shutil.which("chromium"), shutil.which("msedge"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ]:
        if c and os.path.exists(c):
            return c
    return None


def og_html(slug, top, icon, kicker, title_html, line1, line2):
    root_url = "file:///" + ROOT.replace("\\", "/").replace(" ", "%20") + "/"
    return f'''<!DOCTYPE html><html lang="hi"><head><meta charset="utf-8">
<link href="{FONTS.replace('display=swap', 'display=block')}" rel="stylesheet">
<link rel="stylesheet" href="{root_url}css/style.css"><link rel="stylesheet" href="{root_url}css/themes.css">
<style>
html,body{{margin:0;width:1200px;height:630px;overflow:hidden}}
.og{{position:relative;width:1200px;height:630px;display:grid;grid-template-columns:{'360px 1fr' if icon else '1fr'};align-items:center;
  gap:10px;padding:90px 70px 40px;box-sizing:border-box;color:var(--hink);overflow:hidden;isolation:isolate;
  background:radial-gradient(ellipse at 40% 45%,var(--t1) 0%,var(--t2) 58%,var(--t3) 100%);text-align:{'left' if icon else 'center'}}}
.og .hero-pattern{{width:900px;animation:none}}
.og-icon .ico{{width:330px;height:330px;filter:drop-shadow(0 12px 30px rgba(0,0,0,.35))}}
.og-k{{font-family:var(--font-hi-display);font-size:34px;color:var(--soft);margin:0}}
.og-t{{margin:6px 0 4px;line-height:1.05}}
.og-l1{{font-family:var(--font-hi);font-size:38px;margin:14px 0 0}}
.og-l2{{font-family:var(--font-hi);font-size:28px;margin:6px 0 0;color:var(--soft)}}
</style></head><body class="theme-{slug}">
<div class="og">
<div class="deco-top deco-{top}"></div>
<div class="hero-pattern"></div>
{f'<div class="og-icon">{icon_svg(icon)}</div>' if icon else ''}
<div><p class="og-k">{kicker}</p><div class="og-t">{title_html}</div><p class="og-l1">{line1}</p><p class="og-l2">{line2}</p></div>
</div></body></html>'''


def render_images():
    browser = find_browser()
    if not browser:
        sys.exit("Chrome/Edge not found: cannot render preview images.")
    try:
        from PIL import Image
    except ImportError:
        sys.exit("Pillow is needed for preview images: pip install pillow")
    tmp = tempfile.mkdtemp()
    jobs = []
    main = by_slug(MAIN_SLUG)
    wed = by_slug(WEDDING_SLUG)
    home_title = ('<span style="font-family:var(--font-script);font-size:132px;background:linear-gradient(180deg,#fff6d8 10%,#ecc66d 55%,#b9862c 95%);'
                  '-webkit-background-clip:text;color:transparent;padding:0 20px">Rohit <span style="font-family:var(--font-serif);font-style:italic;'
                  'font-size:42px;letter-spacing:.25em;-webkit-text-fill-color:#f3d78f;vertical-align:30px">weds</span> Bulbul</span>')
    jobs.append(("og-image.jpg", og_html("home", "toran", None, "ॐ श्री गणेशाय नमः &nbsp;·&nbsp; मंगल परिणय", home_title,
                                          f"शुभलग्न {d_of(wed).day} फरवरी &nbsp;·&nbsp; आशीर्वाद समारोह {d_of(main).day} फरवरी 2027",
                                          PLACES["garden"]["hi"] + ", जिला उज्जैन (म.प्र.)")))
    for ev in (EVENTS if MULTI_PAGE else []):
        d = d_of(ev)
        size = 96 if len(ev["hi"]) < 14 else 62
        title = (f'<span style="display:block;font-family:var(--font-hi-display);font-size:{size}px;line-height:1.15">{E(ev["hi"])}</span>'
                 f'<span style="display:block;font-family:var(--font-script);font-size:64px;color:var(--soft)">{E(ev["en"])}</span>')
        line1 = E(date_hi(d)) + (f" &nbsp;·&nbsp; {E(ev['og_time'])}" if ev.get("og_time") else "")
        jobs.append((f"og/{ev['slug']}.jpg", og_html(ev["slug"], ev["top"], ev["icon"], "रोहित संग बुलबुल · मंगल परिणय", title,
                                                     line1, E(place_of(ev)["hi"]))))
    os.makedirs(os.path.join(ROOT, "assets", "og"), exist_ok=True)
    for name, page in jobs:
        src = os.path.join(tmp, name.replace("/", "_") + ".html")
        png = os.path.join(tmp, name.replace("/", "_") + ".png")
        with open(src, "w", encoding="utf-8") as f:
            f.write(page)
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
                        "--window-size=1200,630", "--virtual-time-budget=8000", f"--screenshot={png}",
                        "file:///" + src.replace("\\", "/")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
        Image.open(png).convert("RGB").crop((0, 0, 1200, 630)).save(
            os.path.join(ROOT, "assets", name), quality=86, optimize=True, progressive=True)
        print("  rendered assets/" + name)
    shutil.rmtree(tmp, ignore_errors=True)


# =====================================================================================

def make_placeholders(force=False):
    browser = find_browser()
    if not browser:
        sys.exit("Chrome/Edge not found: cannot render placeholder photos.")
    from PIL import Image
    root_url = "file:///" + ROOT.replace("\\", "/").replace(" ", "%20") + "/"
    specs = [(PHOTOS["groom"], 600, 600, "mandap-chhaya", "letter", "R", "रोहित"),
             (PHOTOS["bride"], 600, 600, "ghar-vivah", "letter", "B", "बुलबुल"),
             (COUPLE_PHOTO, 1000, 1000, "mandap-chhaya", "couple", "", "रोहित संग बुलबुल")]
    looks = [("mehndi", "hand"), ("sangeet", "dholak"), ("haldi", "haldi"), ("shubh-lagna", "havan"),
             ("mandap-chhaya", "mandap"), ("ashirwad-samaroh", "thali")]
    for i, (src, *_) in enumerate(GALLERY):
        theme, icon = looks[i % len(looks)]
        specs.append((src, 800, 1000, theme, "icon", icon, "यादगार पल"))
    tmp = tempfile.mkdtemp()
    for rel, w, h, theme, kind, arg, label in specs:
        dest = os.path.join(ROOT, rel)
        if os.path.exists(dest) and not force:
            print("  kept", rel, "(already exists)")
            continue
        if kind == "letter":
            art = (f'<div style="font:400 {int(h * .42)}px/1 var(--font-script);background:linear-gradient(180deg,#fff6d8,#ecc66d 55%,#b9862c);'
                   f'-webkit-background-clip:text;color:transparent;padding:0 .2em">{arg}</div>')
        elif kind == "couple":
            art = (f'<div style="font:400 {int(w * .11)}px/1.1 var(--font-script);background:linear-gradient(180deg,#fff6d8,#ecc66d 55%,#b9862c);'
                   f'-webkit-background-clip:text;color:transparent;padding:0 .2em">Rohit &amp; Bulbul</div>')
        else:
            art = f'<div style="width:{int(w * .5)}px;margin:0 auto">{icon_svg(arg)}</div>'
        page = f'''<!DOCTYPE html><html lang="hi"><head><meta charset="utf-8">
<link href="{FONTS.replace('display=swap', 'display=block')}" rel="stylesheet">
<link rel="stylesheet" href="{root_url}css/style.css"><link rel="stylesheet" href="{root_url}css/themes.css">
<style>html,body{{margin:0;width:{w}px;height:{h}px;overflow:hidden}}
.ph{{position:relative;width:{w}px;height:{h}px;display:grid;place-items:center;text-align:center;overflow:hidden;isolation:isolate;color:var(--hink);
background:radial-gradient(ellipse at 50% 40%,var(--t1),var(--t2) 62%,var(--t3))}}
.ph .hero-pattern{{width:{int(max(w, h) * 1.25)}px;animation:none;opacity:.18}}
.lbl{{font:400 {int(min(w, h) * .085)}px/1.3 var(--font-hi-display);margin:.2em 0 .5em;color:var(--soft)}}
.pill{{display:inline-block;padding:.35em 1.1em;border:2px solid var(--soft);border-radius:999px;color:var(--soft);font:500 {int(min(w, h) * .045)}px var(--font-hi)}}</style>
</head><body class="theme-{theme}"><div class="ph"><div class="hero-pattern"></div><div>{art}<p class="lbl">{label}</p><span class="pill">📷 फ़ोटो जल्द</span></div></div></body></html>'''
        src_html = os.path.join(tmp, "ph.html")
        png = os.path.join(tmp, "ph.png")
        with open(src_html, "w", encoding="utf-8") as f:
            f.write(page)
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
                        f"--window-size={max(w, 600)},{h}", "--virtual-time-budget=6000", f"--screenshot={png}",
                        "file:///" + src_html.replace("\\", "/")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        Image.open(png).convert("RGB").crop((0, 0, w, h)).save(dest, quality=84, optimize=True, progressive=True)
        print("  placeholder", rel)
    shutil.rmtree(tmp, ignore_errors=True)


def main():
    print("Building site in", ROOT)
    write("css/themes.css", build_themes_css())
    write("js/events-data.js", build_events_js())
    write("index.html", build_home())
    for i, ev in enumerate(EVENTS):
        path = os.path.join(ROOT, page_of(ev))
        if MULTI_PAGE:
            write(page_of(ev), build_event(ev, i))
        elif os.path.exists(path):
            os.remove(path)
            print("  removed", page_of(ev), "(MULTI_PAGE is off)")
    write("assets/calendar/rohit-weds-bulbul.ics", ics(EVENTS, "रोहित संग बुलबुल – मंगल परिणय"), newline="")
    for ev in EVENTS:
        write(f"assets/calendar/{ev['slug']}.ics", ics([ev], f"{ev['hi']} – रोहित संग बुलबुल"), newline="")
    if "--placeholders" in sys.argv:
        make_placeholders(force="--force" in sys.argv)
    if "--images" in sys.argv:
        render_images()
    print("Done.")


if __name__ == "__main__":
    main()
