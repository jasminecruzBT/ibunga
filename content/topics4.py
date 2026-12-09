"""Newborn 'is this normal?', safe sleep and bronchiolitis - added 3 Dec 2026.

Every fact below was read by me on these pages on 3 Dec 2026:
- NHS tongue-tie (reviewed 20 Mar 2024): shorter/tighter skin, heart-shaped tongue; feeding signs (latching, long/frequent
  feeds, dribbling, clicking, small amounts, weight); sore nipples; speak to midwife/GP; snip usually without anaesthetic
  in young babies; most feed better quickly.
- NHS birthmarks (reviewed 28 Apr 2023): salmon patches fade by 2 on forehead/eyelids; strawberry marks grow 6-12 months,
  gone by 7; blue-grey spots: lower back, bottom, arms, legs, look like bruises, most common on brown/black skin, no
  treatment, usually gone by 4, not a sign of illness, should be recorded on the medical record; see GP if near eye/nose/
  mouth, bigger/darker/lumpier, sore, 6+ cafe-au-lait spots, large mole. (NHS photos are Science Photo Library / Alamy -
  NOT reusable; the site uses its own drawings, content/illus.py.)
- NHS umbilical hernia: many babies born with one; pea-size to ~2 cm; muscles round the cord don't close properly;
  usually painless; usually gone by 5; treatment only if very big or doesn't go; see GP if painful, hard, doesn't move,
  getting bigger; 999 signs (bad tummy pain, being sick, more swollen and colour change, can't fart/poo); complications
  very rare in children.
- NHS bronchiolitis (reviewed 19 Feb 2026): cold-like start; cough, fast/noisy breathing, feeding less, irritable;
  worst days 3-5, cough ~3 weeks; 999 and urgent lists; paracetamol from 2 months (ibuprofen from 3 months - NOT
  repeated on the site because the dengue tab says never ibuprofen); upright, smaller feeds more often, check at night,
  no smoking, don't sponge with cold water or strip, no aspirin; prevention; RSV - almost all children get it before 2;
  higher risk under 6 months, premature, heart/lung conditions. (NHS RSV vaccine in pregnancy NOT used - UK programme.)
- NHS SIDS: back to sleep, feet-to-foot, own cot in your room for at least 6 months, firm flat mattress, nothing that
  could cover face/head (pillows, duvets, bumpers, loose blankets, soft toys, pods, nests), breastfeed, vaccinations;
  no sofa/armchair sleep, no smoking, no bed-sharing if premature/<2.5 kg or a parent smokes/drank/drowsy medicine,
  not too hot (feel chest/back of neck; cool hands/feet normal; remove hats indoors), not long in car seats;
  slings: face visible, chin off chest, never feed in the sling (T.I.C.K.S.); 999 list. (UK room 16-20C NOT used.)
- NHS 'is my baby getting enough milk?': weight loss in first 3-4 days normal, then steady gain; from day 4 at least 2
  soft yellow poos a day; from day 5 at least 6 heavy wet nappies per 24 h (2-3 in first 48 h); 2-4 tablespoons of
  water in a dry nappy to feel 'wet'; swallowing, comes off by themselves, content, softer breasts.
- NHS baby height and weight: most babies at or above birthweight by 3 weeks.
- West Yorkshire Healthier Together (NHS) 'My baby has a sticky eye': white/yellow discharge common while tear ducts
  develop, usually open within the first year; clean with cooled boiled water, from the corner by the nose outwards,
  fresh cotton wool per wipe and eye, wash hands; massage side of nose near inner corner; contact doctor today if red
  whites/around eyes or swelling; A&E if eye can't open from swelling; still sticky at 12 months -> GP, eye specialist.
- NHS 111 Wales 'Getting to know your newborn': swollen breasts oozing milk (boys and girls); swollen genitals look in
  proportion in a few weeks; girls may bleed a bit or have white cloudy discharge; caused by mum's hormones; tell your
  midwife, health visitor or GP if you notice bleeding or discharge.
- AAP HealthyChildren 'How your newborn behaves': grunts, squeaks, sighs, sneezes and hiccups are normal newborn sounds.
- AAP HealthyChildren 'Burping, hiccups & spit-up': most babies hiccup; bothers parents more than baby; during a feed
  change position, burp, help relax, resume when gone; feed before very hungry.
- KKM Perinatal Care Manual (already on the page, PCM in topics3): washing baby's eyes with breast milk is harmful.
- NHS 'Jaundice in babies' (reviewed 24 Mar 2026, read 3 Dec 2026) - used in the newborn-care #jaundice tab: yellow in
  the whites of the eyes, on the skin (usually starts on the face and head, then spreads), under the tongue or inside
  the cheeks; easier to see in bright light; pressing gently on the tip of the nose or forehead helps; harder to see on
  black or brown skin; most noticeable around day 3, usually gone in about 2 weeks; feed often, around 8-12 times a day,
  wake a sleepy baby for feeds; phototherapy is the usual treatment, most babies need about 48 hours.
  (jaundice.html was merged into newborn-care.html#jaundice on 3 Dec 2026 - the old address is now a redirect page.)
"""

