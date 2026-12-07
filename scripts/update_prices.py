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
    # --- second batch (7 Dec 2026): more groceries; most brand/size variants start unticked (OPTIONAL)
    917: ("staples", "Wheat flour, Cap Sauh", "Tepung gandum Cap Sauh"),
    1591: ("staples", "Rice flour (any brand)", "Tepung beras (pelbagai jenama)"),
    1483: ("staples", "Yellow noodles, fresh", "Mi kuning basah"),
    1484: ("staples", "Kuey teow, fresh", "Kuetiau basah"),
    1978: ("staples", "Mi Sedap fried noodles", "Mi Sedap mi goreng"),
    152: ("staples", "Mung beans (kacang hijau)", "Kacang hijau"),
    1419: ("staples", "Dhal lentils", "Kacang dal"),
    904: ("staples", "Rice, Super Cap Rambutan (imported)", "Beras Super Cap Rambutan (import)"),
    992: ("staples", "Rice, Cap Jati", "Beras Cap Jati"),
    1445: ("staples", "Rice, Cap Faiza Emas", "Beras Cap Faiza Emas"),
    2004: ("staples", "Rice, Cap Family (imported)", "Beras Cap Family (import)"),
    1474: ("staples", "Basmati rice, Faiza", "Beras basmathi Faiza"),
    1491: ("staples", "Glutinous rice (Thai)", "Beras pulut Thailand"),
    1094: ("staples", "Cooking oil, Buruh (1 kg bottle)", "Minyak masak Buruh (botol 1 kg)"),
    1100: ("staples", "Cooking oil, Seri Murni (1 kg bottle)", "Minyak masak Seri Murni (botol 1 kg)"),
    266: ("staples", "Cooking oil, Seri Murni (5 kg)", "Minyak masak Seri Murni (5 kg)"),
    1095: ("staples", "Cooking oil, Vesawit (5 kg)", "Minyak masak Vesawit (5 kg)"),
    1939: ("staples", "Cooking oil, Saji (5 kg)", "Minyak masak Saji (5 kg)"),
    246: ("staples", "Corn oil, Mazola", "Minyak jagung Mazola"),
    1590: ("staples", "White sugar (fine)", "Gula putih (halus)"),
    1588: ("staples", "Brown sugar", "Gula merah"),
    1587: ("staples", "Castor sugar", "Gula halus (castor)"),
    1827: ("staples", "Wheat flour, Cap Muhibah", "Tepung gandum Cap Muhibah"),
    1870: ("staples", "Wheat flour, Cap Faiza", "Tepung gandum Cap Faiza"),
    2036: ("staples", "Wheat flour, Cap Kuda Hijau", "Tepung gandum Cap Kuda Hijau"),
    1498: ("staples", "Corn flour", "Tepung jagung"),
    1594: ("staples", "Glutinous rice flour", "Tepung pulut"),
    1849: ("staples", "Self-raising flour, Blue Key", "Tepung naik sendiri Blue Key"),
    1828: ("staples", "Cap Ayam thick sweet soy sauce", "Kicap soya pekat manis Cap Ayam"),
    212: ("staples", "Tamin dark soy sauce", "Kicap Tamin (dark soy)"),
    214: ("staples", "Kipas Udang sweet soy sauce", "Kicap lemak manis Kipas Udang"),
    1115: ("staples", "Kipas Udang salty soy sauce", "Kicap lemak masin Kipas Udang"),
    1114: ("staples", "Kimball oyster sauce", "Sos tiram Kimball"),
    218: ("staples", "Life chilli sauce", "Sos cili Life"),
    1139: ("staples", "Life tomato sauce", "Sos tomato Life"),
    190: ("staples", "Sardines, Cap Ayam (small tin)", "Sardin Cap Ayam (tin kecil)"),
    195: ("staples", "Mackerel, Cap Ayam (tomato sauce)", "Makarel Cap Ayam (sos tomato)"),
    1142: ("staples", "Sardines, Adabi (chilli tomato sauce)", "Sardin Adabi (sos tomato cili)"),
    1882: ("staples", "Tuna mayonnaise, Cap Ayam", "Tuna mayonis Cap Ayam"),
    1151: ("staples", "Ayam Brand coconut milk (1 litre)", "Santan Ayam Brand (1 liter)"),
    1977: ("staples", "Cintan chicken instant noodles", "Mi segera Cintan perisa ayam"),
    1585: ("staples", "Rice vermicelli (imported)", "Bihun kering import"),
    368: ("staples", "Peanuts", "Kacang tanah"),
    1943: ("staples", "Red beans", "Kacang merah"),
    1944: ("staples", "Soya beans", "Kacang soya"),
    1616: ("staples", "Mauripan instant yeast", "Yis segera Mauripan"),
    1947: ("staples", "Royal baking powder", "Serbuk penaik Royal"),
    1804: ("meat", "Chicken wings", "Kepak ayam"),
    1552: ("meat", "Chicken thighs", "Peha ayam (thigh)"),
    1553: ("meat", "Chicken whole legs", "Kaki ayam penuh (whole leg)"),
    1913: ("meat", "Beef, imported (block)", "Daging lembu import (blok)"),
    1371: ("meat", "Beef, imported (blade)", "Daging lembu import (blade)"),
    1432: ("meat", "Beef, local (other lean cuts)", "Daging lembu tempatan (daging pejal)"),
    1374: ("meat", "Buffalo meat, local", "Daging kerbau tempatan"),
    119: ("meat", "Eggs, grade B (10)", "Telur ayam gred B (10 biji)"),
    120: ("meat", "Eggs, grade C (10)", "Telur ayam gred C (10 biji)"),
    125: ("meat", "Duck eggs (10)", "Telur itik (10 biji)"),
    124: ("meat", "Quail eggs (15)", "Telur puyuh (15 biji)"),
    1821: ("meat", "Salted eggs (4)", "Telur masin (4 biji)"),
    2045: ("fish", "Selayang (sardines, bigger)", "Ikan selayang (besar)"),
    2047: ("fish", "Tongkol (tuna)", "Ikan tongkol"),
    82: ("fish", "Tenggiri batang (Spanish mackerel)", "Ikan tenggiri batang"),
    1921: ("fish", "Red tilapia", "Ikan tilapia merah"),
    47: ("fish", "Cencaru (hardtail scad)", "Ikan cencaru"),
    69: ("fish", "Selar kuning (yellowstripe scad)", "Ikan selar kuning"),
    1920: ("fish", "Cockles (kerang)", "Kerang"),
    1438: ("fish", "Tenggiri batang, sliced", "Ikan tenggiri batang (kepingan)"),
    43: ("fish", "Bawal hitam (black pomfret)", "Ikan bawal hitam"),
    49: ("fish", "Gelama (croaker)", "Ikan gelama"),
    55: ("fish", "Kembung kecil (small mackerel)", "Ikan kembung kecil"),
    65: ("fish", "Kerapu (grouper)", "Ikan kerapu"),
    66: ("fish", "Parang (wolf herring)", "Ikan parang"),
    73: ("fish", "Senangin (threadfin)", "Ikan senangin"),
    78: ("fish", "Tamban (sardinella)", "Ikan tamban"),
    1436: ("fish", "Kerisi (threadfin bream)", "Ikan kerisi"),
    1554: ("fish", "Ikan merah (red snapper), sliced", "Ikan merah (kepingan)"),
    849: ("fish", "Prawns, small white", "Udang putih kecil"),
    850: ("fish", "Tiger prawns", "Udang harimau"),
    847: ("fish", "Flower crab", "Ketam renjong"),
    1562: ("fish", "Dried shrimp", "Udang kering"),
    1563: ("fish", "Dried squid", "Sotong kering"),
    96: ("veg", "Okra (bendi)", "Kacang bendi"),
    97: ("veg", "French beans", "Kacang buncis"),
    1481: ("veg", "Cauliflower", "Kubis bunga"),
    1482: ("veg", "Chinese cabbage (local)", "Kubis panjang tempatan"),
    1560: ("veg", "Kailan", "Kailan"),
    2086: ("veg", "Pak choy (sawi pendek)", "Sawi pendek (siew pak choy)"),
    1922: ("veg", "Celery", "Saderi"),
    1923: ("veg", "Round brinjal", "Terung bulat"),
    2087: ("veg", "White radish (lobak putih)", "Lobak putih"),
    1131: ("veg", "Potatoes (China)", "Ubi kentang China"),
    101: ("veg", "Coconut (whole)", "Kelapa biji"),
    102: ("veg", "Grated coconut", "Kelapa parut"),
    103: ("veg", "Fresh coconut milk", "Santan kelapa segar"),
    19: ("veg", "Bananas (pisang emas)", "Pisang emas"),
    22: ("veg", "Red dragon fruit", "Buah naga merah"),
    25: ("veg", "Pineapple (each)", "Nenas (sebiji)"),
    1132: ("veg", "Lime (limau nipis)", "Limau nipis"),
    1928: ("veg", "Calamansi (limau kasturi)", "Limau kasturi"),
    104: ("veg", "Round cabbage (China)", "Kubis bulat import (China)"),
    1396: ("veg", "Round cabbage (Indonesia)", "Kubis bulat import (Indonesia)"),
    1412: ("veg", "Chinese cabbage (China)", "Kubis panjang China"),
    1557: ("veg", "Red spinach", "Bayam merah"),
    1818: ("veg", "Four-angled beans (kacang botol)", "Kacang botol"),
    1128: ("veg", "Green capsicum", "Lada benggala hijau"),
    1129: ("veg", "Red capsicum", "Lada benggala merah"),
    1130: ("veg", "Yellow capsicum", "Lada benggala kuning"),
    1399: ("veg", "Leek (local)", "Bawang perai tempatan"),
    160: ("veg", "Potatoes (Russet)", "Ubi kentang Russet"),
    2107: ("veg", "Potatoes (Pakistan)", "Ubi kentang Pakistan"),
    1929: ("veg", "Fresh coconut milk (thick)", "Santan kelapa segar (pekat)"),
    20: ("veg", "Watermelon (with seeds)", "Tembikai merah berbiji"),
    24: ("veg", "Honeydew melon", "Tembikai susu"),
    26: ("veg", "Green grapes", "Anggur hijau"),
    27: ("veg", "Red grapes", "Anggur merah"),
    31: ("veg", "Pear (each)", "Lai kuning (sebiji)"),
    38: ("veg", "Guava (with seeds)", "Jambu batu berbiji"),
    1485: ("veg", "Green apple (each)", "Epal hijau (sebiji)"),
    1440: ("spice", "Big onions (India)", "Bawang besar India"),
    132: ("spice", "Shallots (Thailand)", "Bawang kecil merah (Thailand)"),
    92: ("spice", "Green chillies", "Cili hijau"),
    1925: ("spice", "Bird's eye chillies, red (cili padi)", "Cili padi merah"),
    154: ("spice", "Turmeric powder (loose)", "Serbuk kunyit (tidak berbungkus)"),
    155: ("spice", "Chilli powder (loose)", "Serbuk cili (tidak berbungkus)"),
    870: ("spice", "Coriander seeds", "Biji ketumbar"),
    863: ("spice", "Fennel seeds (jintan manis)", "Jintan manis"),
    343: ("spice", "Cinnamon", "Kulit kayu manis"),
    864: ("spice", "Cloves", "Bunga cengkih"),
    865: ("spice", "Star anise", "Bunga lawang"),
    866: ("spice", "Cardamom", "Buah pelaga"),
    1489: ("spice", "Tamarind (asam jawa)", "Asam jawa (berbiji)"),
    1441: ("spice", "Big onions (China)", "Bawang besar China"),
    1931: ("spice", "Big onions (Pakistan)", "Bawang besar Pakistan"),
    131: ("spice", "Rose shallots (India)", "Bawang kecil merah rose (India)"),
    1443: ("spice", "Shallots (China)", "Bawang kecil merah (China)"),
    1444: ("spice", "Shallots (Myanmar)", "Bawang kecil merah (Myanmar)"),
    94: ("spice", "Red chillies (minyak)", "Cili merah minyak"),
    1926: ("spice", "Green cili akar", "Cili akar hijau"),
    1927: ("spice", "Red cili akar", "Cili akar merah"),
    1900: ("spice", "Dried chillies (flat)", "Cili kering leper"),
    867: ("spice", "Candlenuts (buah keras)", "Buah keras"),
    868: ("spice", "Nutmeg", "Buah pala"),
    869: ("spice", "Mustard seeds", "Biji sawi"),
    896: ("spice", "Fenugreek (halba)", "Halba"),
    346: ("spice", "Kurma spice mix (loose)", "Rempah kurma (tidak berbungkus)"),
    347: ("spice", "Soup spice mix (loose)", "Rempah sup (tidak berbungkus)"),
    1566: ("spice", "Fish curry powder (loose)", "Serbuk kari ikan (tidak berbungkus)"),
    1567: ("spice", "Meat curry powder (loose)", "Serbuk kari daging (tidak berbungkus)"),
    364: ("spice", "Babas chilli powder", "Serbuk cili Babas"),
    367: ("spice", "Babas turmeric powder", "Serbuk kunyit Babas"),
    350: ("spice", "Babas fish curry powder", "Serbuk kari ikan Babas"),
    1572: ("spice", "Babas meat curry powder", "Serbuk kari daging Babas"),
    1568: ("spice", "Adabi fish curry powder", "Serbuk kari ikan Adabi"),
    1570: ("spice", "Adabi chicken & meat curry powder", "Serbuk kari ayam & daging Adabi"),
    1573: ("spice", "Adabi kurma powder", "Serbuk kurma Adabi"),
    1577: ("spice", "Adabi soup spice", "Serbuk perencah sup Adabi"),
    1153: ("spice", "Adabi tom yam paste", "Perencah tom yam Adabi"),
    1604: ("spice", "Tamarind, seedless (Adabi)", "Asam jawa tidak berbiji Adabi"),
    1494: ("breakfast", "Gardenia wholemeal bread (Breakthru)", "Roti gandum penuh Gardenia Breakthru"),
    1586: ("breakfast", "Massimo wheat germ bread", "Roti Massimo dengan germa gandum"),
    1636: ("breakfast", "Milo (small packet)", "Milo (paket kecil)"),
    1637: ("breakfast", "Milo (1 kg packet)", "Milo (paket 1 kg)"),
    1638: ("breakfast", "Milo 3 in 1", "Milo 3 dalam 1"),
    1084: ("breakfast", "Boh tea (loose)", "Teh Boh (serbuk)"),
    1650: ("breakfast", "Lipton tea bags", "Teh Lipton (uncang)"),
    2019: ("breakfast", "Nescafe 3 in 1", "Nescafe 3 dalam 1"),
    2115: ("breakfast", "Indocafe coffee", "Kopi Indocafe"),
    1646: ("breakfast", "Hang Tuah coffee powder", "Serbuk kopi Hang Tuah"),
    1402: ("breakfast", "Horlicks", "Horlicks"),
    1635: ("breakfast", "Nestle Coffee-mate", "Nestle Coffee-mate"),
    225: ("breakfast", "Marigold HL milk", "Susu Marigold HL"),
    1852: ("breakfast", "Desa fresh milk", "Susu segar Desa"),
    1506: ("breakfast", "Dutch Lady UHT full cream (small box)", "Dutch Lady UHT penuh krim (kotak kecil)"),
    1955: ("breakfast", "Marigold low-fat yoghurt", "Yogurt Marigold rendah lemak"),
    919: ("breakfast", "Dutch Lady full cream milk powder", "Susu tepung penuh krim Dutch Lady"),
    2008: ("breakfast", "Nespray milk powder", "Susu tepung Nespray"),
    1952: ("breakfast", "F&N evaporated creamer", "Krimer sejat F&N"),
    883: ("breakfast", "F&N sweetened creamer", "Krimer manis F&N"),
    1609: ("breakfast", "SCS butter", "Mentega SCS"),
    1615: ("breakfast", "Anchor butter", "Mentega Anchor"),
    206: ("breakfast", "Planta margarine", "Marjerin Planta"),
    1144: ("breakfast", "Lady's Choice peanut butter", "Mentega kacang Lady's Choice"),
    201: ("breakfast", "Lady's Choice strawberry jam", "Jem strawberi Lady's Choice"),
    1872: ("breakfast", "Lady's Choice mayonnaise", "Mayonis Lady's Choice"),
    2113: ("breakfast", "Sunquick orange cordial", "Kordial Sunquick oren"),
    910: ("breakfast", "F&N cordial", "Kordial F&N"),
    2018: ("household", "Sunlight dishwashing liquid (900 ml)", "Sabun pencuci pinggan Sunlight (900 ml)"),
    1540: ("household", "Glo dishwashing liquid", "Sabun pencuci Glo"),
    1539: ("household", "Kuat Harimau dishwashing paste", "Sabun pencuci Kuat Harimau"),
    2056: ("household", "Axion dishwashing paste (325 g)", "Sabun pencuci Axion (325 g)"),
    1991: ("household", "Breeze washing powder (small)", "Sabun serbuk Breeze (kecil)"),
    1993: ("household", "Top washing powder (small)", "Sabun serbuk Top (kecil)"),
    1992: ("household", "Attack washing powder", "Sabun serbuk Attack"),
    1995: ("household", "Daia washing powder (small)", "Sabun serbuk Daia (kecil)"),
    1884: ("household", "FAB washing powder", "Sabun serbuk FAB"),
    2017: ("household", "Dynamo Power Gel (2.6 kg)", "Dynamo Power Gel (2.6 kg)"),
    1999: ("household", "Mr Muscle multi-purpose cleaner", "Pencuci pelbagai guna Mr Muscle"),
    1979: ("personal", "Lifebuoy body wash (small)", "Sabun mandi Lifebuoy (kecil)"),
    1980: ("personal", "Dettol body wash (small)", "Sabun mandi Dettol (kecil)"),
    1981: ("personal", "Lux body wash", "Sabun mandi Lux"),
    1982: ("personal", "Rejoice shampoo (small)", "Syampu Rejoice (kecil)"),
    1983: ("personal", "Pantene shampoo", "Syampu Pantene"),
    1984: ("personal", "Head & Shoulders shampoo", "Syampu Head & Shoulders"),
    295: ("personal", "Fresh & White toothpaste", "Ubat gigi Fresh & White"),
    1524: ("personal", "Colgate toothbrush (soft)", "Berus gigi Colgate (lembut)"),
    1525: ("personal", "Oral-B toothbrush (soft)", "Berus gigi Oral-B (lembut)"),
    # pantang additions (owner: "add more pantang ingredients", 7 Dec 2026)
    60: ("fish", "Ikan merah (red snapper, whole)", "Ikan merah (seekor)"),
    51: ("fish", "Jenahak (golden snapper, whole)", "Ikan jenahak (seekor)"),
    360: ("spice", "Sup bunjut soup spice bag, Adabi", "Sup bunjut Adabi"),
    361: ("spice", "Sup bunjut soup spice bag, Mak Siti", "Sup bunjut Mak Siti"),
    271: ("staples", "Ghee, QBB", "Minyak sapi QBB"),
    365: ("spice", "Turmeric powder, Adabi", "Serbuk kunyit Adabi"),
    1422: ("staples", "Red lentils (dhal)", "Kacang dal"),  # baby first food; found by name on 7 Dec 2026
}
GROCERY_GROUPS = {g for g, _, _ in EXTRA_ITEMS.values()}

