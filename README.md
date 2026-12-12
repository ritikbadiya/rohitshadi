# Rohit weds Bulbul 💍

Wedding invitation website: **Thursday, 18 February 2027 · Vaidai Garden, Makdon, Ujjain (M.P.)**

Planned address: **https://rohitwedsbulbul.badiya.in**

It is a plain static site (HTML, CSS and JavaScript, with no build step), so it can be hosted for free on GitHub Pages or Cloudflare Pages.

```
index.html               the page
css/style.css            styles
js/main.js               countdown, petals, share buttons
assets/                  toran, mandala, icons, link-preview image, calendar file
CNAME                    custom domain for GitHub Pages
.nojekyll                tells GitHub Pages to serve files as-is
```

To preview it, double-click `index.html`. The map and fonts need an internet connection.

---

## Deploy on GitHub Pages (free)

### 1. Create the repository
1. Go to <https://github.com/new>.
2. Name it, for example `rohit-weds-bulbul`, and make it **Public**. Free GitHub Pages needs a public repo.
3. Don't add a README, .gitignore or license, because this folder already has files.

### 2. Push this folder
```bash
cd "D:\Rohit Marriage"
git remote add origin https://github.com/<your-username>/rohit-weds-bulbul.git
git push -u origin main
```

### 3. Turn on Pages
Repo → **Settings → Pages**
- **Source:** Deploy from a branch
- **Branch:** `main`, folder `/ (root)` → **Save**

The site will be live at `https://<your-username>.github.io/rohit-weds-bulbul/` within a minute or two.

### 4. Connect `badiya.in`
In the same **Settings → Pages** screen, the **Custom domain** box should already show
`rohitwedsbulbul.badiya.in` (it comes from the `CNAME` file). If it's empty, type it in and save.

Then add one DNS record wherever `badiya.in` is managed (your domain registrar, or Cloudflare):

| Type  | Name / Host        | Value / Target              | TTL  |
|-------|--------------------|-----------------------------|------|
| CNAME | `rohitwedsbulbul`  | `<your-username>.github.io` | Auto |

> **On Cloudflare:** set *Proxy status* to **DNS only** (grey cloud). GitHub needs to see the
> record directly to issue the free HTTPS certificate.

### 5. Turn on HTTPS
Once GitHub shows *"DNS check successful"* (a few minutes, sometimes up to a few hours), tick
**Enforce HTTPS** in Settings → Pages.

### 6. (Recommended) Verify the domain
GitHub → your profile **Settings → Pages → Add a domain** → enter `badiya.in` and add the TXT record it gives you.
After that, no other GitHub account can attach any `*.badiya.in` subdomain to their site.

---

## Alternative: Cloudflare Pages (also free)
1. <https://dash.cloudflare.com> → **Workers & Pages → Create → Pages → Connect to Git** → pick this repo.
2. Framework preset: **None**. Build command: *(empty)*. Output directory: `/`.
3. After it deploys: **Custom domains → Set up a domain** → `rohitwedsbulbul.badiya.in`.
   If `badiya.in` already uses Cloudflare DNS, the record is created for you.

Use one host or the other, not both, for the same subdomain.

---

## Using the main domain `badiya.in` instead of a subdomain
1. Change the `CNAME` file to contain just `badiya.in`.
2. Replace `rohitwedsbulbul.badiya.in` with `badiya.in` in `index.html`, `js/main.js` and
   `assets/rohit-weds-bulbul.ics`.
3. DNS records:

| Type | Name  | Value |
|------|-------|-------|
| A    | `@`   | `185.199.108.153` |
| A    | `@`   | `185.199.109.153` |
| A    | `@`   | `185.199.110.153` |
| A    | `@`   | `185.199.111.153` |
| CNAME| `www` | `<your-username>.github.io` |

---

## Making changes

**Ceremony timings / more events (Haldi, Mehndi, Sangeet, Baraat…):**
In `index.html`, find the `<article class="event">` card in the *Wedding Day* section, copy it
once per ceremony, and edit the text.

**Photos of Rohit and Bulbul:**
Create an `images/` folder, add `rohit.jpg` and `bulbul.jpg` (square photos work best), and in
`index.html` replace `<span aria-hidden="true">R</span>` with `<img src="images/rohit.jpg" alt="Rohit">`
(same for Bulbul). There's a comment next to each spot.

**Exact map pin for the venue:**
1. Find Vaidai Garden on Google Maps, then **Share → Embed a map → Copy HTML**. Put the `src="…"` URL
   into the `<iframe>` in the *Venue* section.
2. Use **Share → Copy link** for the `href` of the **Get Directions** button.

**WhatsApp link preview:** `assets/og-image.jpg` (1200×630). If you change the text on the site,
remember this image still shows the old details until you replace it. WhatsApp caches previews,
so a new image can take a while to show up in chats that already had the link.

After any change:
```bash
git add -A
git commit -m "Update wedding details"
git push
```
GitHub Pages picks it up in about a minute.
