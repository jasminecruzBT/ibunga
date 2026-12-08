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
- NHS IUI page: sperm put in the womb when ovulating; tubes must be checked open. (Its 'IUI unlikely to help with
  unexplained infertility / endometriosis' line follows the OLD NICE CG156 - superseded, see NG257 below.)
- NICE NG257 'Fertility problems: assessment and treatment' (published 31 Mar 2026, replaced CG156), read 8 Dec 2026 -
  basis of the SUITS card ("which treatment suits us", owner 8 Dec: "tell users when they should do iui, ivf etc"):
  1.16.5 tests for both partners after 1 year; 1.16.8 refer at once if the woman is 36+ or a cause is known;
  1.34.1-1.34.2 tubal surgery / catheterisation for mild or near-womb blockage; 1.34.3 remove or clip a hydrosalpinx
  before IVF; 1.36.1-1.36.3 endometriosis: wait up to 2 years or surgery, then up to 4 cycles of IUI with gonadotrophins
  (tubes open) or IVF, weighing age and ovarian reserve; 1.37.1 unstimulated IUI first when vaginal sex is impossible or
  very difficult; 1.38.1-1.38.3 unexplained: try 2 years in total, ovarian stimulation alone does not help, then up to 4
  stimulated IUI cycles or IVF; 1.39.2 ovarian reserve (AMH / antral follicle count) shapes the IVF talk; 1.24.2 hormone
  or anti-oestrogen pills for poor semen only in trials (unless hypogonadotropic hypogonadism); 1.24.6 no supplements or
  antioxidants for sperm DNA; 1.25 surgical sperm retrieval for azoospermia; 1.28.1 consider treating a varicocele with
  reduced semen; 1.50.1-1.50.3 ICSI for surgically retrieved sperm, abnormal semen, or failed fertilisation - not when
  semen is normal. PCOS recommendations were REMOVED from NG257 pending a PCOS guideline, so the ovulation row uses the
  NHS infertility-treatment page (clomifene etc.; gonadotrophins; ovarian drilling if medicine has not worked). The NHS
  now calls PCOS 'PMOS'; Malaysian clinics still say PCOS, so the site keeps PCOS.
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
NICE_NG257 = "https://www.nice.org.uk/guidance/ng257"

# What: the treatments, simplest first. (icon, name_en, name_ms, what_en, what_ms, for_en, for_ms)
TREATMENTS = [
    ("💉", "IUI (insemination)", "IUI (inseminasi)",
     "Washed, concentrated sperm is put straight into the womb through a thin tube on the day you ovulate.",
     "Sperma yang telah dicuci dan dipekatkan dimasukkan terus ke dalam rahim melalui tiub halus pada hari ovulasi.",
     "The simplest and cheapest treatment. Your tubes must be open. Used when sex is difficult, and sometimes for unexplained infertility or endometriosis (up to 4 rounds with fertility injections). For blocked tubes or poor sperm, IVF usually has a better chance.",
     "Rawatan paling ringkas dan murah. Tiub falopio mesti terbuka. Digunakan apabila hubungan kelamin sukar, dan kadangkala bagi masalah kesuburan tanpa punca atau endometriosis (sehingga 4 pusingan bersama suntikan kesuburan). Bagi tiub tersumbat atau sperma yang lemah, IVF biasanya lebih berpeluang."),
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

# Which treatment suits us? The usual first choice for each situation - NICE NG257 (Mar 2026) + NHS (see docstring).
# (icon, situation_en, situation_ms, usual_en, usual_ms)
SUITS = [
    ("🥚", "Periods irregular or missing (not ovulating, for example PCOS)",
     "Haid tidak teratur atau tiada (tidak berlaku ovulasi, contohnya PCOS)",
     "Usually medicine first to help you release an egg, such as clomifene tablets, then try at home at the right time. If that doesn't work: fertility injections, or a small keyhole operation on the ovary. IVF if these don't work.",
     "Biasanya ubat dahulu untuk membantu telur dilepaskan, seperti pil clomifene, kemudian cuba di rumah pada masa yang sesuai. Jika tidak berkesan: suntikan kesuburan, atau pembedahan lubang kunci kecil pada ovari. IVF jika cara ini tidak berjaya."),
    ("🚧", "Blocked or damaged tubes", "Tiub falopio tersumbat atau rosak",
     "IUI won't help - the egg and sperm meet inside the tube. A mild blockage can sometimes be opened with a small procedure. Otherwise IVF is the usual answer, because it doesn't need the tubes. A swollen, fluid-filled tube is usually removed or clipped before IVF.",
     "IUI tidak membantu - telur dan sperma bertemu di dalam tiub. Sumbatan yang ringan kadangkala boleh dibuka dengan prosedur kecil. Jika tidak, IVF ialah pilihan biasa kerana ia tidak memerlukan tiub. Tiub yang bengkak berisi cecair biasanya dibuang atau diklip sebelum IVF."),
    ("🧬", "Sperm problems", "Masalah sperma",
     "Depends how serious it is. Low count or weak movement: IVF with ICSI (one sperm injected into each egg). No sperm in the semen: a small operation may be able to collect sperm from the testicle for ICSI. Swollen veins in the scrotum (varicocele) with low sperm: treating them may help. Hormone pills for low sperm aren't recommended unless a hormone problem is found, and nor are supplements to repair sperm.",
     "Bergantung pada tahap masalahnya. Bilangan rendah atau pergerakan lemah: IVF dengan ICSI (satu sperma disuntik ke dalam setiap telur). Tiada sperma dalam air mani: pembedahan kecil mungkin dapat mengambil sperma terus dari testis untuk ICSI. Urat bengkak di kantung testis (varikosel) dengan sperma rendah: merawatnya mungkin membantu. Pil hormon untuk sperma rendah tidak disyorkan kecuali ada masalah hormon, begitu juga suplemen untuk membaiki sperma."),
    ("🌸", "Endometriosis", "Endometriosis",
     "Two options to start: keep trying for up to 2 years in total, or keyhole surgery to remove it. Still not pregnant: up to 4 rounds of IUI with fertility injections (if your tubes are open), or IVF. Your age and egg reserve help decide.",
     "Dua pilihan untuk bermula: terus mencuba sehingga 2 tahun kesemuanya, atau pembedahan lubang kunci untuk membuangnya. Masih belum hamil: sehingga 4 pusingan IUI bersama suntikan kesuburan (jika tiub terbuka), atau IVF. Umur dan simpanan telur anda membantu menentukan pilihan."),
    ("❔", "No cause found (\"unexplained\")", "Tiada punca ditemui (\"tidak dapat dijelaskan\")",
     "Keep trying for 2 years in total, counting the time before your tests. Fertility medicine on its own doesn't help. After that: up to 4 rounds of IUI with fertility injections, or IVF straight away.",
     "Terus mencuba sehingga 2 tahun kesemuanya, termasuk tempoh sebelum ujian. Ubat kesuburan sahaja tidak membantu. Selepas itu: sehingga 4 pusingan IUI bersama suntikan kesuburan, atau terus IVF."),
    ("🎂", "Wife 35 or older, or a low egg reserve", "Isteri berumur 35 tahun ke atas, atau simpanan telur rendah",
     "Don't wait a full year: see a doctor after 6 months of trying, or straight away if you're 36 or older. A blood test (AMH) or a scan of your egg reserve helps the doctor judge your chances and how quickly to move. Every treatment, IVF too, works less well with age.",
     "Jangan tunggu sehingga setahun: jumpa doktor selepas 6 bulan mencuba, atau terus jika anda berumur 36 tahun ke atas. Ujian darah (AMH) atau imbasan simpanan telur membantu doktor menilai peluang anda dan seberapa cepat perlu bertindak. Semua rawatan, termasuk IVF, kurang berkesan apabila umur meningkat."),
    ("💞", "Sex is difficult or impossible (pain, vaginismus, a disability)",
     "Hubungan kelamin sukar atau tidak dapat dilakukan (sakit, vaginismus, kecacatan)",
     "IUI with your husband's sperm is usually tried first, before IVF.",
     "IUI menggunakan sperma suami biasanya dicuba dahulu, sebelum IVF."),
    ("🔁", "IUI hasn't worked, or eggs didn't fertilise in an earlier IVF",
     "IUI tidak berjaya, atau telur tidak bersenyawa dalam IVF sebelum ini",
     "After up to 4 rounds of IUI with fertility injections, the next step is IVF. If eggs didn't fertilise last time, ICSI is usually added.",
     "Selepas sehingga 4 pusingan IUI bersama suntikan kesuburan, langkah seterusnya ialah IVF. Jika telur tidak bersenyawa kali lepas, ICSI biasanya ditambah."),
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