TONGUE_TIE = "https://www.nhs.uk/conditions/tongue-tie/"
BIRTHMARKS = "https://www.nhs.uk/conditions/birthmarks/"
HERNIA = "https://www.nhs.uk/conditions/umbilical-hernia/"
BRONCH = "https://www.nhs.uk/conditions/bronchiolitis/"
SIDS = "https://www.nhs.uk/baby/caring-for-a-newborn/sudden-infant-death-syndrome-sids/"
ENOUGH_MILK = "https://www.nhs.uk/baby/breastfeeding-and-bottle-feeding/breastfeeding-problems/enough-milk/"
STICKY_EYE = "https://wyhealthiertogether.nhs.uk/parentscarers/my-baby-under-3-months/my-baby-has-sticky-eye"
NEWBORN_BODY = "https://111.wales.nhs.uk/LiveWell/Pregnancy/birthgettingtoknow/"
AAP_SOUNDS = "https://www.healthychildren.org/English/ages-stages/baby/Pages/How-Your-Newborn-Behaves.aspx"
AAP_HICCUPS = "https://www.healthychildren.org/English/ages-stages/baby/feeding-nutrition/Pages/baby-burping-hiccups-and-spit-up.aspx"
JAUNDICE_NHS = "https://www.nhs.uk/conditions/jaundice-in-babies/"
# Jaundice home remedies card (3 Dec 2026):
# - MyHEALTH "Kekuningan pada Bayi Baru Lahir" (reviewed 10 May 2024, Dato' Dr Jimmy Lee Kok Foo; read via web.archive.org
#   because myhealth.gov.my did not resolve that day): "jangan dedahkan bayi anda pada cahaya matahari pagi secara
#   terus-menerus kerana ini membahayakan bayi anda"; prolonged = over 14 days (term) / 21 days (premature); breast milk
#   jaundice harmless "selagi ibu tidak mengambil ubat-ubatan tradisional"; G6PD avoid list includes "herba cina yang tertentu".
# - NICE CG98 Jaundice in newborn babies under 28 days (last updated 31 Oct 2023): 1.4.7 "Do not use sunlight as treatment
#   for hyperbilirubinaemia"; 1.10.1 do not use traditional Chinese medicine (or acupuncture, homeopathy) to treat it;
#   1.4.15 do not give additional fluids to breastfed babies (during phototherapy); 1.2.6 do not rely on looking alone.
# - NHS jaundice in babies (reviewed 24 Mar 2026): feed 8-12 times a day, wake sleepy babies.
# - NHS sunscreen and sun safety (reviewed 24 Mar 2026): babies under 6 months kept out of direct strong sunlight.
NICE_JAUNDICE = "https://www.nice.org.uk/guidance/cg98/chapter/Recommendations"
NHS_SUN = "https://www.nhs.uk/live-well/seasonal-health/sunscreen-and-sun-safety/"
# Added to the same card later on 3 Dec 2026 (owner: "common myths on home remedies ... advice with evidence"); every
# row now shows its own source links. All read on 3 Dec 2026:
# - MyHEALTH jaundice page (the address the card links to; read via web.archive.org snapshot 25 Mar 2025).
# - NHS 'Drinks and cups for babies and young children': fully breastfed babies need no water until they've started
#   solid foods; goats' and sheep's milk are not suitable as a main drink under 1 year (like cows' milk, not enough
#   iron and other nutrients); pasteurised from 1 year.
# - NHS 'Foods to avoid giving babies and young children' (reviewed 18 Feb 2026): honey can contain bacteria that
#   produce toxins in a baby's intestines -> infant botulism, a very serious illness; no honey until over 1 year.
# - KKM Perinatal Care Manual (t3.PCM) Table 5.12 harmful practices: bathing a jaundiced baby in herbs (hides the
#   jaundice; G6PD reaction) and goat's milk for a jaundiced baby (already on newborn-care 'trad' tab since 26 Nov).
# - NCCIH 'In the News: Berberine' (US NIH, last updated June 2023, public domain): berberine is found in goldthread
#   (coptis) and other plants; pregnant or breastfeeding people should not use it; should not be given to infants;
#   can cause or worsen jaundice in newborns and could lead to kernicterus.
# - Yeung CY et al., Biology of the Neonate 1990 (PMID 2223915, abstract via Europe PMC): 'Chuen-Lin' (Coptis),
#   consumed by 28-51% of Chinese infants, displaced bilirubin from serum protein binding; use in the perinatal
#   period must be strongly discouraged.
# NOT used: 'mum must avoid turmeric / ginger / yellow food' - only parenting blogs call it a myth, no official source.
MYH_JAUNDICE = "http://www.myhealth.gov.my/kekuningan-pada-bayi-baru-lahir/"
NHS_DRINKS = "https://www.nhs.uk/baby/weaning-and-feeding/drinks-and-cups-for-babies-and-young-children/"
NHS_HONEY = "https://www.nhs.uk/baby/weaning-and-feeding/foods-to-avoid-giving-babies-and-young-children/"
NIH_BERBERINE = "https://www.nccih.nih.gov/health/in-the-news-berberine"
CHUENLIN_1990 = "https://pubmed.ncbi.nlm.nih.gov/2223915/"
# Pantang 'Myths & facts' tab (3 Dec 2026, owner: "Yes, pantang next"). All read on 3 Dec 2026:
# - Families for Life (Singapore Ministry of Social and Family Development) 'Confinement Practices and Myths', by
#   Drs Tan Thiam Chye, Tan Kim Teng, Tan Heng Hao, Tee Chee Seng John, KK Women's and Children's Hospital (from 'The New
#   Art and Science of Pregnancy and Childbirth', 2008): no bathing / ginger-water hair wash - "no basis", bathing
#   "reduces the incidence of skin and wound infections"; Malay warm-water bath good for hygiene, encouraged; plain water -
#   "adequate fluid consumption is advised especially if the mother is breastfeeding", kidneys make more urine in the
#   weeks after birth to remove the fluid gained in pregnancy; fan/air-con - no harm if comfortable, may help prevent heat
#   rash; liver/meat only - nutritional demands high (blood loss, breastfeeding), well-balanced diet; wine/sesame
#   oil/herbs - moderation, alcohol and herbs pass into breast milk and may worsen newborn jaundice; reading/crying -
#   "no scientific logic"; baby blues ~2 weeks; Malay tuku/urut/barut/salai/air akar kayu - never proven scientifically,
#   possible benefit, moderation "to prevent burns and injuries", after a caesarean delay a month for the wound.
# - KKM Perinatal Care Manual (t3.PCM) Table 5.12: harmful = mum cutting down drinks, or vegetables, fruit, chicken, eggs,
#   seafood in pantang; benefit unproven = herbs and jamu for mum.
# - NHS 'Breastfeeding and diet' (reviewed 15 May 2026): no special diet; 5 portions fruit and veg; fibre helps the
#   constipation some women get after a baby; protein (beans, fish, eggs, lean meat); drink plenty of fluids, keep a drink
#   beside you when you breastfeed.
# - NHS 'DVT' (reviewed 30 Apr 2026): risk higher if pregnant or had a baby in the previous 6 weeks; stay active, walk
#   regularly, drink plenty of fluids (DVT more likely if dehydrated).
# - MyGovernment 'Kesihatan Ibu Selepas Bersalin': nurses visit at home after the birth; mum's own klinik check-up a
#   month after.
# - NPRA QUEST3+ product search (name / registration number).
# NOT used (no official source found): cold water / ice drinks, 'no sex for 44 days', bertungku burn case reports.
FFL_CONFINEMENT = "https://familiesforlife.sg/pages/fflparticle/Pregnancy-Confinement-Practices-Myths"
NHS_BF_DIET = "https://www.nhs.uk/baby/breastfeeding-and-bottle-feeding/breastfeeding-and-lifestyle/diet/"
NHS_DVT = "https://www.nhs.uk/conditions/deep-vein-thrombosis-dvt/"
NPRA_SEARCH = "https://quest3plus.bpfk.gov.my/pmo2/index.php"
MYGOV_POSTNATAL = "https://www.malaysia.gov.my/my/personas/ibu-hamil/fasa-selepas-bersalin/kesihatan-ibu-selepas-bersalin"
# Breastfeeding 'Myths & facts' tab (3 Dec 2026, owner: "do the same myths card for breastfeeding"). All read 3 Dec 2026:
# - HSE Ireland 'Breastfeeding: common myths' (reviewed 11 Nov 2025): almost all women can produce enough milk, size and
#   shape of breasts or nipples does not matter; colostrum small amounts perfect for a newborn's tummy; supply and demand,
#   early and frequent feeding + skin-to-skin; breastfeeding should not hurt - positioning/attachment, get help; does not
#   make breasts sag (pregnancy hormones stretch ligaments, ageing; well-fitting bra helps); don't stop with an infection -
#   antibodies pass into milk and stop baby becoming ill; very few medicines can't be taken, most appear in very small
#   amounts, ask GP/pharmacist; WHO: exclusive to 6 months, continue with solids to 2 years and beyond; 1-2 year olds get
#   up to 35-40% of energy from breastfeeding, fatty acids, vitamin A, calcium.
# - HSE Ireland 'Your first breast milk - colostrum': antibodies, prevents infection, laxative effect for first poo, small
#   amount is normal, every drop has great benefits.
# - KKM Perinatal Care Manual (t3.PCM) Table 5.12: throwing away colostrum = harmful.
# - NHS 'Drinks and cups' (NHS_DRINKS): fully breastfed babies need no water until solids; may breastfeed more in hot weather.
# - NHS 'Breastfeeding and diet' (NHS_BF_DIET): no special diet; drink plenty, drink beside you when feeding.
# - NHS 'Sex and contraception after birth' (reviewed 7 Feb 2024): can get pregnant 3 weeks after the birth even if
#   breastfeeding and no period; LAM only while exclusively breastfeeding + baby under 6 months + no periods; stops when
#   baby over 6 months, periods return (even light spotting), breastfeeding less often; expressing may make it less effective.
# - KKM breastfeeding flipchart 'Penyusuan Susu Ibu - Pilihan Terbaik Untuk Bayi Dan Anda' (Unit Pemakanan, JKN Pahang,
#   2021; hosted by KKM's nutrition division, PDF 1.7 MB, last modified 2 Jan 2024; downloaded with the owner's OK and
#   read 3 Dec 2026). Mitos vs fakta pages: early milk is not stale - it contains colostrum needed for growth; mum need not
#   drink milk - breastfeed on demand + balanced diet; right breast food / left breast water - both breasts make foremilk
#   and hindmilk; swollen breasts are not a sign of lots of milk - wrong position/latch or infrequent feeding; small breasts
#   - size doesn't affect production; babies under 6 months on breast milk don't need plain water. Also: colostrum =
#   antibodies, vitamin A, growth factors, laxative (helps prevent jaundice); newborn stomach 20 ml = 4 teaspoons; feed on
#   demand at least 8-12 times incl. night; finish one breast before the other for the hindmilk (rich in nutrients,
#   increases supply).
KKM_BF_FLIPCHART = "https://hq.moh.gov.my/nutrition/wp-content/uploads/2023/12/FLIPCHART-PSI-JKNP-2021-1.pdf"
# Solids 'what doctors say' card (3 Dec 2026, owner: "do the same myths card for solids"):
# - KKM infant feeding guideline + KKM Nota Poket Panduan Diet Kanak-kanak 2026 (already the solids page sources, see
#   content/topics.py notes): start at 6 months (180 days); texture step by step (finely blended -> puree -> mashed ->
#   semi-solid); 6-8 months 2-3 tbsp building to 1/2 cup; no salt, sugar, artificial flavouring, juice or honey before 1;
#   breastfeed to 2 years.
# - KKM Perinatal Care Manual (t3.PCM) Table 5.12: giving food too early (mashed banana, rice porridge, glucose water) harmful.
# - NHS 'Your baby's first solid foods' (reviewed 19 Feb 2026, read 3 Dec 2026): chewing fists, waking in the night, wanting
#   extra milk feeds = normal, not signs of readiness; solids won't make baby more likely to sleep through the night; move
#   from puree to mashed, lumpy, finger foods as soon as they can manage, some start with mashed; allergens from around 6
#   months, 1 at a time, small amounts; choking is different from gagging; always stay with baby; avoid hard foods (whole
#   nuts, raw carrots, apples); iron foods (meat, fish, fortified cereals, dark green veg, beans, lentils); go at baby's
#   pace, stop when they close their mouth / turn away, don't force.
# - NHS 'Foods to avoid giving babies' (NHS_HONEY, reviewed 18 Feb 2026): salt not good for kidneys, no stock cubes or
#   gravy; no sugar, helps prevent tooth decay (incl. honey, juice); whole nuts not under 5, crushed/ground from ~6 months.
# - NHS 'Drinks and cups' (NHS_DRINKS): nothing in a bottle but breast milk, formula or water (no cereals, baby rice);
#   cows'/goats' milk not a main drink under 1 (not enough iron), fine in cooking from 6 months; no juice needed under 12
#   months; sips of water from a cup with meals from 6 months.
# - NHS 'Food allergies in babies' (reviewed 22 Oct 2024): introduce allergens one at a time from ~6 months; delaying
#   peanut and hen's egg beyond 6-12 months may increase allergy risk; eczema/allergy/family history -> GP first.
KKM_INFANT_FEEDING = "https://hq.moh.gov.my/nutrition/wp-content/uploads/2023/12/GP_Baby_Book-1.pdf"
KKM_DIET_KIDS = ("https://hq.moh.gov.my/nutrition/wp-content/uploads/2026/09/"
                 "4.-NOTA-POKET-PANDUAN-DIET-MALAYSIA-UNTUK-KANAK-KANAK-DAN-REMAJA-2026.pdf")
