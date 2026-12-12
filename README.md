# रोहित संग बुलबुल · Rohit weds Bulbul 💍

The मंगल परिणय wedding website. It has a home page plus one themed page for each ceremony, all
taken from the patrika.

Planned address: **https://rohitwedsbulbul.badiya.in**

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

On GitHub Pages each page also works without `.html`, for example `rohitwedsbulbul.badiya.in/haldi`.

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

## Deploy on GitHub Pages (free)

1. **Create the repo:** go to <https://github.com/new>, name it e.g. `rohit-weds-bulbul`, make it **Public**,
   and don't add a README.
2. **Push:**
   ```bash
   cd "D:\Rohit Marriage"
   git remote add origin https://github.com/<your-username>/rohit-weds-bulbul.git
   git push -u origin main
   ```
3. **Turn on Pages:** in the repo, go to **Settings → Pages**, choose **Deploy from a branch**, then
   branch `main` and folder `/ (root)`, and **Save**.
4. **Custom domain:** the same screen should show `rohitwedsbulbul.badiya.in` (from the `CNAME` file).
   Then add this DNS record wherever `badiya.in` is managed:

   | Type  | Name               | Value                       |
   |-------|--------------------|-----------------------------|
   | CNAME | `rohitwedsbulbul`  | `<your-username>.github.io` |

   On Cloudflare, set **Proxy status: DNS only** (grey cloud) so GitHub can issue the HTTPS certificate.
5. Once GitHub says *DNS check successful*, tick **Enforce HTTPS**.
6. Recommended: in your GitHub profile, go to **Settings → Pages → Add a domain** and verify `badiya.in`
   with the TXT record it gives. Then nobody else can attach a `*.badiya.in` subdomain to their site.

**Using the main domain `badiya.in` instead of the subdomain:** put `badiya.in` in `CNAME`, change
`SITE_URL` in `tools/build.py`, and rebuild. Then add A records for `@` pointing to `185.199.108.153`,
`185.199.109.153`, `185.199.110.153` and `185.199.111.153`, plus a `www` CNAME to `<your-username>.github.io`.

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
