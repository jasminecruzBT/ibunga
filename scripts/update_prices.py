"""Turn the government's PriceCatcher files into small JSON files for the prices page.

Usage:
    python scripts/update_prices.py <folder with the .parquet files>

The folder must contain lookup_item.parquet, lookup_premise.parquet and one or more
pricecatcher_YYYY-MM.parquet files, all from https://storage.data.gov.my/pricecatcher/
(open data from KPDN via data.gov.my).

Writes:
    site-data/prices-summary.json        typical prices per item for Malaysia / each state / each district
    site-data/shops/<state-slug>.json    every surveyed shop per item in each district, cheapest first
    site-data/districts.json             every state and district (used by the taska/tadika finder)
build.py copies site-data/ into the site.
"""
import glob
import json
import os
import re
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "site-data")

BABY_CATEGORIES = {"SUSU BAYI", "LAMPIN PAKAI BUANG", "MAKANAN BAYI"}
MUM_MILK = {336: "Anmum Materna", 843: "Anmum Lacta"}  # pregnancy / breastfeeding milk

# Everyday groceries from the same survey: code -> (group, English name, Malay name).
# Groups are by what the thing IS (rice, chicken, fish...). The page offers three lists:
# baby things, groceries & home, and pantang cooking (PANTANG below, drawn from these groups).
EXTRA_ITEMS = {
    # rice, oil & pantry
    1582: ("staples", "Rice, Cap Jasmine", "Beras Cap Jasmine"),
    1581: ("staples", "Rice, Cap Rambutan", "Beras Cap Rambutan"),
    918: ("staples", "Cooking oil (packet)", "Minyak masak (paket)"),
    263: ("staples", "Cooking oil, Buruh (bottle)", "Minyak masak Buruh (botol)"),
    1937: ("staples", "Cooking oil, Saji (bottle)", "Minyak masak Saji (botol)"),
    1589: ("staples", "White sugar (coarse)", "Gula putih (kasar)"),
    1593: ("staples", "Wheat flour (any brand)", "Tepung gandum (pelbagai jenama)"),
    1605: ("staples", "Fine salt", "Garam halus"),
    1135: ("staples", "Adabi sweet soy sauce", "Kicap manis Adabi"),
    1136: ("staples", "Adabi salty soy sauce", "Kicap masin Adabi"),
    1138: ("staples", "Maggi oyster sauce", "Sos tiram Maggi"),
    1070: ("staples", "Maggi chilli sauce", "Sos cili Maggi"),
    217: ("staples", "Maggi tomato sauce", "Sos tomato Maggi"),
    191: ("staples", "Sardines, Cap Ayam (tomato sauce)", "Sardin Cap Ayam (sos tomato)"),
    1611: ("staples", "Kara coconut milk", "Santan Kara"),
    1584: ("staples", "Rice vermicelli (local, any brand)", "Bihun kering tempatan"),
    1976: ("staples", "Maggi curry instant noodles", "Mi segera Maggi kari"),
    # chicken, meat, eggs & tofu
    1: ("meat", "Chicken, cleaned (standard)", "Ayam bersih (standard)"),
    2: ("meat", "Chicken, cleaned (super)", "Ayam bersih (super)"),
    1550: ("meat", "Chicken drumsticks", "Paha ayam (drumstick)"),
    1551: ("meat", "Chicken breast", "Dada ayam"),
    1370: ("meat", "Beef, imported (topside)", "Daging lembu import (topside)"),
    1431: ("meat", "Beef, local (thigh cuts)", "Daging lembu tempatan (paha)"),
    1914: ("meat", "Buffalo meat, imported from India (block)", "Daging kerbau import India (blok)"),
    1369: ("meat", "Goat meat, local (with bone)", "Daging kambing tempatan (bertulang)"),
    118: ("meat", "Eggs, grade A (10)", "Telur ayam gred A (10 biji)"),
    1109: ("meat", "Eggs, grade A (30)", "Telur ayam gred A (30 biji)"),
    1110: ("meat", "Eggs, grade B (30)", "Telur ayam gred B (30 biji)"),
    1111: ("meat", "Eggs, grade C (30)", "Telur ayam gred C (30 biji)"),
    1930: ("meat", "Kampung eggs (10)", "Telur ayam kampung (10 biji)"),
    1945: ("meat", "Tofu (firm)", "Tauhu (keras)"),
    1946: ("meat", "Tempeh", "Tempe"),
    # fish & seafood
    1476: ("fish", "Kembung (Indian mackerel)", "Ikan kembung"),
    71: ("fish", "Selayang (sardines)", "Ikan selayang"),
    70: ("fish", "Selar (scad)", "Ikan selar"),
    83: ("fish", "Tongkol (tuna)", "Ikan tongkol"),
    79: ("fish", "Tenggiri (Spanish mackerel)", "Ikan tenggiri papan"),
    1437: ("fish", "Siakap (sea bass)", "Ikan siakap"),
    1475: ("fish", "Bawal putih (silver pomfret)", "Ikan bawal putih"),
    87: ("fish", "Haruan (snakehead fish)", "Ikan haruan"),
    89: ("fish", "Black tilapia", "Ikan tilapia hitam"),
    88: ("fish", "Keli (catfish)", "Ikan keli"),
    1555: ("fish", "Prawns, farmed white (medium)", "Udang putih ternak (sederhana)"),
    845: ("fish", "Squid", "Sotong"),
    148: ("fish", "Anchovies (ikan bilis), grade B", "Ikan bilis gred B"),
    # vegetables & fruit
    1556: ("veg", "Spinach (bayam hijau)", "Bayam hijau"),
    109: ("veg", "Carrots", "Lobak merah"),
    1558: ("veg", "Mustard greens (sawi)", "Sawi hijau"),
    1559: ("veg", "Water spinach (kangkung)", "Kangkung"),
    105: ("veg", "Round cabbage (local)", "Kubis bulat tempatan"),
    1479: ("veg", "Broccoli", "Brokoli"),
    98: ("veg", "Long beans", "Kacang panjang"),
    113: ("veg", "Cucumber", "Timun"),
    114: ("veg", "Tomatoes", "Tomato"),
    861: ("veg", "Potatoes (Holland)", "Ubi kentang Holland"),
    112: ("veg", "Long brinjal", "Terung panjang"),
    1561: ("veg", "Bean sprouts", "Tauge"),
    18: ("veg", "Bananas (pisang berangan)", "Pisang berangan"),
    16: ("veg", "Papaya", "Betik"),
    39: ("veg", "Guava (seedless)", "Jambu batu tanpa biji"),
    1486: ("veg", "Red apple (each)", "Epal merah (sebiji)"),
    1487: ("veg", "Valencia orange (each)", "Oren Valencia (sebiji)"),
    21: ("veg", "Watermelon (seedless)", "Tembikai tanpa biji"),
    # onions, ginger & spices
    129: ("spice", "Big onions (yellow)", "Bawang besar kuning"),
    1442: ("spice", "Shallots (India)", "Bawang kecil merah (India)"),
    1564: ("spice", "Garlic (imported)", "Bawang putih (import)"),
    95: ("spice", "Ginger, old (halia tua)", "Halia basah (tua)"),
    108: ("spice", "Fresh turmeric (kunyit)", "Kunyit hidup"),
    1819: ("spice", "Galangal (lengkuas)", "Lengkuas"),
    93: ("spice", "Red chillies", "Cili merah"),
    716: ("spice", "Bird's eye chillies (cili padi)", "Cili padi hijau"),
    1899: ("spice", "Dried chillies", "Cili kering"),
    871: ("spice", "Black pepper", "Lada hitam"),
    873: ("spice", "White pepper", "Lada putih"),
    # milk, bread & drinks
    272: ("breakfast", "Gardenia white bread", "Roti Gardenia Original Classic"),
    1949: ("breakfast", "Wholemeal bread (any brand)", "Roti gandum penuh (pelbagai jenama)"),
    224: ("breakfast", "Dutch Lady fresh milk", "Susu segar Dutch Lady"),
    1959: ("breakfast", "Farm Fresh fresh milk", "Susu segar Farm Fresh"),
    1960: ("breakfast", "Farm Fresh date milk (susu kurma)", "Susu kurma Farm Fresh"),
    2114: ("breakfast", "Milo (packet)", "Milo (paket)"),
    180: ("breakfast", "Boh tea bags", "Teh Boh (uncang)"),
    929: ("breakfast", "Nescafe Classic", "Nescafe Classic"),
    1964: ("breakfast", "Quaker instant oats", "Oat segera Quaker"),
    1962: ("breakfast", "Nestum", "Nestum"),
    1618: ("breakfast", "F&N sweetened condensed milk", "Susu pekat manis F&N"),
    202: ("breakfast", "Yeo's kaya", "Seri kaya Yeo's"),
    205: ("breakfast", "Daisy margarine", "Marjerin Daisy"),
    # laundry & home
    2109: ("household", "Breeze washing powder", "Sabun serbuk Breeze"),
    2110: ("household", "Top detergent", "Sabun detergen Top"),
    2111: ("household", "Daia washing powder", "Sabun serbuk Daia"),
    1994: ("household", "Dynamo Power Gel", "Dynamo Power Gel"),
    1996: ("household", "Softlan fabric softener", "Pelembut pakaian Softlan"),
    1876: ("household", "Downy fabric softener", "Pelembut pakaian Downy"),
    2112: ("household", "Sunlight dishwashing liquid", "Sabun pencuci pinggan Sunlight"),
    1538: ("household", "Axion dishwashing paste", "Sabun pencuci Axion (pes)"),
    1998: ("household", "Dettol multi-purpose cleaner", "Pencuci pelbagai guna Dettol"),
    2000: ("household", "Ajax Fabuloso floor cleaner", "Pencuci lantai Ajax Fabuloso"),
    2002: ("household", "Clorox bleach", "Peluntur Clorox"),
    1677: ("household", "Kleenex facial tissue (3 x 50)", "Tisu muka Kleenex (3 x 50)"),
    # bath & personal care
    2102: ("personal", "Lifebuoy body wash", "Sabun mandi Lifebuoy"),
    2103: ("personal", "Dettol body wash", "Sabun mandi Dettol"),
    1669: ("personal", "Kotex Overnight pads (wing, 8)", "Tuala wanita Kotex Overnight (bersayap, 8)"),
    1670: ("personal", "Kotex Maxi pads (wing, 10)", "Tuala wanita Kotex Maxi (bersayap, 10)"),
    1985: ("personal", "Kotex Maxi pads (no wing, 10)", "Tuala wanita Kotex Maxi (tanpa sayap, 10)"),
    1986: ("personal", "Libresse Maxi pads (no wing, 10)", "Tuala wanita Libresse Maxi (tanpa sayap, 10)"),
    292: ("personal", "Colgate toothpaste", "Ubat gigi Colgate"),
    293: ("personal", "Darlie toothpaste", "Ubat gigi Darlie"),
    2106: ("personal", "Rejoice shampoo", "Syampu Rejoice"),
    2108: ("personal", "Sunsilk shampoo", "Syampu Sunsilk"),
}
GROCERY_GROUPS = {g for g, _, _ in EXTRA_ITEMS.values()}

