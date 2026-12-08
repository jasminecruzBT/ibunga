"""IVF & fertility treatment page (ivf.html, menu "Sebelum hamil", added 8 Dec 2026 - owner: "add ivf treatments ...
add the price, place, how why what when").

Medical facts (read 8 Dec 2026):
- NHS IVF page (reviewed 15 Apr 2025): definition; full cycle 3-6 weeks, 6 steps (switch off cycle 2-3 weeks of daily
  injection/nasal spray; ~2 weeks of daily stimulation injections + scans; egg collection ~20 min with a sedative via a
  needle through the vagina; sperm sample the same day; fertilised in the lab, clinic calls the next day; embryo put in
  the womb after a few days with a thin tube; leftover embryos can be frozen); pregnancy test ~16 days after transfer;
  scan at ~7 weeks; counselling recommended; OHSS small chance; multiple and ectopic pregnancy; urgent + 999 symptom lists.
- NHS infertility (reviewed 9 Aug 2023): ~1 in 7 couples have difficulty; >8 in 10 couples (woman under 40) conceive
  within a year with regular sex every 2-3 days; see a doctor after a year, sooner if 36+ or known problems; causes in
  either partner, no cause found in about a quarter; common causes (ovulation, semen, tubes, endometriosis);
  NHS infertility treatment page: IUI = washed sperm put in the womb through a thin tube; ask for a fully costed plan;
  no evidence that complementary therapies help.
- NHS IUI page: sperm put in the womb when ovulating; tubes must be checked open; IUI unlikely to help with blocked
  tubes, unexplained infertility, endometriosis or low/poor sperm (NICE view) - so the card says IVF 'usually has a better
  chance' for those and 'your doctor will advise' (Malaysian clinics and LPPKN still offer IUI first).
- HFEA ICSI page: about half of couples' problems are sperm-related; ICSI = one sperm injected into each egg, part of
  IVF; no evidence it helps when the sperm is normal (and it costs more).
- HFEA risks page: main risk = multiple birth; OHSS; rare infection/bleeding/bowel injury; slightly higher pre-eclampsia,
  gestational diabetes, high blood pressure; overall individual risk stays low.
- HFEA key facts (UK 2022 data): pregnancy rate per fresh embryo transferred 42% at 18-34, 16% at 40-42, 9% at 43-44
  (own eggs); birth rate per embryo 35% at 18-34, 10% at 40-42, 5% at 43-44.
The site's planning page already says: see a doctor after a year of trying, after 6 months if 35 or older, or sooner
with irregular periods (KKM pre-pregnancy guideline line kept the same here so the two pages agree).
"""

NHS_IVF = "https://www.nhs.uk/tests-and-treatments/ivf/"
NHS_INFERTILITY = "https://www.nhs.uk/conditions/infertility/"
NHS_INF_TREAT = "https://www.nhs.uk/conditions/infertility/treatment/"
NHS_IUI = "https://www.nhs.uk/tests-and-treatments/intrauterine-insemination-iui/"
HFEA_ICSI = "https://www.hfea.gov.uk/treatments/explore-all-treatments/intracytoplasmic-sperm-injection-icsi/"
HFEA_RISKS = "https://www.hfea.gov.uk/treatments/explore-all-treatments/risks-of-fertility-treatment/"
HFEA_FACTS = "https://www.hfea.gov.uk/about-us/media-centre/key-facts-and-statistics/"

# What: the treatments, simplest first. (icon, name_en, name_ms, what_en, what_ms, for_en, for_ms)
TREATMENTS = [
    ("💉", "IUI (insemination)", "IUI (inseminasi)",
     "Washed, concentrated sperm is put straight into the womb through a thin tube on the day you ovulate.",
     "Sperma yang telah dicuci dan dipekatkan dimasukkan terus ke dalam rahim melalui tiub halus pada hari ovulasi.",
     "The simplest and cheapest treatment. Your tubes must be open. For blocked tubes, endometriosis or poor sperm, IVF usually has a better chance - your doctor will advise.",
     "Rawatan paling ringkas dan murah. Tiub falopio mesti terbuka. Bagi tiub tersumbat, endometriosis atau sperma yang lemah, IVF biasanya lebih berpeluang - doktor akan menasihati anda."),
    ("🧫", "IVF", "IVF (bayi tabung uji)",
     "Eggs are collected from the ovaries and mixed with sperm in a lab. An embryo is then put back in the womb.",
     "Telur diambil dari ovari dan dicampur dengan sperma di makmal. Embrio kemudian dimasukkan semula ke dalam rahim.",
     "Blocked or damaged tubes, endometriosis, older age, or when IUI and medicines haven't worked.",
     "Tiub tersumbat atau rosak, endometriosis, umur lebih tua, atau apabila IUI dan ubat tidak berjaya."),
    ("🔬", "ICSI", "ICSI",
     "Part of IVF: one sperm is injected straight into each egg in the lab.",
     "Sebahagian daripada IVF: satu sperma disuntik terus ke dalam setiap telur di makmal.",
     "Sperm problems (very low count or poor movement), or when eggs didn't fertilise in an earlier IVF. It doesn't help when the sperm is normal - and costs more.",
     "Masalah sperma (bilangan sangat rendah atau kurang aktif), atau telur tidak bersenyawa dalam IVF sebelum ini. Ia tidak membantu jika sperma normal - dan kosnya lebih tinggi."),
    ("❄️", "Frozen embryo transfer (FET)", "Pemindahan embrio beku (FET)",
     "Embryos left over from an IVF cycle are frozen, then thawed and put in the womb later.",
     "Embrio yang berlebihan daripada kitaran IVF dibekukan, kemudian dicairkan dan dimasukkan ke dalam rahim kemudian.",
     "A second try without new injections or egg collection, so it usually costs much less than a new cycle.",
     "Percubaan kedua tanpa suntikan baharu atau pengambilan telur, jadi kosnya biasanya jauh lebih rendah daripada kitaran baharu."),
]