NHS_FIRST_FOODS = "https://www.nhs.uk/baby/weaning-and-feeding/babys-first-solid-foods/"
NHS_ALLERGY = "https://www.nhs.uk/baby/weaning-and-feeding/food-allergies-in-babies-and-young-children/"

# --- Pregnancy 'Myths & facts' tab on healthy-pregnancy.html (3 Dec 2026, owner: "do the same myths card for pregnancy").
# All read 3 Dec 2026. myhealth.gov.my + infosihat.gov.my did not resolve (DNS) and web.archive.org was offline, so no
# MyHEALTH page could be re-read; Malaysian facts come from KKM's Tdap statement + the site's KKM notes in topics.py.
# - Families for Life (Singapore govt) 'Debunking 5 Common Pregnancy Food Myths', by KK Women's and Children's Hospital
#   O&G doctors (Assoc Prof Tan Thiam Chye, Dr Janice Tung): eating for two -> unnecessary weight gain, focus on quality;
#   light-coloured food (bird's nest, tofu, soya) for a fair baby - skin colour is genetic, no clinical evidence for bird's
#   nest, avoiding food groups may miss nutrients; papaya, pineapple, 'cooling' grass jelly / green bananas - "no
#   documented cases of miscarriage from eating these fruits and food", if worried swap for another fruit; herbs and
#   tonics for a more intelligent baby - "no medical and scientific evidence". (Its caffeine line says avoid completely;
#   NHS says limit to 200 mg - NOT used, conflicting.)
FFL_PREG_FOOD_MYTHS = "https://familiesforlife.sg/pages/FFLPArticle/Pregnancy-Food-Myths"
# - HealthHub (Singapore Ministry of Health) 'Myths about pregnancy' (reviewed 16 Nov 2021): flying not harmful in a
#   healthy pregnancy, airport scanners not significant; sex will not physically harm the baby (amniotic sac + thick
#   muscular uterine walls), not advisable with threat of miscarriage/preterm labour or unexplained bleeding, baby not
#   protected from STIs; seafood gives protein, iron, zinc, omega-3 for brain + eye development, avoid high-mercury fish;
#   bump shape / baby's position don't tell the sex - only an ultrasound scan; no need to eat for two - extra 300 kcal/day
#   from 2nd trimester, 450 kcal from 3rd (example 300 kcal snack: 2 slices wholemeal bread, 1 hard-boiled egg, 1 serving
#   low-fat milk); over-eating raises risk of gestational diabetes + high blood pressure; cravings - exact cause unknown,
#   maybe hormonal; giving in to high-calorie cravings too often -> excess weight gain; 3 main meals + 2-3 small snacks;
#   first-trimester miscarriages most commonly due to chromosome abnormalities.
HH_PREG_MYTHS = "https://healthhub.sg/live-healthy/myths-about-pregnancy"
# - HealthXchange (SingHealth), Singapore General Hospital '4 Pregnancy Food Myths Debunked': tofu/soya for fairer babies -
#   "Skin colour is genetic, and no food can change a child's genetic makeup."
SGH_PREG_FOOD_MYTHS = "https://www.healthxchange.sg/pregnancy/during-pregnancy/pregnancy-food-myths-debunked"
# - NHS 'Have a healthy diet in pregnancy' (reviewed 21 Apr 2023): no need to "eat for 2" even with twins or triplets;
#   folic acid supplement; 2 portions of fish a week, 1 oily; no more than 2 oily portions; avoid shark, swordfish, marlin.
NHS_PREG_DIET = "https://www.nhs.uk/pregnancy/keeping-well/have-a-healthy-diet/"
# - NHS 'Foods to avoid in pregnancy' (reviewed 15 Jun 2026): cooked shellfish incl. prawns, crab, squid OK; avoid raw fish
#   and raw shellfish, swordfish, shark, marlin; oily fish max 2 portions a week (pollutants incl. mercury).
NHS_PREG_AVOID = "https://www.nhs.uk/pregnancy/keeping-well/foods-to-avoid/"
# - NHS 'Exercise in pregnancy' (reviewed 24 Sep 2026): exercise is safe for you and your baby; may reduce risk of
#   gestational diabetes and pre-eclampsia; 150 min moderate activity a week (talk but not sing; walking, swimming, yoga);
#   don't start new vigorous activity like running; no sports with a risk of falling or bumping the tummy; later
#   pregnancy avoid lying flat on your back for more than a few minutes.
NHS_PREG_EXERCISE = "https://www.nhs.uk/pregnancy/keeping-well/exercise/"
# - NHS 'Vaccinations in pregnancy' (reviewed 18 Jan 2023): inactivated flu vaccine and whooping cough vaccine recommended
#   in pregnancy; antibodies pass to the baby until their own vaccine; live vaccines such as MMR usually wait until after
#   the birth.
NHS_PREG_VACCINES = "https://www.nhs.uk/pregnancy/keeping-well/vaccinations/"
# - KKM Tdap press statement (already cited on antenatal.html; dates in topics.py notes: free at KKM clinics from
#   26 May 2025, one dose at 28-32 weeks in every pregnancy).
KKM_TDAP = "https://www.moh.gov.my/images/kenyataan-media/2023/KENYATAAN_MEDIA_KKM_28_OGOS_2023_-_VAKSIN_TDAP_UNTUK_IBU_HAMIL.pdf"
# - NHS 'Sex in pregnancy' (nhs.uk/pregnancy/keeping-well/sex/) now 301-redirects to Tommy's (UK pregnancy charity):
#   safe unless your doctor or midwife says not; sex will not hurt the baby; may be advised to avoid penetrative sex with a
#   low-lying placenta, waters broken, several miscarriages; get bleeding checked first; condom if STI risk.
TOMMYS_PREG_SEX = "https://www.tommys.org/pregnancy-information/im-pregnant/sex-pregnancy"
# NOT used (no official page found 3 Dec 2026): raising arms wraps the cord round the neck; durian 'heaty' causes
#   miscarriage (SingHealth durian page has no pregnancy advice); coconut water for a 'clean' baby; urut / lenggang perut.