# Common pantang cooking: ginger, turmeric, pepper, chicken, eggs, fish, a few vegetables, rice.
PANTANG = {95, 108, 1564, 871, 873, 1, 1109, 1930, 87, 1476, 1437, 79, 1475, 1556, 109, 918, 1582, 1589}

# Clean display names (product names stay as sold in Malaysia).
NAMES = {
    299: "Lactogen 1", 300: "Lactogen 2", 303: "Enfagrow A+ Mind Pro 3 (vanilla)",
    1512: "Mamex 1", 1513: "Sustagen Kid 3+ (vanilla)", 1514: "Sustagen Junior 1+ (vanilla)",
    1623: "S-26 SMA 1", 1624: "S-26 Gold SMA 1", 1874: "Dutch Lady 123 (plain)",
    1904: "Dumex Dugro 3 (1-3 yrs)", 1956: "NAN PRO 1", 1957: "NAN PRO 2",
    1958: "NANKID OPTIPRO 3", 1961: "Anmum Essential 4 (tin)", 1963: "Anmum Essential 4 (box)",
    1965: "PediaSure (vanilla)", 2001: "Dumex Dupro 2", 2009: "Dutch Lady 123",
    2010: "Dutch Lady 456", 2014: "Enfagrow A+ Mind Pro 3", 2027: "NAN 1", 2030: "NAN 2",
    2031: "S-26 1", 2062: "S-26 SMA 1", 2097: "Sustagen All-in-One",
    2104: "Fernleaf 1-3 yrs", 2105: "Fernleaf 4-6 yrs",
    1522: "Drypers Wee Wee Dry", 1967: "PetPet Gold+", 1968: "Drypers Wee Wee Dry",
    1969: "Huggies Dry Diapers", 1970: "Diapex Easy", 1971: "Fitti", 1972: "MamyPoko Extra Dry",
    1973: "PetPet Day Night Pants", 1974: "Drypers Drypantz", 1975: "Huggies Dry Pants",
    2015: "PetPet Pants Gold+", 2032: "PetPet Gold+", 2042: "PetPet Pants Gold+",
    2098: "Drypers Wee Wee Dry", 2099: "Huggies Dry (tape)", 2100: "Drypers Drypantz",
    2101: "Huggies Dry Pants",
    1145: "Nestle Cerelac Rice (tin)", 1515: "Heinz Farley's Rusks", 1517: "Heinz Apple Puree",
    1628: "Nestle Cerelac Wheat & Honey", 1629: "Nestle Cerelac Brown Rice & Milk",
    1966: "Milna Rusks",
    **MUM_MILK,
}

