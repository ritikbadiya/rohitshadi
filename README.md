# रोहित संग बुलबुल · Rohit weds Bulbul 💍

The मंगल परिणय wedding website. It has a home page plus one themed page for each ceremony, all
taken from the patrika.

Planned address: **https://rohitshadi.badiya.in**

| Page | Ceremony | Date |
|------|----------|------|
| `mata-poojan.html` | माता पूजन | Tue 9 Feb 2027 (माघ सुदी 3) |
| `ganesh-poojan.html` | गणेश पूजन | Wed 10 Feb (सुदी 4) |
| `haldi.html` | हल्दी | Fri 12 Feb |
| `mehndi.html` | मेहंदी | Sat 13 Feb |
| `mandap-chhaya.html` | मण्डप छाया | Sun 14 Feb (सुदी 8) |
| `ghar-vivah.html` | घर विवाह | Mon 15 Feb (सुदी 9) |
| `shubh-lagna.html` | शुभलग्न, with the baraat at 7:00 AM | Tue 16 Feb (सुदी 10) |
| `sangeet.html` | संगीत संध्या | Wed 17 Feb |
| `ashirwad-samaroh.html` | आशीर्वाद समारोह एवं स्वरुचिभोज, from 4:00 PM | Thu 18 Feb, श्री वैदेव गार्डन, माकड़ोन |

On GitHub Pages each page also works without `.html`, for example `rohitshadi.badiya.in/haldi`.

The pages change by themselves as the dates pass. The home page counts down to the next ceremony and
says "आज" on the day. Every ceremony card gets a badge: "X दिन शेष" (days left), "आज" (today) or
"सम्पन्न ✓" (done). A progress track fills up as the ceremonies are completed. All times are in Indian
Standard Time.

## Changing anything: edit one file, then rebuild

All the details live in **`tools/build.py`**, in the `DATA` section at the top. That covers dates,
tithi, places, the text about each ceremony, the family names and the colours of each page.
After editing, run:

```bash
python tools/build.py            # regenerates all pages, js/events-data.js, css/themes.css, calendar files
python tools/build.py --images   # also re-renders the WhatsApp preview images (needs Chrome + Pillow)
```

Don't edit the generated `.html` files, `css/themes.css` or `js/events-data.js` by hand. The next
build overwrites them. Shared styles are in `css/style.css`, and the live behaviour (countdowns,
badges, petals, sharing) is in `js/main.js`.

Common edits in `tools/build.py`:
- **Add a time to a ceremony:** add `time="18:00", time_hi="शाम 06:00 बजे", time_en="6:00 PM"` to it in `EVENTS`.
- **Change a place:** edit `PLACES`, or set a ceremony's `place=` to a different key.
- **Photos of the couple:** put `rohit.jpg` / `bulbul.jpg` in `assets/`, then in `build_home()` replace
  `<span aria-hidden="true">R</span>` with `<img src="assets/rohit.jpg" alt="रोहित">` (same for B).

To preview, double-click `index.html`. The map and fonts need an internet connection.

## Privacy
- The patrika's two mobile numbers and the long family lists (दर्शनाभिलाषी, मामा पक्ष, ननिहाल पक्ष …) are
  **left off** the site on purpose. Only the couple's grandparents, parents and the प्रेषक names are shown.
- `PATRIKA.pdf` is listed in `.gitignore`, so it is never uploaded or published.

---

## Deployment: GitHub Pages at rohitshadi.badiya.in (free)

- Repo: <https://github.com/ritikbadiya/rohitshadi> (public, branch `main`)
- DNS for `badiya.in` is at **GoDaddy**. The existing `badiya.in` site comes from the
  `ritikbadiya.github.io` repo and is **not affected**: the wedding site lives on its own subdomain.

1. **Turn on Pages:** in the repo, go to **Settings → Pages**, choose **Deploy from a branch**, then
   branch `main` and folder `/ (root)`, and **Save**.
2. **Custom domain:** the same screen should show `rohitshadi.badiya.in` (from the `CNAME` file).
   If it's empty, type it in and **Save**.
3. **GoDaddy DNS:** go to My Products → `badiya.in` → **DNS** → **Add New Record**:

   | Type  | Name         | Value                    | TTL    |
   |-------|--------------|--------------------------|--------|
   | CNAME | `rohitshadi` | `ritikbadiya.github.io`  | 1 Hour |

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
