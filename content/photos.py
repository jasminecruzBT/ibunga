"""Real photos for the newborn-care page - free licences only, from Wikimedia Commons (added 3 Dec 2026).

Rules (agreed with the owner):
- Only public domain / CC0 / CC BY / CC BY-SA files. Every photo is credited under itself: author, licence (linked),
  and a link to its Wikimedia Commons file page. We show Commons' own thumbnail unchanged (hotlinked, 500 px), nothing
  is downloaded or edited.
- Every photo was checked by eye before use: no genitals or other private parts. Rejected 3 Dec 2026:
  "Umbilical Hernia.JPG" and "Ictericia neonatal.jpg" (genitals visible); "Erytherma toxicum neonatorum.jpg" (its
  uploader has a Commons copyright warning for a photo taken from Facebook - provenance doubtful); heat-rash photos
  (only adults, or a stock-looking upload).
- Licences + "own work" read from the Commons API (extmetadata + file-page templates) on 3 Dec 2026.
- Photos sit behind a closed "Lihat gambar sebenar" fold so the page stays calm; nothing loads until it's opened.
"""

CC = {
    "CC0": "https://creativecommons.org/publicdomain/zero/1.0/",
    "CC BY 2.0": "https://creativecommons.org/licenses/by/2.0/",
    "CC BY 3.0": "https://creativecommons.org/licenses/by/3.0/",
    "CC BY-SA 3.0": "https://creativecommons.org/licenses/by-sa/3.0/",
    "CC BY-SA 4.0": "https://creativecommons.org/licenses/by-sa/4.0/",
    "PD": "",
}

_T = "https://thumb.wikimedia.org/wikipedia/commons/thumb/"
_P = "https://commons.wikimedia.org/wiki/File:"