MIN_SHOPS_NATIONAL = 3  # skip items fewer shops reported this month; the page marks thin ones 'few shops'
MIN_SHOPS_GROCERY = 20  # groceries are sold everywhere: list only the ones many shops reported


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")


def grams(unit):
    u = str(unit).lower().replace(" ", "")
    m = re.match(r"^([\d.]+)(kg|g)$", u)
    if not m:
        return None
    v = float(m.group(1))
    return round(v * 1000) if m.group(2) == "kg" else round(v)


def pieces_m(unit):
    """Pieces in the size-M pack, e.g. 'S80, M60, L58' -> 60, 'M74' -> 74."""
    m = re.search(r"\bM(\d+)", str(unit).upper())
    return int(m.group(1)) if m else None


def group_of(row):
    code, item, cat = row["item_code"], str(row["item"]).upper(), row["item_category"]
    if code in EXTRA_ITEMS:
        return EXTRA_ITEMS[code][0]
    if code in MUM_MILK:
        return "mum"
    if cat == "LAMPIN PAKAI BUANG":
        return "diaper"
    if cat == "MAKANAN BAYI":
        return "food"
    if "LANGKAH 1" in item or "RUMUSAN BAYI" in item:
        return "infant"
    if "LANGKAH 2" in item or "SUSULAN" in item:
        return "followon"
    return "growing"