# When to see a doctor. (icon, en, ms)
WHEN = [
    ("📅", "After a year of trying (sex every 2 to 3 days, no contraception)",
     "Selepas setahun mencuba (bersama setiap 2 hingga 3 hari, tanpa perancang)"),
    ("⏳", "After 6 months if you're 35 or older", "Selepas 6 bulan jika anda berumur 35 tahun ke atas"),
    ("⚠️", "Sooner if your periods are irregular or missing, or you know of a problem: endometriosis, PCOS, a past pelvic infection or operation, or your husband's past testicle problem or surgery",
     "Lebih awal jika haid tidak teratur atau tiada, atau anda tahu ada masalah: endometriosis, PCOS, jangkitan atau pembedahan pelvis sebelum ini, atau masalah atau pembedahan testis suami sebelum ini"),
    ("👫", "Go together - fertility checks are for both of you", "Pergi bersama - pemeriksaan kesuburan untuk suami dan isteri"),
]

# Why it happens / why IVF. (icon, en, ms)
CAUSES = [
    ("🥚", "No regular ovulation (an egg isn't released each month), for example with PCOS",
     "Tiada ovulasi yang teratur (telur tidak dilepaskan setiap bulan), contohnya PCOS"),
    ("🧬", "Sperm problems - in about half of couples, the cause is with the sperm",
     "Masalah sperma - dalam lebih kurang separuh pasangan, puncanya pada sperma"),
    ("🚧", "Blocked or damaged fallopian tubes", "Tiub falopio tersumbat atau rosak"),
    ("🌸", "Endometriosis", "Endometriosis"),
    ("🎂", "Age - fertility goes down with age, especially a woman's", "Umur - kesuburan menurun dengan umur, terutamanya bagi wanita"),
    ("❔", "No cause found in about 1 in 4 couples (\"unexplained\")", "Tiada punca ditemui dalam lebih kurang 1 daripada 4 pasangan (\"tidak dapat dijelaskan\")"),
]