# Start unticked in 'Choose items' (brand or size variants, less common items) so the default list stays short.
OPTIONAL = {51, 60, 87, 271, 343, 360, 361, 365, 863, 864, 865, 866, 870, 871, 873, 1930,
            20, 24, 26, 27, 31, 38, 43, 49, 55, 65, 66, 73, 78, 94, 104, 119, 120, 124, 125, 131, 160, 190, 195, 201, 206, 212, 214, 218, 225, 246, 266, 295, 346, 347, 350, 364, 367, 368, 847, 849, 850, 867, 868, 869, 883, 896, 904, 910, 919, 992, 1084, 1094, 1095, 1100, 1114, 1115, 1128, 1129, 1130, 1139, 1142, 1144, 1151, 1153, 1371, 1374, 1396, 1399, 1402, 1412, 1432, 1436, 1438, 1441, 1443, 1444, 1445, 1474, 1485, 1491, 1498, 1506, 1524, 1525, 1539, 1540, 1552, 1553, 1554, 1557, 1562, 1563, 1566, 1567, 1568, 1570, 1572, 1573, 1577, 1585, 1587, 1588, 1590, 1594, 1604, 1609, 1615, 1616, 1635, 1636, 1637, 1638, 1646, 1650, 1818, 1821, 1827, 1828, 1849, 1852, 1870, 1872, 1882, 1884, 1900, 1913, 1926, 1927, 1929, 1931, 1939, 1943, 1944, 1947, 1952, 1955, 1977, 1979, 1980, 1981, 1982, 1983, 1984, 1991, 1992, 1993, 1995, 1999, 2004, 2008, 2017, 2018, 2019, 2036, 2056, 2107, 2113, 2115}

