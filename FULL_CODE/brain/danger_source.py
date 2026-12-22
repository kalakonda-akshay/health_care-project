"""Fixed, reviewed emergency messages: ONE per ESC leaf section (31), in Hinglish (hi) and English (en).

Shown on the red card instead of dumping protocol English. They are NEVER written by the LLM.
Every number / threshold below is copied from the matching ESC section (the protocol text is the only source):
build_rules.py checks that the leaf ids are complete. Medical review: please read these before the demo.
"""

MSG = {
    "ESC-1.1": {
        "hi": "Didi, agar is document ka ek bhi khatre ka sanket dikhe, toh usi din, bina der kiye refer kijiye. Pehle ghar par ilaaj mat kijiye (sirf ESC-1.3 ke first-aid steps chhodkar).",
        "en": "If even one danger sign is present, refer the same day without delay. Do not try home treatment first (except the first-aid steps in ESC-1.3)."},
    "ESC-1.2": {
        "hi": "Didi, khatre ke sanket sabse pehle dekhiye. Agar pakka nahi pata ki sanket hai ya nahi, toh maan lijiye ki hai aur refer kijiye. Jhatke ya khoon ruk gaya ho tab bhi refer karna zaroori hai.",
        "en": "Check danger signs first. If you are not sure, treat the sign as present and refer. A sign that has stopped (a fit that is over, bleeding that has reduced) still needs referral."},
    "ESC-1.3": {
        "hi": "Refer karte waqt: navjaat ko maa ke seene se (skin-to-skin) lagakar kapde se dhak kar garam rakhiye aur doodh pi sakta ho toh pilate rahiye. Sugar kam ho aur vyakti hosh mein ho, nigal sakta ho, toh turant chini, misri ya toffee dijiye. Behosh ya jhatke wale ko muh se kuch mat dijiye.",
        "en": "While arranging referral: keep a newborn warm skin-to-skin and keep breastfeeding if the baby can suck; give sugar, misri or a toffee to an awake person with low sugar; give nothing by mouth to anyone unconscious or having fits."},
    "ESC-1.4": {
        "hi": "Didi, yeh jaan ko khatra ho sakta hai (jaise saanp ka kaatna, zeher, bahut jalna, gambhir chot, doobna, behosh ya bahut sust/confuse hona, sugar meter par \"HI\" ke saath ulti ya sustee, ya khudkushi ki baat). Turant 108 call kijiye aur aspatal bhejiye.",
        "en": "This can be life-threatening (snakebite, poisoning, severe burns, serious injury, drowning, someone unconscious or very drowsy or confused, a very high glucometer reading with vomiting, or talk of suicide). Call 108 and refer immediately."},
    "ESC-2.1": {
        "hi": "Didi, pregnancy mein kisi bhi tarah ka khoon aana khatre ka sanket hai, chahe thoda hi ho. Turant 108 ya 102 call karke unhe aspatal le jaaiye, der mat kijiye.",
        "en": "Any bleeding from the vagina during pregnancy is a danger sign, even if light. Call 108 or 102 now and take her to hospital without delay."},
    "ESC-2.2": {
        "hi": "Didi, garbhavati mahila ko jhatke aana ya behosh ho jana khatre ka sanket hai (eclampsia ho sakta hai). Turant 108 ya 102 call kijiye. Jhatke ruk bhi gaye hon tab bhi refer kijiye, aur muh se kuch mat dijiye.",
        "en": "Fits or loss of consciousness in a pregnant woman is a danger sign (possible eclampsia). Call 108 or 102 now. Refer even if the fit has stopped, and give nothing by mouth."},
    "ESC-2.3": {
        "hi": "Didi, pregnancy mein BP 140/90 ya zyada ho, ya bahut tez sir dard, nazar dhundhli, chehre aur haathon ya poore sharir mein sujan ho, toh yeh pre-eclampsia ke sanket hain. Turant refer kijiye.",
        "en": "In pregnancy, BP of 140/90 or more, severe headache, blurred vision, or swelling of the face and hands or the whole body are signs of pre-eclampsia. Refer immediately."},
    "ESC-2.4": {
        "hi": "Didi, pregnancy mein (ya delivery ke ek mahine ke andar) 38 °C (100.4 °F) se zyada bukhar khatre ka sanket hai. Turant refer kijiye.",
        "en": "A temperature above 38 °C (100.4 °F) during pregnancy or within one month of delivery is a danger sign. Refer immediately."},
    "ESC-2.5": {
        "hi": "Didi, Hb 7 g/dL se kam (bahut zyada khoon ki kami), bahut peelapan, ya tez saans / aaram mein bhi saans phoolna khatre ka sanket hai. Turant refer kijiye.",
        "en": "Hb below 7 g/dL (severe anaemia), severe pallor, or fast or difficult breathing / breathlessness at rest is a danger sign. Refer immediately."},
    "ESC-2.6": {
        "hi": "Didi, lagatar tez pet dard, ya itni zyada ulti ki muh se kuch bhi na le paaye, khatre ka sanket hai. Turant refer kijiye.",
        "en": "Continuous severe abdominal pain, or vomiting so much that she cannot take anything by mouth, is a danger sign. Refer immediately."},
    "ESC-2.7": {
        "hi": "Didi, pet mein bachche ka hilna-dulna kam ho jaye ya bilkul band ho jaye, toh yeh khatre ka sanket hai. Turant refer kijiye.",
        "en": "Reduced or absent movements of the baby in the womb is a danger sign. Refer immediately."},
    "ESC-2.8": {
        "hi": "Didi, paani ki thaili phatna (bina dard ke, ya 37 hafte se pehle), labour dard 12 ghante se zyada, thaili phate 18 ghante se zyada, haath/pair/naal pehle aana, judwa bachche, placenta 30 minute tak na nikalna, ya badbudar discharge — inme se kuch bhi ho toh turant refer kijiye.",
        "en": "A burst water bag (without pains, or before 37 weeks), labour pain over 12 hours, water bag burst over 18 hours, a hand, foot or cord coming first, twins, placenta not out within 30 minutes, or foul-smelling discharge: refer immediately."},
    "ESC-3.1": {
        "hi": "Didi, delivery ke baad bahut zyada khoon (ek pad 5 minute se kam mein bhig jaye, ya ek din mein 5 se zyada pad badalne pade) khatre ka sanket hai. Turant 108 ya 102 call kijiye.",
        "en": "Heavy bleeding after delivery (a pad soaked in under 5 minutes, or more than 5 pads in a day) is a danger sign. Call 108 or 102 now."},
    "ESC-3.2": {
        "hi": "Didi, delivery ke ek mahine ke andar 38 °C se zyada bukhar, ya badbudar discharge ke saath bukhar, khatre ka sanket hai. Turant refer kijiye.",
        "en": "A temperature above 38 °C within one month of delivery, or foul-smelling discharge with fever, is a danger sign. Refer immediately."},
    "ESC-3.3": {
        "hi": "Didi, delivery ke baad jhatke, ajeeb baatein ya vyavhar, behoshi, ya bahut tez sir dard ke saath nazar dhundhli hona khatre ka sanket hai. Turant refer kijiye aur muh se kuch mat dijiye.",
        "en": "After delivery, fits, abnormal speech or behaviour, loss of consciousness, or severe headache with blurred vision is a danger sign. Refer immediately and give nothing by mouth."},
    "ESC-3.4": {
        "hi": "Didi, delivery ke baad (42 din tak) tez ya mushkil saans, aaram mein bhi saans phoolna, bahut peelapan, ya lagatar tez pet dard khatre ka sanket hai. Turant refer kijiye.",
        "en": "Up to 42 days after delivery, fast or difficult breathing, breathlessness at rest, severe pallor, or continuous severe abdominal pain is a danger sign. Refer immediately."},
    "ESC-4.1": {
        "hi": "Didi, navjaat (2 mahine se chhote) bachche ka doodh kam ya band karna, rona kamzor ya band, haath-pair dheele, sust ya behosh hona, ya jhatke aana khatre ke sanket hain. Turant refer kijiye aur raste mein bachche ko maa ke seene se lagakar garam rakhiye.",
        "en": "In a baby under 2 months, feeding less or stopping, a weak or stopped cry, limp limbs, lethargy or unconsciousness, or fits are danger signs. Refer immediately and keep the baby warm skin-to-skin."},
    "ESC-4.2": {
        "hi": "Didi, navjaat bachche ki saans 60 ya usse zyada per minute (poora ek minute gin kar), pasliyan andar dhansna, saans lene mein dikkat, ya hont aur zubaan neele hona khatre ka sanket hai. Turant refer kijiye.",
        "en": "In a newborn, breathing at 60 per minute or more (count a full minute), chest indrawing, difficulty breathing, or a blue tongue and lips is a danger sign. Refer immediately."},
    "ESC-4.3": {
        "hi": "Didi, navjaat bachche ko bukhar (chhune par garam, ya 99 °F / 37.2 °C se zyada) ya badan thanda (95.9 °F / 35.5 °C se kam) hona khatre ka sanket hai. Turant refer kijiye aur bachche ko garam rakhiye.",
        "en": "A newborn who feels hot or has a temperature above 99 °F (37.2 °C), or is cold to touch or below 95.9 °F (35.5 °C), has a danger sign. Refer immediately and keep the baby warm."},
    "ESC-4.4": {
        "hi": "Didi, navjaat mein naal par peep, laali ya khoon, 10 ya zyada daane ya bada phoda, pehle din ka peeliya ya peele haath-pair ya 14 din ke baad bhi peeliya, pet phoola hua ya baar-baar ulti, potty mein khoon, ya 1.8 kg se kam wazan (SNCU) — inme se kuch bhi ho toh turant refer kijiye.",
        "en": "In a newborn: pus, redness or bleeding at the cord, 10 or more pustules or a big boil, jaundice on day one or yellow palms and soles or jaundice beyond 14 days, a distended abdomen or frequent vomiting, blood in stool, or weight under 1.8 kg (SNCU). Refer immediately."},
    "ESC-5.1": {
        "hi": "Didi, 2 mahine se 5 saal ke bachche ka doodh ya paani na pi paana, sab kuch ulti kar dena, jhatke aana, ya sust ya behosh hona general danger sign hain. Turant refer kijiye.",
        "en": "In a child of 2 months to 5 years, being unable to drink or breastfeed, vomiting everything, convulsions, or being lethargic or unconscious are general danger signs. Refer immediately."},
    "ESC-5.2": {
        "hi": "Didi, khansi ya saans ki dikkat ke saath tez saans (2–12 mahine mein 50 ya zyada, 12 mahine–5 saal mein 40 ya zyada per minute), pasliyan andar dhansna, ya saans mein harsh awaaz (stridor) hona khatre ka sanket hai. Turant refer kijiye.",
        "en": "Cough or difficult breathing with fast breathing (50 or more per minute at 2–12 months; 40 or more at 12 months–5 years), chest indrawing, or stridor is a danger sign. Refer immediately."},
    "ESC-5.3": {
        "hi": "Didi, dast mein: sust ya behosh, aankhein dhansi, paani na pi paana, chutki bharne par chamdi 2 second se zyada der mein wapas aana (inme se do), ya dast mein khoon, ya 14 din ya zyada se dast, ya bahut kuposhit bachche ko dast — turant refer kijiye.",
        "en": "Diarrhoea with two of: lethargic or unconscious, sunken eyes, unable to drink, skin pinch going back slowly (over 2 seconds); or blood in stools; or diarrhoea for 14 days or more; or diarrhoea in a severely malnourished child. Refer immediately."},
    "ESC-5.4": {
        "hi": "Didi, bukhar ke saath koi general danger sign ya akdi hui gardan, ya 7 din se zyada roz bukhar khatre ka sanket hai. Turant refer kijiye.",
        "en": "Fever with any general danger sign or a stiff neck, or fever every day for more than 7 days, is a danger sign. Refer immediately."},
    "ESC-5.5": {
        "hi": "Didi, dono pairon mein sujan, ya MUAC 11.5 cm se kam ke saath bhookh na lagna, bahut dubla-patla, hatheli bahut safed, sust, chidchida, saans mein dikkat ya dehydration ho toh turant NRC refer kijiye. 6 mahine se chhota bachcha jo bahut dubla, sujan wala ya doodh na kheench paye, use bhi turant refer kijiye.",
        "en": "Oedema of both feet, or MUAC below 11.5 cm together with poor appetite, severe wasting, severe palmar pallor, lethargy, irritability, breathing difficulty or dehydration: refer to the NRC immediately. A wasted, oedematous or too-weak-to-suckle infant under 6 months also needs immediate referral."},
    "ESC-5.6": {
        "hi": "Didi, tike ke baad jhatke, saans mein dikkat, chehre ki sujan, bachcha dheela ya behosh ho jana, ya lagatar rona gambhir reaction hai. Turant refer kijiye aur ANM ko turant bataiye.",
        "en": "Convulsions, breathing difficulty, face swelling, a limp or unresponsive child, or persistent screaming after a vaccine is a serious reaction. Refer immediately and tell the ANM at once."},
    "ESC-5.7": {
        "hi": "Didi, bachche ki hatheli bahut safed (peeli) ho toh bahut zyada khoon ki kami ho sakti hai. Refer kijiye.",
        "en": "Very pale (white) palms in a child may mean severe anaemia. Refer."},
    "ESC-6.1": {
        "hi": "Didi, seene ke beech mein dard, dabav ya bhaari-pan — khaaskar paseena, saans phoolna, ji machlana, ya dard jabde, gardan, haath, kandhe ya peeth mein failna, ya behoshi — dil ke daure ke sanket hain. Turant 108 call kijiye aur CHC/aspatal bhejiye.",
        "en": "Pain, pressure or tightness in the centre of the chest, especially with sweating, shortness of breath, nausea, pain spreading to the jaw, neck, arms, shoulders or back, or unconsciousness: refer immediately to the CHC/hospital (call 108)."},
    "ESC-6.2": {
        "hi": "Didi, achanak chehre, haath ya pair mein ek taraf kamzori ya sunn hona, bolne mein dikkat, nazar achanak dhundhli ya chali jana, achanak chakkar ya girna, ya achanak bahut tez sir dard ya behoshi stroke ke sanket hain. Turant refer kijiye.",
        "en": "Sudden weakness or numbness of the face, arm or leg on one side, difficulty speaking, sudden loss of vision, sudden dizziness or falls, a sudden severe headache or loss of consciousness: refer immediately."},
    "ESC-6.3": {
        "hi": "Didi, sugar ke marij ko paseena, kaanpna, confusion, tez dhadkan, chakkar ya dhundhli nazar ho toh sugar kam ho sakta hai (70 mg/dl se kam). Hosh mein hai aur nigal sakta hai toh turant chini, misri ya toffee dijiye. Behosh ho, jhatke aayein, ya sugar dene ke baad bhi theek na ho toh turant 108 call kijiye.",
        "en": "A person with diabetes who has sweating, tremors, confusion, fast heartbeat, dizziness or blurred vision may have low sugar (below 70 mg/dl). If awake and able to swallow, give sugar, misri or a toffee at once. If unconscious, having fits, or not improving, refer immediately (call 108)."},
    "ESC-6.4": {
        "hi": "Didi, BP 180/110 ya usse zyada ho, bhale koi shikayat na ho, tab bhi usi din Medical Officer ke paas refer kijiye.",
        "en": "BP of 180/110 or more, even with no complaint, needs referral to the Medical Officer the same day."},
}

