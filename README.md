# Ibunga (was Teman Mama)

Free pregnancy and pantang website for Malaysian families, in English and Bahasa Melayu.
It's a static site (plain HTML, CSS and JS) that you can host free on GitHub Pages or Cloudflare Pages.
It earns money from ads (Google AdSense) and from Shopee affiliate links on the hospital-bag list.

## Pages (each in `/en/` and `/ms/`)
| Page | What it does |
|---|---|
| Home | "Which week am I?" from due date or last period |
| Week by week (4-40) | Baby size (Malaysian fruits), growth, body changes, a to-do and warning signs, one page per week |
| Pantang planner | Malay 44 / Chinese 30 / Indian 40 days or custom: dated timeline before and after the birth |
| Confinement cost | Typical 2026 prices, a 4-quote comparer (price per day, nurse ratio warning), questions to ask |
| Hospital bag | 27-item checklist saved on the phone, Shopee links |
| Maternity leave | 98-day maternity and 7-day paternity leave dates (Employment Act 1955, amended 2023) |
| Milk & diaper prices | Official government prices (KPDN PriceCatcher) by state and district, with the 5 cheapest shops |
| Taska & tadika | Google Maps search near you or by district, what to check, registration and tax-relief notes |
| About, Privacy | Disclaimer, sources, ads and affiliate disclosure |
| Feedback | Embedded Google Form ("ibunga feedback", answers in a Google Sheet) |
| Quick answers in Cari (every page) | The search box shows a quick-answer card above the results and popular-topic chips when empty (8 Dec 2026: replaced the separate "Tanya Ibu" chat button). Keyword matching in EN/BM (`BOT_KW`/`BOT_ANS` in build.py, `quickAnswer()` in app.js), no AI; warning-sign words always get the red go-to-hospital / 999 card; "week 20" gives the baby-size answer; "which week" uses the saved due date. The bottom bar's 4th button is now Forum. |
| Search engines & AI tools (every page) | robots.txt + sitemap.xml (all pages), canonical + hreflang EN/BM links, and (8 Dec 2026) schema.org JSON-LD labels in each page head: Organization, WebSite, WebPage + breadcrumb (Home > page, or Home > Week by week > Week N). site/llms.txt lists the menu pages with EN + BM links for AI tools. All built in write_page() and at the end of build.py. |
| Logo (8 Dec 2026) | Logo B3 "Pelukan": mum hugging baby inside a flower, baby in yellow as the flower centre. One drawing in brand/make_logo.py makes every file: brand/ (master SVGs, 1080 px profile photo for TikTok/Instagram, logo + word banners light/dark, 1200x630 share picture) and the site icons (static/logo.svg header + browser tab, favicon-48.png, icon-192/512, maskable, apple-touch-icon, share.png; root-files/favicon.ico). Re-run it after any change to the drawing. |

Product photos on the prices page come from Shopee's image server; the chosen photos are in `site-data/product-images.json`. Formula gets photos only - never shop links, ads or commission.

The "Prices / Harga" tab opens a drop-down (product groups + search); the prices page has a search box and a product-type filter (`?q=` and `#grp-<group>` work as links).

The confinement quote comparer's drop-down reads `site-data/confinement.json`: typical package types plus real centres with their own published prices (source link + date checked).
`.github/workflows/check-centres.yml` re-checks every centre's price on its own website every 3 months (25 Feb/May/Aug/Nov, or run it by hand from the Actions tab): prices still there get today's date; anything changed, gone or past its `valid_until` promo date opens a GitHub issue.

Design: one menu button on the left (a `<details>` drop-down), ⓘ tips (`tip()` in build.py, `makeTip()` in app.js) for secondary notes, accordions for long lists. Safety information (warning signs, pantang safety) always stays visible.

Nothing a visitor types leaves their phone: it's kept in the browser's local storage. There are no accounts and no server.

## Build
```
python build.py                 # writes ./site
python build.py --ad-preview    # same, with grey boxes showing where ads go
```
Preview locally: `python -m http.server 8766 --directory site`, then open http://localhost:8766

## Refresh prices
```
pip install pandas pyarrow
python scripts/update_prices.py <folder with the PriceCatcher .parquet files>
python build.py
```
Files come from https://storage.data.gov.my/pricecatcher/ (`lookup_item.parquet`, `lookup_premise.parquet`, `pricecatcher_YYYY-MM.parquet`).
On GitHub, `.github/workflows/deploy.yml` publishes the site on every push and refreshes prices every Monday.

## Before going live (edit `config.py`)
1. **Name**: "Ibunga" (chosen 8 Dec 2026; was the working name "Teman Mama"). Screen: `research/name-screen-2026-12-08-ibunga.md`.
2. **Web address**: https://ibunga.my (bought 8 Dec 2026 at Shinjiru; ibunga.com too). The old address jasminecruzbt.github.io/teman-mama is served by the separate `teman-mama` repo, which hands visitors and their saved data over (see `moved/`).
3. **Email**: set `CONTACT_EMAIL` (shows "get listed" buttons for confinement centres and taska).
4. **Ads**: apply for Google AdSense with the live site, then set `ADSENSE_CLIENT` (and `AD_SLOTS` if you make manual ad units). `ads.txt` is generated for you.
5. **Affiliate**: join the Shopee Affiliate Programme and paste your links into `AFFILIATE_LINKS`.
6. Rebuild with `python build.py` and publish the `site/` folder.

## Content rules
- General information only: no diagnosis or treatment advice; always "ask your doctor or clinic".
- No ads, affiliate links or promotion for infant formula (Step 1/2). Price information only.
