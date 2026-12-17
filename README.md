# रोहित संग बुलबुल · Rohit weds Bulbul 💍

The मंगल परिणय wedding website: **one page**, built from the patrika.

Address: **https://rohitwedsbulbul.badiya.in**

What a guest sees, top to bottom:
1. **Opening cover:** tapping "निमंत्रण खोलें" opens the invitation (the two doors slide apart) and starts
   the music. It shows once per visit. The 🎵 button at the bottom right turns the music on or
   off, and the site remembers the choice.
2. **Hero:** names, the two main dates, and a live countdown to the next ceremony. The countdown starts
   with **शुभारंभ** on 8 February (`NEXT_PRELUDE`), then माता पूजन and the rest.
3. **निमंत्रण:** the patrika text, with photos and both families' lineage.
4. **Album:** the couple's photos: one big photo, then five more (tap one to enlarge it).
5. **कार्यक्रम:** all nine ceremonies. **Tap a panel to open it; opening one closes the others, so only
   one is open at a time.** It shows the date, tithi, place (with a "मैप देखें" link) and
   dress code. शुभलग्न also has the baraat plan.
6. **स्थल:** आशीर्वाद समारोह at श्री वैदेव गार्डन, with a "रास्ता देखें" (directions) button.
7. **संपर्क:** helpline for चंद्रप्रकाश, राहुल and रोहित बढ़िया, with call and WhatsApp icons.
8. **प्रेषक**, the **फ़ोटो और वीडियो** album (coming soon), and **save the date**: one
   "कैलेंडर में जोड़ें" button for आशीर्वाद समारोह (Google Calendar, or Apple Calendar on iPhone/Mac) plus sharing.

Each section expands from a card to full width as you reach it, and its content (titles, photos, cards)
fades, zooms or slides in as it scrolls into view. The badges change by themselves as the dates pass: "X दिन शेष" (days left),
"आज" (today) and "सम्पन्न ✓" (done). All times are in Indian Standard Time.

| Ceremony | Date | Place |
|----------|------|-------|
| माता पूजन | Tue 9 Feb 2027 (माघ सुदी 3) | निवास स्थान, माकड़ोन |
| गणेश पूजन | Wed 10 Feb (सुदी 4) | निवास स्थान, माकड़ोन |
| हल्दी | Fri 12 Feb | निवास स्थान, माकड़ोन |
| मेहंदी | Sat 13 Feb | निवास स्थान, माकड़ोन |
| मण्डप छाया | Sun 14 Feb (सुदी 8) | निवास स्थान, माकड़ोन |
| घर विवाह | Mon 15 Feb (सुदी 9) | निवास स्थान, माकड़ोन |
| शुभलग्न: gather at home 6:30 AM, baraat leaves 7:00 AM | Tue 16 Feb (सुदी 10) | लसूड़िया कुलमी (बाँध) |
| संगीत संध्या | Wed 17 Feb | निवास स्थान, माकड़ोन |
| आशीर्वाद समारोह एवं स्वरुचिभोज, from 4:00 PM | Thu 18 Feb | श्री वैदेव गार्डन, माकड़ोन |

## Changing anything: edit one file, then rebuild

All the details live in **`tools/build.py`**, in the `DATA` section at the top. Edit it, then run:

```bash
python tools/build.py                  # regenerates index.html, js/events-data.js, css/themes.css, calendar files
python tools/build.py --placeholders   # makes dummy photos, but only for photo files that don't exist yet
python tools/build.py --images         # re-renders the WhatsApp preview image (needs Chrome + Pillow)
```

Don't edit `index.html`, `css/themes.css` or `js/events-data.js` by hand. The next build overwrites
them. Shared styles are in `css/style.css`, and the live behaviour is in `js/main.js`.

**हिंदी / English:** the switch at the bottom left changes the whole site in place, and the site remembers
the choice. Every text is written in both languages in `tools/build.py` with `T("हिंदी", "English")`;
the sacred lines (श्री गणेशाय नमः and the two shlokas) stay in Devanagari in both.

Common edits in `tools/build.py`:
- **Helpline numbers:** edit `CONTACTS`, e.g. `dict(name="नाम", en="Name", phone="98XXXXXXXX")` (`role` is
  optional). Each entry gets a call icon and a WhatsApp icon. Note that the numbers are public.
- **Photos** live in `assets/photos/` as web-sized copies (about 1300 px, no metadata):
  `rohit.jpg` / `bulbul.jpg` (square, face-centred: the invitation portraits), `cover.jpg` (the arch photo
  on the opening screen), `couple.jpg` (the big Album photo; landscape works best) and `gallery-1.jpg` …
  `gallery-5.jpg`. To swap one, overwrite it with the same name. `GALLERY` sets captions and, optionally,
  which part of a photo stays in view when a tile crops it. The full-size originals stay in `images/`,
  which is not uploaded.
- **After the wedding:** paste the Google Photos / Drive album link into `ALBUM_URL`. The "coming soon"
  card then becomes an "एल्बम देखें" button.