# key: (thumb path after /thumb/, file page name, height at 500 px wide, author, licence,
#       caption EN, caption MS, alt EN, alt MS)
PHOTOS = {
    "cord": ("c/c0/P%C4%99pek.jpg/500px-P%C4%99pek.jpg", "P%C4%99pek.jpg", 375, "Stagiryta", "CC BY-SA 4.0",
             "A 7-day-old's cord stump, dry and dark, left open to the air.",
             "Tunggul tali pusat bayi berumur 7 hari - kering, gelap dan dibiarkan terdedah.",
             "Close-up of a baby's dry, dark umbilical cord stump above a folded-down nappy",
             "Gambar dekat tunggul tali pusat bayi yang kering dan gelap, di atas lampin yang dilipat ke bawah"),
    "bcg": ("d/d1/Bacillus_Calmette-Gu%C3%A9rin_scar.JPG/500px-Bacillus_Calmette-Gu%C3%A9rin_scar.JPG",
            "Bacillus_Calmette-Gu%C3%A9rin_scar.JPG", 813, "Gzzz", "CC BY-SA 4.0",
            "A healing BCG mark on a baby's upper arm.",
            "Kesan BCG yang sedang sembuh pada lengan atas bayi.",
            "A small pink star-shaped mark on a baby's upper arm",
            "Tanda kecil merah jambu berbentuk bintang pada lengan atas bayi"),
    "milia": ("7/7f/Newborn_Milia_%28Milk_Spots%29.jpg/500px-Newborn_Milia_%28Milk_Spots%29.jpg",
              "Newborn_Milia_(Milk_Spots).jpg", 415, "Serephine", "CC0",
              "Milia: tiny white spots on a 1-week-old's nose.",
              "Milia: bintik putih halus pada hidung bayi berumur 1 minggu.",
              "Close-up of a newborn's nose with tiny white spots",
              "Gambar dekat hidung bayi dengan bintik putih yang sangat kecil"),
    "cradle": ("4/4b/Cradle_cap_Infant_2_months_old.jpg/500px-Cradle_cap_Infant_2_months_old.jpg",
               "Cradle_cap_Infant_2_months_old.jpg", 696, "LepoRello", "CC BY-SA 3.0",
               "Cradle cap on a 2-month-old: yellow, greasy scales on the scalp.",
               "Kerak kepala pada bayi berumur 2 bulan: sisik kuning berminyak di kulit kepala.",
               "The top of a baby's head with yellow, greasy scales in the hair",
               "Bahagian atas kepala bayi dengan sisik kuning berminyak di celah rambut"),
    "thrush": ("3/33/Thrush2010.JPG/500px-Thrush2010.JPG", "Thrush2010.JPG", 527, "James Heilman, MD", "CC BY-SA 3.0",
               "Oral thrush: white patches on the tongue that don't wipe off.",
               "Kulat mulut: tompok putih pada lidah yang tidak hilang apabila dilap.",
               "A baby's face with white patches on the tongue",
               "Muka bayi dengan tompok putih pada lidah"),
    "jaundice": ("7/7c/Jaundice_in_newborn.jpg/500px-Jaundice_in_newborn.jpg", "Jaundice_in_newborn.jpg", 749,
                 "Dr. Hudson / CDC", "PD",
                 "Jaundice: yellow skin on the face and body. (This baby was 6 weeks old; tests found another cause.)",
                 "Kuning: kulit muka dan badan kekuningan. (Bayi ini berumur 6 minggu; ujian menemui punca lain.)",
                 "A baby in a nappy whose face and body look yellow",
                 "Bayi memakai lampin yang muka dan badannya kelihatan kekuningan"),
    "photo": ("d/d9/Jaundice_phototherapy.jpg/500px-Jaundice_phototherapy.jpg", "Jaundice_phototherapy.jpg", 333,
              "Martybugs (Martin Pot)", "CC BY 3.0",
              "Phototherapy in hospital: the baby lies under a special light, with eye covers.",
              "Fototerapi di hospital: bayi berbaring di bawah lampu khas, dengan penutup mata.",
              "A newborn in a hospital incubator wearing soft eye covers",
              "Bayi baru lahir dalam inkubator hospital memakai penutup mata"),
    "tongue": ("3/3f/Ankyloglossia_3.jpg/500px-Ankyloglossia_3.jpg", "Ankyloglossia_3.jpg", 534, "Gzzz", "CC BY-SA 4.0",
               "Tongue-tie in an older child: the tip of the tongue looks heart-shaped when it's pushed out.",
               "Lidah terikat pada kanak-kanak yang lebih besar: hujung lidah kelihatan berbentuk hati apabila dijelirkan.",
               "A child sticking out their tongue, the tip pulled into a heart shape",
               "Kanak-kanak menjelirkan lidah, hujungnya tertarik membentuk hati"),
    "bluegrey": ("9/90/Mongolianspotphoto.jpg/500px-Mongolianspotphoto.jpg", "Mongolianspotphoto.jpg", 377, "abby lu", "CC BY 2.0",
                 "Blue-grey spots on the lower back of a 6-month-old Taiwanese baby.",
                 "Tompok biru-kelabu di belakang bawah bayi Taiwan berumur 6 bulan.",
                 "A baby's lower back above the nappy with flat blue-grey patches",
                 "Belakang bawah bayi di atas lampin dengan tompok rata biru-kelabu"),
    "salmon": ("f/fa/Nevus_flammeus_nuchae_%28%22stork_bite%22_%22Storchenbiss%22%29.JPG/500px-Nevus_flammeus_nuchae_%28%22stork_bite%22_%22Storchenbiss%22%29.JPG",
               "Nevus_flammeus_nuchae_(%22stork_bite%22_%22Storchenbiss%22).JPG", 375, "Wierzman", "CC BY-SA 3.0",
               "A flat pink-red patch on the back of a baby's neck (salmon patch).",
               "Tompok rata merah jambu-merah di belakang leher bayi (salmon patch).",
               "The back of a baby's head and neck with a flat red patch",
               "Belakang kepala dan leher bayi dengan tompok merah yang rata"),
    "straw1": ("3/3d/Capillary_haemangioma.jpg/500px-Capillary_haemangioma.jpg", "Capillary_haemangioma.jpg", 358,
               "Zeimusu", "PD",
               "A raised strawberry mark on a baby's tummy, next to an adult's thumb.",
               "Tanda strawberi yang timbul pada perut bayi, di sebelah ibu jari orang dewasa.",
               "A raised, bumpy red mark on a baby's tummy beside the belly button",
               "Tanda merah yang timbul dan berbonjol pada perut bayi di sebelah pusat"),
    "straw2": ("8/82/Infantile_hemangioma.jpg/500px-Infantile_hemangioma.jpg", "Infantile_hemangioma.jpg", 667, "Gstk", "CC BY-SA 4.0",
               "A strawberry mark on a baby's arm that has started to fade.",
               "Tanda strawberi pada lengan bayi yang sudah mula pudar.",
               "A flat red patch on a baby's arm held in an adult's hand",
               "Tompok merah yang rata pada lengan bayi yang dipegang oleh tangan orang dewasa"),
    "hernia": ("4/45/Umbilical_hernia_20250118_094342.jpg/500px-Umbilical_hernia_20250118_094342.jpg",
               "Umbilical_hernia_20250118_094342.jpg", 375, "Ibrahim Husain Meraj", "CC BY-SA 4.0",
               "A soft bulge at the belly button of a young child.",
               "Bonjolan lembut di pusat kanak-kanak kecil.",
               "A young child's tummy above the nappy with a rounded bulge at the belly button",
               "Perut kanak-kanak kecil di atas lampin dengan bonjolan bulat di pusat"),
}


def get(key):
    th, page, h, author, lic, ce, cm, ae, am = PHOTOS[key]
    return {"src": _T + th, "page": _P + page, "h": h, "author": author, "lic": lic, "licurl": CC[lic],
            "cap": (ce, cm), "alt": (ae, am)}