# Show even when no shop reported a price this month (owner asked for bread and pads): listed with
# 'no survey price' and a link to online prices instead of a shop price.
SHOW_WITHOUT_PRICE = {272, 1949, 1669, 1670, 1985, 1986,
                      # key pantang items no shop priced in Nov-Dec 2026: black/white pepper, haruan, kampung eggs,
                      # jintan manis, ketumbar, kayu manis, bunga lawang, cengkih, pelaga, halba, rempah sup, sup bunjut
                      871, 873, 87, 1930, 863, 870, 343, 865, 864, 866, 896, 347, 360}

# Common pantang cooking (owner asked for more, 7 Dec 2026). Warming spices and soup spices, ginger, turmeric,
# onions and garlic, pepper, chicken, eggs, the usual pantang fish, green vegetables, papaya, rice, oats.
# KKM Perinatal Care Manual: cutting out vegetables, fruit, chicken, eggs or seafood in pantang is harmful, so the
# list keeps vegetables and fruit in. Whole pantang list starts ticked (app.js picked()).
PANTANG = {
    95, 108, 365, 1564, 1442, 1440, 871, 873,          # ginger, fresh + powdered turmeric, garlic, shallots, onion, pepper
    863, 870, 343, 865, 864, 866, 896, 347, 1577, 360, 361,  # jintan, ketumbar, kayu manis, bunga lawang, cengkih,
                                                       # pelaga, halba, rempah sup, perencah sup, sup bunjut
    1, 2, 1109, 1930,                                  # chicken, eggs
    87, 60, 51, 1554, 1438, 1437, 1475, 1436, 69, 1476,  # haruan, merah, jenahak, tenggiri, siakap, bawal putih,
                                                       # kerisi, selar kuning, kembung
    1556, 1558, 2086, 109, 1479,                       # bayam, sawi, pak choy, carrots, broccoli
    16,                                                # papaya
    1582, 918, 271, 1589, 1605, 1964,                  # rice, cooking oil, ghee, sugar, salt, oats
}