# --- Newborn care 'Myths & facts' tab (3 Dec 2026, owner: "do the same myths card for newborn care"); replaces the
# 'Traditions' tab. KKM Perinatal Care Manual (t3.PCM) Table 5.12 items as already on the page since 26 Nov (good:
# breastfeeding only + often, rooming-in, coconut oil for cradle cap; harmful: ash / celak mata on the cord, herbal bath
# for jaundice, goat's milk for jaundice, early food incl. glucose water, knitted cap with cradle cap, irritating things on
# the skin or a heated object on the tummy / scrotum after a bath, washing eyes with breast milk; benefit unproven: gripe
# water); PCM cord care: no dressing / binding, drops off in 1-2 weeks. All web pages below read 3 Dec 2026:
# - NHS 'Washing and bathing your baby' (reviewed 23 Jul 2024): only wash around the cord if dirty with pee or poo - cotton
#   wool and warm water, gently pat dry.
NHS_BATH = "https://www.nhs.uk/baby/caring-for-a-newborn/washing-and-bathing-your-baby/"
# - NHS 'Cradle cap' (reviewed 3 Oct 2025): harmless, usually goes in a few months; emollient or coconut oil to loosen
#   scales, soft brush, baby shampoo; not olive oil (may not suit skin) or peanut oil; don't pick crusts (infection).
NHS_CRADLE_CAP = "https://www.nhs.uk/conditions/cradle-cap/"
# - NHS 'Colic' (reviewed 26 Apr 2022): usually stops by 3-4 months; anti-colic drops, herbal or probiotic supplements "not
#   recommended and there's no evidence they help"; hold/cuddle, upright during feeds, rock, warm bath, white noise.
NHS_COLIC = "https://www.nhs.uk/conditions/colic/"
# - NHS 'SIDS' (t4.SIDS above; reviewed 25 Nov 2025): always on the back, feet-to-foot; own cot in your room 6 months; no
#   pillows, duvets, bumpers, loose blankets, soft toys or anything to keep the baby in place like pods or nests.
# - NHS 'Flat head syndrome' (reviewed 16 Jan 2026): doesn't affect the brain or development; tummy time while awake and
#   watched; vary head position while carrying or feeding; never change the back-to-sleep position.
NHS_FLAT_HEAD = "https://www.nhs.uk/conditions/plagiocephaly-brachycephaly/"
# - Queensland Health 'Hip dysplasia' feature (updated 12 Jul 2024): wrapping, swaddling or carrying that pulls the legs
#   down or straight strains the hip; legs loose, splayed out in the 'M' or 'froggie' position; same for slings/carriers.
QLD_HIPS = "https://www.health.qld.gov.au/newsroom/features/what-is-hip-dysplasia-prevention-treatment-symptoms-baby-child"
# - Raising Children Network (Australian Government funded) 'Hip dysplasia': DDH can be caused by wrapping legs too
#   tightly so they're straight and can't move; keep legs loose so hips and knees can bend.
RC_DDH = "https://raisingchildren.net.au/guides/a-z-health-reference/hip-dysplasia"
# - Pregnancy, Birth and Baby (healthdirect, Australian Government) 'Swaddling your baby' (reviewed May 2026): stop
#   swaddling as soon as the baby shows signs of trying to roll onto their tummy.
PBB_SWADDLE = "https://www.pregnancybirthbaby.org.au/swaddling-your-baby"
# - Pregnancy, Birth and Baby 'Common myths about babies' (reviewed Jan 2024): "You cannot spoil a young baby" - crying is
#   communication; no honey under 12 months (botulism), no dummies coated in food or drink.
PBB_MYTHS = "https://www.pregnancybirthbaby.org.au/babies/daily-care/common-myths-about-babies"
# - Raising Children 'Can you spoil a baby?': "No!" - cold, hungry, dirty nappy, pain or needs comfort; consistent response
#   helps baby become secure and confident; OK to ask for help and have a break.
RC_SPOIL = "https://raisingchildren.net.au/newborns/connecting-communicating/bonding/can-you-spoil-a-baby"
# - AAP sounds / hiccups and NHS sticky eye, drinks, honey, NICE jaundice: see their notes above.
# NOT used: coin or binder on an umbilical hernia (NHS hernia page silent); spring cradles / buaian (no KKM notice found);
#   shaving the head for thicker hair; celak on the eyes; minyak angin on the tummy (not named in any source).