- **Dress code:** edit `DRESS`. **Baraat timings:** `BARAAT`.
- **Add a time to a ceremony:** add `time="18:00", time_hi="शाम 06:00 बजे", time_en="6:00 PM"` to it in `EVENTS`.
- **Music:** the site plays `assets/music/wedding-music.m4a` on a loop: the first two songs (0:00–10:39,
  about 8 MB) of the hour-long `assets/music/music.opus`, made by `python tools/cut_music.py`. The long
  file stays on the laptop (it's in `.gitignore`). For a different part, change `START` / `END` in that
  script and run it again; the clean song breaks are listed at its top. (`tools/make_music.py` makes
  the earlier synthesised shehnai loop, `shehnai.wav`, which the site no longer uses.)

**Want one page per ceremony again?** Set `MULTI_PAGE = True` and rebuild. That brings back the
nine themed pages and links to them from each panel. The original multi-page version is also saved as
git tag `v1-multi-page`.

To preview, double-click `index.html`. The map and fonts need an internet connection.

## Preview on your phone while editing

```bash
python tools/serve.py
```

On a phone on the same Wi-Fi, open the address the server prints (`http://<laptop address>:8000/`). The
address can change when the laptop joins another network: open http://localhost:8000/__qr on the laptop
and scan the QR code with the phone instead of typing it.

Saving `tools/build.py` rebuilds the site automatically, and any open page (phone or computer) reloads
by itself after every change, so you never need to run the build or refresh by hand. `PATRIKA.pdf` and
`.git` are not served. The first time, Windows asks whether Python may accept connections:
allow it, or the phone can't connect. The server keeps running across Wi-Fi changes; it stops only when
the terminal (or the Claude session that started it) closes. Stop it yourself with Ctrl+C.

## Office invitation (PDF)
`python tools/make_invite_pdf.py` writes `print/Rohit-Bulbul-Wedding-Invitation.pdf`: a 4-page English invitation
for colleagues (reception details, the 14–18 Feb schedule, venue map and website QR codes, all tappable). It is
committed, so it is also online at https://rohitwedsbulbul.badiya.in/print/Rohit-Bulbul-Wedding-Invitation.pdf.
It also writes `print/Rohit-Bulbul-Website-QR.png`: the card's website QR code as a large PNG for printed
stickers. Run the command again after any change and commit the new files.

**Vehicle poster:** `python tools/make_vehicle_poster.py` writes `print/Rohit-Bulbul-Vehicle-Poster.pdf` (A4
landscape, vector) and a 300 dpi `.png`: a white page with bunting, confetti and very large ROHIT / weds / BULBUL,
made for an ordinary colour printer (nothing within 9 mm of the edges, print-safe colours). Print it at
"Actual size / 100%", landscape, best quality.

**Poster templates:** `python tools/make_poster_templates.py` writes `print/Rohit-Bulbul-Vehicle-Poster-Templates.pdf`,
twelve A4 landscape styles, one per page, plus a 300 dpi PNG per page in `print/poster-templates/`.
Pages 1-6 (English names, Hindi lines): marigold & bells, rangoli corners, festive band, royal arch, sunburst badge,
split panel. Pages 7-12 (all Hindi): शुभ-लाभ & kalash, bubbly pop, royal green & gold, lotus pond,
lantern night, Hindi typography.

## Privacy
- The long family lists from the patrika (दर्शनाभिलाषी, मामा पक्ष, ननिहाल पक्ष …) are **left off** the site on
  purpose. Only the couple's grandparents, parents and the प्रेषक names are shown.
- The only phone numbers on the site are the three helpline numbers in `CONTACTS`, and they are public.
- `PATRIKA.pdf` is listed in `.gitignore`, so it is never uploaded or published.

---

## Deployment: GitHub Pages at rohitwedsbulbul.badiya.in (free)

- Repo: <https://github.com/ritikbadiya/rohitshadi> (public, branch `main`)
- DNS for `badiya.in` is at **GoDaddy**. The existing `badiya.in` site comes from the
  `ritikbadiya.github.io` repo and is **not affected**: the wedding site lives on its own subdomain.

1. **Turn on Pages:** in the repo, go to **Settings → Pages**, choose **Deploy from a branch**, then
   branch `main` and folder `/ (root)`, and **Save**.
2. **Custom domain:** the same screen should show `rohitwedsbulbul.badiya.in` (from the `CNAME` file).
   If it's empty, type it in and **Save**.
3. **GoDaddy DNS:** go to My Products → `badiya.in` → **DNS** → **Add New Record**:

   | Type  | Name         | Value                    | TTL    |
   |-------|--------------|--------------------------|--------|
   | CNAME | `rohitwedsbulbul` | `ritikbadiya.github.io`  | 1 Hour |

   Don't change the existing `@` A records or the `www` CNAME; those serve the current badiya.in site.
4. Wait for GitHub's Pages screen to say *DNS check successful* (usually 10–60 minutes), then tick
   **Enforce HTTPS**.
5. Recommended, if not done already: in your GitHub profile, go to **Settings → Pages → Add a domain** and
   verify `badiya.in` with the TXT record it gives. Then no other GitHub account can attach a
   `*.badiya.in` subdomain to their site.

**Alternative, Cloudflare Pages (also free):** go to Workers & Pages → Create → Pages → Connect to Git,
and pick this repo. Use no framework and no build command, with output directory `/`. Then add the
custom domain.

## After every change
```bash
python tools/build.py
git add -A
git commit -m "Update wedding details"
git push
```
GitHub Pages updates in about a minute. WhatsApp caches link previews, so a new preview image can take
a while to show up in chats that already have the link.