def main(raw):
    items = pd.read_parquet(os.path.join(raw, "lookup_item.parquet"))
    prem = pd.read_parquet(os.path.join(raw, "lookup_premise.parquet"))
    files = sorted(glob.glob(os.path.join(raw, "pricecatcher_*.parquet")))
    if not files:
        sys.exit("no pricecatcher_*.parquet files in " + raw)
    prices = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    prices["date"] = pd.to_datetime(prices["date"])

    # Last 30 days of data only.
    end = prices["date"].max()
    prices = prices[prices["date"] >= end - pd.Timedelta(days=29)]
    start = prices["date"].min()

    want = items[items["item_category"].isin(BABY_CATEGORIES) | items["item_code"].isin(MUM_MILK)
                 | items["item_code"].isin(EXTRA_ITEMS)].copy()
    want["group"] = want.apply(group_of, axis=1)
    p = prices[prices["item_code"].isin(want["item_code"])]

    # Latest price per shop per item.
    p = p.sort_values("date").groupby(["premise_code", "item_code"], as_index=False).last()

    # Drop obvious typing errors: below half or above double the national median.
    med = p.groupby("item_code")["price"].transform("median")
    p = p[(p["price"] >= med * 0.5) & (p["price"] <= med * 2)]

    p = p.merge(prem, on="premise_code", how="left")
    p = p[p["state"].notna() & p["district"].notna()]

    counts = p.groupby("item_code")["premise_code"].nunique()
    keep = {c for c, n in counts.items() if n >= (MIN_SHOPS_GROCERY if c in EXTRA_ITEMS else MIN_SHOPS_NATIONAL)}
    for c in sorted(EXTRA_ITEMS):
        if c not in keep:
            print(f"left out (only {int(counts.get(c, 0))} shops): {c} {EXTRA_ITEMS[c][1]}")
    p = p[p["item_code"].isin(keep)]
    want = want[want["item_code"].isin(keep)]

    def stats(df):
        out = {}
        for code, g in df.groupby("item_code"):
            out[str(code)] = [round(float(g["price"].median()), 2),
                              round(float(g["price"].quantile(0.1)), 2),
                              int(g["premise_code"].nunique())]
        return out

    areas = {"MY": stats(p)}
    for st, g in p.groupby("state"):
        areas["S|" + st] = stats(g)
    for (st, di), g in p.groupby(["state", "district"]):
        areas["D|" + st + "|" + di] = stats(g)

    meta = {}
    for _, r in want.iterrows():
        code = int(r["item_code"])
        extra = EXTRA_ITEMS.get(code)
        meta[str(code)] = {
            "n": extra[1] if extra else NAMES.get(code, str(r["item"]).title()),
            "u": str(r["unit"]),
            "g": r["group"],
            "gr": grams(r["unit"]) if r["group"] != "diaper" and r["group"] not in GROCERY_GROUPS else None,
            "pc": pieces_m(r["unit"]) if r["group"] == "diaper" else None,
            "t": ("pants" if re.search(r"PANT", str(r["item"]).upper()) else "tape") if r["group"] == "diaper" else None,
        }
        if extra:
            meta[str(code)]["nm"] = extra[2]
        if code in PANTANG:
            meta[str(code)]["p"] = 1

    os.makedirs(os.path.join(OUT, "shops"), exist_ok=True)
    summary = {
        "from": start.strftime("%Y-%m-%d"),
        "to": end.strftime("%Y-%m-%d"),
        "shops": int(p["premise_code"].nunique()),
        "items": meta,
        "areas": areas,
    }
    with open(os.path.join(OUT, "prices-summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, separators=(",", ":"))

    # Every shop per item per district (cheapest first), one file per state.
    for f in glob.glob(os.path.join(OUT, "shops", "*.json")):
        os.remove(f)
    for st, g in p.groupby("state"):
        shops, dist = {}, {}
        for (di, code), h in g.groupby(["district", "item_code"]):
            top = h.sort_values(["price", "date"], ascending=[True, False])
            rows = []
            for _, r in top.iterrows():
                pc = str(int(r["premise_code"]))
                shops[pc] = [str(r["premise"]).strip(), str(r["premise_type"]).strip(), str(r["address"]).strip()]
                rows.append([pc, round(float(r["price"]), 2), r["date"].strftime("%Y-%m-%d")])
            dist.setdefault(di, {})[str(int(code))] = rows
        with open(os.path.join(OUT, "shops", slug(st) + ".json"), "w", encoding="utf-8") as f:
            json.dump({"p": shops, "d": dist}, f, ensure_ascii=False, separators=(",", ":"))

    allp = prem[prem["state"].notna() & prem["district"].notna()]
    districts = {st: sorted(g["district"].unique().tolist()) for st, g in allp.groupby("state")}
    with open(os.path.join(OUT, "districts.json"), "w", encoding="utf-8") as f:
        json.dump(districts, f, ensure_ascii=False, separators=(",", ":"))

    print(f"{len(meta)} items, {summary['shops']} shops, {summary['from']} to {summary['to']}, "
          f"{len(areas)} areas, {len(districts)} states")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