# --- Baby health 'Myths & facts' tab on baby-health.html (3 Dec 2026, owner: "do the same myths card for baby health").
# All read 3 Dec 2026:
# - NHS 'High temperature (fever) in children' (reviewed 3 Jan 2024): natural response to fighting infections; do not
#   undress or sponge down to cool; do not cover in too many clothes or bedclothes; no paracetamol under 2 months; digital
#   thermometer inside the top of the armpit.
NHS_FEVER = "https://www.nhs.uk/conditions/fever-in-children/"
# - NHS 'Febrile seizures' (reviewed 26 Nov 2026): unlikely to harm or cause long-term effects; do not hold the child in
#   place; do not put anything in the mouth; do not cool with cold water; after it ends check breathing, recovery position;
#   first one needs a hospital check; "You cannot prevent febrile seizures" - paracetamol/ibuprofen will not prevent them.
NHS_FEBRILE = "https://www.nhs.uk/conditions/febrile-seizures/"
# - NHS 'Baby teething symptoms' (reviewed 14 May 2026): "Some people think that teething causes symptoms such as diarrhoea,
#   but there's no evidence to support this." + Pregnancy, Birth and Baby myths (PBB_MYTHS): teething can cause a mild
#   fever of up to 38C; higher may indicate an infection, teething usually 6-24 months when babies are prone to infections;
#   baby walkers can be dangerous, can delay walking, not recommended in Australia; tummy play helps muscles for crawling
#   and sitting.
NHS_TEETHING_SYMPTOMS = "https://www.nhs.uk/baby/babys-development/teething/baby-teething-symptoms/"
# - NHS 'Common cold' (reviewed 22 Mar 2024): better in about 1-2 weeks; antibiotics not recommended for colds - won't
#   relieve symptoms or speed recovery; colds are caused by viruses.
NHS_COLD = "https://www.nhs.uk/conditions/common-cold/"
# - NHS 'Antibiotics' (reviewed 11 Nov 2022): don't work for viral infections such as colds, flu and most coughs; taking
#   them when not needed can mean they won't work in future (resistance).
NHS_ANTIBIOTICS = "https://www.nhs.uk/medicines/antibiotics/"
# - JKN Perlis (KKM) 'Kesan ubat batuk kepada kanak-kanak' (t3.COUGH_KKM): per the US FDA, cough and cold medicines should
#   not be given under age 2 - serious adverse effects, possibly death, mainly from respiratory depression; KKM requires a
#   safety warning on the label and insert of oral liquids with antihistamines, antitussives and decongestants;
#   alternatives: saline nose drops/spray, mist humidifier, bulb syringe, frequent drinks; measure doses with a syringe
#   (cups, spoons less accurate); don't share cough medicine between children; pharmacy call centre 1800-88-6722.
# - NHS 'Diarrhoea and vomiting' (reviewed 21 Dec 2023): carry on breast or bottle feeding, small feeds more often if being
#   sick; formula/solids babies small sips of water between feeds; don't make formula weaker; no fruit juice or fizzy
#   drinks; GP if child stops feeding or under-5 has signs of dehydration such as fewer wet nappies.
NHS_DV = "https://www.nhs.uk/conditions/diarrhoea-and-vomiting/"
# - NHS 'Nappy rash' (reviewed 28 Aug 2026): do not use talcum powder or antiseptic creams or lotions; change wet or dirty
#   nappies as soon as possible; water or fragrance-free, alcohol-free wipes; leave nappies off when possible; pharmacist
#   may suggest a thin layer of barrier cream at each change.
NHS_NAPPY_RASH = "https://www.nhs.uk/baby/caring-for-a-newborn/nappy-rash/"
# - NHS 'MMR vaccine' (reviewed 8 Mar 2024): "Research has shown there is no link between the MMR vaccine and autism."
NHS_MMR = "https://www.nhs.uk/vaccinations/mmr-vaccine/"
# NOT used: amber teething necklaces (no official page read today; the Teething tab already says never tie anything round
#   the neck); bawang merah / leaves on the head for fever; fever patches; vaccines with a mild cold (NHS page 404).

# --- Illnesses 'Myths & facts' tab on illnesses.html (3 Dec 2026, owner: "do the same myths card for illnesses").
# All read 3 Dec 2026:
# - WHO 'Dengue and severe dengue' fact sheet (t3.DENGUE_WHO): no specific treatment; pain managed with paracetamol;
#   NSAIDs such as ibuprofen and aspirin avoided (bleeding risk); "Individuals who are infected for the second time are at
#   greater risk of severe dengue"; severe symptoms "often come after the fever has gone away" - severe abdominal pain,
#   persistent vomiting, rapid breathing, bleeding gums or nose, fatigue, restlessness, blood in vomit or stool, very
#   thirsty, pale and cold skin; rest; remove breeding sites. KKM dengue home-care leaflet (t3.DENGUE_KKM) as already
#   summarised on the Dengue tab (read 26 Nov 2026).
# - JKN Sarawak (KKM) HFMD FAQ (t3.HFMD_FAQ): Q7 no medicine kills the virus, treatment for fever and mouth pain only,
#   keep drinking, heals in 7-10 days; Q11 can get HFMD again - many enteroviruses; Q13 no medicine or vaccine prevents
#   it; Q14 soap and water after toilet/nappies/blisters, don't share towels, spoons, cups; clean toys/floors/toilets with
#   chlorine solution or soap and water; Q15 hand rubs with 75% ethanol (and 0.5% chlorhexidine in 70% isopropanol) do
#   NOT kill EV71 - washing with soap and water is effective.
# - NHS 'Diarrhoea and vomiting' (NHS_DV above): do not give children under 12 medicine to stop diarrhoea (loperamide);
#   eat when you feel able to - may help to avoid fatty or spicy food; carry on breast or bottle feeding; no fruit juice
#   or fizzy drinks; ORS. NHS 'Antibiotics' (NHS_ANTIBIOTICS above): don't work for viral infections.
# - NHS 'Chickenpox' (reviewed 31 Jan 2025): bathe in cool water and pat the skin dry (do not rub); cut nails, socks on
#   hands at night; scratching can cause scarring; no ibuprofen unless a doctor says - may cause serious skin infections;
#   stay off school/nursery until all spots have scabbed, usually 5 days after they appeared; keep away from newborns and
#   anyone pregnant.
NHS_CHICKENPOX = "https://www.nhs.uk/conditions/chickenpox/"
# NOT used: papaya-leaf juice for dengue platelets (trials mixed; no KKM statement found); cold drinks or ice cream cause
#   coughs and colds (no official page addresses it directly); food rules during chickenpox.

# --- Child safety 'Myths & facts' tab on safety.html (3 Dec 2026, owner: "do the same myths card for safety. do all").
# All read 3 Dec 2026:
# - Pregnancy, Birth and Baby (healthdirect, Australian Government) 'Car safety for babies' (last reviewed Sep 2023): never
#   leave your baby or child unattended in a car - temperature can climb to dangerous levels, heatstroke, dehydration and
#   organ damage "within minutes, even on cool days". NB the same page allows an under-1 on an adult's lap in the back of a
#   taxi "if you have no choice" (Australian rule) - so no 'holding baby on your lap' row.
PBB_CAR = "https://www.pregnancybirthbaby.org.au/parenting-and-family/family-safety/car-safety-for-babies"
# - Better Health Channel (Victorian Government) 'Child safety in the car' (reviewed 3 Sep 2024): never leave a baby or child
#   alone in a car, even in mild weather; dangerous to leave children unattended "even for a short time".
BH_CAR = "https://www.betterhealth.vic.gov.au/health/healthyliving/child-safety-in-the-car"
# - NHS SIDS (t4.SIDS, reviewed 25 Nov 2025): ok to fall asleep in a car seat while travelling, take the baby out as soon
#   as you get to where you're going.
# - NHS 'Baby and toddler safety' (reviewed 19 Feb 2026): car seats and bouncing cradles on the floor, not a table or
#   worktop; babies can drown in 5 cm of water, often silent; stay the whole time even with an older sibling in the bath;
#   a bath seat is not a safety device; empty the bath; button batteries cause severe internal burns if swallowed; magnets
#   can stick together in the intestines; medicines (paracetamol, ibuprofen) the most common cause of hospital admissions
#   for poisoning in under-5s - lock away or high up out of reach and sight; cleaning products high up; blind and curtain
#   cords tied up out of reach.
NHS_SAFETY = "https://www.nhs.uk/baby/first-aid-and-safety/safety/baby-and-toddler-safety/"
# - NHS 'Burns and scalds' (reviewed 31 Mar 2026): cool running water 20 minutes, within 3 hours; remove clothing or
#   jewellery near it but not anything stuck; cling film laid over, not wrapped; "do not put any creams, oils or butter";
#   999/A&E if very large or deep, on face, genitals or bottom, or caused by acid/chemical or electricity.
NHS_BURNS = "https://www.nhs.uk/conditions/burns-and-scalds/"
# - NHS 'Nosebleed' (reviewed 5 Dec 2023): sit down, lean forward, head tilted forward, mouth open; pinch just above the
#   nostrils 10-15 minutes; GP if it lasts longer than 10-15 minutes.
NHS_NOSEBLEED = "https://www.nhs.uk/conditions/nosebleed/"
# - NHS 'Poisoning' (reviewed 12 Jun 2025): 999/A&E if a child may have swallowed something harmful, or not sure; "do not try
#   to make someone sick ... they could choke and stop breathing"; "do not give the person anything to eat or drink"; take
#   the packaging to show doctors.
NHS_POISONING = "https://www.nhs.uk/conditions/poisoning/"
# - NHS 'How to stop a child from choking' (reviewed 28 Oct 2024): remove it only if you can see it; "Don't poke blindly or
#   repeatedly with your fingers" - could push it further in.
NHS_CHOKING = "https://www.nhs.uk/baby/first-aid-and-safety/first-aid/how-to-stop-a-child-from-choking/"
# - NHS 'Head injury and concussion' (reviewed 29 May 2025): "you or your child do not need to stay awake if you're tired";
#   an adult stays with them at least the first 24 hours; 999 if cannot stay awake or keep eyes open, fit, fell more than
#   1 metre or 5 stairs, clear fluid from ears or nose, under 1 with a bruise, swelling or large cut on the head (and more);
#   urgent advice (111) if being sick or dizzy.
NHS_HEAD_INJURY = "https://www.nhs.uk/conditions/head-injury-and-concussion/"
# - JPJ Child Restraint System FAQ: compulsory for every child passenger under 12, under 36 kg and under 136 cm.
JPJ_CRS = "https://www.jpj.gov.my/en/child-restraint-system-crs/"
# NOT used: holding a baby on your lap in the car (no Malaysian page says it; the Australian govt page allows it in a taxi
#   with no choice); toothpaste / kicap / ice on burns (current NHS page names only creams, oils and butter); a key or
#   cold spoon on the neck for a nosebleed.