# First foods for babies from the groceries list (owner, 7 Dec 2026: "add more baby foods that are safe for babies").
# Shown on the baby list too (flag "bf"), with their survey prices, like the pantang list. Picked from the site's own
# solids advice: rice and oats for porridge, eggs, chicken, beef, low-mercury fish (no shark, swordfish or marlin),
# carrots, broccoli, spinach, potatoes, bananas, papaya. Nothing salty, sweetened or with honey; no whole nuts.
# Value = key of the "from what age, how to give it" line the baby list shows under the item (build.py JS_STR bfHow;
# owner, 7 Dec 2026: "tell mums [babies] can eat at what ages").
BABY_FIRST_FOODS = {
    1582: "rice", 1964: "oats",
    1109: "egg", 1551: "chicken", 1431: "beef",   # eggs: tray of 30 - the 10-pack has almost no shop prices
    1476: "fish", 1437: "fish", 1921: "fish",     # kembung, siakap, red tilapia
    109: "carrot", 1479: "broccoli", 1556: "spinach", 861: "potato",
    18: "banana", 16: "papaya",
    # more fruit (owner, 7 Dec 2026: "add more fruits babies can eat like pear and mango"), all priced in the survey
    19: "banana", 31: "pear", 21: "watermelon", 24: "honeydew", 22: "dragonfruit", 27: "grapes",  # red grapes only: green have ~6 shop prices
    # more vegetables (owner, 7 Dec 2026: "add more vegetables babies can eat"), all priced in the survey
    97: "beans", 98: "beans", 96: "okra", 1481: "cauliflower", 105: "cabbage",
    1558: "greens", 2086: "greens", 1560: "greens", 1559: "kangkung",
    114: "tomato", 113: "cucumber", 1923: "brinjal", 2087: "radish", 1128: "capsicum",
    1131: "potato",                               # China potatoes: far more shop prices than Holland
    # more protein (owner, 7 Dec 2026: "add more protein foods babies can eat"), all priced in the survey.
    # Fish: low-mercury kinds only - no tongkol (tuna) or tenggiri; prawns carry an allergen line.
    1: "chicken_bone", 1550: "chicken_bone", 1552: "chicken_bone", 1914: "beef", 1369: "goat", 1110: "egg",
    1475: "fish", 88: "fish", 2045: "fish", 69: "fish", 1554: "fish", 1436: "fish", 87: "fish",
    1555: "prawn", 1422: "lentils",
}
# Found in the survey by name in main(), because their codes weren't known here (owner, 7 Dec 2026):
# (pattern, pattern that rules it out, English, Malay fallback name, fallback unit, age-line key, group). If no shop
# priced any match this month, one row with an online price link is listed instead (keys 90034+, in this order -
# add new ones at the END so the keys stay put).
BABY_BY_NAME = [
    (r"\bLABU\b", r"AIR", "Pumpkin", "Labu", "1kg", "pumpkin", "veg"),       # not "labu air" (bottle gourd)
    (r"KELEDEK", None, "Sweet potato", "Ubi keledek", "1kg", "sweet_potato", "veg"),
    (r"\bEPAL\b", None, "Apple", "Epal", "1kg", "apple", "veg"),
    (r"AVOKADO|AVOCADO", None, "Avocado", "Avokado", "1 biji", "avocado", "veg"),
    (r"MANGGA|MEMPELAM", None, "Mango", "Mangga", "1kg", "mango", "veg"),
    # protein (owner, 7 Dec 2026): plain tofu only - not fried, dried or puffs
    (r"\bTAUHU\b", r"GORENG|KERING|\bPOK\b|SOS|FAH|BAKAR", "Tofu", "Tauhu", "1 bungkus", "tofu", "meat"),
    (r"\bTEMPE\b", None, "Tempeh", "Tempe", "1 bungkus", "tempeh", "meat"),
    (r"\bDHAL\b|\bDAL\b|LENTIL", None, "Red lentils (dhal)", "Kacang dal", "1 bungkus", "lentils", "staples"),
    (r"KACANG KUDA|CHICKPEA", None, "Chickpeas", "Kacang kuda", "1 bungkus", "chickpeas", "staples"),
]