# Steps of one IVF cycle. (icon, when_en, when_ms, en, ms)
STEPS = [
    ("🩺", "Before you start", "Sebelum bermula",
     "Tests for both of you: blood tests and a scan for you, a semen test for your husband, and screening for HIV and hepatitis B and C. You both sign consent forms.",
     "Ujian untuk berdua: ujian darah dan imbasan untuk anda, ujian air mani untuk suami, dan saringan HIV serta hepatitis B dan C. Kedua-dua anda menandatangani borang persetujuan."),
    ("💉", "Weeks 1-3", "Minggu 1-3",
     "Daily injections (sometimes a nasal spray) to pause your natural cycle, so the doctor can time the next step. Not every clinic does this step.",
     "Suntikan harian (kadang-kadang semburan hidung) untuk menghentikan kitaran semula jadi, supaya doktor boleh menetapkan masa langkah seterusnya. Tidak semua klinik membuat langkah ini."),
    ("🥚", "About 2 weeks", "Lebih kurang 2 minggu",
     "Daily hormone injections you give yourself, so your ovaries grow several eggs. Scans and blood tests check how they're growing.",
     "Suntikan hormon harian yang anda suntik sendiri, supaya ovari menghasilkan beberapa telur. Imbasan dan ujian darah memantau pertumbuhannya."),
    ("🛏️", "Egg collection day", "Hari pengambilan telur",
     "The doctor collects the eggs with a fine needle through the vagina, guided by a scan. It takes about 20 minutes and you're given medicine to make you sleepy. Your husband gives a sperm sample the same day.",
     "Doktor mengambil telur dengan jarum halus melalui faraj, dipandu imbasan. Ia mengambil masa lebih kurang 20 minit dan anda diberi ubat supaya mengantuk. Suami memberi sampel sperma pada hari yang sama."),
    ("🔬", "The next day", "Keesokan harinya",
     "The eggs and sperm are put together in the lab (or ICSI is done). The clinic calls to say how many embryos have formed.",
     "Telur dan sperma disatukan di makmal (atau ICSI dibuat). Klinik akan menghubungi anda untuk memberitahu berapa embrio yang terbentuk."),
    ("🌱", "A few days later", "Beberapa hari kemudian",
     "An embryo is put into your womb through a thin tube passed through the vagina. Ask about the risks before agreeing to more than one. Good embryos left over can be frozen for another try.",
     "Embrio dimasukkan ke dalam rahim melalui tiub halus melalui faraj. Tanya tentang risikonya sebelum bersetuju memasukkan lebih daripada satu. Embrio baik yang berlebihan boleh dibekukan untuk percubaan lain."),
    ("🧪", "About 16 days after", "Lebih kurang 16 hari selepas",
     "You do a pregnancy test on the date the clinic gives you. If it's positive, a scan at around 7 weeks checks the baby's heartbeat.",
     "Anda membuat ujian kehamilan pada tarikh yang diberi klinik. Jika positif, imbasan sekitar 7 minggu memeriksa degupan jantung bayi."),
]

# Chance of success - HFEA UK 2022 (own eggs, per fresh embryo transferred): (age, pregnancy %, birth %)
SUCCESS = [("18-34", 42, 35), ("40-42", 16, 10), ("43-44", 9, 5)]

# Risks. (icon, en, ms)
RISKS = [
    ("👶", "Twins or more - the main risk, and riskier for you and the babies. Putting back one embryo at a time lowers it",
     "Kembar atau lebih - risiko utama, dan lebih berisiko untuk anda dan bayi. Memasukkan satu embrio pada satu masa mengurangkannya"),
    ("🎈", "OHSS: a small chance the ovaries over-react to the injections and become swollen and painful",
     "OHSS: sedikit kemungkinan ovari bertindak balas berlebihan terhadap suntikan, menjadi bengkak dan sakit"),
    ("📍", "A slightly higher chance of an ectopic pregnancy (outside the womb)", "Kemungkinan kehamilan luar rahim yang sedikit lebih tinggi"),
    ("🩺", "A slightly higher chance of high blood pressure, pre-eclampsia and diabetes in pregnancy - so antenatal check-ups matter",
     "Kemungkinan tekanan darah tinggi, preeklampsia dan kencing manis semasa hamil yang sedikit lebih tinggi - jadi pemeriksaan antenatal penting"),
]

# Call the clinic urgently (NHS list) / go to emergency (999)
URGENT_CLINIC = [("Pain and bloating in your tummy", "Sakit dan kembung perut"), ("Feeling or being sick", "Loya atau muntah"),
                 ("Feeling faint", "Rasa hendak pitam"), ("Vaginal bleeding or a brown watery discharge", "Pendarahan faraj atau lelehan coklat berair"),
                 ("Pain when you pee or poo", "Sakit semasa buang air kecil atau besar")]
URGENT_999 = [("Difficulty breathing or chest pain", "Sukar bernafas atau sakit dada"),
              ("Very thirsty and peeing much less than usual", "Sangat dahaga dan kurang buang air kecil"),
              ("Swelling in any part of your body", "Bengkak pada mana-mana bahagian badan"),
              ("Low tummy pain on one side, or pain in the tip of your shoulder", "Sakit perut bawah sebelah, atau sakit di hujung bahu")]

# Questions to ask a clinic before paying (NHS: ask for a personalised, fully costed plan). (en, ms)
ASK_CLINIC = [
    ("A written, fully costed plan: what's included and what's extra", "Pelan bertulis dengan kos penuh: apa yang termasuk dan apa yang tambahan"),
    ("Medicines - included, or paid separately?", "Ubat - termasuk, atau dibayar berasingan?"),
    ("ICSI, embryo freezing and yearly storage fees", "ICSI, pembekuan embrio dan yuran simpanan tahunan"),
    ("The price of a frozen embryo transfer later", "Harga pemindahan embrio beku kemudian"),
    ("Their success rate for women your age", "Kadar kejayaan mereka untuk wanita seumur anda"),
    ("What happens to the money if a cycle is stopped", "Apa berlaku kepada bayaran jika kitaran dihentikan"),
]