# --- Vaccines 'Myths & facts' card on vaccines.html (3 Dec 2026, owner: "do all"). The page has no tabs, so the card is a
# section with id="myths". All read 3 Dec 2026:
# - NHS 'Why vaccination is important and the safest way to protect yourself' (reviewed 28 Mar 2023; review was due 28 Mar
#   2026, still live): do not overload or weaken the immune system - several vaccines at a time is safe and means fewer
#   injections; do not cause autism - no evidence of a link between MMR and autism; much safer to learn through vaccination
#   than by catching the disease; measles and diphtheria reduced to very few cases since vaccines; if people stop, diseases
#   can quickly spread again - measles and mumps reappearing in England; protects babies too young to be vaccinated and
#   people too ill; rigorous safety testing and monitoring; pork gelatine: "some faith group leaders have stated the use
#   of gelatine in vaccines is acceptable".
NHS_WHY_VAX = "https://www.nhs.uk/vaccinations/why-vaccination-is-important-and-the-safest-way-to-protect-yourself/"
# - healthdirect (Australian Government) 'Immunisation and vaccinations for your child' (last reviewed Jul 2025): minor
#   illness without fever - can be safely vaccinated; major illness or fever of 38.5C or higher - reschedule; safe to give
#   more than one vaccine in a single injection and several at one time; side effects usually mild and short-lasting; "no
#   recommendation to give your child paracetamol routinely before every vaccination, 'just in case'"; pain or fever after -
#   ask your doctor about paracetamol; continue breastfeeding - ask the nurse how to position yourselves to feed during it.
HD_VAX = "https://www.healthdirect.gov.au/immunisation-and-vaccinations-for-your-child"
# - Jabatan Mufti Wilayah Persekutuan, Irsyad Hukum / Irsyad al-Fatwa 30 'Hukum vaksin daripada perspektif Islam' (12 Jun
#   2015): a vaccine made from halal, clean and pure materials is permissible (harus) - prevention before an outbreak is
#   allowed; KKM and JAKIM: rumours of haram ingredients spread by irresponsible people expose children to dangerous
#   infections; KKM programme free in government clinics; side effects usually mild (fever, soreness) and monitored by the
#   NPRA / KKM in all medical facilities; "a vaccine is no longer a choice but a necessity of the general public". It also
#   records the 2008 Muzakarah ruling that BioThrax and RotaTeq (swine elements, alternatives exist) are NOT permissible -
#   so the card does not say every vaccine is halal; the row is marked 'info', not 'myth'.
MUFTI_VAX_EN = "https://muftiwp.gov.my/en/artikel/irsyad-fatwa/irsyad-fatwa-umum-cat/2069-30"
MUFTI_VAX_MS = "https://www.muftiwp.gov.my/ms/artikel/irsyad-hukum/umum/2069-30"
# NOT used: missed doses mean starting again (no official page read today says so); breastfed babies don't need vaccines.

# --- Birth 'Myths & facts' tab on birth.html (3 Dec 2026, owner: "do all"). All NHS, read 3 Dec 2026:
# - 'Inducing labour' (reviewed 1 Nov 2023): "There are no proven ways of starting your labour yourself at home" - hot baths,
#   certain food or drinks, sex, herbal supplements: no evidence; no safety information on herbal supplements, could be
#   harmful; induction offered if no labour by 41 weeks (higher risk of stillbirth or problems for the baby); membrane
#   sweep usually offered after 39 weeks.
NHS_INDUCE = "https://www.nhs.uk/pregnancy/labour-and-birth/inducing-labour/"
# - 'Pain relief in labour' (reviewed 13 Mar 2023): epidural numbs the nerves, should not make you sick or drowsy; can
#   prolong the second stage - forceps/ventouse more likely; waiting longer before pushing reduces that; "Your back might be
#   a bit sore for a day or two, but epidurals do not cause long-term backache"; gas and air won't remove all the pain,
#   you control it; pethidine/diamorphine too close to delivery may affect the baby's breathing - a reversing medicine is
#   given.
NHS_PAIN_RELIEF = "https://www.nhs.uk/pregnancy/labour-and-birth/pain-relief-in-labour/"
# - 'Side effects of an epidural' (reviewed 1 Feb 2023): usually safe; low blood pressure, bladder, itch, headache, rare
#   nerve damage; discuss with the anaesthetist first.
NHS_EPIDURAL_SE = "https://www.nhs.uk/tests-and-treatments/epidural/side-effects/"
# - 'Caesarean section' (reviewed 4 Jan 2023): one caesarean "does not necessarily mean" future babies must be born that way;
#   most women can safely have a vaginal delivery next time (VBAC) with extra monitoring; some advised another caesarean.
NHS_CS = "https://www.nhs.uk/tests-and-treatments/caesarean-section/"
# - 'Signs that labour has begun' (reviewed 9 Nov 2023): waters likely to break during labour but can break before; the
#   show comes away just before labour or in early labour.
NHS_LABOUR_SIGNS = "https://www.nhs.uk/pregnancy/labour-and-birth/signs-of-labour/signs-that-labour-has-begun/"
# - 'The stages of labour and birth' (reviewed 2 May 2023): latent stage - eat and drink for energy; stay upright and gently
#   active (helps the baby move down and the cervix dilate); breathing exercises, massage, warm bath or shower may ease
#   pain; established labour - walk around or any comfortable position.
NHS_LABOUR_STAGES = "https://www.nhs.uk/pregnancy/labour-and-birth/what-happens/the-stages-of-labour-and-birth/"
# NOT used: air selusuh / minyak selusuh (a religious and cultural practice; no official health page addresses it - the
#   card names only foods, jamu and herbs, which NHS covers); 'a small woman can't give birth normally'; squatting rules.