# Items the survey does not cover at all, shown with an online price link (key: (group, English, Malay, unit)).
NOT_SURVEYED = {
    "90001": ("pharmacy", "Folic acid tablets", "Tablet asid folik", "1 botol"),
    "90002": ("pharmacy", "Pregnancy test kit", "Alat ujian kehamilan", "1 kit"),
    # more pharmacy items (owner, 7 Dec 2026: "add more pharmacy items like prenatal vitamins"), in stage order:
    # trying for a baby -> pregnant -> after the birth. Keys = display order (the page lists them by key).
    # No iron tablets: the klinik gives iron in pregnancy (site advice) - the section tip says so.
    "90003": ("pharmacy", "Ovulation test kit", "Alat ujian ovulasi", "1 kotak"),
    "90004": ("pharmacy", "Pregnancy multivitamin", "Multivitamin ibu hamil", "1 kotak (30 biji)"),
    "90005": ("pharmacy", "Vitamin D tablets", "Tablet vitamin D", "1 botol"),
    "90006": ("pharmacy", "Calcium tablets", "Tablet kalsium", "1 botol"),
    "90007": ("pharmacy", "Maternity pads", "Tuala wanita bersalin", "1 paket"),
    "90008": ("pharmacy", "Breast pads (disposable)", "Pad payudara pakai buang", "1 kotak"),
    "90009": ("pharmacy", "Nipple cream (lanolin)", "Krim puting (lanolin)", "1 tiub"),
    # baby care & pharmacy (owner, 7 Dec 2026: "add baby pharmacy items too"), on the baby list. The thermometer moved
    # here from the mums' pharmacy section. Matches the site's advice: no cough/cold medicine under 2 (KKM) -> saline
    # drops + nose sucker instead; paracetamol from 2 months, measured with a syringe; barrier cream for nappy rash, no
    # talc (NHS); a cooled teething ring, no teething necklace or adult gels. Left out on purpose: cough/cold syrups,
    # teething gels, talcum powder, gripe water.
    "90010": ("babycare", "Digital thermometer", "Termometer digital", "1 unit"),
    "90011": ("babycare", "Children's paracetamol syrup", "Sirap parasetamol kanak-kanak", "1 botol"),
    "90012": ("babycare", "Oral syringe for medicine", "Picagari sukat ubat", "1 unit"),
    "90013": ("babycare", "Oral rehydration salts (ORS)", "Garam rehidrasi oral (ORS)", "1 kotak"),
    "90014": ("babycare", "Saline nose drops", "Titisan hidung salin", "1 botol"),
    "90015": ("babycare", "Baby nose sucker (nasal aspirator)", "Penyedut hingus bayi", "1 unit"),
    "90016": ("babycare", "Nappy rash cream", "Krim ruam lampin", "1 tiub"),
    "90017": ("babycare", "Baby wipes (fragrance-free)", "Tisu basah bayi (tanpa pewangi)", "1 bungkus"),
    "90018": ("babycare", "Cotton wool", "Kapas", "1 bungkus"),
    "90019": ("babycare", "Gentle baby wash", "Sabun mandi bayi", "1 botol"),
    "90020": ("babycare", "Baby nail clipper", "Pengetip kuku bayi", "1 unit"),
    "90021": ("babycare", "Teething ring", "Gelang gigitan bayi", "1 unit"),
    "90022": ("babycare", "Breast milk storage bags", "Beg simpanan susu ibu", "1 kotak"),
    # same products as 90008 / 90009 in the mums' pharmacy section, listed again for breastfeeding mums on the baby
    # list (owner, 7 Dec 2026). Own keys so each list keeps its own ticks; each row belongs to one group.
    "90023": ("babycare", "Breast pads (disposable)", "Pad payudara pakai buang", "1 kotak"),
    "90024": ("babycare", "Nipple cream (lanolin)", "Krim puting (lanolin)", "1 tiub"),
    "90025": ("babycare", "Maternity pads", "Tuala wanita bersalin", "1 paket"),  # = 90007, for new mums (owner, 7 Dec 2026)
    # = 90022, on the groceries list too (owner, 7 Dec 2026); lists after nipple cream in the pharmacy section
    "90026": ("pharmacy", "Breast milk storage bags", "Beg simpanan susu ibu", "1 kotak"),
    # ready-made baby food the survey doesn't cover (owner, 7 Dec 2026): kinds, not brands - what to look for on the
    # label. Before 1 year: no honey, salt or added sugar (KKM feeding guide, NHS); plain full-fat yoghurt from 6 months.
    "90027": ("food", "Baby rice cereal (no added sugar)", "Bijirin beras bayi (tanpa gula tambahan)", "1 kotak"),
    "90028": ("food", "Baby oat cereal (no added sugar)", "Bijirin oat bayi (tanpa gula tambahan)", "1 kotak"),
    "90029": ("food", "Fruit puree pouch (no added sugar)", "Puri buah dalam pek (tanpa gula tambahan)", "1 pek"),
    "90030": ("food", "Vegetable puree pouch (no added salt or sugar)", "Puri sayur dalam pek (tanpa garam atau gula tambahan)", "1 pek"),
    "90031": ("food", "Baby puffs (no added sugar or salt)", "Snek puff bayi (tanpa gula atau garam tambahan)", "1 bekas"),
    "90032": ("food", "Baby noodles (no added salt)", "Mi bayi (tanpa garam tambahan)", "1 bungkus"),
    "90033": ("food", "Plain full-fat yoghurt (unsweetened)", "Yogurt asli penuh krim (tanpa gula)", "1 bekas"),
}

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
    1145: "Nestle Cerelac Rice (tin)", 1515: "Heinz Farley's Rusks",  # dropped in main(): added sugar 1517: "Heinz Apple Puree",
    1628: "Nestle Cerelac Wheat & Honey",  # dropped in main(): honey (see "No honey before 1 year")
    1629: "Nestle Cerelac Brown Rice & Milk",
    1966: "Milna Rusks",
    **MUM_MILK,
}

