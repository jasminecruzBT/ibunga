"""Site settings. Edit these, then run `python build.py`."""

# Site name. Was "Teman Mama" (working name) until 8 Dec 2026; "Ibunga" chosen after a name screen
# (research/name-screen-2026-12-08-ibunga.md). Write it as ONE word: "BUNGA" alone is registered by others.
# Styled all small letters, "ibunga" (owner, 8 Dec 2026) - also at the start of a sentence.
SITE_NAME = "ibunga"

# Full web address, no trailing slash. Moved from https://jasminecruzbt.github.io/teman-mama on 8 Dec 2026;
# the old address now hands each visitor (and her saved data) over to this one - see moved/README.md.
# Leave empty until then: canonical links, language alternates and sitemap.xml are skipped.
BASE_URL = "https://ibunga.my"
# The site's own social accounts (checked 8 Dec 2026: both exist, bio + link to ibunga.my, no posts yet).
# Listed as "sameAs" in every page's schema.org labels so Google and AI tools connect them to the site.
SOCIAL_URLS = ["https://www.tiktok.com/@ibunga.my", "https://www.instagram.com/ibunga.my/"]

# Shown on the About / Privacy pages and on the "list your centre" buttons.
# Leave empty to hide those buttons.
CONTACT_EMAIL = ""

# Google Form for visitors' ideas ("ibunga feedback" in jasminecruz808@gmail.com's Drive, renamed 8 Dec 2026;
# answers go to the "ibunga feedback (Responses)" Google Sheet). Empty = no feedback page.
FEEDBACK_FORM_URL = "https://docs.google.com/forms/d/e/1FAIpQLSewxoy7o94ZNm-SHx7gfL28mLz7VyCFgVZvcX9OZTU3Kggq6A/viewform"

# "Tanya ibu-ibu" forum: your Supabase project (Project Settings > API). The anon public key is meant
# to be public - the database only allows reads and the checked write functions in supabase/forum.sql.
# Leave both empty to hide the forum (no menu entry, no page).
FORUM_SUPABASE_URL = "https://qdkmkclossadonnykdyq.supabase.co"
FORUM_SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InFka21rY2xvc3NhZG9ubnlrZHlxIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTU5OTY5NjUsImV4cCI6MjExMTU3Mjk2NX0._s_djYTwIcEEedwZI53KHfrfU_bYTey0I6r0SVobsMA"

# "Install the app" button: a link in the footer of every page and a card on the home page. Android phones get the
# browser's own install prompt; iPhones get 3 steps (Share > Add to Home Screen > Add). Owner, 8 Dec 2026: switch it on
# TOGETHER WITH the move to the new web address - an icon installed on the old address would point at the wrong place.
INSTALL_BUTTON = True

# Google AdSense publisher id, e.g. "ca-pub-1234567890123456". Empty = no ads at all.
ADSENSE_CLIENT = ""
# Optional manual ad units (slot ids from your AdSense account). With none set,
# AdSense "Auto ads" decides where to place ads.
AD_SLOTS = {"in_content": "", "bottom": ""}

# Shop links. Each item on the hospital-bag list links to a Shopee search.
# After joining the Shopee Affiliate Programme, paste your affiliate links here
# (key = the item key used in content/pages.py), and they replace the plain search links.
SHOP_SEARCH_URL = "https://shopee.com.my/search?keyword={q}"
# Made 25 Nov 2026 in the Shopee Affiliate dashboard (Offer > Custom Link), tagged
# Sub_id1=temanmama, Sub_id2=hospitalbag. Each points at a Shopee CATEGORY page
# (search pages don't earn commission). Shopee's tree is only 2 levels deep, so some
# items share a category.
AFFILIATE_LINKS = {
    "nursing_tops": "https://s.shopee.com.my/5LDkUZdhXe",          # Women Clothes > Maternity Wear
    "nursing_bra": "https://s.shopee.com.my/5LDkUZdhXe",           # Women Clothes > Maternity Wear
    "maternity_pads": "https://s.shopee.com.my/5VXAgsd4Ch",        # Baby & Toys > Maternity Care
    "disposable_underwear": "https://s.shopee.com.my/5VXAgsd4Ch",  # Baby & Toys > Maternity Care
    "nipple_cream": "https://s.shopee.com.my/6L6HgPZtVs",          # Baby & Toys > Feeding & Nursing
    "baby_bottles": "https://s.shopee.com.my/6L6HgPZtVs",          # Baby & Toys > Feeding & Nursing (bottles)
    "straw_bottle": "https://s.shopee.com.my/6VPhsiZGAv",          # Home & Living > Kitchen & Dining
    "newborn_clothes": "https://s.shopee.com.my/60TRHnbABq",       # Baby & Kids Fashion > Baby Clothing
    "mittens": "https://s.shopee.com.my/60TRHnbABq",               # Baby & Kids Fashion > Baby Clothing
    "swaddle": "https://s.shopee.com.my/1LhbjFf3l8",               # Baby & Toys > Nursery
    "blanket": "https://s.shopee.com.my/1LhbjFf3l8",               # Baby & Toys > Nursery
    "newborn_diapers": "https://s.shopee.com.my/1W11vYeQQB",       # Baby & Toys > Diapers & Potties
    "wipes": "https://s.shopee.com.my/9AQT3eBErg",                 # Baby & Toys > Bath & Toiletries
    "car_seat": "https://s.shopee.com.my/9072rLBsCf",              # Baby & Toys > Baby Gear
    "powerbank": "https://s.shopee.com.my/8pncf2CVXe",             # Mobile & Accessories > Powerbanks
}