# --- Recovery 'Myths & facts' tab on recovery.html (3 Dec 2026, owner: "do all"). Pantang beliefs stay on pantang.html.
# All NHS, read 3 Dec 2026:
# - 'Your body after the birth' (reviewed 25 Apr 2024): can get pregnant 3 weeks after the birth even if breastfeeding and
#   no period yet - contraception within 21 days; "very unlikely you'll break" stitches - tissue pad, don't strain; eat
#   fruit, veg, wholegrains, drink water; quite common to leak a bit of pee - pelvic floor exercises, tell the GP at the
#   postnatal check, may refer to a physio; bleeding redder and heavier when breastfeeding (womb contracts), cramps; large
#   clots - tell your midwife, may need treatment.
NHS_BODY_AFTER = "https://www.nhs.uk/pregnancy/labour-and-birth/your-body/"
# - 'Your post-pregnancy body' (reviewed 20 Jul 2026): stomach muscles commonly separate (about 2 finger widths), usually
#   back to normal by 8 weeks; avoid sit-ups, planks and high-impact exercise to start with, heavy lifting and straining;
#   pelvic floor and deep stomach exercises, posture; build up to 10 repeats at least 3 times a day.
NHS_POST_BODY = "https://www.nhs.uk/baby/support-and-services/your-post-pregnancy-body/"
# - 'Caesarean section: recovery' (reviewed 4 Jan 2023): out of bed and moving as soon as possible; daily walk to reduce
#   the risk of blood clots, don't overexert; can hold and carry your baby; driving, exercising, carrying anything heavier
#   than your baby and sex - when you feel able, may not be for 6 weeks or so.
NHS_CS_RECOVERY = "https://www.nhs.uk/tests-and-treatments/caesarean-section/recovery/"
# NOT used: 'bleeding must last exactly 40/44 days' (nifas is a religious ruling - left to the Pantang page's own wording);
#   hair loss after birth (not on the pages read today).

# --- Feelings 'Myths & facts' card on feelings.html (3 Dec 2026, owner: "do all"). No tabs on the page: section id="myths".
# Read 3 Dec 2026:
# - NHS 'Postnatal depression' (reviewed 18 Mar 2026): common, usually gets better with treatment; symptoms incl. feeling
#   guilty or worthless or a bad parent; can begin in pregnancy, soon after birth or up to a year after; baby blues usually
#   go within 2 weeks - get help if it continues, gets worse or you're struggling; fathers and partners can also have
#   depression; fear the baby will be taken away "is very rare"; causes not known - stress, lack of sleep, hormonal changes
#   may be involved; talking therapies, antidepressants - "Many antidepressants are safe to use while breastfeeding"; usually
#   better in 3-6 months; Do: talk, ask for practical help, short daily walk, sleep and rest, things you enjoy.
NHS_PND = "https://www.nhs.uk/mental-health/conditions/post-natal-depression/overview/"
# - NHS 'Postpartum psychosis' (reviewed 18 Oct 2023): about 1 in 1,000 mothers; serious illness, medical emergency; usually
#   starts suddenly in the first 2 weeks; hallucinations, delusions, manic/low or rapidly changing mood, very confused;
#   most make a full recovery with the right treatment.
NHS_PSYCHOSIS = "https://www.nhs.uk/mental-health/conditions/post-partum-psychosis/"
# NOT used: meroyan as spirit disturbance (gangguan) - no official health page addresses that belief; the card describes
#   the symptoms medically instead, without naming or judging the belief.

# --- Fertility 'Myths & facts' card on fertility.html (3 Dec 2026, owner: "do all"). No tabs: section id="myths".
# All NHS, read 3 Dec 2026:
# - 'Trying to get pregnant' (reviewed 2 Jun 2026): 39 or under, sex without contraception every 2-3 days - likely pregnant
#   within a year; more likely around ovulation, about 14 days before the next period; vitamins incl. vitamin D and folic
#   acid, stop smoking, no alcohol, healthy diet, weight too low or too high can make it harder; MMR first; STI tests if
#   needed; see a GP if you or your partner take prescribed/over-the-counter medicine or any herbal remedies; don't stop
#   prescribed medicine before talking to the GP; GP may refer you and your partner for tests.
NHS_TTC = "https://www.nhs.uk/pregnancy/trying-for-a-baby/trying-to-get-pregnant/"
# - 'Periods and fertility in the menstrual cycle' (reviewed 5 Jan 2023): sperm can survive in the fallopian tubes up to 7 days.
NHS_FERTILE_CYCLE = "https://www.nhs.uk/conditions/periods/fertility-in-the-menstrual-cycle/"
# - 'Infertility' (reviewed 9 Aug 2023): more than 8 out of 10 couples (woman under 40) conceive naturally within a year with
#   regular sex every 2 or 3 days; see a GP after a year; women 36 and over, or aware of a fertility problem, sooner.
NHS_INFERTILITY = "https://www.nhs.uk/conditions/infertility/"
# - 'Infertility: causes': causes in women and in men; common male cause poor-quality semen (low count, poor movement,
#   abnormal shape); scrotal temperature linked to reduced semen quality "but it's uncertain whether wearing loose-fitting
#   underwear improves fertility"; long-term/high-dose NSAIDs can make it harder to conceive; fertility declines with age.
NHS_INF_CAUSES = "https://www.nhs.uk/conditions/infertility/causes/"
# NOT used: lying with legs raised after sex; 'you can't get pregnant during your period' (not stated on the pages read);
#   makjun / traditional fertility tonics by name.

# --- Growth 'Myths & facts' tab on growth.html (3 Dec 2026, owner: "do all"). Read 3 Dec 2026:
# - NHS 'Baby height and weight' (reviewed 20 Sep 2023): normal to lose some weight in the first few days; weighed in the
#   first 2 weeks; most at or above birthweight by 3 weeks; midwife/health visitor supports if a large loss or not regained
#   by 3 weeks; may go up or down 1 centile line, less common to cross 2 - talk to a health visitor; "All babies are
#   different" - chart won't look like another baby's, even a sibling's; growth recorded in the red book.
NHS_BABY_WEIGHT = "https://www.nhs.uk/baby/babys-development/height-weight-and-reviews/baby-height-and-weight/"
# - NHS 'Help your baby learn to talk' (reviewed 26 Apr 2023): dummy only at sleep time - hard to learn to talk with a
#   dummy in; stop by 12 months; limit daily TV - playing and stories more helpful; more than one language can be an
#   advantage - talk in whatever language feels comfortable, one parent one language, children adapt very well; worried
#   about speech - GP/health visitor, referral to speech and language therapy.
NHS_TALK = "https://www.nhs.uk/baby/babys-development/play-and-learning/help-your-baby-learn-to-talk/"
# - WHO news release 24 Apr 2019, 'To grow up healthy, children need to sit less and play more' (under-5 guidelines):
#   infants under 1 - active several times a day, floor play, at least 30 minutes tummy time for those not yet mobile; not
#   restrained more than 1 hour at a time (prams, high chairs, carriers); screen time not recommended; reading and
#   storytelling with a caregiver encouraged. 1-2 years - for 1-year-olds sedentary screen time not recommended; age 2 no
#   more than 1 hour, less is better.
WHO_UNDER5 = "https://www.who.int/news/item/24-04-2019-to-grow-up-healthy-children-need-to-sit-less-and-play-more"
# NOT used: 'a chubby baby is a healthy baby' (no page read today addresses it for under-2s); bow legs / standing early
#   (NHS bow-legs page 404); 'boys talk later' (CDC page refused the fetch today).
HSE_BF_MYTHS = "https://www.hse.ie/babies-children/breastfeeding/a-good-start/common-myths/"
HSE_COLOSTRUM = "https://www2.hse.ie/babies-children/breastfeeding/a-good-start/your-first-breast-milk-or-colostrum/"
NHS_CONTRACEPTION = "https://www.nhs.uk/baby/support-and-services/sex-and-contraception-after-birth/"
# Child health record book (klinik.html, 3 Dec 2026): MyGovernment "Child Health Record Book" (updated 16 Mar 2026,
# reference: Ministry of Health Malaysia) - every baby born in Malaysia gets one; MOH's official record of growth,
# development and immunisation from birth to 6 years; bring it to every klinik/hospital visit (government or private);
# contents list; check-up schedule table (0-6 m monthly, 6-12 m every 2 months, 1-<2 y every 3 months, 2-4 y every
# 6 months, 5-6 y once a year, with activities). The page's own 6-12 m row repeats "medical officer check-up at 1 month"
# - left out here as a slip. Download link on that page = the girls' edition PDF (29.5 MB, last modified 31 May 2023);
# a boys' file at the same address (-lelaki) returned 404.
RECORD_BOOK = "https://www.malaysia.gov.my/en/personas/parents-to-babies-and-children-0-6-years-old/membesarkan-anak/child-health-record-book"
RECORD_BOOK_PDF = ("https://hq.moh.gov.my/bpkk/images/3.Penerbitan/2.Orang_Awam/8.Kesihatan_Kanak_Kanak/2.PDF/"
                   "12_rekod_kesihatan_bayi_dan_kanak-kanak_0-6_tahun_-perempuan.pdf")