MIN_SHOPS_NATIONAL = 3  # skip items fewer shops reported this month; the page marks thin ones 'few shops'
MIN_SHOPS_GROCERY = 1  # groceries: list anything a shop reported; the page tags thin ones 'few shops'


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
    # Pumpkin, sweet potato, apple and avocado for the baby list (BABY_BY_NAME): found by name, listed with the
    # vegetables & fruit, flagged as baby first foods. The log lines show what was matched.
    by_name, coded_keys = {}, set(BABY_FIRST_FOODS.values())
    for _, r in items.iterrows():
        nm, code = str(r["item"]).upper(), int(r["item_code"])
        if code in EXTRA_ITEMS:
            continue
        for pat, not_pat, en, _ms, _u, key, grp in BABY_BY_NAME:
            if key in coded_keys:
                continue
            if re.search(pat, nm) and not (not_pat and re.search(not_pat, nm)):
                ms = " ".join(str(r["item"]).split()).capitalize()
                EXTRA_ITEMS[code] = (grp, f"{en} ({ms})", ms)
                BABY_FIRST_FOODS[code] = key
                by_name[code] = key
                print(f"found by name: {code} {r['item']} | {r.get('unit')} | {r.get('item_category')}")
                break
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
    # No honey before 1 year, not even cooked into cereal or biscuits (infant botulism - KKM feeding guide, NHS; the
    # site's own solids page says so). The survey's baby-food category has Cerelac Wheat & Honey (1628), so drop every
    # baby food with honey in its name, now and whenever a new one turns up (owner, 7 Dec 2026).
    # Farley's Rusks too (owner, 7 Dec 2026): sugar is the 2nd ingredient (~29 g/100 g, reduced-sugar ~20 g) and the
    # site says no added sugar before 1 year. Milna Rusks stay (reviews say low sugar; label not found).
    not_for_baby = want["item"].astype(str).str.upper().str.contains(r"HONEY|MADU|FARLEY")
    want = want[~((want["group"] == "food") & (not_for_baby | want["item_code"].isin({1515})))]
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
    want = want[want["item_code"].isin(keep | SHOW_WITHOUT_PRICE)]
    # A baby first food found by name that no shop priced this month: one row with an online price link instead.
    priced = {k for c, k in BABY_FIRST_FOODS.items() if c in keep}
    ns_bf = {}
    for i, (_pat, _nw, en, ms, unit, key, grp) in enumerate(BABY_BY_NAME):
        if key not in priced:
            NOT_SURVEYED[str(90034 + i)] = (grp, en, ms, unit)
            ns_bf[str(90034 + i)] = key
            print(f"not priced this month, listed with an online price link: {en}")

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
        if code in BABY_FIRST_FOODS:
            meta[str(code)]["bf"] = BABY_FIRST_FOODS[code]
        if code in OPTIONAL:
            meta[str(code)]["x"] = 1
        if code not in keep:
            meta[str(code)]["np"] = 1  # no shop price this month
    # Not in the government survey at all (it has no pharmacy items), but wanted before pregnancy
    # (owner, 7 Dec 2026): listed with an online price link only. Keys stay clear of PriceCatcher codes.
    for key, (g, en, ms, unit) in NOT_SURVEYED.items():
        meta[key] = {"n": en, "nm": ms, "u": unit, "g": g, "gr": None, "pc": None, "t": None, "np": 1, "ns": 1}
        if key in ns_bf:
            meta[key]["bf"] = ns_bf[key]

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