STEPS = {
    "hi": ["108 (emergency ambulance) ya 102 (garbhavati mahila aur beemar shishu ke liye free gaadi, JSSK) call karke abhi gaadi bulaiye.",
           "Najdeeki sahi facility le jaaiye (PHC/CHC/FRU ya Chandrapuri District Hospital); navjaat ko SNCU, bahut kuposhit bachche ko NRC (par general danger sign ho toh pehle najdeeki aspatal).",
           "ANM aur Medical Officer ko phone par bataiye. Ho sake toh parivar ke saath jaaiye aur MCP card / referral slip saath rakhiye."],
    "en": ["Call 108 (emergency ambulance) or 102 (free transport for pregnant women and sick infants, JSSK) right now.",
           "Take the person to the nearest facility that can manage it (PHC/CHC/FRU or Chandrapuri District Hospital); a newborn to the SNCU, a severely malnourished child to the NRC (nearest hospital first if a general danger sign is present).",
           "Phone the ANM and the Medical Officer. Go with the family if you can and carry the MCP card / referral slip."],
}

ASK_WHO = {
    "hi": "Kis ko jhatke ya behoshi hui — pregnant mahila, navjaat ya bachcha? Bata dijiye toh main sahi section dikha dungi. Tab tak refer kijiye.",
    "en": "Who is it — a pregnant woman, a newborn or a child? Tell me and I will show the exact section. Refer in the meantime."}

LIGHT = {
    "hi": "Aapne \"tez/zyada ... nahi\" likha hai, par yahan thoda sa bhi hona khatre ka sanket hai, isliye refer karna hai. Agar yeh sanket bilkul nahi hai, toh \"... nahi hai\" likh kar bataiye.",
    "en": "You wrote \"not heavy\", but here even a little is a danger sign, so refer. If the sign is not there at all, write \"no ...\" and tell me."}

ALSO = {"hi": "Saath mein:", "en": "Also:"}