# (age EN, age MS, how often EN, how often MS, [(activity EN, activity MS)])
CHECKUPS = [
    ("0-6 months", "0-6 bulan", "Every month", "Setiap bulan", [
        ("Doctor's check at 1 month", "Pemeriksaan doktor pada umur 1 bulan"),
        ("Growth and development check", "Pemeriksaan tumbesaran dan perkembangan"),
        ("Vaccines", "Imunisasi"),
        ("Breastfeeding advice", "Nasihat penyusuan susu ibu"),
        ("Early guidance for parents", "Bimbingan awal untuk ibu bapa")]),
    ("6-12 months", "6-12 bulan", "Every 2 months", "Setiap 2 bulan", [
        ("Growth and development check", "Pemeriksaan tumbesaran dan perkembangan"),
        ("Vaccines", "Imunisasi"),
        ("Breastfeeding advice", "Nasihat penyusuan susu ibu"),
        ("Early guidance and counselling", "Bimbingan awal dan kaunseling")]),
    ("1 to under 2 years", "1 hingga bawah 2 tahun", "Every 3 months", "Setiap 3 bulan", [
        ("Doctor's check at 18 months", "Pemeriksaan doktor pada umur 18 bulan"),
        ("Dental check at 18 months", "Pemeriksaan gigi pada umur 18 bulan"),
        ("Growth and development check", "Pemeriksaan tumbesaran dan perkembangan"),
        ("Behaviour development screening (M-CHAT, early signs of autism) at 18 months",
         "Saringan perkembangan tingkah laku (M-CHAT, tanda awal autisme) pada umur 18 bulan"),
        ("More vaccines", "Imunisasi tambahan"),
        ("Food and breastfeeding advice", "Nasihat pemakanan dan penyusuan"),
        ("Early guidance and counselling", "Bimbingan awal dan kaunseling")]),
    ("2-4 years", "2-4 tahun", "Every 6 months", "Setiap 6 bulan", [
        ("Doctor's check at 4 years", "Pemeriksaan doktor pada umur 4 tahun"),
        ("Eye check", "Pemeriksaan penglihatan"),
        ("Dental check at 3 and 4 years", "Pemeriksaan gigi pada umur 3 dan 4 tahun"),
        ("Growth and development check", "Pemeriksaan tumbesaran dan perkembangan"),
        ("Behaviour development screening (M-CHAT) at 2 and 3 years", "Saringan perkembangan tingkah laku (M-CHAT) pada umur 2 dan 3 tahun"),
        ("Food advice", "Nasihat pemakanan"),
        ("Early guidance and counselling", "Bimbingan awal dan kaunseling")]),
    ("5-6 years", "5-6 tahun", "Once a year", "Setahun sekali", [
        ("Growth and development check", "Pemeriksaan tumbesaran dan perkembangan"),
        ("Food advice", "Nasihat pemakanan")]),
]

# ---- Late talking page (speech.html, 9 Dec 2026, owner: "Do the speech-delay page"). All read 9 Dec 2026.
# The KKM MyHEALTH portal (myhealth.gov.my / myhealth.moh.gov.my) did not load that day, and its web-archive copies
# had no article text, so KKM's advice is taken from the MyGOV pages below (MyGOV cites "Portal MyHealth").
# - MyGOV 'Kesihatan Bayi dan Kanak-kanak' (KKM): "Bawa anak anda klinik berhampiran sekiranya berlaku kelewatan
#   perkembangan." KKM services: saringan perkembangan di Klinik Kesihatan; Program Intervensi Awal untuk bayi dan
#   kanak-kanak berisiko; rujukan kepada pakar perubatan keluarga, pakar pediatrik, terapi carakerja, fisioterapi, terapi
#   pertuturan; kaunseling dan bimbingan kepada ibu bapa. Preschool health checks include pendengaran (hearing).
MYGOV_CHILD = "https://www.malaysia.gov.my/my/categories/kesihatan/kesihatan-bayi-dan-kanak-kanak"
# - MyGOV 'Kesihatan OKU' (KKM rehabilitation services): "Terapi pertuturan - Untuk masalah komunikasi, bahasa dan
#   pertuturan"; services at Klinik Kesihatan with physio and occupational therapy units, district and specialist hospitals
#   (e.g. Hospital Rehabilitasi Cheras), and rehabilitation specialist clinics in the KKM hospital network. The page does
#   not say speech therapy itself is at klinik kesihatan, so the guide only says the klinik refers.
MYGOV_OKU = "https://www.malaysia.gov.my/my/categories/kesihatan/kesihatan-oku"
# - MyGOV 'Community-Based Rehabilitation Programme (PDK)': JKM with local communities, for all categories of OKU,
#   particularly children and adolescents; activities include language development; parents apply through the voluntary
#   welfare organisation (PSK) running the PDK centre near their home. No fee stated - the guide says nothing about cost.
MYGOV_PDK_EN = "https://www.malaysia.gov.my/en/categories/aid-welfare-and-assistance/welfare-institution/community-based-rehabilitation-programme-pdk"
MYGOV_PDK_MS = "https://www.malaysia.gov.my/my/categories/bantuan-kebajikan--kemudahan/institusi-kebajikan/program-pemulihan-dalam-komuniti-pdk"
# - healthdirect (Australian Government), 'Speech development in children' (last reviewed March 2026): 1-4 months cry and
#   coo; 4-8 months babble and copy sounds; around 12 months often first words like 'mama' or 'dada'; 18 months to 2 years
#   about 50 words and start linking 2 words; 2-3 years short sentences of 2 or 3 words, name common objects, start using
#   'I', 'me', 'he', 'she'; 3-5 years longer, more complex conversations; by 5 years full sentences, lots of why/what/who
#   questions. More than one language at home does not cause speech or language delays. Hearing loss can delay speech;
#   repeated middle ear infections and glue ear are common, treatable causes. See a doctor if: by 12 months not trying to
#   communicate (sounds, gestures or words), especially when they want something or need help; by 2 years not saying about
#   50 words or not putting words into short sentences. Not enough clear evidence that tongue-tie causes speech problems.
#   Worried: ask for a speech therapist referral and a hearing check. Avoid testing ('what's this?') - children learn better
#   without pressure; don't criticise a wrong word, repeat it correctly ('Yes, it's a cat'); let the child lead, give time
#   to answer; limit screen time.
HEALTHDIRECT_SPEECH = "https://www.healthdirect.gov.au/speech-development-in-children"
# - NHS 'Help your baby learn to talk' (NHS_TALK above, reviewed 26 Apr 2023) also: chat about what you're doing as you feed,
#   change and bathe; name and point ('Look, a cat', then 'Look, a black cat'); books - talk about the pictures; action songs,
#   peek-a-boo; build sentences ('sock off' -> 'yes, we're taking your sock off'); switch off TV and radio - background
#   noise makes it harder to listen.
# - CDC 'Learn the Signs. Act Early.' milestones (the growth page source): 18 months - tries to say three or more words
#   besides 'mama' or 'dada', points to show something interesting. Lost skills -> talk to the doctor (growth page wording).
CDC_MILESTONES = "https://www.cdc.gov/act-early/milestones/index.html"
