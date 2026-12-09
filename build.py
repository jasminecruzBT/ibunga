"""Build the static site into ./site

    python build.py               normal build
    python build.py --ad-preview  show grey boxes where ads will go (for checking layout)

Content lives in content/weeks.py and in the page functions below.
Price data comes from site-data/ (made by scripts/update_prices.py).
"""
import argparse
import datetime
import statistics
import html
import json
import os
import re
import shutil
from urllib.parse import quote_plus

import config
from content import extra
from content import weeks as wk
from content import topics as tp
from content import topics2 as t2
from content import topics3 as t3
from content import topics4 as t4
from content import illus
from content import photos as ph
from content import ivf

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "site")
LANGS = ("en", "ms")
TODAY = datetime.date.today()
VER = datetime.datetime.now().strftime("%Y%m%d%H%M")
AD_PREVIEW = False
WRITTEN = []  # (lang, path) for the sitemap
PAGE_META = {}  # (lang, path) -> (title, description), for llms.txt (8 Dec 2026)


def esc(s):
    return html.escape(str(s), quote=True)


def tr(lang):
    return lambda en, ms: ms if lang == "ms" else en


NAV = [
    # (page, English, Malay, icon, colour class); entries starting with "#" are group headings
    ("index.html", "Home", "Utama", "🏠", "t-home"),
    # top level so it's one tap away from any page (owner asked for it in the menu, 3 Dec 2026)
    ("klinik.html", "My klinik's number", "Nombor klinik saya", "📞", "t-klinik"),
    # top level too (owner, 7 Dec 2026): groceries are for every stage, not only mums with a baby
    ("prices.html", "Prices: groceries, baby things & pantang", "Harga barang keperluan", "🛒", "t-prices"),
    ("#before", "Before pregnancy", "Sebelum hamil", "🌱", ""),
    # owner's order (3 Dec 2026, changed from journey order the same day): fertile days, early signs, then planning
    ("fertility.html", "Fertile days", "Hari subur", "🌸", "t-fert"),
    ("early-signs.html", "Early signs & pregnancy tests", "Tanda awal hamil & ujian kehamilan", "🧪", "t-signs"),
    ("planning.html", "Planning a pregnancy", "Persediaan hamil", "📝", "t-plan"),
    # added 8 Dec 2026 (owner: "add ivf treatments ... price, place, how why what when") - own page, after planning
    ("ivf.html", "IVF & fertility treatment", "IVF & rawatan kesuburan", "🧫", "t-plan"),
    ("#preg", "Pregnant", "Sedang hamil", "🤰", ""),
    # ordered by what a pregnant mum is most likely to need: her week and check-ups, "is this normal?",
    # staying healthy, then getting ready for the birth, names, and the money pages
    ("weeks/index.html", "Week by week", "Minggu demi minggu", "📅", "t-weeks"),
    ("antenatal.html", "Antenatal check-ups", "Pemeriksaan antenatal", "🩺", "t-ante"),
    ("buku-pink.html", "Open your buku pink", "Buka buku pink", "📕", "t-ante"),
    ("pregnancy-body.html", "Body changes & symptoms", "Perubahan badan & simptom", "🤰", "t-body"),
    ("healthy-pregnancy.html", "Healthy pregnancy", "Penjagaan kesihatan semasa hamil", "🥗", "t-healthy"),
    ("birth.html", "Signs of labour & giving birth", "Tanda bersalin & proses bersalin", "👣", "t-birth"),
    ("labour.html", "Kicks & contractions", "Tendangan & kontraksi", "⏱️", "t-labour"),
    ("names.html", "Baby names", "Nama bayi", "✨", "t-names"),
    ("hospital-bag.html", "Hospital bag", "Beg hospital", "👜", "t-bag"),
    ("delivery-cost.html", "Delivery cost", "Kos bersalin", "🏥", "t-deliv"),
    ("confinement-cost.html", "Confinement cost", "Kos berpantang", "💰", "t-cost"),
    ("budget.html", "Baby's first-year budget", "Anggaran belanja tahun pertama bayi", "🧾", "t-budget"),
    ("#new", "New mum", "Ibu baharu", "👶", ""),
    # ordered by what a new mum is most likely to need first: daily baby care and feeding, pantang,
    # vaccines, her own recovery and feelings, then the day-7 / 60-day / paperwork items. Jaundice & G6PD is a tab
    # of newborn care since 3 Dec 2026 (jaundice.html is a redirect page).
    ("newborn-care.html", "Caring for your newborn", "Penjagaan bayi baru lahir", "🛁", "t-ncare"),
    ("breastmilk.html", "Breastfeeding guide", "Panduan penyusuan", "🤱", "t-milk"),
    ("pantang.html", "Pantang planner", "Perancang pantang", "🍲", "t-pantang"),
    ("vaccines.html", "Vaccination dates", "Jadual imunisasi", "💉", "t-vax"),
    ("recovery.html", "Recovering after birth", "Pemulihan selepas bersalin", "🌷", "t-recover"),
    ("feelings.html", "How are you feeling?", "Kesihatan emosi ibu", "💛", "t-mind"),
    ("aqiqah.html", "Aqiqah & cukur jambul", "Aqiqah & cukur jambul", "🐐", "t-aqiqah"),
    ("after-birth.html", "Documents & savings", "Dokumen & simpanan", "📄", "t-docs"),
    ("leave.html", "Maternity leave", "Cuti bersalin", "🗓️", "t-leave"),
    ("newborn.html", "Newborn essentials", "Barang bayi baru lahir", "🧺", "t-kit"),
    ("aid.html", "Government aid & tax relief", "Bantuan kerajaan & pelepasan cukai", "💵", "t-aid"),
    ("#kids", "Mum & kids", "Ibu & anak", "🧒", ""),
    # ordered by need: a sick or unsettled baby first, growth, the milk & diaper prices bought every week,
    # first foods at 6 months, common illnesses, the daily log, childcare when leave ends, then safety
    ("baby-health.html", "Baby health: when to see the klinik", "Kesihatan bayi: bila ke klinik", "🩺", "t-bhealth"),
    ("growth.html", "Baby's growth", "Tumbesaran bayi", "📈", "t-growth"),
    # added 9 Dec 2026 (owner: "Do the speech-delay page") - next to growth, where the milestones are
    ("speech.html", "Speech delay", "Anak lambat bercakap (speech delay)", "🗣️", "t-speech"),
    ("solids.html", "Baby's first foods", "Pengenalan makanan pejal", "🥣", "t-solids"),
    ("illnesses.html", "Common childhood illnesses", "Penyakit biasa kanak-kanak", "🤒", "t-ill"),
    ("baby-log.html", "Baby's daily log", "Rekod harian bayi", "📝", "t-log"),
    ("nursery.html", "Taska & tadika", "Taska & tadika", "🧸", "t-nursery"),
    ("safety.html", "Child safety", "Keselamatan kanak-kanak", "🛡️", "t-safety"),
]

# The forum only appears once its Supabase project is set in config.py
if config.FORUM_SUPABASE_URL and config.FORUM_SUPABASE_KEY:
    NAV.insert(1, ("forum.html", "Ask other mums", "Tanya ibu-ibu", "💬", "t-forum"))

# One-line description of each guide (home page stage lists + the "Up next" card at the end of each page)
GUIDE_DESC = {
    "weeks/index.html": ("Baby's size and growth", "Saiz dan perkembangan bayi"),
    "pantang.html": ("Your dated timeline", "Jadual bertarikh anda"),
    "confinement-cost.html": ("Compare centres & nannies", "Banding pusat & pengasuh"),
    "hospital-bag.html": ("What to pack", "Apa yang perlu dibawa"),
    "leave.html": ("98 + 7 days, worked out", "98 + 7 hari, dikira"),
    "prices.html": ("Cheapest shops near you", "Kedai termurah berhampiran"),
    "nursery.html": ("Childcare near you", "Penjagaan anak berhampiran"),
    "fertility.html": ("When you're most likely to conceive", "Bila peluang hamil paling tinggi"),
    "names.html": ("From every Malaysian community", "Daripada pelbagai kaum di Malaysia"),
    "labour.html": ("Count kicks, time contractions", "Kira tendangan, masa kontraksi"),
    "after-birth.html": ("Birth cert, MyKid, ASB & savings", "Sijil lahir, MyKid, ASB & simpanan"),
    "planning.html": ("Folic acid, checks & fertility help", "Asid folik, saringan & bantuan kesuburan"),
    "ivf.html": ("What, when, steps, cost & where", "Apa, bila, langkah, kos & tempat"),
    "delivery-cost.html": ("Government, university & private", "Kerajaan, universiti & swasta"),
    "vaccines.html": ("Your baby's KKM vaccine dates", "Tarikh vaksin bayi (KKM)"),
    "breastmilk.html": ("Latch, supply, pumping & storage", "Pelekapan, bekalan, memerah & simpanan"),
    "newborn.html": ("What to buy before baby", "Apa perlu dibeli sebelum bayi"),
    "antenatal.html": ("Klinik visits, tests & Tdap - dated", "Lawatan klinik, ujian & Tdap - bertarikh"),
    "buku-pink.html": ("First visit & documents", "Lawatan pertama & dokumen"),
    "healthy-pregnancy.html": ("Food, fasting & flying", "Makanan, puasa & terbang"),
    "budget.html": ("Add up baby's first year", "Kira kos tahun pertama bayi"),
    "feelings.html": ("Private postnatal depression check", "Semakan kemurungan selepas bersalin"),
    "aqiqah.html": ("7th, 14th & 21st day dates", "Tarikh hari ke-7, 14 & 21"),
    "growth.html": ("WHO chart, milestones & sleep", "Carta WHO, perkembangan & tidur"),
    "speech.html": ("When to worry & where to get help", "Bila perlu risau & tempat dapatkan bantuan"),
    "solids.html": ("Starting food at 6 months", "Mula makanan pada 6 bulan"),
    "baby-log.html": ("Tap to log feeds, nappies & sleep", "Rekod susuan, lampin & tidur"),
    "pregnancy-body.html": ("Is it normal? Symptoms, weight, HB", "Normalkah? Simptom, berat, HB"),
    "recovery.html": ("Bleeding, stitches & check-ups", "Darah nifas, jahitan & pemeriksaan"),
    "baby-health.html": ("Fever, crying, poo & rashes", "Demam, tangisan, najis & ruam"),
    "safety.html": ("Car seats, home & choking", "Kerusi kereta, rumah & tercekik"),
    "early-signs.html": ("When to test & what to do next", "Bila buat ujian & langkah seterusnya"),
    "birth.html": ("When to go, stages & pain relief", "Bila ke hospital, peringkat & ubat sakit"),
    "aid.html": ("STR, SARA, tax relief & state aid", "STR, SARA, cukai & bantuan negeri"),
    "newborn-care.html": ("Cord, jaundice, rashes & is it normal?", "Tali pusat, kuning, ruam & normal atau tidak"),
    "illnesses.html": ("HFMD, diarrhoea, cough & dengue", "HFMD, cirit-birit, batuk & denggi"),
    "klinik.html": ("Number, card scan & check-up dates", "Nombor, imbasan kad & tarikh pemeriksaan"),
}

# Which life stage each page belongs to (from the menu groups) - sets the page's colour (stage colours, 4 Dec 2026)
STAGE_OF, STAGE_HEAD = {}, {}
_stage = None
for _h, _en, _ms, _ico, _cls in NAV:
    if _h.startswith("#"):
        _stage = _h[1:]
        STAGE_HEAD[_stage] = (_en, _ms, _ico)
    elif _stage:
        STAGE_OF[_h] = _stage

# "Up next" card at the end of each guide: the next page in a mum's journey (owner picked U4, 4 Dec 2026)
NEXT_PAGE = {
    "planning.html": "fertility.html", "fertility.html": "early-signs.html", "early-signs.html": "antenatal.html", "ivf.html": "early-signs.html",
    "weeks/index.html": "antenatal.html", "antenatal.html": "pregnancy-body.html", "pregnancy-body.html": "healthy-pregnancy.html",
    "healthy-pregnancy.html": "delivery-cost.html", "delivery-cost.html": "confinement-cost.html", "confinement-cost.html": "budget.html",
    "budget.html": "names.html", "names.html": "hospital-bag.html", "hospital-bag.html": "newborn.html", "newborn.html": "pantang.html",
    "pantang.html": "birth.html", "birth.html": "labour.html", "labour.html": "newborn-care.html",
    "newborn-care.html": "breastmilk.html", "breastmilk.html": "vaccines.html", "vaccines.html": "recovery.html",
    "recovery.html": "feelings.html", "feelings.html": "aqiqah.html", "aqiqah.html": "after-birth.html", "after-birth.html": "leave.html",
    "leave.html": "aid.html", "aid.html": "baby-health.html", "baby-health.html": "growth.html", "growth.html": "speech.html", "speech.html": "prices.html",
    "prices.html": "solids.html", "solids.html": "illnesses.html", "illnesses.html": "baby-log.html", "baby-log.html": "nursery.html",
    "nursery.html": "safety.html", "safety.html": "klinik.html", "klinik.html": "antenatal.html",
}

# Product groups on the prices page (icon, English, Malay) - also listed in the "Prices" drop-down.
GROUPS = {
    "mum": ("🤰", "Milk for mums", "Susu untuk ibu"),
    "infant": ("🍼", "Infant formula (Step 1)", "Rumusan bayi (Langkah 1)"),
    "followon": ("🍼", "Follow-on formula (Step 2)", "Rumusan susulan (Langkah 2)"),
    "growing": ("🥛", "Growing-up milk (1 year +)", "Susu pertumbuhan (1 tahun +)"),
    "diaper": ("🧷", "Diapers", "Lampin pakai buang"),
    "babycare": ("🩹", "Baby care & pharmacy", "Penjagaan & farmasi bayi"),  # online price links only, like "pharmacy"
    "food": ("🥣", "Baby food", "Makanan bayi"),
    # everyday groceries (7 Dec 2026: the page became a shopping list - pick what you buy)
    "staples": ("🍚", "Rice, oil & pantry", "Beras, minyak & barang dapur"),
    "meat": ("🍗", "Chicken, meat & eggs", "Ayam, daging & telur"),
    "fish": ("🐟", "Fish & seafood", "Ikan & makanan laut"),
    "veg": ("🥬", "Vegetables & fruit", "Sayur & buah"),
    "spice": ("🧄", "Onions, ginger & spices", "Bawang, halia & rempah"),
    "breakfast": ("🥛", "Milk, bread & drinks", "Susu, roti & minuman"),
    "household": ("🧺", "Laundry & home", "Dobi & rumah"),
    "personal": ("🧴", "Bath & personal care", "Mandi & penjagaan diri"),
    "pharmacy": ("💊", "Pharmacy", "Farmasi"),  # not in the government survey: online price links only
    # older price files (before 7 Dec 2026) used these two; kept so an old file still shows
    "essentials": ("🧴", "Mum & home essentials", "Barang keperluan ibu & rumah"),
    "pantang": ("🍲", "Pantang cooking basics", "Bahan masakan pantang"),
}
BABY_GROUPS = ["mum", "infant", "followon", "growing", "diaper", "babycare", "food"]
# The three lists on the prices page: (key, icon, English, Malay, groups). Pantang = items marked "p" in the data.
PRICE_LISTS = [
    ("baby", "👶", "Baby things", "Barang bayi", BABY_GROUPS),
    ("grocery", "🧺", "Groceries & home", "Barang dapur & rumah",
     ["staples", "meat", "fish", "veg", "spice", "breakfast", "household", "personal", "pharmacy", "essentials", "pantang"]),
    ("pantang", "🍲", "Pantang cooking", "Bahan masakan pantang", []),
]


def _price_groups():
    """Groups that actually have prices this month (so the drop-down never links to an empty section)."""
    try:
        with open(os.path.join(HERE, "site-data", "prices-summary.json"), encoding="utf-8") as f:
            have = {it["g"] for it in json.load(f)["items"].values()}
    except (OSError, ValueError, KeyError):
        have = set(GROUPS)
    return [g for g in GROUPS if g in have]


PRICE_GROUPS = _price_groups()

# Strings used by assets/app.js
JS_STR = {
    "en": {
        "pickDate": "Please choose a date first.",
        "badDate": "That date doesn't look right - please check it.",
        "weeksDays": "You are {w} weeks {d} days pregnant",
        "early": "Our week-by-week guide starts at week 4 - come back soon!", "earlyLmp": "These first weeks are counted from the first day of your last period - the egg is usually fertilised around week 2.", "earlyBtn": "Early signs & pregnancy tests",
        "tri": "Trimester {t}",
        "tri1": "First trimester (weeks 1–13) - early pregnancy", "tri2": "Second trimester (weeks 14–27) - mid-pregnancy",
        "tri3": "Third trimester (weeks 28–40) - the final stretch",
        "sizeOf": "Your baby is about the size of {size}.",
        "daysToGo": "{n} days until your due date ({date})", "dueToday": "Your due date is today ({date})",
        "readWeek": "What happens in week {w}",
        "passed": "Your due date has passed. If your baby has arrived - congratulations! Plan your recovery with the pantang planner.",
        "openPantang": "Open pantang planner",
        "youAreHere": "You are here", "hereWD": "You are here: {w} weeks {d} days pregnant", "hereW": "You are here: {w} weeks pregnant",
        "pBefore": "Before the birth", "pAfter": "After the birth", "pToday": "Today",
        "pShortlist": "Start shortlisting confinement centres or nannies",
        "pBook": "Book your confinement centre or nanny and pay the deposit",
        "pBuy": "Buy pantang food, herbs and supplies",
        "pBag": "Hospital bag packed - confirm dates with your centre or nanny",
        "pDue": "Due date", "pBirth": "Baby's birthday",
        "pVacc": "Baby's first vaccines (BCG and Hepatitis B) are usually given at birth",
        "pMilk": "Breast milk usually 'comes in' between day 2 and day 5. Watch for yellow skin or eyes (jaundice) and get your baby checked.",
        "pPat": "Last day of paternity leave (7 days, if it started on the birth day)",
        "pCheck": "Postnatal check-up for mum (around 6 weeks)",
        "pEnd": "Last day of pantang ({n} days)",
        "pReg": "Last day to register the birth with JPN (Peninsular Malaysia: within 60 days)",
        "pMat": "Last day of maternity leave (98 days, if it started on the birth day)",
        "pNoteDue": "Dates after the birth are counted from your due date - most babies come a little earlier or later.",
        "qHead": ["Quote", "Total", "Days", "Per day", "Babies per nurse", "Extras"],
        "qQuote": "Quote {n}", "qLowest": "Lowest per day",
        "qWarn": "More than 4 babies per nurse - ask how they cope at night",
        "qNone": "Fill in a price for at least one quote to compare.",
        "bagProgress": "{n} of {t} packed", "bagDone": "All packed - well done!",
        "lvNeed": "Please enter the birth date.",
        "lvMat": "Maternity leave (98 days)", "lvPat": "Paternity leave (7 days)", "lvMatEnds": "Maternity leave ends", "lvPatEnds": "Paternity leave ends", "lvStarts": "Starts {a} · {n} days", "lvBackLbl": "Back at work", "lvBackNote": "the day after leave ends - or your next working day", "lvStartLbl": "Maternity leave starts", "lvTodayLbl": "Today",
        "lvAway": "{n} days away", "lvTomorrow": "tomorrow", "lvDayBar": "Day {d} of {n} of maternity leave",
        "lvLast": "Last day of {n} days' maternity leave", "lvDone": "Already over - last day of {n} days' maternity leave",
        "lvPatSmall": "{n} days for dad, starting {a}",
        "lvRange": "{a} to {b}", "lvBack": "Back at work on {d} (or your next working day).",
        "lvInvalidStart": "Enter a maternity leave start date from 30 days before the birth through the day after.",
        "grp": {"mum": "Milk for mums (pregnancy & breastfeeding)", "infant": "Infant formula (Step 1)",
                "followon": "Follow-on formula (Step 2)", "growing": "Growing-up milk (1 year and above)",
                "diaper": "Diapers", "babycare": "Baby care & pharmacy (fever, blocked nose, nappy rash)", "food": "Baby food",
                "staples": "Rice, oil & pantry", "meat": "Chicken, meat, eggs & tofu", "fish": "Fish & seafood",
                "veg": "Vegetables & fruit", "spice": "Onions, ginger & spices", "breakfast": "Milk, bread & drinks",
                "household": "Laundry & home", "personal": "Bath & personal care", "pharmacy": "Pharmacy (vitamins, test kits, after the birth)",
                "essentials": "Mum & home essentials (laundry, bath, dishes)",
                "pantang": "Pantang cooking basics (ginger, chicken, fish, eggs, rice)"},
        "lists": {"baby": "Baby things", "grocery": "Groceries & home", "pantang": "Pantang cooking"},
        "pickBtn": "Choose items", "pickAll": "Tick all", "pickNone": "Clear all", "pickDone": "Done",
        "pickCount": "{n} of {t} ticked",
        "pickHint": "Tick only what you buy - the list below shows just those, with a total.",
        "pickEmpty": "Nothing ticked yet. Open \"Choose items\" and tick what you buy.",
        "totalLine": "Estimated shopping total: {rm} ({n} items)", "totalLine1": "Estimated shopping total: {rm} (1 item)",
        "totalNote": "Added up from typical prices in {area}. Shops differ - check in store.",
        "totalMissing": "{n} ticked items have no price in this area yet.",
        "totalAsk": "Tick the items you buy to see a total for your list.",
        "pickNoMatch": "Nothing in this list matches “{q}”.",
        "pantangNote": "Common pantang cooking ingredients. Food rules differ between families - follow what your doctor, midwife or family advise.",
        "searchAll": "Showing matches from all lists.",
        "npNote": "No shop reported a price in the government survey this month.",
        "nsNote": "Not in the government price survey.",
        "bfHow": {"rice": "From 6 months - cook into a soft porridge (bubur), smooth at first", "oats": "From 6 months - plain oats cooked soft with water or your baby's usual milk", "egg": "From 6 months - cooked until the white and yolk are firm", "chicken": "From 6 months - cooked through, then minced or shredded", "beef": "From 6 months - cooked soft, then minced", "fish": "From 6 months - cooked, every bone removed, flaked", "carrot": "From 6 months - cooked soft and mashed; never raw pieces", "broccoli": "From 6 months - steamed soft, mashed or small florets", "spinach": "From 6 months - cooked and finely chopped or blended", "potato": "From 6 months - cooked and mashed, no salt or butter", "banana": "From 6 months - ripe, mashed or soft pieces", "papaya": "From 6 months - ripe, mashed or soft pieces, no seeds", "pumpkin": "From 6 months - steamed soft and mashed", "sweet_potato": "From 6 months - cooked soft and mashed", "apple": "From 6 months - cooked soft or finely grated; never raw pieces (choking)", "avocado": "From 6 months - ripe, mashed or soft strips", "pear": "From 6 months - ripe and soft, mashed or soft slices; cook it first if it's still hard", "mango": "From 6 months - ripe, no skin or seed, mashed or soft strips", "watermelon": "From 6 months - seeds removed, small pieces", "honeydew": "From 6 months - ripe, seeds and skin removed, mashed or soft pieces", "dragonfruit": "From 6 months - mashed or small pieces; red dragon fruit can turn poo and pee pink, which is harmless", "grapes": "From 6 months - always cut into quarters lengthways (whole grapes can cause choking)", "beans": "From 6 months - cooked soft, cut small or into soft sticks", "okra": "From 6 months - cooked soft and sliced", "cauliflower": "From 6 months - steamed soft, mashed or small florets", "cabbage": "From 6 months - cooked soft and finely chopped", "greens": "From 6 months - cooked and finely chopped; use the leaves and soft stems", "kangkung": "From 6 months - washed well, cooked and finely chopped", "tomato": "From 6 months - cooked, or ripe and chopped; cut small round ones into quarters", "cucumber": "From 6 months - peeled and grated, or a long thick stick to hold; always stay with your baby", "brinjal": "From 6 months - cooked soft and mashed", "radish": "From 6 months - cooked soft, mashed or cut small", "capsicum": "From 6 months - cooked soft, in strips or chopped", "chicken_bone": "From 6 months - cooked through, skin and every bone removed, then minced or shredded", "goat": "From 6 months - cooked until very soft, bones removed, minced", "prawn": "From 6 months - well cooked and finely chopped; prawns are a common allergen, so give a little on its own first", "tofu": "From 6 months - plain tofu (not fried), warmed, mashed or soft cubes", "tempeh": "From 6 months - steamed or boiled until soft, then mashed or crumbled", "lentils": "From 6 months - cooked very soft and mashed, no salt", "chickpeas": "From 6 months - cooked very soft and mashed (whole chickpeas can cause choking)"},
        "foodNote": "Start solid food at 6 months, not before (KKM). Before 1 year: no honey, salt or added sugar - check the label. Home-cooked food is just as good: the rice, oats, eggs, chicken, beef, fish, vegetables and fruit further down are good first foods. Cook them soft, then mash or cut them small.",
        "babyNote": "A baby under 3 months with a fever of 38°C or more needs a klinik or hospital now. Paracetamol only from 2 months - ask the pharmacist for the dose for your baby's weight and measure it with a syringe. No cough or cold medicine under 2 years (KKM) - use saline drops and a nose sucker instead. No talcum powder or antiseptic cream for nappy rash.",
        "pharmNote": "When you're pregnant, your klinik kesihatan gives you folic acid and iron at your check-ups. Pick a multivitamin made for pregnancy - ordinary ones and fish liver oil can have too much vitamin A. Ask your doctor or pharmacist before taking any other supplement.",
        "sortUnit": "Cheapest per unit", "sortTypical": "Cheapest typical price", "sortFrom": "Cheapest 'from' price", "sortAz": "Name A-Z", "sortShops": "Most shops",
        "cProduct": "Product", "cTypical": "Typical", "cFrom": "From", "cUnit": "Per unit",
        "cShops": "Shops", "per100": "/100 g", "perPiece": "/diaper (M)",
        "tape": "tape", "pants": "pants", "where": "Cheapest shops", "hide": "Hide",
        "chooseState": "Choose your state above to see the cheapest shops.",
        "noShops": "No shop prices for this area yet.",
        "updated": "Prices collected {a} to {b} from {n} shops across Malaysia.",
        "allMy": "All Malaysia", "allDist": "All districts",
        "cmpBtn": "Compare states", "cmpTitle": "Usual price in each state, cheapest first", "cmpRank": "{s} is number {r} cheapest of {n} states.",
        "cmpMy": "All Malaysia: {p}", "cmpShops": "{n} shops", "cmpCheapest": "Cheapest: {s}, {d} less than {me}.", "cmpPick": "Pick your state above to see where it ranks.",
        "loading": "Loading prices...", "loadFail": "Couldn't load the prices. Check your connection and refresh the page.",
        "showing": "Showing prices for: {area}", "fewShops": "Only a few shops reported this price - it may not be typical.", "fewBadge": "Few shops",
        "nuTaska": "Taska in {area}", "nuTadika": "Tadika in {area}",
        "nuArea": "your area",
        "qDays": "days", "qPerDay": "/day", "qOneMore": "Add one more quote to compare.",
        "qNeedDays": "Enter the stay length to compare this quote by daily price.",
        "wcWeek": "You're {w} weeks {d} days pregnant", "wcWeek0": "You're {w} weeks pregnant", "wcBar": "{w} of 40 weeks",
        "pEndsLbl": "Pantang ends", "pDaysN": "Last day of a {n}-day pantang", "pTodayLbl": "Today", "pDayOf": "Day {d} of {n}",
        "pDayBar": "Day {d} of {n} of pantang", "pLeft": "{n} days to go · started {date}", "pDone": "Already over - last day of a {n}-day pantang",
        "pOnDue": "on your due date", "pOnBirth": "the day your baby was born",
        "pStartsLbl": "Pantang starts", "pInDays": "{n} days away", "pCheckLbl": "Postnatal check-up", "pCheckSmall": "around 6 weeks after birth", "pNext": "Next",
        "vaxBirth": "At birth", "vaxMonths": "At {m} months",
        "vaxAgeLbl": "Baby's age today", "vaxBorn": "Born {date}", "vaxNotYet": "Not born yet", "vaxBornDue": "Expected {date}", "vaxNextLbl": "Next vaccine",
        "vaxNoneAhead": "No more vaccines ahead in this list", "vaxLate": "Date has passed - tick it if it's done", "vaxDone": "Done",
        "vaxNextRow": "Next · {w}", "vaxToday": "today", "vaxTomorrow": "tomorrow", "vaxInDays": "in {n} days",
        "uMonth": "month", "uMonths": "months", "uDay": "day", "uDays": "days",
        "milkUseBy": "Use by", "milkLabel": "Write on the bag: expressed {a}",
        "nmFav": "Save to favourites", "nmNone": "No names match.", "nmUni": "Boy or girl", "nmCount": "{n} names",
        "fWindow": "Most fertile days", "fWindowSmall": "best chance of pregnancy", "fOv": "Likely ovulation", "fNext": "Next period", "fTodayLbl": "Today", "fDayN": "Day {n} of your cycle", "fDay1": "Day 1 is the first day of your period",
        "fLate": "Your period was due {d} - if it hasn't come, do a pregnancy test.", "fNow": "now", "fBad": "Please choose a date that has already passed.",
        "fDue": "If you conceive this cycle, due around {d}",
        "kickIdle": "Tap each time you feel a movement.", "kickRunning": "{m} min since your first tap", "kickDone": "10 movements in {m} min",
        "conStart": "Start contraction", "conStop": "Stop", "conLasts": "lasts", "conApart": "apart",
        "conAvg": "Last few: about {gap} apart, lasting {len}.", "conHint": "Tap Start when a contraction begins and Stop when it ends.",
        "nuOneMore": "Add one more taska or tadika to compare.", "nuYear": "first year", "nuMonth": "/month",
        "nuNotReg": "Not ticked as registered - ask to see the JKM / KPM certificate",
        "nuOption": "Option {n}", "nuCheapest": "Lowest first-year cost", "nuFree": "Free",
        "promoEnded": "(This promotion may have ended - check the current price.)", "moreInfo": "More info",
        "bfNote": "Breast milk is the best food for babies - the Ministry of Health and WHO recommend only breast milk for the first 6 months. If you use formula, ask your doctor or nurse which type suits your baby. We don't sell or advertise infant formula.",
        "online": "Check online prices (Google Shopping)",
        "noMatch": "No products match \"{q}\" here.", "clearSearch": "Show all products", "noMatchFeed": "Bottles, teats and breast pumps (e.g. Philips Avent, Pigeon, Medela, Spectra) aren't in the government price survey, so we can't show shop prices for them.",
        "preCentres": "Confinement centres - {state}", "qFrom": "from",
        "preCentreNote": "Published price for {d} days: {price}. Checked {date}. Prices change - confirm with the centre.",
        "preSource": "Centre's website",
        "preCentreNoteNoDays": "Published price: {price} (stay length not stated). Checked {date}. Prices change - confirm with the centre.", "qAdded": "Added ✓",
        "dRegBy": "Register the birth by", "dDayOf": "Day {d} of {n}", "dDayBar": "Day {d} of the {n} days to register", "dLeft": "{n} days left · free", "dLastDay": "Today is the last day · free",
        "dLatePen": "Now a late registration - go to your nearest JPN office soon (RM50 fee in Peninsular Malaysia).",
        "dLateSS": "Past 14 days - go to JPN as soon as you can. After 42 days it becomes a late registration with extra steps.",
        "dMyKad": "Apply for MyKad", "dMyKadSmall": "compulsory at age 12",
        "dEpf": "EPF account", "dEpfSmall": "earliest date (age 14)", "dEpfFrom": "Your child can open one from {d}.",
        "gvEstimate": "Estimated bill for mum", "gvFee": "Delivery fee", "gvWard": "Ward ({n} days)", "gvCare": "Treatment ({n} days)",
        "gvRoom": "Delivery room (1st class)", "gvTheatre": "Operating theatre (1st class)", "gvFree": "Free",
        "toDark": "Switch to dark mode", "toLight": "Switch to light mode",
        "srchTitle": "Search this site", "srchPh": "Search, e.g. jaundice, pantang, vaccines", "srchClose": "Close search",
        "srchHint": "Type at least 2 letters. Tip: press / to search from any page.", "srchNone": "No pages found for \u201c{q}\u201d.",
        "srchPrices": "Search shop prices for \u201c{q}\u201d", "srchErr": "Search couldn't load - check your connection and try again.",
    },
    "ms": {
        "pickDate": "Sila pilih tarikh dahulu.",
        "badDate": "Tarikh itu nampak tidak betul - sila semak semula.",
        "weeksDays": "Anda hamil {w} minggu {d} hari",
        "early": "Panduan minggu demi minggu kami bermula pada minggu ke-4 - datang lagi nanti!", "earlyLmp": "Minggu-minggu awal ini dikira dari hari pertama haid terakhir - persenyawaan biasanya berlaku sekitar minggu ke-2.", "earlyBtn": "Tanda awal hamil & ujian kehamilan",
        "tri": "Trimester {t}",
        "tri1": "Trimester pertama (minggu 1–13) - awal kehamilan", "tri2": "Trimester kedua (minggu 14–27) - pertengahan kehamilan",
        "tri3": "Trimester ketiga (minggu 28–40) - akhir kehamilan",
        "sizeOf": "Saiz bayi anda lebih kurang {size}.",
        "daysToGo": "{n} hari lagi sebelum tarikh jangkaan ({date})", "dueToday": "Hari ini tarikh jangkaan anda ({date})",
        "readWeek": "Perkembangan minggu {w}",
        "passed": "Tarikh jangkaan bersalin sudah berlalu. Jika bayi sudah lahir - tahniah! Rancang tempoh berpantang dengan perancang pantang.",
        "openPantang": "Buka perancang pantang",
        "youAreHere": "Anda di sini", "hereWD": "Anda di sini: hamil {w} minggu {d} hari", "hereW": "Anda di sini: hamil {w} minggu",
        "pBefore": "Sebelum bersalin", "pAfter": "Selepas bersalin", "pToday": "Hari ini",
        "pShortlist": "Mula senarai pendek pusat berpantang atau pengasuh",
        "pBook": "Tempah pusat berpantang atau pengasuh dan bayar deposit",
        "pBuy": "Beli bahan makanan, herba dan keperluan berpantang",
        "pBag": "Beg hospital siap - sahkan tarikh dengan pusat atau pengasuh",
        "pDue": "Tarikh jangkaan bersalin", "pBirth": "Hari lahir bayi",
        "pVacc": "Vaksin pertama bayi (BCG dan Hepatitis B) biasanya diberi semasa lahir",
        "pMilk": "Susu ibu biasanya mula banyak antara hari ke-2 hingga ke-5. Perhatikan kulit atau mata kuning (jaundis) dan bawa bayi untuk pemeriksaan.",
        "pPat": "Hari terakhir cuti paterniti (7 hari, jika bermula pada hari lahir)",
        "pCheck": "Pemeriksaan postnatal ibu (sekitar 6 minggu)",
        "pEnd": "Hari terakhir berpantang ({n} hari)",
        "pReg": "Hari terakhir mendaftar kelahiran di JPN (Semenanjung: dalam tempoh 60 hari)",
        "pMat": "Hari terakhir cuti bersalin (98 hari, jika bermula pada hari lahir)",
        "pNoteDue": "Tarikh selepas bersalin dikira dari tarikh jangkaan - kebanyakan bayi lahir lebih awal atau lewat sedikit.",
        "qHead": ["Sebut harga", "Jumlah", "Hari", "Sehari", "Bayi setiap jururawat", "Tambahan"],
        "qQuote": "Sebut harga {n}", "qLowest": "Paling murah sehari",
        "qWarn": "Lebih daripada 4 bayi setiap jururawat - tanya bagaimana mereka menjaga pada waktu malam",
        "qNone": "Isi harga untuk sekurang-kurangnya satu sebut harga untuk dibandingkan.",
        "bagProgress": "{n} daripada {t} siap", "bagDone": "Semua siap - syabas!",
        "lvNeed": "Sila masukkan tarikh lahir.",
        "lvMat": "Cuti bersalin (98 hari)", "lvPat": "Cuti paterniti (7 hari)", "lvMatEnds": "Cuti bersalin tamat", "lvPatEnds": "Cuti paterniti tamat", "lvStarts": "Bermula {a} · {n} hari", "lvBackLbl": "Kembali bekerja", "lvBackNote": "hari selepas cuti tamat - atau hari bekerja berikutnya", "lvStartLbl": "Cuti bersalin bermula", "lvTodayLbl": "Hari ini",
        "lvAway": "{n} hari lagi", "lvTomorrow": "esok", "lvDayBar": "Hari ke-{d} daripada {n} hari cuti bersalin",
        "lvLast": "Hari terakhir cuti bersalin {n} hari", "lvDone": "Sudah tamat - hari terakhir cuti bersalin {n} hari",
        "lvPatSmall": "{n} hari untuk bapa, bermula {a}",
        "lvRange": "{a} hingga {b}", "lvBack": "Kembali bekerja pada {d} (atau hari bekerja berikutnya).",
        "lvInvalidStart": "Masukkan tarikh mula cuti bersalin dari 30 hari sebelum kelahiran hingga sehari selepas kelahiran.",
        "grp": {"mum": "Susu untuk ibu (hamil & menyusu)", "infant": "Rumusan bayi (Langkah 1)",
                "followon": "Rumusan susulan (Langkah 2)", "growing": "Susu pertumbuhan (1 tahun ke atas)",
                "diaper": "Lampin pakai buang", "babycare": "Penjagaan & farmasi bayi (demam, hidung tersumbat, ruam lampin)", "food": "Makanan bayi",
                "staples": "Beras, minyak & barang dapur", "meat": "Ayam, daging, telur & tauhu", "fish": "Ikan & makanan laut",
                "veg": "Sayur & buah", "spice": "Bawang, halia & rempah", "breakfast": "Susu, roti & minuman",
                "household": "Dobi & rumah", "personal": "Mandi & penjagaan diri", "pharmacy": "Farmasi (vitamin, alat ujian, selepas bersalin)",
                "essentials": "Barang keperluan ibu & rumah (dobi, mandi, pinggan)",
                "pantang": "Bahan masakan pantang (halia, ayam, ikan, telur, beras)"},
        "lists": {"baby": "Barang bayi", "grocery": "Barang dapur & rumah", "pantang": "Bahan masakan pantang"},
        "pickBtn": "Pilih barang", "pickAll": "Tanda semua", "pickNone": "Kosongkan", "pickDone": "Siap",
        "pickCount": "{n}/{t} ditanda",
        "pickHint": "Tanda barang yang anda beli sahaja - senarai di bawah akan tunjuk barang itu sahaja, berserta jumlahnya.",
        "pickEmpty": "Belum ada barang ditanda. Buka \"Pilih barang\" dan tanda barang yang anda beli.",
        "totalLine": "Anggaran jumlah belanja: {rm} ({n} barang)", "totalLine1": "Anggaran jumlah belanja: {rm} (1 barang)",
        "totalNote": "Dikira daripada harga biasa di {area}. Harga berbeza antara kedai - semak di kedai.",
        "totalMissing": "{n} barang yang ditanda belum ada harga di kawasan ini.",
        "totalAsk": "Tanda barang yang anda beli untuk melihat jumlah senarai anda.",
        "pickNoMatch": "Tiada barang dalam senarai ini sepadan dengan “{q}”.",
        "pantangNote": "Bahan yang biasa digunakan dalam masakan pantang. Amalan pantang berbeza mengikut keluarga - ikut nasihat doktor, bidan atau keluarga anda.",
        "searchAll": "Menunjukkan padanan daripada semua senarai.",
        "npNote": "Tiada kedai melaporkan harga dalam tinjauan kerajaan bulan ini.",
        "nsNote": "Tiada dalam tinjauan harga kerajaan.",
        "bfHow": {"rice": "Dari 6 bulan - masak bubur lembut, halus dahulu", "oats": "Dari 6 bulan - oat kosong dimasak lembut dengan air atau susu biasa bayi", "egg": "Dari 6 bulan - masak sehingga putih dan kuning telur pejal", "chicken": "Dari 6 bulan - masak hingga masak sepenuhnya, kemudian kisar atau carik halus", "beef": "Dari 6 bulan - masak hingga lembut, kemudian kisar", "fish": "Dari 6 bulan - masak, buang semua tulang, hancurkan halus", "carrot": "Dari 6 bulan - masak lembut dan lecek; jangan beri potongan mentah", "broccoli": "Dari 6 bulan - kukus lembut, lecek atau kuntum kecil", "spinach": "Dari 6 bulan - masak dan cincang halus atau kisar", "potato": "Dari 6 bulan - masak dan lecek, tanpa garam atau mentega", "banana": "Dari 6 bulan - pilih yang ranum, lecek atau beri potongan lembut", "papaya": "Dari 6 bulan - pilih yang ranum, buang biji, lecek atau beri potongan lembut", "pumpkin": "Dari 6 bulan - kukus lembut dan lecek", "sweet_potato": "Dari 6 bulan - masak lembut dan lecek", "apple": "Dari 6 bulan - masak lembut atau parut halus; jangan beri potongan mentah (boleh tercekik)", "avocado": "Dari 6 bulan - pilih yang ranum, lecek atau beri potongan panjang yang lembut", "pear": "Dari 6 bulan - pilih yang ranum dan lembut, lecek atau hiris lembut; masak dahulu jika masih keras", "mango": "Dari 6 bulan - pilih yang ranum, buang kulit dan biji, lecek atau beri potongan panjang yang lembut", "watermelon": "Dari 6 bulan - buang biji, beri potongan kecil", "honeydew": "Dari 6 bulan - pilih yang ranum, buang biji dan kulit, lecek atau beri potongan lembut", "dragonfruit": "Dari 6 bulan - lecek atau potong kecil; buah naga merah boleh menjadikan najis dan air kencing merah jambu, ini tidak berbahaya", "grapes": "Dari 6 bulan - sentiasa potong empat memanjang (anggur bulat boleh menyebabkan tercekik)", "beans": "Dari 6 bulan - masak lembut, potong kecil atau batang lembut", "okra": "Dari 6 bulan - masak lembut dan hiris", "cauliflower": "Dari 6 bulan - kukus lembut, lecek atau kuntum kecil", "cabbage": "Dari 6 bulan - masak lembut dan cincang halus", "greens": "Dari 6 bulan - masak dan cincang halus; guna daun dan batang yang lembut", "kangkung": "Dari 6 bulan - basuh bersih, masak dan cincang halus", "tomato": "Dari 6 bulan - masak, atau yang ranum dicincang; potong empat tomato kecil yang bulat", "cucumber": "Dari 6 bulan - kupas dan parut, atau beri batang panjang yang tebal untuk dipegang; sentiasa awasi bayi", "brinjal": "Dari 6 bulan - masak lembut dan lecek", "radish": "Dari 6 bulan - masak lembut, lecek atau potong kecil", "capsicum": "Dari 6 bulan - masak lembut, hiris panjang atau cincang", "chicken_bone": "Dari 6 bulan - masak hingga masak sepenuhnya, buang kulit dan semua tulang, kemudian kisar atau carik halus", "goat": "Dari 6 bulan - masak hingga sangat lembut, buang tulang, kisar", "prawn": "Dari 6 bulan - masak sepenuhnya dan cincang halus; udang ialah alahan biasa, jadi beri sedikit secara berasingan dahulu", "tofu": "Dari 6 bulan - tauhu biasa (bukan goreng), panaskan, lecek atau potong dadu lembut", "tempeh": "Dari 6 bulan - kukus atau rebus hingga lembut, kemudian lecek atau hancurkan", "lentils": "Dari 6 bulan - masak hingga sangat lembut dan lecek, tanpa garam", "chickpeas": "Dari 6 bulan - masak hingga sangat lembut dan lecek (kacang kuda bulat boleh menyebabkan tercekik)"},
        "foodNote": "Mulakan makanan pejal pada umur 6 bulan, bukan lebih awal (KKM). Sebelum umur 1 tahun: tiada madu, garam atau gula tambahan - semak label. Makanan masak sendiri sama baiknya: beras, oat, telur, ayam, daging, ikan, sayur dan buah di bawah sesuai sebagai makanan pertama. Masak hingga lembut, kemudian lecek atau potong kecil.",
        "babyNote": "Bayi bawah 3 bulan yang demam 38°C atau lebih perlu ke klinik atau hospital sekarang. Parasetamol hanya mulai umur 2 bulan - tanya ahli farmasi dos mengikut berat bayi dan sukat dengan picagari. Jangan beri ubat batuk atau selesema kepada anak bawah 2 tahun (KKM) - guna titisan hidung salin dan penyedut hingus. Jangan guna bedak talkum atau krim antiseptik untuk ruam lampin.",
        "pharmNote": "Semasa hamil, klinik kesihatan memberi asid folik dan zat besi semasa pemeriksaan. Pilih multivitamin khas untuk ibu hamil - multivitamin biasa dan minyak hati ikan boleh mengandungi vitamin A yang terlalu tinggi. Tanya doktor atau ahli farmasi sebelum mengambil suplemen lain.",
        "sortUnit": "Seunit paling murah", "sortTypical": "Harga biasa paling murah", "sortFrom": "Harga 'dari' paling murah", "sortAz": "Nama A-Z", "sortShops": "Paling banyak kedai",
        "cProduct": "Produk", "cTypical": "Biasa", "cFrom": "Dari", "cUnit": "Seunit",
        "cShops": "Kedai", "per100": "/100 g", "perPiece": "/helai (M)",
        "tape": "pita", "pants": "seluar", "where": "Kedai termurah", "hide": "Tutup",
        "chooseState": "Pilih negeri anda di atas untuk melihat kedai termurah.",
        "noShops": "Belum ada harga kedai untuk kawasan ini.",
        "updated": "Harga dikumpul {a} hingga {b} dari {n} kedai di seluruh Malaysia.",
        "allMy": "Seluruh Malaysia", "allDist": "Semua daerah",
        "cmpBtn": "Banding negeri", "cmpTitle": "Harga biasa di setiap negeri, paling murah dahulu", "cmpRank": "{s} ke-{r} paling murah daripada {n} negeri.",
        "cmpMy": "Seluruh Malaysia: {p}", "cmpShops": "{n} kedai", "cmpCheapest": "Paling murah: {s}, {d} lebih rendah daripada {me}.", "cmpPick": "Pilih negeri anda di atas untuk melihat kedudukannya.",
        "loading": "Memuatkan harga...", "loadFail": "Harga tidak dapat dimuatkan. Semak sambungan internet dan muat semula halaman.",
        "showing": "Harga untuk: {area}", "fewShops": "Hanya sedikit kedai melaporkan harga ini - mungkin tidak mewakili harga biasa.", "fewBadge": "Sedikit kedai",
        "nuTaska": "Taska di {area}", "nuTadika": "Tadika di {area}",
        "nuArea": "kawasan anda",
        "qDays": "hari", "qPerDay": "/hari", "qOneMore": "Tambah satu lagi sebut harga untuk dibandingkan.",
        "qNeedDays": "Masukkan tempoh penginapan untuk membandingkan sebut harga ini mengikut harga sehari.",
        "wcWeek": "Anda hamil {w} minggu {d} hari", "wcWeek0": "Anda hamil {w} minggu", "wcBar": "{w} daripada 40 minggu",
        "pEndsLbl": "Pantang tamat", "pDaysN": "Hari terakhir pantang {n} hari", "pTodayLbl": "Hari ini", "pDayOf": "Hari ke-{d} daripada {n}",
        "pDayBar": "Hari ke-{d} daripada {n} hari pantang", "pLeft": "{n} hari lagi sebelum tamat · bermula {date}", "pDone": "Sudah tamat - hari terakhir pantang {n} hari",
        "pOnDue": "pada tarikh jangkaan", "pOnBirth": "hari bayi lahir",
        "pStartsLbl": "Pantang bermula", "pInDays": "{n} hari lagi", "pCheckLbl": "Pemeriksaan postnatal", "pCheckSmall": "lebih kurang 6 minggu selepas bersalin", "pNext": "Seterusnya",
        "vaxBirth": "Semasa lahir", "vaxMonths": "Umur {m} bulan",
        "vaxAgeLbl": "Umur bayi hari ini", "vaxBorn": "Lahir {date}", "vaxNotYet": "Belum lahir", "vaxBornDue": "Dijangka lahir {date}", "vaxNextLbl": "Vaksin seterusnya",
        "vaxNoneAhead": "Tiada lagi vaksin akan datang dalam senarai ini", "vaxLate": "Tarikh sudah lepas - tandakan jika sudah diambil", "vaxDone": "Sudah diambil",
        "vaxNextRow": "Seterusnya · {w}", "vaxToday": "hari ini", "vaxTomorrow": "esok", "vaxInDays": "{n} hari lagi",
        "uMonth": "bulan", "uMonths": "bulan", "uDay": "hari", "uDays": "hari",
        "milkUseBy": "Guna sebelum", "milkLabel": "Tulis pada beg: diperah {a}",
        "nmFav": "Simpan sebagai kegemaran", "nmNone": "Tiada nama sepadan.", "nmUni": "Lelaki atau perempuan", "nmCount": "{n} nama",
        "fWindow": "Hari paling subur", "fWindowSmall": "peluang hamil paling tinggi", "fOv": "Ovulasi dijangka", "fNext": "Haid seterusnya", "fTodayLbl": "Hari ini", "fDayN": "Hari ke-{n} kitaran anda", "fDay1": "Hari ke-1 ialah hari pertama haid",
        "fLate": "Haid dijangka pada {d} - jika belum datang, buat ujian kehamilan.", "fNow": "sekarang", "fBad": "Sila pilih tarikh yang sudah lepas.",
        "fDue": "Jika hamil kitaran ini, jangkaan lahir sekitar {d}",
        "kickIdle": "Tekan setiap kali anda rasa bayi bergerak.", "kickRunning": "{m} minit sejak tekanan pertama", "kickDone": "10 gerakan dalam {m} minit",
        "conStart": "Mula kontraksi", "conStop": "Berhenti", "conLasts": "tempoh", "conApart": "jarak",
        "conAvg": "Beberapa terakhir: jarak lebih kurang {gap}, tempoh {len}.", "conHint": "Tekan Mula apabila kontraksi bermula dan Berhenti apabila tamat.",
        "nuOneMore": "Tambah satu lagi taska atau tadika untuk dibandingkan.", "nuYear": "tahun pertama", "nuMonth": "/bulan",
        "nuNotReg": "Tidak ditanda berdaftar - minta untuk melihat sijil JKM / KPM",
        "nuOption": "Pilihan {n}", "nuCheapest": "Kos tahun pertama paling rendah", "nuFree": "Percuma",
        "promoEnded": "(Promosi ini mungkin sudah tamat - semak harga terkini.)", "moreInfo": "Maklumat lanjut",
        "bfNote": "Susu ibu ialah makanan terbaik untuk bayi - Kementerian Kesihatan dan WHO mengesyorkan susu ibu sahaja untuk 6 bulan pertama. Jika anda menggunakan susu formula, tanya doktor atau jururawat jenis yang sesuai. Kami tidak menjual atau mengiklankan susu formula bayi.",
        "online": "Semak harga dalam talian (Google Shopping)",
        "noMatch": "Tiada produk sepadan dengan \"{q}\" di sini.", "clearSearch": "Tunjuk semua produk", "noMatchFeed": "Botol susu, puting botol dan pam susu (cth. Philips Avent, Pigeon, Medela, Spectra) tiada dalam tinjauan harga kerajaan, jadi kami tidak dapat menunjukkan harga kedai.",
        "preCentres": "Pusat berpantang - {state}", "qFrom": "dari",
        "preCentreNote": "Harga yang diterbitkan untuk {d} hari: {price}. Disemak {date}. Harga boleh berubah - sahkan dengan pusat.",
        "preSource": "Laman web pusat",
        "preCentreNoteNoDays": "Harga yang diterbitkan: {price} (tempoh tidak dinyatakan). Disemak {date}. Harga boleh berubah - sahkan dengan pusat.", "qAdded": "Ditambah ✓",
        "dRegBy": "Daftar kelahiran sebelum", "dDayOf": "Hari ke-{d} daripada {n}", "dDayBar": "Hari ke-{d} daripada {n} hari untuk mendaftar", "dLeft": "{n} hari lagi · percuma", "dLastDay": "Hari ini hari terakhir · percuma",
        "dLatePen": "Kini pendaftaran lewat - pergi ke pejabat JPN terdekat segera (bayaran RM50 di Semenanjung).",
        "dLateSS": "Sudah lebih 14 hari - pergi ke JPN secepat mungkin. Selepas 42 hari ia menjadi pendaftaran lewat dengan langkah tambahan.",
        "dMyKad": "Mohon MyKad", "dMyKadSmall": "wajib pada umur 12 tahun",
        "dEpf": "Akaun KWSP", "dEpfSmall": "tarikh paling awal (umur 14)", "dEpfFrom": "Anak anda boleh membukanya mulai {d}.",
        "gvEstimate": "Anggaran bil ibu", "gvFee": "Caj bersalin", "gvWard": "Wad ({n} hari)", "gvCare": "Rawatan ({n} hari)",
        "gvRoom": "Bilik bersalin (kelas 1)", "gvTheatre": "Dewan bedah (kelas 1)", "gvFree": "Percuma",
        "toDark": "Tukar ke mod gelap", "toLight": "Tukar ke mod cerah",
        "srchTitle": "Cari dalam laman ini", "srchPh": "Cari, cth. kuning, pantang, vaksin", "srchClose": "Tutup carian",
        "srchHint": "Taip sekurang-kurangnya 2 huruf. Petua: tekan / untuk mencari dari mana-mana halaman.", "srchNone": "Tiada halaman ditemui untuk \u201c{q}\u201d.",
        "srchPrices": "Cari harga kedai untuk \u201c{q}\u201d", "srchErr": "Carian tidak dapat dimuatkan - semak sambungan internet dan cuba lagi.",
    },
}


JS_STR["en"].update({
    "anteWeeks": "{a}–{b} weeks pregnant", "anteWeek": "{a} weeks pregnant", "anteBeforeWk": "Before {b} weeks pregnant", "anteNowLbl": "Your pregnancy today", "anteGA": "{w} weeks {d} days", "anteGA0": "{w} weeks",
        "anteNextLbl": "Coming up next", "anteNowBig": "Now", "anteSoon": "in {n} days", "anteTmr": "tomorrow", "anteNoneAhead": "Nothing left ahead in this list",
        "anteNowRow": "Now · until {d}", "anteNextRow": "Next · {w}", "anteDone": "Done",
        "anteLate": "This window has passed - tick it if it's done, or tell your klinik at your next visit.", "anteBefore": "before {d}",
    "anteOpen": "Open", "anteMissed": "Missed it? Tell your klinik at your next visit.",
    "budDeliv": "Giving birth", "budConf": "Confinement", "budDiaper": "Diapers ({n} a day for a year)", "budMilk": "Formula milk (12 months)",
    "budItems": "Baby items", "budCare": "Childcare ({m} months)", "budVax": "Vaccines at klinik kesihatan", "budFree": "Free",
    "budTotal": "First year, about", "budMonth": "about {rm} a month",
    "epdsDone": "Answered {n} of 10 - your result shows when all 10 are answered.",
    "epdsScore": "Your score: {s} out of 30",
    "epdsLow": "Your score is below the level that usually needs follow-up. If you still feel low, or it lasts more than two weeks, talk to your klinik or doctor - and check again in two weeks.",
    "epdsHigh": "Your score suggests you may have depression. Please see your klinik kesihatan or doctor soon and tell them your score. It's common and it can be treated - you're not alone.",
    "epdsUrgent": "You said you've had thoughts of harming yourself. Please get help today: go to the nearest hospital emergency department, call 999, or call Talian HEAL 15555.",
    "epdsPrivate": "This score is not saved anywhere. You can take a screenshot to show your nurse or doctor.",
    "aq7": "7th day", "aq14": "14th day", "aq21": "21st day", "aqLeft": "in {n} days", "aqToday": "today", "aqPassed": "already passed", "aqTodayLbl": "Today", "aqDayN": "Baby's day {n}", "aqBornOn": "Born {date} - the day of birth is day 1",
        "aqNotYet": "Not born yet", "aqDueOn": "Expected {date}", "aqFirst": "first choice", "aqIfMiss": "if you miss day {n}",
    "solSix": "6 months old - first foods", "solStarted": "time to start (if your klinik agrees)", "solOne": "1 year old",
    "solOneSmall": "until then: no salt, sugar, juice or honey",
    "grPctW": "Heavier than about {p} in 100 babies of the same age and sex.", "grPctL": "Longer than about {p} in 100 babies of the same age and sex.",
    "grOk": "Within the usual range.", "grLow": "Below the usual range - ask your klinik to check.", "grHigh": "Above the usual range - ask your klinik to check.",
    "grMed": "Middle (median) for this age: {w} kg · {l} cm", "grAge": "{m} months old", "grAgeAt": "Age when weighed: {a} ({date})", "grHist": "Saved measurements", "grDel": "Delete", "grDelQ": "Delete this measurement?", "sureYes": "Yes", "sureNo": "Cancel",
    "grWhen": "Date", "grW": "Weight", "grL": "Length",
    "grNeed": "Enter the birth date, the date measured and the weight or length.", "grOld": "This WHO chart covers birth to 2 years. For older children, use the chart in your child's health book.",
})
JS_STR["ms"].update({
    "anteWeeks": "{a}–{b} minggu kehamilan", "anteWeek": "{a} minggu kehamilan", "anteBeforeWk": "Sebelum {b} minggu kehamilan", "anteNowLbl": "Kehamilan anda hari ini", "anteGA": "{w} minggu {d} hari", "anteGA0": "{w} minggu",
        "anteNextLbl": "Seterusnya", "anteNowBig": "Sekarang", "anteSoon": "{n} hari lagi", "anteTmr": "esok", "anteNoneAhead": "Tiada lagi yang akan datang dalam senarai ini",
        "anteNowRow": "Sekarang · sehingga {d}", "anteNextRow": "Seterusnya · {w}", "anteDone": "Sudah dibuat",
        "anteLate": "Tempoh sudah lepas - tandakan jika sudah dibuat, atau beritahu klinik pada lawatan seterusnya.", "anteBefore": "sebelum {d}",
    "anteOpen": "Buka", "anteMissed": "Terlepas? Beritahu klinik pada lawatan seterusnya.",
    "budDeliv": "Bersalin", "budConf": "Berpantang", "budDiaper": "Lampin ({n} sehari selama setahun)", "budMilk": "Susu formula (12 bulan)",
    "budItems": "Barang bayi", "budCare": "Taska ({m} bulan)", "budVax": "Vaksin di klinik kesihatan", "budFree": "Percuma",
    "budTotal": "Tahun pertama, lebih kurang", "budMonth": "lebih kurang {rm} sebulan",
    "epdsDone": "Dijawab {n} daripada 10 - keputusan dipaparkan selepas kesemua 10 dijawab.",
    "epdsScore": "Skor anda: {s} daripada 30",
    "epdsLow": "Skor anda di bawah tahap yang biasanya perlu susulan. Jika anda masih berasa sedih, atau ia berlarutan lebih dua minggu, berbincang dengan klinik atau doktor - dan semak semula dalam dua minggu.",
    "epdsHigh": "Skor anda menunjukkan anda mungkin mengalami kemurungan. Sila jumpa klinik kesihatan atau doktor secepat mungkin dan beritahu skor anda. Ia biasa berlaku dan boleh dirawat - anda tidak keseorangan.",
    "epdsUrgent": "Anda menyatakan pernah terfikir untuk mencederakan diri. Sila dapatkan bantuan hari ini: pergi ke jabatan kecemasan hospital terdekat, hubungi 999, atau Talian HEAL 15555.",
    "epdsPrivate": "Skor ini tidak disimpan di mana-mana. Anda boleh mengambil tangkapan skrin untuk ditunjukkan kepada jururawat atau doktor.",
    "aq7": "Hari ke-7", "aq14": "Hari ke-14", "aq21": "Hari ke-21", "aqLeft": "{n} hari lagi", "aqToday": "hari ini", "aqPassed": "sudah lepas", "aqTodayLbl": "Hari ini", "aqDayN": "Hari ke-{n} bayi", "aqBornOn": "Lahir {date} - hari lahir ialah hari pertama",
        "aqNotYet": "Belum lahir", "aqDueOn": "Dijangka lahir {date}", "aqFirst": "pilihan pertama", "aqIfMiss": "jika terlepas hari ke-{n}",
    "solSix": "Umur 6 bulan - makanan pertama", "solStarted": "masa untuk mula (jika klinik bersetuju)", "solOne": "Umur 1 tahun",
    "solOneSmall": "sebelum itu: tiada garam, gula, jus atau madu",
    "grPctW": "Lebih berat daripada lebih kurang {p} daripada 100 bayi sebaya dan sama jantina.", "grPctL": "Lebih panjang daripada lebih kurang {p} daripada 100 bayi sebaya dan sama jantina.",
    "grOk": "Dalam julat biasa.", "grLow": "Di bawah julat biasa - minta klinik menyemak.", "grHigh": "Di atas julat biasa - minta klinik menyemak.",
    "grMed": "Nilai tengah (median) untuk umur ini: {w} kg · {l} cm", "grAge": "Umur {m} bulan", "grAgeAt": "Umur semasa ditimbang: {a} ({date})", "grHist": "Ukuran yang disimpan", "grDel": "Padam", "grDelQ": "Padam ukuran ini?", "sureYes": "Ya", "sureNo": "Batal",
    "grWhen": "Tarikh", "grW": "Berat", "grL": "Panjang",
    "grNeed": "Masukkan tarikh lahir, tarikh diukur dan berat atau panjang.", "grOld": "Carta WHO ini untuk lahir hingga 2 tahun. Untuk kanak-kanak lebih besar, guna carta dalam buku kesihatan anak.",
})


JS_STR["en"].update({
    "log_fl": "Breastfeed - left", "log_fr": "Breastfeed - right", "log_fb": "Bottle feed", "log_wet": "Wet nappy", "log_dirty": "Dirty nappy",
    "log_sleep": "Fell asleep", "log_wake": "Woke up", "logToday": "Today", "logYesterday": "Yesterday", "logFeeds": "Feeds", "logWet": "Wet nappies",
    "logDirty": "Dirty nappies", "logSleep": "Sleep", "logH": "h", "logDel": "Remove", "logDelQ": "Remove this entry?", "logEmpty": "Nothing recorded on this day yet.",
    "logSince": "Last feed {t} ago", "logJustNow": "Last feed just now", "logAsleep": "asleep since {t}",
})
JS_STR["ms"].update({
    "log_fl": "Menyusu - kiri", "log_fr": "Menyusu - kanan", "log_fb": "Susu botol", "log_wet": "Lampin basah", "log_dirty": "Lampin kotor",
    "log_sleep": "Mula tidur", "log_wake": "Bangun", "logToday": "Hari ini", "logYesterday": "Semalam", "logFeeds": "Susuan", "logWet": "Lampin basah",
    "logDirty": "Lampin kotor", "logSleep": "Tidur", "logH": "j", "logDel": "Buang", "logDelQ": "Buang rekod ini?", "logEmpty": "Belum ada rekod pada hari ini.",
    "logSince": "Susuan terakhir {t} yang lalu", "logJustNow": "Susuan terakhir baru sahaja", "logAsleep": "tidur sejak {t}",
})

JS_STR["en"].update({
    "wgBmi": "Your BMI before pregnancy", "wgCat_under": "underweight", "wgCat_normal": "normal", "wgCat_over": "overweight", "wgCat_obese": "obese",
    "wgTotal": "Healthy total gain", "wgWholePreg": "over the whole pregnancy", "wgWeekly": "From week 13", "wgPerWeek": "per week",
    "wgSoFar": "So far: {g} kg at {w} weeks pregnant.", "wgExpect": "The usual range by now is about {lo} - {hi} kg.",
    "wgOk": "That's within the usual range.", "wgBelow": "That's a little below - mention it at your next klinik visit.", "wgAbove": "That's a little above - mention it at your next klinik visit.",
})
JS_STR["ms"].update({
    "wgBmi": "BMI anda sebelum hamil", "wgCat_under": "kurang berat badan", "wgCat_normal": "normal", "wgCat_over": "lebih berat badan", "wgCat_obese": "obes",
    "wgTotal": "Jumlah kenaikan sihat", "wgWholePreg": "sepanjang kehamilan", "wgWeekly": "Dari minggu 13", "wgPerWeek": "seminggu",
    "wgSoFar": "Setakat ini: {g} kg semasa hamil {w} minggu.", "wgExpect": "Julat biasa pada tahap ini lebih kurang {lo} - {hi} kg.",
    "wgOk": "Itu dalam julat biasa.", "wgBelow": "Itu sedikit rendah - beritahu klinik pada lawatan seterusnya.", "wgAbove": "Itu sedikit tinggi - beritahu klinik pada lawatan seterusnya.",
})

JS_STR["en"].update({
    "esTest": "Suggested test date", "esTestNow": "You can test now", "esBook": "Aim to see a klinik before", "esBookSmall": "12 weeks of pregnancy",
    "esDue": "Estimated due date if pregnant", "esDaysSince": "Day {n} since your last period started", "esIfPreg": "If you're pregnant: about {w} weeks {d} days",
        "esFrom": "since {d}", "esBookLate": "Already passed - see a klinik as soon as you can", "esWeeks": "about {w} weeks {d} days today", "esSave": "Save as my due date", "esSaved": "Saved - your week now shows on the home page.",
    "esBad": "Enter a date within the last 10 months.",
    "strYear": "STR 2026", "strYearSmall": "a year", "strSara": "SARA credit", "strSaraSmall": "RM100 a month, cashless (RM200 if listed in eKasih)",
    "strNo": "Households earning more than RM5,000 a month aren't eligible for STR 2026.",
    "fmTopics": {"hamil": "Pregnancy", "bersalin": "Giving birth", "pantang": "Pantang", "bayi": "Baby", "menyusu": "Breastfeeding", "lain": "Other"},
    "fmUp": "Helpful", "fmDown": "Not helpful", "fmReport": "Report", "fmReportAsk": "Report this post as unsafe or unkind?", "fmReported": "Reported - thank you",
    "fmLoading": "Loading…", "fmNone": "No questions here yet - be the first to ask!", "fmLoadFail": "Couldn't load the forum. Check your connection and try again.",
    "fmGone": "This question isn't available any more.", "fmBack": "All questions", "fmAnswers": "Answers ({n})", "fmNoAnswers": "No answers yet - share what worked for you.",
    "fmYourAnswer": "Your answer", "fmRulesShort": "Be kind. No phone numbers, IC numbers or links.", "fmPostAnswer": "Post answer", "fmAnon": "Ibu",
    "fmErr": "Sorry, that didn't post. Please check and try again.",
    "fmErr_no_links": "Please remove links - they aren't allowed.", "fmErr_no_phone": "Please remove the phone number - keep personal details private.",
    "fmErr_no_ic": "Please remove the IC number - keep personal details private.", "fmErr_slow_down": "You're posting very fast - please wait a little and try again.",
    "fmErr_not_found": "This question isn't available any more.",
})
JS_STR["ms"].update({
    "esTest": "Tarikh ujian yang disarankan", "esTestNow": "Anda boleh buat ujian sekarang", "esBook": "Sebaik-baiknya ke klinik sebelum", "esBookSmall": "12 minggu kehamilan",
    "esDue": "Anggaran tarikh bersalin jika hamil", "esDaysSince": "Hari ke-{n} sejak haid terakhir bermula", "esIfPreg": "Jika hamil: lebih kurang {w} minggu {d} hari",
        "esFrom": "sejak {d}", "esBookLate": "Sudah lepas - jumpa klinik secepat mungkin", "esWeeks": "hari ini lebih kurang {w} minggu {d} hari", "esSave": "Simpan sebagai tarikh jangkaan saya", "esSaved": "Disimpan - minggu anda kini dipaparkan di halaman utama.",
    "esBad": "Masukkan tarikh dalam tempoh 10 bulan yang lalu.",
    "strYear": "STR 2026", "strYearSmall": "setahun", "strSara": "Kredit SARA", "strSaraSmall": "RM100 sebulan, tanpa tunai (RM200 jika tersenarai dalam eKasih)",
    "strNo": "Isi rumah berpendapatan lebih RM5,000 sebulan tidak layak untuk STR 2026.",
    "fmTopics": {"hamil": "Kehamilan", "bersalin": "Bersalin", "pantang": "Pantang", "bayi": "Bayi", "menyusu": "Penyusuan", "lain": "Lain-lain"},
    "fmUp": "Membantu", "fmDown": "Tidak membantu", "fmReport": "Lapor", "fmReportAsk": "Laporkan hantaran ini sebagai tidak selamat atau tidak sopan?", "fmReported": "Dilaporkan - terima kasih",
    "fmLoading": "Memuatkan…", "fmNone": "Belum ada soalan di sini - jadilah yang pertama bertanya!", "fmLoadFail": "Forum tidak dapat dimuatkan. Semak sambungan internet dan cuba lagi.",
    "fmGone": "Soalan ini tidak lagi tersedia.", "fmBack": "Semua soalan", "fmAnswers": "Jawapan ({n})", "fmNoAnswers": "Belum ada jawapan - kongsi pengalaman anda.",
    "fmYourAnswer": "Jawapan anda", "fmRulesShort": "Berbudi bahasa. Tiada nombor telefon, nombor IC atau pautan.", "fmPostAnswer": "Hantar jawapan", "fmAnon": "Ibu",
    "fmErr": "Maaf, hantaran tidak berjaya. Sila semak dan cuba lagi.",
    "fmErr_no_links": "Sila buang pautan - pautan tidak dibenarkan.", "fmErr_no_phone": "Sila buang nombor telefon - rahsiakan maklumat peribadi.",
    "fmErr_no_ic": "Sila buang nombor IC - rahsiakan maklumat peribadi.", "fmErr_slow_down": "Anda menghantar terlalu cepat - sila tunggu sebentar dan cuba lagi.",
    "fmErr_not_found": "Soalan ini tidak lagi tersedia.",
})

JS_STR["en"].update({
    "todayIs": "Today: {d}", "refDue": "Your due date (from the home page): {d}", "refBirth": "Your baby's birth date (saved): {d}",
    "refEstimate": "- used for now; change it to the real birth date once your baby is born.", "refUse": "Use this date", "homeBorn": "Your baby was born on {d} - today is day {n}. Congratulations!",
    "homeBornHint": "Still pregnant? Enter your due date above and tap Show my week.", "calAdd": "Add {n} dates to my calendar", "calGoogle": "Using Google Calendar? Add them one at a time",
    "calHint": "Saves a calendar file with a reminder at 9am the day before. Opens in iPhone, Samsung, Outlook and Mac calendars.",
    "calFoot": f"From {config.SITE_NAME} - general information, follow your klinik.",
    "calVax": "Baby's vaccine: {x}", "calAnte": "Antenatal: {x}", "calAq": "Aqiqah & cukur jambul: {x}", "calSol": "Baby: {x}",
    "calReg": "Last day to register baby's birth (JPN)",
    "shopCount": "{n} shops in {a}, cheapest first", "shopMore": "Show all ({n} more)",
    "shopAll": "Shop: all shops", "shopPickState": "Shop: choose a state first", "shopTitle": "Prices at {s} · {a}",
    "shopBranches": "{n} branches surveyed - the cheapest price for each product, lowest first", "shopNone": "No prices from {s} in {a} this month.", "shopNoneG": "No {g} prices from {s} in {a} this month.",
    "shopClear": "Show all products", "shopHint": "Search shops named “{q}” ({n})", "shopNeedState": "To search by shop name, choose your state first.",
})
JS_STR["ms"].update({
    "todayIs": "Hari ini: {d}", "refDue": "Tarikh jangkaan anda (dari halaman Utama): {d}", "refBirth": "Tarikh lahir bayi yang disimpan: {d}",
    "refEstimate": "- digunakan buat masa ini; tukar kepada tarikh lahir sebenar selepas bayi lahir.", "refUse": "Guna tarikh ini", "homeBorn": "Bayi anda lahir pada {d} - hari ini hari ke-{n}. Tahniah!",
    "homeBornHint": "Masih hamil? Masukkan tarikh jangkaan di atas dan tekan Tunjuk minggu saya.", "calAdd": "Tambah {n} tarikh ke kalendar saya", "calGoogle": "Guna Google Calendar? Tambah satu demi satu",
    "calHint": "Menyimpan fail kalendar dengan peringatan pukul 9 pagi sehari sebelum. Boleh dibuka dalam kalendar iPhone, Samsung, Outlook dan Mac.",
    "calFoot": f"Daripada {config.SITE_NAME} - maklumat umum, ikut nasihat klinik.",
    "calVax": "Vaksin bayi: {x}", "calAnte": "Pemeriksaan antenatal: {x}", "calAq": "Aqiqah & cukur jambul: {x}", "calSol": "Bayi: {x}",
    "calReg": "Hari terakhir daftar kelahiran bayi (JPN)",
    "shopCount": "{n} kedai di {a}, paling murah dahulu", "shopMore": "Tunjuk semua ({n} lagi)",
    "shopAll": "Kedai: semua kedai", "shopPickState": "Kedai: pilih negeri dahulu", "shopTitle": "Harga di {s} · {a}",
    "shopBranches": "{n} cawangan ditinjau - harga paling murah bagi setiap barang, termurah dahulu", "shopNone": "Tiada harga dari {s} di {a} bulan ini.", "shopNoneG": "Tiada harga {g} dari {s} di {a} bulan ini.",
    "shopClear": "Tunjuk semua barang", "shopHint": "Cari kedai bernama “{q}” ({n})", "shopNeedState": "Untuk cari ikut nama kedai, pilih negeri dahulu.",
})

# Home page redesign (4 Dec 2026, owner picked 1-6 + a-c from research/home-ui-proposal-2026-12-04.html):
# Today card, shortcuts, coming-up reminders, myth-or-fact card, latest forum questions
JS_STR["en"].update({
    "hmTri1": "First trimester", "hmTri2": "Second trimester", "hmTri3": "Third trimester",
    "hmWeek": "Week {w}", "hmPlusDays": "+ {d} days", "hmDo": "One thing to do this week", "hmChange": "Change date",
    "hmNew": "I'm new here - start over", "hmNewAsk": "Start over? The saved due date ({d}) will be removed from this phone.",
    "hmModeDue": "Don't know your due date? Use your last period instead", "hmModeLmp": "Know your due date? Use it instead",
    "hmBag": "Hospital bag", "hmChecks": "Check-up dates", "hmKicks": "Kick counter", "hmKlinik": "My klinik", "hmKlinikAdd": "Save your klinik's number", "hmPantang": "Pantang planner",
    "hmUp": "Coming up for you", "hmNow": "Now", "hmUpAll": "All dates",
    "hmNPantang": "Plan your pantang", "hmNPantangS": "Compare confinement centre and nanny costs.",
    "hmNBag": "Pack your hospital bag", "hmNBagS": "Pack it by about 36 weeks.",
    "hmNCar": "Get the infant car seat fitted", "hmNCarS": "Fit it before the birth - it's required by law.",
    "hmNNames": "Shortlist baby names", "hmNNamesS": "Names from every Malaysian community.",
    "hmMythTap": "Tap your answer", "hmMyth": "Myth", "hmFact": "Fact",
    "hmIsMyth": "Myth.", "hmRight": "Right - it's a myth.", "hmWrong": "Actually, it's a myth.", "hmCare": "It's not that simple.",
    "hmRead": "Read what doctors say", "hmAnother": "Another one",
    # "Install the app" on iPhone (config.INSTALL_BUTTON): Safari has no install prompt, so we show the steps.
    "instT": "Add to your home screen",
    "instIos1": "Tap the Share button (a square with an arrow pointing up) in Safari. On newer iPhones, tap ⋯ first.",
    "instIos2": "Scroll down and tap \"Add to Home Screen\".",
    "instIos3": "Tap \"Add\". The icon appears on your home screen.",
    "instOk": "OK",
    # one-time note after the move from the old address (moveIn / movedNote in app.js)
    "movedT": "🌸 Teman Mama is now ibunga - same free guide, new name and address (ibunga.my).",
    "movedData": "Your saved dates and lists came with you.",
    "movedIcon": "If you had the old icon on your home screen, remove it and install ibunga again.",
    "movedOk": "Got it",
})
JS_STR["ms"].update({
    "hmTri1": "Trimester pertama", "hmTri2": "Trimester kedua", "hmTri3": "Trimester ketiga",
    "hmWeek": "Minggu {w}", "hmPlusDays": "+ {d} hari", "hmDo": "Satu perkara untuk minggu ini", "hmChange": "Tukar tarikh",
    "hmNew": "Saya baru di sini - mula dari awal", "hmNewAsk": "Mula dari awal? Tarikh jangka bersalin yang disimpan ({d}) akan dipadam dari telefon ini.",
    "hmModeDue": "Tak tahu tarikh jangkaan? Guna haid terakhir", "hmModeLmp": "Tahu tarikh jangkaan? Guna tarikh itu",
    "hmBag": "Beg hospital", "hmChecks": "Tarikh pemeriksaan", "hmKicks": "Pengira tendangan", "hmKlinik": "Klinik saya", "hmKlinikAdd": "Simpan nombor klinik", "hmPantang": "Perancang pantang",
    "hmUp": "Akan datang untuk anda", "hmNow": "Sekarang", "hmUpAll": "Semua tarikh",
    "hmNPantang": "Rancang pantang anda", "hmNPantangS": "Banding kos pusat berpantang dan pengasuh.",
    "hmNBag": "Kemas beg hospital", "hmNBagS": "Siapkan sebelum kira-kira 36 minggu.",
    "hmNCar": "Pasang kerusi keselamatan bayi", "hmNCarS": "Pasang sebelum bersalin - ia diwajibkan oleh undang-undang.",
    "hmNNames": "Senarai pendek nama bayi", "hmNNamesS": "Nama daripada pelbagai kaum di Malaysia.",
    "hmMythTap": "Pilih jawapan anda", "hmMyth": "Mitos", "hmFact": "Fakta",
    "hmIsMyth": "Mitos.", "hmRight": "Betul - itu mitos.", "hmWrong": "Sebenarnya, itu mitos.", "hmCare": "Tidak semudah itu.",
    "hmRead": "Baca kata doktor", "hmAnother": "Satu lagi",
    "instT": "Tambah ke skrin utama",
    "instIos1": "Tekan butang Kongsi (petak dengan anak panah ke atas) di Safari. Pada iPhone baharu, tekan ⋯ dahulu.",
    "instIos2": "Tatal ke bawah dan tekan \"Tambah ke Skrin Utama\".",
    "instIos3": "Tekan \"Tambah\". Ikon akan muncul di skrin utama anda.",
    "instOk": "OK",
    "movedT": "🌸 Teman Mama kini dikenali sebagai ibunga - panduan percuma yang sama, nama dan alamat baharu (ibunga.my).",
    "movedData": "Tarikh dan senarai yang anda simpan telah dibawa bersama.",
    "movedIcon": "Jika ada ikon lama di skrin utama, padam dan pasang ibunga semula.",
    "movedOk": "Faham",
})

# ---------------------------------------------------------------- helper bot (no AI: keyword matching)
# Keywords work in both languages. A keyword starting with "=" must match a whole word
# (so "hi" doesn't match "which"); others match the start of a word or a phrase.
BOT_KW = {
    "danger": ["bleed", "blood", "darah", "pendarahan", "emergency", "kecemasan", "999", "waters broke", "water broke",
               "air ketuban", "ketuban pecah", "pecah ketuban", "not moving", "less movement", "kurang bergerak",
               "tak bergerak", "tidak bergerak", "fits", "seizure", "sawan", "fever", "demam", "faint", "pengsan",
               "severe pain", "sakit teruk", "sakit perut", "headache", "sakit kepala", "blurred", "kabur", "swollen",
               "bengkak", "warning sign", "tanda bahaya", "danger"],
    "week": ["which week", "what week", "minggu ke berapa", "minggu berapa", "due date", "tarikh jangkaan", "=edd",
             "hamil berapa", "how far along", "kira minggu", "week calculator"],
    "pantang": ["pantang", "confinement period", "confinement food", "44 hari", "44 days", "urut", "bertungku", "tungku",
                "bengkung", "barut", "zuo yue", "jamu", "after birth", "lepas bersalin", "selepas bersalin", "postnatal",
                "postpartum"],
    "cost": ["confinement centre", "confinement center", "pusat berpantang", "nanny", "pengasuh", "confinement cost",
             "kos berpantang", "deposit", "confinement lady", "mak bidan"],
    "bag": ["hospital bag", "beg hospital", "what to bring", "what to pack", "apa nak bawa", "apa perlu bawa",
            "barang hospital", "bawa ke hospital", "=pack"],
    "leave": ["maternity leave", "cuti bersalin", "paternity", "paterniti", "cuti", "98 days", "98 hari", "=leave",
              "employer", "majikan", "=hr"],
    "prices": ["milk", "susu", "formula", "diaper", "lampin", "pampers", "drypers", "huggies", "petpet", "mamypoko",
               "price", "harga", "murah", "cheap", "cerelac", "kedai", "tuala wanita", "=pad", "panadol", "detergen", "sabun",
               "halia", "ayam", "telur", "ikan haruan", "barang dapur", "barang keperluan", "groceries"],
    "nursery": ["taska", "tadika", "nursery", "kindergarten", "childcare", "child care", "daycare", "day care",
                "prasekolah", "preschool", "tabika", "kemas", "babysit"],
    "breastfeed": ["breastfeed", "breast feed", "breastmilk", "breast milk", "susu ibu", "menyusu", "penyusuan",
                   "lactation", "pam susu", "breast pump", "nipple", "puting"],
    "vaccine": ["vaccin", "vaksin", "imunisasi", "immunis", "immuniz", "=jab", "suntikan", "=bcg", "hepatitis"],
    "birthreg": ["register", "daftar", "birth certificate", "sijil lahir", "sijil kelahiran", "=jpn", "mykid", "dokumen",
                 "document", "passport", "pasport", "=str", "mystr"],
    "savings": ["=asb", "asnb", "amanah saham", "=asm", "=epf", "kwsp", "sspn", "ptptn", "tabung haji", "simpanan anak",
                "savings for baby", "save for baby", "baby savings", "akaun anak", "child account", "account for baby",
                "akaun bayi", "simpan duit", "invest for", "pelaburan anak"],
    "feedback": ["feedback", "cadangan", "suggest", "improve", "tambah baik", "complain", "aduan", "contact", "hubungi",
                 "=bug", "salah", "wrong"],
    "milkstore": ["simpan susu", "susu perah", "susu perahan", "=ebm", "freezer", "peti sejuk", "breast milk storage", "store breast milk",
                  "expressed milk", "tahan berapa lama", "how long breast milk"],
    "names": ["nama bayi", "nama anak", "baby name", "nama lelaki", "nama perempuan", "maksud nama", "name meaning",
              "nama cina", "nama india", "chinese name", "indian name", "tamil name", "nama tamil"],
    "fertile": ["hari subur", "ovulasi", "ovulation", "subur", "nak hamil", "cuba hamil", "trying to conceive", "=ttc", "fertile"],
    "kicks": ["tendangan", "kick count", "kick counter", "kira tendangan", "kontraksi", "contraction", "sakit nak bersalin", "labour pain", "labor"],
    "essentials": ["barang bayi", "barang baby", "newborn essentials", "what to buy", "beli apa", "baby list", "persediaan bayi"],
    "delivery": ["kos bersalin", "harga bersalin", "pakej bersalin", "bil bersalin", "delivery cost", "delivery package",
                 "maternity package", "cost to give birth", "cost of giving birth", "hospital kerajaan", "government hospital",
                 "hospital swasta", "private hospital", "caesarean", "czer", "=fpp", "ppum", "hukm", "hctm", "=kelas"],
    "planning": ["asid folik", "folic", "sebelum hamil", "before pregnancy", "pre-pregnancy", "prakehamilan", "plan pregnancy",
                 "planning pregnancy", "rancang hamil", "ujian hamil", "pregnancy test", "test hamil", "=upt"],
    "ivf": ["=ivf", "=iui", "=icsi", "tabung uji", "test tube", "rawatan kesuburan", "fertility treatment", "pusat kesuburan",
            "fertility centre", "fertility center", "infertil", "kesuburan", "tak hamil", "susah hamil", "belum hamil",
            "not getting pregnant", "lppkn", "embrio", "embryo"],
    "antenatal": ["antenatal", "check-up", "checkup", "pemeriksaan", "buku pink", "pink book", "=ogtt", "glukosa", "kencing manis hamil",
                  "gestational diabetes", "diabetes hamil", "=tdap", "batuk kokol", "whooping", "klinik ibu", "booking"],
    "healthy": ["makan apa", "what to eat", "pantang makan hamil", "boleh makan", "can i eat", "food to avoid", "makanan hamil",
                "puasa", "fasting", "ramadan", "ramadhan", "fidyah", "qada", "terbang", "flight", "=fly", "flying", "kapal terbang", "airasia",
                "malaysia airlines", "kafein", "caffeine", "kopi", "durian", "nanas", "pineapple", "sushi"],
    "budget": ["bajet", "budget", "belanja bayi", "cost of baby", "kos bayi", "kos anak", "how much does a baby cost", "first year", "tahun pertama"],
    "feelings": ["sedih selepas bersalin", "rasa sedih", "kemurungan selepas bersalin", "postnatal depression", "postpartum depression", "sad after", "feel sad", "feeling low", "sedih", "=sad", "murung", "depress", "kemurungan", "baby blues", "stress", "tertekan", "anxious",
                 "cemas", "=epds", "mental", "emosi", "lonely", "sunyi", "tak larat"],
    "aqiqah": ["aqiqah", "akikah", "aqikah", "cukur jambul", "cukur rambut", "kambing", "goat", "zakat rambut"],
    "jaundice": ["kuning", "jaundice", "jaundis", "=g6pd", "bilirubin", "phototherapy", "fototerapi", "jemur", "ubat gegat", "mothball", "susu kambing", "goat", "chuen lin", "huang lian", "madu", "honey", "air daun", "mandi herba", "petua"],
    "growth": ["berat bayi", "baby weight", "tinggi bayi", "panjang bayi", "growth", "tumbesaran", "percentile", "persentil", "milestone",
               "perkembangan", "merangkak", "crawl", "first steps", "mula berjalan", "mula bercakap", "first words", "tidur bayi", "baby sleep", "how much sleep"],
    "speech": ["lambat bercakap", "lewat bercakap", "lambat cakap", "belum bercakap", "tak bercakap", "tidak bercakap",
               "belum pandai bercakap", "speech delay", "late talk", "not talking", "not speaking", "speech therap",
               "terapi pertuturan", "kelewatan pertuturan", "tongue tie", "tongue-tie", "lidah terikat", "pertuturan"],
    "solids": ["makanan pejal", "solid food", "solids", "first food", "makanan pertama", "=mpasi", "bubur bayi", "baby porridge", "puree",
               "madu", "honey"],
    "feedgear": ["avent", "philips avent", "pigeon", "tommee", "medela", "spectra", "botol susu", "baby bottle", "feeding bottle",
                 "steriliser", "sterilizer", "steril", "puting botol", "teat"],
    "babylog": ["rekod susuan", "rekod bayi", "log bayi", "baby log", "baby tracker", "feeding log", "track feeds", "kira lampin", "berapa kali menyusu",
                "nappy count", "diaper count", "sleep log", "jejak tidur"],
    "symptoms": ["alahan", "morning sickness", "loya", "muntah", "pedih ulu hati", "heartburn", "sakit belakang", "back pain", "kejang kaki",
                 "leg cramp", "sembelit", "constipation", "bengkak kaki", "swollen feet", "keputihan", "discharge", "tompok darah", "spotting",
                 "kerap kencing", "hb rendah", "kurang darah", "anemia", "anaemia", "berat badan hamil", "weight gain", "naik berat", "normal ke"],
    "recovery": ["darah nifas", "nifas", "lochia", "jahitan", "stitches", "luka caesar", "luka bedah", "pelvic floor", "senaman kegel", "kegel",
                 "perancang keluarga", "contraception", "family planning", "bila boleh bersama", "selepas bersalin pemeriksaan", "postnatal check"],
    "babyhealth": ["demam bayi", "bayi demam", "baby fever", "suhu bayi", "kolik", "colic", "menangis tak berhenti", "crying a lot", "najis pucat",
                   "pale poo", "ruam lampin", "nappy rash", "diaper rash", "tumbuh gigi", "teething", "muntah hijau", "goncang bayi", "shaken baby"],
    "safety": ["car seat", "kerusi keselamatan", "kerusi kereta", "=crs", "tercekik", "choking", "keselamatan rumah", "baby proof", "babyproof",
               "tinggal dalam kereta", "left in car", "bateri butang", "button battery"],
    "earlysigns": ["am i pregnant", "saya hamil ke", "hamil ke tak", "tanda awal hamil", "tanda hamil", "early signs", "signs of pregnancy",
                   "pregnancy test", "ujian kehamilan", "upt", "=test kit", "bila boleh test", "when to test", "garis dua", "two lines", "ektopik", "ectopic",
                   "luar rahim", "haid lewat", "missed period", "period late", "lambat datang haid"],
    "aid": ["=str", "sumbangan tunai", "=sara", "bantuan kerajaan", "government aid", "bantuan ibu bersalin", "pelepasan cukai", "tax relief", "lhdn",
            "=ekasih", "endowment", "=efs", "bantuan bayi", "duit bayi", "baby bonus", "cash aid", "bantuan tunai"],
    "newborncare": ["tali pusat", "umbilical", "=cord", "pusat bayi", "mandi bayi", "bath baby", "baby bath", "bathing", "=bcg", "lepuh", "ruam bayi", "baby rash",
                    "newborn rash", "biang peluh", "heat rash", "kerak kepala", "cradle cap", "gumoh", "spit up", "spit-up", "sendawa", "burp", "celak", "oral thrush", "kulat mulut"],
    "newbornnormal": ["tahi mata", "mata bertahi", "mata berair", "sticky eye", "tear duct", "lidah terikat", "tali lidah", "tongue tie", "tongue-tie",
                      "tompok biru", "mongolian", "tanda lahir", "birthmark", "hernia", "pusat terjojol", "pusat bengkak", "belly button", "berat turun",
                      "weight loss", "cukup susu", "enough milk", "lampin basah", "wet nappies", "payudara bayi", "darah faraj", "tersedu", "=sedu",
                      "hiccup", "bersin", "sneez"],
    "safesleep": ["tidur selamat", "safe sleep", "=sids", "kematian mengejut", "cot death", "telentang", "back to sleep", "tidur sekatil",
                  "co-sleep", "cosleep", "bantal bayi", "baby pillow", "baby nest"],
    "bronch": ["bronkiolitis", "bronchiolitis", "=rsv", "nafas laju", "fast breathing", "berdehit", "wheez", "semput bayi"],
    "illness": ["=hfmd", "tangan kaki mulut", "hand foot", "cirit", "diarrhoea", "diarrhea", "=ors", "muntah anak", "batuk", "=cough", "selesema", "=cold", "hingus",
                "ubat batuk", "cough syrup", "denggi", "dengue", "nyamuk", "=aedes", "penyakit kanak", "childhood illness", "sakit perut anak"],
    "birthsigns": ["tanda bersalin", "signs of labour", "signs of labor", "nak bersalin", "=show", "lendir", "bila nak pergi hospital", "when to go to hospital",
                   "epidural", "entonox", "=gas", "pethidine", "ubat bius", "pain relief", "sakit bersalin", "proses bersalin", "stages of labour", "caesarean", "=czer", "pembedahan"],
    "hello": ["=hi", "=hello", "=hai", "=helo", "=hey", "salam", "assalamualaikum", "good morning", "selamat pagi"],
    "thanks": ["thank", "terima kasih", "=tq", "=tqvm", "=ty"],
}
BOT_ANS = {  # id: (page or "", English answer, Malay answer, English link text, Malay link text)
    "danger": ("", "If you have bleeding, leaking fluid, a bad headache or blurred vision, sudden swelling, severe tummy pain, fever, fits, or your baby is moving less than usual - go to the nearest clinic or hospital now, or call 999. I can't give medical advice.",
               "Jika anda mengalami pendarahan, air keluar dari faraj, sakit kepala teruk atau pandangan kabur, bengkak mengejut, sakit perut teruk, demam, sawan, atau bayi kurang bergerak - pergi segera ke klinik atau hospital terdekat, atau hubungi 999. Saya tidak boleh memberi nasihat perubatan.", "", ""),
    "week": ("index.html", "Enter your due date (or the first day of your last period - the first day of red bleeding, not spotting) on the home page and I'll show your week.",
             "Masukkan tarikh jangkaan bersalin (atau hari pertama haid terakhir - hari pertama darah merah mengalir, bukan tompok) di halaman utama untuk melihat minggu anda.",
             "Open the week calculator", "Buka kalkulator minggu"),
    "pantang": ("pantang.html", "The pantang planner gives you a dated timeline for Malay (44 days), Chinese (30) or Indian (40) traditions, safety tips, and what doctors say about common pantang rules (water, food, bathing, bertungku, jamu).",
                "Perancang pantang memberi jadual bertarikh untuk tradisi Melayu (44 hari), Cina (30) atau India (40), tip keselamatan, dan kata doktor tentang pantang larang biasa (minum air, makanan, mandi, bertungku, jamu).",
                "Open pantang planner", "Buka perancang pantang"),
    "cost": ("confinement-cost.html", "See published provider prices for confinement centres and home care. Enter your quotes to compare cost per day.",
             "Lihat harga yang diterbitkan oleh pusat berpantang dan penyedia penjagaan di rumah. Masukkan sebut harga untuk membandingkan kos sehari.",
             "Compare confinement costs", "Banding kos berpantang"),
    "bag": ("hospital-bag.html", "Pack by about 36 weeks. Our checklist covers documents, mum, baby and your partner, and saves your ticks on this phone.",
            "Siapkan sebelum lebih kurang 36 minggu. Senarai semak kami merangkumi dokumen, ibu, bayi dan pasangan, dan menyimpan tanda anda dalam telefon ini.",
            "Open hospital bag checklist", "Buka senarai semak beg hospital"),
    "leave": ("leave.html", "Mothers get 98 days of paid maternity leave and married fathers 7 days of paternity leave under the Employment Act. The calculator works out your dates.",
              "Ibu layak 98 hari cuti bersalin bergaji dan bapa yang berkahwin 7 hari cuti paterniti di bawah Akta Kerja. Kalkulator mengira tarikh anda.",
              "Open leave calculator", "Buka kalkulator cuti"),
    "prices": ("prices.html", "See typical prices for baby milk, diapers, groceries and pantang cooking in your state and district, and the cheapest shops, from the government's price survey. Tick what you buy to get a total.",
               "Lihat harga biasa susu bayi, lampin, barang dapur dan bahan masakan pantang di negeri dan daerah anda, serta kedai termurah, daripada tinjauan harga kerajaan. Tanda barang yang anda beli untuk dapat jumlahnya.",
               "See milk & diaper prices", "Lihat harga susu & lampin"),
    "nursery": ("nursery.html", "Find a taska (under 4) or tadika (4-6) near you on Google Maps, plus the questions to ask before you choose.",
                "Cari taska (bawah 4 tahun) atau tadika (4-6 tahun) berhampiran di Google Maps, serta soalan yang perlu ditanya sebelum memilih.",
                "Find taska & tadika", "Cari taska & tadika"),
    "breastfeed": ("breastmilk.html", "Breast milk is the best food for babies - the Ministry of Health recommends only breast milk for the first 6 months. For latching or supply worries, ask your clinic's or hospital's lactation nurse.",
                   "Susu ibu ialah makanan terbaik untuk bayi - Kementerian Kesihatan mengesyorkan susu ibu sahaja untuk 6 bulan pertama. Jika ada masalah penyusuan, tanya jururawat laktasi di klinik atau hospital.",
                   "Open the breastfeeding guide", "Buka panduan penyusuan"),
    "vaccine": ("vaccines.html", "Babies usually get their first vaccines (BCG and Hepatitis B) at birth. After that, follow the schedule in your baby's health book at your klinik kesihatan.",
                "Bayi biasanya menerima vaksin pertama (BCG dan Hepatitis B) semasa lahir. Selepas itu, ikut jadual dalam buku kesihatan bayi di klinik kesihatan.",
                "See your baby's vaccine dates", "Lihat tarikh vaksin bayi"),
    "birthreg": ("after-birth.html", "Register the birth with JPN - within 60 days in Peninsular Malaysia, 14 days in Sabah and Sarawak. Bring both parents' MyKad, your marriage certificate and the hospital's birth confirmation form.",
                 "Daftar kelahiran di JPN - dalam tempoh 60 hari di Semenanjung, 14 hari di Sabah dan Sarawak. Bawa MyKad kedua-dua ibu bapa, sijil nikah dan borang pengesahan kelahiran daripada hospital.",
                 "Open the after-birth checklist", "Buka senarai semak selepas bersalin"),
    "savings": ("after-birth.html#savings", "Bumiputera babies can have an ASB account from birth (RM10 to start), and ASM, SSPN and Tabung Haji also take babies. An EPF account can only be opened from age 14.",
                "Bayi Bumiputera boleh ada akaun ASB dari lahir (RM10 untuk mula), dan ASM, SSPN serta Tabung Haji juga menerima bayi. Akaun KWSP hanya boleh dibuka dari umur 14 tahun.",
                "See savings for your baby", "Lihat simpanan untuk bayi"),
    "feedback": ("feedback.html", "Thank you! Tell us what to fix or add - it takes a minute.",
                 "Terima kasih! Beritahu kami apa yang perlu dibaiki atau ditambah - hanya seminit.",
                 "Suggest an improvement", "Hantar cadangan"),
    "milkstore": ("breastmilk.html", "KKM says expressed milk keeps 4 hours at room temperature, 8 hours in an air-conditioned room, 3-5 days in the fridge, 2 weeks in the freezer of a 1-door fridge, 3 months in a 2-door fridge's freezer and 6 months in a deep freezer.",
                  "KKM: susu perahan tahan 4 jam pada suhu bilik, 8 jam dalam bilik berhawa dingin, 3-5 hari dalam peti sejuk, 2 minggu dalam bahagian sejuk beku peti sejuk 1 pintu, 3 bulan dalam peti sejuk 2 pintu dan 6 bulan dalam peti sejuk beku.",
                  "Breast milk storage guide", "Panduan simpan susu ibu"),
    "names": ("names.html", "Browse Malay, Chinese and Indian baby names with their meanings, and save your favourites.",
              "Lihat nama bayi Melayu, Cina dan India beserta maksud, dan simpan pilihan kegemaran anda.", "Browse baby names", "Lihat nama bayi"),
    "fertile": ("fertility.html", "Ovulation is usually about 14 days before your next period. The calculator shows your likely fertile days.",
                "Ovulasi biasanya lebih kurang 14 hari sebelum haid seterusnya. Kalkulator menunjukkan hari subur anda.", "Find your fertile days", "Cari hari subur anda"),
    "kicks": ("labour.html", "Count your baby's kicks or time your contractions. If movements slow down, or contractions come regularly and get stronger, call your hospital.",
              "Kira tendangan bayi atau masa kontraksi. Jika gerakan berkurang, atau kontraksi datang secara tetap dan semakin kuat, hubungi hospital.",
              "Open kick counter & contraction timer", "Buka pengira tendangan & kontraksi"),
    "essentials": ("newborn.html", "Our newborn checklist covers sleeping, feeding, bathing, diapers, clothes and going out.",
                   "Senarai semak bayi baru lahir merangkumi tidur, menyusu, mandi, lampin, pakaian dan keluar rumah.",
                   "Open newborn checklist", "Buka senarai barang bayi"),
    "delivery": ("delivery-cost.html", "See government delivery and ward charges and prices published by individual hospitals. Ask the hospital what its quote includes.",
                 "Lihat caj bersalin dan wad kerajaan serta harga yang diterbitkan oleh hospital. Semak dengan hospital tentang perkara yang termasuk dalam sebut harga.",
                 "Compare delivery costs", "Banding kos bersalin"),
    "ivf": ("ivf.html", "Not pregnant after a year of trying (or 6 months if you're 35 or older)? See a doctor together. The IVF guide explains IUI, IVF and ICSI, the steps, the chances, prices at government and private centres, and help from KWSP, LPPKN and tax relief.",
            "Belum hamil selepas setahun mencuba (atau 6 bulan jika berumur 35 tahun ke atas)? Jumpa doktor bersama-sama. Panduan IVF menerangkan IUI, IVF dan ICSI, langkah-langkahnya, peluang berjaya, harga di pusat kerajaan dan swasta, serta bantuan KWSP, LPPKN dan pelepasan cukai.",
            "Open the IVF guide", "Buka panduan IVF"),
    "planning": ("planning.html", "Planning a baby? KKM advises starting folic acid 3 months before pregnancy and a pre-pregnancy check at your klinik kesihatan. Most home pregnancy tests work from the day your period is due.",
                 "Merancang untuk hamil? KKM menasihatkan mula mengambil asid folik 3 bulan sebelum hamil dan pemeriksaan prakehamilan di klinik kesihatan. Kebanyakan ujian kehamilan di rumah boleh dibuat mulai hari haid dijangka.",
                 "Open the planning checklist", "Buka senarai persediaan"),
    "antenatal": ("antenatal.html", "Book your first visit as early as possible, ideally before 12 weeks. Your clinic will tell you when you need a glucose test. KKM offers free Tdap at 28–32 weeks.",
                  "Buat janji temu pertama seawal mungkin, sebaik-baiknya sebelum 12 minggu. Klinik akan memaklumkan bila anda perlu menjalani ujian glukosa. KKM menawarkan Tdap percuma pada 28–32 minggu.",
                  "See your check-up dates", "Lihat tarikh pemeriksaan anda"),
    "healthy": ("healthy-pregnancy.html", "Eat a variety, drink plain water, and avoid raw or undercooked food, unpasteurised milk and too much caffeine. We also cover fasting in Ramadan and airline rules for flying while pregnant.",
                "Makan pelbagai, minum air kosong, dan elakkan makanan mentah atau separa masak, susu tidak dipasteur dan kafein berlebihan. Kami juga menerangkan puasa Ramadan dan peraturan syarikat penerbangan untuk ibu hamil.",
                "Food, fasting & flying", "Makanan, puasa & terbang"),
    "budget": ("budget.html", "Add up delivery, confinement, diapers, milk, baby items and childcare for baby's first year - every number can be changed.",
               "Kira kos bersalin, berpantang, lampin, susu, barang bayi dan taska untuk tahun pertama bayi - setiap angka boleh diubah.",
               "Open the budget calculator", "Buka kalkulator anggaran belanja"),
    "feelings": ("feelings.html", "Feeling low after having a baby is common, and it can be treated. Try our private 10-question check, and talk to your klinik. If you're thinking of harming yourself, call 999 or Talian HEAL 15555 now.",
                 "Berasa sedih selepas bersalin adalah biasa, dan boleh dirawat. Cuba semakan peribadi 10 soalan kami, dan berbincang dengan klinik. Jika terfikir untuk mencederakan diri, hubungi 999 atau Talian HEAL 15555 sekarang.",
                 "Open the feelings check", "Buka semakan emosi"),
    "aqiqah": ("aqiqah.html", "Aqiqah and cukur jambul are sunnah on the 7th day (or the 14th or 21st). Enter baby's birth date to see the dates.",
               "Aqiqah dan cukur jambul sunat pada hari ketujuh (atau ke-14 atau ke-21). Masukkan tarikh lahir bayi untuk melihat tarikhnya.",
               "See aqiqah dates", "Lihat tarikh aqiqah"),
    "jaundice": ("newborn-care.html#jaundice", "Yellow skin in the first 24 hours, a baby who is very yellow, drowsy or not feeding well, or pale stools need a klinik straight away. Don't 'sun' your baby - KKM says it can harm them.",
                 "Kulit kuning dalam 24 jam pertama, bayi sangat kuning, lemah atau tidak mahu menyusu, atau najis pucat perlu ke klinik segera. Jangan 'jemur' bayi - KKM menyatakan ia boleh membahayakan.",
                 "Jaundice & G6PD guide", "Panduan kuning & G6PD"),
    "growth": ("growth.html", "Check your baby's weight and length on the WHO chart (0-2 years), see milestones by month and how much sleep babies need.",
               "Semak berat dan panjang bayi pada carta WHO (0-2 tahun), perkembangan mengikut bulan dan berapa banyak tidur yang bayi perlukan.",
               "Open baby's growth", "Buka tumbesaran bayi"),
    "speech": ("speech.html", "Most children say their first words around 12 months and use about 50 words by 2 years. Not trying to communicate by 12 months, fewer than about 50 words or no words put together by 2 years, or losing words at any age: see your klinik kesihatan. They can refer your child for speech therapy - ask about a hearing test too.",
               "Kebanyakan kanak-kanak menyebut perkataan pertama sekitar 12 bulan dan menggunakan kira-kira 50 perkataan pada umur 2 tahun. Tidak cuba berkomunikasi pada 12 bulan, kurang daripada kira-kira 50 perkataan atau belum menggabungkan perkataan pada 2 tahun, atau hilang perkataan pada bila-bila umur: pergi ke klinik kesihatan. Klinik boleh merujuk anak untuk terapi pertuturan - tanya juga tentang ujian pendengaran.",
               "Speech delay guide", "Panduan anak lambat bercakap (speech delay)"),
    "solids": ("solids.html", "KKM: start other food at 6 months and keep breastfeeding to 2 years. No salt, sugar, juice or honey before 1 year.",
               "KKM: mula beri makanan lain pada 6 bulan dan teruskan menyusu hingga 2 tahun. Tiada garam, gula, jus atau madu sebelum 1 tahun.",
               "Baby's first foods", "Pengenalan makanan pejal"),
    "feedgear": ("breastmilk.html#pump", "Philips Avent is a baby-feeding brand - bottles, teats, breast pumps and sterilisers (Pigeon, Medela and Spectra are others). KKM recommends only breast milk for the first 6 months; if you express milk or use bottles, wash and sterilise every part before use.",
                 "Philips Avent ialah jenama barang penyusuan bayi - botol, puting botol, pam susu dan pensteril (Pigeon, Medela dan Spectra juga). KKM mengesyorkan susu ibu sahaja untuk 6 bulan pertama; jika anda memerah susu atau menggunakan botol, cuci dan steril setiap bahagian sebelum digunakan.",
                 "Pumping & bottles guide", "Panduan pam & botol"),
    "babylog": ("baby-log.html", "Tap to log each feed (left, right or bottle), wet and dirty nappies, and sleep - you'll see the day's totals. It's saved only on your phone.",
                "Tekan untuk merekod setiap susuan (kiri, kanan atau botol), lampin basah dan kotor, serta tidur - anda akan nampak jumlah sehari. Disimpan dalam telefon anda sahaja.",
                "Open the baby log", "Buka rekod harian bayi"),
    "symptoms": ("pregnancy-body.html", "Most pregnancy aches are normal - our guide has self-care tips for 13 common symptoms and the signs that mean you should see your klinik. It also shows your healthy weight-gain range and what low HB means.",
                 "Kebanyakan ketidakselesaan semasa hamil adalah normal - panduan kami ada tip penjagaan diri untuk 13 simptom biasa dan tanda yang perlu ke klinik. Ia juga menunjukkan julat kenaikan berat sihat dan maksud HB rendah.",
                 "Is this normal?", "Normalkah ini?"),
    "recovery": ("recovery.html", "Bleeding after birth usually stops by 6-8 weeks. KKM: you can get pregnant again before your first period, so get family-planning advice within a month. Heavy bleeding, fever, calf pain or chest pain: go to hospital.",
                 "Darah nifas biasanya berhenti dalam 6-8 minggu. KKM: anda boleh hamil semula sebelum haid pertama, jadi dapatkan nasihat perancang keluarga dalam sebulan. Pendarahan banyak, demam, sakit betis atau sakit dada: pergi ke hospital.",
                 "Recovering after birth", "Pemulihan selepas bersalin"),
    "babyhealth": ("baby-health.html", "A baby under 3 months with a temperature of 38°C or more needs a klinik or hospital now. Our guide covers fever, colic, pale poo, nappy rash and teething - and never shake a baby.",
                   "Bayi bawah 3 bulan dengan suhu 38°C atau lebih perlu ke klinik atau hospital sekarang. Panduan kami merangkumi demam, kolik, najis pucat, ruam lampin dan tumbuh gigi - dan jangan sekali-kali menggoncang bayi.",
                   "When to see the klinik", "Bila perlu ke klinik"),
    "safety": ("safety.html", "JPJ lists all three thresholds for mandatory child restraints in private vehicles: under 12 years old, under 36 kg and under 136 cm. Never leave a child alone in a car.",
               "JPJ menyenaraikan ketiga-tiga syarat penggunaan kerusi keselamatan dalam kenderaan persendirian: bawah 12 tahun, bawah 36 kg dan bawah 136 cm. Jangan tinggalkan anak seorang diri dalam kereta.",
               "Child safety", "Keselamatan kanak-kanak"),
    "earlysigns": ("early-signs.html", "Most pregnancy tests work from the first day of a missed period, at any time of day. Sudden severe tummy pain or fainting in early pregnancy: go to hospital or call 999.",
                   "Kebanyakan ujian kehamilan boleh dibuat mulai hari pertama haid lewat, pada bila-bila masa. Sakit perut teruk yang mengejut atau pengsan pada awal kehamilan: pergi ke hospital atau hubungi 999.",
                   "Early signs & tests", "Tanda awal & ujian"),
    "aid": ("aid.html", "STR 2026 pays households earning RM5,000 or less up to RM2,200 a year, plus SARA credit. Parents can also claim tax relief (RM2,000 per child, breastfeeding equipment, taska fees, SSPN). Sarawak gives RM450 to new mums.",
            "STR 2026 dibayar kepada isi rumah berpendapatan RM5,000 ke bawah, sehingga RM2,200 setahun, serta kredit SARA. Ibu bapa juga boleh menuntut pelepasan cukai (RM2,000 seorang anak, peralatan penyusuan, yuran taska, SSPN). Sarawak memberi RM450 kepada ibu yang bersalin.",
            "Aid & tax relief", "Bantuan & pelepasan cukai"),
    "newborncare": ("newborn-care.html", "Keep the cord clean and dry. WHO recommends waiting at least 24 hours before the first bath. Ask your maternity team about your baby's care.",
                    "Pastikan tali pusat bersih dan kering. WHO mengesyorkan menunggu sekurang-kurangnya 24 jam sebelum memandikan bayi buat kali pertama. Tanya pasukan bersalin tentang penjagaan bayi anda.",
                    "Caring for your newborn", "Penjagaan bayi baru lahir"),
    "newbornnormal": ("newborn-care.html#normal", "Many newborn worries are normal: sticky eyes, blue-grey spots, a small belly-button bulge, swollen breasts, hiccups and sneezing. Our 'Is this normal?' tab explains each one, with drawings, and when to see a doctor.",
                      "Banyak kebimbangan tentang bayi baru lahir sebenarnya normal: mata bertahi, tompok biru-kelabu, pusat terjojol, payudara bengkak, tersedu dan bersin. Tab 'Normal atau tidak?' menerangkan setiap satu, dengan lukisan, dan bila perlu jumpa doktor.",
                      "Is this normal?", "Normal atau tidak?"),
    "safesleep": ("newborn-care.html#sleep", "Always put your baby on their back, feet at the bottom of the cot, in their own cot in your room for at least 6 months - no pillows, thick blankets or soft toys. Never fall asleep with your baby on a sofa.",
                  "Sentiasa tidurkan bayi telentang, kaki di hujung bawah katil, dalam katil sendiri di bilik anda sekurang-kurangnya 6 bulan - tiada bantal, selimut tebal atau patung. Jangan sekali-kali tertidur bersama bayi di atas sofa.",
                  "Safe sleep", "Tidur selamat"),
    "bronch": ("illnesses.html#bronch", "Bronchiolitis (usually RSV) starts like a cold, then a cough and faster breathing - worst on days 3 to 5. Go to hospital if breathing is hard, there are pauses, lips turn blue or grey, or your baby is floppy.",
               "Bronkiolitis (biasanya RSV) bermula seperti selesema, kemudian batuk dan nafas laju - paling teruk hari ke-3 hingga ke-5. Pergi ke hospital jika susah bernafas, ada jeda bernafas, bibir biru atau kelabu, atau bayi lembik.",
               "Bronchiolitis", "Bronkiolitis"),
    "illness": ("illnesses.html", "KKM: no cough or cold medicine for children under 2. For HFMD, diarrhoea or dengue, keep your child drinking. Dengue: paracetamol only, never ibuprofen or aspirin. Our page lists the signs that need a hospital.",
                "KKM: tiada ubat batuk atau selesema untuk kanak-kanak bawah 2 tahun. Untuk HFMD, cirit-birit atau denggi, pastikan anak terus minum. Denggi: paracetamol sahaja, jangan ibuprofen atau aspirin. Halaman kami menyenaraikan tanda yang perlu ke hospital.",
                "Childhood illnesses", "Penyakit kanak-kanak"),
    "birthsigns": ("birth.html", "Call your hospital when contractions are regular and every 5 minutes, or straight away if your waters break, you bleed or baby moves less.",
                   "Hubungi hospital apabila kontraksi tetap setiap 5 minit, atau segera jika air ketuban pecah, berdarah atau bayi kurang bergerak.",
                   "Signs of labour", "Tanda bersalin"),
    "hello": ("", "Hi! Ask me about your pregnancy week, pantang, confinement costs, maternity leave, milk prices or taska.",
              "Hai! Tanya saya tentang minggu kehamilan, pantang, kos berpantang, cuti bersalin, harga susu atau taska.", "", ""),
    "thanks": ("", "You're welcome! Take care.", "Sama-sama! Jaga diri.", "", ""),
}
BOT_UI = {  # quick answers shown inside Cari (8 Dec 2026: the separate "Tanya Ibu" chat helper was merged into search)
    "en": {"topics": "Popular topics", "note": "Not medical advice. Emergency: 999.",
           "weekAns": "At week {w}, your baby is about the size of {size}.", "weekLink": "Read week {w}",
           "myWeek": "From your saved due date, you are {w} weeks {d} days pregnant.",
           "chips": [["Which week am I?", "which week"], ["Pantang", "pantang"], ["Confinement cost", "confinement cost"],
                     ["IVF", "ivf"], ["Hospital bag", "hospital bag"], ["Maternity leave", "maternity leave"],
                     ["Milk & diaper prices", "milk price"], ["Taska & tadika", "taska"], ["Warning signs", "warning sign"]]},
    "ms": {"topics": "Topik popular", "note": "Bukan nasihat perubatan. Kecemasan: 999.",
           "weekAns": "Pada minggu ke-{w}, saiz bayi anda lebih kurang {size}.", "weekLink": "Baca minggu {w}",
           "myWeek": "Berdasarkan tarikh jangkaan yang disimpan, anda hamil {w} minggu {d} hari.",
           "chips": [["Minggu ke berapa?", "minggu ke berapa"], ["Pantang", "pantang"], ["Kos berpantang", "pusat berpantang"],
                     ["IVF", "ivf"], ["Beg hospital", "beg hospital"], ["Cuti bersalin", "cuti bersalin"],
                     ["Harga susu & lampin", "harga susu"], ["Taska & tadika", "taska"], ["Tanda bahaya", "tanda bahaya"]]},
}
for _lang in ("en", "ms"):
    _ui = dict(BOT_UI[_lang])
    _ui["intents"] = [{"id": i, "k": BOT_KW[i], "p": BOT_ANS[i][0],
                       "a": BOT_ANS[i][2 if _lang == "ms" else 1], "lt": BOT_ANS[i][4 if _lang == "ms" else 3]}
                      for i in BOT_KW]
    JS_STR[_lang]["bot"] = _ui

SEARCH_ICON = ('<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" '
               'stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg>')
GLOBE_ICON = ('<svg class="globe" viewBox="0 0 24 24" width="15" height="15" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" '
              'stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9c-2.5-2.6-3.8-5.6-3.8-9S9.5 5.6 12 3z"/></svg>')
THEME_ICONS = ('<svg class="ic-moon" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" '
               'stroke-linecap="round" stroke-linejoin="round"><path d="M20 14.5A8 8 0 0 1 9.5 4 8 8 0 1 0 20 14.5z"/></svg>'
               '<svg class="ic-sun" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" '
               'stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>')

# Browser-tab icon = the ibunga logo (B3 "Pelukan", owner picked 8 Dec 2026; files made by brand/make_logo.py).
# Real files, not a data: address, because Google search only shows a favicon it can fetch (48 px multiple).
ICON_LINKS = ('<link rel="icon" href="/assets/logo.svg" type="image/svg+xml">'
              '<link rel="icon" href="/assets/favicon-48.png" sizes="48x48" type="image/png">')


# ---------------------------------------------------------------- helpers

def ad(name, x):
    if config.ADSENSE_CLIENT:
        slot = config.AD_SLOTS.get(name)
        if not slot:
            return ""  # Auto ads decide placement
        return (f'<div class="ad"><span class="ad-label">{x("Advertisement", "Iklan")}</span>'
                f'<ins class="adsbygoogle" style="display:block" data-ad-client="{esc(config.ADSENSE_CLIENT)}" '
                f'data-ad-slot="{esc(slot)}" data-ad-format="auto" data-full-width-responsive="true"></ins>'
                f'<script>(adsbygoogle=window.adsbygoogle||[]).push({{}});</script></div>')
    if AD_PREVIEW:
        return f'<div class="ad ad-preview">{x("Advertisement space", "Ruang iklan")} ({name})</div>'
    return ""


# words that end in a dot but don't end a sentence - never break a tip line after these
_TIP_ABBR = {"e.g", "i.e", "dr", "no", "vs", "st", "sdn", "bhd", "p", "pp", "jln", "mr", "mrs", "approx", "etc",
             "cth", "dll", "dsb", "tel", "bil", "hj", "prof", "dato", "datuk"}


def tip_lines(h):
    """4 Dec 2026 (owner: 'split the info bubbles on other pages too'): put each sentence of an escaped tip on its own
    line. Breaks only after . ! ? followed by a space and a capital, digit, bracket or quote - and never after an
    abbreviation or a single letter. app.js tipLines() does the same for tips built in the browser."""
    def br(m):
        w = m.group(1).lower()
        return m.group(0) if (w in _TIP_ABBR or len(w) == 1) else m.group(1) + m.group(2) + "<br>"
    return re.sub(r'(\S+?)([.!?])\s+(?=[A-Z0-9(‘“]|&#x27;|&quot;)', br, h)


def tip(text, x, html_text=False):
    """Small ⓘ that shows extra details on hover (computers) or tap (phones) - keeps pages uncluttered."""
    body = text if html_text else tip_lines(esc(text))
    return (f'<span class="tip"><button type="button" class="tip-btn" aria-label="{x("More info", "Maklumat lanjut")}" aria-expanded="false">i</button>'
            f'<span class="tip-bubble" role="tooltip">{body}</span></span>')


def page_head(x, ico, cls, eyebrow, title, lead="", extra="", lead_id=""):
    """Modern page header: coloured icon tile, small section label, title, one-line intro."""
    lid = f' id="{lead_id}"' if lead_id else ""
    lead_html = f'<p class="lead"{lid}>{lead}</p>' if lead or lead_id else ""
    return (f'<header class="page-head {cls}"><span class="ph-ico" aria-hidden="true">{ico}</span>'
            f'<div class="ph-text"><p class="ph-eyebrow">{esc(eyebrow)}</p><h1>{title}{(" " + extra) if extra else ""}</h1>{lead_html}</div></header>')


def tabbar(x, group, items, hash_ok=False, prompt=""):
    """Big tappable tabs; only the chosen panel shows (less scrolling). Each item:
    (key, icon, label_en, label_ms, big_html, small_en, small_ms, count). count=True -> JS shows ticked/total
    for the checkboxes in that panel. app.js tabGroups() remembers the choice per group (tm_tab_<group>)."""
    btns = []
    for i, (k, ico, le, lm, big, se, sm, count) in enumerate(items):
        btns.append(
            f'<button type="button" class="dtab" role="tab" id="tb-{group}-{k}" aria-controls="tp-{group}-{k}" '
            f'aria-selected="{"true" if i == 0 else "false"}" data-tab="{k}"{" data-count" if count else ""}>'
            f'<span class="dt-lbl"><span aria-hidden="true">{ico}</span> {esc(x(le, lm))}</span>'
            + (f'<span class="dt-big">{big}</span>' if big else "")
            + (f'<span class="dt-small">{esc(x(se, sm))}</span>' if se else "") + "</button>")
    q = f'<p class="dtabs-q">{prompt}</p>' if prompt else ""
    return (f'{q}<div class="dtabs n{len(items)}" role="tablist" data-group="{group}"{" data-hash" if hash_ok else ""} '
            f'aria-label="{esc(prompt or x("Sections", "Bahagian"))}">{"".join(btns)}</div>')


def tabpanel(group, key, html):
    # the <!--tp ...--> markers let search_index() give every tab its own search result
    return (f'<!--tp {group} {key}--><div class="dpanel" role="tabpanel" id="tp-{group}-{key}" aria-labelledby="tb-{group}-{key}" '
            f'data-group="{group}" data-tab="{key}">{html}</div><!--/tp {group} {key}-->')


def pcard(x, kind, ico, name, loc, meta, price_html, body, state="", extra_cls="", sort=None):
    """Listing card like a directory: name, place, 'from' price; tap opens the details underneath."""
    sk = "".join(f' data-s-{k}="{esc(v)}"' for k, v in (sort or {}).items())
    return (f'<details class="pcard{(" " + extra_cls) if extra_cls else ""}" data-state="{esc(state)}"{sk}><summary>'
            f'<span class="pc-band" aria-hidden="true">{ico}</span>'
            f'<span class="pc-kind">{esc(kind)}</span><strong class="pc-name">{esc(name)}</strong>'
            f'<span class="pc-loc">📍 {esc(loc)}</span>'
            f'<span class="pc-foot"><span class="pc-meta">{meta}</span><span class="pc-price">{price_html}</span></span>'
            f'<span class="pc-more"><span class="pc-open">{x("View details", "Lihat butiran")}</span><span class="pc-close">{x("Hide details", "Tutup butiran")}</span></span>'
            f'</summary><div class="pc-body">{body}</div></details>')


def sort_select(x, target, options):
    """A 'Sort by' drop-down that reorders the cards inside #target by their data-s-<key>.
    options: [(value 'key:asc|desc', English, Malay)]; the first one is the default."""
    opts = "".join(f'<option value="{v}">{esc(x(en, ms))}</option>' for v, en, ms in options)
    return (f'<label class="sort-row card-sort"><span>⇅ {x("Sort by", "Susun ikut")}</span>'
            f'<select data-sort-for="{target}">{opts}</select></label>')


def state_chips(x, target, states):
    return (f'<div class="nm-origin state-chips" role="group" data-for="{target}" aria-label="{x("State", "Negeri")}">'
            f'<button type="button" class="chip-btn" data-state="" aria-pressed="true">{x("All states", "Semua negeri")}</button>'
            + "".join(f'<button type="button" class="chip-btn" data-state="{esc(s)}" aria-pressed="false">{esc(s)}</button>' for s in states)
            + "</div>")


def shop(key, q, x):
    url = config.AFFILIATE_LINKS.get(key) or config.SHOP_SEARCH_URL.format(q=quote_plus(q))
    return (f'<a class="shop" href="{esc(url)}" target="_blank" rel="sponsored nofollow noopener">'
            f'{x("Shop", "Beli")}<span aria-hidden="true"> ↗</span></a>')


def fit_link(x):
    """Small pill beside a car seat checklist item -> Child safety > Car seats (buying tips + which seat fits my car)."""
    return f'<a class="fit-link" href="safety.html#car">🚗 {x("Which seat fits my car?", "Kerusi mana muat kereta saya?")} →</a>'


def danger(x):
    items_en = ["Bleeding from the vagina", "Fluid leaking from the vagina",
                "A bad headache, blurred vision, or sudden swelling of the face or hands",
                "Severe tummy pain", "Fever", "Your baby moving less than usual", "Fits"]
    items_ms = ["Pendarahan dari faraj", "Air keluar dari faraj",
                "Sakit kepala teruk, pandangan kabur, atau bengkak mengejut pada muka atau tangan",
                "Sakit perut yang teruk", "Demam", "Bayi kurang bergerak daripada biasa", "Sawan"]
    lis = "".join(f"<li>{esc(i)}</li>" for i in (items_ms if x("", "x") else items_en))
    return (f'<aside class="box danger"><h2>{x("Go to a clinic or hospital straight away if you have:", "Pergi segera ke klinik atau hospital jika anda mengalami:")}</h2>'
            f'<ul>{lis}</ul><p><strong>{x("Emergency: call 999.", "Kecemasan: hubungi 999.")}</strong></p></aside>')


def contact_cta(x, what_en, what_ms):
    if not config.CONTACT_EMAIL:
        return ""
    return (f'<aside class="box cta"><p>{x(what_en, what_ms)}</p>'
            f'<a class="btn ghost" href="mailto:{esc(config.CONTACT_EMAIL)}">{x("Email us", "E-mel kami")}</a></aside>')


def write_page(lang, path, title, desc, body, data=None):
    x = tr(lang)
    depth = path.count("/")
    root = "../" * (depth + 1)
    lroot = "../" * depth
    other = "ms" if lang == "en" else "en"
    site = config.SITE_NAME
    full_title = f"{title} | {site}" if path != "index.html" else f"{site} - {title}"

    seo = ""
    if config.BASE_URL:
        def url(lg):
            u = f"{config.BASE_URL}/{lg}/{path}"
            return u[:-len("index.html")] if u.endswith("index.html") else u
        seo = (f'<link rel="canonical" href="{url(lang)}">'
               f'<link rel="alternate" hreflang="en" href="{url("en")}">'
               f'<link rel="alternate" hreflang="ms" href="{url("ms")}">'
               f'<link rel="alternate" hreflang="x-default" href="{url("en")}">'
               f'<meta property="og:url" content="{url(lang)}">'
               f'<meta property="og:image" content="{config.BASE_URL}/assets/share.png">'
               '<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
               f'<meta property="og:image:alt" content="{esc(site)} - {x("Pregnancy & pantang companion", "Teman hamil & berpantang")}">'
               f'<meta property="og:site_name" content="{esc(site)}">'
               '<meta name="twitter:card" content="summary_large_image">')
        # Machine-readable labels (schema.org JSON-LD, 8 Dec 2026): who runs the site, the site, this page and its
        # breadcrumb, so Google and AI search tools can tell what each page is. Breadcrumb items must be real pages
        # (no #fragments), so it is Home > page, or Home > Week by week > Week N.
        B = config.BASE_URL
        page_ld = {"@type": "WebPage", "@id": url(lang) + "#webpage", "url": url(lang), "name": title,
                   "description": desc, "inLanguage": lang, "isPartOf": {"@id": f"{B}/#website"}}
        if path != "index.html":
            crumbs = [(x("Home", "Utama"), f"{B}/{lang}/")]
            if path.startswith("weeks/") and path != "weeks/index.html":
                crumbs.append((x("Week by week", "Minggu demi minggu"), f"{B}/{lang}/weeks/"))
            crumbs.append((title, url(lang)))
            page_ld["breadcrumb"] = {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(crumbs)]}
        ld = {"@context": "https://schema.org", "@graph": [
            {"@type": "Organization", "@id": f"{B}/#org", "name": site, "url": f"{B}/", "logo": f"{B}/assets/icon-512.png",
             **({"sameAs": config.SOCIAL_URLS} if getattr(config, "SOCIAL_URLS", None) else {})},
            {"@type": "WebSite", "@id": f"{B}/#website", "name": site, "alternateName": "ibunga.my", "url": f"{B}/",
             "inLanguage": ["en", "ms"], "publisher": {"@id": f"{B}/#org"}},
            page_ld]}
        seo += ('<script type="application/ld+json">'
                + json.dumps(ld, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + "</script>")
    ads = ""
    if config.ADSENSE_CLIENT:
        ads = (f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client='
               f'{esc(config.ADSENSE_CLIENT)}" crossorigin="anonymous"></script>')

    # Menu: one button on the left that drops down the list of sections (built on <details>, works without JS).
    # Sections (Before pregnancy, Pregnant, ...) are collapsible: only their titles show until tapped;
    # the section holding the current page starts open.
    current = x("Menu", "Menu")
    top, sections = [], []
    forum_link = ""

    def add(html, act):
        if sections:
            sections[-1][2].append(html)
            sections[-1][3] = sections[-1][3] or act
        else:
            top.append(html)
    for href, en, ms, ico, cls in NAV:
        if href.startswith("#"):
            sections.append([ico, x(en, ms), [], False, href[1:]])
            continue
        active = href == path or (href == "weeks/index.html" and path.startswith("weeks/"))
        label = x(en, ms) if href != "prices.html" else x("Prices", "Harga barang keperluan")
        if active and href != "index.html":
            current = label
        cur = ' aria-current="page"' if active else ""
        if href == "forum.html":  # shown in the menu footer, above "Suggest an improvement"
            forum_link = (f'<a class="foot-link foot-forum" href="{lroot}forum.html"{cur}><span aria-hidden="true">💬</span>'
                          f'<span>{esc(label)}<small>{x("Questions answered by other mums", "Soalan dijawab oleh ibu-ibu lain")}</small></span></a>')
            continue
        if href == "prices.html":  # "Prices" opens its own list of product groups + a search box
            order = ["grocery", "baby", "pantang"]
            subs = "".join(
                f'<li><a href="{lroot}prices.html#list-{k}"><span class="mi-ico" aria-hidden="true">{ico_}</span>'
                f'{esc(x(en_, ms_))}</a></li>' for k, ico_, en_, ms_, _g in sorted(PRICE_LISTS, key=lambda l: order.index(l[0])))
            add(f"""<li><details class="menu-sub"{" open" if active else ""}>
  <summary class="mi {cls}"{cur}><span class="mi-ico" aria-hidden="true">{ico}</span>{esc(label)}<span class="chev" aria-hidden="true"></span></summary>
  <ul>
{subs}
    <li><form class="search-row" action="{lroot}prices.html" method="get" role="search">
      <input type="search" name="q" placeholder="{x("Search, e.g. onion", "Cari, cth. bawang")}" aria-label="{x("Search products", "Cari produk")}">
      <button type="submit" class="btn">{x("Search", "Cari")}</button></form></li>
  </ul></details></li>""", active)
            continue
        add(f'<li><a class="mi {cls}" href="{lroot}{href}"{cur}><span class="mi-ico" aria-hidden="true">{ico}</span>{esc(label)}</a></li>', active)
    items = top + [
        f'<li class="menu-sec"><details class="menu-grp" name="menu-grp"{" open" if act else ""}>'
        f'<summary class="menu-group mg-{gk}"><span class="mg-ico" aria-hidden="true">{gico}</span> {esc(title)}<span class="chev" aria-hidden="true"></span></summary>'
        f'<ul class="mg-list mg-{gk}">{"".join(its)}</ul></details></li>' for gico, title, its, act, gk in sections]
    fb_cur = ' aria-current="page"' if path == "feedback.html" else ""
    fb_link = (f'<a class="foot-link foot-fb" href="{lroot}feedback.html"{fb_cur}><span aria-hidden="true">✍️</span>'
               f'<span>{x("Suggest an improvement", "Hantar cadangan")}<small>{x("Tell us what to add or fix", "Beritahu kami apa perlu ditambah atau dibaiki")}</small></span></a>'
               if config.FEEDBACK_FORM_URL else "")
    extra = f'<li class="menu-foot">{forum_link}{fb_link}</li>' if (forum_link or fb_link) else ""
    menu = f"""<details class="menu">
      <summary class="menu-btn" aria-label="{x("Open menu", "Buka menu")}"><span class="burger" aria-hidden="true"><i></i><i></i><i></i></span><span class="menu-label">{esc(current)}</span></summary>
      <nav class="menu-panel" aria-label="{x("Main", "Utama")}"><ul>{"".join(items)}{extra}</ul></nav>
    </details>"""

    # stage colour, top band (breadcrumb + sources chip) and "Up next" card - owner picked U1-U5, 4 Dec 2026
    stage = STAGE_OF.get(path) or ("preg" if path.startswith("weeks/") else "")
    if stage and '<header class="page-head' in body:
        sen, sms, sico = STAGE_HEAD[stage]
        slabel = esc(x(sen, sms))
        def crumb(m):
            eb = m.group(1)
            tail = f' <span class="ph-sep" aria-hidden="true">›</span> {eb}' if eb and eb != slabel else ""
            return (f'<p class="ph-eyebrow ph-crumb"><a href="{lroot}index.html#stage-{stage}"><span aria-hidden="true">{sico}</span> {slabel}</a>{tail}</p>')
        body = re.sub(r'<p class="ph-eyebrow">(.*?)</p>', crumb, body, count=1)
    src_at = body.find('<p class="small muted src-line">')
    if src_at >= 0 and '<header class="page-head' in body and 'id="sources"' not in body:
        before = body[:src_at]
        in_tab = before.count('<div class="dpanel"') > before.count("<!--/tp ")
        in_fold = before.count("<details") > before.count("</details>")
        if not in_tab and not in_fold:
            body = body[:src_at] + '<p class="small muted src-line" id="sources">' + body[src_at + len('<p class="small muted src-line">'):]
            h_at = body.find('<header class="page-head')
            e_at = body.find("</div></header>", h_at)
            chip = f'<a class="ph-chip" href="#sources"><span aria-hidden="true">📚</span> {x("Sources at the bottom", "Sumber di bahagian bawah")}</a>'
            body = body[:e_at] + chip + body[e_at:]
    nxt = NEXT_PAGE.get(path)
    if nxt:
        n_en, n_ms, n_ico, n_cls = next((e, m, i, c) for h, e, m, i, c in NAV if h == nxt)
        d_en, d_ms = GUIDE_DESC.get(nxt, ("", ""))
        n_stage = STAGE_OF.get(nxt, "")
        body += (f'\n<a class="up-next {n_cls}{(" un-" + n_stage) if n_stage else ""}" href="{lroot}{nxt}">'
                 f'<span class="un-ico" aria-hidden="true">{n_ico}</span>'
                 f'<span class="un-text"><small>{x("Up next", "Seterusnya")}</small><b>{esc(x(n_en, n_ms))}</b>'
                 + (f'<span class="muted">{esc(x(d_en, d_ms))}</span>' if d_en else "")
                 + '</span><span class="un-arr" aria-hidden="true">→</span></a>')
    cur_home = ' aria-current="page"' if path == "index.html" else ""
    cur_week = ' aria-current="page"' if path.startswith("weeks/") else ""
    # 8 Dec 2026: the old "Ask" (chat helper) button is now the mums' forum; its quick answers live in Cari
    cur_forum = ' aria-current="page"' if path == "forum.html" else ""
    forum_bb = (f'  <a href="{lroot}forum.html"{cur_forum}><span aria-hidden="true">💬</span><span>Forum</span></a>' + "\n"
                if config.FORUM_SUPABASE_URL and config.FORUM_SUPABASE_KEY else "")
    bbar = f"""<nav class="bbar" aria-label="{x("Quick links", "Pautan pantas")}">
  <a href="{lroot}index.html"{cur_home}><span aria-hidden="true">🏠</span><span>{x("Home", "Utama")}</span></a>
  <a href="{lroot}weeks/index.html" id="bb-week"{cur_week}><span aria-hidden="true">📅</span><span>{x("My week", "Minggu saya")}</span></a>
  <a href="{lroot}index.html#hm-tools"><span aria-hidden="true">🧰</span><span>{x("Tools", "Alat")}</span></a>
{forum_bb}  <button type="button" id="bb-search"><span aria-hidden="true">🔍</span><span>{x("Search", "Cari")}</span></button>
</nav>"""

    tm = {"lang": lang, "root": root, "s": JS_STR[lang], "ver": VER,
          "wk": {n: wk.get(n, lang)["size"] for n in wk.W}}  # for the helper bot's week answers
    if data:
        tm.update(data)
    tm_json = json.dumps(tm, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    page = f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#c2416b">
<meta property="og:title" content="{esc(full_title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website">
{ICON_LINKS}
<link rel="manifest" href="{root}manifest.webmanifest">
<link rel="apple-touch-icon" href="{root}assets/apple-touch-icon.png">
<meta name="apple-mobile-web-app-title" content="{esc(site)}">
<script>try{{var t=JSON.parse(localStorage.getItem("tm_theme"));if(t==="dark"||t==="light")document.documentElement.setAttribute("data-theme",t)}}catch(e){{}}</script>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap">
<link rel="stylesheet" href="{root}assets/style.css?v={VER}">
{seo}{ads}
</head>
<body{f' class="stg-{stage}"' if stage else ""}>
<a class="skip" href="#main">{x("Skip to content", "Langkau ke kandungan")}</a>
<header class="top">
  <div class="wrap top-row">
    {menu}
    <a class="brand" href="{lroot}index.html"><img class="logo" src="{root}assets/logo.svg" alt="" width="30" height="30"><span>{esc(site)}</span></a>
    <button type="button" class="theme-btn srch-btn" id="srch-btn" aria-label="{x("Search this site", "Cari dalam laman ini")}" title="{x("Search this site", "Cari dalam laman ini")}">{SEARCH_ICON}<span class="srch-lbl" aria-hidden="true">{x("Search", "Cari")}</span></button>
    <button type="button" class="theme-btn" id="theme-btn" aria-label="{x("Switch light or dark mode", "Tukar mod cerah atau gelap")}">{THEME_ICONS}</button>
    <a class="lang" href="{root}{other}/{path}" hreflang="{other}" lang="{other}" title="{"Tukar ke Bahasa Melayu" if other == "ms" else "Switch to English"}">{GLOBE_ICON}<span>{"BM" if other == "ms" else "EN"}</span></a>
  </div>
</header>
<main id="main" class="wrap">
{body}
</main>
<footer class="foot"><div class="wrap">
  <p class="foot-links"><a href="{lroot}about.html">{x("About", "Tentang kami")}</a><a href="{lroot}privacy.html">{x("Privacy", "Privasi")}</a>{f'<a href="{lroot}feedback.html">{x("Suggest an improvement", "Hantar cadangan")}</a>' if config.FEEDBACK_FORM_URL else ""}{f'<button type="button" class="link-btn muted inst-link" data-install data-install-go hidden>📲 {x("Install the app", "Pasang aplikasi")}</button>' if config.INSTALL_BUTTON else ""}</p>
  <p class="small">{x("General information only - not medical advice.", "Maklumat umum sahaja - bukan nasihat perubatan.")}
  {tip(x("Always follow your doctor, nurse or midwife. Some shop links are affiliate links: we may earn a small commission at no extra cost to you. We never earn from infant formula.",
         "Sentiasa ikut nasihat doktor, jururawat atau bidan anda. Sesetengah pautan kedai ialah pautan afiliasi: kami mungkin mendapat komisen kecil tanpa kos tambahan kepada anda. Kami tidak pernah mendapat komisen daripada susu formula bayi."), x)}
  · © {TODAY.year} {esc(site)}</p>
</div></footer>
{bbar}
<script>window.TM={tm_json}</script>
<script src="{root}assets/app.js?v={VER}" defer></script>
</body>
</html>
"""
    dest = os.path.join(OUT, lang, *path.split("/"))
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    WRITTEN.append((lang, path))
    PAGE_META[(lang, path)] = (title, desc)


# Home page picture: baby clothes on a washing line with bunga raya. Drawn here (no licence issues),
# colours follow the light/dark theme.
HERO_SVG = """<svg class="hero-art" viewBox="0 0 640 200" role="img" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg">
  <rect width="640" height="200" rx="18" style="fill:var(--brand-soft)"/>
  <circle cx="566" cy="46" r="24" fill="#ffcf6e" opacity=".9"/>
  <path d="M0 158 Q120 122 240 150 T480 140 T640 148 V200 H0 Z" style="fill:var(--accent-soft)"/>
  <path d="M0 176 Q160 142 320 170 T640 164 V200 H0 Z" style="fill:var(--accent)" opacity=".22"/>
  <line x1="40" y1="50" x2="40" y2="168" style="stroke:var(--muted)" stroke-width="4" stroke-linecap="round"/>
  <line x1="600" y1="50" x2="600" y2="168" style="stroke:var(--muted)" stroke-width="4" stroke-linecap="round"/>
  <path d="M40 52 Q320 92 600 52" fill="none" style="stroke:var(--muted)" stroke-width="2"/>
  <g transform="translate(150 64)">
    <path d="M-14 0 Q0 10 14 0 L34 8 L44 26 L30 32 L24 24 L24 58 Q24 66 14 68 L6 70 L-6 70 L-14 68 Q-24 66 -24 58 L-24 24 L-30 32 L-44 26 L-34 8 Z" fill="#f7a8c4"/>
    <circle cx="-5" cy="63" r="2.2" fill="#fff"/><circle cx="5" cy="63" r="2.2" fill="#fff"/>
    <path d="M0 34 l-6 -6 a4 4 0 0 1 6 -5 a4 4 0 0 1 6 5 z" fill="#fff" opacity=".85"/>
    <rect x="-17" y="-5" width="6" height="12" rx="2" fill="#c98b5e"/><rect x="11" y="-5" width="6" height="12" rx="2" fill="#c98b5e"/>
  </g>
  <g transform="translate(232 70)">
    <path d="M0 0 H16 V30 Q16 38 24 40 L32 42 Q40 44 38 52 Q36 58 28 57 L8 54 Q0 52 0 44 Z" fill="#7fd1c3"/>
    <rect x="0" y="0" width="16" height="7" fill="#fff" opacity=".6"/><rect x="5" y="-5" width="6" height="11" rx="2" fill="#c98b5e"/>
  </g>
  <g transform="translate(262 71) rotate(6)">
    <path d="M0 0 H16 V30 Q16 38 24 40 L32 42 Q40 44 38 52 Q36 58 28 57 L8 54 Q0 52 0 44 Z" fill="#7fd1c3"/>
    <rect x="0" y="0" width="16" height="7" fill="#fff" opacity=".6"/><rect x="5" y="-5" width="6" height="11" rx="2" fill="#c98b5e"/>
  </g>
  <g transform="translate(345 70)">
    <path d="M-26 44 Q-26 8 0 6 Q26 8 26 44 Z" fill="#ffd36e"/>
    <rect x="-28" y="40" width="56" height="11" rx="5" fill="#f4b942"/>
    <circle cx="0" cy="5" r="7" fill="#fff3c4"/>
    <rect x="-3" y="-4" width="6" height="10" rx="2" fill="#c98b5e"/>
  </g>
  <g transform="translate(418 68)">
    <rect x="0" y="4" width="20" height="34" rx="10" fill="#c7b6f2"/><rect x="14" y="14" width="11" height="14" rx="5.5" fill="#c7b6f2"/>
    <rect x="0" y="4" width="20" height="7" rx="3" fill="#fff" opacity=".55"/><rect x="7" y="-4" width="6" height="11" rx="2" fill="#c98b5e"/>
  </g>
  <g transform="translate(448 67)">
    <rect x="0" y="4" width="20" height="34" rx="10" fill="#c7b6f2"/><rect x="-5" y="14" width="11" height="14" rx="5.5" fill="#c7b6f2"/>
    <rect x="0" y="4" width="20" height="7" rx="3" fill="#fff" opacity=".55"/><rect x="7" y="-4" width="6" height="11" rx="2" fill="#c98b5e"/>
  </g>
  <g transform="translate(522 60)">
    <path d="M0 4 Q-24 6 -24 32 Q-24 58 0 58 Q24 58 24 32 Q24 6 0 4 Z" fill="#9cc8f2"/>
    <path d="M0 40 l-8 -8 a5.5 5.5 0 0 1 8 -7 a5.5 5.5 0 0 1 8 7 z" fill="#fff" opacity=".9"/>
    <rect x="-3" y="-4" width="6" height="11" rx="2" fill="#c98b5e"/>
  </g>
  <g transform="translate(86 150)">
    <ellipse cx="0" cy="-18" rx="14" ry="20" fill="#e2445c"/>
    <ellipse cx="0" cy="-18" rx="14" ry="20" fill="#e2445c" transform="rotate(72)"/>
    <ellipse cx="0" cy="-18" rx="14" ry="20" fill="#e2445c" transform="rotate(144)"/>
    <ellipse cx="0" cy="-18" rx="14" ry="20" fill="#e2445c" transform="rotate(216)"/>
    <ellipse cx="0" cy="-18" rx="14" ry="20" fill="#e2445c" transform="rotate(288)"/>
    <circle r="6" fill="#b0213a"/>
    <path d="M0 0 L12 -26" stroke="#ffd36e" stroke-width="3" stroke-linecap="round"/>
    <circle cx="12" cy="-27" r="3" fill="#ffd36e"/><circle cx="16" cy="-23" r="2.4" fill="#ffd36e"/><circle cx="8" cy="-30" r="2.4" fill="#ffd36e"/>
    <ellipse cx="-30" cy="18" rx="16" ry="7" fill="#4caf7d" transform="rotate(-25 -30 18)"/>
  </g>
  <g transform="translate(600 172) scale(.65)">
    <ellipse cx="0" cy="-18" rx="14" ry="20" fill="#f06b80"/>
    <ellipse cx="0" cy="-18" rx="14" ry="20" fill="#f06b80" transform="rotate(72)"/>
    <ellipse cx="0" cy="-18" rx="14" ry="20" fill="#f06b80" transform="rotate(144)"/>
    <ellipse cx="0" cy="-18" rx="14" ry="20" fill="#f06b80" transform="rotate(216)"/>
    <ellipse cx="0" cy="-18" rx="14" ry="20" fill="#f06b80" transform="rotate(288)"/>
    <circle r="6" fill="#b0213a"/>
  </g>
  <path d="M300 30 l-7 -7 a5 5 0 0 1 7 -6 a5 5 0 0 1 7 6 z" style="fill:var(--brand)" opacity=".45"/>
  <path d="M478 22 l-5 -5 a3.6 3.6 0 0 1 5 -4.3 a3.6 3.6 0 0 1 5 4.3 z" style="fill:var(--brand)" opacity=".4"/>
  <path d="M96 34 l-5 -5 a3.6 3.6 0 0 1 5 -4.3 a3.6 3.6 0 0 1 5 4.3 z" style="fill:var(--brand)" opacity=".35"/>
</svg>"""


# ---------------------------------------------------------------- pages

def p_fertility(lang):
    x = tr(lang)
    body = f"""
{page_head(x, "🌸", "t-fert", x("Trying for a baby", "Merancang kehamilan"), x("Fertile days calculator", "Kalkulator hari subur"),
           x("Find the days you're most likely to conceive.", "Cari hari peluang hamil paling tinggi."), extra=tip(x("Ovulation usually happens about 14 days before your next period. Your fertile window is the 5 days before ovulation and the day after. Cycles vary - this is an estimate, not contraception.",
                                                                                                                  "Ovulasi biasanya berlaku lebih kurang 14 hari sebelum haid seterusnya. Tempoh subur ialah 5 hari sebelum ovulasi dan sehari selepasnya. Kitaran berbeza - ini anggaran, bukan kaedah perancang keluarga."), x))}
<section class="card" id="fert-tool">
  <div class="q-fields fert-fields">
    <label class="field">{x("When did your last period start?", "Bila hari pertama haid terakhir anda?")}<input type="date" id="fert-lmp"></label>
    <label class="field">{x("How long is your cycle? (days)", "Berapa hari kitaran haid anda?")}<input type="number" id="fert-cycle" min="21" max="40" value="28" inputmode="numeric"></label>
  </div>
  <p class="hint cyc-hint">{x("Cycle length = the number of days from the first day of one period to the first day of the next (28 days on average).", "Panjang kitaran = bilangan hari dari hari pertama satu haid hingga hari pertama haid berikutnya (purata 28 hari).")}</p>
  {lmp_hint(x)}
  <div id="fert-result" aria-live="polite"></div>
</section>
{lmp_explainer(x)}
<details class="acc"><summary>{x("Your cycle in 4 phases", "Kitaran haid anda dalam 4 fasa")}</summary>
  <div class="cyc-bar" aria-hidden="true"><span class="cb-mens" style="flex:5"></span><span class="cb-foll" style="flex:6"></span><span class="cb-ovu" style="flex:5"></span><span class="cb-lut" style="flex:12"></span></div>
  <p class="small muted">{x("Example: a 28-day cycle. Count from day 1 of one period to the day before the next. 21 to 35 days is normal.", "Contoh: kitaran 28 hari. Kira dari hari pertama satu haid hingga sehari sebelum haid berikutnya. 21 hingga 35 hari adalah normal.")}</p>
  <ol class="cyc-phases">
    <li><span class="fg-dot fg-red" aria-hidden="true"></span><span><strong>{x("Period (day 1 to about 5)", "Haid (hari 1 hingga lebih kurang 5)")}</strong><br>{x("The womb lining comes away as your period.", "Lapisan dinding rahim tertanggal dan keluar sebagai haid.")}</span></li>
    <li><span class="fg-dot fg-foll" aria-hidden="true"></span><span><strong>{x("Follicular phase (day 1 to about 12)", "Fasa folikel (hari 1 hingga lebih kurang 12)")}</strong><br>{x("An egg grows inside the ovary, and rising oestrogen thickens the womb lining again.", "Sebiji telur membesar di dalam ovari, dan paras estrogen yang meningkat menebalkan semula lapisan dinding rahim.")}</span></li>
    <li><span class="fg-dot fg-ovu" aria-hidden="true"></span><span><strong>{x("Ovulation (about day 12 to 16)", "Ovulasi (lebih kurang hari 12 hingga 16)")}</strong><br>{x("The ovary releases the egg. Discharge becomes thin, clear and stretchy, like raw egg white. Sperm can live up to 7 days inside you, so the days just before ovulation are the most fertile.",
                                                                                                                                                                          "Ovari melepaskan telur. Keputihan menjadi cair, jernih dan likat seperti putih telur mentah. Sperma boleh hidup sehingga 7 hari dalam badan, jadi hari-hari sebelum ovulasi ialah waktu paling subur.")}</span></li>
    <li><span class="fg-dot fg-lut" aria-hidden="true"></span><span><strong>{x("Luteal phase (about day 16 to 28)", "Fasa luteal (lebih kurang hari 16 hingga 28)")}</strong><br>{x("Progesterone gets the womb ready for a pregnancy. If no egg is fertilised, hormone levels fall and your next period starts - about 10 to 16 days after ovulation.",
                                                                                                                                                                      "Progesteron menyediakan rahim untuk kehamilan. Jika tiada telur disenyawakan, paras hormon menurun dan haid seterusnya bermula - lebih kurang 10 hingga 16 hari selepas ovulasi.")}</span></li>
  </ol>
</details>
<details class="acc"><summary>{x("When to see a doctor about your periods", "Bila perlu jumpa doktor tentang haid")}</summary><ul>
<li>{x("You need to change your pad every 1 to 2 hours, or pass clots bigger than about 2.5 cm", "Perlu tukar tuala wanita setiap 1 hingga 2 jam, atau keluar ketulan darah lebih besar daripada lebih kurang 2.5 cm")}</li>
<li>{x("Your period lasts more than 7 days", "Haid berlarutan lebih 7 hari")}</li>
<li>{x("You bleed between periods or after sex", "Berdarah di antara waktu haid atau selepas bersama")}</li>
<li>{x("You have severe period pain", "Sakit haid yang teruk")}</li>
<li>{x("You often feel tired or short of breath during your periods", "Kerap rasa letih atau sesak nafas semasa haid")}</li></ul></details>
{ad("in_content", x)}
<details class="acc"><summary>{x("Tips when trying to conceive", "Tip ketika merancang kehamilan")}</summary><ul>
<li>{x("Start folic acid before you conceive - ask your pharmacist or klinik kesihatan.", "Mulakan asid folik sebelum hamil - tanya ahli farmasi atau klinik kesihatan.")}</li>
<li>{x("Track a few cycles: if yours vary a lot, the dates here will too.", "Catat beberapa kitaran: jika kitaran anda banyak berubah, tarikh di sini juga berubah.")}</li>
<li>{x("See a doctor if you haven't conceived after a year of trying (or 6 months if you're 35 or older).", "Jumpa doktor jika belum hamil selepas setahun mencuba (atau 6 bulan jika berumur 35 tahun ke atas).")}</li>
</ul></details>
{fertility_myths(x)}
{src_line(x, [("NHS: periods", "https://www.nhs.uk/conditions/periods/"), ("NHS: fertility in the menstrual cycle", "https://www.nhs.uk/conditions/periods/fertility-in-the-menstrual-cycle/"),
              ("NHS: heavy periods", "https://www.nhs.uk/conditions/heavy-periods/"), ("UHCW NHS fertility booklet", "https://www.uhcw.nhs.uk/clientfiles/files/IVF/patient%20info%20booklet%20(GEN-PI-000014V6).pdf"),
              (x("NHS: trying to get pregnant", "NHS: cuba untuk hamil"), t4.NHS_TTC), (x("NHS: infertility", "NHS: masalah kesuburan"), t4.NHS_INFERTILITY)])}
"""
    write_page(lang, "fertility.html", x("Fertile days & ovulation calculator", "Kalkulator hari subur & ovulasi"),
               x("Free fertile days and ovulation calculator: find your most fertile days, likely ovulation and next period.",
                 "Kalkulator hari subur dan ovulasi percuma: cari hari paling subur, tarikh ovulasi dan haid seterusnya."), body)


def p_names(lang):
    x = tr(lang)
    data = [[n, g, (mm if lang == "ms" else me), o] for n, g, me, mm, o in extra.NAMES]
    body = f"""
{page_head(x, "✨", "t-names", x("Pregnant", "Sedang hamil"), x("Baby names", "Nama bayi"),
           x("Names from Malaysia's many communities - Malay, Chinese, Indian, Punjabi, Sabah and Sarawak peoples, Orang Asli, Siamese and Kristang - plus English, Japanese and Korean, with their meanings.", "Nama daripada pelbagai kaum di Malaysia - Melayu, Cina, India, Punjabi, kaum Sabah dan Sarawak, Orang Asli, Siam dan Kristang - serta Inggeris, Jepun dan Korea, beserta maksudnya."), extra=tip(x("Meanings are common interpretations - many names have more than one.<br>"
                    "<strong>Chinese, Japanese, Korean:</strong> the meaning depends on the characters you choose.<br>"
                    "<strong>Sabah, Sarawak, Orang Asli:</strong> words with lovely meanings - the language is shown after each one.<br>"
                    "<strong>Many meanings checked in:</strong> Behind the Name and dictionaries of Sabah, Sarawak and Orang Asli languages.<br>"
                    "Check with family, a trusted source or your religious teacher before deciding.",
                    "Maksud ialah tafsiran biasa - banyak nama mempunyai lebih daripada satu maksud.<br>"
                    "<strong>Cina, Jepun, Korea:</strong> maksudnya bergantung pada aksara yang dipilih.<br>"
                    "<strong>Sabah, Sarawak, Orang Asli:</strong> perkataan yang bermaksud indah - bahasanya ditunjukkan selepas setiap maksud.<br>"
                    "<strong>Banyak maksud disemak dalam:</strong> Behind the Name dan kamus bahasa Sabah, Sarawak dan Orang Asli.<br>"
                    "Semak dengan keluarga, sumber dipercayai atau guru agama anda sebelum memutuskan."), x, html_text=True))}
<section class="card" id="names-tool">
  <div class="search-row"><input type="search" id="nm-q" placeholder="{x("Search a name or meaning, e.g. light", "Cari nama atau maksud, cth. cahaya")}" aria-label="{x("Search names", "Cari nama")}"></div>
  <div class="chips nm-origin" role="group" aria-label="{x("Origin", "Asal")}">
    <button type="button" class="chip-btn" data-o="all" aria-pressed="true">{x("All", "Semua")}</button>
    <button type="button" class="chip-btn" data-o="malay" aria-pressed="false">🌙 {x("Malay & Islamic", "Melayu & Islam")}</button>
    <button type="button" class="chip-btn" data-o="chinese" aria-pressed="false">🏮 {x("Chinese", "Cina")}</button>
    <button type="button" class="chip-btn" data-o="indian" aria-pressed="false">🪔 {x("Indian", "India")}</button>
    <button type="button" class="chip-btn" data-o="punjabi" aria-pressed="false">☬ {x("Punjabi & Sikh", "Punjabi & Sikh")}</button>
    <button type="button" class="chip-btn" data-o="borneo" aria-pressed="false">🦜 {x("Sabah & Sarawak", "Sabah & Sarawak")}</button>
    <button type="button" class="chip-btn" data-o="orangasli" aria-pressed="false">🌿 {x("Orang Asli", "Orang Asli")}</button>
    <button type="button" class="chip-btn" data-o="siam" aria-pressed="false">🐘 {x("Siamese", "Siam")}</button>
    <button type="button" class="chip-btn" data-o="kristang" aria-pressed="false">⛵ {x("Kristang (Portuguese-Eurasian)", "Kristang (Serani)")}</button>
    <button type="button" class="chip-btn" data-o="english" aria-pressed="false">📖 {x("English & biblical", "Inggeris & Alkitab")}</button>
    <button type="button" class="chip-btn" data-o="japanese" aria-pressed="false">🌸 {x("Japanese", "Jepun")}</button>
    <button type="button" class="chip-btn" data-o="korean" aria-pressed="false">🎎 {x("Korean", "Korea")}</button>
  </div>
  <div class="seg nm-seg">
    <button type="button" data-f="all" aria-pressed="true">{x("All", "Semua")}</button>
    <button type="button" data-f="m" aria-pressed="false">{x("Boys", "Lelaki")}</button>
    <button type="button" data-f="f" aria-pressed="false">{x("Girls", "Perempuan")}</button>
    <button type="button" data-f="fav" aria-pressed="false">♥ {x("Saved", "Disimpan")}</button>
  </div>
  <div class="az-bar" id="nm-az" role="group" aria-label="{x("First letter", "Huruf pertama")}">
    <button type="button" data-l="all" aria-pressed="true">{x("A-Z", "A-Z")}</button>{"".join(f'<button type="button" data-l="{l}" aria-pressed="false">{l}</button>' for l in sorted({n[0][0].upper() for n in extra.NAMES}))}
  </div>
  <p class="hint" id="nm-count" aria-live="polite"></p>
  <ul class="nm-list" id="nm-list"></ul>
</section>
{ad("bottom", x)}
"""
    write_page(lang, "names.html", x("Baby names with meanings from every Malaysian community", "Nama bayi beserta maksud daripada pelbagai kaum di Malaysia"),
               x("Browse Malay, Islamic, Chinese, Indian (Tamil, Telugu, Malayalam), Punjabi, Iban, Kadazan-Dusun, Bidayuh, Melanau, Kenyah, Kelabit, Bajau, Murut, Rungus, Orang Asli, Siamese, Kristang, English, Japanese and Korean baby names with their meanings, and save your favourites.",
                 "Senarai nama bayi lelaki dan perempuan Melayu, Islam, Cina, India (Tamil, Telugu, Malayalam), Punjabi, Iban, Kadazan-Dusun, Bidayuh, Melanau, Kenyah, Kelabit, Bajau, Murut, Rungus, Orang Asli, Siam, Kristang, Inggeris, Jepun dan Korea beserta maksud - simpan nama kegemaran anda."), body, {"names": data})


def p_labour(lang):
    x = tr(lang)
    body = f"""
{page_head(x, "⏱️", "t-labour", x("Third trimester", "Trimester ketiga"), x("Kick counter & contraction timer", "Pengira tendangan & masa kontraksi"),
           x("Simple tools for the last weeks. Saved only on this phone.", "Alat mudah untuk minggu-minggu terakhir. Disimpan dalam telefon ini sahaja."))}
{tabbar(x, "lb", [("kick", "👣", "Kick counter", "Pengira tendangan", x("Count 10 moves", "Kira 10 gerakan"), "from about 28 weeks", "dari lebih kurang 28 minggu", False),
                    ("con", "⏱️", "Contractions", "Kontraksi", x("How far apart?", "Berapa jarak?"), "time each one", "kira setiap satu", False)],
                prompt=x("Which tool?", "Alat yang mana?"))}
<div class="lb-grid">
<div class="dpanel" role="tabpanel" id="tp-lb-kick" aria-labelledby="tb-lb-kick" data-group="lb" data-tab="kick">
<section class="card" id="kick-tool">
  <h2><span aria-hidden="true">👣</span> {x("Kick counter", "Pengira tendangan")} {tip(x("From about 28 weeks, get to know your baby's usual pattern. Pick a time when baby is usually active and count movements. If movements slow down or change, go to your clinic or hospital the same day - don't wait.",
                                                                                     "Dari lebih kurang 28 minggu, kenali corak biasa bayi. Pilih waktu bayi biasanya aktif dan kira gerakan. Jika gerakan berkurang atau berubah, pergi ke klinik atau hospital pada hari yang sama - jangan tunggu."), x)}</h2>
  <button type="button" class="kick-btn" id="kick-btn"><span id="kick-count">0</span><small>{x("tap for each movement", "tekan setiap gerakan")}</small></button>
  <p class="hint center" id="kick-time"></p>
  <p class="center"><button type="button" class="link-btn muted" id="kick-reset" data-confirm="{x("Start counting again? Your count so far will be cleared.", "Mula mengira semula? Kiraan setakat ini akan dipadam.")}" data-yes="{x("Start again", "Mula semula")}">{x("Start again", "Mula semula")}</button></p>
</section>
</div>
<div class="dpanel" role="tabpanel" id="tp-lb-con" aria-labelledby="tb-lb-con" data-group="lb" data-tab="con">
<section class="card" id="con-tool">
  <h2><span aria-hidden="true">⏱️</span> {x("Contraction timer", "Pemasa kontraksi")} {tip(x("Time from the start of one contraction to the start of the next. Contractions that come regularly, get stronger and closer together may mean labour is starting - call your hospital for advice. Go straight away if your waters break, you bleed, or baby moves less.",
                                                                                        "Kira dari permulaan satu kontraksi ke permulaan kontraksi seterusnya. Kontraksi yang datang secara tetap, semakin kuat dan rapat mungkin tanda bersalin bermula - hubungi hospital untuk nasihat. Pergi segera jika air ketuban pecah, berdarah, atau bayi kurang bergerak."), x)}</h2>
  <button type="button" class="btn con-btn" id="con-btn">{x("Start contraction", "Mula kontraksi")}</button>
  <p class="hint" id="con-sum"></p>
  <ol class="con-log" id="con-log"></ol>
  <p><button type="button" class="link-btn muted" id="con-reset" data-confirm="{x("Clear all your contraction times?", "Padam semua masa kontraksi anda?")}" data-yes="{x("Clear", "Padam")}">{x("Clear", "Padam")}</button></p>
</section>
</div>
</div>
<p class="tool-links"><a class="btn ghost" href="birth.html">👣 {x("Signs of labour & when to go to hospital", "Tanda bersalin & bila ke hospital")} →</a></p>
{danger(x)}
{ad("in_content", x)}
"""
    write_page(lang, "labour.html", x("Kick counter & contraction timer", "Pengira tendangan & pemasa kontraksi"),
               x("Free baby kick counter and contraction timer for the last weeks of pregnancy.", "Pengira tendangan bayi dan pemasa kontraksi percuma untuk minggu-minggu akhir kehamilan."), body)


def p_vaccines(lang):
    x = tr(lang)
    vax = [[m, x(ve, vm), x(ne, nm), region[0] if region else ""] for m, ve, vm, ne, nm, *region in extra.VACCINES]
    # Visible age-by-age schedule from the same KKM list, so it shows before a birth date is typed (and to search engines).
    sched = {}
    for m, ve, vm, ne, nm, *region in extra.VACCINES:
        sched.setdefault(m, []).append((x(ve, vm).replace(" (Sabah only)", "").replace(" (Sabah sahaja)", ""), region[0] if region else ""))
    reg_tag = {"sabah": x("Sabah only", "Sabah sahaja"), "sarawak": x("Sarawak only", "Sarawak sahaja")}
    sched_rows = "".join(
        f'<tr><th scope="row">{x("At birth", "Semasa lahir") if m == 0 else x(f"{m} months", f"{m} bulan")}</th><td>'
        + "<br>".join(esc(n) + (f' <span class="badge">{reg_tag[r]}</span>' if r else "") for n, r in sched[m]) + "</td></tr>"
        for m in sorted(sched))
    body = f"""
{page_head(x, "💉", "t-vax", x("New mum", "Ibu baharu"), x("Vaccination dates", "Jadual imunisasi"),
           x("Your baby's free KKM vaccines, with dates.", "Vaksin percuma KKM untuk bayi anda, beserta tarikh."), extra=tip(x("Based on KKM's National Immunisation Programme. Ages can differ by state and clinic, so always follow your baby's health record book and your klinik kesihatan. Vaccines in the programme are free at government clinics.",
                                                                                                                                  "Berdasarkan Program Imunisasi Kebangsaan KKM. Umur boleh berbeza mengikut negeri dan klinik, jadi sentiasa ikut buku rekod kesihatan bayi dan klinik kesihatan anda. Vaksin dalam program ini percuma di klinik kerajaan."), x))}
<section class="card" id="vax-tool">
  <div class="due-row"><label class="field grow">{x("When was your baby born?", "Bila bayi anda lahir?")}<small class="field-hint">{x("Each vaccine date is counted from your baby's birth date.", "Tarikh setiap vaksin dikira dari tarikh lahir bayi.")}</small><input type="date" id="vax-birth"></label></div>
  <label class="field">{x("Where will your child get their vaccines?", "Di mana anak anda akan menerima vaksin?")}
    <select id="vax-region"><option value="">{x("Malaysia outside Sabah and Sarawak", "Malaysia selain Sabah dan Sarawak")}</option><option value="sabah">Sabah</option><option value="sarawak">Sarawak</option></select>
  </label>
  <div id="vax-result" aria-live="polite"></div>
  <p class="hint">{x("Tick each vaccine when it's done - saved on this phone.", "Tandakan setiap vaksin yang sudah diambil - disimpan dalam telefon ini.")}</p>
  <p class="hint">📘 {x("Ages can differ a little by state and klinik - always follow the dates in your baby's health record book.", "Umur boleh berbeza sedikit mengikut negeri dan klinik - sentiasa ikut tarikh dalam buku rekod kesihatan bayi.")}
  <a href="klinik.html#record-book">{x("About the record book & check-up schedule", "Tentang buku rekod & jadual pemeriksaan")} →</a></p>
</section>
<section class="card" id="vax-schedule">
  <h2>{x("KKM vaccine schedule by age", "Jadual imunisasi KKM mengikut umur")}</h2>
  <div class="table-wrap"><table class="vax-sched"><thead><tr><th>{x("Age", "Umur")}</th><th>{x("Vaccines", "Vaksin")}</th></tr></thead><tbody>{sched_rows}</tbody></table></div>
  <p class="hint">{x("Missed a vaccine? Go to your klinik kesihatan - they will catch your baby up.", "Terlepas vaksin? Pergi ke klinik kesihatan - mereka akan menyusun semula jadual.")}</p>
</section>
{ad("in_content", x)}
<details class="acc"><summary>{x("After a vaccine", "Selepas vaksin")}</summary><ul>
<li>{x("A little fever, fussiness or a sore spot is common for a day or two.", "Demam sedikit, meragam atau bengkak di tempat suntikan adalah biasa selama sehari dua.")}</li>
<li>{x("Get medical help straight away for a high fever, fits, a floppy or unusually sleepy baby, or trouble breathing.", "Dapatkan rawatan segera jika demam tinggi, sawan, bayi lembik atau terlalu mengantuk, atau sukar bernafas.")}</li>
<li>{x("Missed a date? Go to your klinik kesihatan - they will catch your baby up.", "Terlepas tarikh? Pergi ke klinik kesihatan - mereka akan menyusun semula jadual.")}</li>
</ul></details>{vaccine_myths(x)}
{src_line(x, [(x("KKM national immunisation schedule", "Jadual Imunisasi Kebangsaan KKM"),
              "https://www.moh.gov.my/images/04-penerbitan/penerbitan-klinikal/perkhidmatan-OG-dan-pediatrik/pediatrik/FA_-_Paediatric_Protocols_5th_Edition_MOH_PDF_1-compressed.pdf#page=25")])}
"""
    write_page(lang, "vaccines.html", x("Baby vaccination schedule Malaysia (KKM)", "Jadual imunisasi bayi Malaysia (KKM)"),
               x("Malaysia's baby vaccination schedule (KKM National Immunisation Programme) with your baby's dates - BCG, Hepatitis B, 6-in-1, pneumococcal and MMR.",
                 "Jadual imunisasi bayi Malaysia (Program Imunisasi Kebangsaan KKM) beserta tarikh bayi anda - BCG, Hepatitis B, 6-dalam-1, pneumokokal dan MMR."), body, {"vax": vax})


def bf_tabs(x):
    """Breastfeeding > Getting started, Common problems, Pumping, Back to work tabs and the storing 'Good habits'
    (short one-liners since 3 Dec 2026). Sources: t2.PCM, KKM working-mums poster, NHS breastfeeding + sterilising."""
    start = f'''<section class="card"><h2>{x("Breast milk is all your baby needs", "Susu ibu sudah mencukupi untuk bayi")}</h2>
{tl_list([
    ("🤱", x("First 6 months", "6 bulan pertama"), x("Only breast milk - no water, other drinks or food (KKM strongly recommends this)", "Susu ibu sahaja - tiada air, minuman lain atau makanan (KKM sangat mengesyorkannya)")),
    ("🥣", x("6 months to 2 years", "6 bulan hingga 2 tahun"), x("Keep breastfeeding alongside other food", "Teruskan menyusu bersama makanan lain")),
])}</section>
<section class="card"><h2>{x("How often", "Berapa kerap")}</h2>
{ico_list([
    ("🕐", x("Whenever your baby shows hunger cues - no limit on how often or how long, night too", "Bila-bila bayi menunjukkan tanda lapar - tiada had kekerapan atau tempoh, waktu malam juga")),
    ("8️⃣", x("First weeks: usually at least 8 times in 24 hours - feeding often keeps your milk supply up", "Minggu-minggu awal: biasanya sekurang-kurangnya 8 kali dalam 24 jam - menyusu dengan kerap mengekalkan bekalan susu")),
    ("😭", x("Crying is a late sign of hunger - watch for rooting and sucking on hands first", "Menangis ialah tanda lapar yang lewat - perhatikan dahulu bayi mencari puting dan menghisap tangan")),
])}</section>
<section class="card"><h2>{x("A good latch", "Pelekapan yang betul")}</h2>
{ico_list([
    ("👄", x("Mouth wide open, chin touching your breast, cheeks rounded", "Mulut terbuka luas, dagu menyentuh payudara, pipi membulat")),
    ("👀", x("More of the dark skin around your nipple shows above the top lip than below the bottom lip", "Lebih banyak kulit gelap sekeliling puting kelihatan di atas bibir atas berbanding di bawah bibir bawah")),
    ("👂", x("You hear swallowing, and it doesn't hurt after the first few sucks", "Anda dengar bayi menelan, dan tidak sakit selepas beberapa hisapan pertama")),
])}</section>
<section class="card"><h2>{x("Is my baby getting enough?", "Adakah bayi mendapat susu yang cukup?")}</h2>
{chip_row([x("6-8 wet nappies a day, clear pee", "6-8 lampin basah sehari, air kencing jernih"), x("Several soft yellow poos a day (early weeks)", "Beberapa kali najis kuning lembut sehari (minggu awal)"),
           x("Alert, and satisfied after feeds", "Cergas, dan puas selepas menyusu")])}
<h2>{x("Weight", "Berat badan")}</h2>
{tl_list([
    ("⚖️", x("First 3-4 days", "3-4 hari pertama"), x("Losing a little weight is normal", "Turun sedikit berat badan adalah normal")),
    ("🩺", x("Day 5-6: lost 5-10%", "Hari 5-6: turun 5-10%"), x("See the klinik doctor (KKM)", "Jumpa doktor klinik (KKM)")),
    ("🏥", x("Day 5-6: lost more than 10%", "Hari 5-6: turun lebih 10%"), x("Go to hospital", "Pergi ke hospital")),
])}
<p class="hint">📘 {x("Your klinik weighs your baby at each check-up and writes it in the baby's health record book.", "Klinik menimbang bayi setiap kali pemeriksaan dan mencatatnya dalam buku rekod kesihatan bayi.")}
<a href="klinik.html#record-book">{x("About the record book & check-up schedule", "Tentang buku rekod & jadual pemeriksaan")} →</a></p>
<a class="btn ghost" href="baby-log.html">📝 {x("Count feeds & nappies", "Kira susuan & lampin")} →</a></section>'''
    problems = f'''<section class="card"><h2>{x("Sore or cracked nipples", "Puting sakit atau merekah")}</h2>
{ico_list([
    ("🤱", x("Usually the baby isn't positioned or attached well", "Biasanya kedudukan atau pelekapan bayi kurang betul")),
    ("🩺", x("Every feed hurts, or nipples crack or bleed? Get help from your klinik nurse soon", "Setiap kali menyusu sakit, atau puting merekah atau berdarah? Dapatkan bantuan jururawat klinik segera")),
])}</section>
<section class="card"><h2>{x("Engorgement (overfull breasts)", "Payudara bengkak (terlalu penuh)")}</h2>
{ico_list([
    ("🍼", x("Feed often", "Susukan dengan kerap")),
    ("✋", x("Express just enough to feel comfortable", "Perah sekadar untuk rasa selesa")),
    ("🧊", x("Cold and warm compresses", "Tuaman sejuk dan suam")),
])}</section>
<section class="card"><h2>{x("Mastitis", "Mastitis (radang payudara)")}</h2>
{chip_row([x("Breast hot, red and tender", "Payudara panas, merah dan sakit"), x("Feels like flu", "Rasa seperti demam selsema")])}
{ico_list([
    ("💧", x("Keep breastfeeding if you can. If it hurts too much, hand express just enough to feed your baby.", "Teruskan menyusu jika mampu. Jika terlalu sakit, perah dengan tangan sekadar cukup untuk bayi.")),
    ("🩺", x("Feeling worse, or not better in 12-24 hours: see a doctor", "Semakin teruk, atau tidak pulih dalam 12-24 jam: jumpa doktor")),
    ("🧊", x("Try a cold compress. Avoid firm pressure and expressing extra milk.", "Cuba tuam sejuk. Elakkan tekanan kuat dan memerah susu melebihi keperluan bayi.")),
])}</section>'''
    pump = f'''<section class="card"><h2>{x("Expressing by hand", "Memerah dengan tangan")}</h2>
{tl_list([
    ("🛋️", "1", x("Get comfortable somewhere warm and quiet", "Duduk dengan selesa di tempat yang hangat dan tenang")),
    ("✋", "2", x("Cup your breast in a C-shape with thumb and finger, 2-3 cm back from the nipple", "Pegang payudara dalam bentuk C dengan ibu jari dan jari, 2-3 cm dari puting")),
    ("🔁", "3", x("Press together gently, release, repeat in a rhythm - then the other breast", "Tekan perlahan, lepaskan, ulang secara berirama - kemudian payudara sebelah lagi")),
])}</section>
<section class="card"><h2>{x("Breast pumps", "Pam susu")}</h2>
{ico_list([
    ("✊", "<strong>" + x("Manual", "Manual") + "</strong>: " + x("cheaper, lighter and quieter", "lebih murah, ringan dan senyap")),
    ("⚡", "<strong>" + x("Electric", "Elektrik") + "</strong>: " + x("does the work for you, and quicker", "lebih mudah dan cepat")),
])}
<p class="small muted">{x("Common brands in Malaysia include Philips Avent, Medela, Spectra and Pigeon.", "Jenama biasa di Malaysia termasuk Philips Avent, Medela, Spectra dan Pigeon.")}</p></section>
<section class="card"><h2>{x("Cleaning & sterilising", "Mencuci & mensteril")}</h2>
{tl_list([
    ("🧼", x("Wash", "Basuh"), x("Pump parts, bottles and teats in hot soapy water, as soon as possible after use", "Bahagian pam, botol dan puting botol dengan air sabun panas, secepat mungkin selepas digunakan")),
    ("♨️", x("Sterilise", "Steril"), x("Boil at least 10 minutes, fully under the water", "Rebus sekurang-kurangnya 10 minit, tenggelam sepenuhnya dalam air")),
])}
<p class="small muted">{x("Or use a sterilising solution (at least 30 minutes) or a steam steriliser, following its instructions.", "Atau guna larutan pensteril (sekurang-kurangnya 30 minit) atau pensteril wap, ikut arahannya.")}</p></section>'''
    work = f'''<section class="card">
{ico_list([
    ("🧊", x("Start expressing and storing milk a few weeks before you go back, so there's a supply ready", "Mula memerah dan menyimpan susu beberapa minggu sebelum kembali bekerja, supaya ada bekalan")),
    ("💬", x("The Employment Act has no rule on breastfeeding breaks - ask your employer early for time and a clean, private place to express", "Akta Kerja tiada peruntukan rehat menyusu - bincang awal dengan majikan tentang masa dan tempat yang bersih dan tertutup untuk memerah")),
    ("🏥", x("Ask your klinik before you return - KKM's klinik kesihatan counsel mums on going back to work", "Minta nasihat klinik sebelum kembali bekerja - klinik kesihatan KKM memberi kaunseling kepada ibu yang akan kembali bekerja")),
])}
<a class="btn ghost" href="leave.html">🗓️ {x("Maternity leave dates", "Tarikh cuti bersalin")} →</a></section>'''
    habits = ico_list([
        ("🏷️", x("Clean, closed container or bag - label it with the date and time", "Bekas atau beg yang bersih dan bertutup - labelkan dengan tarikh dan masa")),
        ("⬅️", x("Use the oldest milk first", "Guna susu yang paling lama dahulu")),
        ("❄️", x("Thaw frozen milk in the chiller overnight - once thawed, don't freeze it again", "Cairkan susu beku dalam bahagian dingin semalaman - yang sudah cair tidak boleh dibekukan semula")),
        ("🫕", x("Warm it in a bowl of warm water - never a microwave - and test it on your wrist", "Panaskan dalam mangkuk air suam - jangan ketuhar gelombang mikro - dan uji pada pergelangan tangan")),
    ])
    return start, problems, pump, work, habits


def p_breastmilk(lang):
    x = tr(lang)
    bf_start, bf_problems, bf_pump, bf_work, bf_habits = bf_tabs(x)
    rows = "".join(f'<li><span class="ms-ico" aria-hidden="true">{ic}</span><div><strong>{esc(x(pe, pm))}</strong>{f" <span class=muted>{t}</span>" if t else ""}</div>'
                   f'<span class="ms-time">{esc(x(he, hm))}</span></li>' for k, ic, pe, pm, t, h, he, hm in extra.MILK)
    opts = "".join(f'<option value="{k}" data-h="{h}">{esc(x(pe, pm))}{(" (" + t + ")") if t else ""}</option>' for k, ic, pe, pm, t, h, he, hm in extra.MILK)
    tabs = tabbar(x, "bf", [
        ("start", "🤱", "Getting started", "Mula menyusu", x("Latch & enough milk", "Pelekapan & susu cukup"), "", "", False),
        ("problems", "🩹", "Common problems", "Masalah biasa", x("Sore nipples, mastitis", "Puting luka, mastitis"), "", "", False),
        ("myths", "🧐", "Myths & facts", "Mitos & fakta", x("What doctors say", "Kata doktor"), "", "", False),
        ("pump", "🍼", "Pumping & bottles", "Pam & botol", x("Expressing, sterilising", "Memerah, mensteril"), "", "", False),
        ("work", "💼", "Back to work", "Kembali bekerja", x("Keep breastfeeding", "Teruskan menyusu"), "", "", False),
        ("store", "🧊", "Storing milk", "Simpan susu", x("How long it keeps", "Berapa lama tahan"), "", "", False),
    ], hash_ok=True, prompt=x("What do you need help with?", "Apa yang anda perlukan bantuan?"))
    body = f"""
{page_head(x, "🤱", "t-milk", x("New mum", "Ibu baharu"), x("Breastfeeding guide", "Panduan penyusuan susu ibu"),
           x("From the first feeds to going back to work - from KKM's guidance.", "Dari susuan pertama hingga kembali bekerja - berdasarkan panduan KKM."))}
{tabs}
{tabpanel("bf", "start", bf_start)}\n{tabpanel("bf", "problems", bf_problems)}\n{tabpanel("bf", "myths", breastfeeding_myths(x))}
{tabpanel("bf", "pump", bf_pump)}\n{tabpanel("bf", "work", bf_work)}\n{tabpanel("bf", "store", f'''<p class="dp-intro">{x("How long expressed milk keeps for a healthy baby, from KKM's nutrition division. A taska may be stricter: KKM's childcare guide says milk from home is kept in a 0–2°C fridge and used within 48 hours.", "Berapa lama susu perahan tahan untuk bayi yang sihat, berdasarkan panduan Bahagian Pemakanan KKM. TASKA mungkin lebih ketat: panduan KKM untuk pusat jagaan menetapkan susu dari rumah disimpan dalam peti sejuk 0–2°C dan digunakan dalam masa 48 jam.")}
{tip(x("Ask your klinik if your baby is premature or unwell - times can be shorter.", "Tanya klinik jika bayi pramatang atau kurang sihat - tempohnya mungkin lebih singkat."), x)}</p>
<ul class="milk-list">{rows}</ul>
<p>{x("Thawed milk: use within 24 hours, and never freeze it again. Milk left out in the air for more than 2 hours, or left over from a feed, should be thrown away.", "Susu beku yang telah dicairkan: gunakan dalam masa 24 jam, dan jangan bekukan semula. Buang susu yang terdedah kepada udara lebih daripada 2 jam atau baki susu selepas menyusu.")}</p>
<section class="card" id="milk-tool">
  <h2><span aria-hidden="true">🏷️</span> {x("Label calculator", "Kalkulator label")}</h2>
  <div class="q-fields fert-fields">
    <label class="field">{x("Expressed at", "Diperah pada")}<input type="datetime-local" id="milk-when"></label>
    <label class="field">{x("Stored in", "Disimpan di")}<select id="milk-where">{opts}</select></label>
  </div>
  <div id="milk-result" aria-live="polite"></div>
</section>
<details class="acc"><summary>{x("Good habits", "Amalan baik")}</summary>{bf_habits}</details>''')}
{ad("in_content", x)}
{src_line(x, [(x("KKM Perinatal Care Manual", "Manual Penjagaan Perinatal KKM"), t2.PCM),
              (x("KKM milk-handling guide for childcare", "Panduan KKM pengendalian susu di pusat jagaan"), "https://hq.moh.gov.my/nutrition/wp-content/uploads/2023/12/panduan_pengendalian_dan_pemberian_susu_yang_selamat_di_pusat_jagaan_dan_taska.pdf#page=4"),
              (x("KKM breastfeeding poster (working mums)", "Poster penyusuan KKM (ibu bekerja)"), "https://hq.moh.gov.my/nutrition/wp-content/uploads/2023/12/Poster-Penyusuan-Susu-Ibu-Ibu-Bekerja-1-1.pdf"),
              ("NHS: mastitis", "https://www.nhs.uk/conditions/mastitis/"),
              ("NHS: breastfeeding", "https://www.nhs.uk/baby/breastfeeding-and-bottle-feeding/breastfeeding/"), ("NHS: sterilising", "https://www.nhs.uk/baby/breastfeeding-and-bottle-feeding/bottle-feeding/sterilising-baby-bottles/")])}
"""
    write_page(lang, "breastmilk.html", x("Breastfeeding guide: latch, supply, pumping & storage (KKM)", "Panduan penyusuan susu ibu: pelekapan, bekalan, memerah & simpanan (KKM)"),
               x("Breastfeeding help for Malaysian mums: how often to feed, a good latch, signs of enough milk, sore nipples and mastitis, pumping and sterilising, going back to work, and KKM's milk storage times.",
                 "Bantuan penyusuan untuk ibu di Malaysia: kekerapan menyusu, pelekapan yang betul, tanda susu cukup, puting luka dan mastitis, memerah dan mensteril, kembali bekerja, dan tempoh simpanan susu KKM."),
               body)


def p_newborn(lang):
    x = tr(lang)
    secs = []
    for te, tm, items in extra.ESSENTIALS:
        lis = "".join(
            f'<li><label class="check"><input type="checkbox" data-key="nb_{k}"> {esc(x(en, ms))}</label>'
            f'{fit_link(x) if k == "carseat" else ""}{shop(aff, en, x) if aff else ""}</li>' for k, en, ms, aff in items)
        secs.append(f'<section class="card"><h2>{esc(x(te, tm))}</h2><ul class="checklist">{lis}</ul></section>')
    icons = ["🛏️", "🍼", "🛁", "🧷", "👕", "🚗"]
    nb_tabs = tabbar(x, "nb", [(f"s{i}", icons[i % len(icons)], te, tm, f"0 / {len(items)}", "", "", True) for i, (te, tm, items) in enumerate(extra.ESSENTIALS)],
                     prompt=x("Pick a category:", "Pilih kategori:"))
    nb_panels = "".join(tabpanel("nb", f"s{i}", sec) for i, sec in enumerate(secs))
    body = f"""
<div data-store="tm_newborn"></div>
{page_head(x, "🧺", "t-kit", x("New mum", "Ibu baharu"), x("Newborn essentials", "Barang bayi baru lahir"), extra=tip(x("A starting list - you won't need everything at once. 'Shop' links open Shopee; some are affiliate links, so we may earn a small commission at no extra cost to you.",
                                                                                                                    "Senarai permulaan - anda tidak perlukan semuanya sekali gus. Pautan 'Beli' membuka Shopee; sesetengahnya pautan afiliasi, jadi kami mungkin mendapat komisen kecil tanpa kos tambahan kepada anda."), x))}
<div class="bag-progress card"><div class="bp-top"><strong id="bag-progress" aria-live="polite"></strong><button type="button" class="link-btn muted" id="bag-reset" data-confirm="{x("Untick everything on this list?", "Buang semua tanda dalam senarai ini?")}" data-yes="{x("Untick all", "Buang tanda")}">{x("Untick everything", "Buang semua tanda")}</button></div>
<div class="progress"><span id="bag-bar" style="width:0%"></span></div></div>
{nb_tabs}
{nb_panels}
{ad("in_content", x)}
"""
    write_page(lang, "newborn.html", x("Newborn baby checklist Malaysia", "Senarai barang bayi baru lahir"),
               x("What to buy before your baby arrives: sleeping, feeding, bathing, diapers, clothes and car seat - a free checklist saved on your phone.",
                 "Apa perlu dibeli sebelum bayi lahir: tidur, menyusu, mandi, lampin, pakaian dan kerusi kereta - senarai semak percuma."), body)


# checklist items that point to a page with more (3 Dec 2026: the record book item -> klinik.html)
AB_LINKS = {
    "klinik": lambda x: (f'<span class="cl-more"><a class="shop" href="klinik.html#record-book">📘 {x("Record book & check-up schedule", "Buku rekod & jadual pemeriksaan")}'
                         f'<span aria-hidden="true"> →</span></a></span>'),
}


def p_afterbirth(lang):
    x = tr(lang)
    secs = []
    for te, tm, ico, items in extra.AFTER_BIRTH:
        lis = "".join(
            f'<li><label class="check"><input type="checkbox" data-key="ab_{k}"> {esc(x(en, ms))}</label>'
            f'{tip(x(te_, tm_), x) if te_ else ""}{AB_LINKS.get(k, lambda x: "")(x)}</li>' for k, en, ms, te_, tm_ in items)
        secs.append(f'<section class="card"><h2><span aria-hidden="true">{ico}</span> {esc(x(te, tm))}</h2><ul class="checklist">{lis}</ul></section>')
    cards = []
    SAVE_START = {"th": 2, "asb": 10, "asm": 10, "sspn": 20, "epf": 999}  # RM to open; EPF only from age 14, so last
    for k, ico, ne, nm, we, wm, se, sm, be, bm, he, hm, url in extra.SAVINGS:
        epf = k == "epf"
        cards.append(
            f'<article class="save-card{" save-later" if epf else ""}" id="sv-{k}" data-s-start="{SAVE_START[k]}" data-s-name="{esc(x(ne, nm).lower())}"><div class="sv-top"><span class="sv-ico" aria-hidden="true">{ico}</span>'
            f'<div><h3>{esc(x(ne, nm))}</h3><span class="sv-who">{esc(x(we, wm))}</span></div></div>'
            f'<dl><dt>{x("Start", "Mula")}</dt><dd>{esc(x(se, sm))}</dd>'
            f'<dt>{x("Bring", "Bawa")}</dt><dd>{esc(x(be, bm))}</dd>'
            f'<dt>{x("Where", "Di mana")}</dt><dd>{esc(x(he, hm))}</dd></dl>'
            + (f'<p class="sv-date" id="sv-epf-date" hidden></p>' if epf else "")
            + f'<a class="sv-link" href="{esc(url)}" target="_blank" rel="noopener">{x("Official site", "Laman rasmi")} ↗</a></article>')
    body = f"""
<div data-store="tm_docs" data-progress="{x("{n} of {t} done", "{n} daripada {t} selesai")}" data-done="{x("All done - well done!", "Semua selesai - syabas!")}"></div>
{page_head(x, "📄", "t-docs", x("New mum", "Ibu baharu"), x("Documents &amp; savings after birth", "Dokumen &amp; simpanan selepas bersalin"),
           x("Register the birth on time, sort out baby's papers, and see which savings accounts your baby can have.",
             "Daftar kelahiran tepat pada masanya, uruskan dokumen bayi, dan lihat akaun simpanan yang boleh dibuka untuk bayi."),
           extra=tip(x("Checked on the official JPN, ASNB, PTPTN, Tabung Haji and EPF websites in November 2026. Rules and fees can change - check with the office before you go.",
                       "Disemak di laman rasmi JPN, ASNB, PTPTN, Tabung Haji dan KWSP pada November 2026. Peraturan dan bayaran boleh berubah - semak dengan pejabat berkenaan sebelum pergi."), x))}
<section class="card" id="docs-tool">
  <p class="field-label">{x("Where was baby born?", "Di mana bayi dilahirkan?")}</p>
  <div class="pill-group" role="group" aria-label="{x("Where was baby born?", "Di mana bayi dilahirkan?")}">
    <button type="button" class="pill-opt" data-r="pen" aria-pressed="true">{x("Peninsular", "Semenanjung")} <small>60 {x("days", "hari")}</small></button>
    <button type="button" class="pill-opt" data-r="sbh" aria-pressed="false">Sabah <small>14 {x("days", "hari")}</small></button>
    <button type="button" class="pill-opt" data-r="swk" aria-pressed="false">Sarawak <small>14 {x("days", "hari")}</small></button>
  </div>
  <div class="due-row"><label class="field grow">{x("When was your baby born?", "Bila bayi anda lahir?")}<small class="field-hint">{x("The JPN registration deadline is counted from your baby's birth date.", "Tarikh akhir pendaftaran JPN dikira dari tarikh lahir bayi.")}</small><input type="date" id="docs-birth"></label></div>
  <div id="docs-result" aria-live="polite"></div>
  <p class="hint">{x("Registering within the time limit is free. Some hospitals have a JPN counter - ask before you go home.",
                     "Pendaftaran dalam tempoh yang ditetapkan adalah percuma. Sesetengah hospital ada kaunter JPN - tanya sebelum pulang.")}</p>
</section>
{tabbar(x, "ab", [("docs", "📝", "Documents", "Dokumen", "0 / " + str(sum(len(it) for _, _, _, it in extra.AFTER_BIRTH)), "birth cert, MyKid, STR...", "sijil lahir, MyKid, STR...", True),
                    ("savings", "🐷", "Savings for baby", "Simpanan bayi", x(f"{len(extra.SAVINGS)} accounts", f"{len(extra.SAVINGS)} akaun"), "ASB, SSPN, Tabung Haji, EPF", "ASB, SSPN, Tabung Haji, KWSP", False)],
                hash_ok=True, prompt=x("What do you want to sort out?", "Apa yang anda mahu uruskan?"))}
<div class="dpanel" role="tabpanel" id="tp-ab-docs" aria-labelledby="tb-ab-docs" data-group="ab" data-tab="docs">
<div class="bag-progress card"><div class="bp-top"><strong id="bag-progress" aria-live="polite"></strong><button type="button" class="link-btn muted" id="bag-reset" data-confirm="{x("Untick everything on this list?", "Buang semua tanda dalam senarai ini?")}" data-yes="{x("Untick all", "Buang tanda")}">{x("Untick everything", "Buang semua tanda")}</button></div>
<div class="progress"><span id="bag-bar" style="width:0%"></span></div></div>
<div class="check-grid">{"".join(secs)}</div>
</div>
<div class="dpanel" role="tabpanel" id="tp-ab-savings" aria-labelledby="tb-ab-savings" data-group="ab" data-tab="savings">
<section id="savings">
<h2 class="sv-head sv-first"><span aria-hidden="true">🐷</span> {x("Start saving for baby", "Mula menyimpan untuk bayi")}</h2>
<p class="muted">{x("Once you have the birth certificate, you can open these for your baby. They're all optional - pick what suits your family.",
                    "Selepas mendapat sijil kelahiran, anda boleh membuka akaun ini untuk bayi. Semuanya pilihan - pilih yang sesuai untuk keluarga anda.")}</p>
{sort_select(x, "save-list", [("start:asc", "Cheapest to open", "Paling murah untuk dibuka"), ("name:asc", "Name A-Z", "Nama A-Z")])}
<div class="save-grid" id="save-list">{"".join(cards)}</div>
<p class="small muted">{x("General information only, not financial advice. Limits, fees and returns change, and past dividends don't promise future ones - check with ASNB, PTPTN, Tabung Haji or EPF before you open an account.",
                          "Maklumat umum sahaja, bukan nasihat kewangan. Had, bayaran dan pulangan boleh berubah, dan dividen lalu tidak menjamin dividen akan datang - semak dengan ASNB, PTPTN, Tabung Haji atau KWSP sebelum membuka akaun.")}</p>
</section>
</div>
{ad("in_content", x)}
<p><a class="btn ghost" href="vaccines.html">{x("Baby's vaccine dates →", "Tarikh vaksin bayi →")}</a> <a class="btn ghost" href="leave.html">{x("Maternity leave →", "Cuti bersalin →")}</a></p>
"""
    write_page(lang, "after-birth.html", x("Documents after birth & savings for baby (Malaysia)", "Dokumen selepas bersalin & simpanan bayi (Malaysia)"),
               x("What to do after your baby is born in Malaysia: register the birth with JPN (60 days, or 14 in Sabah and Sarawak), MyKid, STR, and opening ASB, SSPN or Tabung Haji for your baby.",
                 "Perkara selepas bayi lahir di Malaysia: daftar kelahiran di JPN (60 hari, atau 14 hari di Sabah dan Sarawak), MyKid, STR, dan membuka ASB, SSPN atau Tabung Haji untuk bayi."),
               body)


def _rm(n):
    return f"RM{n:,}"


def _dmy(iso_date, lang):
    d = datetime.date.fromisoformat(iso_date)
    months = (["Jan", "Feb", "Mac", "Apr", "Mei", "Jun", "Jul", "Ogo", "Sep", "Okt", "Nov", "Dis"] if lang == "ms"
              else ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
    return f"{d.day} {months[d.month - 1]} {d.year}"


def p_delivery(lang):
    x = tr(lang)
    with open(os.path.join(HERE, "site-data", "delivery.json"), encoding="utf-8") as f:
        D = json.load(f)
    gov, fpp, priv = D["gov"], D["fpp"], sorted(D["private"], key=lambda h: (h["price_from_rm"], h["name"]))
    today_iso = TODAY.isoformat()
    active = [h for h in priv if h.get("valid_until", today_iso) >= today_iso]
    normal_prices = [h["price_from_rm"] for h in active]
    normal_range = f'{_rm(min(normal_prices))} – {_rm(max(normal_prices))}' if normal_prices else ""
    cs = [h["csec_rm"] for h in active if h.get("csec_rm")]
    gov_min = gov["delivery"]["normal"]["c3"] + 2 * gov["ward_per_day"]["c3"][0]
    hctm = next(u for u in D["university"] if u.get("fees"))
    uni_min = hctm["fees"]["normal"] + 2 * (hctm["fees"]["ward_per_day"] + hctm["fees"]["care_per_day"])

    def opt(group, v, en, ms, small_en="", small_ms="", on=False):
        sm = f' <small>{esc(x(small_en, small_ms))}</small>' if small_en else ""
        return f'<button type="button" class="pill-opt" data-g="{group}" data-v="{v}" aria-pressed="{"true" if on else "false"}">{esc(x(en, ms))}{sm}</button>'

    cls_opts = "".join([opt("cls", "c3", "Class 3", "Kelas 3", "open ward", "wad terbuka", True), opt("cls", "c2", "Class 2", "Kelas 2"),
                        opt("cls", "c1_3", "Class 1", "Kelas 1", "3+ beds", "3+ katil"), opt("cls", "c1_2", "Class 1", "Kelas 1", "2 beds", "2 katil"),
                        opt("cls", "c1_1", "Class 1", "Kelas 1", "single", "seorang")])
    type_opts = "".join([opt("type", "normal", "Normal", "Normal", on=True), opt("type", "assisted", "Vacuum / forceps / breech", "Vakum / forsep / songsang"),
                         opt("type", "twins", "Twins", "Kembar"), opt("type", "csec", "Caesarean", "Caesarean")])

    states = sorted({h["state"] for h in priv})
    cards = []
    for h in priv:
        ended = h.get("valid_until") and today_iso > h["valid_until"]
        frm = x("from ", "dari ")
        normal = (frm if h.get("from") else "") + _rm(h["price_from_rm"])
        csec = ((frm if h.get("csec_from") else "") + _rm(h["csec_rm"])) if h.get("csec_rm") else x("ask the hospital", "tanya hospital")
        csec_source = h.get("csec_source_url")
        stay = x(h.get("stay_en", ""), h.get("stay_ms", ""))
        valid = (f' · {x("offer ends", "tawaran tamat")} {_dmy(h["valid_until"], lang)}' if h.get("valid_until") and not ended else "")
        body_ = (f'<div class="pc-rows"><div>{x("Normal delivery", "Bersalin normal")}<strong>{normal}</strong></div>'
                 f'<div>{x("Caesarean", "Caesarean")}<strong>{csec}</strong></div></div>'
                 + (ico_list([("🗓️", f'<strong>{esc(stay)}</strong>')]) if stay else "")
                 + pc_detail(x, h)
                 + (f'<p class="hosp-ended">{x("The advertised offer period has ended. Ask for the current price.", "Tempoh tawaran yang diiklankan telah tamat. Tanya harga semasa.")}</p>' if ended else "")
                 + f'<p class="pc-actions"><a class="btn" href="{esc(h["source_url"])}" target="_blank" rel="noopener">{x("Hospital page", "Laman hospital")} ↗</a>'
                 + (f'<a class="btn ghost" href="{esc(csec_source)}" target="_blank" rel="noopener">{x("Caesarean package", "Pakej caesarean")} ↗</a>' if csec_source else "")
                 + f'<span class="small muted">{x("checked", "disemak")} {_dmy(h["checked"], lang)}{valid}</span></p>')
        price = (f'{x("Normal", "Normal")} {normal}' + (f'<small>{x("Caesarean", "Caesarean")} {csec}</small>' if h.get("csec_rm") else ""))
        if ended:
            price = f'{x("Previous offer", "Tawaran terdahulu")}<small>{price}</small>'
        hsort = {"normal": h["price_from_rm"], "csec": h.get("csec_rm") or 999999, "name": h["name"].lower(), "state": h["state"].lower()}
        cards.append(pcard(x, x("Private hospital", "Hospital swasta"), "🏥", h["name"], h["state"], esc(stay.split(" · ")[0]) if stay else "",
                           price, body_, state=h["state"], sort=hsort))

    hasa = next(u for u in D["university"] if u.get("exec_normal_rm"))
    f_ = hctm["fees"]
    hasa_body = (f'<div class="pc-rows"><div>{x("Normal - standard ward", "Normal - wad biasa")}<strong>{_rm(hasa["standard_normal_rm"])}</strong></div>'
                 f'<div>{x("Normal - Executive", "Normal - Executive")}<strong>{_rm(hasa["exec_normal_rm"])}</strong></div>'
                 f'<div>{x("Caesarean - Executive", "Caesarean - Executive")}<strong>{_rm(hasa["exec_csec_rm"])}</strong></div></div>'
                 + pc_detail(x, hasa, "standard_") + pc_detail(x, hasa, "exec_") +
                 f'<p class="pc-actions"><a class="btn" href="{esc(hasa["source_url"])}" target="_blank" rel="noopener">{x("Standard price", "Harga biasa")} ↗</a>'
                 f'<a class="btn ghost" href="{esc(hasa["exec_url"])}" target="_blank" rel="noopener">HASA Executive ↗</a>'
                 f'<span class="small muted">{x("checked", "disemak")} {_dmy(hasa["checked"], lang)}</span></p>')
    hctm_body = (f'<div class="pc-rows"><div>{x("Normal delivery fee", "Caj bersalin normal")}<strong>{_rm(f_["normal"])}</strong></div>'
                 f'<div>{x("Forceps / vacuum", "Forsep / vakum")}<strong>{_rm(f_["forceps"])} / {_rm(f_["vacuum"])}</strong></div>'
                 f'<div>{x("Caesarean fee", "Caj caesarean")}<strong>{_rm(f_["csec"])}</strong></div>'
                 f'<div>{x("Normal, 2 days (mum)", "Normal, 2 hari (ibu)")}<strong>~{_rm(uni_min)}</strong></div></div>'
                 + pc_detail(x, hctm) +
                 f'<p class="pc-actions"><a class="btn" href="{esc(hctm["source_url"])}" target="_blank" rel="noopener">{x("Charge book (PDF, p. 37-38)", "Buku Caj (PDF, ms 37-38)")} ↗</a>'
                 f'<span class="small muted">{x("checked", "disemak")} {_dmy(hctm["checked"], lang)}</span></p>')
    uni_cards = (pcard(x, x("University hospital", "Hospital universiti"), "🎓", hasa["name"], hasa["state"], x("standard ward", "wad biasa"),
                       f'{x("from", "dari")} {_rm(hasa["standard_normal_rm"])}<small>Executive {_rm(hasa["exec_normal_rm"])}</small>', hasa_body)
                 + pcard(x, x("University hospital", "Hospital universiti"), "🎓", hctm["name"], hctm["state"], x("public ward, 2 days", "wad awam, 2 hari"),
                         f'~{_rm(uni_min)}<small>{x("caesarean fee", "caj caesarean")} {_rm(f_["csec"])}</small>', hctm_body))
    ask = "".join(f'<li><a href="{esc(u["url"])}" target="_blank" rel="noopener">{esc(u["name"])}</a> <span class="muted">· {esc(u["state"])}</span></li>' for u in D["university_ask"])
    pask = D.get("private_ask", [])
    priv_ask_html = ""
    if pask:
        pstates = sorted({u["state"] for u in pask})
        lis = "".join(f'<li data-state="{esc(u["state"])}"><a href="{esc(u["url"])}" target="_blank" rel="noopener">{esc(u["name"])}</a> <span class="muted">· {esc(u["state"])}</span></li>' for u in pask)
        priv_ask_html = (f'<details class="acc" id="priv-ask"><summary>{x(f"{len(pask)} more hospitals with no package price online - call them", f"{len(pask)} lagi hospital tanpa harga pakej dalam talian - hubungi mereka")}</summary>'
                         f'<p class="small muted">{x("Some only offer a discount on the final bill.", "Sesetengahnya hanya menawarkan diskaun pada bil akhir.")}</p><ul>{lis}</ul></details>')

    chips_html = state_chips(x, "hosp-list", states).replace('data-for="hosp-list"', 'data-for="hosp-list" data-ask="priv-ask"')
    deliv_tabs = tabbar(x, "deliv", [
        ("gov", "🏛️", "Government", "Kerajaan", f'{x("from", "dari")} {_rm(gov_min)}', "normal, class 3 ward, 2 days", "normal, wad kelas 3, 2 hari", False),
        ("uni", "🎓", "University", "Universiti", f'{_rm(uni_min)} – {_rm(hasa["exec_normal_rm"])}', "normal: public ward to private wing", "normal: wad biasa hingga wad swasta", False),
        ("private", "🏥", "Private", "Swasta", normal_range, f"normal packages · {len(active)} hospitals", f"pakej normal · {len(active)} hospital", False),
    ], hash_ok=True, prompt=x("Where do you plan to give birth? Tap one:", "Di mana anda merancang untuk bersalin? Pilih satu:"))
    body = f"""
{page_head(x, "🏥", "t-deliv", x("Pregnant", "Sedang hamil"), x("Delivery cost", "Kos bersalin"),
           x("What giving birth costs in government, university and private hospitals - from their own price lists.",
             "Kos bersalin di hospital kerajaan, universiti dan swasta - daripada senarai harga mereka sendiri."),
           extra=tip(x("Prices for Malaysian citizens, checked on each hospital's or the Ministry of Health's own website. Prices change and packages have conditions - always confirm with the hospital.",
                       "Harga untuk warganegara Malaysia, disemak di laman web hospital atau Kementerian Kesihatan sendiri. Harga boleh berubah dan pakej ada syarat - sentiasa sahkan dengan hospital."), x))}
{deliv_tabs}

<div class="dpanel" role="tabpanel" id="tp-deliv-gov" aria-labelledby="tb-deliv-gov" data-group="deliv" data-tab="gov">
<section class="card" id="gov-tool">
  <h2><span aria-hidden="true">🏛️</span> {x("Government hospital bill estimate", "Anggaran bil hospital kerajaan")}</h2>
  <p class="field-label">{x("Ward class", "Kelas wad")}</p>
  <div class="pill-group">{cls_opts}</div>
  <p class="field-label">{x("Delivery", "Cara bersalin")}</p>
  <div class="pill-group">{type_opts}</div>
  <div class="gv-row">
    <label class="field">{x("Days in ward", "Hari di wad")}<input type="number" id="gv-days" min="1" max="14" value="2" inputmode="numeric"></label>
    <label class="check gv-ac"><input type="checkbox" id="gv-ac" checked> {x("Air-conditioned ward", "Wad berhawa dingin")}</label>
  </div>
  <div id="gv-result" aria-live="polite"></div>
  {ico_list([
      ("🏛️", x("Ministry of Health rates for Malaysians (updated", "Kadar Kementerian Kesihatan untuk warganegara (dikemas kini") + f" {_dmy(gov['updated'], lang)})"),
      ("➕", x("Lab tests, scans, some medicines and your baby's own charges are extra", "Ujian makmal, imbasan, sesetengah ubat dan caj bayi adalah tambahan")),
      ("🪪", x("Civil servants and government pensioners: ask the hospital about your entitlement", "Penjawat awam dan pesara kerajaan: tanya hospital tentang kelayakan anda")),
  ])}
  <p class="hint">
     <a href="{esc(gov["source_url"])}" target="_blank" rel="noopener">{x("Delivery rates", "Kadar bersalin")} ↗</a> · <a href="{esc(gov["ward_url"])}" target="_blank" rel="noopener">{x("Ward rates", "Kadar wad")} ↗</a></p>
</section>

<aside class="box note fpp-box"><h2>{x("Want your own specialist in a government hospital?", "Mahu pakar pilihan sendiri di hospital kerajaan?")}</h2>
<p>{x("Some government hospitals run a Full Paying Patient (FPP) service: you choose the specialist and pay private-style fees at lower prices. Example - "+fpp["name"]+":",
      "Sesetengah hospital kerajaan ada Perkhidmatan Pesakit Bayar Penuh (FPP): anda pilih pakar dan bayar yuran gaya swasta pada harga lebih rendah. Contoh - "+fpp["name"]+":")}</p>
<ul class="fpp-list"><li>{x("Normal", "Normal")} <strong>{_rm(fpp["normal"][0])} – {_rm(fpp["normal"][1])}</strong></li>
<li>{x("Vacuum / forceps", "Vakum / forsep")} <strong>{_rm(fpp["assisted"][0])} – {_rm(fpp["assisted"][1])}</strong></li>
<li>{x("Caesarean", "Caesarean")} <strong>{_rm(fpp["csec"][0])} – {_rm(fpp["csec"][1])}</strong></li></ul>
<p class="small">{x("Estimates from the hospital's FPP brochure; bed RM160-180 and care RM100 a day.", "Anggaran daripada brosur FPP hospital; katil RM160-180 dan rawatan RM100 sehari.")} <a href="{esc(fpp["source_url"])}" target="_blank" rel="noopener">{x("Brochure (PDF)", "Brosur (PDF)")} ↗</a></p></aside>
</div>

<div class="dpanel" role="tabpanel" id="tp-deliv-uni" aria-labelledby="tb-deliv-uni" data-group="deliv" data-tab="uni">
{ico_list([
    ("🎓", x("University hospitals are half government, half private", "Hospital universiti separuh kerajaan, separuh swasta")),
    ("🛏️", x("Their normal wards charge low fixed fees", "Wad biasa mengenakan caj tetap yang rendah")),
    ("⭐", x("Some also have a private wing (for example HASA Executive): pay more for a single room and your own specialist",
            "Ada juga yang mempunyai wad swasta (contohnya HASA Executive): bayar lebih untuk bilik seorang dan pakar pilihan sendiri")),
])}
<div class="pgrid">{uni_cards}</div>
<details class="acc"><summary>{x("Other university hospitals (no prices online - call them)", "Hospital universiti lain (tiada harga dalam talian - hubungi mereka)")}</summary><ul>{ask}</ul></details>
</div>

<div class="dpanel" role="tabpanel" id="tp-deliv-private" aria-labelledby="tb-deliv-private" data-group="deliv" data-tab="private">
<p class="dp-intro">{x("Hospitals with prices on their own websites, cheapest first.", "Hospital yang menyiarkan harga di laman web sendiri, paling murah dahulu.")}
{x(f"Caesarean packages: {_rm(min(cs))} – {_rm(max(cs))}.", f"Pakej caesarean: {_rm(min(cs))} – {_rm(max(cs))}.") if cs else ""}</p>
{chips_html}
{sort_select(x, "hosp-list", [("normal:asc", "Normal: cheapest", "Normal: paling murah"),
                               ("normal:desc", "Normal: most expensive", "Normal: paling mahal"),
                               ("csec:asc", "Caesarean: cheapest", "Caesarean: paling murah"),
                               ("name:asc", "Name A-Z", "Nama A-Z"), ("state:asc", "State", "Negeri")])}
<div class="pgrid" id="hosp-list">{"".join(cards)}</div>
{priv_ask_html}
<details class="acc"><summary>{x("What packages usually don't include", "Apa yang biasanya tidak termasuk dalam pakej")}</summary><ul>
<li>{x("Epidural or other pain relief, induction of labour, and often vacuum or forceps.", "Epidural atau ubat tahan sakit lain, induksi bersalin, dan selalunya vakum atau forsep.")}</li>
<li>{x("Complications or an emergency caesarean - you're then charged normal hospital rates.", "Komplikasi atau caesarean kecemasan - anda akan dicaj kadar biasa hospital.")}</li>
<li>{x("Extra nights, and your baby's special care (for example jaundice treatment or the NICU).", "Malam tambahan, dan rawatan khas bayi (contohnya rawatan kuning atau NICU).")}</li>
<li>{x("At some hospitals, deliveries after office hours, at weekends or on public holidays.", "Di sesetengah hospital, bersalin selepas waktu pejabat, hujung minggu atau cuti umum.")}</li>
<li>{x("Many packages need a full deposit around week 36, and some need a few antenatal visits with their doctors first.", "Banyak pakej memerlukan deposit penuh sekitar minggu ke-36, dan ada yang memerlukan beberapa lawatan antenatal dengan doktor mereka dahulu.")}</li>
</ul></details>
</div>
{ad("in_content", x)}
<p><a class="btn ghost" href="hospital-bag.html">{x("Hospital bag checklist →", "Senarai beg hospital →")}</a> <a class="btn ghost" href="confinement-cost.html">{x("Confinement cost →", "Kos berpantang →")}</a></p>
"""
    gov_js = {"d": gov["delivery"], "w": gov["ward_per_day"], "t": gov["treatment_per_day"], "room": gov["room_c1"]}
    write_page(lang, "delivery-cost.html", x("Delivery cost & maternity packages in Malaysia: government, university & private hospitals", "Kos & pakej bersalin di Malaysia: hospital kerajaan, universiti & swasta"),
               x("How much giving birth costs in Malaysia: government hospital rates by ward class, FPP, university hospitals (UiTM, HCTM UKM) and private hospital maternity packages, from official price lists.",
                 "Berapa kos bersalin di Malaysia: kadar hospital kerajaan mengikut kelas wad, FPP, hospital universiti (UiTM, HCTM UKM) dan pakej bersalin hospital swasta, daripada senarai harga rasmi."),
               body, {"gov": gov_js})


def p_planning(lang):
    x = tr(lang)
    items = [
        ("folic", "Start folic acid about 3 months before you start trying for a baby, and keep taking it until the end of the first trimester",
         "Mula ambil asid folik lebih kurang 3 bulan sebelum mula mencuba untuk hamil, dan teruskan hingga akhir trimester pertama",
         "<strong>Why:</strong> it helps prevent spine and brain defects in the baby (KKM).<br>"
         "<strong>Dose:</strong> 400 micrograms (0.4 mg) a day (NHS).<br>"
         "<strong>Where:</strong> your klinik kesihatan's pre-pregnancy check, or a pharmacy such as Watsons or Guardian.<br>"
         "<strong>5 mg instead</strong>, from the klinik or a doctor, if:<br>"
         "• you have diabetes or epilepsy<br>• you have a blood condition such as thalassaemia<br>• you take HIV medicine<br>"
         "• you, your husband or a relative has a neural tube defect<br>• you had a pregnancy with a neural tube defect",
         "<strong>Kenapa:</strong> ia membantu mencegah kecacatan tulang belakang dan otak bayi (KKM).<br>"
         "<strong>Dos:</strong> 400 mikrogram (0.4 mg) sehari (NHS).<br>"
         "<strong>Di mana:</strong> klinik kesihatan semasa pemeriksaan prakehamilan, atau farmasi seperti Watsons atau Guardian.<br>"
         "<strong>Perlu 5 mg</strong>, diberi oleh klinik atau doktor, jika:<br>"
         "• anda menghidap diabetes atau epilepsi<br>• anda ada masalah darah seperti talasemia<br>• anda mengambil ubat HIV<br>"
         "• anda, suami atau saudara-mara ada kecacatan tiub neural<br>• anda pernah hamil dengan kecacatan tiub neural"),
        ("ppc", "Get a pre-pregnancy check (Penjagaan Prakehamilan) at your klinik kesihatan",
         "Buat pemeriksaan prakehamilan (Penjagaan Prakehamilan) di klinik kesihatan",
         "<strong>Especially important if you:</strong><br>• have diabetes or high blood pressure<br>• have heart, thyroid or kidney disease<br>• have epilepsy<br>• take long-term medicine",
         "<strong>Sangat penting jika anda:</strong><br>• menghidap diabetes atau darah tinggi<br>• ada penyakit jantung, tiroid atau buah pinggang<br>• menghidap epilepsi<br>• mengambil ubat jangka panjang"),
        ("meds", "Ask your doctor or pharmacist about every medicine and supplement you take - don't stop any on your own",
         "Tanya doktor atau ahli farmasi tentang setiap ubat dan suplemen yang anda ambil - jangan berhenti sendiri", "", ""),
        ("rubella", "Check you're protected against rubella (German measles)",
         "Pastikan anda dilindungi daripada rubela (campak Jerman)",
         "<strong>Need the vaccine?</strong> Have it before pregnancy.<br><strong>Then:</strong> your doctor will tell you how long to wait before trying.",
         "<strong>Perlu vaksin?</strong> Ambil sebelum hamil.<br><strong>Selepas itu:</strong> doktor akan memberitahu berapa lama perlu menunggu sebelum mencuba."),
        ("thal", "Know your thalassaemia carrier status - and your partner's", "Ketahui status pembawa talasemia anda - dan pasangan",
         "Thalassaemia is common in Malaysia.<br><strong>Both of you carriers?</strong> Ask your klinik about counselling before pregnancy.",
         "Talasemia biasa di Malaysia.<br><strong>Kedua-duanya pembawa?</strong> Tanya klinik tentang kaunseling sebelum hamil."),
        ("teeth", "See a dentist", "Jumpa doktor gigi", "", ""),
        ("weight", "Eat well, stay active and aim for a healthy weight", "Makan seimbang, kekal aktif dan capai berat badan sihat", "", ""),
        ("smoke", "Stop smoking, vaping and alcohol - and keep your home smoke-free", "Berhenti merokok, vape dan alkohol - dan pastikan rumah bebas asap rokok", "", ""),
        ("money", "Check your insurance or takaful: many plans only cover pregnancy after a waiting period",
         "Semak insurans atau takaful: banyak pelan hanya melindungi kehamilan selepas tempoh menunggu",
         "Also look at delivery costs.<br>Start a small savings fund.", "Lihat juga kos bersalin.<br>Mula simpanan kecil."),
    ]
    lis = "".join(
        f'<li><label class="check"><input type="checkbox" data-key="pl_{k}"> {esc(x(en, ms))}</label>{tip(x(te, tm), x, html_text=True) if te else ""}</li>'
        for k, en, ms, te, tm in items)
    body = f"""
<div data-store="tm_plan" data-progress="{x("{n} of {t} done", "{n} daripada {t} selesai")}" data-done="{x("All done - good luck!", "Semua selesai - semoga dipermudahkan!")}"></div>
{page_head(x, "📝", "t-plan", x("Before pregnancy", "Sebelum hamil"), x("Planning a pregnancy", "Persediaan sebelum hamil"),
           x("What to do in the months before you try for a baby.", "Perkara yang perlu dibuat beberapa bulan sebelum mencuba untuk hamil."))}
{tabbar(x, "pl", [("check", "✅", "Checklist", "Senarai semak", f"0 / {len(items)}", "before trying for a baby", "sebelum mencuba untuk hamil", True),
                    ("test", "🧪", "Test & signs", "Ujian & tanda", x("When to test?", "Bila boleh uji?"), "", "", False),
                    ("help", "💬", "Not pregnant yet?", "Belum hamil?", "LPPKN · KWSP", "", "", False)],
                prompt=x("Tap what you need:", "Pilih apa yang anda perlukan:"))}
<div class="dpanel" role="tabpanel" id="tp-pl-check" aria-labelledby="tb-pl-check" data-group="pl" data-tab="check">
<div class="bag-progress card"><div class="bp-top"><strong id="bag-progress" aria-live="polite"></strong><button type="button" class="link-btn muted" id="bag-reset" data-confirm="{x("Untick everything on this list?", "Buang semua tanda dalam senarai ini?")}" data-yes="{x("Untick all", "Buang tanda")}">{x("Untick everything", "Buang semua tanda")}</button></div>
<div class="progress"><span id="bag-bar" style="width:0%"></span></div></div>
<section class="card"><h2><span aria-hidden="true">✅</span> {x("Before trying for a baby", "Sebelum mencuba untuk hamil")}</h2><ul class="checklist">{lis}</ul></section>
<div class="tool-row">
  <a class="tool-card t-fert" href="fertility.html"><span class="tool-ico" aria-hidden="true">🌸</span><span><strong>{x("Fertile days", "Hari subur")}</strong><span class="muted">{x("Find your best days to try", "Cari hari terbaik untuk mencuba")}</span></span></a>
  <a class="tool-card t-deliv" href="delivery-cost.html"><span class="tool-ico" aria-hidden="true">🏥</span><span><strong>{x("Delivery cost", "Kos bersalin")}</strong><span class="muted">{x("Budget for the birth", "Bajet untuk bersalin")}</span></span></a>
</div>
</div>
<div class="dpanel" role="tabpanel" id="tp-pl-test" aria-labelledby="tb-pl-test" data-group="pl" data-tab="test">
<details class="acc" open><summary>{x("When can I take a pregnancy test?", "Bila boleh buat ujian kehamilan?")}</summary>
{ico_list([
    ("📅", x("Most home tests work from the day your period is due", "Kebanyakan ujian di rumah berkesan mulai hari haid dijangka")),
    ("➖", x("Too early can show a negative even if you're pregnant - period still not here? Test again a few days later", "Terlalu awal boleh menunjukkan negatif walaupun anda hamil - haid masih belum datang? Uji semula beberapa hari kemudian")),
    ("🧮", x("The fertile-days calculator shows when your next period is due", "Kalkulator hari subur menunjukkan bila haid seterusnya dijangka")),
])}</details>
<details class="acc" open><summary>{x("Early signs of pregnancy", "Tanda awal kehamilan")}</summary><ul>
<li>{x("A missed period", "Haid tidak datang")}</li><li>{x("Feeling sick or vomiting (morning sickness)", "Loya atau muntah (alahan)")}</li>
<li>{x("Sore or swollen breasts", "Payudara sakit atau membengkak")}</li><li>{x("Feeling very tired", "Sangat letih")}</li>
<li>{x("Needing to pee more often", "Kerap buang air kecil")}</li></ul>
<p class="small muted">{x("Once a test is positive, register at your klinik kesihatan for antenatal care as early as you can.", "Selepas ujian positif, daftar di klinik kesihatan untuk penjagaan antenatal secepat mungkin.")}</p></details>
</div>
<div class="dpanel" role="tabpanel" id="tp-pl-help" aria-labelledby="tb-pl-help" data-group="pl" data-tab="help">
<aside class="box note"><h2>{x("Not pregnant yet?", "Belum hamil lagi?")}</h2>
{ico_list([
    ("🩺", x("See a doctor after a year of trying - after 6 months if you're 35 or older, or sooner if your periods are irregular. Your klinik kesihatan can refer you", "Jumpa doktor selepas setahun mencuba - selepas 6 bulan jika berumur 35 tahun ke atas, atau lebih awal jika haid tidak teratur. Klinik kesihatan boleh merujuk anda")),
    ("🏛️", x("LPPKN subsidises IUI for eligible couples: both Malaysian, household income below RM10,000 a month, wife under 37", "LPPKN memberi subsidi IUI kepada pasangan layak: kedua-duanya warganegara, pendapatan isi rumah bawah RM10,000 sebulan, isteri bawah 37 tahun")
     + ' <a href="https://www.lppkn.gov.my/lppkngateway/frontend/web/index.php?r=portal/article2&amp;menu=46&amp;id=MzZWR0JhNFZJbU9lbjNIZU9Rc1E2QT09" target="_blank" rel="noopener">LPPKN ↗</a>'),
    ("🏦", x("EPF Akaun Sejahtera can pay for fertility treatment (IVF, IUI, ICSI)", "Akaun Sejahtera KWSP boleh digunakan untuk rawatan kesuburan (IVF, IUI, ICSI)")
     + ' <a href="https://www.kwsp.gov.my/en/member/healthcare/fertility" target="_blank" rel="noopener">KWSP ↗</a>'),
    ("🧾", x("IVF and IUI for you or your spouse count towards the medical expenses tax relief (up to RM10,000)", "Kos IVF dan IUI untuk anda atau pasangan boleh dituntut di bawah pelepasan cukai perbelanjaan perubatan (sehingga RM10,000)")),
])}
<p><a class="btn" href="ivf.html">{x("IVF guide: steps, cost & centres →", "Panduan IVF: langkah, kos & pusat rawatan →")}</a></p></aside>
</div>
{ad("in_content", x)}
<p class="small muted">{x("Sources: KKM Pre-pregnancy Care guideline (Dec 2023), LPPKN, KWSP and LHDN websites, checked November 2026; MyGOV pre-pregnancy health page and NHS (folic acid dose), checked December 2026. General information only - follow your doctor's advice.",
                          "Sumber: Garis Panduan Perkhidmatan Prakehamilan KKM (Dis 2023), laman LPPKN, KWSP dan LHDN, disemak November 2026; laman kesihatan prakehamilan MyGOV dan NHS (dos asid folik), disemak Disember 2026. Maklumat umum sahaja - ikut nasihat doktor anda.")}</p>
"""
    write_page(lang, "planning.html", x("Planning a pregnancy: checklist for Malaysian mums", "Persediaan sebelum hamil: senarai semak"),
               x("Before you try for a baby: folic acid, pre-pregnancy check at the klinik kesihatan, rubella and thalassaemia, when to test, and fertility help from LPPKN and EPF.",
                 "Sebelum mencuba untuk hamil: asid folik, pemeriksaan prakehamilan di klinik kesihatan, rubela dan talasemia, bila boleh uji, dan bantuan kesuburan LPPKN dan KWSP."),
               body)


def p_ivf(lang):
    """IVF & fertility treatment (8 Dec 2026). Facts + sources: content/ivf.py docstring; places and prices: site-data/ivf.json
    (prices only from each centre's OWN website - owner's rule of 26 Nov 2026; directories are for discovery only)."""
    x = tr(lang)
    with open(os.path.join(HERE, "site-data", "ivf.json"), encoding="utf-8") as f:
        D = json.load(f)
    today_iso = TODAY.isoformat()
    priv = sorted(D["private"], key=lambda c: (c["price_from_rm"], c["name"]))
    active = [c for c in priv if c.get("valid_until", today_iso) >= today_iso]
    one = [c["price_from_rm"] for c in active if not c.get("multi_cycle")]
    lo, hi = (min(one), max(one)) if one else (0, 0)

    def fold_list(rows):
        return "<ul>" + "".join(f"<li>{esc(x(en, ms))}</li>" for en, ms in rows) + "</ul>"

    # --- what ---
    treat_cards = "".join(
        f'<div class="ivf-t"><h3><span aria-hidden="true">{ico}</span> {esc(x(ne, nm))}</h3><p>{esc(x(we, wm))}</p>'
        f'<p class="small muted"><strong>{x("When it's used", "Bila digunakan")}:</strong> {esc(x(fe, fm))}</p></div>'
        for ico, ne, nm, we, wm, fe, fm in ivf.TREATMENTS)
    succ_rows = "".join(f'<tr><td>{a}</td><td><strong>{p}%</strong></td><td>{b}%</td></tr>' for a, p, b in ivf.SUCCESS)
    rel = D.get("religion", {})
    rel_html = ""
    if rel:
        rel_html = (f'<section class="card" id="hukum"><h2><span aria-hidden="true">☪️</span> {x("Is IVF allowed in Islam?", "Adakah IVF dibenarkan dalam Islam?")}</h2>'
                    + ico_list([(i, esc(x(e, m))) for i, e, m in rel["rows"]])
                    + f'<p class="small muted">{x("Source", "Sumber")}: <a href="{esc(rel["url"])}" target="_blank" rel="noopener">{esc(x(*rel["label"]))}</a></p></section>')
    what = f"""
<section class="card"><h2><span aria-hidden="true">🧫</span> {x("What is IVF?", "Apa itu IVF?")}</h2>
<p>{x("IVF (in vitro fertilisation) means the egg and sperm meet outside the body, in a lab. The embryo that forms is put back in the womb to grow. In Malay it's often called <em>bayi tabung uji</em>.",
      "IVF (persenyawaan in vitro) bermaksud telur dan sperma bertemu di luar badan, di makmal. Embrio yang terbentuk dimasukkan semula ke dalam rahim untuk membesar. Ia juga dikenali sebagai <em>bayi tabung uji</em>.")}</p>
<div class="ivf-tgrid">{treat_cards}</div></section>
<section class="card"><h2><span aria-hidden="true">📊</span> {x("What are the chances?", "Berapa peluang berjaya?")}</h2>
<p>{x("Age matters most. UK figures for one fresh embryo put back, using the woman's own eggs:", "Umur paling penting. Angka UK bagi satu embrio segar yang dimasukkan, menggunakan telur wanita itu sendiri:")}</p>
<table class="ivf-succ"><thead><tr><th>{x("Woman's age", "Umur wanita")}</th><th>{x("Pregnant", "Hamil")}</th><th>{x("Baby born", "Bayi lahir")}</th></tr></thead><tbody>{succ_rows}</tbody></table>
<p class="small muted">{x("HFEA (UK fertility regulator), 2022 data. Malaysian clinics' results differ - ask each clinic for its own figures for your age. Many couples need more than one try.",
                          "HFEA (badan kawal selia kesuburan UK), data 2022. Keputusan klinik di Malaysia berbeza - minta angka klinik itu sendiri untuk umur anda. Ramai pasangan memerlukan lebih daripada satu percubaan.")}</p></section>
{rel_html}"""

    # --- when & why ---
    suits_cards = "".join(
        f'<div class="ivf-t"><h3><span aria-hidden="true">{ico}</span> {esc(x(se, sm))}</h3>'
        + '<ul>' + "".join(f'<li>{esc(x(en, ms))}</li>' for en, ms in points) + '</ul></div>'
        for ico, se, sm, points in ivf.SUITS)
    when = f"""
<section class="card"><h2><span aria-hidden="true">🩺</span> {x("When to see a doctor", "Bila perlu jumpa doktor")}</h2>
{ico_list([(i, esc(x(e, m))) for i, e, m in ivf.WHEN])}
<p class="small">{x("Around 1 in 7 couples have trouble getting pregnant. More than 8 in 10 couples, where the wife is under 40, get pregnant naturally within a year.",
                   "Lebih kurang 1 daripada 7 pasangan sukar hamil. Lebih 8 daripada 10 pasangan, yang isterinya berumur bawah 40 tahun, hamil secara semula jadi dalam masa setahun.")}</p></section>
<section class="card"><h2><span aria-hidden="true">❓</span> {x("Why it happens", "Kenapa ia berlaku")}</h2>
{ico_list([(i, esc(x(e, m))) for i, e, m in ivf.CAUSES])}
<p class="small">{x("The cause can be with the husband or the wife, or both.", "Puncanya boleh pada suami atau isteri, atau kedua-duanya.")}</p></section>
<section class="card" id="sesuai"><h2><span aria-hidden="true">🎯</span> {x("Which treatment suits us?", "Rawatan mana yang sesuai untuk kami?")}</h2>
<p>{x("It depends on the cause, so tests for both of you come first. The usual first choice for each situation:", "Ia bergantung pada punca, jadi ujian untuk suami dan isteri dibuat dahulu. Pilihan biasa bagi setiap keadaan:")}</p>
<div class="ivf-tgrid">{suits_cards}</div>
<p class="small muted">{x("From the UK's NICE fertility guideline (March 2026) and the NHS. Every couple is different and Malaysian clinics may suggest another order - ask your doctor why they recommend a treatment, and what your chance of success is with it.",
                          "Berdasarkan garis panduan kesuburan NICE UK (Mac 2026) dan NHS. Setiap pasangan berbeza dan klinik di Malaysia mungkin mencadangkan susunan lain - tanya doktor kenapa rawatan itu dicadangkan, dan berapa peluang anda berjaya dengannya.")}</p></section>
<section class="card"><h2><span aria-hidden="true">🧭</span> {x("The usual path in Malaysia", "Laluan biasa di Malaysia")}</h2>
{tl_list([
    ("🏥", x("Start", "Mula"), esc(x("Your klinik kesihatan or a GP: basic checks, then a referral letter to a hospital fertility or O&G clinic", "Klinik kesihatan atau klinik swasta: pemeriksaan asas, kemudian surat rujukan ke klinik kesuburan atau O&G hospital"))),
    ("🔎", x("Tests", "Ujian"), esc(x("Find the cause: hormone tests, a scan, a tube test for you and a semen test for your husband", "Cari punca: ujian hormon, imbasan, ujian tiub falopio untuk anda dan ujian air mani untuk suami"))),
    ("💊", x("Simpler first", "Yang ringkas dahulu"), esc(x("Depending on the cause: medicine to help you ovulate, an operation, or IUI", "Bergantung pada punca: ubat untuk membantu ovulasi, pembedahan, atau IUI"))),
    ("🧫", "IVF", esc(x("If those are unlikely to work or haven't worked - in a government, university or private centre (see the other tabs)", "Jika cara itu tidak sesuai atau tidak berjaya - di pusat kerajaan, universiti atau swasta (lihat tab lain)"))),
])}
<p class="small muted">{x("Not every couple goes through every step - your doctor may suggest IVF straight away, for example for blocked tubes.", "Tidak semua pasangan melalui setiap langkah - doktor mungkin mencadangkan IVF terus, contohnya bagi tiub tersumbat.")}</p></section>"""

    # --- steps ---
    urgent = (f'<aside class="box danger"><h2>{x("During or after treatment, call your clinic straight away if you have:", "Semasa atau selepas rawatan, hubungi klinik anda segera jika anda mengalami:")}</h2>'
              + fold_list(ivf.URGENT_CLINIC)
              + f'<p><strong>{x("Go to the emergency department or call 999 if you have:", "Pergi ke unit kecemasan atau hubungi 999 jika anda mengalami:")}</strong></p>'
              + fold_list(ivf.URGENT_999)
              + f'<p class="small">{x("These can be signs of OHSS or an ectopic pregnancy.", "Ini boleh menjadi tanda OHSS atau kehamilan luar rahim.")}</p></aside>')
    steps = f"""
<section class="card"><h2><span aria-hidden="true">👣</span> {x("One IVF cycle, step by step", "Satu kitaran IVF, langkah demi langkah")}</h2>
<p class="small">{x("A full cycle takes about 3 to 6 weeks. Your clinic's plan may differ a little.", "Satu kitaran penuh mengambil masa lebih kurang 3 hingga 6 minggu. Pelan klinik anda mungkin sedikit berbeza.")}</p>
{tl_list([(i, esc(x(we, wm)), esc(x(e, m))) for i, we, wm, e, m in ivf.STEPS])}</section>
<section class="card"><h2><span aria-hidden="true">⚠️</span> {x("Risks to know", "Risiko yang perlu diketahui")}</h2>
<p class="small">{x("IVF is generally safe and most women have no problems. But:", "IVF secara umumnya selamat dan kebanyakan wanita tidak mengalami masalah. Tetapi:")}</p>
{ico_list([(i, esc(x(e, m))) for i, e, m in ivf.RISKS])}</section>
{urgent}
<section class="card"><h2><span aria-hidden="true">💛</span> {x("Look after your feelings too", "Jaga emosi anda juga")}</h2>
{ico_list([
    ("🗣️", esc(x("IVF can be hard on both of you, whatever the result. Ask your clinic about counselling - it's recommended for everyone having IVF", "IVF boleh memenatkan emosi suami isteri, apa pun keputusannya. Tanya klinik tentang kaunseling - ia disyorkan untuk semua yang menjalani IVF"))),
    ("📞", x("Need to talk now? Talian HEAL 15555 (Ministry of Health)", "Perlu bercakap sekarang? Talian HEAL 15555 (Kementerian Kesihatan)")),
])}</section>"""

    # --- government & university ---
    def place_card(c, kind, ico):
        price = c.get("price_html_en") and x(c["price_html_en"], c["price_html_ms"]) or (
            ((x("from ", "dari ") if c.get("from") else "") + _rm(c["price_from_rm"])) if c.get("price_from_rm") else x("ask the hospital", "tanya hospital"))
        body_ = (pc_detail(x, c, note="what")
                 + f'<p class="pc-actions"><a class="btn" href="{esc(c["source_url"])}" target="_blank" rel="noopener">{esc(x(*c.get("link", ["Official page", "Laman rasmi"])))} ↗</a>'
                   f'<span class="small muted">{x("checked", "disemak")} {_dmy(c["checked"], lang)}</span></p>')
        return pcard(x, kind, ico, c["name"], c["state"], esc(x(c.get("meta_en", ""), c.get("meta_ms", ""))), price, body_, state=c["state"])
    gov_cards = "".join(place_card(c, x(*c.get("kind", ["Government", "Kerajaan"])), c.get("ico", "🏛️")) for c in D["gov"])
    gov_tab = f"""
{ico_list([(i, esc(x(e, m))) for i, e, m in D["gov_intro"]])}
<div class="pgrid">{gov_cards}</div>
{('<details class="acc"><summary>' + x("Other university fertility services", "Perkhidmatan kesuburan di hospital universiti lain") + '</summary><ul>'
  + "".join(f'<li><a href="{esc(u["url"])}" target="_blank" rel="noopener">{esc(u["name"])}</a> <span class="muted">· {esc(u["state"])}</span><br>{esc(x(*u["note"]))}</li>' for u in D.get("gov_ask", []))
  + '</ul></details>') if D.get("gov_ask") else ""}"""

    # --- private ---
    states = sorted({c["state"] for c in priv} | {u["state"] for u in D.get("private_ask", [])})  # like the confinement page: no-price-only states get a chip too
    cards = []
    for c in priv:
        ended = c.get("valid_until") and today_iso > c["valid_until"]
        frm = x("from ", "dari ") if c.get("from", True) else ""
        valid = (f' · {x("offer ends", "tawaran tamat")} {_dmy(c["valid_until"], lang)}' if c.get("valid_until") and not ended else "")
        rows = "".join(f'<div>{esc(x(*r[0]))}<strong>{esc(x(*r[1])) if isinstance(r[1], list) else esc(r[1]) if isinstance(r[1], str) else _rm(r[1])}</strong></div>'
                       for r in c.get("rows", []))
        body_ = ((f'<div class="pc-rows">{rows}</div>' if rows else "")
                 + pc_detail(x, c, note="what")
                 + (f'<p class="hosp-ended">{x("The advertised offer period has ended. Ask for the current price.", "Tempoh tawaran yang diiklankan telah tamat. Tanya harga semasa.")}</p>' if ended else "")
                 + f'<p class="pc-actions"><a class="btn" href="{esc(c["source_url"])}" target="_blank" rel="noopener">{x("Centre page", "Laman pusat")} ↗</a>'
                   f'<span class="small muted">{x("checked", "disemak")} {_dmy(c["checked"], lang)}{valid}</span></p>')
        price = f'{esc(c.get("type", "IVF"))} {frm}{_rm(c["price_from_rm"])}'
        if ended:
            price = f'{x("Previous offer", "Tawaran terdahulu")}<small>{price}</small>'
        sort = {"price": c["price_from_rm"], "name": c["name"].lower(), "state": c["state"].lower()}
        cards.append(pcard(x, x(*c.get("kind", ["Private centre", "Pusat swasta"])), "🧫", c["name"], c.get("area", c["state"]),
                           esc(x(c.get("meta_en", ""), c.get("meta_ms", ""))), price, body_, state=c["state"], sort=sort))
    pask = D.get("private_ask", [])
    ask_html = ""
    if pask:
        lis = "".join(f'<li data-state="{esc(u["state"])}"><a href="{esc(u["url"])}" target="_blank" rel="noopener">{esc(u["name"])}</a> <span class="muted">· {esc(u["state"])}</span></li>' for u in pask)
        ask_html = (f'<details class="acc" id="ivf-ask"><summary>{x(f"{len(pask)} more centres with no price online - call them", f"{len(pask)} lagi pusat tanpa harga dalam talian - hubungi mereka")}</summary><ul>{lis}</ul></details>')
    chips = state_chips(x, "ivf-list", states).replace('data-for="ivf-list"', 'data-for="ivf-list" data-ask="ivf-ask"')
    priv_tab = f"""
<p class="dp-intro">{x("Centres that publish a price on their own website, cheapest first. A starting price is rarely the whole bill - see what to ask below.",
                       "Pusat yang menyiarkan harga di laman web sendiri, paling murah dahulu. Harga permulaan jarang merupakan jumlah keseluruhan bil - lihat soalan untuk ditanya di bawah.")}</p>
{chips}
{sort_select(x, "ivf-list", [("price:asc", "Cheapest", "Paling murah"), ("price:desc", "Most expensive", "Paling mahal"), ("name:asc", "Name A-Z", "Nama A-Z"), ("state:asc", "State", "Negeri")])}
<div class="pgrid" id="ivf-list">{"".join(cards)}</div>
{ask_html}
<section class="card"><h2><span aria-hidden="true">📝</span> {x("Ask before you pay", "Tanya sebelum membayar")}</h2>
{ico_list([("✅", esc(x(e, m))) for e, m in ivf.ASK_CLINIC])}</section>"""

    # --- money help --- (label/url may be [en, ms] so each language links to its own official page)
    def _lx(v):
        return x(*v) if isinstance(v, list) else v
    help_tab = f"""
{ico_list([(i, x(e, m) + (f' <a href="{esc(_lx(u))}" target="_blank" rel="noopener">{esc(_lx(lbl))} ↗</a>' if u else "")) for i, e, m, lbl, u in D["help"]])}
<p class="small muted">{x("Rules change every year - check the official page before you apply or claim.", "Peraturan berubah setiap tahun - semak laman rasmi sebelum memohon atau menuntut.")}</p>"""

    tabs = tabbar(x, "ivf", [
        ("what", "🧫", "What is it", "Apa itu", x("IVF · ICSI · IUI", "IVF · ICSI · IUI"), "", "", False),
        ("when", "🩺", "When & why", "Bila & kenapa", x("See a doctor?", "Perlu jumpa doktor?"), "", "", False),
        ("steps", "👣", "Steps", "Langkah", x("3-6 weeks", "3-6 minggu"), "one cycle", "satu kitaran", False),
        ("gov", "🏛️", "Government", "Kerajaan", esc(x(*D["gov_tab_big"])), *D["gov_tab_small"], False),
        ("private", "🏥", "Private", "Swasta", (f'{_rm(lo)} – {_rm(hi)}' if one else ""), f"{len(active)} centres", f"{len(active)} pusat", False),
        ("help", "💵", "Help with cost", "Bantuan kos", "KWSP · LPPKN", "tax relief", "pelepasan cukai", False),
    ], hash_ok=True, prompt=x("Tap what you need:", "Pilih apa yang anda perlukan:"))

    body = f"""
{page_head(x, "🧫", "t-plan", x("Before pregnancy", "Sebelum hamil"), x("IVF & fertility treatment", "IVF & rawatan kesuburan"),
           x("What IVF is, when to get help, the steps, and what it costs in Malaysia - government, university and private.",
             "Apa itu IVF, bila perlu mendapatkan bantuan, langkah-langkahnya, dan kosnya di Malaysia - kerajaan, universiti dan swasta."),
           extra=tip(x("General information, checked on official and centres' own websites in December 2026. Prices change and every couple's treatment is different - your doctor decides what suits you.",
                       "Maklumat umum, disemak di laman rasmi dan laman pusat sendiri pada Disember 2026. Harga boleh berubah dan rawatan setiap pasangan berbeza - doktor akan menentukan yang sesuai untuk anda."), x))}
{tabs}
{tabpanel("ivf", "what", what)}
{tabpanel("ivf", "when", when)}
{tabpanel("ivf", "steps", steps)}
{tabpanel("ivf", "gov", gov_tab)}
{tabpanel("ivf", "private", priv_tab)}
{tabpanel("ivf", "help", help_tab)}
{ad("in_content", x)}
{src_line(x, [("NHS: IVF", ivf.NHS_IVF), ("NHS: IUI", ivf.NHS_IUI), (x("NHS: infertility", "NHS: masalah kesuburan"), ivf.NHS_INFERTILITY),
              ("HFEA: ICSI", ivf.HFEA_ICSI), (x("HFEA: risks", "HFEA: risiko"), ivf.HFEA_RISKS), (x("HFEA: key facts", "HFEA: fakta utama"), ivf.HFEA_FACTS),
              (x("NICE: fertility guideline (2026)", "NICE: garis panduan kesuburan (2026)"), ivf.NICE_NG257)]
             + [(x(*s["label"]), s["url"]) for s in D.get("sources", [])])}
<p><a class="btn ghost" href="planning.html">{x("Planning checklist →", "Senarai persediaan hamil →")}</a> <a class="btn ghost" href="fertility.html">{x("Fertile days →", "Hari subur →")}</a></p>
"""
    write_page(lang, "ivf.html", x("IVF in Malaysia: cost, centres, steps & when to get help", "IVF di Malaysia: kos, pusat rawatan, langkah & bila perlu bantuan"),
               x("IVF, ICSI and IUI in Malaysia: when to see a doctor, how treatment works, KKM referrals, private centre prices, KWSP, LPPKN and tax relief.",
                 "IVF, ICSI dan IUI di Malaysia: bila jumpa doktor, langkah rawatan, rujukan KKM, caj pusat swasta, KWSP, LPPKN dan pelepasan cukai."),
               body)


def p_feedback(lang):
    x = tr(lang)
    url = config.FEEDBACK_FORM_URL
    body = f"""
{page_head(x, "💬", "t-home", x("Feedback", "Maklum balas"), x("Help us improve", "Bantu kami menambah baik"))}
<p class="muted">{x("Something missing, wrong or confusing? Tell us - every idea is read. Please don't share medical details here.",
                   "Ada yang tiada, salah atau mengelirukan? Beritahu kami - setiap cadangan dibaca. Jangan kongsi butiran perubatan di sini.")}</p>
<div class="form-frame"><iframe src="{esc(url)}?embedded=true" title="{x("Feedback form", "Borang cadangan")}">{x("Loading...", "Memuatkan...")}</iframe></div>
<p class="small muted">{x("Form not showing?", "Borang tidak keluar?")} <a href="{esc(url)}" target="_blank" rel="noopener">{x("Open it in a new tab", "Buka dalam tab baharu")} ↗</a></p>
"""
    write_page(lang, "feedback.html", x("Help us improve", "Bantu kami menambah baik"),
               x("Send ideas to improve this free pregnancy and pantang site.", "Hantar cadangan untuk menambah baik laman kehamilan dan pantang percuma ini."),
               body)


HOME_MYTH_PAGES = [  # (function, page#myths, stage) - feeds the home 'Myth or fact?' card; stage picks which come first
    ("fertility_myths", "fertility.html#myths", "before"),
    ("pregnancy_myths", "healthy-pregnancy.html#myths", "preg"), ("birth_myths", "birth.html#myths", "preg"),
    ("pantang_myths", "pantang.html#myths", "new"), ("breastfeeding_myths", "breastmilk.html#myths", "new"),
    ("newborn_myths", "newborn-care.html#myths", "new"), ("recovery_myths", "recovery.html#myths", "new"),
    ("feelings_myths", "feelings.html#myths", "new"), ("vaccine_myths", "vaccines.html#myths", "new"),
    ("babyhealth_myths", "baby-health.html#myths", "kids"), ("illness_myths", "illnesses.html#myths", "kids"),
    ("growth_myths", "growth.html#myths", "kids"), ("solids_myths", "solids.html#myths", "kids"),
    ("safety_myths", "safety.html#myths", "kids"),
]


def first_sentences(text, min_len=70):
    """The first sentence of a myth answer (two if the first is very short), skipping abbreviations like 'e.g.'."""
    for m in re.finditer(r"(\S+?)([.!?])\s+(?=[A-Z0-9(‘“'\"])", text):
        w = m.group(1).lower()
        if w in _TIP_ABBR or len(w) == 1:
            continue
        if m.end() >= min_len:
            return text[:m.end()].strip()
    return text.strip()


def home_myths(lang):
    """[icon, verdict, belief, short answer, page#myths, stage] for every quoted belief on the myth cards (not the 'do this' rows)."""
    global _PETUA_CAPTURE
    x = tr(lang)
    out = []
    for fn, href, stage in HOME_MYTH_PAGES:
        _PETUA_CAPTURE = []
        try:
            globals()[fn](x)
            rows = _PETUA_CAPTURE
        finally:
            _PETUA_CAPTURE = None
        for ico, v, t, b, _keys in rows:
            if v == "yes" or not t.startswith("'"):
                continue
            out.append([ico, v, "“" + t.strip("'") + "”", first_sentences(b), href, stage])
    return out


def wk_short(size, lang):
    """'a calamansi lime (limau kasturi)' -> 'limau kasturi'; 'sebiji nanas' -> 'nanas' (week strip labels)."""
    s = size.split(" - ")[0]
    m = re.search(r"\(([^)]+)\)", s)
    if m:
        return m.group(1)
    return re.sub(r"^(a|an|sebiji|sebatang|setongkol)\s+", "", s)


def p_home(lang):
    x = tr(lang)
    weeks_js = {n: [wk.W[n][0], wk.get(n, lang)["size"], wk.get(n, lang)["length"], wk.get(n, lang)["weight"], wk.get(n, lang)["todo"]] for n in wk.W}
    tools = [
        ("weeks/index.html", "📅", "Week by week", "Minggu demi minggu", "Baby's size and growth", "Saiz dan perkembangan bayi", "t-weeks"),
        ("pantang.html", "🍲", "Pantang planner", "Perancang pantang", "Your dated timeline", "Jadual bertarikh anda", "t-pantang"),
        ("confinement-cost.html", "💰", "Confinement cost", "Kos berpantang", "Compare centres & nannies", "Banding pusat & pengasuh", "t-cost"),
        ("hospital-bag.html", "👜", "Hospital bag", "Beg hospital", "What to pack", "Apa yang perlu dibawa", "t-bag"),
        ("leave.html", "🗓️", "Maternity leave", "Cuti bersalin", "98 + 7 days, worked out", "98 + 7 hari, dikira", "t-leave"),
        ("prices.html", "🍼", "Milk, diapers & essentials", "Harga barang keperluan", "Cheapest shops near you", "Kedai termurah berhampiran", "t-prices"),
        ("nursery.html", "🧸", "Taska & tadika", "Taska & tadika", "Childcare near you", "Penjagaan anak berhampiran", "t-nursery"),
    ]
    desc = GUIDE_DESC
    # record book card (3 Dec 2026): New mum after the vaccine dates, Mum & kids after growth (the book runs to age 6)
    record_after = {"vaccines.html", "growth.html"}
    record_card = (f'<a class="tool-card t-klinik" href="klinik.html#record-book"><span class="tool-ico" aria-hidden="true">📘</span>'
                   f'<span><strong>{x("Baby&#39;s health record book", "Buku rekod kesihatan bayi")}</strong>'
                   f'<span class="muted">{x("What&#39;s inside & check-ups to age 6", "Isi buku & jadual pemeriksaan hingga 6 tahun")}</span></span></a>')
    stages, cur_stage = [], None
    for h, en, ms, ico, cls in NAV:
        if h.startswith("#"):
            cur_stage = [h[1:], ico, x(en, ms), []]
            stages.append(cur_stage)
        elif cur_stage:
            de, dm = desc.get(h, ("", ""))
            cur_stage[3].append(f'<a class="tool-card {cls}" href="{h}"><span class="tool-ico" aria-hidden="true">{ico}</span>'
                                f'<span><strong>{esc(x(en, ms))}</strong><span class="muted">{esc(x(de, dm))}</span></span></a>')
            if h in record_after:  # home-only card for the record book (klinik.html sits at the top of the menu, in no stage)
                cur_stage[3].append(record_card)
    stage_sub = {"before": x("Fertile days, tests, planning", "Hari subur, ujian, persediaan"),
                 "preg": x("Week by week, check-ups, birth", "Minggu demi minggu, pemeriksaan, bersalin"),
                 "new": x("Pantang, feeding, vaccines", "Pantang, penyusuan, vaksin"),
                 "kids": x("Growth, illness, taska", "Tumbesaran, penyakit, taska")}
    # 4 big stage tiles (owner, 4 Dec 2026): each opens or closes its own list of guides below the tiles
    stage_tabs = "".join(f'<button type="button" class="stage-tab hm-st st-{k}" data-stage="{k}" aria-expanded="false" aria-controls="stage-{k}">'
                         f'<span class="hm-st-e" aria-hidden="true">{ic}</span><span class="hm-st-t">{esc(lbl)}</span>'
                         f'<span class="hm-st-s">{esc(stage_sub.get(k, ""))}</span></button>'
                         for k, ic, lbl, _ in stages)
    week_tiles = "".join(f'<a class="hm-wk" href="weeks/{n}.html" data-week="{n}"><span class="hm-wk-e" aria-hidden="true">{wk.W[n][0]}</span>'
                         f'<b>{x("Week", "Minggu")} {n}</b><small>{esc(wk_short(wk.get(n, lang)["size"], lang))}</small></a>'
                         for n in range(4, 41))
    top_tools = [("weeks/index.html", "📅", "t-weeks", x("Week by week", "Minggu demi minggu"), x("Baby's size & growth", "Saiz & perkembangan bayi")),
                 ("pantang.html", "🍲", "t-pantang", x("Pantang planner", "Perancang pantang"), x("Your dated timeline", "Jadual bertarikh anda")),
                 ("confinement-cost.html", "💰", "t-cost", x("Confinement cost", "Kos berpantang"), x("Compare centres & nannies", "Banding pusat & pengasuh")),
                 ("hospital-bag.html", "👜", "t-bag", x("Hospital bag", "Beg hospital"), x("Tick as you pack", "Tanda semasa mengemas")),
                 ("prices.html", "🍼", "t-prices", x("Milk & diaper prices", "Harga susu & lampin"), x("Cheapest shops near you", "Kedai termurah berhampiran")),
                 ("names.html", "✨", "t-names", x("Baby names", "Nama bayi"), x("From every Malaysian community", "Daripada pelbagai kaum di Malaysia"))]
    tool_tiles = "".join(f'<a class="hm-tool {c}" href="{h}"><span class="hm-tool-ic" aria-hidden="true">{i}</span><b>{esc(t)}</b><small>{esc(d)}</small></a>'
                         for h, i, c, t, d in top_tools)
    bag_total = sum(len(items) for _en, _ms, items in BAG)
    ante_items = [[k, a, b, ico, x(en, ms), x(te, tm), ln] for k, a, b, ico, en, ms, te, tm, ln in tp.ANTENATAL]
    forum_card = (f'''<a class="tool-card t-forum home-forum" href="forum.html"><span class="tool-ico" aria-hidden="true">💬</span>
<span><strong>{x("Ask other mums", "Tanya ibu-ibu")}</strong><span class="muted">{x("Questions about pregnancy, pantang or your baby? Ask other mums and vote for the most helpful answers.",
                                                                                     "Ada soalan tentang kehamilan, pantang atau bayi? Tanya ibu-ibu lain dan undi jawapan yang paling membantu.")}</span></span></a>'''
                  if config.FORUM_SUPABASE_URL and config.FORUM_SUPABASE_KEY else "")
    stage_panels = "".join(f'<div class="stage-panel tools" id="stage-{k}" data-stage="{k}" hidden>{"".join(cs)}</div>' for k, ic, lbl, cs in stages)
    asks = (f'''<section class="hm-sec" id="hm-asks">
  <div class="hm-sh"><h2 class="hm-h">{x("Mums are asking", "Soalan ibu-ibu")}</h2><a href="forum.html">{x("Ask yours", "Tanya soalan anda")} →</a></div>
  <ul class="hm-qs" id="hm-qs" hidden></ul>
  {forum_card}
</section>''' if forum_card else "")
    # "Install the app" card (config.INSTALL_BUTTON). app.js shows it only on phones that can install, and hides it
    # for 60 days after "Not now".
    sn = esc(config.SITE_NAME)
    install_card = (f'''<section class="hm-sec" id="hm-install" data-install hidden>
  <div class="card inst-card">
    <span class="inst-ico" aria-hidden="true">📲</span>
    <div class="inst-txt"><b>{x(f"Keep {sn} on your home screen", f"Simpan {sn} di skrin utama telefon")}</b>
      <span class="muted">{x("Opens like an app - no app store, no sign-up. Your saved dates stay on your phone.",
                             "Dibuka macam aplikasi - tanpa kedai aplikasi, tanpa daftar. Tarikh yang anda simpan kekal dalam telefon.")}</span></div>
    <div class="inst-act"><button type="button" class="btn" data-install-go>{x("Install", "Pasang")}</button>
      <button type="button" class="link-btn muted" data-install-later>{x("Not now", "Nanti dulu")}</button></div>
  </div>
</section>''' if config.INSTALL_BUTTON else "")
    body = f"""
<section id="hm-today" class="hm-today-wrap" aria-live="polite" hidden></section>
<section class="hero2 hm-hero" id="hm-hero">
  <div class="hero-text">
    <h1>{x("Your pregnancy &amp; <span class=\"hl\">pantang</span> companion", "Teman kehamilan &amp; <span class=\"hl\">berpantang</span> anda")}</h1>
    <p class="lead">{x("Week by week, pantang, costs and prices - free, in English &amp; BM, no sign-up.",
                       "Minggu demi minggu, pantang, kos dan harga - percuma, dalam BM &amp; English, tanpa daftar.")}</p>
    <div class="due-box" id="due-tool">
      <div class="due-top">
        <span class="due-q">{x("Which week am I?", "Minggu ke berapa saya?")}</span>
        {tip(x("Your date is saved only on this phone. No sign-up.", "Tarikh anda disimpan dalam telefon ini sahaja. Tiada pendaftaran."), x)}
      </div>
      <p class="due-ask"><label id="due-label" for="due-input" data-due="{x("When is your due date?", "Bila tarikh jangkaan bersalin anda?")}" data-lmp="{x("When did your last period start?", "Bila hari pertama haid terakhir anda?")}">{x("When is your due date?", "Bila tarikh jangkaan bersalin anda?")}</label>
        <small id="due-hint">{x("The date your baby is expected, as given by your clinic or doctor.", "Tarikh bayi dijangka lahir, seperti yang diberi oleh klinik atau doktor.")}</small></p>
      <div class="due-row">
        <input type="date" id="due-input">
        <button type="button" class="btn" id="due-go">{x("Show my week", "Tunjuk minggu saya")}</button>
      </div>
      <p class="hm-mode"><button type="button" class="link-btn" id="due-mode" aria-pressed="false">{x("Don't know your due date? Use your last period instead", "Tak tahu tarikh jangkaan? Guna haid terakhir")}</button></p>
      <div id="due-lmp-hint" hidden>{lmp_hint(x, "fertility.html#day1")}</div>
    </div>
    <div id="due-result" aria-live="polite"></div>
  </div>
  <div class="hero-visual">{HERO_SVG}</div>
</section>
<section class="stages hm-stages">
  <h2 class="hm-h">{x("Where are you now?", "Anda di peringkat mana sekarang?")}</h2>
  <div class="hm-stage-grid">{stage_tabs}</div>
  {stage_panels}
</section>
<section class="hm-sec">
  <div class="hm-sh"><h2 class="hm-h">{x("How big is baby this week?", "Sebesar mana bayi minggu ini?")}</h2><a href="weeks/index.html">{x("All weeks", "Semua minggu")} →</a></div>
  <div class="hm-weeks" id="hm-weeks">{week_tiles}</div>
</section>
<section class="hm-sec" id="hm-tools">
  <h2 class="hm-h">{x("Most-used tools", "Alat paling popular")}</h2>
  <div class="hm-tools">{tool_tiles}</div>
</section>
{install_card}
<section class="hm-sec" id="hm-myth-sec" hidden>
  <div class="hm-sh"><h2 class="hm-h">{x("Myth or fact?", "Mitos atau fakta?")}</h2><a id="hm-myth-more" href="healthy-pregnancy.html#myths">{x("More myths", "Lagi mitos")} →</a></div>
  <div class="hm-myth" id="hm-myth"></div>
</section>
{asks}
<ul class="trust hm-trust">
  <li><span aria-hidden="true">📊</span>{x("Official shop prices from the government's KPDN survey", "Harga kedai rasmi daripada tinjauan KPDN kerajaan")}</li>
  <li><span aria-hidden="true">🔒</span>{x("What you type stays on your phone", "Apa yang anda taip kekal dalam telefon anda")}</li>
  <li><span aria-hidden="true">💗</span>{x("Made for Malaysian families", "Dibina untuk keluarga Malaysia")}</li>
</ul>
{ad("in_content", x)}
"""
    data = {"weeks": weeks_js, "myths": home_myths(lang), "ante": ante_items, "bagTotal": bag_total}
    if forum_card:
        data["forum"] = {"url": config.FORUM_SUPABASE_URL, "key": config.FORUM_SUPABASE_KEY}
    write_page(lang, "index.html", x("Pregnancy & pantang companion", "Teman kehamilan & berpantang"),
               x("Free week-by-week pregnancy guide, pantang planner, confinement cost comparer and baby milk prices for Malaysian families.",
                 "Panduan kehamilan minggu demi minggu, perancang pantang, perbandingan kos berpantang dan harga susu bayi untuk keluarga Malaysia - percuma."),
               body, data)


TRI_TXT = {1: ("First trimester", "Trimester pertama", "1–13", "early pregnancy", "awal kehamilan"),
           2: ("Second trimester", "Trimester kedua", "14–27", "mid-pregnancy", "pertengahan kehamilan"),
           3: ("Third trimester", "Trimester ketiga", "28–40", "the final stretch", "akhir kehamilan")}


def tri_line(x, t):
    en, ms, rng, den, dms = TRI_TXT[t]
    return x(f"{en} (weeks {rng}) - {den}", f"{ms} (minggu {rng}) - {dms}")


def p_weeks_index(lang):
    x = tr(lang)
    parts = []
    for t, (a, b) in enumerate([(4, 13), (14, 27), (28, 40)], start=1):
        lis = "".join(
            f'<li data-week="{n}"><a href="{n}.html"><span class="wk-n">{x("Week", "Minggu")} {n}</span>'
            f'<span class="wk-s"><span aria-hidden="true">{wk.W[n][0]}</span> {esc(wk.get(n, lang)["size"])}</span></a></li>'
            for n in range(a, b + 1))
        parts.append(tabpanel("tri", f"t{t}", f'<ul class="week-list">{lis}</ul>'))
    tri_tabs = tabbar(x, "tri", [("t1", "🌱", "First trimester", "Trimester pertama", x("Weeks 4–13", "Minggu 4–13"), "Early pregnancy", "Awal kehamilan", False),
                                 ("t2", "🌷", "Second trimester", "Trimester kedua", x("Weeks 14–27", "Minggu 14–27"), "Mid-pregnancy", "Pertengahan kehamilan", False),
                                 ("t3", "🌻", "Third trimester", "Trimester ketiga", x("Weeks 28–40", "Minggu 28–40"), "The final stretch", "Akhir kehamilan", False)])
    body = f"""
{page_head(x, "📅", "t-weeks", x("Week by week", "Minggu demi minggu"), x("Pregnancy week by week", "Kehamilan minggu demi minggu"),
             x("Your baby's size, growth and one useful thing to do - weeks 4 to 40.", "Saiz bayi, perkembangan dan satu perkara berguna - minggu 4 hingga 40."))}
{tri_tabs}
{"".join(parts)}
{ad("in_content", x)}
"""
    write_page(lang, "weeks/index.html", x("Pregnancy week by week", "Kehamilan minggu demi minggu"),
               x("Week-by-week pregnancy guide for Malaysian mums: baby size, development and a to-do for every week.",
                 "Panduan kehamilan minggu demi minggu untuk ibu di Malaysia: saiz bayi, perkembangan dan tugasan setiap minggu."),
               body)


def p_week(lang, n):
    x = tr(lang)
    d = wk.get(n, lang)
    stats = " · ".join(s for s in (d["length"], d["weight"]) if s)
    def pg(m, arrow_left):
        if m < wk.FIRST or m > wk.LAST:
            return "<span></span>"
        lbl = f'{x("Week", "Minggu")} {m}'
        sub = f'<small>{wk.W[m][0]} {esc(wk.get(m, lang)["size"])}</small>'
        return (f'<a class="pg {"pg-prev" if arrow_left else "pg-next"}" href="{m}.html"><span>{"← " if arrow_left else ""}{lbl}{"" if arrow_left else " →"}</span>{sub}</a>')
    prev_l, next_l = pg(n - 1, True), pg(n + 1, False)
    chips = "".join(f'<span class="chip-static">{esc(lbl)}: {esc(c)}</span>' for lbl, c in
                    [(x("Length", "Panjang"), d["length"]), (x("Weight", "Berat"), d["weight"])] if c)
    bar = x(f"{n} of 40 weeks", f"{n} daripada 40 minggu")
    body = f"""
<p class="crumbs"><a href="index.html">{x("Week by week", "Minggu demi minggu")}</a> › {esc(x(*TRI_TXT[d["tri"]][:2]))}</p>
<header class="week-hero">
  <div class="wh-emoji" aria-hidden="true">{d["emoji"]}</div>
  <div>
    <h1>{x(f"{n} weeks pregnant: baby is the size of {d['size']}", f"Hamil {n} minggu: bayi sebesar {d['size']}")}</h1>
    <p class="wc-tri">{esc(tri_line(x, d["tri"]))}</p>
    <div class="chips-static">{chips}</div>
  </div>
</header>
<p class="wk-bar">{bar} <span id="you-here" class="pill" hidden>{x("You are here", "Anda di sini")}</span></p>
<p class="small muted">{x("The size comparison and measurements are approximate. Your antenatal team assesses your baby's growth using your own scans and check-ups.", "Perbandingan saiz dan ukuran ini ialah anggaran. Pasukan antenatal menilai tumbesaran bayi anda berdasarkan imbasan dan pemeriksaan anda sendiri.")}</p>
<div class="progress wk-progress" role="progressbar" aria-label="{bar}" aria-valuemin="0" aria-valuemax="40" aria-valuenow="{n}"><span style="width:{round(n / 40 * 100)}%"></span></div>
{tabbar(x, "wk", [("baby", "👶", "Your baby", "Bayi anda", "", "", "", False), ("mum", "🤰", "Your body", "Badan anda", "", "", "", False),
                    ("todo", "✅", "To do", "Perlu buat", "", "", "", False)])}
{tabpanel("wk", "baby", f'<section class="card"><h2><span aria-hidden="true">👶</span> {x("Your baby this week", "Bayi anda minggu ini")}</h2><p>{esc(d["baby"])}</p></section>')}
{tabpanel("wk", "mum", f'<section class="card"><h2><span aria-hidden="true">🤰</span> {x("Your body", "Badan anda")}</h2><p>{esc(d["mum"])}</p></section>')}
{tabpanel("wk", "todo", f'<section class="card todo-card"><h2><span aria-hidden="true">✅</span> {x("To do this week", "Perlu dibuat minggu ini")}</h2><p>{esc(d["todo"])}</p></section>')}
{ad("in_content", x)}
{danger(x)}
{src_line(x, [(x("NHS week-by-week pregnancy guide", "Panduan kehamilan mingguan NHS"),
              "https://www.nhs.uk/best-start-in-life/pregnancy/week-by-week-guide-to-pregnancy/"),
             (x("KKM Perinatal Care Manual", "Manual Penjagaan Perinatal KKM"),
              "https://hq.moh.gov.my/bpkk/images/PERINATAL_CARE_MANUAL_4th_Edition_2020_11Mei2023.pdf")])}
<nav class="pager" aria-label="{x("Weeks", "Minggu")}">{prev_l}{next_l}</nav>
"""
    write_page(lang, f"weeks/{n}.html", x(f"Pregnancy week {n}: baby the size of {d['size']}", f"Kehamilan minggu ke-{n}: bayi sebesar {d['size']}"),
               x(f"Week {n} of pregnancy: your baby is about the size of {d['size']}. {d['baby']}",
                 f"Kehamilan minggu ke-{n}: saiz bayi lebih kurang {d['size']}. {d['baby']}")[:300],
               body, {"week": n})


def p_pantang(lang):
    x = tr(lang)
    trads = [
        ("Malay tradition (often 44 days)", "Tradisi Melayu (biasanya 44 hari)", [
            ("urut (traditional massage)", "urut"), ("bertungku (warm compress)", "bertungku"), ("barut or bengkung (tummy binder)", "barut atau bengkung"),
            ("mandi herba (herbal bath)", "mandi herba"), ("jamu", "jamu"), ("Warm, simple food", "Makanan panas yang ringkas")],
         ("Many families avoid 'cold' foods", "Ramai keluarga mengelak makanan 'sejuk'")),
        ("Chinese tradition (30 days, some 40)", "Tradisi Cina (30 hari, ada yang 40)", [
            ("Warming food: ginger, sesame oil, red dates", "Makanan 'panas': halia, minyak bijan, kurma merah"), ("Nourishing soups", "Sup berkhasiat"),
            ("No cold drinks or wind", "Elak minuman sejuk dan angin"), ("Resting at home for the month", "Berehat di rumah sebulan")],
         ("Known as zuo yue zi (坐月子)", "Dikenali sebagai zuo yue zi (坐月子)")),
        ("Indian tradition (about 40 days)", "Tradisi India (lebih kurang 40 hari)", [
            ("Warm home-cooked food with garlic and spices", "Makanan panas masakan rumah dengan bawang putih dan rempah"), ("Herbal drinks", "Minuman herba"),
            ("Oil massage", "Urutan minyak"), ("Herbal baths", "Mandi herba"), ("Plenty of rest", "Banyak berehat")], None),
    ]
    ticons = ["🌙", "🏮", "🪔"]
    cards = "".join(f'<div class="trad-card"><span class="trad-ico" aria-hidden="true">{ticons[i]}</span><h3>{esc(x(a, b))}</h3>'
                    + (f'<p>{esc(x(*note))}</p>' if note and i == 1 else "")
                    + f'<p class="trad-lbl">{x("Common practices", "Amalan biasa")}</p>' + chip_row([esc(x(e, m)) for e, m in tags])
                    + (f'<p>{esc(x(*note))}</p>' if note and i != 1 else "") + '</div>'
                    for i, (a, b, tags, note) in enumerate(trads))
    body = f"""
{page_head(x, "🍲", "t-pantang", x("Pantang", "Pantang"), x("Pantang planner", "Perancang pantang"),
             x("A dated timeline for before and after the birth.", "Jadual bertarikh sebelum dan selepas bersalin."))}
{tabbar(x, "pt", [("plan", "📅", "My timeline", "Jadual saya", x("44 · 30 · 40 days", "44 · 30 · 40 hari"), "dates for before and after", "tarikh sebelum & selepas", False),
                    ("trad", "🌙", "Traditions", "Tradisi", x("Malay · Chinese · Indian", "Melayu · Cina · India"), "", "", False),
                    ("myths", "🧐", "Myths & facts", "Mitos & fakta", x("What doctors say", "Kata doktor"), "", "", False),
                    ("help", "🏠", "Help at home", "Bantuan di rumah", x("Carers & meals", "Penjaga & makanan"), "", "", False)],
                hash_ok=True, prompt=x("Tap what you need:", "Pilih apa yang anda perlukan:"))}
<div class="dpanel" role="tabpanel" id="tp-pt-plan" aria-labelledby="tb-pt-plan" data-group="pt" data-tab="plan">
<section class="card" id="pantang-tool">
  <p class="field-label">{x("Your tradition", "Tradisi anda")}</p>
  <div class="pill-group" role="group" aria-label="{x("Tradition", "Tradisi")}">
    <button type="button" class="pill-opt" data-v="44"><span aria-hidden="true">🌙</span> {x("Malay", "Melayu")} <small>44 {x("days", "hari")}</small></button>
    <button type="button" class="pill-opt" data-v="30"><span aria-hidden="true">🏮</span> {x("Chinese", "Cina")} <small>30 {x("days", "hari")}</small></button>
    <button type="button" class="pill-opt" data-v="40"><span aria-hidden="true">🪔</span> {x("Indian", "India")} <small>40 {x("days", "hari")}</small></button>
    <button type="button" class="pill-opt" data-v="custom"><span aria-hidden="true">✏️</span> {x("Other", "Lain-lain")}</button>
  </div>
  <label class="sr-only">{x("Tradition", "Tradisi")}
    <select id="p-trad" tabindex="-1">
      <option value="44">{x("Malay - 44 days", "Melayu - 44 hari")}</option>
      <option value="30">{x("Chinese - 30 days", "Cina - 30 hari")}</option>
      <option value="40">{x("Indian - 40 days", "India - 40 hari")}</option>
      <option value="custom">{x("Other - choose the number of days", "Lain-lain - pilih bilangan hari")}</option>
    </select></label>
  <label class="field" id="p-days-wrap" hidden>{x("Number of days", "Bilangan hari")}
    <input type="number" id="p-days" min="7" max="120" value="40" inputmode="numeric"></label>
  <div class="seg seg-radio" role="radiogroup" aria-label="{x("I know my baby's", "Saya tahu")}">
    <label><input type="radio" name="p-kind" value="due" checked><span>{x("Due date", "Tarikh jangkaan")}</span></label>
    <label><input type="radio" name="p-kind" value="birth"><span>{x("Baby is born", "Bayi sudah lahir")}</span></label>
  </div>
  <p class="due-ask" id="p-ask">
    <span data-k="due">{x("When is your due date?", "Bila tarikh jangkaan bersalin anda?")}</span><span data-k="birth" hidden>{x("When was your baby born?", "Bila bayi anda lahir?")}</span>
    <small data-k="due">{x("The date your baby is expected, as given by your clinic or doctor. Pantang is counted from this date.",
                          "Tarikh bayi dijangka lahir, seperti yang diberi oleh klinik atau doktor. Pantang dikira bermula pada tarikh ini.")}</small>
    <small data-k="birth" hidden>{x("Pantang is counted from the day your baby was born.", "Pantang dikira bermula pada hari bayi lahir.")}</small></p>
  <div class="due-row">
    <input type="date" id="p-date" aria-labelledby="p-ask">
    <button type="button" class="btn" id="p-go">{x("Make my timeline", "Buat jadual saya")}</button>
  </div>
  <div id="p-result" aria-live="polite"></div>
  <p class="hint">📘 {x("Your baby's jabs and klinik check-ups are written in their health record book - bring it to every visit.", "Suntikan dan pemeriksaan klinik bayi dicatat dalam buku rekod kesihatannya - bawa setiap kali ke klinik.")}
  <a href="klinik.html#record-book">{x("About the record book & check-up schedule", "Tentang buku rekod & jadual pemeriksaan")} →</a></p>
</section>
</div>
<div class="dpanel" role="tabpanel" id="tp-pt-trad" aria-labelledby="tb-pt-trad" data-group="pt" data-tab="trad">
<section><h2>{x("Pantang traditions in Malaysia", "Tradisi berpantang di Malaysia")} {tip(x("Every family is different - these are common practices, not rules.", "Setiap keluarga berbeza - ini amalan biasa, bukan peraturan."), x)}</h2>
<div class="trad-grid">{cards}</div>
<p class="tool-links"><a class="btn ghost" href="#myths">🧐 {x("Common pantang rules: what doctors say", "Pantang larang biasa: apa kata doktor")} →</a></p></section>
</div>
{tabpanel("pt", "myths", pantang_myths(x))}
<div class="dpanel" role="tabpanel" id="tp-pt-help" aria-labelledby="tb-pt-help" data-group="pt" data-tab="help">
<section><h2>{x("Help at home after the birth", "Bantuan di rumah selepas bersalin")} {tip(x("Links open HappyPreggie, a Malaysian directory of pregnancy and confinement providers. Most list 'contact for price' - ask for a written quote, and compare it in our confinement cost tool.", "Pautan membuka HappyPreggie, direktori penyedia khidmat kehamilan dan berpantang di Malaysia. Kebanyakannya 'hubungi untuk harga' - minta sebut harga bertulis, dan bandingkan dalam alat kos berpantang kami."), x)}</h2>
<div class="help-grid">
  <a class="help-card" href="https://www.happypreggie.com/listing/pantang" target="_blank" rel="noopener"><span aria-hidden="true">💆‍♀️</span><strong>{x("Pantang carers & urut", "Penjaga pantang & urut")}</strong><span class="muted">{x("Home visits for mum and baby", "Lawatan ke rumah untuk ibu dan bayi")} ↗</span></a>
  <a class="help-card" href="https://www.happypreggie.com/listing/confinement-food" target="_blank" rel="noopener"><span aria-hidden="true">🍱</span><strong>{x("Confinement meals", "Makanan pantang")}</strong><span class="muted">{x("Delivered daily", "Dihantar setiap hari")} ↗</span></a>
  <a class="help-card" href="https://www.happypreggie.com/listing/confinement-centre" target="_blank" rel="noopener"><span aria-hidden="true">🏨</span><strong>{x("Confinement centres", "Pusat berpantang")}</strong><span class="muted">{x("300+ centres listed", "300+ pusat disenaraikan")} ↗</span></a>
  <a class="help-card" href="https://www.happypreggie.com/listing/antenatal-education" target="_blank" rel="noopener"><span aria-hidden="true">🤱</span><strong>{x("Breastfeeding help", "Bantuan penyusuan")}</strong><span class="muted">{x("Lactation consultants and classes", "Kaunselor laktasi dan kelas")} ↗</span></a>
</div></section>
</div>
{ad("in_content", x)}
<aside class="box note"><h2>{x("Stay safe during pantang", "Berpantang dengan selamat")}</h2>
{ico_list([
    ("🩺", x("Ask your doctor before urut, bertungku or a tight binder - especially after a caesarean, while the wound heals", "Tanya doktor sebelum berurut, bertungku atau memakai bengkung yang ketat - terutama selepas caesarean, semasa luka masih sembuh")),
    ("🍲", x("Keep eating a variety of food and drink enough water - your body needs it to recover and make milk", "Teruskan makan pelbagai jenis makanan dan minum air secukupnya - badan memerlukannya untuk pulih dan menghasilkan susu")),
    ("🥗", x("Family food rules cut out a lot? Ask your doctor or a dietitian", "Pantang makanan keluarga terlalu ketat? Tanya doktor atau pakar diet")),
    ("🏥", "<strong>" + x("Hospital straight away: heavy bleeding, fever, smelly discharge, a painful swollen leg, chest pain or trouble breathing", "Ke hospital segera: pendarahan banyak, demam, lelehan berbau, kaki bengkak dan sakit, sakit dada atau sukar bernafas") + "</strong>"),
    ("💛", x("Low for more than two weeks, or thoughts of harming yourself or your baby? Talk to your doctor - postnatal depression is common and treatable. Talian HEAL 15555", "Sedih lebih daripada dua minggu, atau terfikir untuk mencederakan diri atau bayi? Berbincang dengan doktor - kemurungan selepas bersalin adalah biasa dan boleh dirawat. Talian HEAL 15555")),
])}</aside>
<p><a class="btn ghost" href="confinement-cost.html">{x("Compare confinement costs →", "Banding kos berpantang →")}</a></p>
"""
    write_page(lang, "pantang.html", x("Pantang planner", "Perancang pantang"),
               x("Free pantang (confinement) planner for Malay, Chinese and Indian traditions: what to do before and after the birth, with dates.",
                 "Perancang pantang percuma untuk tradisi Melayu, Cina dan India: perkara yang perlu dibuat sebelum dan selepas bersalin, dengan tarikh."),
               body)


def p_cost(lang):
    x = tr(lang)
    extras = [("care24", "24-hour baby care", "Jagaan bayi 24 jam"),
              ("lact", "Breastfeeding help", "Bantuan penyusuan"),
              ("massage", "Massage for mum", "Urutan untuk ibu"),
              ("partner", "Partner can stay", "Pasangan boleh tinggal"),
              ("laundry", "Laundry", "Dobi")]
    quotes = []
    for i in range(1, 5):
        chips = "".join(f'<label class="chip"><input type="checkbox" name="inc" value="{k}"><span>{esc(x(en, ms))}</span></label>'
                        for k, en, ms in extras)
        quotes.append(f"""<div class="quote" data-q="{i}"{" hidden" if i > 2 else ""}>
  <div class="q-head"><span class="q-num">{i}</span>
    <select name="preset" aria-label="{x("Choose a centre or package", "Pilih pusat atau pakej")} {i}">
      <option value="">{x("Choose a centre or package...", "Pilih pusat atau pakej...")}</option></select>
    <span class="q-tip"></span></div>
  <p class="q-sum" hidden></p>
  <details class="q-edit"><summary>{x("Edit / enter your own", "Ubah / isi sendiri")}</summary>
    <div class="q-fields">
      <label class="field q-name">{x("Name", "Nama")}<input type="text" name="name" maxlength="60" autocomplete="off"></label>
      <label class="field">{x("Total (RM)", "Jumlah (RM)")}<input type="number" name="price" min="0" step="1" inputmode="decimal"></label>
      <label class="field">{x("Days", "Hari")}<input type="number" name="days" min="1" max="120" inputmode="numeric"></label>
      <label class="field">{x("Babies per nurse", "Bayi/jururawat")}<input type="number" name="ratio" min="1" max="20" inputmode="numeric"></label>
    </div>
    <div class="chips">{chips}</div>
  </details>
</div>""")
    questions_en = [
        "Is the centre registered with the authorities? Ask to see the licence.",
        "How many babies does each nurse look after - during the day and at night?",
        "Are the nurses trained? What happens if a baby or mum falls ill, and how far is the nearest hospital?",
        "What is included: meals, laundry, massage, baby supplies, partner's stay?",
        "What if your baby comes early or late, or you need to stay longer in hospital? Is the deposit refundable?",
        "Can family visit, and when?",
        "For a nanny: does she live in, how many hours does she work, and does she cook pantang meals?",
    ]
    questions_ms = [
        "Adakah pusat ini berdaftar dengan pihak berkuasa? Minta untuk melihat lesennya.",
        "Berapa bayi yang dijaga oleh setiap jururawat - pada waktu siang dan malam?",
        "Adakah jururawat terlatih? Apa berlaku jika bayi atau ibu sakit, dan berapa jauh hospital terdekat?",
        "Apa yang termasuk: makanan, dobi, urutan, barang bayi, penginapan pasangan?",
        "Bagaimana jika bayi lahir awal atau lewat, atau anda perlu tinggal lebih lama di hospital? Adakah deposit boleh dipulangkan?",
        "Bolehkah keluarga melawat, dan bila?",
        "Untuk pengasuh: adakah dia tinggal bersama, berapa jam bekerja, dan adakah dia memasak makanan pantang?",
    ]
    qs = "".join(f"<li>{esc(q)}</li>" for q in (questions_ms if lang == "ms" else questions_en))
    maps_q = quote_plus(x("confinement centre near me", "pusat berpantang berhampiran"))
    with open(os.path.join(HERE, "site-data", "confinement.json"), encoding="utf-8") as f:
        CD = json.load(f)
    today_iso = TODAY.isoformat()
    inc_names = {k: (en, ms) for k, en, ms in extras}
    centre_cards = []
    order = sorted(range(len(CD["centres"])), key=lambda i: CD["centres"][i]["price_from_rm"])
    for i in order:
        c = CD["centres"][i]
        ended = c.get("valid_until") and today_iso > c["valid_until"]
        days = c.get("days") if not c.get("days_unstated") else None
        per_day = round(c["price_from_rm"] / days) if days else None
        stay = f'{days} {x("days", "hari")}' if days else x("Stay length not stated", "Tempoh tidak dinyatakan")
        price_rng = _rm(c["price_from_rm"]) + (f' – {_rm(c["price_to_rm"])}' if c.get("price_to_rm") else "")
        price = f'{x("From", "Dari")} {_rm(c["price_from_rm"])}'
        if ended:
            price = f'{x("Previous offer", "Tawaran terdahulu")}<small>{price}</small>'
        elif per_day is not None:
            price += f'<small>{_rm(per_day)}{x("/day", "/hari")}</small>'
        incs = "".join(
            f'<li class="{"yes" if v is True else "no" if v is False else "ask"}">{"✓ " if v is True else "✗ " if v is False else "? "}{esc(x(*inc_names[k]))}</li>'
            for k, v in c.get("includes", {}).items() if k in inc_names)
        rows = (f'<div>{x("Price", "Harga")}<strong>{price_rng}</strong></div>'
                f'<div>{x("Stay", "Tempoh")}<strong>{stay}</strong></div>'
                + (f'<div>{x("Per day from", "Sehari dari")}<strong>{_rm(per_day)}</strong></div>' if per_day is not None else "")
                + (f'<div>{x("Babies per nurse", "Bayi setiap jururawat")}<strong>{c["babies_per_nurse"]}</strong></div>' if c.get("babies_per_nurse") else "")
                + (f'<div>{x("Food", "Makanan")}<strong>{x("Halal", "Halal") if c["halal"] else x("Not halal", "Tidak halal")}</strong></div>' if c.get("halal") is not None else ""))
        body_ = (f'<div class="pc-rows">{rows}</div>'
                 f'<p class="small muted">{x("Included (✓ yes · ✗ no · ? ask the centre):", "Termasuk (✓ ya · ✗ tidak · ? tanya pusat):")}</p><ul class="inc-list">{incs}</ul>'
                 + pc_detail(x, c, note="caveat")
                 + (f'<p class="hosp-ended">{x("The advertised offer period has ended. Ask for the current price.", "Tempoh tawaran yang diiklankan telah tamat. Tanya harga semasa.")}</p>' if ended else "")
                 + '<p class="pc-actions">'
                 + (f'<button type="button" class="btn" data-compare="c{i}">+ {x("Add to comparison", "Tambah ke perbandingan")}</button>' if not ended else "")
                 + f'<a class="btn ghost" href="{esc(c["source_url"])}" target="_blank" rel="noopener">{x("Centre website", "Laman pusat")} ↗</a>'
                   f'<span class="small muted">{x("checked", "disemak")} {_dmy(c["checked"], lang)}</span></p>')
        csort = {"price": c["price_from_rm"], "perday": per_day if per_day is not None else 999999, "name": c["name"].lower(), "state": c["state"].lower()}
        centre_cards.append(pcard(x, x("Confinement centre", "Pusat berpantang"), "🏨", c["name"], f'{c["area"]}, {c["state"]}',
                                  stay, price, body_, state=c["state"], sort=csort))
    c_ask = CD.get("centres_ask", [])
    c_states = sorted({c["state"] for c in CD["centres"]} | {a["state"] for a in c_ask})
    c_ask_html = ""
    if c_ask:
        lis = "".join(f'<li data-state="{esc(a["state"])}"><a href="{esc(a["url"])}" target="_blank" rel="noopener">{esc(a["name"])}</a> '
                      f'<span class="muted">· {esc(a["area"])}, {esc(a["state"])}</span></li>' for a in c_ask)
        c_ask_html = (f'<details class="acc" id="centre-ask"><summary>{x(f"{len(c_ask)} more centres with no price online - call them", f"{len(c_ask)} lagi pusat tanpa harga dalam talian - hubungi mereka")}</summary>'
                      f'<ul>{lis}</ul></details>')
    active_centres = [c for c in CD["centres"] if c.get("valid_until", today_iso) >= today_iso]
    active_prices = [c["price_from_rm"] for c in active_centres]
    centre_range = f'{x("from", "dari")} {_rm(min(active_prices))}' if active_prices else ""
    home_cards = []
    for h in CD.get("home_care", []):
        per = h.get("per_days", 7)
        body_ = (f'<div class="pc-rows"><div>{x("Price", "Harga")}<strong>{x("from", "dari")} {_rm(h["price_from_rm"])}</strong></div>'
                 f'<div>{x("For", "Untuk")}<strong>{per} {x("days", "hari")}</strong></div>'
                 + ("" if per == 28 else f'<div>{x("28 days", "28 hari")}<strong>{_rm(h["p28_rm"])}</strong></div>' if h.get("p28_rm")
                    else f'<div>{x("28 days at this rate", "28 hari pada kadar ini")}<strong>~{_rm(round(h["price_from_rm"] * 28 / per))}</strong></div>') + '</div>'
                 + pc_detail(x, h) +
                 f'<p class="pc-actions"><a class="btn" href="{esc(h["source_url"])}" target="_blank" rel="noopener">{x("Their website", "Laman web mereka")} ↗</a>'
                 f'<span class="small muted">{x("checked", "disemak")} {_dmy(h["checked"], lang)}</span></p>')
        home_cards.append(pcard(x, x("Pantang carer at home", "Penjaga pantang di rumah"), "👩‍🍼", x(h["name"], h.get("name_ms", h["name"])), x(h["area_en"], h["area_ms"]),
                                f'{per} {x("days", "hari")}', f'{x("From", "Dari")} {_rm(h["price_from_rm"])}<small>{x("per", "untuk")} {per} {x("days", "hari")}</small>', body_))
    home_html = (f'<h2 class="sv-head">{x("Home pantang services with a published price", "Perkhidmatan pantang di rumah dengan harga diterbitkan")}</h2>'
                 f'<div class="pgrid">{"".join(home_cards)}</div>') if home_cards else ""
    cost_tabs = tabbar(x, "cost", [
        ("centres", "🏨", "Centres", "Pusat berpantang", centre_range, f"{len(active_centres)} centres with published prices", f"{len(active_centres)} pusat dengan harga diterbitkan", False),
        ("nanny", "👩‍🍼", "Nanny at home", "Pengasuh di rumah", x("Published packages", "Pakej diterbitkan"), "", "", False),
        ("compare", "⚖️", "Compare quotes", "Banding sebut harga", x("Price per day", "Harga sehari"), "rank your own quotes", "susun sebut harga anda", False),
    ], hash_ok=True, prompt=x("What are you looking for? Tap one:", "Apa yang anda cari? Pilih satu:"))
    nanny_qs = [
        (x("Does she live in with you, and how many hours does she work each day?", "Adakah dia tinggal bersama, dan berapa jam dia bekerja sehari?")),
        (x("Does she cook pantang meals, and who buys the ingredients?", "Adakah dia memasak makanan pantang, dan siapa yang membeli bahan?")),
        (x("Does she look after the baby at night so you can sleep?", "Adakah dia menjaga bayi pada waktu malam supaya anda boleh tidur?")),
        (x("Can she give herbal baths, urut or bertungku - and has your doctor said it's safe?", "Bolehkah dia memandikan herba, mengurut atau bertungku - dan adakah doktor kata selamat?")),
        (x("What happens on public holidays, and is there a replacement if she falls ill?", "Bagaimana pada cuti umum, dan adakah pengganti jika dia sakit?")),
        (x("How much is the deposit, and is it refundable if the baby comes early or late?", "Berapa deposit, dan adakah ia dipulangkan jika bayi lahir awal atau lewat?")),
    ]
    body = f"""
{page_head(x, "💰", "t-cost", x("Confinement", "Berpantang"), x("Confinement cost", "Kos berpantang"),
             x("Compare centres and nannies by price per day.", "Banding pusat dan pengasuh mengikut harga sehari."))}
{cost_tabs}
{tabpanel("cost", "centres", f"""
<p class="dp-intro">{x("Centres that publish a price on their own website, cheapest first. Tap a card for details, or add it to your comparison.",
                       "Pusat yang menyiarkan harga di laman web sendiri, paling murah dahulu. Tekan kad untuk butiran, atau tambah ke perbandingan anda.")}</p>
{state_chips(x, "centre-list", c_states).replace('data-for="centre-list"', 'data-for="centre-list" data-ask="centre-ask"')}
{sort_select(x, "centre-list", [("price:asc", "Cheapest first", "Paling murah dahulu"), ("price:desc", "Most expensive first", "Paling mahal dahulu"),
                                 ("perday:asc", "Cheapest per day", "Sehari paling murah"), ("name:asc", "Name A-Z", "Nama A-Z"), ("state:asc", "State", "Negeri")])}
<div class="pgrid" id="centre-list">{"".join(centre_cards)}</div>
{c_ask_html}
<aside class="box note"><h2>{x("Other states", "Negeri lain")}</h2>
{chip_row([esc(s) for s in ["Kedah", "Perlis", "Perak", "Kelantan", "Terengganu", "Pahang", "Negeri Sembilan", "Melaka", "Sabah", "Sarawak"]])}
{ico_list([
    ("🔎", x("Ask centres in your area for a written quote if their prices are unavailable here.", "Minta sebut harga bertulis daripada pusat berhampiran jika harga tiada di sini.")),
    ("🏠", x("Home pantang services with published prices do cover several of these states", "Perkhidmatan pantang di rumah dengan harga diterbitkan meliputi beberapa negeri ini")
     + f' - <a href="#nanny">{x("see Nanny at home", "lihat Pengasuh di rumah")} →</a>'),
])}</aside>
<p class="maps-row"><a class="btn ghost" href="https://www.google.com/maps/search/?api=1&amp;query={maps_q}" target="_blank" rel="noopener">🔎 {x("More centres near you (Google Maps)", "Lagi pusat berhampiran (Google Maps)")} ↗</a>
<a class="btn ghost" href="https://www.happypreggie.com/listing/confinement-centre" target="_blank" rel="noopener">📋 {x("Find centres on HappyPreggie", "Cari pusat di HappyPreggie")} ↗</a></p>
""")}
{tabpanel("cost", "nanny", f"""
<div class="card nanny-card">
  <p>{x("Ask a live-in carer for a written quote that states the working hours, number of days and what is included.", "Minta sebut harga bertulis daripada pengasuh yang tinggal bersama anda. Semak waktu kerja, bilangan hari dan perkhidmatan yang termasuk.")}</p>
  <p class="pc-actions"><a class="btn ghost" href="#compare">{x("Compare your own quotes", "Bandingkan sebut harga anda")} →</a>
  <a class="btn ghost" href="https://www.happypreggie.com/listing/pantang" target="_blank" rel="noopener">{x("Find pantang carers (HappyPreggie)", "Cari penjaga pantang (HappyPreggie)")} ↗</a></p></div>
{home_html}
<details class="acc" open><summary>{x("Ask a nanny before you book", "Tanya pengasuh sebelum menempah")}</summary><ol>{"".join(f"<li>{esc(q)}</li>" for q in nanny_qs)}</ol></details>
""")}
{tabpanel("cost", "compare", f"""
<section class="card" id="quote-tool">
  <h2>{x("Compare quotes", "Banding sebut harga")} {tip(x("Pick a centre with a published package or enter your own quote. Change anything to match what you were offered. Saved only on this phone.",
                                                        "Pilih pusat yang menyiarkan harga pakej atau masukkan sebut harga anda sendiri. Ubah butiran supaya sepadan dengan tawaran anda. Disimpan dalam telefon ini sahaja."), x)}</h2>
  <div class="quotes">{"".join(quotes)}</div>
  <div class="q-actions">
    <button type="button" class="link-btn" id="q-add">+ {x("Add another quote", "Tambah sebut harga")}</button>
    <button type="button" class="link-btn muted" id="q-clear" data-confirm="{x("Clear all the prices you've typed in?", "Padam semua harga yang anda masukkan?")}" data-yes="{x("Clear all", "Padam semua")}">{x("Clear all", "Padam semua")}</button>
  </div>
  <div id="q-result" aria-live="polite"></div>
</section>
<details class="acc"><summary>{x("Ask before you pay a deposit", "Tanya sebelum membayar deposit")}</summary><ol>{qs}</ol></details>
""")}
{ad("in_content", x)}
{contact_cta(x, "Run a confinement centre or work as a confinement nanny? Ask us about being listed here.",
             "Mengusahakan pusat berpantang atau bekerja sebagai pengasuh berpantang? Tanya kami tentang penyenaraian di sini.")}
"""
    write_page(lang, "confinement-cost.html", x("Confinement centre & nanny cost in Malaysia", "Kos pusat berpantang & pengasuh di Malaysia"),
               x("How much a confinement centre or confinement nanny costs in Malaysia, questions to ask, and a free tool to compare quotes per day.",
                 "Berapa kos pusat berpantang atau pengasuh berpantang di Malaysia, soalan yang perlu ditanya, dan alat percuma membandingkan sebut harga sehari."),
               body)


BAG = [
    ("Documents", "Dokumen", [
        ("ic", "MyKad (IC) - both parents", "MyKad - kedua-dua ibu bapa", None),
        ("pinkbook", "Pink book or antenatal card", "Buku pink atau kad antenatal", None),
        ("marriage", "Marriage certificate (for birth registration)", "Sijil nikah (untuk pendaftaran kelahiran)", None),
        ("insurance", "Insurance card or guarantee letter (GL)", "Kad insurans atau surat jaminan (GL)", None),
        ("forms", "Hospital admission letter or forms", "Surat atau borang kemasukan hospital", None),
        ("cash", "Some cash and a bank card", "Sedikit wang tunai dan kad bank", None),
    ]),
    ("For mum", "Untuk ibu", [
        ("nursing_tops", "2-3 loose tops that open at the front for breastfeeding", "2-3 baju longgar berbutang depan untuk menyusu", "baju menyusu"),
        ("nursing_bra", "2 nursing bras", "2 coli menyusu", "nursing bra"),
        ("maternity_pads", "Maternity pads (1-2 packs)", "Tuala wanita bersalin (1-2 bungkus)", "maternity pad"),
        ("disposable_underwear", "Disposable or old underwear", "Seluar dalam pakai buang atau lama", "disposable underwear maternity"),
        ("nipple_cream", "Nipple cream", "Krim puting", "nipple cream"),
        ("straw_bottle", "Water bottle with a straw", "Botol air berstraw", "botol air straw"),
        ("slippers", "Slippers and socks", "Selipar dan stokin", None),
        ("toiletries", "Toiletries, toothbrush and towel", "Kelengkapan mandi, berus gigi dan tuala", None),
        ("going_home", "Comfortable clothes to go home in", "Pakaian selesa untuk pulang", None),
        ("snacks", "Snacks", "Makanan ringan", None),
    ]),
    ("For baby", "Untuk bayi", [
        ("newborn_clothes", "2-3 newborn outfits", "2-3 pasang baju bayi baru lahir", "baju bayi newborn"),
        ("swaddle", "Swaddles (kain bedung)", "Kain bedung", "kain bedung bayi"),
        ("newborn_diapers", "Newborn diapers (1 pack)", "Lampin bayi baru lahir (1 bungkus)", "lampin bayi newborn"),
        ("wipes", "Baby wipes or cotton wool", "Tisu basah bayi atau kapas", "baby wipes"),
        ("mittens", "Mittens, socks and a cap", "Sarung tangan, stokin dan topi", "sarung tangan kaki bayi"),
        ("blanket", "Baby blanket", "Selimut bayi", "selimut bayi"),
        ("baby_bottles", "Baby feeding bottles (if you plan to use them)", "Botol susu bayi (jika perlu)", "botol susu bayi"),
        ("car_seat", "Infant car seat, fitted before the birth", "Kerusi keselamatan kereta bayi, dipasang sebelum bersalin", "infant car seat"),
    ]),
    ("For your partner", "Untuk pasangan", [
        ("powerbank", "Phone charger and power bank", "Pengecas telefon dan power bank", "power bank"),
        ("partner_clothes", "Change of clothes and toiletries", "Pakaian salin dan kelengkapan mandi", None),
        ("partner_snacks", "Snacks and drinks", "Makanan ringan dan minuman", None),
        ("contacts", "List of important phone numbers", "Senarai nombor telefon penting", None),
    ]),
]


def p_bag(lang):
    x = tr(lang)
    secs = []
    # under the Documents list (3 Dec 2026): the baby's record book isn't packed - it's given after the birth
    rb_note = (f'<p class="hint">📘 {x("After the birth, your baby gets their own health record book. Keep it with your pink book and bring it to every klinik visit.", "Selepas bersalin, bayi akan menerima buku rekod kesihatannya sendiri. Simpan bersama buku pink anda dan bawa setiap kali ke klinik.")} '
               f'<a href="klinik.html#record-book">{x("About the record book & check-up schedule", "Tentang buku rekod & jadual pemeriksaan")} →</a></p>')
    for te, tm, items in BAG:
        lis = "".join(
            f'<li><label class="check"><input type="checkbox" data-key="{k}"> {esc(x(en, ms))}</label>'
            f'{fit_link(x) if k == "car_seat" else ""}{shop(k, q, x) if q else ""}</li>' for k, en, ms, q in items)
        note = rb_note if te == "Documents" else ""
        secs.append(f'<section class="card"><h2>{esc(x(te, tm))}</h2><ul class="checklist">{lis}</ul>{note}</section>')
    icons = ["📄", "🤰", "👶", "👨"]
    bag_tabs = tabbar(x, "bag", [(f"s{i}", icons[i], te, tm, f"0 / {len(items)}", "", "", True) for i, (te, tm, items) in enumerate(BAG)],
                      prompt=x("Pack one part at a time:", "Kemas satu bahagian pada satu masa:"))
    bag_panels = "".join(tabpanel("bag", f"s{i}", sec) for i, sec in enumerate(secs))
    body = f"""
{page_head(x, "👜", "t-bag", x("Before the birth", "Sebelum bersalin"), x("Hospital bag checklist", "Senarai semak beg hospital"), extra=tip(x("Pack by about 36 weeks. Your ticks are saved on this phone. 'Shop' links open Shopee - some are affiliate links, so we may earn a small commission at no extra cost to you.",
                                                                       "Siapkan sebelum lebih kurang 36 minggu. Tanda anda disimpan dalam telefon ini. Pautan 'Beli' membuka Shopee - sesetengahnya pautan afiliasi, jadi kami mungkin mendapat komisen kecil tanpa kos tambahan kepada anda."), x))}
<div class="bag-progress card"><div class="bp-top"><strong id="bag-progress" aria-live="polite"></strong><button type="button" class="link-btn muted" id="bag-reset" data-confirm="{x("Untick everything on this list?", "Buang semua tanda dalam senarai ini?")}" data-yes="{x("Untick all", "Buang tanda")}">{x("Untick everything", "Buang semua tanda")}</button></div>
<div class="progress"><span id="bag-bar" style="width:0%"></span></div></div>
{bag_tabs}
{bag_panels}
{ad("in_content", x)}
"""
    write_page(lang, "hospital-bag.html", x("Hospital bag checklist for Malaysian mums", "Senarai semak beg hospital untuk ibu"),
               x("What to pack in your hospital bag for giving birth in Malaysia: documents, mum, baby and partner - a free checklist that saves on your phone.",
                 "Apa yang perlu dibawa ke hospital untuk bersalin: dokumen, barang ibu, bayi dan pasangan - senarai semak percuma yang disimpan dalam telefon."),
               body)


def p_leave(lang):
    x = tr(lang)
    body = f"""
{page_head(x, "🗓️", "t-leave", x("Work", "Kerja"), x("Maternity leave", "Cuti bersalin"),
             x("When your 98 days (and dad's 7 days) start and end.", "Bila 98 hari anda (dan 7 hari bapa) bermula dan berakhir."))}
<section class="card" id="leave-tool">
  <label class="field">{x("When was your baby born, or when are they due?", "Bila bayi lahir, atau bila tarikh jangkaan?")}<small class="field-hint">{x("If your baby isn't born yet, use the due date from your clinic or doctor.", "Jika bayi belum lahir, guna tarikh jangkaan yang diberi oleh klinik atau doktor.")}</small><input type="date" id="lv-birth"></label>
  <label class="field">{x("When does maternity leave start?", "Bila cuti bersalin bermula?")}<small class="field-hint">{x("Leave empty if it starts on the day your baby is born. It can start up to 30 days before the birth.", "Biar kosong jika cuti bermula pada hari bayi lahir. Cuti boleh bermula paling awal 30 hari sebelum bersalin.")}</small><input type="date" id="lv-mstart" data-optional></label>
  <label class="field">{x("When does dad's paternity leave start?", "Bila cuti paterniti bapa bermula?")}<small class="field-hint">{x("Leave empty if it starts on the day your baby is born. In Sabah and Sarawak it starts on the birth date.", "Biar kosong jika cuti bermula pada hari bayi lahir. Di Sabah dan Sarawak, cuti ini bermula pada tarikh bersalin.")}</small><input type="date" id="lv-pstart" data-optional></label>
  <button type="button" class="btn" id="lv-go">{x("Calculate", "Kira")}</button>
  <div id="lv-result" aria-live="polite"></div>
</section>
{ad("in_content", x)}
<details class="acc"><summary>{x("The rules in short", "Peraturan secara ringkas")}</summary>
{ico_list([
    ("🤱", "<strong>" + x("98 consecutive days", "98 hari berturut-turut") + "</strong> " + x("of maternity leave. In Peninsular Malaysia and Labuan, maternity allowance requires at least 90 days of employment with the employer in the 9 months before birth and employment with that employer at some point in the 4 months before birth. The Act excludes the allowance if you have five or more surviving children at the time of birth.", "untuk cuti bersalin. Di Semenanjung Malaysia dan Labuan, elaun bersalin memerlukan sekurang-kurangnya 90 hari bekerja dengan majikan dalam 9 bulan sebelum bersalin dan pernah bekerja dengan majikan itu pada bila-bila masa dalam 4 bulan sebelum bersalin. Akta ini mengecualikan elaun jika anda mempunyai lima atau lebih anak yang masih hidup pada masa bersalin.")),
    ("📅", x("Can start up to 30 days before the birth - and no later than the day after", "Boleh bermula sehingga 30 hari sebelum bersalin - dan tidak lewat daripada sehari selepas bersalin")),
    ("👨", "<strong>" + x("7 consecutive days", "7 hari berturut-turut") + "</strong> " + x("of paid paternity leave for each birth, for eligible married employees. Under the Employment Act, you need 12 months with the same employer, you must give notice at least 30 days before the expected birth or as early as possible after it, and the entitlement covers up to five births.", "untuk cuti paterniti bergaji bagi setiap kelahiran, untuk pekerja lelaki berkahwin yang layak. Di bawah Akta Kerja, anda perlu bekerja sekurang-kurangnya 12 bulan dengan majikan yang sama dan memaklumkan majikan sekurang-kurangnya 30 hari sebelum tarikh jangkaan bersalin atau seawal mungkin selepas kelahiran. Kelayakan terhad kepada lima kelahiran.")),
    ("🏛️", x("Sabah and Sarawak give the same 98 days and 7 days under their amended Labour Ordinances, from 1 May 2025. There, dad's 7 days start on the day the baby is born. Check the local eligibility rules.", "Sabah dan Sarawak turut memberi cuti 98 hari dan 7 hari di bawah Ordinan Buruh masing-masing yang dipinda, mulai 1 Mei 2025. Di sana, cuti 7 hari bapa bermula pada tarikh bayi lahir. Semak syarat kelayakan negeri.")),
])}</details>
<p class="hint">{x("Federal public service officers follow separate JPA rules. From 1 January 2027, the usual maternity leave range is 60 to 98 days per birth, with up to 490 days of fully paid maternity leave over the course of service. See JPA for the transition and early-return rules.", "Pegawai perkhidmatan awam Persekutuan tertakluk pada peraturan JPA. Mulai 1 Januari 2027, tempoh cuti bersalin lazim ialah 60 hingga 98 hari bagi setiap kelahiran, dengan sehingga 490 hari cuti bersalin bergaji penuh sepanjang perkhidmatan. Rujuk JPA untuk peraturan peralihan dan kembali bertugas awal.")}</p>
{src_line(x, [("JTKSM", "https://jtksm.mohr.gov.my/sites/default/files/2023-06/BPP2023%20-%20Cuti.pdf"),
              (x("Employment Act 1955", "Akta Kerja 1955"), "https://jtksm.mohr.gov.my/sites/default/files/2023-11/Akta%20Kerja%201955%20%28Akta%20265%29.pdf"),
              ("JPA", "https://docs.jpa.gov.my/docs/se/2026/se17112026_JLD.7%289%29_FAQ.pdf"),
              ("JTK Sabah", "https://www.jtksabah.gov.my/utama/pusat-bantuan/soalan-lazim-faq/"),
              ("JTK Sarawak", "https://www2.jtkswk.gov.my/index.php/ms/soalan-lazim/pindaan-ordinan-buruh-sarawak-bab-76")])}
"""
    write_page(lang, "leave.html", x("Maternity leave calculator Malaysia (98 days)", "Kalkulator cuti bersalin Malaysia (98 hari)"),
               x("Calculate your 98 days of maternity leave and 7 days of paternity leave under Malaysia's Employment Act.",
                 "Kira 98 hari cuti bersalin dan 7 hari cuti paterniti di bawah Akta Kerja Malaysia."),
               body)


def p_prices(lang):
    x = tr(lang)
    body = f"""
{page_head(x, "🍼", "t-prices", x("Prices", "Harga"), x("Milk, diapers & essentials", "Harga susu, lampin & barang keperluan"), lead=x("Official shop prices near you.", "Harga kedai rasmi berhampiran anda."), lead_id="pr-updated", extra=tip(x("Shop prices from the government's price survey: PriceCatcher by KPDN, published on data.gov.my. Typical = the middle price across shops. From = 1 in 10 shops charge this or less. Prices change often - check in store.",
                                                                         "Harga kedai daripada tinjauan harga kerajaan: PriceCatcher oleh KPDN, diterbitkan di data.gov.my. Biasa = harga pertengahan di semua kedai. Dari = 1 daripada 10 kedai mengenakan harga ini atau lebih rendah. Harga sering berubah - semak di kedai."), x))}
<section class="filters">
  <p class="pr-lists-lbl" id="pr-lists-lbl">{x("What are you shopping for?", "Anda nak beli apa?")}</p>
  <div class="seg pr-lists" id="pr-lists" role="group" aria-labelledby="pr-lists-lbl">
    <button type="button" data-list="baby" aria-pressed="true"><span aria-hidden="true">👶</span> {x("Baby", "Bayi")}</button>
    <button type="button" data-list="grocery" aria-pressed="false"><span aria-hidden="true">🧺</span> {x("Groceries", "Dapur & rumah")}</button>
    <button type="button" data-list="pantang" aria-pressed="false"><span aria-hidden="true">🍲</span> {x("Pantang", "Pantang")}</button>
  </div>
  <div class="pr-toprow">
  <form class="search-row pr-search" id="pr-search" role="search">
    <div class="search-box">
      <span class="search-ic" aria-hidden="true">🔍</span>
      <input type="search" id="pr-q" autocomplete="off" enterkeyhint="search" placeholder="{x("Search, e.g. onion, Drypers or Mydin", "Cari, cth. bawang, Drypers atau Mydin")}" data-short="{x("Search", "Cari")}" aria-label="{x("Search products or shops", "Cari barang atau kedai")}">
      <button type="button" class="search-x" id="pr-qx" aria-label="{x("Clear search", "Padam carian")}" hidden>✕</button>
    </div>
  </form>
  <details class="pick area-pick" id="pr-area">
    <summary class="pick-btn"><span class="area-txt" id="pr-areatxt">📍 {x("All Malaysia", "Seluruh Malaysia")}</span><span class="area-edit">{x("Change", "Tukar")}</span></summary>
    <div class="pick-panel area-panel">
  <div class="filter-row">
    <select id="pr-state" autocomplete="off" aria-label="{x("State", "Negeri")}"></select>
    <select id="pr-district" autocomplete="off" aria-label="{x("District", "Daerah")}" disabled></select>
    <select id="pr-shop" autocomplete="off" aria-label="{x("Shop", "Kedai")}" disabled><option value="">{x("Shop: choose a state first", "Kedai: pilih negeri dahulu")}</option></select>
  </div>
  <label class="sort-row"><span>⇅ {x("Sort by", "Susun ikut")}</span>
    <select id="pr-sort" autocomplete="off">
      <option value="unit">{x("Cheapest per unit", "Seunit paling murah")}</option>
      <option value="typical">{x("Cheapest typical price", "Harga biasa paling murah")}</option>
      <option value="from">{x("Cheapest 'from' price", "Harga 'dari' paling murah")}</option>
      <option value="az">{x("Name A-Z", "Nama A-Z")}</option>
      <option value="shops">{x("Most shops", "Paling banyak kedai")}</option>
    </select></label>
    </div>
  </details>
  <details class="pick" id="pr-pick">
    <summary class="pick-btn"><span class="pick-lbl"><span aria-hidden="true">☑️</span> <span class="pick-long">{x("Choose items", "Pilih barang")}</span><span class="pick-short">{x("Items", "Barang")}</span></span><span class="pick-count" id="pr-pickcount"></span></summary>
    <div class="pick-panel">
      <div class="pick-scroll">
      <p class="hint">{x("Tick only what you buy - the list below shows just those, with a total.", "Tanda barang yang anda beli sahaja - senarai di bawah akan tunjuk barang itu sahaja, berserta jumlahnya.")}</p>
      <p class="pick-actions"><button type="button" class="link-btn" data-pick="all">{x("Tick all", "Tanda semua")}</button><button type="button" class="link-btn muted" data-pick="none">{x("Clear all", "Kosongkan")}</button><button type="button" class="link-btn muted" data-pick="reset">{x("Back to default", "Pilihan asal")}</button></p>
      <p class="hint pick-nomatch" id="pr-picknone" hidden></p>
      <div id="pr-picklist"></div>
      </div>
      <div class="pick-foot"><button type="button" class="btn pick-done" data-pick="done">{x("Done", "Siap")}</button></div>
    </div>
  </details>
  </div>
  <p class="shop-hint" id="pr-shophint" hidden></p>
  <div class="pr-total" id="pr-total" aria-live="polite"></div>
</section>
<div id="pr-shopres" class="shopres" aria-live="polite" hidden></div>
<div id="pr-tables" aria-live="polite"><p class="muted">{x("Loading prices...", "Memuatkan harga...")}</p></div>
{ad("bottom", x)}
"""
    write_page(lang, "prices.html", x("Baby milk, diaper & essentials prices in Malaysia", "Harga susu bayi, lampin & barang keperluan di Malaysia"),
               x("Compare baby milk, formula, diaper, grocery, laundry and pantang food prices by state and district in Malaysia, from the government's PriceCatcher survey. Tick what you buy for a shopping list with a total, and find the cheapest shops near you.",
                 "Banding harga susu bayi, susu formula, lampin, barang dapur, barang dobi dan bahan masakan pantang mengikut negeri dan daerah, daripada tinjauan PriceCatcher kerajaan. Tanda barang yang anda beli untuk senarai belanja berserta jumlahnya, dan cari kedai paling murah berhampiran anda."),
               body, {"grpOrder": list(GROUPS), "prLists": [[k, g] for k, _i, _e, _m, g in PRICE_LISTS]})


def p_nursery(lang):
    x = tr(lang)
    kinds = [
        ("Taska (childcare centre)", "Taska (taman asuhan kanak-kanak)",
         "For babies and children under 4. Every taska must be registered with the Social Welfare Department (JKM).",
         "Untuk bayi dan kanak-kanak bawah 4 tahun. Setiap taska wajib berdaftar dengan Jabatan Kebajikan Masyarakat (JKM)."),
        ("Tadika (kindergarten)", "Tadika",
         "For children aged 4 to 6. Private tadika register with the Ministry of Education (KPM).",
         "Untuk kanak-kanak berumur 4 hingga 6 tahun. Tadika swasta berdaftar dengan Kementerian Pendidikan (KPM)."),
        ("Government preschools", "Prasekolah kerajaan",
         "KEMAS and PERPADUAN tabika, and preschool classes (prasekolah) in government schools - usually with low fees.",
         "Tabika KEMAS dan PERPADUAN, serta kelas prasekolah di sekolah kerajaan - biasanya yuran rendah."),
    ]
    cards = "".join(f'<details class="acc"><summary>{esc(x(a, b))}</summary><p>{esc(x(c, d))}</p></details>' for a, b, c, d in kinds)
    # Compare tool: mums type in the taska/tadika they visit; ranked by first-year cost.
    nu_extras = [("reg", "Registered (JKM / KPM)", "Berdaftar (JKM / KPM)"), ("cctv", "CCTV for parents", "CCTV untuk ibu bapa"),
                 ("meals", "Meals included", "Makanan termasuk"), ("halal", "Halal food", "Makanan halal"),
                 ("near", "Near home / work", "Dekat rumah / tempat kerja"), ("transport", "Transport", "Pengangkutan")]
    with open(os.path.join(HERE, "site-data", "nursery.json"), encoding="utf-8") as f:
        NUD = json.load(f)
    NU = NUD["options"]
    def nu_fee(o):
        return x(o["fee_en"], o["fee_ms"])
    nu_opts = "".join(
        '<optgroup label="' + esc(lbl) + '">'
        + "".join(f'<option value="{esc(o["id"])}">{esc(o["name"])} · {esc(nu_fee(o))}</option>' for o in NU if o.get("sector", "gov") == sec) + "</optgroup>"
        for sec, lbl in (("gov", x("Government (fees published)", "Kerajaan (yuran diterbitkan)")),
                         ("private", x("Private chains (fees published)", "Rangkaian swasta (yuran diterbitkan)"))))
    nu_cards = []
    for i in range(1, 5):
        chips = "".join(f'<label class="chip"><input type="checkbox" name="inc" value="{k}"><span>{esc(x(en, ms))}</span></label>'
                        for k, en, ms in nu_extras)
        nu_cards.append(f"""<div class="quote" data-q="{i}"{" hidden" if i > 2 else ""}>
  <div class="q-head"><span class="q-num">{i}</span>
    <select name="preset" aria-label="{x("Choose a taska or tadika", "Pilih taska atau tadika")} {i}">
      <option value="">{x("Choose, or enter your own...", "Pilih, atau isi sendiri...")}</option>{nu_opts}</select></div>
  <p class="q-sum" hidden></p>
  <details class="q-edit"><summary>{x("Edit / enter your own", "Ubah / isi sendiri")}</summary>
  <div class="q-fields">
    <label class="field q-name">{x("Name", "Nama")}<input type="text" name="name" maxlength="60" autocomplete="off" placeholder="{x("Name of taska / tadika", "Nama taska / tadika")}"></label>
    <label class="field">{x("Monthly fee (RM)", "Yuran bulanan (RM)")}<input type="number" name="fee" min="0" inputmode="decimal"></label>
    <label class="field">{x("Registration + deposit (RM)", "Pendaftaran + deposit (RM)")}<input type="number" name="reg_fee" min="0" inputmode="decimal"></label>
    <label class="field">{x("Opens", "Buka")}<input type="time" name="open"></label>
    <label class="field">{x("Closes", "Tutup")}<input type="time" name="close"></label>
    <label class="field">{x("Children per carer", "Kanak-kanak/pengasuh")}<input type="number" name="ratio" min="1" max="30" inputmode="numeric"></label>
  </div>
  <div class="chips">{chips}</div>
  </details>
</div>""")
    nu_dir = []
    for o in NU:
        rows = (f'<div>{x("Monthly", "Sebulan")}<strong>{esc(nu_fee(o))}</strong></div>'
                f'<div>{x("Registration", "Pendaftaran")}<strong>{x("Free", "Percuma") if o["reg"] == 0 else (_rm(o["reg"]) if o["reg"] else x("Ask", "Tanya"))}</strong></div>'
                f'<div>{x("Ages", "Umur")}<strong>{esc(o["ages"])} {x("years", "tahun")}</strong></div>')
        body_ = (f'<div class="pc-rows">{rows}</div>' + pc_detail(x, o) +
                 f'<p class="pc-actions"><button type="button" class="btn" data-nu-add="{esc(o["id"])}">+ {x("Add to comparison", "Tambah ke perbandingan")}</button>'
                 f'<a class="btn ghost" href="{esc(o["source_url"])}" target="_blank" rel="noopener">{x("Official page", "Laman rasmi")} ↗</a>'
                 + (f'<a class="btn ghost" href="{esc(o["apply_url"])}" target="_blank" rel="noopener">{x("Apply", "Mohon")} ↗</a>' if o.get("apply_url") else "")
                 + f'<span class="small muted">{x("checked", "disemak")} {_dmy(o["checked"], lang)}</span></p>')
        if o.get("sector") == "private":
            kind = x("Private tadika (chain)", "Tadika swasta (rangkaian)") if o["kind"] == "tadika" else x("Private playschool (chain)", "Playschool swasta (rangkaian)")
        else:
            kind = x("Government tadika", "Tadika kerajaan") if o["kind"] == "tadika" else x("Government taska", "Taska kerajaan")
        year = (o["fee"] * 12 + (o["reg"] or 0)) if o["fee"] is not None else 999999
        nsort = {"year": year, "name": o["name"].lower(), "age": int(o["ages"].split("-")[0])}
        nu_dir.append(pcard(x, kind, o["icon"], o["name"], x(o["area_en"], o["area_ms"]) if o.get("area_en") else x("All over Malaysia", "Seluruh Malaysia"),
                            f'{x("Ages", "Umur")} {esc(o["ages"])}', esc(nu_fee(o)) + (f'<small>{x("a month", "sebulan")}</small>' if o["fee"] else ""), body_,
                            sort=nsort))
    gask = NUD.get("gov_ask", [])
    gask_html = ("" if not gask else
                 f'<details class="acc"><summary>{x("State-run taska with no fee online - call them", "Taska kerajaan negeri tanpa yuran dalam talian - hubungi mereka")}</summary><ul>'
                 + "".join(f'<li><a href="{esc(a["url"])}" target="_blank" rel="noopener">{esc(a["name"])}</a> <span class="muted">· {esc(a["state"])}</span><br>'
                           f'<span class="small">{esc(x(a["note_en"], a["note_ms"]))}</span></li>' for a in gask) + "</ul></details>")
    help_cards = []
    for h in NUD.get("help", []):
        loc = x("All over Malaysia", "Seluruh Malaysia") if h["state"] == "*" else h["state"]
        hb = (pc_detail(x, h) +
              f'<p class="pc-actions"><a class="btn" href="{esc(h["source_url"])}" target="_blank" rel="noopener">{x("Official page", "Laman rasmi")} ↗</a>'
              f'<span class="small muted">{x("checked", "disemak")} {_dmy(h["checked"], lang)}</span></p>')
        help_cards.append(pcard(x, x("Help with fees", "Bantuan yuran"), h["icon"], x(h["name_en"], h["name_ms"]), loc,
                                esc(x(h["who_en"], h["who_ms"])), esc(x(h["amount_en"], h["amount_ms"])), hb, state=h["state"]))
    help_states = sorted({h["state"] for h in NUD.get("help", []) if h["state"] != "*"})
    nu_help = f"""<p class="dp-intro">{x("Official help with taska and tadika fees. Tap your state to see what you may get there - the ones marked 'All over Malaysia' apply everywhere.",
                                       "Bantuan rasmi untuk yuran taska dan tadika. Pilih negeri anda - yang bertanda 'Seluruh Malaysia' terpakai di semua negeri.")}</p>
{state_chips(x, "help-list", help_states)}
<div class="pgrid" id="help-list">{"".join(help_cards)}</div>
<aside class="box note">{ico_list([
    ("🔎", x("See the state schemes listed here for local childcare fee help", "Lihat skim negeri yang disenaraikan di sini untuk bantuan yuran penjagaan anak")),
    ("🇲🇾", x("Elsewhere, use the national subsidy and tax relief above", "Di negeri lain, gunakan subsidi kebangsaan dan pelepasan cukai di atas")),
    ("🏢", x("Ask your state assemblyman's (ADUN) office about local aid", "Tanya pejabat ADUN anda tentang bantuan setempat")),
])}</aside>"""
    nu_compare = f"""<p class="dp-intro">{x("Government taska and tadika - and a few private chains - publish their fees, so you can add them straight to your comparison. Most private ones don't - visit them, then enter their quote.",
                                         "Taska dan tadika kerajaan - serta beberapa rangkaian swasta - menyiarkan yuran mereka, jadi anda boleh terus menambahnya ke perbandingan. Kebanyakan yang swasta tidak - lawat dahulu, kemudian masukkan sebut harga mereka.")}</p>
{sort_select(x, "nu-list", [("year:asc", "Cheapest first", "Paling murah dahulu"), ("age:asc", "Youngest age first", "Umur paling muda dahulu"),
                            ("name:asc", "Name A-Z", "Nama A-Z")])}
<div class="pgrid" id="nu-list">{"".join(nu_dir)}</div>
{gask_html}
<section class="card" id="nu-compare">
  <h2>{x("Compare taska & tadika", "Banding taska & tadika")} {tip(x("Pick a government option or enter what a centre told you. We rank them by first-year cost (12 months of fees plus registration and deposit). Saved only on this phone.",
                                                                   "Pilih pilihan kerajaan atau masukkan apa yang pusat beritahu anda. Kami susun mengikut kos tahun pertama (12 bulan yuran serta pendaftaran dan deposit). Disimpan dalam telefon ini sahaja."), x)}</h2>
  <div class="quotes">{"".join(nu_cards)}</div>
  <div class="q-actions">
    <button type="button" class="link-btn" id="nu-add">+ {x("Add another", "Tambah lagi")}</button>
    <button type="button" class="link-btn muted" id="nu-clear" data-confirm="{x("Clear all the prices you've typed in?", "Padam semua harga yang anda masukkan?")}" data-yes="{x("Clear all", "Padam semua")}">{x("Clear all", "Padam semua")}</button>
  </div>
  <div id="nu-result" aria-live="polite"></div>
</section>"""
    type_rows = [
        ("🧸", "Taska", "Taska", "Under 4", "Bawah 4 tahun", "JKM", "JKM", "Private: varies by area", "Swasta: berbeza ikut kawasan"),
        ("🎒", "Tadika (private)", "Tadika swasta", "4 - 6", "4 - 6 tahun", "KPM", "KPM", "Varies by area", "Berbeza ikut kawasan"),
        ("🏫", "Tabika (government)", "Tabika (kerajaan)", "4 - 6", "4 - 6 tahun", "KEMAS · Perpaduan", "KEMAS · Perpaduan", "Usually low", "Biasanya rendah"),
        ("🏫", "Prasekolah KPM", "Prasekolah KPM", "5 - 6", "5 - 6 tahun", "KPM (government schools)", "KPM (sekolah kerajaan)", "Usually low", "Biasanya rendah"),
    ]
    # What the words mean - MyGOV early-childhood pages, updated 13 Mar 2026.
    type_words = ico_list([
        ("🧸", x("<strong>Taska</strong> (taman asuhan kanak-kanak): care for babies and children under 4. By law (Act 308), every taska must be registered with JKM.",
                 "<strong>Taska</strong> (taman asuhan kanak-kanak): penjagaan untuk bayi dan kanak-kanak bawah 4 tahun. Mengikut undang-undang (Akta 308), setiap taska wajib berdaftar dengan JKM.")),
        ("🎒", x("<strong>Tadika</strong>: a private kindergarten for ages 4 to 6, registered with the Ministry of Education (KPM). A tadika that teaches a religious curriculum must also register with the state Islamic religious department or council.",
                 "<strong>Tadika</strong>: tadika swasta untuk kanak-kanak 4 hingga 6 tahun, berdaftar dengan Kementerian Pendidikan (KPM). Tadika yang mengajar kurikulum agama juga perlu berdaftar dengan Jabatan atau Majlis Agama Islam Negeri.")),
        ("🏫", x("<strong>Tabika</strong> (taman bimbingan kanak-kanak): the government's own preschools for ages 4 to 6. Tabika KEMAS gives priority to lower-income (B40) families and rural areas; Tabika Perpaduan is run by the National Unity Department. Both follow the national preschool curriculum.",
                 "<strong>Tabika</strong> (taman bimbingan kanak-kanak): prasekolah kerajaan untuk kanak-kanak 4 hingga 6 tahun. Tabika KEMAS mengutamakan keluarga B40 dan kawasan luar bandar; Tabika Perpaduan dikendalikan oleh Jabatan Perpaduan Negara dan Integrasi Nasional. Kedua-duanya mengikut Kurikulum Standard Prasekolah Kebangsaan.")),
        ("🏫", x('<strong>Prasekolah KPM</strong>: preschool classes in government primary schools for ages 5 and 6. Apply online at <a href="https://eprasekolah.moe.gov.my/" target="_blank" rel="noopener">e-Prasekolah</a> from 1 March to 30 April of the year before.',
                 '<strong>Prasekolah KPM</strong>: kelas prasekolah di sekolah rendah kerajaan untuk kanak-kanak 5 dan 6 tahun. Mohon dalam talian melalui <a href="https://eprasekolah.moe.gov.my/" target="_blank" rel="noopener">e-Prasekolah</a> dari 1 Mac hingga 30 April tahun sebelumnya.')),
    ])
    mygov_ecce = "https://www.malaysia.gov.my/my/personas/ibu-bapa-kepada-anak-kecil-0-6-tahun/menghantar-anak-ke-pusat-jagaan/pendidikan-awal-kanak-kanak-di-malaysia"
    mygov_taska = "https://www.malaysia.gov.my/my/personas/ibu-bapa-kepada-anak-kecil-0-6-tahun/menghantar-anak-ke-pusat-jagaan/taman-asuhan-kanak-kanak-taska"
    reg_card = f"""<section class="card" id="nu-registered">
  <h2>✅ {x("Is it registered? Check the official lists", "Adakah ia berdaftar? Semak senarai rasmi")}</h2>
  <p>{x("By law, every taska must be registered with JKM (Child Care Centre Act 1984). On JKM's list, choose your state and district: each taska shows its registration number and the dates the registration is valid.",
        "Mengikut undang-undang, setiap taska wajib berdaftar dengan JKM (Akta Taman Asuhan Kanak-Kanak 1984). Dalam senarai JKM, pilih negeri dan daerah: setiap taska menunjukkan nombor pendaftaran dan tempoh sah pendaftarannya.")}</p>
  <div class="btn-row">
    <a class="btn" href="https://www.jkm.gov.my/main/taska" target="_blank" rel="noopener">{x("JKM registered taska", "Taska berdaftar JKM")} ↗</a>
    <a class="btn ghost" href="https://www.kemas.gov.my/taska/" target="_blank" rel="noopener">Taska KEMAS ↗</a>
    <a class="btn ghost" href="https://www.jpnin.gov.my/web/taska-perpaduan" target="_blank" rel="noopener">Taska Perpaduan ↗</a>
  </div>
  <ul>
    <li>{x("Not on the list, or the dates have passed? Ask the taska to show its JKM certificate. To report an unregistered taska, call Talian Kasih 15999 or your nearest welfare office.",
           "Tiada dalam senarai, atau tempohnya sudah tamat? Minta taska menunjukkan sijil JKM. Untuk melaporkan taska tidak berdaftar, hubungi Talian Kasih 15999 atau pejabat kebajikan masyarakat terdekat.")}</li>
    <li>{x("Private tadika: ask to see its registration with the Ministry of Education (KPM).", "Tadika swasta: minta untuk melihat pendaftarannya dengan Kementerian Pendidikan (KPM).")}</li>
  </ul>
  <p class="hint">{x("Source", "Sumber")}: <a href="{mygov_taska}" target="_blank" rel="noopener">MyGOV</a> ({x("updated 13 Mar 2026", "dikemas kini 13 Mac 2026")})</p>
</section>"""
    type_table = ('<div class="table-wrap"><table class="types"><thead><tr><th>' + x("Type", "Jenis") + "</th><th>" + x("Ages", "Umur") +
                  "</th><th>" + x("Overseen by", "Di bawah seliaan") + '</th><th class="hide-sm">' + x("Fees", "Yuran") + "</th></tr></thead><tbody>" +
                  "".join(f'<tr><td><span aria-hidden="true">{ic}</span> <strong>{esc(x(te, tm))}</strong></td><td>{esc(x(ae, am))}</td>'
                          f'<td>{esc(x(re, rm_))}</td><td class="hide-sm">{esc(x(fe, fm))}</td></tr>'
                          for ic, te, tm, ae, am, re, rm_, fe, fm in type_rows) + "</tbody></table></div>")
    checks_en = [
        "Is it registered? A registered taska shows its JKM certificate and registration plaque - ask to see them.",
        "Are the carers trained (for example JKM's basic childcare course, KAAK)?",
        "How many children does each carer look after?",
        "Is there CCTV, and can parents view it?",
        "What food is served (halal?), and where do the children nap?",
        "What happens when a child is sick?",
        "Do the opening hours fit your working hours? Is there a late fee?",
        "Fees, deposit and extra charges - get them in writing.",
        "What is the emergency plan, and where is the nearest clinic?",
    ]
    checks_ms = [
        "Adakah ia berdaftar? Taska berdaftar mempamerkan sijil JKM dan plak berdaftar - minta untuk melihatnya.",
        "Adakah pengasuh terlatih (contohnya Kursus Asas Asuhan Kanak-Kanak, KAAK, oleh JKM)?",
        "Berapa kanak-kanak yang dijaga oleh setiap pengasuh?",
        "Adakah CCTV, dan bolehkah ibu bapa melihatnya?",
        "Apakah makanan yang disediakan (halal?), dan di mana kanak-kanak tidur?",
        "Apa berlaku jika anak sakit?",
        "Adakah waktu operasi sesuai dengan waktu kerja anda? Adakah caj lewat?",
        "Yuran, deposit dan caj tambahan - minta secara bertulis.",
        "Apakah pelan kecemasan, dan di mana klinik terdekat?",
    ]
    ql = "".join(f"<li>{esc(q)}</li>" for q in (checks_ms if lang == "ms" else checks_en))
    near_taska = "https://www.google.com/maps/search/?api=1&query=" + quote_plus("taska near me")
    near_tadika = "https://www.google.com/maps/search/?api=1&query=" + quote_plus("tadika near me")
    body = f"""
{page_head(x, "🧸", "t-nursery", x("After the birth", "Selepas bersalin"), x("Taska & tadika", "Taska & tadika"),
             x("Find, check and compare childcare near you.", "Cari, semak dan banding penjagaan anak berhampiran anda."))}
{tabbar(x, "nu", [("find", "📍", "Find near you", "Cari berhampiran", "Google Maps", "taska & tadika", "taska & tadika", False),
                    ("compare", "⚖️", "Compare", "Banding", x("Free – RM900 a month", "Percuma – RM900 sebulan"), "published fees + your quotes", "yuran diterbitkan + sebut harga anda", False),
                    ("help", "💸", "Help with fees", "Bantuan yuran", x("Up to RM180 a month", "Sehingga RM180 sebulan"), "subsidies & tax relief", "subsidi & pelepasan cukai", False),
                    ("guide", "📚", "Types & checks", "Jenis & semakan", x("Taska · Tadika", "Taska · Tadika"), "what to ask", "apa perlu ditanya", False)],
                prompt=x("Tap what you need:", "Pilih apa yang anda perlukan:"))}
<div class="dpanel" role="tabpanel" id="tp-nu-find" aria-labelledby="tb-nu-find" data-group="nu" data-tab="find">
<section class="card" id="nursery-tool">
  <div class="btn-row">
    <a class="btn" id="nu-near-taska" href="{near_taska}" target="_blank" rel="noopener">📍 {x("Taska near me", "Taska berhampiran")}</a>
    <a class="btn" id="nu-near-tadika" href="{near_tadika}" target="_blank" rel="noopener">📍 {x("Tadika near me", "Tadika berhampiran")}</a>
    {tip(x("Opens Google Maps, which uses your phone's location.", "Membuka Google Maps, yang menggunakan lokasi telefon anda."), x)}
  </div>
  <div class="filter-row">
    <select id="nu-state" aria-label="{x("State", "Negeri")}"></select>
    <select id="nu-district" aria-label="{x("District", "Daerah")}" disabled></select>
  </div>
  <div class="btn-row" id="nu-area-links" hidden>
    <a class="btn ghost" id="nu-taska" href="#" target="_blank" rel="noopener"></a>
    <a class="btn ghost" id="nu-tadika" href="#" target="_blank" rel="noopener"></a>
  </div>
</section>
{reg_card}
</div>
<div class="dpanel" role="tabpanel" id="tp-nu-compare" aria-labelledby="tb-nu-compare" data-group="nu" data-tab="compare">
{nu_compare}
</div>
<div class="dpanel" role="tabpanel" id="tp-nu-help" aria-labelledby="tb-nu-help" data-group="nu" data-tab="help">
{nu_help}
</div>
<div class="dpanel" role="tabpanel" id="tp-nu-guide" aria-labelledby="tb-nu-guide" data-group="nu" data-tab="guide">
<h2>{x("Taska, tadika, tabika or prasekolah?", "Taska, tadika, tabika atau prasekolah?")}</h2>
{type_table}
{type_words}
<p class="hint">{x("Source", "Sumber")}: <a href="{mygov_ecce}" target="_blank" rel="noopener">MyGOV</a> ({x("updated 13 Mar 2026", "dikemas kini 13 Mac 2026")})</p>
<div class="acc-list">
<details class="acc"><summary>{x("Check before you choose", "Semak sebelum memilih")}</summary><ol>{ql}</ol></details>
<details class="acc"><summary>{x("Tax relief for fees", "Pelepasan cukai yuran")}</summary><ul>
<li>{x("For assessment year 2026, the RM3,000 childcare relief covers eligible registered taska, tadika, day care and transit centres for children aged 12 or under.",
       "Bagi tahun taksiran 2026, pelepasan RM3,000 merangkumi yuran taska, tadika, pusat jagaan harian dan pusat transit berdaftar yang layak bagi anak berumur 12 tahun ke bawah.")}
<a href="{t3.HASIL_CHILDCARE_2026}" target="_blank" rel="noopener">HASiL ↗</a></li>
</ul></details>
</div>
</div>
{ad("in_content", x)}
{contact_cta(x, "Run a taska or tadika? Ask us about being listed here.", "Mengusahakan taska atau tadika? Tanya kami tentang penyenaraian di sini.")}
"""
    write_page(lang, "nursery.html", x("Find a taska or tadika near you", "Cari taska atau tadika berhampiran"),
               x("Find a taska (childcare centre) or tadika (kindergarten) near you in Malaysia, check it is registered with JKM, compare fees, and the questions to ask before you choose.",
                 "Cari taska atau tadika berhampiran anda, semak sama ada ia berdaftar dengan JKM, banding yuran, dan soalan yang perlu ditanya sebelum memilih."),
               body, {"nu": NU})


def lmp_hint(x, href="#day1"):
    """One line under a 'first day of your last period' date box, linking to the full explanation."""
    return (f'''<p class="hint lmp-hint">{x("Day 1 = the first day of red period bleeding, not the spotting before it.", "Hari pertama = hari pertama darah haid merah mengalir, bukan tompok darah sebelumnya.")} '''
            f'''<a href="{href}">{x("How to tell", "Cara mengenal pasti")} {"↓" if href.startswith("#") else "→"}</a></p>''')


def lmp_explainer(x, fold=False):
    """What 'first day of your last period' means: what a period is, day 1 vs spotting, blood colours.
    NHS periods pages + UHCW NHS fertility booklet ('first full day of red bleeding'), checked 30 Nov 2026.
    fold=True gives a fold-out (opens when someone follows a #day1 link)."""
    title = x("What does “first day of your last period” mean?", "Apa maksud “hari pertama haid terakhir”?")
    body = f'''{tl_list([
    ("🌱", x("Every month", "Setiap bulan"), x("The lining of your womb thickens to get ready for a baby", "Lapisan dinding rahim menebal sebagai persediaan untuk kehamilan")),
    ("📉", x("No egg fertilised", "Tiada telur disenyawakan"), x("Your hormones (oestrogen and progesterone) drop", "Paras hormon (estrogen dan progesteron) menurun")),
    ("🩸", x("Your period", "Haid"), x("The lining comes away with some blood - the day it starts is <strong>day 1</strong> of your cycle", "Lapisan itu tertanggal dan keluar bersama sedikit darah - hari ia bermula ialah <strong>hari pertama</strong> kitaran anda")),
])}
  <h3>{x("How to tell which day is day 1", "Cara mengenal pasti hari pertama")}</h3>
  <ul class="flow-guide">
    <li><span class="fg-dot fg-red" aria-hidden="true"></span><span><strong>{x("Red blood that flows - you need a pad", "Darah merah yang mengalir - perlu pakai tuala wanita")}</strong><br>{x("This is day 1. Fertility clinics count day 1 as the first full day of red bleeding.", "Inilah hari pertama. Klinik kesuburan mengira hari pertama sebagai hari pertama darah merah benar-benar mengalir.")}</span></li>
    <li><span class="fg-dot fg-brown" aria-hidden="true"></span><span><strong>{x("A few brown or pink spots before the flow starts", "Beberapa tompok perang atau merah jambu sebelum darah mengalir")}</strong><br>{x("Not day 1 yet - wait for the red flow and count from that day.", "Belum hari pertama - tunggu darah merah mengalir dan kira dari hari itu.")}</span></li>
    <li><span class="fg-dot fg-pink" aria-hidden="true"></span><span><strong>{x("Pink or brown at the end of your period", "Merah jambu atau perang di hujung haid")}</strong><br>{x("Normal - blood is red on the heaviest days and turns pink or brown on lighter days.", "Normal - darah berwarna merah pada hari paling banyak, dan menjadi merah jambu atau perang pada hari yang lebih sedikit.")}</span></li>
  </ul>
  {ico_list([
      ("🗓️", x("A period usually lasts 2 to 7 days (about 5 on average) - heaviest in the first 2 days", "Haid biasanya berlangsung 2 hingga 7 hari (purata lebih kurang 5 hari) - paling banyak pada 2 hari pertama")),
      ("🩸", x("Most women lose about 20 to 90 ml of blood - roughly 1 to 5 tablespoons", "Kebanyakan wanita kehilangan lebih kurang 20 hingga 90 ml darah - kira-kira 1 hingga 5 sudu besar")),
  ])}
'''
    if fold:
        return f'<details class="acc" id="day1"><summary>{title}</summary>{body}</details>'
    return f'<section class="card" id="day1">\n  <h2>{title}</h2>\n{body}</section>'


def src_line(x, items):
    """'Sources:' line with links. items: [(label, url)]"""
    return (f'<p class="small muted src-line">{x("Sources", "Sumber")}: '
            + " · ".join(f'<a href="{esc(u)}" target="_blank" rel="noopener">{esc(l)}</a>' for l, u in items)
            + f'. {x("General information only - follow your doctor or klinik.", "Maklumat umum sahaja - ikut nasihat doktor atau klinik anda.")}</p>')


def photo_fold(x, *keys):
    """Closed 'Lihat gambar sebenar' fold with free-licence photos (content/photos.py: Wikimedia Commons, or CC BY journal
    figures via Open-i), each credited (author, licence link, file page / article). The address is in data-src;
    app.js photoFolds() sets src only when the fold is opened, so nothing loads before that (the privacy page says so)."""
    figs = []
    for k in keys:
        p = ph.get(k)
        lic = (f'<a href="{p["licurl"]}" target="_blank" rel="noopener license">{p["lic"]}</a>' if p["licurl"]
               else x("public domain", "domain awam"))
        figs.append(
            f'<figure class="photo"><img data-src="{esc(p["src"])}" width="500" height="{p["h"]}" decoding="async" '
            f'alt="{esc(x(*p["alt"]))}"><figcaption>{esc(x(*p["cap"]))}'
            f'<span class="ph-credit">{x("Photo", "Foto")}: {esc(p["author"])} · {lic} · '
            f'<a href="{esc(p["page"])}" target="_blank" rel="noopener">{esc(p["srcname"])}</a></span></figcaption></figure>')
    label = x("See real photos" if len(keys) > 1 else "See a real photo", "Lihat gambar sebenar")
    return (f'<details class="photo-fold"><summary><span aria-hidden="true">📷</span> {label}</summary>'
            f'<div class="photo-grid">{"".join(figs)}</div>'
            f'<p class="small muted ph-note">{x("Every baby looks a little different. Not sure? Ask your klinik.", "Setiap bayi kelihatan sedikit berbeza. Ragu-ragu? Tanya klinik.")}</p></details>')


def p_antenatal(lang):
    x = tr(lang)
    items = [[k, a, b, ico, x(en, ms), x(te, tm), ln] for k, a, b, ico, en, ms, te, tm, ln in tp.ANTENATAL]
    body = f"""
{page_head(x, "🩺", "t-ante", x("Pregnant", "Sedang hamil"), x("Antenatal check-ups", "Pemeriksaan antenatal"),
           x("Your klinik visits, tests and vaccines - with dates.", "Lawatan klinik, ujian dan vaksin anda - beserta tarikh."))}
<p class="tool-links"><a class="btn ghost" href="buku-pink.html">{x("First visit? How to open your buku pink", "Lawatan pertama? Cara buka buku pink")} →</a></p>
<section class="card" id="ante-tool">
  <div class="due-row"><label class="field grow">{x("When is your due date?", "Bila tarikh jangkaan bersalin anda?")}<small class="field-hint">{x("Use the due date your clinic gave you. These dates are for planning. Follow the appointments in your buku pink.", "Gunakan tarikh jangkaan bersalin yang diberi oleh klinik. Tarikh di sini sebagai panduan. Ikut janji temu dalam buku pink anda.")}</small><input type="date" id="ante-due"></label></div>
  <div id="ante-result" aria-live="polite"></div>
  <h3 class="ante-h">{x("How often", "Kekerapan")}</h3>
  <p>{x("For an uncomplicated pregnancy, KKM suggests visits before 12 weeks and at 16–20, 24–26, 28–30, 32–34 and 35–36 weeks. From 37 weeks onward, the suggested visits differ for first and later pregnancies. Your clinic may schedule more visits if you need closer monitoring.",
        "Bagi kehamilan tanpa komplikasi, KKM mencadangkan pemeriksaan sebelum 12 minggu serta pada 16–20, 24–26, 28–30, 32–34 dan 35–36 minggu. Mulai minggu ke-37, jadual yang disarankan berbeza antara kehamilan pertama dan seterusnya. Klinik mungkin menjadualkan lebih banyak lawatan jika anda perlu dipantau dengan lebih rapi.")}</p>
  <p class="hint">✅ {x("Tick each one when it's done - saved on this phone.", "Tandakan setiap satu apabila selesai - disimpan dalam telefon ini.")}</p>
  <p class="hint">📘 {x("After the birth, your baby gets their own health record book, with check-ups from birth to 6 years.", "Selepas bersalin, bayi akan menerima buku rekod kesihatannya sendiri, dengan jadual pemeriksaan dari lahir hingga 6 tahun.")}
  <a href="klinik.html#record-book">{x("About the record book & check-up schedule", "Tentang buku rekod & jadual pemeriksaan")} →</a></p>
</section>
<section class="card">
  <h2>{x("After the birth", "Selepas bersalin")}</h2>
  <p>{x("KKM schedules a clinic check around day 30 after birth. If you had gestational diabetes, KKM recommends a follow-up glucose test around 6 weeks after birth. Confirm both dates with your clinic.",
        "KKM menjadualkan pemeriksaan di klinik sekitar hari ke-30 selepas bersalin. Jika anda menghidap diabetes semasa hamil, KKM mengesyorkan ujian glukosa susulan sekitar 6 minggu selepas bersalin. Sahkan kedua-dua tarikh dengan klinik.")}</p>
  <p><a href="recovery.html">{x("Recovery and postnatal care", "Pemulihan dan penjagaan selepas bersalin")} →</a></p>
</section>
{danger(x)}
{ad("in_content", x)}
{src_line(x, [("KKM Perinatal Care Manual", "https://hq.moh.gov.my/bpkk/images/PERINATAL_CARE_MANUAL_4th_Edition_2020_11Mei2023.pdf#page=77"),
              (x("KKM diabetes in pregnancy guideline", "Panduan KKM diabetes semasa hamil"), "https://www.moh.gov.my/images/04-penerbitan/penerbitan-klinikal/panduan-amalan-klinikal/Management%20Of%20Diabetes%20n%20Pregnancy.pdf"),
              (x("KKM postnatal care", "Penjagaan postnatal KKM"), "https://hq.moh.gov.my/bpkk/index.php/perkhidmatan-yang-disediakan/postnatal/objektif"),
              (x("KKM Tdap circular", "Pekeliling vaksin Tdap KKM"), "https://hq.moh.gov.my/bpkk/images/Penerbitan/Surat_Pekeliling_KPK_berkaitan_Pelaksanaan_Pemberian_Vaksin_Tdap_kepada_Ibu_Hamil.pdf#page=2"),
              (x("NHS: baby's movements", "NHS: pergerakan bayi"), "https://www.nhs.uk/pregnancy/keeping-well/your-babys-movements/")])}
"""
    write_page(lang, "antenatal.html", x("Antenatal check-up schedule Malaysia (KKM)", "Jadual pemeriksaan antenatal (KKM)"),
               x("Plan your antenatal visits in Malaysia, from opening your buku pink to glucose screening when indicated and free Tdap at 28–32 weeks.",
                 "Rancang lawatan antenatal di Malaysia, daripada membuka buku pink hingga ujian glukosa jika diperlukan dan vaksin Tdap percuma pada 28–32 minggu."),
               body, {"ante": items})


def p_buku_pink(lang):
    x = tr(lang)
    clinic_directory = "https://www.moh.gov.my/component/content/category/fasiliti-kesihatan-kkm/klinik-kesihatan"
    clinic_checklist = "https://jknjohor.moh.gov.my/pkdsegamat/klinik-kesihatan-ibu-dan-anak/"
    body = f"""
{page_head(x, "📕", "t-ante", x("Pregnant", "Sedang hamil"),
           x("How to open your buku pink", "Cara buka buku pink"),
           x("Call your Klinik Kesihatan as soon as you know you're pregnant. KKM recommends a first antenatal visit as early as possible, preferably before 12 weeks. If you're already past 12 weeks, call now to book your first visit.",
             "Hubungi Klinik Kesihatan sebaik sahaja anda tahu anda hamil. KKM menggalakkan pemeriksaan antenatal pertama dibuat seawal mungkin, sebaik-baiknya sebelum 12 minggu. Jika kandungan sudah melebihi 12 minggu, hubungi klinik sekarang untuk buat janji temu pertama."))}
<section class="card" id="appointment">
  <h2>{x("How to book your first visit", "Cara buat janji temu pertama")}</h2>
  <ol>
    <li>{x("Look up a Klinik Kesihatan near your home in the KKM directory.",
           "Cari Klinik Kesihatan berhampiran rumah anda dalam direktori KKM.")}</li>
    <li>{x("Call and say you want to register your pregnancy and open a buku pink. Give your home address and ask which clinic covers it.",
           "Telefon dan beritahu anda mahu daftar kehamilan dan buka buku pink. Berikan alamat rumah dan tanya klinik mana yang menjaga kawasan anda.")}</li>
    <li>{x("Ask how to book, which session to attend and which documents to bring. If you've already had a scan or check-up elsewhere, tell the clinic when you call.",
           "Tanya cara buat janji temu, sesi yang perlu dihadiri dan dokumen yang perlu dibawa. Jika anda sudah buat imbasan atau pemeriksaan di tempat lain, maklumkan kepada klinik semasa menelefon.")}</li>
  </ol>
  <p><a class="btn ghost" href="{clinic_directory}" target="_blank" rel="noopener">{x("Find a Klinik Kesihatan", "Cari Klinik Kesihatan")} ↗</a></p>
</section>
<section class="card" id="documents">
  <h2>{x("What to bring", "Apa yang perlu dibawa")}</h2>
  <p>{x("Bring your own ID and confirm the rest with your clinic. As an example, the Segamat District Health Office lists these documents for its first visit.",
        "Bawa kad pengenalan anda dan semak dokumen lain dengan klinik. Sebagai contoh, Pejabat Kesihatan Daerah Segamat menyenaraikan dokumen ini untuk lawatan pertama.")}</p>
  <ul>
    <li>{x("Your identity card.", "Kad pengenalan anda.")}</li>
    <li>{x("A recent electricity or water bill to confirm your home address.",
           "Bil elektrik atau air terkini untuk mengesahkan alamat rumah.")}</li>
    <li>{x("A copy of your husband's identity card or your marriage certificate, where applicable. Segamat's guidance says single mums can skip this item.",
           "Salinan kad pengenalan suami atau sijil nikah, jika berkenaan. Panduan Segamat menyatakan ibu tunggal tidak perlu membawa dokumen ini.")}</li>
    <li>{x("A referral letter from another doctor or clinic, if you have one.",
           "Surat rujukan daripada doktor atau klinik lain, jika ada.")}</li>
  </ul>
  <p><a href="{clinic_checklist}" target="_blank" rel="noopener">{x("Segamat's first-visit checklist", "Senarai dokumen lawatan pertama di Segamat")} ↗</a></p>
  <p>{x("If you don't have a document, call the clinic to ask what they can accept. If you remember it, note the first day of your last period for the nurse.",
        "Jika ada dokumen yang tiada, telefon klinik dan tanya apa yang boleh diterima sebagai ganti. Jika ingat, catat tarikh hari pertama haid terakhir untuk diberitahu kepada jururawat.")}</p>
</section>
<section class="card" id="first-visit">
  <h2>{x("What happens at the first visit?", "Apa berlaku semasa lawatan pertama?")}</h2>
  <p>{x("The clinic asks about your health and any previous pregnancies. It checks your blood pressure, height and weight. The first visit also includes urine and blood tests. Ask the clinic when any scan or extra checks will be done.",
        "Pihak klinik akan bertanya tentang kesihatan dan sejarah kehamilan anda. Tekanan darah, tinggi dan berat badan akan diperiksa. Lawatan pertama juga melibatkan ujian air kencing dan darah. Tanya klinik bila imbasan atau pemeriksaan tambahan akan dibuat.")}</p>
  <p>{x("Your buku pink is your copy of the Maternal Health Record. Bring it to pregnancy appointments at government or private clinics and hospitals. Before you leave, check when your next visit is and save the clinic's number.",
        "Buku pink ialah salinan Rekod Kesihatan Ibu untuk simpanan anda. Bawa buku ini setiap kali mendapatkan pemeriksaan kehamilan di klinik atau hospital kerajaan atau swasta. Sebelum pulang, semak tarikh janji temu seterusnya dan simpan nombor telefon klinik.")}</p>
  <p class="tool-links"><a class="btn ghost" href="antenatal.html">{x("See the antenatal check-up schedule", "Lihat jadual pemeriksaan antenatal")} →</a></p>
</section>
{danger(x)}
{src_line(x, [(x("KKM Perinatal Care Manual (first visit)", "Manual Penjagaan Perinatal KKM (lawatan pertama)"),
              "https://hq.moh.gov.my/bpkk/images/PERINATAL_CARE_MANUAL_4th_Edition_2020_11Mei2023.pdf#page=78"),
             (x("MyGovernment pregnancy registration", "Pendaftaran kehamilan MyGovernment"),
              x("https://www.malaysia.gov.my/en/categories/health/maternal-and-womens-health/registering-pregnancy",
                "https://www.malaysia.gov.my/my/personas/ibu-hamil/fasa-kehamilan/mendaftar-kehamilan")),
             (x("KKM maternal health record guide", "Panduan rekod kesihatan ibu KKM"),
              "https://hq.moh.gov.my/bpkk/images/3.Penerbitan/2.Orang_Awam/6.Kesihatan_Ibu/PDF/3.GARIS_PANDUAN/4_buku_panduan_penggunaan_pengisian_buku_rekod_kesihatan_ibu_hamil_2020.pdf#page=9")])}
"""
    write_page(lang, "buku-pink.html",
               x("How to open your buku pink at Klinik Kesihatan", "Cara buka buku pink di Klinik Kesihatan"),
               x("When to open your buku pink in Malaysia, how to book a Klinik Kesihatan appointment, what documents to ask about and what happens at the first visit.",
                 "Bila perlu buka buku pink, cara buat janji temu di Klinik Kesihatan, dokumen yang perlu disemak dan apa berlaku semasa lawatan pertama."),
               body)


def p_healthy(lang):
    x = tr(lang)
    avoid = "".join(f"<li>{esc(x(e, m))}</li>" for e, m in tp.FOOD_AVOID)
    do = "".join(f"<li>{esc(x(e, m))}</li>" for e, m in tp.FOOD_DO)
    brk = "".join(f"<li>{esc(x(e, m))}</li>" for e, m in tp.FAST_BREAK)
    steps = lambda rows: tl_list([(i, x(we, wm), esc(x(e, m))) for i, we, wm, e, m in rows])
    lines = lambda rows: ico_list([(i, esc(x(e, m))) for i, e, m in rows]) if rows else ""
    air = "".join(
        f'<article class="card air-card"><h3>✈️ {esc(a["name"])}</h3>'
        f'<h4 class="air-h">{x("One baby", "Seorang bayi")}</h4>{steps(a["one"])}{lines(a["one_lines"])}'
        f'<h4 class="air-h">{x("Twins or more", "Kembar atau lebih")}</h4>{steps(a["multi"])}'
        f'<h4 class="air-h">{x("The letter", "Surat")}</h4>{lines(a["letter"])}'
        f'<p class="small muted"><a href="{esc(a["url"])}" target="_blank" rel="noopener">{x("Airline page", "Laman syarikat penerbangan")} ↗</a> · {x("checked", "disemak")} {_dmy(a["checked"], lang)}</p></article>'
        for a in tp.AIRLINES)
    tabs = tabbar(x, "hp", [
        ("food", "🥗", "Food", "Makanan", x("Eat & avoid", "Makan & elak"), "", "", False),
        ("myths", "🧐", "Myths & facts", "Mitos & fakta", x("What doctors say", "Kata doktor"), "", "", False),
        ("fast", "🌙", "Fasting", "Puasa", x("Ramadan", "Ramadan"), "pregnant & breastfeeding", "hamil & menyusu", False),
        ("fly", "✈️", "Flying", "Terbang", x("Airline rules", "Peraturan"), "by week", "ikut minggu", False),
    ], hash_ok=True, prompt=x("What do you want to know?", "Apa yang anda mahu tahu?"))
    body = f"""
{page_head(x, "🥗", "t-healthy", x("Pregnant", "Sedang hamil"), x("Healthy pregnancy", "Penjagaan kesihatan semasa hamil"),
           x("Food, fasting and flying while you're pregnant.", "Makanan, puasa dan menaiki kapal terbang semasa hamil."))}
{tabs}
{tabpanel("hp", "food", f'''<section class="card"><h2>✅ {x("Do", "Amalkan")}</h2><ul>{do}</ul></section>
<section class="card"><h2>🚫 {x("Avoid or limit", "Elakkan atau hadkan")}</h2><ul>{avoid}</ul></section>
<p class="tool-links"><a class="btn ghost" href="#myths">🧐 {x("Pineapple, eating for two and other beliefs", "Nanas, makan untuk dua orang dan kepercayaan lain")} →</a></p>
{src_line(x, [("MyHEALTH", "http://www.myhealth.gov.my/pemakanan-semasa-mengandung/"), (x("MyHEALTH cravings", "MyHEALTH mengidam"), "http://www.myhealth.gov.my/mengidam-semasa-mengandung/")])}''')}
{tabpanel("hp", "myths", pregnancy_myths(x))}
{tabpanel("hp", "fast", f'''<section class="card"><h2>🩺 {x("Your health", "Kesihatan anda")}</h2>
{ico_list([
    ("🩺", x("Talk to your doctor before you fast - especially with diabetes, anaemia or another health problem", "Berbincang dengan doktor sebelum berpuasa - terutama jika ada diabetes, anemia atau masalah kesihatan lain")),
    ("💧", x("Between iftar and sahur, drink enough plain water", "Antara berbuka dan sahur, minum air kosong secukupnya")),
])}
<p><strong>{x("Break your fast straight away if you have:", "Berbuka segera jika anda mengalami:")}</strong></p><ul>{brk}</ul></section>
<section class="card"><h2>🕌 {x("The ruling (Mufti of the Federal Territories)", "Hukum (Mufti Wilayah Persekutuan)")}</h2>
{ico_list([
    ("🤰", x("Pregnant and breastfeeding mothers may skip fasting if they worry about their own health or their baby's", "Ibu hamil dan menyusu boleh tidak berpuasa jika bimbang akan kesihatan diri atau bayi")),
    ("🙋", "<strong>" + x("Worried about yourself", "Bimbang akan diri sendiri") + "</strong> " + x("(or yourself and baby): qada only - no fidyah", "(atau diri dan bayi): qada sahaja - tanpa fidyah")),
    ("👶", "<strong>" + x("Worried about the baby only", "Bimbang akan bayi sahaja") + "</strong>: " + x("qada and fidyah (the main Syafi'i view)", "qada dan fidyah (pandangan muktamad mazhab Syafi'i)")),
    ("📅", x("Qada delayed past next Ramadan by pregnancy or breastfeeding? No extra fidyah for the delay", "Qada tertangguh melepasi Ramadan berikutnya kerana hamil atau menyusu? Tiada fidyah tambahan kerana kelewatan itu")),
])}<p class="small muted">{x("Scholars differ on some points - ask your state mufti or ustaz/ustazah.", "Terdapat perbezaan pandangan ulama - rujuk mufti negeri atau ustaz/ustazah anda.")}</p></section>
{src_line(x, [("MyHEALTH", "http://www.myhealth.gov.my/puasa-dan-ubat/"), ("Mufti WP Irsyad 31", "https://www.muftiwp.gov.my/ms/artikel/irsyad-hukum/umum/1969-31"),
              ("Mufti WP Irsyad 232", "https://www.muftiwp.gov.my/ms/artikel/irsyad-hukum/edisi-ramadhan/5594-irsyad-fatwa-edisi-khas-ramadhan-siri-ke-232-siapakah-golongan-yang-wajib-membayar-fidyah-puasa")])}''')}
{tabpanel("hp", "fly", f'''<p class="dp-intro">{x("Each airline has its own rules - check yours before you book, and carry your pink book.", "Setiap syarikat penerbangan ada peraturan sendiri - semak sebelum menempah, dan bawa buku pink anda.")}</p>
<div class="info-grid">{air}</div>
<p class="small muted">{x("Ask your doctor whether flying is safe for you, especially with complications or twins.", "Tanya doktor sama ada selamat untuk anda terbang, terutama jika ada komplikasi atau kembar.")}</p>''')}
{danger(x)}
{ad("in_content", x)}
"""
    write_page(lang, "healthy-pregnancy.html", x("Healthy pregnancy: food, fasting & flying", "Penjagaan kesihatan semasa hamil: makanan, puasa & terbang"),
               x("What to eat and avoid in pregnancy (KKM), fasting in Ramadan while pregnant or breastfeeding, and AirAsia and Malaysia Airlines rules for flying while pregnant.",
                 "Makanan yang perlu diambil dan dielak semasa hamil (KKM), puasa Ramadan ketika hamil atau menyusu, dan peraturan AirAsia serta Malaysia Airlines untuk ibu hamil."),
               body)


def p_budget(lang):
    x = tr(lang)
    with open(os.path.join(HERE, "site-data", "delivery.json"), encoding="utf-8") as f:
        DD = json.load(f)
    gov_min = DD["gov"]["delivery"]["normal"]["c3"] + 2 * DD["gov"]["ward_per_day"]["c3"][0]
    today_iso = TODAY.isoformat()
    privs = [h["price_from_rm"] for h in DD["private"] if h.get("valid_until", today_iso) >= today_iso]
    priv_mid = round(statistics.median(privs)) if privs else None
    hctm = next(u for u in DD["university"] if u.get("fees"))
    uni = hctm["fees"]["normal"] + 2 * (hctm["fees"]["ward_per_day"] + hctm["fees"]["care_per_day"])
    try:
        with open(os.path.join(HERE, "site-data", "prices-summary.json"), encoding="utf-8") as f:
            PS = json.load(f)
        my = PS["areas"]["MY"]
        dp = sorted(my[c][0] / it["pc"] for c, it in PS["items"].items() if it["g"] == "diaper" and it.get("pc") and c in my)
        per_diaper = round(statistics.median(dp), 2) if dp else None
        tins = sorted(my[c][0] for c, it in PS["items"].items() if it["g"] == "infant" and c in my)
    except (OSError, ValueError, KeyError):
        per_diaper, tins = None, []
    diaper_hint = (x(f"The default of {_rm(per_diaper)} per diaper uses the median across tracked packs in the national KPDN survey.",
                    f"Anggaran {_rm(per_diaper)} selampin menggunakan median bagi pek yang dipantau dalam tinjauan kebangsaan KPDN.")
                   if per_diaper is not None else x("Enter the price you pay per diaper.", "Masukkan harga yang anda bayar bagi setiap lampin."))
    tin_hint = (x(f"A tin of Step 1 formula costs about {_rm(round(tins[0]))}-{_rm(round(tins[-1]))} in shops (KPDN survey).",
                  f"Setin susu formula Langkah 1 berharga lebih kurang {_rm(round(tins[0]))}-{_rm(round(tins[-1]))} di kedai (tinjauan KPDN).") if tins else "")
    def opt(v, en, ms):
        return f'<option value="{v}">{esc(x(en, ms))}</option>'
    body = f"""
{page_head(x, "🧾", "t-budget", x("Pregnant", "Sedang hamil"), x("Baby's first-year budget", "Anggaran belanja tahun pertama bayi"),
           x("Add up the big costs of baby's first year. Change any number - saved on this phone.", "Kira kos besar tahun pertama bayi. Ubah mana-mana angka - disimpan dalam telefon ini."))}
<section class="card" id="bud-tool">
  <div class="bud-grid">
    <label class="field">{x("Giving birth", "Bersalin")}<select name="deliv">
      {opt(gov_min, f"Government hospital, 3rd class - {_rm(gov_min)}", f"Hospital kerajaan, kelas 3 - {_rm(gov_min)}")}
      {opt(uni, f"University hospital, public ward - about {_rm(uni)}", f"Hospital universiti, wad awam - lebih kurang {_rm(uni)}")}
      {opt(priv_mid, f"Private hospital package - about {_rm(priv_mid)}", f"Pakej hospital swasta - lebih kurang {_rm(priv_mid)}") if priv_mid is not None else ""}
      {opt("custom", "My own amount", "Jumlah sendiri")}</select></label>
    <label class="field">{x("Confinement", "Berpantang")}<select name="conf">
      {opt(0, "At home with family - RM0", "Di rumah dengan keluarga - RM0")}
      {opt("custom", "My own amount", "Jumlah sendiri")}</select></label>
    <label class="field bud-custom" data-for="deliv" hidden>{x("Birth cost (RM)", "Kos bersalin (RM)")}<input type="number" name="deliv_rm" min="0" inputmode="decimal"></label>
    <label class="field bud-custom" data-for="conf" hidden>{x("Confinement cost (RM)", "Kos berpantang (RM)")}<input type="number" name="conf_rm" min="0" inputmode="decimal"></label>
    <label class="field">{x("Diapers a day", "Lampin sehari")}<input type="number" name="dpd" min="0" max="15" value="6" inputmode="numeric"></label>
    <label class="field">{x("Price per diaper (RM)", "Harga selampin (RM)")}<input type="number" name="dprice" min="0" step="0.01" value="{per_diaper if per_diaper is not None else ''}" inputmode="decimal"></label>
    <label class="field">{x("Formula milk per month (RM, 0 if breastfeeding)", "Susu formula sebulan (RM, 0 jika menyusu badan)")}<input type="number" name="milk" min="0" value="0" inputmode="decimal"></label>
    <label class="field">{x("Baby items - cot, car seat, clothes (RM)", "Barang bayi - katil, kerusi kereta, pakaian (RM)")}<input type="number" name="items" min="0" value="0" inputmode="decimal"></label>
    <label class="field">{x("Childcare per month (RM)", "Taska sebulan (RM)")}<input type="number" name="care" min="0" value="0" inputmode="decimal"></label>
    <label class="field">{x("Months of childcare in year 1", "Bulan taska dalam tahun pertama")}<input type="number" name="care_m" min="0" max="12" value="9" inputmode="numeric"></label>
  </div>
  <p class="hint">{esc(diaper_hint)} {esc(tin_hint)} <a href="https://data.gov.my/data-catalogue/pricecatcher" target="_blank" rel="noopener">KPDN PriceCatcher ↗</a></p>
  <div id="bud-result" aria-live="polite"></div>
</section>
<p class="tool-links"><a class="btn ghost" href="delivery-cost.html">🏥 {x("Delivery cost", "Kos bersalin")} →</a> <a class="btn ghost" href="confinement-cost.html">💰 {x("Confinement cost", "Kos berpantang")} →</a>
<a class="btn ghost" href="newborn.html">🧺 {x("Newborn essentials", "Barang bayi")} →</a> <a class="btn ghost" href="nursery.html">🧸 {x("Taska & tadika", "Taska & tadika")} →</a></p>
{ad("in_content", x)}
"""
    write_page(lang, "budget.html", x("Baby first-year budget calculator Malaysia", "Kalkulator anggaran belanja tahun pertama bayi"),
               x("How much does a baby cost in the first year in Malaysia? Add up delivery, confinement, diapers, milk, baby items and childcare - with real prices.",
                 "Berapa kos bayi pada tahun pertama di Malaysia? Kira kos bersalin, berpantang, lampin, susu, barang bayi dan taska - dengan harga sebenar."),
               body)


def p_feelings(lang):
    x = tr(lang)
    qs = []
    for i, (q, qms, ans) in enumerate(tp.EPDS, start=1):
        opts = "".join(
            f'<label class="epds-opt"><input type="radio" name="q{i}" value="{sc}"><span>{esc(a)}'
            + (f'<small>{esc(tp.EPDS_ANS_MS.get(a, ""))}</small>' if lang == "ms" else "") + "</span></label>"
            for a, sc in ans)
        qs.append(f'<fieldset class="epds-q"><legend><span class="epds-n">{i}</span> {esc(q)}'
                  + (f'<small>{esc(qms)}</small>' if lang == "ms" else "") + f"</legend>{opts}</fieldset>")
    body = f"""
{page_head(x, "💛", "t-mind", x("New mum", "Ibu baharu"), x("How are you feeling?", "Bagaimana perasaan anda?"),
           x("A short private check for postnatal depression. Nothing you tick is saved or sent anywhere.", "Semakan ringkas dan peribadi untuk kemurungan selepas bersalin. Apa yang anda tanda tidak disimpan atau dihantar ke mana-mana."))}
<aside class="box note">{tl_list([
    ("🌧️", x("First two weeks", "Dua minggu pertama"), x("Weepy or up and down ('baby blues') - common", "Mudah menangis atau emosi turun naik ('baby blues') - biasa")),
    ("💛", x("Longer than two weeks, or feels heavy", "Lebih dua minggu, atau terasa berat"), x("May be postnatal depression - common and treatable", "Mungkin kemurungan selepas bersalin - biasa dan boleh dirawat")),
])}</aside>
<form class="card" id="epds" onsubmit="return false">
  <p class="field-label">{x("Think about the past 7 days, not just today.", "Fikirkan tentang 7 hari yang lalu, bukan hari ini sahaja.")}
  {tip(x("These are the 10 questions of the Edinburgh Postnatal Depression Scale, used by KKM clinics. Questions are in the original English.", "Ini 10 soalan Skala Kemurungan Postnatal Edinburgh (EPDS) yang digunakan di klinik KKM. Soalan dalam Bahasa Inggeris asal, dengan maksud ringkas dalam BM."), x)}</p>
  {"".join(qs)}
  <div id="epds-result" aria-live="polite"></div>
</form>
<aside class="box danger"><h2>{x("Need help now?", "Perlukan bantuan sekarang?")}</h2><ul>
<li>{x("Thoughts of harming yourself or your baby: go to the nearest hospital emergency department or call 999.", "Terfikir untuk mencederakan diri atau bayi: pergi ke jabatan kecemasan hospital terdekat atau hubungi 999.")}</li>
<li>{x("Talk to someone: Talian HEAL 15555 (Ministry of Health).", "Bercakap dengan seseorang: Talian HEAL 15555 (Kementerian Kesihatan).")}</li>
<li>{x("Or see your klinik kesihatan or doctor - say how you've been feeling.", "Atau jumpa klinik kesihatan atau doktor - ceritakan perasaan anda.")}</li></ul></aside>
{feelings_myths(x)}
<p class="small muted">EPDS: Cox JL, Holden JM, Sagovsky R. Detection of postnatal depression: development of the 10-item Edinburgh Postnatal Depression Scale. British Journal of Psychiatry 1987;150:782-786.
{x("Score guide per KKM's depression guideline (2019).", "Panduan skor mengikut garis panduan kemurungan KKM (2019).")} <a href="https://www.moh.gov.my/images/04-penerbitan/penerbitan-klinikal/panduan-amalan-klinikal/CPG_Management_of_MDD_Second_Edition_04092020.pdf" target="_blank" rel="noopener">KKM CPG ↗</a>.
{x("This check is not a diagnosis.", "Semakan ini bukan diagnosis.")}</p>
"""
    write_page(lang, "feelings.html", x("Postnatal depression check (EPDS)", "Semakan kemurungan selepas bersalin (EPDS)"),
               x("A free, private 10-question check for postnatal depression (Edinburgh Postnatal Depression Scale), with where to get help in Malaysia.",
                 "Semakan 10 soalan percuma dan peribadi untuk kemurungan selepas bersalin (EPDS), serta tempat mendapatkan bantuan di Malaysia."),
               body)


def p_aqiqah(lang):
    x = tr(lang)
    steps = "".join(
        f'<li><label class="check"><input type="checkbox" data-key="aq_{k}"> {esc(x(en, ms))}</label>{tip(x(te, tm), x) if te else ""}</li>'
        for k, en, ms, te, tm in tp.AQIQAH_STEPS)
    body = f"""
<div data-store="tm_aqiqah" data-progress="{x("{n} of {t} done", "{n} daripada {t} selesai")}" data-done="{x("All done - alhamdulillah!", "Semua selesai - alhamdulillah!")}"></div>
{page_head(x, "🐐", "t-aqiqah", x("New mum", "Ibu baharu"), x("Aqiqah & cukur jambul", "Aqiqah & cukur jambul"),
           x("The dates, and what to prepare - for Muslim families.", "Tarikh dan persediaan - untuk keluarga Muslim."))}
<section class="card" id="aq-tool">
  <div class="due-row"><label class="field grow">{x("When was your baby born?", "Bila bayi anda lahir?")}<small class="field-hint">{x("The aqiqah days are counted from your baby's birth date - the day of birth is day 1.", "Hari aqiqah dikira dari tarikh lahir bayi - hari lahir ialah hari pertama.")}</small><input type="date" id="aq-birth"></label></div>
  <div id="aq-result" aria-live="polite"></div>
  <p class="hint">{x("The 7th day counts the day of birth as day 1. If you can't do it on the 7th day, the 14th or 21st day is fine.",
                     "Hari ketujuh dikira dengan hari lahir sebagai hari pertama. Jika tidak mampu pada hari ketujuh, boleh pada hari ke-14 atau ke-21.")}
  {tip(x("Some scholars count differently for a baby born at night - ask your local mosque or ustaz.", "Sesetengah ulama mengira berbeza bagi bayi yang lahir pada waktu malam - tanya masjid atau ustaz berhampiran."), x)}</p>
</section>
<div class="bag-progress card"><div class="bp-top"><strong id="bag-progress" aria-live="polite"></strong><button type="button" class="link-btn muted" id="bag-reset" data-confirm="{x("Untick everything on this list?", "Buang semua tanda dalam senarai ini?")}" data-yes="{x("Untick all", "Buang tanda")}">{x("Untick everything", "Buang semua tanda")}</button></div>
<div class="progress"><span id="bag-bar" style="width:0%"></span></div></div>
<section class="card"><h2>🕌 {x("On the day", "Pada hari itu")}</h2><ul class="checklist">{steps}</ul></section>
{ad("in_content", x)}
{src_line(x, [("Mufti WP Irsyad 128", "https://www.muftiwp.gov.my/ms/artikel/irsyad-hukum/umum/1237-irsyad-al-fatwa-ke-128-adakah-cukup-aqiqah-seekor-kambing-bagi-bayi-lelaki"),
              ("Al-Kafi #1646", "https://muftiwp.gov.my/ms/artikel/al-kafi-li-al-fatawi/4292-al-kafi-1646-adakah-boleh-melakukan-aqiqah-pada-hari-ke-5-kelahiran-bayi"),
              ("Al-Kafi #1668", "https://www.muftiwp.gov.my/ms/artikel/al-kafi-li-al-fatawi/4346-al-kafi-1668-adakah-wujud-zakat-rambut-bayi"),
              ("Al-Kafi #1746", "https://muftiwp.gov.my/ms/artikel/al-kafi-li-al-fatawi/4590-al-kafi-1746-bolehkah-cukur-rambut-bayi-terlebih-dahulu-sebelum-melakukan-aqiqah")])}
"""
    write_page(lang, "aqiqah.html", x("Aqiqah & cukur jambul: dates and checklist", "Aqiqah & cukur jambul: tarikh dan senarai semak"),
               x("When to do aqiqah and cukur jambul (7th, 14th or 21st day), how many goats, and the gold or silver charity - from the Federal Territory Mufti's office.",
                 "Bila buat aqiqah dan cukur jambul (hari ke-7, 14 atau 21), berapa ekor kambing, dan sedekah emas atau perak - daripada Jabatan Mufti Wilayah Persekutuan."),
               body)


def myklinik(x, head=True):
    """'My klinik's number' card (3 Dec 2026): the name + number are saved on this phone only (localStorage tm_klinik) and
    then shown as a one-tap call button on every page that has this card. 'Scan the klinik card' reads a photo of a
    klinik / appointment card ON THE PHONE (app.js myKlinik(): Tesseract.js from jsDelivr, loaded only when used) and
    offers the phone numbers and klinik names it finds; nothing is uploaded. Messages for app.js sit in data-* attributes."""
    msgs = {
        "dflt": ("my klinik", "klinik saya"),
        "bad": ("Please type the full phone number, e.g. 03-1234 5678.", "Sila taip nombor telefon yang lengkap, cth. 03-1234 5678."),
        "reading": ("Reading the card on your phone... The first time, this downloads a free reading tool (about 7 MB), so it can take a minute.",
                    "Membaca kad dalam telefon anda... Kali pertama, alat pembaca percuma (lebih kurang 7 MB) perlu dimuat turun dahulu, jadi mungkin ambil masa seminit."),
        "check": ("Found it - check the number, then tap Save.", "Jumpa - semak nombornya, kemudian tekan Simpan."),
        "more": ("Found more than one - tap the right one, then Save:", "Jumpa lebih daripada satu - pilih yang betul, kemudian Simpan:"),
        "none": ("Couldn't find a phone number. Try again in bright light with the card flat and filling the photo - or just type it.",
                 "Tidak jumpa nombor telefon. Cuba lagi dalam cahaya terang dengan kad rata dan memenuhi gambar - atau taip sendiri."),
        "fail": ("Couldn't read the photo (no internet?). Please type the number instead.", "Tidak dapat membaca gambar (tiada internet?). Sila taip nombornya."),
        "saved": ("Saved on this phone.", "Disimpan dalam telefon ini."),
        "removed": ("Removed from this phone.", "Dibuang dari telefon ini."),
    }
    data = "".join(f' data-{k}="{esc(x(en, ms))}"' for k, (en, ms) in msgs.items())
    h2 = f'<h2>📞 {x("My klinik\'s number", "Nombor klinik saya")}</h2>' if head else ""
    return f"""<section class="card myk"{data}>
{h2}
<div class="myk-show" hidden><a class="btn myk-call" href="tel:999"><span aria-hidden="true">📞</span> {x("Call", "Hubungi")} <span class="myk-name"></span></a>
<p class="small muted myk-line"><span class="myk-num"></span> · <button type="button" class="link-btn myk-edit">{x("Change", "Tukar")}</button></p></div>
<form class="myk-form" autocomplete="off" novalidate>
<p class="hint">{x("Save it once, call in one tap. Type it in - or snap your klinik or appointment card and we'll read the number. Stays on this phone only.", "Simpan sekali, hubungi dengan satu sentuhan. Taip sendiri - atau ambil gambar kad klinik atau kad temu janji dan kami bacakan nombornya. Disimpan dalam telefon ini sahaja.")}</p>
<label class="field">{x("Klinik or hospital name", "Nama klinik atau hospital")}<input name="name" maxlength="80" placeholder="{esc(x("e.g. Klinik Kesihatan Taman Desa", "cth. Klinik Kesihatan Taman Desa"))}"></label>
<label class="field">{x("Phone number", "Nombor telefon")}<input name="tel" type="tel" inputmode="tel" maxlength="20" placeholder="03-1234 5678"></label>
<div class="myk-row"><button class="btn" type="submit">{x("Save", "Simpan")}</button>
<label class="btn ghost myk-scan"><span aria-hidden="true">📷</span> {x("Scan the klinik card", "Imbas kad klinik")}<input type="file" accept="image/*"></label>
<button type="button" class="link-btn myk-del" hidden data-confirm="{x("Remove your klinik's number from this phone?", "Buang nombor klinik daripada telefon ini?")}" data-yes="{x("Remove", "Buang")}">{x("Remove", "Buang")}</button></div>
<p class="myk-status small" aria-live="polite"></p><div class="myk-picks"></div>
</form>
<p class="small muted myk-foot">{x("Don't know the number?", "Tidak tahu nombornya?")} <a href="https://www.google.com/maps/search/klinik+kesihatan" target="_blank" rel="noopener">{x("Find a klinik near you", "Cari klinik berdekatan")} ↗</a> · {x("Emergency", "Kecemasan")}: <a href="tel:999">999</a></p>
</section>"""


def record_book(x):
    """Child health record book card + check-up schedule (klinik.html; sources in content/topics4.py, 3 Dec 2026)."""
    inside = [("Birth details", "Maklumat kelahiran"), ("Vaccine schedule and record", "Jadual dan rekod imunisasi"),
              ("Growth chart", "Carta tumbesaran"), ("Record of every check-up", "Rekod setiap pemeriksaan kesihatan"),
              ("Baby and child feeding guide (pages 18-20)", "Panduan pemakanan bayi dan kanak-kanak (muka surat 18-20)"),
              ("Looking after teeth", "Penjagaan kesihatan gigi"), ("Parenting and mum's health tips", "Panduan keibubapaan dan kesihatan ibu")]
    lis = "".join(f"<li>{esc(x(e, m))}</li>" for e, m in inside)
    rows = "".join(
        f'<li><div class="ck-age"><strong>{esc(x(ae, am))}</strong><span>{esc(x(fe, fm))}</span></div>'
        f'<ul>{"".join(f"<li>{esc(x(e, m))}</li>" for e, m in acts)}</ul></li>'
        for ae, am, fe, fm, acts in t4.CHECKUPS)
    return f"""<section class="card" id="record-book"><h2>📘 {x("Your child's health record book", "Buku rekod kesihatan bayi & kanak-kanak")}</h2>
<p>{x("Every baby born in Malaysia gets one. It's the Ministry of Health's official record of your child's growth, development and vaccines, from birth to 6 years old.",
      "Setiap bayi yang lahir di Malaysia akan menerimanya. Ia rekod rasmi Kementerian Kesihatan tentang tumbesaran, perkembangan dan imunisasi anak anda, dari lahir hingga umur 6 tahun.")}</p>
<ul class="rb-do">
<li><strong>{x("Bring it to every klinik or hospital visit", "Bawa setiap kali ke klinik atau hospital")}</strong> - {x("government or private.", "kerajaan atau swasta.")}</li>
<li>{x("Keep it safe - it holds your child's health history.", "Simpan dengan baik - ia menyimpan sejarah kesihatan anak anda.")}</li>
<li>{x("Read it, and ask the nurse or doctor about anything you're not sure of.", "Baca isinya, dan tanya jururawat atau doktor tentang apa-apa yang anda kurang pasti.")}</li></ul>
<details class="acc"><summary>{x("What's inside", "Apa isi kandungannya")}</summary><ul>{lis}</ul>
<p class="small"><a href="{esc(t4.RECORD_BOOK_PDF)}" target="_blank" rel="noopener">{x("Download the book (KKM, PDF)", "Muat turun buku ini (KKM, PDF)")} ↗</a> - {x("a big file (about 29 MB), so use Wi-Fi. The copy MyGovernment links is the girls' edition.", "fail besar (lebih kurang 29 MB), jadi gunakan Wi-Fi. Salinan yang dipautkan oleh MyGovernment ialah edisi perempuan.")}</p></details>
<h3>{x("Check-up schedule, birth to 6 years", "Jadual pemeriksaan kesihatan, lahir hingga 6 tahun")}</h3>
<ul class="ck-sched">{rows}</ul>
<p class="hint">{x("Your klinik writes each visit in the book and gives the next date. Ages for vaccines can differ a little by state and klinik - follow your book.",
                   "Klinik akan mencatat setiap lawatan dalam buku dan memberi tarikh seterusnya. Umur imunisasi mungkin berbeza sedikit mengikut negeri dan klinik - ikut buku anda.")}
<a href="vaccines.html">{x("Vaccination dates", "Jadual imunisasi")} →</a></p></section>"""


def p_klinik(lang):
    """klinik.html - 'My klinik's number' on its own page, top of the menu (3 Dec 2026): the myklinik() card, how the
    card scan works, and links to the pages that say when to call or go."""
    x = tr(lang)
    body = f"""
{page_head(x, "📞", "t-klinik", x("Tools", "Alat"), x("My klinik's number", "Nombor klinik saya"),
           x("Save your klinik or hospital number once, then call in one tap. Or take a photo of the klinik card and we'll fill it in for you.",
             "Simpan nombor klinik atau hospital sekali, kemudian hubungi dengan satu sentuhan. Atau ambil gambar kad klinik dan kami isikan untuk anda."))}
{myklinik(x, head=False)}
<section class="card"><h2>📷 {x("Scanning the klinik card", "Cara mengimbas kad klinik")}</h2>
{tl_list([
    ("📷", "1", x("Tap 'Scan the klinik card', then take a photo or choose one from your gallery", "Tekan 'Imbas kad klinik', kemudian ambil gambar atau pilih dari galeri")),
    ("💡", "2", x("Card flat, in good light, filling the photo", "Kad rata, dalam cahaya terang, memenuhi gambar")),
    ("✅", "3", x("Check the name and number - more than one number? Tap the right one, then Save", "Semak nama dan nombor - lebih daripada satu nombor? Pilih yang betul, kemudian Simpan")),
])}
{ico_list([
    ("🔒", x("The photo is read on your phone - never uploaded or kept", "Gambar dibaca dalam telefon anda - tidak dimuat naik atau disimpan")),
    ("📶", x("First time: a free reading tool (about 7 MB) downloads - use Wi-Fi if you can", "Kali pertama: alat pembaca percuma (lebih kurang 7 MB) dimuat turun - gunakan Wi-Fi jika boleh")),
    ("✍️", x("Handwritten numbers may not read well - you can always type or correct it", "Nombor tulisan tangan mungkin sukar dibaca - anda boleh menaip atau membetulkannya")),
])}</section>
{record_book(x)}
<section class="card"><h2>🩺 {x("When to call or go", "Bila perlu menelefon atau pergi")}</h2>
<p class="tool-links"><a class="btn ghost" href="baby-health.html">👶 {x("Baby: when to see the klinik", "Bayi: bila ke klinik")} →</a>
<a class="btn ghost" href="newborn-care.html#jaundice">🟡 {x("Jaundice (kuning)", "Kuning (jaundis)")} →</a>
<a class="btn ghost" href="antenatal.html">🤰 {x("Pregnant: warning signs", "Hamil: tanda bahaya")} →</a>
<a class="btn ghost" href="birth.html">👣 {x("Signs of labour", "Tanda bersalin")} →</a></p>
<p><strong>{x("Emergency: call", "Kecemasan: hubungi")} <a href="tel:999">999</a>.</strong></p></section>
{src_line(x, [("MyGovernment: " + x("child health record book", "buku rekod kesihatan kanak-kanak"), t4.RECORD_BOOK),
              (x("KKM: the record book (PDF)", "KKM: buku rekod (PDF)"), t4.RECORD_BOOK_PDF)])}
"""
    write_page(lang, "klinik.html", x("My klinik's number, the child health record book & check-up schedule", "Nombor klinik saya, buku rekod kesihatan kanak-kanak & jadual pemeriksaan"),
               x("Save your klinik's phone number and call it in one tap (or scan the klinik card). Plus your child's health record book - what's in it, why to bring it to every visit - and KKM's check-up schedule from birth to 6 years.",
                 "Simpan nombor telefon klinik dan hubungi dengan satu sentuhan (atau imbas kad klinik). Juga buku rekod kesihatan anak - isinya, kenapa perlu dibawa setiap lawatan - dan jadual pemeriksaan KKM dari lahir hingga 6 tahun."),
               body)


_PETUA_CAPTURE = None  # home_myths() sets this to a list to collect every page's myth rows


def petua_items(x, S, rows):
    """<li>s for a 'petua' list: each common belief, a verdict chip, why (plain words) and its own source links.
    S = {key: (label, url)}; rows = [(icon, verdict, title, why, [source keys])]; verdict = no / care / info / yes."""
    if _PETUA_CAPTURE is not None:
        _PETUA_CAPTURE.extend(rows)
    chip = {"no": x("✗ Not advised", "✗ Tidak digalakkan"), "care": x("⚠ With care", "⚠ Dengan berhati-hati"),
            "info": x("ℹ The facts", "ℹ Faktanya"), "yes": x("✓ Do this", "✓ Lakukan")}
    def srcs(keys):
        return (f'<p class="pt-src">{x("Source", "Sumber")}: '
                + " · ".join(f'<a href="{esc(S[k][1])}" target="_blank" rel="noopener">{esc(S[k][0])}</a>' for k in keys) + "</p>")
    return "".join(f'<li class="pt-{v}"><span class="pt-ico" aria-hidden="true">{ico}</span><h3>{esc(t)} <span class="vd {v}">{chip[v]}</span></h3><p>{esc(b)}</p>{srcs(keys)}</li>'
                   for ico, v, t, b, keys in rows)


def pantang_myths(x):
    """Pantang > 'Myths & facts' tab (3 Dec 2026, owner: 'yes, pantang next' after the jaundice myths card).
    Sources + quotes in content/topics4.py above FFL_CONFINEMENT."""
    S = {
        "pcm": (x("KKM perinatal care manual", "Manual penjagaan perinatal KKM"), t3.PCM),
        "ffl": (x("Singapore govt (KK Hospital doctors)", "Kerajaan Singapura (doktor KK Hospital)"), t4.FFL_CONFINEMENT),
        "diet": (x("NHS: breastfeeding and diet", "NHS: penyusuan dan pemakanan"), t4.NHS_BF_DIET),
        "dvt": (x("NHS: blood clots (DVT)", "NHS: darah beku (DVT)"), t4.NHS_DVT),
        "npra": (x("NPRA product search", "Carian produk NPRA"), t4.NPRA_SEARCH),
        "mygov": (x("MyGovernment: mum's health after birth", "MyGovernment: kesihatan ibu selepas bersalin"), t4.MYGOV_POSTNATAL),
    }
    rows = [
        ("💧", "no", x("'Don't drink much water - you'll swell up'", "'Jangan banyak minum air - nanti badan bengkak'"),
         x("KKM's perinatal care manual lists cutting down on drinks during pantang as harmful. Drink when you're thirsty, and keep a drink beside you when you breastfeed. The swelling from pregnancy goes by itself: in the weeks after the birth your kidneys make more urine to get rid of the extra fluid. Not drinking enough also makes a blood clot more likely.",
           "Manual penjagaan perinatal KKM menyenaraikan amalan mengurangkan minum semasa berpantang sebagai memudaratkan. Minumlah apabila dahaga, dan letakkan air di sebelah anda ketika menyusu. Bengkak semasa hamil akan surut sendiri: pada minggu-minggu selepas bersalin, buah pinggang menghasilkan lebih banyak air kencing untuk membuang lebihan cecair. Kurang minum juga menambah risiko darah beku."),
         ["pcm", "ffl", "diet", "dvt"]),
        ("🥦", "no", x("'Avoid vegetables, fruit, eggs, chicken and seafood'", "'Elak sayur, buah, telur, ayam dan makanan laut'"),
         x("KKM lists cutting these out during pantang as harmful. After the birth your body needs more, not less - to replace the blood you lost and to make milk. Eat a variety: fruit and vegetables every day, protein such as fish, eggs, chicken and beans, and fibre, which helps with the constipation many mums get after a birth. Keep your family's warm dishes if you like - just don't cut out whole kinds of food.",
           "KKM menyenaraikan amalan mengelak makanan ini semasa berpantang sebagai memudaratkan. Selepas bersalin, badan memerlukan lebih banyak zat, bukan kurang - untuk menggantikan darah yang hilang dan untuk menghasilkan susu. Makanlah pelbagai jenis makanan: buah dan sayur setiap hari, protein seperti ikan, telur, ayam dan kekacang, serta serat yang membantu masalah sembelit yang biasa dialami ibu selepas bersalin. Masakan panas keluarga boleh diteruskan - cuma jangan tinggalkan terus mana-mana jenis makanan."),
         ["pcm", "diet", "ffl"]),
        ("🚿", "no", x("'No bathing or washing your hair - wind will get in'", "'Jangan mandi atau basuh rambut - nanti masuk angin'"),
         x("Doctors say there's no basis for this. Bathing regularly keeps you clean and comfortable, and lowers the chance of skin and wound infections. The Malay habit of bathing in warm water is a good one.",
           "Doktor menyatakan dakwaan ini tiada asas. Mandi dengan kerap memastikan badan bersih dan selesa, serta mengurangkan risiko jangkitan kulit dan luka. Amalan orang Melayu mandi dengan air suam adalah amalan yang baik."),
         ["ffl"]),
        ("🛏️", "no", x("'Stay in bed - don't move about for 44 days'", "'Berbaring sahaja - jangan banyak bergerak selama 44 hari'"),
         x("Rest, yes - but not lying still all day. For 6 weeks after having a baby, the risk of a blood clot in the leg (DVT) is higher. Staying active, walking regularly and drinking plenty all help prevent it, so get up and walk around the house a little several times a day. A painful, swollen leg needs a hospital straight away.",
           "Berehat memang perlu - tetapi bukan berbaring tanpa bergerak sepanjang hari. Selama 6 minggu selepas bersalin, risiko darah beku di kaki (DVT) lebih tinggi. Kekal aktif, kerap berjalan dan minum air secukupnya membantu mencegahnya, jadi bangun dan berjalan sedikit di dalam rumah beberapa kali sehari. Kaki yang bengkak dan sakit perlu ke hospital segera."),
         ["dvt"]),
        ("🌬️", "no", x("'No fan or air-con - keep the windows shut'", "'Jangan pasang kipas atau penghawa dingin - tutup tingkap'"),
         x("Doctors say there's no harm in a fan or air-con if it keeps you and your baby comfortable. In our hot, humid weather it can even help prevent heat rash.",
           "Doktor menyatakan tiada salahnya memasang kipas atau penghawa dingin jika ia membuatkan anda dan bayi selesa. Dalam cuaca panas dan lembap kita, ia malah boleh membantu mencegah ruam panas."),
         ["ffl"]),
        ("🔥", "care", x("Bertungku, salai, urut and bengkung", "Bertungku, salai, urut dan bengkung"),
         x("Never proven scientifically, though some mums may find them helpful. If you do them, keep them gentle: too much heat burns, and hard massage or a very tight binder can injure you. After a caesarean, wait about a month so the wound can heal - and ask your doctor first.",
           "Belum pernah dibuktikan secara saintifik, walaupun sesetengah ibu mungkin rasa ia membantu. Jika mahu melakukannya, buat secara sederhana: haba yang berlebihan boleh melecurkan kulit, dan urutan yang kuat atau bengkung yang terlalu ketat boleh mencederakan. Selepas pembedahan caesarean, tunggu lebih kurang sebulan supaya luka sembuh - dan tanya doktor dahulu."),
         ["ffl"]),
        ("🌿", "care", x("Jamu, air akar kayu, herbal tonics - and rice wine in cooking", "Jamu, air akar kayu, tonik herba - dan wain beras dalam masakan"),
         x("Benefit not proven - ask your doctor first, especially while breastfeeding. Herbs and alcohol can pass into breast milk and may make a newborn's jaundice worse. If you buy a product, check it's registered with the Ministry of Health's drug regulator: search its name or MAL number on NPRA's product search.",
           "Manfaatnya belum terbukti - tanya doktor dahulu, terutamanya semasa menyusu. Herba dan alkohol boleh masuk ke dalam susu ibu dan boleh memburukkan kuning bayi baru lahir. Jika membeli produk, pastikan ia berdaftar dengan pihak kawal selia ubat KKM: cari nama atau nombor MAL produk itu di carian produk NPRA."),
         ["pcm", "ffl", "npra"]),
        ("📖", "no", x("'Don't read or cry - it will ruin your eyes'", "'Jangan membaca atau menangis - nanti mata rosak'"),
         x("Doctors say there's no science behind this. Crying in the first days is common too: many mums get the 'baby blues', which usually pass within about two weeks. If you still feel low after that, talk to your doctor - postnatal depression is common and treatable.",
           "Doktor menyatakan tiada asas saintifik. Menangis pada hari-hari awal juga perkara biasa: ramai ibu mengalami 'baby blues', yang biasanya hilang dalam lebih kurang dua minggu. Jika masih berasa sedih selepas itu, berbincanglah dengan doktor - kemurungan selepas bersalin adalah biasa dan boleh dirawat."),
         ["ffl"]),
        ("✅", "yes", x("What does help", "Yang benar-benar membantu"),
         x("Eat a variety of food, drink when you're thirsty, rest when your baby sleeps, take short walks, and let family help with the housework. Klinik nurses visit new mums at home after the birth, and you should have your own check-up at the klinik about a month after.",
           "Makan pelbagai jenis makanan, minum apabila dahaga, berehat ketika bayi tidur, berjalan sekejap-sekejap, dan biarkan keluarga membantu kerja rumah. Jururawat klinik akan melawat ibu di rumah selepas bersalin, dan ibu perlu menjalani pemeriksaan sendiri di klinik kesihatan sebulan selepas bersalin."),
         ["diet", "mygov"]),
    ]
    return f"""<section class="card"><h2>🧐 {x("Pantang rules: what doctors say", "Pantang larang: apa kata doktor")}</h2>
<p>{x("Family will share lots of pantang rules. Many are fine to keep - here's what doctors say about the common ones, and why. Tap a source to read it yourself.", "Keluarga akan berkongsi banyak pantang larang. Banyak yang boleh diteruskan - ini kata doktor tentang yang biasa didengar, dan sebabnya. Tekan pada sumber untuk membacanya sendiri.")}</p>
<ul class="petua">{petua_items(x, S, rows)}</ul>
<p class="petua-go"><strong>{x("Keep the traditions that comfort you - just not the ones that cut out water, food, washing or moving.", "Teruskan tradisi yang membuatkan anda selesa - cuma bukan yang menghalang minum, makan, mandi atau bergerak.")}</strong></p>
<p class="tool-links"><a class="btn ghost" href="newborn-care.html#jaundice">🟡 {x("Jaundice home remedies", "Petua kuning bayi")} →</a></p></section>"""


def breastfeeding_myths(x):
    """Breastfeeding > 'Myths & facts' tab (3 Dec 2026, owner: 'do the same myths card for breastfeeding').
    Sources + quotes in content/topics4.py above HSE_BF_MYTHS."""
    S = {
        "pcm": (x("KKM perinatal care manual", "Manual penjagaan perinatal KKM"), t3.PCM),
        "kkm": (x("KKM breastfeeding flipchart (PDF)", "Carta selak penyusuan KKM (PDF)"), t4.KKM_BF_FLIPCHART),
        "col": (x("HSE Ireland: colostrum", "HSE Ireland: kolostrum"), t4.HSE_COLOSTRUM),
        "hse": (x("HSE Ireland: breastfeeding myths", "HSE Ireland: mitos penyusuan"), t4.HSE_BF_MYTHS),
        "drinks": (x("NHS: drinks for babies", "NHS: minuman bayi"), t4.NHS_DRINKS),
        "diet": (x("NHS: breastfeeding and diet", "NHS: penyusuan dan pemakanan"), t4.NHS_BF_DIET),
        "sex": (x("NHS: contraception after birth", "NHS: kontrasepsi selepas bersalin"), t4.NHS_CONTRACEPTION),
    }
    rows = [
        ("🟡", "no", x("'Throw away the first yellow milk - it's stale'", "'Buang susu pertama yang kuning - itu susu basi'"),
         x("KKM calls this a myth, and its perinatal care manual lists throwing away this first milk (colostrum) as harmful. It isn't stale or dirty - it's full of antibodies and vitamin A that protect your baby from infections, and it helps them pass their first poo, which helps prevent jaundice. Only a little comes at first, and that's normal: every drop counts.",
           "KKM menyatakan ini mitos, dan manual penjagaan perinatal KKM menyenaraikan amalan membuang susu pertama ini (kolostrum) sebagai memudaratkan. Ia bukan susu basi atau kotor - ia penuh dengan antibodi dan vitamin A yang melindungi bayi daripada jangkitan, dan membantu bayi membuang najis pertamanya, sekali gus membantu mencegah kuning. Hanya sedikit yang keluar pada awalnya, dan itu normal: setiap titis amat berharga."),
         ["kkm", "pcm", "col"]),
        ("🤱", "no", x("'Small breasts, or only a few drops at first, means not enough milk'", "'Payudara kecil, atau susu sikit pada awalnya, tandanya susu tak cukup'"),
         x("Almost all mums can make enough milk - the size and shape of your breasts or nipples doesn't matter. A newborn's tummy holds only about 20 ml (4 teaspoons), so the small amount of colostrum is just right. Milk works on supply and demand: the more your baby feeds, the more you make. Feeding early and often, with lots of skin-to-skin, builds your supply.",
           "Hampir semua ibu mampu menghasilkan susu yang cukup - saiz dan bentuk payudara atau puting tidak penting. Perut bayi baru lahir hanya memuatkan lebih kurang 20 ml (4 sudu teh), jadi kolostrum yang sedikit itu sudah memadai. Susu dihasilkan mengikut permintaan: semakin kerap bayi menyusu, semakin banyak susu yang terhasil. Menyusu awal dan kerap, serta banyak sentuhan kulit ke kulit, membantu bekalan susu bertambah."),
         ["kkm", "hse"]),
        ("💧", "no", x("'Give baby a little water when it's hot'", "'Beri bayi sedikit air bila cuaca panas'"),
         x("A fully breastfed baby needs no water until they start solid food. In hot weather your baby may just want to feed more often. Water fills a small tummy and leaves less room for milk.",
           "Bayi yang menyusu badan sepenuhnya tidak memerlukan air sehingga mula makan makanan pejal. Dalam cuaca panas, bayi mungkin cuma mahu menyusu lebih kerap. Air memenuhkan perut kecilnya dan mengurangkan ruang untuk susu."),
         ["kkm", "drinks"]),
        ("🥛", "no", x("'Mum must drink milk to make milk'", "'Ibu perlu minum susu untuk menghasilkan susu'"),
         x("KKM calls this a myth. What makes milk is feeding whenever your baby wants (on demand) and eating a balanced diet - no special drinks needed. Drink when you're thirsty, with a drink beside you while you feed.",
           "KKM menyatakan ini mitos. Yang menghasilkan susu ialah menyusu mengikut kehendak bayi dan mengamalkan pemakanan seimbang - tidak perlu minuman khas. Minum apabila dahaga, dengan air di sebelah ketika menyusu."),
         ["kkm", "diet"]),
        ("⚖️", "no", x("'The right breast is food, the left breast is water'", "'Susu payudara kanan makanan, payudara kiri air'"),
         x("KKM calls this a myth. Both breasts make the same milk: thinner foremilk first, then richer hindmilk. Let your baby finish one breast before offering the other, so they get the hindmilk - it's rich in nutrients and helps keep your supply up.",
           "KKM menyatakan ini mitos. Kedua-dua belah payudara menghasilkan susu yang sama: susu awal (foremilk) yang lebih cair, kemudian susu akhir (hindmilk) yang lebih pekat. Biarkan bayi menghabiskan satu payudara sebelum memberi yang sebelah lagi, supaya dia mendapat susu akhir - ia kaya dengan nutrien dan membantu mengekalkan bekalan susu."),
         ["kkm"]),
        ("🎈", "no", x("'Swollen breasts mean lots of milk'", "'Payudara bengkak tandanya susu banyak'"),
         x("KKM calls this a myth. Swollen, overfull breasts are a sign of a poor position or latch, or of not feeding often enough. Feed whenever your baby wants - at least 8 to 12 times a day, including at night. Tips for swollen breasts are in the Common problems tab.",
           "KKM menyatakan ini mitos. Payudara bengkak dan terlalu penuh ialah tanda kedudukan atau pelekapan yang salah, atau bayi tidak cukup kerap menyusu. Susukan mengikut kehendak bayi - sekurang-kurangnya 8 hingga 12 kali sehari, termasuk waktu malam. Tip untuk payudara bengkak ada dalam tab Masalah biasa."),
         ["kkm"]),
        ("🤒", "no", x("'Stop breastfeeding when you're sick'", "'Berhenti menyusu bila ibu sakit'"),
         x("Not true for most infections, such as a cold. Your body passes antibodies to the infection into your milk, which helps stop your baby getting ill. With mastitis, keep breastfeeding if you can. Ask your doctor if you're unsure.",
           "Tidak benar bagi kebanyakan jangkitan, seperti selsema. Badan ibu menghantar antibodi terhadap jangkitan itu ke dalam susu, dan ini membantu bayi daripada jatuh sakit. Jika ada mastitis, teruskan menyusu jika mampu. Tanya doktor jika tidak pasti."),
         ["hse"]),
        ("💊", "no", x("'You can't take any medicine while breastfeeding'", "'Tak boleh makan ubat langsung semasa menyusu'"),
         x("Very few medicines aren't safe while breastfeeding, and most pass into milk only in very small amounts. Always tell the doctor or pharmacist that you're breastfeeding, so they can choose one that's safe.",
           "Sangat sedikit ubat yang tidak selamat semasa menyusu, dan kebanyakan ubat hanya masuk ke dalam susu dalam jumlah yang sangat kecil. Sentiasa beritahu doktor atau ahli farmasi bahawa anda sedang menyusu, supaya mereka boleh memilih ubat yang selamat."),
         ["hse"]),
        ("😣", "no", x("'Breastfeeding is supposed to hurt'", "'Memang biasa sakit bila menyusu'"),
         x("Breastfeeding shouldn't hurt. Pain usually means your baby isn't positioned or latched well - get help from your klinik nurse as soon as you can.",
           "Menyusu sepatutnya tidak sakit. Rasa sakit biasanya tanda kedudukan atau pelekapan bayi kurang betul - dapatkan bantuan jururawat klinik secepat mungkin."),
         ["hse"]),
        ("👙", "no", x("'Breastfeeding makes your breasts sag'", "'Menyusu buat payudara kendur'"),
         x("Breastfeeding doesn't make breasts sag. Pregnancy hormones stretch the ligaments that support your breasts, and ageing plays a part too. A well-fitting bra during pregnancy and breastfeeding helps.",
           "Menyusu tidak menyebabkan payudara kendur. Hormon semasa hamil meregangkan ligamen yang menyokong payudara, dan faktor usia juga memainkan peranan. Memakai coli yang sesuai semasa hamil dan menyusu dapat membantu."),
         ["hse"]),
        ("🗓️", "no", x("'Stop at 6 months - after that the milk has no goodness'", "'Berhenti pada 6 bulan - lepas itu susu tiada khasiat'"),
         x("Breast milk only for the first 6 months, then keep breastfeeding alongside food up to 2 years or beyond - that's the advice from KKM and the WHO. Between 1 and 2 years old, breast milk can still give your child up to 35-40% of their energy, plus healthy fats, vitamin A and calcium.",
           "Susu ibu sahaja untuk 6 bulan pertama, kemudian teruskan menyusu bersama makanan sehingga 2 tahun atau lebih - itulah saranan KKM dan WHO. Antara umur 1 hingga 2 tahun, susu ibu masih boleh memberi sehingga 35-40% tenaga anak, serta lemak yang baik, vitamin A dan kalsium."),
         ["hse"]),
        ("🚫", "care", x("'You can't get pregnant while breastfeeding'", "'Tak boleh mengandung selagi menyusu'"),
         x("You can get pregnant from 3 weeks after the birth, even if you're breastfeeding and your period hasn't come back. Breastfeeding only works as birth control while all three are true: your baby has breast milk only, is under 6 months old, and your period hasn't returned (even spotting counts). It stops working if your baby feeds less often, and expressing may make it less reliable. Ask your klinik about family planning.",
           "Anda boleh mengandung seawal 3 minggu selepas bersalin, walaupun sedang menyusu dan belum datang haid. Menyusu hanya berkesan sebagai pencegah kehamilan jika ketiga-tiga perkara ini benar: bayi minum susu ibu sahaja, berumur bawah 6 bulan, dan haid belum kembali (sedikit darah pun dikira). Ia tidak lagi berkesan jika bayi menyusu kurang kerap, dan memerah susu mungkin menjadikannya kurang berkesan. Tanya klinik tentang perancangan keluarga."),
         ["sex"]),
        ("✅", "yes", x("What does help", "Yang benar-benar membantu"),
         x("Feed early and often - whenever your baby shows hunger cues - with lots of skin-to-skin. Get help with the latch early. Eat a variety of foods and drink when you're thirsty. Your klinik nurse can help with any breastfeeding problem.",
           "Susukan awal dan kerap - setiap kali bayi menunjukkan tanda lapar - dengan banyak sentuhan kulit ke kulit. Dapatkan bantuan tentang pelekapan seawal mungkin. Makan pelbagai jenis makanan dan minum apabila dahaga. Jururawat klinik boleh membantu apa-apa masalah penyusuan."),
         ["hse", "diet"]),
    ]
    return f"""<section class="card"><h2>🧐 {x("Breastfeeding beliefs: what doctors say", "Kepercayaan tentang penyusuan: apa kata doktor")}</h2>
<p>{x("Everyone has breastfeeding advice. Here's what doctors say about the common beliefs, and why. Tap a source to read it yourself.", "Semua orang ada nasihat tentang penyusuan. Ini kata doktor tentang kepercayaan yang biasa didengar, dan sebabnya. Tekan pada sumber untuk membacanya sendiri.")}</p>
<ul class="petua">{petua_items(x, S, rows)}</ul>
<p class="petua-go"><strong>{x("Worried about your milk or how your baby is feeding? Talk to your klinik nurse - don't wait.", "Risau tentang susu atau cara bayi menyusu? Berbincang dengan jururawat klinik - jangan tunggu lama.")}</strong></p>
<p class="tool-links"><a class="btn ghost" href="solids.html#myths">🥣 {x("First-food beliefs", "Kepercayaan makanan pertama")} →</a> <a class="btn ghost" href="pantang.html#myths">🍲 {x("Pantang rules: what doctors say", "Pantang larang: apa kata doktor")} →</a> <a class="btn ghost" href="newborn-care.html#jaundice">🟡 {x("Jaundice home remedies", "Petua kuning bayi")} →</a></p></section>"""


def solids_myths(x):
    """Solids page 'what doctors say' card (3 Dec 2026, owner: 'do the same myths card for solids').
    Sources + quotes in content/topics4.py above NHS_FIRST_FOODS."""
    S = {
        "kkm": (x("KKM infant feeding guideline (PDF)", "Garis panduan pemakanan bayi KKM (PDF)"), t4.KKM_INFANT_FEEDING),
        "kkmd": (x("KKM diet guide for children 2026 (PDF)", "Panduan diet kanak-kanak KKM 2026 (PDF)"), t4.KKM_DIET_KIDS),
        "pcm": (x("KKM perinatal care manual", "Manual penjagaan perinatal KKM"), t3.PCM),
        "first": (x("NHS: first solid foods", "NHS: makanan pejal pertama"), t4.NHS_FIRST_FOODS),
        "avoid": (x("NHS: foods to avoid", "NHS: makanan yang perlu dielak"), t4.NHS_HONEY),
        "drinks": (x("NHS: drinks for babies", "NHS: minuman bayi"), t4.NHS_DRINKS),
        "allergy": (x("NHS: food allergies", "NHS: alahan makanan"), t4.NHS_ALLERGY),
    }
    rows = [
        ("🗓️", "no", x("'Start at 3 or 4 months - baby looks hungry'", "'Mula pada 3 atau 4 bulan - bayi nampak lapar'"),
         x("KKM says start other food at 6 months (180 days), and its perinatal care manual lists giving food too early - mashed banana, rice porridge, glucose water - as harmful. Chewing fists, waking more at night or wanting extra milk are normal for babies, and not signs they're ready for solids.",
           "KKM menyarankan makanan lain dimulakan pada umur 6 bulan (180 hari), dan manual penjagaan perinatal KKM menyenaraikan pemberian makanan terlalu awal - pisang lenyek, bubur nasi, air glukosa - sebagai memudaratkan. Menggigit penumbuk, lebih kerap terjaga waktu malam atau mahu lebih banyak susu adalah perkara biasa bagi bayi, dan bukan tanda dia sudah bersedia untuk makanan pejal."),
         ["kkm", "pcm", "first"]),
        ("😴", "no", x("'Solid food - or rice in the bottle - helps baby sleep through the night'", "'Makanan pejal - atau bubur dalam botol - buat bayi tidur lena sepanjang malam'"),
         x("Starting solids won't make your baby any more likely to sleep through the night. Never put cereal, baby rice or anything else in the bottle - only breast milk, formula or water.",
           "Memulakan makanan pejal tidak menjadikan bayi lebih mudah tidur sepanjang malam. Jangan sekali-kali masukkan bijirin, tepung beras bayi atau apa-apa lagi ke dalam botol - hanya susu ibu, susu formula atau air."),
         ["first", "drinks"]),
        ("🧂", "no", x("'Add a little salt, kicap or sugar so baby will eat'", "'Tambah sedikit garam, kicap atau gula supaya bayi mahu makan'"),
         x("KKM says no salt, sugar or artificial flavouring before age 1. Salt isn't good for a baby's kidneys - and stock cubes, gravy and kicap are all salty. Babies don't need sugar either, and avoiding it helps prevent tooth decay.",
           "KKM menyarankan tiada garam, gula atau perisa tiruan sebelum umur 1 tahun. Garam tidak baik untuk buah pinggang bayi - dan kiub stok, kuah pekat dan kicap semuanya masin. Bayi juga tidak memerlukan gula, dan mengelaknya membantu mencegah gigi rosak."),
         ["kkmd", "avoid"]),
        ("🍯", "no", x("'Honey is healthy for babies'", "'Madu baik untuk bayi'"),
         x("No honey before age 1 - including yogurt, cereal or biscuits made with honey. Honey can carry bacteria that cause infant botulism, a very serious illness.",
           "Tiada madu sebelum umur 1 tahun - termasuk yogurt, bijirin atau biskut yang mengandungi madu. Madu boleh membawa bakteria yang menyebabkan botulisme bayi, penyakit yang sangat serius."),
         ["kkmd", "avoid"]),
        ("🧃", "no", x("'Fruit juice is good for babies'", "'Jus buah bagus untuk bayi'"),
         x("KKM says no fruit or vegetable juice before age 1. The sugar in juice can cause tooth decay. Give the whole fruit instead, and from 6 months offer sips of water from a cup with meals.",
           "KKM menyarankan tiada jus buah atau sayur sebelum umur 1 tahun. Gula dalam jus boleh menyebabkan gigi rosak. Beri buah itu sendiri, dan mulai 6 bulan berikan air sedikit-sedikit dalam cawan semasa makan."),
         ["kkmd", "avoid", "drinks"]),
        ("🥚", "no", x("'Wait until age 1 for egg, peanut or fish'", "'Tunggu umur 1 tahun untuk telur, kacang atau ikan'"),
         x("These can be started from around 6 months, one at a time and in small amounts, so you can spot any reaction. Delaying egg and peanut beyond 6 to 12 months may make an allergy more likely. Give nuts finely ground or as smooth nut butter - never whole before age 5. If your baby has eczema or a food allergy, or allergies run in the family, ask your klinik first.",
           "Makanan ini boleh dimulakan sekitar umur 6 bulan, satu demi satu dan dalam jumlah kecil, supaya anda dapat mengesan sebarang tindak balas. Melewatkan telur dan kacang tanah melebihi 6 hingga 12 bulan mungkin menambah risiko alahan. Beri kacang yang dikisar halus atau sebagai mentega kacang yang licin - jangan beri kacang utuh sebelum umur 5 tahun. Jika bayi ada ekzema atau alahan makanan, atau keluarga ada sejarah alahan, tanya klinik dahulu."),
         ["allergy", "first", "avoid"]),
        ("🥣", "no", x("'Keep to smooth porridge for months'", "'Beri bubur halus sahaja berbulan-bulan'"),
         x("KKM says change the texture step by step: finely blended at first, then puréed, mashed and semi-solid. Move on to mashed, lumpy and finger foods as soon as your baby can manage them - some babies are happy with mashed food from the start.",
           "KKM menyarankan tekstur diubah sedikit demi sedikit: dikisar halus pada mulanya, kemudian dipuri, dilecek dan separa pejal. Beralih kepada makanan lecek, berketul dan makanan yang boleh dipegang sendiri sebaik bayi mampu - sesetengah bayi terus boleh makan makanan lecek dari awal."),
         ["kkm", "first"]),
        ("🤢", "info", x("'Gagging means baby isn't ready'", "'Bayi tersedak-sedak, tandanya belum bersedia'"),
         x("Gagging is different from choking. Many babies gag when they start solids - it's how they learn to move food around their mouth. Always stay with your baby while they eat, and avoid hard foods like whole nuts or raw carrot and apple.",
           "Mahu muntah (gagging) berbeza daripada tercekik. Ramai bayi berbuat begitu ketika mula makan makanan pejal - itulah cara mereka belajar menggerakkan makanan dalam mulut. Sentiasa duduk bersama bayi semasa dia makan, dan elakkan makanan keras seperti kacang utuh atau lobak merah dan epal mentah."),
         ["first"]),
        ("🥛", "no", x("'Fresh cow's milk can be the main drink before age 1'", "'Susu lembu segar boleh jadi minuman utama sebelum umur 1 tahun'"),
         x("Not before age 1: like goat's milk, cow's milk doesn't have enough iron and other nutrients for a baby. A little in cooking is fine from 6 months. Breast milk (or infant formula) stays the main drink - and KKM says keep breastfeeding until 2 years.",
           "Tidak sebelum umur 1 tahun: seperti susu kambing, susu lembu tidak cukup zat besi dan nutrien lain untuk bayi. Sedikit dalam masakan tidak mengapa mulai 6 bulan. Susu ibu (atau susu formula bayi) kekal sebagai minuman utama - dan KKM menyarankan penyusuan diteruskan sehingga 2 tahun."),
         ["drinks", "kkm"]),
        ("✅", "yes", x("What does help", "Yang benar-benar membantu"),
         x("Start at 6 months with 2-3 tablespoons a meal and build up slowly. Include iron-rich food such as meat, fish, eggs, dark green vegetables, beans and lentils. Go at your baby's pace: stop when they close their mouth or turn away, and never force them to eat.",
           "Mulakan pada 6 bulan dengan 2-3 sudu besar setiap kali makan dan tingkatkan perlahan-lahan. Sertakan makanan kaya zat besi seperti daging, ikan, telur, sayur hijau gelap, kekacang dan kacang dal. Ikut rentak bayi: berhenti apabila dia menutup mulut atau memalingkan muka, dan jangan paksa dia makan."),
         ["kkmd", "first"]),
    ]
    return f"""<section class="card" id="myths"><h2>🧐 {x("First-food beliefs: what doctors say", "Kepercayaan tentang makanan pertama: apa kata doktor")}</h2>
<p>{x("Family will share lots of feeding tips. Here's what doctors say about the common ones, and why. Tap a source to read it yourself.", "Keluarga akan berkongsi banyak petua pemakanan. Ini kata doktor tentang yang biasa didengar, dan sebabnya. Tekan pada sumber untuk membacanya sendiri.")}</p>
<ul class="petua">{petua_items(x, S, rows)}</ul>
<p class="petua-go"><strong>{x("Not sure about a food? Ask your klinik at your baby's next check-up.", "Tidak pasti tentang sesuatu makanan? Tanya klinik semasa pemeriksaan bayi yang seterusnya.")}</strong></p>
<p class="tool-links"><a class="btn ghost" href="breastmilk.html#myths">🤱 {x("Breastfeeding beliefs", "Kepercayaan tentang penyusuan")} →</a> <a class="btn ghost" href="pantang.html#myths">🍲 {x("Pantang rules", "Pantang larang")} →</a></p></section>"""


def pregnancy_myths(x):
    """Healthy pregnancy > 'Myths & facts' tab (3 Dec 2026, owner: 'do the same myths card for pregnancy').
    Sources + quotes in content/topics4.py above FFL_PREG_FOOD_MYTHS."""
    S = {
        "kkh": (x("Singapore govt (KK Hospital doctors): food myths", "Kerajaan Singapura (doktor KK Hospital): mitos makanan"), t4.FFL_PREG_FOOD_MYTHS),
        "hh": (x("HealthHub Singapore: pregnancy myths", "HealthHub Singapura: mitos kehamilan"), t4.HH_PREG_MYTHS),
        "sgh": (x("Singapore General Hospital: food myths", "Hospital Besar Singapura: mitos makanan"), t4.SGH_PREG_FOOD_MYTHS),
        "diet": (x("NHS: healthy diet in pregnancy", "NHS: pemakanan sihat semasa hamil"), t4.NHS_PREG_DIET),
        "avoid": (x("NHS: foods to avoid in pregnancy", "NHS: makanan yang perlu dielak semasa hamil"), t4.NHS_PREG_AVOID),
        "ex": (x("NHS: exercise in pregnancy", "NHS: senaman semasa hamil"), t4.NHS_PREG_EXERCISE),
        "vax": (x("NHS: vaccines in pregnancy", "NHS: vaksin semasa hamil"), t4.NHS_PREG_VACCINES),
        "tdap": (x("KKM: Tdap vaccine for pregnant mums (PDF)", "KKM: vaksin Tdap untuk ibu hamil (PDF)"), t4.KKM_TDAP),
        "sex": (x("Tommy's (NHS's page on sex in pregnancy)", "Tommy's (laman NHS tentang seks semasa hamil)"), t4.TOMMYS_PREG_SEX),
        "npra": (x("NPRA product search", "Carian produk NPRA"), t4.NPRA_SEARCH),
    }
    rows = [
        ("🍍", "info", x("'Pineapple, papaya or \"cooling\" food can cause a miscarriage'", "'Nanas, betik atau makanan \"sejuk\" boleh menyebabkan keguguran'"),
         x("KK Hospital doctors say there are no recorded cases of miscarriage from eating these fruits. Most miscarriages in the first 3 months happen because of a problem with the baby's chromosomes. If you're still worried, eat other fruit instead so you still get the vitamins and fibre.",
           "Doktor KK Hospital menyatakan tiada kes keguguran yang direkodkan akibat memakan buah-buahan ini. Kebanyakan keguguran dalam 3 bulan pertama berlaku kerana masalah kromosom bayi. Jika masih bimbang, makan buah lain sebagai ganti supaya anda tetap mendapat vitamin dan serat."),
         ["kkh", "hh"]),
        ("🍽️", "no", x("'You're eating for two now'", "'Sekarang kena makan untuk dua orang'"),
         x("You'll probably feel hungrier, but you don't need to eat for two - even with twins. You need only a little extra: Singapore's HealthHub puts it at about 300 calories a day from the 4th month and 450 from the 7th. For example, 2 slices of wholemeal bread, a boiled egg and a glass of low-fat milk come to about 300. Eating too much raises the risk of diabetes in pregnancy and high blood pressure.",
           "Anda mungkin lebih lapar, tetapi tidak perlu makan untuk dua orang - walaupun mengandung kembar. Anda hanya perlu sedikit tambahan: HealthHub Singapura menganggarkan kira-kira 300 kalori sehari mulai bulan ke-4 dan 450 kalori mulai bulan ke-7. Contohnya, 2 keping roti mil penuh, sebiji telur rebus dan segelas susu rendah lemak berjumlah kira-kira 300 kalori. Makan berlebihan menambah risiko diabetes semasa hamil dan tekanan darah tinggi."),
         ["diet", "hh", "kkh"]),
        ("🥛", "info", x("'Drink soya milk and eat tofu or bird's nest for a fair baby'", "'Minum susu soya, makan tauhu atau sarang burung supaya bayi putih'"),
         x("Skin colour is in the genes - no food can change it, and there's no clinical evidence that bird's nest lightens skin. Avoiding dark-coloured food may mean you miss nutrients you and your baby need.",
           "Warna kulit ditentukan oleh genetik - tiada makanan yang boleh mengubahnya, dan tiada bukti klinikal bahawa sarang burung mencerahkan kulit. Mengelak makanan berwarna gelap boleh menyebabkan anda terlepas nutrien yang diperlukan oleh anda dan bayi."),
         ["kkh", "sgh"]),
        ("🦐", "no", x("'Avoid fish and seafood'", "'Elak ikan dan makanan laut'"),
         x("Fish and seafood give you protein, iron and zinc, and oily fish has omega-3 for your baby's brain and eyes. Aim for 2 portions of fish a week, including 1 oily fish such as sardines or salmon (no more than 2 oily portions a week). Cooked prawns, crab and squid are fine. Avoid shark, swordfish and marlin, which are high in mercury, and raw fish or shellfish.",
           "Ikan dan makanan laut membekalkan protein, zat besi dan zink, dan ikan berminyak mengandungi omega-3 untuk otak dan mata bayi. Cuba makan 2 hidangan ikan seminggu, termasuk 1 ikan berminyak seperti sardin atau salmon (tidak lebih 2 hidangan ikan berminyak seminggu). Udang, ketam dan sotong yang dimasak tidak mengapa. Elak ikan yu, ikan todak dan ikan marlin yang tinggi merkuri, serta ikan atau kerang-kerangan mentah."),
         ["hh", "diet", "avoid"]),
        ("💑", "info", x("'Sex can hurt the baby'", "'Hubungan seks boleh mencederakan bayi'"),
         x("Sex won't hurt your baby - they're protected by the fluid-filled sac and the thick walls of the womb. Your doctor may tell you to avoid it if you've had bleeding, have a low-lying placenta, your waters have broken, or there's a risk of miscarriage or early labour. Use a condom if there's any chance of a sexually transmitted infection - the baby isn't protected from those.",
           "Hubungan seks tidak mencederakan bayi - dia dilindungi oleh kantung air ketuban dan dinding rahim yang tebal. Doktor mungkin menasihatkan anda mengelaknya jika anda pernah berdarah, uri terletak di bawah, air ketuban sudah pecah, atau ada risiko keguguran atau bersalin awal. Gunakan kondom jika ada kemungkinan jangkitan kelamin - bayi tidak terlindung daripadanya."),
         ["hh", "sex"]),
        ("🚶", "no", x("'Rest as much as you can - exercise is bad for the baby'", "'Banyakkan berehat - bersenam tidak elok untuk bayi'"),
         x("Exercise is safe for you and your baby, and may lower the risk of diabetes in pregnancy and pre-eclampsia. Aim for 150 minutes of moderate activity a week, such as walking, swimming or yoga - you should still be able to talk while you do it. Don't start a new hard sport like running, avoid anything where you could fall or be hit in the tummy, and in later pregnancy don't lie flat on your back for more than a few minutes.",
           "Bersenam selamat untuk anda dan bayi, dan boleh mengurangkan risiko diabetes semasa hamil dan preeklampsia. Sasarkan 150 minit aktiviti sederhana seminggu, seperti berjalan, berenang atau yoga - anda masih boleh bercakap semasa melakukannya. Jangan mula sukan berat yang baharu seperti berlari, elak aktiviti yang boleh menyebabkan anda jatuh atau perut terhentak, dan pada bulan-bulan akhir jangan berbaring terlentang lebih daripada beberapa minit."),
         ["ex"]),
        ("💉", "no", x("'Vaccines aren't safe in pregnancy'", "'Vaksin tidak selamat semasa hamil'"),
         x("KKM gives the Tdap (whooping cough) vaccine free at its klinik at 28 to 32 weeks, in every pregnancy. Your antibodies pass to your baby and protect them until their own first vaccine at 2 months. The NHS also recommends the flu vaccine in pregnancy. Vaccines with a live virus, such as MMR, usually wait until after the birth. Ask your klinik which ones you need.",
           "KKM memberi vaksin Tdap (batuk kokol) secara percuma di klinik kesihatan pada 28 hingga 32 minggu, pada setiap kehamilan. Antibodi anda dipindahkan kepada bayi dan melindunginya sehingga vaksin pertamanya pada umur 2 bulan. NHS juga mengesyorkan vaksin influenza semasa hamil. Vaksin yang mengandungi virus hidup, seperti MMR, biasanya ditangguhkan sehingga selepas bersalin. Tanya klinik vaksin mana yang anda perlukan."),
         ["tdap", "vax"]),
        ("🌿", "care", x("'Herbal tonics make the baby smarter'", "'Tonik herba menjadikan bayi lebih pandai'"),
         x("KK Hospital doctors say there's no medical or scientific evidence for this. Ask your doctor before taking any herbal product or jamu. If you buy one, check it's registered with the Ministry of Health's drug regulator: search its name or MAL number on NPRA's product search.",
           "Doktor KK Hospital menyatakan tiada bukti perubatan atau saintifik untuk dakwaan ini. Tanya doktor sebelum mengambil sebarang produk herba atau jamu. Jika membelinya, pastikan ia berdaftar dengan pihak kawal selia ubat KKM: cari nama atau nombor MAL produk itu di carian produk NPRA."),
         ["kkh", "npra"]),
        ("😋", "info", x("'If you don't get what you crave, the baby will suffer'", "'Kalau idaman tak dipenuhi, bayi akan terjejas'"),
         x("No one knows exactly what causes cravings - they may be linked to pregnancy hormones. Going without what you crave won't harm your baby, but giving in to high-calorie cravings too often can make you gain too much weight. Regular meals - 3 main meals with 2 or 3 small snacks - help keep cravings down.",
           "Punca sebenar mengidam belum diketahui - mungkin berkait dengan hormon kehamilan. Tidak mendapat makanan yang diidam tidak memudaratkan bayi, tetapi terlalu kerap menurut idaman makanan berkalori tinggi boleh menyebabkan berat badan naik berlebihan. Makan secara berjadual - 3 hidangan utama dengan 2 atau 3 snek kecil - membantu mengurangkan rasa mengidam."),
         ["hh"]),
        ("🤰", "info", x("'The shape of your bump tells you if it's a boy or a girl'", "'Bentuk perut menunjukkan bayi lelaki atau perempuan'"),
         x("Neither the shape of your bump nor your baby's position in the womb tells you their sex. Only an ultrasound scan can.",
           "Bentuk perut atau kedudukan bayi dalam rahim tidak menunjukkan jantina bayi. Hanya imbasan ultrabunyi yang boleh memastikannya."),
         ["hh"]),
        ("✈️", "info", x("'Flying is dangerous in pregnancy'", "'Menaiki kapal terbang berbahaya semasa hamil'"),
         x("In a healthy pregnancy, flying doesn't harm your baby, and airport scanners aren't strong enough to cause harm. Airlines have their own rules late in pregnancy - see the Flying tab. Ask your doctor first if you have complications or are expecting twins.",
           "Dalam kehamilan yang sihat, menaiki kapal terbang tidak memudaratkan bayi, dan mesin pengimbas di lapangan terbang tidak cukup kuat untuk mendatangkan bahaya. Syarikat penerbangan ada peraturan sendiri pada bulan-bulan akhir kehamilan - lihat tab Terbang. Tanya doktor dahulu jika ada komplikasi atau mengandung kembar."),
         ["hh"]),
        ("✅", "yes", x("What does help", "Yang benar-benar membantu"),
         x("Eat a variety of food every day, and take the folic acid and iron your klinik gives you. Keep active, go to every check-up and bring your pink book. If you're unsure about a food or a tonic, ask your klinik.",
           "Makan pelbagai jenis makanan setiap hari, dan ambil asid folik dan zat besi yang diberi oleh klinik. Kekal aktif, hadiri setiap pemeriksaan dan bawa buku pink anda. Jika tidak pasti tentang sesuatu makanan atau tonik, tanya klinik."),
         ["diet", "ex"]),
    ]
    return f"""<section class="card"><h2>🧐 {x("Pregnancy beliefs: what doctors say", "Kepercayaan semasa hamil: apa kata doktor")}</h2>
<p>{x("Everyone has advice for a pregnant mum. Here's what doctors say about the common beliefs, and why. Tap a source to read it yourself.", "Semua orang ada nasihat untuk ibu hamil. Ini kata doktor tentang kepercayaan yang biasa didengar, dan sebabnya. Tekan pada sumber untuk membacanya sendiri.")}</p>
<ul class="petua">{petua_items(x, S, rows)}</ul>
<p class="petua-go"><strong>{x("Not sure about something? Ask at your next klinik check-up.", "Tidak pasti tentang sesuatu? Tanya semasa pemeriksaan klinik yang seterusnya.")}</strong></p>
<p class="tool-links"><a class="btn ghost" href="pregnancy-body.html">🤔 {x("Is this symptom normal?", "Normalkah simptom ini?")} →</a> <a class="btn ghost" href="pantang.html#myths">🍲 {x("Pantang rules", "Pantang larang")} →</a> <a class="btn ghost" href="breastmilk.html#myths">🤱 {x("Breastfeeding beliefs", "Kepercayaan tentang penyusuan")} →</a></p></section>"""


def newborn_myths(x):
    """Newborn care > 'Myths & facts' tab (3 Dec 2026, owner: 'do the same myths card for newborn care'). Replaces the old
    'Traditions' tab (KKM Table 5.12 good / harmful / unsure lists) - its newborn items are rows here; colostrum, early food
    and mum's pantang items live on the breastfeeding, solids and pantang myths. Sources in content/topics4.py above NHS_BATH."""
    S = {
        "pcm": (x("KKM perinatal care manual", "Manual penjagaan perinatal KKM"), t3.PCM),
        "bath": (x("NHS: washing your baby", "NHS: memandikan bayi"), t4.NHS_BATH),
        "nice": (x("NICE jaundice guideline (UK)", "Garis panduan kuning NICE (UK)"), t4.NICE_JAUNDICE),
        "drinks": (x("NHS: drinks for babies", "NHS: minuman bayi"), t4.NHS_DRINKS),
        "honey": (x("NHS: foods to avoid for babies", "NHS: makanan yang perlu dielak untuk bayi"), t4.NHS_HONEY),
        "sticky": (x("NHS: sticky eyes", "NHS: mata bertahi"), t4.STICKY_EYE),
        "cradle": (x("NHS: cradle cap", "NHS: kerak kepala"), t4.NHS_CRADLE_CAP),
        "colic": (x("NHS: colic", "NHS: kolik"), t4.NHS_COLIC),
        "sids": (x("NHS: safer sleep (SIDS)", "NHS: tidur selamat (SIDS)"), t4.SIDS),
        "flat": (x("NHS: flat head", "NHS: kepala leper"), t4.NHS_FLAT_HEAD),
        "qld": (x("Queensland Health: healthy hips", "Queensland Health: pinggul sihat"), t4.QLD_HIPS),
        "rcddh": (x("Raising Children (Australian govt): hip dysplasia", "Raising Children (kerajaan Australia): displasia pinggul"), t4.RC_DDH),
        "swad": (x("Pregnancy, Birth and Baby (Australian govt): swaddling", "Pregnancy, Birth and Baby (kerajaan Australia): membedung"), t4.PBB_SWADDLE),
        "pbb": (x("Pregnancy, Birth and Baby: baby myths", "Pregnancy, Birth and Baby: mitos tentang bayi"), t4.PBB_MYTHS),
        "spoil": (x("Raising Children: can you spoil a baby?", "Raising Children: bolehkah bayi dimanjakan?"), t4.RC_SPOIL),
        "sounds": (x("AAP: newborn sounds", "AAP: bunyi bayi baru lahir"), t4.AAP_SOUNDS),
        "hic": (x("AAP: hiccups", "AAP: sedu"), t4.AAP_HICCUPS),
    }
    rows = [
        ("🪢", "no", x("'Put ash or celak on the cord stump, and bind the tummy'", "'Letak abu atau celak pada tali pusat, dan ikat perut bayi'"),
         x("KKM lists putting ash or celak mata on the cord stump as harmful. Put nothing on it and don't cover or bind it - just keep it clean and dry. If pee or poo gets on it, clean it with warm water and gently pat it dry. It usually drops off in 1 to 2 weeks - see the Cord care tab.",
           "KKM menyenaraikan perbuatan meletakkan abu atau celak mata pada tunggul tali pusat sebagai memudaratkan. Jangan letak apa-apa padanya dan jangan tutup atau ikat - pastikan ia bersih dan kering sahaja. Jika terkena air kencing atau najis, bersihkan dengan air suam dan tepuk perlahan-lahan hingga kering. Ia biasanya tanggal dalam 1 hingga 2 minggu - lihat tab Tali pusat."),
         ["pcm", "bath"]),
        ("🟡", "no", x("Home remedies for jaundice: herbal baths, sunbathing, goat's milk", "Petua untuk bayi kuning: mandi air herba, berjemur, susu kambing"),
         x("KKM lists bathing a jaundiced baby in herbs, and goat's milk, as harmful - herbs can hide the yellow colour and can set off a dangerous reaction in babies with G6PD deficiency. The UK's NICE guideline says not to use sunlight as a treatment. Feed often and see your klinik - the Jaundice tab explains each remedy and when to go.",
           "KKM menyenaraikan memandikan bayi kuning dengan air herba, dan susu kambing, sebagai memudaratkan - herba boleh menyembunyikan warna kuning dan mencetuskan tindak balas berbahaya pada bayi G6PD. Garis panduan NICE (UK) menyatakan cahaya matahari tidak boleh digunakan sebagai rawatan. Susukan dengan kerap dan jumpa klinik - tab Kuning menerangkan setiap petua dan bila perlu ke klinik."),
         ["pcm", "nice"]),
        ("💧", "no", x("'Give a newborn a little water, glucose water or honey'", "'Beri bayi baru lahir sedikit air, air glukosa atau madu'"),
         x("KKM lists giving glucose water early as harmful. Breast milk alone gives your baby all the food and drink they need for the first 6 months, even in hot weather. Never give honey before age 1 - not even a little on a dummy. It can cause infant botulism, a very serious illness.",
           "KKM menyenaraikan pemberian air glukosa terlalu awal sebagai memudaratkan. Susu ibu sahaja sudah membekalkan semua makanan dan minuman yang bayi perlukan dalam 6 bulan pertama, walaupun dalam cuaca panas. Jangan sekali-kali beri madu sebelum umur 1 tahun - walaupun sedikit pada puting tiruan. Madu boleh menyebabkan botulisme bayi, penyakit yang sangat serius."),
         ["pcm", "drinks", "honey", "pbb"]),
        ("👁️", "no", x("'Wash sticky eyes with breast milk'", "'Cuci mata bertahi dengan susu ibu'"),
         x("KKM lists this as harmful. Sticky eyes are common while the tear ducts develop. Wipe with cotton wool and cooled boiled water, from the corner by the nose outwards, with a fresh piece for each wipe. See a doctor the same day if the eye or eyelid is red or swollen.",
           "KKM menyenaraikannya sebagai memudaratkan. Mata bertahi adalah biasa semasa saluran air mata berkembang. Lap dengan kapas dan air masak yang telah disejukkan, dari sudut dekat hidung ke arah luar, guna kapas baharu untuk setiap lapan. Jumpa doktor pada hari yang sama jika mata atau kelopak mata merah atau bengkak."),
         ["pcm", "sticky"]),
        ("🧢", "no", x("'Cover cradle cap with a knitted cap'", "'Tutup kerak kepala dengan topi kait'"),
         x("KKM says a knitted cap makes cradle cap worse. Massage a little coconut oil into the scalp to loosen the scales - KKM and the NHS both suggest it - then brush gently and wash with baby shampoo. Don't pick the crusts: it can cause an infection. It's harmless and usually clears in a few months.",
           "KKM menyatakan topi kait memburukkan kerak kepala. Urut sedikit minyak kelapa pada kulit kepala untuk melembutkan kerak - KKM dan NHS sama-sama mencadangkannya - kemudian berus perlahan-lahan dan cuci dengan syampu bayi. Jangan kopek kerak itu kerana boleh menyebabkan jangkitan. Ia tidak berbahaya dan biasanya hilang dalam beberapa bulan."),
         ["pcm", "cradle"]),
        ("🔥", "no", x("'Press something warm on baby's tummy after a bath'", "'Tuam perut bayi dengan benda panas selepas mandi'"),
         x("KKM lists putting a heated object on a baby's tummy or scrotum after a bath as harmful, and the same goes for putting things that irritate the skin on your baby.",
           "KKM menyenaraikan perbuatan meletakkan objek panas pada perut atau skrotum bayi selepas mandi sebagai memudaratkan, begitu juga meletakkan bahan yang merengsa pada kulit bayi."),
         ["pcm"]),
        ("🌬️", "care", x("'Gripe water for wind and colic'", "'Air gripe untuk kembung dan kolik'"),
         x("KKM lists gripe water as a practice whose benefit isn't proven, and the NHS says colic remedies such as anti-colic drops or herbal supplements aren't recommended - there's no evidence they help. Colic usually stops by 3 to 4 months. Hold and cuddle your baby, keep them upright during feeds, and try gentle rocking or a warm bath.",
           "KKM menyenaraikan air gripe sebagai amalan yang manfaatnya belum terbukti, dan NHS menyatakan ubat kolik seperti titisan antikolik atau suplemen herba tidak disyorkan - tiada bukti ia membantu. Kolik biasanya berhenti menjelang umur 3 hingga 4 bulan. Dukung dan peluk bayi, pastikan dia tegak semasa menyusu, dan cuba buai perlahan-lahan atau mandi air suam."),
         ["pcm", "colic"]),
        ("🛌", "no", x("'Sleep baby on their tummy or side, or on a shaped pillow, for a nice round head'", "'Tidurkan bayi meniarap atau mengiring, atau atas bantal peleng, supaya kepala bulat cantik'"),
         x("Always put your baby on their back to sleep - it lowers the risk of sudden infant death (SIDS). Keep pillows, nests and anything that holds your baby in place out of the cot. A flat spot on the head doesn't affect your baby's brain or development. To help it, give plenty of tummy time while your baby is awake and you're watching, and vary the position of their head when you carry or feed them.",
           "Sentiasa tidurkan bayi secara telentang - ini mengurangkan risiko kematian mengejut bayi (SIDS). Jauhkan bantal, baby nest dan apa-apa yang menahan kedudukan bayi daripada katilnya. Kepala yang leper di satu bahagian tidak menjejaskan otak atau perkembangan bayi. Untuk membantu, beri banyak masa meniarap ketika bayi berjaga dan anda memerhatikannya, dan ubah-ubah kedudukan kepalanya semasa anda mendukung atau menyusukannya."),
         ["sids", "flat"]),
        ("🧣", "no", x("'Swaddle (bedung) tightly with the legs straight, so they grow straight'", "'Bedung ketat dengan kaki lurus supaya kaki tidak bengkok'"),
         x("Wrapping the legs tightly and straight can harm your baby's hips (hip dysplasia). Wrap firmly around the body but keep the legs loose, so they can bend up and out in an 'M' or frog shape. The same goes for slings and carriers. Stop swaddling as soon as your baby shows signs of trying to roll over.",
           "Membedung kaki dengan ketat dan lurus boleh merosakkan pinggul bayi (displasia pinggul). Bedung dengan kemas di bahagian badan tetapi longgarkan bahagian kaki, supaya kaki boleh membengkok ke atas dan terkangkang seperti huruf 'M' atau kaki katak. Begitu juga semasa menggunakan kain atau beg dukung. Berhenti membedung sebaik bayi menunjukkan tanda mahu berguling."),
         ["qld", "rcddh", "swad"]),
        ("🤗", "no", x("'Don't pick baby up every time they cry - they'll get too used to being held'", "'Jangan dukung setiap kali bayi menangis - nanti busuk tangan'"),
         x("You can't spoil a young baby. Crying is how babies tell you they need something: they may be hungry, cold, in pain, need a nappy change or just want comfort. Responding calmly helps your baby learn to trust you and become secure and confident. It's fine to ask family to help so you can take a break.",
           "Bayi kecil tidak akan menjadi manja. Menangis ialah cara bayi memberitahu dia memerlukan sesuatu: mungkin lapar, sejuk, sakit, perlu tukar lampin atau sekadar mahu dipujuk. Membalas tangisan dengan tenang membantu bayi belajar mempercayai anda dan membesar dengan rasa selamat dan yakin. Tidak salah meminta bantuan keluarga supaya anda dapat berehat seketika."),
         ["pbb", "spoil"]),
        ("🤧", "info", x("'Sneezing and hiccups mean baby has caught a chill (masuk angin)'", "'Bersin dan sedu tandanya bayi masuk angin'"),
         x("Grunts, squeaks, sighs, sneezes and hiccups are all normal newborn sounds. Hiccups usually bother parents more than babies. If they start during a feed, change your baby's position, burp them and carry on when they've stopped.",
           "Bunyi mendengus, merengek, mengeluh, bersin dan sedu semuanya normal bagi bayi baru lahir. Sedu biasanya lebih merisaukan ibu bapa berbanding bayi. Jika sedu bermula semasa menyusu, ubah kedudukan bayi, sendawakan, dan teruskan menyusu apabila sedu berhenti."),
         ["sounds", "hic"]),
        ("✅", "yes", x("What does help", "Yang benar-benar membantu"),
         x("KKM lists these as good: breastfeeding only (no water or other food) and feeding often, your baby sleeping in the same room as you, and coconut oil to loosen cradle cap. Put your baby on their back to sleep in their own cot, and bring them to every klinik check-up with their health record book.",
           "KKM menyenaraikan amalan ini sebagai baik: menyusu badan sahaja (tanpa air atau makanan lain) dan menyusu dengan kerap, bayi tidur sebilik dengan anda, dan minyak kelapa untuk menanggalkan kerak kepala. Tidurkan bayi telentang dalam katilnya sendiri, dan bawa dia ke setiap pemeriksaan klinik bersama buku rekod kesihatannya."),
         ["pcm", "sids"]),
    ]
    return f"""<section class="card"><h2>🧐 {x("Newborn beliefs: what doctors say", "Kepercayaan tentang bayi baru lahir: apa kata doktor")}</h2>
<p>{x("Many family traditions are fine. Here's what doctors say about the common ones, and why. Tap a source to read it yourself.", "Banyak amalan tradisi keluarga tidak bermasalah. Ini kata doktor tentang yang biasa didengar, dan sebabnya. Tekan pada sumber untuk membacanya sendiri.")}</p>
<ul class="petua">{petua_items(x, S, rows)}</ul>
<p class="petua-go"><strong>{x("Not sure about a tradition? Ask at your baby's next klinik check-up.", "Tidak pasti tentang sesuatu amalan? Tanya semasa pemeriksaan klinik bayi yang seterusnya.")}</strong></p>
<p class="tool-links"><a class="btn ghost" href="breastmilk.html#myths">🤱 {x("Breastfeeding beliefs", "Kepercayaan tentang penyusuan")} →</a> <a class="btn ghost" href="solids.html#myths">🥣 {x("First-food beliefs", "Kepercayaan makanan pertama")} →</a> <a class="btn ghost" href="pantang.html#myths">🍲 {x("Pantang rules", "Pantang larang")} →</a></p></section>"""


def babyhealth_myths(x):
    """Baby health > 'Myths & facts' tab (3 Dec 2026, owner: 'do the same myths card for baby health').
    Sources + quotes in content/topics4.py above NHS_FEVER."""
    S = {
        "fever": (x("NHS: fever in children", "NHS: demam kanak-kanak"), t4.NHS_FEVER),
        "fits": (x("NHS: fever fits", "NHS: sawan demam"), t4.NHS_FEBRILE),
        "teeth": (x("NHS: teething symptoms", "NHS: tanda tumbuh gigi"), t4.NHS_TEETHING_SYMPTOMS),
        "pbb": (x("Pregnancy, Birth and Baby (Australian govt): baby myths", "Pregnancy, Birth and Baby (kerajaan Australia): mitos tentang bayi"), t4.PBB_MYTHS),
        "cold": (x("NHS: colds", "NHS: selesema"), t4.NHS_COLD),
        "abx": (x("NHS: antibiotics", "NHS: antibiotik"), t4.NHS_ANTIBIOTICS),
        "cough": (x("JKN Perlis (KKM): cough medicine for children", "JKN Perlis (KKM): ubat batuk kanak-kanak"), t3.COUGH_KKM),
        "honey": (x("NHS: foods to avoid for babies", "NHS: makanan yang perlu dielak untuk bayi"), t4.NHS_HONEY),
        "dv": (x("NHS: diarrhoea and vomiting", "NHS: cirit-birit dan muntah"), t4.NHS_DV),
        "nappy": (x("NHS: nappy rash", "NHS: ruam lampin"), t4.NHS_NAPPY_RASH),
        "mmr": (x("NHS: MMR vaccine", "NHS: vaksin MMR"), t4.NHS_MMR),
    }
    rows = [
        ("🧣", "no", x("'Sweat a fever out under a thick blanket - or cool it down with cold water'", "'Biar demam keluar peluh dengan selimut tebal - atau lap dengan air sejuk'"),
         x("A high temperature is the body's natural, healthy response to fighting an infection. Don't bundle your baby up in lots of clothes or blankets, and don't undress them or sponge them down to cool them. Keep breastfeeding or giving fluids. Under 3 months with 38°C or more: go to a klinik or hospital now.",
           "Suhu badan yang tinggi ialah tindak balas semula jadi dan sihat badan untuk melawan jangkitan. Jangan balut bayi dengan banyak pakaian atau selimut, dan jangan buka pakaiannya atau lap badannya untuk menyejukkan. Teruskan menyusu atau beri cecair. Bawah 3 bulan dengan suhu 38°C atau lebih: pergi ke klinik atau hospital sekarang."),
         ["fever"]),
        ("⚡", "no", x("'Put a spoon in baby's mouth during a fit (sawan)'", "'Masukkan sudu ke dalam mulut bayi semasa sawan'"),
         x("Never put anything in your child's mouth during a fit, and don't try to hold them still or cool them with cold water. When the fit stops, turn them onto their side and check their breathing is back to normal. A first fit always needs a hospital check. Fever fits are frightening but unlikely to cause lasting harm - and paracetamol won't prevent them.",
           "Jangan sekali-kali masukkan apa-apa ke dalam mulut anak semasa sawan, dan jangan cuba memegangnya supaya diam atau menyejukkannya dengan air sejuk. Apabila sawan berhenti, baringkan dia mengiring dan pastikan pernafasannya kembali normal. Sawan kali pertama mesti diperiksa di hospital. Sawan demam memang menakutkan tetapi tidak mungkin meninggalkan kesan berpanjangan - dan parasetamol tidak dapat mencegahnya."),
         ["fits"]),
        ("🦷", "info", x("'Teething causes fever and diarrhoea'", "'Tumbuh gigi menyebabkan demam dan cirit-birit'"),
         x("Teething may come with a slightly raised temperature below 38°C. If the temperature is 38°C or higher, follow the fever guidance. There's no evidence that teething causes diarrhoea.",
           "Semasa tumbuh gigi, suhu mungkin naik sedikit tetapi masih di bawah 38°C. Jika suhu 38°C atau lebih, ikut panduan demam. Tiada bukti tumbuh gigi menyebabkan cirit-birit."),
         ["teeth", "pbb"]),
        ("💊", "no", x("'Antibiotics will clear up a cold or cough faster'", "'Antibiotik cepat sembuhkan selesema atau batuk'"),
         x("Colds and most coughs are caused by viruses, and antibiotics don't work on viruses - they won't ease the symptoms or speed up recovery. Taking them when they aren't needed can stop them working when your child really needs them. Most colds get better in 1 to 2 weeks.",
           "Selesema dan kebanyakan batuk disebabkan oleh virus, dan antibiotik tidak berkesan terhadap virus - ia tidak melegakan gejala atau mempercepatkan pemulihan. Mengambil antibiotik apabila tidak perlu boleh menyebabkannya tidak berkesan lagi apabila anak benar-benar memerlukannya. Kebanyakan selesema sembuh dalam 1 hingga 2 minggu."),
         ["cold", "abx"]),
        ("🥄", "no", x("'Cough and cold syrup will help baby's cough'", "'Ubat batuk dan selesema boleh legakan batuk bayi'"),
         x("JKN Perlis (KKM), citing the US Food and Drug Administration, says cough and cold medicines shouldn't be given to children under 2 - they can cause serious side effects, including breathing problems - and KKM makes these products carry a warning label. Instead, try saline (salt water) nose drops or spray, a mist humidifier, a bulb syringe to clear the nose, and plenty of fluids. No honey before age 1.",
           "JKN Perlis (KKM), memetik Pentadbiran Makanan dan Ubat-ubatan AS (FDA), menyatakan ubat batuk dan selesema tidak harus diberi kepada kanak-kanak bawah 2 tahun - ia boleh menyebabkan kesan sampingan yang serius, termasuk masalah pernafasan - dan KKM mewajibkan produk ini membawa label amaran. Sebaliknya, cuba titisan atau semburan hidung air garam (saline), alat penyembur kelembapan, picagari bulb untuk menyedut hingus, dan banyakkan minum. Tiada madu sebelum umur 1 tahun."),
         ["cough", "honey"]),
        ("💩", "no", x("'Stop milk when baby has diarrhoea'", "'Berhenti beri susu bila bayi cirit-birit'"),
         x("Carry on breastfeeding or bottle feeding - if your baby is being sick, give small feeds more often. Babies on formula or solids can have small sips of water between feeds. Don't make formula weaker, and don't give fruit juice or fizzy drinks: they can make diarrhoea worse. Get help if your baby stops feeding or has fewer wet nappies.",
           "Teruskan menyusu badan atau susu botol - jika bayi muntah, beri susu sedikit-sedikit tetapi lebih kerap. Bayi yang minum susu formula atau sudah makan makanan pejal boleh diberi air sedikit-sedikit antara waktu menyusu. Jangan cairkan susu formula, dan jangan beri jus buah atau minuman bergas: ia boleh memburukkan cirit-birit. Dapatkan bantuan jika bayi berhenti menyusu atau lampin basah berkurangan."),
         ["dv"]),
        ("🧴", "no", x("'Baby powder keeps the nappy area dry and stops rash'", "'Bedak bayi pastikan kawasan lampin kering dan elak ruam'"),
         x("The NHS says don't use talcum powder, or antiseptic creams or lotions, on nappy rash. Change wet or dirty nappies as soon as you can, clean the skin with water or fragrance-free, alcohol-free baby wipes, and leave the nappy off when possible. If the rash is sore, a pharmacist may suggest a thin layer of barrier cream at each change.",
           "NHS menasihatkan supaya tidak menggunakan bedak talkum, atau krim dan losyen antiseptik, pada ruam lampin. Tukar lampin yang basah atau kotor secepat mungkin, bersihkan kulit dengan air atau tisu basah bayi tanpa pewangi dan tanpa alkohol, dan biarkan bayi tanpa lampin bila boleh. Jika ruam itu pedih, ahli farmasi mungkin mencadangkan krim pelindung disapu nipis setiap kali menukar lampin."),
         ["nappy"]),
        ("💉", "no", x("'Vaccines can cause autism'", "'Vaksin boleh menyebabkan autisme'"),
         x("Research has shown there's no link between the MMR (measles, mumps and rubella) vaccine and autism. Vaccines protect your baby from serious illnesses - check your baby's dates on the vaccine page and keep them in the health record book.",
           "Kajian telah menunjukkan tiada kaitan antara vaksin MMR (campak, beguk dan rubela) dengan autisme. Vaksin melindungi bayi daripada penyakit yang serius - semak tarikh vaksin bayi di halaman vaksin dan simpan rekodnya dalam buku rekod kesihatan."),
         ["mmr"]),
        ("🚶", "no", x("'A baby walker helps baby walk sooner'", "'Baby walker bantu bayi cepat berjalan'"),
         x("This isn't true. Baby walkers can be dangerous and can actually delay a baby's walking - they're not recommended in Australia. Tummy play while your baby is awake helps build the muscles for crawling and sitting.",
           "Ini tidak benar. Baby walker boleh membahayakan dan sebenarnya boleh melambatkan bayi berjalan - ia tidak disyorkan di Australia. Bermain secara meniarap ketika bayi berjaga membantu membina otot untuk merangkak dan duduk."),
         ["pbb"]),
        ("✅", "yes", x("What does help", "Yang benar-benar membantu"),
         x("Check a fever with a digital thermometer under the armpit. Keep feeding when your baby is unwell. Only give medicine your klinik or pharmacist has advised - no paracetamol under 2 months - and measure it with a syringe, not a kitchen spoon. Never share one child's medicine with another.",
           "Semak demam dengan termometer digital di bawah ketiak. Teruskan menyusu apabila bayi tidak sihat. Beri ubat yang dinasihatkan oleh klinik atau ahli farmasi sahaja - tiada parasetamol bawah umur 2 bulan - dan sukat dengan picagari, bukan sudu dapur. Jangan kongsi ubat seorang anak dengan anak yang lain."),
         ["fever", "cough"]),
    ]
    return f"""<section class="card"><h2>🧐 {x("Baby health beliefs: what doctors say", "Kepercayaan tentang kesihatan bayi: apa kata doktor")}</h2>
<p>{x("When a baby is unwell, everyone has a remedy. Here's what doctors say about the common ones, and why. Tap a source to read it yourself.", "Apabila bayi tidak sihat, semua orang ada petua. Ini kata doktor tentang yang biasa didengar, dan sebabnya. Tekan pada sumber untuk membacanya sendiri.")}</p>
<ul class="petua">{petua_items(x, S, rows)}</ul>
<p class="petua-go"><strong>{x("Not sure? Ask your klinik or pharmacist before trying a remedy.", "Tidak pasti? Tanya klinik atau ahli farmasi sebelum mencuba sesuatu petua.")}</strong></p>
<p class="tool-links"><a class="btn ghost" href="vaccines.html">💉 {x("Vaccination dates", "Tarikh vaksinasi")} →</a> <a class="btn ghost" href="newborn-care.html#myths">🛁 {x("Newborn beliefs", "Kepercayaan tentang bayi baru lahir")} →</a> <a class="btn ghost" href="newborn-care.html#jaundice">🟡 {x("Jaundice remedies", "Petua kuning bayi")} →</a></p></section>"""


def illness_myths(x):
    """Illnesses > 'Myths & facts' tab (3 Dec 2026, owner: 'do the same myths card for illnesses').
    Sources + quotes in content/topics4.py above NHS_CHICKENPOX."""
    S = {
        "who": (x("WHO: dengue", "WHO: denggi"), t3.DENGUE_WHO),
        "kkmd": (x("KKM: dengue care at home (PDF)", "KKM: penjagaan denggi di rumah (PDF)"), t3.DENGUE_KKM),
        "hfmd": (x("JKN Sarawak (KKM): HFMD questions", "JKN Sarawak (KKM): soalan lazim HFMD"), t3.HFMD_FAQ),
        "abx": (x("NHS: antibiotics", "NHS: antibiotik"), t4.NHS_ANTIBIOTICS),
        "dv": (x("NHS: diarrhoea and vomiting", "NHS: cirit-birit dan muntah"), t4.NHS_DV),
        "pox": (x("NHS: chickenpox", "NHS: cacar air"), t4.NHS_CHICKENPOX),
    }
    rows = [
        ("🦟", "no", x("'The fever's gone, so the dengue is over'", "'Demam dah kebah, maknanya denggi dah sembuh'"),
         x("The serious stage of dengue often comes just as the fever goes away. Keep watching closely for the warning signs: vomiting that won't stop, tummy pain, bleeding from the nose or gums, blood in vomit or poo, extreme tiredness or restlessness, fast breathing, or pale, cold skin. Go to a klinik or hospital straight away if you see any.",
           "Peringkat serius denggi selalunya berlaku ketika demam mula kebah. Terus perhatikan tanda amaran: muntah berterusan, sakit perut, berdarah dari hidung atau gusi, darah dalam muntah atau najis, terlalu letih atau gelisah, bernafas laju, atau kulit pucat dan sejuk. Pergi ke klinik atau hospital segera jika ada mana-mana tanda ini."),
         ["who", "kkmd"]),
        ("💊", "no", x("'Any fever medicine will do for dengue'", "'Apa-apa ubat demam pun boleh untuk denggi'"),
         x("Use paracetamol only, as your doctor advises. Ibuprofen, aspirin and other anti-inflammatory painkillers can raise the risk of bleeding in dengue. There's no specific medicine that cures dengue - rest, plenty of fluids and close watching are what help.",
           "Guna parasetamol sahaja, seperti yang dinasihatkan doktor. Ibuprofen, aspirin dan ubat tahan sakit anti-radang yang lain boleh meningkatkan risiko pendarahan dalam denggi. Tiada ubat khusus yang menyembuhkan denggi - rehat, banyakkan minum dan pemantauan rapi yang membantu."),
         ["who", "kkmd"]),
        ("🔁", "no", x("'You can only get dengue once'", "'Denggi hanya kena sekali seumur hidup'"),
         x("Your child can get dengue more than once - and a second infection carries a greater risk of severe dengue. So keep protecting them from mosquito bites even if they've had it before, and empty any standing water where Aedes mosquitoes breed.",
           "Anak boleh dijangkiti denggi lebih daripada sekali - dan jangkitan kali kedua membawa risiko denggi teruk yang lebih tinggi. Jadi teruskan melindunginya daripada gigitan nyamuk walaupun dia pernah dijangkiti, dan buang air bertakung tempat nyamuk Aedes membiak."),
         ["who"]),
        ("🧴", "no", x("'Hand sanitiser is enough to stop HFMD spreading'", "'Cecair pembasmi kuman tangan sudah cukup untuk elak HFMD'"),
         x("JKN Sarawak (KKM) says hand sanitisers with 75% alcohol don't kill EV71, the HFMD virus that can cause serious illness. Wash hands with soap and clean water - especially after nappy changes, the toilet and touching blisters - and clean toys, floors and toilets with a chlorine (bleach) solution or soap and water.",
           "JKN Sarawak (KKM) menyatakan cecair pembasmi kuman tangan yang mengandungi 75% alkohol tidak membunuh EV71, iaitu virus HFMD yang boleh menyebabkan penyakit serius. Cuci tangan dengan sabun dan air bersih - terutamanya selepas menukar lampin, ke tandas dan menyentuh lepuh - dan bersihkan mainan, lantai dan tandas dengan larutan klorin atau sabun dan air."),
         ["hfmd"]),
        ("✋", "no", x("'Once you've had HFMD, you can't catch it again'", "'Sekali kena HFMD, takkan kena lagi'"),
         x("Your child can catch HFMD again, because it's caused by several different viruses. There's no vaccine or medicine to prevent it, so hand washing and not sharing cups, spoons or towels still matter.",
           "Anak boleh dijangkiti HFMD sekali lagi kerana ia disebabkan oleh beberapa jenis virus yang berbeza. Tiada vaksin atau ubat untuk mencegahnya, jadi mencuci tangan dan tidak berkongsi cawan, sudu atau tuala tetap penting."),
         ["hfmd"]),
        ("💉", "no", x("'Antibiotics will cure HFMD'", "'Antibiotik boleh sembuhkan HFMD'"),
         x("No medicine kills the HFMD virus, and antibiotics don't work on viruses. Treatment is only for the fever and the sore mouth, as your doctor advises. What matters most is keeping your child drinking - offer their favourite foods and drinks. It usually heals by itself in 7 to 10 days.",
           "Tiada ubat yang membunuh virus HFMD, dan antibiotik tidak berkesan terhadap virus. Rawatan hanya untuk demam dan sakit mulut, seperti yang dinasihatkan doktor. Yang paling penting ialah memastikan anak terus minum - beri makanan dan minuman kegemarannya. Ia biasanya sembuh sendiri dalam 7 hingga 10 hari."),
         ["hfmd", "abx"]),
        ("🚫", "no", x("'Give medicine to stop the diarrhoea'", "'Beri ubat untuk hentikan cirit-birit'"),
         x("Don't give children under 12 medicine to stop diarrhoea. It usually stops by itself within 5 to 7 days. What matters is fluids: keep breastfeeding or bottle feeding, and use oral rehydration salts (ORS) from a pharmacy or klinik, mixed exactly as the packet says.",
           "Jangan beri kanak-kanak bawah 12 tahun ubat untuk menghentikan cirit-birit. Ia biasanya berhenti sendiri dalam 5 hingga 7 hari. Yang penting ialah cecair: teruskan menyusu badan atau botol, dan guna garam rehidrasi oral (ORS) dari farmasi atau klinik, dibancuh tepat seperti arahan pada paket."),
         ["dv"]),
        ("🍚", "no", x("'Don't let a child with diarrhoea eat - rest the tummy'", "'Jangan bagi makan bila cirit-birit - rehatkan perut'"),
         x("Let your child eat when they feel able to - it may help to avoid fatty or spicy food for now. Babies should carry on with breast or bottle feeds. Avoid fruit juice and fizzy drinks, which can make diarrhoea worse.",
           "Biarkan anak makan apabila dia rasa mampu - mungkin lebih baik elakkan makanan berlemak atau pedas buat sementara. Bayi perlu terus menyusu badan atau botol. Elakkan jus buah dan minuman bergas kerana ia boleh memburukkan cirit-birit."),
         ["dv"]),
        ("🛁", "no", x("'No bathing when you have chickenpox (cacar air)'", "'Jangan mandi bila kena cacar air'"),
         x("A bath in cool water can ease the itch - pat the skin dry, don't rub. Cut your child's nails and put socks on their hands at night, because scratching can leave scars. Don't give ibuprofen unless a doctor tells you to - it may cause serious skin infections. Keep them home until every spot has scabbed over, usually about 5 days, and away from newborns and anyone pregnant.",
           "Mandi dengan air sejuk boleh melegakan gatal - tepuk kulit hingga kering, jangan gosok. Potong kuku anak dan sarungkan stoking di tangannya pada waktu malam, kerana menggaru boleh meninggalkan parut. Jangan beri ibuprofen kecuali disuruh doktor - ia boleh menyebabkan jangkitan kulit yang serius. Biarkan anak di rumah sehingga semua bintik sudah berkeruping, biasanya lebih kurang 5 hari, dan jauhkan dia daripada bayi baru lahir dan ibu hamil."),
         ["pox"]),
        ("✅", "yes", x("What does help", "Yang benar-benar membantu"),
         x("In every illness, fluids come first - watch for dry nappies, dark pee and crying without tears. Wash hands with soap and water, don't share cups or spoons, and keep your child home from taska while they're unwell. Give only the medicine your doctor or pharmacist advises, and check the danger signs at the top of this page.",
           "Dalam setiap penyakit, cecair paling utama - perhatikan lampin kering, air kencing pekat dan menangis tanpa air mata. Cuci tangan dengan sabun dan air, jangan berkongsi cawan atau sudu, dan jangan hantar anak ke taska ketika dia tidak sihat. Beri ubat yang dinasihatkan oleh doktor atau ahli farmasi sahaja, dan semak tanda bahaya di bahagian atas halaman ini."),
         ["hfmd", "dv"]),
    ]
    return f"""<section class="card"><h2>🧐 {x("Illness beliefs: what doctors say", "Kepercayaan tentang penyakit: apa kata doktor")}</h2>
<p>{x("When a child is sick, everyone has advice. Here's what doctors say about the common beliefs, and why. Tap a source to read it yourself.", "Apabila anak sakit, semua orang ada nasihat. Ini kata doktor tentang kepercayaan yang biasa didengar, dan sebabnya. Tekan pada sumber untuk membacanya sendiri.")}</p>
<ul class="petua">{petua_items(x, S, rows)}</ul>
<p class="petua-go"><strong>{x("Not sure? Ask your klinik or pharmacist before trying a remedy.", "Tidak pasti? Tanya klinik atau ahli farmasi sebelum mencuba sesuatu petua.")}</strong></p>
<p class="tool-links"><a class="btn ghost" href="baby-health.html#myths">🩺 {x("Fever, cough syrup & more: baby health beliefs", "Demam, ubat batuk & lain-lain: kepercayaan kesihatan bayi")} →</a></p></section>"""


def safety_myths(x):
    """Child safety > 'Myths & facts' tab (3 Dec 2026, owner: 'do the same myths card for safety. do all').
    Sources + quotes in content/topics4.py above NHS_BURNS."""
    S = {
        "pbbcar": (x("Pregnancy, Birth and Baby (Australian govt): car safety", "Pregnancy, Birth and Baby (kerajaan Australia): keselamatan dalam kereta"), t4.PBB_CAR),
        "bhcar": (x("Better Health Channel (Victorian govt): children in cars", "Better Health Channel (kerajaan Victoria): kanak-kanak dalam kereta"), t4.BH_CAR),
        "sids": (x("NHS: SIDS", "NHS: SIDS (sindrom kematian mengejut bayi)"), t4.SIDS),
        "safe": (x("NHS: baby and toddler safety", "NHS: keselamatan bayi dan kanak-kanak kecil"), t4.NHS_SAFETY),
        "burn": (x("NHS: burns and scalds", "NHS: melecur"), t4.NHS_BURNS),
        "nose": (x("NHS: nosebleeds", "NHS: hidung berdarah"), t4.NHS_NOSEBLEED),
        "poison": (x("NHS: poisoning", "NHS: keracunan"), t4.NHS_POISONING),
        "choke": (x("NHS: choking", "NHS: tercekik"), t4.NHS_CHOKING),
        "head": (x("NHS: head injury", "NHS: kecederaan kepala"), t4.NHS_HEAD_INJURY),
        "jpj": ("JPJ", t4.JPJ_CRS),
    }
    rows = [
        ("🚗", "no", x("'It's just a quick errand - baby will be fine waiting in the car'", "'Sekejap je - anak boleh tunggu dalam kereta'"),
         x("Never leave your baby or child alone in a car, even for a few minutes. The temperature inside a car can climb to dangerous levels within minutes, even on a cool day, putting a child at risk of heatstroke, dehydration and organ damage. Take your child with you, every time.",
           "Jangan sekali-kali tinggalkan bayi atau anak seorang diri dalam kereta, walaupun beberapa minit. Suhu di dalam kereta boleh naik ke tahap berbahaya dalam masa beberapa minit sahaja, walaupun cuaca tidak panas, dan anak berisiko mengalami strok haba, dehidrasi dan kerosakan organ. Bawa anak bersama anda, setiap kali."),
         ["pbbcar", "bhcar"]),
        ("💺", "no", x("'Let baby sleep on in the car seat once you're home'", "'Biarkan bayi terus tidur dalam kerusi kereta bila sampai di rumah'"),
         x("It's fine for your baby to fall asleep in the car seat while you're driving, but take them out as soon as you arrive and lay them on their back in their own cot. And always put a car seat or bouncer on the floor, never on a table or counter - a wriggling baby can tip it over the edge.",
           "Tidak mengapa jika bayi tertidur dalam kerusi kereta semasa dalam perjalanan, tetapi keluarkan dia sebaik sahaja sampai dan baringkan dia telentang di katilnya sendiri. Letak kerusi kereta atau kerusi buai (bouncer) di atas lantai sahaja, bukan di atas meja atau kabinet - bayi yang menggeliat boleh menyebabkannya terjatuh dari tepi."),
         ["sids", "safe"]),
        ("🛁", "no", x("'A bath seat, or an older brother or sister, can keep an eye on baby in the bath'", "'Kerusi mandi, atau abang dan kakak, boleh tengokkan bayi dalam tab mandi'"),
         x("A bath seat isn't a safety device. Babies can drown in just 5 cm of water, and drowning is often silent - you may not hear any splashing or struggle. Stay with your baby the whole time, even if an older brother or sister is in the bath too, and empty the bath straight after.",
           "Kerusi mandi bukan alat keselamatan. Bayi boleh lemas dalam air sedalam 5 cm sahaja, dan lemas selalunya berlaku tanpa bunyi - anda mungkin tidak dengar sebarang kocakan atau rontaan. Sentiasa bersama bayi sepanjang masa, walaupun abang atau kakaknya turut berada dalam tab mandi, dan kosongkan tab mandi sebaik sahaja selesai."),
         ["safe"]),
        ("🔥", "no", x("'Put oil or butter on a burn'", "'Sapu minyak atau mentega pada kulit yang melecur'"),
         x("Don't put any creams, oils or butter on a burn or scald. Hold it under cool running water for 20 minutes, as soon as you can. Take off clothing or jewellery near the burn, but not anything stuck to the skin, then lay cling film over it loosely - don't wrap it round. Go to hospital or call 999 if the burn is large or deep, on the face, private parts or bottom, or caused by a chemical or electricity.",
           "Jangan sapu sebarang krim, minyak atau mentega pada kulit yang melecur atau terkena air panas. Letakkan bahagian itu di bawah air paip sejuk yang mengalir selama 20 minit, secepat mungkin. Tanggalkan pakaian atau barang kemas berhampiran, tetapi bukan yang melekat pada kulit, kemudian tutup dengan plastik pembalut makanan secara longgar - jangan dililit. Pergi ke hospital atau hubungi 999 jika lecur itu besar atau dalam, di muka, kemaluan atau punggung, atau disebabkan bahan kimia atau elektrik."),
         ["burn"]),
        ("👃", "no", x("'Tilt the head back to stop a nosebleed'", "'Dongakkan kepala untuk hentikan hidung berdarah'"),
         x("Sit your child down and have them lean forward, with their head tilted forward and mouth open. Pinch the nose just above the nostrils for 10 to 15 minutes. See a doctor if the bleeding goes on longer than that.",
           "Dudukkan anak dan suruh dia condong ke hadapan, dengan kepala ditundukkan dan mulut terbuka. Picit hidungnya betul-betul di atas lubang hidung selama 10 hingga 15 minit. Jumpa doktor jika darah masih keluar selepas tempoh itu."),
         ["nose"]),
        ("🧪", "no", x("'Make them vomit, or give milk, after swallowing something harmful'", "'Paksa muntah, atau beri susu, bila anak tertelan bahan berbahaya'"),
         x("Don't try to make your child sick - they could choke and stop breathing - and don't give them anything to eat or drink. Go to hospital or call 999 straight away, even if you're not sure it's harmful. Take the packet, bottle or medicine with you so the doctors can see what it was.",
           "Jangan cuba memaksa anak muntah - dia boleh tercekik dan berhenti bernafas - dan jangan beri dia apa-apa untuk dimakan atau diminum. Pergi ke hospital atau hubungi 999 segera, walaupun anda tidak pasti bahan itu berbahaya. Bawa bungkusan, botol atau ubat itu bersama supaya doktor dapat melihat apa yang tertelan."),
         ["poison"]),
        ("🔋", "no", x("'A swallowed button battery or magnet will just come out in the poo'", "'Bateri butang atau magnet yang tertelan akan keluar sendiri bersama najis'"),
         x("A swallowed button battery can cause severe burns inside the body, and small magnets can stick together inside a child's intestines. If you think your child has swallowed one, go to hospital straight away. Keep button batteries and magnetic toys with small pieces well away from small children.",
           "Bateri butang yang tertelan boleh menyebabkan lecur teruk di dalam badan, dan magnet kecil boleh melekat antara satu sama lain di dalam usus anak. Jika anda rasa anak tertelan salah satunya, pergi ke hospital segera. Jauhkan bateri butang dan mainan magnet yang ada bahagian kecil daripada kanak-kanak."),
         ["safe", "poison"]),
        ("🤞", "no", x("'Hook a finger into baby's mouth to pull out what they're choking on'", "'Korek mulut bayi dengan jari untuk keluarkan benda yang menyebabkan tercekik'"),
         x("Only take the object out if you can see it. Don't poke blindly, or again and again, with your fingers - you could push it further in and make it harder to get out. Use back blows and chest thrusts instead (see the Choking tab), and call 999 if it doesn't come out.",
           "Keluarkan benda itu hanya jika anda dapat melihatnya. Jangan korek secara membuta tuli atau berulang kali dengan jari - anda mungkin menolaknya lebih ke dalam dan menyukarkannya untuk dikeluarkan. Sebaliknya, beri tepukan belakang dan tekanan dada (lihat tab Tercekik), dan hubungi 999 jika benda itu tidak keluar."),
         ["choke"]),
        ("🤕", "no", x("'Don't let a child sleep after a bump on the head'", "'Jangan biar anak tidur selepas kepalanya terhantuk'"),
         x("Your child doesn't need to stay awake if they're tired - but an adult should stay with them for at least the first 24 hours. Call 999 if they can't stay awake or keep their eyes open, have a fit, fell from higher than 1 metre or 5 stairs, or have clear fluid coming from the ears or nose - or if a baby under 1 has a bruise, swelling or large cut on the head. See a doctor quickly if they're being sick or seem dizzy.",
           "Anak tidak perlu dipaksa berjaga jika dia letih - tetapi orang dewasa perlu sentiasa bersamanya sekurang-kurangnya 24 jam pertama. Hubungi 999 jika dia tidak dapat berjaga atau membuka mata, sawan, jatuh dari tempat lebih tinggi daripada 1 meter atau 5 anak tangga, atau ada cecair jernih keluar dari telinga atau hidung - atau jika bayi bawah 1 tahun ada lebam, bengkak atau luka besar di kepala. Segera jumpa doktor jika dia muntah atau kelihatan pening."),
         ["head"]),
        ("✅", "yes", x("What does help", "Yang benar-benar membantu"),
         x("Lock all medicines away, or keep them high up out of reach and sight - medicines are the most common cause of poisoning in children under 5. Keep cleaning products high up too, tie blind and curtain cords up out of reach, and use the car seat on every trip, however short.",
           "Simpan semua ubat di tempat berkunci, atau di tempat tinggi yang tidak dapat dicapai dan dilihat anak - ubat ialah punca keracunan paling biasa dalam kalangan kanak-kanak bawah 5 tahun. Simpan bahan pencuci di tempat tinggi juga, ikat tali bidai dan langsir jauh dari capaian, dan guna kerusi keselamatan kereta dalam setiap perjalanan, walaupun dekat."),
         ["safe", "jpj"]),
    ]
    return f"""<section class="card"><h2>🧐 {x("Safety beliefs: what doctors say", "Kepercayaan tentang keselamatan: apa kata doktor")}</h2>
<p>{x("Some old habits can put a child in danger. Here's what doctors and safety experts say about the common ones, and why. Tap a source to read it yourself.", "Sesetengah kebiasaan lama boleh membahayakan anak. Ini kata doktor dan pakar keselamatan tentang yang biasa didengar, dan sebabnya. Tekan pada sumber untuk membacanya sendiri.")}</p>
<ul class="petua">{petua_items(x, S, rows)}</ul>
<p class="petua-go"><strong>{x("In an emergency, call 999 first.", "Dalam kecemasan, hubungi 999 dahulu.")}</strong></p>
<p class="tool-links"><a class="btn ghost" href="#choke">🆘 {x("Choking first aid", "Pertolongan cemas tercekik")} →</a> <a class="btn ghost" href="baby-health.html#myths">🩺 {x("Fever fits, baby walkers & more", "Sawan demam, baby walker & lain-lain")} →</a></p></section>"""


def vaccine_myths(x):
    """Vaccines > 'Myths & facts' card (3 Dec 2026, owner: 'do the same myths card for safety. do all').
    Sources + quotes in content/topics4.py above NHS_WHY_VAX."""
    S = {
        "why": (x("NHS: why vaccination is safe and important", "NHS: kenapa vaksinasi selamat dan penting"), t4.NHS_WHY_VAX),
        "hd": (x("healthdirect (Australian govt): vaccines for your child", "healthdirect (kerajaan Australia): vaksin untuk anak"), t4.HD_VAX),
        "fever": (x("NHS: fever in children", "NHS: demam kanak-kanak"), t4.NHS_FEVER),
        "mufti": (x("Federal Territory Mufti's Office: vaccines in Islam (2015)", "Jabatan Mufti Wilayah Persekutuan: hukum vaksin (2015)"), x(t4.MUFTI_VAX_EN, t4.MUFTI_VAX_MS)),
    }
    rows = [
        ("🧩", "no", x("'Vaccines cause autism'", "'Vaksin menyebabkan autisme'"),
         x("Studies have found no evidence of a link between the MMR (measles, mumps and rubella) vaccine and autism. Vaccines help protect your baby from many serious and potentially deadly diseases.",
           "Kajian tidak menemui sebarang bukti kaitan antara vaksin MMR (campak, beguk dan rubela) dengan autisme. Vaksin membantu melindungi bayi daripada banyak penyakit serius yang boleh membawa maut."),
         ["why"]),
        ("🛡️", "no", x("'Too many vaccines at once will overload baby's immune system'", "'Terlalu banyak vaksin sekali gus akan membebankan sistem imun bayi'"),
         x("Vaccines don't overload or weaken the immune system. It's safe for a baby to have several vaccines at one visit, and to have more than one vaccine in a single injection - which also means fewer jabs.",
           "Vaksin tidak membebankan atau melemahkan sistem imun. Bayi selamat menerima beberapa vaksin dalam satu lawatan, dan lebih daripada satu vaksin dalam satu suntikan - jadi kurang cucukan."),
         ["why", "hd"]),
        ("🦠", "no", x("'Catching the disease gives better protection than a vaccine'", "'Kena penyakit itu sendiri beri perlindungan lebih baik daripada vaksin'"),
         x("A vaccine teaches the immune system to make antibodies against a disease. It's much safer for the body to learn this from a vaccine than by catching the disease, which can be serious or even deadly.",
           "Vaksin mengajar sistem imun menghasilkan antibodi untuk melawan sesuatu penyakit. Jauh lebih selamat badan belajar melalui vaksin berbanding dijangkiti penyakit itu sendiri, yang boleh menjadi serius malah membawa maut."),
         ["why"]),
        ("📉", "no", x("'These diseases are gone - there's no need to vaccinate any more'", "'Penyakit-penyakit ini dah tiada - tak perlu vaksin lagi'"),
         x("Diseases like measles and diphtheria have become rare since vaccines were introduced. If people stop having vaccines, these diseases can quickly spread again - measles and mumps are coming back in England. Vaccinating your baby also helps protect babies too young for their vaccines and children too ill to have them.",
           "Penyakit seperti campak dan difteria menjadi jarang sejak vaksin diperkenalkan. Jika orang berhenti mengambil vaksin, penyakit ini boleh merebak semula dengan cepat - campak dan beguk mula muncul semula di England. Memberi vaksin kepada bayi anda juga membantu melindungi bayi yang terlalu kecil untuk divaksin dan kanak-kanak yang terlalu sakit untuk menerimanya."),
         ["why"]),
        ("⚠️", "no", x("'The side effects are worse than the disease'", "'Kesan sampingan vaksin lebih teruk daripada penyakit itu'"),
         x("Side effects are usually mild and short-lived - most often a little fever or a sore spot where the jab went in. Vaccines go through strict safety testing, and in Malaysia KKM and the National Pharmaceutical Regulatory Agency (NPRA) keep watching for side effects in every health facility.",
           "Kesan sampingan biasanya ringan dan sekejap sahaja - selalunya demam sedikit atau sakit di tempat suntikan. Vaksin melalui ujian keselamatan yang ketat, dan di Malaysia, KKM serta Bahagian Regulatori Farmasi Negara (NPRA) sentiasa memantau kesan sampingan di semua fasiliti kesihatan."),
         ["mufti", "why", "hd"]),
        ("🕌", "info", x("'The vaccines in KKM's programme aren't halal'", "'Vaksin dalam program KKM tidak halal'"),
         x("The Federal Territory Mufti's Office says vaccines made from halal materials are permissible (harus) for preventing disease, and that vaccines are now a necessity for the public, not just a choice. It notes KKM and JAKIM's concern that rumours of haram ingredients put children at risk of dangerous infections. Have a question about a particular vaccine? Ask your klinik kesihatan.",
           "Jabatan Mufti Wilayah Persekutuan menyatakan vaksin yang dihasilkan daripada bahan halal adalah harus digunakan untuk mencegah penyakit, dan vaksin kini satu keperluan masyarakat, bukan sekadar pilihan. Ia turut menyebut kebimbangan KKM dan JAKIM bahawa khabar angin tentang bahan haram mendedahkan kanak-kanak kepada jangkitan berbahaya. Ada soalan tentang sesuatu vaksin? Tanya klinik kesihatan anda."),
         ["mufti"]),
        ("🤧", "no", x("'Wait until baby's runny nose is completely gone'", "'Tunggu sampai hingus bayi betul-betul hilang'"),
         x("A mild illness such as a runny nose usually does not require postponing vaccination. If your baby is feverish or quite unwell, contact the clinic for advice. A baby under 3 months with a temperature of 38°C or higher needs urgent assessment.",
           "Sakit ringan seperti hidung berair biasanya tidak memerlukan vaksin ditangguhkan. Jika bayi demam atau agak tidak sihat, hubungi klinik untuk nasihat. Bayi bawah 3 bulan dengan suhu 38°C atau lebih perlu diperiksa segera."),
         ["hd"]),
        ("💊", "no", x("'Give paracetamol before the jab, just in case'", "'Beri parasetamol sebelum suntikan, untuk berjaga-jaga'"),
         x("There's no need to give paracetamol before a vaccine 'just in case'. If your baby has pain where the jab went in, or a fever afterwards, ask your doctor about paracetamol - and don't give it under 2 months old unless a doctor tells you to.",
           "Tidak perlu beri parasetamol sebelum vaksin 'untuk berjaga-jaga'. Jika bayi sakit di tempat suntikan atau demam selepas itu, tanya doktor tentang parasetamol - dan jangan beri kepada bayi bawah 2 bulan kecuali disuruh doktor."),
         ["hd", "fever"]),
        ("✅", "yes", x("What does help", "Yang benar-benar membantu"),
         x("Follow the dates in your baby's health record book - the vaccines in KKM's programme are free at government clinics. Keep breastfeeding as usual - you can even breastfeed during the jab; ask your nurse how best to hold your baby.",
           "Ikut tarikh dalam buku rekod kesihatan bayi - vaksin dalam program KKM percuma di klinik kerajaan. Teruskan menyusu seperti biasa - anda juga boleh menyusukan bayi semasa suntikan; tanya jururawat cara terbaik memegang bayi."),
         ["mufti", "hd"]),
    ]
    return f"""<section class="card" id="myths"><h2>🧐 {x("Vaccine worries: what doctors say", "Kebimbangan tentang vaksin: apa kata doktor")}</h2>
<p>{x("You'll hear a lot about vaccines, online and from family. Here's what doctors say about the common worries, and why. Tap a source to read it yourself.", "Banyak cerita tentang vaksin, di internet dan daripada keluarga. Ini kata doktor tentang kebimbangan yang biasa didengar, dan sebabnya. Tekan pada sumber untuk membacanya sendiri.")}</p>
<ul class="petua">{petua_items(x, S, rows)}</ul>
<p class="petua-go"><strong>{x("Still worried? Talk to the nurse at your klinik kesihatan - that's what they're there for.", "Masih bimbang? Berbincang dengan jururawat di klinik kesihatan - mereka sedia membantu.")}</strong></p>
<p class="tool-links"><a class="btn ghost" href="baby-health.html#myths">🩺 {x("Fever, cough syrup & more", "Demam, ubat batuk & lain-lain")} →</a></p></section>"""


def birth_myths(x):
    """Signs of labour & birth > 'Myths & facts' tab (3 Dec 2026, owner: 'do the same myths card for safety. do all').
    Sources + quotes in content/topics4.py above NHS_INDUCE."""
    S = {
        "induce": (x("NHS: inducing labour", "NHS: induksi bersalin"), t4.NHS_INDUCE),
        "pain": (x("NHS: pain relief in labour", "NHS: melegakan sakit bersalin"), t4.NHS_PAIN_RELIEF),
        "epi": (x("NHS: epidural side effects", "NHS: kesan sampingan epidural"), t4.NHS_EPIDURAL_SE),
        "cs": (x("NHS: caesarean section", "NHS: pembedahan caesarean"), t4.NHS_CS),
        "signs": (x("NHS: signs that labour has begun", "NHS: tanda bersalin sudah bermula"), t4.NHS_LABOUR_SIGNS),
        "stages": (x("NHS: the stages of labour", "NHS: peringkat bersalin"), t4.NHS_LABOUR_STAGES),
    }
    rows = [
        ("🍍", "no", x("'Pineapple, spicy food or jamu will bring labour on'", "'Makan nanas, makanan pedas atau minum jamu boleh cepatkan bersalin'"),
         x("There's no proven way to start labour yourself at home. Certain foods and drinks, hot baths, sex and herbal remedies are all said to work, but there's no evidence that they do. Nobody knows whether herbal remedies are safe, so they could harm you or your baby.",
           "Tiada cara yang terbukti untuk memulakan proses bersalin sendiri di rumah. Ada yang kata makanan atau minuman tertentu, mandi air panas, hubungan kelamin dan ubat herba boleh membantu, tetapi tiada bukti ia berkesan. Keselamatan ubat herba juga tidak diketahui, jadi ia boleh membahayakan anda atau bayi."),
         ["induce"]),
        ("📅", "care", x("'Baby will come when it's ready - there's no need to be induced'", "'Bayi akan keluar bila sampai masanya - tak perlu dipercepatkan'"),
         x("Going well past your due date carries risks. In the UK, induction is offered if labour hasn't started by 41 weeks, because the risk of stillbirth or problems for the baby goes up - and a membrane sweep may be offered from 39 weeks to help labour start. Ask your doctor what your hospital advises, and go in straight away if your baby is moving less.",
           "Kandungan yang terlalu lewat daripada tarikh jangkaan ada risikonya. Di UK, induksi ditawarkan jika proses bersalin belum bermula pada 41 minggu, kerana risiko bayi meninggal dalam kandungan atau mengalami masalah meningkat - dan 'sapuan membran' mungkin ditawarkan mulai 39 minggu untuk membantu bersalin bermula. Tanya doktor apa nasihat hospital anda, dan pergi segera jika bayi kurang bergerak."),
         ["induce"]),
        ("💧", "info", x("'You're not in labour until your waters break'", "'Belum bersalin selagi air ketuban belum pecah'"),
         x("Your waters are likely to break during labour, but they can also break before it starts - and labour can begin with contractions or a show instead. Whenever your waters break, use a pad (not a tampon) and call your hospital.",
           "Air ketuban biasanya pecah semasa proses bersalin, tetapi ia juga boleh pecah sebelum bersalin bermula - dan bersalin boleh bermula dengan kontraksi atau keluar lendir (show) dahulu. Bila-bila masa air ketuban pecah, pakai tuala wanita (bukan tampon) dan hubungi hospital."),
         ["signs"]),
        ("🛏️", "no", x("'Lie still in bed, and don't eat, once labour starts'", "'Bila mula sakit bersalin, kena baring diam-diam dan jangan makan'"),
         x("In early labour, it's a good idea to eat and drink something - you'll need the energy later. Staying upright and gently active helps your baby move down into your pelvis and helps your cervix open. Later on, you can walk around or labour in whatever position feels comfortable. Once you're on the labour ward, ask what you can eat and drink.",
           "Pada peringkat awal bersalin, elok makan dan minum sesuatu - anda perlukan tenaga nanti. Kekal tegak dan bergerak perlahan-lahan membantu bayi turun ke dalam pelvis dan membantu pintu rahim terbuka. Kemudian, anda boleh berjalan atau mengambil apa-apa posisi yang selesa. Apabila sudah berada di wad bersalin, tanya apa yang boleh dimakan dan diminum."),
         ["stages"]),
        ("💉", "no", x("'An epidural gives you back pain for life'", "'Epidural menyebabkan sakit belakang seumur hidup'"),
         x("Your back may be a bit sore for a day or two, but epidurals don't cause long-term backache. An epidural can make the pushing stage longer, so forceps or a vacuum (ventouse) are more likely to be needed - waiting a little longer before you start pushing lowers that chance. Talk through the side effects with the anaesthetist before you decide.",
           "Belakang mungkin sedikit sakit selama sehari dua, tetapi epidural tidak menyebabkan sakit belakang jangka panjang. Epidural boleh memanjangkan peringkat meneran, jadi forseps atau vakum (ventouse) lebih mungkin diperlukan - menunggu sedikit lebih lama sebelum mula meneran mengurangkan kemungkinan itu. Bincang kesan sampingannya dengan doktor bius sebelum membuat keputusan."),
         ["pain", "epi"]),
        ("👶", "info", x("'Any pain relief in labour will harm the baby'", "'Apa-apa ubat tahan sakit semasa bersalin akan membahayakan bayi'"),
         x("Each option is different. An epidural numbs the nerves that carry the pain and shouldn't make you sleepy. Gas and air takes the edge off the pain and you control it yourself. Pethidine given too close to the birth can affect the baby's breathing - if that happens, a medicine is given to reverse it. Ask at your antenatal visits which options your hospital offers.",
           "Setiap pilihan berbeza. Epidural mengebaskan saraf yang membawa rasa sakit dan tidak sepatutnya membuat anda mengantuk. Gas (Entonox) mengurangkan rasa sakit dan anda sendiri yang mengawalnya. Pethidine yang diberi terlalu hampir dengan waktu bersalin boleh menjejaskan pernafasan bayi - jika ini berlaku, ubat akan diberi untuk membalikkan kesannya. Tanya semasa lawatan antenatal pilihan apa yang ada di hospital anda."),
         ["pain"]),
        ("✂️", "no", x("'Once a caesarean, always a caesarean'", "'Sekali bersalin secara caesarean, selamanya kena caesarean'"),
         x("Having one caesarean doesn't mean your next baby has to be born the same way. Most women who've had a caesarean can safely have a vaginal birth next time (called VBAC), with some extra monitoring in labour. Some are advised to have another caesarean - your doctor will talk the options through with you.",
           "Pernah bersalin secara caesarean tidak bermakna anak seterusnya mesti dilahirkan dengan cara yang sama. Kebanyakan wanita yang pernah menjalani caesarean boleh bersalin secara normal dengan selamat pada kali berikutnya (dipanggil VBAC), dengan pemantauan tambahan semasa bersalin. Sesetengahnya dinasihatkan menjalani caesarean sekali lagi - doktor akan menerangkan pilihan yang ada."),
         ["cs"]),
        ("✅", "yes", x("What does help", "Yang benar-benar membantu"),
         x("In early labour, breathing exercises, massage and a warm bath or shower may ease the pain. Keep gently active, eat and drink a little, and call your hospital when contractions are regular - or any time you're worried.",
           "Pada peringkat awal bersalin, senaman pernafasan, urutan dan mandi air suam boleh membantu melegakan sakit. Teruskan bergerak perlahan-lahan, makan dan minum sedikit, dan hubungi hospital apabila kontraksi sudah tetap - atau bila-bila masa anda bimbang."),
         ["stages", "signs"]),
    ]
    return f"""<section class="card"><h2>🧐 {x("Birth beliefs: what doctors say", "Kepercayaan tentang bersalin: apa kata doktor")}</h2>
<p>{x("Everyone has a story about giving birth. Here's what doctors say about the common beliefs, and why. Tap a source to read it yourself.", "Semua orang ada cerita tentang bersalin. Ini kata doktor tentang kepercayaan yang biasa didengar, dan sebabnya. Tekan pada sumber untuk membacanya sendiri.")}</p>
<ul class="petua">{petua_items(x, S, rows)}</ul>
<p class="petua-go"><strong>{x("Not sure? Ask at your antenatal visits - before labour starts is the best time to talk about your options.", "Tidak pasti? Tanya semasa lawatan antenatal - sebelum bersalin ialah masa terbaik untuk berbincang tentang pilihan anda.")}</strong></p>
<p class="tool-links"><a class="btn ghost" href="healthy-pregnancy.html#myths">🤰 {x("Pregnancy beliefs", "Kepercayaan semasa hamil")} →</a> <a class="btn ghost" href="pantang.html#myths">🌿 {x("Pantang beliefs", "Kepercayaan semasa pantang")} →</a></p></section>"""


def recovery_myths(x):
    """Recovering after birth > 'Myths & facts' tab (3 Dec 2026, owner: 'do the same myths card for safety. do all').
    Sources + quotes in content/topics4.py above NHS_BODY_AFTER. Pantang beliefs (water, food, bathing, bengkung) live on
    pantang.html#myths - not repeated here."""
    S = {
        "body": (x("NHS: your body after the birth", "NHS: badan anda selepas bersalin"), t4.NHS_BODY_AFTER),
        "post": (x("NHS: your post-pregnancy body", "NHS: badan anda selepas hamil"), t4.NHS_POST_BODY),
        "csrec": (x("NHS: recovering from a caesarean", "NHS: pemulihan selepas caesarean"), t4.NHS_CS_RECOVERY),
        "mygov": (x("MyGOV: mother's health after birth", "MyGOV: kesihatan ibu selepas bersalin"), t2.MYGOV_POSTNATAL),
        "pcm": (x("KKM Perinatal Care Manual", "Manual Penjagaan Perinatal KKM"), t2.PCM),
    }
    rows = [
        ("🤱", "no", x("'You can't get pregnant while you're breastfeeding, or before your first period'", "'Tak boleh hamil semasa menyusu, atau sebelum datang haid pertama'"),
         x("You can get pregnant again as soon as 3 weeks after the birth, even if you're breastfeeding and your periods haven't come back. Start using contraception within 21 days of the birth - your klinik or LPPKN can help you choose a method.",
           "Anda boleh hamil semula seawal 3 minggu selepas bersalin, walaupun sedang menyusu dan haid belum datang semula. Mula guna kaedah perancang keluarga dalam masa 21 hari selepas bersalin - klinik kesihatan atau LPPKN boleh membantu anda memilih kaedah."),
         ["body"]),
        ("🧵", "no", x("'Going to the toilet will burst your stitches'", "'Membuang air besar akan menyebabkan jahitan terbuka'"),
         x("It's very unlikely you'll break your stitches or open the cut or tear again. Holding a pad of clean tissue over the stitches when you poo may feel better - try not to strain. Eat plenty of fruit, vegetables and wholegrains and drink plenty of water to avoid constipation.",
           "Sangat tidak mungkin jahitan akan putus atau luka koyak terbuka semula. Menekap tisu bersih pada jahitan semasa membuang air besar mungkin lebih selesa - cuba jangan meneran. Makan banyak buah, sayur dan bijirin penuh serta minum banyak air untuk mengelakkan sembelit."),
         ["body"]),
        ("🩸", "info", x("'Heavier, redder bleeding while breastfeeding means something's wrong'", "'Darah nifas jadi lebih banyak dan merah semasa menyusu - mesti ada yang tak kena'"),
         x("This is normal. Breastfeeding makes your womb contract, so the bleeding can be redder and heavier during feeds, and you may feel cramps like period pains. Tell your nurse if you pass large clots - you may need treatment. Heavy bleeding, bleeding that keeps getting heavier, or a bad smell means hospital straight away (see the warning signs at the top of this page).",
           "Ini normal. Menyusu menyebabkan rahim mengecut, jadi darah nifas boleh menjadi lebih merah dan banyak semasa menyusu, dan anda mungkin rasa kejang seperti senggugut. Beritahu jururawat jika keluar darah beku yang besar - anda mungkin perlukan rawatan. Pendarahan banyak, pendarahan yang bertambah, atau bau busuk bermakna perlu ke hospital segera (lihat tanda bahaya di bahagian atas halaman ini)."),
         ["body", "pcm"]),
        ("💧", "no", x("'Leaking a little pee after birth is something you just have to live with'", "'Terkencing sedikit selepas bersalin memang kena terima seumur hidup'"),
         x("It's common to leak a bit of pee when you laugh, cough or move suddenly after having a baby - and pelvic floor exercises can help. Build up to 10 squeezes at least 3 times a day. If it's not getting better, tell the doctor at your postnatal check - you may be referred to a physiotherapist.",
           "Memang biasa terkencing sedikit apabila ketawa, batuk atau bergerak secara tiba-tiba selepas bersalin - dan senaman otot pelvis boleh membantu. Tingkatkan sehingga 10 kali kemut, sekurang-kurangnya 3 kali sehari. Jika tidak bertambah baik, beritahu doktor semasa pemeriksaan selepas bersalin - anda mungkin dirujuk kepada ahli fisioterapi."),
         ["body", "post"]),
        ("🏋️", "no", x("'Do sit-ups to get your tummy flat again quickly'", "'Buat sit-up supaya perut cepat kempis'"),
         x("During pregnancy, the two long muscles down the middle of your tummy often move apart. The gap usually closes by the time your baby is 8 weeks old. Avoid sit-ups, planks and high-impact exercise to start with - gentle pelvic floor and deep tummy exercises, and standing tall, help more. Avoid heavy lifting and straining on the toilet too.",
           "Semasa hamil, dua otot panjang di tengah perut selalunya terpisah. Jarak ini biasanya rapat semula apabila bayi berumur 8 minggu. Elakkan sit-up, plank dan senaman berimpak tinggi pada awalnya - senaman otot pelvis dan otot dalam perut secara perlahan, serta berdiri tegak, lebih membantu. Elakkan juga mengangkat barang berat dan meneran di tandas."),
         ["post"]),
        ("✂️", "no", x("'After a caesarean, stay in bed until you've healed'", "'Selepas caesarean, kena berbaring sahaja sampai sembuh'"),
         x("You'll be encouraged to get up and move around as soon as possible. Keep mobile with gentle activity, like a daily walk, to lower the risk of blood clots - but don't overdo it. You can hold and carry your baby, but wait on driving, exercise, sex and carrying anything heavier than your baby until you feel able - often around 6 weeks.",
           "Anda akan digalakkan bangun dan bergerak secepat mungkin. Kekal aktif dengan aktiviti ringan, seperti berjalan setiap hari, untuk mengurangkan risiko darah beku - tetapi jangan terlalu memaksa diri. Anda boleh mendukung dan mengangkat bayi, tetapi tunggu dahulu sebelum memandu, bersenam, bersama suami atau mengangkat barang yang lebih berat daripada bayi sehingga anda rasa mampu - selalunya sekitar 6 minggu."),
         ["csrec"]),
        ("✅", "yes", x("What does help", "Yang benar-benar membantu"),
         x("Do pelvic floor exercises every day, keep gently active, eat plenty of fruit, vegetables and wholegrains, and drink plenty of water. Go to your postnatal check-ups and tell the nurse or doctor about anything that worries you - even if it seems small.",
           "Buat senaman otot pelvis setiap hari, kekal aktif secara ringan, makan banyak buah, sayur dan bijirin penuh, dan minum banyak air. Hadir ke pemeriksaan selepas bersalin dan beritahu jururawat atau doktor apa sahaja yang membimbangkan anda - walaupun nampak kecil."),
         ["post", "body", "mygov"]),
    ]
    return f"""<section class="card"><h2>🧐 {x("Recovery beliefs: what doctors say", "Kepercayaan tentang pemulihan: apa kata doktor")}</h2>
<p>{x("Your body has done something huge. Here's what doctors say about the common beliefs on healing after birth, and why. Tap a source to read it yourself.", "Badan anda baru melalui sesuatu yang besar. Ini kata doktor tentang kepercayaan yang biasa didengar tentang pemulihan selepas bersalin, dan sebabnya. Tekan pada sumber untuk membacanya sendiri.")}</p>
<ul class="petua">{petua_items(x, S, rows)}</ul>
<p class="petua-go"><strong>{x("Something doesn't feel right? Ask your klinik - don't wait for your next check-up.", "Ada yang tidak kena? Tanya klinik - jangan tunggu pemeriksaan seterusnya.")}</strong></p>
<p class="tool-links"><a class="btn ghost" href="pantang.html#myths">🌿 {x("Pantang beliefs: water, food, bathing", "Kepercayaan pantang: air, makanan, mandi")} →</a> <a class="btn ghost" href="breastmilk.html#myths">🤱 {x("Breastfeeding beliefs", "Kepercayaan tentang penyusuan")} →</a></p></section>"""


def feelings_myths(x):
    """Feelings (EPDS page) > 'Myths & facts' card (3 Dec 2026, owner: 'do the same myths card for safety. do all').
    The page has no tabs, so the card is a section with id="myths". Sources + quotes in content/topics4.py above NHS_PND."""
    S = {
        "pnd": (x("NHS: postnatal depression", "NHS: kemurungan selepas bersalin"), t4.NHS_PND),
        "psy": (x("NHS: postpartum psychosis", "NHS: psikosis selepas bersalin"), t4.NHS_PSYCHOSIS),
    }
    rows = [
        ("🌧️", "no", x("'It's just the baby blues - it'll pass on its own'", "'Itu cuma baby blues - nanti hilanglah sendiri'"),
         x("Feeling down, anxious or irritable for a few days after the birth is very common, and the baby blues usually go within 2 weeks. If the feelings carry on, get worse, or you're struggling to cope, get help - postnatal depression can start any time in pregnancy or up to a year after the birth, and it's more likely to get better with treatment.",
           "Rasa sedih, cemas atau mudah marah selama beberapa hari selepas bersalin memang sangat biasa, dan baby blues biasanya hilang dalam masa 2 minggu. Jika perasaan itu berterusan, bertambah teruk, atau anda rasa tidak mampu menghadapinya, dapatkan bantuan - kemurungan selepas bersalin boleh bermula bila-bila masa semasa hamil hingga setahun selepas bersalin, dan lebih mudah pulih dengan rawatan."),
         ["pnd"]),
        ("💔", "no", x("'Postnatal depression means you're weak, or a bad mother'", "'Kemurungan selepas bersalin tanda ibu itu lemah, atau ibu yang tidak baik'"),
         x("Postnatal depression is a common health condition, and it usually gets better with treatment. Stress, lack of sleep and the changes in your hormones may all play a part. Feeling guilty, worthless or like a bad parent is one of its symptoms - not the truth about you.",
           "Kemurungan selepas bersalin ialah masalah kesihatan yang biasa, dan biasanya pulih dengan rawatan. Tekanan, kurang tidur dan perubahan hormon mungkin semuanya menyumbang. Rasa bersalah, tidak berguna atau rasa diri ibu yang tidak baik ialah salah satu simptomnya - bukan diri anda yang sebenar."),
         ["pnd"]),
        ("👶", "no", x("'If I tell the klinik how I feel, they'll take my baby away'", "'Kalau saya beritahu klinik perasaan saya, anak saya akan diambil'"),
         x("Many mums worry about this, but the NHS says it's very rare. The people looking after you are there to support you in caring for your baby. Getting help early is the best thing you can do for both of you.",
           "Ramai ibu bimbang tentang perkara ini, tetapi NHS menyatakan ia sangat jarang berlaku. Petugas kesihatan yang menjaga anda ada untuk menyokong anda menjaga bayi. Mendapatkan bantuan awal ialah perkara terbaik untuk anda berdua."),
         ["pnd"]),
        ("💊", "no", x("'You can't take medicine for depression while breastfeeding'", "'Tak boleh makan ubat kemurungan semasa menyusu'"),
         x("Many antidepressants are safe to use while breastfeeding. Tell your doctor you're breastfeeding and they'll prescribe one that suits you. Talking therapies are another option.",
           "Banyak ubat antidepresan selamat digunakan semasa menyusu. Beritahu doktor bahawa anda menyusu dan doktor akan memberi ubat yang sesuai. Terapi bercakap (kaunseling) juga satu pilihan."),
         ["pnd"]),
        ("👨", "no", x("'Only mums get depressed after a baby'", "'Hanya ibu yang boleh murung selepas dapat anak'"),
         x("Fathers and partners can get depression after having a baby too - if your husband is struggling, he can get help from a doctor as well.",
           "Bapa dan pasangan juga boleh mengalami kemurungan selepas mendapat anak - jika suami sedang bergelut, dia juga boleh mendapatkan bantuan doktor."),
         ["pnd"]),
        ("🚨", "care", x("'Strange behaviour after the birth will settle with rest'", "'Kelakuan pelik selepas bersalin akan pulih sendiri dengan berehat'"),
         x("Hearing or seeing things that aren't there, strange fears or beliefs, feeling very confused, or a mood that's suddenly very high or swinging fast - usually in the first 2 weeks - can be postpartum psychosis. It's a serious illness and a medical emergency: go to hospital or call 999. With the right treatment, most mothers make a full recovery.",
           "Mendengar atau melihat sesuatu yang tiada, rasa takut atau kepercayaan yang pelik, sangat keliru, atau emosi yang tiba-tiba terlalu gembira atau berubah-ubah dengan cepat - biasanya dalam 2 minggu pertama - mungkin tanda psikosis selepas bersalin. Ia penyakit serius dan satu kecemasan perubatan: pergi ke hospital atau hubungi 999. Dengan rawatan yang betul, kebanyakan ibu pulih sepenuhnya."),
         ["psy"]),
        ("✅", "yes", x("What does help", "Yang benar-benar membantu"),
         x("Talk about your feelings to someone you trust or a health worker. Ask for help with practical things like cooking, chores and looking after the baby so you can rest and sleep. A short walk each day and small things you enjoy can help too.",
           "Ceritakan perasaan anda kepada orang yang anda percayai atau petugas kesihatan. Minta bantuan untuk perkara harian seperti memasak, kerja rumah dan menjaga bayi supaya anda dapat berehat dan tidur. Berjalan sebentar setiap hari dan melakukan perkara kecil yang anda suka juga membantu."),
         ["pnd"]),
    ]
    return f"""<section class="card" id="myths"><h2>🧐 {x("Beliefs about feelings after birth: what doctors say", "Kepercayaan tentang emosi selepas bersalin: apa kata doktor")}</h2>
<p>{x("Some beliefs stop mums getting help when they need it. Here's what doctors say, and why. Tap a source to read it yourself.", "Sesetengah kepercayaan menghalang ibu mendapatkan bantuan apabila perlu. Ini kata doktor, dan sebabnya. Tekan pada sumber untuk membacanya sendiri.")}</p>
<ul class="petua">{petua_items(x, S, rows)}</ul>
<p class="petua-go"><strong>{x("You don't have to cope alone. Talian HEAL 15555, your klinik kesihatan, or 999 in an emergency.", "Anda tidak perlu menghadapinya seorang diri. Talian HEAL 15555, klinik kesihatan, atau 999 jika kecemasan.")}</strong></p></section>"""


def fertility_myths(x):
    """Fertile days page > 'Myths & facts' card (3 Dec 2026, owner: 'do the same myths card for safety. do all').
    The page has no tabs, so the card is a section with id="myths". Sources + quotes in content/topics4.py above NHS_TTC."""
    S = {
        "ttc": (x("NHS: trying to get pregnant", "NHS: cuba untuk hamil"), t4.NHS_TTC),
        "cycle": (x("NHS: fertility in the menstrual cycle", "NHS: kesuburan dalam kitaran haid"), t4.NHS_FERTILE_CYCLE),
        "inf": (x("NHS: infertility", "NHS: masalah kesuburan"), t4.NHS_INFERTILITY),
        "causes": (x("NHS: causes of infertility", "NHS: punca masalah kesuburan"), t4.NHS_INF_CAUSES),
    }
    rows = [
        ("🎯", "no", x("'Only have sex on the day you ovulate'", "'Bersama hanya pada hari ovulasi'"),
         x("You're most likely to get pregnant around ovulation - usually about 14 days before your next period, depending on your cycle. But sperm can survive inside you for up to 7 days, so having sex every 2 to 3 days, as the NHS suggests, means you don't need to pinpoint the exact day.",
           "Peluang hamil paling tinggi sekitar waktu ovulasi - biasanya lebih kurang 14 hari sebelum haid seterusnya, bergantung pada kitaran anda. Tetapi sperma boleh hidup di dalam badan sehingga 7 hari, jadi bersama setiap 2 hingga 3 hari, seperti yang disarankan NHS, bermakna anda tidak perlu meneka hari yang tepat."),
         ["ttc", "cycle"]),
        ("⏳", "no", x("'If you're not pregnant after a few months, something is wrong'", "'Kalau tak hamil selepas beberapa bulan, mesti ada masalah'"),
         x("It can take a while. More than 8 in 10 couples, where the woman is under 40, get pregnant naturally within a year if they have sex every 2 or 3 days without contraception. See a doctor if it hasn't happened after a year - or sooner if you're 36 or older, or know of a possible fertility problem.",
           "Ia boleh mengambil masa. Lebih daripada 8 dalam 10 pasangan, yang isterinya berumur bawah 40 tahun, hamil secara semula jadi dalam masa setahun jika bersama setiap 2 atau 3 hari tanpa perancang. Jumpa doktor jika belum hamil selepas setahun - atau lebih awal jika anda berumur 36 tahun ke atas, atau tahu ada kemungkinan masalah kesuburan."),
         ["inf"]),
        ("👫", "no", x("'If a couple can't conceive, it's the wife's problem'", "'Kalau susah dapat anak, masalahnya pada isteri'"),
         x("Fertility problems can come from either partner. One common cause in men is poor-quality semen - too few sperm, or sperm that don't move or aren't shaped properly. That's why a doctor will usually test both of you.",
           "Masalah kesuburan boleh datang daripada suami atau isteri. Salah satu punca biasa pada lelaki ialah kualiti air mani yang rendah - sperma terlalu sedikit, atau sperma yang tidak bergerak dengan baik atau bentuknya tidak normal. Sebab itu doktor biasanya akan memeriksa kedua-dua suami dan isteri."),
         ["causes", "ttc"]),
        ("🌿", "care", x("'Jamu and herbal remedies are safe to take while trying for a baby'", "'Jamu dan ubat herba selamat diambil semasa merancang kehamilan'"),
         x("The NHS asks couples trying for a baby to talk to a doctor if either of them takes herbal remedies, as well as any prescribed or over-the-counter medicine. Don't stop a prescribed medicine on your own, though - talk to your doctor first about the safest option.",
           "NHS menasihatkan pasangan yang merancang kehamilan supaya berjumpa doktor jika salah seorang daripada mereka mengambil ubat herba, serta apa-apa ubat preskripsi atau ubat yang dibeli sendiri. Namun, jangan berhenti mengambil ubat yang diberi doktor tanpa berbincang dahulu tentang pilihan paling selamat."),
         ["ttc"]),
        ("🩲", "info", x("'Tight underwear makes men infertile'", "'Seluar dalam ketat menyebabkan lelaki mandul'"),
         x("A hotter scrotum is linked to lower-quality semen, but it's not certain that switching to loose-fitting underwear improves fertility. If you've been trying for a year, it's better for both of you to get checked.",
           "Suhu skrotum yang lebih panas dikaitkan dengan kualiti air mani yang lebih rendah, tetapi belum pasti sama ada menukar kepada seluar dalam longgar dapat meningkatkan kesuburan. Jika sudah mencuba selama setahun, lebih baik kedua-dua suami dan isteri diperiksa."),
         ["causes", "inf"]),
        ("✅", "yes", x("What does help", "Yang benar-benar membantu"),
         x("Take folic acid and vitamin D, stop smoking, avoid alcohol, eat a healthy diet and aim for a healthy weight - being very underweight or overweight can make it harder to get pregnant. Get your MMR (measles, mumps and rubella) vaccine first if you haven't had it, and get checked for infections passed on through sex if you think either of you might have one.",
           "Ambil asid folik dan vitamin D, berhenti merokok, elakkan alkohol, makan makanan yang sihat dan cuba capai berat badan yang sihat - berat badan terlalu rendah atau terlalu tinggi boleh menyukarkan kehamilan. Ambil vaksin MMR (campak, beguk dan rubela) dahulu jika belum pernah, dan buat ujian jangkitan kelamin jika anda rasa salah seorang daripada anda mungkin dijangkiti."),
         ["ttc"]),
    ]
    return f"""<section class="card" id="myths"><h2>🧐 {x("Fertility beliefs: what doctors say", "Kepercayaan tentang kesuburan: apa kata doktor")}</h2>
<p>{x("Trying for a baby comes with a lot of advice. Here's what doctors say about the common beliefs, and why. Tap a source to read it yourself.", "Bila merancang kehamilan, banyak nasihat yang diterima. Ini kata doktor tentang kepercayaan yang biasa didengar, dan sebabnya. Tekan pada sumber untuk membacanya sendiri.")}</p>
<ul class="petua">{petua_items(x, S, rows)}</ul>
<p class="petua-go"><strong>{x("Worried? See a doctor together - fertility checks are for both of you.", "Bimbang? Jumpa doktor bersama-sama - pemeriksaan kesuburan untuk suami dan isteri.")}</strong></p></section>"""


def growth_myths(x):
    """Baby's growth > 'Myths & facts' tab (3 Dec 2026, owner: 'do the same myths card for safety. do all').
    Sources + quotes in content/topics4.py above NHS_BABY_WEIGHT. Baby walkers are on baby-health.html#myths."""
    S = {
        "wt": (x("NHS: baby height and weight", "NHS: tinggi dan berat bayi"), t4.NHS_BABY_WEIGHT),
        "talk": (x("NHS: help your baby learn to talk", "NHS: bantu bayi belajar bercakap"), t4.NHS_TALK),
        "who": (x("WHO: activity, screens and sleep for under-5s", "WHO: aktiviti, skrin dan tidur kanak-kanak bawah 5 tahun"), t4.WHO_UNDER5),
    }
    rows = [
        ("⚖️", "no", x("'Baby lost weight after birth - there must be something wrong with the milk'", "'Berat bayi turun selepas lahir - mesti susu tak cukup'"),
         x("It's normal for babies to lose some weight in the first few days after birth. Your baby will be weighed in the first 2 weeks to check they're getting it back, and most babies are at or above their birth weight by 3 weeks. Your nurse will help you if your baby loses a lot of weight or hasn't got back to their birth weight by then.",
           "Memang normal berat bayi turun sedikit dalam beberapa hari pertama selepas lahir. Bayi akan ditimbang dalam 2 minggu pertama untuk memastikan beratnya naik semula, dan kebanyakan bayi kembali ke berat lahir atau lebih dalam masa 3 minggu. Jururawat akan membantu jika berat bayi turun dengan banyak atau belum kembali ke berat lahir pada masa itu."),
         ["wt"]),
        ("📊", "no", x("'Baby should be as big as other babies the same age'", "'Bayi kena sama besar dengan bayi lain yang sebaya'"),
         x("All babies are different - your baby's growth chart won't look the same as another baby's, not even a brother's or sister's. What matters is steady growth: going up or down by 1 line on the chart is common, but if your baby crosses 2 lines, talk to your klinik.",
           "Setiap bayi berbeza - carta tumbesaran bayi anda tidak akan sama dengan bayi lain, walaupun abang atau kakaknya sendiri. Yang penting ialah tumbesaran yang tetap: naik atau turun 1 garisan pada carta adalah biasa, tetapi jika bayi melintasi 2 garisan, berbincang dengan klinik."),
         ["wt"]),
        ("📺", "no", x("'Cartoons and videos help baby learn to talk'", "'Kartun dan video bantu bayi cepat bercakap'"),
         x("WHO says screen time isn't recommended for babies under 1, or for 1-year-olds, and no more than 1 hour a day at age 2 - less is better. Playing, talking, singing and reading stories together help much more with learning to talk.",
           "WHO menyatakan masa skrin tidak disyorkan untuk bayi bawah 1 tahun, atau kanak-kanak berumur 1 tahun, dan tidak lebih daripada 1 jam sehari pada umur 2 tahun - lebih kurang lebih baik. Bermain, bercakap, menyanyi dan membaca cerita bersama lebih membantu anak belajar bercakap."),
         ["who", "talk"]),
        ("🗣️", "no", x("'Two languages at home will confuse baby and make them talk late'", "'Dua bahasa di rumah akan mengelirukan bayi dan buat dia lambat bercakap'"),
         x("Growing up with more than one language can be an advantage for children's learning. Talk to your baby in whatever language feels comfortable to you - if one parent uses one language and the other uses another, children adapt very well.",
           "Membesar dengan lebih daripada satu bahasa boleh menjadi kelebihan dalam pembelajaran anak. Bercakaplah dengan bayi dalam bahasa yang paling selesa bagi anda - jika ibu menggunakan satu bahasa dan ayah bahasa yang lain, kanak-kanak boleh menyesuaikan diri dengan sangat baik."),
         ["talk"]),
        ("🍭", "no", x("'Let baby keep the dummy (puting) in all day'", "'Biarkan bayi hisap puting sepanjang hari'"),
         x("It's hard to learn to talk with a dummy in your mouth. Only offer it when it's time for sleep, and aim to stop using it completely by 12 months.",
           "Susah untuk belajar bercakap jika ada puting dalam mulut. Beri puting hanya pada waktu tidur, dan cuba hentikan sepenuhnya menjelang umur 12 bulan."),
         ["talk"]),
        ("🛒", "care", x("'Baby is fine sitting in the bouncer, stroller or carrier all day'", "'Tak apa bayi duduk dalam bouncer, stroller atau kerusi sepanjang hari'"),
         x("WHO says babies shouldn't be strapped in a pram, stroller, high chair or carrier for more than 1 hour at a time. Babies need active play on the floor several times a day - and babies who can't crawl yet need at least 30 minutes of tummy time, spread through the day, while they're awake.",
           "WHO menyatakan bayi tidak sepatutnya diikat dalam kereta sorong, stroller, kerusi makan atau dukungan lebih daripada 1 jam pada satu masa. Bayi perlu bermain secara aktif di atas lantai beberapa kali sehari - dan bayi yang belum boleh merangkak perlukan sekurang-kurangnya 30 minit masa meniarap, dibahagikan sepanjang hari, ketika berjaga."),
         ["who"]),
        ("✅", "yes", x("What does help", "Yang benar-benar membantu"),
         x("Play on the floor, tummy time, and lots of talking, singing and reading together. Take your baby's health record book to every weighing so the klinik can follow their growth. Worried about their speech or development? Talk to your klinik - they can refer your child to a speech and language therapist if needed.",
           "Bermain di atas lantai, masa meniarap, dan banyak bercakap, menyanyi dan membaca bersama. Bawa buku rekod kesihatan bayi setiap kali menimbang supaya klinik dapat memantau tumbesarannya. Bimbang tentang pertuturan atau perkembangannya? Berbincang dengan klinik - mereka boleh merujuk anak kepada ahli terapi pertuturan dan bahasa jika perlu."),
         ["who", "talk", "wt"]),
    ]
    return f"""<section class="card"><h2>🧐 {x("Growth beliefs: what doctors say", "Kepercayaan tentang tumbesaran: apa kata doktor")}</h2>
<p>{x("Everyone compares babies. Here's what doctors say about the common beliefs on growing and learning, and why. Tap a source to read it yourself.", "Semua orang suka membandingkan bayi. Ini kata doktor tentang kepercayaan yang biasa didengar tentang tumbesaran dan pembelajaran, dan sebabnya. Tekan pada sumber untuk membacanya sendiri.")}</p>
<ul class="petua">{petua_items(x, S, rows)}</ul>
<p class="petua-go"><strong>{x("If something worries you, ask your klinik early.", "Jika ada yang membimbangkan, tanya klinik lebih awal.")}</strong></p>
<p class="tool-links"><a class="btn ghost" href="baby-health.html#myths">🚶 {x("Baby walkers, teething & more", "Baby walker, tumbuh gigi & lain-lain")} →</a> <a class="btn ghost" href="solids.html#myths">🥣 {x("Solid food beliefs", "Kepercayaan tentang makanan pejal")} →</a> <a class="btn ghost" href="speech.html#myths">🗣️ {x("Speech delay beliefs", "Kepercayaan tentang anak lambat bercakap")} →</a></p></section>"""


def jaundice_remedies(x):
    """'Jemur' and other home remedies for jaundice: what doctors say, each with its own source links
    (sources in content/topics4.py, 3 Dec 2026; goat's milk, herbal bath, honey and chuen lin added the same day)."""
    S = {
        "myh": (x("KKM MyHEALTH", "KKM MyHEALTH"), t4.MYH_JAUNDICE),
        "nice": (x("NICE guideline (UK)", "Garis panduan NICE (UK)"), t4.NICE_JAUNDICE),
        "sun": (x("NHS: sun safety", "NHS: keselamatan matahari"), t4.NHS_SUN),
        "drinks": (x("NHS: drinks for babies", "NHS: minuman bayi"), t4.NHS_DRINKS),
        "honey": (x("NHS: honey", "NHS: madu"), t4.NHS_HONEY),
        "pcm": (x("KKM newborn care manual", "Manual penjagaan perinatal KKM"), t3.PCM),
        "nhs": (x("NHS: jaundice", "NHS: kuning"), t4.JAUNDICE_NHS),
        "nih": (x("US NIH: berberine", "NIH Amerika: berberina"), t4.NIH_BERBERINE),
        "cl": (x("1990 chuen lin study", "Kajian chuen lin 1990"), t4.CHUENLIN_1990),
    }
    rows = [
        ("☀️", "no", x("'Jemur' - putting baby in the morning sun", "'Jemur' - meletakkan bayi di bawah matahari pagi"),
         x("Not a treatment. The Ministry of Health warns that keeping a baby in the morning sun for long can harm them, and UK guidelines say sunlight shouldn't be used to treat jaundice. At home there's no way to measure how much light is enough - the yellow can keep rising while your baby gets hot or sunburnt. In hospital, a measured blue light does this job safely.",
           "Bukan rawatan. Kementerian Kesihatan mengingatkan bahawa menjemur bayi di bawah matahari pagi secara berterusan boleh membahayakan bayi, dan garis panduan UK menyatakan cahaya matahari tidak patut digunakan untuk merawat kuning. Di rumah, tiada cara untuk mengukur berapa banyak cahaya yang cukup - kuning boleh terus naik sementara bayi kepanasan atau kulitnya terbakar. Di hospital, cahaya biru yang diukur melakukan tugas ini dengan selamat."),
         ["myh", "nice"]),
        ("🌤️", "info", x("'But the morning sun has vitamin D?'", "'Tapi matahari pagi ada vitamin D?'"),
         x("Sunlight helps the skin make vitamin D - but that's a different thing, and it doesn't clear jaundice. Babies under 6 months should be kept out of direct strong sunlight. If you're worried about vitamin D, ask your klinik.",
           "Cahaya matahari membantu kulit menghasilkan vitamin D - tetapi itu perkara lain, dan ia tidak menghilangkan kuning. Bayi bawah 6 bulan patut dijauhkan daripada cahaya matahari terik secara langsung. Jika risau tentang vitamin D, tanya klinik."),
         ["sun"]),
        ("💧", "no", x("Plain water, glucose water or honey", "Air kosong, air glukosa atau madu"),
         x("Don't. A fully breastfed baby needs no water before starting solid food. Water fills their small tummy so they drink less milk - and frequent milk feeds are what help clear the yellow. Never give honey before age 1: it can carry bacteria that cause infant botulism, a very serious illness.",
           "Jangan. Bayi yang menyusu badan sepenuhnya tidak perlukan air sebelum mula makan makanan pejal. Air memenuhkan perut kecilnya sehingga dia kurang menyusu - sedangkan susuan yang kerap itulah yang membantu kuning hilang. Jangan sekali-kali beri madu sebelum umur 1 tahun: madu boleh membawa bakteria yang menyebabkan botulisme bayi, penyakit yang sangat serius."),
         ["drinks", "honey"]),
        ("🐐", "no", x("Goat's milk", "Susu kambing"),
         x("KKM's newborn care manual lists goat's milk for a jaundiced baby as harmful. It doesn't clear jaundice, and before age 1 goat's milk isn't suitable as a baby's drink - like cow's milk, it lacks the iron and other nutrients a baby needs. Every feed of it is a breast milk or formula feed missed.",
           "Manual penjagaan bayi KKM menyenaraikan susu kambing untuk bayi kuning sebagai amalan yang memudaratkan. Ia tidak menghilangkan kuning, dan sebelum umur 1 tahun susu kambing tidak sesuai sebagai minuman bayi - seperti susu lembu, ia kurang zat besi dan nutrien lain yang bayi perlukan. Setiap kali bayi minum susu kambing, dia terlepas satu susuan susu ibu atau susu formula."),
         ["pcm", "drinks"]),
        ("🛁", "no", x("Bathing baby in herbal water (air daun)", "Mandi air herba (air daun)"),
         x("KKM's newborn care manual lists this as harmful. The herbal water can hide the yellow, so you can't tell whether it's getting worse - and some herbs can set off a dangerous reaction in babies with G6PD deficiency. Bathe your baby in plain water.",
           "Manual penjagaan bayi KKM menyenaraikan amalan ini sebagai memudaratkan. Air herba boleh menyembunyikan warna kuning, jadi anda tidak dapat melihat sama ada ia semakin teruk - dan sesetengah herba boleh mencetuskan tindak balas berbahaya pada bayi yang kekurangan G6PD. Mandikan bayi dengan air biasa."),
         ["pcm"]),
        ("🤱", "no", x("Stopping breastfeeding", "Berhenti menyusu badan"),
         x("Keep breastfeeding, 8 to 12 times a day. Some breastfed babies stay a little yellow for longer - that's usually harmless, as long as mum isn't taking traditional medicines. Still get it checked if the yellow lasts more than 2 weeks (3 weeks if your baby was premature).",
           "Teruskan menyusu badan, 8 hingga 12 kali sehari. Sesetengah bayi yang menyusu badan kekal kekuningan sedikit lebih lama - biasanya tidak berbahaya, selagi ibu tidak mengambil ubat tradisional. Tetap dapatkan pemeriksaan jika kuning berlarutan lebih 2 minggu (3 minggu jika bayi pramatang)."),
         ["myh", "nhs"]),
        ("🌿", "no", x("Herbs and traditional medicines, such as chuen lin (huang lian)", "Herba dan ubat tradisional, seperti chuen lin (huang lian)"),
         x("Don't give any to your baby, and ask a doctor before taking any yourself while breastfeeding. UK guidelines say traditional Chinese medicine shouldn't be used to treat jaundice. Chuen lin, a herbal tea once given to many Chinese newborns, contains berberine: a study found it loosens the yellow (bilirubin) from the protein that keeps it safely in the blood, and the US National Institutes of Health says berberine can cause or worsen newborn jaundice and lead to brain damage (kernicterus). It isn't safe for breastfeeding mums either. Some Chinese herbs are also on the Ministry of Health's avoid list for G6PD deficiency.",
           "Jangan beri apa-apa kepada bayi, dan tanya doktor dahulu sebelum mengambilnya sendiri semasa menyusu. Garis panduan UK menyatakan ubat tradisional Cina tidak patut digunakan untuk merawat kuning. Chuen lin, teh herba yang dahulunya biasa diberi kepada bayi Cina, mengandungi berberina: satu kajian mendapati ia melepaskan bahan kuning (bilirubin) daripada protein yang menyimpannya dengan selamat dalam darah, dan Institut Kesihatan Kebangsaan Amerika Syarikat menyatakan berberina boleh menyebabkan atau memburukkan kuning bayi baru lahir dan membawa kepada kerosakan otak (kernikterus). Ia juga tidak selamat untuk ibu yang menyusu. Sesetengah herba Cina turut tersenarai oleh Kementerian Kesihatan sebagai perlu dielakkan bagi kekurangan G6PD."),
         ["nice", "nih", "cl", "myh"]),
        ("✅", "yes", x("What does help", "Yang benar-benar membantu"),
         x("Feed often and wake a sleepy baby for feeds. Check the colour every day in daylight by a window - and let the klinik measure it. Looking isn't enough: only a quick light check on the skin or a blood test shows how high it is.",
           "Susukan dengan kerap dan kejutkan bayi yang mengantuk untuk menyusu. Periksa warna kulit setiap hari dalam cahaya siang dekat tingkap - dan biar klinik mengukurnya. Melihat sahaja tidak cukup: hanya pemeriksaan cahaya pada kulit atau ujian darah yang dapat menunjukkan tahapnya."),
         ["nhs", "nice"]),
    ]
    items = petua_items(x, S, rows)
    return f"""<section class="card"><h2>🏠 {x("'Jemur' and other home remedies", "'Jemur' dan petua lain di rumah")}</h2>
<p>{x("Family will share lots of advice. Here's what doctors say about the common ones, and why. Tap a source to read it yourself.", "Keluarga akan berkongsi banyak petua. Ini kata doktor tentang yang biasa didengar, dan sebabnya. Tekan pada sumber untuk membacanya sendiri.")}</p>
<ul class="petua">{items}</ul>
<p class="petua-go"><strong>{x("Whatever you try at home, still take your baby to the klinik to have the yellow checked.", "Apa pun yang dicuba di rumah, tetap bawa bayi ke klinik untuk memeriksa kuningnya.")}</strong></p>
{photo_fold(x, "photo")}</section>"""


def ico_list(rows):
    """Short one-line tips, each with a rounded icon square (.care-list). rows = [(icon, html), ...].
    Newborn care declutter, 3 Dec 2026 (owner: 'make this not look cluttered with words')."""
    return '<ul class="care-list">' + "".join(
        f'<li><span class="tl-ico" aria-hidden="true">{i}</span><span>{t}</span></li>' for i, t in rows) + "</ul>"


def tl_list(rows):
    """Icon timeline (.timeline.tl2). rows = [(icon, when, html), ...]."""
    return '<ol class="timeline tl2">' + "".join(
        f'<li><span class="tl-ico" aria-hidden="true">{i}</span><div><span class="when">{w}</span>{t}</div></li>'
        for i, w, t in rows) + "</ol>"


def chip_row(items):
    """Small pill tags (.chips-static) for short lists of things."""
    return '<div class="chips-static">' + "".join(f'<span class="chip-static">{t}</span>' for t in items) + "</div>"


def pc_detail(x, o, pre="", note="note"):
    """Directory-card details from site-data o[pre+'detail'] (3 Dec 2026: long fee notes -> one-liners + small fee tables);
    falls back to the o[pre+note+'_en'/'_ms'] paragraph (empty if there is none). Items: [icon, en, ms] (**bold** allowed),
    {"h": [en, ms]}, {"chips": [[en, ms], ...]}, or {"head": [[en, ms], ...], "rows": [[[en, ms], cell, ...], ...]}
    where a cell is "text", [en, ms], or "$from" = the card's own normal-delivery price (so it never goes stale)."""
    items = o.get(pre + "detail")
    if not items:
        en = o.get(pre + note + "_en")
        return f'<p>{esc(x(en, o[pre + note + "_ms"]))}</p>' if en else ""

    def tx(v):
        if v == "$from":
            return (x("from ", "dari ") if o.get("from") else "") + _rm(o["price_from_rm"])
        return esc(x(*v)) if isinstance(v, list) else esc(v)
    out, run = [], []

    def flush():
        if run:
            out.append(ico_list(run[:]))
            run.clear()
    for it in items:
        if isinstance(it, list):
            run.append((it[0], re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", esc(x(it[1], it[2])))))
            continue
        flush()
        if "h" in it:
            out.append(f'<h3 class="pc-h">{tx(it["h"])}</h3>')
        elif "chips" in it:
            out.append(chip_row([tx(c) for c in it["chips"]]))
        else:
            head = "".join(f'<th{" class=\"num\"" if i else ""}>{tx(h)}</th>' for i, h in enumerate(it["head"]))
            rows = "".join("<tr>" + "".join(f'<td{" class=\"num\"" if i else ""}>{tx(c)}</td>' for i, c in enumerate(r)) + "</tr>"
                           for r in it["rows"])
            out.append(f'<div class="table-wrap pc-table"><table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>')
    flush()
    return "".join(out)


def nc_skin(x):
    """Newborn care > Skin & rashes tab (short one-liners since 3 Dec 2026)."""
    return f'''<div class="acc-list">
<details class="acc"><summary>🔴 {x("Red blotches with tiny yellow-white spots", "Tompok merah dengan bintik kecil putih-kuning")}</summary>
{ico_list([
    ("🏷️", x("Erythema toxicum - the most common newborn rash (40-70% of babies)", "Eritema toksikum - ruam bayi baru lahir yang paling biasa (40-70% bayi)")),
    ("📅", x("Appears on day 2 or 3, gone by itself in a few days", "Muncul pada hari ke-2 atau ke-3, hilang sendiri dalam beberapa hari")),
    ("✅", x("No treatment needed", "Tidak perlu rawatan")),
])}{photo_fold(x, "toxicum")}</details>
<details class="acc"><summary>⚪ {x("Tiny white spots on the nose and chin", "Bintik putih halus pada hidung dan dagu")}</summary>
{ico_list([
    ("🏷️", x("Milia - blocked oil glands", "Milia - kelenjar minyak tersumbat")),
    ("📅", x("Clear up by themselves in a few weeks", "Hilang sendiri dalam beberapa minggu")),
    ("🚫", x("Don't squeeze them", "Jangan picit")),
])}{photo_fold(x, "milia")}</details>
<details class="acc"><summary>💦 {x("Heat rash (biang peluh)", "Biang peluh (ruam panas)")}</summary>
{ico_list([
    ("🏷️", x("Tiny clear or red spots on the head, neck, upper chest and skin folds - blocked sweat glands", "Bintik halus jernih atau merah pada kepala, leher, dada dan lipatan kulit - kelenjar peluh tersumbat")),
    ("✅", x("Goes by itself", "Hilang sendiri")),
    ("🌬️", x("Keep baby cool - clothes not too warm or tight", "Pastikan bayi sejuk - baju jangan terlalu tebal atau ketat")),
])}{photo_fold(x, "heatclear", "heatred")}</details>
<details class="acc"><summary>🧴 {x("Greasy yellow scales on the scalp (cradle cap)", "Sisik kuning berminyak di kulit kepala (kerak kepala)")}</summary>
{ico_list([
    ("🫒", x("Mild: rub in a little olive or coconut oil to soften it", "Ringan: sapu sedikit minyak zaitun atau minyak kelapa untuk melembutkannya")),
    ("🧴", x("Then wash with a mild baby shampoo", "Kemudian cuci dengan syampu bayi yang lembut")),
    ("🧶", x("No knitted cap", "Jangan pakaikan topi kait")),
    ("🩺", x("Spreads over the body? See a doctor", "Merebak ke badan? Jumpa doktor")),
])}{photo_fold(x, "cradle")}</details>
<details class="acc sym-urgent"><summary>🟡 {x("Pus spots with a red ring", "Bintik bernanah dengan lingkaran merah")}</summary>
{ico_list([
    ("🏷️", x("Septic spots - a skin infection, often on the neck, armpits or lower back", "Bintik septik - jangkitan kulit, selalunya di leher, ketiak atau belakang bawah")),
    ("🏥", x("See your klinik", "Jumpa klinik")),
    ("🚩", "<strong>" + x("Many spots, or a fever? Go the same day", "Banyak bintik, atau bayi demam? Pergi pada hari yang sama") + "</strong>"),
])}{photo_fold(x, "septic")}</details>
<details class="acc sym-urgent"><summary>👅 {x("White patches in the mouth that don't wipe off", "Tompok putih dalam mulut yang tidak hilang apabila dilap")}</summary>
{ico_list([
    ("🏷️", x("Oral thrush - a yeast infection. Milk wipes off; thrush doesn't", "Kulat mulut (oral thrush) - jangkitan yis. Sisa susu boleh dilap; kulat tidak")),
    ("💧", x("Your klinik can give antifungal drops", "Klinik boleh memberi ubat titis antikulat")),
    ("🤱", x("Mum's nipples may need treatment too", "Puting ibu mungkin perlu dirawat juga")),
])}{photo_fold(x, "thrush")}</details>
</div>
<p class="tool-links"><a class="btn ghost" href="baby-health.html#rash">🧷 {x("Nappy rash", "Ruam lampin")} →</a> <a class="btn ghost" href="#jaundice">🟡 {x("Jaundice (kuning)", "Kuning (jaundis)")} →</a></p>'''


def nc_spit(x):
    """Newborn care > Spit-up & burping tab (short one-liners since 3 Dec 2026)."""
    return f'''<section class="card"><p>{x("Bringing up a little milk during or just after a feed is very common. Happy, well and growing? It's normal.", "Gumoh (memuntahkan sedikit susu semasa atau sejurus selepas menyusu) sangat biasa. Bayi ceria, sihat dan membesar dengan baik? Ia normal.")}</p>
{tl_list([
    ("🍼", x("First weeks", "Minggu-minggu awal"), x("It starts", "Ia bermula")),
    ("🎂", x("By 1 year", "Menjelang umur 1 tahun"), x("It usually stops", "Biasanya berhenti")),
])}
<h2>{x("What helps", "Apa yang membantu")}</h2>
{ico_list([
    ("🥛", x("Don't overfeed - especially with a bottle", "Jangan beri susu berlebihan - terutamanya dengan botol")),
    ("🫧", x("Burp your baby after feeds", "Sendawakan bayi selepas menyusu")),
    ("🧍", x("Hold upright for 30 to 60 minutes after a feed", "Pegang bayi tegak 30 hingga 60 minit selepas menyusu")),
    ("🧷", x("Nothing pressing on the tummy - check the nappy isn't tight when baby sits up", "Tiada tekanan pada perut - pastikan lampin tidak ketat ketika bayi duduk")),
])}
<p class="small muted">{x("Not getting better, or any of the hospital signs above? See a doctor.", "Tidak bertambah baik, atau ada tanda yang perlu ke hospital di atas? Jumpa doktor.")}</p></section>'''


def nc_normal(x):
    """Newborn care > 'Is this normal?' tab (short one-liners, timelines and chips since 3 Dec 2026).
    Sources: t4.STICKY_EYE, TONGUE_TIE, BIRTHMARKS, HERNIA, ENOUGH_MILK, NEWBORN_BODY, AAP_SOUNDS, AAP_HICCUPS, t3.PCM."""
    see_dr = x("See a doctor if", "Jumpa doktor jika")
    return f'''<p class="dp-intro">{x("Lots of things that worry new parents are normal. Tap one to see what's normal - and when to see a doctor.", "Banyak perkara yang merisaukan ibu bapa baharu sebenarnya normal. Tekan satu untuk melihat apa yang normal - dan bila perlu jumpa doktor.")}</p>
<div class="acc-list">
<details class="acc"><summary>👁️ {x("Sticky or watery eyes", "Mata bertahi atau berair")}</summary>
{illus.eye_wipe(x)}<p class="ill-cap">{x("Wipe from the nose outwards - a fresh piece of cotton wool each time.", "Lap dari arah hidung ke luar - guna kapas baharu setiap kali.")}</p>
{ico_list([
    ("🌱", x("Very common - the tear ducts are still developing", "Sangat biasa - saluran air mata bayi masih berkembang")),
    ("🟡", x("A little white or yellow sticky discharge in one or both eyes; the lashes may stick together", "Sedikit tahi mata putih atau kuning di sebelah atau kedua-dua mata; bulu mata mungkin melekat")),
    ("📅", x("Usually clears up by itself within the first year", "Biasanya pulih sendiri dalam tahun pertama")),
])}
<h3>{x("Cleaning", "Cara membersihkan")}</h3>
{ico_list([
    ("💧", x("Cotton wool and cooled boiled water", "Kapas dan air masak yang telah disejukkan")),
    ("↗️", x("From the corner by the nose outwards - a fresh piece for each wipe and each eye", "Dari sudut dekat hidung ke luar - kapas baharu untuk setiap lapan dan setiap mata")),
    ("🧼", x("Wash your hands before and after", "Cuci tangan sebelum dan selepas")),
    ("👆", x("Gently massaging the side of the nose, by the inner corner of the eye, a few times a day may help", "Urut perlahan-lahan tepi hidung berhampiran sudut dalam mata beberapa kali sehari - mungkin membantu")),
    ("🚫", x("Not with breast milk - KKM lists this as harmful", "Jangan guna susu ibu - KKM menyenaraikannya sebagai amalan yang memudaratkan")),
])}
<h3>{see_dr}</h3>
{ico_list([
    ("🩺", "<strong>" + x("Same day: the white of the eye or around it is red, or the eyelid is swollen", "Hari yang sama: bahagian putih mata atau sekitarnya merah, atau kelopak mata bengkak") + "</strong>"),
    ("🏥", "<strong>" + x("Hospital: the eye is too swollen to open", "Hospital: mata terlalu bengkak sehingga tidak boleh dibuka") + "</strong>"),
    ("📅", x("Still sticky at 12 months? Your doctor may refer your baby to an eye specialist", "Masih bertahi pada umur 12 bulan? Doktor mungkin merujuk bayi kepada pakar mata")),
])}</details>
<details class="acc"><summary>👅 {x("Tongue-tie", "Lidah terikat (tali lidah pendek)")}</summary>
{illus.tongue_tie(x)}<p class="ill-cap">{x("A short, tight band of skin under the tongue; the tip may look heart-shaped.", "Tali lidah yang pendek dan ketat di bawah lidah; hujung lidah mungkin kelihatan berbentuk hati.")}</p>
{ico_list([
    ("👅", x("The skin under the tongue is shorter or tighter than usual - often no problem at all", "Kulit di bawah lidah lebih pendek atau lebih ketat daripada biasa - selalunya tiada masalah langsung")),
])}
<h3>{x("Signs it's making feeding hard", "Tanda ia menyukarkan penyusuan")}</h3>
{chip_row([x("Hard to latch or stay on", "Susah melekap atau mudah terlepas"), x("Very long or very frequent feeds", "Menyusu terlalu lama atau terlalu kerap"),
           x("Dribbling", "Banyak meleleh"), x("Clicking sounds", "Bunyi 'klik'"), x("Takes only a little milk", "Minum sedikit sahaja"),
           x("Slow weight gain", "Berat lambat naik"), x("Mum: sore nipples", "Ibu: puting sakit"), x("Mum: painful, swollen breasts", "Ibu: payudara sakit dan bengkak")])}
<h3>{x("What to do", "Apa perlu dibuat")}</h3>
{ico_list([
    ("🏥", x("See your klinik or a breastfeeding counsellor", "Jumpa klinik atau kaunselor penyusuan")),
    ("✂️", x("If needed: a quick procedure to snip the skin - in young babies usually without anaesthetic", "Jika perlu: prosedur ringkas untuk memotong kulit itu - pada bayi kecil biasanya tanpa bius")),
    ("🍼", x("Most babies feed better soon after", "Kebanyakan bayi menyusu dengan lebih baik tidak lama kemudian")),
])}
{photo_fold(x, "tongue")}
<p class="tool-links"><a class="btn ghost" href="breastmilk.html">🤱 {x("Breastfeeding guide", "Panduan penyusuan")} →</a></p></details>
<details class="acc"><summary>🔵 {x("Blue-grey spots and other birthmarks", "Tompok biru-kelabu dan tanda lahir lain")}</summary>
{illus.blue_spots(x)}<p class="ill-cap">{x("Blue-grey spots on the lower back and bottom - harmless, not bruises.", "Tompok biru-kelabu di belakang bawah dan punggung - tidak berbahaya, bukan lebam.")}</p>
{ico_list([
    ("🔵", x("<strong>Blue-grey patches</strong> - lower back, bottom, arms or legs; they can look like bruises", "<strong>Tompok biru-kelabu</strong> - belakang bawah, punggung, lengan atau kaki; boleh kelihatan seperti lebam")),
    ("✨", x("There from birth, most common on brown or darker skin. Not a sign of illness, no treatment - usually fade by age 4", "Ada sejak lahir, paling biasa pada kulit sawo matang atau lebih gelap. Bukan tanda penyakit, tidak perlu rawatan - biasanya pudar menjelang umur 4 tahun")),
    ("📘", x("Ask for them to be written in your <a href=klinik.html#record-book>baby's health record book</a>, so no one mistakes them for bruises", "Minta dicatat dalam <a href=klinik.html#record-book>buku rekod kesihatan bayi</a> supaya tidak disangka lebam")),
    ("🩷", x("<strong>Flat pink or red patches</strong> on the eyelids, forehead or back of the neck - very common; on the forehead and eyelids they usually fade by age 2", "<strong>Tompok rata merah jambu atau merah</strong> pada kelopak mata, dahi atau belakang leher - sangat biasa; yang di dahi dan kelopak mata biasanya pudar menjelang umur 2 tahun")),
    ("🍓", x("<strong>Strawberry marks</strong> (raised red lumps) - appear soon after birth, grow for 6 to 12 months, then shrink; usually gone by age 7", "<strong>Tanda strawberi</strong> (bonjolan merah yang timbul) - muncul tidak lama selepas lahir, membesar 6 hingga 12 bulan, kemudian mengecut; biasanya hilang menjelang umur 7 tahun")),
])}
<h3>{x("See a doctor if a birthmark", "Jumpa doktor jika tanda lahir")}</h3>
{ico_list([
    ("👀", x("Is near the eye, nose or mouth", "Berada dekat mata, hidung atau mulut")),
    ("📈", x("Gets bigger, darker or lumpier", "Semakin besar, gelap atau berbonjol")),
    ("😣", x("Is sore", "Terasa sakit")),
    ("🟤", x("Or your baby has 6 or more light-brown patches", "Atau bayi ada 6 atau lebih tompok perang muda")),
])}
{photo_fold(x, "bluegrey", "salmon", "straw1", "straw2")}</details>
<details class="acc"><summary>⭕ {x("A bulge at the belly button", "Pusat terjojol (hernia pusat)")}</summary>
{illus.belly_bulge(x)}<p class="ill-cap">{x("A soft bulge at the belly button - usually painless.", "Bonjolan lembut di pusat - biasanya tidak sakit.")}</p>
{ico_list([
    ("⭕", x("A soft swelling, from pea-sized up to about 2 cm - the muscles around the cord didn't close fully after birth", "Bonjolan lembut, dari sebesar kacang hingga lebih kurang 2 cm - otot di sekeliling tali pusat tidak tertutup sepenuhnya selepas lahir")),
    ("✨", x("Usually painless and goes away by itself, usually by age 5", "Biasanya tidak sakit dan hilang sendiri, biasanya menjelang umur 5 tahun")),
    ("🩹", x("Treatment only if it's very big or doesn't go away. Problems are very rare in children", "Rawatan hanya jika ia sangat besar atau tidak hilang. Komplikasi sangat jarang pada kanak-kanak")),
    ("🩺", x("Have it checked by a doctor", "Minta doktor memeriksanya")),
])}
<h3>{x("See a doctor again if", "Jumpa doktor semula jika")}</h3>
{ico_list([
    ("✋", x("The lump becomes painful or hard, doesn't move, or keeps getting bigger", "Bonjolan menjadi sakit atau keras, tidak bergerak, atau terus membesar")),
    ("🏥", "<strong>" + x("Hospital straight away: bad tummy pain, your baby keeps vomiting, or the lump is more swollen than usual and changes colour", "Hospital segera: sakit perut yang teruk, bayi muntah berterusan, atau bonjolan lebih bengkak daripada biasa dan berubah warna") + "</strong>"),
])}
{photo_fold(x, "hernia")}</details>
<details class="acc"><summary>⚖️ {x("Weight loss in the first days - is my baby getting enough milk?", "Berat turun pada hari-hari awal - cukupkah susu bayi?")}</summary>
{illus.nappies(x)}<p class="ill-cap">{x("From day 5: at least 6 heavy, wet nappies and 2 soft yellow poos every day.", "Mulai hari ke-5: sekurang-kurangnya 6 lampin basah yang berat dan 2 kali najis kuning lembut setiap hari.")}</p>
{tl_list([
    ("💧", x("First 48 hours", "48 jam pertama"), x("Only 2 or 3 wet nappies - normal", "Hanya 2 atau 3 lampin basah - normal")),
    ("⚖️", x("First 3 to 4 days", "3 hingga 4 hari pertama"), x("Losing some weight - normal", "Berat turun sedikit - normal")),
    ("💩", x("From day 4", "Mulai hari ke-4"), x("At least 2 soft, yellow poos a day", "Sekurang-kurangnya 2 kali najis kuning yang lembut sehari")),
    ("💦", x("From day 5", "Mulai hari ke-5"), x("At least 6 heavy, wet nappies every 24 hours", "Sekurang-kurangnya 6 lampin basah yang berat setiap 24 jam")),
    ("📈", x("By 3 weeks", "Menjelang 3 minggu"), x("Gaining steadily - most are back to their birth weight", "Berat naik secara berterusan - kebanyakan bayi kembali ke berat lahir")),
])}
{ico_list([
    ("🥄", x("Disposable nappies? Pour 2 to 4 tablespoons of water into a clean one to feel what 'heavy and wet' is like", "Lampin pakai buang? Tuang 2 hingga 4 sudu besar air ke dalam lampin bersih untuk merasa berat lampin yang 'basah'")),
])}
<h3>{x("Other good signs", "Tanda baik lain")}</h3>
{chip_row([x("You hear and see swallowing", "Dengar dan nampak bayi menelan"), x("Comes off the breast by themselves", "Bayi melepaskan payudara sendiri"),
           x("Content after most feeds", "Puas selepas kebanyakan susuan"), x("Your breasts feel softer after", "Payudara lebih lembut selepas itu")])}
<h3>{x("When to get help", "Bila perlu bantuan")}</h3>
{ico_list([
    ("🩺", "<strong>" + x("Fewer wet or dirty nappies, or not feeding well? Ask your klinik to weigh your baby and watch a feed", "Lampin basah atau najis kurang, atau bayi tidak menyusu dengan baik? Minta klinik menimbang bayi dan melihat cara bayi menyusu") + "</strong>"),
    ("🏥", "<strong>" + x("Floppy or very sleepy: go to hospital", "Lembik atau sangat mengantuk: pergi ke hospital") + "</strong>"),
])}
<p class="tool-links"><a class="btn ghost" href="breastmilk.html">🤱 {x("Breastfeeding guide", "Panduan penyusuan")} →</a> <a class="btn ghost" href="growth.html">📈 {x("Growth chart", "Carta tumbesaran")} →</a></p></details>
<details class="acc"><summary>🩷 {x("Swollen breasts, or a little blood from the vagina", "Payudara bengkak, atau sedikit darah dari faraj")}</summary>
{ico_list([
    ("🩷", x("Breasts a little swollen, maybe oozing a little milk - in boys and girls", "Payudara sedikit bengkak, mungkin keluar sedikit susu - pada bayi lelaki dan perempuan")),
    ("🔸", x("The genitals may look swollen too - normal within a few weeks", "Kemaluan juga mungkin kelihatan bengkak - kembali normal dalam beberapa minggu")),
    ("🩸", x("Girls: sometimes a little blood or a white, cloudy discharge from the vagina in the first days", "Bayi perempuan: kadang-kadang sedikit darah atau lendir putih keruh dari faraj pada hari-hari awal")),
    ("🧬", x("Why: mum's hormones passed to the baby before birth - it's normal. Mention it at your klinik check-up", "Sebabnya: hormon ibu mengalir kepada bayi sebelum lahir - ia normal. Maklumkan semasa pemeriksaan di klinik")),
])}</details>
<details class="acc"><summary>🤧 {x("Hiccups and sneezing", "Tersedu dan bersin")}</summary>
{ico_list([
    ("🔊", x("Grunts, squeaks, sighs, sneezes and hiccups - all normal", "Mendengus, merengek, mengeluh, bersin dan tersedu - semuanya normal")),
    ("😌", x("Hiccups usually bother parents more than the baby", "Sedu biasanya lebih merisaukan ibu bapa berbanding bayi")),
    ("🔄", x("Hiccups during a feed? Change position, burp or calm your baby - carry on when they stop", "Tersedu semasa menyusu? Ubah kedudukan, sendawakan atau tenangkan bayi - sambung menyusu apabila sedu berhenti")),
    ("🍼", x("Often? Feed when your baby is calm, before they get very hungry", "Kerap? Susukan ketika bayi tenang, sebelum terlalu lapar")),
    ("🚩", "<strong>" + x("Sneezing with a fever, breathing trouble or poor feeding is different - see the hospital signs at the top", "Bersin disertai demam, susah bernafas atau kurang menyusu adalah berbeza - lihat tanda perlu ke hospital di bahagian atas") + "</strong>"),
])}</details>
</div>'''


def nc_sleep(x):
    """Newborn care > Safe sleep tab (short one-liners and chips since 3 Dec 2026). Source: t4.SIDS."""
    return f'''<section class="card"><p>{x("Sudden infant death syndrome (SIDS) is rare, and most likely in the first 6 months. These steps lower the risk - follow them for every sleep, day and night.", "Sindrom kematian mengejut bayi (SIDS) jarang berlaku, dan paling mungkin dalam 6 bulan pertama. Langkah-langkah ini mengurangkan risikonya - ikutinya setiap kali bayi tidur, siang dan malam.")}</p>
{illus.safe_cot(x)}<p class="ill-cap">{x("On the back, feet at the foot of the cot, nothing else in the cot - next to your bed.", "Telentang, kaki di hujung bawah katil, tiada apa-apa lagi dalam katil - di sebelah katil anda.")}</p></section>
<section class="card"><h2>✅ {x("Do", "Lakukan")}</h2>
{ico_list([
    ("🛌", x("Always on their back, feet at the bottom of the cot", "Sentiasa telentang, kaki di hujung bawah katil")),
    ("🛏️", x("Their own cot, in your room, for at least the first 6 months", "Katil bayi sendiri, di bilik anda, sekurang-kurangnya 6 bulan pertama")),
    ("🧱", x("A firm, flat mattress - nothing that could cover the face or head", "Tilam yang pejal dan rata - tiada apa-apa yang boleh menutup muka atau kepala")),
])}
{chip_row(["🚫 " + x("Pillows", "Bantal"), "🚫 " + x("Thick blankets", "Selimut tebal"), "🚫 " + x("Bumpers", "Bumper"),
           "🚫 " + x("Soft toys", "Patung lembut"), "🚫 " + x("Baby nests or pods", "Baby nest atau pod")])}
{ico_list([
    ("🤱", x("Breastfeed if you can, and keep vaccinations up to date", "Menyusu badan jika boleh, dan lengkapkan vaksinasi mengikut jadual") + ' <a href="vaccines.html">→</a>'),
    ("🌡️", x("Not too hot: feel the chest or back of the neck - hot or sweaty? Take off a layer", "Jangan terlalu panas: rasa dada atau belakang leher - panas atau berpeluh? Tanggalkan satu lapisan")),
    ("🧦", x("Cool hands and feet are normal. No hat indoors", "Tangan dan kaki sejuk adalah normal. Jangan pakai topi di dalam rumah")),
])}</section>
<section class="card"><h2>⛔ {x("Don't", "Jangan")}</h2>
{ico_list([
    ("🛋️", "<strong>" + x("Never fall asleep with your baby on a sofa or armchair", "Jangan sekali-kali tertidur bersama bayi di atas sofa atau kerusi") + "</strong>"),
    ("🚭", x("No smoking in pregnancy or anywhere near your baby", "Jangan merokok semasa hamil atau berdekatan bayi")),
    ("🛏️", x("Don't share a bed with your baby if:", "Jangan tidur sekatil dengan bayi jika:")),
])}
{chip_row([x("Born before 37 weeks", "Lahir sebelum 37 minggu"), x("Under 2.5 kg at birth", "Kurang 2.5 kg semasa lahir"),
           x("You or your partner smoke", "Anda atau pasangan merokok"), x("You've drunk alcohol", "Minum alkohol"),
           x("You've taken medicine that makes you drowsy", "Ambil ubat yang menyebabkan mengantuk")])}
{ico_list([
    ("🚗", x("Don't leave your baby sleeping in a car seat after the journey", "Jangan biarkan bayi terus tidur di kerusi kereta selepas tiba di destinasi")),
    ("🎒", x("Sling: face in view, chin off the chest - take baby out to feed", "Anduh (sling): muka bayi sentiasa kelihatan, dagu tidak menyentuh dada - keluarkan bayi untuk disusukan")),
])}</section>
<aside class="box danger"><h2>{x("Call 999 if your baby:", "Hubungi 999 jika bayi:")}</h2><ul>
<li>{x("Stops breathing, or is struggling to breathe", "Berhenti bernafas, atau susah bernafas")}</li>
<li>{x("Won't wake up, or is floppy", "Tidak dapat dikejutkan, atau lembik")}</li>
<li>{x("Suddenly turns pale, blue or grey", "Tiba-tiba menjadi pucat, biru atau kelabu")}</li></ul></aside>'''


def g6pd_panel(x):
    """Newborn care > G6PD tab (its own tab since 3 Dec 2026 - it sat too far down under the jaundice remedies)."""
    avoid = ico_list([(i, esc(x(e, m))) for i, (e, m) in zip(["🧷", "🫘", "💊", "🌿"], tp.G6PD_AVOID)])
    return f"""<section class="card"><h2>🧬 G6PD</h2>
{ico_list([
    ("🩸", x("Every baby born in Malaysia is tested for G6PD deficiency, using blood from the umbilical cord", "Setiap bayi yang lahir di Malaysia diuji untuk kekurangan G6PD menggunakan darah tali pusat")),
    ("♾️", x("It's lifelong, but doesn't affect growth", "Ia kekal seumur hidup, tetapi tidak menjejaskan tumbesaran")),
])}
<h2>{x("Avoid - these can break down red blood cells", "Elakkan - boleh memecahkan sel darah merah")}</h2>
{avoid}
{ico_list([("🤱", x("Breastfeeding? Keep going - but avoid these too, as small amounts can pass into breast milk", "Menyusu? Teruskan - tetapi elakkan juga perkara ini kerana sedikit boleh masuk ke dalam susu ibu"))])}</section>"""


def jaundice_panel(x):
    """Newborn care > Jaundice tab (was its own page, jaundice.html, until 3 Dec 2026). G6PD has its own tab: g6pd_panel."""
    urgent = "".join(f"<li>{esc(x(e, m))}</li>" for e, m in tp.JAUNDICE_URGENT)
    return f"""<aside class="box danger"><h2>{x("Take your baby to a klinik or hospital straight away if:", "Bawa bayi ke klinik atau hospital segera jika:")}</h2><ul>{urgent}</ul>
<p>{x("Your risk is higher if an older child had severe jaundice - tell the nurse.", "Risiko lebih tinggi jika anak sebelum ini pernah kuning teruk - beritahu jururawat.")}</p></aside>
{myklinik(x)}
<section class="card"><h2>{x("What's normal", "Apa yang normal")}</h2>
{tl_list([
    ("📅", x("Around day 3", "Sekitar hari ke-3"), x("Usually most noticeable", "Biasanya paling ketara")),
    ("✨", x("About 2 weeks", "Lebih kurang 2 minggu"), x("Usually gone - most newborn jaundice is harmless", "Biasanya hilang - kebanyakan kuning bayi baru lahir tidak berbahaya")),
])}
<h2>🔍 {x("How to check", "Cara memeriksa")}</h2>
{ico_list([
    ("👁️", x("The whites of the eyes", "Bahagian putih mata")),
    ("🙂", x("The skin - it usually starts on the face and head, then spreads", "Kulit - biasanya bermula di muka dan kepala, kemudian merebak")),
    ("👄", x("Under the tongue or inside the cheeks", "Bawah lidah atau bahagian dalam pipi")),
    ("🪟", x("Check in bright light, for example by a window", "Periksa dalam cahaya terang, contohnya dekat tingkap")),
    ("👆", x("Press gently on the tip of the nose or the forehead - the yellow shows more easily", "Tekan perlahan-lahan hujung hidung atau dahi - warna kuning lebih mudah dilihat")),
    ("🤎", x("Brown skin? Yellow is harder to see - check the eyes and mouth too", "Kulit sawo matang? Kuning lebih sukar dilihat - periksa juga mata dan mulut")),
])}
<h2>{x("What helps", "Apa yang membantu")}</h2>
{ico_list([
    ("🍼", x("Feed often - around 8 to 12 times a day - and wake a sleepy baby for feeds. It helps the yellow clear faster", "Susukan dengan kerap - lebih kurang 8 hingga 12 kali sehari - dan kejutkan bayi yang mengantuk untuk menyusu. Ini membantu kuning hilang lebih cepat")),
])}
{photo_fold(x, "jaundice")}</section>
{jaundice_remedies(x)}"""


def p_jaundice_redirect(lang):
    """jaundice.html moved into newborn-care.html#jaundice (3 Dec 2026). The old address stays as a tiny page that sends
    visitors on (old links, bookmarks, Google): instant meta refresh (Google treats it like a permanent redirect) +
    canonical to the new page. Not added to WRITTEN, so it's not in the sitemap or the site search."""
    x = tr(lang)
    to = "newborn-care.html#jaundice"
    canon = f'<link rel="canonical" href="{config.BASE_URL}/{lang}/newborn-care.html">' if config.BASE_URL else ""
    page = f"""<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(x("Jaundice & G6PD", "Kuning (jaundis) & G6PD"))} | {esc(config.SITE_NAME)}</title>{canon}
<meta http-equiv="refresh" content="0; url={to}">{ICON_LINKS}
<script>location.replace({json.dumps(to)})</script></head>
<body><p><a href="{to}">{esc(x("This page has moved: Newborn care → Jaundice & G6PD", "Halaman ini telah berpindah: Penjagaan bayi baru lahir → Kuning & G6PD"))}</a></p></body></html>
"""
    with open(os.path.join(OUT, lang, "jaundice.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(page)


def p_growth(lang):
    x = tr(lang)
    with open(os.path.join(HERE, "site-data", "who-growth.json"), encoding="utf-8") as f:
        W = json.load(f)
    ms = "".join(
        f'<details class="acc"{" open" if i == 0 else ""}><summary>{m} {x("months", "bulan")}' + (f' ({m // 12} {x("year", "tahun") if m == 12 else x("years", "tahun")})' if m % 12 == 0 else "")
        + "</summary><ul>" + "".join(f"<li>{esc(x(e, mm))}</li>" for e, mm in its) + "</ul></details>"
        for i, (m, its) in enumerate(tp.MILESTONES))
    sleep_rows = "".join(f'<li><span>{esc(x(a, b))}</span><strong>{h} {x("hours", "jam")}</strong></li>' for a, b, h in tp.SLEEP)
    safe = "".join(f"<li>{esc(x(e, m))}</li>" for e, m in tp.SAFE_SLEEP)
    tabs = tabbar(x, "gr", [
        ("measure", "📏", "Weight & length", "Berat & panjang", x("WHO chart", "Carta WHO"), "0-2 years", "0-2 tahun", False),
        ("milestones", "🧩", "Milestones", "Perkembangan", x("2-24 months", "2-24 bulan"), "", "", False),
        ("sleep", "😴", "Sleep", "Tidur", x("Hours & safe sleep", "Jam & tidur selamat"), "", "", False),
        ("myths", "🧐", "Myths & facts", "Mitos & fakta", x("What doctors say", "Kata doktor"), "", "", False),
    ], hash_ok=True, prompt=x("What do you want to check?", "Apa yang anda mahu semak?"))
    body = f"""
{page_head(x, "📈", "t-growth", x("Mum & kids", "Ibu & anak"), x("Baby's growth", "Tumbesaran bayi"),
           x("Weight and length on the WHO chart, milestones and sleep.", "Berat dan panjang pada carta WHO, perkembangan dan tidur."))}
{tabs}
{tabpanel("gr", "measure", f'''<section class="card" id="gr-tool">
  <p class="field-label">{x("Baby is a", "Bayi ialah")}</p>
  <div class="pill-group"><button type="button" class="pill-opt" data-sex="b" aria-pressed="true">👦 {x("Boy", "Lelaki")}</button><button type="button" class="pill-opt" data-sex="g" aria-pressed="false">👧 {x("Girl", "Perempuan")}</button></div>
  <div class="q-fields gr-fields">
    <label class="field">{x("When was your baby born?", "Bila bayi anda lahir?")}<input type="date" id="gr-birth"></label>
    <label class="field">{x("When was your baby weighed?", "Bila bayi ditimbang?")}<input type="date" id="gr-date"></label>
    <label class="field">{x("Weight (kg)", "Berat (kg)")}<input type="number" id="gr-w" min="1" max="25" step="0.01" inputmode="decimal" placeholder="7.5"></label>
    <label class="field">{x("Length (cm)", "Panjang (cm)")}<input type="number" id="gr-l" min="40" max="100" step="0.1" inputmode="decimal" placeholder="68"></label>
  </div>
  <p class="hint gr-when">{x("The weighing date is usually today, or the date in your baby's", "Tarikh timbang biasanya hari ini, atau tarikh dalam")} <a href="klinik.html#record-book">{x("health record book", "buku rekod kesihatan bayi")}</a>.</p>
  <button type="button" class="btn" id="gr-add">{x("Check and save", "Semak dan simpan")}</button>
  <div id="gr-result" aria-live="polite"></div>
  <p class="hint">{x("Compares with the WHO Child Growth Standards (birth to 2 years) - the same charts as your child's health book. Saved only on this phone.",
                     "Dibandingkan dengan Piawaian Tumbesaran Kanak-kanak WHO (lahir hingga 2 tahun) - carta yang sama dalam buku kesihatan anak anda. Disimpan dalam telefon ini sahaja.")}</p>
</section>''')}
{tabpanel("gr", "milestones", f'''{ico_list([
    ("👶", x("Things most children (3 in 4) can do by each age", "Perkara yang kebanyakan kanak-kanak (3 daripada 4) boleh buat pada setiap umur")),
    ("🩺", "<strong>" + x("Can't yet, lost skills they had, or you're worried? Don't wait - talk to your klinik or doctor", "Belum boleh, hilang kemahiran yang pernah ada, atau anda risau? Jangan tunggu - berbincang dengan klinik atau doktor") + "</strong>"),
    ("🗣️", f'<a href="speech.html">{x("Worried about your child's talking? See the speech delay guide", "Risau anak lambat bercakap? Lihat panduan speech delay")} →</a>'),
])}
<div class="acc-list">{ms}</div>
{src_line(x, [("CDC Learn the Signs. Act Early.", "https://www.cdc.gov/act-early/milestones/index.html")])}''')}
{tabpanel("gr", "sleep", f'''<section class="card"><h2>🕒 {x("Sleep in 24 hours (including naps)", "Tidur dalam 24 jam (termasuk tidur siang)")}</h2><ul class="price-list">{sleep_rows}</ul>
<p class="small muted">{x("Recommended ranges - every baby is different.", "Julat yang disyorkan - setiap bayi berbeza.")}</p></section>
<section class="card"><h2>🛏️ {x("Safe sleep", "Tidur selamat")}</h2><ul>{safe}</ul></section>
{src_line(x, [("AASM 2016", "https://jcsm.aasm.org/doi/10.5664/jcsm.5866"), ("National Sleep Foundation", "https://www.thensf.org/how-many-hours-of-sleep-do-you-really-need/"),
              (x("MyHEALTH: baby sleep", "MyHEALTH: gaya tidur bayi"), "http://www.myhealth.gov.my/gaya-tidur-bayi/")])}''')}
{tabpanel("gr", "myths", growth_myths(x))}
{ad("in_content", x)}
"""
    write_page(lang, "growth.html", x("Baby growth chart (WHO), milestones & sleep", "Carta tumbesaran bayi (WHO), perkembangan & tidur"),
               x("Check your baby's weight and length on the WHO growth chart (0-2 years), see milestones by month, and how much sleep babies need.",
                 "Semak berat dan panjang bayi pada carta tumbesaran WHO (0-2 tahun), perkembangan mengikut bulan, dan berapa banyak tidur yang bayi perlukan."),
               body, {"who": {"w": W["weight"], "l": W["length"]}})


def speech_myths(x):
    """Speech delay > 'Myths & facts' tab (9 Dec 2026). Sources + quotes in content/topics4.py above MYGOV_CHILD.
    Not in HOME_MYTH_PAGES: the two-languages and cartoons beliefs are already on the growth card, so the home
    'Myth or fact?' card would show them twice."""
    S = {
        "hd": (x("healthdirect (Australian Government): speech development", "healthdirect (Kerajaan Australia): perkembangan pertuturan"), t4.HEALTHDIRECT_SPEECH),
        "talk": (x("NHS: help your baby learn to talk", "NHS: bantu bayi belajar bercakap"), t4.NHS_TALK),
        "who": (x("WHO: activity, screens and sleep for under-5s", "WHO: aktiviti, skrin dan tidur kanak-kanak bawah 5 tahun"), t4.WHO_UNDER5),
        "kkm": (x("MyGOV: child health (KKM)", "MyGOV: kesihatan bayi dan kanak-kanak (KKM)"), t4.MYGOV_CHILD),
    }
    rows = [
        ("⏳", "no", x("'Just wait - they'll talk when they're ready'", "'Tunggu sajalah - nanti pandailah dia bercakap'"),
         x("Every child learns to talk at their own pace, but some signs mean your child should be checked: not trying to communicate by 12 months, or fewer than about 50 words by 2 years. KKM says to bring your child to the klinik if their development is late.",
           "Setiap anak belajar bercakap mengikut kadar sendiri, tetapi ada tanda yang bermaksud anak perlu diperiksa: tidak cuba berkomunikasi pada umur 12 bulan, atau kurang daripada kira-kira 50 perkataan pada umur 2 tahun. KKM menasihatkan ibu bapa membawa anak ke klinik jika perkembangannya lewat."),
         ["hd", "kkm"]),
        ("🗣️", "no", x("'Two languages at home make children talk late'", "'Dua bahasa di rumah buat anak lambat bercakap'"),
         x("Hearing more than one language at home does not cause speech or language delay. Talk to your child in the language you're most comfortable with - children adapt very well, even when each parent uses a different language.",
           "Mendengar lebih daripada satu bahasa di rumah tidak menyebabkan kelewatan pertuturan atau bahasa. Bercakaplah dengan anak dalam bahasa yang paling selesa bagi anda - kanak-kanak boleh menyesuaikan diri dengan sangat baik, walaupun ibu dan ayah menggunakan bahasa yang berbeza."),
         ["hd", "talk"]),
        ("📺", "no", x("'Cartoons and videos help children learn to talk'", "'Kartun dan video bantu anak cepat bercakap'"),
         x("WHO says screen time isn't recommended for babies under 1 or for 1-year-olds, and no more than 1 hour a day at age 2 - less is better. A TV on in the background makes it harder for your child to listen to you. Talking, playing and reading together help much more.",
           "WHO menyatakan masa skrin tidak disyorkan untuk bayi bawah 1 tahun atau kanak-kanak berumur 1 tahun, dan tidak lebih daripada 1 jam sehari pada umur 2 tahun - lebih kurang lebih baik. TV yang terpasang di latar belakang menyukarkan anak mendengar suara anda. Bercakap, bermain dan membaca bersama jauh lebih membantu."),
         ["who", "talk"]),
        ("👅", "info", x("'Tongue-tie is why my child talks late'", "'Anak lambat bercakap sebab lidah terikat (tongue-tie)'"),
         x("Tongue-tie may affect some children's speech, but there isn't enough clear evidence that it causes speech problems, and research is still going on. If you're worried, ask the doctor about a speech therapist and a hearing check.",
           "Lidah terikat mungkin menjejaskan pertuturan sesetengah kanak-kanak, tetapi belum ada bukti yang cukup jelas bahawa ia menyebabkan masalah pertuturan, dan kajian masih dijalankan. Jika anda risau, tanya doktor tentang rujukan kepada ahli terapi pertuturan dan ujian pendengaran."),
         ["hd"]),
        ("❓", "no", x("'Keep asking \"what's this?\" so they practise'", "'Selalu tanya \"ini apa?\" supaya dia berlatih'"),
         x("Testing your child puts them under pressure, and children learn better without it. Instead, name things as you go - 'Look, a cat' - and if they say a word wrong, just say it back the right way without telling them off.",
           "Menguji anak memberi tekanan kepadanya, dan kanak-kanak belajar lebih baik tanpa tekanan. Sebaliknya, sebut nama benda semasa anda bercakap - 'Tengok, kucing' - dan jika dia tersalah sebut, ulang perkataan itu dengan betul tanpa memarahinya."),
         ["hd", "talk"]),
        ("✅", "yes", x("What does help", "Yang benar-benar membantu"),
         x("Lots of talking, singing, playing and looking at books together, every day. If something worries you, bring your child and the health record book to your klinik kesihatan - the klinik checks development and can refer your child for speech therapy. Ask about a hearing test too.",
           "Banyak bercakap, menyanyi, bermain dan melihat buku bersama, setiap hari. Jika ada yang membimbangkan, bawa anak dan buku rekod kesihatannya ke klinik kesihatan - klinik memeriksa perkembangan anak dan boleh merujuknya untuk terapi pertuturan. Tanya juga tentang ujian pendengaran."),
         ["kkm", "hd", "talk"]),
    ]
    return f"""<section class="card"><h2>🧐 {x("Talking beliefs: what doctors say", "Kepercayaan tentang bercakap: apa kata doktor")}</h2>
<p>{x("Everyone has advice about children who talk late. Here's what doctors say about the common beliefs, and why. Tap a source to read it yourself.", "Semua orang ada nasihat tentang anak yang lambat bercakap. Ini kata doktor tentang kepercayaan yang biasa didengar, dan sebabnya. Tekan pada sumber untuk membacanya sendiri.")}</p>
<ul class="petua">{petua_items(x, S, rows)}</ul>
<p class="petua-go"><strong>{x("If something worries you, ask your klinik early.", "Jika ada yang membimbangkan, tanya klinik lebih awal.")}</strong></p>
<p class="tool-links"><a class="btn ghost" href="growth.html#myths">📈 {x("Growth beliefs", "Kepercayaan tentang tumbesaran")} →</a></p></section>"""


def p_speech(lang):
    """Speech delay / anak lambat bercakap (9 Dec 2026, owner: 'Do the speech-delay page'; renamed from 'Late talking' the same day). Plain guide, no tool, nothing saved.
    Sources and quotes in content/topics4.py above MYGOV_CHILD (KKM via MyGOV, the child health record book, healthdirect,
    NHS, WHO, CDC). No prices: no provider price was read."""
    x = tr(lang)
    # (age EN, age MS, EN, MS) - healthdirect, except the 18-month row (CDC, worded as on the growth page)
    ages = [
        ("1-4 months", "1-4 bulan", "Cries and makes cooing sounds", "Menangis dan mengagah"),
        ("4-8 months", "4-8 bulan", "Babbles and copies sounds", "Berceloteh dan meniru bunyi"),
        ("Around 12 months", "Sekitar 12 bulan", "Often says first words, like 'mama' or 'dada'",
         "Selalunya menyebut perkataan pertama, seperti 'mama' atau 'papa'"),
        ("18 months", "18 bulan", "Tries to say three or more words besides 'mama' or 'dada', and points to show you something interesting",
         "Cuba menyebut tiga perkataan atau lebih selain 'mama' atau 'papa', dan menunjuk untuk menunjukkan sesuatu yang menarik"),
        ("18 months to 2 years", "18 bulan hingga 2 tahun", "Uses about 50 words and starts putting 2 words together",
         "Menggunakan kira-kira 50 perkataan dan mula menggabungkan 2 perkataan"),
        ("2-3 years", "2-3 tahun", "Short sentences of 2 or 3 words, names everyday things, starts saying 'I', 'me', 'he' and 'she'",
         "Ayat pendek 2 atau 3 perkataan, menamakan benda biasa, dan mula menggunakan kata ganti seperti 'saya' dan 'dia'"),
        ("3-5 years", "3-5 tahun", "Conversations get longer and more complex", "Perbualan semakin panjang dan rumit"),
        ("By 5 years", "Menjelang 5 tahun", "Usually speaks in full sentences and asks lots of 'why?', 'what?' and 'who?' questions",
         "Biasanya bercakap dalam ayat penuh dan banyak bertanya 'kenapa?', 'apa?' dan 'siapa?'"),
    ]
    age_rows = "".join(f'<tr><th scope="row">{esc(x(ae, am))}</th><td>{esc(x(e, m))}</td></tr>' for ae, am, e, m in ages)
    lbl = lambda en, ms: "<strong>" + esc(x(en, ms)) + ":</strong> "
    flags = ico_list([
        ("1️⃣", lbl("By 12 months", "Pada umur 12 bulan")
         + esc(x("not trying to tell you things with sounds, gestures or words - especially when they want something or need help",
                 "tidak cuba memberitahu anda sesuatu dengan bunyi, isyarat tangan atau perkataan - terutamanya apabila dia mahukan sesuatu atau perlukan bantuan"))),
        ("2️⃣", lbl("By 2 years", "Pada umur 2 tahun")
         + esc(x("not saying about 50 words, or not yet putting words together", "belum menyebut kira-kira 50 perkataan, atau belum menggabungkan perkataan"))),
        ("↩️", lbl("At any age", "Pada bila-bila umur")
         + esc(x("stops saying words or loses skills they used to have", "berhenti menyebut perkataan atau hilang kemahiran yang pernah ada"))),
        ("👂", esc(x("You think your child may not hear well, or they keep getting ear infections",
                     "Anda rasa anak mungkin kurang mendengar, atau dia kerap mendapat jangkitan telinga"))),
        ("💭", esc(x("Something else about their talking worries you", "Ada perkara lain tentang pertuturannya yang membimbangkan anda"))),
    ])
    check = f"""<section class="card"><h2>🗓️ {x("What most children say, by age", "Apa yang kebanyakan kanak-kanak sebut, mengikut umur")}</h2>
<p class="small">{x("Every child learns to talk at their own pace, but most follow a similar pattern.", "Setiap anak belajar bercakap mengikut kadar sendiri, tetapi kebanyakannya melalui peringkat yang sama.")}</p>
<div class="table-wrap"><table class="sp-age"><thead><tr><th>{x("Age", "Umur")}</th><th>{x("Most children", "Kebanyakan kanak-kanak")}</th></tr></thead><tbody>{age_rows}</tbody></table></div></section>
<section class="card" id="sp-when"><h2>🩺 {x("When to see your klinik", "Bila perlu ke klinik")}</h2>
{flags}
<p><strong>{x("Bring your child to your klinik kesihatan - KKM advises this whenever a child's development is late. You don't need to wait for the next check-up date.",
               "Bawa anak ke klinik kesihatan - KKM menasihatkan ibu bapa berbuat demikian apabila perkembangan anak lewat. Tidak perlu menunggu tarikh pemeriksaan seterusnya.")}</strong></p></section>
{src_line(x, [(x("healthdirect (Australian Government): speech development", "healthdirect (Kerajaan Australia): perkembangan pertuturan"), t4.HEALTHDIRECT_SPEECH),
              ("CDC Learn the Signs. Act Early.", t4.CDC_MILESTONES), (x("MyGOV: child health (KKM)", "MyGOV: kesihatan bayi dan kanak-kanak (KKM)"), t4.MYGOV_CHILD)])}
<p class="tool-links"><a class="btn ghost" href="growth.html#milestones">🧩 {x("All milestones", "Semua perkembangan")} →</a> <a class="btn ghost" href="klinik.html#record-book">📘 {x("Record book & check-up schedule", "Buku rekod & jadual pemeriksaan")} →</a></p>"""

    steps = tl_list([
        ("🩺", esc(x("1. Start at your klinik kesihatan", "1. Mula di klinik kesihatan")),
         esc(x("Bring your child's health record book. The klinik checks growth and development at every check-up, and screens for early signs of autism (M-CHAT) at 18 months, 2 years and 3 years. Tell the nurse or doctor exactly what worries you.",
               "Bawa buku rekod kesihatan anak. Klinik memeriksa tumbesaran dan perkembangan pada setiap pemeriksaan, dan membuat saringan tanda awal autisme (M-CHAT) pada umur 18 bulan, 2 tahun dan 3 tahun. Beritahu jururawat atau doktor apa sebenarnya yang membimbangkan anda."))),
        ("👂", esc(x("2. Ask about a hearing test", "2. Tanya tentang ujian pendengaran")),
         esc(x("Children need to hear sounds clearly to learn to talk, and hearing loss can delay speech. Repeated ear infections and 'glue ear' (fluid behind the eardrum) are common causes of hearing problems in young children, and they can be treated.",
               "Kanak-kanak perlu mendengar bunyi dengan jelas untuk belajar bercakap, dan masalah pendengaran boleh melambatkan pertuturan. Jangkitan telinga yang berulang dan 'glue ear' (cecair di belakang gegendang telinga) ialah punca biasa masalah pendengaran dalam kalangan kanak-kanak kecil, dan boleh dirawat."))),
        ("🗣️", esc(x("3. Referral to speech therapy", "3. Rujukan ke terapi pertuturan")),
         esc(x("KKM offers speech therapy for communication, language and speech problems. The klinik doctor can refer your child to a family medicine specialist, a paediatrician or a speech therapist, and to KKM's early intervention programme for babies and children at risk.",
               "KKM menyediakan terapi pertuturan untuk masalah komunikasi, bahasa dan pertuturan. Doktor klinik boleh merujuk anak kepada pakar perubatan keluarga, pakar pediatrik atau ahli terapi pertuturan, dan kepada Program Intervensi Awal KKM untuk bayi dan kanak-kanak berisiko."))),
        ("🤝", esc(x("4. Community rehabilitation (PDK)", "4. Pemulihan Dalam Komuniti (PDK)")),
         esc(x("JKM's PDK programme runs in local communities for children and teenagers with disabilities, and language development is one of its activities. Apply through the voluntary welfare organisation (PSK) that runs the PDK centre near your home.",
               "Program PDK oleh JKM dijalankan dalam komuniti setempat untuk kanak-kanak dan remaja OKU, dan perkembangan bahasa ialah salah satu aktivitinya. Mohon melalui pertubuhan kebajikan sukarela (PSK) yang mengendalikan pusat PDK berhampiran rumah anda."))),
    ])
    help_tab = f"""<section class="card"><h2>👣 {x("Getting help in Malaysia, step by step", "Mendapatkan bantuan di Malaysia, langkah demi langkah")}</h2>
{steps}</section>
<section class="card"><h2>📝 {x("Before the klinik visit", "Sebelum ke klinik")}</h2>
{ico_list([
    ("✍️", esc(x("Write down the words your child says, and how they let you know what they want - pointing, pulling your hand, sounds or words",
                 "Catat perkataan yang anak sebut, dan cara dia memberitahu apa yang dia mahu - menunjuk, menarik tangan anda, bunyi atau perkataan"))),
    ("📅", esc(x("Note when you first noticed, and any words they used to say but have stopped", "Catat bila anda mula perasan, dan perkataan yang pernah dia sebut tetapi sudah berhenti"))),
    ("📘", esc(x("Bring the health record book", "Bawa buku rekod kesihatan"))),
])}</section>
<section class="card"><h2>💳 {x("If you go private", "Jika anda pilih swasta")}</h2>
{ico_list([
    ("💬", esc(x("Private speech therapy centres charge fees. Ask the price per session and how many sessions they expect before you start.",
                 "Pusat terapi pertuturan swasta mengenakan bayaran. Tanya harga setiap sesi dan berapa sesi yang dijangka sebelum bermula."))),
    ("🏠", esc(x("Ask what to practise at home between sessions", "Tanya apa yang perlu dilatih di rumah antara sesi"))),
])}</section>
<p class="hint">⏳ {x("Waiting for an appointment? Keep talking, reading and playing together every day.", "Menunggu temu janji? Teruskan bercakap, membaca dan bermain bersama setiap hari.")} <a href="#home">{x("Ideas for home", "Idea untuk di rumah")} →</a></p>
{src_line(x, [(x("MyGOV: child health record book", "MyGOV: buku rekod kesihatan bayi dan kanak-kanak"), t4.RECORD_BOOK),
              (x("MyGOV: child health (KKM)", "MyGOV: kesihatan bayi dan kanak-kanak (KKM)"), t4.MYGOV_CHILD),
              (x("MyGOV: KKM rehabilitation services", "MyGOV: perkhidmatan rehabilitasi KKM"), t4.MYGOV_OKU),
              (x("MyGOV: PDK", "MyGOV: PDK"), x(t4.MYGOV_PDK_EN, t4.MYGOV_PDK_MS)),
              (x("healthdirect: hearing and speech", "healthdirect: pendengaran dan pertuturan"), t4.HEALTHDIRECT_SPEECH)])}"""

    home = f"""<section class="card"><h2>🏠 {x("Everyday ways to help your child talk", "Cara harian membantu anak bercakap")}</h2>
{ico_list([
    ("💬", esc(x("Talk about what you're doing as you feed, bathe, cook or tidy up", "Ceritakan apa yang anda sedang buat semasa menyusu, memandikan, memasak atau mengemas"))),
    ("👉", esc(x("Name and point to things you both see: 'Look, a cat.' Later add more: 'Look, a black cat.'", "Sebut dan tunjuk benda yang anda berdua nampak: 'Tengok, kucing.' Kemudian tambah: 'Tengok, kucing hitam.'"))),
    ("📖", esc(x("Look at picture books together - you don't need to read the words, just talk about the pictures", "Lihat buku bergambar bersama - tak perlu baca perkataannya, cukup bercerita tentang gambarnya"))),
    ("🎵", esc(x("Sing songs with actions, and play peek-a-boo", "Nyanyikan lagu kanak-kanak yang ada gerakan tangan, dan main ci-luk-ba"))),
    ("➕", esc(x("Build on what they say: if they say 'sock off', reply 'Yes, we're taking your sock off'", "Tambah pada apa yang dia sebut: jika dia kata 'stokin buka', jawab 'Ya, kita buka stokin'"))),
    ("✅", esc(x("If they say a word wrong, say it back the right way - 'Yes, it's a cat' - without criticising or telling them off", "Jika dia tersalah sebut, ulang dengan betul - 'Ya, itu kucing' - tanpa mengkritik atau memarahinya"))),
    ("⏳", esc(x("Let your child lead, and give them plenty of time to answer", "Biar anak memulakan perbualan, dan beri dia masa yang cukup untuk menjawab"))),
    ("🙅", esc(x("Don't quiz them with 'what's this?' - children learn better without pressure", "Jangan uji dia dengan 'ini apa?' - kanak-kanak belajar lebih baik tanpa tekanan"))),
    ("📺", esc(x("Switch off the TV and radio in the background. WHO: no screen time for babies under 1 or for 1-year-olds, and no more than 1 hour a day at age 2",
                 "Tutup TV dan radio yang terpasang di latar belakang. WHO: tiada masa skrin untuk bayi bawah 1 tahun atau kanak-kanak berumur 1 tahun, dan tidak lebih daripada 1 jam sehari pada umur 2 tahun"))),
    ("🍭", esc(x("Give the dummy (puting) only at sleep time, and aim to stop by 12 months", "Beri puting hanya pada waktu tidur, dan cuba hentikan menjelang umur 12 bulan"))),
    ("🗣️", esc(x("Talk in the language you're most comfortable with - more than one language at home is fine", "Bercakap dalam bahasa yang paling selesa bagi anda - lebih daripada satu bahasa di rumah tidak mengapa"))),
])}</section>
{src_line(x, [(x("NHS: help your baby learn to talk", "NHS: bantu bayi belajar bercakap"), t4.NHS_TALK),
              (x("healthdirect (Australian Government)", "healthdirect (Kerajaan Australia)"), t4.HEALTHDIRECT_SPEECH),
              (x("WHO: screens for under-5s", "WHO: skrin untuk kanak-kanak bawah 5 tahun"), t4.WHO_UNDER5)])}"""

    tabs = tabbar(x, "sp", [
        ("check", "📋", "Is it late?", "Lambatkah?", x("By age", "Ikut umur"), "", "", False),
        ("help", "🩺", "Get help", "Dapatkan bantuan", x("Klinik & therapy", "Klinik & terapi"), "", "", False),
        ("home", "🏠", "Help at home", "Bantu di rumah", x("Everyday tips", "Tip harian"), "", "", False),
        ("myths", "🧐", "Myths & facts", "Mitos & fakta", x("What doctors say", "Kata doktor"), "", "", False),
    ], hash_ok=True, prompt=x("What do you want to know?", "Apa yang anda mahu tahu?"))
    body = f"""
{page_head(x, "🗣️", "t-speech", x("Mum & kids", "Ibu & anak"), x("Speech delay", "Anak lambat bercakap (speech delay)"),
           x("What most children say at each age, when to see your klinik, and how to help at home.",
             "Apa yang kebanyakan kanak-kanak boleh sebut pada setiap umur, bila perlu ke klinik, dan cara membantu di rumah."))}
{tabs}
{tabpanel("sp", "check", check)}
{tabpanel("sp", "help", help_tab)}
{tabpanel("sp", "home", home)}
{tabpanel("sp", "myths", speech_myths(x))}
{ad("in_content", x)}
"""
    write_page(lang, "speech.html", x("Speech delay in children: when to worry & where to get help", "Anak lambat bercakap (speech delay): bila perlu risau & di mana dapatkan bantuan"),
               x("What most children say from birth to 5 years, the signs that mean a klinik check, hearing tests, speech therapy and PDK in Malaysia, and everyday ways to help your child talk.",
                 "Apa yang kebanyakan kanak-kanak boleh sebut dari lahir hingga 5 tahun, tanda yang perlu diperiksa di klinik, ujian pendengaran, terapi pertuturan dan PDK di Malaysia, serta cara harian membantu anak bercakap."),
               body)


def p_solids(lang):
    x = tr(lang)
    rules = "".join(f"<li>{esc(x(e, m))}</li>" for e, m in tp.SOLIDS)
    body = f"""
{page_head(x, "🥣", "t-solids", x("Mum & kids", "Ibu & anak"), x("Baby's first foods", "Pengenalan makanan pejal"),
           x("Starting solids at 6 months - how much, what texture, and what to avoid.", "Mula makanan pejal pada 6 bulan - berapa banyak, tekstur dan apa yang perlu dielak."))}
<section class="card" id="sol-tool">
  <div class="due-row"><label class="field grow">{x("When was your baby born?", "Bila bayi anda lahir?")}<small class="field-hint">{x("Your baby's age for first foods is counted from the birth date.", "Umur bayi untuk makanan pertama dikira dari tarikh lahir.")}</small><input type="date" id="sol-birth"></label></div>
  <div id="sol-result" aria-live="polite"></div>
</section>
<section class="card"><h2>📋 {x("The basics (KKM)", "Asas (KKM)")}</h2><ul>{rules}</ul></section>
{solids_myths(x)}
<p class="hint">📘 {x("Your baby's health record book has a feeding guide too (pages 18-20).", "Buku rekod kesihatan bayi juga ada panduan pemakanan (muka surat 18-20).")}
<a href="klinik.html#record-book">{x("About the record book", "Tentang buku rekod")} →</a></p>
<p class="tool-links"><a class="btn ghost" href="prices.html#grp-food">🥣 {x("Baby food prices", "Harga makanan bayi")} →</a> <a class="btn ghost" href="growth.html">📈 {x("Baby's growth", "Tumbesaran bayi")} →</a></p>
{ad("in_content", x)}
{src_line(x, [(x("KKM infant feeding guideline", "Garis panduan pemakanan bayi KKM"), "https://hq.moh.gov.my/nutrition/wp-content/uploads/2023/12/GP_Baby_Book-1.pdf"),
              (x("KKM diet guide for children 2026", "Panduan diet kanak-kanak KKM 2026"), "https://hq.moh.gov.my/nutrition/wp-content/uploads/2026/09/4.-NOTA-POKET-PANDUAN-DIET-MALAYSIA-UNTUK-KANAK-KANAK-DAN-REMAJA-2026.pdf")])}
"""
    write_page(lang, "solids.html", x("Starting solids at 6 months (KKM guide)", "Pengenalan makanan pejal pada 6 bulan (panduan KKM)"),
               x("When and how to start solid food: 6 months, portions for 6-8 months, textures, and no salt, sugar, juice or honey before 1 year - from Malaysia's Ministry of Health.",
                 "Bila dan bagaimana mula makanan pejal: 6 bulan, sukatan untuk 6-8 bulan, tekstur, dan tiada garam, gula, jus atau madu sebelum 1 tahun - daripada Kementerian Kesihatan."),
               body)


def p_babylog(lang):
    x = tr(lang)
    btn = lambda k, ico, en, ms, cls="": f'<button type="button" class="log-btn {cls}" data-k="{k}"><span aria-hidden="true">{ico}</span>{esc(x(en, ms))}</button>'
    body = f"""
{page_head(x, "📝", "t-log", x("Mum & kids", "Ibu & anak"), x("Baby's daily log", "Rekod harian bayi"),
           x("Tap to record feeds, nappies and sleep. Saved only on this phone.", "Tekan untuk merekod susuan, lampin dan tidur. Disimpan dalam telefon ini sahaja."))}
<section class="card" id="log-tool">
  <p class="field-label">{x("Feed", "Susuan")}</p>
  <div class="log-grid">{btn("fl", "🤱", "Left breast", "Payudara kiri")}{btn("fr", "🤱", "Right breast", "Payudara kanan")}{btn("fb", "🍼", "Bottle", "Botol")}</div>
  <p class="field-label">{x("Nappy", "Lampin")}</p>
  <div class="log-grid">{btn("wet", "💧", "Wet", "Basah")}{btn("dirty", "💩", "Dirty", "Kotor (najis)")}</div>
  <p class="field-label">{x("Sleep", "Tidur")}</p>
  <div class="log-grid">{btn("sleep", "😴", "Fell asleep", "Mula tidur")}{btn("wake", "🌤️", "Woke up", "Bangun")}</div>
  <p class="hint" id="log-since" aria-live="polite"></p>
  <div class="log-nav"><button type="button" class="link-btn" id="log-prev" aria-label="{x("Previous day", "Hari sebelumnya")}">‹</button>
    <strong id="log-day"></strong><button type="button" class="link-btn" id="log-next" aria-label="{x("Next day", "Hari berikutnya")}">›</button></div>
  <div class="stats log-stats" id="log-sum"></div>
  <ul class="log-list" id="log-list"></ul>
  <p class="hint">{x("Tap ✕ to remove a mistake. Records older than 60 days are cleared automatically.", "Tekan ✕ untuk membuang kesilapan. Rekod lebih 60 hari dipadam secara automatik.")}</p>
  <p class="hint">📘 {x("This log stays on your phone. Your baby's weight, jabs and check-ups are kept in their health record book - the klinik fills it in.", "Log ini kekal dalam telefon anda. Berat, suntikan dan pemeriksaan bayi disimpan dalam buku rekod kesihatannya - klinik yang mengisinya.")}
  <a href="klinik.html#record-book">{x("About the record book & check-up schedule", "Tentang buku rekod & jadual pemeriksaan")} →</a></p>
</section>
<p class="tool-links"><a class="btn ghost" href="breastmilk.html">🤱 {x("Breastfeeding guide", "Panduan penyusuan")} →</a>
<a class="btn ghost" href="baby-health.html">🩺 {x("When to see the klinik", "Bila perlu ke klinik")} →</a></p>
{ad("in_content", x)}
"""
    write_page(lang, "baby-log.html", x("Baby feeding, nappy & sleep log", "Rekod susuan, lampin & tidur bayi"),
               x("A free baby tracker: tap to log breastfeeds, bottles, wet and dirty nappies and sleep - saved on your phone, no sign-up.",
                 "Penjejak bayi percuma: tekan untuk merekod susuan, botol, lampin basah dan kotor serta tidur - disimpan dalam telefon, tanpa daftar."),
               body)


def p_body(lang):
    x = tr(lang)
    sym = "".join(
        f'<details class="acc sym{" sym-urgent" if urg else ""}"><summary><span aria-hidden="true">{ico}</span> {esc(x(ne, nm))}</summary>'
        f'<div class="sym-try"><strong>{x("Try this:", "Cuba ini:")}</strong><ul>'
        + "".join(f"<li>{esc(t.strip().rstrip('.'))}</li>" for t in x(te, tm).split(". ") if t.strip())
        + f'</ul></div><div class="sym-when"><strong>{x("See your klinik if:", "Jumpa klinik jika:")}</strong><ul>'
        + "".join(f"<li>{esc(t.strip().rstrip('.'))}</li>" for t in x(we, wm).split(". ") if t.strip())
        + '</ul></div></details>'
        for ico, ne, nm, te, tm, we, wm, urg in t2.SYMPTOMS)
    wg_rows = "".join(
        f'<tr><td>{x(lab_en, lab_ms)}</td><td>{band}</td><td class="num">{lo:g}–{hi:g} kg</td><td class="num">{wl:g}–{wh:g} kg</td></tr>'
        for (up, lo, hi, wl, wh, k), (lab_en, lab_ms, band) in zip(t2.WEIGHT_GAIN, [
            ("Underweight", "Kurang berat badan", "&lt;18.5"), ("Normal", "Normal", "18.5–24.9"),
            ("Overweight", "Lebih berat badan", "25.0–29.9"), ("Obese", "Obes", "≥30.0")]))
    food = "".join(f"<li>{esc(x(e, m))}</li>" for e, m in t2.IRON_FOOD)
    tabs = tabbar(x, "bd", [
        ("sym", "🤔", "Is this normal?", "Normalkah ini?", x("13 common symptoms", "13 simptom biasa"), "", "", False),
        ("weight", "⚖️", "Weight gain", "Kenaikan berat", x("Your healthy range", "Julat sihat anda"), "", "", False),
        ("hb", "🩸", "Low HB (anaemia)", "HB rendah (anemia)", x("Below 11 g/dL", "Bawah 11 g/dL"), "", "", False),
    ], hash_ok=True, prompt=x("What do you want to check?", "Apa yang anda mahu semak?"))
    body = f"""
{page_head(x, "🤰", "t-body", x("Pregnant", "Sedang hamil"), x("Body changes & symptoms", "Perubahan badan & simptom"),
           x("What's normal in pregnancy, and when to see your klinik.", "Apa yang normal semasa hamil, dan bila perlu ke klinik."))}
{tabs}
{tabpanel("bd", "sym", f'''<p class="dp-intro">{x("Tap a symptom for self-care tips and the signs that mean you should see your klinik. Red ones can be serious.", "Tekan simptom untuk tip penjagaan diri dan tanda yang perlu ke klinik. Yang merah boleh menjadi serius.")}</p>
<div class="acc-list">{sym}</div>
<p class="tool-links"><a class="btn ghost" href="labour.html">⏱️ {x("Kick counter", "Pengira tendangan")} →</a> <a class="btn ghost" href="antenatal.html">🩺 {x("Antenatal check-ups", "Pemeriksaan antenatal")} →</a></p>''')}
{tabpanel("bd", "weight", f'''<section class="card" id="wg-tool">
  <div class="q-fields gr-fields">
    <label class="field">{x("Height (cm)", "Tinggi (cm)")}<input type="number" id="wg-h" min="120" max="220" inputmode="decimal" placeholder="158"></label>
    <label class="field">{x("Weight before pregnancy (kg)", "Berat sebelum hamil (kg)")}<input type="number" id="wg-w0" min="30" max="200" step="0.1" inputmode="decimal" placeholder="55"></label>
    <label class="field">{x("How many weeks pregnant are you?", "Berapa minggu anda hamil sekarang?")}<input type="number" id="wg-wk" min="4" max="42" inputmode="numeric"></label>
    <label class="field">{x("Weight now (kg)", "Berat sekarang (kg)")}<input type="number" id="wg-w1" min="30" max="220" step="0.1" inputmode="decimal"></label>
  </div>
  <div id="wg-result" aria-live="polite"></div>
  <p class="hint">{x("Saved only on this phone. Your klinik weighs you at each visit - follow their advice.", "Disimpan dalam telefon ini sahaja. Klinik menimbang anda pada setiap lawatan - ikut nasihat mereka.")}</p>
</section>
<div class="table-wrap"><table class="wg-table"><thead><tr><th>{x("BMI before pregnancy", "BMI sebelum hamil")}</th><th></th><th class="num">{x("Whole pregnancy", "Sepanjang kehamilan")}</th><th class="num">{x("Per week (from week 13)", "Seminggu (dari minggu 13)")}</th></tr></thead><tbody>{wg_rows}</tbody></table></div>
<p class="small muted">{x("First 12 weeks: 0.5 - 2.0 kg for everyone. From KKM's Rekod Kesihatan Ibu (pink book), which uses the US Institute of Medicine 2009 guide.", "12 minggu pertama: 0.5 - 2.0 kg untuk semua. Daripada Rekod Kesihatan Ibu KKM (buku pink), berdasarkan panduan Institute of Medicine (AS) 2009.")}
<a href="{t2.KIK}" target="_blank" rel="noopener">KKM ↗</a></p>''')}
{tabpanel("bd", "hb", f'''<section class="card"><h2>{x("What the numbers mean", "Maksud bacaan HB")}</h2>
<ul class="price-list hb-list">
<li><span>{x("11 g/dL or more", "11 g/dL ke atas")}</span><strong>{x("Normal", "Normal")}</strong></li>
<li><span>9 – {x("below", "bawah")} 11</span><strong>{x("Mild anaemia", "Anemia ringan")}</strong></li>
<li><span>7 – {x("below", "bawah")} 9</span><strong>{x("Moderate", "Sederhana")}</strong></li>
<li><span>{x("Below 7", "Bawah 7")}</span><strong>{x("Severe - needs urgent care", "Teruk - perlu rawatan segera")}</strong></li></ul>
<p class="small muted">{x("From the HB chart in your pink book.", "Daripada carta HB dalam buku pink anda.")}</p></section>
<section class="card"><h2>{x("Signs", "Tanda-tanda")}</h2>
{chip_row([x("Tired or weak", "Letih atau lemah"), x("Breathless", "Sesak nafas"), x("Heart racing", "Jantung berdebar"), x("Light-headed", "Pening"), x("Looking pale", "Kelihatan pucat")])}
<p class="small muted">{x("Some mums have no signs - that's why the klinik checks your blood.", "Sesetengah ibu tiada tanda - sebab itu klinik memeriksa darah anda.")}</p></section>
<section class="card"><h2>{x("What helps", "Apa yang membantu")}</h2>
{ico_list([
    ("💊", x("Iron tablets for all pregnant mums (KKM) - take them as your klinik says; a higher dose if you're anaemic", "Pil zat besi untuk semua ibu hamil (KKM) - ambil seperti yang diarahkan klinik; dos lebih tinggi jika anda anemia")),
    ("🍽️", x("Take them with or after food to reduce stomach upset", "Ambil bersama atau selepas makan untuk mengurangkan rasa tidak selesa")),
    ("🍊", x("A glass of orange juice may help you absorb iron", "Segelas jus oren boleh membantu penyerapan zat besi")),
    ("☕", x("Lots of tea, coffee and milk make iron harder to absorb - have them away from meals and tablets", "Teh, kopi dan susu yang banyak menyukarkan penyerapan zat besi - ambil jauh dari waktu makan dan pil")),
])}
<h2>{x("Iron-rich food", "Makanan kaya zat besi")}</h2><ul>{food}</ul></section>''')}
{danger(x)}
{ad("in_content", x)}
{src_line(x, [(x("KKM Perinatal Care Manual", "Manual Penjagaan Perinatal KKM"), t2.PCM), (x("KKM pink book", "Buku pink KKM"), t2.KIK),
              ("NHS: common symptoms", "https://www.nhs.uk/pregnancy/common-symptoms/"), ("NHS: anaemia", "https://www.nhs.uk/conditions/iron-deficiency-anaemia/")])}
"""
    write_page(lang, "pregnancy-body.html", x("Pregnancy symptoms, weight gain & low HB", "Simptom kehamilan, kenaikan berat badan & HB rendah"),
               x("Is it normal? Morning sickness, heartburn, back pain, swelling, bleeding and more - with when to see your klinik. Plus KKM's healthy weight-gain ranges and what low HB means.",
                 "Normalkah? Alahan, pedih ulu hati, sakit belakang, bengkak, pendarahan dan lain-lain - serta bila perlu ke klinik. Juga julat kenaikan berat badan sihat KKM dan maksud HB rendah."),
               body, {"wg": [list(r) for r in t2.WEIGHT_GAIN]})


def p_recovery(lang):
    x = tr(lang)
    red = "".join(f"<li>{esc(x(e, m))}</li>" for e, m in t2.POSTNATAL_RED)
    tabs = tabbar(x, "rc", [
        ("body", "🩹", "Your body", "Badan anda", x("Bleeding, stitches, pelvic floor", "Darah nifas, jahitan, otot pelvis"), "", "", False),
        ("visits", "🏥", "Check-ups", "Pemeriksaan", x("Home visits & 1 month", "Lawatan rumah & 1 bulan"), "", "", False),
        ("family", "💞", "Sex & family planning", "Hubungan & perancang keluarga", x("You can get pregnant again soon", "Anda boleh hamil semula dengan cepat"), "", "", False),
        ("myths", "🧐", "Myths & facts", "Mitos & fakta", x("What doctors say", "Kata doktor"), "", "", False),
    ], hash_ok=True, prompt=x("What do you want to know?", "Apa yang anda mahu tahu?"))
    body = f"""
{page_head(x, "🌷", "t-recover", x("New mum", "Ibu baharu"), x("Recovering after birth", "Pemulihan selepas bersalin"),
           x("How your body heals, your check-ups, and planning your family.", "Bagaimana badan pulih, pemeriksaan anda, dan merancang keluarga."))}
<aside class="box danger"><h2>{x("Go to hospital straight away if you have:", "Pergi ke hospital segera jika anda mengalami:")}</h2><ul>{red}</ul>
<p>{x("Feeling very low, or thoughts of harming yourself or your baby:", "Berasa sangat sedih, atau terfikir untuk mencederakan diri atau bayi:")} <a href="feelings.html">{x("get help now", "dapatkan bantuan sekarang")}</a> · <strong>999</strong> · Talian HEAL 15555</p></aside>
{tabs}
{tabpanel("rc", "body", f'''<section class="card"><h2>🩸 {x("Bleeding after birth (nifas)", "Darah nifas")}</h2>
{tl_list([
    ("🩸", x("First few weeks", "Beberapa minggu pertama"), x("Bleeding carries on, gradually turning brownish and getting less", "Pendarahan berterusan, beransur-ansur menjadi keperangan dan berkurang")),
    ("✨", x("6 to 8 weeks", "6 hingga 8 minggu"), x("It has usually stopped", "Biasanya sudah berhenti")),
])}
{ico_list([("🩺", x("Pass large clots? Tell your nurse", "Keluar ketulan darah yang besar? Beritahu jururawat"))])}</section>
<section class="card"><h2>✂️ {x("Caesarean wound", "Luka pembedahan caesarean")}</h2>
{ico_list([
    ("🧼", x("Gently clean and dry the wound every day", "Bersihkan dan keringkan luka dengan lembut setiap hari")),
    ("🐢", x("Take things slowly - lifting heavy things and driving may need to wait about 6 weeks", "Bertenang - mengangkat barang berat dan memandu mungkin perlu ditangguh lebih kurang 6 minggu")),
])}
<h2>{x("See your klinik straight away if the wound", "Jumpa klinik segera jika luka")}</h2>
{chip_row([x("Gets redder", "Semakin merah"), x("Gets more painful or swollen", "Semakin sakit atau bengkak"), x("Leaks pus or bad-smelling fluid", "Keluar nanah atau cecair berbau busuk")])}</section>
<section class="card"><h2>💪 {x("Pelvic floor exercises", "Senaman otot pelvis")}</h2>
{tl_list([
    ("🤏", "1", x("Squeeze the muscles you'd use to stop a wee - try not to pull your tummy in", "Kemut otot yang digunakan untuk menahan kencing - cuba jangan tarik perut ke dalam")),
    ("⏱️", "2", x("Hold for 2 seconds, then relax. Repeat 10 times, breathing normally", "Tahan 2 saat, kemudian lepaskan. Ulang 10 kali sambil bernafas seperti biasa")),
    ("📈", "3", x("Slowly build up to holding for 10 seconds - it can take a few months to help", "Tingkatkan perlahan-lahan sehingga dapat menahan 10 saat - mungkin mengambil masa beberapa bulan untuk membantu")),
])}
<p class="small muted">{x("Still leaking urine? Tell the doctor at your postnatal check.", "Masih terkencing? Beritahu doktor semasa pemeriksaan selepas bersalin.")}</p></section>''')}
{tabpanel("rc", "visits", f'''<section class="card"><h2>{x("Your postnatal care", "Penjagaan selepas bersalin anda")}</h2>
{ico_list([
    ("🏠", x("A klinik kesihatan nurse visits you at home regularly after the birth", "Jururawat klinik kesihatan membuat lawatan ke rumah secara berkala selepas bersalin")),
    ("🗓️", x("Check-up at the klinik kesihatan one month after the birth", "Pemeriksaan di klinik kesihatan sebulan selepas bersalin")),
])}
<h2>{x("They check", "Mereka memeriksa")}</h2>
{chip_row([x("Your bleeding", "Darah nifas"), x("Blood pressure", "Tekanan darah"), x("Wound and stitches", "Luka dan jahitan"), x("Breastfeeding", "Penyusuan"), x("How you're feeling", "Perasaan anda"), x("Your baby", "Bayi anda")])}
{ico_list([("💬", x("Tell them about anything that worries you - even if it seems small", "Beritahu mereka apa sahaja yang membimbangkan anda - walaupun nampak kecil"))])}
<p class="hint">📘 {x("Bring your baby's health record book to klinik visits.", "Bawa buku rekod kesihatan bayi setiap kali ke klinik.")}
<a href="klinik.html#record-book">{x("About the record book & check-up schedule", "Tentang buku rekod & jadual pemeriksaan")} →</a></p></section>''')}
{tabpanel("rc", "family", f'''<section class="card"><h2>{x("You can get pregnant before your first period", "Anda boleh hamil sebelum haid pertama")}</h2>
{ico_list([
    ("🤰", x("You can get pregnant again even before your first period (KKM)", "Ibu boleh hamil semula walaupun sebelum haid pertama (KKM)")),
    ("🤱", x("Breastfeeding is not reliable birth control", "Penyusuan susu ibu bukan cara mencegah kehamilan yang boleh dipercayai")),
    ("🗓️", x("Get family planning advice at your klinik within one month of the birth", "Dapatkan nasihat perancang keluarga di klinik dalam masa sebulan selepas bersalin")),
    ("❤️", x("Sex can start again once the bleeding has stopped and any stitches have healed - usually 4 to 6 weeks after the birth", "Hubungan suami isteri boleh disambung semula selepas darah nifas berhenti dan jahitan sembuh - biasanya 4 hingga 6 minggu selepas bersalin")),
])}</section>
<section class="card"><h2>{x("Where to get help", "Di mana mendapatkan bantuan")}</h2>
{ico_list([("🏥", x("Your klinik kesihatan, or LPPKN (National Population and Family Development Board), gives family planning advice and methods", "Klinik kesihatan, atau LPPKN (Lembaga Penduduk dan Pembangunan Keluarga Negara), menawarkan nasihat dan kaedah perancang keluarga"))])}
{chip_row([x("Pills", "Pil"), x("Injections", "Suntikan"), x("Implants", "Implan"), x("IUDs", "IUD")])}
<a class="btn ghost" href="https://www.malaysia.gov.my/en/categories/family-institution/-family-planning" target="_blank" rel="noopener">MyGOV ↗</a></section>''')}
{tabpanel("rc", "myths", recovery_myths(x))}
{ad("in_content", x)}
{src_line(x, [(x("KKM Perinatal Care Manual", "Manual Penjagaan Perinatal KKM"), t2.PCM), ("MyGOV", t2.MYGOV_POSTNATAL),
              ("NHS: your body after birth", "https://www.nhs.uk/pregnancy/labour-and-birth/your-body/"), ("NHS: caesarean recovery", "https://www.nhs.uk/tests-and-treatments/caesarean-section/recovery/"),
              (x("NHS: your post-pregnancy body", "NHS: badan anda selepas hamil"), t4.NHS_POST_BODY)])}
"""
    write_page(lang, "recovery.html", x("Recovering after birth: bleeding, stitches & check-ups", "Pemulihan selepas bersalin: darah nifas, jahitan & pemeriksaan"),
               x("How long bleeding lasts after birth, caesarean wound care, pelvic floor exercises, KKM postnatal visits, family planning - and the warning signs that need a hospital.",
                 "Berapa lama darah nifas, penjagaan luka caesarean, senaman otot pelvis, lawatan postnatal KKM, perancang keluarga - dan tanda bahaya yang perlu ke hospital."),
               body)


def _lis(x, items):
    return "".join(f"<li>{esc(x(e, m))}</li>" for e, m in items)


def bh_tabs(x):
    """Baby health > Fever, Crying, Poo, Nappy rash and Teething tabs (short one-liners since 3 Dec 2026).
    Sources: t2.PCM, NHS fever in children, colic, teething, t4.NHS_NAPPY_RASH."""
    fever = f'''<section class="card">
{ico_list([
    ("🌡️", x("High temperature = 38°C or more. Measure under the armpit with a digital thermometer", "Suhu tinggi = 38°C atau lebih. Ukur di bawah ketiak dengan termometer digital")),
])}
<h2>{x("When to get help", "Bila perlu bantuan")}</h2>
{ico_list([
    ("🏥", "<strong>" + x("Under 3 months and 38°C or more: klinik or hospital now", "Bawah 3 bulan dan 38°C atau lebih: klinik atau hospital sekarang") + "</strong>"),
    ("🩺", x("3 to 6 months and 39°C or more: see a doctor today", "3 hingga 6 bulan dan 39°C atau lebih: jumpa doktor hari ini")),
    ("📅", x("Fever for 5 days or more: see a doctor", "Demam 5 hari atau lebih: jumpa doktor")),
    ("⚡", x("A fit with the fever: go to hospital", "Sawan semasa demam: pergi ke hospital")),
])}
<h2>{x("At home", "Di rumah")}</h2>
{ico_list([
    ("🤱", x("Keep breastfeeding or giving fluids", "Teruskan menyusu atau beri cecair")),
    ("🚫", x("Don't undress your baby or sponge them down to cool them", "Jangan buka semua pakaian bayi atau lap badannya untuk menyejukkan")),
])}
<p class="tool-links"><a class="btn ghost" href="#myths">🧐 {x("Blankets, cold water, a spoon in the mouth: what doctors say", "Selimut, air sejuk, sudu dalam mulut: apa kata doktor")} →</a></p></section>'''
    cry = f'''<section class="card"><h2>{x("Colic", "Kolik")}</h2>
{tl_list([
    ("👶", x("About 2 weeks", "Sekitar 2 minggu"), x("It usually starts - KKM says 10-25% of newborns get it", "Biasanya bermula - KKM menyatakan 10-25% bayi baru lahir mengalaminya")),
    ("🌤️", x("By 4 months", "Menjelang 4 bulan"), x("It should settle", "Sepatutnya reda")),
])}
{ico_list([
    ("🧍", x("Hold your baby upright during feeds, and burp them after", "Pegang bayi tegak semasa menyusu, dan sendawakan selepas itu")),
    ("🌯", x("Try swaddling, walking with your baby on your shoulder, or gentle rocking", "Cuba bedung, berjalan sambil bayi di bahu, atau buai perlahan-lahan")),
])}</section>
<aside class="box danger"><h2>{x("Never shake a baby", "Jangan sekali-kali menggoncang bayi")}</h2>
<p>{x("Shaking can cause serious brain injury or death.", "Menggoncang boleh menyebabkan kecederaan otak yang serius atau kematian.")}</p>
<ul><li>{x("Stressed or angry? Put your baby somewhere safe, like their cot, and step away for a few minutes", "Tertekan atau marah? Letakkan bayi di tempat selamat seperti katilnya dan beredar seketika")}</li>
<li>{x("Can't cope, or your baby can't be comforted? Go to your klinik or hospital", "Tidak dapat menghadapinya, atau bayi tidak dapat ditenangkan? Pergi ke klinik atau hospital")}</li>
<li>{x("A weak, high-pitched or unusual cry: see a doctor urgently", "Tangisan yang lemah, nyaring atau luar biasa: jumpa doktor segera")}</li></ul></aside>'''
    poo = f'''<section class="card">
{ico_list([
    ("🟡", x("Breastfed babies: soft yellow poo - often several times a day in the first weeks", "Bayi menyusu badan: najis kuning yang lembut - selalunya beberapa kali sehari pada minggu-minggu awal")),
])}
<h2>{x("See your klinik straight away", "Jumpa klinik segera")}</h2>
{chip_row([x("Pale, white or clay-coloured poo", "Najis pucat, putih atau seperti tanah liat"), x("Dark yellow or brown pee", "Air kencing kuning pekat atau perang")])}
{ico_list([
    ("🫀", x("It can be a liver problem (biliary atresia) - KKM says these babies need to see a surgeon before 2 months of age", "Ia mungkin masalah hati (atresia biliari) - KKM menyatakan bayi ini perlu berjumpa pakar bedah sebelum umur 2 bulan")),
    ("📸", x("Take a photo or keep the nappy to show the doctor", "Ambil gambar atau simpan lampin untuk ditunjukkan kepada doktor")),
])}
<h2>{x("See a doctor today", "Jumpa doktor hari ini")}</h2>
{chip_row([x("Green vomit", "Muntah hijau"), x("Blood in poo", "Darah dalam najis"), x("Fewer wet nappies than usual", "Lampin basah kurang daripada biasa")])}
<p class="tool-links"><a class="btn ghost" href="newborn-care.html#jaundice">🟡 {x("Jaundice (kuning)", "Kuning (jaundis)")} →</a> <a class="btn ghost" href="baby-log.html">📝 {x("Count nappies", "Kira lampin")} →</a></p></section>'''
    rash = f'''<section class="card">
{ico_list([
    ("🔄", x("Change nappies often", "Tukar lampin dengan kerap")),
    ("💧", x("Clean the skin with warm water after each wee or poo", "Bersihkan kulit dengan air suam setiap kali bayi kencing atau membuang air besar")),
    ("🧴", x("Protect the skin with a barrier cream containing zinc oxide", "Lindungi kulit dengan krim pelindung yang mengandungi zink oksida")),
    ("🚫", x("No wipes with alcohol, baby powder or cornstarch", "Elakkan tisu basah beralkohol, bedak bayi atau tepung jagung")),
    ("💊", x("Steroid cream only if your doctor prescribes it", "Krim steroid hanya jika diberi oleh doktor")),
])}
<h2>{x("See your klinik if", "Jumpa klinik jika")}</h2>
{ico_list([
    ("🍄", x("A moist red rash with little white or yellow spots - may be thrush (a fungal rash), which needs an antifungal cream", "Ruam merah yang lembap dengan bintik putih atau kuning - mungkin jangkitan kulat, yang perlu krim antikulat")),
    ("🩺", x("It doesn't go away, spreads, or your baby has a fever", "Ruam tidak hilang, merebak, atau bayi demam")),
])}</section>'''
    teeth = f'''<section class="card">
{tl_list([
    ("🦷", x("Around 6 months", "Sekitar 6 bulan"), x("Most babies start teething", "Kebanyakan bayi mula tumbuh gigi")),
])}
{ico_list([
    ("🌡️", x("Temperature may rise a little - but teething doesn't cause a high fever (38°C or more). If your baby has one, look for another cause", "Suhu mungkin naik sedikit - tetapi tumbuh gigi tidak menyebabkan demam tinggi (38°C atau lebih). Jika bayi demam tinggi, mungkin ada punca lain")),
    ("🧊", x("A teething ring cooled in the fridge (never the freezer), cuddles and play can help", "Gelang gigitan yang disejukkan dalam peti sejuk (bukan peti beku), pelukan dan bermain boleh membantu")),
    ("📿", "<strong>" + x("Never tie anything around your baby's neck - including teething necklaces. It's a choking risk", "Jangan ikat apa-apa di leher bayi - termasuk rantai tumbuh gigi. Ia boleh menyebabkan tercekik") + "</strong>"),
    ("💊", x("Pain-relief gels for adults aren't suitable for babies - ask your pharmacist", "Gel penahan sakit untuk orang dewasa tidak sesuai untuk bayi - tanya ahli farmasi")),
])}</section>'''
    return fever, cry, poo, rash, teeth


def p_babyhealth(lang):
    x = tr(lang)
    bh_fever, bh_cry, bh_poo, bh_rash, bh_teeth = bh_tabs(x)
    urgent = _lis(x, [
        ("Blue, grey or very pale lips or tongue", "Bibir atau lidah biru, kelabu atau sangat pucat"),
        ("A fit (seizure)", "Sawan"),
        ("Very sleepy, floppy or hard to wake", "Sangat mengantuk, lembik atau susah dikejutkan"),
        ("Breathing very fast or struggling to breathe", "Bernafas sangat laju atau susah bernafas"),
        ("Not feeding, or vomiting green fluid, or a swollen tummy", "Tidak mahu menyusu, muntah cecair hijau, atau perut kembung"),
        ("A rash that doesn't fade when you press a glass on it", "Ruam yang tidak hilang apabila ditekan dengan gelas"),
        ("Dry nappies, sunken eyes or no tears when crying", "Lampin kering, mata cengkung atau menangis tanpa air mata"),
        ("Under 3 months old with a temperature of 38°C or higher", "Bayi bawah 3 bulan dengan suhu 38°C atau lebih"),
    ])
    tabs = tabbar(x, "bh", [
        ("fever", "🌡️", "Fever", "Demam", "38°C+", "", "", False),
        ("cry", "😭", "Crying & colic", "Menangis & kolik", x("Never shake", "Jangan goncang"), "", "", False),
        ("poo", "💩", "Poo & pee", "Najis & air kencing", x("Pale poo = klinik", "Najis pucat = klinik"), "", "", False),
        ("rash", "🧷", "Nappy rash", "Ruam lampin", x("Zinc cream", "Krim zink"), "", "", False),
        ("teeth", "🦷", "Teething", "Tumbuh gigi", x("Around 6 months", "Sekitar 6 bulan"), "", "", False),
        ("myths", "🧐", "Myths & facts", "Mitos & fakta", x("What doctors say", "Kata doktor"), "", "", False),
    ], hash_ok=True, prompt=x("What's worrying you?", "Apa yang membimbangkan anda?"))
    body = f"""
{page_head(x, "🩺", "t-bhealth", x("Mum & kids", "Ibu & anak"), x("Baby health: when to see the klinik", "Kesihatan bayi: bila perlu ke klinik"),
           x("Fever, crying, poo, rashes and teething - what's normal and what isn't.", "Demam, menangis, najis, ruam dan tumbuh gigi - apa yang normal dan apa yang tidak."))}
<aside class="box danger"><h2>{x("Go to hospital now, or call 999, if your baby has:", "Pergi ke hospital sekarang, atau hubungi 999, jika bayi anda:")}</h2><ul>{urgent}</ul>
<p>{x("Trust your instinct - if you feel something is seriously wrong, get help.", "Percayai naluri anda - jika anda rasa ada sesuatu yang tidak kena, dapatkan bantuan.")}</p></aside>
{myklinik(x)}
<p class="hint rb-hint">📘 {x("Going to the klinik or hospital? Bring your baby's health record book.", "Ke klinik atau hospital? Bawa buku rekod kesihatan bayi.")}
<a href="klinik.html#record-book">{x("About the record book & check-up schedule", "Tentang buku rekod & jadual pemeriksaan")} →</a></p>
{tabs}
{tabpanel("bh", "fever", bh_fever)}\n{tabpanel("bh", "cry", bh_cry)}\n{tabpanel("bh", "poo", bh_poo)}\n{tabpanel("bh", "rash", bh_rash)}\n{tabpanel("bh", "teeth", bh_teeth)}\n{tabpanel("bh", "myths", babyhealth_myths(x))}
<p class="tool-links"><a class="btn ghost" href="illnesses.html">🤒 {x("HFMD, diarrhoea, cough & dengue", "HFMD, cirit-birit, batuk & denggi")} →</a> <a class="btn ghost" href="newborn-care.html">🛁 {x("Newborn care", "Penjagaan bayi baru lahir")} →</a></p>
{ad("in_content", x)}
{src_line(x, [(x("KKM Perinatal Care Manual", "Manual Penjagaan Perinatal KKM"), t2.PCM), ("NHS: fever in children", "https://www.nhs.uk/conditions/fever-in-children/"),
              ("NHS: colic", "https://www.nhs.uk/conditions/colic/"), ("NHS: teething", "https://www.nhs.uk/baby/babys-development/teething/tips-for-helping-your-teething-baby/"),
              (x("NHS: nappy rash", "NHS: ruam lampin"), t4.NHS_NAPPY_RASH)])}
"""
    write_page(lang, "baby-health.html", x("Baby fever, crying, poo & rashes: when to see the klinik", "Demam, tangisan, najis & ruam bayi: bila perlu ke klinik"),
               x("When a baby's fever needs a doctor, colic and never shaking a baby, pale poo, nappy rash and teething - with the danger signs that need a hospital.",
                 "Bila demam bayi perlu doktor, kolik dan jangan menggoncang bayi, najis pucat, ruam lampin dan tumbuh gigi - serta tanda bahaya yang perlu ke hospital."),
               body)


def carseat_buy(x):
    """Child safety > Car seats: how to buy a legal seat + Shopee link (4 Dec 2026). Shopee can't vouch for a listing, so the
    parent checks the approval label themselves (JPJ CRS page: UN R44 or R129)."""
    url = config.AFFILIATE_LINKS.get("car_seat") or config.SHOP_SEARCH_URL.format(q=quote_plus("infant car seat R129"))
    return f'''<section class="card" id="buy-car-seat"><h2>{x("Buying a car seat", "Membeli kerusi keselamatan")}</h2>
{ico_list([
    ("🏷️", "<strong>" + x("Check the approval label on the seat: a circled 'E' and 'R44' or 'R129'", "Semak label kelulusan pada kerusi: huruf 'E' dalam bulatan dan 'R44' atau 'R129'") + "</strong> - " + x("the law needs one of these", "undang-undang memerlukan salah satu")),
    ("📸", x("Buying online? Ask the seller for a photo of the label before you pay", "Beli dalam talian? Minta penjual hantar gambar label sebelum anda bayar")),
    ("👶", x("For a newborn: a rear-facing seat that starts from birth (from 0 kg or 40 cm)", "Untuk bayi baru lahir: kerusi menghadap belakang yang boleh digunakan sejak lahir (dari 0 kg atau 40 cm)")),
    ("🚗", x("Check it fits your car - see below", "Pastikan ia muat dalam kereta anda - lihat di bawah")),
])}
<div class="btn-row"><a class="btn" href="{esc(url)}" target="_blank" rel="sponsored nofollow noopener">🛒 {x("Shop car seats on Shopee", "Beli kerusi keselamatan di Shopee")}</a>
{tip(x("Shopee can't promise every listing meets the law - check the label yourself. Some shop links are affiliate links: we may earn a small commission at no extra cost to you.",
       "Shopee tidak dapat menjamin setiap penjual mematuhi undang-undang - semak label sendiri. Sesetengah pautan kedai ialah pautan afiliasi: kami mungkin menerima komisen kecil tanpa kos tambahan kepada anda."), x)}</div></section>'''


def _seat_key(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def carseat_price_list():
    """site-data/carseat-prices.json (official Malaysian stores, checked on a date) -> {seat key: seat dict}, checked date"""
    p = os.path.join(HERE, "site-data", "carseat-prices.json")
    if not os.path.exists(p):
        return {}, ""
    with open(p, encoding="utf-8") as f:
        P = json.load(f)
    out = {}
    for s in P["seats"]:
        if s.get("price_rm"):
            s["pay"] = min(s["price_rm"], s.get("sale_rm") or s["price_rm"])
            out[_seat_key(s["brand"] + " " + s["model"])] = s
            for a in s.get("aka", []):
                out[_seat_key(a)] = s
    return out, P.get("checked", "")  # ISO date; format with _dmy()


def carseat_fit(x):
    """Child safety > Car seats: 'Which car seat fits my car?' (4 Dec 2026). Two official sources, both run by MIROS:
    - site-data/carseat-fit.json: MIROS FitSURE fit charts (7 cars, 20 seats sold in Malaysia)
    - site-data/carseat-ncap.json: the 'CRS installation assessment' table in each car's ASEAN NCAP crash-test report (17 more cars,
      9-11 seats each; owner asked for Myvi 2022, Ativa and other common cars). Myvi 2022 = the 2017 Myvi's FitSURE results + a note.
    Server-rendered: one table per car x (newborn rear-facing | bigger child forward-facing); app.js carFit() shows one. Back seats only.
    Seats are listed cheapest first where an official Malaysian price is known (site-data/carseat-prices.json), the rest after."""
    with open(os.path.join(HERE, "site-data", "carseat-fit.json"), encoding="utf-8") as f:
        D = json.load(f)
    with open(os.path.join(HERE, "site-data", "carseat-ncap.json"), encoding="utf-8") as f:
        N = json.load(f)
    prices, checked = carseat_price_list()
    checked = _dmy(checked, x("en", "ms")) if checked else ""
    carriers = set(D["carriers"])
    cell = {
        "Y": f'<td class="fit-y"><span aria-hidden="true">✓</span><span class="sr-only">{x("Fits", "Muat")}</span></td>',
        "H": f'<td class="fit-y fit-h"><span aria-hidden="true">✓</span><small>{x("one side", "satu sisi")}</small><span class="sr-only">{x("Fits on one side only", "Muat pada satu sisi sahaja")}</span></td>',
        "X": f'<td class="fit-n"><span aria-hidden="true">✗</span><span class="sr-only">{x("Does not fit", "Tidak muat")}</span></td>',
        "N": f'<td class="fit-na"><span aria-hidden="true">–</span><span class="sr-only">{x("Not allowed here", "Tidak dibenarkan di sini")}</span></td>',
        "o": f'<td class="fit-na"><span aria-hidden="true"></span><span class="sr-only">{x("No seat here", "Tiada tempat duduk")}</span></td>',
    }
    # every car as (brand, id, label, rows, source); rows: seat, mode rwd|fwd, size, sides, middle, third, carrier, pick
    cars = []
    for c in D["cars"]:
        rows = [{"seat": r["seat"], "mode": "rwd" if r["mode"].lower().startswith("rwd") else "fwd",
                 "size": r["mode"].split(" ", 1)[1].replace("-", "–"), "sides": r["P1"], "middle": r["P2"], "third": r["P4"],
                 "carrier": r["seat"] in carriers, "pick": False} for r in D["fit"][c["id"]]]
        src = {"kind": "fitsure", "url": D["chart_base"] + c["chart"]}
        cars.append((c["name"].split()[0], c["id"], f'{c["name"]} ({c["year"]})', rows, src))
        if c["id"] == "myvi":  # owner asked for the Myvi 2022 - same car (facelift), not tested on its own
            cars.append(("Perodua", "myvi22", "Perodua Myvi (2022)", rows, dict(src, note=x(
                "MIROS tested the 2017 Myvi. The Myvi sold since 2022 is an update of the same car, so these are the closest results - try the seat in your car before you pay.",
                "MIROS menguji Myvi 2017. Myvi yang dijual sejak 2022 ialah versi baharu kereta yang sama, jadi ini keputusan paling hampir - cuba pasang kerusi dalam kereta anda sebelum membayar."))))
    for c in N["cars"]:
        rows = [dict(r, size="") for r in c["rows"]]
        src = {"kind": "ncap", "url": N["report_base"] + c["pdf"], "year": c["year"], "stars": c["stars"]}
        cars.append((c["brand"], c["id"], f'{c["name"]} ({c["year"]})', rows, src))
    bz = N["bezza"]  # 2016 crash test (older rules): no seat installation check - its own panel below
    cars.append(("Perodua", "bezza", f'{bz["name"]} ({bz["year"]})', None, {"kind": "bezza"}))
    cars.sort(key=lambda c: (c[0], c[2]))

    opts, panels, brand = [], [], None
    for b, cid, label, rows, src in cars:
        if b != brand:
            if brand:
                opts.append("</optgroup>")
            opts.append(f'<optgroup label="{esc(b)}">')
            brand = b
        opts.append(f'<option value="{cid}">{esc(label)}</option>')
        if rows is None:
            continue
        third_col = any(r["third"] not in ("o", "", None) for r in rows)
        for mode in ("rwd", "fwd"):
            rs = [r for r in rows if r["mode"] == mode]
            if not rs:
                continue
            # cheapest first where an official Malaysian price is known; the rest keep the source's order
            rs = sorted(rs, key=lambda r: (prices.get(_seat_key(r["seat"]), {}).get("price_rm") or 10 ** 9))  # normal price (owner, 4 Dec)
            n_fit = sum(r["sides"] in ("Y", "H") for r in rs)
            misfit = [r["seat"] for r in rs if r["sides"] not in ("Y", "H")]
            trs = []
            for r in rs:
                p = prices.get(_seat_key(r["seat"]))
                tags = [r["size"]] if r["size"] else []
                if r["carrier"]:
                    tags.append(x("baby carrier", "jenis bakul"))
                if r["pick"]:
                    tags.append(x("car maker's pick", "pilihan pembuat kereta"))
                q = config.SHOP_SEARCH_URL.format(q=quote_plus(r["seat"] + " car seat"))
                same = lambda a: re.sub(r"[^a-z0-9+]", "", a.lower())  # keeps '+': Pago+ is a newer Pago
                sold_as = f' ({p["model"]})' if p and same(p["brand"] + " " + p["model"]) != same(r["seat"]) else ""
                price = f'<span class="fit-price">RM{p["price_rm"]:,.0f}{esc(sold_as)}</span>' if p else ""
                cells = cell[r["sides"]] + cell[r["middle"]] + (cell[r["third"]] if third_col else "")
                trs.append(f'<tr><td><a href="{esc(q)}" target="_blank" rel="sponsored nofollow noopener">{esc(r["seat"])}</a>{price}'
                           + (f'<span class="fit-size">{esc(" · ".join(tags))}</span>' if tags else "") + f'</td>{cells}</tr>')
            third = f'<th class="fit-col">{x("3rd row", "Baris ke-3")}</th>' if third_col else ""
            head = (f'<tr><th>{x("Seat tested", "Kerusi diuji")}</th><th class="fit-col">{x("Back, by the doors", "Belakang, tepi pintu")}</th>'
                    f'<th class="fit-col">{x("Back, middle", "Belakang, tengah")}</th>{third}</tr>')
            if misfit:
                summ = x(f"{n_fit} of {len(rs)} seats fit the back seats by the doors. Doesn't fit: {', '.join(misfit)}.",
                         f"{n_fit} daripada {len(rs)} kerusi muat di tempat duduk belakang tepi pintu. Tidak muat: {', '.join(misfit)}.")
            else:
                summ = x(f"All {len(rs)} seats fit the back seats by the doors.", f"Kesemua {len(rs)} kerusi muat di tempat duduk belakang tepi pintu.")
            one = [r["seat"] for r in rs if r["sides"] == "H"]
            if one:
                summ += x(f" Only on one side: {', '.join(one)}.", f" Satu sisi sahaja: {', '.join(one)}.")
            if src["kind"] == "ncap":
                about = x(f"From the official crash test of this car ({src['year']}, {src['stars']}★): the testers fitted each seat in each place.",
                          f"Daripada ujian rempuhan rasmi kereta ini ({src['year']}, {src['stars']}★): penguji memasang setiap kerusi di setiap tempat duduk.")
                btn = f'📄 {x("Official ASEAN NCAP report", "Laporan rasmi ASEAN NCAP")}: {esc(label)}'
            else:
                about = ""
                btn = f'📄 {x("Official MIROS chart", "Carta rasmi MIROS")}: {esc(label)}'
            used = {r["sides"] for r in rs} | {r["middle"] for r in rs} | ({r["third"] for r in rs} if third_col else set())
            legend = [x("✓ fits", "✓ muat"), x("✗ doesn't fit", "✗ tidak muat")]
            if "H" in used:
                legend.append(x("✓ one side = fits on only one of the two side seats", "✓ satu sisi = muat di satu tempat duduk tepi sahaja"))
            if "N" in used:
                legend.append(x("– not allowed there (e.g. no ISOFIX in the middle)", "– tidak dibenarkan di situ (cth. tiada ISOFIX di tengah)"))
            note = f'<p class="fit-note">{esc(src["note"])}</p>' if src.get("note") else ""
            panels.append(
                f'<div class="fit-panel" data-car="{cid}" data-mode="{mode}" hidden>{note}<p class="fit-summ">{esc(summ)}</p>'
                + (f'<p class="small muted fit-about">{esc(about)}</p>' if about else "")
                + f'<div class="table-wrap"><table class="fit-table"><thead>{head}</thead><tbody>{"".join(trs)}</tbody></table></div>'
                f'<p class="small muted fit-legend">{esc(" · ".join(legend))}</p>'
                f'<a class="btn ghost" href="{esc(src["url"])}" target="_blank" rel="noopener">{btn}</a></div>')
    opts.append("</optgroup>")
    tips = [
        ("📖", x("Check your car's manual for which back seats have ISOFIX points - two metal bars in the gap between the seat cushion and the backrest",
                 "Semak manual kereta anda: tempat duduk belakang mana yang ada titik ISOFIX - dua palang besi di celah antara kusyen dan sandaran kerusi")),
        ("🛍️", x("Ask the shop to let you try the seat in your car before you pay", "Minta kedai benarkan anda cuba pasang kerusi dalam kereta anda sebelum membayar")),
        ("🔎", x("MIROS is still adding cars - check their list now and then", "MIROS masih menambah kereta - semak senarai mereka dari semasa ke semasa")
               + ' <a href="https://www.aseancap.org/fitsure" target="_blank" rel="noopener">MIROS FitSURE ↗</a>'),
    ]
    # Bezza: its 2016 crash test (older rules) has no seat installation check - say what it does show
    panels.append(
        f'<div class="fit-panel" data-car="bezza" data-mode="any" hidden><p class="fit-summ">{x("No seat installation check for the Bezza yet.", "Belum ada semakan pemasangan kerusi untuk Bezza.")}</p>'
        f'<p>{x("Its 2016 crash test (5★) fixed two Britax seats with ISOFIX in the back: the Baby-Safe Plus baby carrier on an ISOFIX base, and the Duo Plus. Other seats weren&#x27;t checked. Before you buy:", "Ujian rempuhan 2016 (5★) memasang dua kerusi Britax dengan ISOFIX di belakang: bakul bayi Baby-Safe Plus pada tapak ISOFIX, dan Duo Plus. Kerusi lain tidak disemak. Sebelum membeli:")}</p>'
        + ico_list(tips[:2]) + f'<a class="btn ghost" href="{esc(N["report_base"] + bz["pdf"])}" target="_blank" rel="noopener">📄 {x("Official ASEAN NCAP report", "Laporan rasmi ASEAN NCAP")}: {esc(bz["name"])} ({bz["year"]})</a></div>')
    # 'My car isn't listed' (MIROS / ASEAN NCAP haven't tested it)
    opts.append(f'<option value="other">{x("My car isn&#x27;t listed (e.g. Proton X70)", "Kereta saya tiada dalam senarai (cth. Proton X70)")}</option>')
    panels.append(
        f'<div class="fit-panel" data-car="other" data-mode="any" hidden><p class="fit-summ">{x("Your car hasn&#x27;t been tested yet. Before you buy:", "Kereta anda belum diuji. Sebelum membeli:")}</p>'
        + ico_list(tips) + "</div>")
    price_note = (f' {x(f"Prices: as shown on {checked} on the brand's official store, or the shop named in the price list below - they change, so check before you buy.", f"Harga: seperti dipaparkan pada {checked} di kedai rasmi jenama, atau kedai yang dinamakan dalam senarai harga di bawah - harga berubah, jadi semak sebelum membeli.")}'
                  if checked else "")
    return f'''<section class="card" id="fits-my-car" data-fit><h2>{x("Which car seat fits my car?", "Kerusi keselamatan mana yang muat dalam kereta saya?")}</h2>
<p class="small muted">{x(f"{len(cars)} popular cars. MIROS, Malaysia's road safety research institute, checked which car seats can be fitted properly - in its FitSURE tests and in each car's official crash test (ASEAN NCAP). Cheapest seats first.",
                         f"{len(cars)} kereta popular. MIROS, institut penyelidikan keselamatan jalan raya Malaysia, menyemak kerusi keselamatan mana yang boleh dipasang dengan betul - dalam ujian FitSURE dan dalam ujian rempuhan rasmi setiap kereta (ASEAN NCAP). Kerusi termurah dahulu.")}
{tip(x("These are fit checks: can the seat be installed properly in that car. They are not crash-test scores for the seats or user reviews. The tested model year is shown - other years of the same car may differ. Seats from the crash tests are often European models; not all are sold here. Car not listed? Try the seat in your car before you pay." + price_note,
       "Ini semakan kesesuaian: sama ada kerusi boleh dipasang dengan betul dalam kereta itu. Ia bukan skor ujian rempuhan kerusi atau ulasan pengguna. Tahun model yang diuji ditunjukkan - tahun lain bagi kereta yang sama mungkin berbeza. Kerusi dalam ujian rempuhan kebanyakannya model Eropah; tidak semua dijual di sini. Kereta anda tiada? Cuba pasang kerusi dalam kereta anda sebelum membayar." + price_note), x)}</p>
<label class="field">{x("Your car", "Kereta anda")}<select class="fit-car"><option value="">{x("Choose your car", "Pilih kereta anda")}</option>{"".join(opts)}</select></label>
<div class="chips fit-mode" role="group" aria-label="{x("Child", "Anak")}"><button type="button" class="chip-btn" data-mode="rwd" aria-pressed="true">👶 {x("Newborn (rear-facing)", "Bayi baru lahir (menghadap belakang)")}</button>
<button type="button" class="chip-btn" data-mode="fwd" aria-pressed="false">🧒 {x("Bigger child (forward-facing)", "Anak lebih besar (menghadap hadapan)")}</button></div>
{"".join(panels)}
<p class="small muted fit-foot">{x("Back seats only - the safest place for a child. The official chart or report also shows the front seat.", "Tempat duduk belakang sahaja - tempat paling selamat untuk anak. Carta atau laporan rasmi juga menunjukkan tempat duduk hadapan.")}
<a href="https://www.aseancap.org/fitsure" target="_blank" rel="noopener">MIROS FitSURE ↗</a></p></section>'''


def carseat_shop_list(x):
    """Child safety > Car seats: 'Car seats sold in Malaysia, cheapest first' (owner, 4 Dec 2026: more brands, ordered by price).
    Data: site-data/carseat-prices.json - prices from official Malaysian stores / distributors on the date shown."""
    p = os.path.join(HERE, "site-data", "carseat-prices.json")
    if not os.path.exists(p):
        return ""
    with open(p, encoding="utf-8") as f:
        P = json.load(f)
    for s in P["seats"]:
        if s.get("price_rm"):
            s["pay"] = min(s["price_rm"], s.get("sale_rm") or s["price_rm"])
    seats = sorted((s for s in P["seats"] if s.get("price_rm")), key=lambda s: (s["price_rm"], s["pay"]))  # normal price, low to high (owner, 4 Dec)
    checked = _dmy(P["checked"], x("en", "ms"))
    TYPE = {"infant carrier": x("Baby carrier", "Bakul bayi"), "convertible": x("Convertible", "Boleh tukar arah"),
            "all-in-one": x("All-in-one", "Semua peringkat"), "booster": x("Booster", "Booster")}
    rows = []
    for s in seats:
        bits = [TYPE.get(s.get("type", ""), "")]
        if s.get("from_birth"):
            bits.append(x("from birth", "sejak lahir"))
        if s.get("size_range"):
            sr = re.split(r" \(|, |; ", s["size_range"])[0].replace("-", "–")
            bits.append(x(sr, sr.replace("rear-facing ", "menghadap belakang ").replace("newborn to approx.", "baru lahir hingga lebih kurang")
                          .replace("newborn to", "baru lahir hingga").replace("birth to", "lahir hingga").replace("age 0 to 12 years", "0 hingga 12 tahun")))
        feats = []
        if s.get("standard") in ("R129", "R44"):
            feats.append(s["standard"])
        if s.get("isofix"):
            feats.append("ISOFIX")
        if s.get("rotates_360"):
            feats.append(x("turns 360°", "pusing 360°"))
        if s.get("base_extra"):
            feats.append(x("ISOFIX base sold separately", "tapak ISOFIX dijual berasingan"))
        sale = f'<span class="cs-sale">{x("on sale", "jualan murah")} <span>RM{s["pay"]:,.0f}</span></span>' if s["pay"] < s["price_rm"] else ""
        # where to buy, in the order Malaysians shop (owner, 4 Dec): official Shopee store, else the brand's own website, then Lazada
        links = [(u, lbl) for u, lbl in ((s.get("shopee_url"), "Shopee"), (s.get("site_url"), s.get("shop")), (s.get("lazada_url"), "Lazada"),
                                         (s.get("shop_url"), s.get("shop"))) if u]
        where = " ".join(f'<a href="{esc(u)}" target="_blank" rel="noopener">{esc(lbl)} ↗</a>' for u, lbl in links)
        shop = (x("Official store: ", "Kedai rasmi: ") if s.get("official") else x("At ", "Di ")) + where
        if s.get("shopee_name"):
            shop += esc(x(f' (on Shopee: {s["shopee_name"]})', f' (di Shopee: {s["shopee_name"]})'))
        rows.append(f'<tr data-birth="{1 if s.get("from_birth") else 0}"><td><a href="{esc(links[0][0])}" target="_blank" rel="noopener">{esc(s["brand"] + " " + s["model"])}</a>'
                    f'<span class="fit-size">{esc(" · ".join(b for b in bits if b))}</span>'
                    + (f'<span class="cs-feat">{esc(" · ".join(feats))}</span>' if feats else "")
                    + f'<span class="cs-shop">{shop}</span></td><td class="cs-price">RM{s["price_rm"]:,.0f}{sale}</td></tr>')
    return f'''<section class="card" id="car-seat-prices" data-cs><h2>{x("Car seats sold in Malaysia, cheapest first", "Kerusi keselamatan yang dijual di Malaysia, termurah dahulu")}</h2>
<p class="small muted">{x(f"{len(seats)} seats from {len({s['brand'] for s in seats})} brands, with where to buy them: the brand's official Shopee store first, else its own website, then Lazada (or the shop named, where the brand has no official store here). Prices are from the first shop listed, as shown on {checked}, before vouchers. Sorted by normal price; sale prices on that day are shown too. Prices and sales change - check before you buy.",
                         f"{len(seats)} kerusi daripada {len({s['brand'] for s in seats})} jenama, dengan tempat untuk membelinya: kedai rasmi jenama di Shopee dahulu, jika tiada laman web jenama itu sendiri, kemudian Lazada (atau kedai yang dinamakan, jika jenama itu tiada kedai rasmi di sini). Harga diambil daripada kedai pertama yang disenaraikan, seperti yang dipaparkan pada {checked}, sebelum baucar. Disusun ikut harga biasa; harga jualan murah pada hari itu turut ditunjukkan. Harga dan jualan murah berubah - semak sebelum membeli.")}</p>
<div class="chips cs-filter" role="group" aria-label="{x("Show", "Tunjuk")}"><button type="button" class="chip-btn" data-f="all" aria-pressed="true">{x("All seats", "Semua kerusi")}</button>
<button type="button" class="chip-btn" data-f="birth" aria-pressed="false">👶 {x("From birth", "Sejak lahir")}</button></div>
<div class="table-wrap"><table class="fit-table cs-table"><thead><tr><th>{x("Seat", "Kerusi")}</th><th class="cs-price">{x("Price", "Harga")}</th></tr></thead>
<tbody>{"".join(rows)}</tbody></table></div>
<p class="small muted">{x("R129 (i-Size) is the newer approval, R44 the older one - both are legal in Malaysia. Check the seat fits your car (above) before you pay.",
                         "R129 (i-Size) ialah kelulusan lebih baharu, R44 yang lebih lama - kedua-duanya sah di Malaysia. Pastikan kerusi muat dalam kereta anda (di atas) sebelum membayar.")}</p></section>'''


def sf_tabs(x):
    """Child safety > Car seats, At home and Choking tabs (short one-liners since 3 Dec 2026).
    Sources: JPJ CRS page, KPWKM, NHS baby safety, choking, burns, poisoning."""
    car = f'''<section class="card"><h2>{x("Malaysia's car seat law", "Undang-undang kerusi keselamatan kanak-kanak")}</h2>
{ico_list([
    ("📅", x("Compulsory in private cars since 1 January 2020", "Wajib dalam kenderaan persendirian sejak 1 Januari 2020")),
    ("🏷️", x("The seat must meet UN Regulation R44 or R129 - look for the label", "Kerusi mesti mematuhi Peraturan PBB R44 atau R129 - cari labelnya")),
])}
<h2>{x("JPJ’s rule applies when all three criteria are met", "Peraturan JPJ terpakai apabila ketiga-tiga syarat dipenuhi")}</h2>
{chip_row([x("Under 12 years old", "Bawah 12 tahun"), x("Under 36 kg", "Kurang 36 kg"), x("Under 136 cm", "Kurang 136 cm")])}
<h2>{x("Fitting it", "Cara memasang")}</h2>
{ico_list([
    ("🔙", x("Keep your baby rear-facing for as long as they fit the seat", "Kekalkan bayi menghadap belakang selagi muat dalam kerusi itu")),
    ("🚫", "<strong>" + x("Never a rear-facing seat in front of a passenger airbag that is switched on", "Jangan letak kerusi menghadap belakang di hadapan beg udara penumpang yang aktif") + "</strong>"),
])}
<a class="btn ghost" href="https://www.jpj.gov.my/en/child-restraint-system-crs/" target="_blank" rel="noopener">JPJ ↗</a></section>
{carseat_buy(x)}
{carseat_fit(x)}
{carseat_shop_list(x)}
<aside class="box danger"><h2>{x("Never leave a child alone in a car", "Jangan sekali-kali tinggalkan kanak-kanak seorang diri dalam kereta")}</h2><ul>
<li>{x("Install the seat in a rear position approved by both the vehicle and the seat manufacturer.", "Pasang kerusi di tempat duduk belakang yang dibenarkan oleh pengeluar kenderaan dan pengeluar kerusi.")}</li>
<li>{x("Handbag or phone in the back, baby's bag on the front seat - as a reminder", "Beg tangan atau telefon di belakang, beg keperluan bayi di kerusi hadapan - sebagai peringatan")}</li>
<li>{x("See a child left alone in a car? Report it straight away", "Nampak kanak-kanak ditinggalkan dalam kereta? Laporkan segera")}</li></ul></aside>'''
    home = f'''<section class="card"><h2>{x("Falls", "Jatuh")}</h2>
{ico_list([
    ("🛏️", "<strong>" + x("Never leave your baby alone on a bed, sofa or changing table - even for a second", "Jangan tinggalkan bayi seorang diri di atas katil, sofa atau meja salin lampin - walaupun sesaat") + "</strong>"),
    ("🚧", x("Safety gates at the top and bottom of stairs, until at least age 2", "Pagar keselamatan di atas dan bawah tangga, sehingga sekurang-kurangnya umur 2 tahun")),
    ("🪟", x("Window locks that open less than 6.5 cm - and furniture away from windows", "Kunci tingkap yang terbuka kurang daripada 6.5 cm - dan jauhkan perabot dari tingkap")),
])}
<h2>{x("Water", "Air")}</h2>
{ico_list([
    ("🚿", x("Bath: cold water first, then add hot", "Mandi: air sejuk dahulu, kemudian air panas")),
    ("👀", "<strong>" + x("Stay with your baby the whole time - babies can drown in 5 cm of water", "Sentiasa bersama bayi - bayi boleh lemas dalam air sedalam 5 cm") + "</strong>"),
    ("🪣", x("Empty baths, buckets and basins after use", "Kosongkan tab mandi, baldi dan besen selepas digunakan")),
])}
<h2>{x("Burns", "Melecur")}</h2>
{ico_list([
    ("☕", x("A hot drink can still scald 15 minutes after it's made", "Minuman panas masih boleh melecurkan 15 minit selepas dibuat")),
    ("🔥", x("Keep children away from the stove, hot water and electrical items", "Jauhkan kanak-kanak dari dapur, air panas dan barang elektrik")),
])}
<h2>{x("Swallowing", "Tertelan")}</h2>
{ico_list([
    ("🔒", x("Medicines and cleaning products locked away, high up", "Ubat-ubatan dan bahan pencuci di tempat tinggi dan berkunci")),
    ("🪙", x("Buttons, coins and small toy parts out of reach", "Jauhkan butang, syiling dan bahagian kecil mainan")),
    ("🔋", "<strong>" + x("Button batteries can cause severe internal burns - think one was swallowed? Hospital immediately", "Bateri butang boleh menyebabkan lecur dalaman yang teruk - rasa ia tertelan? Ke hospital segera") + "</strong>"),
])}</section>'''
    choke = f'''<section class="card"><h2>{x("If a baby under 1 is choking", "Jika bayi bawah 1 tahun tercekik")}</h2>
<p>{x("If your baby can cough strongly, let them cough and watch closely. If they cannot cough effectively, cry or breathe, start the steps below. Remove an object only if you can see it clearly and grasp it easily.", "Jika bayi boleh batuk dengan kuat, biarkan bayi batuk dan perhatikan dengan teliti. Jika bayi tidak boleh batuk dengan berkesan, menangis atau bernafas, mulakan langkah di bawah. Keluarkan objek hanya jika anda dapat melihatnya dengan jelas dan mengambilnya dengan mudah.")}</p>
{tl_list([
    ("✋", x("1. Back blows", "1. Tepukan belakang"), x("Support your baby face down on your forearm or thigh with the head lower than the chest. Give up to 5 firm blows between the shoulder blades. Stop if the object comes out.", "Sokong bayi dalam keadaan meniarap di atas lengan atau paha, dengan kepala lebih rendah daripada dada. Beri sehingga 5 tepukan kuat di antara tulang belikat. Berhenti jika objek keluar.")),
    ("👆", x("2. Chest thrusts", "2. Tekanan dada"), x("If the object is still stuck, turn your baby face up with the head lower than the chest. Use two fingers on the lower half of the breastbone for up to 5 sharp pushes.", "Jika objek masih tersekat, telentangkan bayi dengan kepala lebih rendah daripada dada. Gunakan dua jari pada bahagian bawah tulang dada untuk memberi sehingga 5 tekanan pantas.")),
    ("🔁", x("3. Call 999 and repeat", "3. Hubungi 999 dan ulang"), x("If the object is still stuck, call 999 and alternate back blows and chest thrusts while the baby is responsive.", "Jika objek masih tersekat, hubungi 999 dan selang-selikan tepukan belakang dengan tekanan dada selagi bayi masih memberi respons.")),
])}
<p><strong>🆘 {x("Baby becomes unresponsive: call 999 and start CPR.", "Bayi tidak memberi respons: hubungi 999 dan mulakan CPR.")}</strong></p>
<p class="small muted">{x("A first aid course teaches you this hands-on - worth doing before your baby starts eating solids.", "Kursus pertolongan cemas mengajar cara ini secara praktikal - elok dihadiri sebelum bayi mula makan makanan pejal.")}</p></section>'''
    return car, home, choke


def p_safety(lang):
    x = tr(lang)
    sf_car, sf_home, sf_choke = sf_tabs(x)
    tabs = tabbar(x, "sf", [
        ("car", "🚗", "Car seats", "Kerusi keselamatan kereta", x("The law since 2020", "Undang-undang sejak 2020"), "", "", False),
        ("home", "🏠", "At home", "Di rumah", x("Falls, burns, water", "Jatuh, melecur, air"), "", "", False),
        ("choke", "🆘", "Choking", "Tercekik", x("Baby under 1", "Bayi bawah 1 tahun"), "", "", False),
        ("myths", "🧐", "Myths & facts", "Mitos & fakta", x("What doctors say", "Kata doktor"), "", "", False),
    ], hash_ok=True, prompt=x("What do you want to check?", "Apa yang anda mahu semak?"))
    body = f"""
{page_head(x, "🛡️", "t-safety", x("Mum & kids", "Ibu & anak"), x("Child safety", "Keselamatan kanak-kanak"),
           x("Car seats, a safer home, and what to do if your baby chokes.", "Kerusi keselamatan kereta, rumah yang lebih selamat, dan apa perlu dibuat jika bayi tercekik."))}
{tabs}
{tabpanel("sf", "car", sf_car)}\n{tabpanel("sf", "home", sf_home)}\n{tabpanel("sf", "choke", sf_choke)}\n{tabpanel("sf", "myths", safety_myths(x))}
{ad("in_content", x)}
{src_line(x, [("JPJ", x("https://www.jpj.gov.my/en/child-restraint-system-crs/", "https://www.jpj.gov.my/sistem-kekangan-kanak-kanak-crs/")), ("KPWKM", "https://www.kpwkm.gov.my/uploads/content-downloads/file_20250105145431.pdf"),
              ("NHS: baby safety", "https://www.nhs.uk/baby/first-aid-and-safety/safety/baby-and-toddler-safety/"), (x("KKM: infant choking", "KKM: bayi tercekik"), "https://www.moh.gov.my/images/04-penerbitan/garis-panduan-kkm/BLS%20TRAINING%20MANUAL%20Second%20Edition%20PDF%202023.pdf#page=67"),
              (x("NHS: burns", "NHS: melecur"), t4.NHS_BURNS), (x("NHS: poisoning", "NHS: keracunan"), t4.NHS_POISONING), (x("NHS: head injury", "NHS: kecederaan kepala"), t4.NHS_HEAD_INJURY)])}
"""
    write_page(lang, "safety.html", x("Child car seat law Malaysia, home safety & choking", "Undang-undang kerusi keselamatan kanak-kanak, keselamatan rumah & tercekik"),
               x("Malaysia's child car seat rules (JPJ), never leaving a child in a car, baby-proofing your home, and first aid for a choking baby.",
                 "Peraturan kerusi keselamatan kanak-kanak (JPJ), jangan tinggalkan anak dalam kereta, keselamatan rumah, dan pertolongan cemas bayi tercekik."),
               body)


def es_test(x):
    """Early signs > Doing a test tab (short one-liners since 3 Dec 2026). Source: NHS doing a pregnancy test."""
    return f'''<section class="card">
{ico_list([
    ("📅", "<strong>" + x("Most tests work from the first day of your missed period", "Kebanyakan ujian boleh digunakan mulai hari pertama haid lewat") + "</strong> - " + x("some very sensitive ones a few days earlier", "sesetengah ujian yang sangat sensitif beberapa hari lebih awal")),
    ("🕐", x("Any time of the day - it doesn't have to be the first pee of the morning", "Bila-bila masa - tidak semestinya air kencing pertama pada waktu pagi")),
    ("📦", x("Follow the kit instructions and read the result at the time shown on the package", "Ikut arahan kit dan baca keputusan pada masa yang dinyatakan pada bungkusan")),
    ("💊", x("The contraceptive pill doesn't stop a test from working", "Pil perancang tidak menjejaskan keputusan ujian")),
])}
<h2>{x("Reading the result", "Membaca keputusan")}</h2>
{ico_list([
    ("➕", x("A positive result is almost certainly correct if you followed the instructions", "Keputusan positif hampir pasti betul jika anda mengikut arahan ujian")),
    ("➖", x("Negative: less reliable, especially if you tested too early", "Negatif: kurang tepat, terutamanya jika ujian dibuat terlalu awal")),
    ("🔁", x("Negative but still no period? Test again in a few days. Still negative and no period: see a doctor", "Negatif tetapi haid masih belum datang? Uji semula selepas beberapa hari. Masih negatif dan tiada haid: jumpa doktor")),
])}
<p class="small muted">{x("Test kits are sold at pharmacies. A klinik kesihatan can also confirm your pregnancy.", "Kit ujian dijual di farmasi. Klinik kesihatan juga boleh mengesahkan kehamilan anda.")}</p></section>'''


def p_early(lang):
    x = tr(lang)
    signs = "".join(f'<li><span aria-hidden="true">{ico}</span> {esc(x(e, m))}</li>' for ico, e, m in t3.EARLY_SIGNS)
    tabs = tabbar(x, "es", [
        ("signs", "🤔", "Early signs", "Tanda awal", x("From about 4-6 weeks", "Sekitar 4-6 minggu"), "", "", False),
        ("test", "🧪", "Doing a test", "Buat ujian", x("From your missed period", "Dari hari haid lewat"), "", "", False),
        ("next", "🩺", "It's positive!", "Keputusan positif!", x("Book your first visit", "Buat janji temu pertama"), "", "", False),
    ], hash_ok=True, prompt=x("What do you want to know?", "Apa yang anda mahu tahu?"))
    body = f"""
{page_head(x, "🧪", "t-signs", x("Before pregnancy", "Sebelum hamil"), x("Early signs & pregnancy tests", "Tanda awal hamil & ujian kehamilan"),
           x("Am I pregnant? The first signs, when to test, and what to do next.", "Saya hamil ke? Tanda-tanda awal, bila perlu buat ujian, dan langkah seterusnya."))}
<section class="card" id="es-tool">
  <h2>{x("When can I test?", "Bila boleh buat ujian?")}</h2>
  <div class="q-fields gr-fields">
    <label class="field">{x("When did your last period start?", "Bila hari pertama haid terakhir anda?")}<input type="date" id="es-lmp"></label>
    <label class="field">{x("How long is your usual cycle? (days)", "Berapa hari kitaran haid biasa anda?")}<input type="number" id="es-cyc" min="21" max="45" value="28" inputmode="numeric"></label>
  </div>
  <p class="hint cyc-hint">{x("Cycle length = the number of days from the first day of one period to the first day of the next (28 days on average).", "Panjang kitaran = bilangan hari dari hari pertama satu haid hingga hari pertama haid berikutnya (purata 28 hari).")}</p>
  {lmp_hint(x)}
  <div id="es-result" aria-live="polite"></div>
  <p class="hint">{x("Dates are estimates, saved only on this phone. If you don't know when your next period is due, test at least 21 days after you last had sex without contraception.",
                     "Tarikh ini anggaran dan disimpan dalam telefon ini sahaja. Jika anda tidak pasti bila haid seterusnya dijangka, buat ujian sekurang-kurangnya 21 hari selepas kali terakhir bersama tanpa perancang.")}</p>
</section>
{lmp_explainer(x, fold=True)}
<aside class="box danger"><h2>{x("Might be pregnant? Go to hospital now, or call 999, if you have:", "Mungkin hamil? Pergi ke hospital sekarang, atau hubungi 999, jika anda mengalami:")}</h2>
<ul><li>{x("Sudden, sharp and severe pain in your tummy", "Sakit perut yang mengejut, tajam dan teruk")}</li>
<li>{x("Feeling very dizzy or fainting", "Rasa sangat pening atau pengsan")}</li></ul>
<p><strong>{x("See a doctor the same day if you have:", "Jumpa doktor pada hari yang sama jika anda mengalami:")}</strong></p>
<ul><li>{x("Pain low down on one side of your tummy", "Sakit di sebelah bahagian bawah perut")}</li>
<li>{x("Bleeding, or watery brown discharge", "Keluar darah, atau lelehan perang yang cair")}</li>
<li>{x("Pain at the tip of your shoulder", "Sakit di hujung bahu")}</li></ul>
<p class="small">{x("These can be signs of an ectopic pregnancy (a pregnancy outside the womb). Symptoms usually appear between weeks 4 and 12. Get medical advice even if you haven't had a positive test.", "Ini mungkin tanda kehamilan luar rahim (ektopik). Gejala biasanya muncul antara minggu ke-4 hingga ke-12. Dapatkan nasihat doktor walaupun ujian kehamilan belum menunjukkan keputusan positif.")}</p></aside>
<p class="tool-links"><a class="btn ghost" href="buku-pink.html">{x("How to open your buku pink", "Cara buka buku pink")} →</a></p>
{tabs}
{tabpanel("es", "signs", f'''<p class="dp-intro">{x("Signs usually start at around 4 to 6 weeks of pregnancy. Not everyone gets all of them - and some are also signs that your period is coming.", "Tanda-tanda biasanya bermula sekitar 4 hingga 6 minggu kehamilan. Tidak semua orang mengalami kesemuanya - dan sesetengahnya juga tanda haid akan datang.")}</p>
<ul class="icon-list">{signs}</ul>''')}
{tabpanel("es", "test", es_test(x))}
{tabpanel("es", "next", f'''<section class="card"><h2>{x("Book your first antenatal visit", "Buat janji temu antenatal pertama")}</h2>
{ico_list([
    ("🗓️", x("KKM recommends booking as early as possible, ideally before 12 weeks. If you're past 12 weeks, contact the clinic now to arrange your first visit.", "KKM mengesyorkan pendaftaran seawal mungkin, sebaik-baiknya sebelum 12 minggu. Jika kandungan sudah melebihi 12 minggu, hubungi klinik sekarang untuk membuat janji temu pertama.")),
    ("🩺", x("At the klinik kesihatan they check your health and blood", "Di klinik kesihatan, kesihatan dan darah anda akan diperiksa")),
    ("📕", x("You get your pink book (Rekod Kesihatan Ibu) - bring it to every visit", "Anda akan diberi buku pink (Rekod Kesihatan Ibu) - bawa setiap kali lawatan")),
])}
<div class="btn-row"><a class="btn" id="es-near-klinik" href="https://www.google.com/maps/search/?api=1&amp;query={quote_plus("klinik kesihatan near me")}" target="_blank" rel="noopener">📍 {x("Klinik kesihatan near me", "Klinik kesihatan berhampiran")}</a>
{tip(x("Opens Google Maps, which uses your phone's location. It shows each klinik's distance, star rating, opening hours and directions.", "Membuka Google Maps, yang menggunakan lokasi telefon anda. Ia menunjukkan jarak, penilaian bintang, waktu buka dan arah ke setiap klinik."), x)}</div>
<p class="small muted">{x("Call the clinic to check which address areas it covers and how to book.", "Telefon klinik untuk menyemak kawasan yang dijaga dan cara membuat janji temu.")}</p>
<p class="tool-links"><a class="btn ghost" href="antenatal.html">🩺 {x("Your check-up dates", "Tarikh pemeriksaan anda")} →</a> <a class="btn ghost" href="index.html">📅 {x("Which week am I?", "Minggu ke berapa saya?")} →</a></p></section>
<section class="card"><h2>{x("In the first weeks", "Pada minggu-minggu awal")}</h2>
<p>{x("Morning sickness, tiredness and peeing more are normal. Our guides cover what to eat, what's normal and the warning signs.", "Alahan, letih dan kerap kencing adalah normal. Panduan kami merangkumi makanan, apa yang normal dan tanda bahaya.")}</p>
<p class="tool-links"><a class="btn ghost" href="pregnancy-body.html">🤰 {x("Is this normal?", "Normalkah ini?")} →</a> <a class="btn ghost" href="healthy-pregnancy.html">🥗 {x("Food & healthy pregnancy", "Makanan & penjagaan kesihatan")} →</a></p></section>''')}
{ad("in_content", x)}
{src_line(x, [("NHS: signs of pregnancy", "https://www.nhs.uk/pregnancy/trying-for-a-baby/signs-and-symptoms-of-pregnancy/"),
              ("NHS: doing a pregnancy test", "https://www.nhs.uk/pregnancy/trying-for-a-baby/doing-a-pregnancy-test/"),
              ("NHS: ectopic pregnancy", "https://www.nhs.uk/conditions/ectopic-pregnancy/symptoms/"),
              (x("KKM Perinatal Care Manual", "Manual Penjagaan Perinatal KKM"), t3.PCM)])}
"""
    write_page(lang, "early-signs.html", x("Early signs of pregnancy & when to do a pregnancy test", "Tanda awal hamil & bila perlu buat ujian kehamilan"),
               x("Early pregnancy signs, when to take a pregnancy test, ectopic pregnancy warning signs and how to book your first Klinik Kesihatan visit.",
                 "Tanda awal kehamilan, bila boleh buat ujian kehamilan, tanda bahaya kehamilan luar rahim dan cara buat janji temu pertama di Klinik Kesihatan."),
               body)


def p_aid(lang):
    x = tr(lang)
    tax = "".join(f'<li><span>{esc(x(e, m))}</span><strong>{a}</strong></li>' for a, e, m in t3.TAX_RELIEFS)
    str_rows = "".join(
        f'<tr><td>{lab}</td>' + "".join(f'<td class="num">{_rm(v)}</td>' for v in t3.STR_2026[k]) + "</tr>"
        for k, lab in (("1", x("RM2,500 or less", "RM2,500 ke bawah")), ("2", "RM2,501 – RM5,000")))
    tabs = tabbar(x, "ad", [
        ("str", "💵", "STR & SARA", "STR & SARA", x("Up to RM2,200 a year", "Sehingga RM2,200 setahun"), "", "", False),
        ("tax", "🧾", "Tax relief", "Pelepasan cukai", x("RM2,000 per child", "RM2,000 seorang anak"), "", "", False),
        ("state", "📍", "State aid", "Bantuan negeri", x("Sarawak: RM450 + RM1,000", "Sarawak: RM450 + RM1,000"), "", "", False),
    ], hash_ok=True, prompt=x("What do you want to check?", "Apa yang anda mahu semak?"))
    body = f"""
{page_head(x, "💵", "t-aid", x("New mum", "Ibu baharu"), x("Government aid & tax relief", "Bantuan kerajaan & pelepasan cukai"),
           x("Help you may be able to get as a family - checked on official sites.", "Bantuan yang mungkin anda layak sebagai keluarga - disemak di laman rasmi."))}
{tabs}
{tabpanel("ad", "str", f'''<section class="card" id="str-tool">
  <aside class="box"><h2>STR &amp; SARA 2027</h2><p>{x("Budget 2027 announced SARA of up to RM150 a month for STR recipients. Check the official STR portal for 2027 applications and payment details. The calculator below uses the published 2026 household rates.",
       "Belanjawan 2027 mengumumkan SARA sehingga RM150 sebulan bagi penerima STR. Semak portal rasmi STR untuk butiran permohonan dan bayaran 2027. Kalkulator di bawah menggunakan kadar isi rumah 2026 yang diterbitkan.")}
  <a href="{t3.STR_PORTAL}" target="_blank" rel="noopener">{x("Official STR portal", "Portal rasmi STR")} ↗</a></p></aside>
  <h2>{x("Sumbangan Tunai Rahmah (STR) 2026", "Sumbangan Tunai Rahmah (STR) 2026")}</h2>
  <div class="q-fields gr-fields">
    <label class="field">{x("Household income a month", "Pendapatan isi rumah sebulan")}<select id="str-inc">
      <option value="1">{x("RM2,500 or less", "RM2,500 ke bawah")}</option><option value="2">RM2,501 – RM5,000</option><option value="3">{x("More than RM5,000", "Lebih RM5,000")}</option></select></label>
    <label class="field">{x("Number of children", "Bilangan anak")}<select id="str-kids">
      <option value="0">{x("None yet", "Belum ada")}</option><option value="1" selected>1 – 2</option><option value="2">3 – 4</option><option value="3">{x("5 or more", "5 atau lebih")}</option></select></label>
  </div>
  <div id="str-result" aria-live="polite"></div>
  {ico_list([
      ("👪", x("For married couples and single parents with a household income of RM5,000 or less", "Untuk pasangan berkahwin dan ibu atau bapa tunggal dengan pendapatan isi rumah RM5,000 ke bawah")),
      ("📅", x("Applications are open all year", "Permohonan dibuka sepanjang tahun")),
      ("💰", x("The amount can depend on when in the year your application is approved", "Jumlah bayaran bergantung pada fasa permohonan anda diluluskan")),
  ])}
  <a class="btn" href="{t3.STR_PORTAL}" target="_blank" rel="noopener">{x("Open the STR portal", "Buka portal STR")} ↗</a>
</section>
<div class="table-wrap"><table><thead><tr><th>{x("Household income", "Pendapatan isi rumah")}</th><th class="num">{x("No children", "Tiada anak")}</th><th class="num">1–2</th><th class="num">3–4</th><th class="num">5+</th></tr></thead><tbody>{str_rows}</tbody></table></div>
<section class="card"><h2>🛒 SARA</h2>
{ico_list([
    ("🏠", x("Every STR 2026 household also gets Sumbangan Asas Rahmah (SARA) credit for cashless purchases", "Setiap isi rumah penerima STR 2026 juga menerima kredit Sumbangan Asas Rahmah (SARA) untuk pembelian tanpa tunai")),
    ("💳", "<strong>RM100</strong> " + x("a month (RM1,200 a year)", "sebulan (RM1,200 setahun)")),
    ("💳", "<strong>RM200</strong> " + x("a month (RM2,400 a year) if listed as poor or hardcore poor in eKasih", "sebulan (RM2,400 setahun) jika berstatus miskin atau miskin tegar dalam eKasih")),
])}</section>''')}
{tabpanel("ad", "tax", f'''<p class="dp-intro">{x("Selected tax reliefs for parents for assessment year 2026 (income earned in 2026, filed in 2027). Each amount is a maximum and eligibility rules apply.", "Pelepasan cukai terpilih untuk ibu bapa bagi tahun taksiran 2026 (pendapatan tahun 2026, difailkan pada 2027). Setiap amaun ialah had maksimum dan tertakluk pada syarat kelayakan.")}</p>
<ul class="price-list">{tax}</ul>
<aside class="box"><h2>{x("Proposed in Budget 2027", "Dicadangkan dalam Belanjawan 2027")}</h2>
{ico_list([
    ("🤱", x("Postnatal care (a confinement centre or qualified carer), up to RM3,000, inside the RM10,000 medical relief - from year of assessment 2027", "Penjagaan selepas bersalin (pusat penjagaan atau individu yang layak), sehingga RM3,000, dalam pelepasan perubatan RM10,000 - mulai tahun taksiran 2027")),
    ("🍼", x("Either parent can claim the RM1,000 breastfeeding equipment relief", "Pelepasan peralatan penyusuan RM1,000 boleh dituntut oleh diri sendiri atau pasangan")),
    ("🧾", x("Still a proposal until the law is passed - keep your receipts", "Masih cadangan sehingga undang-undang diluluskan - simpan resit anda")),
])}</aside>
<p class="tool-links"><a class="btn ghost" href="{t3.HASIL_RELIEF}" target="_blank" rel="noopener">HASiL ↗</a> <a class="btn ghost" href="after-birth.html#savings">🐷 {x("SSPN & savings for baby", "SSPN & simpanan bayi")} →</a> <a class="btn ghost" href="nursery.html#help">🧸 {x("Help with taska fees", "Bantuan yuran taska")} →</a></p>''')}
{tabpanel("ad", "state", f'''<div class="cards2">
<section class="card"><h2>🌺 {x("Sarawak: Bantuan Ibu Bersalin", "Sarawak: Bantuan Ibu Bersalin")}</h2>
<p><strong>{x("Application pause, 10–31 December 2026.", "Permohonan digantung pada 10–31 Disember 2026.")}</strong>
{x("KPWK says applications resume on 1 January 2027. If your three-month deadline falls during the pause, contact the programme office.", "Menurut KPWK, permohonan dibuka semula pada 1 Januari 2027. Jika tempoh tiga bulan anda tamat ketika permohonan digantung, hubungi urus setia program.")}</p>
<p class="big-num">RM450</p>
{ico_list([
    ("🍲", x("Cash for every mum who gives birth to a Sarawak child - for healthy food and self-care in confinement", "Tunai untuk setiap ibu yang melahirkan anak Sarawak - untuk pemakanan sihat dan penjagaan diri semasa berpantang")),
    ("🪪", x("You or your husband must have Sarawak 'K' status", "Anda atau suami mesti berstatus 'K' (Sarawak)")),
    ("🏥", x("Birth in or outside Sarawak, at 22 weeks of pregnancy or later", "Kelahiran di dalam atau di luar Sarawak, pada usia kandungan 22 minggu ke atas")),
    ("⏰", "<strong>" + x("Apply within 3 months of the birth", "Mohon dalam tempoh 3 bulan selepas bersalin") + "</strong> " + x("on iSarawakCare - you need active SarawakPass and SPay Global accounts", "melalui iSarawakCare - perlu akaun SarawakPass dan SPay Global yang aktif")),
])}
<a class="btn ghost" href="{t3.SWK_BIB}" target="_blank" rel="noopener">KPWK ↗</a></section>
<section class="card"><h2>🎓 {x("Sarawak: Endowment Fund (EFS)", "Sarawak: Endowment Fund (EFS)")}</h2>
<p class="big-num">RM1,000</p>
{ico_list([
    ("🎓", x("Savings held in trust for every Sarawak child born from 2019 - for studies, a career or a small business later", "Simpanan amanah untuk setiap anak Sarawak yang lahir mulai 2019 - untuk pelajaran, kerjaya atau modal perniagaan kecil kelak")),
    ("🪪", x("One or both parents must have Sarawak 'K' status", "Salah seorang atau kedua-dua ibu bapa mesti berstatus 'K' (Sarawak)")),
    ("⏰", "<strong>" + x("Apply within 1 year of the birth", "Mohon dalam tempoh 1 tahun selepas kelahiran") + "</strong> " + x("on the Sarawak Gov Portal - you need your baby's MyKid number", "di Sarawak Gov Portal - perlu nombor MyKid bayi")),
])}
<a class="btn ghost" href="{t3.SWK_EFS}" target="_blank" rel="noopener">KPWK ↗</a></section></div>
<section class="card"><h2>{x("Other state education savings schemes", "Skim simpanan pendidikan negeri lain")}</h2>
<p>{x("These state schemes credit Simpan SSPN accounts. Check eligibility and application dates with the state.", "Skim negeri ini mengkreditkan wang ke akaun Simpan SSPN. Semak kelayakan dan tarikh permohonan dengan pihak negeri.")}</p>
<ul>
<li>{x("Negeri Sembilan: RM100 once for eligible babies under the 2026 allocation. Apply within a year of birth.", "Negeri Sembilan: RM100 sekali bagi bayi yang layak di bawah peruntukan 2026. Mohon dalam tempoh setahun selepas kelahiran.")} <a href="https://ihsanmadani.gov.my/inisiatif/umum/negeri-sembilan-bantuan-kelahiran-baharu" target="_blank" rel="noopener">Ihsan MADANI ↗</a></li>
<li>{x("Sabah: BISTARI lists a one-off RM100 deposit for eligible newborns.", "Sabah: BISTARI menyenaraikan simpanan RM100 sekali bagi bayi baru lahir yang layak.")} <a href="https://bistari.sabah.gov.my/" target="_blank" rel="noopener">BISTARI ↗</a></li>
<li>{x("PTPTN's 2026 state budget summary also lists RM50 for eligible Melaka newborns under MeSRA Bayi, and RM200 for eligible Perak-born children under 13 under TASPEN.", "Ringkasan belanjawan negeri 2026 oleh PTPTN turut menyenaraikan RM50 bagi bayi baru lahir Melaka yang layak di bawah MeSRA Bayi, dan RM200 bagi anak kelahiran Perak bawah 13 tahun yang layak di bawah TASPEN.")} <a href="https://www.ptptn.gov.my/wp-content/uploads/2025/12/SIARAN-MEDIA-INISIATIF-BELANJAWAN-KERAJAAN-NEGERI-BANTU-RAKYAT-MELALUI-SIMPAN-SSPN-DAN-BAYARAN-BALIK-PINJAMAN-PTPTN_FINAL.pdf#page=1" target="_blank" rel="noopener">PTPTN ↗</a></li>
</ul></section>''')}
<p class="tool-links"><a class="btn ghost" href="leave.html">🗓️ {x("Maternity leave (98 days)", "Cuti bersalin (98 hari)")} →</a> <a class="btn ghost" href="after-birth.html">📄 {x("Birth registration & documents", "Daftar kelahiran & dokumen")} →</a></p>
{ad("in_content", x)}
<p class="small muted src-line">{x("Sources", "Sumber")}: <a href="{t3.STR_FAQ}" target="_blank" rel="noopener">LHDN STR 2026 FAQ</a> · <a href="{t3.HASIL_RELIEF_2026}" target="_blank" rel="noopener">HASiL 2026</a> · <a href="https://www.mof.gov.my/portal/en/news/speech/speech-the-fifth-madani-budget-2027" target="_blank" rel="noopener">{x("Budget 2027 speech", "Ucapan Belanjawan 2027")}</a> · <a href="{t3.BUDGET27_TAX}" target="_blank" rel="noopener">{x("Budget 2027 tax measures", "Langkah cukai Belanjawan 2027")}</a> · <a href="{t3.SWK_BIB}" target="_blank" rel="noopener">KPWK Sarawak</a>.</p>
"""
    write_page(lang, "aid.html", x("STR 2026, tax relief for parents & state aid for mums", "STR 2026, pelepasan cukai ibu bapa & bantuan negeri untuk ibu"),
               x("How much STR 2026 and SARA your family can get, income tax reliefs for parents (child, breastfeeding equipment, taska fees, SSPN) and Sarawak's RM450 maternity aid and RM1,000 newborn fund.",
                 "Berapa STR 2026 dan SARA yang keluarga anda boleh terima, pelepasan cukai untuk ibu bapa (anak, peralatan penyusuan, yuran taska, SSPN) serta Bantuan Ibu Bersalin RM450 dan dana bayi RM1,000 Sarawak."),
               body, {"str": t3.STR_2026})


def p_newborn_care(lang):
    x = tr(lang)
    hosp = _lis(x, [
        ("Vomits green fluid, or has a swollen tummy", "Muntah cecair hijau, atau perut kembung"),
        ("Isn't feeding well", "Tidak mahu menyusu dengan baik"),
        ("Has a fever (38°C or more)", "Demam (38°C atau lebih)"),
        ("Is floppy, very sleepy or breathing fast", "Lembik, sangat mengantuk atau bernafas laju"),
        ("Looks dehydrated or has fewer wet nappies", "Kelihatan kekurangan air atau lampin basah berkurangan"),
        ("Isn't putting on weight", "Berat badan tidak naik"),
        ("The cord keeps bleeding, more than a few spots", "Tali pusat terus berdarah, lebih daripada beberapa titik"),
        ("Turns yellow (jaundice) in the first 24 hours, or the yellow is getting worse quickly", "Kulit atau mata menjadi kuning dalam 24 jam pertama, atau kuning semakin teruk dengan cepat"),
    ])
    tabs = tabbar(x, "nc", [
        ("cord", "🪢", "Cord care", "Tali pusat", x("Falls off in 1-2 weeks", "Tanggal dalam 1-2 minggu"), "", "", False),
        ("bath", "🛁", "Bathing", "Mandi", x("First bath after 24 hours", "Mandi pertama selepas 24 jam"), "", "", False),
        ("bcg", "💉", "BCG jab", "Suntikan BCG", x("Blister is normal", "Lepuh adalah normal"), "", "", False),
        ("jaundice", "🟡", "Jaundice", "Kuning (jaundis)", x("Usually gone in 2 weeks", "Biasanya hilang dalam 2 minggu"), "", "", False),
        ("g6pd", "🧬", "G6PD", "G6PD", x("Tested at birth", "Diuji semasa lahir"), "", "", False),
        ("skin", "🌸", "Skin & rashes", "Kulit & ruam", x("Most are harmless", "Kebanyakan normal"), "", "", False),
        ("spit", "🍼", "Spit-up & burping", "Gumoh & sendawa", x("Normal if thriving", "Normal jika membesar baik"), "", "", False),
        ("myths", "🧐", "Myths & facts", "Mitos & fakta", x("What doctors say", "Kata doktor"), "", "", False),
        ("normal", "🤔", "Is this normal?", "Normal atau tidak?", x("Eyes, tongue, marks & more", "Mata, lidah, tanda lahir & lain-lain"), "", "", False),
        ("sleep", "😴", "Safe sleep", "Tidur selamat", x("On the back, own cot", "Telentang, katil sendiri"), "", "", False),
    ], hash_ok=True, prompt=x("What do you need help with?", "Apa yang anda perlukan?"))
    body = f"""
{page_head(x, "🛁", "t-ncare", x("New mum", "Ibu baharu"), x("Caring for your newborn", "Penjagaan bayi baru lahir"),
           x("The cord, bath time, the BCG jab, jaundice, rashes, spit-up, everyday worries and safe sleep - what's normal and what isn't.", "Tali pusat, mandi, suntikan BCG, kuning, ruam, gumoh, kebimbangan harian dan tidur selamat - apa yang normal dan apa yang tidak."))}
<aside class="box danger"><h2>{x("Take your baby to hospital if they:", "Bawa bayi ke hospital jika bayi:")}</h2><ul>{hosp}</ul>
<p><a href="baby-health.html">{x("More danger signs", "Tanda bahaya lain")} →</a> · {x("Emergency: call 999.", "Kecemasan: hubungi 999.")}</p></aside>
{tabs}
{tabpanel("nc", "cord", f'''<section class="card"><h2>{x("What you'll see", "Apa yang akan anda lihat")}</h2>
<ol class="timeline tl2">
<li><span class="tl-ico" aria-hidden="true">🍂</span><div><span class="when">{x("First days", "Hari-hari awal")}</span>{x("It dries and shrivels on its own", "Ia kering dan mengecut sendiri")}</div></li>
<li><span class="tl-ico" aria-hidden="true">📅</span><div><span class="when">{x("1 to 2 weeks", "1 hingga 2 minggu")}</span>{x("It drops off", "Ia tanggal")}</div></li>
<li><span class="tl-ico" aria-hidden="true">🩸</span><div><span class="when">{x("When it falls off", "Semasa tanggal")}</span>{x("A spot of blood on the nappy - normal", "Setitik darah pada lampin - normal")}</div></li>
</ol>
<h2>{x("Every day", "Setiap hari")}</h2>
<ul class="care-list">
<li><span class="tl-ico" aria-hidden="true">🌬️</span>{x("Leave it open to the air - no bandage or binding", "Biarkan terdedah - jangan balut atau ikat")}</li>
<li><span class="tl-ico" aria-hidden="true">🧼</span>{x("Gently clean the base once a day, or when it's damp", "Bersihkan pangkalnya perlahan-lahan sekali sehari, atau bila lembap")}</li>
<li><span class="tl-ico" aria-hidden="true">💧</span>{x("Wee or poo on it? Wash with clean water, then dry with clean cotton or gauze", "Terkena kencing atau najis? Basuh dengan air bersih, kemudian keringkan dengan kapas atau kain kasa bersih")}</li>
<li><span class="tl-ico" aria-hidden="true">🧴</span>{x("Damp or smelly? Use the alcohol swabs from the hospital", "Lembap atau berbau? Guna kapas alkohol dari hospital")}</li></ul>
<h2>{x("See a doctor if", "Jumpa doktor jika")}</h2>
<ul class="care-list">
<li><span class="tl-ico" aria-hidden="true">🟡</span>{x("Pus or redness", "Ada nanah atau kemerahan")}</li>
<li><span class="tl-ico" aria-hidden="true">😣</span>{x("Your baby cries when you touch it", "Bayi menangis apabila disentuh")}</li>
<li><span class="tl-ico" aria-hidden="true">🩸</span>{x("More than a few spots of blood, or bleeding for days", "Darah lebih daripada beberapa titik, atau berlarutan beberapa hari")}</li></ul>
<p><strong>🚫 {x("Never put ash or 'celak mata' on the stump.", "Jangan letak abu atau celak mata pada tunggul tali pusat.")}</strong></p>
{photo_fold(x, "cord")}</section>''')}
{tabpanel("nc", "bath", f'''<section class="card"><h2>{x("When", "Bila")}</h2>
<ul class="care-list">
<li><span class="tl-ico" aria-hidden="true">🕕</span>{x("WHO recommends delaying the first bath for at least 24 hours. During that time, dry your baby gently and keep them warm. Follow your maternity team's instructions for your baby.", "WHO mengesyorkan supaya mandi pertama ditangguhkan sekurang-kurangnya 24 jam. Dalam tempoh itu, keringkan bayi dengan lembut dan pastikan bayi kekal hangat. Ikut arahan pasukan bersalin untuk bayi anda.")}</li>
<li><span class="tl-ico" aria-hidden="true">📅</span>{x("Not every day - on other days, just wipe the face, neck, hands and bottom", "Tak perlu setiap hari - hari lain, cukup lap muka, leher, tangan dan punggung")}</li>
<li><span class="tl-ico" aria-hidden="true">🍼</span>{x("Not straight after a feed, or when baby is hungry or tired", "Bukan sejurus selepas menyusu, atau bila bayi lapar atau letih")}</li></ul>
<h2>{x("Get ready first", "Sediakan dahulu")}</h2>
<div class="chips-static"><span class="chip-static">🌡️ {x("Warm room", "Bilik hangat")}</span><span class="chip-static">🫗 {x("Warm water", "Air suam")}</span><span class="chip-static">🧺 {x("2 towels", "2 tuala")}</span><span class="chip-static">☁️ {x("Cotton wool", "Kapas")}</span><span class="chip-static">🧷 {x("Clean nappy", "Lampin bersih")}</span><span class="chip-static">👕 {x("Clothes", "Pakaian")}</span></div>
<h2>{x("Step by step", "Langkah demi langkah")}</h2>
<ol class="timeline tl2">
<li><span class="tl-ico" aria-hidden="true">🚿</span><div><span class="when">{x("Water", "Air")}</span>{x("Cold first, then add hot", "Air sejuk dahulu, kemudian air panas")}</div></li>
<li><span class="tl-ico" aria-hidden="true">💪</span><div><span class="when">{x("Test", "Uji")}</span>{x("With your wrist or elbow - mix well, no hot patches", "Dengan pergelangan tangan atau siku - kacau sebati, tiada bahagian panas")}</div></li>
<li><span class="tl-ico" aria-hidden="true">👁️</span><div><span class="when">{x("Eyes", "Mata")}</span>{x("Cotton wool in warm water, nose outwards - a fresh piece for each eye", "Kapas dicelup air suam, dari hidung ke luar - kapas baharu untuk setiap mata")}</div></li>
<li><span class="tl-ico" aria-hidden="true">👂</span><div><span class="when">{x("Ears", "Telinga")}</span>{x("No cotton buds inside", "Jangan masukkan putik kapas")}</div></li>
</ol>
<p><strong>🚫 {x("Never leave your baby alone in the bath, even for a second.", "Jangan tinggalkan bayi seorang diri semasa mandi, walaupun sesaat.")}</strong></p>
<p class="small muted">🟡 {x("Jaundiced (kuning) baby? No herbal baths.", "Bayi kuning? Jangan mandikan dengan air herba.")} <a href="#jaundice">{x("Jaundice", "Kuning")} →</a></p></section>''')}
{tabpanel("nc", "bcg", f'''<section class="card"><h2>{x("What you'll see", "Apa yang akan anda lihat")}</h2>
<ol class="timeline tl2">
<li><span class="tl-ico" aria-hidden="true">💉</span><div><span class="when">{x("Before going home", "Sebelum pulang")}</span>{x("BCG jab (against TB), plus the first hepatitis B jab", "Suntikan BCG (cegah tibi) dan suntikan pertama hepatitis B")}</div></li>
<li><span class="tl-ico" aria-hidden="true">🔴</span><div><span class="when">{x("Straight away", "Serta-merta")}</span>{x("A small raised bump", "Bonjolan kecil")}</div></li>
<li><span class="tl-ico" aria-hidden="true">💧</span><div><span class="when">{x("About 2 weeks", "Lebih kurang 2 minggu")}</span>{x("Turns into a blister or small sore", "Menjadi lepuh atau luka kecil")}</div></li>
<li><span class="tl-ico" aria-hidden="true">✨</span><div><span class="when">{x("Weeks to months", "Beberapa minggu hingga bulan")}</span>{x("Scabs, then leaves a small flat scar - normal", "Berkeruping, kemudian tinggal parut kecil yang rata - normal")}</div></li>
</ol>
<h2>{x("Caring for it", "Cara menjaganya")}</h2>
<ul class="care-list">
<li><span class="tl-ico" aria-hidden="true">🌬️</span>{x("Leave it uncovered", "Biarkan terbuka")}</li>
<li><span class="tl-ico" aria-hidden="true">🩹</span>{x("Oozing? Dry gauze until it scabs - no plaster", "Berair? Tutup dengan kain kasa kering sehingga berkeruping - jangan plaster")}</li>
<li><span class="tl-ico" aria-hidden="true">🏥</span>{x("Looks infected? See your klinik", "Nampak dijangkiti? Jumpa klinik")}</li></ul>
{photo_fold(x, "bcg")}
<p class="tool-links"><a class="btn ghost" href="vaccines.html">💉 {x("Your baby's vaccine dates", "Tarikh vaksin bayi")} →</a>
<a class="btn ghost" href="klinik.html#record-book">📘 {x("Baby's record book", "Buku rekod bayi")} →</a></p></section>''')}
{tabpanel("nc", "jaundice", jaundice_panel(x))}
{tabpanel("nc", "g6pd", g6pd_panel(x))}
{tabpanel("nc", "skin", nc_skin(x))}
{tabpanel("nc", "spit", nc_spit(x))}
{tabpanel("nc", "myths", newborn_myths(x))}
{tabpanel("nc", "normal", nc_normal(x))}
{tabpanel("nc", "sleep", nc_sleep(x))}
{ad("in_content", x)}
{src_line(x, [(x("KKM Perinatal Care Manual", "Manual Penjagaan Perinatal KKM"), t3.PCM),
              (x("WHO: caring for a newborn", "WHO: penjagaan bayi baru lahir"), "https://www.who.int/tools/your-life-your-health/life-phase/newborns-and-children-under-5-years/caring-for-newborns"),
              ("NHS: washing your baby", "https://www.nhs.uk/baby/caring-for-a-newborn/washing-and-bathing-your-baby/"),
              ("NHS: BCG vaccine", "https://www.nhs.uk/vaccinations/bcg-vaccine-for-tuberculosis-tb/"),
              ("NHS: sticky eye", t4.STICKY_EYE), ("NHS: tongue-tie", t4.TONGUE_TIE), ("NHS: birthmarks", t4.BIRTHMARKS),
              ("NHS: umbilical hernia", t4.HERNIA), ("NHS: enough milk", t4.ENOUGH_MILK), ("NHS 111 Wales: your newborn", t4.NEWBORN_BODY),
              ("AAP: newborn sounds", t4.AAP_SOUNDS), ("AAP: hiccups", t4.AAP_HICCUPS), ("NHS: SIDS", t4.SIDS),
              (x("MyHEALTH: jaundice", "MyHEALTH: kekuningan"), "http://www.myhealth.gov.my/kekuningan-pada-bayi-baru-lahir/"),
              (x("MyHEALTH: G6PD screening", "MyHEALTH: saringan G6PD"), "http://www.myhealth.gov.my/en/g6pd-screening-newborn/"),
              (x("MyHEALTH: G6PD deficiency", "MyHEALTH: kekurangan G6PD"), "http://myhealth.moh.gov.my/en/g6pd-deficiency-2/"),
              ("NHS: jaundice in babies", t4.JAUNDICE_NHS), ("NICE: jaundice in newborn babies", t4.NICE_JAUNDICE),
              ("NHS: sun safety", t4.NHS_SUN)])}
<p class="small muted">{x("Photos: Wikimedia Commons and open-access medical journals (shown from Open-i, US National Library of Medicine), free licences - the photographer or authors and the licence are under each photo.", "Foto: Wikimedia Commons dan jurnal perubatan akses terbuka (dipaparkan dari Open-i, Perpustakaan Perubatan Kebangsaan Amerika Syarikat), lesen bebas - nama jurugambar atau penulis dan lesen ada di bawah setiap foto.")}</p>
"""
    write_page(lang, "newborn-care.html", x("Newborn care: cord, bathing, jaundice, rashes, is this normal? & safe sleep", "Penjagaan bayi baru lahir: tali pusat, mandi, kuning, ruam, normal atau tidak & tidur selamat"),
               x("How to look after your newborn's cord stump, bathing, the BCG blister, jaundice (kuning) and G6PD, common rashes and spit-up, sticky eyes, tongue-tie, blue-grey birthmarks, a belly-button bulge, first-week weight loss, safe sleep - and the KKM list of harmful traditional practices.",
                 "Cara menjaga tali pusat, mandi, lepuh BCG, kuning dan G6PD, ruam biasa dan gumoh, mata bertahi, lidah terikat, tompok biru-kelabu, pusat terjojol, berat turun minggu pertama, tidur selamat - dan senarai amalan tradisi yang memudaratkan menurut KKM."),
               body)


def il_hfmd(x):
    """Illnesses > HFMD tab (short one-liners since 3 Dec 2026). Source: t3.HFMD_FAQ."""
    return f'''<section class="card"><h2>{x("Signs", "Tanda-tanda")}</h2>
{tl_list([
    ("🤒", x("First", "Mula-mula"), x("Fever, feeling unwell and not wanting to eat", "Demam, rasa tidak sihat dan kurang selera makan")),
    ("👄", x("A day or two later", "Sehari dua kemudian"), x("Mouth ulcers", "Ulser mulut")),
    ("✨", x("7 to 10 days", "7 hingga 10 hari"), x("Usually heals by itself", "Biasanya sembuh sendiri")),
])}
{ico_list([
    ("✋", x("Red spots on the palms, soles or between the fingers - may turn into blisters; sometimes on the knees, elbows and bottom. Usually not itchy", "Ruam merah pada tapak tangan, tapak kaki atau celah jari - mungkin menjadi lepuh; kadang-kadang juga pada lutut, siku dan punggung. Biasanya tidak gatal")),
    ("👶", x("9 in 10 cases are children aged 5 and under", "9 daripada 10 kes melibatkan kanak-kanak berumur 5 tahun ke bawah")),
])}</section>
<section class="card"><h2>{x("Care at home", "Penjagaan di rumah")}</h2>
{ico_list([
    ("💊", x("No medicine kills the virus, and there's no vaccine - treat the fever and sore mouth as your doctor advises", "Tiada ubat yang membunuh virus ini dan tiada vaksin - rawat demam dan sakit mulut seperti yang dinasihatkan doktor")),
    ("🥤", "<strong>" + x("Keep them drinking - a sore mouth makes children refuse drinks, and they dry out quickly", "Pastikan anak terus minum - mulut yang sakit membuatkan anak enggan minum dan cepat kekurangan air") + "</strong>"),
    ("🍲", x("Favourite foods and drinks, and plenty of rest", "Beri makanan dan minuman kegemaran, serta rehat yang cukup")),
    ("🏠", x("Keep them home from taska, tadika or school, and tell them - children spread it for about a week after symptoms start", "Jangan hantar anak ke taska, tadika atau sekolah, dan maklumkan kepada mereka - anak boleh menjangkiti orang lain selama lebih kurang seminggu selepas bergejala")),
])}
<h2>{x("How it spreads", "Cara ia merebak")}</h2>
{chip_row([x("Coughs and sneezes", "Batuk dan bersin"), x("Blister fluid", "Cecair lepuh"), x("Poo", "Najis"),
           x("Shared cups, spoons and towels", "Berkongsi cawan, sudu dan tuala"), x("Door handles and other surfaces", "Pemegang pintu dan permukaan lain")])}
{ico_list([
    ("🧼", x("Wash hands with soap after nappy changes and after touching blisters", "Cuci tangan dengan sabun selepas menukar lampin dan menyentuh lepuh")),
    ("🧸", x("Clean toys and floors", "Bersihkan mainan serta lantai")),
])}</section>
<aside class="box danger"><h2>{x("Take your child to hospital straight away if:", "Bawa anak ke hospital segera jika:")}</h2><ul>
<li>{x("Fever above 38.5°C, or fever for more than 48 hours", "Demam melebihi 38.5°C, atau demam lebih 48 jam")}</li>
<li>{x("Sudden jerks or startles when sleeping or waking - new, or more often", "Terkejut-terkejut semasa tidur atau bangun - baru berlaku, atau semakin kerap")}</li>
<li>{x("Less active than usual, or looks weak and lethargic", "Kurang aktif daripada biasa, atau kelihatan lemah dan lesu")}</li>
<li>{x("Vomits more than 2 times in 12 hours", "Muntah lebih 2 kali dalam 12 jam")}</li>
<li>{x("Eating or drinking little, dry or light nappies, dark yellow pee, dry lips or a dry, whitish tongue", "Kurang makan atau minum, lampin kering atau ringan, air kencing kuning pekat, bibir kering atau lidah kering dan keputihan")}</li></ul>
<p>{x("Rarely, one type of the virus (EV71) can inflame the brain or heart - that's why these signs matter.", "Dalam kes yang jarang, sejenis virus (EV71) boleh menyebabkan radang otak atau jantung - sebab itu tanda-tanda ini penting.")}</p></aside>'''


def il_tummy(x):
    """Illnesses > Diarrhoea & vomiting tab (short one-liners since 3 Dec 2026). Source: NHS diarrhoea and vomiting."""
    return f'''<section class="card"><h2>{x("Care at home", "Penjagaan di rumah")}</h2>
{ico_list([
    ("💧", "<strong>" + x("Fluids come first, so your child doesn't get dehydrated", "Air paling penting, supaya anak tidak kekurangan air (dehidrasi)") + "</strong>"),
    ("🤱", x("Keep breastfeeding or bottle feeding - being sick? Smaller feeds, more often", "Teruskan menyusu badan atau botol - bayi muntah? Beri sedikit tetapi lebih kerap")),
    ("🍼", x("Don't make formula weaker - use the usual strength", "Jangan cairkan susu formula - bancuh seperti biasa")),
    ("🥄", x("On formula or solids? Small sips of water between feeds", "Minum susu formula atau makan makanan pejal? Beri air sedikit-sedikit antara susuan")),
    ("🧂", x("ORS (oral rehydration salts) from a pharmacy or klinik replaces lost water and salts - mix exactly as the packet says", "ORS (garam rehidrasi oral) dari farmasi atau klinik menggantikan air dan garam yang hilang - bancuh tepat seperti arahan pada paket")),
    ("🚫", x("No fruit juice or fizzy drinks - they can make diarrhoea worse", "Elakkan jus buah dan minuman berkarbonat - ia boleh memburukkan cirit-birit")),
    ("💊", x("No medicine to stop diarrhoea for children", "Jangan beri kanak-kanak ubat untuk menghentikan cirit-birit")),
])}
<h2>{x("How long it lasts", "Berapa lama")}</h2>
{tl_list([
    ("🤢", x("1 or 2 days", "1 atau 2 hari"), x("Vomiting usually stops", "Muntah biasanya berhenti")),
    ("🚽", x("5 to 7 days", "5 hingga 7 hari"), x("Diarrhoea usually stops", "Cirit-birit biasanya berhenti")),
    ("🏫", x("2 days after the last bout", "2 hari selepas kali terakhir"), x("Back to taska - and keep washing hands with soap", "Boleh kembali ke taska - dan terus kerap cuci tangan dengan sabun")),
])}</section>
<aside class="box"><h2>{x("See a doctor today if:", "Jumpa doktor hari ini jika:")}</h2><ul>
<li>{x("Your baby is under 1 year and you're worried", "Bayi bawah 1 tahun dan anda risau")}</li>
<li>{x("Your child stops breastfeeding or bottle feeding", "Anak berhenti menyusu badan atau botol")}</li>
<li>{x("Fewer wet nappies or other signs of dehydration", "Lampin basah berkurangan atau tanda-tanda kekurangan air yang lain")}</li>
<li>{x("There's blood in the poo", "Ada darah dalam najis")}</li>
<li>{x("Diarrhoea hasn't stopped after 7 days", "Cirit-birit tidak berhenti selepas 7 hari")}</li></ul></aside>'''


def il_cough(x):
    """Illnesses > Cough & cold tab (short one-liners since 3 Dec 2026). Sources: t3.COUGH_KKM, NHS cough."""
    return f'''<aside class="box danger"><h2>{x("No cough or cold medicine for children under 2", "Tiada ubat batuk atau selesema untuk kanak-kanak bawah 2 tahun")}</h2>
<p>{x("Cough and cold syrups can cause serious side effects in under-2s, including slowed breathing and death. KKM requires a warning on the label. That includes:", "Sirap batuk dan selesema boleh menyebabkan kesan sampingan serius pada kanak-kanak bawah 2 tahun, termasuk pernafasan perlahan dan kematian. KKM mewajibkan amaran pada label. Ini termasuk:")}</p>
{chip_row([x("Antihistamines, e.g. chlorpheniramine", "Antihistamin, cth. chlorpheniramine"), x("Cough suppressants", "Penahan batuk"),
           x("Decongestants, e.g. pseudoephedrine", "Dekongestan, cth. pseudoephedrine")])}</aside>
<section class="card"><h2>{x("What helps", "Apa yang membantu")}</h2>
{ico_list([
    ("💧", x("Saline nose drops or spray (sodium chloride 0.9%) for a blocked nose", "Titisan atau semburan hidung salin (sodium chloride 0.9%) untuk hidung tersumbat")),
    ("👃", x("A bulb syringe to gently suck mucus out of the nose", "Picagari bulb untuk menyedut hingus keluar dari hidung dengan lembut")),
    ("🌫️", x("A cool-mist humidifier", "Alat pelembap udara (mist humidifier)")),
    ("🤱", x("Plenty of fluids - keep breastfeeding", "Banyakkan minum - teruskan menyusu badan")),
])}
<p class="small muted">{x("Most coughs and colds are mild and get better on their own.", "Kebanyakan batuk dan selesema adalah ringan dan sembuh sendiri.")}</p></section>
<aside class="box"><h2>{x("See a doctor if:", "Jumpa doktor jika:")}</h2><ul>
<li>{x("Breathing is hard or noisy, or the skin between the ribs sucks in - go now", "Susah bernafas atau berbunyi, atau kulit di celah tulang rusuk tertarik ke dalam - pergi sekarang")}</li>
<li>{x("Baby under 3 months with a fever", "Bayi bawah 3 bulan yang demam")}</li>
<li>{x("A cough that lasts more than 3 weeks", "Batuk berlarutan lebih 3 minggu")}</li></ul></aside>'''


def il_dengue(x):
    """Illnesses > Dengue tab (short one-liners and chips since 3 Dec 2026). Sources: t3.DENGUE_KKM, t3.DENGUE_WHO."""
    return f'''<section class="card"><h2>{x("Signs", "Tanda-tanda")}</h2>
{chip_row([x("High fever", "Demam tinggi"), x("Bad headache", "Sakit kepala teruk"), x("Pain behind the eyes", "Sakit di belakang mata"),
           x("Muscle and joint pain", "Sakit otot dan sendi"), x("Feeling sick or vomiting", "Loya atau muntah"), x("Swollen glands", "Kelenjar bengkak"), x("Rash", "Ruam")])}
<p><strong>⚠️ {x("The dangerous stage often comes as the fever goes away - keep watching for the warning signs.", "Peringkat bahaya selalunya berlaku ketika demam mula kebah - terus perhatikan tanda amaran.")}</strong></p></section>
<section class="card"><h2>{x("Care at home", "Penjagaan di rumah")}</h2>
{ico_list([
    ("🛌", x("Rest, and check the temperature often", "Rehat secukupnya, dan kerap periksa suhu badan")),
    ("🥥", x("Drink plenty: water, barley water, coconut water or ORS", "Banyakkan minum: air kosong, air barli, air kelapa atau ORS")),
    ("💊", x("For fever, paracetamol only - as your doctor advises", "Untuk demam, paracetamol sahaja - seperti yang dinasihatkan doktor")),
    ("🚫", "<strong>" + x("Never ibuprofen, aspirin or other anti-inflammatory painkillers - they raise the risk of bleeding", "Jangan beri ibuprofen, aspirin atau ubat tahan sakit anti-radang yang lain - ia meningkatkan risiko pendarahan") + "</strong>"),
])}</section>
<aside class="box danger"><h2>{x("Go to a klinik or hospital straight away if there is:", "Pergi ke klinik atau hospital segera jika:")}</h2><ul>
<li>{x("Vomiting that won't stop, or tummy pain", "Muntah berterusan, atau sakit perut")}</li>
<li>{x("Extreme tiredness or restlessness", "Terlalu letih atau gelisah")}</li>
<li>{x("Bleeding from the nose or gums, or blood in vomit or poo", "Berdarah dari hidung atau gusi, atau darah dalam muntah atau najis")}</li>
<li>{x("Fast or difficult breathing, or pale, cold skin", "Bernafas laju atau susah, atau kulit pucat dan sejuk")}</li></ul></aside>
<section class="card"><h2>{x("Prevent it", "Cegah denggi")}</h2>
{ico_list([
    ("⏱️", x("10 minutes a week: find and empty standing water where Aedes mosquitoes breed", "10 minit seminggu: cari dan buang air bertakung tempat nyamuk Aedes membiak")),
])}
{chip_row([x("Pots", "Pasu"), x("Containers", "Bekas"), x("Roof gutters", "Longkang bumbung"), x("Old tyres", "Tayar lama")])}
{ico_list([
    ("🧴", x("Mosquito repellent suitable for your child's age", "Penghalau nyamuk yang sesuai dengan umur anak")),
])}</section>'''


def il_bronch(x):
    """Illnesses > Bronchiolitis (RSV) tab (short one-liners and a timeline since 3 Dec 2026). Source: t4.BRONCH."""
    return f'''<section class="card">
{ico_list([
    ("🦠", x("A chest infection caused by a virus, usually RSV", "Jangkitan dada yang disebabkan oleh virus, biasanya RSV")),
    ("👶", x("Almost all children catch RSV before age 2", "Hampir semua kanak-kanak dijangkiti RSV sebelum umur 2 tahun")),
    ("⚠️", x("Usually mild - but can be serious for babies under 6 months, babies born early, and children with heart or lung problems", "Biasanya ringan - tetapi boleh menjadi serius bagi bayi bawah 6 bulan, bayi pramatang, dan kanak-kanak yang ada masalah jantung atau paru-paru")),
])}</section>
<section class="card"><h2>{x("Signs", "Tanda-tanda")}</h2>
{tl_list([
    ("🤧", x("First", "Mula-mula"), x("Like a cold: sneezing, a runny or blocked nose, a slight fever", "Seperti selesema: bersin, hidung berair atau tersumbat, demam sedikit")),
    ("😮‍💨", x("Then", "Kemudian"), x("Cough, faster breathing, wheezing or crackly breathing, feeding less, crankiness", "Batuk, bernafas lebih laju, nafas berbunyi (berdehit), kurang menyusu, mudah meragam")),
    ("📅", x("Days 3 to 5", "Hari ke-3 hingga ke-5"), x("Usually the worst", "Biasanya paling teruk")),
    ("✨", x("About 3 weeks", "Lebih kurang 3 minggu"), x("The cough usually clears", "Batuk biasanya pulih")),
])}</section>
<aside class="box danger"><h2>{x("Go to hospital now, or call 999, if:", "Pergi ke hospital sekarang, atau hubungi 999, jika:")}</h2><ul>
<li>{x("Breathing is hard - grunting, the tummy sucking in under the ribs, or very fast breathing", "Susah bernafas - mendengus, perut tertarik ke dalam di bawah tulang rusuk, atau bernafas sangat laju")}</li>
<li>{x("There are pauses in breathing", "Ada jeda (berhenti seketika) semasa bernafas")}</li>
<li>{x("Lips, tongue or skin look blue or grey (on darker skin, check the palms, soles, lips, gums and inside the eyelids)", "Bibir, lidah atau kulit kelihatan biru atau kelabu (pada kulit gelap, periksa tapak tangan, tapak kaki, bibir, gusi dan bahagian dalam kelopak mata)")}</li>
<li>{x("Your child is floppy, or won't wake up or stay awake", "Anak lembik, atau tidak dapat dikejutkan atau tidak dapat berjaga")}</li></ul></aside>
<aside class="box"><h2>{x("See a doctor today if:", "Jumpa doktor hari ini jika:")}</h2><ul>
<li>{x("The cold is getting worse", "Selesema semakin teruk")}</li>
<li>{x("Feeding much less than normal, or a dry nappy for 12 hours or more", "Menyusu jauh kurang daripada biasa, atau lampin kering selama 12 jam atau lebih")}</li>
<li>{x("Under 3 months with a temperature of 38°C or more, or 3 to 6 months old with a temperature of 39°C or more", "Bawah 3 bulan dengan suhu 38°C atau lebih, atau berumur 3 hingga 6 bulan dengan suhu 39°C atau lebih")}</li>
<li>{x("Very tired, irritable or not themselves", "Sangat letih, meragam atau tidak seperti biasa")}</li></ul></aside>
<section class="card"><h2>{x("Care at home", "Penjagaan di rumah")}</h2>
{ico_list([
    ("🩺", x("No specific medicine - it usually gets better on its own", "Tiada ubat khusus - ia biasanya sembuh sendiri")),
    ("🧍", x("Keep your baby upright as much as possible when awake", "Pastikan bayi dalam kedudukan tegak seboleh-bolehnya ketika berjaga")),
    ("🍼", x("Smaller feeds, more often", "Beri susu sedikit tetapi lebih kerap")),
    ("🌙", x("Check on your baby regularly, including at night", "Kerap periksa keadaan bayi, termasuk pada waktu malam")),
    ("💊", x("Distressed? Paracetamol from 2 months old, as your doctor or pharmacist advises. No aspirin", "Bayi tidak selesa? Paracetamol mulai umur 2 bulan, seperti yang dinasihatkan doktor atau ahli farmasi. Jangan beri aspirin")),
    ("🚫", x("Don't bring a fever down by sponging with cold water or taking off all their clothes", "Jangan turunkan demam dengan mengelap air sejuk atau menanggalkan semua pakaian")),
    ("🚭", x("No smoking near your child", "Jangan merokok berdekatan anak")),
])}</section>
<section class="card"><h2>{x("Prevent it", "Cegah bronkiolitis")}</h2>
{ico_list([
    ("🧼", x("Wash your hands and your child's hands often", "Kerap cuci tangan anda dan anak")),
    ("🧸", x("Clean toys and surfaces", "Bersihkan mainan dan permukaan")),
    ("🥄", x("Don't share cups or spoons", "Jangan berkongsi cawan atau sudu")),
    ("🤧", x("Keep newborns away from anyone with a cold or flu", "Jauhkan bayi baru lahir daripada sesiapa yang selesema atau demam selesema")),
])}</section>'''


def p_illnesses(lang):
    x = tr(lang)
    urgent = _lis(x, [
        ("Is very sleepy, floppy or hard to wake, or has a fit", "Sangat mengantuk, lembik atau susah dikejutkan, atau sawan"),
        ("Is struggling to breathe or breathing very fast", "Susah bernafas atau bernafas sangat laju"),
        ("Has blue, grey or very pale lips or tongue", "Bibir atau lidah biru, kelabu atau sangat pucat"),
        ("Vomits blood, or green vomit", "Muntah darah, atau muntah hijau"),
        ("Bleeds from the nose or gums, or has black poo", "Berdarah dari hidung atau gusi, atau najis hitam"),
        ("Shows signs of dehydration: dry nappies or very little dark pee, dry lips and tongue, sunken eyes, no tears", "Tanda kekurangan air: lampin kering atau air kencing sedikit dan pekat, bibir dan lidah kering, mata cengkung, menangis tanpa air mata"),
    ])
    tabs = tabbar(x, "il", [
        ("hfmd", "✋", "HFMD", "HFMD", x("Hand, foot & mouth", "Tangan, kaki & mulut"), "", "", False),
        ("tummy", "🤢", "Diarrhoea & vomiting", "Cirit-birit & muntah", x("Fluids first", "Utamakan air"), "", "", False),
        ("cough", "🤧", "Cough & cold", "Batuk & selesema", x("No cough syrup under 2", "Tiada ubat batuk bawah 2 tahun"), "", "", False),
        ("dengue", "🦟", "Dengue", "Denggi", x("Paracetamol only", "Paracetamol sahaja"), "", "", False),
        ("bronch", "🫁", "Bronchiolitis (RSV)", "Bronkiolitis (RSV)", x("Babies most at risk", "Bayi paling berisiko"), "", "", False),
        ("myths", "🧐", "Myths & facts", "Mitos & fakta", x("What doctors say", "Kata doktor"), "", "", False),
    ], hash_ok=True, prompt=x("Which illness?", "Penyakit apa?"))
    body = f"""
{page_head(x, "🤒", "t-ill", x("Mum & kids", "Ibu & anak"), x("Common childhood illnesses", "Penyakit biasa kanak-kanak"),
           x("HFMD, tummy bugs, coughs, dengue and bronchiolitis - home care and when to go to hospital.", "HFMD, cirit-birit, batuk, denggi dan bronkiolitis - penjagaan di rumah dan bila perlu ke hospital."))}
<aside class="box danger"><h2>{x("Go to hospital now, or call 999, if your child:", "Pergi ke hospital sekarang, atau hubungi 999, jika anak anda:")}</h2><ul>{urgent}</ul>
<p>{x("Baby under 3 months with a temperature of 38°C or more: go now too.", "Bayi bawah 3 bulan dengan suhu 38°C atau lebih: pergi sekarang juga.")} <a href="baby-health.html#fever">{x("Fever guide", "Panduan demam")} →</a></p></aside>
<p class="hint rb-hint">📘 {x("Going to the klinik or hospital? Bring your child's health record book.", "Ke klinik atau hospital? Bawa buku rekod kesihatan anak.")}
<a href="klinik.html#record-book">{x("About the record book & check-up schedule", "Tentang buku rekod & jadual pemeriksaan")} →</a></p>
{tabs}
{tabpanel("il", "hfmd", il_hfmd(x))}\n{tabpanel("il", "tummy", il_tummy(x))}\n{tabpanel("il", "cough", il_cough(x))}\n{tabpanel("il", "dengue", il_dengue(x))}\n{tabpanel("il", "bronch", il_bronch(x))}\n{tabpanel("il", "myths", illness_myths(x))}
{ad("in_content", x)}
{src_line(x, [(x("JKN Sarawak: HFMD", "JKN Sarawak: HFMD"), t3.HFMD_FAQ), (x("JKN Perlis: cough medicine", "JKN Perlis: ubat batuk"), t3.COUGH_KKM),
              (x("KKM: dengue care at home", "KKM: penjagaan denggi di rumah"), t3.DENGUE_KKM), ("WHO: dengue", t3.DENGUE_WHO),
              ("NHS: diarrhoea and vomiting", "https://www.nhs.uk/conditions/diarrhoea-and-vomiting/"), ("NHS: cough", "https://www.nhs.uk/symptoms/cough/"),
              ("NHS: bronchiolitis", t4.BRONCH), (x("NHS: chickenpox", "NHS: cacar air"), t4.NHS_CHICKENPOX)])}
"""
    write_page(lang, "illnesses.html", x("HFMD, diarrhoea, cough, dengue & bronchiolitis in children: care & danger signs", "HFMD, cirit-birit, batuk, denggi & bronkiolitis kanak-kanak: penjagaan & tanda bahaya"),
               x("Hand, foot and mouth disease (HFMD), diarrhoea and vomiting, coughs and colds, dengue and bronchiolitis (RSV) in children - home care and when to go to hospital.",
                 "Penyakit tangan, kaki dan mulut (HFMD), cirit-birit dan muntah, batuk dan selesema, denggi serta bronkiolitis (RSV) kanak-kanak - penjagaan di rumah dan bila perlu ke hospital."),
               body)


def bi_signs(x):
    """Birth > Signs of labour tab (short one-liners since 3 Dec 2026). Sources: NHS signs of labour, t3.PCM."""
    return f'''<section class="card">
{ico_list([
    ("💪", "<strong>" + x("Contractions", "Kontraksi") + "</strong> - " + x("your womb tightens, then relaxes. Like strong period pains, getting longer, stronger and closer together", "rahim mengeras, kemudian mengendur. Seperti senggugut yang kuat, semakin lama, semakin kuat dan semakin kerap")),
    ("🔄", "<strong>" + x("Practice contractions (Braxton Hicks)", "Kontraksi latihan (Braxton Hicks)") + "</strong> - " + x("usually painless, short and irregular, and don't build up", "biasanya tidak sakit, singkat dan tidak tetap, serta tidak semakin kuat")),
    ("🩷", "<strong>" + x("A 'show'", "Tanda lendir (show)") + "</strong> - " + x("a sticky, jelly-like pink mucus plug comes away. Labour may follow quickly or in a few days. Not everyone has one", "lendir pekat seperti jeli berwarna merah jambu keluar. Bersalin mungkin menyusul dengan cepat atau dalam beberapa hari. Tidak semua ibu mengalaminya")),
    ("💧", "<strong>" + x("Waters breaking", "Air ketuban pecah") + "</strong> - " + x("a slow trickle or a sudden gush you can't control; the waters are clear and pale", "meleleh perlahan atau terpancut tanpa dapat dikawal; air ketuban jernih dan pucat")),
    ("🩹", x("Waters broken? Use a pad (not a tampon) so staff can check the colour, and call your hospital", "Air ketuban pecah? Pakai tuala wanita (bukan tampon) supaya petugas boleh memeriksa warnanya, dan hubungi hospital")),
    ("🦴", "<strong>" + x("Backache, and an urge to go to the toilet", "Sakit belakang, dan rasa hendak ke tandas") + "</strong> - " + x("your baby's head pressing down", "akibat tekanan kepala bayi")),
])}</section>
<section class="card"><h2>{x("When to go to hospital", "Bila perlu ke hospital")}</h2>
{ico_list([
    ("📞", x("Contractions regular, every 5 minutes or more often: call your hospital", "Kontraksi tetap, setiap 5 minit atau lebih kerap: hubungi hospital")),
    ("🤔", x("Unsure or worried? Call any time", "Tidak pasti atau risau? Hubungi bila-bila masa")),
    ("🏠", x("Early labour can take hours or even days - you may be advised to stay home until contractions are frequent", "Peringkat awal bersalin boleh mengambil masa berjam-jam atau berhari-hari - anda mungkin dinasihatkan tunggu di rumah sehingga kontraksi lebih kerap")),
    ("📕", x("Bring your pink book (Rekod Kesihatan Ibu) and your hospital bag", "Bawa buku pink (Rekod Kesihatan Ibu) dan beg hospital anda")),
])}
<p class="tool-links"><a class="btn" href="labour.html">⏱️ {x("Contraction timer", "Pemasa kontraksi")} →</a> <a class="btn ghost" href="hospital-bag.html">👜 {x("Hospital bag", "Beg hospital")} →</a></p></section>'''


def bi_stages(x):
    """Birth > The 3 stages tab (timeline since 3 Dec 2026). Sources: t3.PCM, t4.NHS_LABOUR_STAGES."""
    return f'''<section class="card">
{tl_list([
    ("1️⃣", x("Stage 1: the cervix opens", "Peringkat 1: pintu rahim terbuka"),
     x("This stage ends when the cervix is fully open (about 10 cm). The NHS estimates 8 to 18 hours from established labour to full dilation for a first birth and about 5 to 12 hours for a second or third birth.", "Peringkat ini berakhir apabila pintu rahim terbuka penuh (kira-kira 10 cm). Anggaran NHS dari fasa aktif hingga bukaan penuh ialah 8 hingga 18 jam untuk kelahiran pertama dan kira-kira 5 hingga 12 jam untuk kelahiran kedua atau ketiga.")
     + '<br><span class="small muted">' + x("Early (latent) phase up to 4 cm; active labour from 4 cm. Moving around or changing position can help.", "Fasa awal (laten) sehingga 4 cm; fasa aktif bermula dari 4 cm. Bergerak atau menukar posisi boleh membantu.") + "</span>"),
    ("2️⃣", x("Stage 2: your baby is born", "Peringkat 2: bayi dilahirkan"),
     x("This lasts from full dilation until birth. Pushing can take up to 3 hours for a first baby or up to 2 hours if you have given birth before. Your midwife will guide you.", "Peringkat ini bermula apabila pintu rahim terbuka penuh dan berakhir apabila bayi lahir. Meneran boleh mengambil masa sehingga 3 jam untuk kelahiran pertama atau sehingga 2 jam jika anda pernah bersalin. Bidan akan membimbing anda.")),
    ("3️⃣", x("Stage 3: the placenta comes out", "Peringkat 3: uri dikeluarkan"),
     x("With active management, your care team offers an injection to help the womb contract and reduce bleeding. Without active management, the placenta can take up to an hour to come out.", "Dalam pengurusan aktif, pasukan penjagaan menawarkan suntikan untuk membantu rahim mengecut dan mengurangkan pendarahan. Tanpa pengurusan aktif, uri boleh mengambil masa sehingga sejam untuk keluar.")),
])}</section>
<p class="hint">📘 {x("After the birth, your baby gets their own health record book - their birth details and first jabs (BCG and hepatitis B) are written in it.", "Selepas bersalin, bayi akan menerima buku rekod kesihatannya sendiri - maklumat kelahiran dan suntikan pertama (BCG dan hepatitis B) dicatat di dalamnya.")}
<a href="klinik.html#record-book">{x("About the record book & check-up schedule", "Tentang buku rekod & jadual pemeriksaan")} →</a></p>'''


def p_birth(lang):
    x = tr(lang)
    tabs = tabbar(x, "bi", [
        ("signs", "🔔", "Signs of labour", "Tanda bersalin", x("Show, waters, contractions", "Lendir, air ketuban, kontraksi"), "", "", False),
        ("stages", "🪜", "The 3 stages", "3 peringkat", x("What happens in each stage", "Apa yang berlaku pada setiap peringkat"), "", "", False),
        ("pain", "💆", "Pain relief", "Melegakan sakit", x("Epidural, gas & more", "Epidural, gas & lain-lain"), "", "", False),
        ("cs", "✂️", "Caesarean", "Caesarean", x("Planned or emergency", "Dirancang atau kecemasan"), "", "", False),
        ("myths", "🧐", "Myths & facts", "Mitos & fakta", x("What doctors say", "Kata doktor"), "", "", False),
    ], hash_ok=True, prompt=x("What do you want to know?", "Apa yang anda mahu tahu?"))
    body = f"""
{page_head(x, "👣", "t-birth", x("Pregnant", "Sedang hamil"), x("Signs of labour & giving birth", "Tanda bersalin & proses bersalin"),
           x("How to tell labour has started, when to go to hospital, and what happens next.", "Cara mengenal pasti tanda bersalin, bila perlu ke hospital, dan apa yang berlaku seterusnya."))}
<aside class="box danger"><h2>{x("Call your labour ward or go to hospital now if:", "Hubungi wad bersalin atau pergi ke hospital sekarang jika:")}</h2><ul>
<li>{x("Your waters break - especially if they're smelly, or green, brown or coloured", "Air ketuban pecah - terutamanya jika berbau, atau berwarna hijau, perang atau keruh")}</li>
<li>{x("You're bleeding (more than a little pink mucus)", "Anda berdarah (lebih daripada sedikit lendir merah jambu)")}</li>
<li>{x("Your baby is moving less than usual", "Bayi kurang bergerak daripada biasa")}</li>
<li>{x("You're less than 37 weeks and think labour has started", "Kandungan kurang 37 minggu dan anda rasa sudah mula bersalin")}</li>
<li>{x("A contraction lasts longer than 2 minutes, or you have 6 or more in 10 minutes", "Satu kontraksi berlarutan lebih 2 minit, atau 6 kali atau lebih dalam 10 minit")}</li></ul>
<p><strong>{x("Baby coming now and a strong urge to push: call 999.", "Bayi akan keluar dan rasa sangat hendak meneran: hubungi 999.")}</strong></p></aside>
{tabs}
{tabpanel("bi", "signs", bi_signs(x))}\n{tabpanel("bi", "stages", bi_stages(x))}\n{tabpanel("bi", "pain", f'''<p class="dp-intro">{x("Not every hospital offers every method - ask at your antenatal visits what yours has.", "Tidak semua hospital menawarkan semua kaedah - tanya semasa lawatan antenatal apa yang ada di hospital pilihan anda.")}</p>
<ul class="price-list">
<li><span><strong>{x("Epidural", "Epidural")}</strong> - {x("medicine through a thin tube in your lower back. Needs an anaesthetist - not every hospital has one. About 30-40 minutes to set up and work.", "ubat melalui tiub halus di bahagian bawah belakang. Perlu doktor bius - tidak semua hospital ada. Lebih kurang 30-40 minit untuk disediakan dan berkesan.")}</span><strong>{x("Most effective", "Paling berkesan")}</strong></li>
<li><span><strong>{x("Patient-controlled painkiller (PCA)", "Ubat tahan sakit kawalan sendiri (PCA)")}</strong> - {x("you press a button for a dose through a drip.", "anda tekan butang untuk mendapatkan dos melalui titisan.")}</span><strong>{x("Effective", "Berkesan")}</strong></li>
<li><span><strong>{x("Gas and air (Entonox)", "Gas (Entonox)")}</strong> - {x("half oxygen, half nitrous oxide, breathed in through a mouthpiece.", "separuh oksigen, separuh nitrus oksida, disedut melalui alat di mulut.")}</span><strong>{x("Fairly effective", "Agak berkesan")}</strong></li>
<li><span><strong>{x("Pethidine injection", "Suntikan pethidine")}</strong> - {x("generally avoided close to birth because it can affect the baby's breathing.", "biasanya dielakkan apabila hampir bersalin kerana boleh menjejaskan pernafasan bayi.")}</span><strong>{x("Fairly effective", "Agak berkesan")}</strong></li>
<li><span><strong>{x("TENS, acupuncture, aromatherapy, massage", "TENS, akupunktur, aromaterapi, urutan")}</strong></span><strong>{x("Little evidence", "Kurang bukti")}</strong></li></ul>
<section class="card"><h2>{x("Without medicine", "Tanpa ubat")}</h2><p>{x("Having someone with you, breathing exercises, a warm bath or shower, music and massage.", "Ditemani seseorang, senaman pernafasan, mandi air suam, muzik dan urutan.")}</p></section>
<section class="card"><h2>{x("Epidural side effects", "Kesan sampingan epidural")}</h2>
{ico_list([
    ("🟢", "<strong>" + x("Common", "Kerap") + "</strong>: " + x("itching, numb legs, feeling sick or vomiting", "gatal, kaki kebas, loya atau muntah")),
    ("🟡", "<strong>" + x("Rare", "Jarang") + "</strong>: " + x("a big drop in blood pressure, or the epidural not working well", "tekanan darah turun dengan ketara, atau epidural kurang berkesan")),
    ("🔴", "<strong>" + x("Very rare", "Sangat jarang") + "</strong>: " + x("fever, severe headache, nerve damage, infection or a blood clot in the back", "demam, sakit kepala teruk, kecederaan saraf, jangkitan atau darah beku di bahagian belakang")),
])}</section>''')}
{tabpanel("bi", "cs", f'''<section class="card"><p>{x("A caesarean can be planned - usually from 39 weeks - or done as an emergency if a vaginal birth is too risky. Common reasons:", "Pembedahan caesarean boleh dirancang - biasanya mulai 39 minggu - atau dibuat secara kecemasan jika bersalin biasa terlalu berisiko. Antara sebab biasa:")}</p><ul>
<li>{x("Your baby is bottom or feet first (breech)", "Bayi songsang (punggung atau kaki di bawah)")}</li>
<li>{x("A low-lying placenta (placenta praevia)", "Uri di bawah (placenta praevia)")}</li>
<li>{x("High blood pressure in pregnancy (pre-eclampsia)", "Darah tinggi semasa hamil (pre-eklampsia)")}</li>
<li>{x("Certain infections", "Jangkitan tertentu")}</li>
<li>{x("Your baby isn't getting enough oxygen", "Bayi tidak mendapat oksigen yang cukup")}</li>
<li>{x("Labour isn't progressing, or there's heavy bleeding", "Proses bersalin tidak maju, atau pendarahan banyak")}</li></ul>
<p>{x("If you're anxious about giving birth, talk to your doctor - they'll explain the benefits and risks of each option.", "Jika anda bimbang tentang bersalin, berbincang dengan doktor - mereka akan menerangkan kebaikan dan risiko setiap pilihan.")}</p>
<p class="tool-links"><a class="btn ghost" href="recovery.html#body">🌷 {x("Wound care after a caesarean", "Penjagaan luka caesarean")} →</a> <a class="btn ghost" href="delivery-cost.html">🏥 {x("Delivery cost", "Kos bersalin")} →</a></p></section>''')}
{tabpanel("bi", "myths", birth_myths(x))}
{ad("in_content", x)}
{src_line(x, [(x("KKM Perinatal Care Manual", "Manual Penjagaan Perinatal KKM"), t3.PCM), (x("HoSHAS Temerloh: pain relief in labour", "HoSHAS Temerloh: melegakan sakit bersalin"), t3.PAHANG_EPIDURAL),
              ("NHS: signs of labour", "https://www.nhs.uk/pregnancy/labour-and-birth/signs-of-labour/signs-that-labour-has-begun/"),
              (x("NHS: stages of labour", "NHS: peringkat bersalin"), t4.NHS_LABOUR_STAGES),
              ("NHS: caesarean", "https://www.nhs.uk/tests-and-treatments/caesarean-section/"),
              (x("NHS: pain relief in labour", "NHS: melegakan sakit bersalin"), t4.NHS_PAIN_RELIEF), (x("NHS: inducing labour", "NHS: induksi bersalin"), t4.NHS_INDUCE)])}
"""
    write_page(lang, "birth.html", x("Signs of labour, stages of birth & pain relief options", "Tanda bersalin, peringkat bersalin & pilihan melegakan sakit"),
               x("How to tell labour has started (show, waters, contractions), when to go to hospital, the 3 stages of labour, epidural and other pain relief in Malaysian hospitals, and why a caesarean may be needed.",
                 "Cara mengenal tanda bersalin (lendir, air ketuban, kontraksi), bila perlu ke hospital, 3 peringkat bersalin, epidural dan kaedah melegakan sakit lain di hospital Malaysia, serta sebab pembedahan caesarean."),
               body)


def p_forum(lang):
    x = tr(lang)
    topics = [("hamil", "🤰"), ("bersalin", "🏥"), ("pantang", "🍲"), ("bayi", "👶"), ("menyusu", "🤱"), ("lain", "💬")]
    names = JS_STR[lang]["fmTopics"]
    chips = (f'<button type="button" class="chip-btn" data-topic="" aria-pressed="true">{x("All", "Semua")}</button>'
             + "".join(f'<button type="button" class="chip-btn" data-topic="{k}" aria-pressed="false"><span aria-hidden="true">{i}</span> {esc(names[k])}</button>' for k, i in topics))
    opts = "".join(f'<option value="{k}">{esc(names[k])}</option>' for k, i in topics)
    body = f"""
{page_head(x, "💬", "t-forum", x("Community", "Komuniti"), x("Ask other mums", "Tanya ibu-ibu"),
           x("Ask a question, share what worked for you, and vote for the most helpful answers.", "Tanya soalan, kongsi pengalaman anda, dan undi jawapan yang paling membantu."))}
<aside class="box fm-notice"><ul>
<li>{x("Answers come from other mums, not doctors. For health worries, see your klinik.", "Jawapan daripada ibu-ibu lain, bukan doktor. Untuk masalah kesihatan, jumpa klinik.")} <strong>{x("Emergency: 999.", "Kecemasan: 999.")}</strong></li>
<li>{x("Everything you post is public. Don't share phone numbers, IC numbers, addresses or links.", "Semua yang anda hantar boleh dilihat umum. Jangan kongsi nombor telefon, nombor IC, alamat atau pautan.")}</li>
<li>{x("Be kind. Posts reported by several people are hidden automatically.", "Berbudi bahasa. Hantaran yang dilaporkan oleh beberapa orang akan disembunyikan secara automatik.")}</li></ul></aside>
<div id="fm-soon" class="box" hidden><p>{x("The forum is opening soon - please check back.", "Forum akan dibuka tidak lama lagi - sila datang semula.")}</p></div>
<div id="forum" hidden>
  <div id="fm-listwrap">
    <div class="fm-bar">
      <button type="button" class="btn" id="fm-ask-open">✍️ {x("Ask a question", "Tanya soalan")}</button>
      <label class="field fm-nick-f">{x("Your nickname", "Nama samaran")}<input id="fm-nick" maxlength="30" autocomplete="nickname" placeholder="{x("e.g. Mama Aina", "cth. Mama Aina")}"></label>
    </div>
    <form id="fm-ask" class="card fm-form" hidden>
      <label class="field">{x("Topic", "Topik")}<select name="topic">{opts}</select></label>
      <label class="field">{x("Your question", "Soalan anda")}<input name="title" minlength="8" maxlength="140" required placeholder="{x("e.g. When did your baby start sleeping longer at night?", "cth. Bila bayi anda mula tidur lebih lama pada waktu malam?")}"></label>
      <label class="field">{x("More details (optional)", "Butiran lanjut (pilihan)")}<textarea name="body" rows="4" maxlength="2000"></textarea></label>
      <p class="hint">{x("No phone numbers, IC numbers or links. Your post shows straight away.", "Tiada nombor telefon, nombor IC atau pautan. Hantaran anda dipaparkan serta-merta.")}</p>
      <button type="submit" class="btn">{x("Post question", "Hantar soalan")}</button>
      <p id="fm-ask-msg" aria-live="polite"></p>
    </form>
    <div class="nm-origin fm-chips" role="group" aria-label="{x("Topic", "Topik")}">{chips}</div>
    <div class="fm-tools">
      <input type="search" id="fm-q" placeholder="{x("Search questions", "Cari soalan")}" aria-label="{x("Search questions", "Cari soalan")}">
      <label class="sort-row"><span>⇅</span><select id="fm-sort" aria-label="{x("Sort by", "Susun ikut")}">
        <option value="new">{x("Newest", "Terbaru")}</option><option value="top">{x("Most helpful", "Paling membantu")}</option><option value="open">{x("No answers yet", "Belum berjawab")}</option></select></label>
    </div>
    <ul class="fm-list" id="fm-list"></ul>
  </div>
  <div id="fm-detail" hidden></div>
</div>
"""
    write_page(lang, "forum.html", x("Ask other mums - pregnancy, pantang & baby questions", "Tanya ibu-ibu - soalan kehamilan, pantang & bayi"),
               x("A free question-and-answer board for Malaysian mums: pregnancy, birth, pantang, breastfeeding and baby care. Vote for the most helpful answers.",
                 "Ruang soal jawab percuma untuk ibu-ibu di Malaysia: kehamilan, bersalin, pantang, penyusuan dan penjagaan bayi. Undi jawapan yang paling membantu."),
               body, {"forum": {"url": config.FORUM_SUPABASE_URL, "key": config.FORUM_SUPABASE_KEY}})


def p_privacy(lang):
    x = tr(lang)
    forum_privacy = (f'''<h2>{x("Ask other mums (forum)", "Tanya ibu-ibu (forum)")}</h2>
<p>{x("Questions and answers you post on the forum are public and stored by our database provider, Supabase. We keep the nickname you choose and a random code made by your browser (so votes and posting limits work) - never your name, email or location. To have a post removed, use Report or contact us.",
       "Soalan dan jawapan yang anda hantar di forum boleh dilihat umum dan disimpan oleh penyedia pangkalan data kami, Supabase. Kami menyimpan nama samaran pilihan anda dan kod rawak yang dijana oleh pelayar anda (supaya undian dan had hantaran berfungsi) - bukan nama, e-mel atau lokasi anda. Untuk membuang hantaran, guna butang Lapor atau hubungi kami.")}</p>'''
                     if config.FORUM_SUPABASE_URL and config.FORUM_SUPABASE_KEY else "")
    email = (f'<a href="mailto:{esc(config.CONTACT_EMAIL)}">{esc(config.CONTACT_EMAIL)}</a>'
             if config.CONTACT_EMAIL else x("the email on our About page", "e-mel di halaman Tentang kami"))
    body = f"""
{page_head(x, "🔒", "t-leave", x("Your data", "Data anda"), x("Privacy", "Privasi"))}
<p class="small muted">{x("Last updated", "Kemas kini terakhir")}: {TODAY.isoformat()}</p>
<h2>{x("What you type stays on your phone", "Apa yang anda taip kekal dalam telefon anda")}</h2>
<p>{x("There are no accounts. Your due date, checklists, quotes and area choices are saved only in your own browser (local storage) so the tools remember them. They are never sent to us. To delete them, clear this site's data in your browser settings.",
       "Tiada akaun. Tarikh jangkaan, senarai semak, sebut harga dan pilihan kawasan anda disimpan dalam pelayar anda sahaja (local storage) supaya alat boleh mengingatinya. Data ini tidak dihantar kepada kami. Untuk memadamnya, kosongkan data laman ini dalam tetapan pelayar.")}</p>
<h2>{x("Advertising", "Pengiklanan")}</h2>
<p>{x("This site may show ads from Google AdSense. Google and its partners use cookies to show ads based on your visits to this and other websites.",
       "Laman ini mungkin memaparkan iklan daripada Google AdSense. Google dan rakan kongsinya menggunakan kuki untuk memaparkan iklan berdasarkan lawatan anda ke laman ini dan laman lain.")}
<a href="https://policies.google.com/technologies/partner-sites" target="_blank" rel="noopener">{x("How Google uses this information", "Cara Google menggunakan maklumat ini")}</a>.
{x("You can turn off personalised ads in", "Anda boleh mematikan iklan yang diperibadikan di")} <a href="https://myadcenter.google.com" target="_blank" rel="noopener">My Ad Center</a>.</p>
<h2>{x("Shop links", "Pautan kedai")}</h2>
<p>{x("Some shop links are affiliate links. If you buy through them we may earn a small commission, at no extra cost to you. We never earn from infant formula.",
       "Sesetengah pautan kedai ialah pautan afiliasi. Jika anda membeli melaluinya, kami mungkin mendapat komisen kecil tanpa kos tambahan kepada anda. Kami tidak pernah mendapat komisen daripada susu formula bayi.")}</p>
<h2>{x("Feedback form", "Borang cadangan")}</h2>
<p>{x("Ideas you send through our feedback form are collected by Google Forms. Only leave your email if you want a reply, and please don't share medical details there.",
       "Cadangan yang dihantar melalui borang kami dikumpul oleh Google Forms. Tinggalkan e-mel hanya jika mahu balasan, dan jangan kongsi butiran perubatan di sana.")}</p>
{forum_privacy}
<h2>{x("Other sites", "Laman lain")}</h2>
<p>{x("This site's font loads from Google Fonts. Product pictures on the prices page load from Shopee's image servers. Real photos on the newborn care page load from Wikimedia Commons and from Open-i (US National Library of Medicine), only when you open them. If you save your klinik's name and number, they stay on this phone. 'Scan the klinik card' reads your photo on this phone - the photo is not uploaded or kept; the first time, the free reading tool (Tesseract.js, about 7 MB) downloads from jsDelivr. Links to Google Maps, Shopee and government sites follow those sites' own privacy policies.",
       "Fon laman ini dimuatkan dari Google Fonts. Gambar produk di halaman harga dimuatkan dari pelayan gambar Shopee. Gambar sebenar di halaman penjagaan bayi dimuatkan dari Wikimedia Commons dan Open-i (Perpustakaan Perubatan Kebangsaan Amerika Syarikat), hanya apabila anda membukanya. Jika anda menyimpan nama dan nombor klinik, ia kekal dalam telefon ini. 'Imbas kad klinik' membaca gambar anda dalam telefon ini - gambar tidak dimuat naik atau disimpan; kali pertama, alat pembaca percuma (Tesseract.js, lebih kurang 7 MB) dimuat turun dari jsDelivr. Pautan ke Google Maps, Shopee dan laman kerajaan tertakluk kepada dasar privasi laman tersebut.")}</p>
<h2>{x("Contact", "Hubungi")}</h2>
<p>{x("Questions about privacy? Write to", "Soalan tentang privasi? Tulis kepada")} {email}.</p>
"""
    write_page(lang, "privacy.html", x("Privacy policy", "Dasar privasi"),
               x("How this site handles your information: no accounts, your data stays on your phone.",
                 "Cara laman ini mengendalikan maklumat anda: tiada akaun, data kekal dalam telefon anda."),
               body)


def p_about(lang):
    x = tr(lang)
    email = (f'<p>{x("Contact us:", "Hubungi kami:")} <a href="mailto:{esc(config.CONTACT_EMAIL)}">{esc(config.CONTACT_EMAIL)}</a></p>'
             if config.CONTACT_EMAIL else "")
    body = f"""
{page_head(x, "🤰", "t-home", x("About", "Tentang kami"), esc(config.SITE_NAME))}
<p class="muted">{x("Free, simple tools for Malaysian families expecting a baby - in English and Bahasa Melayu.",
                   "Alat percuma dan mudah untuk keluarga Malaysia yang menantikan bayi - dalam Bahasa Melayu dan English.")}</p>
<p>{x("We bring together the things parents-to-be in Malaysia ask about most: how the baby is growing, pantang, confinement costs, maternity leave, baby milk prices and childcare.",
       "Kami menghimpunkan perkara yang paling kerap ditanya oleh bakal ibu bapa di Malaysia: perkembangan bayi, pantang, kos berpantang, cuti bersalin, harga susu bayi dan penjagaan anak.")}</p>
<h2>{x("Not medical advice", "Bukan nasihat perubatan")}</h2>
<p>{x("Everything here is general information. Every pregnancy is different - always follow your doctor, nurse or midwife, and go to a clinic or hospital if you are worried.",
       "Semua di sini ialah maklumat umum. Setiap kehamilan berbeza - sentiasa ikut nasihat doktor, jururawat atau bidan, dan pergi ke klinik atau hospital jika anda risau.")}</p>
<h2>{x("Where our information comes from", "Sumber maklumat kami")}</h2>
<ul>
<li>{x("Prices: PriceCatcher by KPDN, published on data.gov.my.", "Harga: PriceCatcher oleh KPDN, diterbitkan di data.gov.my.")}</li>
<li>{x("Leave rules: Employment Act 1955 (amended 2023).", "Peraturan cuti: Akta Kerja 1955 (dipinda 2023).")}</li>
<li>{x("Baby sizes are rough averages from common pregnancy references.", "Saiz bayi ialah anggaran purata daripada rujukan kehamilan biasa.")}</li>
<li>{x("Vaccination dates: KKM National Immunisation Programme.", "Tarikh vaksin: Program Imunisasi Kebangsaan KKM.")}</li>
<li>{x("Breast milk storage: KKM nutrition division (Bahagian Pemakanan) guide and poster.", "Simpan susu ibu: panduan dan poster Bahagian Pemakanan KKM.")}</li>
</ul>
{email}
"""
    write_page(lang, "about.html", x("About", "Tentang kami"),
               x("About this free pregnancy and pantang site for Malaysian families.", "Tentang laman kehamilan dan pantang percuma untuk keluarga Malaysia."),
               body)


# ---------------------------------------------------------------- build

def root_files():
    chooser = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(config.SITE_NAME)}</title>{ICON_LINKS}
<link rel="stylesheet" href="assets/style.css?v={VER}">
<script>var l;try{{l=localStorage.getItem('tm_lang')}}catch(e){{}}
if(l!=='en'&&l!=='ms'){{l=(navigator.language||'').toLowerCase().indexOf('ms')===0?'ms':'en'}}location.replace(l+'/index.html'+location.hash);</script>
</head><body><main class="wrap"><h1>{esc(config.SITE_NAME)}</h1>
<p><a class="btn" href="ms/index.html">Bahasa Melayu</a> <a class="btn ghost" href="en/index.html">English</a></p></main></body></html>
"""
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(chooser)
    # Pages check this on load and reload themselves if the browser showed an old saved copy.
    with open(os.path.join(OUT, "version.json"), "w", encoding="utf-8") as f:
        json.dump({"v": VER}, f)
    robots = "User-agent: *\nAllow: /\n"
    if config.BASE_URL:
        robots += f"Sitemap: {config.BASE_URL}/sitemap.xml\n"
        urls = []
        for lang, path in WRITTEN:
            u = f"{config.BASE_URL}/{lang}/{path}"
            u = u[:-len("index.html")] if u.endswith("index.html") else u
            urls.append(f"<url><loc>{esc(u)}</loc><lastmod>{TODAY.isoformat()}</lastmod></url>")
        with open(os.path.join(OUT, "sitemap.xml"), "w", encoding="utf-8", newline="\n") as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                    + "".join(urls) + "</urlset>\n")
    with open(os.path.join(OUT, "robots.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(robots)
    if config.BASE_URL:  # llms.txt (8 Dec 2026): the menu's pages, grouped as in the menu, English + Malay links
        def page_url(lg, pth):
            u = f"{config.BASE_URL}/{lg}/{pth}"
            return u[:-len("index.html")] if u.endswith("index.html") else u
        out = [f"# {config.SITE_NAME}", "",
               "> Free pregnancy, pantang (confinement) and parenting companion for mums in Malaysia, in English and "
               "Bahasa Melayu: week-by-week pregnancy, antenatal check-ups, pantang planner and confinement costs, "
               "breastfeeding, newborn care, vaccination dates, taska and tadika, everyday prices, car seats and IVF. "
               "Medical content follows Malaysia's Ministry of Health (KKM) and other official sources, with links on "
               "each page. General information, not medical advice; in an emergency call 999.", "",
               "Every page exists in English (/en/) and Malay (/ms/).", ""]
        section = "Main pages"
        rows = {}
        order = []
        for href, en, ms, _ico, _cls in NAV:
            if href.startswith("#"):
                section = en
                continue
            meta = PAGE_META.get(("en", href))
            if not meta:
                continue
            if section not in rows:
                rows[section] = []
                order.append(section)
            rows[section].append(f"- [{meta[0]}]({page_url('en', href)}): {meta[1]} "
                                 f"Malay: [{PAGE_META.get(('ms', href), (ms,))[0]}]({page_url('ms', href)})")
        for sec in order:
            out += [f"## {sec}", ""] + rows[sec] + [""]
        out += ["## Optional", "", f"- [Sitemap of all pages]({config.BASE_URL}/sitemap.xml)", ""]
        with open(os.path.join(OUT, "llms.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(out))
    if config.ADSENSE_CLIENT:
        pub = config.ADSENSE_CLIENT.replace("ca-", "")
        with open(os.path.join(OUT, "ads.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write(f"google.com, {pub}, DIRECT, f08c47fec0942fa0\n")


# about-the-site pages stay out of search: 'Tentang kami' lists every source, so it matched 'vaksin' and more (3 Dec 2026).
# The home page too (owner, same day): its cards only point to other pages, so it matched almost every word.
NO_SEARCH = {"index.html", "about.html", "privacy.html", "feedback.html", "forum.html"}


def search_index():
    """site/data/search-<lang>.json for the header search. One entry per page (text outside its tabs) plus one per tab
    (u = page#tab, t = tab label, pt = page heading), so long pages are fully searchable and a result can open its tab.
    Cross-links (.tool-links), source lines and photo credits are left out - they made other pages match."""
    import re
    strip = lambda h: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()

    def clean(h):
        h = re.sub(r"<(script|style|svg|select|template)\b.*?</\1>", " ", h, flags=re.S)
        h = re.sub(r'<p class="(?:tool-links|small muted src-line|small muted ph-note)">.*?</p>', " ", h, flags=re.S)
        return re.sub(r'<span class="ph-credit">.*?</span></figcaption>', " ", h, flags=re.S)

    def heads(h):
        return " · ".join(strip(x) for x in re.findall(r"<(?:h1|h2|h3|summary)[^>]*>(.*?)</(?:h1|h2|h3|summary)>", h, re.S))[:2000]

    tp = re.compile(r"<!--tp (\S+) (\S+)-->(.*?)<!--/tp \1 \2-->", re.S)
    for lang in LANGS:
        out = []
        for lg, path in WRITTEN:
            if lg != lang or path in NO_SEARCH:
                continue
            page = open(os.path.join(OUT, lang, *path.split("/")), encoding="utf-8").read()
            t = re.search(r"<title>(.*?)</title>", page, re.S)
            d = re.search(r'<meta name="description" content="([^"]*)"', page)
            main = page[page.find('<main id="main"'):page.find("</main>")]
            title = strip(t.group(1)).split(" | ")[0] if t else path
            h1 = re.search(r"<h1[^>]*>(.*?)</h1>", main, re.S)
            pt = strip(h1.group(1)) if h1 else title
            rest = clean(tp.sub(" ", main))
            out.append({"u": path, "t": title, "d": html.unescape(d.group(1)) if d else "", "h": heads(rest), "b": strip(rest)[:12000]})
            for g, k, inner in tp.findall(main):
                lab = re.search(r'id="tb-' + re.escape(g) + "-" + re.escape(k) + r'".*?<span class="dt-lbl"><span aria-hidden="true">.*?</span>(.*?)</span>'
                                r'(?:<span class="dt-big">(.*?)</span>)?', main, re.S)
                inner = clean(inner)
                out.append({"u": f"{path}#{k}", "t": strip(lab.group(1)) if lab else pt, "pt": pt,
                            "d": strip(lab.group(2) or "") if lab else "", "h": heads(inner), "b": strip(inner)[:12000]})
        with open(os.path.join(OUT, "data", f"search-{lang}.json"), "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, separators=(",", ":"))


def main():
    global AD_PREVIEW
    ap = argparse.ArgumentParser()
    ap.add_argument("--ad-preview", action="store_true")
    AD_PREVIEW = ap.parse_args().ad_preview

    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    shutil.copytree(os.path.join(HERE, "static"), os.path.join(OUT, "assets"))
    # Files that must sit at the site root, e.g. Google Search Console's verification file. Keep them.
    shutil.copytree(os.path.join(HERE, "root-files"), OUT, dirs_exist_ok=True)
    data_src = os.path.join(HERE, "site-data")
    if os.path.isdir(data_src):
        shutil.copytree(data_src, os.path.join(OUT, "data"))
    else:
        print("warning: site-data/ missing - run scripts/update_prices.py first; prices page will be empty")

    for lang in LANGS:
        p_home(lang)
        p_weeks_index(lang)
        for n in range(wk.FIRST, wk.LAST + 1):
            p_week(lang, n)
        p_pantang(lang)
        p_cost(lang)
        p_bag(lang)
        p_leave(lang)
        p_prices(lang)
        p_nursery(lang)
        p_privacy(lang)
        p_about(lang)
        if config.FEEDBACK_FORM_URL:
            p_feedback(lang)
        p_fertility(lang)
        p_names(lang)
        p_labour(lang)
        p_vaccines(lang)
        p_breastmilk(lang)
        p_newborn(lang)
        p_afterbirth(lang)
        p_antenatal(lang)
        p_buku_pink(lang)
        p_healthy(lang)
        p_budget(lang)
        p_feelings(lang)
        p_aqiqah(lang)
        p_jaundice_redirect(lang)
        p_growth(lang)
        p_speech(lang)
        p_solids(lang)
        p_babylog(lang)
        p_body(lang)
        p_recovery(lang)
        p_babyhealth(lang)
        p_klinik(lang)
        p_safety(lang)
        p_delivery(lang)
        p_planning(lang)
        p_ivf(lang)
        p_early(lang)
        p_aid(lang)
        p_newborn_care(lang)
        p_illnesses(lang)
        p_birth(lang)
        if config.FORUM_SUPABASE_URL and config.FORUM_SUPABASE_KEY:
            p_forum(lang)
    search_index()
    root_files()
    print(f"built {len(WRITTEN)} pages into {OUT}" + (" (ad preview)" if AD_PREVIEW else ""))


if __name__ == "__main__":
    main()
